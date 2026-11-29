import { useMemo, useState } from "react";
import { AudioControls } from "@/components/AudioControls";
import type { Stem } from "@/lib/types";

const KEYS = ["अ", "आ", "इ", "ई", "उ", "ऊ", "ए", "ओ", "क", "ा", "ि", "ी", "ु", "्", "ं", "ः"];

export function AksharaKeyboard({ onInsert }: { onInsert: (value: string) => void }) {
  return (
    <div className="grid grid-cols-8 gap-2" aria-label="Devanagari keyboard">
      {KEYS.map((key) => (
        <button key={key} type="button" className="deva rounded-xl bg-white text-xl" onClick={() => onInsert(key)}>
          {key}
        </button>
      ))}
      <button type="button" className="rounded-xl bg-cream" aria-label="Backspace" onClick={() => onInsert("\b")}>
        ⌫
      </button>
    </div>
  );
}

export function ChoiceGrid({ options, value, onChange }: { options: { id: string; label: string; label_iast?: string }[]; value: string; onChange: (id: string) => void }) {
  return (
    <div className="grid gap-3">
      {options.map((option) => (
        <button
          key={option.id}
          type="button"
          aria-pressed={value === option.id}
          className={`rounded-2xl border px-4 py-3 text-left ${value === option.id ? "border-leaf bg-leaf text-cream" : "border-pine/20 bg-white"}`}
          onClick={() => onChange(option.id)}
        >
          <span className="deva text-2xl">{option.label}</span>
          {option.label_iast && <span lang="en" className="ml-2 text-sm">{option.label_iast}</span>}
        </button>
      ))}
    </div>
  );
}

export function WordBank({ tiles, value, onChange }: { tiles: string[]; value: string[]; onChange: (next: string[]) => void }) {
  const remaining = useMemo(() => {
    const used = [...value];
    return tiles.filter((tile) => {
      const index = used.indexOf(tile);
      if (index === -1) return true;
      used.splice(index, 1);
      return false;
    });
  }, [tiles, value]);
  return (
    <div>
      <div className="mb-3 min-h-14 rounded-2xl bg-white p-3" aria-label="Answer">
        {value.map((tile, index) => (
          <button key={`${tile}-${index}`} type="button" className="deva m-1 rounded-xl bg-leaf px-3 text-xl text-cream" onClick={() => onChange(value.filter((_, item) => item !== index))}>
            {tile}
          </button>
        ))}
      </div>
      <div aria-label="Word bank">
        {remaining.map((tile, index) => (
          <button key={`${tile}-bank-${index}`} type="button" className="deva m-1 rounded-xl border border-pine/30 bg-cream px-3 text-xl" onClick={() => onChange([...value, tile])}>
            {tile}
          </button>
        ))}
      </div>
    </div>
  );
}

export function MatchBoard({
  left,
  right,
  onChange,
}: {
  left: { id: string; text: string }[];
  right: { id: string; text: string }[];
  onChange: (matches: { left_id: string; right_id: string }[]) => void;
}) {
  const [picked, setPicked] = useState<string | null>(null);
  const [matches, setMatches] = useState<{ left_id: string; right_id: string }[]>([]);
  const [note, setNote] = useState("");
  const usedLeft = new Set(matches.map((item) => item.left_id));
  const usedRight = new Set(matches.map((item) => item.right_id));
  function chooseRight(rightId: string) {
    if (!picked) return;
    setMatches((current) => {
      const next = [...current, { left_id: picked, right_id: rightId }];
      onChange(next);
      return next;
    });
    setPicked(null);
    setNote("");
  }
  return (
    <div>
      <p aria-live="polite" className="min-h-6 text-sm">{note}</p>
      <div className="grid grid-cols-2 gap-3">
        <div>
          {left.map((item) => (
            <button key={item.id} type="button" disabled={usedLeft.has(item.id)} className="deva mb-2 block w-full rounded-xl bg-white text-2xl" onClick={() => setPicked(item.id)}>
              {item.text}
            </button>
          ))}
        </div>
        <div>
          {right.map((item) => (
            <button
              key={item.id}
              type="button"
              disabled={usedRight.has(item.id)}
              className="mb-2 block w-full rounded-xl bg-white"
              onClick={() => {
                if (!picked) setNote("Choose a letter on the left first.");
                else chooseRight(item.id);
              }}
            >
              {item.text}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

export function TraceOrReveal({ glyph, iast }: { glyph: string; iast?: string }) {
  return (
    <div className="rounded-3xl bg-white p-6 text-center">
      <p className="text-sm text-pine">Watch the shape, then choose it below.</p>
      <p lang="sa" className="deva text-7xl">{glyph}</p>
      {iast && <p lang="en">{iast}</p>}
      <AudioControls text={glyph} />
    </div>
  );
}

export function answerFrom(exercise: Stem, state: { optionId: string; text: string; sequence: string[]; matches: { left_id: string; right_id: string }[] }) {
  if (exercise.type === "word_bank") return { sequence: state.sequence };
  if (exercise.type === "match_pairs") return { matches: state.matches };
  if (exercise.type === "translate_sa_en" || exercise.type === "translate_en_sa" || exercise.type === "listen_type" || exercise.type === "fill_blank") {
    if (exercise.payload.input === "bank") return { text: state.sequence[0] || state.text, sequence: state.sequence };
    return { text: state.text };
  }
  if (exercise.type === "table_drill") return { cells: { answer: state.text } };
  return { option_id: state.optionId };
}

export function hasAnswer(exercise: Stem, state: { optionId: string; text: string; sequence: string[]; matches: { left_id: string; right_id: string }[] }) {
  if (exercise.type === "word_bank") return state.sequence.length > 0;
  if (exercise.type === "match_pairs") return state.matches.length === (exercise.payload.left?.length || 0) && state.matches.length > 0;
  if (["translate_sa_en", "translate_en_sa", "listen_type", "fill_blank", "table_drill"].includes(exercise.type)) {
    return exercise.payload.input === "bank" ? state.sequence.length > 0 : state.text.trim().length > 0;
  }
  return Boolean(state.optionId);
}
