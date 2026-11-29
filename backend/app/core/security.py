"""Supabase JWT checks. HS256 uses the project secret; RS256/ES256 use JWKS."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
from jwt import PyJWKClient

from app.core.config import Settings
from app.core.errors import AppError

DEV_PREVIEW_SECRET = "dev-preview-secret"


def decode_access_token(token: str, settings: Settings) -> dict:
    if not token:
        raise AppError("Missing token", "unauthorized", 401)
    if settings.preview_enabled:
        try:
            return jwt.decode(
                token,
                DEV_PREVIEW_SECRET,
                algorithms=["HS256"],
                audience=settings.supabase_jwt_aud,
            )
        except jwt.PyJWTError:
            pass
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise AppError("Invalid token", "unauthorized", 401) from exc
    algorithm = header.get("alg", "")
    try:
        if algorithm == "HS256":
            if not settings.supabase_jwt_secret:
                raise AppError("JWT secret is not configured", "unauthorized", 401)
            return jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience=settings.supabase_jwt_aud,
            )
        if algorithm in {"RS256", "ES256"}:
            if not settings.supabase_url:
                raise AppError("JWT keys are not configured", "unauthorized", 401)
            jwks = PyJWKClient(f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json")
            key = jwks.get_signing_key_from_jwt(token).key
            return jwt.decode(
                token,
                key,
                algorithms=[algorithm],
                audience=settings.supabase_jwt_aud,
            )
    except jwt.ExpiredSignatureError as exc:
        raise AppError("Token expired", "unauthorized", 401) from exc
    except AppError:
        raise
    except jwt.PyJWTError as exc:
        raise AppError("Invalid token", "unauthorized", 401) from exc
    raise AppError("Invalid token", "unauthorized", 401)


def issue_dev_token(user_id: str, settings: Settings) -> str:
    if not settings.preview_enabled:
        raise AppError("Preview sign-in is disabled", "forbidden", 403)
    payload = {
        "sub": user_id,
        "aud": settings.supabase_jwt_aud,
        "role": "authenticated",
        "exp": datetime.now(UTC) + timedelta(days=7),
    }
    return jwt.encode(payload, DEV_PREVIEW_SECRET, algorithm="HS256")
