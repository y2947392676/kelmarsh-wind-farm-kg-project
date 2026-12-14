"""How many alarm events can Q5 follow to a reading? (read-only analysis, does not change the graph)

    python 07_coverage.py        # needs the raw SCADA files for part B (KELMARSH_DATA_DIR, as in Task 1)

A. In the merged graph (Task 1 + Task 2), each alarm event is followed along the Q5 path
   event -> code -> mention -> component <- MEASURES_ON / MEASURED_BY - signal, and counted at each step:
   the message names a component; a signal is linked to it; the graph has readings of that signal for the
   alarm's turbine; at least one full 10-minute row starts 10 to 60 minutes before the alarm
   (rows are [t, t+10 min), Task 1 dataset_meta.json).
B. The same last step on the raw SCADA files, for every linked signal that is a column of the file.
   Starting from the 13 Task 1 channels, the column that adds the most events is chosen, one at a time
   (ties: column name), until no column adds an event. This estimates which channels would be worth
   loading; the component links of the new channels come from the Task 2 extraction and are not checked here.

Output: out/results/coverage.md, coverage_events.csv (part A per event), coverage_channels.csv (part B).

第 7 步：Q5 能把多少条告警事件追踪到实际读数？（只读分析，不修改图谱）

    python 07_coverage.py        # B 部分需要原始 SCADA 文件（与 Task 1 一样用 KELMARSH_DATA_DIR 指定，
                                 # 现在默认在仓库根目录的 raw_data/ 中）

A. 在合并后的图谱（Task 1 + Task 2）中，沿 Q5 的路径追踪每条告警事件：
   事件 -> 代码 -> 提及 -> 部件 <- MEASURES_ON / MEASURED_BY - 信号，并在每一步计数：
   原文提到了部件；有信号关联到该部件；图中有该风机此信号的读数；告警前 10 到 60 分钟之间至少有一行完整的
   10 分钟数据开始（每行代表 [t, t+10 分钟)，见 Task 1 的 dataset_meta.json）。
B. 在原始 SCADA 文件上重复最后一步，范围是所有在文件中作为列存在的已关联信号。从 Task 1 的通道出发，每次选出
   新增事件最多的一列（并列时按列名），直到没有任何一列能再增加事件。这用来估计哪些通道值得载入；新通道的
   部件关联来自 Task 2 的抽取，这里没有核对。

输出：out/results/coverage.md、coverage_events.csv（A 部分，每个事件一行）、coverage_channels.csv（B 部分）。

Results (report Section 9, Table 9): A gives 547 -> 395 -> 162 -> 16 -> 15 events; B raises the 15
to 159 with 8 more columns. Only 11 of the 13 Task 1 channels are linked to a component, so step 0
of part B starts from those 11 (the row label says so).
结果（报告第 9 节表 9）：A 部分为 547 -> 395 -> 162 -> 16 -> 15 条事件；B 部分再加 8 列后把 15 提高到 159。
Task 1 的 13 个通道中只有 11 个关联到部件，所以 B 部分第 0 步从这 11 个出发（该行的标签写明了这一点）。
"""
from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

import pandas as pd

from t2common import KG, OUT, T2

# Task 1 helpers to find a raw SCADA file of a turbine and read its Greenbyte header (the column
# names and the number of header lines to skip).
# Task 1 的工具：找到某台风机的原始 SCADA 文件，并读取它的 Greenbyte 文件头（列名和需要跳过的表头行数）。
sys.path.insert(0, str(KG))
from kg_common import find_file, read_header  # noqa: E402

# 06_queries.py is imported as a module (its name starts with a digit, so importlib is needed) to
# reuse open_store / add_task2 / run: the store here is built exactly as for Q1-Q5.
# 以模块方式导入 06_queries.py（文件名以数字开头，所以要用 importlib），复用 open_store / add_task2 / run：
# 这里的存储与 Q1–Q5 用的完全一样。
q = importlib.import_module("06_queries")
RES = OUT / "results"
MAPPING = T2 / "data" / "source" / "Kelmarsh_WT_dataSignalMapping.csv"
# The window of Q5: a 10-minute row counts if it starts between 60 and 10 minutes before the alarm.
# Because a row covers [t, t+10 min), a row that starts 10 minutes before has fully ended before the
# alarm, so its values cannot already contain the alarm itself.
# Q5 的时间窗：某个 10 分钟行如果在告警前 60 到 10 分钟之间开始，就计入。因为每行覆盖 [t, t+10 分钟)，
# 在告警前 10 分钟开始的行在告警前已经完整结束，它的数值不可能已经包含告警本身。
WINDOW = (pd.Timedelta("10min"), pd.Timedelta("60min"))   # full rows starting 60..10 min before the alarm / 告警前 60 至 10 分钟开始的完整行

# SPARQL prefixes used by the small queries below
# 下面几个小查询用到的 SPARQL 前缀
P = """PREFIX km: <https://github.com/y2947392676/kelmarsh-wind-farm-kg/ontology#>
PREFIX sosa: <http://www.w3.org/ns/sosa/>
PREFIX dcterms: <http://purl.org/dc/terms/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""


# graph_tables(store) -> four plain tables read from the graph with simple SELECTs:
#   ev   every alarm event: id, turbine, start time, code
#   comp each code and the components its message names (via Mention -> REFERS_TO)
#   sig  each component and the signals linked to it (MEASURES_ON or MEASURED_BY), with Greenbyte id
#   obs  every reading in the graph: turbine, signal, time
# The joins are then done in pandas. A single SPARQL query with nested FILTER EXISTS over ~400,000
# observations was far too slow, so the path is split into these four lookups.
# graph_tables(store) -> 用简单的 SELECT 从图中读出四张普通表：
#   ev   每条告警事件：编号、风机、开始时间、代码
#   comp 每个代码及其原文提到的部件（经 Mention -> REFERS_TO）
#   sig  每个部件及关联到它的信号（MEASURES_ON 或 MEASURED_BY），带 Greenbyte 编号
#   obs  图中的每个读数：风机、信号、时间
# 之后在 pandas 中做连接。把整条路径写成一个对约 40 万个观测嵌套 FILTER EXISTS 的 SPARQL 查询太慢，所以拆成这四次查找。
def graph_tables(store):
    ev = q.run(store, P + """SELECT ?event_id ?turbine ?start ?code WHERE {
        ?t km:hasEvent ?ev ; rdfs:label ?turbine . ?ev dcterms:identifier ?event_id ; km:start ?start ;
        km:hasCode/km:code ?code }""")
    comp = q.run(store, P + """SELECT DISTINCT ?code ?component WHERE {
        ?c km:code ?code ; km:hasMention/km:refersTo ?m . ?m a km:Component ; dcterms:identifier ?component }""")
    sig = q.run(store, P + """SELECT DISTINCT ?component ?signal_id ?gb WHERE {
        ?m a km:Component ; dcterms:identifier ?component .
        { ?s km:measuresOn ?m } UNION { ?s km:measuredBy ?m }
        ?s dcterms:identifier ?signal_id . OPTIONAL { ?s km:greenbyteSignalId ?gb } }""")
    # The Greenbyte id is a property of the 13 Task 1 signals; for the new signals it is part of the
    # node id (signal:gb_456 -> "456"). Either way every signal ends up with its Greenbyte id, which is
    # the key used to find its column in the raw files (part B).
    # Greenbyte 编号是 Task 1 那 13 个信号的属性；新信号的编号则包含在节点编号中（signal:gb_456 -> "456"）。
    # 无论哪种情况，每个信号最后都有 Greenbyte 编号，B 部分用它在原始文件中找到对应的列。
    sig["gb"] = [g if isinstance(g, str) and g else (sid.split("gb_")[1] if "gb_" in sid else None)
                 for g, sid in zip(sig["gb"], sig["signal_id"])]
    obs = q.run(store, P + """SELECT ?turbine ?signal_id ?time WHERE {
        ?o sosa:hasFeatureOfInterest ?t ; sosa:observedProperty ?s ; sosa:resultTime ?time .
        ?t rdfs:label ?turbine . ?s dcterms:identifier ?signal_id }""")
    for df, c in ((ev, "start"), (obs, "time")):
        df[c] = pd.to_datetime(df[c])
    # codes as strings on both sides, so the merge on "code" matches
    # 两边的代码都转为字符串，按 "code" 合并时才能匹配
    ev["code"] = ev["code"].astype(str)
    comp["code"] = comp["code"].astype(str)
    return ev, comp, sig, obs


def in_window(pairs: pd.DataFrame, readings: pd.DataFrame, keys: list[str]) -> set:
    """Event ids with at least one reading of a paired signal in the window.

    在时间窗内至少有一个配对信号读数的事件编号集合。

    pairs has one row per (event, signal) to check; readings one row per (turbine, signal, time).
    After the merge, d = alarm start - row start; the row counts when 10 min <= d <= 60 min.
    pairs 每行是一个待检查的（事件, 信号）；readings 每行是一个（风机, 信号, 时间）。
    合并后 d = 告警开始时间 - 数据行开始时间；10 分钟 <= d <= 60 分钟时该行计入。
    """
    x = pairs.merge(readings, on=keys)
    d = x["start"] - x["time"]
    return set(x.loc[(d >= WINDOW[0]) & (d <= WINDOW[1]), "event_id"])


# norm("Wind speed Sensor 2 (m/s)") -> "wind speed sensor 2": SCADA column name without the trailing
# unit, lower case, so it can be compared with the Greenbyte title of the mapping table
# norm("Wind speed Sensor 2 (m/s)") -> "wind speed sensor 2"：去掉末尾单位并转为小写的 SCADA 列名，
# 便于和映射表中的 Greenbyte 标题比较
def norm(name: str) -> str:
    return re.sub(r"\s*\([^()]*\)\s*$", "", name).strip().lower()   # drop the trailing "(unit)" / 去掉末尾的 "(单位)"


def raw_readings(signals: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Non-empty raw readings (turbine, column, time) of the linked signals that are SCADA columns.

    已关联信号中作为 SCADA 列存在的那些，在原始文件中的非空读数（风机, 列, 时间）。

    Returns (readings, match): readings has one row per non-empty value; match says, for each linked
    Greenbyte id, which column of the Kelmarsh 1 file it was found as (exactly one match required).
    返回 (readings, match)：readings 每个非空值一行；match 说明每个已关联的 Greenbyte 编号对应 Kelmarsh 1 文件中
    的哪一列（要求恰好匹配到一列）。
    """
    titles = pd.read_csv(MAPPING, dtype=str).set_index("Greenbyte Signal ID")["Greenbyte Title"]
    gb = sorted({g for g in signals["gb"].dropna()})
    rows, match = [], []
    for n in (1, 6):
        # the raw 10-minute SCADA file of turbine n (about 300 columns, one year)
        # 第 n 台风机的原始 10 分钟 SCADA 文件（约 300 列，一整年）
        path = find_file("Turbine_Data", n)
        _, hdr, cols = read_header(path)
        by_name: dict[str, list[int]] = {}
        for i, c in enumerate(cols):
            by_name.setdefault(norm(c), []).append(i)
        use = {}
        for g in gb:
            hits = by_name.get(titles.get(g, "").strip().lower(), [])
            if n == 1:
                match.append({"gb": g, "title": titles.get(g, ""), "column": cols[hits[0]] if len(hits) == 1 else "",
                              "matched": len(hits) == 1})
            # only an unambiguous match is used; a title that fits two columns is left out
            # 只使用无歧义的匹配；能对上两列的标题不使用
            if len(hits) == 1:
                use[g] = hits[0]
        # read only the time column and the matched columns, to keep memory low
        # 只读时间列和匹配到的列，以节省内存
        df = pd.read_csv(path, skiprows=hdr, header=None, usecols=[0, *use.values()], low_memory=False)
        df["time"] = pd.to_datetime(df[0], format="%Y-%m-%d %H:%M:%S")
        df = df.drop_duplicates("time")
        for g, ci in use.items():
            # a reading counts only if the cell holds a number (empty cells and NaN are not readings)
            # 只有单元格中是数字才算读数（空单元格和 NaN 不算）
            v = pd.to_numeric(df[ci], errors="coerce").notna()
            rows.append(pd.DataFrame({"turbine": f"Kelmarsh {n}", "gb": g, "time": df.loc[v, "time"]}))
    return pd.concat(rows, ignore_index=True), pd.DataFrame(match)


def main():
    RES.mkdir(parents=True, exist_ok=True)
    store = q.open_store()
    q.add_task2(store)
    ev, comp, sig, obs = graph_tables(store)

    # ---- A. along the graph
    # ---- A. 沿图谱计数
    # e_comp:   events whose message names a component (event x component)
    # pairs:    + the signals linked to that component (event x signal)
    # observed: + the graph has readings of that signal for the event's turbine
    # window:   + at least one of those readings in the Q5 window
    # Each step keeps only the events that passed the previous one, so the counts can only go down.
    # e_comp：  原文提到了部件的事件（事件 x 部件）
    # pairs：   再加上关联到该部件的信号（事件 x 信号）
    # observed：再要求图中有该事件所属风机此信号的读数
    # window：  再要求其中至少一个读数落在 Q5 时间窗内
    # 每一步只保留通过上一步的事件，所以计数只会减少。
    e_comp = ev.merge(comp, on="code")
    pairs = e_comp.merge(sig, on="component")[["event_id", "turbine", "start", "code", "signal_id", "gb"]]
    have = obs[["turbine", "signal_id"]].drop_duplicates()
    observed = pairs.merge(have, on=["turbine", "signal_id"])
    window = in_window(observed, obs, ["turbine", "signal_id"])
    steps = [("Stop and Warning events of Kelmarsh 1 and 6 in 2021", ev),
             ("the message names at least one component (Task 2)", ev[ev.event_id.isin(e_comp.event_id)]),
             ("a signal is linked to that same component (Task 2)", ev[ev.event_id.isin(pairs.event_id)]),
             ("the graph has readings of that signal for the alarm's turbine (Task 1)",
              ev[ev.event_id.isin(observed.event_id)]),
             ("at least one full 10-minute row in the 60 minutes before the alarm", ev[ev.event_id.isin(window)])]
    # one row per event with a True/False flag for each step (read by the web evaluation page)
    # 每个事件一行，每一步一个 True/False 标记（网页评估页读取此文件）
    per_event = ev.assign(names_component=ev.event_id.isin(e_comp.event_id),
                          linked_signal=ev.event_id.isin(pairs.event_id),
                          signal_loaded=ev.event_id.isin(observed.event_id),
                          reading_in_window=ev.event_id.isin(window))
    per_event.to_csv(RES / "coverage_events.csv", index=False)

    md = ["# Q5 coverage: how many alarm events reach a reading\n",
          "Read-only analysis (`build/07_coverage.py`); the graph is not changed. Each event is counted once.\n",
          "## A. In the merged graph\n", "| Step | Alarm codes | Alarm events |", "|---|---:|---:|"]
    md += [f"| {name} | {df.code.nunique()} | {df.event_id.nunique()} |" for name, df in steps]

    # ---- B. on the raw SCADA files
    # ---- B. 在原始 SCADA 文件上计算
    # Without the raw files part A is still written and part B is skipped with the reason.
    # 没有原始文件时仍写出 A 部分，B 部分跳过并写明原因。
    try:
        raw, match = raw_readings(sig)
    except FileNotFoundError as e:
        md += ["", f"Part B skipped: {e}"]
        (RES / "coverage.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        print("\n".join(md)); return
    # hits[gb] = the events that column gb would cover: a linked (event, signal) pair, and a non-empty
    # raw reading of that column in the window
    # hits[gb] = 列 gb 能覆盖的事件：存在已关联的（事件, 信号）组合，并且该列在时间窗内有非空原始读数
    p_gb = pairs.dropna(subset=["gb"])[["event_id", "turbine", "start", "gb"]].drop_duplicates()
    x = p_gb.merge(raw, on=["turbine", "gb"])
    d = x["start"] - x["time"]
    hits = x.loc[(d >= WINDOW[0]) & (d <= WINDOW[1])].groupby("gb")["event_id"].apply(set).to_dict()
    titles = match.set_index("gb")["title"].to_dict()
    # step 0: what the Task 1 channels (those linked to a component) already cover
    # 第 0 步：Task 1 通道（关联到部件的那些）已经覆盖的事件
    task1 = set(sig.loc[~sig.signal_id.str.contains("gb_"), "gb"].dropna())
    covered = set().union(*(hits.get(g, set()) for g in task1))
    all_cols = set().union(*hits.values()) if hits else set()
    chosen = [{"step": 0, "column": f"the Task 1 channels linked to a component ({len(task1)} of 13)", "gb": "", "new_events": len(covered),
               "total_events": len(covered)}]
    # Greedy choice: each round takes the column with the most events not yet covered. Sorting by
    # title first makes ties deterministic (max() keeps the first of equal values).
    # 贪心选择：每一轮选出尚未覆盖的事件最多的那一列。先按标题排序，使并列时的结果固定（max() 在值相等时保留第一个）。
    rest = {g for g in hits if g not in task1}
    while rest:
        g = max(sorted(rest, key=lambda k: titles.get(k, "")), key=lambda k: len(hits[k] - covered))
        gain = len(hits[g] - covered)
        if not gain:
            break
        covered |= hits[g]; rest.discard(g)
        chosen.append({"step": len(chosen), "column": titles.get(g, g), "gb": g, "new_events": gain,
                       "total_events": len(covered)})
    pd.DataFrame(chosen).to_csv(RES / "coverage_channels.csv", index=False)
    unmatched = match.loc[~match.matched, "title"].tolist()
    md += ["", "## B. Raw SCADA files: which channels would add events\n",
           f"Linked signals: {len(match)}; found as a SCADA column: {int(match.matched.sum())}"
           + (f" (not found: {', '.join(unmatched)})" if unmatched else "") + ". "
           f"All found columns together: {len(all_cols)} events. Window and turbine as in part A; "
           "raw files cover every day, the graph only alarm days.\n",
           "| Step | Column added | Greenbyte id | New events | Events with a reading |", "|---:|---|---|---:|---:|"]
    md += [f"| {c['step']} | {c['column']} | {c['gb']} | {c['new_events']} | {c['total_events']} |" for c in chosen]
    md += ["", "The component links of the added channels come from the Task 2 extraction; whether a channel "
           "measures the condition that an alarm states is not checked here."]
    (RES / "coverage.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
