# Annotation guide for the held-out sample / 留出样本标注指南

**Reference procedure (revised 2026-12-14).** The original plan called for human review. The author
chose a second pass by the same AI assistant before scoring. Codex (OpenAI GPT-6, build not shown)
drafted the labels using only `eval/ai_draft/prompt_for_chatgpt.md` (sections 1–4, the two tables and
63 texts). `eval/import_ai_draft.py` preserved the draft in the protected `ai_draft` sheet.
In the same conversation, Codex checked each row against the source text, both names for signals,
the catalogues and this guide. There was no independent human review. Self-review can retain errors
from the draft. The scores measure agreement with this AI reference.

During both passes, keep `Task2/out/`, `Task2/llm/` and the Task 2 web view closed. Record `Codex`
in `heldout!L2:L64` and `sign_off!B1`, the review date in B2 and the drafting model in B3. B4 and B5
record the AI review and the access restrictions. Freeze the labels at sign-off. Run
`python Task2/eval/check_gold.py --export` from the repository root to save the reference, reviewer
and changes from the draft. Use the same frozen reference for both methods.

**参考标注流程（2026-12-14 修订）**。原计划由人工核对，评分前作者决定改为同一 AI 助手二次复核。
Codex（OpenAI GPT-6，具体构建版本未显示）起草时仅读取 `eval/ai_draft/prompt_for_chatgpt.md`，
其中包含本指南第 1–4 节、两张对照表和 63 条文本。导入程序将原稿保存在受保护的 `ai_draft` 表。
随后 Codex 在同一对话中对照原文、目录和指南逐行复核，信号同时核对两个名称。未经独立人工复核，
同一助手可能保留初稿中的错误。评分衡量两种方法与这套 AI 参考标注的一致程度。

两轮均不打开 `Task2/out/`、`Task2/llm/` 或网页的 Task 2 视图。`heldout` 表 L 列和 `sign_off` 表 B1
填写 `Codex`，B2 记录复核日期，B3 保留起草模型，B4、B5 分别确认逐行复核及遵守访问限制。
签署后固定标注，检查通过后导出复核信息及相对原稿的变更。两种方法共用这份参考标注。

File to fill in: `Task2/eval/gold_heldout.xlsx`, sheet `heldout` (63 rows). The sheets `components` and
`conditions` list the allowed ids. Run `python Task2/eval/check_gold.py` to check the syntax and the ids.

要填写的文件：`Task2/eval/gold_heldout.xlsx` 的 `heldout` 工作表（63 行）。`components` 和 `conditions`
两个工作表列出允许使用的 ID。填完后运行 `python Task2/eval/check_gold.py` 检查格式和 ID。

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
| `checked` | `Codex` after the AI review of that row |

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

## 5. How the labels are scored / 评分方式（事先确定）

- **Entities.** A predicted mention is correct when its type is the same and its span and one gold span
  contain each other (case and punctuation ignored). Several predictions on the same gold item count
  once. Precision, recall and F1 are reported separately for components and conditions, and together.
  For conditions the type must also be the same.
- **Relations.** An item is (text, relation type, subject id, object id); type, direction and both ids
  must be the same. `MENTIONS` and `INDICATES` are built from the component and condition labels, so
  they also need the right id or condition type.
- **Entity matching.** For every gold component that a method found, the predicted id is compared with
  the gold id: correct, incorrect, or unresolved (`?`). A gold `?` is correct only if the method also
  left it unresolved.
- The same rules and the same 63 texts are used for the baseline and for the changed method.
