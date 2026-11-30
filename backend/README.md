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

Learners get audio from `GET /api/v1/audio?key=<audio_key>` or `?text=<Devanagari>`. It redirects (302) to the cached MP3 in the public `audio` bucket and, on a miss, synthesizes the clip once, caches it, and records it in `media_assets`. Keys must be in `app/data/audio_texts_sa_en.json`; free text must be at most 60 Devanagari characters; new clips are capped per hour. It answers 503 (`tts_disabled`, `tts_busy`) or 502 (`tts_failed`) when the browser should use Web Speech instead. Railway deploys only `backend/`, so the key list is bundled there. After editing `content/courses/sa-en/audio_keys.yaml`, refresh it from the repo root:

```bash
python -c "import json,yaml; d=yaml.safe_load(open('content/courses/sa-en/audio_keys.yaml')); json.dump({'course':'sa-en','keys':{k['audio_key']:k['text_sa'] for k in d['keys']}}, open('backend/app/data/audio_texts_sa_en.json','w'), ensure_ascii=False, indent=1, sort_keys=True)"
```

Tests: `.venv/bin/pytest`. Lint: `.venv/bin/ruff check app scripts`.
