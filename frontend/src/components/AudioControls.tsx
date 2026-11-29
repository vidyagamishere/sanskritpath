import { playSpeech } from "@/lib/audio";

export function AudioControls({
  text,
  url,
  compact = false,
}: {
  text?: string | null;
  url?: string | null;
  compact?: boolean;
}) {
  return (
    <span className="inline-flex gap-1">
      <button type="button" className="rounded-full bg-pine px-3 text-sm text-cream" aria-label={`Play ${text || "audio"}`} onClick={() => playSpeech({ text, url })}>
        {compact ? "▶" : "Play"}
      </button>
      <button type="button" className="rounded-full border border-pine px-3 text-sm text-pine" aria-label={`Slow replay ${text || "audio"}`} onClick={() => playSpeech({ text, url, slow: true })}>
        {compact ? "0.75×" : "Slow"}
      </button>
    </span>
  );
}
