"""Shared helpers for Task 2: texts, split, catalogue, the label syntax, validation and scoring.

The same functions read the human labels (eval/gold_heldout.xlsx) and the method outputs, so the
baseline, the LLM method and the reference are compared under one set of rules
(eval/annotation_guide.md, section 5).
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

T2 = Path(__file__).resolve().parents[1]
DATA, EVAL, OUT, LLM = T2 / "data", T2 / "eval", T2 / "out", T2 / "llm"
KG = T2.parent / "Task1" / "kelmarsh_kg"
UNRESOLVED = "?"

REL_MESSAGE = ("MENTIONS", "INDICATES", "HAS_CONDITION")
REL_SIGNAL = ("MEASURES_ON", "MEASURED_BY")


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def texts() -> dict[str, dict]:
    return {r["text_id"]: r for r in read_csv(DATA / "texts.csv")}


def split() -> dict[str, str]:
    return {r["text_id"]: r["part"] for r in read_csv(EVAL / "split.csv")}


def catalogue() -> dict[str, dict]:
    return {r["component_id"]: r for r in read_csv(DATA / "component_catalogue.csv")}


def condition_types() -> dict[str, dict]:
    return {r["condition_type"]: r for r in read_csv(DATA / "condition_types.csv")}


# ---------------------------------------------------------------- one record per text
# A record is the common form of a gold row and of a method output:
#   {"text_id", "components": [{"spans": [..], "id": cid or "?"}],
#    "conditions": [{"spans": [..], "type": t}], "has_condition": [(cid, t)],
#    "measures_on": [cid], "measured_by": [cid]}

def _items(cell: str) -> list[str]:
    return [x.strip() for x in (cell or "").split(";") if x.strip()]


def parse_row(row: dict) -> dict:
    """Parse one row written in the label syntax of the annotation guide."""
    rec = {"text_id": row["text_id"], "components": [], "conditions": [], "has_condition": [],
           "measures_on": [], "measured_by": []}
    for it in _items(row.get("components")):
        span, _, cid = it.rpartition("=>")
        rec["components"].append({"spans": [s.strip() for s in span.split("|") if s.strip()], "id": cid.strip()})
    for it in _items(row.get("conditions")):
        span, _, t = it.rpartition("=>")
        rec["conditions"].append({"spans": [s.strip() for s in span.split("|") if s.strip()], "type": t.strip()})
    for it in _items(row.get("has_condition")):
        c, _, t = it.partition(">")
        rec["has_condition"].append((c.strip(), t.strip()))
    rec["measures_on"] = _items(row.get("measures_on"))
    rec["measured_by"] = _items(row.get("measured_by"))
    return rec


def validate(rec: dict, text: dict, cat: dict, conds: dict) -> list[str]:
    """Format, allowed types and support in the text. Returns a list of problems (empty = valid)."""
    probs = []
    full = (text["text"] + " " + text.get("text_2", "")).lower()
    kind = text["kind"]
    comp_ids = set()
    for c in rec["components"]:
        if not c["spans"] or not c["id"]:
            probs.append(f"component without span or id: {c}"); continue
        for s in c["spans"]:
            if s.lower() not in full:
                probs.append(f"span not in text: {s!r}")
        if c["id"] != UNRESOLVED and c["id"] not in cat:
            probs.append(f"unknown component id: {c['id']!r}")
        comp_ids.add(c["id"])
    for c in rec["conditions"]:
        if kind != "message":
            probs.append("conditions are only allowed for messages")
        for s in c["spans"]:
            if s.lower() not in full:
                probs.append(f"span not in text: {s!r}")
        if c["type"] not in conds:
            probs.append(f"unknown condition type: {c['type']!r}")
    cond_types = {c["type"] for c in rec["conditions"]}
    for cid, t in rec["has_condition"]:
        if kind != "message":
            probs.append("HAS_CONDITION is only allowed for messages")
        if cid not in comp_ids or cid == UNRESOLVED:
            probs.append(f"HAS_CONDITION component {cid!r} is not a resolved component of this text")
        if t not in cond_types:
            probs.append(f"HAS_CONDITION condition {t!r} is not a condition of this text")
    for rel in ("measures_on", "measured_by"):
        for cid in rec[rel]:
            if kind != "signal":
                probs.append(f"{rel.upper()} is only allowed for signals")
            if cid not in comp_ids or cid == UNRESOLVED:
                probs.append(f"{rel.upper()} component {cid!r} is not a resolved component of this text")
    return probs


def relations(rec: dict, text: dict) -> set[tuple]:
    """All relation items of a record as (text_id, type, subject, object)."""
    tid, subj = rec["text_id"], text["subject_id"]
    out = set()
    if text["kind"] == "message":
        for c in rec["components"]:
            if c["id"] != UNRESOLVED:
                out.add((tid, "MENTIONS", subj, c["id"]))
        for c in rec["conditions"]:
            out.add((tid, "INDICATES", subj, c["type"]))
        for cid, t in rec["has_condition"]:
            out.add((tid, "HAS_CONDITION", cid, t))
    else:
        for cid in rec["measures_on"]:
            out.add((tid, "MEASURES_ON", subj, cid))
        for cid in rec["measured_by"]:
            out.add((tid, "MEASURED_BY", subj, cid))
    return out


# ---------------------------------------------------------------- scoring
def _norm(s: str) -> str:
    return " ".join(re.sub(r"[^\w<>+/]+", " ", s.lower()).split())


def spans_match(a: list[str], b: list[str]) -> bool:
    for x in a:
        for y in b:
            nx, ny = _norm(x), _norm(y)
            if nx and ny and (nx in ny or ny in nx):
                return True
    return False


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"correct": tp, "incorrect": fp, "missed": fn, "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}


def score(gold: dict[str, dict], pred: dict[str, dict], txts: dict[str, dict]) -> dict:
    """Score predictions against gold on the text ids in gold. Returns metrics and per-item details."""
    ent = {"component": [0, 0, 0], "condition": [0, 0, 0]}
    match = {"checked": 0, "correct": 0, "incorrect": 0, "unresolved_by_method": 0, "gold_unresolved": 0}
    rel_by = {}
    details = []
    for tid, g in gold.items():
        p = pred.get(tid) or {"text_id": tid, "components": [], "conditions": [], "has_condition": [],
                              "measures_on": [], "measured_by": []}
        for kind, key in (("component", "components"), ("condition", "conditions")):
            used = set()
            for pi in p[key]:
                hit = None
                for gi, gitem in enumerate(g[key]):
                    if gi in used or not spans_match(pi["spans"], gitem["spans"]):
                        continue
                    if kind == "condition" and pi["type"] != gitem["type"]:
                        continue
                    hit = gi; break
                if hit is None:
                    # a second prediction on an already matched gold item is ignored, not counted wrong
                    if any(spans_match(pi["spans"], g[key][gi]["spans"]) and
                           (kind == "component" or pi["type"] == g[key][gi]["type"]) for gi in used):
                        continue
                    ent[kind][1] += 1
                    details.append((tid, f"{kind} incorrect", pi))
                    continue
                used.add(hit); ent[kind][0] += 1
                if kind == "component":
                    gid, pid = g[key][hit]["id"], pi["id"]
                    match["checked"] += 1
                    if gid == UNRESOLVED:
                        match["gold_unresolved"] += 1
                    if pid == gid:
                        match["correct"] += 1
                    elif pid == UNRESOLVED:
                        match["unresolved_by_method"] += 1
                        details.append((tid, "match unresolved", {"gold": gid, "spans": pi["spans"]}))
                    else:
                        match["incorrect"] += 1
                        details.append((tid, "match incorrect", {"gold": gid, "pred": pid, "spans": pi["spans"]}))
            for gi, gitem in enumerate(g[key]):
                if gi not in used:
                    ent[kind][2] += 1
                    details.append((tid, f"{kind} missed", gitem))
        gr, pr = relations(g, txts[tid]), relations(p, txts[tid])
        for item in gr | pr:
            r = rel_by.setdefault(item[1], [0, 0, 0])
            if item in gr and item in pr:
                r[0] += 1
            elif item in pr:
                r[1] += 1; details.append((tid, "relation incorrect", item))
            else:
                r[2] += 1; details.append((tid, "relation missed", item))
    tot_e = [sum(v[i] for v in ent.values()) for i in range(3)]
    tot_r = [sum(v[i] for v in rel_by.values()) for i in range(3)]
    return {
        "texts": len(gold),
        "entities": {"component": prf(*ent["component"]), "condition": prf(*ent["condition"]), "all": prf(*tot_e)},
        "relations": {**{k: prf(*v) for k, v in sorted(rel_by.items())}, "all": prf(*tot_r)},
        "matching": match,
        "details": details,
    }


def load_jsonl(path: Path) -> dict[str, dict]:
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                out[r["text_id"]] = r
    return out


def dump_jsonl(path: Path, records) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
