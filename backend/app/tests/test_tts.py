"""Bodhan Indic-Speak, with the HTTP call mocked."""

from __future__ import annotations

import importlib.util
import io
import wave
from pathlib import Path

import httpx
import pytest
from app.core.config import Settings
from app.db.memory import MemoryStore
from app.services.tts import (
    TTSError,
    ensure_audio,
    estimate_speech_cost,
    resolve_voice,
    synthesize,
    wav_to_mp3,
)

CONTENT = Path(__file__).resolve().parents[3] / "content"


def _wav(frames: int = 2400) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(24000)
        handle.writeframes(b"\x00\x01" * frames)
    return buffer.getvalue()


def _mp3ish(data: bytes) -> bool:
    return data.startswith(b"ID3") or (len(data) > 1 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0)


class Response:
    def __init__(self, status: int, content: bytes = b"", headers: dict | None = None, text: str = "", payload: dict | None = None):
        self.status_code = status
        self.content = content
        self.headers = headers or {}
        self.text = text
        self._payload = payload or {}

    def json(self):
        return self._payload


class Client:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append({"url": url, **kwargs})
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    def close(self):
        pass


def _bodhan(**overrides) -> Settings:
    values = {"tts_provider": "bodhan", "bodhan_api_key": "test-key", "tts_language": "sa", "tts_voice": "Bharati"}
    values.update(overrides)
    return Settings(**values)


def _script():
    path = Path(__file__).resolve().parents[2] / "scripts" / "pregenerate_audio.py"
    spec = importlib.util.spec_from_file_location("pregenerate_audio", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_bodhan_is_the_default_sanskrit_voice():
    choice = resolve_voice(Settings())
    assert choice.provider == "bodhan"
    assert choice.voice == "Bharati"
    assert choice.language == "sa"
    male = resolve_voice(Settings(tts_voice="aryaman", tts_language="sa-IN"))
    assert male.voice == "Aryaman"
    assert male.language == "sa"


def test_google_and_azure_keep_hindi_voices_when_language_is_sanskrit():
    google = resolve_voice(Settings(tts_provider="google", tts_language="sa"))
    assert google.language == "hi-IN"
    assert google.voice == "hi-IN-Wavenet-A"
    azure = resolve_voice(Settings(tts_provider="azure", tts_language="sa", tts_voice=""))
    assert azure.language == "hi-IN"
    assert azure.voice == "hi-IN-MadhurNeural"


def test_bodhan_request_converts_wav_and_has_no_speed():
    sleeps = []
    client = Client([Response(200, content=_wav(), headers={"content-type": "audio/wav"})])
    audio = synthesize(_bodhan(), "अ", slow=True, client=client, sleeper=sleeps.append)
    assert _mp3ish(audio)
    assert sleeps == []
    call = client.calls[0]
    assert call["url"] == "https://api.bodhan.ai/v1/audio/speech"
    assert call["headers"]["Authorization"] == "Bearer test-key"
    assert call["json"] == {
        "model": "indic-speak",
        "input": "अ",
        "voice": "Bharati",
        "instructions": '{"lang":"sa"}',
    }
    assert "speed" not in call["json"]
    assert "rate" not in call["json"]


def test_retry_and_cache_with_injected_client(monkeypatch):
    sleeps = []
    retries = []
    client = Client(
        [
            Response(503, text="unavailable", headers={"retry-after": "0.5"}),
            Response(200, content=_wav(), headers={"content-type": "audio/wav"}),
        ]
    )
    audio = synthesize(
        _bodhan(),
        "नमः",
        client=client,
        attempts=3,
        sleeper=sleeps.append,
        on_retry=lambda attempt, exc, delay: retries.append((attempt, delay, exc.retryable)),
    )
    assert _mp3ish(audio)
    assert sleeps == [0.5]
    assert retries == [(1, 0.5, True)]
    assert len(client.calls) == 2

    store = MemoryStore()
    cached_client = Client([Response(200, content=_wav(), headers={"content-type": "audio/wav"})])

    def _synthesize(settings, text, **kwargs):
        return synthesize(settings, text, client=cached_client, **kwargs)

    import app.services.tts as tts

    monkeypatch.setattr(tts, "synthesize", _synthesize)
    url = ensure_audio(store, _bodhan(), audio_key="vowel_a", text="अ", attempts=2, sleeper=sleeps.append)
    assert url == "memory://audio/tts/vowel_a.mp3"
    blob = store.blobs[("audio", "tts/vowel_a.mp3")]
    assert _mp3ish(blob)
    saved = store.get_media("vowel_a")
    assert saved["source"] == "tts:bodhan:Bharati"
    assert saved["license"] == "tts-generated"
    again = ensure_audio(store, _bodhan(), audio_key="vowel_a", text="अ")
    assert again == url
    assert len(cached_client.calls) == 1


def test_backoff_without_retry_after_and_terminal_client_error():
    sleeps = []
    client = Client(
        [
            Response(500, text="boom"),
            Response(200, content=b"ID3fake-mp3", headers={"content-type": "audio/mpeg"}),
        ]
    )
    audio = synthesize(_bodhan(), "आ", client=client, attempts=2, sleeper=sleeps.append)
    assert audio == b"ID3fake-mp3"
    assert sleeps == [1.0]

    denied = Client([Response(422, text="voice was not one of the values")])
    with pytest.raises(TTSError) as exc:
        synthesize(_bodhan(), "इ", client=denied, attempts=4, sleeper=sleeps.append)
    assert exc.value.retryable is False
    assert "422" in str(exc.value)
    assert len(denied.calls) == 1
    assert sleeps == [1.0]


def test_network_error_is_retried():
    sleeps = []
    client = Client([httpx.ConnectError("connection refused"), Response(200, content=_wav(), headers={"content-type": "audio/wav"})])
    audio = synthesize(_bodhan(), "ई", client=client, attempts=2, sleeper=sleeps.append)
    assert _mp3ish(audio)
    assert sleeps == [1.0]


def test_missing_key_unknown_voice_and_none_provider():
    with pytest.raises(TTSError, match="BODHAN_API_KEY"):
        synthesize(Settings(tts_provider="bodhan", bodhan_api_key=""), "अ", client=Client([]))
    with pytest.raises(TTSError, match="Bharati or Aryaman"):
        resolve_voice(Settings(tts_provider="bodhan", tts_voice="Kavya"))
    store = MemoryStore()
    assert ensure_audio(store, Settings(tts_provider="none"), audio_key="vowel_a", text="अ") is None
    assert store.blobs == {}


def test_wav_encoder_fallback(monkeypatch):
    encoded = wav_to_mp3(_wav())
    assert _mp3ish(encoded)
    with pytest.raises(TTSError):
        wav_to_mp3(b"not-a-wav")
    monkeypatch.setattr("app.services.tts.shutil.which", lambda _name: None)
    assert _mp3ish(wav_to_mp3(_wav()))
    with pytest.raises(TTSError):
        wav_to_mp3(b"not-a-wav")
    narrow = io.BytesIO()
    with wave.open(narrow, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(1)
        handle.setframerate(24000)
        handle.writeframes(b"\x80" * 200)
    with pytest.raises(TTSError, match="16-bit"):
        wav_to_mp3(narrow.getvalue())


def test_language_codes_and_provider_guards():
    hindi = resolve_voice(Settings(tts_provider="bodhan", tts_language="hi-IN", tts_voice="Bharati"))
    assert hindi.language == "hi"
    google = resolve_voice(Settings(tts_provider="google", tts_language="en-US", tts_voice="hi-IN-Wavenet-A"))
    assert google.language == "hi-IN"
    assert resolve_voice(Settings(tts_provider="other")).provider == "other"
    with pytest.raises(TTSError, match="Unknown TTS provider"):
        synthesize(Settings(tts_provider="other"), "अ", client=Client([]))
    with pytest.raises(TTSError, match="TTS_API_KEY"):
        synthesize(Settings(tts_provider="google", tts_api_key=""), "अ", client=Client([]))
    with pytest.raises(TTSError, match="TTS_AZURE_REGION"):
        synthesize(Settings(tts_provider="azure", tts_api_key="k", tts_azure_region="", tts_language="hi-IN"), "अ", client=Client([]))
    sleeps = []
    client = Client(
        [
            Response(200, content=b"", headers={"content-type": "audio/wav"}),
            Response(429, text="later", headers={"retry-after": "soon"}),
            Response(200, content=_wav(), headers={"content-type": "audio/wav"}),
        ]
    )
    audio = synthesize(_bodhan(), "उ", client=client, attempts=3, sleeper=sleeps.append)
    assert _mp3ish(audio)
    assert sleeps == [1.0, 2.0]


def test_cost_is_six_rupees_per_10k_characters():
    characters, rupees = estimate_speech_cost(["abcd"])
    assert characters == 4
    assert rupees == pytest.approx(4 * 6 / 10_000)


def test_pregenerate_reads_backend_env_file(tmp_path, monkeypatch):
    module = _script()
    env_file = tmp_path / "backend" / ".env"
    env_file.parent.mkdir()
    env_file.write_text("TTS_PROVIDER=azure\nTTS_VOICE=hi-IN-MadhurNeural\nTTS_LANGUAGE=hi-IN\n", encoding="utf-8")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.delenv("TTS_PROVIDER", raising=False)
    monkeypatch.delenv("TTS_VOICE", raising=False)
    monkeypatch.delenv("TTS_LANGUAGE", raising=False)
    settings = module._settings()
    assert settings.tts_provider == "azure"
    assert settings.tts_voice == "hi-IN-MadhurNeural"
    monkeypatch.setenv("TTS_PROVIDER", "bodhan")
    monkeypatch.setenv("TTS_VOICE", "Aryaman")
    overridden = module._settings()
    assert overridden.tts_provider == "bodhan"
    assert overridden.tts_voice == "Aryaman"


def test_dry_run_estimates_cost_without_calling_the_api(capsys, monkeypatch):
    monkeypatch.setenv("TTS_PROVIDER", "bodhan")
    monkeypatch.setenv("BODHAN_API_KEY", "")
    monkeypatch.setenv("TTS_VOICE", "Bharati")
    monkeypatch.setenv("TTS_LANGUAGE", "sa")
    module = _script()
    assert module.main(["--course", "sa-en", "--dry-run", "--content", str(CONTENT)]) == 0
    output = capsys.readouterr().out
    assert "provider: bodhan" in output
    assert "voice: Bharati" in output
    assert "language: sa" in output
    assert "clips: 120" in output
    assert "characters: 300" in output
    assert "Rs 0.18" in output
    assert "Rs 6 per 10,000 characters" in output
    assert "playbackRate 0.75" in output
    assert "BODHAN_API_KEY is empty" in output
    assert "vowel_a\t1\tअ" in output
    hindi = module.render_dry_run(Settings(tts_provider="google", tts_language="hi-IN"), [("k", "अ")])
    assert "only have Hindi voices" in hindi
    assert "characters: 1" in hindi


def test_pregenerate_requires_key_and_passes_retries(monkeypatch, capsys):
    monkeypatch.setenv("TTS_PROVIDER", "bodhan")
    monkeypatch.setenv("BODHAN_API_KEY", "")
    monkeypatch.setenv("TTS_VOICE", "Bharati")
    monkeypatch.setenv("TTS_LANGUAGE", "sa")
    module = _script()
    assert module.main(["--course", "sa-en", "--content", str(CONTENT)]) == 2
    assert "BODHAN_API_KEY" in capsys.readouterr().err

    monkeypatch.setenv("BODHAN_API_KEY", "test-key")
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-role")
    seen = []

    def fake_ensure(store, settings, **kwargs):
        seen.append(kwargs)
        return f"memory://audio/tts/{kwargs['audio_key']}.mp3"

    class Store:
        def __init__(self):
            self.units = []
            self.lexemes = []

        def list_script_units(self):
            return [{"audio_key": "vowel_a", "slug": "vowel-a"}]

        def upsert_script_unit(self, unit):
            self.units.append(dict(unit))

        def list_lexemes(self):
            return [{"audio_key": "vowel_aa", "slug": "aa"}]

        def upsert_lexeme(self, lexeme):
            self.lexemes.append(dict(lexeme))

    store = Store()
    monkeypatch.setattr(module, "ensure_audio", fake_ensure)
    monkeypatch.setattr("app.db.supabase_store.build_supabase_store", lambda _settings: store)
    assert module.main(["--course", "sa-en", "--content", str(CONTENT), "--retries", "2"]) == 0
    assert seen[0]["attempts"] == 2
    assert {call["audio_key"] for call in seen} >= {"vowel_a", "vowel_aa"}
    assert store.units[0]["audio_url"] == "memory://audio/tts/vowel_a.mp3"
    assert store.lexemes[0]["audio_url"] == "memory://audio/tts/vowel_aa.mp3"


def test_wav_body_labelled_mpeg_is_still_encoded():
    """Bodhan Indic-Speak answers `content-type: audio/mpeg` with a RIFF WAV body."""
    client = Client([Response(200, content=_wav(), headers={"content-type": "audio/mpeg"})])
    audio = synthesize(_bodhan(), "राम", client=client, attempts=1)
    assert _mp3ish(audio)
    assert not audio.startswith(b"RIFF")
