# SanskritPath API

```bash
cp .env.example .env
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn app.main:app --reload --port 8000
```

`GET /health` does not need Supabase. `GET /ready` does, unless `DEV_PREVIEW=true` with `APP_ENV=development` and no `SUPABASE_URL`.

Railway root directory is this folder. Start command is in `Procfile` and `railway.json`.

Tests: `.venv/bin/pytest`. Lint: `.venv/bin/ruff check app scripts`.
