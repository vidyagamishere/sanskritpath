import httpx

def _rest(supabase_url: str, anon_key: str, path: str, token: str | None = None):
    headers = {
        "apikey": anon_key,
        "Authorization": f"Bearer {token or anon_key}",
        "Accept": "application/json",
    }
    return httpx.get(f"{supabase_url}/rest/v1/{path}", headers=headers, timeout=30.0)

def test_anon_can_read_published_courses(supabase_url: str, anon_key: str):
    r = _rest(supabase_url, anon_key, "courses?select=slug,title,is_published&is_published=eq.true")
    assert r.status_code == 200
    rows = r.json()
    slugs = {row.get("slug") for row in rows}
    assert "sa-en" in slugs

def test_anon_cannot_read_unpublished_courses(supabase_url: str, anon_key: str):
    r = _rest(supabase_url, anon_key, "courses?select=slug,is_published&is_published=eq.false")
    assert r.status_code in (200, 401, 403)
    if r.status_code == 200:
        assert r.json() == []

def test_anon_cannot_read_other_profiles(supabase_url: str, anon_key: str, test_user: dict):
    r = _rest(supabase_url, anon_key, "profiles?select=id")
    assert r.status_code in (200, 401, 403)
    if r.status_code == 200:
        count = len(r.json())
        assert count == 0, f"anon role can read {count} profile row(s); RLS should hide other users' profiles"
    # With the test user's JWT, only their own row should be visible
    mine = _rest(supabase_url, anon_key, "profiles?select=id", token=test_user["access_token"])
    assert mine.status_code == 200
    ids = {row.get("id") for row in mine.json()}
    assert ids <= {test_user["id"]}
