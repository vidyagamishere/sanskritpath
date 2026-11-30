import { AudioControls } from "@/components/AudioControls";
import type { Guide } from "@/lib/types";

export function PronunciationGuide({ guide }: { guide: Guide }) {
  return (
    <aside className="rounded-2xl bg-white/80 p-4 text-left shadow-sm" aria-label={`Pronunciation of ${guide.glyph}`}>
      <div className="flex items-center justify-between gap-3">
        <p lang="sa" className="deva text-5xl">{guide.glyph}</p>
        <AudioControls text={guide.glyph} url={guide.audio_url} audioKey={guide.audio_key} />
      </div>
      <p lang="en"><span className="font-semibold">IAST.</span> {guide.iast}</p>
      {guide.approx_en && <p>{guide.approx_en}</p>}
      {guide.articulation && <p>Articulation: {guide.articulation}</p>}
      {guide.length_class && <p>Length: {guide.length_class}</p>}
      {guide.aspiration && <p>Breath: {guide.aspiration}{guide.voicing ? `, ${guide.voicing}` : ""}</p>}
      {guide.contrast_note && <p className="text-sm text-pine">{guide.contrast_note}</p>}
    </aside>
  );
}

export function LetterMasteryGrid({ letters }: { letters: Guide[] }) {
  return (
    <div className="grid grid-cols-6 gap-2" aria-label="Letters you can read">
      {letters.map((letter) => (
        <div key={letter.slug} className={`rounded-xl p-2 text-center ${letter.is_mastered ? "bg-leaf text-cream" : letter.seen_count ? "bg-gold/30" : "bg-white"}`}>
          <div lang="sa" className="deva text-2xl">{letter.glyph}</div>
          <div className="text-xs">{letter.is_mastered ? "read" : letter.seen_count ? "learning" : "new"}</div>
        </div>
      ))}
    </div>
  );
}
