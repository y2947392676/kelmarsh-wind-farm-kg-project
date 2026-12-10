# Kelmarsh Wind Farm Knowledge Graph

Course project for *Knowledge Engineering and Knowledge Management* (SPbPU). Author: Wu Haoyang.

The graph connects the 2021 Stop/Warning alarms of two Kelmarsh wind turbines, their alarm codes and the
10-minute SCADA readings, so that a maintenance analyst can see which measurements were recorded around
an alarm. Every fact keeps the source file and line it came from.

## Status

| Stage | Status | Where |
|---|---|---|
| Proposal | approved 3 November | [`docs/Kelmarsh_KG_Project_Proposal.pdf`](docs/Kelmarsh_KG_Project_Proposal.pdf) |
| Task 1: graph from structured data | approved 1 December; approved version = tag [`task1-final`](https://github.com/y2947392676/kelmarsh-wind-farm-kg-project/tree/task1-final) | [`Task1/`](Task1/README.md) |
| Task 2: knowledge from text | in progress | will be added in `Task2/` |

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
  static turbine files (the signal-mapping file is planned for Task 2).
- The raw files are not stored in this repository. To rebuild the graph, download the zip and unzip it to
  `Task1/kelmarsh_kg/raw_data/Kelmarsh_SCADA_2021_4456/`
  (see [`Task1/kelmarsh_kg/README.md`](Task1/kelmarsh_kg/README.md) sections 1–2). The saved graph in the
  repository is enough to run all queries.

## Repository layout

| Path | Contents |
|---|---|
| [`docs/`](docs/) | Proposal, [schema summary](docs/schema.md), [defence guide](docs/defense.md), [use of LLMs](docs/llm_use.md) |
| [`Task1/kelmarsh_kg/`](Task1/kelmarsh_kg/README.md) | Task 1 code, saved graph, checks, queries and results, RDF version, tests, Task 1 report |
| [`Task1/web/`](Task1/web/README.md) | Web front end: alarm investigation page, query forms, source-line drawer |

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
