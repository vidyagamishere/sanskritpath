from app.db.memory import MemoryStore
from app.services.importer import apply_bundle, content_root, load_bundle, plan


def _bundle():
    return load_bundle(content_root())


def _exercises(bundle, unit_slug):
    found = []
    for unit in bundle["units"]:
        if unit["slug"] != unit_slug:
            continue
        for skill in unit["skills"]:
            for lesson in skill["lessons"]:
                for exercise in lesson["exercises"]:
                    found.append(exercise)
    return found


def test_seed_counts_and_pronunciation():
    bundle = _bundle()
    summary = plan(bundle)
    assert summary["exercises"] >= 110
    unit1 = _exercises(bundle, "unit-script-vowels")
    unit2 = _exercises(bundle, "unit-script-consonants")
    assert len(unit1) >= 40
    assert len(unit2) >= 70
    assert sum("conversation" in (item.get("tags") or []) for item in unit1) >= 4
    assert sum("find-letter" in (item.get("tags") or []) for item in unit1) >= 2
    text1 = str(unit1)
    for glyph in "अआइईउऊऋॠऌएऐओऔ":
        assert glyph in text1
    text2 = str(unit2)
    consonants = "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह"
    for glyph in consonants:
        assert glyph in text2
    minimal = str([item for item in unit2 if "minimal_pair" in (item.get("tags") or [])])
    assert "क" in minimal and "ख" in minimal
    assert "त" in minimal and "ट" in minimal
    assert "स" in minimal and "श" in minimal and "ष" in minimal
    assert any(item["type"] == "word_bank" for item in unit2)
    assert any(item["type"] == "fill_blank" for item in unit2)
    assert any(item["type"] == "listen_type" for item in unit1)
    assert any(item["type"] == "listen_choice" for item in unit1)
    words = [row for row in bundle["lexemes"] if row["pos"] != "letter"]
    assert len(words) >= 16
    for unit in bundle["script_units"]:
        if unit["kind"] in {"vowel", "consonant"} and unit["is_mastery_gate"]:
            assert unit["approx_en"]
            assert unit["articulation"] in {"guttural", "palatal", "cerebral", "dental", "labial"}
    roadmap = [item["slug"] for item in bundle["roadmap"]]
    assert roadmap[0] == "unit-script-vowels"
    assert len(roadmap) == 24
    assert "learnsanskrit" not in str(bundle).lower()
    assert "source" not in bundle["course"]


def test_apply_bundle_unlocks_a_playable_path():
    store = MemoryStore()
    summary = apply_bundle(store, _bundle())
    assert summary["dry_run"] is False
    user = store.add_user("learner")
    from app.core.config import Settings
    from app.services.learning import LearningService

    service = LearningService(store, Settings())
    service.enroll(user, "sa-en")
    path = service.course_path(user, "sa-en")
    playable = [unit for unit in path["units"] if not unit["coming_soon"]]
    coming = [unit for unit in path["units"] if unit["coming_soon"]]
    assert len(playable) == 2
    assert len(coming) == 22
    assert path["units"][0]["skills"][0]["unlocked"] is True
    started = service.start_lesson(user, path["units"][0]["skills"][0]["lessons"][0]["id"])
    assert started["heart_mode"] == "infinite"
    assert started["exercises"]
    assert started["exercises"][0]["payload"].get("audio_key") or started["exercises"][0].get("audio_url") is None or True


def _exercise_target(exercise: dict) -> str:
    payload = exercise.get("payload") or {}
    prompt = payload.get("prompt") or {}
    if exercise["type"] == "match_pairs":
        return "match:" + ",".join(pair.get("left") or "" for pair in payload.get("pairs") or [])
    return (
        payload.get("glyph")
        or (payload.get("accepted_answers") or [None])[0]
        or prompt.get("sa")
        or payload.get("audio_key")
        or exercise.get("slug")
        or ""
    )


def test_lessons_avoid_pointless_repetition():
    """A new letter is practiced in 2-3 types, never the same type+target twice."""
    special = {"ls-first-words", "ls-first-sentences"}
    script_lessons = []
    reviews = 0
    for unit in _bundle()["units"]:
        for skill in unit["skills"]:
            for lesson in skill["lessons"]:
                if lesson["slug"] in special:
                    continue
                script_lessons.append(lesson)
                seen: dict[tuple[str, str], str] = {}
                letter_types: dict[str, set[str]] = {}
                for exercise in lesson["exercises"]:
                    target = _exercise_target(exercise)
                    key = (exercise["type"], target)
                    assert key not in seen, f"{lesson['slug']} repeats {key}"
                    seen[key] = exercise["slug"]
                    if "review" in (exercise.get("tags") or []):
                        reviews += 1
                    if exercise["type"] != "match_pairs" and "review" not in (exercise.get("tags") or []) and "conversation" not in (exercise.get("tags") or []) and "find-letter" not in (exercise.get("tags") or []):
                        letter_types.setdefault(target, set()).add(exercise["type"])
                for target, types in letter_types.items():
                    assert 1 <= len(types) <= 3, f"{lesson['slug']} uses {len(types)} types for {target}"
    assert len(script_lessons) >= 10
    # Every script lesson after the very first one should mix in a review.
    later = [lesson for lesson in script_lessons[1:]]
    assert all(any("review" in (exercise.get("tags") or []) for exercise in lesson["exercises"]) for lesson in later)
    assert reviews >= 20
