from __future__ import annotations

import os
import secrets
import time
from pathlib import Path

import httpx
import pytest

from helpers import (
    DEFAULT_API_URL,
    DEFAULT_FRONTEND_URL,
    DEFAULT_SUPABASE_URL,
    env_url,
    reports_dir,
)

@pytest.fixture(scope="session")
def frontend_url() -> str:
    return env_url("FRONTEND_URL", DEFAULT_FRONTEND_URL)

@pytest.fixture(scope="session")
def api_url() -> str:
    return env_url("API_URL", DEFAULT_API_URL)

@pytest.fixture(scope="session")
def supabase_url() -> str:
    return env_url("SUPABASE_URL", DEFAULT_SUPABASE_URL)

@pytest.fixture(scope="session")
def anon_key() -> str:
    key = os.environ.get("SUPABASE_ANON_KEY", "").strip()
    if not key:
        pytest.skip("SUPABASE_ANON_KEY is not set")
    return key

@pytest.fixture(scope="session")
def service_key() -> str:
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not key:
        pytest.skip("SUPABASE_SERVICE_ROLE_KEY is not set")
    return key

@pytest.fixture(scope="session")
def api_client(api_url: str) -> httpx.Client:
    with httpx.Client(base_url=api_url, timeout=30.0, follow_redirects=True) as client:
        yield client

@pytest.fixture(scope="session")
def report_dir() -> Path:
    return reports_dir()

@pytest.fixture(scope="session")
def test_user(supabase_url: str, service_key: str, anon_key: str, api_url: str):
    """Create a confirmed throwaway user, yield credentials, always delete."""
    email = f"sanity-{int(time.time())}@example.com"
    password = "Sp-" + secrets.token_urlsafe(12) + "9a"
    headers = {
        "Authorization": f"Bearer {service_key}",
        "apikey": service_key,
        "Content-Type": "application/json",
    }
    user_id = None
    access_token = None
    with httpx.Client(timeout=30.0) as client:
        created = client.post(
            f"{supabase_url}/auth/v1/admin/users",
            headers=headers,
            json={"email": email, "password": password, "email_confirm": True},
        )
        if created.status_code not in (200, 201):
            pytest.fail("Could not create throwaway test user (admin API status is not 2xx)")
        user_id = created.json()["id"]
        signed = client.post(
            f"{supabase_url}/auth/v1/token?grant_type=password",
            headers={"apikey": anon_key, "Content-Type": "application/json"},
            json={"email": email, "password": password},
        )
        if signed.status_code != 200:
            # still delete in finally
            pass
        else:
            access_token = signed.json().get("access_token")
        # Ensure a profile exists and enroll so UI tests can reach /learn
        if access_token:
            api = httpx.Client(base_url=api_url, timeout=30.0, headers={"Authorization": f"Bearer {access_token}"})
            api.get("/api/v1/me")
            api.post("/api/v1/me/enroll", json={"course_slug": "sa-en"})
            api.close()
        bag = {
            "id": user_id,
            "email": email,
            "password": password,
            "access_token": access_token,
            "deleted": False,
        }
        try:
            yield bag
        finally:
            if user_id:
                deleted = client.delete(f"{supabase_url}/auth/v1/admin/users/{user_id}", headers=headers)
                bag["deleted"] = deleted.status_code in (200, 204)
                Path(reports_dir() / "teardown.json").write_text(
                    '{"test_user_deleted": %s}\n' % ("true" if bag["deleted"] else "false")
                )
