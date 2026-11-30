import httpx

def test_health_ok(api_client: httpx.Client):
    r = api_client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body.get("status") == "ok"

def test_ready_ok(api_client: httpx.Client):
    r = api_client.get("/ready")
    assert r.status_code == 200
    assert r.json().get("status") == "ready"

def test_courses_include_sa_en(api_client: httpx.Client):
    r = api_client.get("/api/v1/courses")
    assert r.status_code == 200
    slugs = {row.get("slug") for row in r.json()}
    assert "sa-en" in slugs

def test_course_path_has_units_and_lessons(api_client: httpx.Client):
    r = api_client.get("/api/v1/courses/sa-en")
    assert r.status_code == 200
    body = r.json()
    assert body.get("course", {}).get("slug") == "sa-en"
    units = body.get("units") or []
    assert units, "expected at least one unit"
    lessons = [lesson for unit in units for skill in unit.get("skills") or [] for lesson in skill.get("lessons") or []]
    assert lessons, "expected lessons under skills"

def test_cors_preflight_from_vercel(api_url: str):
    r = httpx.options(
        f"{api_url}/api/v1/courses",
        headers={
            "Origin": "https://sanskritpath.vercel.app",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
        timeout=30.0,
    )
    assert r.status_code in (200, 204)
    assert r.headers.get("access-control-allow-origin") == "https://sanskritpath.vercel.app"

def test_unauthenticated_me_is_401(api_client: httpx.Client):
    r = api_client.get("/api/v1/me")
    assert r.status_code == 401

def test_unauthenticated_progress_is_401(api_client: httpx.Client):
    r = api_client.get("/api/v1/progress")
    assert r.status_code == 401

def test_unauthenticated_start_lesson_is_401(api_client: httpx.Client):
    r = api_client.post("/api/v1/lessons/not-a-real-lesson/start")
    assert r.status_code == 401
