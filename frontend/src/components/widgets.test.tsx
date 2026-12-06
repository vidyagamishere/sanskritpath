import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AudioControls } from "@/components/AudioControls";
import { DevanagariText } from "@/components/DevanagariText";
import { AksharaKeyboard, MatchBoard, WordBank } from "@/components/Exercises";
import { LessonPlayer } from "@/components/LessonPlayer";
import { RequireAuth } from "@/pages/Screens";
import { useAuth } from "@/stores/auth";
import type { GradeResponse, Stem } from "@/lib/types";

const masteredA = new Set(["vowel-a"]);

describe("DevanagariText", () => {
  it("shows IAST until every letter is mastered, then reveals it on tap", async () => {
    const user = userEvent.setup();
    const { rerender } = render(<DevanagariText text="अ" mastered={new Set()} />);
    expect(screen.getByTestId("iast")).toHaveTextContent("a");
    rerender(<DevanagariText text="अ" mastered={masteredA} />);
    expect(screen.queryByTestId("iast")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /show transliteration/i }));
    expect(screen.getByTestId("iast")).toHaveTextContent("a");
    rerender(<DevanagariText text="अ" mastered={masteredA} alwaysShow />);
    expect(screen.getByTestId("iast")).toHaveTextContent("a");
  });
});

describe("practice widgets", () => {
  it("adds and removes word-bank tiles", async () => {
    const user = userEvent.setup();
    const seen: string[][] = [];
    render(<WordBank tiles={["रामः", "अस्ति", "फलम्"]} value={[]} onChange={(next) => seen.push(next)} />);
    await user.click(screen.getByRole("button", { name: "रामः" }));
    expect(seen.at(-1)).toEqual(["रामः"]);
  });

  it("records a match pair", async () => {
    const user = userEvent.setup();
    const seen: { left_id: string; right_id: string }[][] = [];
    render(
      <MatchBoard
        left={[{ id: "l", text: "अ" }]}
        right={[{ id: "r", text: "short a" }]}
        onChange={(next) => seen.push(next)}
      />,
    );
    await user.click(screen.getByRole("button", { name: "अ" }));
    await user.click(screen.getByRole("button", { name: "short a" }));
    expect(seen.at(-1)).toEqual([{ left_id: "l", right_id: "r" }]);
  });

  describe("match board", () => {
    const left = [
      { id: "l1", text: "अ" },
      { id: "l2", text: "आ" },
    ];
    const right = [
      { id: "r1", text: "a as in alone" },
      { id: "r2", text: "ā as in father" },
    ];

    it("shows which tile is picked and which tiles are paired, and tells the learner what to do next", async () => {
      const user = userEvent.setup();
      render(<MatchBoard left={left} right={right} onChange={() => undefined} />);
      expect(screen.getByText(/Tap a letter, then tap its sound/)).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: "अ" }));
      expect(screen.getByRole("button", { name: "अ" })).toHaveAttribute("aria-pressed", "true");
      expect(screen.getByText(/Now tap the sound/)).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: "a as in alone" }));
      expect(screen.getByRole("button", { name: "अ" })).toHaveAttribute("aria-pressed", "true");
      expect(screen.getByRole("button", { name: "a as in alone" })).toHaveAttribute("aria-pressed", "true");
      expect(screen.getByRole("button", { name: "आ" })).toHaveAttribute("aria-pressed", "false");
      // Paired tiles stay clickable (that is how a pair is undone) and carry a number.
      expect(screen.getByRole("button", { name: "अ" })).toBeEnabled();
      expect(screen.getAllByText("1")).toHaveLength(2);
    });

    it("lets the learner start from the sound side", async () => {
      const user = userEvent.setup();
      const seen: { left_id: string; right_id: string }[][] = [];
      render(<MatchBoard left={left} right={right} onChange={(next) => seen.push(next)} />);
      await user.click(screen.getByRole("button", { name: "ā as in father" }));
      expect(screen.getByText(/Now tap the letter/)).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: "आ" }));
      expect(seen.at(-1)).toEqual([{ left_id: "l2", right_id: "r2" }]);
    });

    it("changes the pick when another letter is tapped, and undoes a pair when a paired tile is tapped", async () => {
      const user = userEvent.setup();
      const seen: { left_id: string; right_id: string }[][] = [];
      render(<MatchBoard left={left} right={right} onChange={(next) => seen.push(next)} />);
      await user.click(screen.getByRole("button", { name: "अ" }));
      await user.click(screen.getByRole("button", { name: "आ" }));
      expect(screen.getByRole("button", { name: "अ" })).toHaveAttribute("aria-pressed", "false");
      await user.click(screen.getByRole("button", { name: "ā as in father" }));
      expect(seen.at(-1)).toEqual([{ left_id: "l2", right_id: "r2" }]);
      await user.click(screen.getByRole("button", { name: "आ" }));
      expect(seen.at(-1)).toEqual([]);
      expect(screen.getByRole("button", { name: "ā as in father" })).toHaveAttribute("aria-pressed", "false");
      // Both tiles are free again, so the learner can pair them differently.
      await user.click(screen.getByRole("button", { name: "आ" }));
      await user.click(screen.getByRole("button", { name: "a as in alone" }));
      expect(seen.at(-1)).toEqual([{ left_id: "l2", right_id: "r1" }]);
    });

    it("ignores taps once locked", async () => {
      const user = userEvent.setup();
      const seen: unknown[] = [];
      render(<MatchBoard left={left} right={right} onChange={(next) => seen.push(next)} locked />);
      expect(screen.getByRole("button", { name: "अ" })).toBeDisabled();
      await user.click(screen.getByRole("button", { name: "अ" }));
      expect(seen).toEqual([]);
    });
  });

  it("emits vowels, ka, a mātrā, and virāma", async () => {
    const user = userEvent.setup();
    const keys: string[] = [];
    render(<AksharaKeyboard onInsert={(value) => keys.push(value)} />);
    await user.click(screen.getByRole("button", { name: "अ" }));
    await user.click(screen.getByRole("button", { name: "क" }));
    await user.click(screen.getByRole("button", { name: "ा" }));
    await user.click(screen.getByRole("button", { name: "्" }));
    expect(keys).toEqual(["अ", "क", "ा", "्"]);
  });
});

describe("lesson player", () => {
  const exercise: Stem = {
    id: "ex-1",
    type: "multiple_choice",
    xp: 10,
    tags: [],
    guides: [{ slug: "vowel-a", glyph: "अ", iast: "a", kind: "vowel", approx_en: "a as in alone", articulation: "guttural", seen_count: 0 }],
    payload: {
      prompt: { en: "Which letter is a?" },
      options: [
        { id: "a", label: "अ" },
        { id: "b", label: "आ" },
        { id: "c", label: "इ" },
      ],
    },
  };

  it("keeps Check disabled, then shows the incorrect banner and requeues", async () => {
    const user = userEvent.setup();
    const grades: GradeResponse[] = [];
    render(
      <LessonPlayer
        exercises={[exercise]}
        heartMode="infinite"
        mastered={new Set()}
        alwaysShow={false}
        autoplay={false}
        onGrade={async () => {
          const result: GradeResponse = {
            correct: false,
            xp_awarded: 0,
            hearts_remaining: 5,
            hearts_infinite: true,
            correct_answer_presentation: "अ",
            explanation: "अ is the short a.",
            session_status: "active",
            retry: true,
            newly_mastered: [],
          };
          grades.push(result);
          return result;
        }}
        onFinish={() => undefined}
        onQuit={() => undefined}
      />,
    );
    expect(screen.getByRole("button", { name: "Check" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "अ" }));
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect(screen.getByRole("status")).toHaveTextContent("Not yet");
    expect(screen.getByText(/short a/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByRole("button", { name: "Check" })).toBeDisabled();
    expect(screen.getByText("Let's try this one again")).toBeInTheDocument();
  });

  it("gives a fresh match board when a missed match question comes back", async () => {
    const user = userEvent.setup();
    const match: Stem = {
      id: "match-1",
      type: "match_pairs",
      xp: 10,
      tags: ["match"],
      guides: [],
      payload: {
        prompt: { en: "Match each letter to its sound." },
        left: [
          { id: "l1", text: "अ" },
          { id: "l2", text: "आ" },
        ],
        right: [
          { id: "r1", text: "a as in alone" },
          { id: "r2", text: "ā as in father" },
        ],
      },
    };
    const submitted: unknown[] = [];
    let finished = false;
    render(
      <LessonPlayer
        exercises={[match]}
        heartMode="infinite"
        mastered={new Set()}
        alwaysShow={false}
        autoplay={false}
        onGrade={async (_exercise, answer) => {
          submitted.push(answer);
          const correct = submitted.length > 1;
          return {
            correct,
            xp_awarded: correct ? 10 : 0,
            hearts_remaining: 5,
            hearts_infinite: true,
            correct_answer_presentation: "अ — a as in alone · आ — ā as in father",
            explanation: "",
            session_status: "active",
            retry: !correct,
            newly_mastered: [],
          };
        }}
        onFinish={() => {
          finished = true;
        }}
        onQuit={() => undefined}
      />,
    );
    async function pair(letter: string, sound: string) {
      await user.click(screen.getByRole("button", { name: letter }));
      await user.click(screen.getByRole("button", { name: sound }));
    }
    expect(screen.getByRole("button", { name: "Check" })).toBeDisabled();
    // First try: deliberately crossed.
    await pair("अ", "ā as in father");
    await pair("आ", "a as in alone");
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect(screen.getByRole("status")).toHaveTextContent("Not yet");
    // The board is frozen while the answer is on screen.
    expect(screen.getByRole("button", { name: "अ" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Continue" }));
    // The same question again, with a clean board that can be answered.
    expect(screen.getByText("Let's try this one again")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Check" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "अ" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "ā as in father" })).toBeEnabled();
    await pair("अ", "a as in alone");
    await pair("आ", "ā as in father");
    expect(screen.getByRole("button", { name: "Check" })).toBeEnabled();
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect(screen.getByText("Correct.")).toBeInTheDocument();
    expect(submitted[1]).toEqual({ matches: [{ left_id: "l1", right_id: "r1" }, { left_id: "l2", right_id: "r2" }] });
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await user.click(screen.getByRole("button", { name: "See your result" }));
    expect(finished).toBe(true);
  });

  it("labels a review exercise and hides the pronunciation guide on listen tasks", () => {
    const listen: Stem = {
      id: "listen-1",
      type: "listen_choice",
      xp: 10,
      tags: ["listen", "review"],
      guides: [{ slug: "vowel-a", glyph: "अ", iast: "a", kind: "vowel", seen_count: 0 }],
      payload: {
        prompt: { en: "Review. Listen, then pick a letter you already know." },
        audio_key: "vowel_a",
        options: [
          { id: "a", label: "अ" },
          { id: "b", label: "आ" },
        ],
      },
    };
    render(
      <LessonPlayer
        exercises={[listen]}
        heartMode="infinite"
        mastered={new Set()}
        alwaysShow={false}
        autoplay={false}
        onGrade={async () => ({
          correct: true,
          xp_awarded: 10,
          hearts_remaining: 5,
          hearts_infinite: true,
          correct_answer_presentation: "अ",
          explanation: "",
          session_status: "active",
          retry: false,
          newly_mastered: [],
        })}
        onFinish={() => undefined}
        onQuit={() => undefined}
      />,
    );
    expect(screen.getByText("Review")).toBeInTheDocument();
    expect(screen.queryByLabelText(/Pronunciation of/)).not.toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /^Play / })).toHaveLength(1);
  });

  it("shows one Play button and the guide only when a letter is introduced", () => {
    const intro: Stem = {
      id: "intro-1",
      type: "script_recognize",
      xp: 10,
      tags: ["introduce"],
      guides: [{ slug: "vowel-a", glyph: "अ", iast: "a", kind: "vowel", approx_en: "a as in alone", seen_count: 0 }],
      payload: {
        prompt: { en: "What sound does अ make?", sa: "अ" },
        glyph: "अ",
        introduce: true,
        audio_key: "vowel_a",
        options: [
          { id: "a", label: "a" },
          { id: "b", label: "ā" },
        ],
      },
    };
    render(
      <LessonPlayer
        exercises={[intro]}
        heartMode="infinite"
        mastered={new Set()}
        alwaysShow={false}
        autoplay={false}
        onGrade={async () => ({
          correct: true,
          xp_awarded: 10,
          hearts_remaining: 5,
          hearts_infinite: true,
          correct_answer_presentation: "a",
          explanation: "",
          session_status: "active",
          retry: false,
          newly_mastered: [],
        })}
        onFinish={() => undefined}
        onQuit={() => undefined}
      />,
    );
    expect(screen.getByLabelText("Pronunciation of अ")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /^Play / })).toHaveLength(1);
  });
});

describe("auth guard", () => {
  it("sends a signed-out visitor to login", () => {
    useAuth.setState({ token: null, ready: true });
    render(
      <MemoryRouter initialEntries={["/learn"]}>
        <Routes>
          <Route element={<RequireAuth />}>
            <Route path="/learn" element={<p>Learn</p>} />
          </Route>
          <Route path="/login" element={<p>Login</p>} />
        </Routes>
      </MemoryRouter>,
    );
    expect(screen.getByText("Login")).toBeInTheDocument();
  });
});

describe("audio fallback", () => {
  afterEach(() => vi.restoreAllMocks());

  it("shows visible Play and Slow buttons that ask the server first", async () => {
    const user = userEvent.setup();
    const sources: string[] = [];
    vi.spyOn(window.HTMLMediaElement.prototype, "play").mockImplementation(function (this: HTMLMediaElement) {
      sources.push(this.src);
      return Promise.resolve();
    });
    render(<AudioControls text="अ" />);
    expect(screen.getByRole("button", { name: /^Play / })).toHaveTextContent("🔊 Play");
    expect(screen.getByRole("button", { name: /^Slow replay / })).toHaveTextContent("🐢 Slow");
    await user.click(screen.getByRole("button", { name: /^Slow replay / }));
    expect(sources[0]).toContain("/api/v1/audio?text=%E0%A4%85");
  });

  it("asks Web Speech for hi-IN only when the server clip fails", async () => {
    const user = userEvent.setup();
    vi.spyOn(window.HTMLMediaElement.prototype, "play").mockRejectedValue(new Error("503"));
    const speak = vi.fn();
    Object.defineProperty(window, "speechSynthesis", {
      configurable: true,
      value: { cancel: vi.fn(), speak },
    });
    render(<AudioControls text="अ" />);
    await user.click(screen.getByRole("button", { name: /^Play / }));
    const utterance = speak.mock.calls[0][0] as SpeechSynthesisUtterance;
    expect(utterance.lang).toBe("hi-IN");
    expect(utterance.text).toBe("अ");
  });
});
