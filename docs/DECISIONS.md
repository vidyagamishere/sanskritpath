# Decisions

Owner decisions in `docs/BUILD_PROMPT.md` are binding. These are the implementation choices made where the spec allowed a choice, or where the SQL had to be ordered so a human can paste it.

1. **Package manager.** Frontend uses pnpm. Backend is installed with pip from `pyproject.toml`.
2. **`letter_mastery` migration.** The table references `profiles`, so it is created in `20240101000030_profiles_and_progress.sql`, after profiles, wallets, and streaks. `script_units` stay in the lexemes migration. `distinct_session_count` and `last_session_id` were added so the two-session mastery rule can be stored.
3. **Recognition-only nasals.** ङ and ञ are `is_mastery_gate = false`, same idea as ॠ and ऌ: they are taught, and they do not block IAST fading. A word made only of non-gate signs still shows IAST.
4. **Keyboard.** A simplified phonetic pad (vowels, क, common mātrās, virāma, anusvāra, visarga), not a full InScript layout. IAST can be typed on the physical keyboard.
5. **Tracing.** `script_trace` ships as reveal-then-recognize. Real stroke scoring is later.
6. **Audio.** Bodhan Indic-Speak is the default and recommended TTS provider (`TTS_PROVIDER=bodhan`). Sanskrit voices are Bharati (female) and Aryaman (male), with `TTS_LANGUAGE=sa` and `BODHAN_API_KEY`. The speech API returns 24 kHz WAV; the backend converts it to MP3 with ffmpeg (pydub) or lameenc and caches it in the Supabase `audio` bucket. Google Cloud TTS and Azure Speech stay implemented. Their public catalogs only have Hindi voices (`hi-IN-Wavenet-A`, `hi-IN-MadhurNeural`), so they read Devanagari with a Hindi accent. The browser fallback is still Web Speech `hi-IN`. Sound effects are not bundled; mute is stored locally.
7. **Slow replay.** Bodhan’s speech request has no rate or speed field (`model`, `input`, `voice`, `instructions` only; checked against the Indic-Speak docs). The player sets `playbackRate` to 0.75 on the cached MP3, or `SpeechSynthesisUtterance.rate` 0.7 for Web Speech. `TTS_SLOW_RATE` still applies when Google or Azure synthesizes a slow clip.
8. **Preview mode.** `APP_ENV=development`, `DEV_PREVIEW=true`, and an empty `SUPABASE_URL` serve the YAML course from memory with a fixed learner. Production (`APP_ENV=production`) never enables it.
9. **Grading writes.** Wallet and XP updates go through the service role in sequence, with duplicate submissions ignored. A SQL transaction can replace that later; tests cover the rules on the in-memory store.
10. **Leagues.** Weekly XP is labeled with Seed, Sprout, Lotus, Sandalwood, or Himalaya from `min_xp`. Arena grouping and promotion are Phase 2.
11. **Review sessions.** An unpublished lesson `ls-review-pool` exists so a review can have a `lesson_sessions` row. It is not on the path and does not count toward a crown.
12. **Hearts on script lessons.** Teach lessons in Units 1–2 use infinite hearts. Checkpoints use standard hearts. A mistake still cancels a perfect bonus in infinite mode.
13. **Motion.** CSS transitions only. `prefers-reduced-motion: reduce` disables them. No Framer Motion.
