#!/usr/bin/env python3
"""Synthesize seed audio and cache it in Supabase Storage.

Uses TTS_PROVIDER, TTS_API_KEY, TTS_LANGUAGE, TTS_VOICE, and TTS_AZURE_REGION.
When TTS_PROVIDER=none the script exits 0 and the app speaks with the browser
(Web Speech, hi-IN) until real files exist.

    python backend/scripts/pregenerate_audio.py --course sa-en
    python backend/scripts/pregenerate_audio.py --course sa-en --dry-run
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.services.importer import content_root, load_bundle  # noqa: E402
from app.services.tts import TTSError, ensure_audio  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pre-generate SanskritPath audio")
    parser.add_argument("--course", default="sa-en")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--content", default="")
    args = parser.parse_args(argv)
    settings = Settings()
    bundle = load_bundle(content_root(args.content or settings.content_dir), args.course)
    items = _items(bundle)
    if (settings.tts_provider or "none").lower() == "none":
        print(f"{len(items)} clips listed. TTS_PROVIDER=none, so nothing was synthesized.")
        print("The frontend will use the Web Speech API (hi-IN) until you set TTS_PROVIDER.")
        return 0
    if not settings.supabase_configured and not args.dry_run:
        print("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY so clips can be cached.", file=sys.stderr)
        return 2
    if args.dry_run:
        for key, text in items:
            print(f"{key}\t{text}")
        return 0
    from app.db.supabase_store import build_supabase_store

    store = build_supabase_store(settings)
    failed = 0
    for key, text in items:
        try:
            url = ensure_audio(store, settings, audio_key=key, text=text)
        except TTSError as exc:
            failed += 1
            print(f"FAIL {key}: {exc}", file=sys.stderr)
            continue
        _attach(store, key, url)
        print(f"OK {key}")
    return 1 if failed else 0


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
