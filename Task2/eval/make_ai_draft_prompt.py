"""Write the prompt that asks an AI assistant (used: Codex, OpenAI GPT-6) to draft the reference labels of the 63 held-out texts.

    python Task2/eval/make_ai_draft_prompt.py   # -> eval/ai_draft/prompt_for_chatgpt.md

Codex drafts the labels and reviews each row in a second pass. The archived prompt predates this change.
The prompt contains the annotation guide (sections 1-4, development examples
only), the component catalogue, the condition types and the held-out texts. It holds no output of the
baseline or of the changed method (nothing from out/ or llm/).
参考标注由 Codex 起草，再由同一助手逐行复核。提示词只含标注指南第 1–4 节
（例子只来自开发集）、部件目录、状态类型和留出文本，不含两种方法的任何输出（不读 out/ 和 llm/）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build"))
from t2common import EVAL, catalogue, condition_types, split, texts  # noqa: E402

OUT = EVAL / "ai_draft"


# Escape the separator inside a cell so a list of aliases stays in one Markdown column.
# 转义单元格里的竖线，让同一部件的多个别名留在 Markdown 表格的同一列。
def _cell(s: str) -> str:
    return (s or "").replace("|", "\\|")


def main():
    # Use the section headings as boundaries. Sections 1–4 include the development examples.
    # Section 5 describes scoring and stays outside the prompt.
    # 用章节标题划定范围。第 1–4 节包含开发集示例，第 5 节的评分细则不进入提示词。
    guide = (EVAL / "annotation_guide.md").read_text(encoding="utf-8")
    body = guide[guide.index("## 1. What to mark"):guide.index("## 5. How the labels are scored")].rstrip()
    txt, sp = texts(), split()
    # Use the saved split to select rows and keep the source order of texts.csv.
    # 按已保存的划分选取留出样本，保留 texts.csv 中的原始顺序。
    held = [txt[t] for t in txt if sp[t] == "heldout"]

    lines = [
        "You are helping to write reference labels for a small evaluation of information extraction from",
        "short texts of the Kelmarsh wind farm (Senvion MM92 turbines). Each text is either the message of an",
        "alarm code (`kind = message`) or the two names of one SCADA signal (`kind = signal`: `text` and `text_2`,",
        "with its unit). Label every one of the 63 texts at the end, following the annotation guide exactly.",
        "Use only the ids in the two tables. If you cannot decide which entity a phrase means, write `?` as the id.",
        "Leave a field empty when there is nothing to mark. You will review each row in a second pass.",
        "",
        "# Annotation guide (sections 1-4)",
        "",
        body,
        "",
        "# Component catalogue (allowed component ids)",
        "",
        "| component_id | name | aliases | part_of | category | note |",
        "|---|---|---|---|---|---|",
    ]
    for c in catalogue().values():
        lines.append("| " + " | ".join(_cell(c[k]) for k in ("component_id", "name", "aliases", "part_of", "category", "note")) + " |")
    lines += ["", "# Condition types (allowed condition types, messages only)", "",
              "| condition_type | class | meaning | cue_words |", "|---|---|---|---|"]
    for c in condition_types().values():
        lines.append("| " + " | ".join(_cell(c[k]) for k in ("condition_type", "class", "meaning", "cue_words")) + " |")
    lines += ["", f"# The {len(held)} texts to label", "",
              "| text_id | kind | text | text_2 | unit |", "|---|---|---|---|---|"]
    # Keep both names of each signal together. For example, the second name can identify a bearing.
    # 每个信号的两个名称放在同一行。例如，第二个名称可以帮助确定轴承所属的部件。
    for r in held:
        lines.append("| " + " | ".join(_cell(r[k]) for k in ("text_id", "kind", "text", "text_2", "unit")) + " |")
    lines += [
        "",
        "# Output format",
        "",
        f"Answer with one code block that contains exactly {len(held)} lines, one JSON object per text, in the",
        "order above, and nothing else in the block. Every value is a string written in the cell syntax of the",
        "guide (section 3): items separated by ` ; `, `phrase => id` for components and conditions,",
        "`component_id > condition_type` for has_condition, plain ids for measures_on and measured_by.",
        "Copy each phrase exactly as it appears in `text` or `text_2`. Put a short reason in `note` only when",
        "the decision was not obvious. Example (a development text, not one of the 63):",
        "",
        "```",
        '{"text_id": "msg:1700", "components": "gear bearing 1 => gear_bearing", "conditions": "High temp. => high_temperature", '
        '"has_condition": "gear_bearing > high_temperature", "measures_on": "", "measured_by": "", "note": ""}',
        "```",
    ]
    OUT.mkdir(exist_ok=True)
    path = OUT / "prompt_for_chatgpt.md"
    # Once a reply exists, archive the exact prompt it answered even if the guide later changes.
    # 已有回复时保留当时实际使用的提示词，避免新版指南覆盖实验记录。
    if path.exists() and (OUT / "response.txt").exists():
        sys.exit(f"Preserving the original prompt paired with response.txt: {path}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {path} ({len(held)} texts, {path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
