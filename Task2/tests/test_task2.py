"""Tests of the Task 2 checks and scoring rules (run: python -m pytest -q Task2/tests)."""
# 在仓库根目录运行 python -m pytest -q Task2/tests，检查数据划分、标注、评分、图谱和查询。
import importlib.util
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parents[1] / "build"
sys.path.insert(0, str(BUILD))
import t2common as tc  # noqa: E402

TXT, CAT, COND = tc.texts(), tc.catalogue(), tc.condition_types()


# Load a numbered build script by file path so each test can call its functions directly.
# 按路径加载数字开头的构建脚本，测试时直接调用其中的函数。
def _load(name):
    spec = importlib.util.spec_from_file_location(name, BUILD / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Start with an empty extraction and supply only the fields the example needs.
# 从空的抽取记录开始，只填写当前例子需要的字段。
def rec(tid, **kw):
    return {"text_id": tid, "components": [], "conditions": [], "has_condition": [], "measures_on": [],
            "measured_by": [], **kw}


# Task 1 already links 13 signals by hand. Keep these known examples out of the held-out sample.
# Task 1 已经手工关联了 13 个信号。将这些已有答案的样本保留在开发集。
def test_split_is_fixed_and_task1_signals_stay_in_dev():
    sp = tc.split()
    assert sum(v == "heldout" for v in sp.values()) == 63
    assert all(sp[t] == "dev_task1" for t, r in TXT.items() if r["task1_signal"] == "yes")


# Combine four errors in one alarm to check that validation reports each one.
# 在同一告警中放入四种错误，检查校验器能否同时报告原文、编号、关系端点和文本类别的问题。
def test_validate_rejects_unknown_id_missing_span_and_wrong_relation():
    r = rec("msg:1700", components=[{"spans": ["gear bearing 1"], "id": "gear_bearing"},
                                    {"spans": ["bearing 9"], "id": "no_such_part"}],
            conditions=[{"spans": ["High temp."], "type": "high_temperature"}],
            has_condition=[("generator", "high_temperature")], measures_on=["gear_bearing"])
    probs = tc.validate(r, TXT["msg:1700"], CAT, COND)
    assert any("span not in text" in p for p in probs)
    assert any("unknown component id" in p for p in probs)
    assert any("HAS_CONDITION component 'generator'" in p for p in probs)
    assert any("MEASURES_ON is only allowed for signals" in p for p in probs)


# The valid bearing and its condition must survive rejection of the invented id and unrelated link.
# 剔除虚构编号和无关关系后，仍应保留有效的轴承及其高温状态。
def test_llm_check_moves_invalid_items_to_rejected():
    m = _load("03_llm")
    raw = {"text_id": "msg:1700", "components": [{"spans": ["gear bearing 1"], "id": "gear_bearing"},
                                                 {"spans": ["gear bearing 1"], "id": "invented_id"}],
           "conditions": [{"spans": ["High temp."], "type": "high_temperature"}],
           "has_condition": [["gear_bearing", "high_temperature"], ["generator", "overload"]],
           "measures_on": [], "measured_by": [], "notes": ""}
    rejected = []
    out = m.clean(raw, TXT["msg:1700"], CAT, COND, rejected)
    assert [c["id"] for c in out["components"]] == ["gear_bearing"]
    assert out["has_condition"] == [("gear_bearing", "high_temperature")]
    assert len(rejected) == 2


# “gear bearing” matches the longer reference span. The gearbox id still fails entity matching.
# “gear bearing” 被较长的参考片段包含，部件提取计为正确。误选齿轮箱编号会导致实体对齐错误。
def test_scoring_counts_spans_ids_and_relations():
    # MENTIONS has one extra target and one missing target. INDICATES still uses the right condition.
    # MENTIONS 多出一个错误目标，同时漏掉正确目标。INDICATES 的状态类型仍然正确。
    gold = {"msg:1700": rec("msg:1700", components=[{"spans": ["gear bearing 1"], "id": "gear_bearing"}],
                            conditions=[{"spans": ["High temp."], "type": "high_temperature"}],
                            has_condition=[("gear_bearing", "high_temperature")])}
    pred = {"msg:1700": rec("msg:1700", components=[{"spans": ["gear bearing"], "id": "gearbox"}],
                            conditions=[{"spans": ["temp."], "type": "high_temperature"}])}
    s = tc.score(gold, pred, TXT)
    assert s["entities"]["component"]["correct"] == 1          # span overlap counts as found
    assert s["matching"]["incorrect"] == 1                      # but the id is wrong
    assert s["relations"]["MENTIONS"]["incorrect"] == 1 and s["relations"]["MENTIONS"]["missed"] == 1
    assert s["relations"]["HAS_CONDITION"]["missed"] == 1
    assert s["relations"]["INDICATES"]["correct"] == 1


# JSON arrays become lists. Restore the component/condition pairs used by the shared validator.
# JSON 数组读入后是列表。把部件与状态的配对转换回共用校验器使用的元组。
def test_baseline_and_llm_outputs_are_valid():
    for name in ("baseline_raw.jsonl", "llm_validated.jsonl"):
        for r in tc.load_jsonl(tc.OUT / name).values():
            r["has_condition"] = [tuple(x) for x in r["has_condition"]]
            assert tc.validate(r, TXT[r["text_id"]], CAT, COND) == [], (name, r["text_id"])


# Compare the method inputs, code and outputs with the hashes recorded before labelling.
# 用标注前记录的哈希核对两种方法的输入、代码和输出。
def test_frozen_outputs_are_unchanged():
    assert _load("04_score").check_frozen() == []


# Reuse existing signal ids and keep unresolved names out of the endpoints of graph edges.
# 复用 Task 1 的信号编号。未解析的名称保留在记录中，问号不能成为图谱关系的端点。
def test_integration_aligns_task1_signals_and_skips_unresolved():
    nodes, edges, unresolved, t1, sig_id = _load("05_integrate").build("llm")
    task1 = [t for t, r in TXT.items() if r["task1_signal"] == "yes"]
    assert all(sig_id[t] in t1 for t in task1) and len(task1) == 13
    assert not any(n["id"] in t1 for n in nodes)                       # Task 1 nodes are not redefined
    assert {u["text_id"] for u in unresolved} == {"msg:707", "msg:710", "msg:8400"}
    assert all("?" not in (e["source"] + e["target"]) for e in edges)
    assert all(e["spans"] and e["source_line"] for e in edges if e["evidence"] == "text_extraction")
    assert ("MENTIONS", "code:1050", "component:drivetrain") in {(e["rel"], e["source"], e["target"]) for e in edges}


# Check the original graph first, then remove the source text of a link in a temporary copy.
# 先验证原图，再从临时副本中移除一条抽取关系的原文，检查 SHACL 能否发现证据缺失。
def test_shacl_finds_an_extracted_link_without_its_text(tmp_path):
    m = _load("05_integrate")
    good = m.NT_OUT.read_text(encoding="utf-8")
    ok, _ = m.shacl(m.task1_nodes())
    assert ok
    bad = "\n".join(l for l in good.splitlines() if "/link/mentions/msg:1050/" not in l or "#sourceText>" not in l)
    m.NT_OUT = tmp_path / "bad.nt"
    m.NT_OUT.write_text(bad + "\n", encoding="utf-8")
    ok, report = m.shacl(m.task1_nodes())
    assert not ok


# Each mention has one owner. Only resolved mentions point to a catalogue entity.
# 每个提及只属于一个告警代码或信号，只有已解析的提及才指向目录实体。
def test_mentions_follow_the_proposal_schema():
    nodes, edges, unresolved, t1, sig_id = _load("05_integrate").build("llm")
    men = {n["id"]: n for n in nodes if n["type"] == "Mention"}
    owners = [e for e in edges if e["rel"] == "HAS_MENTION"]
    refers = {e["source"]: e["target"] for e in edges if e["rel"] == "REFERS_TO"}
    assert len(owners) == len(men) and {e["target"] for e in owners} == set(men)
    assert {m["text_id"] for m in men.values() if m["resolution"] == "unresolved"} == {"msg:707", "msg:710", "msg:8400"}
    assert all((mid in refers) == (m["resolution"] == "resolved") for mid, m in men.items())
    assert refers["mention:msg:1050:1"] == "component:drivetrain"


# Check the turbine aliases and signal number against the rows cited in the two source files.
# 对照两份来源文件中的行号，核实风机别名和信号编号。
def test_source_identifiers_of_the_proposal():
    m = _load("05_integrate")
    facts = {(f["node"], f["property"], f["value"]): f for f in m.property_facts(m.task1_nodes())}
    assert facts[("turbine:Kelmarsh_6", "alias", "KWF6")]["source_line"] == 7
    assert ("turbine:Kelmarsh_6", "alias", "SEN 93425") in facts
    assert facts[("signal:drive_train_acceleration", "greenbyteSignalId", "456")]["source_line"] == 12


# Leave the resolution flag in place but remove the target of the drivetrain mention.
# 保留“已解析”标记，删除传动链提及的目标，构造缺少 REFERS_TO 的反例。
def test_shacl_finds_a_resolved_mention_without_target(tmp_path):
    m = _load("05_integrate")
    good = m.NT_OUT.read_text(encoding="utf-8")
    bad = "\n".join(l for l in good.splitlines()
                    if not (l.startswith("<https://github.com/y2947392676/kelmarsh-wind-farm-kg/id/mention/msg:1050:1>")
                            and "#refersTo>" in l))
    assert bad != good.strip()
    m.NT_OUT = tmp_path / "bad.nt"
    m.NT_OUT.write_text(bad + "\n", encoding="utf-8")
    ok, _ = m.shacl(m.task1_nodes())
    assert not ok


ID = "https://github.com/y2947392676/kelmarsh-wind-farm-kg/id/"


def _shacl_on(tmp_path, text):
    m = _load("05_integrate")
    m.NT_OUT = tmp_path / "bad.nt"
    m.NT_OUT.write_text(text, encoding="utf-8")
    return m.shacl(m.task1_nodes())


# A target can exist and still have the wrong type. Replace the drivetrain with oscillation.
# 目标存在也可能类型错误。把部件“传动链”换成状态“振动”，验证类型约束。
def test_shacl_finds_a_component_mention_pointing_to_a_condition(tmp_path):
    good = _load("05_integrate").NT_OUT.read_text(encoding="utf-8")
    line = f"<{ID}mention/msg:1050:1> <https://github.com/y2947392676/kelmarsh-wind-farm-kg/ontology#refersTo> <{ID}component/drivetrain> ."
    assert line in good
    ok, report = _shacl_on(tmp_path, good.replace(line, line.replace("component/drivetrain", "condition/oscillation")))
    assert not ok and "MentionKindTargetShape" in report


# Change only the shortcut. The gearbox now lacks a supporting mention and the drivetrain lacks its direct edge.
# 只改直接关系。此时齿轮箱缺少对应的提及，传动链缺少对应的直接关系，应同时报告两处不一致。
def test_shacl_finds_a_direct_edge_that_disagrees_with_the_mention(tmp_path):
    good = _load("05_integrate").NT_OUT.read_text(encoding="utf-8")
    line = f"<{ID}code/1050> <https://github.com/y2947392676/kelmarsh-wind-farm-kg/ontology#mentions> <{ID}component/drivetrain> ."
    assert line in good and f"<{ID}component/gearbox>" in good
    ok, report = _shacl_on(tmp_path, good.replace(line, line.replace("component/drivetrain", "component/gearbox")))
    assert not ok
    assert "direct MENTIONS/INDICATES edge without a matching mention" in report
    assert "resolved mention without the matching direct edge" in report


def test_q5_values_only_returns_signals_relevant_to_the_alarm():
    q = _load("06_queries")
    store = q.open_store()
    q.add_task2(store)
    win = ("PT60M", "dayTimeDuration")
    # L842 (code 1050, drivetrain oscillations): drive-train acceleration measures the drivetrain
    # L842（代码 1050，传动链振动）有直接相关的传动链加速度读数，查询应返回数据。
    ok = q.run(store, q.load_t2("q5_values", selected="event:Kelmarsh_6:L842",
                                signalId="signal:drive_train_acceleration", before=win))
    assert len(ok) > 0
    # L593 (code 1700, gear bearing 1): the generator bearing has readings in that window on Kelmarsh 6,
    # but it is not the gear bearing, so the query must return nothing for it
    # L593（代码 1700）涉及齿轮箱轴承。同一风机、同一时段有发电机轴承读数，但部件不符，查询应返回空结果。
    bad = q.load_t2("q5_values", selected="event:Kelmarsh_6:L593",
                    signalId="signal:generator_bearing_front_temperature", before=win)
    assert len(q.run(store, bad)) == 0
    # the counterexample is meaningful: without the relevance block the same call returns readings
    # 只在内存中去掉关联条件后应能查到读数，排除原始数据缺失导致空结果的可能。
    import re
    unguarded = re.sub(r"  FILTER EXISTS \{.*?\n  \}\n", "", bad, flags=re.S)
    assert unguarded != bad and len(q.run(store, unguarded)) > 0
