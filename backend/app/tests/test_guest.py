from datetime import UTC, datetime, timedelta

import jwt
from app.core.errors import AppError
from app.db.memory import MemoryStore
from app.main import create_app
from app.services.guest import GuestService
from app.services.importer import apply_bundle, content_root, load_bundle
from app.services.learning import LearningService
from app.tests.test_learning import _course, _settings
from fastapi.testclient import TestClient

VOWEL_PREVIEW_SLUGS = [
    "ls-sk-vowels-a-i-1",
    "ls-sk-vowels-a-i-2",
    "ls-sk-vowels-u-au-1",
    "ls-sk-vowels-u-au-2",
    "ls-sk-vowels-u-au-3",
]
VOWEL_LOCKED_SLUG = "ls-sk-r-and-marks-1"


def _extra_lessons(store: MemoryStore, skill_id: str, count: int) -> list[dict]:
    rows = []
    for index in range(count):
        lesson = store.upsert_lesson(
            {
                "skill_id": skill_id,
                "slug": f"ls-extra-{index}",
                "title": f"Extra {index}",
                "sort_order": 10 + index,
                "lesson_kind": "teach",
                "heart_mode": "infinite",
                "is_published": True,
            }
        )
        rows.append(lesson)
    return rows


def _token(user_id: str) -> dict:
    token = jwt.encode(
        {"sub": user_id, "aud": "authenticated", "exp": datetime.now(UTC) + timedelta(hours=1)},
        "test-secret",
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


def test_guest_preview_is_limited_to_first_lessons():
    store = MemoryStore()
    ids = _course(store)
    service = GuestService(LearningService(store, _settings()), limit=1)
    preview = service.preview("sa-en")
    assert preview["lesson_ids"] == [ids["lesson"]["id"]]
    lesson = service.lesson("sa-en", ids["lesson"]["id"])
    assert lesson["exercises"][0]["id"] == ids["exercise"]["id"]
    # The answer key never leaves the server.
    assert "correct_option_id" not in lesson["exercises"][0]["payload"]
    try:
        service.lesson("sa-en", ids["standard"]["id"])
    except Exception as exc:  # AppError
        assert getattr(exc, "code", "") == "guest_locked"
    else:
        raise AssertionError("lesson beyond the preview should be locked")


def test_guest_grade_is_stateless():
    store = MemoryStore()
    ids = _course(store)
    before = {name: len(rows) for name, rows in vars(store).items() if isinstance(rows, (dict, list))}
    service = GuestService(LearningService(store, _settings()))
    right = service.grade("sa-en", ids["lesson"]["id"], ids["exercise"]["id"], {"option_id": "a"})
    wrong = service.grade("sa-en", ids["lesson"]["id"], ids["exercise"]["id"], {"option_id": "b"})
    assert right["correct"] is True and right["xp_awarded"] == 20
    assert wrong["correct"] is False and wrong["xp_awarded"] == 0
    after = {name: len(rows) for name, rows in vars(store).items() if isinstance(rows, (dict, list))}
    assert before == after


def test_guest_api_is_public_and_locked_beyond_preview():
    store = MemoryStore()
    ids = _course(store)
    extras = _extra_lessons(store, ids["second"]["id"], 4)
    client = TestClient(create_app(_settings(), store))
    preview = client.get("/api/v1/guest/courses/sa-en/preview")
    assert preview.status_code == 200
    lesson_ids = preview.json()["lesson_ids"]
    # lesson, standard, then the first three extras. The fourth extra is lesson 6.
    assert lesson_ids == [ids["lesson"]["id"], ids["standard"]["id"], extras[0]["id"], extras[1]["id"], extras[2]["id"]]
    for lesson_id in (extras[1]["id"], extras[2]["id"]):
        opened = client.get(f"/api/v1/guest/courses/sa-en/lessons/{lesson_id}")
        assert opened.status_code == 200
        assert all("correct_option_id" not in exercise["payload"] for exercise in opened.json()["exercises"])
    locked = client.get(f"/api/v1/guest/courses/sa-en/lessons/{extras[3]['id']}")
    assert locked.status_code == 403 and locked.json()["code"] == "guest_locked"
    graded = client.post(
        "/api/v1/guest/grade",
        json={"course_slug": "sa-en", "lesson_id": ids["lesson"]["id"], "exercise_id": ids["exercise"]["id"], "submitted": {"option_id": "a"}},
    )
    assert graded.status_code == 200 and graded.json()["correct"] is True
    # Authenticated lesson endpoints stay protected.
    assert client.post(f"/api/v1/lessons/{ids['lesson']['id']}/start").status_code == 401
    assert client.post("/api/v1/me/import-guest-progress", json={"completed_lesson_ids": []}).status_code == 401


def test_import_guest_progress_credits_preview_lessons_once():
    store = MemoryStore()
    user = store.add_user("user-1", "Asha")
    ids = _course(store)
    extras = _extra_lessons(store, ids["second"]["id"], 4)
    client = TestClient(create_app(_settings(), store))
    headers = _token(user["id"])
    body = {"course_slug": "sa-en", "completed_lesson_ids": [ids["lesson"]["id"], extras[-1]["id"], "not-a-lesson"]}
    first = client.post("/api/v1/me/import-guest-progress", headers=headers, json=body)
    assert first.status_code == 200
    assert first.json()["imported_lesson_ids"] == [ids["lesson"]["id"]]
    assert first.json()["xp_awarded"] == 20
    again = client.post("/api/v1/me/import-guest-progress", headers=headers, json=body)
    assert again.json()["imported_lesson_ids"] == [] and again.json()["xp_awarded"] == 0
    reasons = [event["reason"] for event in store.xp_events if event["user_id"] == user["id"]]
    assert reasons == ["guest_import"]
    assert store.get_wallet(user["id"])["gems"] == 0
    me = client.get("/api/v1/me", headers=headers).json()
    assert me["enrolled_course_slugs"] == ["sa-en"]
    assert me["daily_xp"] == 20
    assert me["wallet"]["gems"] == 0
    assert me["achievements"] == []
    path = client.get("/api/v1/courses/sa-en", headers=headers).json()
    statuses = {lesson["id"]: lesson["status"] for unit in path["units"] for skill in unit["skills"] for lesson in skill["lessons"]}
    assert statuses[ids["lesson"]["id"]] == "completed"
    assert statuses[extras[-1]["id"]] != "completed"
    # Finishing every lesson of the first skill unlocks the second.
    second = next(skill for unit in path["units"] for skill in unit["skills"] if skill["id"] == ids["second"]["id"])
    assert second["unlocked"] is True


def test_vowel_unit_preview_plays_lessons_four_and_five_and_locks_six():
    store = MemoryStore()
    apply_bundle(store, load_bundle(content_root()))
    service = GuestService(LearningService(store, _settings()))
    preview = service.preview("sa-en")
    assert [row["slug"] for row in preview["lessons"]] == VOWEL_PREVIEW_SLUGS
    assert [row["title"] for row in preview["lessons"]] == ["अ आ", "इ ई", "उ ऊ", "ए ऐ", "ओ औ"]
    client = TestClient(create_app(_settings(), store))
    for slug in VOWEL_PREVIEW_SLUGS[3:]:
        lesson = next(row for row in preview["lessons"] if row["slug"] == slug)
        opened = client.get(f"/api/v1/guest/courses/sa-en/lessons/{lesson['id']}")
        assert opened.status_code == 200
        body = opened.json()
        assert body["exercises"]
        assert all("correct_option_id" not in (exercise.get("payload") or {}) for exercise in body["exercises"])
        stored = service._exercises(lesson["id"])[0]
        graded = client.post(
            "/api/v1/guest/grade",
            json={
                "course_slug": "sa-en",
                "lesson_id": lesson["id"],
                "exercise_id": stored["id"],
                "submitted": {"option_id": stored["payload"]["correct_option_id"]},
            },
        )
        assert graded.status_code == 200
        assert graded.json()["correct"] is True
        assert graded.json()["xp_awarded"] == int(stored.get("xp") or 10)
    locked = store.get_lesson_by_slug(VOWEL_LOCKED_SLUG)
    assert locked["title"] == "ऋ अं"
    try:
        service.lesson("sa-en", locked["id"])
    except AppError as exc:
        assert exc.code == "guest_locked"
    else:
        raise AssertionError("the sixth vowel lesson should be locked")
    denied = client.get(f"/api/v1/guest/courses/sa-en/lessons/{locked['id']}")
    assert denied.status_code == 403 and denied.json()["code"] == "guest_locked"
