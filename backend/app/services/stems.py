"""Strip answer keys before an exercise is sent to the client."""

from __future__ import annotations

import hashlib

_SECRET_KEYS = {
    "correct_option_id",
    "accepted_answers",
    "accepted_iast",
    "accepted_sequences",
    "explanation",
    "distractor_rationale",
}


def match_ids(payload: dict, index: int) -> tuple[str, str]:
    """Opaque, stable ids so the pair index is not visible to the client."""
    salt = str(payload.get("audio_key") or payload.get("prompt") or "pairs")
    left = hashlib.sha1(f"{salt}:L:{index}".encode()).hexdigest()[:10]
    right = hashlib.sha1(f"{salt}:R:{index}".encode()).hexdigest()[:10]
    return left, right


def to_client_stem(exercise: dict, guides: list[dict] | None = None, audio_url: str | None = None) -> dict:
    payload = exercise.get("payload") or {}
    stem_payload = _strip(payload)
    if exercise.get("type") == "match_pairs":
        lefts = []
        rights = []
        for index, pair in enumerate(payload.get("pairs") or []):
            left_id, right_id = match_ids(payload, index)
            lefts.append(
                {
                    "id": left_id,
                    "text": pair.get("left"),
                    "iast": pair.get("left_iast"),
                    "audio_key": pair.get("audio_key"),
                }
            )
            rights.append({"id": right_id, "text": pair.get("right"), "audio_key": pair.get("right_audio_key")})
        stem_payload.pop("pairs", None)
        stem_payload["left"] = lefts
        stem_payload["right"] = list(reversed(rights))
    resolved_audio = audio_url if audio_url is not None else exercise.get("audio_url")
    if resolved_audio:
        stem_payload["audio_url"] = resolved_audio
    return {
        "id": exercise["id"],
        "slug": exercise.get("slug"),
        "type": exercise["type"],
        "xp": exercise.get("xp", 10),
        "tags": exercise.get("tags") or [],
        "audio_url": resolved_audio,
        "payload": stem_payload,
        "guides": guides or [],
    }


def _strip(value):
    if isinstance(value, dict):
        return {key: _strip(item) for key, item in value.items() if key not in _SECRET_KEYS}
    if isinstance(value, list):
        return [_strip(item) for item in value]
    return value
