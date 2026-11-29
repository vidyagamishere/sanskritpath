"""Achievement rules stored as JSON on each row."""

from __future__ import annotations


def rule_met(rule: dict, ctx: dict) -> bool:
    kind = rule.get("type")
    if kind == "lessons_completed":
        return int(ctx.get("lessons_completed") or 0) >= int(rule.get("count") or 1)
    if kind == "skill_complete":
        return rule.get("skill_slug") in set(ctx.get("completed_skill_slugs") or [])
    if kind == "unit_complete":
        return rule.get("unit_slug") in set(ctx.get("completed_unit_slugs") or [])
    if kind == "streak":
        return int(ctx.get("streak") or 0) >= int(rule.get("days") or 1)
    if kind == "lifetime_xp":
        return int(ctx.get("lifetime_xp") or 0) >= int(rule.get("xp") or 1)
    if kind == "perfect_lesson":
        return bool(ctx.get("perfect_now"))
    if kind == "words_reviewed":
        return int(ctx.get("words_reviewed") or 0) >= int(rule.get("count") or 1)
    if kind == "letters_mastered":
        return int(ctx.get("letters_mastered") or 0) >= int(rule.get("count") or 1)
    if kind == "script_reader":
        return bool(ctx.get("script_reader"))
    return False
