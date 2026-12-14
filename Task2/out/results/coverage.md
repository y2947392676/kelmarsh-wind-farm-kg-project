# Q5 coverage: how many alarm events reach a reading

Read-only analysis (`build/07_coverage.py`); the graph is not changed. Each event is counted once.

## A. In the merged graph

| Step | Alarm codes | Alarm events |
|---|---:|---:|
| Stop and Warning events of Kelmarsh 1 and 6 in 2021 | 58 | 547 |
| the message names at least one component (Task 2) | 44 | 395 |
| a signal is linked to that same component (Task 2) | 21 | 162 |
| the graph has readings of that signal for the alarm's turbine (Task 1) | 7 | 16 |
| at least one full 10-minute row in the 60 minutes before the alarm | 6 | 15 |

## B. Raw SCADA files: which channels would add events

Linked signals: 43; found as a SCADA column: 43. All found columns together: 159 events. Window and turbine as in part A; raw files cover every day, the graph only alarm days.

| Step | Column added | Greenbyte id | New events | Events with a reading |
|---:|---|---|---:|---:|
| 0 | the Task 1 channels linked to a component (11 of 13) |  | 15 | 15 |
| 1 | Wind speed Sensor 2 | 1479 | 37 | 52 |
| 2 | Cable windings from calibration point | 450 | 34 | 86 |
| 3 | Ambient temperature (converter) | 359 | 18 | 104 |
| 4 | Motor current axis 3 | 415 | 15 | 119 |
| 5 | Motor current axis 1 | 413 | 14 | 133 |
| 6 | Motor current axis 2 | 414 | 14 | 147 |
| 7 | Grid current | 297 | 11 | 158 |
| 8 | Blade angle (pitch position) A | 80 | 1 | 159 |

The component links of the added channels come from the Task 2 extraction; whether a channel measures the condition that an alarm states is not checked here.
