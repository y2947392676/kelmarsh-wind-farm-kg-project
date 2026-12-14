"""Step 3: check the raw LLM output (llm/raw/claude_outputs.jsonl) and keep only valid items.

Checks, item by item: JSON format and keys, allowed component ids and condition types, every span
present in the text, relations only between items of the same text and only of the kind allowed for
that text. Invalid items are written to out/llm_rejected.csv with the reason; uncertain items
(id "?") stay in the output as unresolved and are listed in out/uncertain.csv for both methods.
The raw file is never changed.

Writes out/llm_validated.jsonl and prints the score on the development labels.

第 3 步：检查 LLM 的原始输出（llm/raw/claude_outputs.jsonl），只保留合格的条目。

逐条检查：JSON 格式和字段名；部件编号和状态类型必须在目录中；每个原文片段（span）必须确实出现在文本里；
关系只能连接同一条文本中的条目，而且只能是该类文本允许的关系。不合格的条目连同原因写入
out/llm_rejected.csv；不确定的条目（编号 "?"）作为“未解析”保留在输出中，并和基线的不确定条目一起列在
out/uncertain.csv。原始文件从不修改。

输出 out/llm_validated.jsonl，并打印在开发集标注上的分数。

Why this step exists: the LLM was run once in a chat session (see Task2/README.md and the report,
Section 12), so its answers cannot be trusted blindly. Every item must pass the same rules that the
baseline output and the reference labels pass (t2common.validate), so the three are compared on equal
terms and nothing the text does not support can enter the graph.
为什么需要这一步：LLM 是在一次对话中运行的（见 Task2/README.md 和报告第 12 节），它的回答不能直接相信。
每个条目都必须通过与基线输出、参考标注相同的规则（t2common.validate），三者才能在同样的条件下比较，
原文不支持的内容也就无法进入图谱。
"""
from __future__ import annotations

import csv
import json

# Shared helpers (t2common.py): folder paths, the catalogues, JSONL reading/writing, the checker
# (validate) and the scorer (score). The same code is used by the baseline and by 04_score.py.
# 共用工具（t2common.py）：文件夹路径、两张目录、JSONL 读写、检查函数（validate）和评分函数（score）。
# 基线和 04_score.py 用的也是同一份代码。
from t2common import (EVAL, LLM, OUT, UNRESOLVED, catalogue, condition_types, dump_jsonl, load_jsonl,
                      parse_row, read_csv, score, texts, validate)

# The exact set of keys that each LLM record must have (the output format written in llm/prompt.md).
# 每条 LLM 记录必须恰好具有的字段（llm/prompt.md 中规定的输出格式）。
KEYS = {"text_id", "components", "conditions", "has_condition", "measures_on", "measured_by", "notes"}


# clean(raw record, its text, component catalogue, condition types, list of rejections) -> clean record
# The record is rebuilt item by item. An item is accepted only if adding it to the items accepted so
# far creates no new problem; otherwise it is dropped and the reason is added to `rejected`.
# Checking one item at a time means one bad item does not throw away the good items next to it, and
# the reason names exactly which item failed.
# clean(原始记录, 对应文本, 部件目录, 状态类型, 拒绝列表) -> 清理后的记录
# 记录逐条重建。只有当某个条目加入已接受的条目后不产生新问题时，才接受它；否则丢弃，并把原因加入 rejected。
# 每次只检查一个条目，一个错误条目不会连累旁边正确的条目，拒绝原因也能准确指出是哪一条出错。
def clean(raw: dict, text: dict, cat, conds, rejected: list) -> dict:
    tid = raw.get("text_id")
    # start from an empty record; accepted items are appended below
    # 从空记录开始，下面逐个追加被接受的条目
    rec = {"text_id": tid, "components": [], "conditions": [], "has_condition": [], "measures_on": [],
           "measured_by": [], "notes": raw.get("notes", "")}
    # a missing or extra key is reported, but the items that are present are still checked
    # 缺少或多出字段会被记录，但已有的条目仍然继续检查
    if set(raw) != KEYS:
        rejected.append((tid, "record", json.dumps(raw)[:80], f"keys differ: {sorted(set(raw) ^ KEYS)}"))
    # check each item alone, with only the items accepted so far as context
    # 每个条目单独检查，上下文只包括目前已接受的条目
    # Entities first (components and conditions), because relations may only refer to entities that
    # were accepted. "trial" is the record with the one new item added; the new problems are those
    # that validate() reports for the trial but not for the record without it.
    # 先检查实体（部件和状态），因为关系只能引用已被接受的实体。trial 是加入这一个新条目后的记录；
    # 新问题就是 validate() 对 trial 报告、而对未加入时的记录不报告的那些问题。
    for key in ("components", "conditions"):
        for it in raw.get(key, []):
            trial = {**rec, key: rec[key] + [it]}
            probs = [p for p in validate(trial, text, cat, conds) if p not in validate(rec, text, cat, conds)]
            if not isinstance(it.get("spans"), list) or probs:
                rejected.append((tid, key, json.dumps(it), "; ".join(probs) or "spans is not a list"))
            else:
                rec[key].append(it)
    # Then the relations. HAS_CONDITION items are pairs [component, condition] in JSON and are kept as
    # tuples inside Python so they can be compared and put into sets; MEASURES_ON / MEASURED_BY are
    # single component ids (the subject is the signal of this text).
    # 然后检查关系。HAS_CONDITION 在 JSON 中是 [部件, 状态] 二元组，在 Python 内部存为 tuple，便于比较和放入集合；
    # MEASURES_ON / MEASURED_BY 是单个部件编号（主语就是本条文本对应的信号）。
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
    # The raw output is read only; it is one of the frozen files (eval/frozen_outputs.sha256).
    # 原始输出只读不写；它是冻结文件之一（eval/frozen_outputs.sha256）。
    raw = load_jsonl(LLM / "raw" / "claude_outputs.jsonl")
    # a text with no output at all is recorded as a rejection, so a gap is visible, not silent
    # 完全没有输出的文本也记为一条拒绝，使缺漏可见而不是被悄悄忽略
    missing = sorted(set(txt) - set(raw))
    rejected = [(t, "record", "", "no output for this text") for t in missing]
    recs = [clean(raw[t], txt[t], cat, conds, rejected) for t in txt if t in raw]
    # tuples become lists again for JSON
    # 写 JSON 前把 tuple 转回 list
    dump_jsonl(OUT / "llm_validated.jsonl", [{**r, "has_condition": [list(x) for x in r["has_condition"]]} for r in recs])
    with open(OUT / "llm_rejected.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["text_id", "field", "item", "reason"]); w.writerows(rejected)

    # out/uncertain.csv: every component that a method left unresolved (id "?"), for both methods,
    # with the LLM's note. These are names such as "Battery" that could be the pitch battery or the
    # UPS battery; they enter the graph as a Mention without REFERS_TO (see 05_integrate.py).
    # out/uncertain.csv：两种方法中所有未解析的部件（编号 "?"），附上 LLM 的说明。例如 "Battery" 既可能是
    # 变桨电池也可能是 UPS 电池；它们进入图谱时是没有 REFERS_TO 的 Mention（见 05_integrate.py）。
    base = load_jsonl(OUT / "baseline_raw.jsonl")
    with open(OUT / "uncertain.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["method", "text_id", "spans", "note"])
        for name, rs in (("llm", {r["text_id"]: r for r in recs}), ("baseline", base)):
            for tid, r in rs.items():
                for c in r["components"]:
                    if c["id"] == UNRESOLVED:
                        w.writerow([name, tid, "|".join(c["spans"]), r.get("notes", "")])

    # Score on the development labels only, as a quick check while developing. These labels were
    # written by the same model, so this number is not evidence; the evidence is the held-out score
    # of 04_score.py.
    # 只在开发集标注上评分，作为开发时的快速检查。这些标注是同一个模型写的，所以这个数字不算证据；
    # 证据是 04_score.py 在留出样本上的分数。
    dev_gold = {r["text_id"]: parse_row(r) for r in read_csv(EVAL / "dev_labels.csv")}
    s = score(dev_gold, {r["text_id"]: r for r in recs}, txt)
    print(f"{len(recs)} texts checked, {len(rejected)} items rejected")
    print("development labels:", {k: v["f1"] for k, v in s["entities"].items()},
          "relations F1", s["relations"]["all"]["f1"], "matching", s["matching"])


if __name__ == "__main__":
    main()
