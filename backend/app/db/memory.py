"""In-memory store used by tests and the local preview mode."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.core.errors import AppError


def stable_id(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"sanskritpath:{key}"))


def _now() -> datetime:
    return datetime.now(UTC)


class MemoryStore:
    def __init__(self) -> None:
        self.languages: dict[str, dict] = {}
        self.courses: dict[str, dict] = {}
        self.units: dict[str, dict] = {}
        self.skills: dict[str, dict] = {}
        self.lessons: dict[str, dict] = {}
        self.exercises: dict[str, dict] = {}
        self.lexemes: dict[str, dict] = {}
        self.senses: dict[str, dict] = {}
        self.course_lexemes: list[dict] = []
        self.script_units: dict[str, dict] = {}
        self.mastery: dict[tuple[str, str], dict] = {}
        self.profiles: dict[str, dict] = {}
        self.wallets: dict[str, dict] = {}
        self.streaks: dict[str, dict] = {}
        self.xp_events: list[dict] = []
        self.enrollments: list[dict] = []
        self.skill_progress: dict[tuple[str, str], dict] = {}
        self.lesson_progress: dict[tuple[str, str], dict] = {}
        self.sessions: dict[str, dict] = {}
        self.attempts: list[dict] = []
        self.cards: dict[str, dict] = {}
        self.achievements: dict[str, dict] = {}
        self.user_achievements: list[dict] = []
        self.leagues: dict[str, dict] = {}
        self.friendships: list[dict] = []
        self.audit_log: list[dict] = []
        self.media: dict[str, dict] = {}
        self.blobs: dict[tuple[str, str], bytes] = {}

    def ping(self) -> bool:
        return True

    def add_user(self, user_id: str, display_name: str = "Learner", role: str = "learner", now: datetime | None = None) -> dict:
        moment = now or _now()
        profile = {
            "id": user_id,
            "username": None,
            "display_name": display_name,
            "avatar_url": None,
            "locale": "en",
            "timezone": "America/Chicago",
            "always_show_iast": False,
            "autoplay_audio": True,
            "daily_goal_xp": 20,
            "role": role,
            "created_at": moment,
            "updated_at": moment,
        }
        self.profiles[user_id] = profile
        self.wallets[user_id] = {
            "user_id": user_id,
            "gems": 0,
            "hearts": 5,
            "hearts_max": 5,
            "hearts_updated_at": moment,
            "streak_freezes": 0,
            "updated_at": moment,
        }
        self.streaks[user_id] = {
            "user_id": user_id,
            "current_count": 0,
            "longest_count": 0,
            "last_goal_date": None,
            "last_timezone": "America/Chicago",
            "updated_at": moment,
        }
        return profile

    def get_profile(self, user_id: str) -> dict | None:
        return self.profiles.get(user_id)

    def ensure_profile(self, user_id: str, claims: dict) -> dict:
        existing = self.get_profile(user_id)
        if existing:
            return existing
        email = str(claims.get("email") or "learner")
        meta = claims.get("user_metadata") or {}
        name = meta.get("display_name") or email.split("@", 1)[0]
        return self.add_user(user_id, display_name=str(name)[:40])

    def update_profile(self, user_id: str, patch: dict) -> dict:
        profile = self.profiles[user_id]
        profile.update(patch)
        profile["updated_at"] = _now()
        return profile

    def profile_by_username(self, username: str) -> dict | None:
        folded = username.casefold()
        for row in self.profiles.values():
            if (row.get("username") or "").casefold() == folded:
                return row
        return None

    def username_taken(self, username: str, except_user: str) -> bool:
        folded = username.casefold()
        return any(
            (row.get("username") or "").casefold() == folded and uid != except_user
            for uid, row in self.profiles.items()
        )

    def get_wallet(self, user_id: str) -> dict:
        return self.wallets[user_id]

    def save_wallet(self, wallet: dict) -> dict:
        wallet = dict(wallet)
        wallet["updated_at"] = _now()
        self.wallets[wallet["user_id"]] = wallet
        return wallet

    def get_streak(self, user_id: str) -> dict:
        return self.streaks[user_id]

    def save_streak(self, streak: dict) -> dict:
        streak = dict(streak)
        streak["updated_at"] = _now()
        self.streaks[streak["user_id"]] = streak
        return streak

    def add_xp(self, user_id: str, amount: int, reason: str, course_id: str | None = None, source_id: str | None = None, created_at: datetime | None = None) -> dict:
        event = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "course_id": course_id,
            "amount": amount,
            "reason": reason,
            "source_id": source_id,
            "created_at": created_at or _now(),
        }
        self.xp_events.append(event)
        return event

    def _local_day(self, moment: datetime, tz: str):
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        return moment.astimezone(ZoneInfo(tz)).date()

    def xp_on_local_date(self, user_id: str, day, tz: str) -> int:
        total = 0
        for event in self.xp_events:
            if event["user_id"] == user_id and self._local_day(event["created_at"], tz) == day:
                total += int(event["amount"])
        return total

    def has_xp_reason_on_date(self, user_id: str, reason: str, day, tz: str) -> bool:
        return any(
            event["user_id"] == user_id
            and event["reason"] == reason
            and self._local_day(event["created_at"], tz) == day
            for event in self.xp_events
        )

    def lifetime_xp(self, user_id: str) -> int:
        return sum(int(event["amount"]) for event in self.xp_events if event["user_id"] == user_id)

    def weekly_xp_rows(self, since: datetime) -> list[dict]:
        totals: dict[str, int] = {}
        for event in self.xp_events:
            if event["created_at"] >= since:
                totals[event["user_id"]] = totals.get(event["user_id"], 0) + int(event["amount"])
        return [{"user_id": uid, "xp": xp} for uid, xp in totals.items()]

    def enroll(self, user_id: str, course_id: str) -> dict:
        for row in self.enrollments:
            if row["user_id"] == user_id and row["course_id"] == course_id:
                return row
        row = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "course_id": course_id,
            "is_active": True,
            "started_at": _now(),
        }
        self.enrollments.append(row)
        return row

    def enrollment(self, user_id: str, course_id: str) -> dict | None:
        for row in self.enrollments:
            if row["user_id"] == user_id and row["course_id"] == course_id:
                return row
        return None

    def enrollments_for(self, user_id: str) -> list[dict]:
        return [row for row in self.enrollments if row["user_id"] == user_id]

    def list_leagues(self) -> list[dict]:
        return list(self.leagues.values())

    def accept_friendship(self, user_id: str, other_id: str) -> dict:
        for row in self.friendships:
            if row["friend_id"] == user_id and row["user_id"] == other_id and row["status"] == "pending":
                row["status"] = "accepted"
                return row
        raise AppError("No pending request", "not_found", 404)

    def list_courses(self, include_unpublished: bool = False) -> list[dict]:
        rows = list(self.courses.values())
        if not include_unpublished:
            rows = [row for row in rows if row.get("is_published")]
        return sorted(rows, key=lambda row: row.get("sort_order") or 0)

    def get_course(self, course_id: str) -> dict | None:
        return self.courses.get(course_id)

    def get_course_by_slug(self, slug: str) -> dict | None:
        for row in self.courses.values():
            if row["slug"] == slug:
                return row
        return None

    def units_for_course(self, course_id: str) -> list[dict]:
        rows = [row for row in self.units.values() if row["course_id"] == course_id]
        return sorted(rows, key=lambda row: row["sort_order"])

    def skills_for_unit(self, unit_id: str) -> list[dict]:
        rows = [row for row in self.skills.values() if row["unit_id"] == unit_id]
        return sorted(rows, key=lambda row: row["sort_order"])

    def lessons_for_skill(self, skill_id: str) -> list[dict]:
        rows = [row for row in self.lessons.values() if row["skill_id"] == skill_id]
        return sorted(rows, key=lambda row: (row["sort_order"], row.get("crown_level") or 1))

    def get_lesson(self, lesson_id: str) -> dict | None:
        return self.lessons.get(lesson_id)

    def get_lesson_by_slug(self, slug: str) -> dict | None:
        for row in self.lessons.values():
            if row["slug"] == slug:
                return row
        return None

    def get_skill(self, skill_id: str) -> dict | None:
        return self.skills.get(skill_id)

    def get_unit(self, unit_id: str) -> dict | None:
        return self.units.get(unit_id)

    def exercises_for_lesson(self, lesson_id: str) -> list[dict]:
        rows = [row for row in self.exercises.values() if row["lesson_id"] == lesson_id]
        return sorted(rows, key=lambda row: row["sort_order"])

    def get_exercise(self, exercise_id: str) -> dict | None:
        return self.exercises.get(exercise_id)

    def get_skill_progress(self, user_id: str, skill_id: str) -> dict | None:
        return self.skill_progress.get((user_id, skill_id))

    def save_skill_progress(self, row: dict) -> dict:
        row = dict(row)
        self.skill_progress[(row["user_id"], row["skill_id"])] = row
        return row

    def list_skill_progress(self, user_id: str) -> list[dict]:
        return [row for (uid, _), row in self.skill_progress.items() if uid == user_id]

    def get_lesson_progress(self, user_id: str, lesson_id: str) -> dict | None:
        return self.lesson_progress.get((user_id, lesson_id))

    def save_lesson_progress(self, row: dict) -> dict:
        row = dict(row)
        row["updated_at"] = _now()
        self.lesson_progress[(row["user_id"], row["lesson_id"])] = row
        return row

    def list_lesson_progress(self, user_id: str) -> list[dict]:
        return [row for (uid, _), row in self.lesson_progress.items() if uid == user_id]

    def create_session(self, row: dict) -> dict:
        row = dict(row)
        row.setdefault("id", str(uuid.uuid4()))
        row.setdefault("started_at", _now())
        row.setdefault("xp_earned", 0)
        row.setdefault("mistake_count", 0)
        row.setdefault("status", "active")
        self.sessions[row["id"]] = row
        return row

    def get_session(self, session_id: str) -> dict | None:
        return self.sessions.get(session_id)

    def save_session(self, row: dict) -> dict:
        row = dict(row)
        self.sessions[row["id"]] = row
        return row

    def add_attempt(self, row: dict) -> dict:
        row = dict(row)
        row.setdefault("id", str(uuid.uuid4()))
        row.setdefault("created_at", _now())
        self.attempts.append(row)
        return row

    def attempts_for_session(self, session_id: str) -> list[dict]:
        return [row for row in self.attempts if row["session_id"] == session_id]

    def list_script_units(self, language: str = "sa") -> list[dict]:
        rows = [row for row in self.script_units.values() if row["language_code"] == language]
        return sorted(rows, key=lambda row: row["sort_order"])

    def get_script_unit(self, unit_id: str) -> dict | None:
        return self.script_units.get(unit_id)

    def get_script_unit_by_slug(self, slug: str, language: str = "sa") -> dict | None:
        for row in self.script_units.values():
            if row["slug"] == slug and row["language_code"] == language:
                return row
        return None

    def mastery_rows(self, user_id: str) -> list[dict]:
        return [row for (uid, _), row in self.mastery.items() if uid == user_id]

    def get_mastery(self, user_id: str, script_unit_id: str) -> dict | None:
        return self.mastery.get((user_id, script_unit_id))

    def save_mastery(self, row: dict) -> dict:
        row = dict(row)
        row["updated_at"] = _now()
        self.mastery[(row["user_id"], row["script_unit_id"])] = row
        return row

    def list_achievements(self) -> list[dict]:
        return list(self.achievements.values())

    def user_achievement_ids(self, user_id: str) -> set[str]:
        return {row["achievement_id"] for row in self.user_achievements if row["user_id"] == user_id}

    def unlock_achievement(self, user_id: str, achievement_id: str) -> dict:
        row = {"user_id": user_id, "achievement_id": achievement_id, "unlocked_at": _now()}
        self.user_achievements.append(row)
        return row

    def user_achievements_for(self, user_id: str) -> list[dict]:
        found = []
        for row in self.user_achievements:
            if row["user_id"] != user_id:
                continue
            achievement = self.achievements.get(row["achievement_id"])
            if achievement:
                found.append({**achievement, "unlocked_at": row["unlocked_at"]})
        return found

    def get_lexeme(self, lexeme_id: str) -> dict | None:
        return self.lexemes.get(lexeme_id)

    def lexeme_by_slug(self, language: str, slug: str) -> dict | None:
        for row in self.lexemes.values():
            if row["language_code"] == language and row["slug"] == slug:
                return row
        return None

    def list_lexemes(self, language: str = "sa") -> list[dict]:
        return [row for row in self.lexemes.values() if row["language_code"] == language]

    def senses_for(self, lexeme_id: str) -> list[dict]:
        rows = [row for row in self.senses.values() if row["lexeme_id"] == lexeme_id]
        return sorted(rows, key=lambda row: row.get("sort_order") or 0)

    def glosses_except(self, lexeme_id: str, limit: int = 3) -> list[str]:
        glosses = []
        for row in self.senses.values():
            if row["lexeme_id"] != lexeme_id:
                glosses.append(row["gloss"])
            if len(glosses) >= limit:
                break
        return glosses

    def review_cards(self, user_id: str, course_id: str | None = None) -> list[dict]:
        rows = [row for row in self.cards.values() if row["user_id"] == user_id]
        if course_id:
            rows = [row for row in rows if row["course_id"] == course_id]
        return rows

    def due_cards(self, user_id: str, course_id: str, now: datetime) -> list[dict]:
        rows = [
            row
            for row in self.review_cards(user_id, course_id)
            if row.get("due_at") and row["due_at"] <= now
        ]
        return sorted(rows, key=lambda row: row["due_at"])

    def get_card(self, card_id: str) -> dict | None:
        return self.cards.get(card_id)

    def save_card(self, row: dict) -> dict:
        row = dict(row)
        row.setdefault("id", str(uuid.uuid4()))
        self.cards[row["id"]] = row
        return row

    def friendships_of(self, user_id: str) -> list[dict]:
        return [row for row in self.friendships if row["user_id"] == user_id or row["friend_id"] == user_id]

    def add_friendship(self, user_id: str, friend_id: str, status: str = "pending") -> dict:
        if user_id == friend_id:
            raise AppError("You cannot add yourself", "invalid_friend", 400)
        for row in self.friendships:
            if row["user_id"] == user_id and row["friend_id"] == friend_id:
                return row
        row = {"user_id": user_id, "friend_id": friend_id, "status": status, "created_at": _now()}
        self.friendships.append(row)
        return row

    def get_media(self, audio_key: str) -> dict | None:
        return self.media.get(audio_key)

    def upsert_media(self, row: dict) -> dict:
        row = dict(row)
        row.setdefault("id", stable_id(f"media:{row['audio_key']}"))
        row.setdefault("created_at", _now())
        self.media[row["audio_key"]] = row
        return row

    def upload_audio(self, bucket: str, path: str, data: bytes, content_type: str) -> str:
        self.blobs[(bucket, path)] = data
        return f"memory://{bucket}/{path}"

    def audit(self, row: dict) -> None:
        row = dict(row)
        row.setdefault("id", str(uuid.uuid4()))
        row.setdefault("created_at", _now())
        self.audit_log.append(row)

    def _upsert(self, table: dict[str, dict], row: dict, match) -> dict:
        for existing in table.values():
            if match(existing):
                kept = existing["id"]
                existing.update(row)
                existing["id"] = kept
                return existing
        row = dict(row)
        row.setdefault("id", str(uuid.uuid4()))
        table[row["id"]] = row
        return row

    def upsert_language(self, row: dict) -> dict:
        self.languages[row["code"]] = {**self.languages.get(row["code"], {}), **row}
        return self.languages[row["code"]]

    def upsert_course(self, row: dict) -> dict:
        return self._upsert(self.courses, row, lambda item: item["slug"] == row["slug"])

    def upsert_unit(self, row: dict) -> dict:
        return self._upsert(
            self.units,
            row,
            lambda item: item["course_id"] == row["course_id"] and item["slug"] == row["slug"],
        )

    def upsert_skill(self, row: dict) -> dict:
        return self._upsert(
            self.skills,
            row,
            lambda item: item["unit_id"] == row["unit_id"] and item["slug"] == row["slug"],
        )

    def upsert_lesson(self, row: dict) -> dict:
        return self._upsert(
            self.lessons,
            row,
            lambda item: item["skill_id"] == row["skill_id"] and item["slug"] == row["slug"],
        )

    def upsert_exercise(self, row: dict) -> dict:
        for existing in self.exercises.values():
            if (
                existing.get("lesson_id") == row["lesson_id"]
                and int(existing.get("sort_order") or 0) == int(row.get("sort_order") or 0)
                and existing.get("slug") != row["slug"]
            ):
                raise AppError(
                    "Exercise sort_order already used in this lesson",
                    "conflict",
                    409,
                )
        return self._upsert(
            self.exercises,
            row,
            lambda item: item["lesson_id"] == row["lesson_id"] and item["slug"] == row["slug"],
        )

    def update_exercise_sort_order(self, exercise_id: str, sort_order: int) -> None:
        row = self.exercises.get(exercise_id)
        if not row:
            raise AppError("Exercise not found", "not_found", 404)
        row["sort_order"] = sort_order

    def upsert_lexeme(self, row: dict) -> dict:
        return self._upsert(
            self.lexemes,
            row,
            lambda item: item["language_code"] == row["language_code"] and item["slug"] == row["slug"],
        )

    def upsert_sense(self, row: dict) -> dict:
        return self._upsert(
            self.senses,
            row,
            lambda item: item["lexeme_id"] == row["lexeme_id"] and item["instruction_lang"] == row["instruction_lang"] and item["gloss"] == row["gloss"],
        )

    def upsert_course_lexeme(self, row: dict) -> dict:
        for existing in self.course_lexemes:
            if existing["course_id"] == row["course_id"] and existing["lexeme_id"] == row["lexeme_id"]:
                existing.update(row)
                return existing
        self.course_lexemes.append(dict(row))
        return row

    def upsert_script_unit(self, row: dict) -> dict:
        return self._upsert(
            self.script_units,
            row,
            lambda item: item["language_code"] == row["language_code"] and item["slug"] == row["slug"],
        )

    def upsert_achievement(self, row: dict) -> dict:
        return self._upsert(self.achievements, row, lambda item: item["slug"] == row["slug"])

    def upsert_league(self, row: dict) -> dict:
        return self._upsert(self.leagues, row, lambda item: item["slug"] == row["slug"])

    def unpublish_missing(self, kind: str, parent_field: str, parent_id: str, keep_slugs: set[str]) -> list[str]:
        table = {"units": self.units, "skills": self.skills, "lessons": self.lessons, "exercises": self.exercises}[kind]
        changed = []
        for row in table.values():
            if row.get(parent_field) == parent_id and row["slug"] not in keep_slugs and row.get("is_published", True):
                row["is_published"] = False
                changed.append(row["slug"])
        return changed

    def attempt_count_for_exercise(self, exercise_id: str) -> int:
        return sum(1 for row in self.attempts if row["exercise_id"] == exercise_id)

    def delete_if_unused(self, kind: str, row_id: str) -> None:
        if kind == "exercises" and self.attempt_count_for_exercise(row_id):
            raise AppError("Exercise already has attempts", "in_use", 409)
        table = {"units": self.units, "skills": self.skills, "lessons": self.lessons, "exercises": self.exercises, "lexemes": self.lexemes}[kind]
        if row_id not in table:
            raise AppError("Not found", "not_found", 404)
        del table[row_id]
