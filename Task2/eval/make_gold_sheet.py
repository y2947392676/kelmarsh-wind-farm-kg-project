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
COLS = ["text_id", "kind", "text", "text_2", "unit", "components", "conditions", "has_condition",
        "measures_on", "measured_by", "note", "checked"]
NOT_USED = {"message": {"measures_on", "measured_by"}, "signal": {"conditions", "has_condition"}}


def main():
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
        for c in NOT_USED[r["kind"]]:
            ws.cell(ws.max_row, COLS.index(c) + 1).fill = grey
    for i, w in enumerate([11, 8, 34, 40, 7, 46, 34, 34, 26, 22, 24, 8], start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    for c in ws[1]:
        c.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "F2"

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
    sg.append(["AI reviewer", ""]); sg.append(["Date finished (YYYY-MM-DD)", ""])
    sg.append(["I reviewed the draft without looking at any method output", "yes / no"])
    sg.column_dimensions["A"].width = 62; sg.column_dimensions["B"].width = 24
    wb.save(PATH)
    print(f"wrote {PATH} with {len(rows)} rows")


if __name__ == "__main__":
    main()
