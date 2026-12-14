"""Score the baseline and the LLM method against the reference labels.

Codex drafted the held-out labels and reviewed them in a second pass in the same conversation.

    python 04_score.py          # held-out evaluation: needs eval/gold_heldout.jsonl (check_gold.py --export)
    python 04_score.py --dev    # trial run on the development labels (written by Claude; not evidence)

Before scoring the held-out sample the script checks eval/frozen_outputs.sha256, so the methods and
their outputs are the ones recorded before the labels were written. The scoring rules are those of
eval/annotation_guide.md section 5 (t2common.score); both methods are scored on the same texts.

Output (held-out): eval/results/scores.json, scores.md, errors.csv
Output (--dev):    out/dev_scores/ (same files)
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from pathlib import Path

from t2common import EVAL, OUT, T2, load_jsonl, parse_row, read_csv, score, split, texts

METHODS = {"baseline": OUT / "baseline_raw.jsonl", "llm": OUT / "llm_validated.jsonl"}
N_BOOT, SEED = 2000, 42


def check_frozen() -> list[str]:
    bad = []
    for line in (EVAL / "frozen_outputs.sha256").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        digest, name = line.split(maxsplit=1)
        name = name.lstrip("*")
        if hashlib.sha256((T2 / name).read_bytes()).hexdigest() != digest:
            bad.append(name)
    return bad


def _f1(s: dict, part: str) -> float:
    return s[part]["all"]["f1"]


def bootstrap(gold: dict, pred: dict, txt: dict) -> dict:
    """95% interval of entity and relation F1, resampling texts with replacement (fixed seed)."""
    ids = sorted(gold)
    rng = random.Random(SEED)
    ent, rel = [], []
    for _ in range(N_BOOT):
        sample = [rng.choice(ids) for _ in ids]
        g = {f"{t}#{i}": {**gold[t], "text_id": t} for i, t in enumerate(sample)}
        # score() is keyed by text id; give each draw its own key but keep the original text
        s = score(g, {k: pred.get(k.split("#")[0]) for k in g},
                  {k: txt[k.split("#")[0]] for k in g})
        ent.append(_f1(s, "entities")); rel.append(_f1(s, "relations"))
    q = lambda xs: [round(sorted(xs)[int(0.025 * N_BOOT)], 3), round(sorted(xs)[int(0.975 * N_BOOT) - 1], 3)]
    return {"entities_f1_95": q(ent), "relations_f1_95": q(rel)}


def table(rows: list[list], head: list[str]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def main():
    dev = "--dev" in sys.argv
    txt, sp = texts(), split()
    if dev:
        gold = {r["text_id"]: parse_row(r) for r in read_csv(EVAL / "dev_labels.csv")}
        res_dir = OUT / "dev_scores"
        title = "Development labels (written by Claude; NOT evidence, trial run of the scoring only)"
    else:
        gpath = EVAL / "gold_heldout.jsonl"
        if not gpath.exists():
            sys.exit("eval/gold_heldout.jsonl is missing: label eval/gold_heldout.xlsx, then run eval/check_gold.py --export")
        bad = check_frozen()
        if bad:
            sys.exit(f"frozen files changed after labelling: {bad}")
        gold = load_jsonl(gpath)
        if any(sp.get(t) != "heldout" for t in gold) or len(gold) != sum(v == "heldout" for v in sp.values()):
            sys.exit("gold_heldout.jsonl does not hold exactly the held-out texts")
        res_dir = EVAL / "results"
        signed = next(iter(gold.values())).get("_signed", {})
        title = (f"Held-out sample, {len(gold)} texts; reference drafted by {signed.get('drafted_by')}, "
                 f"checked row by row by {signed.get('checked_by')} ({signed.get('date')}; "
                 f"{signed.get('rows_changed_from_draft')} rows changed from the draft)")
    res_dir.mkdir(parents=True, exist_ok=True)

    preds = {m: load_jsonl(p) for m, p in METHODS.items()}
    results, err_rows = {}, []
    for m, pred in preds.items():
        full = score(gold, pred, txt)
        by_kind = {}
        for kind in ("message", "signal"):
            gk = {t: g for t, g in gold.items() if txt[t]["kind"] == kind}
            sk = score(gk, pred, txt)
            by_kind[kind] = {k: sk[k] for k in ("texts", "entities", "relations", "matching")}
        results[m] = {k: full[k] for k in ("texts", "entities", "relations", "matching")}
        results[m]["by_kind"] = by_kind
        results[m]["bootstrap"] = bootstrap(gold, pred, txt)
        for tid, what, item in full["details"]:
            err_rows.append({"method": m, "text_id": tid, "kind": txt[tid]["kind"], "error": what,
                             "item": json.dumps(item, ensure_ascii=False, default=list),
                             "text": txt[tid]["text"] + (" | " + txt[tid]["text_2"] if txt[tid]["text_2"] else "")})

    # fixed order (relations come from sets, whose order changes between runs): method, text, error, item
    pos = {t: i for i, t in enumerate(gold)}
    err_rows.sort(key=lambda r: (list(METHODS).index(r["method"]), pos[r["text_id"]], r["error"], r["item"]))
    (res_dir / "scores.json").write_text(json.dumps({"title": title, "methods": results}, indent=2), encoding="utf-8")
    with open(res_dir / "errors.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["method", "text_id", "kind", "error", "item", "text"])
        w.writeheader(); w.writerows(err_rows)

    md = [f"# Task 2 scores\n\n{title}\n"]
    rows = []
    for m, r in results.items():
        for part in ("entities", "relations"):
            for k, v in r[part].items():
                rows.append([m, part, k, v["correct"], v["incorrect"], v["missed"], v["precision"], v["recall"], v["f1"]])
    md.append("## All texts\n\n" + table(rows, ["method", "level", "type", "correct", "incorrect", "missed", "P", "R", "F1"]))
    rows = []
    for m, r in results.items():
        for kind, s in r["by_kind"].items():
            rows.append([m, kind, s["texts"], s["entities"]["all"]["f1"], s["relations"]["all"]["f1"]])
    md.append("## By kind of text\n\n" + table(rows, ["method", "kind", "texts", "entity F1", "relation F1"]))
    rows = [[m, *r["bootstrap"]["entities_f1_95"], *r["bootstrap"]["relations_f1_95"]] for m, r in results.items()]
    md.append(f"## 95% bootstrap intervals ({N_BOOT} resamples of texts, seed {SEED})\n\n"
              + table(rows, ["method", "entity F1 low", "high", "relation F1 low", "high"]))
    rows = [[m, *r["matching"].values()] for m, r in results.items()]
    md.append("## Entity matching (gold components that were found)\n\n"
              + table(rows, ["method", *next(iter(results.values()))["matching"].keys()]))
    (res_dir / "scores.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")

    for m, r in results.items():
        print(m, "entities F1", r["entities"]["all"]["f1"], r["bootstrap"]["entities_f1_95"],
              "| relations F1", r["relations"]["all"]["f1"], r["bootstrap"]["relations_f1_95"])
    print("wrote", res_dir)


if __name__ == "__main__":
    main()
