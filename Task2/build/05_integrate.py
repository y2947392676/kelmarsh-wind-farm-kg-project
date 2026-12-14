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
"""
from __future__ import annotations

import csv
import gzip
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

from t2common import KG, OUT, T2, UNRESOLVED, catalogue, condition_types, load_jsonl, read_csv, texts

BASE = "https://github.com/y2947392676/kelmarsh-wind-farm-kg/"     # same namespaces as Task 1
KM, KD = BASE + "ontology#", BASE + "id/"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
PROV, SKOS, DCT = "http://www.w3.org/ns/prov#", "http://www.w3.org/2004/02/skos/core#", "http://purl.org/dc/terms/"
SSN = "http://www.w3.org/ns/ssn/"
XSD = "http://www.w3.org/2001/XMLSchema#"
RDF_DIR = T2 / "rdf"
NT_OUT = OUT / "rdf" / "kelmarsh_task2.nt"
GRAPH_DIR = OUT / "graph"

PRED = {"MENTIONS": KM + "mentions", "INDICATES": KM + "indicates", "HAS_CONDITION": KM + "hasCondition",
        "MEASURES_ON": KM + "measuresOn", "MEASURED_BY": KM + "measuredBy", "PART_OF": KM + "partOf",
        "HAS_MENTION": KM + "hasMention", "REFERS_TO": KM + "refersTo"}
CLASS = {"Component": KM + "Component", "Condition": KM + "Condition", "Signal": KM + "Signal",
         "Mention": KM + "Mention"}
STATIC = T2 / "data" / "source" / "Kelmarsh_WT_static.csv"
MAPPING = T2 / "data" / "source" / "Kelmarsh_WT_dataSignalMapping.csv"
# static CSV column -> (property, xsd datatype or None)
STATIC_PROPS = {"Alternative Title": ("alias", None), "Identity": ("alias", None),
                "Manufacturer": ("manufacturer", None), "Rated power (kW)": ("ratedPowerKW", "decimal"),
                "Hub Height (m)": ("hubHeightM", "decimal"), "Rotor Diameter (m)": ("rotorDiameterM", "decimal"),
                "Commercial Operations Date": ("commercialOperationsDate", None)}
METHOD_FILE = {"llm": OUT / "llm_validated.jsonl", "baseline": OUT / "baseline_raw.jsonl"}
METHOD_NAME = {"llm": "schema-constrained LLM extraction (Claude Opus 5.5, run 2026-12-01)",
               "baseline": "catalogue aliases and cue-word rules"}


def node_iri(nid: str) -> str:
    kind, rest = nid.split(":", 1)
    return f"{KD}{kind}/{quote(rest, safe=':-_.~')}"


def row_iri(f: str, line: int) -> str:
    return f"{KD}row/{quote(f, safe='-_.~')}/L{int(line)}"


def lit(v, dtype=None) -> str:
    s = str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{s}"' if dtype is None else f'"{s}"^^<{XSD}{dtype}>'


def task1_nodes() -> dict[str, dict]:
    with gzip.open(KG / "output" / "nodes.csv.gz", "rt", encoding="utf-8") as fh:
        return {r["id"]: r for r in csv.DictReader(fh) if r["type"] in ("Turbine", "Signal", "Component", "EventCode")}


def build(method: str = "llm"):
    txt, cat, conds = texts(), catalogue(), condition_types()
    t1 = task1_nodes()
    recs = load_jsonl(METHOD_FILE[method])
    cat_rows = {r["component_id"]: i + 2 for i, r in enumerate(read_csv(T2 / "data" / "component_catalogue.csv"))}
    cond_rows = {r["condition_type"]: i + 2 for i, r in enumerate(read_csv(T2 / "data" / "condition_types.csv"))}

    # ---- signal alignment: mapping-file signal -> graph signal id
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
    for cid, c in cat.items():
        if f"component:{cid}" not in t1:
            nodes.append({"id": f"component:{cid}", "type": "Component", "name": c["name"],
                          "source_file": "component_catalogue.csv", "source_line": cat_rows[cid]})
    for ct, c in conds.items():
        nodes.append({"id": f"condition:{ct}", "type": "Condition", "name": ct.replace("_", " "),
                      "condition_class": c["class"], "meaning": c["meaning"],
                      "source_file": "condition_types.csv", "source_line": cond_rows[ct]})

    # ---- relationships
    edges, unresolved = [], []
    for cid, c in cat.items():
        if c["part_of"]:
            edges.append({"rel": "PART_OF", "source": f"component:{cid}", "target": f"component:{c['part_of']}",
                          "evidence": "catalogue", "source_file": "component_catalogue.csv",
                          "source_line": cat_rows[cid], "text_id": "", "text": "", "spans": "", "method": ""})
    mentions = []
    for tid, r in sorted(recs.items()):
        t = txt[tid]
        base = {"evidence": "text_extraction", "source_file": t["source_file"], "source_line": t["source_line"],
                "text_id": tid, "text": t["text"] + (" | " + t["text_2"] if t["text_2"] else ""), "method": method}
        spans = {c["id"]: c["spans"] for c in r["components"]}
        cspans = {c["type"]: c["spans"] for c in r["conditions"]}
        owner = t["subject_id"] if t["kind"] == "message" else sig_id[tid]
        items = [("component", c["spans"], c["id"]) for c in r["components"]] + \
                [("condition", c["spans"], c["type"]) for c in r["conditions"]]
        for k, (kind, sp, target) in enumerate(items):
            mid = f"mention:{tid}:{k + 1}"
            resolved = target != UNRESOLVED
            mentions.append({"id": mid, "type": "Mention", "name": " | ".join(sp), "text_id": tid,
                             "mention_kind": kind, "resolution": "resolved" if resolved else "unresolved",
                             "source_file": t["source_file"], "source_line": t["source_line"]})
            edges.append({**base, "rel": "HAS_MENTION", "source": owner, "target": mid, "spans": " | ".join(sp)})
            if resolved:
                edges.append({**base, "rel": "REFERS_TO", "source": mid, "spans": " | ".join(sp),
                              "target": f"component:{target}" if kind == "component" else f"condition:{target}"})
        for c in r["components"]:
            if c["id"] == UNRESOLVED:
                unresolved.append({"text_id": tid, "text": base["text"], "spans": " | ".join(c["spans"]),
                                   "note": r.get("notes", "")})
        if t["kind"] == "message":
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
            for rel, key in (("MEASURES_ON", "measures_on"), ("MEASURED_BY", "measured_by")):
                for cid in r[key]:
                    edges.append({**base, "rel": rel, "source": sig_id[tid], "target": f"component:{cid}",
                                  "spans": " | ".join(spans[cid]),
                                  "greenbyte_signal_id": t["subject_id"].split(":", 1)[1]})
    return nodes + mentions, edges, unresolved, t1, sig_id


def property_facts(t1) -> list[dict]:
    """Source identifiers and turbine data that Task 1 did not import, each with its source row."""
    facts = []
    rows = read_csv(STATIC)
    for i, r in enumerate(rows):
        title = r.get("Title") or r.get("\ufeffTitle")
        nid = "turbine:" + title.replace(" ", "_")
        if nid not in ("turbine:Kelmarsh_1", "turbine:Kelmarsh_6"):
            continue
        for col, (prop, dt) in STATIC_PROPS.items():
            facts.append({"node": nid, "property": prop, "value": r[col], "datatype": dt or "",
                          "source_file": STATIC.name, "source_line": i + 2})
    t1_by_name = {d["name"]: nid for nid, d in t1.items() if d["type"] == "Signal"}
    for i, r in enumerate(read_csv(MAPPING)):
        title = r.get("Greenbyte Title")
        if title in t1_by_name:
            gid = r.get("Greenbyte Signal ID") or r.get("\ufeffGreenbyte Signal ID")
            for prop, val in (("greenbyteSignalId", gid), ("manufacturerName", r["Manufacturer Title"])):
                facts.append({"node": t1_by_name[title], "property": prop, "value": val, "datatype": "",
                              "source_file": MAPPING.name, "source_line": i + 2})
    return facts


def write_rdf(nodes, edges, method, path=NT_OUT, facts=()) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines, rows = [], set()
    T = lambda s, p, o: lines.append(f"<{s}> <{p}> {o} .")
    I = lambda x: f"<{x}>"

    def row(f, n):
        r = row_iri(f, n)
        if r not in rows:
            rows.add(r)
            T(r, RDF + "type", I(KM + "SourceRow"))
            T(r, KM + "sourceFile", lit(f)); T(r, KM + "sourceLine", lit(int(n), "positiveInteger"))
        return I(r)

    for n in nodes:
        s = node_iri(n["id"])
        T(s, RDF + "type", I(CLASS[n["type"]]))
        T(s, DCT + "identifier", lit(n["id"]))
        T(s, RDFS + "label", lit(n["name"]))
        T(s, PROV + "wasDerivedFrom", row(n["source_file"], n["source_line"]))
        if n["type"] == "Mention":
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
            T(s, RDF + "type", I(SKOS + "Concept"))
            T(s, SKOS + "inScheme", I(KM + "ConditionScheme"))
            T(s, KM + "conditionClass", lit(n["condition_class"]))
            T(s, SKOS + "definition", lit(n["meaning"]))
    plain = set()
    for e in edges:
        s, o, p = node_iri(e["source"]), node_iri(e["target"]), PRED[e["rel"]]
        if (s, p, o) not in plain:
            plain.add((s, p, o)); T(s, p, I(o))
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
    for f in facts:
        s, p = node_iri(f["node"]), KM + f["property"]
        o = lit(f["value"], f["datatype"] or None)
        T(s, p, o)
        st = f"{KD}link/property/{quote(f['node'], safe=':-_.~')}/{f['property']}/{quote(f['value'], safe='-_.~')}"
        T(st, RDF + "type", I(RDF + "Statement"))
        T(st, RDF + "subject", I(s)); T(st, RDF + "predicate", I(p)); T(st, RDF + "object", o)
        T(st, PROV + "wasDerivedFrom", row(f["source_file"], f["source_line"]))
        T(st, KM + "evidence", lit("source_field"))
    lines = sorted(set(lines))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return len(lines)


def shacl(t1) -> tuple[bool, str]:
    """Validate the Task 2 file; the Task 1 nodes it points to are typed from the Task 1 export."""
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
    manual = {r["signal_id"]: r["component_id"] for r in read_csv(KG / "data" / "manual_signal_component.csv")}
    extracted = defaultdict(set)
    for e in edges:
        if e["rel"] == "MEASURES_ON" and e["source"] in manual:
            extracted[e["source"]].add(e["target"])
    cat = catalogue()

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
    if not ok:
        print(report)
        sys.exit("SHACL validation failed")


if __name__ == "__main__":
    main()
