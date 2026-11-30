import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { LessonPlayer } from "@/components/LessonPlayer";
import { api, appName, defaultCourse } from "@/lib/api";
import {
  fetchGuestLesson,
  fetchGuestPreview,
  gradeAsGuest,
  loadGuestProgress,
  migrateGuestProgress,
  recordGuestLesson,
  saveGuestProgress,
  spendGuestHeart,
  toGradeResponse,
  type GuestLesson,
  type GuestProgress,
} from "@/lib/guest";
import { authRedirectTo } from "@/lib/auth-callback";
import { supabase } from "@/lib/supabase";
import type { CoursePath, LessonNode } from "@/lib/types";
import { useAuth } from "@/stores/auth";

export function GuestBanner() {
  return (
    <Link
      to="/signup"
      data-testid="guest-banner"
      className="rounded-full bg-cream/15 px-3 py-1 text-xs text-cream ring-1 ring-cream/40 hover:bg-cream/25"
    >
      Guest mode · Sign up to save progress
    </Link>
  );
}

export function SignupModal({ onClose, progress }: { onClose: () => void; progress?: GuestProgress }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    ref.current?.focus();
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  const done = progress?.completedLessonIds.length ?? 0;
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-ink/50 p-4" onClick={onClose}>
      <div
        ref={ref}
        role="dialog"
        aria-modal="true"
        aria-labelledby="signup-modal-title"
        tabIndex={-1}
        className="w-full max-w-sm rounded-3xl bg-cream p-6 text-center shadow-xl"
        onClick={(event) => event.stopPropagation()}
      >
        <p className="deva text-5xl text-saffron">🔒</p>
        <h2 id="signup-modal-title" className="mt-2 text-2xl font-semibold text-pine">Create a free account to keep going</h2>
        <p className="mt-2">
          {done
            ? `Sign up to unlock the whole path and save your progress — your ${done} finished lesson${done === 1 ? "" : "s"} come${done === 1 ? "s" : ""} with you. Only the exercise XP is saved: no lesson-completion bonus, no perfect bonus, and no gems.`
            : "Sign up to unlock the whole path and save your progress."}
        </p>
        <div className="mt-5 grid gap-3">
          <Link to="/signup" className="rounded-full bg-saffron px-5 py-3 font-semibold text-cream">Sign up with email</Link>
          <button
            type="button"
            className="rounded-full border border-pine px-5 py-3"
            onClick={() => supabase?.auth.signInWithOAuth({ provider: "google", options: { redirectTo: authRedirectTo() } })}
          >
            Continue with Google
          </button>
          <Link to="/login" className="text-sm underline">I already have an account</Link>
          <button type="button" className="text-sm text-pine/70" onClick={onClose}>Not now</button>
        </div>
      </div>
    </div>
  );
}

function GuestFrame({ progress, children }: { progress: GuestProgress; children: ReactNode }) {
  return (
    <div className="min-h-screen pb-16">
      <header className="flex flex-wrap items-center justify-between gap-2 bg-pine px-4 py-3 text-cream">
        <Link to="/" className="font-semibold">{appName}</Link>
        <GuestBanner />
        <p className="text-sm">
          <span aria-label={`${progress.streak} day streak`}>🔥 {progress.streak}</span>
          {" · "}
          <span aria-label={`${progress.xp} XP`}>⭐ {progress.xp} XP</span>
        </p>
      </header>
      <div className="mx-auto max-w-3xl px-4 py-6">{children}</div>
    </div>
  );
}

export function GuestLearnPage() {
  const token = useAuth((state) => state.token);
  const [progress] = useState(loadGuestProgress);
  const [locked, setLocked] = useState(false);
  const course = useQuery({ queryKey: ["guest-course", defaultCourse], queryFn: () => api<CoursePath>(`/api/v1/courses/${defaultCourse}`) });
  const preview = useQuery({ queryKey: ["guest-preview", defaultCourse], queryFn: () => fetchGuestPreview(), retry: false });
  if (course.isLoading) return <p className="p-6">Loading the path…</p>;
  if (course.isError) return <p className="p-6">The path could not load right now. Please try again in a moment.</p>;
  const playable = new Set(preview.data?.lesson_ids || []);
  const completed = new Set(progress.completedLessonIds);
  const nextId = (preview.data?.lesson_ids || []).find((id) => !completed.has(id));
  const previewDone = preview.data && !nextId;
  return (
    <GuestFrame progress={progress}>
      {token && (
        <p className="mb-4 rounded-2xl bg-leaf/15 p-3">You're signed in. <Link className="underline" to="/learn">Go to your path</Link></p>
      )}
      <section className="mb-6 rounded-3xl bg-white p-5 shadow-sm">
        <h1 className="text-2xl font-semibold text-pine">Your free preview</h1>
        {preview.isError ? (
          <p className="mt-1" role="status">The free lessons are being set up. Create a free account to start learning right away.</p>
        ) : (
          <p className="mt-1">
            Play the first {preview.data?.lesson_ids.length ?? 5} lessons of “{course.data!.units[0]?.title}” with no account. {progress.completedLessonIds.filter((id) => playable.has(id)).length} of {playable.size || "…"} done.
          </p>
        )}
        <div className="mt-4 flex flex-wrap gap-3">
          {nextId && <Link to={`/try/lesson/${nextId}`} className="rounded-full bg-saffron px-5 py-3 font-semibold text-cream">{completed.size ? "Continue" : "Start the first lesson"}</Link>}
          {(previewDone || preview.isError) && <button type="button" className="rounded-full bg-saffron px-5 py-3 font-semibold text-cream" onClick={() => setLocked(true)}>Keep going — it's free</button>}
        </div>
      </section>
      <ol className="relative mx-auto max-w-md border-l-4 border-leaf/40 pl-8">
        {course.data!.units.map((unit) => (
          <li key={unit.id} className="mb-8">
            <h2 className="text-xl text-pine">{unit.title}</h2>
            {unit.coming_soon && <p className="text-sm">Coming soon</p>}
            <div className="mt-3 grid gap-3">
              {unit.skills.map((skill) => (
                <div key={skill.id} className="rounded-2xl bg-white p-3 shadow-sm">
                  <p className="deva font-semibold">{skill.title}</p>
                  <ul className="mt-2 flex flex-wrap gap-2">
                    {skill.lessons.map((lesson) => (
                      <GuestLessonChip key={lesson.id} lesson={lesson} playable={playable.has(lesson.id)} done={completed.has(lesson.id)} onLocked={() => setLocked(true)} />
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </li>
        ))}
      </ol>
      {locked && <SignupModal progress={progress} onClose={() => setLocked(false)} />}
    </GuestFrame>
  );
}

function GuestLessonChip({ lesson, playable, done, onLocked }: { lesson: LessonNode; playable: boolean; done: boolean; onLocked: () => void }) {
  if (playable) {
    return (
      <li>
        <Link to={`/try/lesson/${lesson.id}`} className={`deva inline-block rounded-full px-4 py-2 text-cream ${done ? "bg-gold" : "bg-leaf"}`} aria-label={`${lesson.title}${done ? " (done)" : ""}`}>
          {done ? "✓ " : "▶ "}{lesson.title}
        </Link>
      </li>
    );
  }
  return (
    <li>
      <button type="button" onClick={onLocked} className="deva rounded-full bg-pine/30 px-4 py-2 text-pine" aria-label={`${lesson.title} (locked)`}>
        🔒 {lesson.title}
      </button>
    </li>
  );
}

function Celebration({ xp, lessonTitle, previewDone, onContinue, onSignup }: { xp: number; lessonTitle: string; previewDone: boolean; onContinue: () => void; onSignup: () => void }) {
  const pieces = Array.from({ length: 24 }, (_, index) => index);
  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden bg-cream p-6 text-center" data-testid="celebration">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        {pieces.map((index) => (
          <span key={index} className="confetti" style={{ left: `${(index * 37) % 100}%`, animationDelay: `${(index % 8) * 0.12}s`, background: ["#E07A3D", "#2B8A6E", "#D4A017", "#C64B4B"][index % 4] }} />
        ))}
      </div>
      <div className="relative">
        <p className="celebrate-pop text-7xl">🎉</p>
        <h1 className="mt-3 text-3xl font-semibold text-pine">Lesson complete!</h1>
        <p className="deva mt-1 text-lg">{lessonTitle}</p>
        <p className="mt-4 inline-block rounded-2xl bg-gold px-5 py-3 text-xl font-semibold text-cream">+{xp} XP</p>
        {previewDone && <p className="mt-4 max-w-sm">You've finished the free preview. Create a free account to keep going and save your progress.</p>}
        <div className="mt-6 grid gap-3">
          {previewDone ? (
            <>
              <button type="button" className="rounded-full bg-saffron px-6 py-3 font-semibold text-cream" onClick={onSignup}>Save my progress</button>
              <button type="button" className="rounded-full border border-pine px-6 py-3" onClick={onContinue}>Back to the path</button>
            </>
          ) : (
            <button type="button" className="rounded-full bg-saffron px-6 py-3 font-semibold text-cream" onClick={onContinue}>Continue</button>
          )}
        </div>
      </div>
    </main>
  );
}

export function GuestLessonPage() {
  const { lessonId = "" } = useParams();
  const navigate = useNavigate();
  const [lesson, setLesson] = useState<GuestLesson | null>(null);
  const [error, setError] = useState<"locked" | "unavailable" | "">("");
  const [result, setResult] = useState<{ xp: number; previewDone: boolean } | null>(null);
  const [modal, setModal] = useState(false);
  const xp = useRef(0);
  const correct = useRef(new Set<string>());
  const wrongOnce = useRef(new Set<string>());
  const preview = useQuery({ queryKey: ["guest-preview", defaultCourse], queryFn: () => fetchGuestPreview(), retry: false });

  useEffect(() => {
    let cancelled = false;
    xp.current = 0;
    correct.current = new Set();
    wrongOnce.current = new Set();
    setLesson(null);
    setResult(null);
    setError("");
    fetchGuestLesson(lessonId)
      .then((data) => !cancelled && setLesson(data))
      .catch((reason: Error) => !cancelled && setError(/account|locked/i.test(reason.message) ? "locked" : "unavailable"));
    return () => { cancelled = true; };
  }, [lessonId]);

  if (error === "locked" || modal) {
    return (
      <main className="min-h-screen bg-cream">
        <SignupModal progress={loadGuestProgress()} onClose={() => navigate("/try")} />
      </main>
    );
  }
  if (error === "unavailable") {
    return (
      <main className="grid min-h-screen place-items-center p-6 text-center">
        <div>
          <p>This free lesson isn't available right now.</p>
          <Link className="mt-3 inline-block underline" to="/try">Back to the path</Link>
        </div>
      </main>
    );
  }
  if (result && lesson) {
    return (
      <Celebration
        xp={result.xp}
        lessonTitle={lesson.title}
        previewDone={result.previewDone}
        onContinue={() => navigate("/try")}
        onSignup={() => setModal(true)}
      />
    );
  }
  if (!lesson) return <p className="p-6">Opening the lesson…</p>;

  return (
    <LessonPlayer
      exercises={lesson.exercises}
      heartMode={lesson.heart_mode}
      mastered={new Set()}
      alwaysShow
      autoplay
      onGrade={async (exercise, submitted) => {
        const graded = await gradeAsGuest(lesson.lesson_id, exercise.id, submitted);
        let progress = loadGuestProgress();
        if (graded.correct) {
          if (!correct.current.has(exercise.id)) xp.current += graded.xp_awarded;
          correct.current.add(exercise.id);
        } else if (!wrongOnce.current.has(exercise.id)) {
          wrongOnce.current.add(exercise.id);
          progress = spendGuestHeart(progress, lesson.heart_mode);
          saveGuestProgress(progress);
        }
        return toGradeResponse(graded, progress.hearts, lesson.heart_mode);
      }}
      onQuit={() => navigate("/try")}
      onFinish={() => {
        const finished = lesson.exercises.every((item) => correct.current.has(item.id));
        if (!finished) {
          navigate("/try");
          return;
        }
        const earned = xp.current + 5;
        const next = recordGuestLesson(loadGuestProgress(), lesson.lesson_id, earned);
        saveGuestProgress(next);
        const ids = preview.data?.lesson_ids || [];
        setResult({ xp: earned, previewDone: ids.length > 0 && ids.every((id) => next.completedLessonIds.includes(id)) });
      }}
    />
  );
}

/** Once someone signs in, move their guest lessons onto the account. */
export function GuestMigration() {
  const token = useAuth((state) => state.token);
  const queryClient = useQueryClient();
  useEffect(() => {
    if (!token) return;
    void migrateGuestProgress().then(() => {
      void queryClient.invalidateQueries({ queryKey: ["me"] });
      void queryClient.invalidateQueries({ queryKey: ["course"] });
    });
  }, [token, queryClient]);
  return null;
}
