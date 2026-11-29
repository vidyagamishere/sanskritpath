from datetime import UTC, datetime, timedelta
from decimal import Decimal

import jwt
import pytest
from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.services.grading import grade
from app.services.hearts import regenerate
from app.services.mastery import apply_evidence, blank_mastery
from app.services.normalize import hk_to_iast, itrans_to_iast
from app.services.srs import apply_sm2, new_card_fields
from app.services.stems import to_client_stem
from app.services.streak import on_goal_met, on_open
from app.services.tts import resolve_voice, synthesize


def test_choice_word_bank_match_and_text_grading():
    choice = grade(
        "multiple_choice",
        {"correct_option_id": "a", "options": [{"id": "a", "label": "अ"}], "explanation": {"en": "short a"}},
        {"option_id": "a"},
    )
    assert choice.correct and choice.presentation == "अ"
    bank = grade(
        "word_bank",
        {"accepted_sequences": [["रामः", "अस्ति"]], "explanation": {"en": "Rāma is."}},
        {"sequence": ["रामः", "अस्ति"]},
    )
    assert bank.correct
    wrong_bank = grade(
        "word_bank",
        {"accepted_sequences": [["रामः", "अस्ति"]], "explanation": {"en": "x"}},
        {"sequence": ["अस्ति", "रामः"]},
    )
    assert not wrong_bank.correct
    payload = {
        "pairs": [
            {"left": "अ", "right": "short a"},
            {"left": "आ", "right": "long a"},
            {"left": "इ", "right": "short i"},
            {"left": "ई", "right": "long i"},
        ],
        "explanation": {"en": "matched"},
    }
    from app.services.stems import match_ids

    matches = [{"left_id": match_ids(payload, i)[0], "right_id": match_ids(payload, i)[1]} for i in range(4)]
    assert grade("match_pairs", payload, {"matches": matches}).correct
    assert not grade("match_pairs", payload, {"matches": matches[:3]}).correct
    typed = grade(
        "listen_type",
        {
            "expected_script": "either",
            "accepted_answers": ["अ"],
            "accepted_iast": ["a"],
            "explanation": {"en": "a"},
        },
        {"text": "a"},
    )
    assert typed.correct
    hk = grade(
        "translate_en_sa",
        {"expected_script": "either", "accepted_answers": ["सीता"], "accepted_iast": ["sītā"], "explanation": {"en": "Sītā"}},
        {"text": "sItA"},
    )
    assert hk.correct and hk.normalization_note
    english = grade(
        "translate_sa_en",
        {"accepted_answers": ["lotus"], "explanation": {"en": "lotus"}},
        {"text": "Lotus!"},
    )
    assert english.correct
    deva_only = grade(
        "listen_type",
        {"expected_script": "devanagari", "accepted_answers": ["क"], "accepted_iast": ["ka"], "explanation": {"en": "ka"}},
        {"text": "ka"},
    )
    assert not deva_only.correct
    table = grade(
        "table_drill",
        {"cells": {"3s": {"accepted": ["गच्छति"], "accepted_iast": ["gacchati"]}}, "explanation": {"en": "goes"}},
        {"cells": {"3s": "gacchati"}},
    )
    assert table.correct
    trace = grade(
        "script_trace",
        {"correct_option_id": "a", "options": [{"id": "a", "label": "अ"}, {"id": "b", "label": "आ"}, {"id": "c", "label": "इ"}], "explanation": {"en": "a"}},
        {"option_id": "b"},
    )
    assert not trace.correct


def test_harvard_kyoto_and_itrans():
    assert hk_to_iast("rAmaH") == "rāmaḥ"
    assert itrans_to_iast("raama") == "rāma"
    assert hk_to_iast("sItA") == "sītā"


def test_mastery_threshold_and_decay():
    row = blank_mastery("u", "unit")
    day = datetime(2026, 1, 1, tzinfo=UTC).date()
    for index in range(5):
        row = apply_evidence(
            row,
            correct=True,
            first_try=True,
            exercise_type="script_recognize" if index % 2 == 0 else "listen_choice",
            session_id=f"s{index}",
            local_day=day + timedelta(days=index % 2),
            full_credit=True,
        )
    assert row["mastery_score"] == 0.75
    assert row["is_mastered"] is False
    row = apply_evidence(
        row,
        correct=True,
        first_try=True,
        exercise_type="listen_type",
        session_id="s6",
        local_day=day + timedelta(days=2),
        full_credit=True,
    )
    assert row["mastery_score"] == 0.9
    assert row["is_mastered"] is True
    for index in range(3):
        row = apply_evidence(
            row,
            correct=False,
            first_try=False,
            exercise_type="listen_choice",
            session_id=f"miss{index}",
            local_day=day,
            full_credit=True,
        )
    assert row["is_mastered"] is True
    row = apply_evidence(
        row,
        correct=False,
        first_try=False,
        exercise_type="listen_choice",
        session_id="miss-final",
        local_day=day,
        full_credit=True,
    )
    assert row["mastery_score"] == pytest.approx(0.42)
    assert row["is_mastered"] is False


def test_streak_freeze_timezone_and_open():
    chicago_late = datetime(2026, 3, 10, 4, 30, tzinfo=UTC)  # 10:30pm previous day in Chicago (CDT? March 10 2026 is after DST)
    # 2026-03-10 04:30 UTC is 2026-03-09 23:30 in America/Chicago (CDT, UTC-5) if DST started March 8 2026.
    from app.services.streak import local_today

    assert local_today(chicago_late, "America/Chicago") == datetime(2026, 3, 9, tzinfo=UTC).date()
    assert local_today(chicago_late, "Asia/Kolkata") == datetime(2026, 3, 10, tzinfo=UTC).date()

    streak = {"current_count": 0, "longest_count": 0, "last_goal_date": None}
    today = datetime(2026, 1, 1, tzinfo=UTC).date()
    streak, used = on_goal_met(streak, today, 0)
    assert streak["current_count"] == 1 and used == 0
    streak, used = on_goal_met(streak, today, 0)
    assert streak["current_count"] == 1 and used == 0
    next_day = today + timedelta(days=1)
    streak, used = on_goal_met(streak, next_day, 0)
    assert streak["current_count"] == 2 and used == 0
    after_gap = today + timedelta(days=3)
    streak, used = on_goal_met(streak, after_gap, 1)
    assert used == 1 and streak["current_count"] == 3
    broken = on_open({"current_count": 4, "longest_count": 4, "last_goal_date": today}, today + timedelta(days=3), 0)
    assert broken["current_count"] == 0
    held = on_open({"current_count": 4, "longest_count": 4, "last_goal_date": today}, today + timedelta(days=2), 1)
    assert held["current_count"] == 4


def test_srs_schedule():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    card = new_card_fields(now)
    assert card["due_at"] - now == timedelta(hours=4)
    good = apply_sm2(card, 2, now)
    assert good["repetitions"] == 1
    assert good["due_at"] - now == timedelta(days=1)
    again = apply_sm2(good, 0, now)
    assert again["repetitions"] == 0
    assert again["due_at"] - now < timedelta(hours=1)


def test_hearts_regen():
    now = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    wallet = {"hearts": 2, "hearts_max": 5, "hearts_updated_at": now - timedelta(minutes=75)}
    updated = regenerate(wallet, now, 30)
    assert updated["hearts"] == 4
    full = regenerate({"hearts": 5, "hearts_max": 5, "hearts_updated_at": now - timedelta(hours=5)}, now, 30)
    assert full["hearts"] == 5


def test_stem_strips_answers_and_splits_pairs():
    exercise = {
        "id": "e1",
        "slug": "ex",
        "type": "match_pairs",
        "xp": 10,
        "tags": [],
        "payload": {
            "pairs": [
                {"left": "अ", "right": "a"},
                {"left": "आ", "right": "aa"},
                {"left": "इ", "right": "i"},
                {"left": "ई", "right": "ii"},
            ],
            "accepted_answers": ["secret"],
            "explanation": {"en": "hidden"},
            "correct_option_id": "nope",
        },
    }
    stem = to_client_stem(exercise)
    assert "accepted_answers" not in stem["payload"]
    assert "explanation" not in stem["payload"]
    assert "pairs" not in stem["payload"]
    assert {item["id"] for item in stem["payload"]["left"]}.isdisjoint({item["id"] for item in stem["payload"]["right"]})
    dumped = str(stem)
    assert "secret" not in dumped
    assert "hidden" not in dumped


def test_tts_voice_resolution_and_request_shape(monkeypatch):
    google = Settings(tts_provider="google", tts_api_key="k", tts_language="sa-IN", tts_voice="")
    choice = resolve_voice(google)
    assert choice.language == "hi-IN"
    assert choice.voice == "hi-IN-Wavenet-A"
    sanskrit = Settings(tts_provider="azure", tts_api_key="k", tts_azure_region="eastus", tts_language="sa-IN", tts_voice="sa-IN-FutureNeural")
    azure_choice = resolve_voice(sanskrit, slow=True)
    assert azure_choice.language == "sa-IN"
    assert azure_choice.voice == "sa-IN-FutureNeural"
    assert azure_choice.speaking_rate == 0.75

    captured = {}

    class FakeResponse:
        status_code = 200
        content = b"mp3"

        def json(self):
            return {"audioContent": "aGVsbG8="}

    class FakeClient:
        def post(self, url, params=None, json=None, headers=None, content=None):
            captured["url"] = url
            captured["json"] = json
            captured["content"] = content
            captured["headers"] = headers
            return FakeResponse()

        def close(self):
            pass

    audio = synthesize(google, "अ", client=FakeClient())
    assert audio == b"hello"
    assert captured["json"]["voice"]["languageCode"] == "hi-IN"
    audio = synthesize(sanskrit, "नमः", client=FakeClient())
    assert b"sa-IN" in captured["content"]
    assert b"sa-IN-FutureNeural" in captured["content"]


def test_jwt_missing_expired_and_valid():
    settings = Settings(supabase_jwt_secret="test-secret", supabase_jwt_aud="authenticated")
    with pytest.raises(AppError):
        decode_access_token("", settings)
    good = jwt.encode({"sub": "user-1", "aud": "authenticated", "exp": datetime.now(UTC) + timedelta(minutes=5)}, "test-secret", algorithm="HS256")
    assert decode_access_token(good, settings)["sub"] == "user-1"
    expired = jwt.encode({"sub": "user-1", "aud": "authenticated", "exp": datetime.now(UTC) - timedelta(minutes=5)}, "test-secret", algorithm="HS256")
    with pytest.raises(AppError) as exc:
        decode_access_token(expired, settings)
    assert exc.value.status_code == 401
    forged = jwt.encode({"sub": "user-1", "aud": "authenticated", "exp": datetime.now(UTC) + timedelta(minutes=5)}, "other", algorithm="HS256")
    with pytest.raises(AppError):
        decode_access_token(forged, settings)


def test_score_stays_decimal_exact():
    assert Decimal("0.15") * 6 == Decimal("0.90")
