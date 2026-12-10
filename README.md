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
| Source data or access instructions | `Task1/kelmarsh_kg/README.md` section 1 (Zenodo record, download, files used); raw files are not redistributed |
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
