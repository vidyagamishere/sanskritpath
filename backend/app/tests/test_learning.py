from datetime import UTC, datetime, timedelta

import jwt
from app.core.config import Settings
from app.data.phonetics import SCRIPT_UNITS
from app.db.memory import MemoryStore
from app.main import create_app
from app.services.learning import LearningService
from fastapi.testclient import TestClient


def _settings():
    return Settings(
        app_env="development",
        dev_preview=False,
        supabase_jwt_secret="test-secret",
        supabase_url="",
        supabase_service_role_key="",
        hearts_max=5,
        hearts_regen_minutes=30,
        gems_heart_refill_cost=10,
        gems_streak_freeze_cost=10,
        streak_freeze_max=2,
        daily_goal_default=20,
    )


def _course(store: MemoryStore):
    store.upsert_language({"code": "sa", "name_en": "Sanskrit", "native_name": "संस्कृतम्", "script": "Deva", "is_target": True, "is_instruction": False})
    store.upsert_language({"code": "en", "name_en": "English", "native_name": "English", "script": "Latn", "is_target": False, "is_instruction": True})
    for unit in SCRIPT_UNITS:
        if unit["slug"] in {"vowel-a", "vowel-aa", "cons-ka"}:
            store.upsert_script_unit(unit)
    store.upsert_achievement(
        {
            "slug": "first-lesson",
            "title": "First steps",
            "description": "Finish a lesson",
            "xp_reward": 10,
            "gem_reward": 1,
            "rule": {"type": "lessons_completed", "count": 1},
        }
    )
    store.upsert_league({"slug": "seed", "title": "Seed", "sort_order": 1, "min_xp": 0})
    course = store.upsert_course(
        {
            "slug": "sa-en",
            "target_lang": "sa",
            "instruction_lang": "en",
            "title": "Sanskrit",
            "description": "Test",
            "is_published": True,
            "sort_order": 1,
        }
    )
    unit = store.upsert_unit(
        {"course_id": course["id"], "slug": "unit-script-vowels", "title": "Vowels", "sort_order": 1, "is_published": True}
    )
    store.upsert_unit(
        {"course_id": course["id"], "slug": "unit-conjuncts-and-sounds", "title": "Conjuncts", "sort_order": 2, "is_published": False}
    )
    first = store.upsert_skill(
        {"unit_id": unit["id"], "slug": "sk-a", "title": "अ आ", "sort_order": 1, "is_published": True, "color": "#2B8A6E"}
    )
    second = store.upsert_skill(
        {"unit_id": unit["id"], "slug": "sk-b", "title": "Next", "sort_order": 2, "is_published": True, "is_checkpoint": True}
    )
    lesson = store.upsert_lesson(
        {
            "skill_id": first["id"],
            "slug": "ls-a",
            "title": "अ",
            "sort_order": 1,
            "lesson_kind": "teach",
            "heart_mode": "infinite",
            "is_published": True,
        }
    )
    standard = store.upsert_lesson(
        {
            "skill_id": second["id"],
            "slug": "ls-b",
            "title": "Check",
            "sort_order": 1,
            "lesson_kind": "checkpoint",
            "heart_mode": "standard",
            "is_published": True,
        }
    )
    exercise = store.upsert_exercise(
        {
            "lesson_id": lesson["id"],
            "slug": "ex-a",
            "sort_order": 1,
            "type": "script_recognize",
            "xp": 20,
            "tags": ["script", "lexeme:lx-rama"],
            "is_published": True,
            "payload": {
                "prompt": {"en": "Which sound is this?", "sa": None},
                "glyph": "अ",
                "audio_key": "vowel_a",
                "introduce": True,
                "script_units": ["vowel-a"],
                "options": [
                    {"id": "a", "label": "a"},
                    {"id": "b", "label": "ā"},
                    {"id": "c", "label": "i"},
                ],
                "correct_option_id": "a",
                "explanation": {"en": "अ is the short a."},
            },
        }
    )
    store.upsert_exercise(
        {
            "lesson_id": standard["id"],
            "slug": "ex-b",
            "sort_order": 1,
            "type": "listen_choice",
            "xp": 10,
            "tags": ["minimal_pair"],
            "is_published": True,
            "payload": {
                "prompt": {"en": "Which letter did you hear?", "sa": None},
                "audio_key": "vowel_a",
                "script_units": ["vowel-a", "vowel-aa"],
                "options": [
                    {"id": "a", "label": "अ"},
                    {"id": "b", "label": "आ"},
                    {"id": "c", "label": "इ"},
                ],
                "correct_option_id": "a",
                "explanation": {"en": "अ is short. आ is long."},
            },
        }
    )
    lexeme = store.upsert_lexeme(
        {
            "language_code": "sa",
            "slug": "lx-rama",
            "lemma": "राम",
            "lemma_latin": "rāma",
            "pos": "noun",
            "gender": "m",
            "audio_key": "word_rama",
            "tags": [],
        }
    )
    store.upsert_sense({"lexeme_id": lexeme["id"], "instruction_lang": "en", "gloss": "Rāma, a traditional name", "sort_order": 0})
    store.upsert_course_lexeme({"course_id": course["id"], "lexeme_id": lexeme["id"]})
    return {"lesson": lesson, "standard": standard, "exercise": exercise, "second": second}


def test_lesson_flow_hearts_xp_streak_and_review():
    store = MemoryStore()
    user = store.add_user("user-1", "Asha")
    user["daily_goal_xp"] = 10
    ids = _course(store)
    clock = {"now": datetime(2026, 1, 5, 18, 0, tzinfo=UTC)}
    service = LearningService(store, _settings(), clock=lambda: clock["now"])
    service.enroll(user, "sa-en")
    path = service.course_path(user, "sa-en")
    assert path["units"][0]["skills"][0]["unlocked"] is True
    assert path["units"][0]["skills"][1]["unlocked"] is False
    assert path["units"][1]["coming_soon"] is True
    try:
        service.start_lesson(user, ids["standard"]["id"])
        raise AssertionError("locked skill should not start")
    except Exception as exc:
        assert getattr(exc, "code", "") == "locked"
    started = service.start_lesson(user, ids["lesson"]["id"])
    stem = started["exercises"][0]
    assert "correct_option_id" not in stem["payload"]
    assert stem["guides"][0]["approx_en"]
    assert stem["guides"][0]["articulation"] == "guttural"
    wrong = service.attempt(user, started["session_id"], ids["exercise"]["id"], {"option_id": "b"})
    assert wrong["correct"] is False and wrong["hearts_infinite"] is True
    assert store.get_wallet("user-1")["hearts"] == 5
    right = service.attempt(user, started["session_id"], ids["exercise"]["id"], {"option_id": "a"})
    assert right["xp_awarded"] == 20
    again = service.attempt(user, started["session_id"], ids["exercise"]["id"], {"option_id": "a"})
    assert again["xp_awarded"] == 0
    done = service.complete(user, ids["lesson"]["id"], started["session_id"])
    assert done["perfect"] is False
    assert done["streak"]["current_count"] == 1
    assert any(item["slug"] == "first-lesson" for item in done["achievements"])
    try:
        service.complete(user, ids["lesson"]["id"], started["session_id"])
        raise AssertionError("double complete")
    except Exception as exc:
        assert getattr(exc, "code", "") == "already_complete"
    path = service.course_path(user, "sa-en")
    assert path["units"][0]["skills"][0]["crown_level"] == 1
    assert path["units"][0]["skills"][1]["unlocked"] is True
    # Next local day, goal already met yesterday, so a new completion extends the streak.
    clock["now"] = clock["now"] + timedelta(days=1)
    second = service.start_lesson(user, ids["standard"]["id"])
    exercise_id = second["exercises"][0]["id"]
    service.attempt(user, second["session_id"], exercise_id, {"option_id": "b"})
    assert store.get_wallet("user-1")["hearts"] == 4
    service.attempt(user, second["session_id"], exercise_id, {"option_id": "b"})
    assert store.get_wallet("user-1")["hearts"] == 4
    service.attempt(user, second["session_id"], exercise_id, {"option_id": "a"})
    finished = service.complete(user, ids["standard"]["id"], second["session_id"])
    assert finished["streak"]["current_count"] == 2
    cards = store.review_cards("user-1")
    assert len(cards) == 1
    # Force the card due.
    cards[0]["due_at"] = clock["now"] - timedelta(minutes=1)
    store.save_card(cards[0])
    queue = service.review_queue(user, "sa-en")
    assert queue and "correct_option_id" not in queue[0]["payload"]
    graded = service.review_grade(user, cards[0]["id"], None, 2)
    assert "due_at" in graded
    wallet = store.get_wallet("user-1")
    wallet["gems"] = 30
    store.save_wallet(wallet)
    service.buy_freeze(user)
    service.buy_freeze(user)
    try:
        service.buy_freeze(user)
        raise AssertionError("cap")
    except Exception as exc:
        assert getattr(exc, "code", "") == "freeze_cap"
    store.get_wallet("user-1")["hearts"] = 1
    service.refill_hearts(user)
    assert store.get_wallet("user-1")["hearts"] == 5


def test_api_auth_and_admin_guard():
    store = MemoryStore()
    learner = store.add_user("user-1", "Asha", "learner")
    store.add_user("user-2", "Admin", "admin")
    _course(store)
    app = create_app(_settings(), store)
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/me").status_code == 401
    token = jwt.encode(
        {"sub": learner["id"], "aud": "authenticated", "exp": datetime.now(UTC) + timedelta(hours=1)},
        "test-secret",
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/v1/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["profile"]["display_name"] == "Asha"
    admin_token = jwt.encode(
        {"sub": "user-2", "aud": "authenticated", "exp": datetime.now(UTC) + timedelta(hours=1)},
        "test-secret",
        algorithm="HS256",
    )
    forbidden = client.get("/api/v1/admin/courses", headers=headers)
    assert forbidden.status_code == 403
    allowed = client.get("/api/v1/admin/courses", headers={"Authorization": f"Bearer {admin_token}"})
    assert allowed.status_code == 200
    patched = client.patch("/api/v1/me", headers=headers, json={"always_show_iast": True, "role": "admin"})
    assert patched.status_code == 200
    assert patched.json()["always_show_iast"] is True
    assert patched.json()["profile"]["role"] == "learner"
