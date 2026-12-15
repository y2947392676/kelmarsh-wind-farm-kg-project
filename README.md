# Kelmarsh Wind Farm Knowledge Graph

Course project for *Knowledge Engineering and Knowledge Management* (SPbPU). Author: Wu Haoyang.

**When a wind turbine raises an alarm, which part does the message name, and which readings should an analyst check?**

- **[Task 1](Task1/README.md)** connects 547 Stop and Warning events on Kelmarsh turbines 1 and 6 in 2021
  to their alarm codes and 10-minute SCADA readings. Each record links back to its source file and line.
- **[Task 2](Task2/README.md)** compares rules and a language model on 58 alarm messages and 60 pairs of
  signal names. It extracts components and conditions from the text and links alarms to signals that
  measure the same component.

For example, alarm **1050** says *Drivetrain oscillations*. Task 2 identifies the drivetrain as the part
and oscillation as the condition. An analyst can then [follow the link to signal 456](Task2/out/results/before_after.md#alarm-eventkelmarsh_6l842-code-1050-drivetrain-oscillations)
and check the drive train acceleration recorded on turbine 6 around the alarm.

## Status

| Stage | Status | Where |
|---|---|---|
| Proposal | approved 3 November | [`docs/Kelmarsh_KG_Project_Proposal.pdf`](docs/Kelmarsh_KG_Project_Proposal.pdf) |
| Task 1: graph from structured data | approved 1 December; approved version = tag [`task1-final`](https://github.com/y2947392676/kelmarsh-wind-farm-kg-project/tree/task1-final) | [`Task1/`](Task1/README.md) |
| Task 2: knowledge from text | Implementation and evaluation completed 14 December. Defense scheduled for 15 December | [Task 2 guide](Task2/README.md) · [Report (PDF)](Task2/TASK2_REPORT.pdf) · [Web demo](#task-2-in-the-web-app-optional) |

## Task 2 results

- **Which parts do the alarms mention?** [Query Q4](Task2/out/results/before_after.md) links 44 of 58 alarm
  codes to 30 distinct components. Task 1 alone linked none of the codes to a component.
- **Can we find a reading before the alarm?** [Query Q5](Task2/out/results/coverage.md) finds a signal for
  the same component in 162 of 547 events. For 15 events, the graph also contains at least one full
  10-minute reading for that signal on the same turbine in the hour before the alarm.
- **How well did the methods extract relations?** On [63 held-out texts](Task2/eval/results/scores.md),
  the rule-based method scored **0.917 F1** and the language model scored **0.995 F1**. These scores measure
  agreement with reference labels that Codex drafted and reviewed without independent human review.

## Data: where it comes from and what is used

**Source.** Kelmarsh wind farm data, version 4: Plumley, C., & Takeuchi, R. (2025), Zenodo,
record [16807551](https://zenodo.org/records/16807551), DOI [10.5281/zenodo.16807551](https://doi.org/10.5281/zenodo.16807551),
licence CC BY 4.0. These are real operating records of the Kelmarsh wind farm (6 Senvion MM92 turbines, UK),
exported from Greenbyte.

**Downloaded file.** `Kelmarsh_SCADA_2021_4456.zip` (467,454,435 bytes; MD5 of the downloaded file
`4e0ef3d65f067fd3d8f3d30e79ab01ae`, to compare with the checksum on the Zenodo page). The zip holds a
SCADA file and a status file for each of the 6 turbines for 2021.

**Files used in Task 1** (4 of the 12 files in the zip):

| File | Size | Content | What is taken |
|---|---|---|---|
| `Turbine_Data_Kelmarsh_1_2021-01-01_-_2022-01-01_228.csv` | 207 MB | 10-minute SCADA readings of Kelmarsh 1: 52,560 rows × 303 columns | 13 columns, on the 109 days on which a Stop/Warning alarm starts |
| `Turbine_Data_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv` | 207 MB | same for Kelmarsh 6 | 13 columns, on 118 alarm days |
| `Status_Kelmarsh_1_2021-01-01_-_2022-01-01_228.csv` | 1 MB | alarm and status log of Kelmarsh 1: 9,997 rows | the 311 Stop/Warning rows |
| `Status_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv` | 1.3 MB | alarm and status log of Kelmarsh 6: 14,033 rows | the 236 Stop/Warning rows |

- **13 SCADA columns:** wind speed, power, rotor speed, generator RPM, gearbox speed, gear oil temperature,
  gear oil inlet temperature, gear oil inlet pressure, generator bearing front and rear temperature,
  rotor bearing temperature, drive train acceleration, tower acceleration X.
- **Status rows:** only `Stop` and `Warning` (547 alarms, 58 distinct codes). `Informational` and
  `Communication` rows are counted in `output/build_log/rejected_records.csv` and not imported.
- **Hand-made table:** [`Task1/kelmarsh_kg/data/manual_signal_component.csv`](Task1/kelmarsh_kg/data/manual_signal_component.csv)
  (13 rows, written by the author) links the 13 columns to turbine components, with a justification per row.
- **Not used in Task 1:** the other 4 turbines, the other 290 SCADA columns, and the record's signal-mapping and
  static turbine files.
- **Task 2 texts.** [The 118 texts](Task2/data/texts.csv) combine one message per Task 1 alarm code with
  the Greenbyte and manufacturer names for each of 60 signals in the
  [signal mapping file](Task2/data/source/Kelmarsh_WT_dataSignalMapping.csv). The graph contains readings
  for the 13 channels selected in Task 1.
- The raw files are not stored in this repository. To rebuild the graph, download the zip and unzip it to
  `Task1/kelmarsh_kg/raw_data/Kelmarsh_SCADA_2021_4456/`
  (see [`Task1/kelmarsh_kg/README.md`](Task1/kelmarsh_kg/README.md) sections 1–2). The saved graph in the
  repository is enough to run all queries.

## Repository layout

| Path | Contents |
|---|---|
| [`docs/`](docs/) | Proposal, [schema summary](docs/schema.md), [defence guide](docs/defense.md), [use of LLMs](docs/llm_use.md) |
| [`Task1/kelmarsh_kg/`](Task1/kelmarsh_kg/README.md) | Task 1 code, saved graph, checks, queries and results, RDF version, tests, Task 1 report |
| [`Task2/`](Task2/README.md) | Text extraction, entity matching, evaluation, RDF extensions, Q4–Q5 and the Task 2 report |
| [`Task1/web/`](Task1/web/README.md) | Shared web app for both tasks, with alarm investigation, related signals, queries and Task 2 evaluation |

## Which code is the knowledge graph and which is the web framework

The knowledge graph is built, checked and queried entirely in `Task1/kelmarsh_kg/` (Task 1) and
`Task2/` (Task 2). The web app in `Task1/web/` builds nothing: it loads the saved RDF exports of the graph
and shows them. Most of the web code
is a reusable page framework taken from the author's earlier wind-farm demo (its simulated data are not
used); a smaller part is written for this graph. The graph and its results do not depend on the web app:
every requirement of Task 1 and Task 2 can be checked with the command-line scripts and the saved results alone.

```
Kelmarsh CSV files ──> Task1/kelmarsh_kg  (build, checks, queries, RDF export)  ──> output/rdf/kelmarsh_task1.nt.gz ──┐
alarm messages, signal names ──> Task2  (extraction, matching, scoring, integration) ──> out/rdf/kelmarsh_task2.nt ───┤ read only
                       Task1/web  ──  graph-specific layer (SPARQL, API, pages)  <─────────────────────────────────────┘
                                  └─  framework (server, theme, charts, 3D viewer, libraries)
```

**1. Knowledge graph code** (`Task1/kelmarsh_kg/`, the course work)

| File | Role |
|---|---|
| `build.py` | Reads the source CSV files and builds nodes, edges and properties; handles missing values, duplicates and rejected records, with logs in `output/build_log/` |
| `kg_common.py` | Shared identifiers, file paths, SCADA interval rule, saving and loading the graph |
| `data/manual_signal_component.csv`, `data/dataset_meta.json` | Hand-made signal → component table (13 rows) and dataset assumptions |
| `checks.py` | Integrity checks, rebuild test, 50-fact source sample (`output/checks/`) |
| `queries.py` | Q1–Q3 on the graph (NetworkX), saved results in `output/results/` |
| `kg_rdf.py`, `export_rdf.py` | RDF version of the graph (SOSA/SSN, PROV-O, SKOS) and round-trip check |
| `rdf/ontology.ttl`, `rdf/shapes.ttl`, `rdf/queries/*.rq` | Schema, SHACL shapes, SPARQL queries |
| `sparql_queries.py`, `validate_shacl.py` | Q1–Q3 in SPARQL compared with `queries.py`; SHACL validation |
| `tests/test_rdf.py` | Tests of the graph and the RDF export |

About 2,200 lines of Python plus about 490 lines of RDF and SPARQL. `tools/` only produces the report
figures and PDFs; it is not part of the graph.

**1b. Knowledge graph code of Task 2** (`Task2/`, the course work; see [`Task2/README.md`](Task2/README.md))

| File | Role |
|---|---|
| `build/01_texts.py` | Texts (58 alarm messages, 60 signal names) and the development / held-out split |
| `build/02_baseline.py`, `build/03_llm.py`, `llm/` | Baseline (catalogue aliases and cue words) and the LLM method with its prompt and saved raw outputs |
| `build/04_score.py`, `eval/` | Reference labels drafted and reviewed by Codex, scoring (precision, recall, F1, entity matching) and error list |
| `build/05_integrate.py` | Adds the extracted facts to the Task 1 graph as `out/rdf/kelmarsh_task2.nt`, each with its source text |
| `build/06_queries.py`, `rdf/` | Task 2 ontology, SHACL shapes and SPARQL; Q1–Q5 before and after |
| `build/07_coverage.py` | Counts alarms with relevant readings and estimates how coverage would change with extra SCADA channels |
| `tests/test_task2.py` | Tests of Task 2 |

About 1,850 lines of Python, RDF and SPARQL.

**2. Web code written for this graph** (`Task1/web/`, reads the graph, changes nothing)

| File | Role |
|---|---|
| `app/kelmarsh/store.py` | Loads `kelmarsh_task1.nt.gz` and `ontology.ttl` into an in-memory Oxigraph store; every data request is a SPARQL query, and Q1–Q3 run the course project's own `.rq` files. Loads `Task2/out/rdf/kelmarsh_task2.nt`, when present, into a separate named graph (see below) |
| `app/routers/kg_api.py` | The `/api/kg/...` JSON endpoints over `store.py` (Task 2: `/api/kg/task2/event`, `/api/kg/query/q4`, `/api/kg/task2/evaluation`) |
| `app/static/js/page_*.js` | One script per page: alarm investigation, turbine, queries, structure, statistics, checks, overview, Task 2 evaluation |
| `app/templates/*.html` except `base.html` | Page content and labels |
| `tests/test_kg_web.py` | Tests of the API against the graph |

About 3,350 lines, of which about 400 show Task 2.

**3. Web framework** (`Task1/web/`, reusable, contains no graph knowledge)

| File | Role |
|---|---|
| `main.py`, `app/paths.py`, `app/routers/pages.py`, `app/templates/base.html` | FastAPI server, routing, page shell (navigation, language switch, evidence drawer) |
| `app/static/css/graphite-pro.css`, `kg.css`, `kg-ui.css`, `kg-glass.css` | Page theme (`kg-glass.css`: glass navigation layer and motion, loaded last) |
| `app/static/js/kg_app.js`, `kg_i18n.js` | Shared helpers (API calls, tables, ECharts chart setup, evidence drawer) and Chinese/English text |
| `app/static/js/turbine3d_app.js`, `app/static/models/*.glb` | 3D turbine viewer from the earlier demo; it reports which part was clicked, and `page_turbine.js` maps that part to the graph's components |
| `app/static/vendor/` | Third-party libraries: three.js, ECharts, Draco (not written by the author) |

About 3,300 lines written by the author (1,330 of them the 3D viewer), plus the third-party libraries.

To check the course work, read parts 1 and 1b. Part 2 shows how the same graph and the same query files are
used in a browser. Part 3 can be replaced by any other front end without changing the graph or its results.

### Task 2 in the web app (optional)

The web app is a viewer, not part of the required work: the Task 2 scores, error analysis and before/after
answers are produced by the scripts in `Task2/` and saved in `Task2/out/` and `Task2/eval/`.

- **What it shows.** On the alarm investigation page, the tab *Related signals (Q5)* takes the selected alarm
  along the Task 2 path: alarm → its code → mentions in the code's message → the components and conditions
  they refer to → the signals linked to those components (Task 2 query `rdf/queries/q5_signals.rq`). It shows a
  diagram whose edges are coloured by evidence (Task 1 structured data, text extraction, Task 1 manual table,
  component catalogue), the message with the extracted spans marked, every mention with its matching result
  (resolved or left unresolved), the relations stated in the message, and the related signals, which one
  click adds to the trend charts. Each item keeps its source line and extraction method.
- **Q4 on the query page.** The tab *Q4* runs `Task2/rdf/queries/q4.rq` and `q4_components.rq` as they
  are, on the Task 1 graph alone (0 of 58 codes linked to a part) or on Task 1 + Task 2 (44 of 58 codes,
  30 components), with the SPARQL text, the path diagram and a source button for each code.
- **Evaluation page.** `/evaluation` (Method & validation → Task 2 evaluation) draws the held-out scores,
  F1 per relation type, every scored error, the Q5 coverage funnel (547 → 15) and the 8-channel what-if
  (15 → 159). It only reads the files written by `Task2/build/04_score.py` and `07_coverage.py`.
- **Before and after.** A switch shows the same alarm with the Task 1 graph only (the code has no path to any
  component or signal) and with Task 1 + Task 2.
- **Task 1 answers do not change.** The Task 2 file is loaded into its own named graph. Task 1 pages and
  queries read the default graph only; the Task 2 view queries both graphs together. A test checks this
  (`tests/test_kg_web.py`). Without the Task 2 file the app shows Task 1 only. The page footer shows the
  SHA-256 of both loaded files.
- **The Task 1 version** of the web app is kept at tag
  [`task1-final`](https://github.com/y2947392676/kelmarsh-wind-farm-kg-project/tree/task1-final).

## Quick start

No raw data, database or API key is needed: the saved graph is in the repository.

```bash
git clone https://github.com/y2947392676/kelmarsh-wind-farm-kg-project.git
cd kelmarsh-wind-farm-kg-project/Task1/kelmarsh_kg
pip install -r requirements.txt
python queries.py          # Q1-Q3 with NetworkX, results in output/results/
python sparql_queries.py   # the same questions in SPARQL; prints "identical" for 8 of 8 examples

cd ../web
pip install -r requirements.txt
python main.py             # http://127.0.0.1:8000
```

Rebuilding the graph from the source files needs the Kelmarsh data from Zenodo
(record 16807551, CC BY 4.0); see [`Task1/kelmarsh_kg/README.md`](Task1/kelmarsh_kg/README.md) sections 1–2.

## Task 1 submission checklist

| Required material | File |
|---|---|
| Source data or access instructions | [Data](#data-where-it-comes-from-and-what-is-used) section above; `Task1/kelmarsh_kg/README.md` section 1; raw files are not redistributed |
| Schema and identifiers | [`docs/schema.md`](docs/schema.md), `Task1/kelmarsh_kg/rdf/ontology.ttl`, report section 3 |
| Code | `Task1/kelmarsh_kg/build.py`, `checks.py`, `queries.py`, `export_rdf.py`, `sparql_queries.py`, `validate_shacl.py` |
| Saved graph or export | `Task1/kelmarsh_kg/output/nodes.csv.gz`, `edges.csv.gz`; RDF `output/rdf/kelmarsh_task1.nt.gz` (3,001,601 triples) |
| Graph checks | `output/checks/check_report.md` (0 problems, identical rebuild), `shacl_report.md` (0 violations), `fact_verification_sample.csv` (50 of 50 facts checked by hand) |
| Runnable queries, saved results and explanations | `queries.py`, `rdf/queries/*.rq`; results in `output/results/` and `output/results/sparql/`; explanations and limits in report section 6 |
| README with requirements and rebuild steps | [`Task1/README.md`](Task1/README.md), `Task1/kelmarsh_kg/README.md`, `requirements.txt` |
| Report | `Task1/kelmarsh_kg/TASK1_REPORT.pdf` (English), `TASK1_REPORT_ZH.md` (Chinese), `TASK1_REPORT_EN_ZH.pdf` (side by side) |

## Main results (Task 1)

- 414,506 nodes and 828,863 edges: 547 Stop/Warning events with 58 codes, 413,879 observations of 13 signals.
- Q1: Kelmarsh 6 has 576 gearbox values on 2021-02-05.
- Q2: alarm code 1050 occurred 10 times, all on Kelmarsh 6 (08:33–08:46 on 2021-02-05).
- Q3: around the Kelmarsh 6 alarm at 08:33:07, drive-train acceleration rose from about 3.2 to 6.2 mm/s², and 16 alarms
  of the same turbine overlap the window (time order only, not cause).

## History

This repository combines two earlier repositories and keeps their commit history:
[kelmarsh-wind-farm-kg](https://github.com/y2947392676/kelmarsh-wind-farm-kg) (now `Task1/kelmarsh_kg/`) and
[kelmarsh-kg-web](https://github.com/y2947392676/kelmarsh-kg-web) (now `Task1/web/`).
