"""Pluggable TTS. Audio is cached in the Supabase Storage audio bucket.

Bodhan Indic-Speak is the default provider. It reads Sanskrit (`lang` `sa`) with
the voices Bharati (female) and Aryaman (male). The speech endpoint returns
PCM16 WAV at 24 kHz; this module converts that to MP3 before upload.

The Indic-Speak request body has `model`, `input`, `voice`, and `instructions`.
There is no rate or speed field (https://console.bodhan.ai/api-docs/). Slow
replay uses the player's `playbackRate` of 0.75 on the cached MP3.

Google Cloud TTS and Azure Speech stay available. Their public catalogs only
have Hindi (`hi-IN`) voices, so a Sanskrit language code is rewritten to the
voice locale. `TTS_PROVIDER=none` leaves speaking to the browser (Web Speech,
`hi-IN`).
"""

from __future__ import annotations

import base64
import io
import json
import logging
import shutil
import time
import wave
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)

BODHAN_SPEECH_URL = "https://api.bodhan.ai/v1/audio/speech"
BODHAN_MODEL = "indic-speak"
BODHAN_VOICES = {"bharati": "Bharati", "aryaman": "Aryaman"}
BODHAN_RUPEES_PER_10K_CHARS = 6
_RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}


@dataclass
class VoiceChoice:
    provider: str
    language: str
    voice: str
    speaking_rate: float


class TTSError(Exception):
    def __init__(self, message: str, *, retryable: bool = False, retry_after: float | None = None):
        super().__init__(message)
        self.retryable = retryable
        self.retry_after = retry_after


def provider_name(settings: Settings) -> str:
    return (settings.tts_provider or "bodhan").strip().lower()


def resolve_voice(settings: Settings, *, slow: bool = False) -> VoiceChoice:
    provider = provider_name(settings)
    rate = settings.tts_slow_rate if slow else settings.tts_speaking_rate
    if provider == "bodhan":
        # speaking_rate is kept for the other providers. Bodhan does not accept it.
        return VoiceChoice(
            "bodhan",
            _bodhan_language(settings.tts_language or "sa"),
            _bodhan_voice(settings.tts_voice or "Bharati"),
            rate,
        )
    if provider == "google":
        voice = settings.tts_voice or "hi-IN-Wavenet-A"
        language = settings.tts_language or "hi-IN"
        voice_lang = "-".join(voice.split("-")[:2]) if voice.count("-") >= 2 else language
        # Google rejects a languageCode that does not belong to the voice.
        # Public voices that read Devanagari are Hindi.
        if settings.tts_language in {"", "sa", "sa-IN"} and not voice.lower().startswith("sa"):
            language = voice_lang or "hi-IN"
        elif settings.tts_language and voice_lang and not voice.startswith(settings.tts_language):
            language = voice_lang
        return VoiceChoice("google", language, voice, rate)
    if provider == "azure":
        voice = settings.tts_voice or "hi-IN-MadhurNeural"
        if settings.tts_language:
            language = settings.tts_language
        else:
            language = "-".join(voice.split("-")[:2]) if "-" in voice else "hi-IN"
        # SSML xml:lang must agree with the voice or Azure returns an empty result.
        voice_lang = "-".join(voice.split("-")[:2]) if "-" in voice else language
        if not voice.startswith(language):
            language = voice_lang
        return VoiceChoice("azure", language, voice, rate)
    return VoiceChoice(provider, "", "", rate)


def estimate_speech_cost(texts: list[str]) -> tuple[int, float]:
    """Character count and Bodhan cost at Rs 6 per 10,000 characters."""
    characters = sum(len(text) for text in texts)
    rupees = characters * BODHAN_RUPEES_PER_10K_CHARS / 10_000
    return characters, rupees


def synthesize(
    settings: Settings,
    text: str,
    *,
    slow: bool = False,
    client: httpx.Client | None = None,
    attempts: int = 5,
    sleeper: Callable[[float], None] = time.sleep,
    on_retry: Callable[[int, TTSError, float], None] | None = None,
) -> bytes:
    choice = resolve_voice(settings, slow=slow)
    if choice.provider == "none":
        raise TTSError("TTS_PROVIDER is none")
    if choice.provider == "bodhan":
        if not settings.bodhan_api_key:
            raise TTSError("BODHAN_API_KEY is empty")
    elif choice.provider in {"google", "azure"}:
        if not settings.tts_api_key:
            raise TTSError("TTS_API_KEY is empty")
    owns = client is None
    http = client or httpx.Client(timeout=60)
    try:
        total = max(1, attempts)
        last: TTSError | None = None
        for attempt in range(total):
            try:
                return _synthesize_once(http, settings, choice, text)
            except TTSError as exc:
                last = exc
                if not exc.retryable or attempt >= total - 1:
                    raise
                delay = _retry_delay(attempt, exc.retry_after)
                logger.warning("TTS retry %s in %.1fs: %s", attempt + 1, delay, exc)
                if on_retry:
                    on_retry(attempt + 1, exc, delay)
                sleeper(delay)
        raise last or TTSError("TTS failed")
    finally:
        if owns:
            http.close()


def ensure_audio(
    store,
    settings: Settings,
    *,
    audio_key: str,
    text: str,
    license_name: str = "tts-generated",
    attempts: int = 5,
    sleeper: Callable[[float], None] = time.sleep,
    on_retry: Callable[[int, TTSError, float], None] | None = None,
) -> str | None:
    """Return a cached URL, synthesizing and uploading MP3 on a miss.

    `TTS_PROVIDER=none` returns None so the client can use Web Speech.
    """
    existing = store.get_media(audio_key)
    if existing and existing.get("audio_url"):
        return existing["audio_url"]
    if provider_name(settings) == "none":
        return None
    audio = synthesize(settings, text, attempts=attempts, sleeper=sleeper, on_retry=on_retry)
    choice = resolve_voice(settings)
    path = f"tts/{audio_key}.mp3"
    url = store.upload_audio(settings.tts_audio_bucket, path, audio, "audio/mpeg")
    store.upsert_media(
        {
            "audio_key": audio_key,
            "bucket": settings.tts_audio_bucket,
            "path": path,
            "audio_url": url,
            "license": license_name,
            "source": f"tts:{choice.provider}:{choice.voice}",
        }
    )
    return url


def wav_to_mp3(wav_bytes: bytes) -> bytes:
    """Encode PCM WAV as MP3. Prefer ffmpeg via pydub; use lameenc otherwise."""
    if shutil.which("ffmpeg"):
        try:
            return _mp3_via_pydub(wav_bytes)
        except TTSError:
            raise
        except Exception as exc:
            logger.warning("ffmpeg MP3 encode failed (%s); trying lameenc", exc)
    return _mp3_via_lameenc(wav_bytes)


def _synthesize_once(http: httpx.Client, settings: Settings, choice: VoiceChoice, text: str) -> bytes:
    if choice.provider == "bodhan":
        return _bodhan(http, settings.bodhan_api_key, choice, text)
    if choice.provider == "google":
        return _google(http, settings.tts_api_key, choice, text)
    if choice.provider == "azure":
        if not settings.tts_azure_region:
            raise TTSError("TTS_AZURE_REGION is empty")
        return _azure(http, settings.tts_api_key, settings.tts_azure_region, choice, text)
    raise TTSError(f"Unknown TTS provider {choice.provider}")


def _bodhan(http: httpx.Client, api_key: str, choice: VoiceChoice, text: str) -> bytes:
    # No speed/rate key: the published Indic-Speak body does not accept one.
    body = {
        "model": BODHAN_MODEL,
        "input": text,
        "voice": choice.voice,
        "instructions": json.dumps({"lang": choice.language}, separators=(",", ":")),
    }
    response = _post(
        http,
        "Bodhan",
        BODHAN_SPEECH_URL,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=body,
    )
    _raise_for_status("Bodhan", response)
    return _mp3_from_bodhan(response)


def _google(http: httpx.Client, api_key: str, choice: VoiceChoice, text: str) -> bytes:
    response = _post(
        http,
        "Google",
        "https://texttospeech.googleapis.com/v1/text:synthesize",
        params={"key": api_key},
        json={
            "input": {"text": text},
            "voice": {"languageCode": choice.language, "name": choice.voice},
            "audioConfig": {"audioEncoding": "MP3", "speakingRate": choice.speaking_rate},
        },
    )
    _raise_for_status("Google", response)
    content = response.json().get("audioContent")
    if not content:
        raise TTSError("Google TTS returned no audio")
    return base64.b64decode(content)


def _azure(http: httpx.Client, api_key: str, region: str, choice: VoiceChoice, text: str) -> bytes:
    ssml = (
        "<speak version='1.0' xml:lang='{lang}'>"
        "<voice name='{voice}'><prosody rate='{rate}'>{text}</prosody></voice>"
        "</speak>"
    ).format(
        lang=_xml(choice.language),
        voice=_xml(choice.voice),
        rate=f"{choice.speaking_rate:.2f}",
        text=_xml(text),
    )
    response = _post(
        http,
        "Azure",
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        headers={
            "Ocp-Apim-Subscription-Key": api_key,
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": "audio-16khz-128kbitrate-mono-mp3",
        },
        content=ssml.encode("utf-8"),
    )
    _raise_for_status("Azure", response)
    if not response.content:
        raise TTSError("Azure TTS returned no audio", retryable=True)
    return response.content


def _post(http: httpx.Client, provider: str, url: str, **kwargs) -> httpx.Response:
    try:
        return http.post(url, **kwargs)
    except httpx.HTTPError as exc:
        raise TTSError(f"{provider} TTS network error: {exc}", retryable=True) from exc


def _raise_for_status(provider: str, response: httpx.Response) -> None:
    status = response.status_code
    if status < 400:
        return
    retryable = status in _RETRYABLE_STATUS
    raise TTSError(
        f"{provider} TTS {status}: {_error_detail(response)}",
        retryable=retryable,
        retry_after=_retry_after_header(response) if retryable else None,
    )


def _mp3_from_bodhan(response: httpx.Response) -> bytes:
    body = response.content or b""
    if not body:
        raise TTSError("Bodhan TTS returned no audio", retryable=True)
    header = ""
    headers = getattr(response, "headers", None) or {}
    raw = headers.get("content-type", "")
    if isinstance(raw, str):
        header = raw.lower()
    # Bodhan labels its WAV body `audio/mpeg`, so look at the bytes first.
    if body.startswith(b"RIFF"):
        return wav_to_mp3(body)
    if "mpeg" in header or "mp3" in header or _looks_like_mp3(body):
        return body
    return wav_to_mp3(body)


def _looks_like_mp3(body: bytes) -> bool:
    if body.startswith(b"ID3"):
        return True
    return len(body) > 1 and body[0] == 0xFF and (body[1] & 0xE0) == 0xE0


def _mp3_via_pydub(wav_bytes: bytes) -> bytes:
    from pydub import AudioSegment

    audio = AudioSegment.from_file(io.BytesIO(wav_bytes), format="wav")
    buf = io.BytesIO()
    audio.export(buf, format="mp3", bitrate="128k")
    data = buf.getvalue()
    if not data:
        raise TTSError("ffmpeg produced empty MP3")
    return data


def _mp3_via_lameenc(wav_bytes: bytes) -> bytes:
    try:
        import lameenc
    except ImportError as exc:
        raise TTSError("Neither ffmpeg nor lameenc is available to encode MP3") from exc
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as handle:
            channels = handle.getnchannels()
            sample_rate = handle.getframerate()
            width = handle.getsampwidth()
            pcm = handle.readframes(handle.getnframes())
    except wave.Error as exc:
        raise TTSError(f"Bodhan did not return a WAV file: {exc}") from exc
    if width != 2:
        raise TTSError(f"Bodhan WAV is {width * 8}-bit; expected 16-bit PCM")
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(128)
    encoder.set_in_sample_rate(sample_rate)
    encoder.set_channels(channels)
    encoder.set_quality(2)
    data = encoder.encode(pcm) + encoder.flush()
    if not data:
        raise TTSError("lameenc produced empty MP3")
    return bytes(data)


def _bodhan_voice(name: str) -> str:
    canonical = BODHAN_VOICES.get(name.strip().lower())
    if not canonical:
        raise TTSError("TTS_VOICE must be Bharati or Aryaman for Bodhan Indic-Speak")
    return canonical


def _bodhan_language(language: str) -> str:
    value = (language or "sa").strip().lower().replace("_", "-")
    if value in {"", "sa", "sa-in"}:
        return "sa"
    if "-" in value:
        primary = value.split("-", 1)[0]
        if primary:
            return primary
    return value


def _retry_delay(attempt: int, retry_after: float | None) -> float:
    if retry_after is not None and retry_after >= 0:
        return min(retry_after, 60.0)
    return float(min(2**attempt, 32))


def _retry_after_header(response: httpx.Response) -> float | None:
    headers = getattr(response, "headers", None) or {}
    raw = headers.get("retry-after")
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _error_detail(response: httpx.Response) -> str:
    try:
        text = response.text
    except Exception:
        text = ""
    text = " ".join((text or "").split())
    return text[:180] or "no response body"


def _xml(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&apos;").replace('"', "&quot;")
