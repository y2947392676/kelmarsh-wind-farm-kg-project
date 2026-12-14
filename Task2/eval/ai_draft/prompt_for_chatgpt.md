You are helping to write reference labels for a small evaluation of information extraction from
short texts of the Kelmarsh wind farm (Senvion MM92 turbines). Each text is either the message of an
alarm code (`kind = message`) or the two names of one SCADA signal (`kind = signal`: `text` and `text_2`,
with its unit). Label every one of the 63 texts at the end, following the annotation guide exactly.
Use only the ids in the two tables. If you cannot decide which entity a phrase means, write `?` as the id.
Leave a field empty when there is nothing to mark. A person will check every row afterwards.

# Annotation guide (sections 1-4)

## 1. What to mark / 标注什么

| Item | Rule |
|---|---|
| **Component** | A name or phrase that refers to a physical part of the turbine, a sensor, or an external unit in the catalogue (`components` sheet). Mark the longest phrase that names one catalogue entity; do not also mark a part inside it (`Heating/fan top box`, not also `top box`). Quantities (temperature, speed, current) and the wind itself are not components. |
| **Condition** (messages only) | A word or phrase that states an abnormal state or an operating state, with one type from the `conditions` sheet. Signal names have no conditions. |
| **HAS_CONDITION** (messages only) | `component > condition` when the message states the condition **about that component**. Use the most specific component the condition word describes. Two names in the same message are not enough: if the message does not say which part has the condition, write nothing. |
| **MEASURES_ON** (signals only) | The signal measures a quantity of the component, or of the air or oil at that component (same meaning as in Task 1: it does not say where the sensor is mounted). |
| **MEASURED_BY** (signals only) | The component is the sensor that produces the signal (anemometer, wind vane, metal particle sensor). |

`MENTIONS` (alarm code → component) and `INDICATES` (alarm code → condition) are produced automatically
from the component and condition columns; you do not write them.

| 项目 | 规则 |
|---|---|
| **部件** | 指风机部件、传感器或目录中外部单元的名称或短语。标出能对应一个目录实体的最长短语，不再标其中的子部件。物理量（温度、转速、电流）和风本身不是部件。 |
| **状态**（仅告警） | 表示异常状态或运行状态的词，类型取自 `conditions` 表。信号名称不标状态。 |
| **HAS_CONDITION**（仅告警） | 告警文字明确说明“这个状态属于这个部件”时写 `部件 > 状态`，选状态词描述的最具体部件。两个名字出现在同一句话里不算；没说清是哪个部件就不写。 |
| **MEASURES_ON**（仅信号） | 信号测量的是该部件的量，或该部件处空气、油液的量（与 Task 1 含义相同，不表示传感器装在哪里）。 |
| **MEASURED_BY**（仅信号） | 该部件就是产生这个信号的传感器（风速仪、风向标、金属颗粒传感器）。 |

## 2. Matching names to entities / 名称与实体的对应

- Write the catalogue id after `=>`. Use the context of the whole text: for a signal, both names
  (`text` and `text_2`) are context for each other.
- **The same word can mean different entities.** `brake` is the mechanical brake, but `brake resistor`
  is part of the converter; `bearing 1` can be a generator, axle or gear bearing; a bare `battery` can be
  a pitch battery or the UPS battery.
- If you cannot decide between entities, write `?` as the id (unresolved). Do not guess.
- Numbered entities exist only where the catalogue lists them (blades 1–3 = A–C, pitch drives of axes
  1–3, generator fans 1–3, anemometers 1–2, wind vanes 1–2). Other numbers (bearing 1, level 1) map to
  the unnumbered entity.

- `=>` 后写目录 ID。要结合整段文字判断；信号的两个名称（`text` 和 `text_2`）互为上下文。
- **同一个词可能指不同实体**：`brake` 是机械制动器，`brake resistor` 是变流器的制动电阻；`bearing 1` 可能是发电机、
  轴或齿轮箱轴承；单独的 `battery` 可能是变桨电池，也可能是 UPS 电池。
- 无法确定时 ID 写 `?`（未解决），不要猜。
- 只有目录中列出的才有编号实体（叶片 1–3 即 A–C、变桨轴 1–3、发电机风扇 1–3、风速仪 1–2、风向标 1–2）。
  其他编号（bearing 1、level 1）对应不带编号的实体。

## 3. Syntax / 填写格式

Several items in one cell are separated by ` ; `. A span is copied from `text` or `text_2`; if the same
entity is named in both fields, give the spans as alternatives with `|`.

| Column | Example |
|---|---|
| `components` | `Stator\|generator stator => generator_stator ; pitch => pitch_system` |
| `conditions` | `High temp. => high_temperature` |
| `has_condition` | `gear_bearing > high_temperature` |
| `measures_on` | `generator_stator` |
| `measured_by` | `anemometer_1` |
| `checked` | your initials when the row is final |

Leave a cell empty when there is nothing to mark.

## 4. Examples from the development texts / 开发集示例

These examples come from development texts only (not from the held-out sample).

| text_id | text | components | conditions | has_condition / measures_on / measured_by |
|---|---|---|---|---|
| msg:1700 | High temp. gear bearing 1 | `gear bearing 1 => gear_bearing` | `High temp. => high_temperature` | `gear_bearing > high_temperature` |
| msg:7057 | Heating/fan top box faulty | `Heating/fan top box => top_box_heating_fan` | `faulty => fault` | `top_box_heating_fan > fault` |
| msg:785 | Error brake resistor CHP | `brake resistor CHP => brake_resistor` | `Error => fault` | `brake_resistor > fault` |
| msg:717 | Battery charge cycle axis 2 error | `Battery => pitch_battery ; axis 2 => pitch_drive_2` | `error => fault` | `pitch_battery > fault` |
| msg:3500 | Grid loss | `Grid => grid_connection` | `loss => power_loss` | `grid_connection > power_loss` |
| msg:6690 | Icing (stop) | | `Icing => icing` | |
| msg:3125 | Timeout ready for connection | | `Timeout => timeout` | (`connection` is not clear enough to be a component) |
| msg:8000 | Park master stop | `Park master => park_master` | `stop => external_stop` | (the stop is the turbine's state, not a state of the park master) |
| msg:63 | Deviation of wind direction>45° | | `Deviation => deviation` | (wind direction is a quantity) |
| sig:22 | Stator temperature 1 / Temperature for generator stator | `Stator\|generator stator => generator_stator` | | measures_on `generator_stator` |
| sig:81 | Blade angle (pitch position) B / Pitch angle for blade 2 | `Blade\|blade 2 => blade_2 ; pitch\|Pitch => pitch_system` | | measures_on `blade_2 ; pitch_system` |
| sig:359 | Ambient temperature (converter) / Temperature of converter inlet air | `converter => frequency_converter` | | measures_on `frequency_converter` |
| sig:1625 | Vane position 1+2 / Vane position 1+2 1s | `Vane => wind_vane` | | measured_by `wind_vane` (both vanes together, so the unnumbered entity) |
| sig:50 | Current L2 / V / Phase B current | | | (no component is named) |

# Component catalogue (allowed component ids)

| component_id | name | aliases | part_of | category | note |
|---|---|---|---|---|---|
| drivetrain | drivetrain | drivetrain\|drive train |  | assembly | Task 1 entity (component:drivetrain) |
| rotor | rotor | rotor | drivetrain | assembly | Task 1 entity (component:rotor) |
| rotor_hub | rotor hub | hub\|rotor hub | rotor | part |  |
| blade | rotor blade | blade\|rotor blade | rotor | part | Use when no blade number is given |
| blade_1 | rotor blade 1 | blade 1\|blade A | blade | part | Greenbyte titles name the blades A/B/C; manufacturer titles number them 1/2/3 |
| blade_2 | rotor blade 2 | blade 2\|blade B | blade | part |  |
| blade_3 | rotor blade 3 | blade 3\|blade C | blade | part |  |
| rotor_bearing | rotor (main) bearing | rotor bearing\|main bearing | drivetrain | part | Task 1 entity (component:rotor_bearing) |
| axle_bearing | axle bearing | axle bearing | drivetrain | part | Front/rear axle bearings are not split |
| gearbox | gearbox | gearbox\|gearb.\|gear | drivetrain | assembly | Task 1 entity (component:gearbox) |
| gear_bearing | gearbox bearing | gear bearing\|gearbox bearing | gearbox | part | Not the same entity as generator_bearing or rotor_bearing; bearing numbers are not split |
| gear_oil_system | gear oil system | gear oil\|gear pump\|gear oil pump | gearbox | part | Lubrication circuit of the gearbox (oil |
| generator | generator | generator | drivetrain | assembly | Task 1 entity (component:generator) |
| generator_bearing | generator bearing | generator bearing | generator | part | Task 1 entity (component:generator_bearing); front/rear (bearing 1/2) not split |
| generator_stator | generator stator | stator\|generator stator | generator | part |  |
| generator_fan | generator fan | generator fan | generator | part | Use when no fan number is given |
| generator_fan_1 | generator fan 1 | generator fan 1 | generator_fan | part |  |
| generator_fan_2 | generator fan 2 | generator fan 2 | generator_fan | part |  |
| generator_fan_3 | generator fan 3 | generator fan 3 | generator_fan | part |  |
| generator_heater | generator heater | generator heating | generator | part |  |
| mechanical_brake | mechanical (rotor) brake | brake\|rotor brake | drivetrain | part | "brake" can also mean the electrical brake resistor of the converter: decide from context |
| brake_pads | brake pads | brake pads | mechanical_brake | part |  |
| brake_accumulator | brake accumulator | brake accumulator | mechanical_brake | part | Hydraulic accumulator of the brake |
| hydraulic_system | hydraulic system | hydraulic\|hydraulics\|hydraulic oil |  | assembly |  |
| pitch_system | pitch system | pitch\|pitch system | rotor | assembly |  |
| pitch_drive_1 | pitch drive of axis 1 | axis 1\|pitch axis 1\|A1 | pitch_system | part | One pitch drive per blade (motor, limit switch, battery circuit of that axis) |
| pitch_drive_2 | pitch drive of axis 2 | axis 2\|pitch axis 2\|A2 | pitch_system | part |  |
| pitch_drive_3 | pitch drive of axis 3 | axis 3\|pitch axis 3\|A3 | pitch_system | part |  |
| pitch_motor | pitch motor | pitch motor\|motor axis | pitch_system | part | Use only when no axis number is given |
| pitch_battery | pitch battery | pitch battery\|pitch batteries | pitch_system | part | Backup batteries of the pitch system; a bare "battery" may also be the UPS battery |
| pitch_limit_switch | pitch limit switch | limit switch | pitch_system | part |  |
| pitch_measuring_system | pitch measuring system | pitch measuring system | pitch_system | part |  |
| yaw_system | yaw system | yaw\|yaw system | nacelle | assembly |  |
| yaw_motor | yaw motor | yaw motor | yaw_system | part |  |
| yaw_bearing | yaw bearing | yaw bearing | yaw_system | part |  |
| nacelle | nacelle | nacelle |  | assembly |  |
| power_cable | power cable loop | cable\|cable loop | tower | part | Hanging cable that twists when the nacelle yaws |
| frequency_converter | frequency converter | converter\|frequency converter |  | assembly |  |
| brake_resistor | converter brake resistor (chopper) | brake resistor\|chopper\|CHP | frequency_converter | part | Electrical brake; not the mechanical brake |
| transformer | transformer | transformer\|transf. |  | assembly |  |
| transformer_cell | transformer cell | transformer cell | transformer | part |  |
| top_box | top box | top box | nacelle | assembly | Control cabinet in the nacelle |
| top_box_heating_fan | top box heating/fan | heating/fan top box\|top box heating\|top box fan | top_box | part |  |
| controller | turbine controller | controller\|CPU | top_box | part |  |
| ups | uninterruptible power supply | UPS |  | assembly |  |
| safety_chain | safety chain | safety chain |  | assembly |  |
| obstacle_light | obstacle light | obstacle light | nacelle | part |  |
| lightning_protection | lightning protection | lightning protection |  | assembly |  |
| anemometer | anemometer | anemometer\|wind speed sensor | nacelle | sensor | Use when no sensor number is given |
| anemometer_1 | anemometer 1 | anemometer 1\|wind speed sensor 1\|wind speed 1 | anemometer | sensor |  |
| anemometer_2 | anemometer 2 | anemometer 2\|wind speed sensor 2\|wind speed 2 | anemometer | sensor |  |
| wind_vane | wind vane | vane\|wind vane | nacelle | sensor | Use when no vane number is given |
| wind_vane_1 | wind vane 1 | vane 1 | wind_vane | sensor |  |
| wind_vane_2 | wind vane 2 | vane 2 | wind_vane | sensor |  |
| metal_particle_sensor | metal particle sensor | metal particle\|metalscan | gear_oil_system | sensor |  |
| tower | tower | tower |  | assembly | Task 1 entity (component:tower) |
| grid_connection | grid connection | grid\|line |  | external | The external grid at the turbine terminals |
| park_master | park master (wind farm controller) | park master |  | external |  |

# Condition types (allowed condition types, messages only)

| condition_type | class | meaning | cue_words |
|---|---|---|---|
| high_temperature | abnormal | A temperature above its limit | high temp.\|overheating\|over temperature |
| overload | abnormal | A part works above its rated load | overload |
| high_current | abnormal | An electric current above its limit | high ... current\|overcurrent |
| oscillation | abnormal | Vibration, oscillation, resonance or an acceleration limit | oscillation\|oscill.\|resonance\|max. acceleration |
| deviation | abnormal | Two values disagree, or a value is implausible or off its setpoint | deviation\|implausible\|<>\|1><2\|wind < power |
| fault | abnormal | A part is defective, has an error, or has failed | defect\|error\|faulty\|failure\|failed\|breakdown\|open |
| icing | abnormal | Ice detected or suspected | icing |
| low_pressure | abnormal | A pressure below its limit | low ... pressure |
| wear | abnormal | A part is worn | worn |
| timeout | abnormal | An expected state was not reached in time | timeout |
| not_ready | abnormal | A part reports that it is not ready | not ready |
| communication_failure | abnormal | Lost or failed communication | comm. failure\|communication |
| power_loss | abnormal | Loss of electrical supply | loss |
| uncontrolled_movement | abnormal | A movement that the control did not command | uncontrolled |
| check_required | abnormal | The message asks the operator to check something | check |
| test | operational | A planned test is running | test |
| maintenance_operation | operational | An automatic or service operation (flushing, unwinding, charging cycle, easy yaw) | flushing\|autounwind\|charging cycle\|easy yaw |
| manual_stop | operational | Stopped or braked by a person | manual stop\|manual brake |
| external_stop | operational | Stopped by the wind farm controller or another external command | park master stop |

# The 63 texts to label

| text_id | kind | text | text_2 | unit |
|---|---|---|---|---|
| msg:20 | message | Manual stop - on site |  |  |
| msg:25 | message | Manual stop without login |  |  |
| msg:59 | message | Max. acceleration |  |  |
| msg:100 | message | Safety chain open |  |  |
| msg:210 | message | Manual brake |  |  |
| msg:440 | message | Repeating error BP 0 |  |  |
| msg:570 | message | Pitch too slow BP180 |  |  |
| msg:683 | message | Limit switch error 95° axis 3 |  |  |
| msg:707 | message | Stop battery test |  |  |
| msg:710 | message | Battery test |  |  |
| msg:716 | message | Battery charge cycle axis 1 error |  |  |
| msg:718 | message | Battery charge cycle axis 3 error |  |  |
| msg:720 | message | Pitch batteries charging cycle |  |  |
| msg:1070 | message | Drive train monitor level 2 |  |  |
| msg:2000 | message | Brake pads worn |  |  |
| msg:2125 | message | Timeout brake closed |  |  |
| msg:2550 | message | Overload generator fan 1 |  |  |
| msg:2674 | message | Overload generator heating |  |  |
| msg:2950 | message | Lightning protection defect |  |  |
| msg:3265 | message | Converter torque <> setpoint |  |  |
| msg:3570 | message | Grid error |  |  |
| msg:4500 | message | Tower resonance |  |  |
| msg:4520 | message | Tower oscillation X level 1 |  |  |
| msg:4540 | message | Tower oscillation X level 2 |  |  |
| msg:5510 | message | Low hydraulic pressure |  |  |
| msg:5720 | message | Brake accumulator defect |  |  |
| msg:6052 | message | High yaw motor current |  |  |
| msg:6120 | message | Uncontrolled yaw movement |  |  |
| msg:6525 | message | 4-20mA anemometer 2 |  |  |
| msg:6540 | message | Icing (anemometer) |  |  |
| msg:6635 | message | 4-20 mA vane 2 |  |  |
| msg:6682 | message | Icing (dev. electr. power) |  |  |
| msg:7324 | message | Check time synchronization |  |  |
| msg:7325 | message | Time sync. failed (SNTP error) |  |  |
| msg:8400 | message | Comm. failure FPM |  |  |
| sig:323 | signal | Apparent power | Actual value of apparent power | kVA |
| sig:80 | signal | Blade angle (pitch position) A | Pitch angle for blade 1 | deg |
| sig:450 | signal | Cable windings from calibration point | Cable winding: number of windings from calibration point |  |
| sig:1624 | signal | CPU temperature | CPU temperature 1s | degC |
| sig:49 | signal | Current L1 / U | Phase A current | A |
| sig:51 | signal | Current L3 / W | Phase C current | A |
| sig:90 | signal | Energy Import | Active energy demand | kWh |
| sig:9 | signal | Front bearing temperature | Axle bearing temperature 1 | degC |
| sig:455 | signal | Gear oil pump pressure | Pressure gear pump 1s | bar |
| sig:298 | signal | Grid voltage | Line voltage | V |
| sig:294 | signal | Hub temperature | Rotor hub temperature | degC |
| sig:1618 | signal | Metal particle count | Metalscan particl. g.oil |  |
| sig:413 | signal | Motor current axis 1 | Current axis 1 1s | A |
| sig:414 | signal | Motor current axis 2 | Current axis 2 1s | A |
| sig:415 | signal | Motor current axis 3 | Current axis 3 1s | A |
| sig:24 | signal | Nacelle ambient temperature | Outdoor temp. nacelle | degC |
| sig:25 | signal | Nacelle temperature | Inside temperature nacelle | degC |
| sig:91 | signal | Reactive Energy Import | Reactive energy demand | kvarh |
| sig:7 | signal | Reactive power | Actual value of reactive power | kvar |
| sig:10 | signal | Rear bearing temperature | Axle bearing temperature 2 | degC |
| sig:1621 | signal | Temperature motor axis 1 | Temp. Motor A1 1s | degC |
| sig:1622 | signal | Temperature motor axis 2 | Temp. Motor A2 1s | degC |
| sig:449 | signal | Transformer cell temperature | Temp. transformer cell | degC |
| sig:34 | signal | Transformer temperature | Temp. transf. | degC |
| sig:46 | signal | Voltage L1 / U | Phase A voltage | V |
| sig:2 | signal | Wind direction | Wind direction | deg |
| sig:1475 | signal | Wind speed Sensor 1 | Wind speed 1 1s | m/s |
| sig:1479 | signal | Wind speed Sensor 2 | Wind speed 2 1s | m/s |

# Output format

Answer with one code block that contains exactly 63 lines, one JSON object per text, in the
order above, and nothing else in the block. Every value is a string written in the cell syntax of the
guide (section 3): items separated by ` ; `, `phrase => id` for components and conditions,
`component_id > condition_type` for has_condition, plain ids for measures_on and measured_by.
Copy each phrase exactly as it appears in `text` or `text_2`. Put a short reason in `note` only when
the decision was not obvious. Example (a development text, not one of the 63):

```
{"text_id": "msg:1700", "components": "gear bearing 1 => gear_bearing", "conditions": "High temp. => high_temperature", "has_condition": "gear_bearing > high_temperature", "measures_on": "", "measured_by": "", "note": ""}
```
