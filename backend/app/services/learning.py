"""Lesson flow, wallet, streaks, review, and achievements.

Grading and economy decisions live here so routes stay thin and tests can call
the service without HTTP.
"""

from __future__ import annotations

import hashlib
import random
import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.errors import AppError
from app.data.phonetics import public_guide
from app.services.achievements import rule_met
from app.services.grading import grade
from app.services.hearts import regenerate
from app.services.mastery import apply_evidence, blank_mastery, summary
from app.services.script import segment_aksharas
from app.services.srs import apply_sm2, new_card_fields
from app.services.stems import to_client_stem
from app.services.streak import local_today, on_goal_met, on_open

LESSON_BONUS_XP = 5
PERFECT_BONUS_XP = 5
LESSON_GEMS = 1
PERFECT_GEMS = 1
DAILY_GOAL_GEMS = 2
REVIEW_XP = 5
USERNAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{2,19}$")
RESERVED_NAMES = {"admin", "administrator", "sanskritpath", "support", "moderator"}


class LearningService:
    def __init__(self, store, settings, clock=None):
        self.store = store
        self.settings = settings
        self.clock = clock or (lambda: datetime.now(UTC))

    def now(self) -> datetime:
        return self.clock()

    # --- profile ---------------------------------------------------------

    def me(self, user: dict) -> dict:
        self._open_streak(user)
        wallet = self._wallet(user["id"])
        streak = self.store.get_streak(user["id"])
        today = local_today(self.now(), user["timezone"])
        daily = self.store.xp_on_local_date(user["id"], today, user["timezone"])
        units = self.store.list_script_units()
        rows = self.store.mastery_rows(user["id"])
        slugs = []
        for enrollment in self.store.enrollments_for(user["id"]):
            course = self.store.get_course(enrollment["course_id"])
            if course:
                slugs.append(course["slug"])
        return {
            "profile": user,
            "wallet": wallet,
            "streak": {
                "current_count": streak["current_count"],
                "longest_count": streak["longest_count"],
                "last_goal_date": streak.get("last_goal_date"),
                "today_complete": daily >= int(user["daily_goal_xp"]),
                "freezes": wallet["streak_freezes"],
            },
            "daily_xp": daily,
            "daily_goal_xp": user["daily_goal_xp"],
            "always_show_iast": user["always_show_iast"],
            "autoplay_audio": user["autoplay_audio"],
            "script_mastery": summary(units, rows),
            "enrolled_course_slugs": slugs,
            "achievements": self.store.user_achievements_for(user["id"]),
        }

    def patch_me(self, user: dict, patch: dict) -> dict:
        allowed = {}
        if "display_name" in patch and patch["display_name"] is not None:
            allowed["display_name"] = _clean_name(str(patch["display_name"]))
        if "username" in patch:
            username = patch["username"]
            if username in ("", None):
                allowed["username"] = None
            else:
                if not USERNAME_RE.match(str(username)) or str(username).casefold() in RESERVED_NAMES:
                    raise AppError("Choose a different username", "invalid_username", 422)
                if self.store.username_taken(str(username), user["id"]):
                    raise AppError("That username is taken", "username_taken", 409)
                allowed["username"] = str(username)
        if "timezone" in patch and patch["timezone"]:
            try:
                ZoneInfo(str(patch["timezone"]))
            except ZoneInfoNotFoundError as exc:
                raise AppError("Unknown timezone", "invalid_timezone", 422) from exc
            allowed["timezone"] = str(patch["timezone"])
        if "always_show_iast" in patch:
            allowed["always_show_iast"] = bool(patch["always_show_iast"])
        if "autoplay_audio" in patch:
            allowed["autoplay_audio"] = bool(patch["autoplay_audio"])
        if "daily_goal_xp" in patch:
            goal = int(patch["daily_goal_xp"])
            if goal not in {10, 20, 30, 50}:
                raise AppError("Daily goal must be 10, 20, 30, or 50", "invalid_goal", 422)
            allowed["daily_goal_xp"] = goal
        if "locale" in patch and patch["locale"]:
            allowed["locale"] = str(patch["locale"])[:16]
        if "avatar_url" in patch:
            allowed["avatar_url"] = patch["avatar_url"]
        updated = self.store.update_profile(user["id"], allowed)
        return self.me(updated)

    def enroll(self, user: dict, course_slug: str) -> dict:
        course = self.store.get_course_by_slug(course_slug)
        if not course or not course.get("is_published"):
            raise AppError("Course not found", "not_found", 404)
        self.store.enroll(user["id"], course["id"])
        return {"course_slug": course_slug, "enrolled": True}

    def script_mastery(self, user: dict) -> list[dict]:
        rows = {row["script_unit_id"]: row for row in self.store.mastery_rows(user["id"])}
        payload = []
        for unit in self.store.list_script_units():
            row = rows.get(unit["id"])
            guide = public_guide(unit)
            guide["is_mastered"] = bool(row and row.get("is_mastered"))
            guide["mastery_score"] = float(row["mastery_score"]) if row else 0.0
            guide["seen_count"] = int(row["seen_count"]) if row else 0
            payload.append(guide)
        return payload

    # --- catalog ---------------------------------------------------------

    def list_courses(self) -> list[dict]:
        return [
            {"slug": row["slug"], "title": row["title"], "description": row.get("description"), "target_lang": row["target_lang"]}
            for row in self.store.list_courses()
        ]

    def course_path(self, user: dict | None, slug: str) -> dict:
        course = self.store.get_course_by_slug(slug)
        if not course or (not course.get("is_published") and not _is_staff(user)):
            raise AppError("Course not found", "not_found", 404)
        playable = self._playable_skills(course["id"])
        units_out = []
        for unit in self.store.units_for_course(course["id"]):
            if not unit.get("is_published"):
                units_out.append(
                    {
                        "id": unit["id"],
                        "slug": unit["slug"],
                        "title": unit["title"],
                        "description": unit.get("description"),
                        "sort_order": unit["sort_order"],
                        "coming_soon": True,
                        "skills": [],
                    }
                )
                continue
            skills_out = []
            for skill in self.store.skills_for_unit(unit["id"]):
                if not skill.get("is_published"):
                    continue
                progress = self.store.get_skill_progress(user["id"], skill["id"]) if user else None
                lessons_out = []
                for lesson in self._path_lessons(skill["id"]):
                    lp = self.store.get_lesson_progress(user["id"], lesson["id"]) if user else None
                    lessons_out.append(
                        {
                            "id": lesson["id"],
                            "slug": lesson["slug"],
                            "title": lesson["title"],
                            "sort_order": lesson["sort_order"],
                            "heart_mode": lesson["heart_mode"],
                            "lesson_kind": lesson["lesson_kind"],
                            "status": (lp or {}).get("status", "not_started"),
                        }
                    )
                skills_out.append(
                    {
                        "id": skill["id"],
                        "slug": skill["slug"],
                        "title": skill["title"],
                        "description": skill.get("description"),
                        "color": skill.get("color"),
                        "icon_key": skill.get("icon_key"),
                        "sort_order": skill["sort_order"],
                        "is_checkpoint": skill.get("is_checkpoint", False),
                        "crown_level": int((progress or {}).get("crown_level") or 0),
                        "unlocked": bool(user) and self._skill_unlocked(user["id"], skill, playable),
                        "lessons": lessons_out,
                    }
                )
            units_out.append(
                {
                    "id": unit["id"],
                    "slug": unit["slug"],
                    "title": unit["title"],
                    "description": unit.get("description"),
                    "sort_order": unit["sort_order"],
                    "coming_soon": False,
                    "skills": skills_out,
                }
            )
        review_due = 0
        if user and self.store.enrollment(user["id"], course["id"]):
            review_due = len(self.store.due_cards(user["id"], course["id"], self.now()))
        return {
            "course": {"slug": course["slug"], "title": course["title"], "description": course.get("description")},
            "units": units_out,
            "review_due": review_due,
        }

    def skill_detail(self, user: dict, skill_id: str) -> dict:
        skill = self.store.get_skill(skill_id)
        if not skill:
            raise AppError("Skill not found", "not_found", 404)
        unit = self.store.get_unit(skill["unit_id"])
        course = self.store.get_course(unit["course_id"])
        path = self.course_path(user, course["slug"])
        for unit_row in path["units"]:
            for skill_row in unit_row["skills"]:
                if skill_row["id"] == skill_id:
                    return skill_row
        raise AppError("Skill not found", "not_found", 404)

    # --- lessons ---------------------------------------------------------

    def start_lesson(self, user: dict, lesson_id: str) -> dict:
        lesson = self.store.get_lesson(lesson_id)
        if not lesson or not lesson.get("is_published"):
            raise AppError("Lesson not found", "not_found", 404)
        skill = self.store.get_skill(lesson["skill_id"])
        unit = self.store.get_unit(skill["unit_id"])
        course = self.store.get_course(unit["course_id"])
        if not unit.get("is_published"):
            raise AppError("This unit is not open yet", "coming_soon", 403)
        if not self.store.enrollment(user["id"], course["id"]):
            raise AppError("Enroll before starting a lesson", "not_enrolled", 403)
        playable = self._playable_skills(course["id"])
        if not self._skill_unlocked(user["id"], skill, playable):
            raise AppError("This skill is still locked", "locked", 403)
        infinite = lesson["heart_mode"] == "infinite"
        wallet = self._wallet(user["id"])
        if not infinite and int(wallet["hearts"]) <= 0:
            raise AppError("Out of hearts", "out_of_hearts", 403)
        exercises = [row for row in self.store.exercises_for_lesson(lesson_id) if row.get("is_published", True)]
        stems = [self._stem(row) for row in exercises]
        session = self.store.create_session(
            {
                "user_id": user["id"],
                "lesson_id": lesson_id,
                "hearts_start": wallet["hearts"],
                "status": "active",
            }
        )
        progress = self.store.get_lesson_progress(user["id"], lesson_id) or {
            "user_id": user["id"],
            "lesson_id": lesson_id,
            "status": "in_progress",
            "mistake_count": 0,
        }
        progress["status"] = "in_progress" if progress.get("status") != "completed" else progress["status"]
        self.store.save_lesson_progress(progress)
        return {
            "session_id": session["id"],
            "heart_mode": lesson["heart_mode"],
            "hearts": wallet["hearts"],
            "exercises": stems,
        }

    def attempt(self, user: dict, session_id: str, exercise_id: str, submitted: dict) -> dict:
        session = self._own_session(user, session_id)
        if session["status"] != "active":
            raise AppError("This session is no longer active", "session_closed", 409)
        exercise = self.store.get_exercise(exercise_id)
        if not exercise or exercise["lesson_id"] != session["lesson_id"]:
            raise AppError("Exercise not in this session", "not_found", 404)
        prior = self.store.attempts_for_session(session_id)
        duplicate = next(
            (row for row in reversed(prior) if row["exercise_id"] == exercise_id and row["submitted"] == submitted),
            None,
        )
        if duplicate:
            return self._attempt_response(user, session, exercise, duplicate, replay=True)
        lesson = self.store.get_lesson(session["lesson_id"])
        result = grade(exercise["type"], exercise.get("payload") or {}, submitted or {})
        infinite = lesson["heart_mode"] == "infinite"
        already_correct = any(row["exercise_id"] == exercise_id and row["is_correct"] for row in prior)
        first_wrong = not any(row["exercise_id"] == exercise_id and not row["is_correct"] for row in prior)
        hint = bool((submitted or {}).get("hint_used"))
        xp = 0
        if result.correct and not already_correct:
            xp = int(exercise.get("xp") or 10)
            if hint:
                xp = max(1, xp // 2)
        wallet = self._wallet(user["id"])
        if (not result.correct) and first_wrong:
            session["mistake_count"] = int(session.get("mistake_count") or 0) + 1
            if not infinite:
                wallet["hearts"] = max(0, int(wallet["hearts"]) - 1)
                wallet["hearts_updated_at"] = self.now()
                self.store.save_wallet(wallet)
        course_id = self._course_id_of_lesson(lesson["id"])
        if xp:
            self._grant_xp(user, xp, "exercise", course_id, exercise_id)
            session["xp_earned"] = int(session.get("xp_earned") or 0) + xp
        if (not infinite) and int(wallet["hearts"]) <= 0 and not result.correct:
            session["status"] = "out_of_hearts"
            session["hearts_end"] = 0
        self.store.save_session(session)
        stored = self.store.add_attempt(
            {
                "session_id": session_id,
                "user_id": user["id"],
                "exercise_id": exercise_id,
                "submitted": submitted or {},
                "is_correct": result.correct,
                "xp_awarded": xp,
            }
        )
        stored["_presentation"] = result.presentation
        stored["_explanation"] = result.explanation
        stored["_note"] = result.normalization_note
        newly = self._record_mastery(user, session, exercise, result.correct, prior)
        response = self._attempt_response(user, session, exercise, stored, replay=False)
        response["correct_answer_presentation"] = result.presentation
        response["explanation"] = result.explanation
        response["normalization_note"] = result.normalization_note
        response["newly_mastered"] = newly
        return response

    def complete(self, user: dict, lesson_id: str, session_id: str) -> dict:
        session = self._own_session(user, session_id)
        if session["lesson_id"] != lesson_id:
            raise AppError("Session does not match this lesson", "not_found", 404)
        if session["status"] == "completed":
            raise AppError("Lesson already completed", "already_complete", 409)
        exercises = [row for row in self.store.exercises_for_lesson(lesson_id) if row.get("is_published", True)]
        attempts = self.store.attempts_for_session(session_id)
        correct_ids = {row["exercise_id"] for row in attempts if row["is_correct"]}
        finished = all(row["id"] in correct_ids for row in exercises)
        wallet = self._wallet(user["id"])
        if not finished:
            if session["status"] == "out_of_hearts" or int(wallet["hearts"]) <= 0:
                session["status"] = "out_of_hearts"
                session["completed_at"] = self.now()
                session["hearts_end"] = wallet["hearts"]
                self.store.save_session(session)
                return {
                    "status": "out_of_hearts",
                    "xp_earned": int(session.get("xp_earned") or 0),
                    "xp_breakdown": {"exercises": int(session.get("xp_earned") or 0), "lesson_bonus": 0, "perfect": 0},
                    "gems_awarded": 0,
                    "perfect": False,
                    "hearts_remaining": wallet["hearts"],
                    "achievements": [],
                    "unlocked_skills": [],
                    "newly_mastered": [],
                }
            raise AppError("Finish every exercise before completing the lesson", "incomplete", 400)
        perfect = int(session.get("mistake_count") or 0) == 0
        course_id = self._course_id_of_lesson(lesson_id)
        self._grant_xp(user, LESSON_BONUS_XP, "lesson_bonus", course_id, session_id)
        if perfect:
            self._grant_xp(user, PERFECT_BONUS_XP, "perfect", course_id, session_id)
        gems = LESSON_GEMS + (PERFECT_GEMS if perfect else 0)
        wallet = self._wallet(user["id"])
        wallet["gems"] = int(wallet["gems"]) + gems
        self.store.save_wallet(wallet)
        self.store.save_lesson_progress(
            {
                "user_id": user["id"],
                "lesson_id": lesson_id,
                "status": "completed",
                "mistake_count": int(session.get("mistake_count") or 0),
                "high_score": int(session.get("xp_earned") or 0) + LESSON_BONUS_XP + (PERFECT_BONUS_XP if perfect else 0),
                "completed_at": self.now(),
            }
        )
        unlocked = self._refresh_crown(user["id"], lesson_id)
        self._seed_reviews(user, lesson_id, course_id)
        achievements = self._award_achievements(user, perfect_now=perfect)
        session["status"] = "completed"
        session["completed_at"] = self.now()
        session["hearts_end"] = wallet["hearts"]
        session["xp_earned"] = int(session.get("xp_earned") or 0) + LESSON_BONUS_XP + (PERFECT_BONUS_XP if perfect else 0)
        self.store.save_session(session)
        fresh = self.store.get_streak(user["id"])
        today = local_today(self.now(), user["timezone"])
        daily = self.store.xp_on_local_date(user["id"], today, user["timezone"])
        return {
            "status": "completed",
            "xp_earned": session["xp_earned"],
            "xp_breakdown": {
                "exercises": int(session["xp_earned"]) - LESSON_BONUS_XP - (PERFECT_BONUS_XP if perfect else 0),
                "lesson_bonus": LESSON_BONUS_XP,
                "perfect": PERFECT_BONUS_XP if perfect else 0,
            },
            "gems_awarded": gems,
            "perfect": perfect,
            "hearts_remaining": wallet["hearts"],
            "streak": {"current_count": fresh["current_count"], "longest_count": fresh["longest_count"]},
            "daily_goal_met": daily >= int(user["daily_goal_xp"]),
            "daily_xp": daily,
            "achievements": achievements,
            "unlocked_skills": unlocked,
            "newly_mastered": [],
        }

    def abandon(self, user: dict, session_id: str) -> dict:
        session = self._own_session(user, session_id)
        if session["status"] == "active":
            session["status"] = "abandoned"
            session["completed_at"] = self.now()
            self.store.save_session(session)
        return {"status": session["status"]}

    # --- economy ---------------------------------------------------------

    def progress(self, user: dict, course_slug: str) -> dict:
        return {
            "path": self.course_path(user, course_slug),
            "lifetime_xp": self.store.lifetime_xp(user["id"]),
            "week_xp": self._week_xp(user["id"]),
        }

    def xp_summary(self, user: dict) -> dict:
        today = local_today(self.now(), user["timezone"])
        return {
            "today": self.store.xp_on_local_date(user["id"], today, user["timezone"]),
            "week": self._week_xp(user["id"]),
            "lifetime": self.store.lifetime_xp(user["id"]),
        }

    def refill_hearts(self, user: dict) -> dict:
        wallet = self._wallet(user["id"])
        cost = self.settings.gems_heart_refill_cost
        if int(wallet["hearts"]) >= int(wallet["hearts_max"]):
            raise AppError("Hearts are already full", "hearts_full", 400)
        if int(wallet["gems"]) < cost:
            raise AppError("Not enough gems", "insufficient_gems", 400)
        wallet["gems"] = int(wallet["gems"]) - cost
        wallet["hearts"] = int(wallet["hearts_max"])
        wallet["hearts_updated_at"] = self.now()
        self.store.save_wallet(wallet)
        return wallet

    def buy_freeze(self, user: dict) -> dict:
        wallet = self._wallet(user["id"])
        cost = self.settings.gems_streak_freeze_cost
        if int(wallet["streak_freezes"]) >= self.settings.streak_freeze_max:
            raise AppError("You can hold only two streak freezes", "freeze_cap", 400)
        if int(wallet["gems"]) < cost:
            raise AppError("Not enough gems", "insufficient_gems", 400)
        wallet["gems"] = int(wallet["gems"]) - cost
        wallet["streak_freezes"] = int(wallet["streak_freezes"]) + 1
        self.store.save_wallet(wallet)
        return wallet

    def streak_view(self, user: dict) -> dict:
        self._open_streak(user)
        return self.me(user)["streak"]

    # --- review ----------------------------------------------------------

    def review_queue(self, user: dict, course_slug: str, limit: int = 15) -> list[dict]:
        course = self._published_course(course_slug)
        cards = self.store.due_cards(user["id"], course["id"], self.now())[:limit]
        return [self._review_stem(card) for card in cards]

    def review_start(self, user: dict, course_slug: str, limit: int = 10) -> dict:
        queue = self.review_queue(user, course_slug, limit)
        lesson = self.store.get_lesson_by_slug("ls-review-pool")
        session_id = None
        if lesson:
            wallet = self._wallet(user["id"])
            session = self.store.create_session(
                {"user_id": user["id"], "lesson_id": lesson["id"], "hearts_start": wallet["hearts"], "status": "active"}
            )
            session_id = session["id"]
        return {"session_id": session_id, "exercises": queue}

    def review_grade(self, user: dict, card_id: str, submitted: dict | None, grade_value: int | None) -> dict:
        card = self.store.get_card(card_id)
        if not card or card["user_id"] != user["id"]:
            raise AppError("Card not found", "not_found", 404)
        lexeme = self.store.get_lexeme(card["lexeme_id"])
        senses = self.store.senses_for(lexeme["id"]) if lexeme else []
        gloss = senses[0]["gloss"] if senses else ""
        if grade_value is None:
            option_id = str((submitted or {}).get("option_id") or "")
            text = str((submitted or {}).get("text") or "")
            correct = option_id == _review_option_id(card["id"]) or (
                bool(gloss) and text.casefold().strip() == gloss.casefold().strip()
            )
            hint = bool((submitted or {}).get("hint_used"))
            if not correct:
                grade_value = 0
            elif hint:
                grade_value = 1
            else:
                grade_value = 2
        else:
            correct = grade_value >= 1
        updated = apply_sm2(card, int(grade_value), self.now())
        self.store.save_card(updated)
        xp = REVIEW_XP if grade_value >= 1 else 0
        if xp:
            self._grant_xp(user, xp, "review", card.get("course_id"), card_id)
        achievements = self._award_achievements(user, perfect_now=False)
        return {
            "correct": grade_value >= 1,
            "xp_awarded": xp,
            "due_at": updated["due_at"],
            "presentation": gloss,
            "explanation": f"{lexeme['lemma']} — {gloss}" if lexeme else gloss,
            "achievements": achievements,
        }

    # --- leaderboard -----------------------------------------------------

    def leaderboard(self, user: dict, scope: str) -> dict:
        since = _week_start(self.now())
        totals = {row["user_id"]: row["xp"] for row in self.store.weekly_xp_rows(since)}
        if user["id"] not in totals:
            totals[user["id"]] = 0
        if scope == "friends":
            allowed = {user["id"]}
            for row in self.store.friendships_of(user["id"]):
                if row["status"] != "accepted":
                    continue
                allowed.add(row["friend_id"] if row["user_id"] == user["id"] else row["user_id"])
            totals = {uid: xp for uid, xp in totals.items() if uid in allowed}
        ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
        rows = []
        me_row = None
        leagues = sorted(self.store.list_leagues(), key=lambda row: row["sort_order"])
        for index, (uid, xp) in enumerate(ranked, start=1):
            profile = self.store.get_profile(uid) or {"display_name": "Learner", "username": None, "avatar_url": None}
            tier = _tier_for(leagues, xp)
            row = {
                "rank": index,
                "user_id": uid,
                "display_name": profile.get("display_name"),
                "username": profile.get("username"),
                "avatar_url": profile.get("avatar_url"),
                "xp": xp,
                "tier": tier,
            }
            if index <= 50:
                rows.append(row)
            if uid == user["id"]:
                me_row = row
        return {"scope": scope, "rows": rows, "me": me_row}

    def add_friend(self, user: dict, username: str) -> dict:
        match = self.store.profile_by_username(username)
        if not match:
            raise AppError("No learner has that username", "not_found", 404)
        return self.store.add_friendship(user["id"], match["id"], "pending")

    def accept_friend(self, user: dict, other_id: str) -> dict:
        return self.store.accept_friendship(user["id"], other_id)

    # --- internals -------------------------------------------------------

    def _wallet(self, user_id: str) -> dict:
        wallet = regenerate(self.store.get_wallet(user_id), self.now(), self.settings.hearts_regen_minutes)
        if wallet != self.store.get_wallet(user_id):
            self.store.save_wallet(wallet)
        return self.store.get_wallet(user_id)

    def _open_streak(self, user: dict) -> None:
        wallet = self._wallet(user["id"])
        streak = on_open(
            self.store.get_streak(user["id"]),
            local_today(self.now(), user["timezone"]),
            int(wallet["streak_freezes"]),
        )
        streak["last_timezone"] = user["timezone"]
        self.store.save_streak(streak)

    def _grant_xp(self, user: dict, amount: int, reason: str, course_id: str | None, source_id: str | None) -> None:
        if amount:
            self.store.add_xp(user["id"], amount, reason, course_id, source_id, self.now())
        self._maybe_daily_goal(user, course_id)

    def _maybe_daily_goal(self, user: dict, course_id: str | None) -> None:
        today = local_today(self.now(), user["timezone"])
        total = self.store.xp_on_local_date(user["id"], today, user["timezone"])
        if total < int(user["daily_goal_xp"]):
            return
        if self.store.has_xp_reason_on_date(user["id"], "daily_goal", today, user["timezone"]):
            return
        self.store.add_xp(user["id"], 0, "daily_goal", course_id, None, self.now())
        wallet = self._wallet(user["id"])
        wallet["gems"] = int(wallet["gems"]) + DAILY_GOAL_GEMS
        streak, consumed = on_goal_met(
            self.store.get_streak(user["id"]),
            today,
            int(wallet["streak_freezes"]),
        )
        if consumed:
            wallet["streak_freezes"] = int(wallet["streak_freezes"]) - consumed
        self.store.save_wallet(wallet)
        streak["last_timezone"] = user["timezone"]
        self.store.save_streak(streak)

    def _own_session(self, user: dict, session_id: str) -> dict:
        session = self.store.get_session(session_id)
        if not session or session["user_id"] != user["id"]:
            raise AppError("Session not found", "not_found", 404)
        return session

    def _stem(self, exercise: dict) -> dict:
        payload = exercise.get("payload") or {}
        guides = []
        for slug in payload.get("script_units") or []:
            unit = self.store.get_script_unit_by_slug(slug)
            if unit:
                guides.append(public_guide(unit))
        audio_url = exercise.get("audio_url")
        audio_key = payload.get("audio_key")
        if not audio_url and audio_key:
            media = self.store.get_media(audio_key)
            if media:
                audio_url = media.get("audio_url")
        return to_client_stem(exercise, guides, audio_url)

    def _attempt_response(self, user, session, exercise, attempt, replay: bool) -> dict:
        wallet = self._wallet(user["id"])
        lesson = self.store.get_lesson(session["lesson_id"])
        return {
            "correct": attempt["is_correct"],
            "xp_awarded": 0 if replay else attempt["xp_awarded"],
            "hearts_remaining": wallet["hearts"],
            "hearts_infinite": lesson["heart_mode"] == "infinite",
            "correct_answer_presentation": attempt.get("_presentation", ""),
            "explanation": attempt.get("_explanation", ""),
            "normalization_note": attempt.get("_note"),
            "newly_mastered": [],
            "session_status": session["status"],
            "retry": not attempt["is_correct"],
        }

    def _record_mastery(self, user, session, exercise, correct: bool, prior: list[dict]) -> list[dict]:
        payload = exercise.get("payload") or {}
        targets = list(payload.get("script_units") or [])
        full_credit = bool(targets)
        if not targets and correct:
            for part in segment_aksharas(str(payload.get("glyph") or "")):
                targets.extend(part["unit_slugs"])
            full_credit = False
        if not targets:
            return []
        first_try = not any(row["exercise_id"] == exercise["id"] for row in prior)
        day = local_today(self.now(), user["timezone"])
        newly = []
        seen: set[str] = set()
        for slug in targets:
            if slug in seen:
                continue
            seen.add(slug)
            unit = self.store.get_script_unit_by_slug(slug)
            if not unit:
                continue
            current = self.store.get_mastery(user["id"], unit["id"]) or blank_mastery(user["id"], unit["id"])
            was = bool(current.get("is_mastered"))
            updated = apply_evidence(
                current,
                correct=correct,
                first_try=first_try,
                exercise_type=exercise["type"],
                session_id=session["id"],
                local_day=day,
                full_credit=full_credit,
                now=self.now(),
            )
            self.store.save_mastery(updated)
            if updated["is_mastered"] and not was:
                guide = public_guide(unit)
                newly.append(guide)
        return newly

    def _playable_skills(self, course_id: str) -> list[dict]:
        skills = []
        for unit in self.store.units_for_course(course_id):
            if not unit.get("is_published"):
                continue
            for skill in self.store.skills_for_unit(unit["id"]):
                if skill.get("is_published"):
                    skills.append(skill)
        return skills

    def _path_lessons(self, skill_id: str) -> list[dict]:
        return [
            lesson
            for lesson in self.store.lessons_for_skill(skill_id)
            if lesson.get("is_published") and lesson.get("lesson_kind") != "review"
        ]

    def _skill_unlocked(self, user_id: str, skill: dict, playable: list[dict]) -> bool:
        index = next((i for i, row in enumerate(playable) if row["id"] == skill["id"]), None)
        if index is None:
            return False
        if index == 0:
            return True
        return self._skill_done(user_id, playable[index - 1])

    def _skill_done(self, user_id: str, skill: dict) -> bool:
        progress = self.store.get_skill_progress(user_id, skill["id"])
        if progress and int(progress.get("crown_level") or 0) >= 1:
            return True
        lessons = self._path_lessons(skill["id"])
        if not lessons:
            return False
        for lesson in lessons:
            row = self.store.get_lesson_progress(user_id, lesson["id"])
            if not row or row.get("status") != "completed":
                return False
        return True

    def _refresh_crown(self, user_id: str, lesson_id: str) -> list[dict]:
        lesson = self.store.get_lesson(lesson_id)
        skill = self.store.get_skill(lesson["skill_id"])
        lessons = self._path_lessons(skill["id"])
        done = 0
        for item in lessons:
            row = self.store.get_lesson_progress(user_id, item["id"])
            if row and row.get("status") == "completed":
                done += 1
        progress = self.store.get_skill_progress(user_id, skill["id"]) or {
            "user_id": user_id,
            "skill_id": skill["id"],
            "crown_level": 0,
            "completed_lessons": 0,
        }
        before = int(progress.get("crown_level") or 0)
        progress["completed_lessons"] = done
        progress["last_practiced_at"] = self.now()
        if done == len(lessons) and lessons:
            progress["crown_level"] = max(before, 1)
        self.store.save_skill_progress(progress)
        if before < 1 and int(progress["crown_level"]) >= 1:
            unit = self.store.get_unit(skill["unit_id"])
            playable = self._playable_skills(unit["course_id"])
            index = next(i for i, row in enumerate(playable) if row["id"] == skill["id"])
            if index + 1 < len(playable):
                nxt = playable[index + 1]
                return [{"id": nxt["id"], "slug": nxt["slug"], "title": nxt["title"]}]
        return []

    def _seed_reviews(self, user: dict, lesson_id: str, course_id: str | None) -> None:
        if not course_id:
            return
        slugs: list[str] = []
        for exercise in self.store.exercises_for_lesson(lesson_id):
            for tag in exercise.get("tags") or []:
                if str(tag).startswith("lexeme:"):
                    slugs.append(str(tag).split(":", 1)[1])
        for slug in dict.fromkeys(slugs):
            lexeme = self.store.lexeme_by_slug("sa", slug)
            if not lexeme:
                continue
            existing = [
                card
                for card in self.store.review_cards(user["id"], course_id)
                if card.get("lexeme_id") == lexeme["id"]
            ]
            if existing:
                continue
            fields = new_card_fields(self.now())
            self.store.save_card(
                {
                    "user_id": user["id"],
                    "lexeme_id": lexeme["id"],
                    "course_id": course_id,
                    **fields,
                }
            )

    def _award_achievements(self, user: dict, perfect_now: bool) -> list[dict]:
        unlocked_now = []
        owned = set(self.store.user_achievement_ids(user["id"]))
        for _ in range(2):
            ctx = self._achievement_context(user, perfect_now)
            for achievement in self.store.list_achievements():
                if achievement["id"] in owned:
                    continue
                if not rule_met(achievement.get("rule") or {}, ctx):
                    continue
                self.store.unlock_achievement(user["id"], achievement["id"])
                owned.add(achievement["id"])
                xp = int(achievement.get("xp_reward") or 0)
                gems = int(achievement.get("gem_reward") or 0)
                if xp:
                    self.store.add_xp(user["id"], xp, "achievement", None, achievement["id"], self.now())
                if gems:
                    wallet = self._wallet(user["id"])
                    wallet["gems"] = int(wallet["gems"]) + gems
                    self.store.save_wallet(wallet)
                unlocked_now.append(
                    {"slug": achievement["slug"], "title": achievement["title"], "xp": xp, "gems": gems}
                )
        return unlocked_now

    def _achievement_context(self, user: dict, perfect_now: bool) -> dict:
        progress = self.store.list_lesson_progress(user["id"])
        lessons_completed = sum(1 for row in progress if row.get("status") == "completed")
        completed_skills = []
        completed_units = []
        for course in self.store.list_courses(include_unpublished=True):
            for unit in self.store.units_for_course(course["id"]):
                skills = [skill for skill in self.store.skills_for_unit(unit["id"]) if skill.get("is_published")]
                if skills and all(self._skill_done(user["id"], skill) for skill in skills):
                    completed_units.append(unit["slug"])
                for skill in skills:
                    if self._skill_done(user["id"], skill):
                        completed_skills.append(skill["slug"])
        mastered_rows = [row for row in self.store.mastery_rows(user["id"]) if row.get("is_mastered")]
        mastered_ids = {row["script_unit_id"] for row in mastered_rows}
        gates = [
            unit
            for unit in self.store.list_script_units()
            if unit.get("is_mastery_gate") and unit["kind"] in {"vowel", "consonant"}
        ]
        script_reader = bool(gates) and all(unit["id"] in mastered_ids for unit in gates)
        words = sum(1 for card in self.store.review_cards(user["id"]) if int(card.get("repetitions") or 0) >= 1)
        return {
            "lessons_completed": lessons_completed,
            "completed_skill_slugs": completed_skills,
            "completed_unit_slugs": completed_units,
            "streak": int(self.store.get_streak(user["id"]).get("current_count") or 0),
            "lifetime_xp": self.store.lifetime_xp(user["id"]),
            "perfect_now": perfect_now,
            "words_reviewed": words,
            "letters_mastered": len(mastered_rows),
            "script_reader": script_reader,
        }

    def _review_stem(self, card: dict) -> dict:
        lexeme = self.store.get_lexeme(card["lexeme_id"])
        senses = self.store.senses_for(lexeme["id"]) if lexeme else []
        gloss = senses[0]["gloss"] if senses else (lexeme or {}).get("lemma_latin") or ""
        distractors = self.store.glosses_except(lexeme["id"], 3) if lexeme else []
        while len(distractors) < 3:
            distractors.append(f"another meaning {len(distractors) + 1}")
        correct_id = _review_option_id(card["id"])
        options = [{"id": correct_id, "label": gloss}] + [
            {"id": f"d{i}", "label": text} for i, text in enumerate(distractors[:3])
        ]
        random.Random(card["id"]).shuffle(options)
        exercise = {
            "id": card["id"],
            "slug": (lexeme or {}).get("slug"),
            "type": "listen_choice",
            "xp": REVIEW_XP,
            "tags": ["review"],
            "audio_url": (lexeme or {}).get("audio_url"),
            "payload": {
                "prompt": {"en": "Choose the meaning you hear.", "sa": (lexeme or {}).get("lemma")},
                "audio_key": (lexeme or {}).get("audio_key"),
                "options": options,
                "correct_option_id": correct_id,
                "explanation": {"en": gloss},
                "script_units": [],
            },
        }
        stem = to_client_stem(exercise, [], (lexeme or {}).get("audio_url"))
        stem["card_id"] = card["id"]
        return stem

    def _course_id_of_lesson(self, lesson_id: str) -> str | None:
        lesson = self.store.get_lesson(lesson_id)
        if not lesson:
            return None
        skill = self.store.get_skill(lesson["skill_id"])
        unit = self.store.get_unit(skill["unit_id"])
        return unit["course_id"]

    def _published_course(self, slug: str) -> dict:
        course = self.store.get_course_by_slug(slug)
        if not course or not course.get("is_published"):
            raise AppError("Course not found", "not_found", 404)
        return course

    def _week_xp(self, user_id: str) -> int:
        since = _week_start(self.now())
        return sum(row["xp"] for row in self.store.weekly_xp_rows(since) if row["user_id"] == user_id)


def _clean_name(value: str) -> str:
    cleaned = "".join(ch for ch in value if ch.isprintable() and ch not in "\u202a\u202b\u202c\u202d\u202e")
    cleaned = cleaned.strip()
    if not cleaned or len(cleaned) > 40:
        raise AppError("Display name must be 1–40 characters", "invalid_name", 422)
    if cleaned.casefold() in RESERVED_NAMES:
        raise AppError("Choose a different display name", "invalid_name", 422)
    return cleaned


def _is_staff(user: dict | None) -> bool:
    return bool(user and user.get("role") in {"admin", "author"})


def _week_start(now: datetime) -> datetime:
    moment = now.astimezone(UTC)
    start = moment - timedelta(days=moment.weekday())
    return start.replace(hour=0, minute=0, second=0, microsecond=0)


def _review_option_id(card_id: str) -> str:
    return hashlib.sha1(f"review:{card_id}".encode()).hexdigest()[:10]


def _tier_for(leagues: list[dict], xp: int) -> str | None:
    current = None
    for league in leagues:
        if xp >= int(league.get("min_xp") or 0):
            current = league["title"]
    return current
