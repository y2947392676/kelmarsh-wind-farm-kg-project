"""Write the empty labelling sheet eval/gold_heldout.xlsx for the 63 held-out texts.

Run once before labelling. It refuses to overwrite a sheet that already has labels.
"""
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build"))
from t2common import EVAL, catalogue, condition_types, split, texts  # noqa: E402

PATH = EVAL / "gold_heldout.xlsx"
# A–E contain the source text and unit. F–J hold labels, K the note and L the review mark.
# A–E 列存放编号、类别、原文和单位，F–J 列为标注，K 列为备注，L 列为复核标记。
COLS = ["text_id", "kind", "text", "text_2", "unit", "components", "conditions", "has_condition",
        "measures_on", "measured_by", "note", "checked"]
NOT_USED = {"message": {"measures_on", "measured_by"}, "signal": {"conditions", "has_condition"}}


def main():
    # Check F–L before rebuilding the template. Even a partially reviewed row must survive a rerun.
    # 重建模板前检查 F–L 列，防止重复运行时覆盖尚未完成的标注或复核记录。
    if PATH.exists():
        ws = load_workbook(PATH)["heldout"]
        if any(ws.cell(r, c).value for r in range(2, ws.max_row + 1) for c in range(6, 13)):
            sys.exit(f"{PATH} already has labels; not overwritten")
    txt, sp = texts(), split()
    rows = [txt[t] for t in txt if sp[t] == "heldout"]
    wb = Workbook()
    ws = wb.active; ws.title = "heldout"
    ws.append(COLS)
    grey = PatternFill("solid", fgColor="D9D9D9")
    for r in rows:
        ws.append([r["text_id"], r["kind"], r["text"], r["text_2"], r["unit"]] + [""] * 7)
        # Grey cells show which relations do not apply to this kind of text. check_gold.py enforces the rules.
        # 灰色提示该类文本不适用的字段，实际规则由 check_gold.py 检查。
        for c in NOT_USED[r["kind"]]:
            ws.cell(ws.max_row, COLS.index(c) + 1).fill = grey
    for i, w in enumerate([11, 8, 34, 40, 7, 46, 34, 34, 26, 22, 24, 8], start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    for c in ws[1]:
        c.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    # Keep the header and source columns visible when scrolling through long labels.
    # 滚动查看较长的标注时，保留表头及左侧的原文列。
    ws.freeze_panes = "F2"

    # Copy the same catalogues used by the validator, including aliases and parent components.
    # 把校验程序使用的两张目录表放入工作簿，便于对照别名、上级部件和状态类型。
    cs = wb.create_sheet("components")
    cat = catalogue()
    keys = ["component_id", "name", "aliases", "part_of", "category", "note"]
    cs.append(keys)
    for v in cat.values():
        cs.append([v[k] for k in keys])
    ks = wb.create_sheet("conditions")
    cond = condition_types()
    keys = ["condition_type", "class", "meaning", "cue_words"]
    ks.append(keys)
    for v in cond.values():
        ks.append([v[k] for k in keys])
    for sh, widths in ((cs, [24, 32, 44, 22, 10, 60]), (ks, [22, 12, 60, 50])):
        for i, w in enumerate(widths, start=1):
            sh.column_dimensions[sh.cell(1, i).column_letter].width = w
        for c in sh[1]:
            c.font = Font(bold=True)
    sg = wb.create_sheet("sign_off")
    # import_ai_draft.py replaces these placeholders with the full sign-off form for Codex's second pass.
    # 导入草稿时，import_ai_draft.py 会把占位字段替换成供 Codex 二次复核填写的完整签署表。
    sg.append(["AI reviewer", ""]); sg.append(["Date finished (YYYY-MM-DD)", ""])
    sg.append(["I reviewed the draft without looking at any method output", "yes / no"])
    sg.column_dimensions["A"].width = 62; sg.column_dimensions["B"].width = 24
    wb.save(PATH)
    print(f"wrote {PATH} with {len(rows)} rows")


if __name__ == "__main__":
    main()
