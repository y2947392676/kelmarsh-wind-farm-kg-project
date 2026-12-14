"""Import the draft into eval/gold_heldout.xlsx for a second pass by the same AI assistant.

    python Task2/eval/import_ai_draft.py --model "Codex (OpenAI GPT-6), 2026-12-14"   # reads eval/ai_draft/response.txt

`response.txt` is the unchanged answer of the chat assistant to eval/ai_draft/prompt_for_chatgpt.md (one
JSON object per text). The script
- keeps the raw answer and writes the parsed draft to eval/ai_draft/draft.jsonl with its SHA-256,
- copies the draft into columns F-K of the `heldout` sheet (the `checked` column stays empty) and into a
  read-only sheet `ai_draft`, so check_gold.py can count rows changed during review,
- sets up `sign_off` with the drafting model and leaves the review fields for the second pass.
During review, Codex checks each row against the text and addresses any errors reported by check_gold.py.
It refuses to run when the sheet already has labels.

把 Codex 起草的参考标注导入 gold_heldout.xlsx，供同一助手逐行复核。
保留原始回复，另存草稿并记录哈希。check_gold.py 统计复核时改动的行。表里已有标注时拒绝运行。
"""
import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build"))
from t2common import EVAL, split  # noqa: E402

SHEET = EVAL / "gold_heldout.xlsx"
DRAFT_DIR = EVAL / "ai_draft"
FIELDS = ["components", "conditions", "has_condition", "measures_on", "measured_by", "note"]
SIGN_OFF = [
    ("Checked by (name)", ""),
    ("Date finished (YYYY-MM-DD)", ""),
    ("Reference labels drafted by (model)", None),
    ("I read every row of the AI draft against the text and changed it where I disagreed", "yes / no"),
    ("Before signing I did not open Task2/out, Task2/llm or the Task 2 view of the web app", "yes / no"),
]


def parse_response(raw: str) -> list[dict]:
    recs = []
    # Read one JSON object per line. Skip fences and allow a comma after the closing brace.
    # 每行读取一个 JSON 对象。跳过代码块围栏，允许右花括号后带逗号。
    for line in raw.splitlines():
        line = line.strip().rstrip(",")
        if not line.startswith("{"):
            continue
        recs.append(json.loads(line))
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help='e.g. "Codex (OpenAI GPT-6), 2026-12-14"')
    ap.add_argument("--response", default=str(DRAFT_DIR / "response.txt"))
    args = ap.parse_args()

    raw_path = Path(args.response)
    raw = raw_path.read_text(encoding="utf-8")
    recs = parse_response(raw)
    held = [t for t, p in split().items() if p == "heldout"]
    # Match by text_id even if the reply is in a different order. Reject duplicates before
    # checking the two sets, since a set alone would hide a repeated id.
    # 按 text_id 对齐回复和工作表，允许顺序不同。先检查重复编号，再比较两个编号集合，避免集合去重掩盖重复行。
    by_id = {}
    for r in recs:
        tid = str(r.get("text_id", "")).strip()
        if tid in by_id:
            sys.exit(f"{tid} appears twice in the response")
        by_id[tid] = {k: str(r.get(k) or "").strip() for k in FIELDS}
    missing, extra = sorted(set(held) - set(by_id)), sorted(set(by_id) - set(held))
    if missing or extra:
        sys.exit(f"the response must hold the {len(held)} held-out texts; missing {missing}, not held out {extra}")

    wb = load_workbook(SHEET)
    ws = wb["heldout"]
    head = [c.value for c in ws[1]]
    # Excel numbers columns from 1. A single note or review mark also counts as existing work.
    # Excel 列号从 1 开始。即使只填过一条备注或复核标记，也要保留已有工作。
    col = {h: i + 1 for i, h in enumerate(head)}
    if any(ws.cell(r, c).value not in (None, "") for r in range(2, ws.max_row + 1) for c in range(col["components"], col["checked"] + 1)):
        sys.exit(f"{SHEET} already has labels; not overwritten")

    # Prefix notes only in the working sheet. The protected copy keeps the original note for comparison.
    # 仅在工作表 heldout 中给备注加 AI 前缀，受保护的副本保留原始备注，供复核时对照。
    for r in range(2, ws.max_row + 1):
        tid = ws.cell(r, col["text_id"]).value
        if tid in by_id:
            for k in FIELDS:
                v = by_id[tid][k]
                ws.cell(r, col[k]).value = (f"AI: {v}" if k == "note" and v else v) or None

    if "ai_draft" in wb.sheetnames:
        del wb["ai_draft"]
    ad = wb.create_sheet("ai_draft")
    ad.append(["text_id"] + FIELDS)
    for tid in held:
        ad.append([tid] + [by_id[tid][k] for k in FIELDS])
    for c in ad[1]:
        c.font = Font(bold=True)
    ad.sheet_properties.tabColor = "BFBFBF"
    ad.protection.sheet = True  # read only in Excel (no password): the unchanged draft

    # Only the drafting model is known at import. The reviewer fills in the other fields after review.
    # 导入时只填已知的起草模型，其余字段等逐行复核后再填。
    so = wb["sign_off"]
    so.delete_rows(1, so.max_row)
    for i, (a, b) in enumerate(SIGN_OFF, start=1):
        so.cell(i, 1).value = a
        so.cell(i, 2).value = args.model if b is None else (b or None)
    so.column_dimensions["A"].width = 84
    so.column_dimensions["B"].width = 40
    yellow = PatternFill("solid", fgColor="FFF2CC")
    for i in (1, 2, 4, 5):
        so.cell(i, 2).fill = yellow
    wb.save(SHEET)

    # Save the parsed rows in split.csv order. Hash the raw reply and the parsed file separately:
    # formatting changes can affect the first digest even when the extracted fields stay the same.
    # 按 split.csv 的顺序保存解析结果。原始回复和解析文件分别计算哈希，即使字段相同，排版变化也可能改变原始回复的哈希。
    draft = [{"text_id": t, **by_id[t]} for t in held]
    dpath = DRAFT_DIR / "draft.jsonl"
    dpath.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in draft), encoding="utf-8", newline="\n")
    meta = {"model": args.model, "imported": date.today().isoformat(), "response_file": raw_path.name,
            "response_sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest(),
            "draft_sha256": hashlib.sha256(dpath.read_bytes()).hexdigest(), "texts": len(draft)}
    (DRAFT_DIR / "draft_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"imported {len(draft)} rows into {SHEET.name}; draft kept in {DRAFT_DIR.name}/{dpath.name}")
    print("Next, have Codex review each row against the text and guide, enter 'Codex' in 'checked' "
          "for each reviewed row, complete sign_off and run eval/check_gold.py.")


if __name__ == "__main__":
    main()
