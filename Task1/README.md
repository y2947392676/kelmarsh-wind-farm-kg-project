# Task 1: Knowledge graph from structured data

| Folder | Contents |
|---|---|
| [`kelmarsh_kg/`](kelmarsh_kg/README.md) | The graph: build, checks, Q1–Q3 (Python and SPARQL), RDF export, SHACL, tests, Task 1 report (`TASK1_REPORT.pdf`, Chinese and side-by-side versions) |
| [`web/`](web/README.md) | Web front end: alarm investigation page, query forms, and an evidence panel that shows the source line of each fact |

The web front end reads the graph in `kelmarsh_kg/`, so keep the two folders side by side.

## Requirements

- Python 3.10 or newer (developed with Python 3.13 from Anaconda).
- Packages: `kelmarsh_kg/requirements.txt` and `web/requirements.txt`.
- No database or API key is needed. The raw Kelmarsh files are only needed to rebuild the graph
  and to open a cited source line (see `kelmarsh_kg/README.md`, section 1).

## Run the queries

```bash
git clone https://github.com/y2947392676/kelmarsh-wind-farm-kg-project.git
cd kelmarsh-wind-farm-kg-project/Task1/kelmarsh_kg
pip install -r requirements.txt
python queries.py          # Q1-Q3, results saved to output/results/
python sparql_queries.py   # the same questions in SPARQL, compared with queries.py
```

## Run the web front end

```bash
cd ../web
pip install -r requirements.txt
python main.py
```

Open http://127.0.0.1:8000 . Loading the RDF graph takes about 10 seconds at start-up. Stop the app with Ctrl+C.

## Rebuild and check

Run these in `kelmarsh_kg/`. `build.py` and `checks.py` need the raw data.

```bash
python build.py                 # rebuild the graph from the source files
python checks.py                # integrity checks, rebuild test, 50-fact source sample
python export_rdf.py --verify   # RDF version and round-trip check
python validate_shacl.py        # SHACL validation (about 4 minutes)
python -m pytest -q             # course tests
```

The web tests are run in `web/` with `python -m pytest -q`.

## Where the main results are

| Item | File |
|---|---|
| Schema and identifiers | `kelmarsh_kg/README.md` sections 3–4, `kelmarsh_kg/rdf/ontology.ttl` |
| Saved graph | `kelmarsh_kg/output/nodes.csv.gz`, `edges.csv.gz`, `output/rdf/kelmarsh_task1.nt.gz` |
| Graph checks | `kelmarsh_kg/output/checks/check_report.md`, `shacl_report.md` |
| Fact sample checked by hand | `kelmarsh_kg/output/checks/fact_verification_sample.csv` |
| Queries and saved results | `kelmarsh_kg/rdf/queries/*.rq`, `kelmarsh_kg/output/results/` |
| Use of LLMs | `kelmarsh_kg/README.md` section 8, section 8 of the report, `web/README.md` section 6 |
