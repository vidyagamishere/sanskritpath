"""Per-letter mastery. Score math uses Decimal so 0.15 increments stay exact."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any


def _q(value: Decimal) -> float:
    quantized = value.quantize(Decimal("0.001"))
    if quantized < 0:
        quantized = Decimal("0.000")
    if quantized > 1:
        quantized = Decimal("1.000")
    return float(quantized)


def blank_mastery(user_id: str, script_unit_id: str) -> dict[str, Any]:
    return {
        "user_id": user_id,
        "script_unit_id": script_unit_id,
        "seen_count": 0,
        "correct_count": 0,
        "first_try_correct_count": 0,
        "incorrect_count": 0,
        "distinct_types": [],
        "distinct_session_days": 0,
        "distinct_session_count": 0,
        "last_session_date": None,
        "last_session_id": None,
        "mastery_score": 0.0,
        "is_mastered": False,
        "mastered_at": None,
        "last_evidence_at": None,
    }


def apply_evidence(
    row: dict[str, Any],
    *,
    correct: bool,
    first_try: bool,
    exercise_type: str,
    session_id: str,
    local_day: date,
    full_credit: bool,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Update one letter row.

    Full credit (script-targeted items): +0.15 first try, +0.05 after a retry,
    −0.12 on a miss, and the evidence counts toward the mastery gates.
    Incidental credit on ordinary items is a small +0.03 and does not count
    as a first-try or a new exercise type.
    """
    updated = dict(row)
    updated["distinct_types"] = list(row.get("distinct_types") or [])
    score = Decimal(str(row.get("mastery_score") or 0))
    updated["seen_count"] = int(row.get("seen_count") or 0) + 1
    if correct and full_credit and first_try:
        updated["correct_count"] = int(row.get("correct_count") or 0) + 1
        updated["first_try_correct_count"] = int(row.get("first_try_correct_count") or 0) + 1
        score += Decimal("0.15")
    elif correct and full_credit:
        updated["correct_count"] = int(row.get("correct_count") or 0) + 1
        score += Decimal("0.05")
    elif correct:
        updated["correct_count"] = int(row.get("correct_count") or 0) + 1
        score += Decimal("0.03")
    else:
        updated["incorrect_count"] = int(row.get("incorrect_count") or 0) + 1
        score -= Decimal("0.12")
    updated["mastery_score"] = _q(score)
    if full_credit:
        types = set(updated["distinct_types"])
        types.add(exercise_type)
        updated["distinct_types"] = sorted(types)
        if row.get("last_session_date") != local_day:
            updated["distinct_session_days"] = int(row.get("distinct_session_days") or 0) + 1
            updated["last_session_date"] = local_day
        if row.get("last_session_id") != session_id:
            updated["distinct_session_count"] = int(row.get("distinct_session_count") or 0) + 1
            updated["last_session_id"] = session_id
    was_mastered = bool(row.get("is_mastered"))
    mastered = _is_mastered(updated, was_mastered)
    updated["is_mastered"] = mastered
    moment = now or datetime.now(UTC)
    updated["last_evidence_at"] = moment
    if mastered and not was_mastered:
        updated["mastered_at"] = moment
    if not mastered:
        updated["mastered_at"] = None
    return updated


def _is_mastered(row: dict[str, Any], was_mastered: bool) -> bool:
    score = float(row["mastery_score"])
    if was_mastered and score < 0.50:
        return False
    if was_mastered and score >= 0.50:
        return True
    return (
        int(row["first_try_correct_count"]) >= 5
        and len(row["distinct_types"]) >= 2
        and int(row["distinct_session_days"]) >= 2
        and int(row["distinct_session_count"]) >= 2
        and score >= 0.80
    )


def summary(units: list[dict], rows: list[dict]) -> dict[str, int]:
    by_unit = {row["script_unit_id"]: row for row in rows}
    mastered = learning = fresh = 0
    for unit in units:
        row = by_unit.get(unit["id"])
        if row and row.get("is_mastered"):
            mastered += 1
        elif row and int(row.get("seen_count") or 0) > 0:
            learning += 1
        else:
            fresh += 1
    return {"mastered": mastered, "learning": learning, "new": fresh}
