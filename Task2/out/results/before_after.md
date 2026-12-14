# Q1-Q5 before and after Task 2

Before = Task 1 graph only. After = the same store with the facts extracted from text (`out/rdf/kelmarsh_task2.nt`) added. The query files are the same before and after.

## Summary

| Question | Before (Task 1) | After (Task 1 + Task 2) |
|---|---|---|
| Q1 | 576 values, 4 signals (manual links) | 576 values, 4 signals; the gear-oil signals are now also linked to the gear oil system, a part of the gearbox (same answer, two independent sources) |
| Q2 | events of the code | same events + the component and condition named by the message |
| Q3 | 16 window alarms (code, message) | 16 alarms + named components and conditions |
| Q4 | not answerable (no links from messages) | 44 of 58 codes linked to 30 components (path EventCode-Mention-Component) |
| Source ids | KWF6 and signal 456 not found | KWF6 -> turbine:Kelmarsh_6; 456 -> signal:drive_train_acceleration |
| Q5 | not answerable (Q3 can only list all 13 channels) | code 1050: drive_train_acceleration 3.1 to 6.2 mm/ss; code 1700: no matching measurement |

## Q1. Gearbox measurements of Kelmarsh 6 on 2021-02-05

- Before (Task 1 `q1.rq`, manual table): 576 values of 4 signals.
- After, the same `q1.rq`: 576 values. After, including parts of the gearbox (`q1_parts.rq`, `km:partOf*`): 576 values of 4 signals.

Signals and the components they are linked to (after):

| signal                     | linked_components                            |   values |
|:---------------------------|:---------------------------------------------|---------:|
| Gear oil inlet pressure    | component:gear_oil_system; component:gearbox |      144 |
| Gear oil inlet temperature | component:gear_oil_system; component:gearbox |      144 |
| Gear oil temperature       | component:gear_oil_system; component:gearbox |      144 |
| Gearbox speed              | component:gearbox                            |      144 |

## Q2. Events of alarm codes 1050 and 1700

- Code 1050: 10 events before, 10 after (the event list does not change). After, its message also gives: components `component:drivetrain`, conditions `condition:oscillation`.
- Code 1700: 3 events before, 3 after (the event list does not change). After, its message also gives: components `component:gear_bearing`, conditions `condition:high_temperature`.

## Q3. Alarms in the window of the Kelmarsh 6 alarm at 2021-02-05 08:33:07

Before: 16 alarms with code and message. After: 16 alarms, each with the components and conditions of its message:

| event_id              | start               |   code | message                      | components                    | conditions            |
|:----------------------|:--------------------|-------:|:-----------------------------|:------------------------------|:----------------------|
| event:Kelmarsh_6:L831 | 2021-02-05 08:13:03 |   3265 | Converter torque <> setpoint | component:frequency_converter | condition:deviation   |
| event:Kelmarsh_6:L833 | 2021-02-05 08:17:02 |   3265 | Converter torque <> setpoint | component:frequency_converter | condition:deviation   |
| event:Kelmarsh_6:L834 | 2021-02-05 08:27:06 |   3570 | Grid error                   | component:grid_connection     | condition:fault       |
| event:Kelmarsh_6:L842 | 2021-02-05 08:33:07 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L844 | 2021-02-05 08:33:14 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L846 | 2021-02-05 08:33:16 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L848 | 2021-02-05 08:33:34 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L850 | 2021-02-05 08:33:41 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L852 | 2021-02-05 08:33:44 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L855 | 2021-02-05 08:33:55 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L856 | 2021-02-05 08:33:56 |   1070 | Drive train monitor level 2  | component:drivetrain          |                       |
| event:Kelmarsh_6:L863 | 2021-02-05 08:40:36 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L864 | 2021-02-05 08:40:36 |   3570 | Grid error                   | component:grid_connection     | condition:fault       |
| event:Kelmarsh_6:L872 | 2021-02-05 08:46:14 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L873 | 2021-02-05 08:46:16 |   1050 | Drivetrain oscillations      | component:drivetrain          | condition:oscillation |
| event:Kelmarsh_6:L874 | 2021-02-05 08:46:16 |   1055 | Max. drivetrain oscillations | component:drivetrain          | condition:oscillation |

## Q4. Parts and abnormal conditions named in the alarm messages

- Before: 0 of 58 codes with a component, 0 with a condition (the Task 1 graph has no such links).
- After: 44 of 58 codes name at least one component; 45 state an abnormal condition; 14 name no component.

By component (codes naming it, conditions stated about it, Stop/Warning events in 2021):

| component                        | name                               |   codes | code_list              | conditions                                                       |   events |
|:---------------------------------|:-----------------------------------|--------:|:-----------------------|:-----------------------------------------------------------------|---------:|
| component:yaw_motor              | yaw motor                          |       1 | 6052                   | condition:high_current                                           |       61 |
| component:pitch_battery          | pitch battery                      |       4 | 720, 718, 717, 716     | condition:maintenance_operation; condition:fault                 |       42 |
| component:anemometer_2           | anemometer 2                       |       1 | 6525                   |                                                                  |       37 |
| component:wind_vane_2            | wind vane 2                        |       1 | 6635                   |                                                                  |       37 |
| component:power_cable            | power cable loop                   |       1 | 6200                   | condition:maintenance_operation                                  |       36 |
| component:obstacle_light         | obstacle light                     |       1 | 5000                   | condition:fault                                                  |       25 |
| component:mechanical_brake       | mechanical (rotor) brake           |       2 | 2125, 210              | condition:timeout                                                |       24 |
| component:frequency_converter    | frequency converter                |       3 | 3265, 3110, 3000       | condition:deviation; condition:fault; condition:not_ready        |       18 |
| component:hydraulic_system       | hydraulic system                   |       2 | 5760, 5510             | condition:maintenance_operation; condition:low_pressure          |       18 |
| component:anemometer             | anemometer                         |       2 | 6540, 6530             | condition:fault                                                  |       15 |
| component:pitch_drive_3          | pitch drive of axis 3              |       2 | 718, 683               |                                                                  |       15 |
| component:pitch_drive_1          | pitch drive of axis 1              |       2 | 716, 681               |                                                                  |       14 |
| component:pitch_drive_2          | pitch drive of axis 2              |       2 | 717, 682               |                                                                  |       14 |
| component:yaw_system             | yaw system                         |       2 | 6120, 6054             | condition:uncontrolled_movement; condition:maintenance_operation |       13 |
| component:brake_accumulator      | brake accumulator                  |       1 | 5720                   | condition:fault                                                  |       12 |
| component:drivetrain             | drivetrain                         |       3 | 1070, 1055, 1050       | condition:oscillation                                            |       12 |
| component:grid_connection        | grid connection                    |       2 | 3570, 3500             | condition:fault; condition:power_loss                            |       11 |
| component:generator_heater       | generator heater                   |       1 | 2674                   | condition:overload                                               |        6 |
| component:generator_fan_1        | generator fan 1                    |       1 | 2550                   | condition:overload                                               |        5 |
| component:park_master            | park master (wind farm controller) |       1 | 8000                   |                                                                  |        4 |
| component:pitch_limit_switch     | pitch limit switch                 |       3 | 683, 682, 681          | condition:fault                                                  |        4 |
| component:tower                  | tower                              |       4 | 4540, 4520, 4510, 4500 | condition:oscillation                                            |        4 |
| component:gear_bearing           | gearbox bearing                    |       1 | 1700                   | condition:high_temperature                                       |        3 |
| component:top_box_heating_fan    | top box heating/fan                |       1 | 7057                   | condition:fault                                                  |        2 |
| component:brake_pads             | brake pads                         |       1 | 2000                   | condition:wear                                                   |        1 |
| component:brake_resistor         | converter brake resistor (chopper) |       1 | 785                    | condition:fault                                                  |        1 |
| component:lightning_protection   | lightning protection               |       1 | 2950                   | condition:fault                                                  |        1 |
| component:pitch_measuring_system | pitch measuring system             |       1 | 675                    | condition:deviation                                              |        1 |
| component:pitch_system           | pitch system                       |       1 | 570                    | condition:deviation                                              |        1 |
| component:safety_chain           | safety chain                       |       1 | 100                    | condition:fault                                                  |        1 |

By code: `out/results/q4_codes.csv`. Names that stayed unresolved (Mention without REFERS_TO): code 707 'battery', code 710 'Battery', code 8400 'FPM'.

## Source identifiers of the proposal (turbine KWF6, signal 456)

- Before: 0 rows (Task 1 did not import the static turbine CSV or the Greenbyte signal ids).
- After (`source_ids.rq`): 2 rows:

| source_id   | graph_id                        | label                    | property          | source_file                       |   source_line |
|:------------|:--------------------------------|:-------------------------|:------------------|:----------------------------------|--------------:|
| KWF6        | turbine:Kelmarsh_6              | Kelmarsh 6               | alias             | Kelmarsh_WT_static.csv            |             7 |
| 456         | signal:drive_train_acceleration | Drive train acceleration | greenbyteSignalId | Kelmarsh_WT_dataSignalMapping.csv |            12 |

## Q5. Relevant sensors of a selected alarm and their readings before it

Rule: a signal is relevant when it is linked (MEASURES_ON or MEASURED_BY) to the component that the alarm message names (`q5_signals.rq`). A signal linked only to a part or to a larger assembly does not measure the named component and is not used.

### Alarm event:Kelmarsh_6:L842 (code 1050: Drivetrain oscillations)

- Before: 0 mentioned components, so no relevant signal can be chosen.
- After: the message names `component:drivetrain`; 1 signals are linked to it, 1 of them with readings in the graph.

| mentioned            | signal_id                       |   greenbyte_id | link_type   | evidence        | explanation                                                       | observed   |
|:---------------------|:--------------------------------|---------------:|:------------|:----------------|:------------------------------------------------------------------|:-----------|
| component:drivetrain | signal:drive_train_acceleration |            456 | MEASURES_ON | manual          | Column name states drive train                                    | True       |
| component:drivetrain | signal:drive_train_acceleration |            456 | MEASURES_ON | text_extraction | signal names: Drive train acceleration | Drive train osc. z 10min | True       |

Readings of `signal:drive_train_acceleration`: every 10-minute row that starts at most 60 min before the alarm start, up to the row that contains the alarm:

| time                |   value | unit   | source_file                                             |   source_line |
|:--------------------|--------:|:-------|:--------------------------------------------------------|--------------:|
| 2021-02-05 07:40:00 | 3.13887 | mm/ss  | Turbine_Data_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv |          5097 |
| 2021-02-05 07:50:00 | 3.16499 | mm/ss  | Turbine_Data_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv |          5098 |
| 2021-02-05 08:00:00 | 3.21806 | mm/ss  | Turbine_Data_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv |          5099 |
| 2021-02-05 08:10:00 | 3.96108 | mm/ss  | Turbine_Data_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv |          5100 |
| 2021-02-05 08:20:00 | 5.95124 | mm/ss  | Turbine_Data_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv |          5101 |
| 2021-02-05 08:30:00 | 6.24254 | mm/ss  | Turbine_Data_Kelmarsh_6_2021-01-01_-_2022-01-01_233.csv |          5102 |

### Alarm event:Kelmarsh_6:L593 (code 1700: High temp. gear bearing 1)

- Before: 0 mentioned components, so no relevant signal can be chosen.
- After: the message names `component:gear_bearing`; 0 signals are linked to it, 0 of them with readings in the graph.

_(no rows)_

Answer: **no matching measurement** among the loaded channels.

Time association only: the readings show what was recorded before the alarm, not its cause.

