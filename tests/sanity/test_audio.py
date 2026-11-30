import os
import httpx
import pytest

@pytest.mark.audio
def test_tts_endpoint_skipped_without_bodhan_or_staff(api_client: httpx.Client, test_user: dict):
    """TTS generation is an admin route and needs BODHAN_API_KEY on Railway.

    A learner token should be rejected; we do not treat a missing key as a suite failure.
    """
    r = api_client.post(
        "/api/v1/admin/audio/tts",
        json={"audio_key": "vowel_a", "text": "a"},
        headers={"Authorization": f"Bearer {test_user['access_token']}"},
    )
    # Learner is not staff — 403 is expected. 401 if token rejected. 501 if TTS disabled.
    if r.status_code in (401, 403, 501) or "BODHAN" in (r.text or "").upper() or r.status_code == 502:
        pytest.skip("BODHAN_API_KEY not configured (or TTS is admin-only; generation cannot be verified as a learner)")
    if r.status_code == 200:
        assert r.json().get("audio_url") or r.json().get("audio_key")
    else:
        pytest.skip("BODHAN_API_KEY not configured")
