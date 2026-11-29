import "@testing-library/jest-dom/vitest";

if (typeof window.SpeechSynthesisUtterance === "undefined") {
  class Utterance {
    lang = "";
    rate = 1;
    text: string;
    constructor(text = "") {
      this.text = text;
    }
  }
  window.SpeechSynthesisUtterance = Utterance as unknown as typeof SpeechSynthesisUtterance;
}
