"""Step 2: the baseline: catalogue dictionary + cue words + simple relation rules.

  * Components: every catalogue alias found in the text (case-insensitive, whole words, longest alias
    first, no overlaps). The alias gives the id directly; context is not used.
  * Conditions: the cue words of data/condition_types.csv ("..." allows up to three words between).
  * HAS_CONDITION: each condition is joined to the nearest component in the same message.
  * Signals: MEASURED_BY for components of category "sensor", MEASURES_ON for the others.

Writes out/baseline_raw.jsonl (all 118 texts) and prints the score on the development labels.
The rules were fixed before the held-out sample was scored.
"""
from __future__ import annotations

import re

from t2common import (EVAL, OUT, catalogue, condition_types, dump_jsonl, parse_row, read_csv, score,
                      split, texts, validate)


def alias_table(cat):
    pairs = []
    for cid, c in cat.items():
        for a in c["aliases"].split("|"):
            if a.strip():
                pairs.append((a.strip(), cid))
    pairs.sort(key=lambda p: -len(p[0]))
    return pairs


def find_aliases(s: str, pairs):
    taken, found = [], []
    for alias, cid in pairs:
        # a boundary is required only on the sides where the alias starts or ends with a letter
        # ("gearb." also matches in "gearb.inlet")
        pat = ((r"(?<![\w])" if alias[0].isalnum() else "") + re.escape(alias)
               + (r"(?![\w])" if alias[-1].isalnum() else ""))
        for m in re.finditer(pat, s, flags=re.I):
            if any(m.start() < e and b < m.end() for b, e in taken):
                continue
            taken.append((m.start(), m.end()))
            found.append((m.start(), m.group(0), cid))
    return sorted(found)


def cue_patterns(conds):
    pats = []
    for t, c in conds.items():
        for cue in c["cue_words"].split("|"):
            cue = cue.strip()
            if not cue:
                continue
            parts = [re.escape(p.strip()) for p in cue.split("...")]
            body = r"(?:\W+\w+){0,3}?\W+".join(parts)
            # plural "s" allowed after a cue that ends with a letter ("oscillations")
            tail = r"s?(?![\w])" if cue[-1].isalpha() else ""
            pats.append((len(cue), t, re.compile(r"(?<![\w])" + body + tail, re.I)))
    return sorted(pats, key=lambda p: -p[0])


def extract(text: dict, pairs, pats, cat) -> dict:
    rec = {"text_id": text["text_id"], "components": [], "conditions": [], "has_condition": [],
           "measures_on": [], "measured_by": []}
    fields = [text["text"]] + ([text["text_2"]] if text["kind"] == "signal" and text["text_2"] else [])
    comps = []                      # (field, position, span, id)
    for fi, s in enumerate(fields):
        for pos, span, cid in find_aliases(s, pairs):
            comps.append((fi, pos, span, cid))
    seen = {}
    for fi, pos, span, cid in comps:            # one item per id, the spans as alternatives
        if cid in seen:
            if span not in seen[cid]["spans"]:
                seen[cid]["spans"].append(span)
        else:
            seen[cid] = {"spans": [span], "id": cid}
            rec["components"].append(seen[cid])
    if text["kind"] == "message":
        taken = []
        for _, t, rx in pats:
            for m in rx.finditer(text["text"]):
                if any(m.start() < e and b < m.end() for b, e, _ in taken):
                    continue
                taken.append((m.start(), m.end(), t))
                rec["conditions"].append({"spans": [m.group(0)], "type": t})
        for b, e, t in taken:
            near = sorted(comps, key=lambda c: abs(c[1] - b))
            if near and (near[0][3], t) not in rec["has_condition"]:
                rec["has_condition"].append((near[0][3], t))
    else:
        for c in rec["components"]:
            (rec["measured_by"] if cat[c["id"]]["category"] == "sensor" else rec["measures_on"]).append(c["id"])
    return rec


def main():
    txt, sp, cat, conds = texts(), split(), catalogue(), condition_types()
    pairs, pats = alias_table(cat), cue_patterns(conds)
    recs = [extract(t, pairs, pats, cat) for t in txt.values()]
    bad = [(r["text_id"], p) for r in recs for p in validate(r, txt[r["text_id"]], cat, conds)]
    for b in bad:
        print("INVALID", b)
    OUT.mkdir(exist_ok=True)
    dump_jsonl(OUT / "baseline_raw.jsonl", [{**r, "has_condition": [list(x) for x in r["has_condition"]]} for r in recs])
    dev_gold = {r["text_id"]: parse_row(r) for r in read_csv(EVAL / "dev_labels.csv")}
    pred = {r["text_id"]: r for r in recs}
    s = score(dev_gold, pred, txt)
    print(f"baseline written for {len(recs)} texts; {len(bad)} invalid items")
    print("development labels:", {k: v["f1"] for k, v in s["entities"].items()},
          "relations F1", s["relations"]["all"]["f1"], "matching", s["matching"])


if __name__ == "__main__":
    main()
