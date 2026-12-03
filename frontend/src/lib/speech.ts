import type { SpeakRequest } from "@/lib/audio";
import type { Stem } from "@/lib/types";

/** What the Play button and autoplay say for an exercise. */
export function speechFor(exercise: Stem): SpeakRequest {
  const payload = exercise.payload;
  const url = exercise.audio_url || payload.audio_url || null;
  const visible = payload.prompt?.sa || payload.glyph || "";
  const audioKey = payload.audio_key || null;
  // Visible Sanskrit: the server maps the text to the course clip, or caches a new one.
  if (visible) return { text: visible, url, audioKey };
  // Listen exercises hide the text, so ask for the clip by key.
  return { text: exercise.guides?.[0]?.glyph || null, url, audioKey };
}
