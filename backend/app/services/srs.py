"""SM-2 variant.

Grades: 0 again, 1 hard, 2 good, 3 easy.
Mapped onto classic SM-2 quality as 1, 3, 4, 5.
A new card is due in 4 hours. The first successful review schedules 1 day.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal


def new_card_fields(now: datetime) -> dict:
    return {
        "easiness": 2.5,
        "interval_days": float(Decimal("4") / Decimal("24")),
        "repetitions": 0,
        "due_at": now + timedelta(hours=4),
        "last_grade": None,
        "last_reviewed_at": None,
    }


def apply_sm2(card: dict, grade: int, now: datetime) -> dict:
    if grade not in {0, 1, 2, 3}:
        raise ValueError("grade must be 0, 1, 2, or 3")
    quality = {0: 1, 1: 3, 2: 4, 3: 5}[grade]
    ease = Decimal(str(card.get("easiness") or "2.50"))
    delta = Decimal("0.1") - (Decimal(5 - quality) * (Decimal("0.08") + Decimal(5 - quality) * Decimal("0.02")))
    ease = max(Decimal("1.30"), ease + delta)
    reps = int(card.get("repetitions") or 0)
    interval = Decimal(str(card.get("interval_days") or 0))
    if quality < 3:
        reps = 0
        interval = (Decimal(10) / Decimal(1440)) if grade == 0 else Decimal(1)
    else:
        if reps <= 0:
            interval = Decimal(1)
        elif reps == 1:
            interval = Decimal(6)
        else:
            interval = interval * ease
        reps += 1
    updated = dict(card)
    updated["easiness"] = float(ease.quantize(Decimal("0.01")))
    updated["interval_days"] = float(interval.quantize(Decimal("0.0001")))
    updated["repetitions"] = reps
    updated["due_at"] = now + timedelta(days=float(interval))
    updated["last_grade"] = grade
    updated["last_reviewed_at"] = now
    return updated
