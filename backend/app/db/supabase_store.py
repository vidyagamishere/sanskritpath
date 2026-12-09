"""Supabase service-role store. The browser never uses this key."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.core.config import Settings
from app.core.errors import AppError
from app.db.memory import stable_id


def build_supabase_store(settings: Settings) -> SupabaseStore:
    import httpx
    from supabase import ClientOptions, create_client

    # supabase-py gives PostgREST/Storage an HTTP/2 httpx client by default.
    # Sync endpoints run in FastAPI's threadpool, so several threads share that
    # one HTTP/2 connection. When Supabase sends GOAWAY (ConnectionTerminated)
    # or streams interleave, requests fail with httpx.RemoteProtocolError,
    # httpx.LocalProtocolError, h2 KeyError or "deque mutated during iteration"
    # and the API answers 500. HTTP/1.1 pooled connections are safe to share
    # across threads.
    http = httpx.Client(http2=False, follow_redirects=True, timeout=httpx.Timeout(120.0, connect=10.0))
    client = create_client(
        settings.supabase_url,
        settings.supabase_service_role_key,
        options=ClientOptions(httpx_client=http),
    )
    return SupabaseStore(client, settings.supabase_url)


class SupabaseStore:
    def __init__(self, client, supabase_url: str) -> None:
        self.sb = client
        self.supabase_url = supabase_url.rstrip("/")

    def ping(self) -> bool:
        self.sb.table("languages").select("code").limit(1).execute()
        return True

    def _one(self, table: str, **filters) -> dict | None:
        query = self.sb.table(table).select("*")
        for key, value in filters.items():
            query = query.eq(key, value)
        rows = query.limit(1).execute().data or []
        return _out(rows[0]) if rows else None

    def _many(self, table: str, **filters) -> list[dict]:
        query = self.sb.table(table).select("*")
        for key, value in filters.items():
            query = query.eq(key, value)
        return [_out(row) for row in (query.execute().data or [])]

    def get_profile(self, user_id: str) -> dict | None:
        return self._one("profiles", id=user_id)

    def ensure_profile(self, user_id: str, claims: dict) -> dict:
        existing = self.get_profile(user_id)
        if existing:
            if not self.get_wallet(user_id):
                self._insert_wallet_streak(user_id)
            return self.get_profile(user_id)
        email = str(claims.get("email") or "learner")
        meta = claims.get("user_metadata") or {}
        name = str(meta.get("display_name") or email.split("@", 1)[0])[:40]
        self.sb.table("profiles").insert({"id": user_id, "display_name": name}).execute()
        self._insert_wallet_streak(user_id)
        return self.get_profile(user_id)

    def _insert_wallet_streak(self, user_id: str) -> None:
        if not self._one("wallets", user_id=user_id):
            self.sb.table("wallets").insert({"user_id": user_id}).execute()
        if not self._one("streaks", user_id=user_id):
            self.sb.table("streaks").insert({"user_id": user_id}).execute()

    def update_profile(self, user_id: str, patch: dict) -> dict:
        self.sb.table("profiles").update(_in(patch)).eq("id", user_id).execute()
        return self.get_profile(user_id)

    def profile_by_username(self, username: str) -> dict | None:
        return self._one("profiles", username=username)

    def username_taken(self, username: str, except_user: str) -> bool:
        found = self.profile_by_username(username)
        return bool(found and found["id"] != except_user)

    def get_wallet(self, user_id: str) -> dict:
        row = self._one("wallets", user_id=user_id)
        if not row:
            raise AppError("Wallet missing", "not_found", 404)
        return row

    def save_wallet(self, wallet: dict) -> dict:
        user_id = wallet["user_id"]
        payload = _in({key: value for key, value in wallet.items() if key != "user_id"})
        self.sb.table("wallets").update(payload).eq("user_id", user_id).execute()
        return self.get_wallet(user_id)

    def get_streak(self, user_id: str) -> dict:
        row = self._one("streaks", user_id=user_id)
        if not row:
            raise AppError("Streak missing", "not_found", 404)
        return row

    def save_streak(self, streak: dict) -> dict:
        user_id = streak["user_id"]
        payload = _in({key: value for key, value in streak.items() if key != "user_id"})
        self.sb.table("streaks").update(payload).eq("user_id", user_id).execute()
        return self.get_streak(user_id)

    def add_xp(self, user_id, amount, reason, course_id=None, source_id=None, created_at=None) -> dict:
        payload = _in(
            {
                "user_id": user_id,
                "amount": amount,
                "reason": reason,
                "course_id": course_id,
                "source_id": source_id,
                "created_at": created_at or datetime.now(UTC),
            }
        )
        rows = self.sb.table("xp_events").insert(payload).execute().data or []
        return _out(rows[0])

    def xp_on_local_date(self, user_id, day, tz: str) -> int:
        result = self.sb.rpc(
            "xp_on_local_date",
            {"p_user": user_id, "p_date": day.isoformat(), "p_tz": tz},
        ).execute()
        data = result.data
        if isinstance(data, list):
            return int(data[0] or 0) if data else 0
        return int(data or 0)

    def has_xp_reason_on_date(self, user_id, reason, day, tz: str) -> bool:
        start = datetime.combine(day, time.min, tzinfo=ZoneInfo(tz)).astimezone(UTC)
        end = start + timedelta(days=1)
        rows = (
            self.sb.table("xp_events")
            .select("id")
            .eq("user_id", user_id)
            .eq("reason", reason)
            .gte("created_at", start.isoformat())
            .lt("created_at", end.isoformat())
            .limit(1)
            .execute()
            .data
            or []
        )
        return bool(rows)

    def lifetime_xp(self, user_id: str) -> int:
        rows = self.sb.table("xp_events").select("amount").eq("user_id", user_id).execute().data or []
        return sum(int(row["amount"]) for row in rows)

    def weekly_xp_rows(self, since: datetime) -> list[dict]:
        rows = (
            self.sb.table("xp_events").select("user_id,amount").gte("created_at", since.isoformat()).execute().data
            or []
        )
        totals: dict[str, int] = {}
        for row in rows:
            totals[row["user_id"]] = totals.get(row["user_id"], 0) + int(row["amount"])
        return [{"user_id": uid, "xp": xp} for uid, xp in totals.items()]

    def enroll(self, user_id: str, course_id: str) -> dict:
        existing = self.enrollment(user_id, course_id)
        if existing:
            return existing
        rows = self.sb.table("enrollments").insert({"user_id": user_id, "course_id": course_id}).execute().data or []
        return _out(rows[0])

    def enrollment(self, user_id: str, course_id: str) -> dict | None:
        return self._one("enrollments", user_id=user_id, course_id=course_id)

    def enrollments_for(self, user_id: str) -> list[dict]:
        return self._many("enrollments", user_id=user_id)

    def list_courses(self, include_unpublished: bool = False) -> list[dict]:
        query = self.sb.table("courses").select("*").order("sort_order")
        if not include_unpublished:
            query = query.eq("is_published", True)
        return [_out(row) for row in (query.execute().data or [])]

    def get_course(self, course_id: str) -> dict | None:
        return self._one("courses", id=course_id)

    def get_course_by_slug(self, slug: str) -> dict | None:
        return self._one("courses", slug=slug)

    def units_for_course(self, course_id: str) -> list[dict]:
        rows = (
            self.sb.table("units").select("*").eq("course_id", course_id).order("sort_order").execute().data or []
        )
        return [_out(row) for row in rows]

    def skills_for_unit(self, unit_id: str) -> list[dict]:
        rows = self.sb.table("skills").select("*").eq("unit_id", unit_id).order("sort_order").execute().data or []
        return [_out(row) for row in rows]

    def lessons_for_skill(self, skill_id: str) -> list[dict]:
        rows = (
            self.sb.table("lessons").select("*").eq("skill_id", skill_id).order("sort_order").execute().data or []
        )
        return [_out(row) for row in rows]

    def get_lesson(self, lesson_id: str) -> dict | None:
        return self._one("lessons", id=lesson_id)

    def get_lesson_by_slug(self, slug: str) -> dict | None:
        return self._one("lessons", slug=slug)

    def get_skill(self, skill_id: str) -> dict | None:
        return self._one("skills", id=skill_id)

    def get_unit(self, unit_id: str) -> dict | None:
        return self._one("units", id=unit_id)

    def exercises_for_lesson(self, lesson_id: str) -> list[dict]:
        rows = (
            self.sb.table("exercises").select("*").eq("lesson_id", lesson_id).order("sort_order").execute().data
            or []
        )
        return [_out(row) for row in rows]

    def get_exercise(self, exercise_id: str) -> dict | None:
        return self._one("exercises", id=exercise_id)

    def get_skill_progress(self, user_id: str, skill_id: str) -> dict | None:
        return self._one("skill_progress", user_id=user_id, skill_id=skill_id)

    def save_skill_progress(self, row: dict) -> dict:
        self.sb.table("skill_progress").upsert(_in(row), on_conflict="user_id,skill_id").execute()
        return self.get_skill_progress(row["user_id"], row["skill_id"])

    def list_skill_progress(self, user_id: str) -> list[dict]:
        return self._many("skill_progress", user_id=user_id)

    def get_lesson_progress(self, user_id: str, lesson_id: str) -> dict | None:
        return self._one("lesson_progress", user_id=user_id, lesson_id=lesson_id)

    def save_lesson_progress(self, row: dict) -> dict:
        self.sb.table("lesson_progress").upsert(_in(row), on_conflict="user_id,lesson_id").execute()
        return self.get_lesson_progress(row["user_id"], row["lesson_id"])

    def list_lesson_progress(self, user_id: str) -> list[dict]:
        return self._many("lesson_progress", user_id=user_id)

    def create_session(self, row: dict) -> dict:
        rows = self.sb.table("lesson_sessions").insert(_in(row)).execute().data or []
        return _out(rows[0])

    def get_session(self, session_id: str) -> dict | None:
        return self._one("lesson_sessions", id=session_id)

    def save_session(self, row: dict) -> dict:
        payload = _in({key: value for key, value in row.items() if key != "id"})
        self.sb.table("lesson_sessions").update(payload).eq("id", row["id"]).execute()
        return self.get_session(row["id"])

    def add_attempt(self, row: dict) -> dict:
        rows = self.sb.table("attempts").insert(_in(row)).execute().data or []
        return _out(rows[0])

    def attempts_for_session(self, session_id: str) -> list[dict]:
        rows = (
            self.sb.table("attempts").select("*").eq("session_id", session_id).order("created_at").execute().data
            or []
        )
        return [_out(row) for row in rows]

    def list_script_units(self, language: str = "sa") -> list[dict]:
        rows = (
            self.sb.table("script_units")
            .select("*")
            .eq("language_code", language)
            .order("sort_order")
            .execute()
            .data
            or []
        )
        return [_out(row) for row in rows]

    def get_script_unit_by_slug(self, slug: str, language: str = "sa") -> dict | None:
        return self._one("script_units", slug=slug, language_code=language)

    def mastery_rows(self, user_id: str) -> list[dict]:
        return self._many("letter_mastery", user_id=user_id)

    def get_mastery(self, user_id: str, script_unit_id: str) -> dict | None:
        return self._one("letter_mastery", user_id=user_id, script_unit_id=script_unit_id)

    def save_mastery(self, row: dict) -> dict:
        self.sb.table("letter_mastery").upsert(_in(row), on_conflict="user_id,script_unit_id").execute()
        return self.get_mastery(row["user_id"], row["script_unit_id"])

    def list_achievements(self) -> list[dict]:
        return [_out(row) for row in (self.sb.table("achievements").select("*").execute().data or [])]

    def user_achievement_ids(self, user_id: str) -> set[str]:
        rows = self._many("user_achievements", user_id=user_id)
        return {row["achievement_id"] for row in rows}

    def unlock_achievement(self, user_id: str, achievement_id: str) -> dict:
        rows = (
            self.sb.table("user_achievements")
            .insert({"user_id": user_id, "achievement_id": achievement_id})
            .execute()
            .data
            or []
        )
        return _out(rows[0])

    def user_achievements_for(self, user_id: str) -> list[dict]:
        owned = self._many("user_achievements", user_id=user_id)
        achievements = {row["id"]: row for row in self.list_achievements()}
        found = []
        for row in owned:
            achievement = achievements.get(row["achievement_id"])
            if achievement:
                found.append({**achievement, "unlocked_at": row["unlocked_at"]})
        return found

    def get_lexeme(self, lexeme_id: str) -> dict | None:
        return self._one("lexemes", id=lexeme_id)

    def list_lexemes(self, language: str = "sa") -> list[dict]:
        rows = self.sb.table("lexemes").select("*").eq("language_code", language).execute().data or []
        return [_out(row) for row in rows]

    def lexeme_by_slug(self, language: str, slug: str) -> dict | None:
        return self._one("lexemes", language_code=language, slug=slug)

    def senses_for(self, lexeme_id: str) -> list[dict]:
        rows = (
            self.sb.table("lexeme_senses")
            .select("*")
            .eq("lexeme_id", lexeme_id)
            .order("sort_order")
            .execute()
            .data
            or []
        )
        return [_out(row) for row in rows]

    def glosses_except(self, lexeme_id: str, limit: int = 3) -> list[str]:
        rows = self.sb.table("lexeme_senses").select("lexeme_id,gloss").limit(40).execute().data or []
        glosses = []
        for row in rows:
            if row["lexeme_id"] != lexeme_id:
                glosses.append(row["gloss"])
            if len(glosses) >= limit:
                break
        return glosses

    def review_cards(self, user_id: str, course_id: str | None = None) -> list[dict]:
        query = self.sb.table("review_cards").select("*").eq("user_id", user_id)
        if course_id:
            query = query.eq("course_id", course_id)
        return [_out(row) for row in (query.execute().data or [])]

    def due_cards(self, user_id: str, course_id: str, now: datetime) -> list[dict]:
        rows = (
            self.sb.table("review_cards")
            .select("*")
            .eq("user_id", user_id)
            .eq("course_id", course_id)
            .lte("due_at", now.isoformat())
            .order("due_at")
            .execute()
            .data
            or []
        )
        return [_out(row) for row in rows]

    def get_card(self, card_id: str) -> dict | None:
        return self._one("review_cards", id=card_id)

    def save_card(self, row: dict) -> dict:
        if row.get("id"):
            payload = _in({key: value for key, value in row.items() if key != "id"})
            self.sb.table("review_cards").update(payload).eq("id", row["id"]).execute()
            return self.get_card(row["id"])
        rows = self.sb.table("review_cards").insert(_in(row)).execute().data or []
        return _out(rows[0])

    def friendships_of(self, user_id: str) -> list[dict]:
        owned = self._many("friendships", user_id=user_id)
        incoming = self._many("friendships", friend_id=user_id)
        return owned + incoming

    def add_friendship(self, user_id: str, friend_id: str, status: str = "pending") -> dict:
        if user_id == friend_id:
            raise AppError("You cannot add yourself", "invalid_friend", 400)
        existing = self._one("friendships", user_id=user_id, friend_id=friend_id)
        if existing:
            return existing
        rows = (
            self.sb.table("friendships")
            .insert({"user_id": user_id, "friend_id": friend_id, "status": status})
            .execute()
            .data
            or []
        )
        return _out(rows[0])

    def accept_friendship(self, user_id: str, other_id: str) -> dict:
        existing = self._one("friendships", user_id=other_id, friend_id=user_id)
        if not existing or existing["status"] != "pending":
            raise AppError("No pending request", "not_found", 404)
        self.sb.table("friendships").update({"status": "accepted"}).eq("user_id", other_id).eq("friend_id", user_id).execute()
        return self._one("friendships", user_id=other_id, friend_id=user_id)

    def list_leagues(self) -> list[dict]:
        rows = self.sb.table("leagues").select("*").order("sort_order").execute().data or []
        return [_out(row) for row in rows]

    def get_media(self, audio_key: str) -> dict | None:
        return self._one("media_assets", audio_key=audio_key)

    def upsert_media(self, row: dict) -> dict:
        self.sb.table("media_assets").upsert(_in(row), on_conflict="audio_key").execute()
        return self.get_media(row["audio_key"])

    def upload_audio(self, bucket: str, path: str, data: bytes, content_type: str) -> str:
        bucket_api = self.sb.storage.from_(bucket)
        try:
            bucket_api.upload(path, data, {"content-type": content_type, "upsert": "true"})
        except Exception:
            bucket_api.update(path, data, {"content-type": content_type})
        return bucket_api.get_public_url(path)

    def audit(self, row: dict) -> None:
        self.sb.table("admin_audit_log").insert(_in(row)).execute()

    def upsert_language(self, row: dict) -> dict:
        self.sb.table("languages").upsert(_in(row), on_conflict="code").execute()
        return self._one("languages", code=row["code"])

    def upsert_course(self, row: dict) -> dict:
        self.sb.table("courses").upsert(_in(row), on_conflict="slug").execute()
        return self.get_course_by_slug(row["slug"])

    def upsert_unit(self, row: dict) -> dict:
        self.sb.table("units").upsert(_in(row), on_conflict="course_id,slug").execute()
        return self._one("units", course_id=row["course_id"], slug=row["slug"])

    def upsert_skill(self, row: dict) -> dict:
        self.sb.table("skills").upsert(_in(row), on_conflict="unit_id,slug").execute()
        return self._one("skills", unit_id=row["unit_id"], slug=row["slug"])

    def upsert_lesson(self, row: dict) -> dict:
        self.sb.table("lessons").upsert(_in(row), on_conflict="skill_id,slug").execute()
        return self._one("lessons", skill_id=row["skill_id"], slug=row["slug"])

    def upsert_exercise(self, row: dict) -> dict:
        self.sb.table("exercises").upsert(_in(row), on_conflict="lesson_id,slug").execute()
        return self._one("exercises", lesson_id=row["lesson_id"], slug=row["slug"])

    def update_exercise_sort_order(self, exercise_id: str, sort_order: int) -> None:
        self.sb.table("exercises").update({"sort_order": sort_order}).eq("id", exercise_id).execute()

    def upsert_lexeme(self, row: dict) -> dict:
        self.sb.table("lexemes").upsert(_in(row), on_conflict="language_code,slug").execute()
        return self.lexeme_by_slug(row["language_code"], row["slug"])

    def upsert_sense(self, row: dict) -> dict:
        existing = (
            self.sb.table("lexeme_senses")
            .select("*")
            .eq("lexeme_id", row["lexeme_id"])
            .eq("instruction_lang", row["instruction_lang"])
            .eq("gloss", row["gloss"])
            .limit(1)
            .execute()
            .data
            or []
        )
        if existing:
            return _out(existing[0])
        rows = self.sb.table("lexeme_senses").insert(_in(row)).execute().data or []
        return _out(rows[0])

    def upsert_course_lexeme(self, row: dict) -> dict:
        self.sb.table("course_lexemes").upsert(_in(row), on_conflict="course_id,lexeme_id").execute()
        return row

    def upsert_script_unit(self, row: dict) -> dict:
        self.sb.table("script_units").upsert(_in(row), on_conflict="language_code,slug").execute()
        return self.get_script_unit_by_slug(row["slug"], row["language_code"])

    def upsert_achievement(self, row: dict) -> dict:
        self.sb.table("achievements").upsert(_in(row), on_conflict="slug").execute()
        return self._one("achievements", slug=row["slug"])

    def upsert_league(self, row: dict) -> dict:
        self.sb.table("leagues").upsert(_in(row), on_conflict="slug").execute()
        return self._one("leagues", slug=row["slug"])

    def unpublish_missing(self, kind: str, parent_field: str, parent_id: str, keep_slugs: set[str]) -> list[str]:
        rows = self._many(kind, **{parent_field: parent_id})
        changed = []
        for row in rows:
            if row["slug"] not in keep_slugs and row.get("is_published", True):
                self.sb.table(kind).update({"is_published": False}).eq("id", row["id"]).execute()
                changed.append(row["slug"])
        return changed

    def attempt_count_for_exercise(self, exercise_id: str) -> int:
        rows = self.sb.table("attempts").select("id").eq("exercise_id", exercise_id).limit(1).execute().data or []
        return len(rows)

    def delete_if_unused(self, kind: str, row_id: str) -> None:
        if kind == "exercises" and self.attempt_count_for_exercise(row_id):
            raise AppError("Exercise already has attempts", "in_use", 409)
        self.sb.table(kind).delete().eq("id", row_id).execute()


_DATETIME_KEYS = {
    "created_at",
    "updated_at",
    "hearts_updated_at",
    "started_at",
    "completed_at",
    "last_practiced_at",
    "unlocked_at",
    "mastered_at",
    "last_evidence_at",
    "due_at",
    "last_reviewed_at",
}
_DATE_KEYS = {"last_goal_date", "last_session_date"}
_FLOAT_KEYS = {"mastery_score", "easiness", "interval_days"}


def _out(row: dict | None) -> dict | None:
    if not row:
        return row
    data = dict(row)
    for key in _DATETIME_KEYS:
        if data.get(key):
            data[key] = _as_datetime(data[key])
    for key in _DATE_KEYS:
        if data.get(key):
            data[key] = _as_date(data[key])
    for key in _FLOAT_KEYS:
        if data.get(key) is not None:
            data[key] = float(data[key])
    return data


def _in(row: dict) -> dict:
    payload = {}
    for key, value in row.items():
        if isinstance(value, datetime):
            payload[key] = value.isoformat()
        elif isinstance(value, date):
            payload[key] = value.isoformat()
        else:
            payload[key] = value
    return payload


def _as_datetime(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value


def _as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value[:10])
    return value


# stable_id is re-exported for callers that stamp preview ids.
_ = stable_id
