# Task 2: Knowledge from text

**Status (2026-12-14):** finished. Report: [`TASK2_REPORT.md`](TASK2_REPORT.md) / `TASK2_REPORT.pdf`.
Texts, split, schema, both methods and their outputs were frozen on 2026-12-01; Codex drafted and
reviewed the 63 held-out labels (`eval/gold_heldout.jsonl`, no independent human check); scores in
`eval/results/` (held-out, 63 texts):

| Method | Entity F1 | Relation F1 | Entity matching |
|---|---|---|---|
| Baseline (aliases + cue words) | 0.952 | 0.917 | 44 / 47 correct |
| LLM (context-aware) | 0.988 | 0.995 | 53 / 53 correct (3 left unresolved, as in the reference) |

The scores measure agreement with an AI reference; see the report, sections 7 and 10.

## Texts

`data/texts.csv`: 118 short passages, as planned in the approved proposal.

| Kind | Count | Source |
|---|---|---|
| Alarm messages | 58 | `Message` of every distinct Stop/Warning code of Kelmarsh 1 and 6 in 2021, taken from the EventCode nodes of the Task 1 graph (source file and line kept) |
| Signal names | 60 (the proposal said 54; the mapping file has 60 rows, all 60 appear as columns of the selected SCADA files, and all are used) | `data/source/Kelmarsh_WT_dataSignalMapping.csv` (Zenodo record 16807551, CC BY 4.0; MD5 `ca8fe399ab15ae7111d3214c632efd36`); each row gives two names of one signal (Greenbyte title and manufacturer title), used together as one passage |

No cleaning is needed: each passage is one field value. The Message is a fixed description of its code,
so it is attached to the EventCode, not to each event.

**Split** (`eval/split.csv`, `build/01_texts.py`, seed 42): 60% of the eligible texts of each kind are
held out for the final evaluation: 35 messages and 28 signals, 63 texts in total. The 13 signals linked
by hand in Task 1 are not eligible and stay in the development part.

## Schema added in Task 2

| Item | Meaning |
|---|---|
| Component (entity list `data/component_catalogue.csv`, 58 entries) | Parts, sensors and external units, with aliases and `part_of`. The 7 Task 1 components keep their ids. |
| Condition (`data/condition_types.csv`, 19 types) | Abnormal or operating state stated in a message |
| `MENTIONS` EventCode → Component | The message names the component |
| `INDICATES` EventCode → Condition | The message states the condition |
| `HAS_CONDITION` Component → Condition | The message states the condition about that component |
| `MEASURES_ON` Signal → Component | Same meaning as in Task 1 |
| `MEASURED_BY` Signal → Component | The component is the sensor that produces the signal |
| Mention (node) | One name found in a text: exact span(s), text id, source row; `resolved` or `unresolved` |
| `HAS_MENTION` EventCode/Signal → Mention, `REFERS_TO` Mention → Component/Condition | The Mention path of the proposal schema (section 4); an unresolved Mention has no `REFERS_TO`. `MENTIONS` and `INDICATES` are kept as shortcuts |

## Methods

| | Baseline (`build/02_baseline.py`) | Changed method (`build/03_llm.py`) |
|---|---|---|
| Extraction | Catalogue aliases and condition cue words | LLM with the prompt in `llm/prompt.md`, JSON output only |
| Name to entity | The alias gives the id; context is not used | Id chosen from context (both signal names, words around it); `?` when unsure |
| Relations | Each condition joined to the nearest component; sensors → MEASURED_BY | Only relations the text states |
| Checks | Same checks for both: format, allowed ids and types, spans present in the text (`t2common.validate`); invalid LLM items go to `out/llm_rejected.csv` | |

## Evaluation

- On 2026-12-14 the author replaced the planned human review with a second pass by Codex in the
  same conversation. Codex checked all 63 rows of `eval/gold_heldout.xlsx` against the original
  texts and `eval/annotation_guide.md`. Neither pass accessed the method output directories or
  the Task 2 web view. The review retained all labels, including unresolved component IDs for
  `msg:707`, `msg:710` and `msg:8400`.
- `eval/ai_draft/` contains the prompt, original response, parsed draft and hash metadata.
  From the repository root, `python Task2/eval/check_gold.py --export` validates the format and
  exports the signed reference with the drafting model, reviewer and per-row change flags.
  Both methods use the same fixed labels and the scoring rules in section 5 of the guide.
- Scores measure agreement with an AI reference. The same assistant may repeat its own mistakes,
  and two language models may share biases. No independent human review took place. The report
  should state these limitations and the review result (0 of 63 rows changed).

**Historical wording.** The original `eval/ai_draft/prompt_for_chatgpt.md` anticipated a human
review, and the header of `build/t2common.py` calls the reference “human labels”. Both predate
the change in procedure. The prompt stays paired with the original response, and the frozen
checksum covers the entire Python file, including its header. The signed workbook and exported
records identify Codex as both drafter and reviewer.

- `eval/frozen_outputs.sha256` records the hashes of both methods and their outputs **before** the labels
  were written; `sha256sum -c eval/frozen_outputs.sha256` (in `Task2/`) shows they were not changed afterwards.
- Development scores (`eval/dev_labels.csv`) are printed by the build scripts but are not evidence:
  the development labels were written by the same model that is evaluated as the changed method.
- `build/04_score.py` scores both methods on the held-out labels: precision, recall and F1 for entities
  and for each relation type, separately for messages and signal names, entity-matching counts, 95%
  bootstrap intervals (2,000 resamples of texts, seed 42), and every error in `eval/results/errors.csv`.
  It stops if a frozen file has changed. `04_score.py --dev` runs the same code on the development labels
  (output in `out/dev_scores/`, not evidence).

## Adding the facts to the graph (`build/05_integrate.py`)

The Task 1 graph is not changed. The extracted facts are written to `out/rdf/kelmarsh_task2.nt`
(8,816 triples), which loads next to `Task1/kelmarsh_kg/output/rdf/kelmarsh_task1.nt.gz`, plus CSV copies
in `out/graph/`. The facts of the LLM method are used by default (`--method baseline` for the other);
the final choice follows the held-out scores.

- New nodes: 51 components (catalogue entries that Task 1 does not have), 19 conditions, 47 signals
  of the mapping file that are not among the 13 Task 1 signals. The 13 Task 1 signals are found by name.
- Every extracted relationship is a plain triple for queries and, per supporting text, an
  `rdf:Statement` with the source row of the text, the text, the spans, the method and
  `km:evidence "text_extraction"`. `PART_OF` comes from the catalogue (`km:evidence "catalogue"`).
- 157 Mention nodes (one per extracted name). The 3 names the method left unresolved ("battery" twice,
  "FPM") stay as Mentions without `REFERS_TO` and add no other link; see `out/graph/unresolved.csv`.
- Source identifiers promised in the proposal (`turbine:KWF6`, `signal:456`): the static turbine CSV
  (`data/source/Kelmarsh_WT_static.csv`, Zenodo 16807551, MD5 `af3a038f0f7fddfc1608ad0bfc8cf5ba`) gives the
  aliases (KWF6, SEN 93425), manufacturer, rated power, hub height, rotor diameter and commissioning date of
  Kelmarsh 1 and 6; the signal mapping CSV gives the Greenbyte id and manufacturer name of the 13 Task 1
  signals. 40 properties, each with its source row (`out/graph/task2_properties.csv`). The Task 1 ids stay;
  `rdf/queries/source_ids.rq` finds a turbine or signal by its source identifier.
- SHACL (`rdf/shapes_task2.ttl`, terms in `rdf/ontology_task2.ttl`): 0 violations. Besides types and source
  rows, the shapes check that a component mention refers to a Component and a condition mention to a
  Condition, and that each direct MENTIONS / INDICATES edge of an alarm code matches one of its mentions (both
  ways). Tests break a copy of the file in each of these ways and expect a violation.
- `rdf/queries/q5_values.rq` returns readings only for a signal linked to a component that the alarm message
  names, on the alarm's turbine, in the window. Tested with L842 + drive-train acceleration (rows) and the
  counterexample L593 (gear bearing) + generator bearing temperature (no rows, although that channel has
  readings in the window).
- `out/graph/integration_log.md` compares the extracted links of the 13 Task 1 signals with the hand-made
  Task 1 table: 10 the same, 3 gear-oil signals linked to the gear oil system, which is a part of the gearbox.

## Q1–Q5 before and after (`build/06_queries.py`)

SPARQL on one store: first the Task 1 graph alone, then with the Task 2 file added; the query files are the
same. Full answers: `out/results/before_after.md` and the CSV files next to it.

| Question | Before (Task 1) | After (Task 1 + Task 2) |
|---|---|---|
| Q1 gearbox values, Kelmarsh 6, 2021-02-05 | 576 values of 4 signals (manual links) | the same 576 values; the 3 gear-oil signals are also reached through the gear oil system (`q1_parts.rq`) |
| Q2 events of codes 1050 and 1700 | event lists | the same events + the component and condition named by the message |
| Q3 alarms in the window of L842 | 16 alarms with code and message | the same 16 + their components and conditions |
| Q4 parts and conditions in alarm messages | not answerable | 44 of 58 codes name a component (30 components), path EventCode → Mention → Component; 3 unresolved names listed; `q4.rq`, `q4_components.rq` |
| Source ids KWF6, signal 456 | not found | KWF6 → `turbine:Kelmarsh_6` (static CSV line 7); 456 → `signal:drive_train_acceleration` (mapping line 12) |
| Q5 relevant sensors of an alarm | not answerable (Q3 lists all 13 channels) | code 1050 → Mention "Drivetrain" → drivetrain → signal 456 drive-train acceleration, 3.1 to 6.2 mm/s² (rows 07:40 to 08:30, the row that contains the alarm); code 1700 → gear bearing → no matching measurement |

These answers use the LLM facts and are only as good as the extraction; the held-out scores say how good that is.

## Run

```bash
cd Task2/build
python 01_texts.py     # texts and split
python 02_baseline.py  # baseline output: out/baseline_raw.jsonl
python 03_llm.py       # checks the saved LLM output, no model call: out/llm_validated.jsonl
python 04_score.py     # after the labels: scores in eval/results/ (04_score.py --dev for a trial run)
python 05_integrate.py # facts -> out/rdf/kelmarsh_task2.nt, SHACL check
python 06_queries.py   # Q1-Q5 before and after: out/results/before_after.md (about 30 s)
python 07_coverage.py  # Q5 coverage of all 547 alarms; part B reads the raw SCADA files: out/results/coverage.md
cd ../..
python -m pytest -q Task2/tests
```

Requirements: Python 3.11+, `openpyxl` (labelling sheet), plus the Task 1 requirements (pandas, rdflib, pyoxigraph, pyshacl).

## Use of LLMs in Task 2

- Claude Opus 5.5 (`claude-opus-5-5`) in Claude Code (Claude desktop app), 2026-12-01: wrote the Task 2
  code and the draft catalogue, condition list, annotation guide and development labels, and ran the
  changed extraction method (prompt and raw output saved in `llm/`). On 2026-12-10 it wrote the scoring,
  integration and query scripts (`04`–`06`), the Task 2 ontology, shapes and SPARQL queries. Wu Haoyang chose the design
  (texts, method, evaluation design) and approved the revised review procedure.
- Codex (OpenAI GPT-6, build not shown) drafted the labels on 2026-12-14 using only
  `eval/ai_draft/prompt_for_chatgpt.md` and wrote `eval/ai_draft/response.txt`. It then checked
  its response and reviewed every imported row in a second pass. The workbook and export
  identify Codex as the reviewer.
- The catalogue, the condition list and the baseline cue words were written after the full list of 58
  messages had been read during data inspection, before the split. No rule or prompt was changed after
  the held-out labels were written. This makes the catalogue coverage of the held-out texts optimistic;
  the report will state this as a limitation.
- The changed method was run in the Claude desktop app, not through a script or a paid API. The run
  cannot be repeated exactly, and its sampling settings are unknown. What is kept is the exact prompt
  (`llm/prompt.md`) and the unchanged raw output (`llm/raw/claude_outputs.jsonl`), so the checks, the
  scores and the graph can be rebuilt without calling a model. The same model also drafted the
  catalogue, the annotation guide and the development labels; the report states this as a limitation.

## Viewing Task 2 in the web app (optional)

`Task1/web` loads `out/rdf/kelmarsh_task2.nt` next to the Task 1 graph (in a separate named graph, so the
Task 1 answers stay as submitted) and shows the Task 2 path of an alarm in the tab *Related signals (Q5)* of
the alarm investigation page. The page `/evaluation` draws the scores, errors and coverage from
`eval/results/` and `out/results/`. See the section "Task 2 in the web app" of the main README. The web view is
not used for scoring; all results come from the scripts above.
