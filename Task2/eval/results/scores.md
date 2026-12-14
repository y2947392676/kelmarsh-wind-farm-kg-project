# Task 2 scores

Held-out sample, 63 texts; reference drafted by Codex (OpenAI GPT-6, build not shown), 2026-12-14, checked row by row by Codex (2026-12-14; 0 rows changed from the draft)


## All texts

| method | level | type | correct | incorrect | missed | P | R | F1 |
|---|---|---|---|---|---|---|---|---|
| baseline | entities | component | 47 | 0 | 6 | 1.0 | 0.887 | 0.94 |
| baseline | entities | condition | 32 | 0 | 2 | 1.0 | 0.941 | 0.97 |
| baseline | entities | all | 79 | 0 | 8 | 1.0 | 0.908 | 0.952 |
| baseline | relations | HAS_CONDITION | 16 | 5 | 4 | 0.762 | 0.8 | 0.78 |
| baseline | relations | INDICATES | 31 | 0 | 2 | 1.0 | 0.939 | 0.969 |
| baseline | relations | MEASURED_BY | 3 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| baseline | relations | MEASURES_ON | 18 | 3 | 1 | 0.857 | 0.947 | 0.9 |
| baseline | relations | MENTIONS | 26 | 0 | 2 | 1.0 | 0.929 | 0.963 |
| baseline | relations | all | 94 | 8 | 9 | 0.922 | 0.913 | 0.917 |
| llm | entities | component | 53 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | entities | condition | 32 | 0 | 2 | 1.0 | 0.941 | 0.97 |
| llm | entities | all | 85 | 0 | 2 | 1.0 | 0.977 | 0.988 |
| llm | relations | HAS_CONDITION | 20 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | INDICATES | 32 | 0 | 1 | 1.0 | 0.97 | 0.985 |
| llm | relations | MEASURED_BY | 3 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | MEASURES_ON | 19 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | MENTIONS | 28 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| llm | relations | all | 102 | 0 | 1 | 1.0 | 0.99 | 0.995 |

## By kind of text

| method | kind | texts | entity F1 | relation F1 |
|---|---|---|---|---|
| baseline | message | 35 | 0.943 | 0.918 |
| baseline | signal | 28 | 0.977 | 0.913 |
| llm | message | 35 | 0.984 | 0.994 |
| llm | signal | 28 | 1.0 | 1.0 |

## 95% bootstrap intervals (2000 resamples of texts, seed 42)

| method | entity F1 low | high | relation F1 low | high |
|---|---|---|---|---|
| baseline | 0.919 | 0.981 | 0.868 | 0.96 |
| llm | 0.97 | 1.0 | 0.984 | 1.0 |

## Entity matching (gold components that were found)

| method | checked | correct | incorrect | unresolved_by_method | gold_unresolved |
|---|---|---|---|---|---|
| baseline | 47 | 44 | 3 | 0 | 0 |
| llm | 53 | 53 | 0 | 0 | 3 |
