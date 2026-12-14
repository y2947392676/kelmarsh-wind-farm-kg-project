"""Check the labels in eval/gold_heldout.xlsx (syntax, allowed ids, spans present in the text).

    python Task2/eval/check_gold.py           # report problems
    python Task2/eval/check_gold.py --export  # also write eval/gold_heldout.jsonl when there are none

This script checks format only. Codex drafted the labels and reviewed each row in a second pass.
The export records the drafting model, the reviewer and which rows differ from the original draft.
本脚本只检查格式。Codex 起草标注后在同一对话中逐行复核。
导出时记录起草模型、复核方和相对原稿有改动的行。
"""
import sys
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build"))
from t2common import EVAL, catalogue, condition_types, dump_jsonl, parse_row, split, texts, validate  # noqa: E402


def main():
    wb = load_workbook(EVAL / "gold_heldout.xlsx")
    ws = wb["heldout"]
    head = [c.value for c in ws[1]]
    txt, sp, cat, cond = texts(), split(), catalogue(), condition_types()
    recs, problems, unchecked = [], [], []
    for row in ws.iter_rows(min_row=2, values_only=True):
        r = {k: ("" if v is None else str(v)) for k, v in zip(head, row)}
        if not r["text_id"]:
            continue
        if sp.get(r["text_id"]) != "heldout":
            problems.append(f"{r['text_id']}: not a held-out text")
            continue
        rec = parse_row(r)
        for p in validate(rec, txt[r["text_id"]], cat, cond):
            problems.append(f"{r['text_id']}: {p}")
        if not r["checked"].strip():
            unchecked.append(r["text_id"])
        recs.append(rec)
    n_held = sum(v == "heldout" for v in sp.values())
    if len(recs) != n_held:
        problems.append(f"{len(recs)} rows, expected {n_held}")
    so = wb["sign_off"]
    yes = lambda c: str(so[c].value or "").strip().lower() == "yes"  # noqa: E731
    signed = bool(so["B1"].value) and bool(so["B2"].value) and bool(so["B3"].value) and yes("B4") and yes("B5")
    draft = {}
    if "ai_draft" in wb.sheetnames:
        dws = wb["ai_draft"]
        dhead = [c.value for c in dws[1]]
        for row in dws.iter_rows(min_row=2, values_only=True):
            d = {k: ("" if v is None else str(v)) for k, v in zip(dhead, row)}
            draft[d["text_id"]] = parse_row(d)
    changed = sorted(r["text_id"] for r in recs if r["text_id"] in draft and r != draft[r["text_id"]])
    for p in problems:
        print("PROBLEM", p)
    print(f"{len(recs)} rows, {len(problems)} problems, {len(unchecked)} rows without 'checked', "
          f"signed: {'yes' if signed else 'no'}")
    if draft:
        print(f"{len(changed)} of {len(recs)} rows differ from the AI draft")
    if "--export" in sys.argv:
        if problems or unchecked or not signed:
            sys.exit("not exported: fix the problems, mark every row as checked and fill in the sign_off sheet")
        d = so["B2"].value
        meta = {"annotator": so["B1"].value, "checked_by": so["B1"].value, "drafted_by": so["B3"].value,
                "date": d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d),
                "rows_changed_from_draft": len(changed)}
        dump_jsonl(EVAL / "gold_heldout.jsonl",
                   [{**r, "_signed": meta, "_changed_from_draft": r["text_id"] in changed} for r in recs])
        print("wrote", EVAL / "gold_heldout.jsonl")


if __name__ == "__main__":
    main()
