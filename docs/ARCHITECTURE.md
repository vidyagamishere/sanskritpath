# Architecture

SanskritPath is a monorepo. The browser talks to Supabase Auth for email and Google sign-in, and to the FastAPI app for everything that must stay server-authoritative: exercise stems, grading, hearts, gems, streaks, mastery, and review.

```
Browser (Vercel)
  ├─ Supabase Auth (anon key only)
  └─ FastAPI (Railway) ── service role ──► Postgres + Storage
```

Content lives in `content/courses/sa-en/*.yaml`. `content/import.py` validates it and upserts by slug. Learners never select `exercises`, so answer keys stay on the server. `to_client_stem` removes `correct_option_id`, accepted answers, accepted sequences, and explanations before a lesson starts.

IAST fading uses the same akshara segmentation on the server (`app/services/script.py`) and in the client (`frontend/src/lib/script.ts`). A word hides its romanization only when every mastery-gate sign in it is mastered. `always_show_iast` forces the line back on.

Pronunciation data sits on `script_units` (approximation, articulation, length, aspiration). Lesson start attaches those guides to the stem. Audio URLs are filled by `backend/scripts/pregenerate_audio.py`. The default provider is Bodhan Indic-Speak (Sanskrit voices Bharati and Aryaman). It returns 24 kHz WAV, which the API converts to MP3 and stores in the `audio` bucket. Google and Azure remain available and only have Hindi voices. Missing audio does not block a lesson; the client speaks with Web Speech `hi-IN`. Slow replay of a Bodhan file uses `playbackRate` 0.75 because that API has no speed parameter.

Row Level Security is on every application table. Wallet and mastery writes happen only with the service role.
