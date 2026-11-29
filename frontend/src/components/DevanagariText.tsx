import { useState } from "react";
import { AudioControls } from "@/components/AudioControls";
import { annotateWords } from "@/lib/script";

export function DevanagariText({
  text,
  mastered,
  alwaysShow = false,
}: {
  text: string;
  mastered: Set<string>;
  alwaysShow?: boolean;
}) {
  const words = annotateWords(text, mastered, alwaysShow);
  const [revealed, setRevealed] = useState<Record<number, boolean>>({});
  return (
    <span lang="sa" className="deva inline-flex flex-wrap items-end text-3xl text-ink">
      {words.map((word, index) => {
        if (!word.isWord) return <span key={`${word.text}-${index}`}>{word.text}</span>;
        const show = word.showIast || revealed[index];
        return (
          <span key={`${word.text}-${index}`} className="mx-1 inline-flex flex-col items-center">
            <span className="inline-flex items-center gap-1">
              <span>{word.text}</span>
              <AudioControls text={word.text} compact />
            </span>
            {show ? (
              <span data-testid="iast" lang="en" className="text-sm text-pine">{word.iast}</span>
            ) : (
              <button
                type="button"
                className="text-xs text-saffron underline decoration-dotted"
                aria-label={`Show transliteration for ${word.text}`}
                onClick={() => setRevealed((current) => ({ ...current, [index]: true }))}
              >
                ā
              </button>
            )}
          </span>
        );
      })}
    </span>
  );
}
