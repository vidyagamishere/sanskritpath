/**
 * Guest preview, end to end, against a real local stack:
 *   backend: uvicorn with SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY, CORS for :5173
 *   frontend: pnpm dev with VITE_API_BASE_URL pointing at that backend
 * Set E2E_SUPABASE_URL, E2E_SERVICE_ROLE_KEY (admin API, creates and deletes a
 * throwaway confirmed user) and E2E_API_URL. Skipped when they are missing.
 * Screenshots go to E2E_SHOTS (default test-results/guest).
 */
import { expect, test, type Page } from "@playwright/test";
import { createClient } from "@supabase/supabase-js";

const supabaseUrl = process.env.E2E_SUPABASE_URL || "";
const serviceKey = process.env.E2E_SERVICE_ROLE_KEY || "";
const apiUrl = (process.env.E2E_API_URL || "http://localhost:8000").replace(/\/$/, "");
const shots = process.env.E2E_SHOTS || "test-results/guest";

test.skip(!supabaseUrl || !serviceKey, "Needs E2E_SUPABASE_URL and E2E_SERVICE_ROLE_KEY for the throwaway user.");
test.describe.configure({ mode: "serial" });

const admin = supabaseUrl && serviceKey ? createClient(supabaseUrl, serviceKey, { auth: { persistSession: false } }) : null;
const email = `qa-guest-${Date.now()}@sanskritpath.test`;
const password = `Qa-${Math.random().toString(36).slice(2, 10)}9x`;
let userId = "";

interface ExerciseStem { id: string; type: string }

test.afterAll(async () => {
  if (admin && userId) await admin.auth.admin.deleteUser(userId);
});

async function shot(page: Page, name: string, fullPage = true) {
  await page.screenshot({ path: `${shots}/${name}.png`, fullPage });
}

async function answer(page: Page, exercise: ExerciseStem, known?: string) {
  if (["multiple_choice", "listen_choice", "script_recognize", "script_trace"].includes(exercise.type)) {
    const options = page.locator("button[aria-pressed]");
    const pick = known ? options.filter({ has: page.locator(`span.deva:text-is("${known}")`) }).first() : options.first();
    await pick.click();
    return;
  }
  if (exercise.type === "match_pairs") {
    const columns = page.locator("div.grid-cols-2 > div");
    const left = columns.nth(0).locator("button");
    const right = columns.nth(1).locator("button");
    if (known) {
      for (const pair of known.split(" · ")) {
        const [l, r] = pair.split(" — ");
        await left.filter({ hasText: new RegExp(`^${l}$`) }).first().click();
        await right.filter({ hasText: new RegExp(`^${r}$`) }).first().click();
      }
    } else {
      const count = await left.count();
      for (let i = 0; i < count; i += 1) {
        await left.nth(i).click();
        await right.nth(i).click();
      }
    }
    return;
  }
  await page.locator("#answer").fill(known || "x");
}

/** Play a lesson like a learner who learns from each correction. */
async function playLesson(page: Page, exercises: ExerciseStem[]) {
  let order = exercises.map((item) => item.id);
  let index = 0;
  const answers: Record<string, string> = {};
  let firstShot = true;
  for (let step = 0; step < 80 && index < order.length; step += 1) {
    const id = order[index];
    const exercise = exercises.find((item) => item.id === id)!;
    await expect(page.getByRole("button", { name: "Check" })).toBeVisible();
    await answer(page, exercise, answers[id]);
    if (firstShot) {
      await shot(page, "03-exercise");
      firstShot = false;
    }
    const [response] = await Promise.all([
      page.waitForResponse((res) => res.url().endsWith("/api/v1/guest/grade")),
      page.getByRole("button", { name: "Check" }).click(),
    ]);
    const graded = (await response.json()) as { correct: boolean; correct_answer_presentation: string };
    await expect(page.getByRole("status")).toBeVisible();
    if (!graded.correct) answers[id] = graded.correct_answer_presentation;
    await page.getByRole("button", { name: "Continue" }).click();
    if (graded.correct) index += 1;
    else order = [...order.slice(0, index), ...order.slice(index + 1), id];
  }
  await page.getByRole("button", { name: "See your result" }).click();
}

test("guest plays a free lesson, meets the sign-up modal at a locked lesson, and keeps progress after sign-in", async ({ page }) => {
  let exercises: ExerciseStem[] = [];
  page.on("response", async (res) => {
    if (res.request().method() === "GET" && /\/api\/v1\/guest\/courses\/[^/]+\/lessons\//.test(res.url()) && res.ok()) {
      exercises = ((await res.json()) as { exercises: ExerciseStem[] }).exercises;
    }
  });

  await test.step("landing offers a no-sign-up start", async () => {
    await page.goto("/");
    await expect(page.getByRole("link", { name: /try it free/i })).toBeVisible();
    await shot(page, "01-landing");
  });

  await test.step("Try it free opens the path as a guest", async () => {
    await page.getByRole("link", { name: /try it free/i }).click();
    await expect(page).toHaveURL(/\/try$/);
    await expect(page.getByTestId("guest-banner")).toHaveText("Guest mode · Sign up to save progress");
    await expect(page.getByRole("button", { name: /\(locked\)/ }).first()).toBeVisible();
    await shot(page, "02-guest-path");
  });

  await test.step("complete the first preview lesson with a celebration", async () => {
    await page.getByRole("link", { name: "Start the first lesson" }).click();
    await expect.poll(() => exercises.length).toBeGreaterThan(0);
    await playLesson(page, exercises);
    await expect(page.getByTestId("celebration")).toBeVisible();
    await expect(page.getByText(/\+\d+ XP/)).toBeVisible();
    await shot(page, "04-celebration");
  });

  let completedId = "";
  await test.step("progress is saved in this browser", async () => {
    await page.getByRole("button", { name: "Continue" }).click();
    await expect(page).toHaveURL(/\/try$/);
    const stored = await page.evaluate(() => JSON.parse(localStorage.getItem("sp_guest_progress_v1") || "{}"));
    expect(stored.completedLessonIds).toHaveLength(1);
    expect(stored.xp).toBeGreaterThan(0);
    expect(stored.streak).toBe(1);
    completedId = stored.completedLessonIds[0];
    await expect(page.getByRole("link", { name: /\(done\)/ })).toHaveCount(1);
    await shot(page, "05-path-after-lesson");
  });

  await test.step("a locked lesson shows the sign-up modal", async () => {
    await page.getByRole("button", { name: /\(locked\)/ }).first().click();
    const dialog = page.getByRole("dialog");
    await expect(dialog).toContainText("Create a free account to keep going");
    await expect(dialog.getByRole("button", { name: /continue with google/i })).toBeVisible();
    await shot(page, "06-locked-modal", false);
    await dialog.getByRole("button", { name: "Not now" }).click();
    await expect(dialog).toBeHidden();
    const doneHref = await page.getByRole("link", { name: /\(done\)/ }).getAttribute("href");
    expect(doneHref).toMatch(/^\/try\/lesson\//);
    const preview = await (await fetch(`${apiUrl}/api/v1/guest/courses/sa-en/preview`)).json();
    expect(preview.lesson_ids).toHaveLength(5);
    const path = await (await fetch(`${apiUrl}/api/v1/courses/sa-en`)).json();
    const vowelLessons = path.units[0].skills.flatMap((skill: { lessons: { id: string; title: string }[] }) => skill.lessons);
    expect(vowelLessons.slice(0, 5).map((lesson: { id: string }) => lesson.id)).toEqual(preview.lesson_ids);
    expect(vowelLessons[3].title).toBe("ए ऐ");
    expect(vowelLessons[4].title).toBe("ओ औ");
    const beyond = vowelLessons[5];
    expect(beyond.title).toBe("ऋ अं");
    await page.goto(`/try/lesson/${beyond.id}`);
    await expect(page.getByRole("dialog")).toContainText("Create a free account to keep going");
    await shot(page, "06b-locked-lesson-url", false);
    await page.getByRole("dialog").getByRole("link", { name: /sign up with email/i }).click();
    await expect(page).toHaveURL(/\/signup$/);
    await shot(page, "07-signup-page");
  });

  await test.step("sign in as a new account; guest progress moves to it", async () => {
    const created = await admin!.auth.admin.createUser({ email, password, email_confirm: true });
    expect(created.error).toBeNull();
    userId = created.data.user!.id;
    await page.goto("/login");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill(password);
    await page.getByRole("button", { name: "Log in" }).click();
    await expect(page).toHaveURL(/\/learn$/, { timeout: 20_000 });
    await expect.poll(() => page.evaluate(() => localStorage.getItem("sp_guest_progress_v1")), { timeout: 20_000 }).toBeNull();
    const token = await page.evaluate(() => sessionStorage.getItem("sp_token"));
    const path = await (await fetch(`${apiUrl}/api/v1/courses/sa-en`, { headers: { Authorization: `Bearer ${token}` } })).json();
    const statuses = Object.fromEntries(
      path.units.flatMap((unit: { skills: { lessons: { id: string; status: string }[] }[] }) => unit.skills.flatMap((skill) => skill.lessons.map((lesson) => [lesson.id, lesson.status]))),
    );
    expect(statuses[completedId]).toBe("completed");
    const me = await (await fetch(`${apiUrl}/api/v1/me`, { headers: { Authorization: `Bearer ${token}` } })).json();
    expect(me.enrolled_course_slugs).toContain("sa-en");
    expect(me.daily_xp).toBeGreaterThan(0);
    await expect(page.getByText(/Today \d+ \/ \d+ XP/)).toBeVisible();
    await shot(page, "08-learn-after-signin");
  });
});
