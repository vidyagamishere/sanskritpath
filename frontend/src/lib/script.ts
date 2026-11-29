import phonetics from "./phonetics.json";

export interface Akshara {
  akshara: string;
  unit_slugs: string[];
  iast: string;
}

export interface AnnotatedWord {
  text: string;
  isWord: boolean;
  iast: string;
  showIast: boolean;
  unitSlugs: string[];
}

const vowels = phonetics.vowels as Record<string, { slug: string; iast: string }>;
const consonants = phonetics.consonants as Record<string, { slug: string; stem: string }>;
const matras = phonetics.matras as Record<string, { slug: string; stem: string }>;
const digits = phonetics.digits as Record<string, { slug: string; iast: string }>;
const conjuncts = phonetics.conjuncts as Record<string, string>;
const gates = phonetics.gates as Record<string, boolean>;
const marks = phonetics.marks;

const ZW = new Set(["\u200c", "\u200d"]);
const VIRAMA = marks.virama;

export function segmentAksharas(text: string): Akshara[] {
  const chars = [...text].filter((ch) => !ZW.has(ch));
  const out: Akshara[] = [];
  let i = 0;
  while (i < chars.length) {
    const ch = chars[i];
    if (ch.trim() === "" || ch === "।" || ch === "॥") {
      i += 1;
      continue;
    }
    if (vowels[ch]) {
      const row = vowels[ch];
      i += 1;
      let slugs = [row.slug];
      let iast = row.iast;
      let glyph = ch;
      ({ i, slugs, iast, glyph } = consumeMarks(chars, i, slugs, iast, glyph));
      out.push({ akshara: glyph, unit_slugs: slugs, iast });
      continue;
    }
    if (consonants[ch]) {
      const bases = [ch];
      let slugs = [consonants[ch].slug];
      i += 1;
      while (i + 1 < chars.length && chars[i] === VIRAMA && consonants[chars[i + 1]]) {
        slugs.push("mark-virama");
        const next = chars[i + 1];
        bases.push(next);
        slugs.push(consonants[next].slug);
        i += 2;
      }
      let halant = false;
      if (i < chars.length && chars[i] === VIRAMA) {
        halant = true;
        slugs.push("mark-virama");
        i += 1;
      }
      let matra: { slug: string; stem: string; glyph: string } | null = null;
      if (!halant && i < chars.length && matras[chars[i]]) {
        matra = { ...matras[chars[i]], glyph: chars[i] };
        slugs.push(matra.slug);
        i += 1;
      }
      const key = bases.join(VIRAMA);
      if (conjuncts[key] && bases.length > 1) slugs.push(conjuncts[key]);
      let iast = consonantIast(bases, matra, halant);
      let glyph = consonantGlyph(bases, matra, halant);
      ({ i, slugs, iast, glyph } = consumeMarks(chars, i, slugs, iast, glyph));
      out.push({ akshara: glyph, unit_slugs: slugs, iast });
      continue;
    }
    if (digits[ch]) {
      out.push({ akshara: ch, unit_slugs: [digits[ch].slug], iast: digits[ch].iast });
      i += 1;
      continue;
    }
    if (ch === "ॐ") {
      out.push({ akshara: "ॐ", unit_slugs: ["vowel-o", "mark-anusvara"], iast: "oṃ" });
      i += 1;
      continue;
    }
    i += 1;
  }
  return out;
}

function consumeMarks(chars: string[], i: number, slugs: string[], iast: string, glyph: string) {
  while (i < chars.length && (chars[i] === marks.anusvara || chars[i] === marks.visarga || chars[i] === marks.candra)) {
    if (chars[i] === marks.anusvara) {
      slugs.push("mark-anusvara");
      iast += marks.anusvaraIast;
    } else if (chars[i] === marks.visarga) {
      slugs.push("mark-visarga");
      iast += marks.visargaIast;
    } else {
      slugs.push("mark-candrabindu");
      iast += marks.candraIast;
    }
    glyph += chars[i];
    i += 1;
  }
  return { i, slugs, iast, glyph };
}

function consonantIast(bases: string[], matra: { stem: string } | null, halant: boolean) {
  return bases
    .map((glyph, index) => {
      const stem = consonants[glyph].stem;
      const last = index === bases.length - 1;
      if (!last) return stem;
      if (halant) return stem;
      if (!matra) return `${stem}a`;
      return stem + matra.stem;
    })
    .join("");
}

function consonantGlyph(bases: string[], matra: { glyph: string } | null, halant: boolean) {
  let body = bases.join(VIRAMA);
  if (halant) body += VIRAMA;
  else if (matra) body += matra.glyph;
  return body;
}

export function wordIast(text: string) {
  return segmentAksharas(text).map((part) => part.iast).join("");
}

export function annotateWords(text: string, mastered: Set<string>, alwaysShowIast = false): AnnotatedWord[] {
  const parts = text.split(/(\s+|[।॥])/).filter((part) => part !== "");
  return parts.map((token) => {
    const isWord = [...token].some((ch) => (ch >= "\u0900" && ch <= "\u097f") || ch === "ॐ");
    if (!isWord || token.trim() === "" || token === "।" || token === "॥") {
      return { text: token, isWord: false, iast: "", showIast: false, unitSlugs: [] };
    }
    const pieces = segmentAksharas(token);
    const unitSlugs = pieces.flatMap((part) => part.unit_slugs);
    const gating = unitSlugs.filter((slug) => gates[slug] !== false);
    const showIast = alwaysShowIast || gating.length === 0 || gating.some((slug) => !mastered.has(slug));
    return { text: token, isWord: true, iast: pieces.map((part) => part.iast).join(""), showIast, unitSlugs };
  });
}

export function gatingSlugs() {
  return gates;
}
