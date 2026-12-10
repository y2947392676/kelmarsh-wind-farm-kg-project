# Schema and identifiers (Task 1)

Summary of the graph model. The full description, with the reasons for each choice, is in
[`Task1/kelmarsh_kg/README.md`](../Task1/kelmarsh_kg/README.md) sections 3–4 and section 3 of the
[Task 1 report](../Task1/kelmarsh_kg/TASK1_REPORT.pdf).

## Node types

| Node type | Stable id (example) | Key properties | Source |
|---|---|---|---|
| Turbine | `turbine:Kelmarsh_6` | name, model, greenbyte_file_id | SCADA file header |
| Event | `event:Kelmarsh_6:L842` (line in the Status file) | start, end, duration, status | Status file |
| EventCode | `code:1050` | code, message | Status file |
| Observation | `obs:Kelmarsh_6:2021-02-05T08:30:00:drive_train_acceleration` | time, value | SCADA row |
| Signal | `signal:drive_train_acceleration` | name, unit, scada_column | SCADA column header |
| Component | `component:gearbox` | name | hand-made starter table (13 rows) |

Every node and every relationship stores `source_file` and `source_line` (1-based line in the original file).

## Relationships

| Relationship | From → To | Evidence |
|---|---|---|
| HAS_EVENT | Turbine → Event | Status row |
| HAS_CODE | Event → EventCode | Status row |
| HAS_OBSERVATION | Turbine → Observation | SCADA row |
| OF_SIGNAL | Observation → Signal | SCADA row and column |
| MEASURES_ON | Signal → Component | hand-made table, `evidence = manual`, with a justification per row |

`MEASURES_ON` means that the signal measures a quantity of that part; it does not say where a sensor is mounted.

## Main design choices

- **Event ids use the Status file line**, because two alarms can start in the same second (lines 863 and 864).
- **EventCode is a node**: 547 events share 58 codes, and the message is one fixed text per code.
- **Observation is a node**: each value has its own time and source row.
- **Ambiguous names stay separate**: generator bearing, rotor bearing and the alarm text "gear bearing 1"
  (code 1700) are different entities.
- **Time convention**: a SCADA row stamped *t* is read as [*t*, *t* + 10 min) UTC. The data set does not state
  this; it is an assumption inferred from the data (`Task1/kelmarsh_kg/data/dataset_meta.json`, tested in `checks.py`).

## RDF version

The same graph is exported as RDF (3,001,601 triples) and reuses W3C vocabularies:

| Vocabulary | Used for |
|---|---|
| SOSA/SSN | Observation, observed property (Signal), feature of interest (Turbine) |
| PROV-O | every node `prov:wasDerivedFrom` one source row |
| SKOS | alarm codes as a code list, message as `skos:prefLabel` |
| Dublin Core Terms | `dcterms:identifier` keeps the graph id |

Files: `Task1/kelmarsh_kg/rdf/ontology.ttl` (OWL), `rdf/shapes.ttl` (SHACL), `rdf/queries/*.rq` (SPARQL),
`output/rdf/kelmarsh_task1.nt.gz` (the graph).
