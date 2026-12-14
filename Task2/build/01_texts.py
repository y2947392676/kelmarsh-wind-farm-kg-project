"""Step 1: collect the Task 2 texts and split them into a development part and a held-out part.

Texts (118 short passages, as planned in the approved proposal):
  * 58 alarm messages: the Message field of every distinct Stop/Warning code of Kelmarsh 1 and 6 in
    2021. They are read from the EventCode nodes of the Task 1 graph, which already keep the source
    file and line of the first row with that code, so no raw data are needed here.
  * 60 signal names: each row of Kelmarsh_WT_dataSignalMapping.csv (Zenodo record 16807551, CC BY 4.0)
    gives two names for one signal: the Greenbyte title and the manufacturer title. Both names are
    one passage, because the second name is often an abbreviation that only the first one explains.

Split: 60% of the eligible texts of each kind are held out for the final evaluation (seed 42). The
13 signals already linked by hand in Task 1 (data/manual_signal_component.csv) are not eligible: their
answers were written before Task 2, so they stay in the development part.

Writes data/texts.csv and eval/split.csv.
"""
from __future__ import annotations

import csv
import gzip
import random
import sys
from pathlib import Path

T2 = Path(__file__).resolve().parents[1]
KG = T2.parent / "Task1" / "kelmarsh_kg"
SIGNAL_MAP = T2 / "data" / "source" / "Kelmarsh_WT_dataSignalMapping.csv"
SEED = 42
HELD_OUT_SHARE = 0.6


def event_codes() -> list[dict]:
    with gzip.open(KG / "output" / "nodes.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["type"] == "EventCode"]
    out = []
    for r in rows:
        code = str(int(float(r["code"])))
        out.append({"text_id": f"msg:{code}", "kind": "message", "subject_id": r["id"],
                    "text": r["message"], "text_2": "",
                    "source_file": r["source_file"], "source_line": r["source_line"]})
    return sorted(out, key=lambda r: int(r["text_id"].split(":")[1]))


def task1_signal_titles() -> set[str]:
    """Greenbyte titles of the 13 Task 1 signals (SCADA column name without the unit)."""
    with open(KG / "data" / "manual_signal_component.csv", encoding="utf-8", newline="") as fh:
        return {r["scada_column"].rsplit(" (", 1)[0].strip() for r in csv.DictReader(fh)}


def signals() -> list[dict]:
    out = []
    with open(SIGNAL_MAP, encoding="utf-8", newline="") as fh:
        for line, r in enumerate(csv.DictReader(fh), start=2):     # line 1 is the header
            out.append({"text_id": f"sig:{r['Greenbyte Signal ID']}", "kind": "signal",
                        "subject_id": f"gbsignal:{r['Greenbyte Signal ID']}",
                        "text": r["Greenbyte Title"].strip(), "text_2": r["Manufacturer Title"].strip(),
                        "unit": r["Unit"].strip(),
                        "source_file": SIGNAL_MAP.name, "source_line": str(line)})
    return out


def main() -> None:
    msgs, sigs = event_codes(), signals()
    if len(msgs) != 58 or len(sigs) != 60:
        sys.exit(f"expected 58 messages and 60 signals, found {len(msgs)} and {len(sigs)}")
    t1 = task1_signal_titles()
    for s in sigs:
        s["task1_signal"] = "yes" if s["text"] in t1 else "no"
    for m in msgs:
        m["task1_signal"] = ""; m["unit"] = ""
    found = {s["text"] for s in sigs if s["task1_signal"] == "yes"}
    if found != t1:
        sys.exit(f"Task 1 signals not found in the mapping: {sorted(t1 - found)}")

    texts = msgs + sigs
    cols = ["text_id", "kind", "subject_id", "text", "text_2", "unit", "task1_signal", "source_file", "source_line"]
    with open(T2 / "data" / "texts.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader(); w.writerows(texts)

    rng = random.Random(SEED)
    split = {}
    for kind in ("message", "signal"):
        eligible = [t["text_id"] for t in texts if t["kind"] == kind and t["task1_signal"] != "yes"]
        held = set(rng.sample(eligible, round(len(eligible) * HELD_OUT_SHARE)))
        for t in texts:
            if t["kind"] == kind:
                split[t["text_id"]] = ("heldout" if t["text_id"] in held else
                                       "dev_task1" if t["task1_signal"] == "yes" else "dev")
    with open(T2 / "eval" / "split.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["text_id", "part"])
        for t in texts:
            w.writerow([t["text_id"], split[t["text_id"]]])
    counts = {}
    for t in texts:
        counts[(t["kind"], split[t["text_id"]])] = counts.get((t["kind"], split[t["text_id"]]), 0) + 1
    print(f"{len(texts)} texts written; split (seed {SEED}):", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
