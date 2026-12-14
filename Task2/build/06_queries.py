"""Q1-Q5 before and after adding the Task 2 facts (SPARQL over the RDF graph).

    python 06_queries.py

"Before" = the Task 1 graph (Task1/kelmarsh_kg/output/rdf/kelmarsh_task1.nt.gz) as submitted.
"After"  = the same graph plus out/rdf/kelmarsh_task2.nt (written by 05_integrate.py).
One in-memory Oxigraph store: the "before" queries run on the Task 1 graph, then the Task 2 file is
loaded into the same store and the "after" queries run. The query texts are the same files, so every
difference in the results comes from the Task 2 facts alone.

Output: out/results/before_after.md and one CSV per result table in out/results/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from t2common import KG, OUT, T2

sys.path.insert(0, str(KG))
from kg_rdf import NT_EXPORT, ONTOLOGY, from_xsd_datetime, load_query as load_t1, sparql_literal, term_value  # noqa: E402

Q_DIR = T2 / "rdf" / "queries"
T2_NT = OUT / "rdf" / "kelmarsh_task2.nt"
RES = OUT / "results"
PREFIX_LINE = "PREFIX xsd:     <http://www.w3.org/2001/XMLSchema#>\n"

EXAMPLES = {"1050": "event:Kelmarsh_6:L842", "1700": None}   # 1700: first Kelmarsh 6 event with that code


def load_t2(name: str, **params) -> str:
    """Task 2 query file with the '# parameters' VALUES line replaced (same convention as Task 1)."""
    text = (Q_DIR / f"{name}.rq").read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        if params and line.rstrip().endswith("# parameters"):
            head = line[:line.index("{")]
            names = [t.lstrip("?") for t in head.replace("VALUES", "").replace("(", " ").replace(")", " ").split()]
            line = f"{head}{{ ({' '.join(sparql_literal(params[n]) for n in names)}) }}  # parameters"
        out.append(line)
    return "\n".join(out)


def open_store():
    import gzip
    import pyoxigraph as ox
    store = ox.Store()
    with gzip.open(NT_EXPORT, "rb") as fh:
        store.bulk_load(fh, ox.RdfFormat.N_TRIPLES)
    store.bulk_load(path=str(ONTOLOGY), format=ox.RdfFormat.TURTLE)
    return store


def add_task2(store):
    import pyoxigraph as ox
    store.bulk_load(path=str(T2_NT), format=ox.RdfFormat.N_TRIPLES)
    store.bulk_load(path=str(T2 / "rdf" / "ontology_task2.ttl"), format=ox.RdfFormat.TURTLE)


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


def md(df: pd.DataFrame, max_rows: int = 40) -> str:
    if not len(df):
        return "_(no rows)_"
    s = df.head(max_rows).fillna("").to_markdown(index=False)
    return s + (f"\n\n_({len(df)} rows; first {max_rows} shown, all in the CSV)_" if len(df) > max_rows else "")


def main():
    RES.mkdir(parents=True, exist_ok=True)
    store = open_store()
    save = lambda df, name: (df.to_csv(RES / f"{name}.csv", index=False), df)[1]

    # ======== before: Task 1 graph only
    ev1700 = run(store, load_t1("q2", code=1700))
    ev1700 = ev1700[ev1700["turbine"] == "Kelmarsh 6"]
    examples = {"1050": EXAMPLES["1050"], "1700": ev1700.iloc[0]["event_id"] if len(ev1700) else None}
    B = {"q1": run(store, load_t1("q1")),
         "q2": {c: run(store, load_t1("q2", code=c)) for c in (1050, 1700)},
         "q3": run(store, load_t1("q3_window_events")),
         "q4": run(store, load_t2("q4")),
         "q5": {c: run(store, load_t2("q5_signals", selected=e)) for c, e in examples.items() if e},
         "ids": run(store, load_t2("source_ids"))}
    save(B["q1"], "q1_before")

    # ======== after: the Task 2 facts are added to the same store
    add_task2(store)
    rep = ["# Q1-Q5 before and after Task 2\n",
           "Before = Task 1 graph only. After = the same store with the facts extracted from text "
           "(`out/rdf/kelmarsh_task2.nt`) added. The query files are the same before and after.\n"]
    summary = []

    # ---------------- Q1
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
    q4 = save(run(store, load_t2("q4")), "q4_codes")
    q4c = save(run(store, load_t2("q4_components")), "q4_components")
    q4_op = run(store, load_t2("q4", conditionClass="operational"))
    ann = {int(r.code): (r.components if isinstance(r.components, str) else "-",
                         r.conditions if isinstance(r.conditions, str) else "") for r in q4.itertuples()}
    ann_op = {int(r.code): r.conditions for r in q4_op.itertuples() if isinstance(r.conditions, str)}

    # ---------------- Q2
    rep.append("## Q2. Events of alarm codes 1050 and 1700\n")
    for code in (1050, 1700):
        q2b, q2a = B["q2"][code], run(store, load_t1("q2", code=code))
        save(q2a, f"q2_code{code}")
        comps, conds = ann.get(code, ("-", ""))
        rep.append(f"- Code {code}: {len(q2b)} events before, {len(q2a)} after (the event list does not change). "
                   f"After, its message also gives: components `{comps}`, conditions `{conds or '-'}`.")
    summary.append(["Q2", "events of the code", "same events + the component and condition named by the message"])

    # ---------------- Q3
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
    ids = save(run(store, load_t2("source_ids")), "source_ids")
    rep += ["## Source identifiers of the proposal (turbine KWF6, signal 456)\n",
            f"- Before: {len(B['ids'])} rows (Task 1 did not import the static turbine CSV or the Greenbyte signal ids).",
            f"- After (`source_ids.rq`): {len(ids)} rows:\n", md(ids), ""]
    summary.append(["Source ids", "KWF6 and signal 456 not found",
                    "; ".join(f"{r.source_id} -> {r.graph_id}" for r in ids.itertuples())])

    # ---------------- Q5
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
        found = sa.dropna(subset=["signal_id"])
        used = found[found["observed"] == True]  # noqa: E712
        rep += [f"### Alarm {ev} (code {code}: {sa['message'].iloc[0]})\n",
                f"- Before: {int(sb['mentioned'].notna().sum())} mentioned components, so no relevant signal can be chosen.",
                f"- After: the message names `{', '.join(sorted(sa['mentioned'].dropna().unique())) or '-'}`; "
                f"{found['signal_id'].nunique()} signals are linked to it, "
                f"{used['signal_id'].nunique()} of them with readings in the graph.\n",
                md(found[["mentioned", "signal_id", "greenbyte_id", "link_type", "evidence", "explanation", "observed"]]), ""]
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

    head = ["## Summary\n", "| Question | Before (Task 1) | After (Task 1 + Task 2) |", "|---|---|---|",
            *[f"| {a} | {b} | {c} |" for a, b, c in summary], ""]
    (RES / "before_after.md").write_text("\n".join(rep[:2] + head + rep[2:]) + "\n", encoding="utf-8")
    print("\n".join(head))
    print("wrote", RES / "before_after.md")


if __name__ == "__main__":
    main()
