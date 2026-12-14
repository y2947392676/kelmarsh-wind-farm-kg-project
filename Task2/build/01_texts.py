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

第 1 步：收集 Task 2 的文本，并把它们分成开发集和留出集。

文本（118 条短文本，与已批准的 proposal 一致）：
  * 58 条告警原文：Kelmarsh 1 和 6 号风机 2021 年出现过的每个不同 Stop/Warning 代码的 Message 字段。
    它们从 Task 1 图谱的 EventCode 节点读取；这些节点已经记录了该代码第一次出现的源文件和行号，
    所以这一步不需要原始数据。
  * 60 个信号名：Kelmarsh_WT_dataSignalMapping.csv（Zenodo 记录 16807551，CC BY 4.0）的每一行给出同一个
    信号的两个名字：Greenbyte 标题和厂家标题。两个名字合成一条文本，因为厂家标题常常是缩写，只有结合
    Greenbyte 标题才能看懂。

划分：每类文本中符合条件的 60% 留作最终评估（随机种子 42）。Task 1 已经人工关联过的 13 个信号
（data/manual_signal_component.csv）不参与抽样：它们的答案在 Task 2 之前就写好了，所以留在开发集。

输出 data/texts.csv 和 eval/split.csv。
"""
from __future__ import annotations

import csv
import gzip
import random
import sys
from pathlib import Path

# Paths. T2 is the Task2/ folder (this file is Task2/build/01_texts.py, so parents[1] is Task2/).
# KG is the Task 1 course project next to it, whose built graph (output/nodes.csv.gz) is read here.
# 路径。T2 是 Task2/ 文件夹（本文件在 Task2/build/01_texts.py，所以 parents[1] 就是 Task2/）。
# KG 是旁边的 Task 1 课程项目，这里读取它已构建好的图谱（output/nodes.csv.gz）。
T2 = Path(__file__).resolve().parents[1]
KG = T2.parent / "Task1" / "kelmarsh_kg"
# The signal mapping table is copied into Task2/data/source/ so that Task 2 runs without the raw zip.
# 信号映射表已复制到 Task2/data/source/，因此 Task 2 不需要原始压缩包也能运行。
SIGNAL_MAP = T2 / "data" / "source" / "Kelmarsh_WT_dataSignalMapping.csv"
# Fixed random seed and held-out share: with the same seed the split is the same on every run, so
# anyone can check that the held-out texts were not picked by hand.
# 固定的随机种子和留出比例：种子相同，每次运行得到的划分都相同，任何人都可以核对留出样本不是人工挑选的。
SEED = 42
HELD_OUT_SHARE = 0.6


# event_codes() -> one text per alarm code.
# The Task 1 graph has one EventCode node per distinct code, with its message and the file/line of
# the first Status row that has this code. text_id is "msg:<code>" (for example msg:1050), which is
# the id used everywhere in Task 2 (labels, scores, RDF). subject_id is the Task 1 node id
# ("code:1050"), so the extracted facts can later be attached to the existing node.
# event_codes() -> 每个告警代码一条文本。
# Task 1 图谱中每个不同的代码有一个 EventCode 节点，带有它的说明文字，以及该代码第一次出现的 Status 行
# 所在的文件和行号。text_id 为 "msg:<代码>"（例如 msg:1050），Task 2 中的标注、评分和 RDF 都用这个编号。
# subject_id 是 Task 1 的节点编号（"code:1050"），之后抽取出的事实就挂在这个已有节点上。
def event_codes() -> list[dict]:
    with gzip.open(KG / "output" / "nodes.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["type"] == "EventCode"]
    out = []
    for r in rows:
        # codes are stored as numbers in the CSV ("1050.0"); turn them back into "1050"
        # CSV 中代码以数字形式保存（"1050.0"），这里转回 "1050"
        code = str(int(float(r["code"])))
        out.append({"text_id": f"msg:{code}", "kind": "message", "subject_id": r["id"],
                    "text": r["message"], "text_2": "",
                    "source_file": r["source_file"], "source_line": r["source_line"]})
    # sort by the numeric code, so texts.csv has a stable, readable order (20, 25, ..., 10000)
    # 按代码数值排序，使 texts.csv 的顺序固定、便于阅读（20、25……10000）
    return sorted(out, key=lambda r: int(r["text_id"].split(":")[1]))


def task1_signal_titles() -> set[str]:
    """Greenbyte titles of the 13 Task 1 signals (SCADA column name without the unit).

    Task 1 的 13 个信号的 Greenbyte 标题（即 SCADA 列名去掉单位部分）。
    """
    # A SCADA column looks like "Drive train acceleration (mm/ss)"; rsplit(" (", 1) removes the unit,
    # leaving the title as it appears in the mapping table.
    # SCADA 列名形如 "Drive train acceleration (mm/ss)"；rsplit(" (", 1) 去掉单位，得到与映射表一致的标题。
    with open(KG / "data" / "manual_signal_component.csv", encoding="utf-8", newline="") as fh:
        return {r["scada_column"].rsplit(" (", 1)[0].strip() for r in csv.DictReader(fh)}


# signals() -> one text per row of the signal mapping table (60 rows).
# text is the Greenbyte title, text_2 the manufacturer title; both are shown to the methods and to
# the annotator together. source_line is the line number in the CSV file (the header is line 1),
# so every signal text can be traced back to its row.
# signals() -> 信号映射表每行一条文本（共 60 行）。
# text 是 Greenbyte 标题，text_2 是厂家标题；方法和标注时两者一起给出。source_line 是 CSV 文件中的行号
# （表头是第 1 行），每条信号文本都能追溯到原始行。
def signals() -> list[dict]:
    out = []
    with open(SIGNAL_MAP, encoding="utf-8", newline="") as fh:
        for line, r in enumerate(csv.DictReader(fh), start=2):     # line 1 is the header / 第 1 行是表头
            out.append({"text_id": f"sig:{r['Greenbyte Signal ID']}", "kind": "signal",
                        "subject_id": f"gbsignal:{r['Greenbyte Signal ID']}",
                        "text": r["Greenbyte Title"].strip(), "text_2": r["Manufacturer Title"].strip(),
                        "unit": r["Unit"].strip(),
                        "source_file": SIGNAL_MAP.name, "source_line": str(line)})
    return out


def main() -> None:
    msgs, sigs = event_codes(), signals()
    # The proposal planned 58 messages and 60 signal names; stop at once if the inputs differ,
    # instead of silently writing a different text set.
    # proposal 计划的是 58 条告警原文和 60 个信号名；输入不一致就立即停止，而不是悄悄写出另一套文本。
    if len(msgs) != 58 or len(sigs) != 60:
        sys.exit(f"expected 58 messages and 60 signals, found {len(msgs)} and {len(sigs)}")

    # Mark the 13 signals that Task 1 already linked to a component by hand. They must all be found
    # in the mapping table; otherwise a title was spelled differently and the split would be wrong.
    # 标出 Task 1 已人工关联到部件的 13 个信号。它们必须全部能在映射表中找到；否则说明某个标题拼写不一致，
    # 划分就会出错。
    t1 = task1_signal_titles()
    for s in sigs:
        s["task1_signal"] = "yes" if s["text"] in t1 else "no"
    for m in msgs:
        m["task1_signal"] = ""; m["unit"] = ""   # messages have no unit and no Task 1 link / 告警原文没有单位，也没有 Task 1 关联
    found = {s["text"] for s in sigs if s["task1_signal"] == "yes"}
    if found != t1:
        sys.exit(f"Task 1 signals not found in the mapping: {sorted(t1 - found)}")

    # Write all 118 texts. These columns are the input of every later step (baseline, LLM, labels).
    # 写出全部 118 条文本。这些列是后续每一步（基线、LLM、标注）的输入。
    texts = msgs + sigs
    cols = ["text_id", "kind", "subject_id", "text", "text_2", "unit", "task1_signal", "source_file", "source_line"]
    with open(T2 / "data" / "texts.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader(); w.writerows(texts)

    # The split. For each kind separately (messages, signals), draw 60% of the eligible texts with
    # the fixed seed. Three parts result:
    #   heldout   - used only for the final scores (35 messages + 28 signals = 63 texts)
    #   dev       - used to write and try the methods
    #   dev_task1 - the 13 Task 1 signals, kept in development because their answers were known
    # 划分。对每类文本（告警原文、信号名）分别用固定种子抽取符合条件的 60%。结果分三部分：
    #   heldout   - 只用于最终评分（35 条告警原文 + 28 个信号名 = 63 条）
    #   dev       - 用来编写和试运行方法
    #   dev_task1 - Task 1 的 13 个信号，因为答案已知，放在开发集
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

    # Print the size of each (kind, part) group so the run can be checked at a glance.
    # 打印每个（类型, 部分）组合的数量，便于一眼核对运行结果。
    counts = {}
    for t in texts:
        counts[(t["kind"], split[t["text_id"]])] = counts.get((t["kind"], split[t["text_id"]]), 0) + 1
    print(f"{len(texts)} texts written; split (seed {SEED}):", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
