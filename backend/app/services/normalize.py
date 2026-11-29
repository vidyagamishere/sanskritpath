"""Answer normalization for Devanagari, IAST, Harvard-Kyoto, and English."""

from __future__ import annotations

import re
import unicodedata

_PUNCT = re.compile(r"[^\w\sāīūṛṝḷḹṅñṭḍṇśṣḥṃṁ]", re.UNICODE)
_SPACE = re.compile(r"\s+")

# Longer Harvard-Kyoto tokens first. Case is significant (A = ā, a = a).
_HK = [
    ("lR", "ḷ"),
    ("RR", "ṝ"),
    ("ai", "ai"),
    ("au", "au"),
    ("Th", "ṭh"),
    ("Dh", "ḍh"),
    ("kh", "kh"),
    ("gh", "gh"),
    ("ch", "ch"),
    ("jh", "jh"),
    ("th", "th"),
    ("dh", "dh"),
    ("ph", "ph"),
    ("bh", "bh"),
    ("A", "ā"),
    ("I", "ī"),
    ("U", "ū"),
    ("R", "ṛ"),
    ("G", "ṅ"),
    ("J", "ñ"),
    ("T", "ṭ"),
    ("D", "ḍ"),
    ("N", "ṇ"),
    ("z", "ś"),
    ("S", "ṣ"),
    ("M", "ṃ"),
    ("H", "ḥ"),
]

# ASCII / ITRANS-ish fold applied to a lowercased string, longest first.
_ITRANS = [
    ("aa", "ā"),
    ("ii", "ī"),
    ("uu", "ū"),
    (".r", "ṛ"),
    (".n", "ṇ"),
    (".m", "ṃ"),
    (".h", "ḥ"),
    (".t", "ṭ"),
    (".d", "ḍ"),
    ("sh", "ś"),
    ("kh", "kh"),
    ("gh", "gh"),
    ("ch", "ch"),
    ("jh", "jh"),
    ("th", "th"),
    ("dh", "dh"),
    ("ph", "ph"),
    ("bh", "bh"),
]


def _apply(text: str, table: list[tuple[str, str]]) -> str:
    i = 0
    out: list[str] = []
    while i < len(text):
        matched = False
        for token, repl in table:
            if text.startswith(token, i):
                out.append(repl)
                i += len(token)
                matched = True
                break
        if not matched:
            out.append(text[i])
            i += 1
    return "".join(out)


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text).replace("\u200c", "").replace("\u200d", "")


def normalize_devanagari(text: str) -> str:
    value = nfc(text).replace("ॐ", "ओं")
    value = value.replace("।", "").replace("॥", "")
    value = _SPACE.sub(" ", value).strip()
    return value


def normalize_iast(text: str) -> str:
    value = nfc(text).replace("ṁ", "ṃ")
    value = _SPACE.sub(" ", value).strip().casefold()
    return value


def hk_to_iast(text: str) -> str:
    return normalize_iast(_apply(nfc(text).strip(), _HK))


def itrans_to_iast(text: str) -> str:
    folded = nfc(text).strip().casefold()
    return normalize_iast(_apply(folded, _ITRANS))


def latin_readings(text: str) -> set[str]:
    """IAST plus HK and a light ITRANS reading of the same keystrokes."""
    raw = nfc(text).strip()
    readings = {normalize_iast(raw), hk_to_iast(raw), itrans_to_iast(raw)}
    return {item for item in readings if item}


def normalize_english(text: str) -> str:
    value = nfc(text).casefold()
    value = _PUNCT.sub(" ", value)
    value = _SPACE.sub(" ", value).strip()
    return value


def lint_iast(value: str) -> list[str]:
    """Flag ASCII digraphs that belong in Harvard-Kyoto, not in an IAST field."""
    if re.search(r"aa|ii|uu|sh", value):
        return [f"IAST field looks like ASCII transliteration: {value}"]
    return []


def lint_devanagari(value: str) -> list[str]:
    errors: list[str] = []
    if value.startswith("्"):
        errors.append("virama at the start of a Devanagari string")
    if "््" in value:
        errors.append("double virama")
    if re.search(r"्[ािीुूृॄॢेैोौ]", value):
        errors.append("virama immediately before a mātrā")
    return errors
