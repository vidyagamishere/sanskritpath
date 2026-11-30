/**
 * Guest preview: progress kept in this browser until the visitor signs up.
 * Nothing here talks to the database directly; the API endpoints under
 * /api/v1/guest are read-only and grading is stateless.
 */
import { api, defaultCourse } from "@/lib/api";
import type { GradeResponse, Stem } from "@/lib/types";

export const GUEST_KEY = "sp_guest_progress_v1";
export const GUEST_HEARTS_MAX = 5;

export interface GuestProgress {
  completedLessonIds: string[];
  xp: number;
  streak: number;
  lastActiveDate: string | null;
  hearts: number;
}

export function emptyGuestProgress(): GuestProgress {
  return { completedLessonIds: [], xp: 0, streak: 0, lastActiveDate: null, hearts: GUEST_HEARTS_MAX };
}

function storage(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}

export function loadGuestProgress(): GuestProgress {
  const raw = storage()?.getItem(GUEST_KEY);
  if (!raw) return emptyGuestProgress();
  try {
    const parsed = JSON.parse(raw) as Partial<GuestProgress>;
    return {
      completedLessonIds: Array.isArray(parsed.completedLessonIds) ? parsed.completedLessonIds.filter((id) => typeof id === "string") : [],
      xp: Number.isFinite(parsed.xp) ? Number(parsed.xp) : 0,
      streak: Number.isFinite(parsed.streak) ? Number(parsed.streak) : 0,
      lastActiveDate: typeof parsed.lastActiveDate === "string" ? parsed.lastActiveDate : null,
      hearts: Number.isFinite(parsed.hearts) ? Math.max(0, Math.min(GUEST_HEARTS_MAX, Number(parsed.hearts))) : GUEST_HEARTS_MAX,
    };
  } catch {
    return emptyGuestProgress();
  }
}

export function saveGuestProgress(progress: GuestProgress) {
  storage()?.setItem(GUEST_KEY, JSON.stringify(progress));
}

export function clearGuestProgress() {
  storage()?.removeItem(GUEST_KEY);
}

export function hasGuestProgress(progress = loadGuestProgress()) {
  return progress.completedLessonIds.length > 0 || progress.xp > 0;
}

export function localDate(now = new Date()) {
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function dayBefore(date: string) {
  const [y, m, d] = date.split("-").map(Number);
  return localDate(new Date(y, m - 1, d - 1));
}

/** Record a finished lesson: XP, a day streak, and the lesson as completed. */
export function recordGuestLesson(progress: GuestProgress, lessonId: string, xp: number, now = new Date()): GuestProgress {
  const today = localDate(now);
  let streak = progress.streak;
  if (progress.lastActiveDate === today) streak = Math.max(1, streak);
  else if (progress.lastActiveDate && dayBefore(today) === progress.lastActiveDate) streak += 1;
  else streak = 1;
  const completed = progress.completedLessonIds.includes(lessonId)
    ? progress.completedLessonIds
    : [...progress.completedLessonIds, lessonId];
  return { ...progress, completedLessonIds: completed, xp: progress.xp + Math.max(0, xp), streak, lastActiveDate: today };
}

/** Hearts are local for guests. Only standard (non-infinite) lessons spend them. */
export function spendGuestHeart(progress: GuestProgress, heartMode: string): GuestProgress {
  if (heartMode === "infinite") return progress;
  return { ...progress, hearts: Math.max(0, progress.hearts - 1) };
}

// --- API -----------------------------------------------------------------

export interface GuestPreview {
  course_slug: string;
  limit: number;
  lesson_ids: string[];
  lessons: { id: string; slug: string; title: string; skill_id: string }[];
}

export interface GuestLesson {
  lesson_id: string;
  title: string;
  heart_mode: string;
  exercises: Stem[];
}

export interface GuestGrade {
  correct: boolean;
  xp_awarded: number;
  correct_answer_presentation: string;
  explanation: string;
  normalization_note?: string | null;
}

export function fetchGuestPreview(course = defaultCourse) {
  return api<GuestPreview>(`/api/v1/guest/courses/${course}/preview`);
}

export function fetchGuestLesson(lessonId: string, course = defaultCourse) {
  return api<GuestLesson>(`/api/v1/guest/courses/${course}/lessons/${lessonId}`);
}

export function gradeAsGuest(lessonId: string, exerciseId: string, submitted: Record<string, unknown>, course = defaultCourse) {
  return api<GuestGrade>("/api/v1/guest/grade", {
    method: "POST",
    body: JSON.stringify({ course_slug: course, lesson_id: lessonId, exercise_id: exerciseId, submitted }),
  });
}

/** Shape a stateless guest grade like the signed-in response the lesson player expects. */
export function toGradeResponse(result: GuestGrade, hearts: number, heartMode: string): GradeResponse {
  const infinite = heartMode === "infinite";
  return {
    correct: result.correct,
    xp_awarded: result.xp_awarded,
    hearts_remaining: infinite ? GUEST_HEARTS_MAX : hearts,
    hearts_infinite: infinite,
    correct_answer_presentation: result.correct_answer_presentation,
    explanation: result.explanation,
    session_status: !infinite && hearts <= 0 && !result.correct ? "out_of_hearts" : "active",
    retry: !result.correct,
    newly_mastered: [],
  };
}

let migrating: Promise<void> | null = null;

/**
 * After sign-in, credit the guest's finished preview lessons to the account.
 * Keeps the local copy if the server can't take it yet (older API), so a
 * later visit can try again.
 */
export function migrateGuestProgress(course = defaultCourse): Promise<void> {
  if (migrating) return migrating;
  const progress = loadGuestProgress();
  if (!progress.completedLessonIds.length) return Promise.resolve();
  migrating = api<{ imported_lesson_ids: string[] }>("/api/v1/me/import-guest-progress", {
    method: "POST",
    body: JSON.stringify({ course_slug: course, completed_lesson_ids: progress.completedLessonIds }),
  })
    .then(() => clearGuestProgress())
    .catch(() => undefined)
    .finally(() => {
      migrating = null;
    });
  return migrating;
}
