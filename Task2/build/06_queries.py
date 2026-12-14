"""Q1-Q5 before and after adding the Task 2 facts (SPARQL over the RDF graph).

    python 06_queries.py

"Before" = the Task 1 graph (Task1/kelmarsh_kg/output/rdf/kelmarsh_task1.nt.gz) as submitted.
"After"  = the same graph plus out/rdf/kelmarsh_task2.nt (written by 05_integrate.py).
One in-memory Oxigraph store: the "before" queries run on the Task 1 graph, then the Task 2 file is
loaded into the same store and the "after" queries run. The query texts are the same files, so every
difference in the results comes from the Task 2 facts alone.

Output: out/results/before_after.md and one CSV per result table in out/results/.

第 6 步：在加入 Task 2 事实之前和之后运行 Q1–Q5（在 RDF 图上执行 SPARQL）。

    python 06_queries.py

“之前” = 按提交时原样的 Task 1 图谱（Task1/kelmarsh_kg/output/rdf/kelmarsh_task1.nt.gz）。
“之后” = 同一个图谱再加上 out/rdf/kelmarsh_task2.nt（由 05_integrate.py 写出）。
只用一个内存中的 Oxigraph 存储：先在 Task 1 图谱上运行“之前”的查询，然后把 Task 2 文件载入同一个存储，再运行
“之后”的查询。查询文本是同一批文件，所以结果中的每一处差别都只来自 Task 2 的事实。

输出：out/results/before_after.md，以及 out/results/ 中每张结果表各一个 CSV。

The five questions (proposal, Section 5) / 五个问题（proposal 第 5 节）:
  Q1  gearbox measurements of a turbine on a day            风机某天的齿轮箱测量值（Task 1）
  Q2  events of an alarm code                                某告警代码的所有事件（Task 1）
  Q3  alarms and signals around one alarm                    某次告警前后的告警和信号（Task 1）
  Q4  parts and abnormal conditions named in alarm messages  告警原文提到的部件和异常状态（Task 2 新增）
  Q5  the sensors relevant to one alarm and their readings   与某次告警相关的传感器及其读数（Task 2 新增）
The query files: Task 1 ones in Task1/kelmarsh_kg/rdf/queries/, Task 2 ones in Task2/rdf/queries/
(q1_parts.rq, q4.rq, q4_components.rq, q5_signals.rq, q5_values.rq, source_ids.rq).
查询文件：Task 1 的在 Task1/kelmarsh_kg/rdf/queries/，Task 2 的在 Task2/rdf/queries/
（q1_parts.rq、q4.rq、q4_components.rq、q5_signals.rq、q5_values.rq、source_ids.rq）。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from t2common import KG, OUT, T2

# Reuse the Task 1 RDF helpers instead of copying them: the Task 1 export path and ontology, the
# function that loads a Task 1 query file with its parameters, and the converters between RDF terms
# and Python values. That way Task 1 queries here run exactly as in Task 1.
# 复用 Task 1 的 RDF 工具而不是复制一份：Task 1 导出文件路径和本体、按参数载入 Task 1 查询文件的函数，以及
# RDF 项与 Python 值之间的转换函数。这样这里运行的 Task 1 查询与 Task 1 中完全一样。
sys.path.insert(0, str(KG))
from kg_rdf import NT_EXPORT, ONTOLOGY, from_xsd_datetime, load_query as load_t1, sparql_literal, term_value  # noqa: E402

Q_DIR = T2 / "rdf" / "queries"            # Task 2 query files / Task 2 查询文件
T2_NT = OUT / "rdf" / "kelmarsh_task2.nt" # Task 2 graph written by 05_integrate.py / 05_integrate.py 写出的 Task 2 图
RES = OUT / "results"                     # all result files of this script / 本脚本的全部结果文件
# Some query files do not declare xsd:, but use xsd datatypes in their parameters; run() adds it.
# 有些查询文件没有声明 xsd: 前缀，但参数中会用到 xsd 数据类型；run() 会补上。
PREFIX_LINE = "PREFIX xsd:     <http://www.w3.org/2001/XMLSchema#>\n"

# The two example alarms of the report for Q5:
#   1050 "Drivetrain oscillations": event L842 of Kelmarsh 6 (2021-02-05 08:33:07), the Task 1 example;
#   1700 "High temp. gear bearing 1": the first Kelmarsh 6 event with that code, found in main().
# 报告中 Q5 的两个示例告警：
#   1050 "Drivetrain oscillations"（传动链振动）：Kelmarsh 6 的事件 L842（2021-02-05 08:33:07），即 Task 1 的示例；
#   1700 "High temp. gear bearing 1"（齿轮箱轴承 1 高温）：Kelmarsh 6 中该代码的第一个事件，在 main() 中查找。
EXAMPLES = {"1050": "event:Kelmarsh_6:L842", "1700": None}   # 1700: first Kelmarsh 6 event with that code


def load_t2(name: str, **params) -> str:
    """Task 2 query file with the '# parameters' VALUES line replaced (same convention as Task 1).

    读取 Task 2 查询文件，并替换标有 '# parameters' 的 VALUES 行（与 Task 1 的约定相同）。

    Every query file keeps its default parameters in one line such as
        VALUES (?selected) { ("event:Kelmarsh_6:L842") }  # parameters
    so the file runs as it is in any SPARQL tool. With keyword arguments, only that line is rewritten,
    e.g. load_t2("q5_signals", selected="event:Kelmarsh_6:L593"); the rest of the query never changes.
    每个查询文件都把默认参数写在一行里，例如
        VALUES (?selected) { ("event:Kelmarsh_6:L842") }  # parameters
    因此文件本身可以直接在任何 SPARQL 工具中运行。给出关键字参数时只改写这一行，例如
    load_t2("q5_signals", selected="event:Kelmarsh_6:L593")；查询的其余部分从不改变。
    """
    text = (Q_DIR / f"{name}.rq").read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        if params and line.rstrip().endswith("# parameters"):
            # "VALUES (?a ?b) " -> variable names ["a", "b"]; then put the new values in the same order
            # "VALUES (?a ?b) " -> 变量名 ["a", "b"]；再按同样顺序填入新值
            head = line[:line.index("{")]
            names = [t.lstrip("?") for t in head.replace("VALUES", "").replace("(", " ").replace(")", " ").split()]
            line = f"{head}{{ ({' '.join(sparql_literal(params[n]) for n in names)}) }}  # parameters"
        out.append(line)
    return "\n".join(out)


# open_store() -> an in-memory Oxigraph store with the Task 1 graph (about 3 million triples, gzip
# N-Triples) and the Task 1 ontology. This is the "before" state.
# open_store() -> 内存中的 Oxigraph 存储，载入 Task 1 图谱（约 300 万个三元组，gzip 压缩的 N-Triples）和
# Task 1 本体。这就是“之前”的状态。
def open_store():
    import gzip
    import pyoxigraph as ox
    store = ox.Store()
    with gzip.open(NT_EXPORT, "rb") as fh:
        store.bulk_load(fh, ox.RdfFormat.N_TRIPLES)
    store.bulk_load(path=str(ONTOLOGY), format=ox.RdfFormat.TURTLE)
    return store


# add_task2(store): load the Task 2 facts and the Task 2 ontology into the same store ("after").
# Nothing is removed or rewritten: Task 2 only adds triples, which is why Q1-Q3 can be compared.
# add_task2(store)：把 Task 2 的事实和 Task 2 本体载入同一个存储（“之后”）。
# 不删除也不改写任何内容：Task 2 只增加三元组，所以 Q1–Q3 可以前后比较。
def add_task2(store):
    import pyoxigraph as ox
    store.bulk_load(path=str(T2_NT), format=ox.RdfFormat.N_TRIPLES)
    store.bulk_load(path=str(T2 / "rdf" / "ontology_task2.ttl"), format=ox.RdfFormat.TURTLE)


# run(store, query) -> the SELECT result as a pandas DataFrame, one column per SELECT variable.
# RDF terms become Python values (numbers, strings, None for an unbound OPTIONAL variable), and the
# time columns become readable "YYYY-MM-DD hh:mm:ss" strings.
# run(store, 查询) -> SELECT 结果的 pandas DataFrame，每个 SELECT 变量一列。
# RDF 项转为 Python 值（数字、字符串；OPTIONAL 中未绑定的变量为 None），时间列转为易读的 "YYYY-MM-DD hh:mm:ss"。
def run(store, query: str) -> pd.DataFrame:
    if "PREFIX xsd:" not in query:
        query = PREFIX_LINE + query
    res = store.query(query)
    names = [v.value for v in res.variables]
    df = pd.DataFrame([{n: term_value(s[n]) for n in names} for s in res], columns=names)
    for c in ("time", "start", "end"):
        if c in df and len(df):
            df[c] = df[c].map(lambda x: from_xsd_datetime(x) if isinstance(x, str) else x)
    return df


# md(df) -> a Markdown table for before_after.md, at most max_rows rows (the CSV has all of them)
# md(df) -> 用于 before_after.md 的 Markdown 表格，最多 max_rows 行（完整结果在 CSV 中）
def md(df: pd.DataFrame, max_rows: int = 40) -> str:
    if not len(df):
        return "_(no rows)_"
    s = df.head(max_rows).fillna("").to_markdown(index=False)
    return s + (f"\n\n_({len(df)} rows; first {max_rows} shown, all in the CSV)_" if len(df) > max_rows else "")


def main():
    RES.mkdir(parents=True, exist_ok=True)
    store = open_store()
    # save(df, name): write df to out/results/<name>.csv and return it, so it can be used inline
    # save(df, name)：把 df 写到 out/results/<name>.csv 并返回它，便于在表达式中直接使用
    save = lambda df, name: (df.to_csv(RES / f"{name}.csv", index=False), df)[1]

    # ======== before: Task 1 graph only
    # ======== 之前：只有 Task 1 图谱
    # Find the 1700 example: the first Kelmarsh 6 event with code 1700 (Task 1 query q2 lists events
    # of a code in time order).
    # 找出 1700 的示例：Kelmarsh 6 中代码 1700 的第一个事件（Task 1 的 q2 按时间顺序列出某代码的事件）。
    ev1700 = run(store, load_t1("q2", code=1700))
    ev1700 = ev1700[ev1700["turbine"] == "Kelmarsh 6"]
    examples = {"1050": EXAMPLES["1050"], "1700": ev1700.iloc[0]["event_id"] if len(ev1700) else None}
    # Run every question once on the Task 1 graph and keep the results in B ("before"). Q4 and Q5
    # also run here: on Task 1 alone they find no component, which is the "not answerable" baseline.
    # 每个问题先在 Task 1 图谱上运行一次，结果存入 B（“之前”）。Q4 和 Q5 也在这里运行：只有 Task 1 时它们找不到
    # 任何部件，这就是“无法回答”的对照。
    B = {"q1": run(store, load_t1("q1")),
         "q2": {c: run(store, load_t1("q2", code=c)) for c in (1050, 1700)},
         "q3": run(store, load_t1("q3_window_events")),
         "q4": run(store, load_t2("q4")),
         "q5": {c: run(store, load_t2("q5_signals", selected=e)) for c, e in examples.items() if e},
         "ids": run(store, load_t2("source_ids"))}
    save(B["q1"], "q1_before")

    # ======== after: the Task 2 facts are added to the same store
    # ======== 之后：把 Task 2 的事实加入同一个存储
    add_task2(store)
    rep = ["# Q1-Q5 before and after Task 2\n",
           "Before = Task 1 graph only. After = the same store with the facts extracted from text "
           "(`out/rdf/kelmarsh_task2.nt`) added. The query files are the same before and after.\n"]
    summary = []   # one row per question for the summary table at the top / 每个问题一行，用于开头的汇总表

    # ---------------- Q1
    # Q1 asks for the gearbox measurements of Kelmarsh 6 on 2021-02-05. The Task 1 query q1.rq follows
    # only the manual MEASURES_ON links, so its answer must not change. q1_parts.rq additionally follows
    # km:partOf* (any number of PART_OF steps), so signals linked to a part of the gearbox, such as the
    # gear oil system, are found as well.
    # Q1 查询 Kelmarsh 6 在 2021-02-05 的齿轮箱测量值。Task 1 的 q1.rq 只走人工的 MEASURES_ON 关系，所以它的答案
    # 不应改变。q1_parts.rq 还沿 km:partOf*（任意多步 PART_OF）查找，因此关联到齿轮箱某个部件（例如齿轮油系统）
    # 的信号也能找到。
    q1b = B["q1"]
    q1a_direct = run(store, load_t1("q1"))
    q1a = save(run(store, load_t2("q1_parts")), "q1_after")
    rep += ["## Q1. Gearbox measurements of Kelmarsh 6 on 2021-02-05\n",
            f"- Before (Task 1 `q1.rq`, manual table): {len(q1b)} values of {q1b['signal'].nunique()} signals.",
            f"- After, the same `q1.rq`: {len(q1a_direct)} values. After, including parts of the gearbox "
            f"(`q1_parts.rq`, `km:partOf*`): {len(q1a)} values of {q1a['signal'].nunique()} signals.",
            "\nSignals and the components they are linked to (after):\n",
            md(q1a.groupby(["signal", "linked_components"]).size().reset_index(name="values")), ""]
    summary.append(["Q1", f"{len(q1b)} values, {q1b['signal'].nunique()} signals (manual links)",
                    f"{len(q1a)} values, {q1a['signal'].nunique()} signals; the gear-oil signals are now also linked "
                    "to the gear oil system, a part of the gearbox (same answer, two independent sources)"])

    # ---------------- annotations from Q4
    # ---------------- 来自 Q4 的标注
    # Q4 is run here first because Q2 and Q3 below reuse its answer: for each alarm code, the
    # components and conditions its message names.
    #   q4.rq            one row per code (58): components, conditions (abnormal only, the default
    #                    parameter), unresolved names, number of events on each turbine, source row;
    #                    path EventCode -HAS_MENTION-> Mention -REFERS_TO-> Component / Condition
    #   q4_components.rq one row per component named in a message (30): codes, conditions, events
    #   q4 with conditionClass="operational": the operational states (e.g. maintenance), used only to
    #                    describe window alarms in Q3
    # ann[code] = (components, abnormal conditions); ann_op[code] = operational conditions.
    # 这里先运行 Q4，因为下面的 Q2 和 Q3 要用到它的答案：每个告警代码的原文提到了哪些部件和状态。
    #   q4.rq            每个代码一行（58 行）：部件、状态（默认参数只取异常状态）、未解析名称、每台风机的事件数、
    #                    来源行；路径为 EventCode -HAS_MENTION-> Mention -REFERS_TO-> Component / Condition
    #   q4_components.rq 原文提到的每个部件一行（30 行）：代码、状态、事件数
    #   q4 加参数 conditionClass="operational"：运行类状态（例如维护），只用于在 Q3 中描述窗口内的告警
    # ann[代码] = (部件, 异常状态)；ann_op[代码] = 运行类状态。
    q4 = save(run(store, load_t2("q4")), "q4_codes")
    q4c = save(run(store, load_t2("q4_components")), "q4_components")
    q4_op = run(store, load_t2("q4", conditionClass="operational"))
    ann = {int(r.code): (r.components if isinstance(r.components, str) else "-",
                         r.conditions if isinstance(r.conditions, str) else "") for r in q4.itertuples()}
    ann_op = {int(r.code): r.conditions for r in q4_op.itertuples() if isinstance(r.conditions, str)}

    # ---------------- Q2
    # Q2 lists the events of a code. Task 2 adds no events, so the list must be the same before and
    # after; what is new is the meaning of the code (its components and conditions from Q4).
    # Q2 列出某个代码的所有事件。Task 2 不增加事件，所以前后列表必须相同；新增的是代码的含义（Q4 给出的部件和状态）。
    rep.append("## Q2. Events of alarm codes 1050 and 1700\n")
    for code in (1050, 1700):
        q2b, q2a = B["q2"][code], run(store, load_t1("q2", code=code))
        save(q2a, f"q2_code{code}")
        comps, conds = ann.get(code, ("-", ""))
        rep.append(f"- Code {code}: {len(q2b)} events before, {len(q2a)} after (the event list does not change). "
                   f"After, its message also gives: components `{comps}`, conditions `{conds or '-'}`.")
    summary.append(["Q2", "events of the code", "same events + the component and condition named by the message"])

    # ---------------- Q3
    # Q3 (window events of the Task 1 example alarm L842) lists the alarms in the time window. After
    # Task 2 each of them is annotated with what its message names; a code with no abnormal condition
    # shows its operational state instead.
    # Q3（Task 1 示例告警 L842 的窗口事件）列出时间窗内的告警。加入 Task 2 后，每条告警都标注出它的原文提到了什么；
    # 没有异常状态的代码改为显示它的运行类状态。
    wb, w = B["q3"], run(store, load_t1("q3_window_events"))
    w["components"] = w["code"].map(lambda c: ann.get(int(c), ("-", ""))[0])
    w["conditions"] = w["code"].map(lambda c: ann.get(int(c), ("-", ""))[1] or ann_op.get(int(c), ""))
    save(w, "q3_window_events_after")
    rep += ["\n## Q3. Alarms in the window of the Kelmarsh 6 alarm at 2021-02-05 08:33:07\n",
            f"Before: {len(wb)} alarms with code and message. After: {len(w)} alarms, each with the components "
            "and conditions of its message:\n",
            md(w[["event_id", "start", "code", "message", "components", "conditions"]]), ""]
    summary.append(["Q3", f"{len(wb)} window alarms (code, message)", f"{len(w)} alarms + named components and conditions"])

    # ---------------- Q4
    # The Q4 section of the report: before, no code has a component or condition (Task 1 has no link
    # from a message to a part); after, 44 of 58 codes name a component, 45 state an abnormal
    # condition, 14 name none. The unresolved names (e.g. "Battery") are listed explicitly.
    # 报告中的 Q4 部分：之前没有任何代码关联到部件或状态（Task 1 没有从原文到部件的关系）；之后 58 个代码中 44 个
    # 提到了部件，45 个说明了异常状态，14 个没有提到部件。未解析的名称（例如 "Battery"）逐个列出。
    q4b = B["q4"]
    n_with = int(q4["components"].notna().sum())
    rep += ["## Q4. Parts and abnormal conditions named in the alarm messages\n",
            f"- Before: {int(q4b['components'].notna().sum())} of {len(q4b)} codes with a component, "
            f"{int(q4b['conditions'].notna().sum())} with a condition (the Task 1 graph has no such links).",
            f"- After: {n_with} of {len(q4)} codes name at least one component; "
            f"{int(q4['conditions'].notna().sum())} state an abnormal condition; "
            f"{len(q4) - n_with} name no component.\n",
            "By component (codes naming it, conditions stated about it, Stop/Warning events in 2021):\n", md(q4c), "",
            "By code: `out/results/q4_codes.csv`. Names that stayed unresolved (Mention without REFERS_TO): "
            + (", ".join(f"code {int(r.code)} '{r.unresolved}'" for r in q4.itertuples()
                         if isinstance(r.unresolved, str)) or "none") + ".", ""]
    summary.append(["Q4", "not answerable (no links from messages)",
                    f"{n_with} of {len(q4)} codes linked to {len(q4c)} components (path EventCode-Mention-Component)"])

    # ---------------- source identifiers
    # ---------------- 源数据标识符
    # The proposal asked that "KWF6" finds turbine Kelmarsh 6 and "456" finds its signal. Task 1 did
    # not import these ids, so the query returns nothing before and the mapping after.
    # proposal 要求用 "KWF6" 能找到 Kelmarsh 6 号风机，用 "456" 能找到对应信号。Task 1 没有导入这些编号，所以之前
    # 查询无结果，之后返回对应关系。
    ids = save(run(store, load_t2("source_ids")), "source_ids")
    rep += ["## Source identifiers of the proposal (turbine KWF6, signal 456)\n",
            f"- Before: {len(B['ids'])} rows (Task 1 did not import the static turbine CSV or the Greenbyte signal ids).",
            f"- After (`source_ids.rq`): {len(ids)} rows:\n", md(ids), ""]
    summary.append(["Source ids", "KWF6 and signal 456 not found",
                    "; ".join(f"{r.source_id} -> {r.graph_id}" for r in ids.itertuples())])

    # ---------------- Q5
    # Q5 has two steps for a selected alarm:
    #   1. q5_signals.rq: alarm -> its code -> mentions -> the components named -> the signals linked
    #      to exactly those components (MEASURES_ON / MEASURED_BY), with the evidence of each link
    #      (Task 1 manual table, text extraction or catalogue) and whether the graph has readings of it;
    #   2. q5_values.rq: for each relevant signal that has readings, the 10-minute rows from 60 minutes
    #      before the alarm up to the row that contains the alarm (parameter before = PT60M). The query
    #      only accepts a signal linked to a component that the message names, so an unrelated signal
    #      (e.g. generator bearing temperature for a gear bearing alarm) returns no rows.
    # Results: code 1050 -> drivetrain -> drive train acceleration, 3.1 -> 6.2 mm/ss;
    #          code 1700 -> gear bearing -> no matching measurement among the 13 loaded channels.
    # Q5 对选定的告警分两步：
    #   1. q5_signals.rq：告警 -> 它的代码 -> 提及 -> 原文提到的部件 -> 恰好关联到这些部件的信号（MEASURES_ON /
    #      MEASURED_BY），并给出每条关联的证据（Task 1 人工表、文本抽取或部件目录），以及图中是否有它的读数；
    #   2. q5_values.rq：对每个有读数的相关信号，取告警前 60 分钟到包含告警的那一行之间的 10 分钟数据行
    #      （参数 before = PT60M）。该查询只接受关联到原文所提部件的信号，所以无关信号（例如齿轮箱轴承告警配上
    #      发电机轴承温度）返回 0 行。
    # 结果：代码 1050 -> drivetrain（传动链）-> 传动链加速度，3.1 -> 6.2 mm/ss；
    #       代码 1700 -> gear bearing（齿轮箱轴承）-> 已载入的 13 个通道中没有匹配的测量。
    rep.append("## Q5. Relevant sensors of a selected alarm and their readings before it\n"
               "\nRule: a signal is relevant when it is linked (MEASURES_ON or MEASURED_BY) to the component that "
               "the alarm message names (`q5_signals.rq`). A signal linked only to a part or to a larger assembly "
               "does not measure the named component and is not used.\n")
    q5_summary = []
    for code, ev in examples.items():
        if ev is None:
            continue
        sb = B["q5"][code]
        sa = save(run(store, load_t2("q5_signals", selected=ev)), f"q5_signals_{code}")
        # rows with a signal = linked signals; "observed" = the graph has readings of it for this turbine
        # 有 signal_id 的行 = 关联到的信号；observed = 图中有该风机此信号的读数
        found = sa.dropna(subset=["signal_id"])
        used = found[found["observed"] == True]  # noqa: E712
        rep += [f"### Alarm {ev} (code {code}: {sa['message'].iloc[0]})\n",
                f"- Before: {int(sb['mentioned'].notna().sum())} mentioned components, so no relevant signal can be chosen.",
                f"- After: the message names `{', '.join(sorted(sa['mentioned'].dropna().unique())) or '-'}`; "
                f"{found['signal_id'].nunique()} signals are linked to it, "
                f"{used['signal_id'].nunique()} of them with readings in the graph.\n",
                md(found[["mentioned", "signal_id", "greenbyte_id", "link_type", "evidence", "explanation", "observed"]]), ""]
        # no relevant signal with readings: say so plainly instead of offering an unrelated one
        # 没有带读数的相关信号：直接说明，而不是拿一个无关信号来顶替
        if not len(used):
            rep += ["Answer: **no matching measurement** among the loaded channels.", ""]
            q5_summary.append(f"code {code}: no matching measurement")
        for sid in sorted(used["signal_id"].unique()):
            v = save(run(store, load_t2("q5_values", selected=ev, signalId=sid, before=("PT60M", "dayTimeDuration"))),
                     f"q5_values_{code}_{sid.split(':')[1]}")
            rep += [f"Readings of `{sid}`: every 10-minute row that starts at most 60 min before the alarm start, "
                    "up to the row that contains the alarm:\n", md(v), ""]
            if len(v):
                q5_summary.append(f"code {code}: {sid.split(':')[1]} {v['value'].iloc[0]:.1f} to "
                                  f"{v['value'].iloc[-1]:.1f} {v['unit'].iloc[0]}")
    rep.append("Time association only: the readings show what was recorded before the alarm, not its cause.\n")
    summary.append(["Q5", "not answerable (Q3 can only list all 13 channels)", "; ".join(q5_summary)])

    # The summary table goes right after the title, then the details of each question.
    # 汇总表放在标题之后，然后是每个问题的详细内容。
    head = ["## Summary\n", "| Question | Before (Task 1) | After (Task 1 + Task 2) |", "|---|---|---|",
            *[f"| {a} | {b} | {c} |" for a, b, c in summary], ""]
    (RES / "before_after.md").write_text("\n".join(rep[:2] + head + rep[2:]) + "\n", encoding="utf-8")
    print("\n".join(head))
    print("wrote", RES / "before_after.md")


if __name__ == "__main__":
    main()
