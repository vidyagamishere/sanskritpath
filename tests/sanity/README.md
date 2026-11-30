# SanskritPath production sanity suite

Live smoke tests for the deployed SanskritPath frontend, FastAPI backend, and Supabase project. They create a throwaway confirmed user, exercise public and authenticated routes, check the built frontend bundle, and (when Playwright Chromium is available) sign in through the UI. The user is deleted in teardown even if tests fail.

These tests talk to a live environment. They do not start the local app, and they do not mutate production content except for the throwaway user's own progress rows (removed when the user is deleted).

## Environment variables

| Variable | Required | Default |
|---|---|---|
| `FRONTEND_URL` | no | `https://sanskritpath.vercel.app` |
| `API_URL` | no | `https://backend-production-6cf92d1a.up.railway.app` |
| `SUPABASE_URL` | no | `https://nyxqdpixfphplenuizyb.supabase.co` |
| `SUPABASE_ANON_KEY` | yes (frontend bundle + REST + sign-in) | — |
| `SUPABASE_SERVICE_ROLE_KEY` | yes (create/delete the throwaway user) | — |
| `REPORTS_DIR` | no | `reports/sanity` at the repository root |
| `BODHAN_API_KEY` | no | If unset, audio generation is skipped, not failed |

Never commit these keys. Do not put `SUPABASE_SERVICE_ROLE_KEY` in any `VITE_*` variable or frontend env.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r tests/sanity/requirements.txt
playwright install chromium   # optional; UI tests skip if Chromium is missing
```

## Run

From the repository root, with the keys in your environment (or a local unsynced `.env` you do not commit):

```bash
export FRONTEND_URL=https://sanskritpath.vercel.app
export API_URL=https://backend-production-6cf92d1a.up.railway.app
export SUPABASE_URL=https://nyxqdpixfphplenuizyb.supabase.co
# SUPABASE_ANON_KEY and SUPABASE_SERVICE_ROLE_KEY must already be set

mkdir -p reports/sanity
pytest tests/sanity -c tests/sanity/pytest.ini \
  --junitxml=reports/sanity/junit.xml \
  -v
```

Playwright screenshots are written to `reports/sanity/screenshots/` when the UI tests run. A human-readable summary can be generated after the run with:

```bash
python tests/sanity/write_report.py \
  --junit reports/sanity/junit.xml \
  --out reports/sanity/YYYY-MM-DD-sanity-report.md
```

`write_report.py` scrubs secret-looking values from the report and JUnit copy.
