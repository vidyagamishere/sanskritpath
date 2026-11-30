import re
import httpx

def _index_and_scripts(frontend_url: str):
    client = httpx.Client(timeout=30.0, follow_redirects=True)
    index = client.get(frontend_url + "/")
    assert index.status_code == 200
    html = index.text
    scripts = re.findall(r'src="(/assets/[^"]+\.js)"', html)
    bundles = []
    for src in scripts:
        r = client.get(frontend_url + src)
        assert r.status_code == 200
        bundles.append(r.text)
    # also modulepreload
    for src in re.findall(r'href="(/assets/[^"]+\.js)"', html):
        r = client.get(frontend_url + src)
        if r.status_code == 200:
            bundles.append(r.text)
    return html, "\n".join(bundles)

def test_index_loads_with_title(frontend_url: str):
    html, _ = _index_and_scripts(frontend_url)
    assert "<title>SanskritPath</title>" in html

def test_learn_spa_rewrite(frontend_url: str):
    r = httpx.get(frontend_url + "/learn", timeout=30.0, follow_redirects=True)
    assert r.status_code == 200
    assert "<title>SanskritPath</title>" in r.text

def test_bundle_contains_supabase_and_api_urls(frontend_url: str):
    _, js = _index_and_scripts(frontend_url)
    assert "nyxqdpixfphplenuizyb.supabase.co" in js
    assert "backend-production-6cf92d1a.up.railway.app" in js

def test_bundle_has_publishable_key_prefix_only(frontend_url: str):
    _, js = _index_and_scripts(frontend_url)
    assert "sb_publishable_" in js

def test_bundle_has_no_service_role_secret(frontend_url: str):
    import re
    _, js = _index_and_scripts(frontend_url)
    # supabase-js contains a prefix detector: startsWith("sb_secret_"). That is not a leak.
    # Fail only if a real secret-key *value* appears.
    assert re.search(r"sb_secret_[A-Za-z0-9_-]{20,}", js) is None

def test_production_has_auth_callback_route(frontend_url: str):
    """Fails on current production until the confirmation-redirect fix is deployed."""
    _, js = _index_and_scripts(frontend_url)
    if "/auth/callback" not in js:
        raise AssertionError(
            "Production bundle has no /auth/callback handler. Confirmation emails "
            "redirect to the site root with #access_token in the hash, and the landing "
            "page never starts a session."
        )
