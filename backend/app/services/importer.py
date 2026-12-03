"""Load `content/` YAML and upsert it. Dry-run never writes."""

from __future__ import annotations

from pathlib import Path

import yaml

from app.core.errors import ContentError
from app.services.content_schema import validate_bundle

ROOT = Path(__file__).resolve().parents[3]


def content_root(explicit: str = "") -> Path:
    if explicit:
        return Path(explicit)
    return ROOT / "content"


def load_bundle(root: Path, course_slug: str = "sa-en") -> dict:
    base = root / "courses" / course_slug
    course = _read(base / "course.yaml")
    units = []
    unit_dir = base / "units"
    if unit_dir.exists():
        for path in sorted(unit_dir.glob("*.yaml")):
            units.append(_read(path))
    lexeme_doc = _read(base / "lexemes.yaml") if (base / "lexemes.yaml").exists() else {"lexemes": []}
    audio_doc = _read(base / "audio_keys.yaml") if (base / "audio_keys.yaml").exists() else {"keys": []}
    audio = {row["audio_key"]: row for row in audio_doc.get("keys") or []}
    catalog = root / "catalog"
    return {
        "course": course,
        "units": units,
        "roadmap": course.get("roadmap") or [],
        "lexemes": lexeme_doc.get("lexemes") or [],
        "audio_keys": audio,
        "script_units": (_read(catalog / "script_units.yaml").get("script_units") if (catalog / "script_units.yaml").exists() else []),
        "achievements": (_read(catalog / "achievements.yaml").get("achievements") if (catalog / "achievements.yaml").exists() else []),
        "leagues": (_read(catalog / "leagues.yaml").get("leagues") if (catalog / "leagues.yaml").exists() else []),
        "languages": (_read(catalog / "languages.yaml").get("languages") if (catalog / "languages.yaml").exists() else []),
    }


def _read(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ContentError([f"{path} must be a mapping"])
    return data


def plan(bundle: dict) -> dict:
    errors = validate_bundle(bundle)
    if errors:
        raise ContentError(errors)
    exercise_count = 0
    for unit in bundle["units"]:
        for skill in unit.get("skills") or []:
            for lesson in skill.get("lessons") or []:
                exercise_count += len(lesson.get("exercises") or [])
    return {
        "course": bundle["course"]["slug"],
        "units": [unit["slug"] for unit in bundle["units"]],
        "roadmap": [item["slug"] for item in bundle.get("roadmap") or []],
        "exercises": exercise_count,
        "lexemes": len(bundle["lexemes"]),
        "script_units": len(bundle["script_units"]),
        "audio_keys": len(bundle["audio_keys"]),
    }


def apply_bundle(store, bundle: dict, *, dry_run: bool = False, prune: bool = False) -> dict:
    summary = plan(bundle)
    if dry_run:
        summary["dry_run"] = True
        return summary
    for language in bundle["languages"]:
        store.upsert_language(language)
    for unit in bundle["script_units"]:
        store.upsert_script_unit(unit)
    for achievement in bundle["achievements"]:
        store.upsert_achievement(achievement)
    for league in bundle["leagues"]:
        store.upsert_league(league)
    course_row = store.upsert_course(
        {
            "slug": bundle["course"]["slug"],
            "target_lang": bundle["course"]["target_lang"],
            "instruction_lang": bundle["course"]["instruction_lang"],
            "title": bundle["course"]["title"],
            "description": bundle["course"].get("description"),
            "is_published": bool(bundle["course"].get("is_published", True)),
            "sort_order": int(bundle["course"].get("sort_order") or 1),
        }
    )
    course_id = course_row["id"]
    present_units = set()
    for index, unit in enumerate(bundle["units"], start=1):
        present_units.add(unit["slug"])
        unit_row = store.upsert_unit(
            {
                "course_id": course_id,
                "slug": unit["slug"],
                "title": unit["title"],
                "description": unit.get("description"),
                "sort_order": int(unit.get("sort_order") or index),
                "is_published": bool(unit.get("is_published", True)),
            }
        )
        _import_skills(store, unit_row["id"], unit.get("skills") or [], prune)
    roadmap_slugs = {unit["slug"] for unit in bundle["units"]}
    order = len(bundle["units"])
    for item in bundle.get("roadmap") or []:
        if item["slug"] in roadmap_slugs:
            continue
        order += 1
        present_units.add(item["slug"])
        store.upsert_unit(
            {
                "course_id": course_id,
                "slug": item["slug"],
                "title": item["title"],
                "description": item.get("description"),
                "sort_order": order,
                "is_published": False,
            }
        )
    if prune:
        store.unpublish_missing("units", "course_id", course_id, present_units)
    for lexeme in bundle["lexemes"]:
        row = store.upsert_lexeme(
            {
                "language_code": bundle["course"]["target_lang"],
                "slug": lexeme["slug"],
                "lemma": lexeme["lemma"],
                "lemma_latin": lexeme.get("lemma_latin"),
                "pos": lexeme.get("pos"),
                "gender": lexeme.get("gender"),
                "audio_key": lexeme.get("audio_key"),
                "audio_url": lexeme.get("audio_url"),
                "tags": lexeme.get("tags") or [],
            }
        )
        store.upsert_sense(
            {
                "lexeme_id": row["id"],
                "instruction_lang": bundle["course"]["instruction_lang"],
                "gloss": lexeme["gloss"],
                "sort_order": 0,
            }
        )
        store.upsert_course_lexeme({"course_id": course_id, "lexeme_id": row["id"]})
    for key, meta in bundle["audio_keys"].items():
        if not store.get_media(key):
            store.upsert_media(
                {
                    "audio_key": key,
                    "bucket": "audio",
                    "path": f"tts/{key}.mp3",
                    "audio_url": None,
                    "license": meta.get("license") or "pending-tts",
                    "source": meta.get("source") or "tts:pending",
                }
            )
    _ensure_review_lesson(store, course_id)
    summary["dry_run"] = False
    summary["course_id"] = course_id
    return summary


def _import_skills(store, unit_id: str, skills: list[dict], prune: bool) -> None:
    keep = {skill["slug"] for skill in skills}
    for index, skill in enumerate(skills, start=1):
        row = store.upsert_skill(
            {
                "unit_id": unit_id,
                "slug": skill["slug"],
                "title": skill["title"],
                "description": skill.get("description"),
                "sort_order": int(skill.get("sort_order") or index),
                "color": skill.get("color"),
                "icon_key": skill.get("icon_key"),
                "is_checkpoint": bool(skill.get("is_checkpoint", False)),
                "is_published": bool(skill.get("is_published", True)),
            }
        )
        lesson_slugs = set()
        for lesson_index, lesson in enumerate(skill.get("lessons") or [], start=1):
            lesson_slugs.add(lesson["slug"])
            lesson_row = store.upsert_lesson(
                {
                    "skill_id": row["id"],
                    "slug": lesson["slug"],
                    "title": lesson["title"],
                    "sort_order": int(lesson.get("sort_order") or lesson_index),
                    "lesson_kind": lesson.get("lesson_kind") or "teach",
                    "crown_level": int(lesson.get("crown_level") or 1),
                    "heart_mode": lesson.get("heart_mode") or "infinite",
                    "is_published": bool(lesson.get("is_published", True)),
                }
            )
            # Vacate unique (lesson_id, sort_order) before rewriting the list,
            # otherwise moving a kept slug onto a leftover's slot fails the import.
            _vacate_exercise_sorts(store, lesson_row["id"])
            exercise_slugs = set()
            lexeme_tags = [f"lexeme:{slug}" for slug in (lesson.get("lexemes") or [])]
            for exercise_index, exercise in enumerate(lesson.get("exercises") or [], start=1):
                exercise_slugs.add(exercise["slug"])
                tags = list(exercise.get("tags") or [])
                if exercise_index == 1:
                    for tag in lexeme_tags:
                        if tag not in tags:
                            tags.append(tag)
                store.upsert_exercise(
                    {
                        "lesson_id": lesson_row["id"],
                        "slug": exercise["slug"],
                        "sort_order": exercise_index,
                        "type": exercise["type"],
                        "payload": exercise.get("payload") or {},
                        "xp": int(exercise.get("xp") or 10),
                        "difficulty": int(exercise.get("difficulty") or 1),
                        "tags": tags,
                        "audio_url": exercise.get("audio_url"),
                        "is_published": True,
                    }
                )
            if prune:
                store.unpublish_missing("exercises", "lesson_id", lesson_row["id"], exercise_slugs)
        if prune:
            store.unpublish_missing("lessons", "skill_id", row["id"], lesson_slugs)
    if prune:
        store.unpublish_missing("skills", "unit_id", unit_id, keep)



def _vacate_exercise_sorts(store, lesson_id: str, offset: int = 1000) -> None:
    """Move existing exercises out of the low sort_order range.

    Exercises have a unique (lesson_id, sort_order) constraint. A re-import that
    shortens a lesson (or swaps a replacement slug into an earlier slot) would
    otherwise collide with a leftover row before --prune can unpublish it.
    Rows already at or above the offset are left alone. Updates go from the
    highest sort_order down so the shift itself cannot collide.
    """
    rows = list(store.exercises_for_lesson(lesson_id) or [])
    for row in sorted(rows, key=lambda item: int(item.get("sort_order") or 0), reverse=True):
        current = int(row.get("sort_order") or 0)
        if current >= offset:
            continue
        store.update_exercise_sort_order(row["id"], current + offset)


def _ensure_review_lesson(store, course_id: str) -> None:
    if store.get_lesson_by_slug("ls-review-pool"):
        return
    units = [unit for unit in store.units_for_course(course_id) if unit.get("is_published")]
    if not units:
        return
    skills = store.skills_for_unit(units[0]["id"])
    if not skills:
        return
    store.upsert_lesson(
        {
            "skill_id": skills[0]["id"],
            "slug": "ls-review-pool",
            "title": "Review",
            "sort_order": 99,
            "lesson_kind": "review",
            "heart_mode": "infinite",
            "is_published": False,
        }
    )
