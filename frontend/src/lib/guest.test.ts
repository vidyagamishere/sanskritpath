import {
  GUEST_KEY,
  clearGuestProgress,
  emptyGuestProgress,
  hasGuestProgress,
  loadGuestProgress,
  recordGuestLesson,
  saveGuestProgress,
  spendGuestHeart,
  toGradeResponse,
} from "@/lib/guest";

describe("guest progress", () => {
  beforeEach(() => localStorage.clear());

  it("starts empty and survives a reload through localStorage", () => {
    expect(loadGuestProgress()).toEqual(emptyGuestProgress());
    expect(hasGuestProgress()).toBe(false);
    const next = recordGuestLesson(emptyGuestProgress(), "lesson-1", 25, new Date(2026, 10, 29, 10));
    saveGuestProgress(next);
    expect(loadGuestProgress()).toMatchObject({ completedLessonIds: ["lesson-1"], xp: 25, streak: 1, lastActiveDate: "2026-11-29" });
    expect(hasGuestProgress()).toBe(true);
    clearGuestProgress();
    expect(localStorage.getItem(GUEST_KEY)).toBeNull();
  });

  it("ignores corrupt storage", () => {
    localStorage.setItem(GUEST_KEY, "{not json");
    expect(loadGuestProgress()).toEqual(emptyGuestProgress());
  });

  it("counts a lesson once and keeps a day streak", () => {
    let progress = recordGuestLesson(emptyGuestProgress(), "a", 10, new Date(2026, 10, 28, 9));
    progress = recordGuestLesson(progress, "a", 10, new Date(2026, 10, 28, 20));
    expect(progress.completedLessonIds).toEqual(["a"]);
    expect(progress.streak).toBe(1);
    progress = recordGuestLesson(progress, "b", 10, new Date(2026, 10, 29, 9));
    expect(progress.streak).toBe(2);
    progress = recordGuestLesson(progress, "c", 10, new Date(2026, 11, 2, 9));
    expect(progress.streak).toBe(1);
    expect(progress.xp).toBe(40);
  });

  it("spends hearts only in standard lessons and reports out of hearts", () => {
    const start = emptyGuestProgress();
    expect(spendGuestHeart(start, "infinite").hearts).toBe(5);
    let progress = start;
    for (let i = 0; i < 6; i += 1) progress = spendGuestHeart(progress, "standard");
    expect(progress.hearts).toBe(0);
    const wrong = { correct: false, xp_awarded: 0, correct_answer_presentation: "a", explanation: "" };
    expect(toGradeResponse(wrong, 0, "standard").session_status).toBe("out_of_hearts");
    expect(toGradeResponse(wrong, 0, "infinite")).toMatchObject({ session_status: "active", hearts_infinite: true });
  });
});
