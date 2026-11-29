"""Timezone-aware streaks.

A freeze covers exactly one missed local day, and only when the learner next
meets the goal. Opening the app after a wider gap clears the count and keeps
the unused freeze.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


def local_today(now: datetime, timezone_name: str) -> date:
    return now.astimezone(ZoneInfo(timezone_name)).date()


def on_open(streak: dict, today: date, freezes: int) -> dict:
    updated = dict(streak)
    last = updated.get("last_goal_date")
    if last is None:
        return updated
    gap = (today - last).days
    if gap <= 1:
        return updated
    applicable = freezes >= 1 and gap == 2
    if not applicable:
        updated["current_count"] = 0
    return updated


def on_goal_met(streak: dict, today: date, freezes: int) -> tuple[dict, int]:
    """Return the updated streak and how many freezes were consumed."""
    updated = dict(streak)
    last = updated.get("last_goal_date")
    if last == today:
        return updated, 0
    consumed = 0
    if last is None:
        updated["current_count"] = 1
    elif last == today - timedelta(days=1):
        updated["current_count"] = int(updated.get("current_count") or 0) + 1
    elif last == today - timedelta(days=2) and freezes >= 1:
        consumed = 1
        updated["current_count"] = int(updated.get("current_count") or 0) + 1
    else:
        updated["current_count"] = 1
    updated["last_goal_date"] = today
    updated["longest_count"] = max(int(updated.get("longest_count") or 0), int(updated["current_count"]))
    return updated, consumed
