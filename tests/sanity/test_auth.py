import httpx
from helpers import first_unlocked_lesson

def test_signed_in_profile_has_hearts_and_xp(api_client: httpx.Client, test_user: dict):
    assert test_user.get("access_token"), "throwaway user did not receive a JWT"
    r = api_client.get("/api/v1/me", headers={"Authorization": f"Bearer {test_user['access_token']}"})
    assert r.status_code == 200
    body = r.json()
    assert "profile" in body
    wallet = body.get("wallet") or {}
    assert "hearts" in wallet
    assert "daily_xp" in body
    assert "daily_goal_xp" in body

def test_progress_and_course_path(api_client: httpx.Client, test_user: dict):
    headers = {"Authorization": f"Bearer {test_user['access_token']}"}
    progress = api_client.get("/api/v1/progress", headers=headers, params={"course_slug": "sa-en"})
    assert progress.status_code == 200
    path = api_client.get("/api/v1/courses/sa-en", headers=headers)
    assert path.status_code == 200
    assert (path.json().get("units") or []), "authenticated course path should include units"

def test_start_lesson_and_submit_attempt(api_client: httpx.Client, test_user: dict):
    headers = {"Authorization": f"Bearer {test_user['access_token']}"}
    path = api_client.get("/api/v1/courses/sa-en", headers=headers)
    assert path.status_code == 200
    lesson = first_unlocked_lesson(path.json())
    assert lesson, "no lesson id available to start"
    started = api_client.post(f"/api/v1/lessons/{lesson['id']}/start", headers=headers)
    assert started.status_code == 200
    body = started.json()
    session_id = body.get("session_id")
    exercises = body.get("exercises") or []
    assert session_id
    assert exercises
    exercise = exercises[0]
    attempt = api_client.post(
        "/api/v1/attempts",
        headers=headers,
        json={"session_id": session_id, "exercise_id": exercise["id"], "submitted": {"option_id": "a"}},
    )
    assert attempt.status_code == 200
    grade = attempt.json()
    assert "correct" in grade
    assert "xp_awarded" in grade
    assert "hearts_remaining" in grade or "hearts_infinite" in grade
    api_client.post(f"/api/v1/sessions/{session_id}/abandon", headers=headers)
