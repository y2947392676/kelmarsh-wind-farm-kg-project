<div class="head"><p>Peter the Great St. Petersburg Polytechnic University</p><p>Course “Knowledge Engineering and Knowledge Management”</p></div>

# Task 2 Report. Adding and Checking Knowledge from Text

<p class="sub">Project: Alarm-Centred Knowledge Graph for the Kelmarsh Wind Farm<br>Student: Wu Haoyang<br>Repository: <a href="https://github.com/y2947392676/kelmarsh-wind-farm-kg-project">github.com/y2947392676/kelmarsh-wind-farm-kg-project</a> (folder <code>Task2/</code>; the Task 1 graph is kept unchanged in <code>Task1/</code>, tag <code>task1-final</code>)</p>

<!-- contents -->

## 1 Aim

The Task 1 graph links alarm events, alarm codes, turbines, signals and observations. It cannot say **which part of the turbine an alarm is about**, or **which signals are relevant to an alarm**: the alarm code has only a message such as “High temp. gear bearing 1”, and only 13 signals were linked to a component by hand. Task 2 reads two kinds of short text, extracts components and conditions with their relationships, links the names to entities of one catalogue and adds the result to the Task 1 graph. The two new questions of the proposal (Q4 and Q5) then become answerable.

Section 2 describes the texts, Section 3 the added schema, Sections 4–5 the two methods and the entity matching, Section 6 the integration into the graph, Sections 7–8 the evaluation and the error analysis, Section 9 the questions before and after, and Section 10 the limitations.

## 2 Texts

The texts are 118 short passages, as agreed in the proposal (`Task2/data/texts.csv`, built by `build/01_texts.py`).

<p class="cap">Table 1 – Texts</p>

| Kind | Count | Source and identifier |
|---|---|---|
| Alarm messages | 58 | The `Message` of every distinct Stop/Warning code of Kelmarsh 1 and 6 in 2021, taken from the EventCode nodes of the Task 1 graph; id `msg:<code>`, source file and line kept |
| Signal names | 60 | `Kelmarsh_WT_dataSignalMapping.csv` (Zenodo 16807551, CC BY 4.0, MD5 `ca8fe399…`). Each row gives two names of one signal (Greenbyte title, manufacturer title), used together as one passage; id `sig:<Greenbyte id>` |

No cleaning or splitting was needed: each passage is one field value. A message is a fixed description of its code, so the extracted facts are attached to the EventCode, not repeated for each of the 547 events. The proposal planned 54 signal names; the mapping file has 60 rows and all 60 are columns of the selected SCADA files, so all are used.

## 3 Added schema

A **mention** is a name or phrase in a text; an **entity** is the component or condition it refers to. Both are kept.

<p class="cap">Table 2 – Items added in Task 2</p>

| Item | Meaning |
|---|---|
| Component (entity list `data/component_catalogue.csv`, 58 entries) | parts, sensors and external units with aliases and `part_of`; the 7 Task 1 components keep their ids |
| Condition (`data/condition_types.csv`, 19 types) | abnormal or operating state, e.g. `high_temperature`, `fault`, `icing` |
| Mention (node) | one name found in a text: exact span(s), text id, source row, `resolved` or `unresolved` |
| `HAS_MENTION` EventCode/Signal → Mention; `REFERS_TO` Mention → Component/Condition | path from a text to the entity; an unresolved mention has no `REFERS_TO` |
| `MENTIONS` EventCode → Component; `INDICATES` EventCode → Condition | shortcuts of the mention path, used by the queries |
| `HAS_CONDITION` Component → Condition | the message states the condition about that component |
| `MEASURES_ON` Signal → Component; `MEASURED_BY` Signal → Component | as in Task 1; `MEASURED_BY` when the component is the sensor itself |
| `PART_OF` Component → Component | from the catalogue, not from text |

## 4 Extraction methods

Both methods produce the same JSON record per text (components with spans and id, conditions with spans and type, and the relations) and pass the same checks (`t2common.validate`): JSON format, allowed ids and types, every span must occur in the text, and each relation must connect allowed types.

<p class="cap">Table 3 – Baseline and changed method</p>

| | Baseline (`build/02_baseline.py`) | Changed method (`build/03_llm.py`) |
|---|---|---|
| Extraction | catalogue aliases and condition cue words | LLM (Claude Opus 5.5) with the prompt `llm/prompt.md`, JSON output only |
| Name → entity | the alias gives the id; context is not used | the id is chosen from context (both signal names, axis or sensor numbers); `?` when unsure |
| Relations | each condition is joined to the nearest component | only relations the text states |
| Rejected / uncertain | — | invalid items go to `out/llm_rejected.csv` (0 items); `?` ids listed in `out/uncertain.csv` (3) |

**The one change** is context-aware extraction and matching. The baseline cannot tell that “Temp. Motor A1” is the pitch drive of axis 1, or that “Battery charge cycle axis 1 error” is about the pitch battery rather than the pitch drive of axis 1. These cases are frequent in the development texts, and a fixed alias table cannot resolve them without overfitting.

The LLM was run once in the Claude desktop app on 2026-12-01; the prompt and the unchanged raw output (`llm/raw/claude_outputs.jsonl`) are saved, and `03_llm.py` only checks them. The graph can therefore be rebuilt without a model call. Both methods and their outputs were frozen before the reference labels were written (`eval/frozen_outputs.sha256`, 10 files, checked by `04_score.py` before scoring).

## 5 Entity matching

**Alternative spellings.** Each catalogue entry has aliases, and the LLM also reads abbreviations: “g.oil” → `gear_oil_system`, “Temp. Motor A1” → `pitch_drive_1`, “Wind speed 2” → `anemometer_2`.

**Same name, different entity.** “Battery” can be the pitch battery or the UPS battery; “Blade” in a signal name is one of three blades. The method uses the rest of the text: “Battery charge cycle axis 1” → `pitch_battery`; “Blade angle … A | Pitch angle for blade 1” → `blade_1`. When the text gives no such context, the name is left unresolved.

**Merged, separate and unresolved records.**

- *Merged:* the 13 Task 1 signals are found by name in the mapping file and keep their Task 1 ids (e.g. Greenbyte signal 456 = `signal:drive_train_acceleration`); the 7 Task 1 components keep their ids. Kelmarsh 6 is also known as KWF6 and SEN 93425 in the static turbine file; these become aliases of `turbine:Kelmarsh_6`, not new nodes.
- *Separate:* `blade_1`, `blade_2`, `blade_3` are separate from the generic `blade`; `anemometer_1` and `anemometer_2` are separate from `anemometer`. They are linked by `PART_OF`, not merged.
- *Unresolved:* “battery” (msg:707 “Stop battery test”, msg:710 “Battery test”) and “FPM” (msg:8400 “Comm. failure FPM”). They stay Mention nodes without `REFERS_TO` and add no other link (`out/graph/unresolved.csv`).

## 6 Adding the facts to the graph

The Task 1 graph is not changed. `build/05_integrate.py` writes the LLM facts to `out/rdf/kelmarsh_task2.nt` (8,816 triples), which is loaded into the same store as the Task 1 export; the new facts point to existing Task 1 nodes (EventCode, Signal, Turbine, Component), so the result is one connected graph.

- New nodes: 51 components, 19 conditions, 47 signals of the mapping file that Task 1 does not have, 157 mentions.
- **Supporting passage.** Every extracted relationship is a plain triple for queries and, for each supporting text, an `rdf:Statement` with the source row, the text, the spans, the method and `km:evidence "text_extraction"`.
- **Stated vs. inferred.** `PART_OF` comes from the catalogue and is labelled `km:evidence "catalogue"`; source identifiers (aliases, Greenbyte ids, 40 properties) are labelled `"source_field"` with their source row. Two names in the same text are not linked unless the text states the relation (e.g. “Icing (anemometer)” gives `MENTIONS anemometer` and `INDICATES icing`, but no `HAS_CONDITION`).
- **Checks.** SHACL (`rdf/shapes_task2.ttl`): 0 violations. Besides types and source rows, the shapes require that a component mention refers to a Component and a condition mention to a Condition, and that each `MENTIONS`/`INDICATES` shortcut matches a mention of the same code (both ways). Tests break a copy of the file in each of these ways and expect a violation (14 Task 2 tests pass).
- **Comparison with the Task 1 hand-made table** (`out/graph/integration_log.md`): of the 13 Task 1 signals, 10 get the same component; the 3 gear-oil signals are linked to `gear_oil_system`, which is `PART_OF` the gearbox, so Q1 still reaches them.

## 7 Evaluation

### 7.1 Sample and reference

The split was fixed before any label was written (`eval/split.csv`, seed 42): 60% of the eligible texts of each kind are held out, **35 messages and 28 signal names, 63 texts**. The 13 signals linked by hand in Task 1 are not eligible and stay in the development part. No prompt example or rule was taken from or changed after the held-out texts were labelled. The labelling and scoring rules were written in advance (`eval/annotation_guide.md`, section 5).

**Reference procedure.** The plan was a human check of the reference. On 2026-12-14 the author changed this: Codex (OpenAI GPT-6, build not shown) drafted all 63 labels from the guide, the two catalogues and the texts only, and then reviewed every row a second time in the same conversation. 0 of 63 rows were changed in the review; the three unresolved ids were kept. Neither pass had access to the method outputs. The draft, the prompt and the per-row change flags are saved (`eval/ai_draft/`, `eval/gold_heldout.jsonl`). **No independent human check took place**, so the scores below measure agreement with an AI reference, not accuracy against a human-checked one (see Section 10).

### 7.2 Results

**What each count includes.** Entities: a predicted component or condition is correct when its span and a reference span contain each other and, for conditions, the type is the same; component ids are scored separately as entity matching. Relations: (text, type, subject id, object id) must all be the same, including direction. `MENTIONS` and `INDICATES` are built from the entity labels and therefore need the right id or type. Both methods are scored on the same 63 texts with the same code (`build/04_score.py`).

<p class="cap">Table 4 – Held-out scores (63 texts)</p>

| Method | Level | Correct | Incorrect | Missed | P | R | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Baseline | entities (components) | 47 | 0 | 6 | 1.000 | 0.887 | 0.940 |
| Baseline | entities (conditions) | 32 | 0 | 2 | 1.000 | 0.941 | 0.970 |
| Baseline | **entities, all** | 79 | 0 | 8 | 1.000 | 0.908 | **0.952** |
| Baseline | **relations, all** | 94 | 8 | 9 | 0.922 | 0.913 | **0.917** |
| LLM | entities (components) | 53 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| LLM | entities (conditions) | 32 | 0 | 2 | 1.000 | 0.941 | 0.970 |
| LLM | **entities, all** | 85 | 0 | 2 | 1.000 | 0.977 | **0.988** |
| LLM | **relations, all** | 102 | 0 | 1 | 1.000 | 0.990 | **0.995** |

<p class="cap">Table 5 – Relations by type (correct / incorrect / missed)</p>

| Type | Baseline | LLM |
|---|---|---|
| MENTIONS | 26 / 0 / 2 | 28 / 0 / 0 |
| INDICATES | 31 / 0 / 2 | 32 / 0 / 1 |
| HAS_CONDITION | 16 / 5 / 4 (F1 0.780) | 20 / 0 / 0 |
| MEASURES_ON | 18 / 3 / 1 (F1 0.900) | 19 / 0 / 0 |
| MEASURED_BY | 3 / 0 / 0 | 3 / 0 / 0 |

<p class="cap">Table 6 – Entity matching (reference components that the method found)</p>

| Method | Checked | Correct | Incorrect | Left unresolved by the method | Reference unresolved (`?`) |
|---|---:|---:|---:|---:|---:|
| Baseline | 47 | 44 | 3 | 0 | 0 |
| LLM | 53 | 53 | 0 | 0 | 3 (all three also left `?`, counted correct) |

The baseline did not find the three `?` names at all (they are not catalogue aliases), so they are missed entities, not matching cases.

By kind of text, the baseline has entity/relation F1 0.943/0.918 on messages and 0.977/0.913 on signal names; the LLM has 0.984/0.994 and 1.000/1.000. The 95% bootstrap intervals (2,000 resamples of texts, seed 42) are 0.919–0.981 (baseline) and 0.970–1.000 (LLM) for entities, 0.868–0.960 and 0.984–1.000 for relations. On the whole text level, the LLM record equals the reference in ids, types and relations for 61 of 63 texts, the baseline for 49.

**Change in quality.** The change helps most where context decides the entity or the relation: `HAS_CONDITION` (F1 0.780 → 1.000), `MEASURES_ON` (0.900 → 1.000) and entity matching (44/47 → 53/53). Condition extraction does not improve (2 missed by both methods). With about 100 reference relations, one missed or one extra relation moves relation F1 by about 0.5 point, and one relation with a wrong id (counted once as incorrect and once as missed) by about 1 point. The two methods differ in 14 texts; the gain is clear in the relation types above, but the sample is too small to rank smaller differences.

## 8 Error analysis

All errors are listed in `eval/results/errors.csv` (28 baseline rows, 3 LLM rows). The representative ones and their effect on the graph and the answers:

<p class="cap">Table 7 – Representative errors</p>

| Text | Error | Cause | Effect on the graph / answers |
|---|---|---|---|
| msg:716, msg:718 “Battery charge cycle axis 1/3 error” (baseline) | `pitch_battery` missed; `HAS_CONDITION pitch_drive_1 fault` added | “Battery” alone is not an alias of `pitch_battery`, and the fault is joined to the nearest component (“axis 1”) | Q4 would say these alarms are faults of the pitch drive; Q5 would offer the pitch-motor signals of that axis as relevant, which the text does not support |
| msg:683 “Limit switch error 95° axis 3” (baseline) | fault given to `pitch_drive_3` instead of `pitch_limit_switch` | nearest-component rule | same as above: the wrong part becomes the faulty one |
| msg:210 “Manual brake”, msg:6540 “Icing (anemometer)” (baseline) | `HAS_CONDITION` added that the text does not state | two names in one text are joined | a manual stop becomes a brake condition; the anemometer appears iced, although the text does not say so; the bracket may only name the detector |
| sig:1621/1622 “Temp. Motor A1/A2”, sig:80 “Blade … A \| … blade 1” (baseline) | generic id (`pitch_motor`, `blade`) instead of the per-axis id | aliases ignore the axis number | the readings cannot be tied to one axis or blade, so axis-level questions mix three axes |
| sig:1618 “Metalscan particl. g.oil” (baseline) | `gear_oil_system` missed | abbreviation “g.oil” is not an alias | the particle signal is not reached from the gearbox (Q1-type questions) |
| msg:6682 “Icing (dev. electr. power)” (baseline and LLM) | condition `deviation` missed | the LLM read “dev. electr. power” as the way icing was detected (its note says so). The bracket is ambiguous; for the similar “(anemometer)” in msg:6540 the reference also adds no condition of the anemometer | code 6682 lacks `INDICATES deviation`; Q4 lists only icing for it. This is a borderline case that the guide does not settle |
| msg:7325 “Time sync. failed (SNTP error)” (LLM) | one `fault` missed | the LLM gave “failed” and “error” as two spans of one fault; the reference has two fault items | none: `INDICATES fault` is present once either way; it is a counting difference |

The LLM errors change one detail of the answers: Q4 lists icing but not deviation for code 6682. Q1–Q3 and Q5 do not change (msg:7325 still has `INDICATES fault`). The baseline errors would change more: they add wrong component–condition links in exactly the place Q4 and Q5 read. The graph therefore uses the LLM facts.

## 9 Questions before and after

All five questions were run on one store, first with the Task 1 graph only and then with the Task 2 file added, using the same query files (`build/06_queries.py`, `out/results/before_after.md`). Q2, Q4 and Q5 follow several domain relationships; Q4 and Q5 combine the structured records with facts extracted from text.

<p class="cap">Table 8 – Answers before and after Task 2</p>

| Question | Before (Task 1) | After (Task 1 + Task 2) |
|---|---|---|
| Q1 gearbox values, Kelmarsh 6, 2021-02-05 | 576 values of 4 signals (hand-made links) | the same 576 values; the 3 gear-oil signals are also reached through `gear_oil_system PART_OF gearbox` |
| Q2 events of codes 1050 and 1700 | event lists | the same events + the component and condition named by each message |
| Q3 alarms in the window of event L842 | 16 alarms with code and message | the same 16 + their components and conditions |
| Q4 which parts and conditions do alarm messages name? | not answerable | 44 of 58 codes name a component (30 components), path EventCode → Mention → Component; 3 unresolved names listed |
| Q5 which signals are relevant to an alarm, and what did they show? | not answerable (Q3 can only list all 13 channels) | code 1050 → mention “Drivetrain” → `drivetrain` → signal 456 drive-train acceleration: 3.1 to 6.2 mm/s² in the hour up to the alarm row; code 1700 → `gear_bearing` → **no matching measurement** among the loaded channels |
| Source ids | KWF6 and signal 456 not found | KWF6 → `turbine:Kelmarsh_6` (static file line 7); 456 → `signal:drive_train_acceleration` (mapping line 12) |

`q5_values.rq` returns readings only for a signal linked to a component that the alarm names, on the alarm's turbine, inside the window; a test runs the counterexample L593 (gear bearing) with the generator bearing temperature and expects no rows.

**What the data still cannot answer.** The readings in Q5 show what was recorded before an alarm, not why it happened. For code 1700 the gear bearing has no sensor among the 13 loaded channels; gear oil temperature belongs to a larger part and cannot stand in for the bearing temperature. Across all alarms, the extracted links are much richer than the loaded measurements:

<p class="cap">Table 9 – How many alarm events Q5 can follow to a reading (2021, Kelmarsh 1 and 6)</p>

| Step (each event counted once) | Alarm codes | Alarm events |
|---|---:|---:|
| Stop and Warning events of Kelmarsh 1 and 6 in 2021 | 58 | 547 |
| the message names at least one component (Task 2) | 44 | 395 |
| a signal is linked to that same component (Task 2) | 21 | 162 |
| the graph has readings of that signal for the alarm's turbine (Task 1, 13 channels) | 7 | 16 |
| at least one full 10-minute row in the 60 minutes before the alarm | 6 | 15 |

Computed by `build/07_coverage.py` (SPARQL selections over the merged store, the same paths as `q5_signals.rq` and `q5_values.rq`; per-event flags in `out/results/coverage_events.csv`); 15 is a count of events, not of independent faults (the 10 events of code 1050 on Kelmarsh 6 fall into two 10-minute rows).

The limiting step is the measurement data, not the text extraction: Task 1 loaded 13 of 303 SCADA columns. Part B of `07_coverage.py` runs the same last step on the raw SCADA files for all 43 linked signals (all found as columns). Starting from the 11 Task 1 channels that are linked to a component, it adds the column that covers the most new events, one at a time (`out/results/coverage_channels.csv`): second wind-speed sensor 52, cable windings 86, converter ambient temperature 104, the three pitch motor currents 147, grid current 158, pitch angle A **159** events — the same number as all 43 columns together. A first trial by Codex during a project review gave the same columns and counts. These channels are not loaded; their component links come from the Task 2 extraction, and whether a channel measures the condition an alarm states (e.g. a motor current for a pitch fault) must be checked before they are added.

## 10 Limitations

1. **The reference was not checked by a person.** The same AI drafted and reviewed it, and the review changed no row. Self-review keeps the draft's errors. The scores measure agreement between two language models (Claude for the method, Codex for the reference), which may share biases; the high LLM score (relation F1 0.995) should be read in this light. The baseline is rule-based and does not share these biases. Its errors in Table 7 can be checked by reading the text alone (e.g. “Battery charge cycle axis 1” is about a battery), which supports the reference in those cases; it does not show that the reference is right where both language models agree.
2. **Catalogue written after reading all messages.** The catalogue, the condition list, the baseline cue words and the annotation guide were drafted by Claude after the 58 messages had been read during data inspection, before the split. Catalogue coverage of the held-out texts is therefore optimistic, for both methods.
3. **The same model** drafted the catalogue and guide and is the changed method. Development scores, whose labels Claude also wrote, are not used as evidence.
4. **The LLM run cannot be repeated exactly.** It ran in the Claude desktop app with unknown sampling settings; the exact prompt and raw output are kept, and the graph is rebuilt from them without a model call.
5. **Small sample.** 63 texts, about 100 relations; one relation error moves F1 by about 0.5 to 1 point, and some types have fewer than 25 items (`MEASURED_BY` has 3).
6. **Short texts.** Messages and signal names are short and formulaic; the results do not carry over to long maintenance reports.

## 11 Future work

The following changes would add knowledge to the graph rather than only check it. They were left for after the defense because each one changes the graph, the statistics and the before/after results reported here.

1. **Load the channels that close the measurement gap.** Section 9 shows that 8 more SCADA columns would let 159 instead of 15 alarm events reach a reading. They should go into a separate RDF extension graph (for example `kelmarsh_channels_ext.nt` in its own named graph), built by the same observation code with the same identifiers and source lines, so that the frozen Task 1 export and the tag `task1-final` stay unchanged. Before loading, the component link of each channel must be checked by hand, and the Q5 answer must say when a channel describes the component but not the stated condition (e.g. a pitch motor current for a limit-switch fault).
2. **Component instances per turbine and questions across alarms and turbines.** Components are now shared concepts (`component:gearbox`). Adding one instance per turbine (Kelmarsh 6 gearbox `PART_OF` Kelmarsh 6, typed as the shared concept) would allow questions such as: which different codes concern the same component; which component types raise alarms on both turbines; which alarms of the same component cluster in one time window. The condition stated in a message would stay attached to the code and its source text, not to the instance, so that one alarm does not become a permanent property of a part.
3. **Layered evidence for Q5.** For an alarm without a direct sensor (code 1700, gear bearing), the answer would show three layers instead of an empty result: direct measurement (none), background readings of the parent component through `PART_OF` (gearbox oil temperature, labelled as background, not as the bearing temperature), and the missing evidence. 55 of the 233 events without a directly linked signal have such a parent-component path to a loaded channel; whether a reading exists in each event's window still has to be checked.

## 12 Use of language models

| Tool and model | Role | Date |
|---|---|---|
| Claude Opus 5.5 (`claude-opus-5-5`), Claude Code in the Claude desktop app | wrote the Task 2 code, catalogue, condition list, annotation guide, development labels, ontology, shapes and queries; ran the changed extraction method (prompt and raw output in `llm/`); drafted this report | 2026-12-01 to 2026-12-14 |
| Codex (OpenAI GPT-6, build not shown) | drafted the 63 held-out reference labels and reviewed them in a second pass; reviewed the project | 2026-12-14 |

Wu Haoyang chose the texts, the methods and the evaluation design and decided the change of the reference procedure. An LLM response is not used as a factual source: every fact in the graph has a source row in the Kelmarsh data.

## 13 Rebuild

```bash
cd Task2/build
python 01_texts.py      # texts and split
python 02_baseline.py   # baseline output
python 03_llm.py        # checks the saved LLM output (no model call)
python 04_score.py      # scores -> eval/results/ (stops if a frozen file changed)
python 05_integrate.py  # facts -> out/rdf/kelmarsh_task2.nt, SHACL check
python 06_queries.py    # Q1-Q5 before and after -> out/results/before_after.md
python 07_coverage.py   # Q5 coverage (part B needs the raw SCADA files)
cd ../.. && python -m pytest -q Task2/tests
```

Requirements: Python 3.11+, the Task 1 requirements (pandas, rdflib, pyoxigraph, pyshacl) and `openpyxl`.

## References

1. Plumley C., Takeuchi R. Kelmarsh wind farm data. Version 4. Zenodo, 2025. DOI: 10.5281/zenodo.16807551. Licence CC BY 4.0.
2. W3C. SHACL Shapes Constraint Language. W3C Recommendation, 2017.
3. W3C. Semantic Sensor Network Ontology (SOSA/SSN). W3C Recommendation, 2017.
