# Deployment

Follow [SUPABASE_SETUP.md](SUPABASE_SETUP.md) for the database, auth, storage, and the exact place each variable is pasted. This page is the short version.

## Environment variables

### Vercel (frontend)

| Variable | Example |
|---|---|
| `VITE_SUPABASE_URL` | `https://<project>.supabase.co` |
| `VITE_SUPABASE_ANON_KEY` | anon public key |
| `VITE_API_BASE_URL` | `https://<api>.up.railway.app` (no trailing slash) |
| `VITE_APP_NAME` | `SanskritPath` |
| `VITE_DEFAULT_COURSE` | `sa-en` |

Do not set `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, or `TTS_API_KEY` on Vercel. `VITE_*` values are baked in at build time; redeploy after a change. Leave `VITE_DEV_PREVIEW` unset in production.

### Railway (backend)

| Variable | Example |
|---|---|
| `APP_ENV` | `production` |
| `APP_NAME` | `SanskritPath` |
| `API_PREFIX` | `/api/v1` |
| `CORS_ORIGINS` | `https://<vercel-domain>,http://localhost:5173` |
| `SUPABASE_URL` | same project URL |
| `SUPABASE_ANON_KEY` | anon key |
| `SUPABASE_SERVICE_ROLE_KEY` | service role secret |
| `SUPABASE_JWT_SECRET` | JWT secret |
| `DATABASE_URL` | pooled Postgres URI, optional |
| `HEARTS_MAX` | `5` |
| `HEARTS_REGEN_MINUTES` | `30` |
| `GEMS_HEART_REFILL_COST` | `10` |
| `GEMS_STREAK_FREEZE_COST` | `10` |
| `STREAK_FREEZE_MAX` | `2` |
| `DAILY_GOAL_DEFAULT` | `20` |
| `TTS_PROVIDER` | `bodhan` (default). Also `google`, `azure`, or `none` |
| `BODHAN_API_KEY` | server only. Required for Bodhan Indic-Speak |
| `TTS_API_KEY` | Google or Azure key. Not used by Bodhan. Those providers only have Hindi voices |
| `TTS_LANGUAGE` | `sa` for Bodhan. `hi-IN` for Google or Azure |
| `TTS_VOICE` | `Bharati` or `Aryaman` for Bodhan. `hi-IN-Wavenet-A` or `hi-IN-MadhurNeural` for the Hindi providers |
| `TTS_AZURE_REGION` | `eastus` if Azure |
| `TTS_AUDIO_BUCKET` | `audio` |
| `TTS_SPEAKING_RATE` | `0.92` (Google and Azure only) |
| `TTS_SLOW_RATE` | `0.75` (Google and Azure slow clips). Bodhan slow replay is client `playbackRate` 0.75 |
| `LOG_LEVEL` | `INFO` |
| `SENTRY_DSN` | optional |

Railway sets `PORT`. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Health check path: `/health`.

## Order

1. Run migrations and `supabase/seed.sql`.
2. Deploy Railway. Copy its public URL.
3. Deploy Vercel with `VITE_API_BASE_URL` set to that URL.
4. Add the Vercel origin to Supabase redirect URLs and Railway `CORS_ORIGINS`.
5. From a laptop that has the service role: `python content/import.py --course sa-en --env local` (point `backend/.env` at production only for that import, and do not commit it).
6. Estimate, then generate, Bodhan audio from a laptop that has `BODHAN_API_KEY` and the service role: `python backend/scripts/pregenerate_audio.py --course sa-en --dry-run`, then the same command without `--dry-run`. Railway needs `ffmpeg` (set in `backend/nixpacks.toml` and the Dockerfile) so WAV responses can be stored as MP3. `lameenc` is the fallback encoder.

Production branch is `main`. Require the CI workflow on `main` before merging; this repo documents that recommendation and does not change GitHub branch-protection settings by itself.

## Local preview without Supabase

`APP_ENV=development`, `DEV_PREVIEW=true`, empty `SUPABASE_URL`, and `VITE_DEV_PREVIEW=true`. The API loads `content/` into memory. Do not turn `DEV_PREVIEW` on in production.
