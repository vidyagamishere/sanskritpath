"""Server-side grading. The client never sends a trusted `correct` flag."""

from __future__ import annotations

from dataclasses import dataclass

from app.services.normalize import (
    latin_readings,
    normalize_devanagari,
    normalize_english,
    normalize_iast,
)


@dataclass
class GradeResult:
    correct: bool
    presentation: str
    explanation: str
    normalization_note: str | None = None


def _explanation(payload: dict) -> str:
    explanation = payload.get("explanation") or {}
    if isinstance(explanation, dict):
        return str(explanation.get("en") or "")
    return str(explanation)


def grade(exercise_type: str, payload: dict, submitted: dict) -> GradeResult:
    kind = exercise_type
    if kind in {"multiple_choice", "listen_choice", "script_recognize", "script_trace"}:
        return _grade_choice(payload, submitted)
    if kind == "match_pairs":
        return _grade_match(payload, submitted)
    if kind == "word_bank":
        return _grade_bank(payload, submitted)
    if kind in {"translate_en_sa", "translate_sa_en", "listen_type", "fill_blank"}:
        return _grade_text(kind, payload, submitted)
    if kind == "table_drill":
        return _grade_table(payload, submitted)
    return GradeResult(False, "", "This exercise type is not graded yet.")


def _grade_choice(payload: dict, submitted: dict) -> GradeResult:
    chosen = str(submitted.get("option_id") or "")
    correct_id = str(payload.get("correct_option_id") or "")
    options = payload.get("options") or []
    label = correct_id
    for option in options:
        if option.get("id") == correct_id:
            label = option.get("label") or correct_id
            break
    return GradeResult(chosen == correct_id and correct_id != "", str(label), _explanation(payload))


def _grade_match(payload: dict, submitted: dict) -> GradeResult:
    from app.services.stems import match_ids

    pairs = payload.get("pairs") or []
    expected = set()
    for index, _pair in enumerate(pairs):
        expected.add(match_ids(payload, index))
    got = {
        (str(item.get("left_id")), str(item.get("right_id")))
        for item in (submitted.get("matches") or [])
    }
    correct = got == expected and len(expected) > 0
    shown = " · ".join(f"{p.get('left')} — {p.get('right')}" for p in pairs)
    return GradeResult(correct, shown, _explanation(payload))


def _grade_bank(payload: dict, submitted: dict) -> GradeResult:
    sequences = payload.get("accepted_sequences") or []
    raw = submitted.get("sequence") or []
    got = [normalize_devanagari(str(tile)) for tile in raw]
    normalized = [[normalize_devanagari(str(tile)) for tile in seq] for seq in sequences]
    correct = got in normalized and len(got) > 0
    presentation = " ".join(sequences[0]) if sequences else ""
    return GradeResult(correct, presentation, _explanation(payload))


def _grade_text(kind: str, payload: dict, submitted: dict) -> GradeResult:
    text = str(submitted.get("text") if submitted.get("text") is not None else submitted.get("answer") or "")
    answers = [str(item) for item in (payload.get("accepted_answers") or [])]
    iast = [str(item) for item in (payload.get("accepted_iast") or [])]
    script = payload.get("expected_script") or ("en" if kind == "translate_sa_en" else "either")
    note = None
    correct = False
    if kind == "translate_sa_en" or script == "en":
        target = normalize_english(text)
        correct = target in {normalize_english(item) for item in answers} and target != ""
        presentation = answers[0] if answers else ""
    else:
        deva_ok = False
        latin_ok = False
        if script in {"devanagari", "either"}:
            got = normalize_devanagari(text)
            deva_ok = got in {normalize_devanagari(item) for item in answers} and got != ""
        if script in {"iast", "either"}:
            readings = latin_readings(text)
            accepted = {normalize_iast(item) for item in iast}
            accepted |= {normalize_iast(item) for item in answers if _looks_latin(item)}
            latin_ok = bool(readings & accepted)
            if latin_ok and normalize_iast(text) not in accepted and hk_used(text, accepted):
                note = "Accepted from Harvard-Kyoto or ASCII transliteration."
        if script == "devanagari":
            correct = deva_ok
        elif script == "iast":
            correct = latin_ok
        else:
            correct = deva_ok or latin_ok
        presentation = answers[0] if answers else (iast[0] if iast else "")
    return GradeResult(correct, presentation, _explanation(payload), note)


def _looks_latin(text: str) -> bool:
    return any("A" <= ch <= "Z" or "a" <= ch <= "z" for ch in text)


def hk_used(text: str, accepted: set[str]) -> bool:
    from app.services.normalize import hk_to_iast, itrans_to_iast, normalize_iast

    plain = normalize_iast(text)
    return plain not in accepted and (hk_to_iast(text) in accepted or itrans_to_iast(text) in accepted)


def _grade_table(payload: dict, submitted: dict) -> GradeResult:
    cells = payload.get("cells") or {}
    got = submitted.get("cells") or {}
    if not cells:
        return GradeResult(False, "", _explanation(payload))
    pieces: list[str] = []
    for key, spec in cells.items():
        accepted = [str(item) for item in spec.get("accepted") or []]
        accepted_iast = [str(item) for item in spec.get("accepted_iast") or []]
        value = str(got.get(key) or "")
        pieces.append(f"{key}: {accepted[0] if accepted else ''}")
        ok = normalize_devanagari(value) in {normalize_devanagari(item) for item in accepted}
        if not ok and accepted_iast:
            ok = bool(latin_readings(value) & {normalize_iast(item) for item in accepted_iast})
        if not ok:
            return GradeResult(False, "; ".join(pieces), _explanation(payload))
    return GradeResult(True, "; ".join(pieces), _explanation(payload))
