# Task 2 scores

Development labels (written by Claude; NOT evidence, trial run of the scoring only)


## All texts

| method | level | type | correct | incorrect | missed | P | R | F1 |
|---|---|---|---|---|---|---|---|---|
| baseline | entities | component | 48 | 0 | 1 | 1.0 | 0.98 | 0.99 |
| baseline | entities | condition | 23 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| baseline | entities | all | 71 | 0 | 1 | 1.0 | 0.986 | 0.993 |
| baseline | relations | HAS_CONDITION | 15 | 4 | 3 | 0.789 | 0.833 | 0.811 |
| baseline | relations | INDICATES | 23 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| baseline | relations | MEASURED_BY | 1 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| baseline | relations | MEASURES_ON | 24 | 5 | 0 | 0.828 | 1.0 | 0.906 |
| baseline | relations | MENTIONS | 21 | 0 | 1 | 1.0 | 0.955 | 0.977 |
| baseline | relations | all | 84 | 9 | 4 | 0.903 | 0.955 | 0.928 |
| llm | entities | component | 49 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | entities | condition | 23 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | entities | all | 72 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | HAS_CONDITION | 18 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | INDICATES | 23 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | MEASURED_BY | 1 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | MEASURES_ON | 24 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | MENTIONS | 22 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | all | 88 | 0 | 0 | 1.0 | 1.0 | 1.0 |

## By kind of text

| method | kind | texts | entity F1 | relation F1 |
|---|---|---|---|---|
| baseline | message | 23 | 0.989 | 0.937 |
| baseline | signal | 32 | 1.0 | 0.909 |
| llm | message | 23 | 1.0 | 1.0 |
| llm | signal | 32 | 1.0 | 1.0 |

## 95% bootstrap intervals (2000 resamples of texts, seed 42)

| method | entity F1 low | high | relation F1 low | high |
|---|---|---|---|---|
| baseline | 0.977 | 1.0 | 0.882 | 0.973 |
| llm | 1.0 | 1.0 | 1.0 | 1.0 |

## Entity matching (gold components that were found)

| method | checked | correct | incorrect | unresolved_by_method | gold_unresolved |
|---|---|---|---|---|---|
| baseline | 48 | 45 | 3 | 0 | 0 |
| llm | 49 | 49 | 0 | 0 | 0 |
