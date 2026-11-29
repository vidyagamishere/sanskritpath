# SanskritPath

SanskritPath is a Duolingo-style web app for learning Sanskrit through English. Lessons start with the Devanagari vowels and consonants. Every Sanskrit word shows an IAST pronunciation until you have mastered each letter in it, then the romanization hides and a tap brings it back. Every letter, word, and sentence has a play button and a slow replay.

The owner’s full spec is in [docs/BUILD_PROMPT.md](docs/BUILD_PROMPT.md). Supabase is created by hand: [docs/SUPABASE_SETUP.md](docs/SUPABASE_SETUP.md).

## Layout

- `frontend/` — React, Vite, TypeScript (Vercel, root directory `frontend`)
- `backend/` — FastAPI (Railway, root directory `backend`)
- `supabase/` — SQL migrations and `seed.sql`
- `content/` — original Units 1–2 YAML and the importer

## Local setup

1. Use Node 20+ and Python 3.12.
2. Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env.local`.
3. For a real project, paste the Supabase URL, anon key, service role key, and JWT secret from [docs/SUPABASE_SETUP.md](docs/SUPABASE_SETUP.md). Never commit those files.
4. To click through the UI before Supabase exists, set `DEV_PREVIEW=true` and `APP_ENV=development` in `backend/.env`, leave `SUPABASE_URL` empty, and set `VITE_DEV_PREVIEW=true` plus `VITE_API_BASE_URL=http://localhost:8000` in `frontend/.env.local`.
5. Backend:

   ```bash
   cd backend
   python3 -m venv .venv
   .venv/bin/pip install -e ".[dev]"
   .venv/bin/uvicorn app.main:app --reload --port 8000
   ```

6. Frontend, in another terminal:

   ```bash
   cd frontend
   pnpm install
   pnpm dev
   ```

7. Open `http://localhost:5173`. With preview mode, use **Preview the course on this computer**. With Supabase, sign up with email or **Continue with Google**.
8. Validate content without a database:

   ```bash
   python content/import.py --course sa-en --dry-run
   ```

9. After the service role is in `backend/.env`, load Units 1–2:

   ```bash
   python content/import.py --course sa-en --env local
   ```

10. Audio generation. Bodhan Indic-Speak is the Sanskrit voice. Put `BODHAN_API_KEY` in `backend/.env` (`TTS_PROVIDER=bodhan`, `TTS_VOICE=Bharati` or `Aryaman`, `TTS_LANGUAGE=sa`) and the service role, then:

    ```bash
    python backend/scripts/pregenerate_audio.py --course sa-en --dry-run
    python backend/scripts/pregenerate_audio.py --course sa-en
    ```

    `--dry-run` prints character counts and an estimate at Rs 6 per 10,000 characters. It does not call the API. A real run retries rate limits with backoff and stores MP3s in the Supabase `audio` bucket. Google and Azure remain available, but they only have Hindi voices. With `TTS_PROVIDER=none` the script does nothing and the browser speaks with Web Speech `hi-IN`. Slow replay of a Bodhan clip uses the browser playback rate, because Indic-Speak has no speed parameter.

11. Tests:

    ```bash
    cd backend && .venv/bin/pytest
    cd frontend && pnpm test && pnpm exec tsc --noEmit && pnpm run build
    ```

## Deploy

12. Push `main`. GitHub Actions runs frontend lint, typecheck, Vitest, and the production build, plus backend Ruff, pytest, and the content dry-run.
13. Create the Supabase project and run `supabase/migrations/` then `supabase/seed.sql` in filename order. Details: [docs/SUPABASE_SETUP.md](docs/SUPABASE_SETUP.md).
14. Railway: connect this repo, root directory `backend`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`. Paste the backend variables from `backend/.env.example`.
15. Copy the Railway origin into Vercel `VITE_API_BASE_URL` (no trailing slash) and into Railway `CORS_ORIGINS`.
16. Vercel: import the repo, root directory `frontend`, framework Vite. Set `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL`, `VITE_APP_NAME`, `VITE_DEFAULT_COURSE`. Do not put the service role or JWT secret on Vercel. Redeploy after any `VITE_*` change.
17. Put the Vercel domain in Supabase Site URL and Redirect URLs, and in Railway `CORS_ORIGINS`.
18. Sign up, finish onboarding, and complete one Unit 1 lesson. Confirm rows in `profiles`, `wallets`, and `xp_events`.

More detail: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## What ships in this MVP

Playable Units 1–2 (vowels, consonants, tiny traditional greetings, first words and sentences), per-letter IAST fading, pronunciation guides, listen-and-pick, listen-and-type, and minimal pairs (क/ख, त/ट, स/श/ष). Hearts, XP, streaks, gems, streak freezes, achievements, review, and a weekly leaderboard. Later units are visible as coming soon.
