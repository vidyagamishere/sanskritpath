/** Play a cached clip, or fall back to Web Speech Hindi (hi-IN). */

export interface SpeakRequest {
  text?: string | null;
  url?: string | null;
  slow?: boolean;
}

let unlock: HTMLAudioElement | null = null;

export function playSpeech(request: SpeakRequest) {
  if (request.url) {
    const audio = new Audio(request.url);
    audio.playbackRate = request.slow ? 0.75 : 1;
    return audio.play().catch(() => speakWithBrowser(request));
  }
  speakWithBrowser(request);
  return Promise.resolve();
}

export function speakWithBrowser(request: SpeakRequest) {
  if (!request.text || typeof window === "undefined" || !window.speechSynthesis) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(request.text);
  utterance.lang = "hi-IN";
  utterance.rate = request.slow ? 0.7 : 0.92;
  window.speechSynthesis.speak(utterance);
}

export function unlockAudio() {
  if (unlock) return;
  unlock = new Audio();
}
