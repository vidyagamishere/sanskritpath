"""Regression tests for intermittent 500s caused by the shared Supabase HTTP/2 connection.

Production logs (2026-12-06 and 2026-12-09) show GET /api/v1/courses/sa-en and
GET /api/v1/me failing with httpx.RemoteProtocolError (HTTP/2 ConnectionTerminated),
httpx.LocalProtocolError and h2 KeyError. The 500 had no CORS header, so browsers
reported it as a CORS failure.
"""

import httpx
from app.core.config import Settings
from app.db.supabase_store import build_supabase_store
from app.main import create_app
from fastapi.testclient import TestClient

ORIGIN = "https://sanskritpath.vercel.app"


def _settings() -> Settings:
    return Settings(cors_origins=ORIGIN, supabase_url="https://example.supabase.co", supabase_service_role_key="sb_secret_dummy")


def _http2_enabled(client: httpx.Client) -> bool | None:
    pool = getattr(getattr(client, "_transport", None), "_pool", None)
    return getattr(pool, "_http2", None)


def test_supabase_clients_use_http1_so_threads_can_share_them():
    store = build_supabase_store(_settings())
    for name in ("postgrest", "storage"):
        session = getattr(store.sb, name).session
        assert isinstance(session, httpx.Client)
        assert _http2_enabled(session) is False, f"{name} client still negotiates HTTP/2"


def _app_with_failing_route(exc: Exception):
    app = create_app(_settings())

    @app.get("/__upstream_boom")
    def boom():
        raise exc

    return app


def test_upstream_transport_error_is_503_with_cors_header():
    app = _app_with_failing_route(httpx.RemoteProtocolError("<ConnectionTerminated error_code:1>"))
    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/__upstream_boom", headers={"Origin": ORIGIN})
    assert response.status_code == 503
    assert response.json()["code"] == "upstream_unavailable"
    assert response.headers.get("access-control-allow-origin") == ORIGIN
    assert response.headers.get("retry-after") == "1"


def test_unexpected_errors_are_not_masked_as_503():
    app = _app_with_failing_route(ValueError("bug"))
    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/__upstream_boom", headers={"Origin": ORIGIN})
    assert response.status_code == 500


def test_normal_responses_still_carry_cors_header():
    client = TestClient(create_app(_settings()))
    response = client.get("/health", headers={"Origin": ORIGIN})
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == ORIGIN


def test_h2_keyerror_caused_by_connection_terminated_is_503_with_cors_header():
    cause = httpx.RemoteProtocolError("<ConnectionTerminated error_code:1, last_stream_id:1011>")
    exc = KeyError(1011)
    exc.__cause__ = cause
    app = _app_with_failing_route(exc)
    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/__upstream_boom", headers={"Origin": ORIGIN})
    assert response.status_code == 503
    assert response.json()["code"] == "upstream_unavailable"
    assert response.headers.get("access-control-allow-origin") == ORIGIN
