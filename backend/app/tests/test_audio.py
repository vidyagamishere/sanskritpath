import json

import app.services.audio as audio
import app.services.tts as tts
import yaml
from app.core.config import Settings
from app.db.memory import MemoryStore
from app.main import create_app
from app.services.importer import apply_bundle, content_root, load_bundle
from app.services.tts import TTSError
from app.tests.test_learning import _settings
from fastapi.testclient import TestClient


def _bodhan_settings() -> Settings:
    settings = _settings()
    settings.tts_provider = "bodhan"
    settings.bodhan_api_key = "test-key"
    settings.tts_voice = "bharati"
    return settings


def _client(settings: Settings, store: MemoryStore | None = None):
    store = store or MemoryStore()
    apply_bundle(store, load_bundle(content_root()))
    return TestClient(create_app(settings, store), follow_redirects=False), store


def _fake_synth(calls: list):
    def _synthesize(settings, text, **kwargs):
        calls.append(text)
        return b"ID3fake-mp3"

    return _synthesize


def test_registry_matches_content_audio_keys():
    doc = yaml.safe_load((content_root() / "courses/sa-en/audio_keys.yaml").read_text(encoding="utf-8"))
    expected = {row["audio_key"]: row["text_sa"] for row in doc["keys"]}
    bundled = json.loads((audio.DATA / "audio_texts_sa_en.json").read_text(encoding="utf-8"))["keys"]
    assert bundled == expected, "run the snippet in backend/README.md to refresh audio_texts_sa_en.json"


def test_key_miss_generates_once_then_redirects_to_cache(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(tts, "synthesize", _fake_synth(calls))
    client, store = _client(_bodhan_settings())
    first = client.get("/api/v1/audio", params={"key": "vowel_a"})
    assert first.status_code == 302
    assert first.headers["location"] == "memory://audio/tts/vowel_a.mp3"
    assert calls == ["अ"]
    assert store.get_media("vowel_a")["audio_url"] == "memory://audio/tts/vowel_a.mp3"
    unit = next(row for row in store.list_script_units() if row.get("audio_key") == "vowel_a")
    assert unit["audio_url"] == "memory://audio/tts/vowel_a.mp3"
    again = client.get("/api/v1/audio", params={"key": "vowel_a", "format": "json"})
    assert again.json() == {"audio_url": "memory://audio/tts/vowel_a.mp3"}
    assert calls == ["अ"]


def test_text_reuses_registry_key_and_hashes_new_text(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(tts, "synthesize", _fake_synth(calls))
    client, store = _client(_bodhan_settings())
    known = client.get("/api/v1/audio", params={"text": "राम"})
    assert known.headers["location"].endswith("tts/word_rama.mp3")
    fresh = client.get("/api/v1/audio", params={"text": "रामः  गच्छति"})
    key = audio.text_key("रामः गच्छति")
    assert fresh.headers["location"] == f"memory://audio/tts/{key}.mp3"
    assert calls == ["राम", "रामः गच्छति"]
    cached = client.get("/api/v1/audio", params={"key": key})
    assert cached.status_code == 302


def test_rejects_unknown_keys_and_non_devanagari_text(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(tts, "synthesize", _fake_synth(calls))
    client, _ = _client(_bodhan_settings())
    assert client.get("/api/v1/audio", params={"key": "not_a_key"}).status_code == 404
    assert client.get("/api/v1/audio", params={"key": "../etc"}).status_code == 404
    assert client.get("/api/v1/audio", params={"key": "t_0123456789abcdef"}).status_code == 404
    assert client.get("/api/v1/audio", params={"text": "hello"}).status_code == 422
    assert client.get("/api/v1/audio", params={"text": "क" * 61}).status_code == 422
    assert client.get("/api/v1/audio").status_code == 422
    assert calls == []


def test_disabled_provider_and_failures_tell_client_to_fall_back(monkeypatch):
    disabled = _settings()
    disabled.tts_provider = "none"
    client, _ = _client(disabled)
    off = client.get("/api/v1/audio", params={"key": "vowel_a"})
    assert off.status_code == 503
    assert off.json()["code"] == "tts_disabled"

    def _boom(settings, text, **kwargs):
        raise TTSError("Bodhan returned 429")

    monkeypatch.setattr(tts, "synthesize", _boom)
    client, store = _client(_bodhan_settings())
    failed = client.get("/api/v1/audio", params={"key": "vowel_a"})
    assert failed.status_code == 502
    assert failed.json()["code"] == "tts_failed"
    assert not store.get_media("vowel_a").get("audio_url")


def test_budget_and_rate_limit(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(tts, "synthesize", _fake_synth(calls))
    monkeypatch.setattr(audio, "NEW_CLIPS_PER_HOUR", 0)
    monkeypatch.setattr(audio, "_budget", [])
    client, _ = _client(_bodhan_settings())
    busy = client.get("/api/v1/audio", params={"key": "vowel_i"})
    assert busy.status_code == 503
    assert busy.json()["code"] == "tts_busy"
    client.app.state.audio_limiter.limit = 0
    assert client.get("/api/v1/audio", params={"key": "vowel_i"}).status_code == 429


def test_no_clip_text_is_a_bare_vowel_sign_or_mark():
    """Indic-Speak can return seconds of noise for a sign with no base letter."""
    import unicodedata

    carried = {"matra_aa", "matra_i", "matra_u", "matra_o", "matra_au", "mark_anusvara", "mark_candrabindu", "mark_virama"}
    for key in carried:
        text = audio.registry()[key]
        assert unicodedata.category(text[0]) not in {"Mn", "Mc"}, key
        assert text.startswith("क"), key
