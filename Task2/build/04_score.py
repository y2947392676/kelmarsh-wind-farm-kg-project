"""Score the baseline and the LLM method against the reference labels.

Codex drafted the held-out labels and reviewed them in a second pass in the same conversation.

    python 04_score.py          # held-out evaluation: needs eval/gold_heldout.jsonl (check_gold.py --export)
    python 04_score.py --dev    # trial run on the development labels (written by Claude; not evidence)

Before scoring the held-out sample the script checks eval/frozen_outputs.sha256, so the methods and
their outputs are the ones recorded before the labels were written. The scoring rules are those of
eval/annotation_guide.md section 5 (t2common.score); both methods are scored on the same texts.

Output (held-out): eval/results/scores.json, scores.md, errors.csv
Output (--dev):    out/dev_scores/ (same files)

第 4 步：用参考标注给基线和 LLM 方法评分。

留出样本的参考标注由 Codex 起草，并在同一次对话中逐行复核了一遍。

    python 04_score.py          # 留出样本评估：需要 eval/gold_heldout.jsonl（由 check_gold.py --export 生成）
    python 04_score.py --dev    # 在开发集标注上试运行（开发集标注由 Claude 写，不算证据）

给留出样本评分之前，脚本先核对 eval/frozen_outputs.sha256，确认方法和它们的输出就是写标注之前记录下来的
那一版。评分规则见 eval/annotation_guide.md 第 5 节（实现为 t2common.score）；两种方法在同一批文本上评分。

输出（留出样本）：eval/results/scores.json、scores.md、errors.csv
输出（--dev）：  out/dev_scores/（同样的文件）

What the numbers mean: correct / incorrect / missed are counted per item; precision = correct /
(correct + incorrect), recall = correct / (correct + missed), F1 is their harmonic mean. Entities
are components and conditions, relations are HAS_CONDITION, MENTIONS, INDICATES, MEASURES_ON and
MEASURED_BY. "matching" counts how many reference components got the right catalogue id.
数字的含义：正确 / 错误 / 漏掉按条目计数；精确率 = 正确 / (正确 + 错误)，召回率 = 正确 / (正确 + 漏掉)，
F1 是两者的调和平均。实体指部件和状态，关系指 HAS_CONDITION、MENTIONS、INDICATES、MEASURES_ON 和
MEASURED_BY。"matching" 统计有多少参考部件被对齐到了正确的目录编号。
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from pathlib import Path

from t2common import EVAL, OUT, T2, load_jsonl, parse_row, read_csv, score, split, texts

# The two methods and the file each one wrote: the baseline output of 02_baseline.py and the checked
# LLM output of 03_llm.py. Both files are frozen (their hashes are in eval/frozen_outputs.sha256).
# 两种方法及各自的输出文件：02_baseline.py 写的基线输出，和 03_llm.py 检查后的 LLM 输出。
# 两个文件都已冻结（哈希记录在 eval/frozen_outputs.sha256）。
METHODS = {"baseline": OUT / "baseline_raw.jsonl", "llm": OUT / "llm_validated.jsonl"}
# Bootstrap settings: 2000 resamples with a fixed seed, so the intervals are the same on every run.
# bootstrap 设置：2000 次重抽样、固定种子，每次运行得到的区间都相同。
N_BOOT, SEED = 2000, 42


# check_frozen() -> names of frozen files whose SHA-256 no longer matches.
# eval/frozen_outputs.sha256 was written on 2026-12-01, before any held-out label existed. It lists
# the texts, the split, the two catalogues, the baseline code (02_baseline.py, t2common.py), the LLM
# prompt, the raw LLM output and both method outputs. If any of them changed afterwards, the methods
# could have been tuned on the held-out labels, so the score is refused (see main()).
# The file has the format of `sha256sum`: "<digest>  <path>", lines starting with # are comments.
# check_frozen() -> SHA-256 已不匹配的冻结文件名列表。
# eval/frozen_outputs.sha256 写于 2026-12-01，当时还没有任何留出样本标注。它列出了文本、划分、两张目录、
# 基线代码（02_baseline.py、t2common.py）、LLM 提示词、LLM 原始输出和两种方法的输出。如果其中任何一个
# 之后被改过，方法就可能是对着留出标注调过的，因此拒绝评分（见 main()）。
# 文件格式与 sha256sum 相同："<摘要>  <路径>"，以 # 开头的行是注释。
def check_frozen() -> list[str]:
    bad = []
    for line in (EVAL / "frozen_outputs.sha256").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        digest, name = line.split(maxsplit=1)
        name = name.lstrip("*")   # sha256sum marks binary mode with "*" / sha256sum 用 "*" 表示二进制模式
        if hashlib.sha256((T2 / name).read_bytes()).hexdigest() != digest:
            bad.append(name)
    return bad


# the overall F1 of "entities" or "relations" in a score() result
# 从 score() 结果中取 "entities" 或 "relations" 的总 F1
def _f1(s: dict, part: str) -> float:
    return s[part]["all"]["f1"]


def bootstrap(gold: dict, pred: dict, txt: dict) -> dict:
    """95% interval of entity and relation F1, resampling texts with replacement (fixed seed).

    实体 F1 和关系 F1 的 95% 区间：对文本有放回地重抽样（固定种子）。

    Why: 63 texts is a small sample, so one F1 value alone hides how much it could move. Each round
    draws 63 texts with replacement (some twice, some not at all), scores them, and keeps the F1.
    The 2.5% and 97.5% points of the 2000 values give the interval shown in the report.
    原因：63 条文本是小样本，单个 F1 看不出它可能波动多大。每一轮有放回地抽 63 条文本（有的抽到两次，
    有的一次也没抽到），评分并记下 F1。2000 个值的 2.5% 和 97.5% 分位点就是报告里给出的区间。
    """
    ids = sorted(gold)
    rng = random.Random(SEED)
    ent, rel = [], []
    for _ in range(N_BOOT):
        sample = [rng.choice(ids) for _ in ids]
        g = {f"{t}#{i}": {**gold[t], "text_id": t} for i, t in enumerate(sample)}
        # score() is keyed by text id; give each draw its own key but keep the original text
        # score() 以文本编号为键；给每次抽取一个自己的键（如 msg:1050#3），但对应的仍是原来的文本和预测
        s = score(g, {k: pred.get(k.split("#")[0]) for k in g},
                  {k: txt[k.split("#")[0]] for k in g})
        ent.append(_f1(s, "entities")); rel.append(_f1(s, "relations"))
    # the 2.5% and 97.5% points of the sorted values, rounded to 3 decimals as in the report
    # 排序后取 2.5% 和 97.5% 分位点，按报告的写法保留 3 位小数
    q = lambda xs: [round(sorted(xs)[int(0.025 * N_BOOT)], 3), round(sorted(xs)[int(0.975 * N_BOOT) - 1], 3)]
    return {"entities_f1_95": q(ent), "relations_f1_95": q(rel)}


# table(rows, header) -> a Markdown table, used for scores.md
# table(行, 表头) -> Markdown 表格，用于 scores.md
def table(rows: list[list], head: list[str]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def main():
    dev = "--dev" in sys.argv
    txt, sp = texts(), split()
    if dev:
        # Trial mode: score against the development labels. Claude wrote these labels while building
        # the methods, so the result only shows that the scoring code runs.
        # 试运行模式：用开发集标注评分。开发集标注是 Claude 在编写方法时写的，结果只说明评分代码能运行。
        gold = {r["text_id"]: parse_row(r) for r in read_csv(EVAL / "dev_labels.csv")}
        res_dir = OUT / "dev_scores"
        title = "Development labels (written by Claude; NOT evidence, trial run of the scoring only)"
    else:
        # Held-out mode. Three guards run before any number is computed:
        #   1. the reference file exists (exported by eval/check_gold.py after its checks passed);
        #   2. the frozen files are unchanged (check_frozen);
        #   3. the reference holds exactly the 63 held-out texts of eval/split.csv, no more, no fewer.
        # 留出样本模式。计算任何数字之前先做三项检查：
        #   1. 参考标注文件存在（由 eval/check_gold.py 检查通过后导出）；
        #   2. 冻结文件没有被改动（check_frozen）；
        #   3. 参考标注恰好包含 eval/split.csv 中的 63 条留出文本，不多也不少。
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
        # The title records who drafted and who checked the reference, taken from the sign-off that
        # check_gold.py copied into every exported row. It is printed at the top of every result file,
        # so the scores always travel with this information.
        # 标题记录参考标注由谁起草、由谁核对，取自 check_gold.py 写入每一行的签字信息。每个结果文件开头
        # 都印有这个标题，分数和这条说明始终在一起。
        signed = next(iter(gold.values())).get("_signed", {})
        title = (f"Held-out sample, {len(gold)} texts; reference drafted by {signed.get('drafted_by')}, "
                 f"checked row by row by {signed.get('checked_by')} ({signed.get('date')}; "
                 f"{signed.get('rows_changed_from_draft')} rows changed from the draft)")
    res_dir.mkdir(parents=True, exist_ok=True)

    # Score each method: on all texts, then separately on messages and on signal names, plus the
    # bootstrap intervals. full["details"] lists every single error (what went wrong and the item),
    # which becomes errors.csv for the error analysis in Section 8 of the report.
    # 给每种方法评分：先对全部文本，再分别对告警原文和信号名，另加 bootstrap 区间。full["details"] 列出每一个
    # 错误（错在哪里、是哪个条目），它就是报告第 8 节错误分析所用的 errors.csv。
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
    # 固定顺序（关系来自集合，集合的顺序每次运行都可能不同）：方法、文本、错误类型、条目。
    # Without this sort errors.csv would differ byte by byte between runs with the same content.
    # 不排序的话，内容相同的 errors.csv 在不同运行之间字节也会不同。
    pos = {t: i for i, t in enumerate(gold)}
    err_rows.sort(key=lambda r: (list(METHODS).index(r["method"]), pos[r["text_id"]], r["error"], r["item"]))
    (res_dir / "scores.json").write_text(json.dumps({"title": title, "methods": results}, indent=2), encoding="utf-8")
    with open(res_dir / "errors.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["method", "text_id", "kind", "error", "item", "text"])
        w.writeheader(); w.writerows(err_rows)

    # scores.md: the same numbers as readable tables (all texts, by kind, bootstrap, matching).
    # Report Table 4 and the web evaluation page are taken from these files.
    # scores.md：同样的数字写成易读的表格（全部文本、按文本类型、bootstrap、对齐）。
    # 报告表 4 和网页评估页的数字都来自这些文件。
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

    # short summary on the console / 在控制台打印简短摘要
    for m, r in results.items():
        print(m, "entities F1", r["entities"]["all"]["f1"], r["bootstrap"]["entities_f1_95"],
              "| relations F1", r["relations"]["all"]["f1"], r["bootstrap"]["relations_f1_95"])
    print("wrote", res_dir)


if __name__ == "__main__":
    main()
