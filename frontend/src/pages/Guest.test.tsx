import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { GUEST_KEY } from "@/lib/guest";
import { GuestLearnPage, GuestLessonPage } from "@/pages/Guest";
import { LandingPage } from "@/pages/Screens";
import { useAuth } from "@/stores/auth";

const course = {
  course: { slug: "sa-en", title: "Sanskrit" },
  review_due: 0,
  units: [
    {
      id: "u1",
      slug: "unit-1",
      title: "The vowels",
      coming_soon: false,
      skills: [
        {
          id: "s1",
          slug: "sk-1",
          title: "अ आ इ ई",
          crown_level: 0,
          unlocked: false,
          is_checkpoint: false,
          lessons: [
            { id: "l1", slug: "l1", title: "अ आ", heart_mode: "infinite", status: "not_started", lesson_kind: "teach" },
            { id: "l2", slug: "l2", title: "इ ई", heart_mode: "infinite", status: "not_started", lesson_kind: "teach" },
          ],
        },
      ],
    },
  ],
};

function respond(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));
}

function renderAt(path: string, previewStatus = 200) {
  vi.stubGlobal("fetch", vi.fn((input: RequestInfo | URL) => {
    const url = String(input);
    if (url.endsWith("/api/v1/courses/sa-en")) return respond(course);
    if (url.endsWith("/guest/courses/sa-en/preview")) {
      return previewStatus === 200
        ? respond({ course_slug: "sa-en", limit: 1, lesson_ids: ["l1"], lessons: [] })
        : respond({ detail: "Not Found" }, previewStatus);
    }
    if (url.includes("/guest/courses/sa-en/lessons/l2")) return respond({ detail: "Create a free account to keep going", code: "guest_locked" }, 403);
    return respond({ detail: "Not Found" }, 404);
  }));
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/try" element={<GuestLearnPage />} />
          <Route path="/try/lesson/:lessonId" element={<GuestLessonPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("guest preview", () => {
  beforeEach(() => {
    localStorage.clear();
    useAuth.setState({ token: null, ready: true });
  });
  afterEach(() => vi.unstubAllGlobals());

  it("offers a no-sign-up start on the landing page", () => {
    renderAt("/");
    expect(screen.getByRole("link", { name: /try it free/i })).toHaveAttribute("href", "/try");
  });

  it("shows the path with the guest pill, a playable lesson, and a locked one", async () => {
    const user = userEvent.setup();
    renderAt("/try");
    expect(await screen.findByTestId("guest-banner")).toHaveTextContent("Guest mode · Sign up to save progress");
    expect(await screen.findByRole("link", { name: "अ आ" })).toHaveAttribute("href", "/try/lesson/l1");
    await user.click(screen.getByRole("button", { name: /इ ई \(locked\)/ }));
    expect(screen.getByRole("dialog")).toHaveTextContent("Create a free account to keep going");
    expect(screen.getByRole("button", { name: /continue with google/i })).toBeInTheDocument();
  });

  it("says only exercise XP carries over, not bonuses or gems", async () => {
    localStorage.setItem(
      GUEST_KEY,
      JSON.stringify({ completedLessonIds: ["l1"], xp: 25, streak: 1, lastActiveDate: "2026-11-29", hearts: 5 }),
    );
    const user = userEvent.setup();
    renderAt("/try");
    await user.click(await screen.findByRole("button", { name: /इ ई \(locked\)/ }));
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent("your 1 finished lesson comes with you");
    expect(dialog).toHaveTextContent("Only the exercise XP is saved: no lesson-completion bonus, no perfect bonus, and no gems.");
  });

  it("opens the sign-up modal for a lesson outside the preview", async () => {
    renderAt("/try/lesson/l2");
    expect(await screen.findByRole("dialog")).toHaveTextContent("Create a free account");
  });

  it("still shows the path when the server has no preview yet", async () => {
    renderAt("/try", 404);
    expect(await screen.findByRole("status")).toHaveTextContent(/being set up/i);
    expect(screen.getByRole("button", { name: /अ आ \(locked\)/ })).toBeInTheDocument();
  });
});
