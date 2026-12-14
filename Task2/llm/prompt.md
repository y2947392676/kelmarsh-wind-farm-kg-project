# Prompt of the changed method (schema-constrained LLM extraction)

Model: Claude Opus 5.5 (`claude-opus-5-5`), run inside a Claude Code session in the Claude desktop app
on 2026-12-01. The model was given this prompt, the two tables `data/component_catalogue.csv` and
`data/condition_types.csv`, and the texts of `data/texts.csv` (id, kind, `text`, `text_2`, unit). It
wrote one JSON object per text to `llm/raw/claude_outputs.jsonl`. Sampling settings (temperature and
others) are not shown in that interface and are therefore not recorded. The raw file is kept unchanged;
`build/03_llm.py` checks it and writes the accepted and rejected items separately, so the graph can be
rebuilt without calling the model again.

The few-shot examples below are development texts only; no held-out text was used as an example.

---

You extract knowledge from short texts of the Kelmarsh wind farm (Senvion MM92 turbines). Each text is
either the message of an alarm code (`kind = message`) or the two names of one SCADA signal
(`kind = signal`; `text` = Greenbyte title, `text_2` = manufacturer title).

Return one JSON object per text, with exactly these keys:

```json
{"text_id": "...",
 "components": [{"spans": ["exact phrase from the text", "..."], "id": "catalogue id or ?"}],
 "conditions": [{"spans": ["exact phrase"], "type": "condition type"}],
 "has_condition": [["component id", "condition type"]],
 "measures_on": ["component id"],
 "measured_by": ["component id"],
 "notes": "one short sentence when something is uncertain, else empty"}
```

Rules

1. **Components** are physical parts of the turbine, sensors or external units listed in the component
   catalogue. Copy each span exactly from `text` or `text_2`. Mark the longest phrase that names one
   catalogue entity; do not also mark a part inside it. Quantities (temperature, speed, current, power)
   and the wind are not components. If the same entity is named in both fields, give one item with both
   spans.
2. **Choose the id from context, not from the word alone.** The same word can mean different entities
   (`brake` vs `brake resistor`; `bearing 1` of the generator, the axle or the gearbox; a bare `battery`).
   For a signal, use both names as context. Blades A/B/C are blades 1/2/3. Use a numbered id only when
   the catalogue has one; otherwise use the unnumbered entity. If you cannot decide, use `?`.
3. **Conditions** (messages only): words that state an abnormal or operating state, typed with one of
   the condition types. Signals have no conditions.
4. **has_condition** (messages only): `[component, condition]` only when the message states the
   condition about that component; use the most specific component the condition word describes. Two
   names in the same message do not prove a relation; if the message does not say which part has the
   condition, leave it out.
5. **measures_on** (signals only): the signal measures a quantity of the component, or of the air or oil
   at that component. **measured_by** (signals only): the component is the sensor that produces the
   signal.
6. Use only ids from the catalogue and types from the condition list. Output JSON only.

Examples (development texts)

```
msg:1700 | message | High temp. gear bearing 1
{"text_id":"msg:1700","components":[{"spans":["gear bearing 1"],"id":"gear_bearing"}],"conditions":[{"spans":["High temp."],"type":"high_temperature"}],"has_condition":[["gear_bearing","high_temperature"]],"measures_on":[],"measured_by":[],"notes":""}

msg:717 | message | Battery charge cycle axis 2 error
{"text_id":"msg:717","components":[{"spans":["Battery"],"id":"pitch_battery"},{"spans":["axis 2"],"id":"pitch_drive_2"}],"conditions":[{"spans":["error"],"type":"fault"}],"has_condition":[["pitch_battery","fault"]],"measures_on":[],"measured_by":[],"notes":"battery of the pitch system, located on axis 2"}

msg:8000 | message | Park master stop
{"text_id":"msg:8000","components":[{"spans":["Park master"],"id":"park_master"}],"conditions":[{"spans":["stop"],"type":"external_stop"}],"has_condition":[],"measures_on":[],"measured_by":[],"notes":"the stop is the turbine's state, not a state of the park master"}

sig:81 | signal | Blade angle (pitch position) B | Pitch angle for blade 2
{"text_id":"sig:81","components":[{"spans":["Blade","blade 2"],"id":"blade_2"},{"spans":["pitch","Pitch"],"id":"pitch_system"}],"conditions":[],"has_condition":[],"measures_on":["blade_2","pitch_system"],"measured_by":[],"notes":"B is blade 2"}

sig:1625 | signal | Vane position 1+2 | Vane position 1+2 1s
{"text_id":"sig:1625","components":[{"spans":["Vane"],"id":"wind_vane"}],"conditions":[],"has_condition":[],"measures_on":[],"measured_by":["wind_vane"],"notes":"both vanes together"}
```
