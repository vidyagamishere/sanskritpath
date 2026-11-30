"""Learner-facing audio: cached clips, generated on demand.

`GET /api/v1/audio?key=vowel_a` or `?text=राम` redirects to the cached MP3 in
the public Supabase audio bucket. On a miss the clip is synthesized once
(Bodhan Indic-Speak by default), uploaded, recorded in media_assets, and
reused by every later request.

Abuse limits: registry keys are a closed list (the course's audio_keys), and
free text must be short Devanagari. New syntheses are capped per process per
hour, so a flood of unique strings cannot run up the TTS bill.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from functools import lru_cache
from pathlib import Path

from app.core.config import Settings
from app.core.errors import AppError
from app.services.tts import TTSError, ensure_audio, provider_name

DATA = Path(__file__).resolve().parents[1] / "data"
MAX_TEXT = 60
# Devanagari block, Vedic extensions, spaces, danda and common punctuation.
_DEVANAGARI_TEXT = re.compile(r"^[\u0900-\u097F\uA8E0-\uA8FF\u1CD0-\u1CFF\u200C\u200D ,.?!'\"-]+$")
_KEY = re.compile(r"^[a-z0-9_]{1,64}$")
NEW_CLIPS_PER_HOUR = 300

_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()
_budget: list[float] = []


@lru_cache
def registry() -> dict[str, str]:
    """audio_key -> Sanskrit text, bundled with the API (Railway deploys only backend/)."""
    keys: dict[str, str] = {}
    for path in sorted(DATA.glob("audio_texts_*.json")):
        keys.update(json.loads(path.read_text(encoding="utf-8"))["keys"])
    return keys


@lru_cache
def _text_index() -> dict[str, str]:
    return {text: key for key, text in registry().items()}


def text_key(text: str) -> str:
    return "t_" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def resolve(key: str | None, text: str | None) -> tuple[str, str]:
    """Return (audio_key, text_to_speak) or raise a 4xx AppError."""
    if key:
        key = key.strip()
        if not _KEY.match(key):
            raise AppError("Unknown audio", "unknown_audio", 404)
        if key in registry():
            return key, registry()[key]
        if key.startswith("t_"):
            return key, ""  # only served if already cached
        raise AppError("Unknown audio", "unknown_audio", 404)
    cleaned = " ".join((text or "").split())
    if not cleaned:
        raise AppError("Pass key or text", "invalid_audio", 422)
    if len(cleaned) > MAX_TEXT or not _DEVANAGARI_TEXT.match(cleaned):
        raise AppError("Audio text must be short Devanagari", "invalid_audio", 422)
    known = _text_index().get(cleaned)
    if known:
        return known, cleaned
    return text_key(cleaned), cleaned


def _lock_for(key: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


def _spend_budget() -> bool:
    now = time.monotonic()
    with _locks_guard:
        _budget[:] = [stamp for stamp in _budget if now - stamp < 3600]
        if len(_budget) >= NEW_CLIPS_PER_HOUR:
            return False
        _budget.append(now)
        return True


def audio_url(store, settings: Settings, key: str | None, text: str | None) -> str:
    audio_key, spoken = resolve(key, text)
    existing = store.get_media(audio_key)
    if existing and existing.get("audio_url"):
        return existing["audio_url"]
    if not spoken:
        raise AppError("Unknown audio", "unknown_audio", 404)
    if provider_name(settings) == "none":
        raise AppError("Server audio is off; use the browser voice", "tts_disabled", 503)
    with _lock_for(audio_key):
        existing = store.get_media(audio_key)
        if existing and existing.get("audio_url"):
            return existing["audio_url"]
        if not _spend_budget():
            raise AppError("Audio is busy, try again later", "tts_busy", 503)
        try:
            url = ensure_audio(store, settings, audio_key=audio_key, text=spoken, attempts=2)
        except TTSError as exc:
            raise AppError(f"Audio could not be generated: {exc}", "tts_failed", 502) from exc
    if not url:
        raise AppError("Server audio is off; use the browser voice", "tts_disabled", 503)
    attach_audio_url(store, audio_key, url)
    return url


def attach_audio_url(store, audio_key: str, url: str | None) -> None:
    """Copy a clip URL onto script units and lexemes that use the key."""
    if not url:
        return
    for unit in store.list_script_units():
        if unit.get("audio_key") == audio_key and unit.get("audio_url") != url:
            unit["audio_url"] = url
            store.upsert_script_unit(unit)
    for lexeme in store.list_lexemes() if hasattr(store, "list_lexemes") else []:
        if lexeme.get("audio_key") == audio_key and lexeme.get("audio_url") != url:
            lexeme["audio_url"] = url
            store.upsert_lexeme(lexeme)
