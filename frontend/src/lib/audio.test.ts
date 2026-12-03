import { audioSource, playSpeech, stopSpeech } from "@/lib/audio";
import { speechFor } from "@/lib/speech";
import type { Stem } from "@/lib/types";

describe("audio source order", () => {
  it("prefers the cached URL, then the key, then Devanagari text", () => {
    expect(audioSource({ url: "https://cdn/x.mp3", audioKey: "vowel_a", text: "अ" })).toBe("https://cdn/x.mp3");
    expect(audioSource({ audioKey: "vowel_a", text: "अ" })).toMatch(/\/api\/v1\/audio\?key=vowel_a$/);
    expect(audioSource({ text: "राम" })).toMatch(/\/api\/v1\/audio\?text=/);
    expect(audioSource({ text: "hello" })).toBeNull();
    expect(audioSource({})).toBeNull();
  });

  it("plays slow at 0.75 and reports the server path", async () => {
    let rate = 0;
    vi.spyOn(window.HTMLMediaElement.prototype, "play").mockImplementation(function (this: HTMLMediaElement) {
      rate = this.playbackRate;
      return Promise.resolve();
    });
    await expect(playSpeech({ audioKey: "vowel_a", slow: true })).resolves.toBe("server");
    expect(rate).toBe(0.75);
    vi.restoreAllMocks();
  });

  it("returns none when the server fails and there is no text for Web Speech", async () => {
    vi.spyOn(window.HTMLMediaElement.prototype, "play").mockRejectedValue(new Error("502"));
    vi.spyOn(console, "info").mockImplementation(() => undefined);
    await expect(playSpeech({ audioKey: "vowel_a" })).resolves.toBe("none");
    vi.restoreAllMocks();
  });
});

describe("stopSpeech", () => {
  it("pauses the current clip", async () => {
    const paused: string[] = [];
    vi.spyOn(window.HTMLMediaElement.prototype, "play").mockImplementation(function (this: HTMLMediaElement) {
      this.pause = () => {
        paused.push(this.src);
      };
      return Promise.resolve();
    });
    await playSpeech({ audioKey: "vowel_a" });
    stopSpeech();
    expect(paused.length).toBe(1);
    vi.restoreAllMocks();
  });
});

describe("speechFor", () => {
  const base = { id: "e1", type: "listen_choice", payload: { audio_key: "vowel_a", prompt: { en: "Listen" } } } as unknown as Stem;

  it("uses the hidden audio key for listen exercises", () => {
    expect(speechFor(base)).toEqual({ text: null, url: null, audioKey: "vowel_a" });
  });

  it("uses visible Sanskrit text otherwise", () => {
    const stem = { ...base, type: "script_recognize", payload: { ...base.payload, glyph: "अ" } } as unknown as Stem;
    expect(speechFor(stem)).toEqual({ text: "अ", url: null, audioKey: "vowel_a" });
  });
});
