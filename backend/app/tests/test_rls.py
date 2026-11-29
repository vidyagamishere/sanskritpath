from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parents[3] / "supabase" / "migrations"
RLS = (MIGRATIONS / "20240101000060_rls.sql").read_text(encoding="utf-8")


def test_every_application_table_enables_rls():
    expected = [
        "languages",
        "courses",
        "units",
        "skills",
        "lessons",
        "exercises",
        "lexemes",
        "lexeme_senses",
        "course_lexemes",
        "media_assets",
        "script_units",
        "letter_mastery",
        "profiles",
        "enrollments",
        "wallets",
        "streaks",
        "xp_events",
        "skill_progress",
        "lesson_progress",
        "lesson_sessions",
        "attempts",
        "review_cards",
        "achievements",
        "user_achievements",
        "leagues",
        "league_weeks",
        "league_groups",
        "league_memberships",
        "friendships",
        "admin_audit_log",
    ]
    for table in expected:
        assert f"alter table public.{table} enable row level security;" in RLS


def test_learners_cannot_read_exercise_payloads_or_write_wallets():
    assert "exercises admin read write" in RLS
    assert "for select" not in RLS.split("create policy \"exercises admin read write\"")[1].split("create policy")[0]
    wallet = RLS.split('create policy "wallets own select"')[1].split("create policy")[0]
    assert "for select" in wallet
    assert "for update" not in wallet
    assert "for insert" not in wallet


def test_api_roles_are_granted_after_rls():
    grants = (MIGRATIONS / "20240101000080_grants.sql").read_text(encoding="utf-8")
    folded = grants.lower()
    assert "grant usage on schema public to anon, authenticated, service_role;" in folded
    assert "grant all privileges on all tables in schema public to anon, authenticated, service_role;" in folded
    assert "grant all privileges on all sequences in schema public to anon, authenticated, service_role;" in folded
    assert "grant all privileges on all routines in schema public to anon, authenticated, service_role;" in folded
    assert "alter default privileges for role postgres in schema public" in folded
    for kind in ("tables", "sequences", "routines"):
        assert f"grant all privileges on {kind} to anon, authenticated, service_role;" in folded


def test_letter_mastery_is_created_after_profiles():
    profiles = (MIGRATIONS / "20240101000030_profiles_and_progress.sql").read_text(encoding="utf-8")
    lexemes = (MIGRATIONS / "20240101000020_lexemes.sql").read_text(encoding="utf-8")
    assert "create table public.letter_mastery" in profiles
    assert "create table public.letter_mastery" not in lexemes
    assert profiles.index("create table public.profiles") < profiles.index("create table public.letter_mastery")
    assert "audio_url" in lexemes
    assert "approx_en" in lexemes
    assert "articulation" in lexemes
