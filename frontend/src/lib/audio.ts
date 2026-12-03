/**
 * Sanskrit audio.
 *
 * Order: a cached clip URL from the API payload, then the backend audio
 * endpoint (`/api/v1/audio?key=` or `?text=`), which redirects to the cached
 * MP3 and generates it once on a miss. Web Speech (hi-IN) is only the fallback
 * when the server cannot give us a clip. Bodhan Indic-Speak has no speed
 * parameter, so Slow uses playbackRate 0.75.
 */

export interface SpeakRequest {
  text?: string | null;
  url?: string | null;
  audioKey?: string | null;
  slow?: boolean;
}

export type SpeechResult = "server" | "browser" | "none";

const apiBase = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const DEVANAGARI = /[\u0900-\u097F]/;

let current: HTMLAudioElement | null = null;
let unlock: HTMLAudioElement | null = null;

export function audioSource(request: SpeakRequest): string | null {
  if (request.url) return request.url;
  if (request.audioKey) return `${apiBase}/api/v1/audio?key=${encodeURIComponent(request.audioKey)}`;
  const text = (request.text || "").trim();
  if (text && DEVANAGARI.test(text) && text.length <= 60) {
    return `${apiBase}/api/v1/audio?text=${encodeURIComponent(text)}`;
  }
  return null;
}

export function stopSpeech() {
  if (current) {
    try {
      current.pause();
    } catch {
      // jsdom does not implement pause.
    }
    current = null;
  }
  if (typeof window !== "undefined") window.speechSynthesis?.cancel();
}

export async function playSpeech(request: SpeakRequest): Promise<SpeechResult> {
  const src = audioSource(request);
  if (src && typeof Audio !== "undefined") {
    try {
      stopSpeech();
      const audio = new Audio(src);
      current = audio;
      audio.preload = "auto";
      audio.playbackRate = request.slow ? 0.75 : 1;
      // Some browsers reset playbackRate when a new source loads.
      audio.defaultPlaybackRate = audio.playbackRate;
      await audio.play();
      return "server";
    } catch (error) {
      if (typeof console !== "undefined") console.info("Server audio unavailable, using the browser voice.", error);
    }
  }
  return speakWithBrowser(request) ? "browser" : "none";
}

export function speakWithBrowser(request: SpeakRequest): boolean {
  if (!request.text || typeof window === "undefined" || !window.speechSynthesis) return false;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(request.text);
  utterance.lang = "hi-IN";
  utterance.rate = request.slow ? 0.7 : 0.92;
  window.speechSynthesis.speak(utterance);
  return true;
}

export function unlockAudio() {
  if (unlock) return;
  unlock = new Audio();
}
