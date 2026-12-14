# Frozen Python files / 冻结脚本说明

[`../eval/frozen_outputs.sha256`](../eval/frozen_outputs.sha256) covers every byte of these two files,
including comments and line endings. The bilingual notes below follow the functions in source order.

这两个文件的哈希覆盖注释和换行符。为保留评分前冻结的原版，下面按函数在源码中的顺序给出中英文说明。

## [02_baseline.py](02_baseline.py) · Dictionary baseline / 词典基线

### `alias_table` and `find_aliases`

Try longer catalogue aliases first. A match reserves its character range, so matching
`brake resistor` also prevents a second match for `brake`. The alias determines the id.
The script checks word boundaries on the ends that contain letters or digits.

先尝试较长的目录别名。匹配成功后保留其字符区间，因此命中 `brake resistor` 后不会在同一位置重复标记
`brake`。别名直接决定实体编号。只有别名以字母或数字开头或结尾时，才在相应一侧检查单词边界。

### `cue_patterns` and `extract`

In an alarm, a cue such as `high ... current` allows up to three intervening words.
The baseline links each condition to the component with the nearest starting position.
For example, in `Battery charge cycle axis 1 error`, the word `error` is close to `axis 1`.
This rule can therefore assign the fault to the drive even when the text concerns the battery.

告警提示词中的 `...` 允许中间插入最多三个词，例如 `high ... current`。基线按起始位置的距离，
把每个状态连到最近的部件。在 `Battery charge cycle axis 1 error` 中，`error` 靠近 `axis 1`，
因此该规则可能把电池充电故障归到变桨驱动上。

For signals, scan both names and group distinct spans by component id. The catalogue category
`sensor` gives `MEASURED_BY`. Other matched components give `MEASURES_ON`.

信号的两个名称分别参与匹配，同一编号下保留不同的原文片段。传感器类别对应 `MEASURED_BY`，
其他匹配到的部件对应 `MEASURES_ON`。

### `main`

The output covers all 118 texts. The scores printed by this script use development labels.
For the 63 held-out texts, [04_score.py](04_score.py) checks the frozen files before scoring.

输出包含全部 118 条文本。脚本打印开发集分数。63 条留出文本另由 04_score.py 核对冻结文件后评分。

## [t2common.py](t2common.py) · Shared records and scoring / 共用记录与评分

### `parse_row` and `validate`

The readers load the texts, split, component catalogue and condition types by id.
`parse_row` separates items with `;` and alternative spans with `|`.
`validate` checks the spans against the source, the ids against the catalogues and the endpoints
against the current row. An unresolved component can retain its span with id `?`.
It cannot serve as a relation endpoint.

读取函数按编号组织文本、数据划分、部件目录和状态类型。`parse_row` 用分号拆分条目，用竖线拆分同一实体的
备选片段。`validate` 对照原文检查片段，对照目录检查编号，并检查关系端点是否已在本行标出。
未解析部件可以用 `?` 保留原文片段，但不能充当关系端点。

### `relations`

For alarms, resolved component mentions generate `MENTIONS` and conditions generate `INDICATES`.
The record supplies `HAS_CONDITION` separately. For signals, it supplies `MEASURES_ON` and
`MEASURED_BY`. The set of (text id, relation, subject, object) removes duplicate edges within a text.

对于告警，已解析部件生成 `MENTIONS`，状态生成 `INDICATES`，部件与状态之间的 `HAS_CONDITION`
由记录单独给出。对于信号，直接读取两种测量关系。以文本编号、关系类型、主语和宾语组成集合，
同一文本内的相同关系只计一次。

### `spans_match`, `prf` and `score`

After normalization, either nonempty span may contain the other. A condition also needs the right
type. Component id matching is counted separately for detected components. A second prediction
matching only an already used reference item earns no extra credit. Relation scoring compares
the complete tuples. A wrong target can give both an extra tuple and a missing tuple.

归一化后，两个非空片段只要有一个包含另一个即可匹配。状态还要类型相同。对于已识别的部件，另行统计编号
对齐结果。重复命中同一参考项不会重复得分。关系按完整四元组比较，目标错误可能同时产生一次误报和一次漏报。

The reference for this run was drafted and reviewed by Codex. See the
[annotation guide](../eval/annotation_guide.md) for the review procedure and scoring examples.

本次留出集由 Codex 起草并复核。复核流程和评分规则见[标注指南](../eval/annotation_guide.md)。
