import { describe, expect, it } from "vitest";
import { applyScore, queueAfterAnswer } from "@/lib/mastery";
import { annotateWords, segmentAksharas, wordIast } from "@/lib/script";

describe("segmenter", () => {
  it("reads vowels, mātrās, virāma, and conjuncts", () => {
    expect(segmentAksharas("अ")).toEqual([{ akshara: "अ", unit_slugs: ["vowel-a"], iast: "a" }]);
    expect(wordIast("का")).toBe("kā");
    expect(wordIast("कि")).toBe("ki");
    expect(wordIast("की")).toBe("kī");
    expect(wordIast("कु")).toBe("ku");
    expect(wordIast("कृ")).toBe("kṛ");
    expect(wordIast("क्")).toBe("k");
    expect(wordIast("कं")).toBe("kaṃ");
    expect(wordIast("कः")).toBe("kaḥ");
    expect(wordIast("क्ष")).toBe("kṣa");
    expect(wordIast("प्रज्ञा")).toBe("prajñā");
    expect(wordIast("कृष्ण")).toBe("kṛṣṇa");
    expect(wordIast("सत्यम्")).toBe("satyam");
    expect(wordIast("अहिंसा")).toBe("ahiṃsā");
    expect(wordIast("क्षत्रिय")).toBe("kṣatriya");
  });

  it("hides IAST only when every gating letter is mastered", () => {
    const rama = new Set(segmentAksharas("रामः").flatMap((part) => part.unit_slugs));
    const words = annotateWords("रामः गच्छति", rama);
    const lexical = words.filter((word) => word.isWord);
    expect(lexical[0].showIast).toBe(false);
    expect(lexical[1].showIast).toBe(true);
    expect(lexical[1].iast).toBe("gacchati");
    expect(annotateWords("रामः", rama, true)[0].showIast).toBe(true);
  });
});

describe("mastery score", () => {
  it("grants mastery at 0.80 with enough evidence and clears it below 0.50", () => {
    let row = {
      mastery_score: 0,
      first_try_correct_count: 5,
      distinct_types: ["script_recognize", "listen_choice"],
      distinct_session_days: 2,
      distinct_session_count: 2,
      is_mastered: false,
    };
    row = applyScore(row, true, true, true);
    expect(row.mastery_score).toBe(0.15);
    row.mastery_score = 0.9;
    row.is_mastered = true;
    row = applyScore(row, false, false, true);
    expect(row.mastery_score).toBe(0.78);
    expect(row.is_mastered).toBe(true);
    row.mastery_score = 0.5;
    row = applyScore(row, false, false, true);
    expect(row.is_mastered).toBe(false);
  });

  it("requeues a miss at the end of the lesson", () => {
    expect(queueAfterAnswer(["a", "b", "c"], 0, false)).toEqual({ queue: ["b", "c", "a"], index: 0 });
    expect(queueAfterAnswer(["a", "b"], 0, true)).toEqual({ queue: ["a", "b"], index: 1 });
  });
});
