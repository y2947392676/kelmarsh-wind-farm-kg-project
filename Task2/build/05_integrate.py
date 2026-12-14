"""Add the facts extracted from text to the Task 1 graph (as a separate RDF file that loads next to it).

    python 05_integrate.py                    # facts of the LLM method (out/llm_validated.jsonl)
    python 05_integrate.py --method baseline  # facts of the baseline instead

Input:  Task 1 graph export (Task1/kelmarsh_kg/output/nodes.csv.gz), data/texts.csv,
        data/component_catalogue.csv, data/condition_types.csv, the chosen method output,
        data/source/Kelmarsh_WT_static.csv and Kelmarsh_WT_dataSignalMapping.csv (Zenodo 16807551).
Output: out/graph/task2_nodes.csv, task2_edges.csv, task2_properties.csv, integration_log.md, unresolved.csv
        out/rdf/kelmarsh_task2.nt  (N-Triples; load together with Task1 .../kelmarsh_task1.nt.gz)

Rules
- Task 1 nodes are not changed. New nodes: the catalogue components that Task 1 does not have,
  19 Condition nodes, and the signals of the mapping file that are not among the 13 Task 1 signals.
  The 13 Task 1 signals are aligned by name (Greenbyte title = Task 1 signal name).
- Every extracted relationship is written once as a plain triple (for queries) and once per supporting
  text as an rdf:Statement with: source row of the text, the text, the spans, method, evidence =
  "text_extraction". PART_OF comes from the catalogue (evidence = "catalogue").
- Every extracted name is a Mention node (schema of the proposal, section 4): EventCode or Signal
  -HAS_MENTION-> Mention -REFERS_TO-> Component or Condition. The Mention keeps the exact span(s) and the
  text's source row. A name the method left unresolved ("?") is a Mention without REFERS_TO and adds no
  other link; it is also listed in unresolved.csv. MENTIONS / INDICATES are kept as shortcuts.
- Source identifiers (proposal: turbine:KWF6, signal:456): the turbine aliases, manufacturer, rated power,
  hub height, rotor diameter and commissioning date come from the static turbine CSV, and the Greenbyte
  signal id and manufacturer name of the 13 Task 1 signals from the signal mapping CSV. Each is a plain
  triple plus an rdf:Statement with its source row (evidence = "source_field"); Task 1 ids are kept.
- The file is validated with SHACL (rdf/shapes_task2.ttl) before the script ends.

第 5 步：把从文本中抽取的事实加入 Task 1 图谱（写成一个单独的 RDF 文件，与 Task 1 图谱一起载入）。

    python 05_integrate.py                    # 使用 LLM 方法的事实（out/llm_validated.jsonl）
    python 05_integrate.py --method baseline  # 改用基线方法的事实

输入：Task 1 图谱导出（Task1/kelmarsh_kg/output/nodes.csv.gz）、data/texts.csv、data/component_catalogue.csv、
      data/condition_types.csv、所选方法的输出、data/source/Kelmarsh_WT_static.csv 和
      Kelmarsh_WT_dataSignalMapping.csv（Zenodo 16807551）。
输出：out/graph/task2_nodes.csv、task2_edges.csv、task2_properties.csv、integration_log.md、unresolved.csv，
      以及 out/rdf/kelmarsh_task2.nt（N-Triples 格式；与 Task 1 的 kelmarsh_task1.nt.gz 一起载入）。

规则
- 不修改 Task 1 的节点。新增节点包括：Task 1 中没有的目录部件、19 个 Condition（状态）节点，以及映射文件中
  不属于 Task 1 那 13 个信号的其他信号。Task 1 的 13 个信号按名字对齐（Greenbyte 标题 = Task 1 信号名）。
- 每条抽取出的关系写两次：一次写成普通三元组（供查询使用）；再为每条支持它的文本写一个 rdf:Statement，
  记录文本的来源行、文本本身、原文片段、方法和 evidence = "text_extraction"。PART_OF 来自部件目录
  （evidence = "catalogue"）。
- 每个抽取出的名称是一个 Mention 节点（proposal 第 4 节的模式）：EventCode 或 Signal -HAS_MENTION-> Mention
  -REFERS_TO-> Component 或 Condition。Mention 保存准确的原文片段和文本的来源行。方法无法确定所指的名称（"?"）
  是一个没有 REFERS_TO 的 Mention，不增加任何其他关系，并列入 unresolved.csv。MENTIONS / INDICATES 作为
  捷径关系保留。
- 源数据标识符（proposal 中的 turbine:KWF6、signal:456）：风机别名、制造商、额定功率、轮毂高度、风轮直径和
  投运日期来自静态风机表；Task 1 那 13 个信号的 Greenbyte 编号和厂家名称来自信号映射表。每项都写成一个普通
  三元组，外加一个记录来源行的 rdf:Statement（evidence = "source_field"）；Task 1 原有的编号保持不变。
- 脚本结束前用 SHACL（rdf/shapes_task2.ttl）校验输出文件。

Why a separate file: Task 1 was accepted as submitted (tag task1-final). Writing Task 2 into its own
file means the Task 1 graph and its answers never change; the web app even loads it into its own
named graph. Q4 and Q5 load both files into one store (06_queries.py).
为什么写成单独的文件：Task 1 已按提交版本通过（标签 task1-final）。Task 2 写入自己的文件，Task 1 图谱和它的
答案就永远不会被改动；网页甚至把它载入一个单独的命名图。Q4 和 Q5 把两个文件载入同一个存储（06_queries.py）。
"""
from __future__ import annotations

import csv
import gzip
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

from t2common import KG, OUT, T2, UNRESOLVED, catalogue, condition_types, load_jsonl, read_csv, texts

# ---- namespaces / 命名空间
# The same base IRI as Task 1: km: for the ontology terms, kd: for the data (node) IRIs. Using the
# same namespaces is what lets the Task 2 triples connect to existing Task 1 nodes such as
# <.../id/code/1050> without any mapping.
# 与 Task 1 相同的基础 IRI：km: 用于本体术语，kd: 用于数据（节点）IRI。正因为命名空间相同，Task 2 的三元组
# 才能不经任何映射就连接到 Task 1 已有的节点，例如 <.../id/code/1050>。
BASE = "https://github.com/y2947392676/kelmarsh-wind-farm-kg/"     # same namespaces as Task 1 / 与 Task 1 相同
KM, KD = BASE + "ontology#", BASE + "id/"
# standard W3C vocabularies: RDF, RDFS, PROV-O (provenance), SKOS (concept schemes), Dublin Core
# terms (identifiers), SSN and XSD (literal datatypes)
# 标准 W3C 词汇：RDF、RDFS、PROV-O（来源）、SKOS（概念体系）、Dublin Core（标识符）、SSN 和 XSD（字面量数据类型）
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
PROV, SKOS, DCT = "http://www.w3.org/ns/prov#", "http://www.w3.org/2004/02/skos/core#", "http://purl.org/dc/terms/"
SSN = "http://www.w3.org/ns/ssn/"
XSD = "http://www.w3.org/2001/XMLSchema#"
RDF_DIR = T2 / "rdf"
NT_OUT = OUT / "rdf" / "kelmarsh_task2.nt"
GRAPH_DIR = OUT / "graph"

# relationship name in the property graph (CSV) -> RDF predicate
# 属性图（CSV）中的关系名 -> RDF 谓词
PRED = {"MENTIONS": KM + "mentions", "INDICATES": KM + "indicates", "HAS_CONDITION": KM + "hasCondition",
        "MEASURES_ON": KM + "measuresOn", "MEASURED_BY": KM + "measuredBy", "PART_OF": KM + "partOf",
        "HAS_MENTION": KM + "hasMention", "REFERS_TO": KM + "refersTo"}
# node type -> RDF class
# 节点类型 -> RDF 类
CLASS = {"Component": KM + "Component", "Condition": KM + "Condition", "Signal": KM + "Signal",
         "Mention": KM + "Mention"}
# two source tables of the Kelmarsh dataset, copied into Task2/data/source/
# Kelmarsh 数据集中的两张源表，已复制到 Task2/data/source/
STATIC = T2 / "data" / "source" / "Kelmarsh_WT_static.csv"
MAPPING = T2 / "data" / "source" / "Kelmarsh_WT_dataSignalMapping.csv"
# static CSV column -> (property, xsd datatype or None)
# 静态风机表的列 -> (属性名, xsd 数据类型或 None)。None 表示普通字符串；"decimal" 表示数值，查询时可比较大小。
STATIC_PROPS = {"Alternative Title": ("alias", None), "Identity": ("alias", None),
                "Manufacturer": ("manufacturer", None), "Rated power (kW)": ("ratedPowerKW", "decimal"),
                "Hub Height (m)": ("hubHeightM", "decimal"), "Rotor Diameter (m)": ("rotorDiameterM", "decimal"),
                "Commercial Operations Date": ("commercialOperationsDate", None)}
# which output file each method wrote, and the name recorded in the graph for every extracted fact
# (km:method), so a query can always tell which method produced a relation
# 每种方法写出的文件，以及图中每条抽取事实记录的方法名（km:method），查询时总能知道某条关系是哪个方法产生的
METHOD_FILE = {"llm": OUT / "llm_validated.jsonl", "baseline": OUT / "baseline_raw.jsonl"}
METHOD_NAME = {"llm": "schema-constrained LLM extraction (Claude Opus 5.5, run 2026-12-01)",
               "baseline": "catalogue aliases and cue-word rules"}


# node id -> IRI, the same rule as Task 1: "component:gear_bearing" -> <.../id/component/gear_bearing>.
# The part after the first ":" is URL-encoded, so ids with spaces or other characters stay valid IRIs.
# 节点编号 -> IRI，规则与 Task 1 相同："component:gear_bearing" -> <.../id/component/gear_bearing>。
# 第一个 ":" 之后的部分做 URL 编码，含空格或其他字符的编号也能成为合法的 IRI。
def node_iri(nid: str) -> str:
    kind, rest = nid.split(":", 1)
    return f"{KD}{kind}/{quote(rest, safe=':-_.~')}"


# IRI of one source row, e.g. <.../id/row/Kelmarsh_WT_static.csv/L7>. The same row is one node, however
# many facts cite it.
# 一个来源行的 IRI，例如 <.../id/row/Kelmarsh_WT_static.csv/L7>。无论有多少事实引用它，同一行只有一个节点。
def row_iri(f: str, line: int) -> str:
    return f"{KD}row/{quote(f, safe='-_.~')}/L{int(line)}"


# lit(value, datatype) -> an N-Triples literal; backslashes, quotes and newlines are escaped as the
# N-Triples grammar requires. With a datatype the literal is typed, e.g. "2050"^^xsd:decimal.
# lit(值, 数据类型) -> N-Triples 字面量；按照 N-Triples 语法转义反斜杠、引号和换行。给出数据类型时生成带类型的
# 字面量，例如 "2050"^^xsd:decimal。
def lit(v, dtype=None) -> str:
    s = str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{s}"' if dtype is None else f'"{s}"^^<{XSD}{dtype}>'


# The Task 1 nodes that Task 2 connects to: turbines, signals, components and event codes. They are
# only read (ids, names, types), never rewritten.
# Task 2 要连接的 Task 1 节点：风机、信号、部件和告警代码。这里只读取它们（编号、名称、类型），从不改写。
def task1_nodes() -> dict[str, dict]:
    with gzip.open(KG / "output" / "nodes.csv.gz", "rt", encoding="utf-8") as fh:
        return {r["id"]: r for r in csv.DictReader(fh) if r["type"] in ("Turbine", "Signal", "Component", "EventCode")}


# build(method) -> (new nodes incl. mentions, edges, unresolved names, Task 1 nodes, signal id map)
# This is the heart of the integration: it turns the per-text extraction records into graph nodes and
# edges. Edges are rows of a property graph (rel, source, target + provenance columns); write_rdf()
# turns them into RDF afterwards.
# build(方法) -> (新节点及提及、边、未解析名称、Task 1 节点、信号编号对照)
# 这是整合的核心：把每条文本的抽取记录转换成图的节点和边。边是属性图中的行（关系、起点、终点 + 来源列）；
# 之后由 write_rdf() 转换为 RDF。
def build(method: str = "llm"):
    txt, cat, conds = texts(), catalogue(), condition_types()
    t1 = task1_nodes()
    recs = load_jsonl(METHOD_FILE[method])
    # line number of each catalogue row (i + 2 because line 1 of the CSV is the header), used as the
    # source row of catalogue facts
    # 目录每一行的行号（i + 2，因为 CSV 第 1 行是表头），用作目录事实的来源行
    cat_rows = {r["component_id"]: i + 2 for i, r in enumerate(read_csv(T2 / "data" / "component_catalogue.csv"))}
    cond_rows = {r["condition_type"]: i + 2 for i, r in enumerate(read_csv(T2 / "data" / "condition_types.csv"))}

    # ---- signal alignment: mapping-file signal -> graph signal id
    # ---- 信号对齐：映射文件中的信号 -> 图中的信号编号
    # The 13 Task 1 signals already exist as nodes (signal:drive_train_acceleration ...), so they are
    # matched by name and reused. The other 47 signal names get new nodes with an id built from their
    # Greenbyte number (signal:gb_<id>), plus manufacturer name and unit.
    # Task 1 的 13 个信号已经是图中的节点（signal:drive_train_acceleration 等），所以按名字匹配并复用。
    # 其余 47 个信号名新建节点，编号由 Greenbyte 编号构成（signal:gb_<编号>），并带上厂家名称和单位。
    t1_by_name = {d["name"]: nid for nid, d in t1.items() if d["type"] == "Signal"}
    sig_id, nodes = {}, []
    for tid, t in txt.items():
        if t["kind"] != "signal":
            continue
        if t["task1_signal"] == "yes":
            if t["text"] not in t1_by_name:
                sys.exit(f"Task 1 signal not found by name: {t['text']!r}")
            sig_id[tid] = t1_by_name[t["text"]]
        else:
            nid = "signal:gb_" + t["subject_id"].split(":", 1)[1]
            sig_id[tid] = nid
            nodes.append({"id": nid, "type": "Signal", "name": t["text"], "manufacturer_name": t["text_2"],
                          "unit": t["unit"], "greenbyte_signal_id": t["subject_id"].split(":", 1)[1],
                          "source_file": t["source_file"], "source_line": t["source_line"]})
    # catalogue components that Task 1 does not have yet (Task 1 had only the few parts of its manual
    # table); the ones it has are reused as they are
    # Task 1 中还没有的目录部件（Task 1 只有人工映射表中的少数部件）；已有的部件原样复用
    for cid, c in cat.items():
        if f"component:{cid}" not in t1:
            nodes.append({"id": f"component:{cid}", "type": "Component", "name": c["name"],
                          "source_file": "component_catalogue.csv", "source_line": cat_rows[cid]})
    # one node per condition type (19), with its class (abnormal / operational) and meaning
    # 每种状态类型一个节点（共 19 个），带有它的类别（abnormal 异常 / operational 运行）和含义
    for ct, c in conds.items():
        nodes.append({"id": f"condition:{ct}", "type": "Condition", "name": ct.replace("_", " "),
                      "condition_class": c["class"], "meaning": c["meaning"],
                      "source_file": "condition_types.csv", "source_line": cond_rows[ct]})

    # ---- relationships
    # ---- 关系
    edges, unresolved = [], []
    # PART_OF comes from the catalogue, not from text: e.g. gear_bearing PART_OF gearbox. It lets a
    # query move from a small part to the larger part that has a signal.
    # PART_OF 来自部件目录而不是文本：例如 gear_bearing PART_OF gearbox。它让查询能从小部件走到有信号的上级部件。
    for cid, c in cat.items():
        if c["part_of"]:
            edges.append({"rel": "PART_OF", "source": f"component:{cid}", "target": f"component:{c['part_of']}",
                          "evidence": "catalogue", "source_file": "component_catalogue.csv",
                          "source_line": cat_rows[cid], "text_id": "", "text": "", "spans": "", "method": ""})
    mentions = []
    for tid, r in sorted(recs.items()):
        t = txt[tid]
        # provenance shared by every edge that comes from this text
        # 来自这条文本的所有边共用的来源信息
        base = {"evidence": "text_extraction", "source_file": t["source_file"], "source_line": t["source_line"],
                "text_id": tid, "text": t["text"] + (" | " + t["text_2"] if t["text_2"] else ""), "method": method}
        spans = {c["id"]: c["spans"] for c in r["components"]}
        cspans = {c["type"]: c["spans"] for c in r["conditions"]}
        # the node the text belongs to: the EventCode for a message, the Signal for a signal name
        # 文本所属的节点：告警原文属于 EventCode，信号名属于 Signal
        owner = t["subject_id"] if t["kind"] == "message" else sig_id[tid]

        # Mentions. Every extracted name, resolved or not, becomes mention:<text>:<n>, numbered in the
        # order components-then-conditions of the record. Example for msg:1050 "Drivetrain oscillations":
        #   code:1050 -HAS_MENTION-> mention:msg:1050:1 ("Drivetrain") -REFERS_TO-> component:drivetrain
        #   code:1050 -HAS_MENTION-> mention:msg:1050:2 ("oscillations") -REFERS_TO-> condition:oscillation
        # 提及。每个抽取出的名称（无论是否解析）都成为 mention:<文本>:<序号>，按记录中先部件后状态的顺序编号。
        # 以 msg:1050 "Drivetrain oscillations" 为例：
        #   code:1050 -HAS_MENTION-> mention:msg:1050:1（"Drivetrain"）-REFERS_TO-> component:drivetrain
        #   code:1050 -HAS_MENTION-> mention:msg:1050:2（"oscillations"）-REFERS_TO-> condition:oscillation
        items = [("component", c["spans"], c["id"]) for c in r["components"]] + \
                [("condition", c["spans"], c["type"]) for c in r["conditions"]]
        for k, (kind, sp, target) in enumerate(items):
            mid = f"mention:{tid}:{k + 1}"
            resolved = target != UNRESOLVED
            mentions.append({"id": mid, "type": "Mention", "name": " | ".join(sp), "text_id": tid,
                             "mention_kind": kind, "resolution": "resolved" if resolved else "unresolved",
                             "source_file": t["source_file"], "source_line": t["source_line"]})
            edges.append({**base, "rel": "HAS_MENTION", "source": owner, "target": mid, "spans": " | ".join(sp)})
            # an unresolved name gets no REFERS_TO: the graph records that the text names something,
            # but does not guess what
            # 未解析的名称没有 REFERS_TO：图中记录了文本提到某个东西，但不去猜它是什么
            if resolved:
                edges.append({**base, "rel": "REFERS_TO", "source": mid, "spans": " | ".join(sp),
                              "target": f"component:{target}" if kind == "component" else f"condition:{target}"})
        for c in r["components"]:
            if c["id"] == UNRESOLVED:
                unresolved.append({"text_id": tid, "text": base["text"], "spans": " | ".join(c["spans"]),
                                   "note": r.get("notes", "")})
        if t["kind"] == "message":
            # Shortcut edges for an alarm message: code MENTIONS component, code INDICATES condition,
            # and component HAS_CONDITION condition as stated in the message. They repeat what the
            # mentions say in one step; SHACL checks that both always agree (shapes_task2.ttl).
            # 告警原文的捷径关系：代码 MENTIONS 部件，代码 INDICATES 状态，以及原文所说的部件 HAS_CONDITION 状态。
            # 它们用一步表达提及路径的内容；SHACL 检查两者始终一致（shapes_task2.ttl）。
            for c in r["components"]:
                if c["id"] != UNRESOLVED:
                    edges.append({**base, "rel": "MENTIONS", "source": t["subject_id"],
                                  "target": f"component:{c['id']}", "spans": " | ".join(c["spans"])})
            for c in r["conditions"]:
                edges.append({**base, "rel": "INDICATES", "source": t["subject_id"],
                              "target": f"condition:{c['type']}", "spans": " | ".join(c["spans"])})
            for cid, ct in r["has_condition"]:
                edges.append({**base, "rel": "HAS_CONDITION", "source": f"component:{cid}",
                              "target": f"condition:{ct}", "spans": " | ".join(spans[cid] + cspans[ct])})
        else:
            # For a signal name: the signal MEASURES_ON a component (it measures a quantity of that
            # part, e.g. a bearing temperature) or is MEASURED_BY a component (the part is the sensor,
            # e.g. an anemometer). The Greenbyte id is kept on the statement for tracing.
            # 信号名：信号 MEASURES_ON 某部件（测量该部件的某个量，例如轴承温度），或 MEASURED_BY 某部件
            # （该部件本身就是传感器，例如风速计）。Greenbyte 编号记在 Statement 上，便于追溯。
            for rel, key in (("MEASURES_ON", "measures_on"), ("MEASURED_BY", "measured_by")):
                for cid in r[key]:
                    edges.append({**base, "rel": rel, "source": sig_id[tid], "target": f"component:{cid}",
                                  "spans": " | ".join(spans[cid]),
                                  "greenbyte_signal_id": t["subject_id"].split(":", 1)[1]})
    return nodes + mentions, edges, unresolved, t1, sig_id


def property_facts(t1) -> list[dict]:
    """Source identifiers and turbine data that Task 1 did not import, each with its source row.

    Task 1 没有导入的源数据标识符和风机数据，每一项都带有来源行。

    The proposal asked that a turbine can be found by its other names (e.g. KWF6, SEN 93425) and a
    signal by its Greenbyte number (e.g. 456). These come straight from source columns, not from text
    extraction, so they get evidence = "source_field".
    proposal 要求风机能用别名（例如 KWF6、SEN 93425）找到，信号能用 Greenbyte 编号（例如 456）找到。这些值直接
    来自源数据的列，而不是文本抽取，所以 evidence = "source_field"。
    """
    facts = []
    rows = read_csv(STATIC)
    for i, r in enumerate(rows):
        # the file starts with a byte-order mark, so the first column may be read as "\ufeffTitle"
        # 文件以 BOM 开头，第一列的列名可能被读成 "\ufeffTitle"
        title = r.get("Title") or r.get("\ufeffTitle")
        nid = "turbine:" + title.replace(" ", "_")
        # only the two turbines in the Task 1 scope
        # 只处理 Task 1 范围内的两台风机
        if nid not in ("turbine:Kelmarsh_1", "turbine:Kelmarsh_6"):
            continue
        for col, (prop, dt) in STATIC_PROPS.items():
            facts.append({"node": nid, "property": prop, "value": r[col], "datatype": dt or "",
                          "source_file": STATIC.name, "source_line": i + 2})
    # Greenbyte number and manufacturer name for the 13 existing Task 1 signals (the 47 new signal
    # nodes already carry them, see build())
    # 为 Task 1 已有的 13 个信号补上 Greenbyte 编号和厂家名称（47 个新信号节点已经带有这些属性，见 build()）
    t1_by_name = {d["name"]: nid for nid, d in t1.items() if d["type"] == "Signal"}
    for i, r in enumerate(read_csv(MAPPING)):
        title = r.get("Greenbyte Title")
        if title in t1_by_name:
            gid = r.get("Greenbyte Signal ID") or r.get("\ufeffGreenbyte Signal ID")
            for prop, val in (("greenbyteSignalId", gid), ("manufacturerName", r["Manufacturer Title"])):
                facts.append({"node": t1_by_name[title], "property": prop, "value": val, "datatype": "",
                              "source_file": MAPPING.name, "source_line": i + 2})
    return facts


# write_rdf(nodes, edges, method, path, facts) -> number of triples written
# Turns the property-graph rows into N-Triples. Three kinds of output:
#   1. node triples: type, dcterms:identifier, label, prov:wasDerivedFrom <source row>, plus the
#      properties of mentions, signals and conditions;
#   2. edge triples: one plain triple per distinct (subject, predicate, object), which is what the
#      Q4/Q5 queries follow, and one rdf:Statement per supporting text that says where it came from
#      (source row, text, spans, method). This "reification" keeps provenance per fact, as in Task 1;
#   3. property facts from the source tables, also with a Statement.
# The lines are sorted and deduplicated, so the same input always gives the same file byte for byte.
# write_rdf(节点, 边, 方法, 路径, 属性事实) -> 写出的三元组数量
# 把属性图的行转换为 N-Triples。输出分三类：
#   1. 节点三元组：类型、dcterms:identifier、标签、prov:wasDerivedFrom <来源行>，以及提及、信号和状态的属性；
#   2. 边三元组：每个不同的 (主语, 谓词, 宾语) 写一个普通三元组，Q4/Q5 查询走的就是这些；再为每条支持它的文本
#      写一个 rdf:Statement，说明它从哪里来（来源行、文本、原文片段、方法）。这种“实体化”像 Task 1 一样为
#      每条事实保留来源；
#   3. 来自源数据表的属性事实，同样带一个 Statement。
# 所有行排序并去重，相同的输入总是得到字节完全相同的文件。
def write_rdf(nodes, edges, method, path=NT_OUT, facts=()) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines, rows = [], set()
    T = lambda s, p, o: lines.append(f"<{s}> <{p}> {o} .")   # add one triple / 添加一个三元组
    I = lambda x: f"<{x}>"                                    # IRI in angle brackets / 用尖括号包住 IRI

    # row(file, line) -> the source-row node, created once with its file name and line number
    # row(文件, 行号) -> 来源行节点；只创建一次，带有文件名和行号
    def row(f, n):
        r = row_iri(f, n)
        if r not in rows:
            rows.add(r)
            T(r, RDF + "type", I(KM + "SourceRow"))
            T(r, KM + "sourceFile", lit(f)); T(r, KM + "sourceLine", lit(int(n), "positiveInteger"))
        return I(r)

    # 1. nodes / 节点
    for n in nodes:
        s = node_iri(n["id"])
        T(s, RDF + "type", I(CLASS[n["type"]]))
        T(s, DCT + "identifier", lit(n["id"]))
        T(s, RDFS + "label", lit(n["name"]))
        T(s, PROV + "wasDerivedFrom", row(n["source_file"], n["source_line"]))
        if n["type"] == "Mention":
            # one km:span per alternative span, the text id, component/condition, resolved/unresolved
            # 每个原文片段一个 km:span，以及文本编号、种类（部件/状态）、是否已解析
            for sp in n["name"].split(" | "):
                T(s, KM + "span", lit(sp))
            T(s, KM + "textId", lit(n["text_id"]))
            T(s, KM + "mentionKind", lit(n["mention_kind"]))
            T(s, KM + "resolution", lit(n["resolution"]))
        if n["type"] == "Signal":
            T(s, KM + "manufacturerName", lit(n["manufacturer_name"]))
            T(s, KM + "greenbyteSignalId", lit(n["greenbyte_signal_id"]))
            if n["unit"]:
                T(s, KM + "unit", lit(n["unit"]))
        if n["type"] == "Condition":
            # conditions also form a SKOS concept scheme, like the Task 1 event codes
            # 状态也组成一个 SKOS 概念体系，与 Task 1 的告警代码一样
            T(s, RDF + "type", I(SKOS + "Concept"))
            T(s, SKOS + "inScheme", I(KM + "ConditionScheme"))
            T(s, KM + "conditionClass", lit(n["condition_class"]))
            T(s, SKOS + "definition", lit(n["meaning"]))
    # 2. edges / 边
    plain = set()
    for e in edges:
        s, o, p = node_iri(e["source"]), node_iri(e["target"]), PRED[e["rel"]]
        # plain triple only once, even if several texts state it
        # 普通三元组只写一次，即使有多条文本陈述它
        if (s, p, o) not in plain:
            plain.add((s, p, o)); T(s, p, I(o))
        # the statement IRI names the relation, the text and both ends, so each (text, fact) is one node
        # Statement 的 IRI 包含关系名、文本和两端，因此每个（文本, 事实）组合是一个节点
        st = f"{KD}link/{e['rel'].lower()}/{quote(e['text_id'] or 'catalogue', safe=':-_.~')}/" \
             f"{quote(e['source'], safe=':-_.~')}/{quote(e['target'], safe=':-_.~')}"
        T(st, RDF + "type", I(RDF + "Statement"))
        T(st, RDF + "subject", I(s)); T(st, RDF + "predicate", I(p)); T(st, RDF + "object", I(o))
        T(st, PROV + "wasDerivedFrom", row(e["source_file"], e["source_line"]))
        T(st, KM + "evidence", lit(e["evidence"]))
        if e["evidence"] == "text_extraction":
            T(st, KM + "sourceText", lit(e["text"]))
            T(st, KM + "textId", lit(e["text_id"]))
            for sp in e["spans"].split(" | "):
                T(st, KM + "span", lit(sp))
            T(st, KM + "method", lit(METHOD_NAME[method]))
            if e.get("greenbyte_signal_id"):
                T(st, KM + "greenbyteSignalId", lit(e["greenbyte_signal_id"]))
    # 3. property facts from the source tables / 来自源数据表的属性事实
    for f in facts:
        s, p = node_iri(f["node"]), KM + f["property"]
        o = lit(f["value"], f["datatype"] or None)
        T(s, p, o)
        st = f"{KD}link/property/{quote(f['node'], safe=':-_.~')}/{f['property']}/{quote(f['value'], safe='-_.~')}"
        T(st, RDF + "type", I(RDF + "Statement"))
        T(st, RDF + "subject", I(s)); T(st, RDF + "predicate", I(p)); T(st, RDF + "object", o)
        T(st, PROV + "wasDerivedFrom", row(f["source_file"], f["source_line"]))
        T(st, KM + "evidence", lit("source_field"))
    # sorted + deduplicated, LF line endings: a stable file whose SHA-256 the web footer shows
    # 排序、去重、LF 换行：文件内容稳定，网页页脚显示的就是它的 SHA-256
    lines = sorted(set(lines))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return len(lines)


def shacl(t1) -> tuple[bool, str]:
    """Validate the Task 2 file; the Task 1 nodes it points to are typed from the Task 1 export.

    校验 Task 2 文件；它指向的 Task 1 节点的类型从 Task 1 导出中补上。

    The Task 2 file alone does not say that <.../id/code/1050> is an EventCode (that triple is in the
    Task 1 file). The shapes check, for example, that HAS_MENTION starts at an EventCode or a Signal,
    so the types of the referenced Task 1 nodes are added to the graph being validated, not to the
    output file. Shapes: rdf/shapes_task2.ttl (mention kind matches its target, direct edges agree
    with mentions, required properties ...).
    单看 Task 2 文件，并不知道 <.../id/code/1050> 是 EventCode（这条三元组在 Task 1 文件里）。而约束会检查例如
    HAS_MENTION 必须从 EventCode 或 Signal 出发，所以把被引用的 Task 1 节点的类型加进待校验的图，但不写进
    输出文件。约束文件：rdf/shapes_task2.ttl（提及种类与目标一致、捷径边与提及一致、必填属性等）。
    """
    import rdflib
    from pyshacl import validate
    g = rdflib.Graph()
    g.parse(NT_OUT, format="nt")
    for nid, d in t1.items():
        g.add((rdflib.URIRef(node_iri(nid)), rdflib.RDF.type, rdflib.URIRef(KM + d["type"])))
        if d["type"] == "EventCode":
            g.add((rdflib.URIRef(node_iri(nid)), rdflib.RDF.type, rdflib.URIRef(SKOS + "Concept")))
    shapes = rdflib.Graph().parse(RDF_DIR / "shapes_task2.ttl")
    ont = rdflib.Graph().parse(RDF_DIR / "ontology_task2.ttl")
    ok, _, text = validate(g, shacl_graph=shapes, ont_graph=ont, inference="none")
    return ok, text


def main():
    method = sys.argv[sys.argv.index("--method") + 1] if "--method" in sys.argv else "llm"
    nodes, edges, unresolved, t1, sig_id = build(method)
    facts = property_facts(t1)
    # The same content as CSV files (property-graph view), easy to open in a spreadsheet.
    # 同样的内容也写成 CSV 文件（属性图视角），便于用表格软件打开查看。
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)
    nf = ["id", "type", "name", "manufacturer_name", "unit", "greenbyte_signal_id", "condition_class", "meaning",
          "text_id", "mention_kind", "resolution", "source_file", "source_line"]
    with open(GRAPH_DIR / "task2_nodes.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=nf); w.writeheader(); w.writerows(nodes)
    ef = ["rel", "source", "target", "evidence", "method", "text_id", "text", "spans", "greenbyte_signal_id",
          "source_file", "source_line"]
    with open(GRAPH_DIR / "task2_edges.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=ef, extrasaction="ignore"); w.writeheader(); w.writerows(edges)
    with open(GRAPH_DIR / "task2_properties.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["node", "property", "value", "datatype", "source_file", "source_line"])
        w.writeheader(); w.writerows(facts)
    with open(GRAPH_DIR / "unresolved.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["text_id", "text", "spans", "note"]); w.writeheader(); w.writerows(unresolved)
    n_triples = write_rdf(nodes, edges, method, facts=facts)
    ok, report = shacl(t1)

    # ---- compare with the hand-made Task 1 table (13 signals)
    # ---- 与 Task 1 手工映射表（13 个信号）比较
    # Task 1 linked 13 signals to components by hand. Here the extracted MEASURES_ON links of the same
    # 13 signals are compared with it, as an extra sanity check reported in the integration log and
    # in the report (10 of 13 the same; the 3 gear-oil signals go to gear_oil_system, PART_OF gearbox).
    # Task 1 手工把 13 个信号关联到部件。这里把同样 13 个信号抽取出的 MEASURES_ON 与之比较，作为额外的合理性检查，
    # 写入整合日志和报告（13 个中 10 个相同；3 个齿轮油信号指向 gear_oil_system，它 PART_OF gearbox）。
    manual = {r["signal_id"]: r["component_id"] for r in read_csv(KG / "data" / "manual_signal_component.csv")}
    extracted = defaultdict(set)
    for e in edges:
        if e["rel"] == "MEASURES_ON" and e["source"] in manual:
            extracted[e["source"]].add(e["target"])
    cat = catalogue()

    # ancestors("component:gear_bearing") -> [gear_bearing, gearbox, drivetrain, ...] up the PART_OF chain
    # ancestors("component:gear_bearing") -> 沿 PART_OF 向上的链：[gear_bearing, gearbox, drivetrain, ...]
    def ancestors(cid):
        out, c = [], cid.split(":", 1)[1]
        while c:
            out.append("component:" + c); c = cat[c]["part_of"] if c in cat else ""
        return out
    cmp_rows = []
    for sid, mc in sorted(manual.items()):
        ex = sorted(extracted.get(sid, []))
        if not mc and not ex:
            verdict = "both: no component"
        elif mc and mc in ex:
            verdict = "same component"
        elif mc and any(mc in ancestors(x) for x in ex):
            verdict = "extracted is a part of the manual component"
        else:
            verdict = "different"
        cmp_rows.append([sid, mc or "-", ", ".join(ex) or "-", verdict])

    # integration_log.md: counts of everything that was added, the SHACL result and the comparison
    # integration_log.md：新增内容的各项计数、SHACL 结果和上面的比较
    cnt = Counter(e["rel"] for e in edges)
    log = [f"# Task 2 integration log\n\nMethod: {method} ({METHOD_NAME[method]})\n",
           f"- New nodes: {len(nodes)} " + str(dict(Counter(n['type'] for n in nodes))),
           f"- Relationships (one row per supporting text): {len(edges)} " + str(dict(cnt)),
           f"- Distinct relationship triples: {len({(e['rel'], e['source'], e['target']) for e in edges})}",
           f"- Mentions: {sum(n['type'] == 'Mention' for n in nodes)} "
           f"({sum(n.get('resolution') == 'unresolved' for n in nodes)} unresolved, kept without REFERS_TO)",
           f"- Unresolved names (no other link added): {len(unresolved)}",
           f"- Source-field properties: {len(facts)} (static turbine CSV and signal mapping CSV)",
           f"- RDF: {NT_OUT.relative_to(T2).as_posix()}, {n_triples} triples; SHACL: "
           + ("0 violations" if ok else "VIOLATIONS"),
           "\n## Task 1 hand-made MEASURES_ON vs extracted (13 Task 1 signals)\n",
           "| signal | Task 1 (manual) | extracted | comparison |", "|---|---|---|---|",
           *["| " + " | ".join(r) + " |" for r in cmp_rows]]
    (GRAPH_DIR / "integration_log.md").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log[:9]))
    # a SHACL violation stops the build with a non-zero exit code, so a broken graph is never used
    # 出现 SHACL 违规时以非零退出码终止，错误的图不会被使用
    if not ok:
        print(report)
        sys.exit("SHACL validation failed")


if __name__ == "__main__":
    main()
