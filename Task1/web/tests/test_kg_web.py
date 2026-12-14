"""Web front end of the Kelmarsh Task 1 graph: pages load and the API returns the
numbers of the Task 1 report (output of the kelmarsh_kg project).

核对页面可加载且 API 返回课程项目 Task 1 报告中的数值。
"""
import pytest
from fastapi.testclient import TestClient

from app.kelmarsh import store
from main import app

pytestmark = pytest.mark.skipif(not (store.KG_DIR / "output" / "nodes.csv.gz").exists(),
                                reason="course project kelmarsh-wind-farm-kg not found next to this folder")


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.mark.parametrize("path", ["/", "/method", "/turbine/1", "/turbine/6", "/structure", "/queries", "/statistics", "/checks", "/evaluation"])
def test_pages_load(client, path):
    r = client.get(path)
    assert r.status_code == 200
    assert "Kelmarsh" in r.text


# A turbine that is not in the built graph has no page (404), not an empty one.
# 不在已构建图谱中的风机没有页面（返回 404），而不是显示空页面。
def test_unknown_turbine_page(client):
    assert client.get("/turbine/3").status_code == 404


def test_navigation_lists_the_built_turbines(client):
    """Turbines in the navigation come from the built graph, not from the code. / 导航中的风机列表来自已构建的图谱。"""
    assert store.scope_turbines() == [1, 6]
    html = client.get("/turbine/6").text          # sub-navigation of "Turbines & signals" / 风机与信号的二级导航。
    assert 'href="/turbine/1"' in html and 'href="/turbine/6"' in html
    home = client.get("/").text                   # three main entries / 三个主导航入口。
    assert all(h in home for h in ('href="/"', 'href="/turbine/6"', 'href="/method"'))


def test_investigation_page(client):
    html = client.get("/").text
    assert 'id="invList"' in html and "page_investigate.js" in html
    assert 'id="invList"' not in client.get("/method").text


# Turbines, years, loaded days and query defaults are read from the graph (report example L842 by default).
# 风机、年份、已载入日期和查询默认值都从图谱读取（默认是报告示例 L842）。
def test_meta_comes_from_the_graph(client):
    m = client.get("/api/kg/meta").json()
    assert [t["number"] for t in m["turbines"]] == [1, 6]
    assert m["years"] == ["2021"]
    assert (len(m["loaded_days"]["1"]), len(m["loaded_days"]["6"])) == (109, 118)
    assert m["defaults"]["q1"] == {"turbine": 6, "day": "2021-02-05", "component": "gearbox"}
    assert m["defaults"]["q2"] == {"code": 1050}
    assert m["defaults"]["q3"] == {"turbine": 6, "event_start": "2021-02-05 08:33:07",
                                   "event_id": "event:Kelmarsh_6:L842"}


# The monthly chart counts only alarms that start in the scope year (547 - 2: the two that started in 2020 are left out).
# 月度图只统计在范围年份内开始的告警（547 - 2：两条 2020 年开始的告警不计入）。
def test_monthly_statistics_use_events_in_scope(client):
    months = client.get("/api/kg/statistics").json()["events_by_month"]
    assert sum(m.get("Kelmarsh 1", 0) + m.get("Kelmarsh 6", 0) for m in months) == 547 - 2


# The overview numbers equal the report: node and edge counts, Stop/Warning and alarm days per turbine, 0 integrity problems, 50/50 automatic matches.
# 概况数字与报告一致：节点数和边数、各风机的 Stop/Warning 数和告警日数、0 个完整性问题、50/50 自动匹配。
def test_overview_matches_report(client):
    o = client.get("/api/kg/overview").json()
    assert (o["nodes"], o["edges"]) == (414506, 828863)
    t = {x["name"]: (x["stop"], x["warning"], x["alarm_days"]) for x in o["turbines"]}
    assert t == {"Kelmarsh 1": (132, 179, 109), "Kelmarsh 6": (117, 119, 118)}
    c = o["checks"]
    assert (c["node_problems"], c["edge_problems"], c["rejected_edges"]) == (0, 0, 0)
    assert c["cardinality_ok"] and c["auto_match"] == 50


# Q1 report example: 576 gearbox values of Kelmarsh 6 on 2021-02-05 (4 signals x 144), SCADA lines 5051-5194.
# Q1 报告示例：Kelmarsh 6 在 2021-02-05 的 576 个齿轮箱数值（4 个信号 × 144），SCADA 第 5051-5194 行。
def test_q1_gearbox(client):
    q = client.get("/api/kg/query/q1").json()
    assert q["count"] == 576
    lines = [r["source_line"] for r in q["rows"]]
    assert (min(lines), max(lines)) == (5051, 5194)


# A day that is not an alarm day is answered as 'not loaded', never as missing values.
# 非告警日的回答是“未载入”，绝不说成数值缺失。
def test_q1_day_not_loaded(client):
    q = client.get("/api/kg/query/q1", params={"day": "2021-02-06"}).json()
    assert q["count"] == 0 and "not loaded" in q["note"]


# Q2 report codes: 1050 = 10 events, all Kelmarsh 6 (Status lines 842 ... 873); 1700 = lines 593, 1661, 13351.
# Q2 报告代码：1050 共 10 条，全部在 Kelmarsh 6（Status 第 842 至 873 行）；1700 为第 593、1661、13351 行。
def test_q2_code_1050_and_1700(client):
    q = client.get("/api/kg/query/q2").json()
    assert q["count"] == 10
    assert {r["turbine"] for r in q["rows"]} == {"Kelmarsh 6"}
    assert [r["source_line"] for r in q["rows"]][0] == 842 and q["rows"][-1]["source_line"] == 873
    assert [r["source_line"] for r in client.get("/api/kg/query/q2", params={"code": 1700}).json()["rows"]] == [593, 1661, 13351]


# Q3 window of L842: 9 ten-minute stamps x 13 signals; SCADA line 5102 has drive train acceleration 6.24 mm/ss (proposal fact).
# L842 的 Q3 时间窗：9 个 10 分钟时刻 × 13 个信号；SCADA 第 5102 行的传动链加速度为 6.24 mm/ss（提案中的事实）。
def test_q3_window(client):
    q = client.get("/api/kg/query/q3").json()
    assert q["count"] == 9 and len(q["columns"]) == 2 + 13
    row = next(r for r in q["rows"] if r["scada_source_line"] == 5102)
    assert round(row["Drive train acceleration (mm/ss)"], 2) == 6.24


def _raw_data_present() -> bool:
    kg_common, _ = store.modules()
    return any(kg_common.DATA_DIR.glob("Status_Kelmarsh_6_*.csv")) if kg_common.DATA_DIR.exists() else False


# Without the raw CSV files the evidence request explains how to download them (no crash).
# 没有原始 CSV 时，原文请求会说明如何下载（不会崩溃）。
def test_evidence_without_raw_data_explains(client):
    if _raw_data_present():
        pytest.skip("raw data present")
    r = client.get("/api/kg/evidence", params={"file": "Status_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv", "line": 842})
    assert r.status_code == 404 and "zenodo" in r.json()["detail"]


# With the raw data, Status line 842 is returned with its header and the cited values.
# 有原始数据时，返回 Status 第 842 行及其表头和所引用的值。
def test_evidence_reads_the_cited_line(client):
    if not _raw_data_present():
        pytest.skip("raw Kelmarsh files not downloaded")
    e = client.get("/api/kg/evidence", params={"file": "Status_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv", "line": 842}).json()
    fields = dict(zip(e["header"], e["values"]))
    assert fields["Timestamp start"] == "2021-02-05 08:33:07"
    assert (fields["Status"], fields["Code"], fields["Message"]) == ("Warning", "1050", "Drivetrain oscillations")


# Only Kelmarsh source files can be opened: other names and '../' paths are refused (400 or 404).
# 只能打开 Kelmarsh 源文件：其他文件名和 '../' 路径都会被拒绝（400 或 404）。
@pytest.mark.parametrize("name", ["../../main.py", "main.py", "Status_Kelmarsh_6_x/../../secret.csv"])
def test_evidence_refuses_other_files(client, name):
    assert client.get("/api/kg/evidence", params={"file": name, "line": 1}).status_code in (400, 404)


# List endpoints return the report sizes: 58 codes, 13 signals, 7 components with 11 links, 236 Kelmarsh 6 events, 118 loaded days.
# 列表接口返回报告中的数量：58 个代码、13 个信号、7 个部件共 11 条关系、Kelmarsh 6 的 236 条事件、118 个已载入日。
def test_lists(client):
    assert len(client.get("/api/kg/codes").json()) == 58
    assert len(client.get("/api/kg/signals").json()) == 13
    comps = client.get("/api/kg/components").json()
    assert len(comps) == 7 and sum(len(c["signals"]) for c in comps) == 11
    assert len(client.get("/api/kg/events", params={"turbine": 6}).json()) == 236
    days = client.get("/api/kg/alarm-days/6").json()
    assert sum(d["loaded"] for d in days) == 118


def test_queries_run_as_sparql(client):
    """Q1-Q3 are answered by the SPARQL query files of kelmarsh_kg, and the text is returned. / Q1 至 Q3 使用课程仓库的 SPARQL 文件并返回实际查询文本。"""
    q = client.get("/api/kg/query/q1").json()
    assert "sosa:observedProperty" in q["sparql"] and q["sparql_files"] == ["rdf/queries/q1.rq"]
    assert '"component:gearbox"' in q["sparql"]
    q = client.get("/api/kg/query/q2", params={"code": 1700}).json()
    assert "(1700)" in q["sparql"] and "No events for: ['Kelmarsh 1']" in q["note"]


# The console runs a SELECT and caps the rows (truncated flag).
# 控制台能执行 SELECT 并限制行数（truncated 标记）。
def test_sparql_console(client):
    r = client.post("/api/kg/sparql", json={"query": "SELECT (COUNT(?e) AS ?n) WHERE { ?e a km:Event }"})
    assert r.status_code == 200 and r.json()["rows"] == [{"n": 547}]
    r = client.post("/api/kg/sparql", json={"query": "SELECT ?s WHERE { ?s a km:Observation }", "limit": 5})
    assert r.json()["count"] == 5 and r.json()["truncated"]


@pytest.mark.parametrize("query", [
    "INSERT DATA { <urn:a> <urn:b> <urn:c> }",
    "SELECT * WHERE { SERVICE <http://example.org/sparql> { ?s ?p ?o } }",
    "SELECT WHERE {",
])
# Updates, SERVICE and syntax errors are refused with 400; the graph cannot be changed from the web.
# 更新、SERVICE 和语法错误都以 400 拒绝；无法通过网页修改图谱。
def test_sparql_console_refuses_updates_and_bad_queries(client, query):
    assert client.post("/api/kg/sparql", json={"query": query}).status_code == 400


# The checks endpoint includes the SHACL result of the course project: 0 violations over 3,001,601 triples, 6 extra SPARQL checks with 0 problems.
# 检查接口包含课程项目的 SHACL 结果：3,001,601 个三元组 0 处违规，另外 6 项 SPARQL 检查均为 0 个问题。
def test_checks_include_shacl(client):
    sh = client.get("/api/kg/checks").json()["shacl"]
    assert sh["violations"] == 0 and sh["triples"] == 3001601
    assert len(sh["extra_checks"]) == 6 and all(c["problems"] == 0 for c in sh["extra_checks"])


def test_q3_alarms_in_the_same_second(client):
    """Kelmarsh 6, 2021-02-05 08:40:36: codes 1050 (line 863) and 3570 (line 864) open separately. / Kelmarsh 6 在 08:40:36 的两条告警可按各自的 ID 分别打开。"""
    a = client.get("/api/kg/query/q3", params={"event_id": "event:Kelmarsh_6:L863"}).json()
    b = client.get("/api/kg/query/q3", params={"event_id": "event:Kelmarsh_6:L864"}).json()
    assert a["event_id"] == "event:Kelmarsh_6:L863" and b["event_id"] == "event:Kelmarsh_6:L864"
    assert a["count"] == b["count"] == 9 and a["rows"] == b["rows"]          # same sampling window / 两条告警使用相同的采样时间窗。
    assert "1050" in a["note"] and "3570" in b["note"]
    assert [x["event_id"] for x in a["same_second"]] == ["event:Kelmarsh_6:L864"]
    assert '"event:Kelmarsh_6:L864"' in b["sparql"]
    # without an id: the first alarm of that second, never an error
    # 省略 ID 时返回该秒的首条告警。
    c = client.get("/api/kg/query/q3", params={"turbine": 6, "event_start": "2021-02-05 08:40:36"}).json()
    assert c["event_id"] == "event:Kelmarsh_6:L863"


# /api/kg/status names the kelmarsh_kg commit it reads and the SHA-256 of the RDF export it loaded;
# both must match the files on disk (git rev-parse HEAD, hashlib over the .nt.gz).
# /api/kg/status 给出读取的课程仓库提交号和已载入 RDF 导出文件的 SHA-256；两者都必须与磁盘上的文件一致。
def test_status_names_commit_and_export_hash(client):
    import hashlib
    import subprocess
    client.get("/api/kg/query/q2")          # make sure the store is loaded / 确保 RDF 存储已载入
    s = client.get("/api/kg/status").json()
    kg_rdf, _ = store.rdf_modules()
    assert s["loaded"] and s["export_file"] == "output/rdf/kelmarsh_task1.nt.gz"
    assert s["export_sha256"] == hashlib.sha256(kg_rdf.NT_EXPORT.read_bytes()).hexdigest()
    head = subprocess.run(["git", "-C", str(store.KG_DIR), "rev-parse", "HEAD"], capture_output=True, text=True)
    if head.returncode == 0:
        assert s["kg_commit"] == head.stdout.strip() and s["kg_commit_short"] == s["kg_commit"][:7]
        assert isinstance(s["kg_dirty"], bool)


# The Q3 note counts 13 signal columns (time and source line are not signals).
# Q3 说明统计的是 13 个信号列（时间和来源行不算信号）。
def test_q3_note_counts_13_signals(client):
    q = client.get("/api/kg/query/q3").json()
    assert "9 SCADA timestamps x 13 signals" in q["note"] and q["event_start"] == "2021-02-05 08:33:07"


# Interval-start assumption (kelmarsh_kg/data/dataset_meta.json): L842 at 08:33:07 falls in the row
# stamped 08:30 (SCADA line 5102), i.e. [08:30, 08:40) UTC; the API gives it for the chart band and
# the note says it is an inference. A stamp exactly on 10 minutes belongs to the interval it starts.
# 区间起点假设（kelmarsh_kg/data/dataset_meta.json）：08:33:07 的 L842 落在时间戳 08:30 的行（SCADA 第 5102 行），
# 即 [08:30, 08:40) UTC；接口返回它供图表画背景带，说明文字注明这是推断。恰好在整 10 分钟的时刻属于它开始的区间。
def test_q3_alarm_interval_is_row_5102(client):
    q = client.get("/api/kg/query/q3", params={"event_id": "event:Kelmarsh_6:L842"}).json()
    assert q["alarm_interval"] == {"row_time": "2021-02-05 08:30:00", "start": "2021-02-05 08:30:00",
                                   "end": "2021-02-05 08:40:00", "scada_source_line": 5102,
                                   "assumption": "interval_start (inferred from the data)"}
    assert "row stamped 08:30:00 (SCADA line 5102), which covers [08:30:00, 08:40:00) UTC" in q["note"]
    assert "inferred from the data" in q["note"] and "not a cause" in q["note"]
    w = q["window_events"]
    assert len(w) == 16 and sum(e["code"] == 1050 for e in w) == 10
    ids = [e["event_id"] for e in w]
    assert ids.index("event:Kelmarsh_6:L863") + 1 == ids.index("event:Kelmarsh_6:L864")
    assert w[-1]["event_id"] == "event:Kelmarsh_6:L874" and w[-1]["end"] == "2021-02-08 13:56:12"
    assert "rdf/queries/q3_window_events.rq" in q["sparql_files"] and "?eventStart + ?after" in q["window_sparql"]
    edge = store.alarm_interval("2021-02-05 08:30:00", __import__("pandas").DataFrame())
    assert (edge["start"], edge["end"], edge["scada_source_line"]) == ("2021-02-05 08:30:00", "2021-02-05 08:40:00", None)


# With ?turbine=, the observation counts are for that turbine only; the two turbines add up to the total (413,879).
# 带 ?turbine= 时只统计该风机的观测数；两台风机相加等于总数（413,879）。
def test_signal_counts_per_turbine(client):
    both = {s["id"]: s["observations"] for s in client.get("/api/kg/signals").json()}
    k1 = {s["id"]: s["observations"] for s in client.get("/api/kg/signals", params={"turbine": 1}).json()}
    k6 = {s["id"]: s["observations"] for s in client.get("/api/kg/signals", params={"turbine": 6}).json()}
    assert all(k1[i] + k6[i] == both[i] for i in both)
    assert sum(both.values()) == 413879


# ---------------------------------------------------------------- Task 2 in the web app
# Task 2 在网页中的部分
task2 = pytest.mark.skipif(not store.TASK2_NT.exists(), reason="Task2/out/rdf/kelmarsh_task2.nt not built")


@task2
def test_task2_is_kept_out_of_task1_queries(client):
    """The Task 2 facts sit in their own named graph: Task 1 queries (default graph) do not see them,
    the Task 2 queries (union) do. So every Task 1 answer stays the submitted one.
    Task 2 事实在单独的命名图中：Task 1 查询（默认图）看不到，Task 2 查询（并集）能看到。"""
    q = "SELECT (COUNT(*) AS ?n) WHERE { ?c km:hasMention ?m }"
    assert store.sparql(q)[0]["n"] == 0
    assert store.sparql_union(q)[0]["n"] > 0
    assert client.get("/api/kg/query/q2", params={"code": 1050}).json()["count"] == 10
    assert client.get("/api/kg/status").json()["task2"]["triples"] > 0


@task2
def test_task2_event_path(client):
    """Report example L842 (code 1050, a development text, not a held-out one): the message gives
    mentions linked to entities, and the diagram has both Task 1 and text-extracted edges.
    报告示例 L842（代码 1050，属于开发集而非留出样本）：原文给出已对齐的提及，关系图同时有 Task 1 边和文本抽取边。"""
    r = client.get("/api/kg/task2/event", params={"event_id": "event:Kelmarsh_6:L842"}).json()
    assert r["available"] and r["found"] and r["text_id"] == "msg:1050"
    assert r["mentions"] and all(m["file"] and m["line"] for m in r["mentions"])
    layers = {e["layer"] for e in r["graph"]["edges"]}
    assert {"task1", "text"} <= layers
    assert r["sparql_files"] == ["Task2/rdf/queries/q5_signals.rq"]
    assert client.get("/api/kg/task2/event", params={"event_id": "bad"}).status_code == 422


@task2
def test_task2_evaluation_matches_the_report(client):
    """The evaluation page reads the Task 2 result files; its numbers are those of the report
    (Table 4 and Table 9). / 评估页读取 Task 2 结果文件，数字与报告表 4、表 9 相同。"""
    assert "/evaluation" in client.get("/checks").text
    assert client.get("/evaluation").status_code == 200
    r = client.get("/api/kg/task2/evaluation").json()
    assert r["available"]
    b, l = r["methods"]["baseline"], r["methods"]["llm"]
    assert (b["relations"]["all"]["f1"], l["relations"]["all"]["f1"]) == (0.917, 0.995)
    assert (b["entities"]["all"]["f1"], l["entities"]["all"]["f1"]) == (0.952, 0.988)
    assert (b["matching"]["correct"], b["matching"]["checked"], l["matching"]["correct"]) == (44, 47, 53)
    assert sum(e["method"] == "baseline" for e in r["errors"]) == 28
    assert sum(e["method"] == "llm" for e in r["errors"]) == 3
    assert [f["events"] for f in r["funnel"]] == [547, 395, 162, 16, 15]
    assert [f["codes"] for f in r["funnel"]] == [58, 44, 21, 7, 6]
    assert r["channels"][0]["total_events"] == 15
    assert r["channels"][-1]["total_events"] == 159


@task2
def test_q4_before_and_after_task2(client):
    """Q4 runs the Task 2 files q4.rq and q4_components.rq: on the Task 1 graph alone no code is linked
    to a part; with Task 2 the numbers are those of the report (Section 9) and of 06_queries.py, with
    one row per code (the union of the two graphs must not repeat rows).
    Q4 运行 Task 2 的 q4.rq 和 q4_components.rq：只用 Task 1 时没有代码关联到部件；加上 Task 2 后数字与报告
    第 9 节和 06_queries.py 相同，每个代码一行（两个图的并集不得产生重复行）。"""
    before = client.get("/api/kg/query/q4", params={"graph": "task1"}).json()
    assert before["stats"]["codes"] == 58 and before["stats"]["with_component"] == 0 and before["components"] == []
    after = client.get("/api/kg/query/q4", params={"graph": "task2"}).json()
    st = after["stats"]
    assert (st["codes"], st["with_component"], st["with_condition"], st["components"], st["without_component"]) == (58, 44, 45, 30, 14)
    assert len({r["code"] for r in after["rows"]}) == len(after["rows"]) == 58
    assert after["sparql_files"] == ["Task2/rdf/queries/q4.rq", "Task2/rdf/queries/q4_components.rq"]
    l842 = next(r for r in after["rows"] if r["code"] == 1050)
    assert "component:drivetrain" in l842["components"] and "condition:oscillation" in l842["conditions"]
    assert client.get("/api/kg/query/q4", params={"graph": "x"}).status_code == 422
