"""Tests of the Task 2 checks and scoring rules (run: python -m pytest -q Task2/tests)."""
import importlib.util
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parents[1] / "build"
sys.path.insert(0, str(BUILD))
import t2common as tc  # noqa: E402

TXT, CAT, COND = tc.texts(), tc.catalogue(), tc.condition_types()


def _load(name):
    spec = importlib.util.spec_from_file_location(name, BUILD / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rec(tid, **kw):
    return {"text_id": tid, "components": [], "conditions": [], "has_condition": [], "measures_on": [],
            "measured_by": [], **kw}


def test_split_is_fixed_and_task1_signals_stay_in_dev():
    sp = tc.split()
    assert sum(v == "heldout" for v in sp.values()) == 63
    assert all(sp[t] == "dev_task1" for t, r in TXT.items() if r["task1_signal"] == "yes")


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


def test_scoring_counts_spans_ids_and_relations():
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


def test_baseline_and_llm_outputs_are_valid():
    for name in ("baseline_raw.jsonl", "llm_validated.jsonl"):
        for r in tc.load_jsonl(tc.OUT / name).values():
            r["has_condition"] = [tuple(x) for x in r["has_condition"]]
            assert tc.validate(r, TXT[r["text_id"]], CAT, COND) == [], (name, r["text_id"])


def test_frozen_outputs_are_unchanged():
    assert _load("04_score").check_frozen() == []


def test_integration_aligns_task1_signals_and_skips_unresolved():
    nodes, edges, unresolved, t1, sig_id = _load("05_integrate").build("llm")
    task1 = [t for t, r in TXT.items() if r["task1_signal"] == "yes"]
    assert all(sig_id[t] in t1 for t in task1) and len(task1) == 13
    assert not any(n["id"] in t1 for n in nodes)                       # Task 1 nodes are not redefined
    assert {u["text_id"] for u in unresolved} == {"msg:707", "msg:710", "msg:8400"}
    assert all("?" not in (e["source"] + e["target"]) for e in edges)
    assert all(e["spans"] and e["source_line"] for e in edges if e["evidence"] == "text_extraction")
    assert ("MENTIONS", "code:1050", "component:drivetrain") in {(e["rel"], e["source"], e["target"]) for e in edges}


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


def test_mentions_follow_the_proposal_schema():
    nodes, edges, unresolved, t1, sig_id = _load("05_integrate").build("llm")
    men = {n["id"]: n for n in nodes if n["type"] == "Mention"}
    owners = [e for e in edges if e["rel"] == "HAS_MENTION"]
    refers = {e["source"]: e["target"] for e in edges if e["rel"] == "REFERS_TO"}
    assert len(owners) == len(men) and {e["target"] for e in owners} == set(men)
    assert {m["text_id"] for m in men.values() if m["resolution"] == "unresolved"} == {"msg:707", "msg:710", "msg:8400"}
    assert all((mid in refers) == (m["resolution"] == "resolved") for mid, m in men.items())
    assert refers["mention:msg:1050:1"] == "component:drivetrain"


def test_source_identifiers_of_the_proposal():
    m = _load("05_integrate")
    facts = {(f["node"], f["property"], f["value"]): f for f in m.property_facts(m.task1_nodes())}
    assert facts[("turbine:Kelmarsh_6", "alias", "KWF6")]["source_line"] == 7
    assert ("turbine:Kelmarsh_6", "alias", "SEN 93425") in facts
    assert facts[("signal:drive_train_acceleration", "greenbyteSignalId", "456")]["source_line"] == 12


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


def test_shacl_finds_a_component_mention_pointing_to_a_condition(tmp_path):
    good = _load("05_integrate").NT_OUT.read_text(encoding="utf-8")
    line = f"<{ID}mention/msg:1050:1> <https://github.com/y2947392676/kelmarsh-wind-farm-kg/ontology#refersTo> <{ID}component/drivetrain> ."
    assert line in good
    ok, report = _shacl_on(tmp_path, good.replace(line, line.replace("component/drivetrain", "condition/oscillation")))
    assert not ok and "MentionKindTargetShape" in report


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
    ok = q.run(store, q.load_t2("q5_values", selected="event:Kelmarsh_6:L842",
                                signalId="signal:drive_train_acceleration", before=win))
    assert len(ok) > 0
    # L593 (code 1700, gear bearing 1): the generator bearing has readings in that window on Kelmarsh 6,
    # but it is not the gear bearing, so the query must return nothing for it
    bad = q.load_t2("q5_values", selected="event:Kelmarsh_6:L593",
                    signalId="signal:generator_bearing_front_temperature", before=win)
    assert len(q.run(store, bad)) == 0
    # the counterexample is meaningful: without the relevance block the same call returns readings
    import re
    unguarded = re.sub(r"  FILTER EXISTS \{.*?\n  \}\n", "", bad, flags=re.S)
    assert unguarded != bad and len(q.run(store, unguarded)) > 0
