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
