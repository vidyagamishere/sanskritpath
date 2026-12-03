"""Re-import must keep lesson IDs and not trip unique (lesson_id, sort_order)."""

from app.core.errors import AppError
from app.db.memory import MemoryStore
from app.services.importer import _import_skills, apply_bundle, content_root, load_bundle


def _seed_course(store: MemoryStore):
    course = store.upsert_course(
        {
            "slug": "sa-en",
            "target_lang": "sa",
            "instruction_lang": "en",
            "title": "SanskritPath",
            "is_published": True,
            "sort_order": 1,
        }
    )
    unit = store.upsert_unit(
        {
            "course_id": course["id"],
            "slug": "unit-script-vowels",
            "title": "The vowels",
            "sort_order": 1,
            "is_published": True,
        }
    )
    skill = store.upsert_skill(
        {
            "unit_id": unit["id"],
            "slug": "sk-vowels-a-i",
            "title": "अ आ इ ई",
            "sort_order": 1,
            "is_published": True,
        }
    )
    lesson = store.upsert_lesson(
        {
            "skill_id": skill["id"],
            "slug": "ls-sk-vowels-a-i-1",
            "title": "अ आ",
            "sort_order": 1,
            "lesson_kind": "teach",
            "heart_mode": "infinite",
            "is_published": True,
        }
    )
    return course, unit, skill, lesson


def _add_exercises(store: MemoryStore, lesson_id: str, rows: list[tuple[int, str, str]]) -> dict[str, str]:
    ids = {}
    for sort_order, slug, typ in rows:
        row = store.upsert_exercise(
            {
                "lesson_id": lesson_id,
                "slug": slug,
                "sort_order": sort_order,
                "type": typ,
                "payload": {"prompt": {"en": slug}},
                "xp": 10,
                "difficulty": 1,
                "tags": [],
                "is_published": True,
            }
        )
        ids[slug] = row["id"]
    return ids


def test_reimport_moving_closer_keeps_ids_and_unpublishes_leftovers():
    """Prod lesson 1: ex-conv-aam moves from sort 8 to 7, leftover -7 must be unpublished."""
    store = MemoryStore()
    course, unit, skill, lesson = _seed_course(store)
    lesson_id = lesson["id"]
    ids = _add_exercises(
        store,
        lesson_id,
        [
            (1, "ls-sk-vowels-a-i-1-1", "script_recognize"),
            (2, "ls-sk-vowels-a-i-1-2", "listen_choice"),
            (3, "ls-sk-vowels-a-i-1-3", "listen_type"),
            (4, "ex-find-a", "script_recognize"),
            (5, "ls-sk-vowels-a-i-1-5", "script_recognize"),
            (6, "ls-sk-vowels-a-i-1-6", "listen_choice"),
            (7, "ls-sk-vowels-a-i-1-7", "listen_type"),
            (8, "ex-conv-aam", "listen_choice"),
        ],
    )
    leftover_id = ids["ls-sk-vowels-a-i-1-7"]
    closer_id = ids["ex-conv-aam"]
    user = store.add_user("learner")
    store.lesson_progress[(user["id"], lesson_id)] = {
        "user_id": user["id"],
        "lesson_id": lesson_id,
        "status": "completed",
        "mistake_count": 1,
        "completed_at": None,
    }
    store.xp_events.append(
        {"id": "xp-1", "user_id": user["id"], "course_id": course["id"], "amount": 80, "reason": "lesson_bonus", "source_id": lesson_id}
    )
    store.attempts.append(
        {
            "id": "att-1",
            "session_id": "sess-1",
            "user_id": user["id"],
            "exercise_id": leftover_id,
            "submitted": {},
            "is_correct": True,
            "xp_awarded": 10,
        }
    )

    new_exercises = [
        {"slug": "ls-sk-vowels-a-i-1-1", "type": "script_recognize", "payload": {"prompt": {"en": "new-1"}}},
        {"slug": "ls-sk-vowels-a-i-1-2", "type": "listen_choice", "payload": {}},
        {"slug": "ls-sk-vowels-a-i-1-3", "type": "script_recognize", "payload": {}},
        {"slug": "ex-find-a", "type": "multiple_choice", "payload": {}},
        {"slug": "ls-sk-vowels-a-i-1-5", "type": "listen_choice", "payload": {}},
        {"slug": "ls-sk-vowels-a-i-1-6", "type": "listen_type", "payload": {}},
        {"slug": "ex-conv-aam", "type": "listen_choice", "payload": {}},
    ]
    _import_skills(
        store,
        unit["id"],
        [
            {
                "slug": skill["slug"],
                "title": skill["title"],
                "lessons": [{"slug": lesson["slug"], "title": lesson["title"], "exercises": new_exercises}],
            }
        ],
        prune=True,
    )

    assert store.get_lesson(lesson_id)["id"] == lesson_id
    closer = store.get_exercise(closer_id)
    assert closer["id"] == closer_id
    assert closer["slug"] == "ex-conv-aam"
    assert closer["sort_order"] == 7
    assert closer["is_published"] is True
    leftover = store.get_exercise(leftover_id)
    assert leftover["id"] == leftover_id
    assert leftover["is_published"] is False
    published = [row for row in store.exercises_for_lesson(lesson_id) if row.get("is_published", True)]
    assert [row["slug"] for row in published] == [item["slug"] for item in new_exercises]
    progress = store.lesson_progress[(user["id"], lesson_id)]
    assert progress["status"] == "completed"
    assert store.xp_events[0]["amount"] == 80
    assert store.attempts[0]["exercise_id"] == leftover_id


def test_reimport_shifts_replacement_slot_and_adds_new_slug():
    """Prod sounds-similar-2: ex-ssa-trio moves 6→5; a new -6 is added; old -5 is pruned."""
    store = MemoryStore()
    course, unit, skill, lesson = _seed_course(store)
    lesson = store.upsert_lesson(
        {
            "skill_id": skill["id"],
            "slug": "ls-sk-sounds-similar-2",
            "title": "स श",
            "sort_order": 2,
            "lesson_kind": "teach",
            "heart_mode": "infinite",
            "is_published": True,
        }
    )
    ids = _add_exercises(
        store,
        lesson["id"],
        [
            (1, "ls-sk-sounds-similar-2-1", "script_recognize"),
            (2, "ls-sk-sounds-similar-2-2", "listen_choice"),
            (3, "ls-sk-sounds-similar-2-3", "listen_type"),
            (4, "ls-sk-sounds-similar-2-4", "script_trace"),
            (5, "ls-sk-sounds-similar-2-5", "script_recognize"),
            (6, "ex-ssa-trio", "listen_choice"),
            (7, "ls-sk-sounds-similar-2-7", "listen_type"),
            (8, "ls-sk-sounds-similar-2-8", "match_pairs"),
        ],
    )
    trio_id = ids["ex-ssa-trio"]
    dropped_id = ids["ls-sk-sounds-similar-2-5"]

    new_exercises = [
        {"slug": "ls-sk-sounds-similar-2-1", "type": "script_recognize", "payload": {}},
        {"slug": "ls-sk-sounds-similar-2-2", "type": "listen_choice", "payload": {}},
        {"slug": "ls-sk-sounds-similar-2-3", "type": "script_recognize", "payload": {}},
        {"slug": "ls-sk-sounds-similar-2-4", "type": "script_trace", "payload": {}},
        {"slug": "ex-ssa-trio", "type": "listen_choice", "payload": {}},
        {"slug": "ls-sk-sounds-similar-2-6", "type": "listen_type", "payload": {}},
        {"slug": "ls-sk-sounds-similar-2-7", "type": "listen_choice", "payload": {}},
        {"slug": "ls-sk-sounds-similar-2-8", "type": "match_pairs", "payload": {}},
    ]
    _import_skills(
        store,
        unit["id"],
        [
            {
                "slug": skill["slug"],
                "title": skill["title"],
                "lessons": [
                    {"slug": "ls-sk-vowels-a-i-1", "title": "unused", "exercises": []},
                    {"slug": lesson["slug"], "title": lesson["title"], "exercises": new_exercises},
                ],
            }
        ],
        prune=True,
    )

    trio = store.get_exercise(trio_id)
    assert trio["sort_order"] == 5
    assert trio["id"] == trio_id
    assert store.get_exercise(dropped_id)["is_published"] is False
    published = [row for row in store.exercises_for_lesson(lesson["id"]) if row.get("is_published", True)]
    assert [row["slug"] for row in published] == [item["slug"] for item in new_exercises]


def test_upsert_exercise_rejects_a_taken_sort_order():
    store = MemoryStore()
    _, _, _, lesson = _seed_course(store)
    _add_exercises(store, lesson["id"], [(1, "kept", "listen_choice")])
    try:
        store.upsert_exercise(
            {
                "lesson_id": lesson["id"],
                "slug": "other",
                "sort_order": 1,
                "type": "listen_type",
                "payload": {},
                "xp": 10,
                "is_published": True,
            }
        )
    except AppError as exc:
        assert exc.code == "conflict"
    else:
        raise AssertionError("expected a unique sort_order conflict")


def test_full_bundle_reimport_with_prune_is_idempotent_and_keeps_lesson_ids():
    store = MemoryStore()
    bundle = load_bundle(content_root())
    first = apply_bundle(store, bundle)
    lessons = {row["slug"]: row["id"] for row in store.lessons.values() if row.get("is_published", True)}
    assert first["exercises"] >= 100
    second = apply_bundle(store, bundle, prune=True)
    assert second["exercises"] == first["exercises"]
    after = {row["slug"]: row["id"] for row in store.lessons.values() if row.get("is_published", True)}
    assert after == lessons
    published = [row for row in store.exercises.values() if row.get("is_published", True)]
    assert len(published) == first["exercises"]
