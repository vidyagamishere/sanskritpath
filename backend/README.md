# SanskritPath API

```bash
cp .env.example .env
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn app.main:app --reload --port 8000
```

`GET /health` does not need Supabase. `GET /ready` does, unless `DEV_PREVIEW=true` with `APP_ENV=development` and no `SUPABASE_URL`.

Railway root directory is this folder. Start command is in `Procfile` and `railway.json`. The Nixpacks and Docker builds install `ffmpeg` so Bodhan’s 24 kHz WAV can be stored as MP3. `lameenc` covers a host that has no ffmpeg binary.

Speech uses `TTS_PROVIDER=bodhan`, `BODHAN_API_KEY`, `TTS_VOICE` (`Bharati` or `Aryaman`), and `TTS_LANGUAGE=sa`. Google and Azure remain in the same service and only have Hindi voices. `python scripts/pregenerate_audio.py --course sa-en --dry-run` estimates cost at Rs 6 per 10,000 characters.

Tests: `.venv/bin/pytest`. Lint: `.venv/bin/ruff check app scripts`.
