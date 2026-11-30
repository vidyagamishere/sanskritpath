import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useEffect, useState, type ReactNode } from "react";
import { Link, Navigate, Outlet, useNavigate, useParams } from "react-router-dom";
import { z } from "zod";
import { LessonPlayer } from "@/components/LessonPlayer";
import { LetterMasteryGrid } from "@/components/PronunciationGuide";
import { api, appName, defaultCourse } from "@/lib/api";
import { authRedirectTo, consumeAuthRedirect } from "@/lib/auth-callback";
import { hasGuestProgress } from "@/lib/guest";
import { devPreviewEnabled, supabase } from "@/lib/supabase";
import type { CoursePath, GradeResponse, Guide, Me, Stem } from "@/lib/types";
import { useAuth } from "@/stores/auth";

export function LandingPage() {
  const token = useAuth((state) => state.token);
  const ready = useAuth((state) => state.ready);
  if (!ready) return <main className="p-6">Loading…</main>;
  if (token) return <Navigate to="/learn" replace />;
  const guestStarted = hasGuestProgress();
  return (
    <main className="mx-auto grid min-h-screen max-w-5xl items-center gap-8 px-6 py-16 md:grid-cols-2">
      <div>
        <p className="text-sm uppercase tracking-widest text-saffron">{appName}</p>
        <h1 className="mt-2 text-5xl font-semibold text-pine">Learn Sanskrit the way you’d learn a living language.</h1>
        <p className="mt-4 text-lg">From अ to a first sentence, one short lesson a day. Devanagari is on screen from the start, with the sound written underneath until you can read each letter.</p>
        <div className="mt-6 flex flex-wrap items-center gap-3">
          <Link className="rounded-full bg-saffron px-6 py-4 text-lg font-semibold text-cream shadow-md" to="/try">{guestStarted ? "Continue your free lessons" : "Start learning — try it free"}</Link>
          <Link className="rounded-full border border-pine px-5 py-3" to="/signup">Create account</Link>
          <Link className="px-3 py-3 underline" to="/login">Log in</Link>
        </div>
        <p className="mt-2 text-sm text-pine/80">No sign-up needed for the first lessons.</p>
      </div>
      <div className="rounded-3xl bg-pine p-8 text-cream">
        <p className="deva text-6xl">नमस्ते</p>
        <p className="mt-2">namaste</p>
        <p className="mt-6 text-sm">A respectful greeting, with the sound still visible because the letters are new.</p>
      </div>
    </main>
  );
}

export function isEmailUnconfirmedError(message: string): boolean {
  return /email not confirmed/i.test(message);
}

export function AuthPage({ mode }: { mode: "login" | "signup" }) {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [resending, setResending] = useState(false);
  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setNotice("");
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError("Use at least 8 characters with a letter and a number.");
      return;
    }
    if (!supabase) {
      setError("Supabase is not configured. Use preview sign-in or set VITE_SUPABASE_URL.");
      return;
    }
    const result = mode === "signup"
      ? await supabase.auth.signUp({ email, password, options: { emailRedirectTo: authRedirectTo() } })
      : await supabase.auth.signInWithPassword({ email, password });
    if (result.error) setError(result.error.message);
    else if (mode === "signup" && !result.data.session) {
      setNotice("Check your email for a confirmation link. You can open it on this device or another — then you'll be signed in.");
    } else navigate("/learn");
  }
  async function resendConfirmation() {
    if (!supabase) return;
    setResending(true);
    setError("");
    setNotice("");
    const result = await supabase.auth.resend({ type: "signup", email, options: { emailRedirectTo: authRedirectTo() } });
    setResending(false);
    if (result.error) setError(result.error.message);
    else setNotice("We sent a new confirmation email. Open the new link to finish signing in. Older links will no longer work.");
  }
  return (
    <main className="mx-auto max-w-md px-6 py-16">
      <h1 className="text-3xl text-pine">{mode === "login" ? "Log in" : "Create your account"}</h1>
      <form className="mt-6 grid gap-3" onSubmit={submit}>
        <label>Email<input className="mt-1 w-full rounded-xl border p-3" type="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        <label>Password<input className="mt-1 w-full rounded-xl border p-3" type="password" required value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        <p className="text-sm">At least 8 characters, including a letter and a number.</p>
        {error && <p role="alert">{error}</p>}
        {notice && <p role="status">{notice}</p>}
        <button className="rounded-full bg-saffron text-cream" type="submit">{mode === "login" ? "Log in" : "Sign up"}</button>
        {mode === "login" && isEmailUnconfirmedError(error) && (
          <button className="rounded-full border border-pine" type="button" onClick={() => void resendConfirmation()} disabled={resending || !email}>
            {resending ? "Sending…" : "Resend confirmation email"}
          </button>
        )}
      </form>
      <button className="mt-3 w-full rounded-full border border-pine" type="button" onClick={() => supabase?.auth.signInWithOAuth({ provider: "google", options: { redirectTo: authRedirectTo() } })}>Continue with Google</button>
      {devPreviewEnabled && <button className="mt-3 w-full rounded-full bg-pine text-cream" type="button" onClick={async () => {
        const session = await api<{ access_token: string }>("/api/v1/dev/session", { method: "POST", body: JSON.stringify({ role: "learner" }) });
        useAuth.getState().setToken(session.access_token);
        navigate("/learn");
      }}>Preview the course on this computer</button>}
      <p className="mt-4 text-sm"><Link to="/forgot-password">Forgot password</Link> · <Link to={mode === "login" ? "/signup" : "/login"}>{mode === "login" ? "Create an account" : "Log in"}</Link></p>
    </main>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [note, setNote] = useState("");
  return (
    <main className="mx-auto max-w-md px-6 py-16">
      <h1 className="text-3xl text-pine">Reset password</h1>
      <form className="mt-6 grid gap-3" onSubmit={async (event) => {
        event.preventDefault();
        if (!supabase) return;
        const result = await supabase.auth.resetPasswordForEmail(email, { redirectTo: window.location.origin + "/reset-password" });
        setNote(result.error ? result.error.message : "Check your email for the reset link.");
      }}>
        <label>Email<input className="mt-1 w-full rounded-xl border p-3" type="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        <button className="rounded-full bg-pine text-cream" type="submit">Send link</button>
        {note && <p>{note}</p>}
      </form>
    </main>
  );
}

export function ResetPasswordPage() {
  const [password, setPassword] = useState("");
  const [note, setNote] = useState("");
  useEffect(() => {
    void consumeAuthRedirect(window.location.href).then((result) => {
      if (result.session?.access_token) useAuth.getState().setToken(result.session.access_token);
    });
  }, []);
  return (
    <main className="mx-auto max-w-md px-6 py-16">
      <h1 className="text-3xl text-pine">Choose a new password</h1>
      <form className="mt-6 grid gap-3" onSubmit={async (event) => {
        event.preventDefault();
        if (!supabase) return;
        const result = await supabase.auth.updateUser({ password });
        setNote(result.error ? result.error.message : "Password updated.");
      }}>
        <label>New password<input className="mt-1 w-full rounded-xl border p-3" type="password" required value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        <button className="rounded-full bg-pine text-cream" type="submit">Save</button>
        {note && <p>{note}</p>}
      </form>
    </main>
  );
}

export function OnboardingPage() {
  const me = useMe();
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [goal, setGoal] = useState(20);
  const [timezone, setTimezone] = useState(Intl.DateTimeFormat().resolvedOptions().timeZone || "America/Chicago");
  if (me.data && me.data.enrolled_course_slugs.length > 0) return <Navigate to="/learn" replace />;
  return (
    <main className="mx-auto max-w-lg px-6 py-16">
      {step === 0 && (
        <section>
          <h1 className="text-3xl text-pine">When is your day?</h1>
          <label className="mt-4 block">Timezone<input className="mt-1 w-full rounded-xl border p-3" value={timezone} onChange={(event) => setTimezone(event.target.value)} /></label>
          <button className="mt-4 rounded-full bg-saffron px-5 text-cream" type="button" onClick={() => setStep(1)}>Continue</button>
        </section>
      )}
      {step === 1 && (
        <section>
          <h1 className="text-3xl text-pine">Daily goal</h1>
          <div className="mt-4 flex gap-2">{[10, 20, 30].map((value) => <button key={value} type="button" className={`rounded-full px-4 ${goal === value ? "bg-leaf text-cream" : "bg-white"}`} onClick={() => setGoal(value)}>{value} XP</button>)}</div>
          <button className="mt-4 rounded-full bg-saffron px-5 text-cream" type="button" onClick={() => setStep(2)}>Continue</button>
        </section>
      )}
      {step === 2 && (
        <section>
          <h1 className="text-3xl text-pine">Sounds under new letters</h1>
          <p>You will see the English sounds under new letters. As you learn each Devanagari letter, that helper fades away. Tap a word whenever you want the sounds back.</p>
          <button className="mt-4 rounded-full bg-pine px-5 text-cream" type="button" onClick={async () => {
            await api("/api/v1/me", { method: "PATCH", body: JSON.stringify({ timezone, daily_goal_xp: goal }) });
            await api("/api/v1/me/enroll", { method: "POST", body: JSON.stringify({ course_slug: defaultCourse }) });
            navigate("/learn");
          }}>Start the path</button>
        </section>
      )}
    </main>
  );
}

export function LearnPage() {
  const me = useMe();
  const course = useQuery({ queryKey: ["course", defaultCourse], queryFn: () => api<CoursePath>(`/api/v1/courses/${defaultCourse}`) });
  if (me.isLoading || course.isLoading) return <p className="p-6">Loading your path…</p>;
  if (me.isError || course.isError) return <p className="p-6">The path could not load. Check that the API is running.</p>;
  if (me.data && me.data.enrolled_course_slugs.length === 0) return <Navigate to="/onboarding" replace />;
  const data = me.data!;
  const ratio = Math.min(1, data.daily_xp / Math.max(1, data.daily_goal_xp));
  return (
    <AppFrame me={data}>
      <div className="mb-6 flex items-center gap-4">
        <svg viewBox="0 0 36 36" className="h-16 w-16" aria-label={`Daily goal ${data.daily_xp} of ${data.daily_goal_xp} XP`}>
          <circle cx="18" cy="18" r="15" fill="none" stroke="#fff" strokeWidth="4" />
          <circle cx="18" cy="18" r="15" fill="none" stroke="#2B8A6E" strokeWidth="4" strokeDasharray={`${ratio * 94} 94`} transform="rotate(-90 18 18)" />
        </svg>
        <div>
          <p className="text-sm">Today {data.daily_xp} / {data.daily_goal_xp} XP</p>
          <p>Streak {data.streak.current_count}</p>
        </div>
      </div>
      {course.data!.review_due > 0 && <Link className="mb-4 block rounded-2xl bg-gold/30 p-4" to="/review">Review {course.data!.review_due} due words</Link>}
      <ol className="relative mx-auto max-w-md border-l-4 border-leaf/40 pl-8">
        {course.data!.units.map((unit) => (
          <li key={unit.id} className="mb-8">
            <h2 className="text-xl text-pine">{unit.title}</h2>
            {unit.coming_soon && <p>Coming soon</p>}
            <div className="mt-3 grid gap-3">
              {unit.skills.map((skill, index) => (
                <div key={skill.id} className={`w-48 rounded-full px-4 py-3 text-cream ${skill.unlocked ? "bg-leaf" : "bg-pine/40"}`} style={{ marginLeft: index % 2 ? "4rem" : "0" }}>
                  <p>{skill.title}</p>
                  <p className="text-sm" aria-label={`${skill.crown_level} crowns`}>{skill.unlocked ? "●".repeat(skill.crown_level) || "Ready" : "Locked"}</p>
                  {skill.unlocked && skill.lessons[0] && <Link to={`/lesson/${skill.lessons.find((lesson) => lesson.status !== "completed")?.id || skill.lessons[0].id}`}>Practice</Link>}
                </div>
              ))}
            </div>
          </li>
        ))}
      </ol>
    </AppFrame>
  );
}

export function LessonPage() {
  const { lessonId = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const me = useMe();
  const [sessionId, setSessionId] = useState("");
  const [exercises, setExercises] = useState<Stem[]>([]);
  const [heartMode, setHeartMode] = useState("infinite");
  const [error, setError] = useState("");
  const mastery = useQuery({ queryKey: ["script-mastery"], queryFn: () => api<Guide[]>("/api/v1/script-mastery"), enabled: Boolean(useAuth.getState().token) });
  useEffect(() => {
    let cancelled = false;
    api<{ session_id: string; heart_mode: string; exercises: Stem[] }>(`/api/v1/lessons/${lessonId}/start`, { method: "POST" })
      .then((started) => {
        if (cancelled) return;
        setSessionId(started.session_id);
        setHeartMode(started.heart_mode);
        setExercises(started.exercises);
      })
      .catch((reason: Error) => setError(reason.message));
    return () => { cancelled = true; };
  }, [lessonId]);
  const mastered = new Set((mastery.data || []).filter((letter) => letter.is_mastered).map((letter) => letter.slug));
  if (error) return <p className="p-6">{error}</p>;
  if (!exercises.length) return <p className="p-6">Opening the lesson…</p>;
  return (
    <LessonPlayer
      exercises={exercises}
      heartMode={heartMode}
      mastered={mastered}
      alwaysShow={Boolean(me.data?.always_show_iast)}
      autoplay={me.data?.autoplay_audio !== false}
      onGrade={(exercise, submitted) => api<GradeResponse>("/api/v1/attempts", { method: "POST", body: JSON.stringify({ session_id: sessionId, exercise_id: exercise.id, submitted }) })}
      onQuit={() => { void api(`/api/v1/sessions/${sessionId}/abandon`, { method: "POST" }); navigate("/learn"); }}
      onFinish={async () => {
        await api(`/api/v1/lessons/${lessonId}/complete`, { method: "POST", body: JSON.stringify({ session_id: sessionId }) }).catch(() => undefined);
        await queryClient.invalidateQueries({ queryKey: ["me"] });
        await queryClient.invalidateQueries({ queryKey: ["course"] });
        await queryClient.invalidateQueries({ queryKey: ["script-mastery"] });
        navigate("/learn");
      }}
    />
  );
}

export function ReviewPage() {
  const [exercises, setExercises] = useState<Stem[] | null>(null);
  const me = useMe();
  useEffect(() => {
    api<{ exercises: Stem[] }>("/api/v1/review/start", { method: "POST", body: JSON.stringify({ course_slug: defaultCourse }) }).then((started) => setExercises(started.exercises));
  }, []);
  if (!exercises) return <p className="p-6">Looking for due words…</p>;
  if (!exercises.length) return <AppFrame me={me.data}><p>Nothing is due. Finish a lesson that introduces a word, then come back.</p></AppFrame>;
  return (
    <LessonPlayer
      exercises={exercises}
      heartMode="infinite"
      mastered={new Set()}
      alwaysShow={Boolean(me.data?.always_show_iast)}
      autoplay={me.data?.autoplay_audio !== false}
      onGrade={(exercise, submitted) => api<GradeResponse>("/api/v1/review/grade", { method: "POST", body: JSON.stringify({ card_id: exercise.card_id || exercise.id, submitted }) })}
      onQuit={() => history.back()}
      onFinish={() => history.back()}
    />
  );
}

export function LeaderboardPage() {
  const me = useMe();
  const [scope, setScope] = useState("weekly");
  const board = useQuery({ queryKey: ["leaderboard", scope], queryFn: () => api<{ rows: { rank: number; display_name: string; xp: number; tier?: string }[]; me: { rank: number; xp: number } | null }>(`/api/v1/leaderboard?scope=${scope}`) });
  return (
    <AppFrame me={me.data}>
      <h1 className="text-3xl text-pine">This week</h1>
      <div className="my-3 flex gap-2">
        {["weekly", "friends", "league"].map((item) => <button key={item} type="button" className={`rounded-full px-4 ${scope === item ? "bg-leaf text-cream" : "bg-white"}`} onClick={() => setScope(item)}>{item}</button>)}
      </div>
      <ol>
        {(board.data?.rows || []).map((row) => <li key={row.rank} className="flex justify-between border-b border-pine/10 py-2"><span>{row.rank}. {row.display_name} {row.tier ? `· ${row.tier}` : ""}</span><span>{row.xp} XP</span></li>)}
      </ol>
      {board.data?.me && <p className="mt-4">You are rank {board.data.me.rank} with {board.data.me.xp} XP.</p>}
    </AppFrame>
  );
}

export function ProfilePage() {
  const me = useMe();
  const letters = useQuery({ queryKey: ["script-mastery"], queryFn: () => api<Guide[]>("/api/v1/script-mastery") });
  if (!me.data) return <p className="p-6">Loading…</p>;
  return (
    <AppFrame me={me.data}>
      <h1 className="text-3xl text-pine">{me.data.profile.display_name}</h1>
      <p>Streak {me.data.streak.current_count} · longest {me.data.streak.longest_count}</p>
      <p>Letters you can read: {me.data.script_mastery.mastered} mastered, {me.data.script_mastery.learning} learning, {me.data.script_mastery.new} new.</p>
      <h2 className="mt-6 text-xl">Achievements</h2>
      <ul className="grid gap-2">{me.data.achievements.map((item) => <li key={item.slug} className="rounded-xl bg-white p-3">{item.title}<span className="block text-sm">{item.description}</span></li>)}</ul>
      {letters.data && <div className="mt-6"><LetterMasteryGrid letters={letters.data.slice(0, 24)} /></div>}
      <Link className="mt-6 inline-block" to="/settings">Settings</Link>
    </AppFrame>
  );
}

export function SettingsPage() {
  const me = useMe();
  const queryClient = useQueryClient();
  const [mute, setMute] = useState(localStorage.getItem("sp_mute") === "1");
  if (!me.data) return <p className="p-6">Loading…</p>;
  const profile = me.data.profile;
  return (
    <AppFrame me={me.data}>
      <h1 className="text-3xl text-pine">Settings</h1>
      <form className="mt-4 grid max-w-lg gap-3" onSubmit={async (event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        await api("/api/v1/me", { method: "PATCH", body: JSON.stringify({
          display_name: form.get("display_name"),
          username: form.get("username"),
          timezone: form.get("timezone"),
          daily_goal_xp: Number(form.get("daily_goal_xp")),
          always_show_iast: form.get("always_show_iast") === "on",
          autoplay_audio: form.get("autoplay_audio") === "on",
        }) });
        await queryClient.invalidateQueries({ queryKey: ["me"] });
      }}>
        <label>Name<input name="display_name" className="w-full rounded-xl border p-3" defaultValue={profile.display_name || ""} /></label>
        <label>Username<input name="username" className="w-full rounded-xl border p-3" defaultValue={profile.username || ""} /></label>
        <label>Timezone<input name="timezone" className="w-full rounded-xl border p-3" defaultValue={profile.timezone} /></label>
        <label>Daily goal
          <select name="daily_goal_xp" className="w-full rounded-xl border p-3" defaultValue={profile.daily_goal_xp}>
            <option value={10}>10 XP</option><option value={20}>20 XP</option><option value={30}>30 XP</option>
          </select>
        </label>
        <label className="flex items-center gap-2"><input type="checkbox" name="always_show_iast" defaultChecked={me.data.always_show_iast} /> Always show English sounds</label>
        <label className="flex items-center gap-2"><input type="checkbox" name="autoplay_audio" defaultChecked={me.data.autoplay_audio} /> Autoplay audio</label>
        <label className="flex items-center gap-2"><input type="checkbox" checked={mute} onChange={(event) => { setMute(event.target.checked); localStorage.setItem("sp_mute", event.target.checked ? "1" : "0"); }} /> Mute sound effects</label>
        <button className="rounded-full bg-pine text-cream" type="submit">Save</button>
      </form>
      <p className="mt-8 text-sm">There is no control to hide sounds for letters you have not learned.</p>
      <button type="button" className="mt-4" onClick={async () => { await supabase?.auth.signOut(); useAuth.getState().setToken(null); }}>Log out</button>
      <section className="mt-8 rounded-2xl border border-rose p-4">
        <h2>Danger zone</h2>
        <p className="text-sm">Account deletion is not in this release. Logging out ends the session on this device.</p>
      </section>
    </AppFrame>
  );
}

export function ShopPage() {
  const me = useMe();
  const queryClient = useQueryClient();
  const [note, setNote] = useState("");
  if (!me.data) return <p className="p-6">Loading…</p>;
  async function buy(path: string) {
    try {
      await api(path, { method: "POST" });
      setNote("Done.");
      await queryClient.invalidateQueries({ queryKey: ["me"] });
    } catch (error) {
      setNote(error instanceof Error ? error.message : "Could not buy that.");
    }
  }
  return (
    <AppFrame me={me.data}>
      <h1 className="text-3xl text-pine">Shop</h1>
      <p>Gems {me.data.wallet.gems}. Hearts {me.data.wallet.hearts}. Freezes {me.data.wallet.streak_freezes} / 2.</p>
      <button className="mt-4 rounded-full bg-saffron px-5 text-cream" type="button" onClick={() => buy("/api/v1/wallet/refill-hearts")}>Refill hearts · 10 gems</button>
      <button className="mt-3 rounded-full bg-pine px-5 text-cream" type="button" onClick={() => buy("/api/v1/wallet/buy-streak-freeze")}>Streak freeze · 10 gems</button>
      {note && <p className="mt-3">{note}</p>}
    </AppFrame>
  );
}

const exerciseSchema = z.object({
  slug: z.string().min(1),
  lesson_id: z.string().min(1),
  type: z.enum(["multiple_choice", "translate_en_sa", "translate_sa_en", "word_bank", "match_pairs", "listen_type", "listen_choice", "script_recognize", "script_trace", "fill_blank", "table_drill"]),
  payload: z.record(z.unknown()),
});

export function AdminPage() {
  const me = useMe();
  const [text, setText] = useState('{"slug":"ex-new","lesson_id":"","type":"multiple_choice","payload":{"prompt":{"en":"Which letter?"},"options":[{"id":"a","label":"अ"},{"id":"b","label":"आ"},{"id":"c","label":"इ"}],"correct_option_id":"a","explanation":{"en":"अ is a."}}}');
  const [note, setNote] = useState("");
  if (me.data && !["admin", "author"].includes(me.data.profile.role)) return <p className="p-6">This page is for authors.</p>;
  return (
    <main className="mx-auto max-w-3xl px-6 py-8">
      <h1 className="text-3xl text-pine">Content</h1>
      <button type="button" className="mt-4 rounded-full bg-pine px-5 text-cream" onClick={async () => {
        const result = await api<Record<string, unknown>>("/api/v1/admin/import", { method: "POST", body: JSON.stringify({ dry_run: true }) });
        setNote(JSON.stringify(result));
      }}>Dry-run import</button>
      <label className="mt-6 block">Exercise JSON
        <textarea className="mt-1 h-48 w-full rounded-xl border p-3" value={text} onChange={(event) => setText(event.target.value)} />
      </label>
      <button type="button" className="mt-3 rounded-full bg-saffron px-5 text-cream" onClick={async () => {
        const parsed = exerciseSchema.safeParse(JSON.parse(text));
        if (!parsed.success) { setNote(parsed.error.issues.map((issue) => issue.message).join(" ")); return; }
        const saved = await api("/api/v1/admin/exercises", { method: "POST", body: JSON.stringify(parsed.data) });
        setNote(JSON.stringify(saved));
      }}>Save exercise</button>
      {note && <pre className="mt-4 overflow-auto text-sm">{note}</pre>}
    </main>
  );
}

export function NotFoundPage() {
  return (
    <main className="grid min-h-screen place-items-center px-6 text-center">
      <div>
        <p className="deva text-6xl text-pine">नास्ति</p>
        <h1 className="mt-2 text-2xl">That page is not here.</h1>
        <Link to="/">Back home</Link>
      </div>
    </main>
  );
}

function useMe() {
  return useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/api/v1/me"), enabled: Boolean(useAuth.getState().token) });
}

export function AppFrame({ me, children }: { me?: Me | null; children: ReactNode }) {
  return (
    <div className="min-h-screen pb-24">
      <header className="flex items-center justify-between bg-pine px-4 py-3 text-cream">
        <Link to="/learn" className="font-semibold">{appName}</Link>
        <p className="text-sm">
          <span aria-label={`${me?.streak.current_count ?? 0} day streak`}>Streak {me?.streak.current_count ?? 0}</span>
          {" · "}
          <span aria-label={`${me?.wallet.hearts ?? 0} hearts`}>Hearts {me?.wallet.hearts ?? 0}</span>
          {" · "}
          <span aria-label={`${me?.wallet.gems ?? 0} gems`}>Gems {me?.wallet.gems ?? 0}</span>
        </p>
      </header>
      <div className="mx-auto max-w-3xl px-4 py-6">{children}</div>
      <nav className="fixed inset-x-0 bottom-0 flex justify-around bg-white px-2 py-2" aria-label="Primary">
        <Link to="/learn">Learn</Link>
        <Link to="/review">Review</Link>
        <Link to="/leaderboard">Leaderboard</Link>
        <Link to="/profile">Profile</Link>
        <Link to="/shop">Shop</Link>
      </nav>
    </div>
  );
}

export function RequireAuth() {
  const token = useAuth((state) => state.token);
  const ready = useAuth((state) => state.ready);
  if (!ready) return <p className="p-6">Loading…</p>;
  if (!token) return <Navigate to="/login" replace />;
  return <Outlet />;
}
