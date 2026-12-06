import { useMemo, useState } from "react";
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

type MatchPair = { left_id: string; right_id: string };

// Static class names so Tailwind keeps them. Each pair gets its own colour and number,
// so a pair can be told apart by more than colour.
const PAIR_STYLES = [
  "border-leaf bg-leaf/15",
  "border-saffron bg-saffron/15",
  "border-gold bg-gold/20",
  "border-rose bg-rose/15",
  "border-pine bg-pine/15",
  "border-ink bg-ink/10",
];

export function MatchBoard({
  left,
  right,
  onChange,
  locked = false,
}: {
  left: { id: string; text: string }[];
  right: { id: string; text: string }[];
  onChange: (matches: MatchPair[]) => void;
  /** Freeze the board once the answer has been checked. */
  locked?: boolean;
}) {
  const [picked, setPicked] = useState<{ side: "left" | "right"; id: string } | null>(null);
  const [matches, setMatches] = useState<MatchPair[]>([]);

  function commit(next: MatchPair[]) {
    setMatches(next);
    onChange(next);
  }

  function choose(side: "left" | "right", id: string) {
    if (locked) return;
    const used = matches.find((item) => (side === "left" ? item.left_id : item.right_id) === id);
    if (used) {
      // Tapping a paired tile takes the pair apart again.
      setPicked(null);
      commit(matches.filter((item) => item !== used));
      return;
    }
    if (picked && picked.side !== side) {
      const pair = side === "left" ? { left_id: id, right_id: picked.id } : { left_id: picked.id, right_id: id };
      setPicked(null);
      commit([...matches, pair]);
      return;
    }
    setPicked(picked && picked.side === side && picked.id === id ? null : { side, id });
  }

  function tile(side: "left" | "right", item: { id: string; text: string }) {
    const index = matches.findIndex((pair) => (side === "left" ? pair.left_id : pair.right_id) === item.id);
    const paired = index >= 0;
    const active = picked?.side === side && picked.id === item.id;
    const style = paired ? `${PAIR_STYLES[index % PAIR_STYLES.length]}` : active ? "border-saffron bg-saffron text-cream ring-2 ring-saffron/40" : "border-pine/20 bg-white";
    return (
      <div key={item.id} className="relative mb-2">
        <button
          type="button"
          aria-pressed={paired || active}
          disabled={locked}
          className={`${side === "left" ? "deva text-2xl" : ""} block w-full rounded-xl border-2 px-2 py-2 ${style}`}
          onClick={() => choose(side, item.id)}
        >
          {item.text}
        </button>
        {paired && (
          <span aria-hidden="true" className="pointer-events-none absolute right-1 top-1 grid h-5 w-5 place-items-center rounded-full bg-pine text-xs text-cream">
            {index + 1}
          </span>
        )}
      </div>
    );
  }

  let note = "Tap a letter, then tap its sound. Tap a matched tile to undo it.";
  if (picked) note = picked.side === "left" ? "Now tap the sound that goes with it." : "Now tap the letter that goes with it.";
  else if (matches.length === left.length && left.length > 0) note = "All matched. Press Check.";
  return (
    <div>
      <p aria-live="polite" className="mb-3 min-h-6 text-sm">{note}</p>
      <div className="grid grid-cols-2 gap-3">
        <div>{left.map((item) => tile("left", item))}</div>
        <div>{right.map((item) => tile("right", item))}</div>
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
