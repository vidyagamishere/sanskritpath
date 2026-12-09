"""SanskritPath API."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import UTC, datetime

import httpx
from fastapi import Depends, FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import decode_access_token, issue_dev_token
from app.db.memory import MemoryStore
from app.services.guest import GuestService
from app.services.importer import apply_bundle, content_root, load_bundle
from app.services.learning import LearningService
from app.services.serialize import jsonable

log = logging.getLogger("sanskritpath")
_PREVIEW: dict[str, MemoryStore] = {}


class RateLimiter:
    def __init__(self, limit: int = 60, window: int = 60) -> None:
        self.limit = limit
        self.window = window
        self.hits: dict[str, list[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = [stamp for stamp in self.hits.get(key, []) if now - stamp < self.window]
        if len(bucket) >= self.limit:
            self.hits[key] = bucket
            return False
        bucket.append(now)
        self.hits[key] = bucket
        return True



def _is_upstream_transport_error(exc: BaseException) -> bool:
    """True when exc, or an exception in its cause chain, is an httpx transport error.

    One production 500 was an h2 KeyError raised while cleaning up after
    httpcore.RemoteProtocolError (HTTP/2 ConnectionTerminated). Catching only
    httpx.TransportError would miss that KeyError.
    """
    seen: set[int] = set()
    cur: BaseException | None = exc
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        if isinstance(cur, httpx.TransportError):
            return True
        cur = cur.__cause__ or cur.__context__
    return False


def create_app(settings: Settings | None = None, store=None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.state.settings = settings
    app.state.store = store
    app.state.limiter = RateLimiter()
    app.state.guest_limiter = RateLimiter(limit=120, window=60)
    app.state.audio_limiter = RateLimiter(limit=240, window=60)
    # Registered before CORSMiddleware, so it sits inside it and the 503 it
    # returns still carries Access-Control-Allow-Origin. Unhandled exceptions
    # otherwise reach Starlette's ServerErrorMiddleware (outside CORS) and the
    # browser reports a CORS error instead of the real failure.
    @app.middleware("http")
    async def upstream_errors(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as exc:
            if not _is_upstream_transport_error(exc):
                raise
            log.warning("upstream transport error on %s %s: %s", request.method, request.url.path, type(exc).__name__)
            return JSONResponse(
                status_code=503,
                content={"detail": "The database is temporarily unavailable. Please try again.", "code": "upstream_unavailable"},
                headers={"Retry-After": "1"},
            )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list or ["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        response.headers["x-content-type-options"] = "nosniff"
        response.headers["x-frame-options"] = "DENY"
        response.headers["referrer-policy"] = "strict-origin-when-cross-origin"
        return response

    @app.exception_handler(AppError)
    async def app_error(_request: Request, exc: AppError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail, "code": exc.code})

    register_routes(app)
    return app


def get_store(request: Request):
    if request.app.state.store is not None:
        return request.app.state.store
    settings: Settings = request.app.state.settings
    if settings.preview_enabled:
        return _preview_store(settings)
    if settings.supabase_configured:
        from app.db.supabase_store import build_supabase_store

        if not hasattr(request.app.state, "supabase_store"):
            request.app.state.supabase_store = build_supabase_store(settings)
        return request.app.state.supabase_store
    raise AppError("Database is not configured", "not_configured", 503)


def _preview_store(settings: Settings) -> MemoryStore:
    cached = _PREVIEW.get("store")
    if cached is not None:
        return cached
    store = MemoryStore()
    root = content_root(settings.content_dir)
    if (root / "courses" / "sa-en" / "course.yaml").exists():
        apply_bundle(store, load_bundle(root))
    store.add_user("00000000-0000-0000-0000-000000000001", "Preview Learner", "learner")
    admin = store.add_user("00000000-0000-0000-0000-000000000002", "Preview Admin", "admin")
    admin["username"] = "preview_admin"
    _PREVIEW["store"] = store
    return store


def current_user(
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError("Missing token", "unauthorized", 401)
    token = authorization.split(" ", 1)[1].strip()
    claims = decode_access_token(token, request.app.state.settings)
    user_id = str(claims.get("sub") or "")
    if not user_id:
        raise AppError("Invalid token", "unauthorized", 401)
    return get_store(request).ensure_profile(user_id, claims)


def optional_user(request: Request, authorization: str | None = Header(default=None)) -> dict | None:
    if not authorization:
        return None
    return current_user(request, authorization)


def staff_user(user: dict = Depends(current_user)) -> dict:
    if user.get("role") not in {"admin", "author"}:
        raise AppError("Author access required", "forbidden", 403)
    return user


def learning(request: Request) -> LearningService:
    return LearningService(get_store(request), request.app.state.settings)


def register_routes(app: FastAPI) -> None:
    settings_prefix = "/api/v1"

    @app.get("/health")
    def health(request: Request):
        settings = request.app.state.settings
        return {"status": "ok", "git_sha": settings.git_sha, "time": datetime.now(UTC).isoformat()}

    @app.get("/ready")
    def ready(request: Request):
        settings = request.app.state.settings
        try:
            store = get_store(request)
            store.ping()
        except AppError:
            if settings.supabase_configured:
                raise
            raise AppError("Database is not configured", "not_ready", 503) from None
        except Exception as exc:
            raise AppError("Database unreachable", "not_ready", 503) from exc
        return {"status": "ready"}

    @app.get(f"{settings_prefix}/me")
    def me(user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.me(user))

    @app.patch(f"{settings_prefix}/me")
    def patch_me(body: dict, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.patch_me(user, body))

    @app.get(f"{settings_prefix}/script-mastery")
    def script_mastery(user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.script_mastery(user))

    @app.post(f"{settings_prefix}/me/enroll")
    def enroll(body: dict, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return service.enroll(user, str(body.get("course_slug") or ""))

    @app.get(f"{settings_prefix}/courses")
    def courses(service: LearningService = Depends(learning)):
        return service.list_courses()

    @app.get(f"{settings_prefix}/courses/{{slug}}")
    def course(slug: str, request: Request, authorization: str | None = Header(default=None), service: LearningService = Depends(learning)):
        user = optional_user(request, authorization)
        return jsonable(service.course_path(user, slug))

    @app.get(f"{settings_prefix}/skills/{{skill_id}}")
    def skill(skill_id: str, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.skill_detail(user, skill_id))

    @app.post(f"{settings_prefix}/lessons/{{lesson_id}}/start")
    def start(lesson_id: str, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.start_lesson(user, lesson_id))

    @app.post(f"{settings_prefix}/attempts")
    def attempts(body: dict, request: Request, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        if not request.app.state.limiter.allow(f"attempt:{user['id']}"):
            raise AppError("Too many answers, slow down a moment", "rate_limited", 429)
        return jsonable(
            service.attempt(user, str(body.get("session_id")), str(body.get("exercise_id")), body.get("submitted") or {})
        )

    @app.post(f"{settings_prefix}/lessons/{{lesson_id}}/complete")
    def complete(lesson_id: str, body: dict, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.complete(user, lesson_id, str(body.get("session_id"))))

    @app.post(f"{settings_prefix}/sessions/{{session_id}}/abandon")
    def abandon(session_id: str, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return service.abandon(user, session_id)

    @app.get(f"{settings_prefix}/progress")
    def progress(course_slug: str = "sa-en", user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.progress(user, course_slug))

    @app.get(f"{settings_prefix}/xp/summary")
    def xp_summary(user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return service.xp_summary(user)

    @app.post(f"{settings_prefix}/wallet/refill-hearts")
    def refill(user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.refill_hearts(user))

    @app.post(f"{settings_prefix}/wallet/buy-streak-freeze")
    def freeze(user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.buy_freeze(user))

    @app.get(f"{settings_prefix}/streaks")
    def streaks(user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.streak_view(user))

    @app.get(f"{settings_prefix}/review/queue")
    def review_queue(course_slug: str = "sa-en", limit: int = 15, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.review_queue(user, course_slug, limit))

    @app.post(f"{settings_prefix}/review/start")
    def review_start(body: dict | None = None, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        payload = body or {}
        return jsonable(service.review_start(user, str(payload.get("course_slug") or "sa-en"), int(payload.get("limit") or 10)))

    @app.post(f"{settings_prefix}/review/grade")
    def review_grade(body: dict, request: Request, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        if not request.app.state.limiter.allow(f"review:{user['id']}"):
            raise AppError("Too many reviews, slow down a moment", "rate_limited", 429)
        return jsonable(service.review_grade(user, str(body.get("card_id")), body.get("submitted"), body.get("grade")))

    @app.get(f"{settings_prefix}/leaderboard")
    def leaderboard(scope: str = "weekly", user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        if scope not in {"weekly", "friends", "league"}:
            raise AppError("Unknown leaderboard scope", "invalid_scope", 422)
        return jsonable(service.leaderboard(user, scope))

    @app.post(f"{settings_prefix}/friends")
    def add_friend(body: dict, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.add_friend(user, str(body.get("username") or "")))

    @app.post(f"{settings_prefix}/friends/{{other_id}}/accept")
    def accept_friend(other_id: str, user: dict = Depends(current_user), service: LearningService = Depends(learning)):
        return jsonable(service.accept_friend(user, other_id))

    # --- guest preview: read-only, no account, no database writes ---------

    def guest(request: Request) -> GuestService:
        return GuestService(learning(request))

    def _guest_limit(request: Request) -> None:
        host = request.client.host if request.client else "unknown"
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        if not request.app.state.guest_limiter.allow(f"guest:{forwarded or host}"):
            raise AppError("Too many requests, slow down a moment", "rate_limited", 429)

    @app.get(f"{settings_prefix}/guest/courses/{{slug}}/preview")
    def guest_preview(slug: str, request: Request):
        _guest_limit(request)
        return jsonable(guest(request).preview(slug))

    @app.get(f"{settings_prefix}/guest/courses/{{slug}}/lessons/{{lesson_id}}")
    def guest_lesson(slug: str, lesson_id: str, request: Request):
        _guest_limit(request)
        return jsonable(guest(request).lesson(slug, lesson_id))

    @app.post(f"{settings_prefix}/guest/grade")
    def guest_grade(body: dict, request: Request):
        _guest_limit(request)
        submitted = body.get("submitted") or {}
        if not isinstance(submitted, dict):
            raise AppError("Invalid answer", "invalid_answer", 422)
        return jsonable(
            guest(request).grade(
                str(body.get("course_slug") or "sa-en"),
                str(body.get("lesson_id") or ""),
                str(body.get("exercise_id") or ""),
                submitted,
            )
        )

    @app.post(f"{settings_prefix}/me/import-guest-progress")
    def import_guest_progress(body: dict, request: Request, user: dict = Depends(current_user)):
        lesson_ids = body.get("completed_lesson_ids") or []
        if not isinstance(lesson_ids, list):
            raise AppError("completed_lesson_ids must be a list", "invalid_body", 422)
        return jsonable(guest(request).import_progress(user, str(body.get("course_slug") or "sa-en"), lesson_ids[:50]))

    # --- audio: public, cached, generated once on demand ---------------------

    @app.get(f"{settings_prefix}/audio")
    def audio(request: Request, key: str | None = None, text: str | None = None, format: str = "redirect"):
        from app.services.audio import audio_url

        host = request.client.host if request.client else "unknown"
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        if not request.app.state.audio_limiter.allow(f"audio:{forwarded or host}"):
            raise AppError("Too many audio requests, slow down a moment", "rate_limited", 429)
        url = audio_url(get_store(request), request.app.state.settings, key, text)
        if format == "json":
            return {"audio_url": url}
        return RedirectResponse(url, status_code=302, headers={"Cache-Control": "public, max-age=3600"})

    @app.post(f"{settings_prefix}/dev/session")
    def dev_session(body: dict, request: Request):
        settings = request.app.state.settings
        role = "admin" if body.get("role") == "admin" else "learner"
        user_id = "00000000-0000-0000-0000-000000000002" if role == "admin" else "00000000-0000-0000-0000-000000000001"
        token = issue_dev_token(user_id, settings)
        return {"access_token": token, "token_type": "bearer", "user_id": user_id, "role": role}

    _admin_routes(app, settings_prefix)


def _admin_routes(app: FastAPI, prefix: str) -> None:
    @app.get(f"{prefix}/admin/courses")
    def admin_courses(request: Request, user: dict = Depends(staff_user)):
        return jsonable(get_store(request).list_courses(include_unpublished=True))

    @app.post(f"{prefix}/admin/courses")
    def admin_create_course(body: dict, request: Request, user: dict = Depends(staff_user)):
        store = get_store(request)
        before = None
        row = store.upsert_course(body)
        store.audit({"user_id": user["id"], "action": "upsert", "entity_type": "course", "entity_id": row["id"], "before": before, "after": row})
        return jsonable(row)

    @app.patch(f"{prefix}/admin/courses/{{course_id}}")
    def admin_patch_course(course_id: str, body: dict, request: Request, user: dict = Depends(staff_user)):
        store = get_store(request)
        current = store.get_course(course_id)
        if not current:
            raise AppError("Course not found", "not_found", 404)
        current.update(body)
        row = store.upsert_course(current)
        store.audit({"user_id": user["id"], "action": "update", "entity_type": "course", "entity_id": course_id, "before": None, "after": row})
        return jsonable(row)

    @app.post(f"{prefix}/admin/import")
    def admin_import(request: Request, body: dict | None = None, user: dict = Depends(staff_user)):
        payload = body or {}
        root = content_root(request.app.state.settings.content_dir)
        bundle = load_bundle(root, str(payload.get("course_slug") or "sa-en"))
        result = apply_bundle(get_store(request), bundle, dry_run=bool(payload.get("dry_run", True)), prune=bool(payload.get("prune", False)))
        get_store(request).audit({"user_id": user["id"], "action": "import", "entity_type": "course", "entity_id": None, "before": None, "after": {"dry_run": result.get("dry_run")}})
        return result

    @app.post(f"{prefix}/admin/audio/tts")
    def admin_tts(body: dict, request: Request, user: dict = Depends(staff_user)):
        from app.services.tts import TTSError, ensure_audio, provider_name

        settings = request.app.state.settings
        if provider_name(settings) == "none":
            raise AppError("TTS_PROVIDER is none. Set a provider before generating audio.", "tts_disabled", 501)
        try:
            url = ensure_audio(get_store(request), settings, audio_key=str(body["audio_key"]), text=str(body["text"]))
        except TTSError as exc:
            raise AppError(str(exc), "tts_failed", 502) from exc
        get_store(request).audit({"user_id": user["id"], "action": "tts", "entity_type": "media", "entity_id": None, "before": None, "after": {"audio_key": body.get("audio_key")}})
        return {"audio_key": body.get("audio_key"), "audio_url": url}

    @app.post(f"{prefix}/admin/exercises")
    def admin_exercise(body: dict, request: Request, user: dict = Depends(staff_user)):
        from app.services.content_schema import _exercise

        errors = _exercise(body.get("slug") or "exercise", body, set())
        # audio registry is not available here; drop unknown-audio errors from the inline check
        errors = [item for item in errors if "unknown audio_key" not in item]
        if errors:
            raise AppError("; ".join(errors), "invalid_exercise", 422)
        store = get_store(request)
        row = store.upsert_exercise(body)
        store.audit({"user_id": user["id"], "action": "upsert", "entity_type": "exercise", "entity_id": row["id"], "before": None, "after": {"slug": row["slug"]}})
        return jsonable(row)

    @app.delete(f"{prefix}/admin/exercises/{{exercise_id}}")
    def admin_delete_exercise(exercise_id: str, request: Request, user: dict = Depends(staff_user)):
        store = get_store(request)
        store.delete_if_unused("exercises", exercise_id)
        store.audit({"user_id": user["id"], "action": "delete", "entity_type": "exercise", "entity_id": exercise_id, "before": None, "after": None})
        return {"deleted": exercise_id}


app = create_app()
