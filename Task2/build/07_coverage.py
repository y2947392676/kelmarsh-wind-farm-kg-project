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
"""
from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

import pandas as pd

from t2common import KG, OUT, T2

sys.path.insert(0, str(KG))
from kg_common import find_file, read_header  # noqa: E402

q = importlib.import_module("06_queries")
RES = OUT / "results"
MAPPING = T2 / "data" / "source" / "Kelmarsh_WT_dataSignalMapping.csv"
WINDOW = (pd.Timedelta("10min"), pd.Timedelta("60min"))   # full rows starting 60..10 min before the alarm

P = """PREFIX km: <https://github.com/y2947392676/kelmarsh-wind-farm-kg/ontology#>
PREFIX sosa: <http://www.w3.org/ns/sosa/>
PREFIX dcterms: <http://purl.org/dc/terms/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""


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
    sig["gb"] = [g if isinstance(g, str) and g else (sid.split("gb_")[1] if "gb_" in sid else None)
                 for g, sid in zip(sig["gb"], sig["signal_id"])]
    obs = q.run(store, P + """SELECT ?turbine ?signal_id ?time WHERE {
        ?o sosa:hasFeatureOfInterest ?t ; sosa:observedProperty ?s ; sosa:resultTime ?time .
        ?t rdfs:label ?turbine . ?s dcterms:identifier ?signal_id }""")
    for df, c in ((ev, "start"), (obs, "time")):
        df[c] = pd.to_datetime(df[c])
    ev["code"] = ev["code"].astype(str)
    comp["code"] = comp["code"].astype(str)
    return ev, comp, sig, obs


def in_window(pairs: pd.DataFrame, readings: pd.DataFrame, keys: list[str]) -> set:
    """Event ids with at least one reading of a paired signal in the window."""
    x = pairs.merge(readings, on=keys)
    d = x["start"] - x["time"]
    return set(x.loc[(d >= WINDOW[0]) & (d <= WINDOW[1]), "event_id"])


def norm(name: str) -> str:
    return re.sub(r"\s*\([^()]*\)\s*$", "", name).strip().lower()   # drop the trailing "(unit)"


def raw_readings(signals: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Non-empty raw readings (turbine, column, time) of the linked signals that are SCADA columns."""
    titles = pd.read_csv(MAPPING, dtype=str).set_index("Greenbyte Signal ID")["Greenbyte Title"]
    gb = sorted({g for g in signals["gb"].dropna()})
    rows, match = [], []
    for n in (1, 6):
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
            if len(hits) == 1:
                use[g] = hits[0]
        df = pd.read_csv(path, skiprows=hdr, header=None, usecols=[0, *use.values()], low_memory=False)
        df["time"] = pd.to_datetime(df[0], format="%Y-%m-%d %H:%M:%S")
        df = df.drop_duplicates("time")
        for g, ci in use.items():
            v = pd.to_numeric(df[ci], errors="coerce").notna()
            rows.append(pd.DataFrame({"turbine": f"Kelmarsh {n}", "gb": g, "time": df.loc[v, "time"]}))
    return pd.concat(rows, ignore_index=True), pd.DataFrame(match)


def main():
    RES.mkdir(parents=True, exist_ok=True)
    store = q.open_store()
    q.add_task2(store)
    ev, comp, sig, obs = graph_tables(store)

    # ---- A. along the graph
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
    try:
        raw, match = raw_readings(sig)
    except FileNotFoundError as e:
        md += ["", f"Part B skipped: {e}"]
        (RES / "coverage.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        print("\n".join(md)); return
    p_gb = pairs.dropna(subset=["gb"])[["event_id", "turbine", "start", "gb"]].drop_duplicates()
    x = p_gb.merge(raw, on=["turbine", "gb"])
    d = x["start"] - x["time"]
    hits = x.loc[(d >= WINDOW[0]) & (d <= WINDOW[1])].groupby("gb")["event_id"].apply(set).to_dict()
    titles = match.set_index("gb")["title"].to_dict()
    task1 = set(sig.loc[~sig.signal_id.str.contains("gb_"), "gb"].dropna())
    covered = set().union(*(hits.get(g, set()) for g in task1))
    all_cols = set().union(*hits.values()) if hits else set()
    chosen = [{"step": 0, "column": f"the Task 1 channels linked to a component ({len(task1)} of 13)", "gb": "", "new_events": len(covered),
               "total_events": len(covered)}]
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
