"""Generate idempotent Supabase SQL seed migration from topicsData in source.html."""

from __future__ import annotations

import json
import re
from pathlib import Path


def _extract_topics_json(html_text: str) -> list[dict]:
    match = re.search(r"const\s+topicsData\s*=\s*(\[.*?\]);", html_text, flags=re.S)
    if not match:
        raise RuntimeError("Could not locate `const topicsData = [...]` in source.html")
    js_array = match.group(1)

    # Remove multiline SVG template literals (`illustration: \`...\`,`)
    js_array = re.sub(r"illustration\s*:\s*`[^`]*`\s*,?", "", js_array, flags=re.S)

    # Quote unquoted JS object keys (e.g., `id:`, `part1:`, `vnTitle:`) safely at line/object boundaries
    js_array = re.sub(r"([{\[,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:", r'\1"\2":', js_array)

    # Remove trailing commas before } or ]
    js_array = re.sub(r",\s*([}\]])", r"\1", js_array)

    return json.loads(js_array)


def _sql_str(value: str | None) -> str:
    if value is None:
        return "NULL"
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def generate_seed_sql(source_html: Path, output_sql: Path) -> int:
    html_text = source_html.read_text(encoding="utf-8")
    topics = _extract_topics_json(html_text)

    lines: list[str] = [
        "-- ============================================================================",
        "-- Migration 0002: Seed Speaking Practice Prompts from source.html (10 Topics)",
        "-- Idempotent: safe to re-run (uses ON CONFLICT (slug) DO UPDATE).",
        "-- ============================================================================",
        "",
    ]

    total_rows = 0
    for topic in topics:
        tid = int(topic["id"])
        topic_name = f"{topic['code']}: {topic['title']} ({topic['vnTitle']})"
        icon = str(topic.get("icon", "fa-comments"))

        # Part 1 (beginner/intermediate short answers)
        for idx, item in enumerate(topic.get("part1", []), start=1):
            slug = f"topic-{tid:02d}-part1-q{idx:02d}"
            hints = item.get("hints", [])
            hints_json = json.dumps(hints, ensure_ascii=False)
            lines.append(
                "INSERT INTO public.prompts "
                "(slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) "
                f"VALUES ({_sql_str(slug)}, {_sql_str(topic_name)}, {_sql_str(icon)}, 'part1', {idx}, "
                f"{_sql_str(item['q'])}, {_sql_str(item.get('sample'))}, {_sql_str(hints_json)}::jsonb, 'beginner', true)\n"
                "ON CONFLICT (slug) DO UPDATE SET\n"
                "    topic_name = EXCLUDED.topic_name,\n"
                "    topic_icon = EXCLUDED.topic_icon,\n"
                "    question_text = EXCLUDED.question_text,\n"
                "    sample_answer = EXCLUDED.sample_answer,\n"
                "    hints_json = EXCLUDED.hints_json,\n"
                "    difficulty = EXCLUDED.difficulty,\n"
                "    is_active = EXCLUDED.is_active;"
            )
            total_rows += 1

        # Part 2 (cue card long turn)
        p2 = topic.get("part2")
        if p2:
            slug = f"topic-{tid:02d}-part2-cue"
            p2_hints = {
                "bullets": p2.get("bullets", []),
                "outline": p2.get("outline", []),
            }
            hints_json = json.dumps(p2_hints, ensure_ascii=False)
            lines.append(
                "INSERT INTO public.prompts "
                "(slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) "
                f"VALUES ({_sql_str(slug)}, {_sql_str(topic_name)}, {_sql_str(icon)}, 'part2', 1, "
                f"{_sql_str(p2['prompt'])}, {_sql_str(p2.get('model'))}, {_sql_str(hints_json)}::jsonb, 'intermediate', true)\n"
                "ON CONFLICT (slug) DO UPDATE SET\n"
                "    topic_name = EXCLUDED.topic_name,\n"
                "    topic_icon = EXCLUDED.topic_icon,\n"
                "    question_text = EXCLUDED.question_text,\n"
                "    sample_answer = EXCLUDED.sample_answer,\n"
                "    hints_json = EXCLUDED.hints_json,\n"
                "    difficulty = EXCLUDED.difficulty,\n"
                "    is_active = EXCLUDED.is_active;"
            )
            total_rows += 1

        # Part 3 (discussion questions)
        for idx, item in enumerate(topic.get("part3", []), start=1):
            slug = f"topic-{tid:02d}-part3-q{idx:02d}"
            lines.append(
                "INSERT INTO public.prompts "
                "(slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) "
                f"VALUES ({_sql_str(slug)}, {_sql_str(topic_name)}, {_sql_str(icon)}, 'part3', {idx}, "
                f"{_sql_str(item['q'])}, {_sql_str(item.get('sample'))}, '[]'::jsonb, 'advanced', true)\n"
                "ON CONFLICT (slug) DO UPDATE SET\n"
                "    topic_name = EXCLUDED.topic_name,\n"
                "    topic_icon = EXCLUDED.topic_icon,\n"
                "    question_text = EXCLUDED.question_text,\n"
                "    sample_answer = EXCLUDED.sample_answer,\n"
                "    hints_json = EXCLUDED.hints_json,\n"
                "    difficulty = EXCLUDED.difficulty,\n"
                "    is_active = EXCLUDED.is_active;"
            )
            total_rows += 1

    output_sql.parent.mkdir(parents=True, exist_ok=True)
    output_sql.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return total_rows


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    count = generate_seed_sql(
        root / "source.html",
        root / "supabase" / "migrations" / "0002_seed_prompts.sql",
    )
    print(f"Generated supabase/migrations/0002_seed_prompts.sql with {count} prompt rows.")


if __name__ == "__main__":
    main()
