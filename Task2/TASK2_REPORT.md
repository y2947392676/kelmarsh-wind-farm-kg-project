<div class="head"><p>Peter the Great St. Petersburg Polytechnic University</p><p>Course “Knowledge Engineering and Knowledge Management”</p></div>

# Task 2 Report. Adding and Checking Knowledge from Text

<p class="sub">Project: Alarm-Centred Knowledge Graph for the Kelmarsh Wind Farm<br>Student: Wu Haoyang<br>Repository: <a href="https://github.com/y2947392676/kelmarsh-wind-farm-kg-project">github.com/y2947392676/kelmarsh-wind-farm-kg-project</a> (folder <code>Task2/</code>; the Task 1 graph is kept unchanged in <code>Task1/</code>, tag <code>task1-final</code>)</p>

<!-- contents -->

## 1 Aim

My Task 1 graph links alarm events, alarm codes, turbines, signals and observations, but it cannot tell which part of the turbine an alarm is about, or which signals matter for that alarm. An alarm code only carries a message such as “High temp. gear bearing 1”, and I had linked only 13 signals to a component by hand. In Task 2 I read two kinds of short text, extract components, conditions and the relations between them, link the names to entities in one catalogue and add the result to the Task 1 graph. With these facts the two new questions from my proposal, Q4 and Q5, can be answered.

Sections 2 and 3 describe the texts and the schema I added. Sections 4 and 5 cover the two methods and the entity matching, Section 6 the integration, Sections 7 and 8 the evaluation and the errors, Section 9 the questions before and after, and Sections 10 and 11 the limitations and what I would do next.

## 2 Texts

I use 118 short passages, as agreed in the proposal (`Task2/data/texts.csv`, built by `build/01_texts.py`).

<p class="cap">Table 1 – Texts</p>

| Kind | Count | Source and identifier |
|---|---|---|
| Alarm messages | 58 | The `Message` of every distinct Stop/Warning code of Kelmarsh 1 and 6 in 2021, taken from the EventCode nodes of the Task 1 graph; id `msg:<code>`, source file and line kept |
| Signal names | 60 | `Kelmarsh_WT_dataSignalMapping.csv` (Zenodo 16807551, CC BY 4.0, MD5 `ca8fe399…`). Each row gives two names of one signal (Greenbyte title, manufacturer title), which I use together as one passage; id `sig:<Greenbyte id>` |

The texts needed no cleaning or splitting, because each passage is a single field value. A message is the fixed description of its code, so I attach the extracted facts to the EventCode instead of repeating them for each of the 547 events. The proposal planned 54 signal names. The mapping file has 60 rows, and all 60 are columns of the SCADA files I selected, so I use all of them.

## 3 Added schema

I keep both the mention, which is a name or phrase in a text, and the entity it refers to (a component or a condition).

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

Both methods write the same JSON record for each text (components with spans and id, conditions with spans and type, and the relations), and both go through the same checks in `t2common.validate`: the JSON format, allowed ids and types, every span must occur in the text, and every relation must connect allowed types.

<p class="cap">Table 3 – Baseline and changed method</p>

| | Baseline (`build/02_baseline.py`) | Changed method (`build/03_llm.py`) |
|---|---|---|
| Extraction | catalogue aliases and condition cue words | LLM (Claude Opus 5.5) with the prompt `llm/prompt.md`, JSON output only |
| Name → entity | the alias gives the id; context is not used | the id is chosen from context (both signal names, axis or sensor numbers); `?` when unsure |
| Relations | each condition is joined to the nearest component | only relations the text states |
| Rejected / uncertain | — | invalid items go to `out/llm_rejected.csv` (0 items); `?` ids listed in `out/uncertain.csv` (3) |

The one change I test is extraction and matching that use the context of the text. The baseline cannot see that “Temp. Motor A1” is the pitch drive of axis 1, or that “Battery charge cycle axis 1 error” is about the pitch battery and not the pitch drive of axis 1. Such cases are common in the development texts, and I could not cover them with a fixed alias table without fitting it to those texts.

I ran the LLM once in the Claude desktop app on 2026-12-01 and saved the prompt and the raw output unchanged (`llm/raw/claude_outputs.jsonl`); `03_llm.py` only checks them, so the graph can be rebuilt without calling a model. I froze both methods and their outputs before the reference labels were written (`eval/frozen_outputs.sha256`, 10 files), and `04_score.py` checks these hashes before it scores anything.

## 5 Entity matching

Alternative spellings. Every catalogue entry has aliases, and the LLM also reads abbreviations: “g.oil” → `gear_oil_system`, “Temp. Motor A1” → `pitch_drive_1`, “Wind speed 2” → `anemometer_2`.

Same name, different entity. “Battery” can be the pitch battery or the UPS battery, and “Blade” in a signal name is one of three blades. The method decides from the rest of the text: “Battery charge cycle axis 1” → `pitch_battery`; “Blade angle … A | Pitch angle for blade 1” → `blade_1`. If the text gives no such clue, the name stays unresolved.

The graph has examples of merged, separate and unresolved records:

- *Merged:* the 13 Task 1 signals are found by name in the mapping file and keep their Task 1 ids (for example, Greenbyte signal 456 is `signal:drive_train_acceleration`), and the 7 Task 1 components keep their ids. The static turbine file also calls Kelmarsh 6 KWF6 and SEN 93425; I store these as aliases of `turbine:Kelmarsh_6`, not as new nodes.
- *Separate:* `blade_1`, `blade_2` and `blade_3` stay separate from the generic `blade`, and `anemometer_1` and `anemometer_2` from `anemometer`. `PART_OF` links them; they are not merged.
- *Unresolved:* “battery” (msg:707 “Stop battery test”, msg:710 “Battery test”) and “FPM” (msg:8400 “Comm. failure FPM”). They remain Mention nodes without `REFERS_TO` and create no other link (`out/graph/unresolved.csv`).

## 6 Adding the facts to the graph

I do not change the Task 1 graph. `build/05_integrate.py` writes the LLM facts to `out/rdf/kelmarsh_task2.nt` (8,816 triples), and I load this file into the same store as the Task 1 export. The new facts point to existing Task 1 nodes (EventCode, Signal, Turbine, Component), so the two parts form one connected graph.

- New nodes: 51 components, 19 conditions, 47 signals from the mapping file that Task 1 does not have, and 157 mentions.
- Supporting passage. Each extracted relationship is stored as a plain triple for the queries and, for each text that supports it, as an `rdf:Statement` with the source row, the text, the spans, the method and `km:evidence "text_extraction"`.
- Stated and inferred facts. `PART_OF` comes from the catalogue and is labelled `km:evidence "catalogue"`. Source identifiers (aliases, Greenbyte ids, 40 properties) are labelled `"source_field"` and keep their source row. I do not link two names just because they appear in the same text: “Icing (anemometer)” gives `MENTIONS anemometer` and `INDICATES icing`, but no `HAS_CONDITION`.
- Checks. SHACL (`rdf/shapes_task2.ttl`) reports 0 violations. Besides types and source rows, the shapes require a component mention to refer to a Component and a condition mention to a Condition, and every `MENTIONS`/`INDICATES` shortcut to match a mention of the same code, in both directions. My tests break a copy of the file in each of these ways and expect a violation; all 14 Task 2 tests pass.
- Comparison with my Task 1 table (`out/graph/integration_log.md`): 10 of the 13 Task 1 signals get the same component as before. The 3 gear-oil signals are linked to `gear_oil_system`, which is `PART_OF` the gearbox, so Q1 still reaches them.

## 7 Evaluation

### 7.1 Sample and reference

I fixed the split before writing any labels (`eval/split.csv`, seed 42): 60% of the eligible texts of each kind are held out, 35 messages and 28 signal names, 63 texts in total. The 13 signals I linked by hand in Task 1 stay in the development part. I took no prompt example or rule from the held-out texts and changed nothing after they were labelled. The labelling and scoring rules were written down before scoring (`eval/annotation_guide.md`, section 5).

Reference labels. My plan was to check the reference labels myself. On 14 December I decided to use Codex (OpenAI GPT-6) instead: it drafted the 63 labels from the guide, the two catalogues and the texts, and then went through every row a second time. The second pass changed nothing, and the three unresolved ids stayed. Codex did not see the output of either method. The draft, the prompt and a change flag for each row are saved in `eval/ai_draft/` and `eval/gold_heldout.jsonl`. Because nobody checked the labels independently, the scores below show how far the methods agree with an AI-made reference, not their accuracy against a human-checked one (see Section 10).

### 7.2 Results

How I count. An extracted component or condition is correct when its span and a reference span contain each other; for a condition the type must also match. Component ids are scored separately, as entity matching. A relation is correct only when the text, the relation type, the subject id and the object id all match, so the direction counts too. `MENTIONS` and `INDICATES` are built from the entity labels, which means they also need the right id or type. Both methods are scored on the same 63 texts by the same code (`build/04_score.py`).

<p class="cap">Table 4 – Held-out scores (63 texts)</p>

| Method | Level | Correct | Incorrect | Missed | P | R | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Baseline | entities (components) | 47 | 0 | 6 | 1.000 | 0.887 | 0.940 |
| Baseline | entities (conditions) | 32 | 0 | 2 | 1.000 | 0.941 | 0.970 |
| Baseline | entities, all | 79 | 0 | 8 | 1.000 | 0.908 | 0.952 |
| Baseline | relations, all | 94 | 8 | 9 | 0.922 | 0.913 | 0.917 |
| LLM | entities (components) | 53 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| LLM | entities (conditions) | 32 | 0 | 2 | 1.000 | 0.941 | 0.970 |
| LLM | entities, all | 85 | 0 | 2 | 1.000 | 0.977 | 0.988 |
| LLM | relations, all | 102 | 0 | 1 | 1.000 | 0.990 | 0.995 |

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

The baseline did not find the three `?` names at all, since they are not catalogue aliases. They count as missed entities, not as matching cases.

On messages the baseline reaches an entity/relation F1 of 0.943/0.918, and on signal names 0.977/0.913; the LLM reaches 0.984/0.994 and 1.000/1.000. The 95% bootstrap intervals (2,000 resamples of texts, seed 42) are 0.919–0.981 for the baseline and 0.970–1.000 for the LLM on entities, and 0.868–0.960 and 0.984–1.000 on relations. Taking whole texts, the LLM output equals the reference in ids, types and relations for 61 of the 63 texts, and the baseline output for 49.

The change helps most where the context decides the entity or the relation: `HAS_CONDITION` goes from F1 0.780 to 1.000, `MEASURES_ON` from 0.900 to 1.000, and entity matching from 44/47 to 53/53. Condition extraction does not improve; both methods miss the same 2 conditions. With about 100 reference relations, one missed or one extra relation moves relation F1 by about 0.5 point, and one relation with a wrong id (counted once as incorrect and once as missed) by about 1 point. The two methods differ in 14 texts. The gain in the relation types above is clear, but the sample is too small to rank smaller differences.

## 8 Error analysis

`eval/results/errors.csv` lists every error (28 rows for the baseline, 3 for the LLM). Table 7 shows typical ones and what they do to the graph and the answers.

<p class="cap">Table 7 – Representative errors</p>

| Text | Error | Cause | Effect on the graph / answers |
|---|---|---|---|
| msg:716, msg:718 “Battery charge cycle axis 1/3 error” (baseline) | `pitch_battery` missed; `HAS_CONDITION pitch_drive_1 fault` added | “Battery” alone is not an alias of `pitch_battery`, and the fault is joined to the nearest component (“axis 1”) | Q4 would say these alarms are faults of the pitch drive; Q5 would offer the pitch-motor signals of that axis as relevant, which the text does not support |
| msg:683 “Limit switch error 95° axis 3” (baseline) | fault given to `pitch_drive_3` instead of `pitch_limit_switch` | nearest-component rule | as above, the wrong part becomes the faulty one |
| msg:210 “Manual brake”, msg:6540 “Icing (anemometer)” (baseline) | `HAS_CONDITION` added that the text does not state | two names in one text are joined | a manual stop becomes a brake condition; the anemometer appears iced, although the text does not say so, and the bracket may only name the detector |
| sig:1621/1622 “Temp. Motor A1/A2”, sig:80 “Blade … A \| … blade 1” (baseline) | generic id (`pitch_motor`, `blade`) instead of the per-axis id | aliases ignore the axis number | the readings cannot be tied to one axis or blade, so axis-level questions mix three axes |
| sig:1618 “Metalscan particl. g.oil” (baseline) | `gear_oil_system` missed | abbreviation “g.oil” is not an alias | the particle signal is not reached from the gearbox (Q1-type questions) |
| msg:6682 “Icing (dev. electr. power)” (baseline and LLM) | condition `deviation` missed | the LLM read “dev. electr. power” as the way icing was detected, as its note says. The bracket is ambiguous; for the similar “(anemometer)” in msg:6540 the reference also adds no condition of the anemometer | code 6682 lacks `INDICATES deviation`, so Q4 lists only icing for it. My annotation guide does not settle this case |
| msg:7325 “Time sync. failed (SNTP error)” (LLM) | one `fault` missed | the LLM gave “failed” and “error” as two spans of one fault, while the reference has two fault items | none, since `INDICATES fault` is present once either way; only the count differs |

The LLM errors change one detail in the answers: Q4 lists icing but not deviation for code 6682. Q1–Q3 and Q5 stay the same (msg:7325 still has `INDICATES fault`). The baseline errors would do more damage, because they add wrong component–condition links exactly where Q4 and Q5 read. For this reason I build the graph from the LLM facts.

## 9 Questions before and after

I ran all five questions on one store, first with the Task 1 graph alone and then with the Task 2 file added, using the same query files (`build/06_queries.py`, `out/results/before_after.md`). Q2, Q4 and Q5 follow several domain relationships, and Q4 and Q5 combine the structured records with facts extracted from text.

<p class="cap">Table 8 – Answers before and after Task 2</p>

| Question | Before (Task 1) | After (Task 1 + Task 2) |
|---|---|---|
| Q1 gearbox values, Kelmarsh 6, 2021-02-05 | 576 values of 4 signals (hand-made links) | the same 576 values; the 3 gear-oil signals are also reached through `gear_oil_system PART_OF gearbox` |
| Q2 events of codes 1050 and 1700 | event lists | the same events + the component and condition named by each message |
| Q3 alarms in the window of event L842 | 16 alarms with code and message | the same 16 + their components and conditions |
| Q4 which parts and conditions do alarm messages name? | not answerable | 44 of 58 codes name a component (30 components), path EventCode → Mention → Component; 3 unresolved names listed |
| Q5 which signals are relevant to an alarm, and what did they show? | not answerable (Q3 can only list all 13 channels) | code 1050 → mention “Drivetrain” → `drivetrain` → signal 456 drive-train acceleration: 3.1 to 6.2 mm/s² in the hour up to the alarm row; code 1700 → `gear_bearing` → no matching measurement among the loaded channels |
| Source ids | KWF6 and signal 456 not found | KWF6 → `turbine:Kelmarsh_6` (static file line 7); 456 → `signal:drive_train_acceleration` (mapping line 12) |

`q5_values.rq` returns readings only for a signal that is linked to a component named by the alarm, only for the alarm's turbine and only inside the time window. One of my tests runs the counterexample L593 (gear bearing) with the generator bearing temperature and expects no rows.

Some things the data still cannot answer. The readings in Q5 show what was recorded before an alarm; they do not explain why it happened. For code 1700 none of the 13 loaded channels measures the gear bearing, and the gear oil temperature belongs to a larger part, so it cannot replace the bearing temperature. Over all alarms, the extracted links reach much further than the loaded measurements:

<p class="cap">Table 9 – How many alarm events Q5 can follow to a reading (2021, Kelmarsh 1 and 6)</p>

| Step (each event counted once) | Alarm codes | Alarm events |
|---|---:|---:|
| Stop and Warning events of Kelmarsh 1 and 6 in 2021 | 58 | 547 |
| the message names at least one component (Task 2) | 44 | 395 |
| a signal is linked to that same component (Task 2) | 21 | 162 |
| the graph has readings of that signal for the alarm's turbine (Task 1, 13 channels) | 7 | 16 |
| at least one full 10-minute row in the 60 minutes before the alarm | 6 | 15 |

`build/07_coverage.py` computes these counts with SPARQL selections over the merged store, along the same paths as `q5_signals.rq` and `q5_values.rq`; the flags for each event are in `out/results/coverage_events.csv`. The 15 are events, not separate faults: the 10 events of code 1050 on Kelmarsh 6 fall into two 10-minute rows.

So the measurements limit Q5 more than the text extraction does, because Task 1 loaded only 13 of the 303 SCADA columns. Part B of `07_coverage.py` repeats the last step on the raw SCADA files for all 43 linked signals, all of which exist as columns. Starting from the 11 Task 1 channels that are linked to a component, it adds one column at a time, always the one that covers the most new events (`out/results/coverage_channels.csv`): the second wind-speed sensor brings the count to 52, cable windings to 86, converter ambient temperature to 104, the three pitch motor currents to 147, grid current to 158 and pitch angle A to 159, which is also the number for all 43 columns together. An earlier trial by Codex during a project review found the same columns and counts. I have not loaded these channels. Their component links come from the Task 2 extraction, and before adding them I would need to check whether each channel measures the condition an alarm states (a motor current, for example, for a pitch fault).

## 10 Limitations

1. Nobody checked the reference by hand. The same AI drafted and reviewed it, and the review changed no row, so any error in the draft is still there. The scores compare two language models (Claude for the method, Codex for the reference) that may share biases, and the high LLM score (relation F1 0.995) has to be read with this in mind. The rule-based baseline does not share these biases. Its errors in Table 7 can be judged from the text alone (“Battery charge cycle axis 1” is clearly about a battery), which supports the reference in those cases. It says nothing about the cases where both language models agree.
2. The catalogue was written after reading all messages. Claude drafted the catalogue, the condition list, the baseline cue words and the annotation guide after the 58 messages had been read during data inspection, before the split. The catalogue therefore covers the held-out texts better than it would cover new texts, for both methods.
3. The same model drafted the catalogue and the guide and is also the changed method. Claude also wrote the development labels, so I do not use the development scores as evidence.
4. The LLM run cannot be repeated exactly. It ran in the Claude desktop app with unknown sampling settings. I kept the exact prompt and the raw output, and the graph is rebuilt from them without a model call.
5. The sample is small: 63 texts and about 100 relations. One relation error moves F1 by about 0.5 to 1 point, and some types have fewer than 25 items (`MEASURED_BY` has 3).
6. The texts are short. Alarm messages and signal names are short and formulaic, so the results say little about long maintenance reports.

## 11 Future work

These changes would add knowledge to the graph, where my current work mostly checks it. I left them until after the defense because each one changes the graph, the statistics and the before/after results in this report.

1. Load the channels that close the measurement gap. Section 9 shows that 8 more SCADA columns would let 159 alarm events reach a reading instead of 15. I would put them in a separate RDF extension graph (for example `kelmarsh_channels_ext.nt` in its own named graph), built by the same observation code with the same identifiers and source lines, so that the frozen Task 1 export and the tag `task1-final` stay as they are. Before loading, I would check the component link of each channel by hand, and the Q5 answer would say when a channel describes the component but not the stated condition (a pitch motor current for a limit-switch fault, for example).
2. Component instances per turbine, and questions across alarms and turbines. At the moment a component is a shared concept (`component:gearbox`). With one instance per turbine (the Kelmarsh 6 gearbox `PART_OF` Kelmarsh 6, typed as the shared concept), the graph could answer which different codes concern the same component, which component types raise alarms on both turbines, and which alarms of one component cluster in the same time window. The condition stated in a message would stay attached to the code and its source text, not to the instance, so that a single alarm does not turn into a permanent property of a part.
3. Layered evidence for Q5. For an alarm without a direct sensor, such as code 1700 (gear bearing), the answer would have three layers instead of being empty: the direct measurement (none), background readings of the parent component through `PART_OF` (gearbox oil temperature, marked as background and not as the bearing temperature), and the evidence that is missing. Of the 233 events without a directly linked signal, 55 have such a parent-component path to a loaded channel; I have not yet checked whether each of them has a reading in its window.

## 12 Use of language models

| Tool and model | Role | Date |
|---|---|---|
| Claude Opus 5.5 (`claude-opus-5-5`), Claude Code in the Claude desktop app | wrote the Task 2 code, catalogue, condition list, annotation guide, development labels, ontology, shapes and queries; ran the changed extraction method (prompt and raw output in `llm/`); drafted and edited this report | 2026-12-01 to 2026-12-15 |
| Codex (OpenAI GPT-6, build not shown) | drafted the 63 held-out reference labels and reviewed them in a second pass; reviewed the project | 2026-12-14 |

I chose the texts, the methods and the evaluation design, and I decided to change the reference procedure. I do not use any LLM answer as a source of facts: every fact in the graph has a source row in the Kelmarsh data.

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

You need Python 3.11+, the Task 1 requirements (pandas, rdflib, pyoxigraph, pyshacl) and `openpyxl`.

## References

1. Plumley C., Takeuchi R. Kelmarsh wind farm data. Version 4. Zenodo, 2025. DOI: 10.5281/zenodo.16807551. Licence CC BY 4.0.
2. W3C. SHACL Shapes Constraint Language. W3C Recommendation, 2017.
3. W3C. Semantic Sensor Network Ontology (SOSA/SSN). W3C Recommendation, 2017.
