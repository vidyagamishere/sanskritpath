#!/usr/bin/env python3
"""Validate and import a course directory.

    python content/import.py --course sa-en --dry-run
    python content/import.py --course sa-en --env local
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.core.errors import ContentError  # noqa: E402
from app.services.importer import apply_bundle, content_root, load_bundle, plan  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import SanskritPath course YAML")
    parser.add_argument("--course", default="sa-en")
    parser.add_argument("--env", choices=["local", "prod"], default="local")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--prune", action="store_true")
    parser.add_argument("--content", default="")
    args = parser.parse_args(argv)
    try:
        bundle = load_bundle(content_root(args.content), args.course)
        if args.dry_run:
            summary = plan(bundle)
            summary["dry_run"] = True
            _print(summary)
            return 0
        settings = _settings(args.env)
        if not settings.supabase_configured:
            print("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for a real import.", file=sys.stderr)
            return 2
        from app.db.supabase_store import build_supabase_store

        store = build_supabase_store(settings)
        summary = apply_bundle(store, bundle, dry_run=False, prune=args.prune)
        _print(summary)
        return 0
    except ContentError as exc:
        for error in exc.errors:
            print(error, file=sys.stderr)
        return 1


def _settings(env_name: str) -> Settings:
    env_file = ROOT / "backend" / (".env" if env_name == "local" else ".env.prod")
    if env_file.exists():
        return Settings(_env_file=env_file)
    return Settings(_env_file=None)


def _print(summary: dict) -> None:
    print(f"course: {summary['course']}")
    print(f"units: {', '.join(summary['units'])}")
    print(f"exercises: {summary['exercises']}")
    print(f"lexemes: {summary['lexemes']}")
    print(f"script_units: {summary['script_units']}")
    print(f"audio_keys: {summary['audio_keys']}")
    print(f"dry_run: {summary.get('dry_run')}")


if __name__ == "__main__":
    raise SystemExit(main())
