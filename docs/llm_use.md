# Use of LLMs

## Task 2 held-out reference labels

On 2026-12-14, Codex (OpenAI GPT-6, build not shown) drafted the 63 reference labels and reviewed
each row in the same conversation. The author approved the procedure. There was no independent
human review. All 63 rows retained their original labels, including three unresolved component IDs.
The [Task 2 evaluation notes](../Task2/README.md#evaluation) describe the scoring limitations.

The other Task 2 work (code, catalogue, annotation guide, the LLM extraction run of 2026-12-01, the report draft)
was done with Claude Opus 5.5 in Claude Code; see [Task 2 README, Use of LLMs](../Task2/README.md#use-of-llms-in-task-2) and
section 12 of the Task 2 report.

## Task 1

The author, Wu Haoyang, defined the scope, selected the data, made the design decisions and checked the
results. AI tools helped with code, documentation and review. No graph fact comes from a model answer:
every fact is read from the Kelmarsh source files, and the graph and query results can be rebuilt
without any model call.

| Tool | Dates | Role |
|---|---|---|
| ChatGPT and Claude Code | before 2026-11-03 | planning and editing of the proposal (stated in the proposal) |
| Claude Code, Claude Opus 5.5 (`claude-opus-5-5`) | 2026-11-15, 11-16, 11-17, 11-30, 12-01, 12-10 | Task 1 code (graph build, checks, queries, RDF export), web front end, English/Chinese code comments, the time-convention check, the Q3 window query, reports and documentation; on 2026-12-10 it reorganized this repository's README and `docs/` |
| ChatGPT / Codex | 2026-11-16, 2026-11-30 | review and revision |

Application versions and the ChatGPT/Codex model versions were not recorded. The tools used default settings.

**How the outputs were checked**

- The graph was rebuilt from the raw files and checked for unique ids, required properties, allowed
  relationship types and cardinality (0 problems; `Task1/kelmarsh_kg/output/checks/check_report.md`).
- 50 randomly sampled facts were opened by the author in the original CSV files in Excel; all 50 are correct
  (`output/checks/fact_verification_sample.csv`, report Figure 2).
- The RDF export was checked by round trip, SHACL validation (0 violations) and by comparing SPARQL and
  Python answers to Q1–Q3 (8 of 8 identical).
- The query answers were checked by hand against Status line 842 and SCADA line 5102.

Detailed records: [`Task1/kelmarsh_kg/README.md`](../Task1/kelmarsh_kg/README.md) section 8, section 8 of the
[Task 1 report](../Task1/kelmarsh_kg/TASK1_REPORT.pdf), and section 6 of [`Task1/web/README.md`](../Task1/web/README.md).
