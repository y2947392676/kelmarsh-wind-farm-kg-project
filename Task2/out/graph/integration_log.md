# Task 2 integration log

Method: llm (schema-constrained LLM extraction (Claude Opus 5.5, run 2026-12-01))

- New nodes: 274 {'Signal': 47, 'Component': 51, 'Condition': 19, 'Mention': 157}
- Relationships (one row per supporting text): 548 {'PART_OF': 47, 'HAS_MENTION': 157, 'REFERS_TO': 154, 'MENTIONS': 50, 'INDICATES': 55, 'HAS_CONDITION': 38, 'MEASURES_ON': 43, 'MEASURED_BY': 4}
- Distinct relationship triples: 540
- Mentions: 157 (3 unresolved, kept without REFERS_TO)
- Unresolved names (no other link added): 3
- Source-field properties: 40 (static turbine CSV and signal mapping CSV)
- RDF: out/rdf/kelmarsh_task2.nt, 8816 triples; SHACL: 0 violations

## Task 1 hand-made MEASURES_ON vs extracted (13 Task 1 signals)

| signal | Task 1 (manual) | extracted | comparison |
|---|---|---|---|
| signal:drive_train_acceleration | component:drivetrain | component:drivetrain | same component |
| signal:gear_oil_inlet_pressure | component:gearbox | component:gear_oil_system | extracted is a part of the manual component |
| signal:gear_oil_inlet_temperature | component:gearbox | component:gear_oil_system | extracted is a part of the manual component |
| signal:gear_oil_temperature | component:gearbox | component:gear_oil_system | extracted is a part of the manual component |
| signal:gearbox_speed | component:gearbox | component:gearbox | same component |
| signal:generator_bearing_front_temperature | component:generator_bearing | component:generator_bearing | same component |
| signal:generator_bearing_rear_temperature | component:generator_bearing | component:generator_bearing | same component |
| signal:generator_rpm | component:generator | component:generator | same component |
| signal:power | - | - | both: no component |
| signal:rotor_bearing_temperature | component:rotor_bearing | component:rotor_bearing | same component |
| signal:rotor_speed | component:rotor | component:rotor | same component |
| signal:tower_acceleration_x | component:tower | component:tower | same component |
| signal:wind_speed | - | - | both: no component |
