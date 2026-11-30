# SanskritPath production sanity report

Run at 2026-11-29 06:19 PM CT (America/Chicago)

Environment:

- Frontend: https://sanskritpath.vercel.app
- Backend: https://backend-production-6cf92d1a.up.railway.app
- Supabase: https://nyxqdpixfphplenuizyb.supabase.co

Summary: **19 passed**, **2 failed**, **1 skipped** (22 tests).

| Test | Result | Duration (s) | Notes |
|---|---|---|---|
| `test_audio::test_tts_endpoint_skipped_without_bodhan_or_staff` | SKIP | 1.936 | BODHAN_API_KEY not configured (or TTS is admin-only; generation cannot be verified as a learner) /workspace/sanskritpath-pr/tests/sanity/test_audio.py:18: BODHAN_API_KEY not configured (or TTS is admin-only; generation cannot be verified as a learner) |
| `test_auth::test_signed_in_profile_has_hearts_and_xp` | PASS | 0.769 |  |
| `test_auth::test_progress_and_course_path` | PASS | 6.678 |  |
| `test_auth::test_start_lesson_and_submit_attempt` | PASS | 5.503 |  |
| `test_backend::test_health_ok` | PASS | 0.012 |  |
| `test_backend::test_ready_ok` | PASS | 0.037 |  |
| `test_backend::test_courses_include_sa_en` | PASS | 0.033 |  |
| `test_backend::test_course_path_has_units_and_lessons` | PASS | 0.674 |  |
| `test_backend::test_cors_preflight_from_vercel` | PASS | 0.089 |  |
| `test_backend::test_unauthenticated_me_is_401` | PASS | 0.011 |  |
| `test_backend::test_unauthenticated_progress_is_401` | PASS | 0.009 |  |
| `test_backend::test_unauthenticated_start_lesson_is_401` | PASS | 0.020 |  |
| `test_data::test_anon_can_read_published_courses` | PASS | 0.129 |  |
| `test_data::test_anon_cannot_read_unpublished_courses` | PASS | 0.103 |  |
| `test_data::test_anon_cannot_read_other_profiles` | FAIL | 0.139 | AssertionError: anon role can read 2 profile row(s); RLS should hide other users' profiles assert 2 == 0 E   AssertionError: anon role can read 2 profile row(s); RLS should hide other users' profiles     assert 2 == 0 |
| `test_frontend::test_index_loads_with_title` | PASS | 0.136 |  |
| `test_frontend::test_learn_spa_rewrite` | PASS | 0.056 |  |
| `test_frontend::test_bundle_contains_supabase_and_api_urls` | PASS | 0.163 |  |
| `test_frontend::test_bundle_has_publishable_key_prefix_only` | PASS | 0.205 |  |
| `test_frontend::test_bundle_has_no_service_role_secret` | PASS | 0.171 |  |
| `test_frontend::test_production_has_auth_callback_route` | FAIL | 0.151 | AssertionError: Production bundle has no /auth/callback handler. Confirmation emails redirect to the site root with #access_token in the hash, and the landing page never starts a session. E   AssertionError: Production bundle has no /auth/callback handler. Confirmation emails redirect to the site root with #access_token in the hash, and the landing page never starts a session. |
| `test_ui::test_landing_signin_and_learn` | PASS | 5.096 |  |

## Failures

### `test_data::test_anon_cannot_read_other_profiles`

```
AssertionError: anon role can read 2 profile row(s); RLS should hide other users' profiles
assert 2 == 0 E   AssertionError: anon role can read 2 profile row(s); RLS should hide other users' profiles
    assert 2 == 0
```

### `test_frontend::test_production_has_auth_callback_route`

```
AssertionError: Production bundle has no /auth/callback handler. Confirmation emails redirect to the site root with #access_token in the hash, and the landing page never starts a session. E   AssertionError: Production bundle has no /auth/callback handler. Confirmation emails redirect to the site root with #access_token in the hash, and the landing page never starts a session.
```

## Failures — cause and fix

### 1. `test_production_has_auth_callback_route` (production signup bug)

**What happens today.** `signUp()` does not set `emailRedirectTo`. Supabase Auth Site URL is `https://sanskritpath.vercel.app`, so the confirm-email link hits `/auth/v1/verify` and then 303-redirects to `https://sanskritpath.vercel.app/#access_token=...&refresh_token=...&type=signup` (the marketing homepage, tokens in the hash). There is no `/auth/callback` route, and the landing page renders as soon as `token` is null — it never calls `setSession` on those hash tokens. The visitor stays signed out on the home page.

A live `generate_link` (type `signup`) confirmed this redirect shape. After the HTTP verify step, `email_confirmed_at` is set on the throwaway user. The owner's Gmail account `vijayanishere@gmail.com` was checked read-only: `email_confirmed_at` was still null at the time of the check, so that particular click may not have completed verify (or a new email is needed after the fix ships).

**The fix (implemented and verified locally, not deployed).**
- Capture `window.location.href` before the Supabase client is created.
- Add `/auth/callback` that calls `setSession` for implicit hash tokens, `exchangeCodeForSession` for `?code=`, and `verifyOtp` for `token_hash`.
- On any other path, if those params are present, rewrite to `/auth/callback` (so existing emails that redirect to the Site URL still work).
- Wait for auth `ready` on the landing page, then send a session to `/learn`.
- Pass `emailRedirectTo: origin + '/auth/callback'` on `signUp`, and show "Check your email" instead of navigating to `/learn` when there is no session yet.

**Local verification (2026-11-29, America/Chicago):** the fixed frontend was run at `http://127.0.0.1:5173`. A throwaway user was created with admin `generate_link` (`redirect_to = http://127.0.0.1:5173/auth/callback`). Headless Playwright opened the real confirmation link, completed onboarding, and landed signed in on the learn path (Today / Streak / Hearts / Practice). Email/password sign-in was also verified in a fresh browser profile. Both throwaway users were deleted. Screenshots: `/workspace/sanskritpath-qa/auth/`.

Do not merge this to production until that frontend change is in a PR and reviewed. After it is live, the owner should request a new confirmation email (or use Log in once the address is confirmed).

### 2. `test_anon_cannot_read_other_profiles` (RLS)

The Supabase anon / publishable key can `GET /rest/v1/profiles` and receive other users' profile rows (id and display name). RLS on `profiles` is too open (`SELECT` is not limited to `auth.uid()`). This is a real bug; app code was not changed.

**Likely fix:** replace the profiles SELECT policy with `using (id = auth.uid())` for the `authenticated` role, and do not grant SELECT on `profiles` to `anon`.

## Skips

- TTS / `BODHAN_API_KEY`: the only TTS route is `POST /api/v1/admin/audio/tts` (staff only). Recorded as skipped with reason `BODHAN_API_KEY not configured`, not as a suite failure.

## Teardown

The throwaway `sanity-<timestamp>@example.com` user created for this production run was deleted (`reports/sanity/teardown.json`).

## GitHub

The suite and this report are on disk at `/workspace/sanskritpath-pr/`. A GitHub PR was not opened from this box: the GitHub tools here can create a branch and a pull request, but they cannot commit files, and `gh` is not authenticated. The parent should commit `tests/sanity/` and `reports/sanity/` on a new branch and open a PR titled "Add production sanity test suite and first report", and put the confirmation-redirect fix on a separate branch/PR titled "Fix email confirmation redirect". Do not merge either PR until reviewed.

Report generated 2026-11-29 06:20 PM CT (America/Chicago).
