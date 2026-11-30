"""Shared helpers for the production sanity suite.

Never print, log, or write secret values (API keys, JWTs, passwords).
"""

from __future__ import annotations

import os
import re
from pathlib import Path

DEFAULT_FRONTEND_URL = "https://sanskritpath.vercel.app"
DEFAULT_API_URL = "https://backend-production-6cf92d1a.up.railway.app"
DEFAULT_SUPABASE_URL = "https://nyxqdpixfphplenuizyb.supabase.co"

SECRET_PATTERNS = [
    re.compile(r"sb_secret_[A-Za-z0-9_-]+"),
    re.compile(r"sb_publishable_[A-Za-z0-9_-]+"),
    re.compile(r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    re.compile(r"(?i)(service_role|SUPABASE_SERVICE_ROLE_KEY|SUPABASE_ANON_KEY|BODHAN_API_KEY)\s*[:=]\s*\S+"),
]


def env_url(name: str, default: str) -> str:
    return os.environ.get(name, default).rstrip("/")


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is not set")
    return value


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def reports_dir() -> Path:
    configured = os.environ.get("REPORTS_DIR")
    path = Path(configured) if configured else repo_root() / "reports" / "sanity"
    path.mkdir(parents=True, exist_ok=True)
    (path / "screenshots").mkdir(parents=True, exist_ok=True)
    return path


def redact(text: str) -> str:
    if not text:
        return text
    cleaned = text
    for pattern in SECRET_PATTERNS:
        cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned


def first_unlocked_lesson(course: dict) -> dict | None:
    for unit in course.get("units") or []:
        for skill in unit.get("skills") or []:
            if not skill.get("unlocked", True):
                continue
            for lesson in skill.get("lessons") or []:
                if lesson.get("id"):
                    return lesson
    for unit in course.get("units") or []:
        for skill in unit.get("skills") or []:
            for lesson in skill.get("lessons") or []:
                if lesson.get("id"):
                    return lesson
    return None
