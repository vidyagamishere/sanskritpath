#!/usr/bin/env python3
"""Synthesize seed audio and cache MP3s in the Supabase audio bucket.

Bodhan Indic-Speak is the default (`TTS_PROVIDER=bodhan`). It needs
`BODHAN_API_KEY`. `TTS_VOICE` defaults to Bharati; Aryaman is the other
Sanskrit voice. `TTS_LANGUAGE=sa`.

Google (`TTS_API_KEY`) and Azure (`TTS_API_KEY` plus `TTS_AZURE_REGION`)
still work. Their public catalogs only have Hindi voices.

Bodhan returns 24 kHz WAV. The service converts it to MP3, then uploads
`tts/<audio_key>.mp3`. The Indic-Speak API has no rate or speed field, so
slow replay uses the browser playbackRate (0.75) on that file.

Transient failures (HTTP 429, 5xx, network errors) are retried with
exponential backoff. `--dry-run` does not call the API. It prints a character
count and an estimated cost of Rs 6 per 10,000 characters.

    python backend/scripts/pregenerate_audio.py --course sa-en --dry-run
    python backend/scripts/pregenerate_audio.py --course sa-en
    python backend/scripts/pregenerate_audio.py --course sa-en --retries 5
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.services.importer import content_root, load_bundle  # noqa: E402
from app.services.tts import (  # noqa: E402
    BODHAN_RUPEES_PER_10K_CHARS,
    TTSError,
    ensure_audio,
    estimate_speech_cost,
    provider_name,
    resolve_voice,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pre-generate SanskritPath audio")
    parser.add_argument("--course", default="sa-en")
    parser.add_argument("--dry-run", action="store_true", help="Print character counts and the Bodhan cost estimate")
    parser.add_argument("--content", default="")
    parser.add_argument("--retries", type=int, default=5, help="Attempts per clip after a 429, 5xx, or network error")
    args = parser.parse_args(argv)
    settings = _settings()
    bundle = load_bundle(content_root(args.content or settings.content_dir), args.course)
    items = _items(bundle)
    if args.dry_run:
        print(render_dry_run(settings, items))
        return 0
    provider = provider_name(settings)
    if provider == "none":
        print(f"{len(items)} clips listed. TTS_PROVIDER=none, so nothing was synthesized.")
        print("The frontend will use the Web Speech API (hi-IN) until you set TTS_PROVIDER=bodhan.")
        return 0
    if provider == "bodhan" and not settings.bodhan_api_key:
        print("Set BODHAN_API_KEY. Indic-Speak is the Sanskrit voice (Bharati or Aryaman).", file=sys.stderr)
        return 2
    if provider in {"google", "azure"} and not settings.tts_api_key:
        print("Set TTS_API_KEY. Google and Azure only have Hindi voices.", file=sys.stderr)
        return 2
    if not settings.supabase_configured:
        print("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY so clips can be cached.", file=sys.stderr)
        return 2
    from app.db.supabase_store import build_supabase_store

    store = build_supabase_store(settings)
    failed = 0
    for key, text in items:
        try:
            url = ensure_audio(
                store,
                settings,
                audio_key=key,
                text=text,
                attempts=max(1, args.retries),
                sleeper=time.sleep,
                on_retry=_log_retry(key),
            )
        except TTSError as exc:
            failed += 1
            print(f"FAIL {key}: {exc}", file=sys.stderr)
            continue
        _attach(store, key, url)
        print(f"OK {key}")
    return 1 if failed else 0


def _settings() -> Settings:
    """Read backend/.env when the command is run from the repo root."""
    env_file = ROOT / "backend" / ".env"
    if env_file.exists():
        return Settings(_env_file=env_file)
    return Settings(_env_file=None)


def render_dry_run(settings: Settings, items: list[tuple[str, str]]) -> str:
    texts = [text for _, text in items]
    characters, rupees = estimate_speech_cost(texts)
    provider = provider_name(settings)
    lines = [
        f"provider: {provider}",
        f"clips: {len(items)}",
        f"characters: {characters}",
        f"estimated cost: Rs {rupees:.2f} at Rs {BODHAN_RUPEES_PER_10K_CHARS:g} per 10,000 characters",
    ]
    if provider == "bodhan":
        try:
            choice = resolve_voice(settings)
        except TTSError as exc:
            lines.append(f"voice: {exc}")
        else:
            lines.insert(1, f"voice: {choice.voice}")
            lines.insert(2, f"language: {choice.language}")
            lines.append("slow replay: browser playbackRate 0.75 (Bodhan Indic-Speak has no speed parameter)")
        if not settings.bodhan_api_key:
            lines.append("BODHAN_API_KEY is empty. A real run will not call the API until it is set.")
    elif provider in {"google", "azure"}:
        lines.append("Google Cloud TTS and Azure Speech only have Hindi voices. The rupee figure is the Bodhan price.")
    elif provider == "none":
        lines.append("TTS_PROVIDER=none, so a real run synthesizes nothing. The browser uses Web Speech hi-IN.")
    lines.append("")
    for key, text in items:
        lines.append(f"{key}\t{len(text)}\t{text}")
    return "\n".join(lines)


def _log_retry(audio_key: str):
    def _inner(attempt: int, exc: TTSError, delay: float) -> None:
        print(f"RETRY {audio_key} attempt {attempt} in {delay:.1f}s: {exc}", file=sys.stderr)

    return _inner


def _items(bundle: dict) -> list[tuple[str, str]]:
    rows = []
    for key, meta in bundle["audio_keys"].items():
        text = meta.get("text_sa") or meta.get("text") or key
        rows.append((key, text))
    return rows


def _attach(store, audio_key: str, url: str | None) -> None:
    if not url:
        return
    for unit in store.list_script_units():
        if unit.get("audio_key") == audio_key:
            unit["audio_url"] = url
            store.upsert_script_unit(unit)
    for lexeme in store.list_lexemes() if hasattr(store, "list_lexemes") else []:
        if lexeme.get("audio_key") == audio_key:
            lexeme["audio_url"] = url
            store.upsert_lexeme(lexeme)


if __name__ == "__main__":
    raise SystemExit(main())
