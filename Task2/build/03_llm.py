"""Step 3: check the raw LLM output (llm/raw/claude_outputs.jsonl) and keep only valid items.

Checks, item by item: JSON format and keys, allowed component ids and condition types, every span
present in the text, relations only between items of the same text and only of the kind allowed for
that text. Invalid items are written to out/llm_rejected.csv with the reason; uncertain items
(id "?") stay in the output as unresolved and are listed in out/uncertain.csv for both methods.
The raw file is never changed.

Writes out/llm_validated.jsonl and prints the score on the development labels.
"""
from __future__ import annotations

import csv
import json

from t2common import (EVAL, LLM, OUT, UNRESOLVED, catalogue, condition_types, dump_jsonl, load_jsonl,
                      parse_row, read_csv, score, texts, validate)

KEYS = {"text_id", "components", "conditions", "has_condition", "measures_on", "measured_by", "notes"}


def clean(raw: dict, text: dict, cat, conds, rejected: list) -> dict:
    tid = raw.get("text_id")
    rec = {"text_id": tid, "components": [], "conditions": [], "has_condition": [], "measures_on": [],
           "measured_by": [], "notes": raw.get("notes", "")}
    if set(raw) != KEYS:
        rejected.append((tid, "record", json.dumps(raw)[:80], f"keys differ: {sorted(set(raw) ^ KEYS)}"))
    # check each item alone, with only the items accepted so far as context
    for key in ("components", "conditions"):
        for it in raw.get(key, []):
            trial = {**rec, key: rec[key] + [it]}
            probs = [p for p in validate(trial, text, cat, conds) if p not in validate(rec, text, cat, conds)]
            if not isinstance(it.get("spans"), list) or probs:
                rejected.append((tid, key, json.dumps(it), "; ".join(probs) or "spans is not a list"))
            else:
                rec[key].append(it)
    for key in ("has_condition", "measures_on", "measured_by"):
        for it in raw.get(key, []):
            item = tuple(it) if key == "has_condition" else it
            trial = {**rec, key: rec[key] + [item]}
            probs = [p for p in validate(trial, text, cat, conds) if p not in validate(rec, text, cat, conds)]
            if probs:
                rejected.append((tid, key, json.dumps(it), "; ".join(probs)))
            else:
                rec[key].append(item)
    return rec


def main():
    txt, cat, conds = texts(), catalogue(), condition_types()
    raw = load_jsonl(LLM / "raw" / "claude_outputs.jsonl")
    missing = sorted(set(txt) - set(raw))
    rejected = [(t, "record", "", "no output for this text") for t in missing]
    recs = [clean(raw[t], txt[t], cat, conds, rejected) for t in txt if t in raw]
    dump_jsonl(OUT / "llm_validated.jsonl", [{**r, "has_condition": [list(x) for x in r["has_condition"]]} for r in recs])
    with open(OUT / "llm_rejected.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["text_id", "field", "item", "reason"]); w.writerows(rejected)
    base = load_jsonl(OUT / "baseline_raw.jsonl")
    with open(OUT / "uncertain.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["method", "text_id", "spans", "note"])
        for name, rs in (("llm", {r["text_id"]: r for r in recs}), ("baseline", base)):
            for tid, r in rs.items():
                for c in r["components"]:
                    if c["id"] == UNRESOLVED:
                        w.writerow([name, tid, "|".join(c["spans"]), r.get("notes", "")])
    dev_gold = {r["text_id"]: parse_row(r) for r in read_csv(EVAL / "dev_labels.csv")}
    s = score(dev_gold, {r["text_id"]: r for r in recs}, txt)
    print(f"{len(recs)} texts checked, {len(rejected)} items rejected")
    print("development labels:", {k: v["f1"] for k, v in s["entities"].items()},
          "relations F1", s["relations"]["all"]["f1"], "matching", s["matching"])


if __name__ == "__main__":
    main()
