"""Validate course YAML before it is imported."""

from __future__ import annotations

from app.services.normalize import lint_devanagari, lint_iast

EXERCISE_TYPES = {
    "multiple_choice",
    "translate_en_sa",
    "translate_sa_en",
    "word_bank",
    "match_pairs",
    "listen_type",
    "listen_choice",
    "script_recognize",
    "script_trace",
    "fill_blank",
    "table_drill",
}
CHOICE_TYPES = {"multiple_choice", "listen_choice", "script_recognize", "script_trace"}


def validate_bundle(bundle: dict) -> list[str]:
    errors: list[str] = []
    audio = set((bundle.get("audio_keys") or {}).keys())
    seen_slugs: dict[str, set[str]] = {
        "units": set(),
        "skills": set(),
        "lessons": set(),
        "exercises": set(),
    }
    course = bundle.get("course") or {}
    if not course.get("slug"):
        errors.append("course.slug is required")
    for unit in bundle.get("units") or []:
        path = unit.get("slug") or "<unit>"
        if not unit.get("is_published", True) and not unit.get("skills"):
            continue
        _unique(seen_slugs["units"], unit.get("slug"), f"{path} slug", errors)
        if unit.get("is_published") and not unit.get("skills"):
            errors.append(f"{path} is published but has no skills")
        for skill in unit.get("skills") or []:
            sp = f"{path}/{skill.get('slug')}"
            _unique(seen_slugs["skills"], skill.get("slug"), f"{sp} slug", errors)
            if skill.get("is_published", True) and not skill.get("lessons"):
                errors.append(f"{sp} has no lessons")
            if skill.get("is_published", True) and not unit.get("is_published", True):
                errors.append(f"{sp} is published under an unpublished unit")
            for lesson in skill.get("lessons") or []:
                lp = f"{sp}/{lesson.get('slug')}"
                _unique(seen_slugs["lessons"], lesson.get("slug"), f"{lp} slug", errors)
                exercises = lesson.get("exercises") or []
                if not exercises:
                    errors.append(f"{lp} has no exercises")
                if lesson.get("is_published", True) and not skill.get("is_published", True):
                    errors.append(f"{lp} is published under an unpublished skill")
                for exercise in exercises:
                    ep = f"{lp}/{exercise.get('slug')}"
                    _unique(seen_slugs["exercises"], f"{lesson.get('slug')}:{exercise.get('slug')}", ep, errors)
                    errors.extend(_exercise(ep, exercise, audio))
    for lexeme in bundle.get("lexemes") or []:
        if not lexeme.get("audio_key"):
            errors.append(f"lexeme {lexeme.get('slug')} is missing audio_key")
        elif lexeme["audio_key"] not in audio:
            errors.append(f"unknown audio_key {lexeme['audio_key']} on {lexeme.get('slug')}")
        if lexeme.get("lemma_latin"):
            errors.extend(f"{lexeme.get('slug')}: {item}" for item in lint_iast(str(lexeme["lemma_latin"])))
        if lexeme.get("lemma"):
            errors.extend(f"{lexeme.get('slug')}: {item}" for item in lint_devanagari(str(lexeme["lemma"])))
    return errors


def _unique(seen: set[str], slug: str | None, label: str, errors: list[str]) -> None:
    if not slug:
        errors.append(f"{label} is missing a slug")
        return
    if slug in seen:
        errors.append(f"duplicate slug {slug}")
    seen.add(slug)


def _exercise(path: str, exercise: dict, audio: set[str]) -> list[str]:
    errors: list[str] = []
    kind = exercise.get("type")
    if kind not in EXERCISE_TYPES:
        return [f"{path} has unknown type {kind}"]
    payload = exercise.get("payload") or {}
    prompt = payload.get("prompt") or {}
    if not (prompt.get("en") or payload.get("glyph") or payload.get("pairs") or payload.get("cells")):
        errors.append(f"{path} is missing a prompt")
    key = payload.get("audio_key")
    if key and key not in audio:
        errors.append(f"{path} unknown audio_key {key}")
    for field in ("accepted_iast",):
        for value in payload.get(field) or []:
            errors.extend(f"{path}: {item}" for item in lint_iast(str(value)))
    for value in _deva_strings(payload):
        errors.extend(f"{path}: {item}" for item in lint_devanagari(value))
    if kind in CHOICE_TYPES:
        options = payload.get("options") or []
        if not 3 <= len(options) <= 4:
            errors.append(f"{path} needs 3 or 4 options")
        ids = {option.get("id") for option in options}
        if payload.get("correct_option_id") not in ids:
            errors.append(f"{path} correct_option_id is not one of the options")
    elif kind == "match_pairs":
        pairs = payload.get("pairs") or []
        if not 4 <= len(pairs) <= 6:
            errors.append(f"{path} needs 4 to 6 pairs")
        if any(not pair.get("left") or not pair.get("right") for pair in pairs):
            errors.append(f"{path} has an empty match pair")
    elif kind == "word_bank":
        tiles = [str(tile) for tile in payload.get("tiles") or []]
        sequences = payload.get("accepted_sequences") or []
        if len(tiles) < 2 or not sequences:
            errors.append(f"{path} needs tiles and an accepted sequence")
        for sequence in sequences:
            if any(str(tile) not in tiles for tile in sequence):
                errors.append(f"{path} accepted sequence uses a tile that is not in the bank")
    elif kind == "table_drill":
        cells = payload.get("cells") or {}
        if not cells:
            errors.append(f"{path} needs cells")
        for spec in cells.values():
            if not spec.get("accepted"):
                errors.append(f"{path} has a cell with no accepted answer")
    else:
        answers = payload.get("accepted_answers") or []
        iast = payload.get("accepted_iast") or []
        if not answers and not iast:
            errors.append(f"{path} needs accepted answers")
    if "explanation" not in payload:
        errors.append(f"{path} needs an explanation")
    return errors


def _deva_strings(payload: dict) -> list[str]:
    found: list[str] = []
    prompt = (payload.get("prompt") or {}).get("sa")
    if prompt:
        found.append(str(prompt))
    if payload.get("glyph"):
        found.append(str(payload["glyph"]))
    if payload.get("blank_sentence_sa"):
        found.append(str(payload["blank_sentence_sa"]).replace("_____", ""))
    for answer in payload.get("accepted_answers") or []:
        if any("\u0900" <= ch <= "\u097f" for ch in str(answer)):
            found.append(str(answer))
    for sequence in payload.get("accepted_sequences") or []:
        found.extend(str(tile) for tile in sequence)
    for tile in payload.get("tiles") or []:
        found.append(str(tile))
    return found
