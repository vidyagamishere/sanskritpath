"""Heart regeneration: 1 heart per regen window, capped at hearts_max."""

from __future__ import annotations

from datetime import datetime, timedelta


def regenerate(wallet: dict, now: datetime, regen_minutes: int = 30) -> dict:
    updated = dict(wallet)
    hearts = int(updated.get("hearts") or 0)
    maximum = int(updated.get("hearts_max") or 5)
    if hearts >= maximum:
        return updated
    updated_at = updated.get("hearts_updated_at")
    if not isinstance(updated_at, datetime):
        return updated
    elapsed = (now - updated_at).total_seconds()
    gained = int(elapsed // (regen_minutes * 60))
    if gained <= 0:
        return updated
    updated["hearts"] = min(maximum, hearts + gained)
    updated["hearts_updated_at"] = updated_at + timedelta(minutes=regen_minutes * gained)
    return updated
