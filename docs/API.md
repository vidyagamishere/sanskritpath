# API

Interactive docs: `GET /openapi.json` and `GET /docs` on the API origin.

All JSON routes below are under `/api/v1` except health. Authenticated routes expect `Authorization: Bearer <Supabase access token>`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | no | Liveness `{status, git_sha, time}` |
| GET | `/ready` | no | Database reachable |
| GET | `/api/v1/me` | yes | Profile, wallet, streak, daily XP, mastery counts, achievements |
| PATCH | `/api/v1/me` | yes | Name, username, timezone, goal, `always_show_iast`, autoplay. Role cannot change. |
| GET | `/api/v1/script-mastery` | yes | Per-letter guide, score, seen count, audio |
| POST | `/api/v1/me/enroll` | yes | `{course_slug}` |
| GET | `/api/v1/courses` | no | Published courses |
| GET | `/api/v1/courses/{slug}` | optional | Path, crowns, locks, review-due count |
| GET | `/api/v1/skills/{id}` | yes | One skill |
| POST | `/api/v1/lessons/{id}/start` | yes | Session plus stripped stems and pronunciation guides |
| POST | `/api/v1/attempts` | yes | Grade. Body `{session_id, exercise_id, submitted}` |
| POST | `/api/v1/lessons/{id}/complete` | yes | `{session_id}` bonuses, streak, achievements |
| POST | `/api/v1/sessions/{id}/abandon` | yes | Abandon |
| GET | `/api/v1/progress` | yes | Path plus lifetime and week XP |
| GET | `/api/v1/xp/summary` | yes | Today, week, lifetime |
| POST | `/api/v1/wallet/refill-hearts` | yes | Spend gems |
| POST | `/api/v1/wallet/buy-streak-freeze` | yes | Spend gems, cap 2 |
| GET | `/api/v1/streaks` | yes | Streak, including a missed-day check |
| GET | `/api/v1/review/queue` | yes | Due cards as stems |
| POST | `/api/v1/review/start` | yes | Review session |
| POST | `/api/v1/review/grade` | yes | `{card_id, grade? or submitted}` |
| GET | `/api/v1/leaderboard` | yes | `scope=weekly\|friends\|league` |
| POST | `/api/v1/friends` | yes | `{username}` pending request |
| POST | `/api/v1/friends/{id}/accept` | yes | Accept |
| GET/POST | `/api/v1/admin/courses` | author | List or upsert |
| PATCH | `/api/v1/admin/courses/{id}` | author | Update |
| POST | `/api/v1/admin/import` | author | `{dry_run, prune, course_slug}` from `content/` |
| POST | `/api/v1/admin/exercises` | author | Validate and upsert one exercise |
| DELETE | `/api/v1/admin/exercises/{id}` | author | Delete only if it has no attempts |
| POST | `/api/v1/admin/audio/tts` | author | `{audio_key, text}` synthesize with the configured TTS provider (Bodhan Indic-Speak by default) and cache the MP3 |
| POST | `/api/v1/dev/session` | no | Preview token. Refused unless `DEV_PREVIEW` and `APP_ENV=development` and Supabase is unset. |

Errors are `{"detail", "code"}` with 401 for a bad token and 403 for a locked lesson or a learner calling an author route.
