"""Pluggable TTS. Audio is cached in Supabase Storage under the audio bucket.

Google Cloud TTS speaks Devanagari with hi-IN voices. A Sanskrit (`sa` / `sa-IN`)
language code is sent through only when TTS_LANGUAGE asks for it and the voice
name matches that language. Azure accepts TTS_LANGUAGE=sa-IN the same way.
Neither vendor publishes a Sanskrit neural voice in the public catalog today;
hi-IN voices are the working default and the browser falls back to hi-IN too.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass

import httpx

from app.core.config import Settings


@dataclass
class VoiceChoice:
    provider: str
    language: str
    voice: str
    speaking_rate: float


def resolve_voice(settings: Settings, *, slow: bool = False) -> VoiceChoice:
    provider = (settings.tts_provider or "none").lower()
    rate = settings.tts_slow_rate if slow else settings.tts_speaking_rate
    if provider == "google":
        voice = settings.tts_voice or "hi-IN-Wavenet-A"
        language = settings.tts_language or "hi-IN"
        voice_lang = "-".join(voice.split("-")[:2]) if voice.count("-") >= 2 else language
        # Google rejects a languageCode that does not belong to the voice.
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
    return VoiceChoice("none", "", "", rate)


class TTSError(Exception):
    pass


def synthesize(settings: Settings, text: str, *, slow: bool = False, client: httpx.Client | None = None) -> bytes:
    choice = resolve_voice(settings, slow=slow)
    if choice.provider == "none":
        raise TTSError("TTS_PROVIDER is none")
    if not settings.tts_api_key:
        raise TTSError("TTS_API_KEY is empty")
    owns = client is None
    http = client or httpx.Client(timeout=30)
    try:
        if choice.provider == "google":
            return _google(http, settings.tts_api_key, choice, text)
        if choice.provider == "azure":
            if not settings.tts_azure_region:
                raise TTSError("TTS_AZURE_REGION is empty")
            return _azure(http, settings.tts_api_key, settings.tts_azure_region, choice, text)
        raise TTSError(f"Unknown TTS provider {choice.provider}")
    finally:
        if owns:
            http.close()


def _google(http: httpx.Client, api_key: str, choice: VoiceChoice, text: str) -> bytes:
    response = http.post(
        "https://texttospeech.googleapis.com/v1/text:synthesize",
        params={"key": api_key},
        json={
            "input": {"text": text},
            "voice": {"languageCode": choice.language, "name": choice.voice},
            "audioConfig": {"audioEncoding": "MP3", "speakingRate": choice.speaking_rate},
        },
    )
    if response.status_code >= 400:
        raise TTSError(f"Google TTS {response.status_code}")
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
    response = http.post(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        headers={
            "Ocp-Apim-Subscription-Key": api_key,
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": "audio-16khz-128kbitrate-mono-mp3",
        },
        content=ssml.encode("utf-8"),
    )
    if response.status_code >= 400:
        raise TTSError(f"Azure TTS {response.status_code}")
    if not response.content:
        raise TTSError("Azure TTS returned no audio")
    return response.content


def _xml(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("'", "&apos;")
        .replace('"', "&quot;")
    )


def ensure_audio(store, settings: Settings, *, audio_key: str, text: str, license_name: str = "tts-generated") -> str | None:
    """Return a cached URL, synthesizing and uploading on a miss.

    `TTS_PROVIDER=none` returns None so the client can use Web Speech.
    """
    existing = store.get_media(audio_key)
    if existing and existing.get("audio_url"):
        return existing["audio_url"]
    if (settings.tts_provider or "none").lower() == "none":
        return None
    audio = synthesize(settings, text)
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
