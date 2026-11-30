# Supabase manual setup — SanskritPath

This is the step-by-step guide for the **owner** (vidyagamishere) to create and configure the Supabase project by hand. The implementing agent should not expect a Supabase management API token. After you finish these steps, you will paste keys into **Vercel** (frontend) and **Railway** (backend).

A copy of this procedure also lives in `BUILD_PROMPT.md` §14.2. If the two ever drift, treat this file as the checklist you actually click through, then update the prompt.

**Accounts already decided**

| Service | How it is connected |
|---|---|
| GitHub | Repo under **[vidyagamishere](https://github.com/vidyagamishere)** (for example `https://github.com/vidyagamishere/sanskritpath`). |
| Vercel | Sign in with that same GitHub account; import the repo; root directory `frontend`. |
| Railway | Sign in with that same GitHub account; new service from the repo; root directory `backend`. |
| Supabase | **You set this up manually** with the steps below (GitHub login is fine if Supabase offers it). |
| Auth | **Email + password and Google** are both required in v1. Do not skip the Google OAuth steps in §3. |

You will need a browser, the SQL files from the repo’s `supabase/migrations/` (and seed/import once the repo exists), and a password manager for the database password and service role key.

---

## 1. Create the Supabase project

1. Go to [https://supabase.com/dashboard](https://supabase.com/dashboard) and sign in (or create an account). Using the **vidyagamishere** GitHub login is convenient but not required.
2. Click **New project**.
3. Choose an organization (create one if prompted, e.g. `vidyagamishere` or a personal org).
4. Fill in:
   - **Name:** `sanskritpath` (or `sanskritpath-prod`; use a separate `sanskritpath-staging` project later if you want preview deploys isolated).
   - **Database password:** generate a long random password. Save it in a password manager. You will not see it again in full.
   - **Region:** pick a region close to you and to Railway. **East US (`East US (North Virginia) / us-east-1`)** is a good default if you are in America/Chicago.
   - Pricing: the free tier is enough to start.
5. Click **Create new project** and wait until the dashboard shows the project as ready (often 1–2 minutes). Do not close the tab mid-provision.

---

## 2. Copy API URL and keys

1. In the project, open **Project Settings** (gear) → **API** (sometimes labeled **Data API** / **API Settings**).
2. Copy and store the following. Never commit them to GitHub.

| Value | Where it appears | Who may see it |
|---|---|---|
| **Project URL** | `https://<PROJECT_REF>.supabase.co` | Frontend + backend |
| **anon / public key** | `anon` `public` key (JWT starting with `eyJ…`) | Frontend + backend (safe in the browser) |
| **service_role key** | `service_role` `secret` key (another `eyJ…`) | **Backend only** (Railway). Never put this in Vercel `VITE_*` or any client bundle. |
| **JWT Secret** | **Project Settings → API → JWT Settings** (sometimes under **Legacy JWT secret**) | **Backend only**, used to verify user access tokens. |

3. Optional but useful: **Project Settings → Database** → copy the **URI** connection string (replace `[YOUR-PASSWORD]` with the database password from step 1). This is `DATABASE_URL`. Prefer the **transaction** or **pooled** URI (port 6543, often labeled “Connection pooling”) for Railway, and the direct URI (port 5432) only for one-off scripts if needed.

If the dashboard UI has been renamed slightly, look for **Settings → API** and **Settings → Database**. The four secrets above are what the app needs.

---

## 3. Enable auth providers

1. Open **Authentication** → **Providers** (or **Sign In / Providers**).
2. **Email** — enable it. **Email + password is required for v1.**
   - For development you may turn **Confirm email** off so you can sign up without an inbox. For production, leave **Confirm email** **on**.
   - If you customize the **Confirm signup** email template, the button or link must use `{{ .ConfirmationURL }}` (this is the `/auth/v1/verify?token=...` address). Do not use `{{ .SiteURL }}` or a bare `https://sanskritpath.vercel.app` link: that opens the marketing home page and **never confirms the account**.
   - Enable **email + password**. Magic link is optional.
3. **Google — required for v1** (do not ship without it):
   - In Supabase, enable the **Google** provider.
   - In [Google Cloud Console](https://console.cloud.google.com/), create or select a project, configure the OAuth consent screen, and create an **OAuth 2.0 Client ID** of type **Web application**.
   - Authorized **JavaScript origins:** `https://<PROJECT_REF>.supabase.co`, `http://localhost:5173`, and the production Vercel origin (add preview origins if needed).
   - Authorized **redirect URI:** exactly the callback Supabase displays, typically `https://<PROJECT_REF>.supabase.co/auth/v1/callback`.
   - Copy the Client ID and Client Secret into the Supabase Google provider settings and save.
   - The frontend must show a **Continue with Google** button that calls `supabase.auth.signInWithOAuth({ provider: 'google' })`.
4. Open **Authentication** → **URL Configuration**:
   - **Site URL:** your production frontend, e.g. `https://sanskritpath.vercel.app` (use the real Vercel domain once it exists; you can start with `http://localhost:5173` and change it after the first frontend deploy).
   - **Redirect URLs** — add all of these (adjust the Vercel hostname after first deploy):
     - `http://localhost:5173/**`
     - `http://localhost:5173/reset-password`
     - `http://localhost:5173/auth/callback`
     - `https://<YOUR_VERCEL_PROD_DOMAIN>/**`
     - `https://<YOUR_VERCEL_PROD_DOMAIN>/reset-password`
     - `https://<YOUR_VERCEL_PROD_DOMAIN>/auth/callback`
     - `https://*-<YOUR_VERCEL_TEAM>.vercel.app/**` (optional, for preview deploys)

   Email sign-up and Google sign-in send people to `/auth/callback` (`emailRedirectTo` / `redirectTo`). Add both `https://sanskritpath.vercel.app/**` and the exact `https://sanskritpath.vercel.app/auth/callback` entry. If `/auth/callback` is missing from the allow list, Supabase silently falls back to the Site URL after verify, which used to look like a failed confirmation (the current app rewrites those hash tokens to `/auth/callback`).
5. Save. Until these URLs are listed, sign-up confirmation and OAuth redirects will fail.

---

## 4. Run SQL migrations in the SQL Editor

The schema, helpers, and RLS policies live in the repo under `supabase/migrations/`, in timestamp order. Because you are setting Supabase up manually, you will paste and run these files in the dashboard **SQL Editor**, **one file at a time, in filename order**.

1. Open the GitHub repo (or a local clone) and go to `supabase/migrations/`.
2. In Supabase, open **SQL Editor** → **New query**.
3. Run the files in this order (names may match the prompt’s examples; use whatever the repo actually contains, sorted ascending):

   | Order | Typical filename | What it does |
   |---|---|---|
   | 1 | `20240101000000_extensions.sql` | `pgcrypto`, `citext`, `pg_trgm`, `set_updated_at()` |
   | 2 | `20240101000010_languages_and_courses.sql` | languages, courses, units, skills, lessons, exercises |
   | 3 | `20240101000020_lexemes.sql` | lexemes (with `audio_url`), senses, course_lexemes, media_assets, `script_units` (pronunciation guide + `audio_url`). `letter_mastery` is **not** in this file. |
   | 4 | `20240101000030_profiles_and_progress.sql` | profiles, wallets, streaks, signup trigger, enrollments, XP, progress, sessions, attempts, then `letter_mastery` (it references `profiles`) |
   | 5 | `20240101000040_srs_achievements_leagues.sql` | review_cards, achievements, leagues, friendships, admin_audit_log |
   | 6 | `20240101000050_helpers_and_views.sql` | `regenerate_hearts`, `xp_on_local_date`, leaderboard view |
   | 7 | `20240101000060_rls.sql` | **Row Level Security** policies on every table |
   | 8 | `20240101000070_storage.sql` | `audio` and `avatars` buckets and path-scoped storage policies |
   | 9 | `20240101000090_profiles_rls_tighten.sql` | Replace the open `profiles` SELECT policy. Authenticated users can select only their own row; `anon` has no SELECT; `service_role` keeps full access. `leaderboard_weekly` becomes `security_invoker` so it cannot bypass that policy. Safe to re-run. If `20240101000080_grants.sql` is in the folder, run it before this file. |

4. For each file: paste the entire file → click **Run** → confirm “Success.” If a file errors, stop and fix it before continuing (later files depend on earlier tables).
5. Confirm the signup trigger is installed **after** `wallets` and `streaks` exist (the migration order above already does this).
6. You do not need the Supabase CLI for this manual path. If you later install the CLI, `supabase db push` can replace the paste-and-run loop, but it is optional.

**Quick check after migrations**

In a new SQL query, run:

```sql
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
order by tablename;
```

Every application table should show `rowsecurity = true`. If any table is `false`, re-run the RLS migration or `alter table public.<name> enable row level security;` and add the policies from that file.

---

## 5. Confirm Row Level Security (do not skip)

RLS is what stops a learner from writing their own gems, reading exercise answer keys, or editing someone else’s streak.

After step 4:

1. In **SQL Editor**, confirm `rowsecurity` is true for all `public` tables (query above).
2. Spot-check that `public.exercises` has **no** policy allowing ordinary authenticated users to `SELECT` the raw `payload` (answers live there). The backend must read exercises with the **service role**.
3. Spot-check that `public.wallets` allows learners to **SELECT** their own row only, and has **no** `INSERT`/`UPDATE` policy for the `anon` or `authenticated` roles. Wallet changes go through Railway / FastAPI.
4. Spot-check `public.profiles`. After `20240101000090_profiles_rls_tighten.sql`, `anon` cannot `SELECT` the table, and an authenticated user can select only the row where `id = auth.uid()`. The weekly leaderboard does not read other profiles from the browser; the API uses the service role. `public.leaderboard_weekly` is `security_invoker`, so it follows those policies instead of exposing every display name.
5. Do **not** turn off RLS “just to test” on the production project.

---

## 6. Storage buckets

1. Open **Storage** → **New bucket**.
2. Create a bucket named `audio`:
   - Public read is OK if lesson audio is not sensitive (simpler for the frontend). Otherwise keep it private and have the API issue signed URLs.
   - Allow uploads only with the service role (backend import / TTS job), not from anonymous browsers.
3. Create a bucket named `avatars`:
   - Public read is OK for avatars.
   - Policy: an authenticated user may upload only under `avatars/<their-user-id>/**`.
4. Paste/create the storage policies described in the build prompt (path-scoped). Test that you cannot overwrite another user’s avatar.

---

## 7. Seed languages, achievements, and course content

Do this after the tables and RLS exist.

**Option A — SQL seed (small catalog rows)**

1. Open **SQL Editor**.
2. Run the languages insert (and any `seed.sql` in `supabase/`):

```sql
insert into public.languages (code, name_en, native_name, script, is_target, is_instruction)
values
  ('sa', 'Sanskrit', 'संस्कृतम्', 'Deva', true, false),
  ('en', 'English', 'English', 'Latn', false, true),
  ('hi', 'Hindi', 'हिन्दी', 'Deva', true, true)
on conflict (code) do nothing;
```

3. If the repo provides `supabase/seed.sql` for achievements, league names, and the `script_units` letter catalog, run it the same way. Letter-mastery IAST fading will not work until `script_units` is seeded.

**Option B — content importer (Units 1–2 lessons)**

From a local clone, with the **service role** in a local `.env` that is **not** committed:

```bash
# backend or repo root, as documented in README
python content/import.py --course sa-en --env prod --dry-run
# review the diff, then
python content/import.py --course sa-en --env prod
```

The importer talks to Supabase over HTTPS with `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY`. Never run it with the anon key; it will fail RLS on `exercises`.

Create at least one **admin** user after you can sign up: Authentication → Users, then in SQL:

```sql
update public.profiles
set role = 'admin'
where id = '<AUTH_USER_UUID>';
```

(The profile row is created by the signup trigger.)

---

## 8. Where each env var goes

Paste values into the hosting dashboards. Do not put secrets in GitHub files or in PR comments.

### 8.1 Vercel (frontend) — Project → Settings → Environment Variables

Set these for **Production** (and Preview if you point preview at this same Supabase project; a staging project is safer later).

| Variable | Value | Notes |
|---|---|---|
| `VITE_SUPABASE_URL` | Project URL from step 2 | `https://<PROJECT_REF>.supabase.co` |
| `VITE_SUPABASE_ANON_KEY` | `anon` `public` key | Browser-safe. **Not** the service role. |
| `VITE_API_BASE_URL` | Railway public origin | e.g. `https://sanskritpath-api.up.railway.app` — no trailing slash. Set this after Railway has a URL; then redeploy Vercel. |
| `VITE_APP_NAME` | `SanskritPath` | Optional display name. |
| `VITE_DEFAULT_COURSE` | `sa-en` | |

Vite bakes `VITE_*` in at **build** time. After any change, trigger a **Redeploy**.

**Never add** `SUPABASE_SERVICE_ROLE_KEY` or `SUPABASE_JWT_SECRET` to Vercel.

### 8.2 Railway (backend) — Service → Variables

| Variable | Value | Notes |
|---|---|---|
| `APP_ENV` | `production` | |
| `APP_NAME` | `SanskritPath` | |
| `API_PREFIX` | `/api/v1` | |
| `CORS_ORIGINS` | Vercel prod origin, plus localhost for debugging if you want | Comma-separated, e.g. `https://sanskritpath.vercel.app,http://localhost:5173`. Add preview origins only if the API should serve them. |
| `SUPABASE_URL` | Same Project URL as Vercel | |
| `SUPABASE_ANON_KEY` | Same anon key (optional if you only use the service role server-side) | |
| `SUPABASE_SERVICE_ROLE_KEY` | **service_role secret** | Server only. |
| `SUPABASE_JWT_SECRET` | JWT secret from step 2 | Server only. Alternative: verify via JWKS and set `SUPABASE_JWT_AUD=authenticated`. |
| `DATABASE_URL` | Pooled Postgres URI from step 2 | Optional if all access goes through the Supabase client, but useful for scripts and health checks. |
| `HEARTS_MAX` | `5` | |
| `HEARTS_REGEN_MINUTES` | `30` | |
| `GEMS_HEART_REFILL_COST` | `10` | |
| `GEMS_STREAK_FREEZE_COST` | `10` | |
| `STREAK_FREEZE_MAX` | `2` | |
| `DAILY_GOAL_DEFAULT` | `20` | |
| `TTS_PROVIDER` | `bodhan` | Recommended. `google` and `azure` only have Hindi voices. `none` leaves speaking to Web Speech `hi-IN`. |
| `BODHAN_API_KEY` | Bodhan secret | Server only. Required when `TTS_PROVIDER=bodhan`. |
| `TTS_API_KEY` | if Google or Azure | Server only. Not used by Bodhan. |
| `TTS_LANGUAGE` | `sa` | Bodhan Sanskrit. For Google or Azure set `hi-IN`; those catalogs only have Hindi voices. |
| `TTS_VOICE` | `Bharati` | Bodhan female voice. `Aryaman` is the male Sanskrit voice. Google default `hi-IN-Wavenet-A`. Azure default `hi-IN-MadhurNeural`. |
| `TTS_AZURE_REGION` | `eastus` when using Azure | Required for `TTS_PROVIDER=azure`. |
| `TTS_AUDIO_BUCKET` | `audio` | Supabase Storage bucket for cached MP3s. Bodhan’s WAV is converted before upload. |
| `TTS_SPEAKING_RATE` | `0.92` | Google and Azure only. Bodhan’s speech API has no rate field. |
| `TTS_SLOW_RATE` | `0.75` | Google and Azure slow clips. Bodhan slow replay is the player’s `playbackRate` 0.75. |
| `LOG_LEVEL` | `INFO` | |
| `SENTRY_DSN` | optional | |

Railway provides `PORT`. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

### 8.3 Local development (your laptop or the agent’s box)

`frontend/.env.local` and `backend/.env` — same names as above, with `VITE_API_BASE_URL=http://localhost:8000` and `CORS_ORIGINS=http://localhost:5173`. Copy from `.env.example`. Never commit the filled files.

### 8.4 Wiring order (avoids a chicken-and-egg)

1. Finish Supabase steps 1–7 (you can seed after the first backend deploy if you prefer).
2. Deploy Railway with Supabase server env vars; copy the Railway public URL.
3. Deploy (or redeploy) Vercel with `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and `VITE_API_BASE_URL`.
4. Put the Vercel domain into Supabase **Site URL** + **Redirect URLs**, and into Railway `CORS_ORIGINS`; redeploy Railway if CORS changed.
5. Sign up a test user on the live site, run one Unit 1 lesson, and confirm a row appears in `profiles`, `wallets`, `xp_events`.

---

## 9. Smoke checks

- **Auth:** sign up with email **and** sign in with Google; in both cases a `profiles` row, a `wallets` row, and a `streaks` row exist for that user.
- **RLS:** in the SQL Editor, as a sanity check, do **not** expect the anon key to `update` `wallets` or `select` `exercises.payload`.
- **API:** `GET https://<railway>/health` returns 200; `GET https://<railway>/api/v1/me` without a token returns 401; with a valid Supabase access token it returns your profile.
- **Frontend:** the Vercel site loads, login works, `/learn` shows the path after onboarding.

If something fails, the usual causes are: wrong key on the wrong host, `VITE_*` not redeployed, Site URL / redirect mismatch, or `CORS_ORIGINS` missing the Vercel domain.

---

## 10. What you should never do

- Do not paste the service role key or JWT secret into Vercel, the frontend repo, or a GitHub issue.
- Do not disable RLS on production.
- Do not use the production service role in a public CI log or a preview frontend.
- Do not commit `.env` files.
- If a secret leaks, rotate it immediately: **Project Settings → API → Generate new service role / JWT** (and update Railway), and reset the database password if that leaked too.
