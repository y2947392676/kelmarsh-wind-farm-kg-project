# Defence guide (Task 1)

The task sheet asks that at the defence the student can **trace a fact to its source, explain an entity
match, run or explain a query and discuss an error**. Each row says where to look.

| Asked | Do this | Backed by |
|---|---|---|
| Trace a fact to its source | Start the web app, open alarm `event:Kelmarsh_6:L842`, click the source button: the drawer shows Status line 842; open "Values and source rows" and click the 08:30 row: SCADA line 5102 | Every node stores `source_file` and `source_line`; `output/checks/manual_check_jump_list.csv` lists the cell to open for 50 sampled facts |
| Explain an entity match | Both the Status file and the SCADA file of Kelmarsh 6 map to the one id `turbine:Kelmarsh_6`; open `Task1/kelmarsh_kg/data/manual_signal_component.csv` (e.g. Rotor speed → `component:rotor`) | 13 rows, each with a justification; wind speed and power are not linked to a part. Automatic matching is Task 2 |
| Run or explain a query | `python queries.py` or `python sparql_queries.py` in `Task1/kelmarsh_kg/`, or the query page of the web app | `rdf/queries/*.rq`, results in `output/results/` |
| Discuss an error | The data set does not say whether a SCADA timestamp is the start or the end of its 10 minutes. Of 137 stops, 118 already show the rotor-speed drop in the row that starts before the stop, 19 only in the next row | `output/checks/check_report.md` (timestamp section), report section 6.4 |

## Demo order (about 6 minutes)

1. Report page 1: the repository link and the approved version (tag `task1-final`).
2. Report page 4, Figure 1: two turbines, 547 Stop/Warning alarms, 13 signals, six node types.
3. Web app, alarm L842: the 16 alarms in the window from 60 minutes before to 30 minutes after it (order only, not cause), and the 08:30–08:40 band.
4. Source drawer: Status line 842 and SCADA line 5102; report page 8, Figure 2: 50 facts checked by hand.
5. Checks: 0 problems, identical rebuild, SHACL 0 violations (report section 5.2).
6. Queries: Q1 576 gearbox values; Q2 code 1050 ten times, all on Kelmarsh 6; Q3 drive-train acceleration doubled from about 3.2 to 6.2.
7. Optional: `python sparql_queries.py` prints "identical" for all 8 examples.
8. Limitations (report section 6.4) and the web footer, which shows the commit and the SHA-256 of the RDF file it reads.

## Start the web app

```bash
cd Task1/web
pip install -r requirements.txt
python main.py        # open http://127.0.0.1:8000/#event=event:Kelmarsh_6:L842
```

The source drawer needs the raw Kelmarsh files (see `Task1/kelmarsh_kg/README.md` section 1); everything else works without them.
