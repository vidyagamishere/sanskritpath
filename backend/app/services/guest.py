"""Guest preview: the first lessons of a course, playable without an account.

Everything here is read-only and stateless. Guests never write to the
database; their progress lives in the browser until they sign up, and
``import_progress`` then credits the preview lessons to the new account.
"""

from __future__ import annotations

from app.core.errors import AppError
from app.services.grading import grade
from app.services.learning import LearningService

GUEST_PREVIEW_LESSONS = 5


class GuestService:
    def __init__(self, learning: LearningService, limit: int = GUEST_PREVIEW_LESSONS) -> None:
        self.learning = learning
        self.store = learning.store
        self.limit = max(0, int(limit))

    # --- preview scope -------------------------------------------------

    def preview_lessons(self, course_slug: str) -> list[dict]:
        course = self.store.get_course_by_slug(course_slug)
        if not course or not course.get("is_published"):
            raise AppError("Course not found", "not_found", 404)
        lessons: list[dict] = []
        for skill in self.learning._playable_skills(course["id"]):
            for lesson in self.learning._path_lessons(skill["id"]):
                if len(lessons) >= self.limit:
                    return lessons
                lessons.append(lesson)
        return lessons

    def preview(self, course_slug: str) -> dict:
        lessons = self.preview_lessons(course_slug)
        return {
            "course_slug": course_slug,
            "limit": self.limit,
            "lesson_ids": [lesson["id"] for lesson in lessons],
            "lessons": [
                {"id": lesson["id"], "slug": lesson["slug"], "title": lesson["title"], "skill_id": lesson["skill_id"]}
                for lesson in lessons
            ],
        }

    def _preview_lesson(self, course_slug: str, lesson_id: str) -> dict:
        lesson = next((row for row in self.preview_lessons(course_slug) if row["id"] == lesson_id), None)
        if not lesson:
            raise AppError("Create a free account to keep going", "guest_locked", 403)
        return lesson

    def _exercises(self, lesson_id: str) -> list[dict]:
        return [row for row in self.store.exercises_for_lesson(lesson_id) if row.get("is_published", True)]

    # --- playing ---------------------------------------------------------

    def lesson(self, course_slug: str, lesson_id: str) -> dict:
        lesson = self._preview_lesson(course_slug, lesson_id)
        return {
            "lesson_id": lesson["id"],
            "title": lesson["title"],
            "heart_mode": lesson["heart_mode"],
            "exercises": [self.learning._stem(row) for row in self._exercises(lesson["id"])],
        }

    def grade(self, course_slug: str, lesson_id: str, exercise_id: str, submitted: dict) -> dict:
        lesson = self._preview_lesson(course_slug, lesson_id)
        exercise = next((row for row in self._exercises(lesson["id"]) if row["id"] == exercise_id), None)
        if not exercise:
            raise AppError("Exercise not in this lesson", "not_found", 404)
        result = grade(exercise["type"], exercise.get("payload") or {}, submitted or {})
        xp = int(exercise.get("xp") or 10) if result.correct else 0
        if result.correct and (submitted or {}).get("hint_used"):
            xp = max(1, xp // 2)
        return {
            "correct": result.correct,
            "xp_awarded": xp,
            "correct_answer_presentation": result.presentation,
            "explanation": result.explanation,
            "normalization_note": result.normalization_note,
        }

    # --- after sign-up -----------------------------------------------------

    def import_progress(self, user: dict, course_slug: str, lesson_ids: list[str]) -> dict:
        """Credit preview lessons a guest finished.

        Only preview lessons count, each at most once. The account receives the
        sum of those exercises' XP and nothing else: no lesson-completion bonus,
        no perfect bonus, and no gems. XP is recorded directly so a daily-goal
        or achievement reward cannot add gems on the way in.
        """
        preview = self.preview_lessons(course_slug)
        wanted = {str(item) for item in lesson_ids or []}
        course = self.store.get_course_by_slug(course_slug)
        self.store.enroll(user["id"], course["id"])
        imported: list[str] = []
        xp_total = 0
        for lesson in preview:
            if lesson["id"] not in wanted:
                continue
            existing = self.store.get_lesson_progress(user["id"], lesson["id"])
            if existing and existing.get("status") == "completed":
                continue
            xp = sum(int(row.get("xp") or 10) for row in self._exercises(lesson["id"]))
            self.learning._open_streak(user)
            if xp:
                self.store.add_xp(user["id"], xp, "guest_import", course["id"], lesson["id"], self.learning.now())
            self.store.save_lesson_progress(
                {
                    "user_id": user["id"],
                    "lesson_id": lesson["id"],
                    "status": "completed",
                    "mistake_count": 0,
                    "high_score": xp,
                    "completed_at": self.learning.now(),
                }
            )
            self.learning._refresh_crown(user["id"], lesson["id"])
            self.learning._seed_reviews(user, lesson["id"], course["id"])
            imported.append(lesson["id"])
            xp_total += xp
        return {"course_slug": course_slug, "imported_lesson_ids": imported, "xp_awarded": xp_total}
