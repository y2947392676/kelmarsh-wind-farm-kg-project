"""Check the labels in eval/gold_heldout.xlsx (syntax, allowed ids, spans present in the text).

    python Task2/eval/check_gold.py           # report problems
    python Task2/eval/check_gold.py --export  # also write eval/gold_heldout.jsonl when there are none

This script checks format only. Codex drafted the labels and reviewed each row in a second pass.
The export records the drafting model, the reviewer and which rows differ from the original draft.
本脚本只检查格式。Codex 起草标注后在同一对话中逐行复核。
导出时记录起草模型、复核方和相对原稿有改动的行。

检查 eval/gold_heldout.xlsx 中的标注（写法是否正确、编号是否在目录中、原文片段是否确实出现在文本里）。
用法：不带参数只报告问题；带 --export 时，在没有任何问题的情况下另外写出 eval/gold_heldout.jsonl，
04_score.py 只读取这个导出文件。
"""
import sys
from pathlib import Path

from openpyxl import load_workbook

# make Task2/build/ importable, to use the same parser and checker as the methods (t2common)
# 把 Task2/build/ 加入导入路径，使用与方法相同的解析和检查函数（t2common）
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build"))
from t2common import EVAL, catalogue, condition_types, dump_jsonl, parse_row, split, texts, validate  # noqa: E402


def main():
    wb = load_workbook(EVAL / "gold_heldout.xlsx")
    ws = wb["heldout"]
    head = [c.value for c in ws[1]]
    txt, sp, cat, cond = texts(), split(), catalogue(), condition_types()
    recs, problems, unchecked = [], [], []
    # One sheet row per held-out text. Each row is parsed with parse_row (the same format the methods
    # use) and checked with validate (the same rules the LLM output passed in 03_llm.py).
    # 每条留出文本占一行。每行用 parse_row 解析（与方法输出相同的格式），再用 validate 检查（与 03_llm.py 中
    # LLM 输出通过的规则相同）。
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
        # the "checked" column must be filled for every row (the reviewer's mark)
        # 每一行的 "checked" 列都必须填写（复核方的标记）
        if not r["checked"].strip():
            unchecked.append(r["text_id"])
        recs.append(rec)
    # exactly the 63 held-out texts must be present
    # 必须恰好包含 63 条留出文本
    n_held = sum(v == "heldout" for v in sp.values())
    if len(recs) != n_held:
        problems.append(f"{len(recs)} rows, expected {n_held}")
    # Sign-off sheet: B1 reviewer, B2 date, B3 drafting model, B4/B5 two "yes" statements (e.g. that
    # no method output was looked at). All five must be filled before an export is allowed.
    # 签字表：B1 复核方，B2 日期，B3 起草模型，B4/B5 两项 "yes" 声明（例如复核时没有看任何方法输出）。
    # 五项全部填写后才允许导出。
    so = wb["sign_off"]
    yes = lambda c: str(so[c].value or "").strip().lower() == "yes"  # noqa: E731
    signed = bool(so["B1"].value) and bool(so["B2"].value) and bool(so["B3"].value) and yes("B4") and yes("B5")
    # The read-only sheet "ai_draft" keeps the original AI draft (written by import_ai_draft.py).
    # Comparing each final row with it shows which rows the review changed (0 of 63 here).
    # 只读表 "ai_draft" 保存原始的 AI 草稿（由 import_ai_draft.py 写入）。把每个最终行与它比较，就能知道复核改动了
    # 哪些行（本项目为 63 行中 0 行）。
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
        # export only a clean, fully checked and signed sheet
        # 只导出没有问题、每行都已复核并已签字的表
        if problems or unchecked or not signed:
            sys.exit("not exported: fix the problems, mark every row as checked and fill in the sign_off sheet")
        d = so["B2"].value
        # The sign-off goes into every exported row, so 04_score.py can print who drafted and who
        # checked the reference at the top of every result file.
        # 签字信息写入每一条导出记录，04_score.py 因此能在每个结果文件开头写明参考标注由谁起草、由谁核对。
        meta = {"annotator": so["B1"].value, "checked_by": so["B1"].value, "drafted_by": so["B3"].value,
                "date": d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d),
                "rows_changed_from_draft": len(changed)}
        dump_jsonl(EVAL / "gold_heldout.jsonl",
                   [{**r, "_signed": meta, "_changed_from_draft": r["text_id"] in changed} for r in recs])
        print("wrote", EVAL / "gold_heldout.jsonl")


if __name__ == "__main__":
    main()
