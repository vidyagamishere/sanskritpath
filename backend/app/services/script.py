"""Akshara segmentation shared by grading, mastery, and the client.

`segment_aksharas` walks Unicode order: consonant, optional virama joins,
optional mātrā, then anusvāra / visarga / candrabindu.
"""

from __future__ import annotations

import re

from app.data.phonetics import (
    CONJUNCT_SEQUENCES,
    CONS_BY_GLYPH,
    DIGIT_BY_GLYPH,
    MARK_ANUSVARA,
    MARK_CANDRA,
    MARK_VIRAMA,
    MARK_VISARGA,
    MATRA_BY_GLYPH,
    VOWEL_BY_GLYPH,
)

ZW = frozenset("\u200c\u200d")
VIRAMA = "्"
# Devanagari dandas are separators, not parts of a word.
SPLIT_RE = re.compile(r"(\s+|[।॥])")


def segment_aksharas(text: str) -> list[dict]:
    """Return aksharas as `{akshara, unit_slugs, iast}`."""
    chars = [ch for ch in text if ch not in ZW]
    out: list[dict] = []
    i = 0
    n = len(chars)
    while i < n:
        ch = chars[i]
        if ch.isspace() or ch in "।॥":
            i += 1
            continue
        if ch in VOWEL_BY_GLYPH:
            row = VOWEL_BY_GLYPH[ch]
            i += 1
            slugs = [row["slug"]]
            iast = row["iast"]
            glyph = ch
            i, slugs, iast, glyph = _consume_marks(chars, i, slugs, iast, glyph)
            out.append({"akshara": glyph, "unit_slugs": slugs, "iast": iast})
            continue
        if ch in CONS_BY_GLYPH:
            bases = [ch]
            slugs = [CONS_BY_GLYPH[ch]["slug"]]
            i += 1
            while i + 1 < n and chars[i] == VIRAMA and chars[i + 1] in CONS_BY_GLYPH:
                slugs.append(MARK_VIRAMA["slug"])
                nxt = chars[i + 1]
                bases.append(nxt)
                slugs.append(CONS_BY_GLYPH[nxt]["slug"])
                i += 2
            halant = False
            if i < n and chars[i] == VIRAMA:
                halant = True
                slugs.append(MARK_VIRAMA["slug"])
                i += 1
            matra = None
            if not halant and i < n and chars[i] in MATRA_BY_GLYPH:
                matra = MATRA_BY_GLYPH[chars[i]]
                slugs.append(matra["slug"])
                i += 1
            key = VIRAMA.join(bases)
            if key in CONJUNCT_SEQUENCES and len(bases) > 1:
                slugs.append(CONJUNCT_SEQUENCES[key]["slug"])
            iast = _consonant_iast(bases, matra, halant)
            glyph = _consonant_glyph(bases, matra, halant)
            i, slugs, iast, glyph = _consume_marks(chars, i, slugs, iast, glyph)
            out.append({"akshara": glyph, "unit_slugs": slugs, "iast": iast})
            continue
        if ch in DIGIT_BY_GLYPH:
            row = DIGIT_BY_GLYPH[ch]
            out.append({"akshara": ch, "unit_slugs": [row["slug"]], "iast": row["iast"]})
            i += 1
            continue
        if ch == "ॐ":
            out.append(
                {
                    "akshara": "ॐ",
                    "unit_slugs": ["vowel-o", "mark-anusvara"],
                    "iast": "oṃ",
                }
            )
            i += 1
            continue
        i += 1
    return out


def _consume_marks(
    chars: list[str], i: int, slugs: list[str], iast: str, glyph: str
) -> tuple[int, list[str], str, str]:
    while i < len(chars) and chars[i] in (MARK_ANUSVARA["glyph"], MARK_VISARGA["glyph"], MARK_CANDRA["glyph"]):
        mark = chars[i]
        if mark == MARK_ANUSVARA["glyph"]:
            slugs.append(MARK_ANUSVARA["slug"])
            iast += MARK_ANUSVARA["stem"]
        elif mark == MARK_VISARGA["glyph"]:
            slugs.append(MARK_VISARGA["slug"])
            iast += MARK_VISARGA["stem"]
        else:
            slugs.append(MARK_CANDRA["slug"])
            iast += MARK_CANDRA["stem"]
        glyph += mark
        i += 1
    return i, slugs, iast, glyph


def _consonant_iast(bases: list[str], matra: dict | None, halant: bool) -> str:
    parts: list[str] = []
    for index, glyph in enumerate(bases):
        stem = CONS_BY_GLYPH[glyph]["stem"]
        last = index == len(bases) - 1
        if not last:
            parts.append(stem)
            continue
        if halant:
            parts.append(stem)
        elif matra is None:
            parts.append(stem + "a")
        else:
            parts.append(stem + matra["stem"])
    return "".join(parts)


def _consonant_glyph(bases: list[str], matra: dict | None, halant: bool) -> str:
    body = VIRAMA.join(bases)
    if halant:
        body += VIRAMA
    elif matra is not None:
        body += matra["glyph"]
    return body


def word_iast(text: str) -> str:
    return "".join(part["iast"] for part in segment_aksharas(text))


def iter_tokens(text: str) -> list[tuple[str, bool]]:
    """Split into `(token, is_sanskrit_word)` while keeping spaces and dandas."""
    tokens: list[tuple[str, bool]] = []
    for part in SPLIT_RE.split(text):
        if part == "":
            continue
        if part.isspace() or part in "।॥":
            tokens.append((part, False))
            continue
        has_deva = any("\u0900" <= ch <= "\u097f" or ch == "ॐ" for ch in part)
        tokens.append((part, has_deva))
    return tokens


def gating_slugs(unit_slugs: list[str], gates: dict[str, bool]) -> list[str]:
    return [slug for slug in unit_slugs if gates.get(slug, True)]


def annotate_words(
    text: str,
    mastered: set[str],
    gates: dict[str, bool],
    *,
    always_show_iast: bool = False,
) -> list[dict]:
    """Per-word IAST visibility.

    A word shows IAST when any mastery-gate unit is unmastered.
    Rare non-gate letters never block fading once every gate unit is mastered.
    A word with no gate units keeps IAST, so a lone rare letter is not hidden.
    """
    annotated: list[dict] = []
    for token, is_word in iter_tokens(text):
        if not is_word:
            annotated.append(
                {"text": token, "is_word": False, "iast": "", "show_iast": False, "unit_slugs": []}
            )
            continue
        parts = segment_aksharas(token)
        slugs: list[str] = []
        for part in parts:
            slugs.extend(part["unit_slugs"])
        gates_in_word = gating_slugs(slugs, gates)
        if always_show_iast or not gates_in_word:
            show = True
        else:
            show = any(slug not in mastered for slug in gates_in_word)
        annotated.append(
            {
                "text": token,
                "is_word": True,
                "iast": "".join(part["iast"] for part in parts),
                "show_iast": show,
                "unit_slugs": slugs,
            }
        )
    return annotated
