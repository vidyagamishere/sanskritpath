import { useState } from "react";
import { playSpeech, type SpeechResult } from "@/lib/audio";

export function AudioControls({
  text,
  url,
  audioKey,
  compact = false,
  label,
}: {
  text?: string | null;
  url?: string | null;
  audioKey?: string | null;
  compact?: boolean;
  label?: string;
}) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<SpeechResult | null>(null);
  const name = label || text || "audio";

  async function play(slow: boolean) {
    setBusy(true);
    try {
      setResult(await playSpeech({ text, url, audioKey, slow }));
    } finally {
      setBusy(false);
    }
  }

  return (
    <span className="inline-flex flex-wrap items-center gap-1" data-audio-controls="">
      <button
        type="button"
        className={`rounded-full bg-pine text-cream ${compact ? "px-2 text-sm" : "px-4 py-1"}`}
        aria-label={`Play ${name}`}
        aria-busy={busy}
        onClick={() => void play(false)}
      >
        {compact ? "🔊" : "🔊 Play"}
      </button>
      <button
        type="button"
        className={`rounded-full border border-pine text-pine ${compact ? "px-2 text-sm" : "px-4 py-1"}`}
        aria-label={`Slow replay ${name}`}
        aria-busy={busy}
        onClick={() => void play(true)}
      >
        {compact ? "🐢" : "🐢 Slow"}
      </button>
      {result === "none" && !compact && <span role="status" className="text-xs text-rose">Audio is unavailable right now.</span>}
    </span>
  );
}
