# SanskritPath — Complete Build Prompt for an AI Coding Agent

> **How to use this document.** This is an end-to-end product and engineering specification. Treat it as the single source of truth. Implement in the milestone order in §16. Do not skip schema, RLS, tests, or env-var documentation. Prefer the recommended stack unless a stated constraint makes a substitute necessary. When a detail is unspecified, choose the simpler, more maintainable option and document the decision in `docs/DECISIONS.md`.

---

## Decisions

These are owner decisions. Do not reopen them, and do not contradict them elsewhere in this prompt.

| Topic | Decision |
|---|---|
| Product name | Working name **SanskritPath** (`sanskritpath`). |
| Audience | Students (about 13+) and adults, taught through English. |
| Stack | React (Vite + TypeScript) on **Vercel**; FastAPI on **Railway**; **Supabase** for Postgres, Auth, and Storage; monorepo on GitHub. |
| GitHub | Repo under [`vidyagamishere`](https://github.com/vidyagamishere), suggested name `sanskritpath`. **Private.** |
| Vercel & Railway | Sign in / connect with the same **vidyagamishere** GitHub account. Frontend root `frontend/`; backend root `backend/`. |
| Supabase | The owner sets this up **manually**. Follow `SUPABASE_SETUP.md` (also §14.2). No Supabase management token is assumed. |
| Auth (v1) | **Email + password and Google sign-in are both required** in the first release. Magic link is optional. |
| Curriculum order | **Vowels and consonants first**, then grammar, simple words, simple sentences, then complex ones. |
| Fun from lesson one | **Tiny conversations start during the vowel and consonant lessons**, not only after the script units. Greetings and one-line exchanges appear as soon as Unit 1, with full transliteration, using traditional names and words. |
| Script + transliteration | **Every Sanskrit word and sentence is shown in Devanagari and in English (IAST-style) transliteration until the learner can read each Devanagari letter in that word.** Support fades **adaptively per letter**, not with a global “turn IAST off” toggle. When every letter in a word is mastered, hide that word’s romanization by default and offer **tap-to-reveal**. See §3.1. |
| Cultural flavor | **Keep the traditional and religious flavor** of examples (Rāma, Sītā, pūjā, Hariḥ om, namaste, familiar epic and devotional vocabulary). Do **not** build a secular alternate name set. |
| Reference books | Use the three attached books **only as a general pedagogical sequence** (what to teach after what). **All lesson text, examples, explanations, and exercises must be fully original.** Do not copy, paraphrase, or otherwise adapt wording or examples from the books. |
| No source credits | **Do not add credits or attribution** in the app, README, YAML, or about page for learnsanskrit.org, Samskrita Bharati, Dr. Vishwas, or the handwriting sheets. Because the learnsanskrit.org guide is **CC BY 4.0** (attribution is required if it is adapted), the only compliant way to honor “no credits” is to **write original content and not adapt that guide**. |
| Grammar depth | Do not put the entire 462-page reference grammar on the skill path. Later chapters can be optional or Phase 2+. |
| Handwriting sheets | Use only as a model for an original tracing UI. Do not redistribute the PDF. |
| Pronunciation | Every akshara, word, and sentence has a play button and a slow replay. Letters autoplay the first time they are introduced. Each letter shows IAST, a plain-English approximation, its articulation (guttural, palatal, cerebral, dental, labial), and short/long plus aspirated/unaspirated contrasts. The default TTS provider is Bodhan Indic-Speak (`TTS_PROVIDER=bodhan`, Sanskrit voices Bharati and Aryaman, `TTS_LANGUAGE=sa`). It returns 24 kHz WAV, which the backend converts to MP3 and caches in the Supabase `audio` bucket. Google Cloud TTS and Azure Speech remain available, but they only have Hindi voices. If no file exists, the browser speaks with the Web Speech API, language `hi-IN`. Slow replay of a Bodhan clip uses client `playbackRate` 0.75 because the speech API has no speed parameter. |

---

## 0. Mission for the implementing agent

Build a production-ready, Duolingo-style web application that teaches **Sanskrit through English**. The first shippable product is a complete Sanskrit course (script + core grammar + everyday and classical vocabulary). The data model, APIs, and UI must be designed so additional target languages (and additional instruction languages) can be added later without a rewrite.

Deliver:

1. A GitHub monorepo with `/frontend`, `/backend`, `/supabase`, `/content`, `/docs`.
2. A React (Vite + TypeScript) frontend deployed on Vercel.
3. A Python (FastAPI) backend deployed on Railway.
4. Supabase Postgres + Auth, with SQL migrations and Row Level Security.
5. Seed content for the first two units, plus an authoring/import pipeline.
6. CI (GitHub Actions), tests, and a documented deploy path.

Do not invent a different stack. Do not leave secrets in the repo. Do not ship without RLS.

---

## 1. Product vision

### 1.1 Name and positioning

**Working name: SanskritPath** (internal code name `sanskritpath`). The UI may later be rebranded; keep display name in config, not hardcoded in dozens of files.

SanskritPath is a bite-sized, habit-forming language app. A learner opens it for 5–15 minutes a day, follows a skill path, earns XP, keeps a streak, and gets immediate feedback. The teaching language for v1 is English. The first target language is Sanskrit (Devanagari + IAST). Later courses may teach Hindi, Tamil, or other languages, or teach Sanskrit through a different instruction language.

**Tagline options (pick one for the landing page):** “Learn Sanskrit the way you’d learn a living language.” / “From अ to the Gita, one lesson a day.”

### 1.2 Audience

- **Students** (roughly age 13+; UI must be clear, encouraging, and not childish). School and university learners who need script, declensions, and exam-friendly grammar, but also want speaking/reading fluency.
- **Adults** (self-learners, heritage learners, yoga/philosophy readers, professionals). Motivated by reading shlokas, chanting, and everyday phrases, not only academic grammar.
- Assume no prior Devanagari knowledge. Assume English fluency. Do not require a teacher.

Accessibility, mobile-first layout, and respectful cultural presentation are non-negotiable. Sanskrit is a living sacred and literary language; copy should be warm and precise, never mocking or exoticizing.

### 1.3 Product principles

1. **Short sessions, clear progress.** Every lesson is 8–15 exercises and finishes in under 8 minutes.
2. **Immediate, kind feedback.** Show the correct answer, a short explanation, and (when useful) a sandhi or grammar hint. Never shame the learner.
3. **Script first, then words, then grammar in context — with help that fades fairly.** Learners see Devanagari from day one. Every Sanskrit word also shows IAST transliteration until each letter in that word is mastered; then the romanization hides, with tap-to-reveal. Tiny conversations start in the vowel lessons.
4. **Speak and hear.** Audio on every prompt that contains Sanskrit. Pronunciation is first-class.
5. **Extensible content, not hardcoded lessons.** All course content lives in the database (imported from versioned content files). Adding Hindi later is a content + seed problem, not a rewrite.
6. **Fair, offline-tolerant progress.** Lesson sessions can be played with a short-lived client cache; XP, hearts, and streaks commit through the API and are authoritative on the server.

### 1.4 What “Duolingo-style” means here

Replicate the *feel* and *loop*, not a pixel-perfect clone and not trademarked assets, character names, or copy. Specifically implement:

| Mechanic | v1 behavior |
|---|---|
| Skill path / tree | A vertical path of **units**, each containing **skills** (rows of nodes), each skill containing **lessons** + a checkpoint. Crowns (levels 0–5) on each skill. |
| Lessons | Linear exercise sequences with a progress bar. End-of-lesson XP celebration. |
| XP | Awarded per correct exercise, lesson bonus, daily-goal bonus, and perfect-lesson bonus. |
| Daily goal | Learner picks 10 / 20 / 30 XP per day (defaults to 20). A ring or bar on Home shows progress. |
| Streaks | Consecutive days meeting the daily XP goal. Timezone-aware (learner timezone). |
| Streak freeze | Spend gems to protect one missed day. Max 2 freezes held at once in v1. |
| Hearts / lives | Start each day (or refill) with 5 hearts. A mistake in a practice lesson costs 1 heart. At 0 hearts, practice is locked until a refill (time-based, gem purchase, or practice-to-repair in a later phase). **Placement / first-run script units may use infinite hearts** so beginners are not blocked on letter recognition. |
| Gems (currency) | Earned from lessons, streaks, achievements. Spent on streak freezes, heart refills, and (later) cosmetic items. No real-money shop in MVP. |
| Leagues | Weekly XP leaderboards in 10–30 person arenas. League tiers: Seed, Sprout, Lotus, Sandalwood, Himalaya (original names). Midweek and week-end promotion/relegation later; MVP can be a single weekly XP board among friends + global top 50, with league grouping if time allows in Phase 2. |
| Achievements / badges | First lesson, 7-day streak, 50 words learned, “Script Adept” (finish Unit 1), etc. |
| Crowns / skill levels | Completing all lessons in a skill unlocks crown level 1. Harder practice sessions raise the crown to 5. |
| Spaced-repetition review | A Review node appears when due cards exist. Uses a SM-2-like schedule on lexeme/skill items. |
| Daily quests (Phase 2) | “Earn 20 XP”, “Complete a review”, “Perfect a lesson”. |
| Practice / legendary (Phase 2) | Timed practice, listening workout, legendary checkpoint. |

### 1.5 Out of scope for MVP (do not build yet, but do not block)

- Native iOS/Android apps (responsive PWA is enough; add a web manifest).
- Real-money in-app purchases, Super/Plus subscription.
- Social follows beyond friends-by-code (optional even in Phase 2).
- AI-generated freeform tutoring or unconstrained LLM chat in the lesson loop.
- Full spoken conversation practice.
- Teacher/classroom dashboards.
- Official Gita commentary or copyrighted translations reproduced in full. Short, clearly attributed public-domain or original example lines only (see §3.0.6 and §18).

---

## 2. Recommended repository layout

```
sanskritpath/
├── README.md
├── LICENSE                     # MIT unless the owner specifies otherwise
├── .gitignore
├── .github/
│   └── workflows/
│       ├── ci.yml              # lint, typecheck, unit, build
│       └── e2e.yml             # Playwright against preview or ephemeral
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DECISIONS.md
│   ├── CONTENT_AUTHORING.md
│   ├── DEPLOYMENT.md
│   └── API.md                  # generated or handwritten endpoint list
├── frontend/                   # Vite + React + TypeScript
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── vercel.json
│   ├── public/
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── routes/
│       ├── pages/
│       ├── components/
│       ├── features/
│       ├── hooks/
│       ├── lib/                # supabase client, api client, audio, i18n
│       ├── stores/
│       ├── styles/
│       ├── assets/
│       └── test/
├── backend/                    # FastAPI + uv or Poetry
│   ├── pyproject.toml
│   ├── README.md
│   ├── Procfile                # or Railway start command
│   ├── alembic/                # optional; prefer supabase migrations as source of truth
│   ├── app/
│   │   ├── main.py
│   │   ├── core/               # config, security, logging
│   │   ├── api/                # routers
│   │   ├── models/             # Pydantic schemas
│   │   ├── services/
│   │   ├── db/                 # supabase or asyncpg access
│   │   └── tests/
│   └── scripts/
├── supabase/
│   ├── config.toml             # if using Supabase CLI
│   ├── migrations/             # numbered SQL
│   ├── seed.sql                # or seeds/ invoked after migrate
│   └── policies/               # if policies are split from migrations
├── content/
│   ├── README.md
│   ├── courses/
│   │   └── sa-en/              # Sanskrit taught through English
│   │       ├── course.yaml
│   │       ├── units/
│   │       │   ├── 01-script-vowels.yaml
│   │       │   └── 02-script-consonants.yaml
│   │       ├── lexemes.yaml
│   │       └── audio/          # optional placeholders; large audio in object storage
│   └── import.py               # or backend/scripts/import_content.py
└── docker-compose.yml          # local supabase-optional + backend; frontend via vite
```

**Monorepo conventions**

- Node 20+ for frontend. Python 3.12+ for backend.
- Package manager: `pnpm` (or npm if pnpm is a friction point; document the choice).
- Backend deps: `fastapi`, `uvicorn[standard]`, `pydantic-settings`, `httpx`, `pyjwt[crypto]`, `supabase` or `gotrue` + `postgrest` / `asyncpg`, `python-dotenv`. Use `pytest`, `pytest-asyncio`, `ruff`.
- Frontend deps: `react`, `react-dom`, `react-router-dom`, `@supabase/supabase-js`, `@tanstack/react-query`, `zustand`, `tailwindcss`, `framer-motion` (or CSS transitions if you must keep it lighter), `zod`, `lucide-react` (or similar unencumbered icons). Testing: `vitest`, `@testing-library/react`, `playwright`.
- One shared typography and color token file. Devanagari webfont (e.g. **Noto Sans Devanagari** + a Latin UI font such as **Source Sans 3** or **Inter**).

---


## 3. Sanskrit-specific learning design

The owner’s progression is mandatory: **vowels and consonants first**, then grammar, simple words, simple sentences, and then complex ones. Make script lessons playful from day one. The three reference books, copyright rules, and the unit-by-unit map are in §3.0 — follow that map when it is more specific than §3.3.

## 3.0 Source books and curriculum mapping

The owner provided three reference PDFs. Use them as the **pedagogical backbone** of the Sanskrit course: they decide topic order (after the owner’s explicit “script first” rule), the kinds of fun practice to design, and the everyday vocabulary and sentence patterns for seed lessons. They are **references**, not source files to ship in the repo and not text to paste wholesale into the app.

### 3.0.1 Book A — *Abhyāsapustakam* (अभ्यासपुस्तकम्)

| Field | Detail |
|---|---|
| Title | *Abhyāsapustakam* / *Abhyaasapustakam* (Practice Book for Sanskrit) |
| Author | Dr. H. R. Vishwas (डॉ. विश्वासः) |
| Publisher | Samskrita Bharati (संस्कृतभारती), Aksharam, India |
| Identifiers | ISBN 81-88220-13-2 / 978-81-88220-12-0 (editions vary; ~70–84 interior pages + front matter) |
| Attached file | 76-page scan, PDF metadata title `abhyasa pustakam complete.pdf`, created 2011-02-07. **No extractable text** (`pdftotext` yields only form-feed characters). The file is image-based; a full digital transcript would need OCR (e.g. Tesseract with English + Devanagari). The attached scan appears to start at lesson 1.1 (cover/title page may be missing) and ends on a two-page glossary. |
| Scope | Beginner **conversational** Sanskrit workbook used as Samskrita Bharati Level 1 practice. Picture-based, bilingual Devanagari + IAST, short fill-in and dialogue drills. Assumes the learner can already *see* Devanagari (IAST is provided as support). Starts with speech, not with the alphabet. |

**Lesson map observed in the attached scan** (section numbers as printed; this is a practical map for the app, not a page-perfect table of contents):

| §§ | Topic (fun practice style) |
|---|---|
| 1.1 | Introductions: *mama nāma …*; *bhavataḥ / bhavatyāḥ nāma kim?* |
| 1.2 | Demonstratives and questions: *eṣaḥ/saḥ*, *eṣā/sā*, *etat/tat*; *kaḥ/kā/kim*; yes/no with *vā?*, *ām*, *na* |
| 1.3 | Picture vocabulary: everyday objects (*nityopayogīni vastūni*) — book, house, fruit, flower, umbrella, etc. |
| 1.4–1.6 | *asti / nāsti*; *atra / tatra / kutra / sarvatra / anyatra / ekatra*; tap-to-build sentences |
| 1.7 | *aham*, *bhavān*, *bhavatī* + professions (*vaidyaḥ*, *vidyārthī*, *gṛhiṇī*) |
| 1.8 | *etasya / tasya / etasyāḥ / tasyāḥ nāma* (genitive “whose name”) |
| 1.9 | Cases in a story context (Rāmāyaṇa / Mahābhārata family lines: *Sarayūnadyāḥ tīre Ayodhyā asti*, *putraḥ*, *patih*, etc.) |
| 2.1–2.4 | Action verbs (*kriyāpadāni*): *gacchati, āgacchati, paṭhati, likhati, krīḍati, pibati, khādati, paśyati, hasati, nayati, tiṣṭhati, bhavati, karoti*; first person *aham gacchāmi*; imperatives *gacchatu / paṭhatu* |
| 3.1–3.2 | Numbers *saṅkhyāḥ* 1–40, Devanagari digits ०–९, count-and-connect games |
| 4.1 | Topic vocabulary (e.g. kitchen / household) |
| 4.2–4.4 | Plurals (*bahuvacanam*) of nouns, pronouns, and verbs; special stems (*karoti/kurvanti, śṛṇoti, dadāti, jānāti, śaknoti*) |
| 4.5 | *kati?* “how many?” + *santi* |
| 5.2–5.4 | Family and work (*mama pitā kāryālaye kāryam karoti*); *kadā?* “when?” + daily routine |
| 6.1 | Greeting dialogues: *namaste, suprabhātam, svāgatam, kuśalam, dhanyavādaḥ, kṣamyatām, namaskāraḥ* |
| 7.x | Dialogue practice with accusative forms (*mām, tvām, tam, etat*, …) |
| 8.2 | Spatial words: *purataḥ, pṛṣṭhataḥ, vāmataḥ, dakṣiṇataḥ, upari, adhaḥ* |
| 10.1 | Adverbs of manner: *śīghram, mandam, uccaiḥ, śanaiḥ* |
| 11.x | Past time (*bhūtakāla*): *-tavān / -tavatī*, *āsīt*, *gatavān*, *abhavat*; short narrative |
| 15–16 | Freer conversation; *…taḥ … paryantam* (“from … until”) and daily schedules |
| 17.1 | *yadā … tadā* (when … then) |
| 21.1 | Past vs future (*gata / āgāmi*): *āsīt* vs *āgamiṣyati* |
| 22.1 | *yāvat … tāvat* |
| 25.x | Gerunds *-tvā / -ya* |
| 26.x | Extended kinship terms |
| 29.1 | Antonyms (*viruddhārthakāḥ śabdāḥ*) |
| 31.x | *-tvā* vs infinitive *-tum* |
| 33.1 | *cet* (if) |
| 36.1 | *yadyapi … tathāpi* (although … still); *yat … tat* relatives nearby |
| End | Glossary of harder words (do not copy; compile an original learner glossary) |

**How to use Book A:** this is the model for *fun* — pictures, dialogues, word-banks, “look and write,” yes/no, daily-life topics. After the script units, the course should feel like this book: short, visual, immediately usable sentences. Do **not** scan, bundle, or transcribe the PDF into the product. Do **not** copy its illustrations or long distinctive dialogues. Invent original items that teach the same patterns and use ordinary shared vocabulary (*rāmaḥ, sītā, pustakam, gṛham, phalam, asti, gacchati*, greetings, numbers).

### 3.0.2 Book B — Devanagari handwriting practice sheets

| Field | Detail |
|---|---|
| Title (as printed) | “Exercise sheet: Practise your Devanagari handwriting.” Subtitle: “Trace the existing characters, then write your own. Use the top line to coincide with the top line of the characters.” |
| Author / publisher | **Not stated** on the seven pages. Treat as an untitled worksheet of unknown copyright status. |
| Attached file | 7-page PDF, text-extractable (IAST labels + some Devanagari). |
| Scope | Trace-then-copy drills for independent vowels, then consonants with inherent *a*, each labeled in IAST. |

**Page map:**

| Page | Glyphs (IAST) |
|---|---|
| 1 | a ā i ī u ū ṛ (अ आ इ ई उ ऊ ऋ) |
| 2 | ṝ ḷ e ai o au ka |
| 3 | kha ga gha ṅa ca cha ja |
| 4 | jha ña ṭa ṭha ḍa ḍha ṇa |
| 5 | ta tha da dha na pa pha |
| 6 | ba bha ma ya ra la va |
| 7 | śa ṣa sa ha |

**How to use Book B:** this is the model for Unit 1–2 *script_trace* / reveal-then-recognize exercises and for the “headline / hanging-line” guidance in the tracing UI. Recreate **original** SVG stroke paths and layouts. Do not ship this PDF or a traced facsimile of its page design in the repo or the app.

### 3.0.3 Book C — *Sanskrit for Beginners* (learnsanskrit.org)

| Field | Detail |
|---|---|
| Title | *Sanskrit for Beginners: A simple and comprehensive guide* |
| Source | https://learnsanskrit.org/guide — print PDF generated 9 October 2022 (462 pages). Latest version may be newer on the site. |
| Author / license | Published by the learnsanskrit.org project under **CC BY 4.0**. **Do not adapt its wording or examples** (that would require attribution, and the owner has asked for no credits). Use only its **chapter order** as a general sequence reminder. |
| Attached file | Text-extractable (WeasyPrint PDF). |
| Scope | A complete modern grammar: core path from sounds → syllables → sandhi → sentences → nominals → verbs → particles → compounds, then deeper reference chapters. Explicit philosophy: *acquire* the language with enjoyable understandable content, and *study* grammar as a separate skill. |

**Table of contents (abridged, for mapping):**

| Ch. | Title | Use in the app |
|---|---|---|
| 0 | Introduction (beginners / experts) | Pedagogy notes for authors, not a learner unit |
| 1 | Core lessons: language, basic vowels, short/long vowels, semivowels, compound vowels, consonants, anusvāra and visarga, syllables, sandhi, sentences, nominals, verbs, uninflected words, prefixes, suffixes, compounds, review | Primary sequence for *explanations* and the mid-course grammar spine |
| 2 | Sounds (system, vowels, consonants, other sounds, modern pronunciation) | Audio design, pronunciation notes, teacher tooltips |
| 3 | Sandhi (vowel, visarga, consonant between/within words) | “Sandhi basics” unit and later drills |
| 4 | Nominals 1: -a, -ā/-ī/-ū, -i/-u, -ṛ, -ai/-o/-au, consonant stems | Noun units after first sentences |
| 5 | Nominals 2: asmad/yuṣmad; tad/etad/idam/adas; kim/yad; pronominal adjectives; number words | Pronoun and number units |
| 6–8 | Verbs: present, command, past, potential, ātmanepada, gaṇa/classes, future, distant past, causals, desideratives, etc. | Verb units; later chapters are Phase 2+ |
| 9–11 | Uninflected words, suffixes (-tvā, -ta, -tum, …), compounds (dvandva, tatpuruṣa, bahuvrīhi, avyayībhāva) | Intermediate/advanced units |
| 12 | Sentences: structure, agreement, verbless, questions, relatives, participles, the eight cases | Complex-sentence units |
| 13 | Devanagari: how it works, vowels and consonants, vowel marks, clusters, numerals and punctuation, old/Vedic forms | **Use at the start of the app** (see conflict note below), not at the end |
| 14–16 | Romanization, software, Harvard-Kyoto, typing, dictionaries, grammatical terms | Keyboard/IAST design, admin/author docs — not learner path |

**How to use Book C:** treat it only as a **map of topics** (vowels before consonants before sandhi before nominals, and so on). **Write every explanation, example, and exercise from scratch.** Do not quote, paraphrase, or reuse the guide’s sentences, tables, or problem sets — CC BY 4.0 would then require a credit, and this product must not include those credits. Deeper chapters (intensives, Vedic Devanagari, full stem lists) stay in the late roadmap or as optional later reference, not the MVP path.

### 3.0.4 Pedagogical conflicts and the decision used in this prompt

Three orderings disagree. This prompt already picks one; ask the owner only if they want to override it (see the implementing agent’s report).

1. **Script vs conversation first.** Book A starts with full spoken sentences on page 1. The owner asked for **vowels and consonants first**, and also asked that **tiny conversations start during those script lessons**. **Decision:** Units 1–2 (and 3) remain script-focused, but every script lesson can include a short traditional greeting or one-line exchange (with Devanagari + IAST) that highlights a letter just taught. From Unit 4 the path becomes fuller conversation.
2. **Devanagari vs IAST first.** Book C postpones Devanagari to chapter 13; Book B is Devanagari-first with IAST labels. The owner requires **both scripts on every Sanskrit word until each letter is mastered**. **Decision:** Devanagari is on screen from day one; IAST is visible per word until every letter in that word is mastered, then tap-to-reveal (§3.1). There is no global “turn IAST off” control.
3. **Grammar-complete vs conversation-light.** Book C is a full traditional grammar; Book A is everyday dialogue. **Decision:** follow a communicative curve once script is underway, and schedule formal grammar after learners have sentences to hang it on. Do not teach all 462 pages on the skill tree. Write original explanations; do not adapt Book C’s prose.

### 3.0.5 Mapped course sequence (replace the loose outline wherever they differ)

Record this as the published roadmap in `content/courses/sa-en/course.yaml`. Units 1–2 are fully seeded in MVP. Later units may ship as `coming_soon` stubs with titles and descriptions.

| Unit | Title | Primary sources | Learner can do, by the end |
|---|---|---|---|
| 1 | The vowels | B pp. 1–2; C 1.2–1.5, 1.7, 13.1–13.3 | Hear, read, and trace independent svaras; recognize ं ः; take part in tiny traditional greetings/conversations that highlight those letters |
| 2 | The consonants and first words | B pp. 2–7; C 1.6–1.8, 13.2–13.3; A 1.3 words | Read vyanjana + mātrās; read *rāma, sītā, kamala, guru, phalam, jalam, gṛham, pustakam*; write a first tiny sentence |
| 3 | Conjuncts, syllables, digits | C 1.8, 13.4–13.5; A 3.1 digits | Read common clusters (क्ष त्र ज्ञ प्र …); digits ०–९ |
| 4 | Names and greetings | A 1.1, 1.7, 6.1; C 1.10 | *Mama nāma …*; *bhavān/bhavatī*; *namaste, dhanyavādaḥ, kuśalam* |
| 5 | This and that | A 1.2; C 5.2 | *eṣaḥ/saḥ, eṣā/sā, etat/tat, kaḥ/kā/kim, ām/na* |
| 6 | Things around us; is / is not | A 1.3–1.6; C 12.3 verbless / *asti* | *Pustakam atra asti. Phalam tatra nāsti. Kim atra asti?* |
| 7 | Doing words (present) | A 2.1–2.4; C 1.12, 6.2–6.3 | *Saḥ gacchati. Aham paṭhāmi. Eṣaḥ gacchatu.* |
| 8 | Numbers and “how many?” | A 3.1–3.2, 4.5; C 5.5 | Count 1–20 (then 40); *kati phalāni santi?* |
| 9 | Nouns I: gender and a-stems | C 4.1–4.3; A 1.9 preview | Nom/acc sg-pl: *rāmaḥ phalam khādati* |
| 10 | More than one (plurals) | A 4.2–4.4; C 4–5 | *bālakāḥ, phalāni, bālikāḥ; te / tāḥ / tāni* |
| 11 | I, you, this, who | A 1.7; C 5.1–5.3 | *aham, vayam, bhavān, tvam, saḥ, kim, yat* (intro) |
| 12 | Where things are (more cases) | A 8.2, 1.9; C 4.2, 12.7 | *upari, adhaḥ, gṛhe, rāmasya*; intro to remaining cases, one use at a time |
| 13 | Questions and time | A 5.4, 4.5; C 12.4 | *kutra, kadā, kati, kim, katham* |
| 14 | Family, work, and the day | A 5.2, 16.1, 6.1 | Talk about parents, work, *…taḥ … paryantam* schedules |
| 15 | Feminine stems and adjectives | C 4.4; A vocabulary | *sītā, nadī, sundara-* agreement |
| 16 | Sandhi you can hear | C 1.9, 3.1–3.4 | Split and build common vowel/visarga sandhis in known sentences |
| 17 | Verbs II | A 4.4; C 6.6–6.9 | *karoti, dadāti, śṛṇoti, śaknoti*; more persons/numbers |
| 18 | Talking about the past | A 11; C 6.4, 10.3 | *āsīt, gatavān, paṭhitavatī* |
| 19 | Talking about the future | A 21; C 7.2 | *āgamiṣyati, gamiṣyāmi* |
| 20 | Color and manner (adverbs, antonyms) | A 10.1, 29.1; C 9.5 | *śīghram, mandam, uccaiḥ, śanaiḥ*; common opposites |
| 21 | “Having done” and “in order to” | A 25, 31; C 10.2, 10.4 | *-tvā, -ya, -tum* |
| 22 | Longer sentences | A 17, 22, 33, 36; C 12.5 | *yadā-tadā, yāvat-tāvat, yat-tat, cet, yadyapi-tathāpi* |
| 23 | Word-joining (compounds, intro) | C 11 | Recognize a dvandva and a tatpuruṣa in familiar words |
| 24 | A first classical reading | C review; short public-domain lines only | Word-by-word gloss + recitation of a *short* attributed line (see copyright rules) |

Optional later branches (Book C 7–8, 13.6–13.7, 10.5–10.8): other tense-moods, derived roots, participles in depth, Vedic/old Devanagari — not on the critical path.

### 3.0.6 Copyright and originality (mandatory)

- **Do not add the three PDFs to the GitHub repo.** They are private author references for sequence only.
- **All course content must be fully original** — prompts, sentences, dialogues, explanations, word lists as they appear in lessons, artwork, and audio scripts. Do **not** copy, paraphrase, or adapt wording, examples, or illustrations from any of the three books.
- **Book A is under copyright** (Samskrita Bharati). Do not reproduce its pages, art, or distinctive dialogues. You may follow only the *kind* of activity (a picture-and-sentence drill, a greeting exchange) with new language.
- **Book B** has no printed license. Recreate original tracing assets. Do not redistribute the worksheet file.
- **Book C is CC BY 4.0.** The owner does **not** want source credits in the product. Therefore **do not adapt** that guide’s text or examples at all. Using its table of contents as a reminder of topic order is not an adaptation of protected expression; quoting or rewriting its explanations would be, and is forbidden here.
- Do **not** add a credits/about attribution for learnsanskrit.org, Samskrita Bharati, Dr. Vishwas, or the handwriting sheets, and do not put `source:` fields that cite those works in YAML.
- **Traditional verses:** only short public-domain lines or original sentences. No copyrighted translations. A brief conventional locator (for example which Gita verse) may appear on the item itself when a public-domain line is used; that is not a source-book credit page.
- When in doubt, invent a new example with the same grammar point.

### 3.0.7 “Fun from the beginning” design rules (drawn from the books)

- Every script lesson mixes at least two of: listen, match, trace/recognize, a “find this letter in a real word” moment, and — from **Unit 1 onward** — a **tiny conversation or greeting** (for example a *namaste* exchange or “this is Rāma”) that features a letter just learned, always with Devanagari + IAST.
- Do not wait until the end of Unit 2 for the first spoken line. Keep those early dialogues very short (one or two sentences) so script teaching stays primary.
- Prefer picture, dialogue, and word-bank item types over isolated paradigm grids in early units. Grids are for crown levels 2–5 and later `table_drill` items.
- Keep instructions kind and short (“look at the example, then try one like it”).
- **Keep traditional and religious flavor** throughout: Rāma, Sītā, namaste, pūjā, Hariḥ om, familiar epic and devotional vocabulary, used respectfully. Do not add a secular alternate track.

---


### 3.1 Script presentation and per-letter transliteration mastery

This section is a core product rule (see **Decisions**). Implement it in the renderer, the data model, the API, and the tests.

#### Display rules

- Default display of Sanskrit is **Devanagari**, on every prompt, option, word bank tile, and feedback banner that contains Sanskrit.
- **Throughout the whole course**, every Sanskrit word and sentence also shows an **English IAST-style transliteration** under or beside the Devanagari (smaller, high-contrast line) **until the learner has mastered each Devanagari letter used in that word**.
- This is **not** a global on/off toggle. Do not ship a setting that hides IAST for letters the learner has not yet mastered.
- **Word-level fading:**
  1. Segment each string into words, then into aksharas, then into **script units** (independent vowel; consonant; vowel mātrā; virāma; anusvāra; visarga; candrabindu; digits; and, once introduced, common conjuncts such as क्ष त्र ज्ञ as their own units).
  2. If **any** script unit in a word is not yet mastered (or is unseen), show IAST for the **whole word**.
  3. If **every** script unit in a word is mastered, **hide** that word’s romanization by default.
  4. Hidden IAST is always available via **tap-to-reveal** (and keyboard equivalent). Use a clear affordance (for example a light dotted underline or a discreet “ā” mark). Revealed IAST stays visible until dismissed or until the next exercise. Screen readers must still be able to access the romanization (exposable name or a “show transliteration” control).
  5. A sentence may mix states: if राम letters are mastered but गच्छति still contains unmastered units, रामः may appear without IAST while गच्छति still shows it.
- **Accessibility override:** `profiles.always_show_iast` (default `false`) forces IAST on for every word. There is no “always hide IAST” preference in v1. A later optional challenge mode may exist only in Phase 2 and must still offer tap-to-reveal.
- English glosses (meanings) are independent of IAST and remain visible as the exercise requires.
- Also accept **Harvard-Kyoto / ITRANS** (and common ASCII) when grading typed Sanskrit, unless the item is specifically “type Devanagari.”
- Font size for Devanagari must be larger than Latin body text (at least 1.25–1.5×) and never truncated mid-akshara.
- Line height must accommodate matras above and below the headline (उ, ई, ू, ै, ौ, र्, etc.). Test visually with `क्षत्रिय`, `प्रज्ञा`, `कृष्ण`, `सत्यम्`, `अहिंसा`, and with mixed show/hide IAST on a multi-word sentence.

#### Script units and mastery criteria

Seed a catalog `script_units` for Sanskrit (see the SQL in §6): every independent vowel, every consonant, every common mātrā, virāma, ं ः ँ, digits ०–९, and the Unit 3 conjuncts. Mark ॠ and ऌ as `is_mastery_gate = false` (recognition only; they never block IAST fading for a word if all other units are mastered, and they are not required to finish Unit 1).

A script unit becomes `is_mastered` for a user when **all** of these are true:

1. At least **5 first-try correct** evidence events on items that target that unit.
2. Evidence from at least **two different exercise types** (for example `script_recognize` and `listen_choice`).
3. Evidence on at least **two different local calendar days** and at least **two lesson sessions**.
4. `mastery_score ≥ 0.80` (start at 0; first-try correct +0.15, correct-after-retry +0.05, incorrect −0.12, clamped 0–1).

If a mastered unit later falls below `0.50` because of repeated mistakes, clear `is_mastered` so IAST returns under words that use it (gentle decay; do not punish a single slip).

Evidence is recorded when grading attempts whose payload tags or target list include that `script_unit` slug (script drills, “find this letter in a word,” and typed-letter items). Ordinary later-unit grammar items may also grant a small amount of evidence when the learner correctly reads a word that contains the unit, but **script-targeted items are the main path**. The backend updates `letter_mastery` inside the attempt transaction.

Implement a shared `segment_aksharas(devanagari) -> [{akshara, unit_slugs, iast}]` helper with unit tests (independent vowels, kā/ki/kī/ku/kṛ, virāma, anusvāra, visarga, conjuncts). Use it on both client and server so show/hide decisions match.

#### Learner-facing UI for mastery

- **Onboarding:** explain in one short screen: “You will see the English sounds under new letters. As you learn each Devanagari letter, that helper fades away. Tap a word whenever you want the sounds back.”
- **Profile or Learn header:** a compact “Letters you can read” grid or count (mastered / learning / new).
- **Settings:** “Always show English sounds” (`always_show_iast`) only. Do not offer a global hide.
- After a lesson that newly masters one or more letters, the celebration may mention it (“You can read क without help”).


### 3.2 Script-learning units (Unit 1–2 and immediately after)

Teach the writing system deliberately before heavy grammar.

**Unit 1 — Vowels (svara) and the feel of the script**

- Independent vowels: अ आ इ ई उ ऊ ऋ ॠ ऌ ए ऐ ओ औ (include ॠ/ऌ as “you will see these; rare” cards, not mastery gates).
- Anusvāra ं, visarga ः, candrabindu ँ (recognition).
- Inherent /a/, and the idea that a consonant letter already contains अ.
- Digit glyphs ०–९ as a short bonus skill (optional, not blocking).
- Recognition, listen-and-choose, listen-and-type (IAST or Devanagari), and tracing/recognition drills.

**Unit 2 — Consonants (vyanjana), beginning mātrās**

- Velar, palatal, retroflex, dental, labial rows (क-row through म), then semivowels य र ल व, sibilants श ष स, and ह.
- Combine with vowel mātrās: का कि की कु कू के कै को कौ कृ, plus virāma ् (क्).
- Simple CV and CVC words: कमल, राम, सीता, गुरु, फल, जल, नर, वन.
- Introduce the leftover / inherent-a pronunciation rule at a basic level.

**Immediate follow-on (Unit 3, content outline required, full items can be Phase 1.1)**

- Common conjuncts: क्ष त्र ज्ञ द्व त्व प्र न्द etc., and a “don’t panic” lesson on conjuncts.
- Final visarga and anusvāra in real words (नमः, अहं, संस्कृतम्).

### 3.3 Grammar progression (course outline beyond seed)

The **authoritative unit list and source-book mapping is §3.0.5**. Keep that roadmap in `course.yaml`. The notes below are linguistic detail for authors writing explanations and later-unit YAML; do not invent a conflicting order.


After script, unlock language units in this pedagogical order. Each unit is 4–8 skills. This outline must appear in `content/courses/sa-en/course.yaml` as a roadmap even if later units are stubs (`status: coming_soon`).

1. **Greetings and polite phrases** — नमस्ते, धन्यवादः, नमस्कारः, भोः, स्वस्ति, simple copular sentences (सः / सा / तत् + अस्ति).
2. **Sounds in words / sandhi preview** — very light: vowel coalescence the learner will *hear* (राम + इति), not Pāṇinian rules yet.
3. **Nouns I: a-stems (masculine/neuter) in nominative and accusative singular/plural** — रामः, रामम्, रामाः, फलम्, फलानि. Direct-object sentences: रामः फलम् खादति.
4. **Pronouns and demonstratives** — अहम्, त्वम्, सः, सा, तत्; एषः, एषा, एतत्.
5. **Verbs I: present tense, first and sixth gaṇa common verbs, 3 persons × 3 numbers (start with 3rd and 1st singular)** — भवति, गच्छति, पठति, खादति, पिबति, वदति, लिखति, स्मरामि.
6. **Nouns II: instrumental, dative, ablative, genitive, locative, vocative (still a-stems)** — with postposition-like use (सह, विना) and simple “of / in / from” sentences.
7. **Adjectives and agreement** — सुन्दर, शुभ, महत् (keep it regular first).
8. **Verbs II: more gaṇas, mid. if needed, past (imperfect or perfect in recognition), future, imperatives.**
9. **ā-stem feminines and ī-stems** — सीता, लता, नदी.
10. **Sandhi basics as a skill** — vowel sandhi, visarga sandhi, a few consonant sandhis, always with before/after examples.
11. **Relatives, questions, negation** — कः, किम्, कुत्र, न, मा.
12. **Everyday topics** — family, food, numbers, time, body, classroom, travel, nature.
13. **Classical / literary track (elective branch or later units)** — short, attributed public-domain or original lines; **select Gita half-lines or well-known public-domain shlokas used as reading practice**, with word-by-word gloss and a short original paraphrase, never a copyrighted translation dump. Example pattern: यदा यदा हि धर्मस्य — recognition, sandhi split, vocabulary, recite-along.
14. **Compounds (samāsa) introduction** and **participle / infinitive** later.

Crown levels 2–5 on grammar skills reuse the same patterns with less scaffolding (IAST still follows per-letter mastery and tap-to-reveal, never a forced global hide; tighter timer optional; mixed declension tables).

### 3.4 Vocabulary sources

- **Everyday:** greetings, family, food, water, home, numbers, colors, nature, school, verbs of motion and speaking.
- **Cultural / civilizational (respectful, accurate):** yoga-adjacent common nouns (योग, गुरु, शान्ति, अहिंसा) with neutral, precise glosses.
- **Classical tasters:** high-frequency words from well-known public-domain verses (धर्म, कर्म, योग, ज्ञान, भक्ति, सत्य, आत्मा as vocabulary items; plus a handful of short reading lessons).
- Every lexeme stores: Devanagari lemma, IAST, English gloss(es), part of speech, gender if relevant, audio key, tags, CEFR-like or internal difficulty, example sentence.

### 3.5 Audio pronunciation

- Every Sanskrit prompt, option, and lexeme should have an audio URL.
- **v1 strategy (implement both, prefer recorded):**
  1. **Pre-recorded clips** stored in Supabase Storage (bucket `audio`) or a CDN, referenced by `audio_key`. Seed a small set of real recordings if available; otherwise generate high-quality TTS at import time and store the files.
  2. **TTS fallback:** a backend or import-time job. Bodhan Indic-Speak is the Sanskrit provider (`BODHAN_API_KEY`, voice Bharati or Aryaman, language `sa`). Google Cloud TTS and Azure Speech are optional and only have Hindi voices. Cache generated MP3s in Storage so lessons never call TTS in the request path for known items.
- Playback: tap-to-replay, auto-play on listen exercises (respect `prefers-reduced-motion` and a user “auto-play audio” setting; default auto-play ON for listen exercises).
- Slow-play (0.75×) button on listen exercises.
- Do not block lesson completion if a single audio file 404s; show a visible “audio unavailable” state and log it.
- **Pronunciation (owner addendum).** Every vowel, consonant, mātrā, anusvāra, visarga, and seeded conjunct, plus every word and sentence, has Play and Slow (0.75×). A letter exercise flagged `introduce` autoplays while that sign is still unseen. The guide on the exercise shows IAST, an English approximation such as “ā as in father”, the articulation point, and the short/long or aspirated/unaspirated contrast. `script_units.audio_url`, `lexemes.audio_url`, and `exercises.audio_url` store the cached clip. `python backend/scripts/pregenerate_audio.py --course sa-en` fills them from Bodhan Indic-Speak (WAV converted to MP3). `--dry-run` estimates character counts and cost at about Rs 6 per 10,000 characters and does not call the API. Retries use exponential backoff. Listen-and-pick (`listen_choice`), listen-and-type (`listen_type`), and minimal-pair drills (क/ख, त/ट, स/श/ष) are part of the seed. Env vars: `TTS_PROVIDER=bodhan`, `BODHAN_API_KEY`, `TTS_LANGUAGE=sa`, `TTS_VOICE` (`Bharati` or `Aryaman`), `TTS_AUDIO_BUCKET`, plus `TTS_API_KEY`, `TTS_AZURE_REGION`, `TTS_SPEAKING_RATE`, and `TTS_SLOW_RATE` for the Hindi-only Google and Azure providers. Bodhan has no speed parameter, so Slow uses client `playbackRate`.

### 3.6 Devanagari input and keyboard

- On “type the Sanskrit” exercises, show:
  - A **virtual Devanagari akshara keyboard** (mobile-first): vowels, consonants, common mātrās, virāma, anusvāra, visarga, backspace. Layout should follow a learner-friendly Indic keyboard (InScript-inspired or a simplified phonetic pad — pick one, document it, keep it consistent).
  - A toggle: “Type in IAST / Latin” which reveals a Latin keyboard and transliterates or accepts IAST.
  - Physical-keyboard support on desktop: detect OS IME input, and also accept IAST typed on a QWERTY keyboard.
- Normalization before grading: Unicode NFC, remove extra spaces, treat ॐ consistently, canonicalize anusvāra vs. class nasal only when the exercise says so (default: do not silently mark class-nasal as anusvāra unless listed as an accepted alternate).
- For English answers: case-insensitive, punctuation-insensitive, accept common synonyms listed on the item.

---

## 4. Exercise types

Implement a typed exercise engine. Each item in content files has `type` and a strict schema. Unknown types must fail the importer, not the client.

Shared fields on every exercise:

```yaml
id: ex_u1_s1_l1_01
type: multiple_choice
skill_id: sk_vowels_independent
lesson_id: ls_vowels_1
prompt_en: "Which letter is 'a' (as in 'along')?"
prompt_sa: null
audio_key: vowel_a
xp: 10
hints:
  - "This is the first independent vowel."
explanation_en: "अ (a) is the inherent vowel and the first svara."
accepted_answers: []          # used by production types below
tags: [script, vowels]
difficulty: 1
```

### 4.1 Multiple choice (`multiple_choice`)

- 3–4 options. Options may be Devanagari, IAST, audio-only, or English.
- One correct `correct_option_id`. Optional `distractor_rationale` for explanations.
- Variants: choose the letter you hear; choose the meaning; choose the correct declined form.

### 4.2 Translate English → Sanskrit (`translate_en_sa`)

- Prompt in English. Learner builds or types Sanskrit.
- `accepted_answers` lists one or more Devanagari strings; `accepted_iast` optional.
- Support word-bank mode (see 4.4) as `input: bank` or free type as `input: type`.

### 4.3 Translate Sanskrit → English (`translate_sa_en`)

- Prompt in Devanagari (audio + IAST under each word according to §3.1 mastery, with tap-to-reveal). Learner types English or picks from a bank.
- `accepted_answers` includes synonyms: `["hello", "greetings", "i bow to you"]` as appropriate (be precise; namaste is not always “hello”).

### 4.4 Word-bank tap-to-build (`word_bank`)

- A shuffled bank of word tiles (Sanskrit or English). Learner taps in order to build the sentence. Tiles return to the bank on tap-to-remove.
- Extra distractor tiles allowed.
- Grade on sequence equality after normalization. Allow listed alternate word orders only when explicitly present in `accepted_sequences`.

### 4.5 Match pairs (`match_pairs`)

- 4–6 pairs (Devanagari ↔ English, or letter ↔ IAST, or letter ↔ audio).
- Learner taps one on each side. Immediate pair feedback. Complete all pairs to pass. First mismatch costs a heart (once per exercise, not per mis-tap after reset — document: one heart max per exercise).

### 4.6 Listen and type (`listen_type`)

- Audio auto-plays. Learner types Devanagari or IAST (per exercise `expected_script: devanagari | iast | either`).
- “Show hint” reveals IAST or first letter at the cost of a reduced XP (not a heart).

### 4.7 Listen and choose (`listen_choice`)

- Audio + multiple written options. Core for script units.

### 4.8 Script recognition (`script_recognize`)

- Large glyph, choose IAST or “which word is this.”
- Optional: highlight a mātrā and ask which vowel it is.

### 4.9 Script tracing (`script_trace`) — MVP may ship a simplified version

- Ideal: SVG stroke paths for each independent vowel and base consonant, learner traces with pointer/touch, scored by closeness.
- **MVP acceptable substitute:** “stroke order reveal” + delayed-trace animation the learner watches, then a recognition or “pick the correct shape” task. If full tracing is deferred, keep the `script_trace` type in the schema and implement the substitute with `mode: reveal_then_recognize`. Implement real tracing in Phase 2.
- Must work on mobile touch.

### 4.10 Fill in the blank (`fill_blank`)

- A sentence with one or two gaps. Bank or typed. Used heavily for case endings and verb endings (रामः _____ गच्छति).

### 4.11 Conjugation / declension table drill (`table_drill`) — Phase 2 ok, schema in v1

- A small grid (e.g. 3 persons singular, or 3 cases). Fill two or three cells per exercise so it stays bite-sized.

### 4.12 Grading rules (server-authoritative)

- The client may optimistic-animate a result, but **the backend grades the attempt**. Never send the correct answer to the client *before* submit for graded items (you may send option text for multiple choice; do not highlight the correct one). For word banks, send the tiles but not the accepted sequence until after submit (or accept that determined learners can inspect payloads — still grade on the server and do not trust a client `correct: true` flag).
- Response to `POST /attempts` includes: `correct`, `xp_awarded`, `hearts_remaining`, `correct_answer_presentation`, `explanation`, `normalization_note` if an alternate form was accepted.
- Timeouts: optional soft timer in later phases; not in MVP except as a display.

### 4.13 Lesson session flow

1. `POST /lessons/{id}/start` → session id, first batch of exercise *stems* (prompts, options/tiles, audio URLs).
2. For each exercise, learner submits `POST /attempts`.
3. Wrong answer: lose 1 heart (if hearts apply), show explanation, then **retry the same item at the end of the lesson** (Duolingo-like) until correct or hearts run out.
4. Hearts = 0 mid-lesson: end session, persist partial progress, offer refill.
5. `POST /lessons/{id}/complete` → totals, bonuses, streak update, unlocks, badges.

A lesson is typically 8–12 exercises. Passing requires completing the queue (eventual correct answers). Perfect bonus if no mistakes.

---

## 5. Extensible multi-language content model

Design every table around this idea: a **course** teaches a **target language** through an **instruction language**. v1 has one course: `target=sa`, `instruction=en`.

Do not name tables `sanskrit_*`. Use generic names.

### 5.1 Conceptual model

```
Language          (sa, en, hi, …)
Course            (sa-en, hi-en, sa-hi, …)
  └── Unit        (ordered, e.g. “Vowels”)
        └── Skill (node on the path, crownable)
              └── Lesson (ordered set of exercises)
                    └── Exercise
Lexeme            (word/lemma in a language)
CourseLexeme      (lexeme in a course with teaching notes)
User + Profile
Enrollment        (user in a course)
SkillProgress, LessonProgress, ReviewCard
Attempt, XpEvent
Streak, Wallet (gems, hearts), Achievement, UserAchievement
League, LeagueMembership, WeeklyScore   — Phase 2 tables may be created now, unused
```

### 5.2 Identifiers

- Public IDs: `ulid` or `uuid` primary keys.
- Stable content slugs: `sa-en`, `unit_vowels`, `sk_independent_vowels`, `lx_namaste`. Importer is upsert-by-slug.

---


## 6. Full Supabase SQL schema

Place this (split into ordered files) under `supabase/migrations/`. Use Postgres 15+. Enable extensions as shown. Auth users live in `auth.users` (Supabase Auth). Application tables in schema `public`.

> Implement the SQL essentially as specified. You may add indexes or generated columns, but do not drop constraints or RLS.

```sql
-- supabase/migrations/20240101000000_extensions.sql
create extension if not exists "pgcrypto";
create extension if not exists "citext";
create extension if not exists "pg_trgm";

-- Updated-at helper
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;
```

```sql
-- supabase/migrations/20240101000010_languages_and_courses.sql

create table public.languages (
  code          text primary key,          -- BCP-47-ish: 'sa', 'en', 'hi'
  name_en       text not null,
  native_name   text not null,
  script        text,                      -- 'Deva', 'Latn', 'Deva,Latn'
  is_target     boolean not null default false,
  is_instruction boolean not null default false,
  created_at    timestamptz not null default now()
);

create table public.courses (
  id                uuid primary key default gen_random_uuid(),
  slug              text not null unique,  -- 'sa-en'
  target_lang       text not null references public.languages(code),
  instruction_lang  text not null references public.languages(code),
  title             text not null,
  description       text,
  is_published      boolean not null default false,
  sort_order        int not null default 0,
  thumbnail_url     text,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  unique (target_lang, instruction_lang)
);

create trigger courses_updated_at
  before update on public.courses
  for each row execute function public.set_updated_at();

create table public.units (
  id           uuid primary key default gen_random_uuid(),
  course_id    uuid not null references public.courses(id) on delete cascade,
  slug         text not null,
  title        text not null,
  description  text,
  sort_order   int not null,
  is_published boolean not null default false,
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now(),
  unique (course_id, slug),
  unique (course_id, sort_order)
);

create trigger units_updated_at
  before update on public.units
  for each row execute function public.set_updated_at();

create table public.skills (
  id             uuid primary key default gen_random_uuid(),
  unit_id        uuid not null references public.units(id) on delete cascade,
  slug           text not null,
  title          text not null,
  description    text,
  sort_order     int not null,
  color          text,                     -- hex token for the node
  icon_key       text,
  max_crown      int not null default 5,
  is_checkpoint  boolean not null default false,
  is_published   boolean not null default false,
  unlock_rule    jsonb not null default '{"type":"previous_skill"}',
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),
  unique (unit_id, slug),
  unique (unit_id, sort_order)
);

create trigger skills_updated_at
  before update on public.skills
  for each row execute function public.set_updated_at();

create table public.lessons (
  id           uuid primary key default gen_random_uuid(),
  skill_id     uuid not null references public.skills(id) on delete cascade,
  slug         text not null,
  title        text not null,
  sort_order   int not null,
  lesson_kind  text not null default 'teach'
               check (lesson_kind in ('teach','practice','review','checkpoint','story')),
  crown_level  int not null default 1,
  heart_mode   text not null default 'standard'
               check (heart_mode in ('standard','infinite')),
  xp_base      int not null default 10,
  xp_perfect   int not null default 5,
  is_published boolean not null default false,
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now(),
  unique (skill_id, slug),
  unique (skill_id, sort_order, crown_level)
);

create trigger lessons_updated_at
  before update on public.lessons
  for each row execute function public.set_updated_at();

create table public.exercises (
  id               uuid primary key default gen_random_uuid(),
  lesson_id        uuid not null references public.lessons(id) on delete cascade,
  slug             text not null,
  sort_order       int not null,
  type             text not null
                   check (type in (
                     'multiple_choice','translate_en_sa','translate_sa_en',
                     'word_bank','match_pairs','listen_type','listen_choice',
                     'script_recognize','script_trace','fill_blank','table_drill'
                   )),
  payload          jsonb not null,         -- type-specific prompt, options, accepted answers
  xp               int not null default 10,
  difficulty       int not null default 1 check (difficulty between 1 and 5),
  tags             text[] not null default '{}',
  is_published     boolean not null default true,
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),
  unique (lesson_id, slug),
  unique (lesson_id, sort_order)
);

create trigger exercises_updated_at
  before update on public.exercises
  for each row execute function public.set_updated_at();

create index exercises_lesson_idx on public.exercises(lesson_id, sort_order);
create index exercises_type_idx on public.exercises(type);
```

```sql
-- supabase/migrations/20240101000020_lexemes.sql

create table public.lexemes (
  id              uuid primary key default gen_random_uuid(),
  language_code   text not null references public.languages(code),
  slug            text not null,
  lemma           text not null,           -- native script (Devanagari for sa)
  lemma_latin     text,                    -- IAST or romanization
  phonetic        text,
  pos             text,                    -- noun, verb, adj, particle, letter, phrase
  gender          text check (gender in ('m','f','n','none') or gender is null),
  audio_key       text,
  tags            text[] not null default '{}',
  frequency_rank  int,
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now(),
  unique (language_code, slug)
);

create trigger lexemes_updated_at
  before update on public.lexemes
  for each row execute function public.set_updated_at();

create table public.lexeme_senses (
  id              uuid primary key default gen_random_uuid(),
  lexeme_id       uuid not null references public.lexemes(id) on delete cascade,
  instruction_lang text not null references public.languages(code),
  gloss           text not null,
  definition      text,
  notes           text,
  examples        jsonb not null default '[]',
  sort_order      int not null default 0
);

create index lexeme_senses_lexeme_idx on public.lexeme_senses(lexeme_id);

create table public.course_lexemes (
  course_id     uuid not null references public.courses(id) on delete cascade,
  lexeme_id     uuid not null references public.lexemes(id) on delete cascade,
  introduced_in_skill_id uuid references public.skills(id),
  primary key (course_id, lexeme_id)
);

create table public.media_assets (
  id            uuid primary key default gen_random_uuid(),
  audio_key     text not null unique,
  bucket        text not null default 'audio',
  path          text not null,
  duration_ms   int,
  license       text,
  source        text,                      -- 'recorded' | 'tts:bodhan:Bharati' | 'tts:google' | etc.
  created_at    timestamptz not null default now()
);

-- Script units (letters, matras, marks, conjuncts) and per-learner mastery.
-- Used to fade IAST word-by-word once every letter in a word is mastered (§3.1).
create table public.script_units (
  id                uuid primary key default gen_random_uuid(),
  language_code     text not null references public.languages(code),
  slug              text not null,           -- 'vowel-a', 'cons-ka', 'matra-ii', 'mark-visarga', 'conj-ksha'
  glyph             text not null,
  iast              text not null,
  kind              text not null
                    check (kind in ('vowel','consonant','matra','mark','conjunct','digit')),
  sort_order        int not null,
  is_mastery_gate   boolean not null default true,  -- false for rare ॠ ऌ
  created_at        timestamptz not null default now(),
  unique (language_code, slug)
);

create table public.letter_mastery (
  user_id                 uuid not null references public.profiles(id) on delete cascade,
  script_unit_id          uuid not null references public.script_units(id) on delete cascade,
  seen_count              int not null default 0,
  correct_count           int not null default 0,
  first_try_correct_count int not null default 0,
  incorrect_count         int not null default 0,
  distinct_types          text[] not null default '{}',
  distinct_session_days   int not null default 0,
  last_session_date       date,
  mastery_score           numeric(4,3) not null default 0
                          check (mastery_score >= 0 and mastery_score <= 1),
  is_mastered             boolean not null default false,
  mastered_at             timestamptz,
  last_evidence_at        timestamptz,
  updated_at              timestamptz not null default now(),
  primary key (user_id, script_unit_id)
);

create index letter_mastery_user_idx on public.letter_mastery(user_id, is_mastered);
```


```sql
-- supabase/migrations/20240101000030_profiles_and_progress.sql

create table public.profiles (
  id              uuid primary key references auth.users(id) on delete cascade,
  username        citext unique,
  display_name    text,
  avatar_url      text,
  locale          text not null default 'en',
  timezone        text not null default 'America/Chicago',
  always_show_iast boolean not null default false,  -- a11y: force IAST on all words; no global hide
  autoplay_audio  boolean not null default true,
  daily_goal_xp   int not null default 20 check (daily_goal_xp in (10,20,30,50)),
  role            text not null default 'learner' check (role in ('learner','admin','author')),
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now()
);

create trigger profiles_updated_at
  before update on public.profiles
  for each row execute function public.set_updated_at();

-- Create wallets and streaks BEFORE installing the signup trigger (see note at end of this section).

create table public.enrollments (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references public.profiles(id) on delete cascade,
  course_id    uuid not null references public.courses(id) on delete cascade,
  is_active    boolean not null default true,
  started_at   timestamptz not null default now(),
  unique (user_id, course_id)
);

create table public.wallets (
  user_id          uuid primary key references public.profiles(id) on delete cascade,
  gems             int not null default 0 check (gems >= 0),
  hearts           int not null default 5 check (hearts between 0 and 5),
  hearts_max       int not null default 5,
  hearts_updated_at timestamptz not null default now(),
  streak_freezes   int not null default 0 check (streak_freezes between 0 and 2),
  updated_at       timestamptz not null default now()
);

create table public.streaks (
  user_id            uuid primary key references public.profiles(id) on delete cascade,
  current_count      int not null default 0,
  longest_count      int not null default 0,
  last_goal_date     date,                 -- last local date the daily goal was met
  last_timezone      text,
  updated_at         timestamptz not null default now()
);

-- Auto-create a profile, wallet, and streak on signup. Must be installed AFTER wallets/streaks exist.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, display_name, username)
  values (
    new.id,
    coalesce(new.raw_user_meta_data->>'display_name', split_part(new.email, '@', 1)),
    null
  );
  insert into public.wallets (user_id) values (new.id);
  insert into public.streaks (user_id) values (new.id);
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

create table public.xp_events (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references public.profiles(id) on delete cascade,
  course_id    uuid references public.courses(id),
  amount       int not null,
  reason       text not null,              -- exercise, lesson_bonus, perfect, daily_goal, achievement, refund
  source_id    uuid,
  created_at   timestamptz not null default now()
);

create index xp_events_user_created_idx on public.xp_events(user_id, created_at desc);
create index xp_events_user_day_idx on public.xp_events(user_id, created_at);

create table public.skill_progress (
  user_id        uuid not null references public.profiles(id) on delete cascade,
  skill_id       uuid not null references public.skills(id) on delete cascade,
  crown_level    int not null default 0,
  completed_lessons int not null default 0,
  unlocked_at    timestamptz,
  last_practiced_at timestamptz,
  primary key (user_id, skill_id)
);

create table public.lesson_progress (
  user_id        uuid not null references public.profiles(id) on delete cascade,
  lesson_id      uuid not null references public.lessons(id) on delete cascade,
  status         text not null default 'not_started'
                 check (status in ('not_started','in_progress','completed')),
  high_score     int,
  mistake_count  int not null default 0,
  completed_at   timestamptz,
  updated_at     timestamptz not null default now(),
  primary key (user_id, lesson_id)
);

create table public.lesson_sessions (
  id             uuid primary key default gen_random_uuid(),
  user_id        uuid not null references public.profiles(id) on delete cascade,
  lesson_id      uuid not null references public.lessons(id),
  started_at     timestamptz not null default now(),
  completed_at   timestamptz,
  hearts_start   int,
  hearts_end     int,
  xp_earned      int not null default 0,
  mistake_count  int not null default 0,
  status         text not null default 'active'
                 check (status in ('active','completed','abandoned','out_of_hearts'))
);

create table public.attempts (
  id             uuid primary key default gen_random_uuid(),
  session_id     uuid not null references public.lesson_sessions(id) on delete cascade,
  user_id        uuid not null references public.profiles(id) on delete cascade,
  exercise_id    uuid not null references public.exercises(id),
  submitted      jsonb not null,
  is_correct     boolean not null,
  xp_awarded     int not null default 0,
  created_at     timestamptz not null default now()
);

create index attempts_session_idx on public.attempts(session_id, created_at);
```

```sql
-- supabase/migrations/20240101000040_srs_achievements_leagues.sql

create table public.review_cards (
  id               uuid primary key default gen_random_uuid(),
  user_id          uuid not null references public.profiles(id) on delete cascade,
  lexeme_id        uuid references public.lexemes(id) on delete cascade,
  exercise_id      uuid references public.exercises(id) on delete set null,
  course_id        uuid not null references public.courses(id) on delete cascade,
  easiness         numeric(4,2) not null default 2.50,
  interval_days    numeric(8,2) not null default 0,
  repetitions      int not null default 0,
  due_at           timestamptz not null default now(),
  last_reviewed_at timestamptz,
  last_grade       int,
  unique (user_id, course_id, lexeme_id)
);

create index review_cards_due_idx on public.review_cards(user_id, due_at);

create table public.achievements (
  id            uuid primary key default gen_random_uuid(),
  slug          text not null unique,
  title         text not null,
  description   text not null,
  icon_key      text,
  xp_reward     int not null default 0,
  gem_reward    int not null default 0,
  rule          jsonb not null            -- interpreted by backend, e.g. {"type":"streak","days":7}
);

create table public.user_achievements (
  user_id         uuid not null references public.profiles(id) on delete cascade,
  achievement_id  uuid not null references public.achievements(id) on delete cascade,
  unlocked_at     timestamptz not null default now(),
  primary key (user_id, achievement_id)
);

create table public.leagues (
  id            uuid primary key default gen_random_uuid(),
  slug          text not null unique,
  title         text not null,
  sort_order    int not null,
  min_xp        int not null default 0
);

create table public.league_weeks (
  id            uuid primary key default gen_random_uuid(),
  starts_at     timestamptz not null,
  ends_at       timestamptz not null,
  unique (starts_at)
);

create table public.league_groups (
  id            uuid primary key default gen_random_uuid(),
  league_id     uuid not null references public.leagues(id),
  week_id       uuid not null references public.league_weeks(id),
  group_no      int not null
);

create table public.league_memberships (
  group_id      uuid not null references public.league_groups(id) on delete cascade,
  user_id       uuid not null references public.profiles(id) on delete cascade,
  weekly_xp     int not null default 0,
  primary key (group_id, user_id)
);

create index league_memberships_xp_idx on public.league_memberships(group_id, weekly_xp desc);

create table public.friendships (
  user_id       uuid not null references public.profiles(id) on delete cascade,
  friend_id     uuid not null references public.profiles(id) on delete cascade,
  status        text not null check (status in ('pending','accepted')),
  created_at    timestamptz not null default now(),
  primary key (user_id, friend_id),
  check (user_id <> friend_id)
);

create table public.admin_audit_log (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references public.profiles(id),
  action        text not null,
  entity_type   text not null,
  entity_id     uuid,
  before        jsonb,
  after         jsonb,
  created_at    timestamptz not null default now()
);
```

```sql
-- supabase/migrations/20240101000050_helpers_and_views.sql

-- Hearts regenerate: 1 heart per 30 minutes, cap at hearts_max.
-- The backend should also enforce this; a SQL helper keeps logic consistent.

create or replace function public.regenerate_hearts(p_user uuid)
returns public.wallets
language plpgsql
security definer
set search_path = public
as $$
declare
  w public.wallets;
  gained int;
begin
  select * into w from public.wallets where user_id = p_user for update;
  if w.hearts < w.hearts_max then
    gained := floor(extract(epoch from (now() - w.hearts_updated_at)) / 1800);
    if gained > 0 then
      w.hearts := least(w.hearts_max, w.hearts + gained);
      w.hearts_updated_at := w.hearts_updated_at + (gained * interval '30 minutes');
      update public.wallets
        set hearts = w.hearts,
            hearts_updated_at = w.hearts_updated_at,
            updated_at = now()
        where user_id = p_user;
    end if;
  end if;
  select * into w from public.wallets where user_id = p_user;
  return w;
end;
$$;

create or replace function public.xp_on_local_date(p_user uuid, p_date date, p_tz text)
returns int
language sql
stable
as $$
  select coalesce(sum(amount), 0)::int
  from public.xp_events
  where user_id = p_user
    and (created_at at time zone p_tz)::date = p_date;
$$;

create or replace view public.leaderboard_weekly as
select
  p.id as user_id,
  p.username,
  p.display_name,
  p.avatar_url,
  coalesce(sum(e.amount), 0)::int as weekly_xp
from public.profiles p
left join public.xp_events e
  on e.user_id = p.id
 and e.created_at >= date_trunc('week', now() at time zone 'utc')
group by p.id, p.username, p.display_name, p.avatar_url;
```

**Migration order note:** `handle_new_user` inserts into `wallets` and `streaks`, so those tables must exist before the trigger is installed (the SQL above already does this). Do not ship a migration that fails on insert.

### 6.1 Exercise payload JSON shapes (enforce in importer + Pydantic)

```json
// multiple_choice
{
  "prompt": {"en": "Choose the letter 'ka'", "sa": null},
  "audio_key": "cons_ka",
  "options": [
    {"id": "a", "label": "क", "label_iast": "ka"},
    {"id": "b", "label": "ख", "label_iast": "kha"}
  ],
  "correct_option_id": "a",
  "explanation": {"en": "क is ka, the first consonant of the velar row."}
}

// word_bank
{
  "prompt": {"en": "Build: 'Rāma goes'", "sa": null},
  "tiles": ["रामः", "गच्छति", "फलम्", "पिबति"],
  "accepted_sequences": [["रामः", "गच्छति"]],
  "explanation": {"en": "रामः is nominative singular; गच्छति is 3rd singular present."}
}

// translate_en_sa / translate_sa_en / listen_type / fill_blank
{
  "prompt": {"en": "Thank you", "sa": null},
  "audio_key": "phrase_dhanyavadah",
  "input": "type",
  "expected_script": "either",
  "accepted_answers": ["धन्यवादः", "धन्यवाद"],
  "accepted_iast": ["dhanyavādaḥ", "dhanyavadah", "dhanyavāda"],
  "blank_sentence_sa": null,
  "explanation": {"en": "धन्यवादः (dhanyavādaḥ) is a polite 'thank you'."}
}

// match_pairs
{
  "pairs": [
    {"left": "अ", "left_iast": "a", "right": "a as in along", "audio_key": "vowel_a"},
    {"left": "आ", "left_iast": "ā", "right": "ā as in father", "audio_key": "vowel_aa"}
  ]
}

// script_trace
{
  "glyph": "अ",
  "iast": "a",
  "mode": "reveal_then_recognize",
  "svg_key": "glyph_a",
  "options": [{"id": "a", "label": "अ"}, {"id": "b", "label": "आ"}],
  "correct_option_id": "a"
}
```

Store **accepted answers only in `payload`**, which the backend may read. When returning an exercise to the client at session start, the API must **strip** `correct_option_id`, `accepted_answers`, `accepted_iast`, `accepted_sequences`, and any `explanation` until after the attempt is graded. Centralize this in a `to_client_stem(payload, type)` helper with unit tests.

---


## 7. Row Level Security (RLS)

Enable RLS on every public table. No table may be left with RLS off in production.

```sql
-- supabase/migrations/20240101000060_rls.sql

alter table public.languages enable row level security;
alter table public.courses enable row level security;
alter table public.units enable row level security;
alter table public.skills enable row level security;
alter table public.lessons enable row level security;
alter table public.exercises enable row level security;
alter table public.lexemes enable row level security;
alter table public.lexeme_senses enable row level security;
alter table public.course_lexemes enable row level security;
alter table public.media_assets enable row level security;
alter table public.script_units enable row level security;
alter table public.letter_mastery enable row level security;
alter table public.profiles enable row level security;
alter table public.enrollments enable row level security;
alter table public.wallets enable row level security;
alter table public.streaks enable row level security;
alter table public.xp_events enable row level security;
alter table public.skill_progress enable row level security;
alter table public.lesson_progress enable row level security;
alter table public.lesson_sessions enable row level security;
alter table public.attempts enable row level security;
alter table public.review_cards enable row level security;
alter table public.achievements enable row level security;
alter table public.user_achievements enable row level security;
alter table public.leagues enable row level security;
alter table public.league_weeks enable row level security;
alter table public.league_groups enable row level security;
alter table public.league_memberships enable row level security;
alter table public.friendships enable row level security;
alter table public.admin_audit_log enable row level security;

create or replace function public.is_admin()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1 from public.profiles p
    where p.id = auth.uid() and p.role in ('admin','author')
  );
$$;

create policy "languages readable" on public.languages for select using (true);

create policy "courses read published" on public.courses
  for select using (is_published or public.is_admin());
create policy "courses admin write" on public.courses
  for all using (public.is_admin()) with check (public.is_admin());

create policy "units read published" on public.units
  for select using (
    public.is_admin()
    or exists (select 1 from public.courses c where c.id = course_id and c.is_published)
  );
create policy "units admin write" on public.units
  for all using (public.is_admin()) with check (public.is_admin());

create policy "skills read via course" on public.skills
  for select using (
    public.is_admin()
    or exists (
      select 1 from public.units u
      join public.courses c on c.id = u.course_id
      where u.id = skills.unit_id and c.is_published
    )
  );
create policy "skills admin write" on public.skills
  for all using (public.is_admin()) with check (public.is_admin());

create policy "lessons read via course" on public.lessons
  for select using (
    public.is_admin()
    or exists (
      select 1 from public.skills s
      join public.units u on u.id = s.unit_id
      join public.courses c on c.id = u.course_id
      where s.id = lessons.skill_id and c.is_published
    )
  );
create policy "lessons admin write" on public.lessons
  for all using (public.is_admin()) with check (public.is_admin());

-- Learners must not select raw exercises.payload (it contains answers).
-- Preferred: no direct select for learners; FastAPI reads with the service role
-- and returns stripped stems.

create policy "exercises admin read write" on public.exercises
  for all using (public.is_admin()) with check (public.is_admin());
-- No learner SELECT on public.exercises.

create policy "script_units read" on public.script_units for select using (true);
create policy "script_units admin write" on public.script_units
  for all using (public.is_admin()) with check (public.is_admin());

create policy "letter_mastery own select" on public.letter_mastery
  for select using (auth.uid() = user_id or public.is_admin());
-- Mastery writes go through FastAPI (service role) so clients cannot mark letters mastered.

create policy "lexemes read" on public.lexemes for select using (true);
create policy "lexemes admin write" on public.lexemes
  for all using (public.is_admin()) with check (public.is_admin());

create policy "senses read" on public.lexeme_senses for select using (true);
create policy "senses admin write" on public.lexeme_senses
  for all using (public.is_admin()) with check (public.is_admin());

create policy "course_lexemes read" on public.course_lexemes for select using (true);
create policy "course_lexemes admin write" on public.course_lexemes
  for all using (public.is_admin()) with check (public.is_admin());

create policy "media read" on public.media_assets for select using (true);
create policy "media admin write" on public.media_assets
  for all using (public.is_admin()) with check (public.is_admin());

create policy "achievements read" on public.achievements for select using (true);
create policy "achievements admin write" on public.achievements
  for all using (public.is_admin()) with check (public.is_admin());

create policy "profiles read own or public subset" on public.profiles
  for select using (true);  -- usernames needed for leaderboards; never expose email here
create policy "profiles update own" on public.profiles
  for update using (auth.uid() = id)
  with check (
    auth.uid() = id
    and role = (select p.role from public.profiles p where p.id = auth.uid())
  );
create policy "profiles no direct insert" on public.profiles
  for insert with check (false);

create policy "enrollments own read" on public.enrollments
  for select using (auth.uid() = user_id or public.is_admin());
create policy "enrollments own insert" on public.enrollments
  for insert with check (auth.uid() = user_id);
create policy "enrollments own update" on public.enrollments
  for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "wallets own select" on public.wallets
  for select using (auth.uid() = user_id or public.is_admin());
-- Wallet mutations go through FastAPI (service role) so hearts/gems cannot be client-spoofed.

create policy "streaks own select" on public.streaks
  for select using (auth.uid() = user_id or public.is_admin());

create policy "xp own select" on public.xp_events
  for select using (auth.uid() = user_id or public.is_admin());

create policy "skill progress own" on public.skill_progress
  for select using (auth.uid() = user_id or public.is_admin());

create policy "lesson progress own" on public.lesson_progress
  for select using (auth.uid() = user_id or public.is_admin());

create policy "sessions own" on public.lesson_sessions
  for select using (auth.uid() = user_id or public.is_admin());

create policy "attempts own" on public.attempts
  for select using (auth.uid() = user_id or public.is_admin());

create policy "review own all read" on public.review_cards
  for select using (auth.uid() = user_id or public.is_admin());

create policy "user achievements own" on public.user_achievements
  for select using (auth.uid() = user_id or public.is_admin());

create policy "leagues read" on public.leagues for select using (true);
create policy "league weeks read" on public.league_weeks for select using (true);
create policy "league groups read" on public.league_groups for select using (true);
create policy "league memberships read" on public.league_memberships
  for select using (true);

create policy "friendships participants" on public.friendships
  for select using (auth.uid() = user_id or auth.uid() = friend_id);
create policy "friendships insert own" on public.friendships
  for insert with check (auth.uid() = user_id);
create policy "friendships update participant" on public.friendships
  for update using (auth.uid() = user_id or auth.uid() = friend_id);

create policy "audit admin read" on public.admin_audit_log
  for select using (public.is_admin());
```

**Service role:** the FastAPI backend uses `SUPABASE_SERVICE_ROLE_KEY` only on the server for grading, wallet updates, streak updates, session creation, review-card scheduling, and content admin. This key must never ship to the frontend or appear in Vite `VITE_` variables.

**Storage:** bucket `audio` public-read (or signed URLs). Bucket `avatars` is user-write to `avatars/{user_id}/**` only. Add Storage RLS accordingly.

**Auth:** enable **Email + password and Google** — both are required for v1. Confirm email in production; allow auto-confirm in development. Follow the Google OAuth steps in §14.2 / `SUPABASE_SETUP.md`.

---


## 8. Seed content — first two units

Provide YAML under `content/courses/sa-en/` and a SQL or importer seed so a fresh environment can be demoed end-to-end. Seed items must be **original**, inspired by Books A–C as in §3.0, not copied pages.

### 8.1 Course file (`content/courses/sa-en/course.yaml`)

```yaml
slug: sa-en
target_lang: sa
instruction_lang: en
title: Sanskrit
description: >
  Learn to read, write, and understand Sanskrit through English.
  Start with the Devanagari letters, then everyday words, first sentences,
  and step up to richer grammar — short lessons, every day.
is_published: true
sort_order: 1
# No credits/source fields — all content is original (see Decisions and §3.0.6).
roadmap:
  # Full unit list from §3.0.5 — Units 1–2 playable; later units may be coming_soon
  - slug: unit-script-vowels
    title: The vowels
  - slug: unit-script-consonants
    title: The consonants and first words
  - slug: unit-conjuncts-and-sounds
    title: Conjuncts, syllables, and digits
    status: coming_soon
  - slug: unit-names-greetings
    title: Names and greetings
    status: coming_soon
  - slug: unit-this-and-that
    title: This and that
    status: coming_soon
  - slug: unit-things-around-us
    title: Things around us
    status: coming_soon
  - slug: unit-doing-words
    title: Doing words
    status: coming_soon
  # …continue through unit 24 as in §3.0.5
```

### 8.2 Unit 1 — Vowels (must be fully playable)

Pedagogy: Book B tracing order + Book C short vs long vowels, semivowels as later, compound vowels, anusvāra/visarga. Keep it playful: listen, match, trace, then “spot अ in a word you will soon read.”

Skills (suggested):

1. **Independent vowels I** — अ आ इ ई
2. **Independent vowels II** — उ ऊ ए ऐ ओ औ
3. **The ṛ vowel and marks** — ऋ (plus ं ः as recognition; ॠ/ऌ as “rare, you will see these”)
4. **Vowel signs (mātrā) preview** — का कि की as a teaser (full mātrās in Unit 2)
5. **Checkpoint: Vowels** — mixed review

Each skill: 3–4 short lessons. Each lesson: 8–10 exercises mixing `script_recognize`, `listen_choice`, `listen_type` (IAST accepted), `match_pairs`, `multiple_choice`, one `script_trace` (reveal_then_recognize is OK in MVP), and at least one **tiny conversation or greeting** item (listen or match a short traditional line such as a namaste exchange or “this is Rāma,” with Devanagari + IAST, highlighting a letter just taught).

Minimum viable seed counts:

- All 13+ independent vowels represented.
- At least **40 exercises** across Unit 1, including **at least 4 tiny-conversation items** spread across the unit (not bunched only at the end).
- Audio keys declared for every vowel (TTS is acceptable at import time).
- At least two “find this letter in a real word” items (e.g. अ in अस्ति, आ in राम once the word is shown as a preview, not as a reading test).
- Seed the `script_units` catalog for all Unit 1–2 letters, mātrās, and marks so mastery tracking works from the first lesson.

Example lesson sketch (expand in actual YAML; this item is original):

```yaml
# content/courses/sa-en/units/01-script-vowels.yaml
slug: unit-script-vowels
title: The vowels
description: Meet the Sanskrit svaras — the independent vowels — and learn to hear and read them in Devanagari.
sort_order: 1
is_published: true
skills:
  - slug: sk-vowels-i
    title: अ आ इ ई
    sort_order: 1
    color: "#2B8A6E"
    icon_key: vowel_group_1
    heart_mode_lessons: infinite
    lessons:
      - slug: ls-vowels-i-1
        title: Four vowels
        sort_order: 1
        lesson_kind: teach
        heart_mode: infinite
        exercises:
          - slug: ex-1
            type: script_recognize
            payload:
              prompt: {en: "This is the letter a, the first vowel."}
              glyph: "अ"
              iast: "a"
              options:
                - {id: "a", label: "a", sub: "अ"}
                - {id: "b", label: "ā", sub: "आ"}
                - {id: "c", label: "i", sub: "इ"}
              correct_option_id: "a"
              explanation: {en: "अ (a) is a short vowel, close to the 'a' in 'along'."}
          # …more items, including match_pairs and listen_choice
```

### 8.3 Unit 2 — Consonants and first words (must be fully playable)

Skills (suggested):

1. **Ka-row** — क ख ग घ ङ (ङ can be recognition-only)
2. **Ca-row** — च छ ज झ ञ
3. **Ṭa-row** — ट ठ ड ढ ण (explain retroflex simply: “the tongue curls back”)
4. **Ta-row** — त थ द ध न
5. **Pa-row** — प फ ब भ म
6. **Semivowels and sibilants** — य र ल व श ष स ह
7. **Mātrās on ka** — का कि की कु कू के कै को कौ क् कृ
8. **First words** — राम, सीता, कमल, गुरु, फल, जल, नर, वन, गृहम्, पुस्तकम्, अस्ति
9. **Your first sentences** — continue the tiny conversations with original two-to-four-word traditional lines that preview Unit 4–6: *रामः अस्ति।*, *तत् पुस्तकम्।*, *मम नाम …।* (learner types or banks their own name in IAST or Devanagari). Infinite hearts still OK.
10. **Checkpoint: Consonants**

Minimum viable seed counts:

- All 33+ consonants introduced.
- At least **70 exercises** across Unit 2.
- At least **16 lexemes** for first words, with English glosses and audio keys, including the list in §8.4.
- A mix of recognition, listening, match, word_bank or fill_blank, and at least one first-sentence exercise.

### 8.4 Lexemes seed (`content/courses/sa-en/lexemes.yaml`)

Include at least: letters अ आ इ ई उ ऊ ए ओ क च ट त प as `pos: letter`, and these words (ordinary vocabulary; glosses must be original short English):

राम, सीता, कमल, गुरु, फल / फलम्, जल / जलम्, नर, वन, गृहम्, पुस्तकम्, नमस्ते, धन्यवादः, अस्ति, नास्ति, गच्छति, पठति, अहम्, भवान्, अत्र, तत्र.

Full Devanagari, IAST, POS, and gender where relevant are required.

### 8.5 Achievements seed

Seed at least:

| slug | rule |
|---|---|
| first-lesson | complete 1 lesson |
| first-sentence | complete the Unit 2 “first sentences” skill |
| script-starter | complete Unit 1 |
| script-adept | complete Unit 2 |
| streak-3 | 3-day streak |
| streak-7 | 7-day streak |
| xp-100 | lifetime 100 XP |
| words-10 | 10 lexemes with review_cards repetitions ≥ 1 |
| perfect-lesson | one lesson with zero mistakes |
| letters-10 | master 10 script units (IAST fades under words that use only those letters) |
| script-reader | master all mastery-gate vowels and consonants of Units 1–2 |

### 8.6 Languages seed

```sql
insert into public.languages (code, name_en, native_name, script, is_target, is_instruction)
values
  ('sa', 'Sanskrit', 'संस्कृतम्', 'Deva', true, false),
  ('en', 'English', 'English', 'Latn', false, true),
  ('hi', 'Hindi', 'हिन्दी', 'Deva', true, true);  -- present for future courses; no Hindi course published
```

---


## 9. Backend (FastAPI) architecture and API

### 9.1 App structure and cross-cutting concerns

- `app/main.py`: FastAPI app, CORS (allow the Vercel origin(s) and `http://localhost:5173`), request ID logging, health routes.
- `app/core/config.py`: `pydantic-settings` from env (see §15).
- `app/core/security.py`: verify Supabase JWTs (JWKS or official JWT secret). Extract `sub` as user id. Reject missing/invalid tokens with 401. Attach profile + role.
- Admin routes require `role in ('admin','author')`.
- `app/core/errors.py`: consistent `{"detail": "...", "code": "..."}` errors.
- Timeouts and connection pooling to Postgres / Supabase.
- Do not implement lesson grading only in SQL if Python is clearer; keep it transactional (`start` / `attempt` / `complete` must not double-award XP on retry).

**Auth flow**

1. Frontend signs up / logs in with `@supabase/supabase-js` against the Supabase project (email/password + optional OAuth).
2. Frontend sends `Authorization: Bearer <access_token>` to FastAPI on every API call.
3. FastAPI validates the JWT (audience, expiry, signature) and uses the user id. For wallet and grading writes it uses the service role client.
4. Do not roll a custom password table.

### 9.2 Endpoints

All JSON. Version prefix: `/api/v1`.

**Health & meta**

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | no | Liveness. `{status, git_sha, time}` |
| GET | `/ready` | no | Checks DB connectivity. |

**Current user**

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/v1/me` | yes | Profile, wallet (after heart regen), streak, daily XP, daily goal, `always_show_iast`, script-mastery summary (counts mastered / learning / new). |
| PATCH | `/api/v1/me` | yes | display_name, username, timezone, always_show_iast, autoplay_audio, daily_goal_xp, locale, avatar. Validate username unique, no role change. |
| GET | `/api/v1/script-mastery` | yes | Full per-letter mastery map `{slug, glyph, iast, kind, is_mastered, mastery_score}` for the renderer. |
| POST | `/api/v1/me/enroll` | yes | `{course_slug}` enrolls and unlocks the first skill. |

**Catalog**

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/v1/courses` | optional | Published courses. |
| GET | `/api/v1/courses/{slug}` | optional | Course + units + skills (path). If authed, include per-skill crown, unlock, and review-due counts. |
| GET | `/api/v1/skills/{id}` | yes | Skill detail + lessons + user progress. |

**Lessons & grading**

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/v1/lessons/{id}/start` | yes | Create `lesson_sessions`. Check hearts (unless infinite). Check unlock. Return session_id + stripped exercise stems in order. |
| POST | `/api/v1/attempts` | yes | `{session_id, exercise_id, submitted}`. Grade, award per-item XP (once per exercise on first correct), decrement heart on first wrong of that exercise in this session, **update letter_mastery** for targeted script units (§3.1), return feedback (and any newly mastered letters). Idempotency key optional but recommended. |
| POST | `/api/v1/lessons/{id}/complete` | yes | `{session_id}`. Validate all items eventually correct (or out_of_hearts). Award lesson/perfect bonuses, update lesson_progress + skill crowns, unlocks, streak + daily goal, review cards, achievements, gems. Return celebration payload. |
| POST | `/api/v1/sessions/{id}/abandon` | yes | Mark abandoned. |

**Progress, XP, streaks, wallet**

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/v1/progress` | yes | Course path state, lifetime XP, week XP. |
| GET | `/api/v1/xp/summary` | yes | Today (in user TZ), week, lifetime. |
| POST | `/api/v1/wallet/refill-hearts` | yes | Spend a documented gem cost (e.g. 10 gems) to refill hearts to max. |
| POST | `/api/v1/wallet/buy-streak-freeze` | yes | Spend gems (e.g. 10) if `streak_freezes < 2`. |
| GET | `/api/v1/streaks` | yes | current, longest, last_goal_date, freeze count, whether today is complete. |

Streak algorithm (implement exactly, with tests around midnight and TZ changes):

1. Convert “now” to the learner’s `profiles.timezone`.
2. `today` = that local date. Daily goal met if `xp_on_local_date(user, today, tz) >= daily_goal_xp`.
3. When a completion causes the goal to be newly met: if `last_goal_date == today` do nothing; if `last_goal_date == today - 1 day`, increment `current_count`; if `last_goal_date` is null, set to 1; if the gap is 1 missed day and `streak_freezes >= 1`, consume one freeze, treat as consecutive, increment; otherwise reset to 1.
4. Update `longest_count`. A first-request-of-the-day check can detect a broken streak when the user opens the app after missing a day without a freeze (set current_count = 0 if last_goal_date < today-1 and no applicable freeze).
5. Never trust a client-supplied “I practiced today” flag.

**SRS review**

Use a SM-2 variant:

- Grade: 0 again / 1 hard / 2 good / 3 easy, mapped from lesson accuracy (wrong then right → hard; first-try correct → good; hint used → hard) or explicit review-screen buttons.
- On create (first encounter of a lexeme in a completed lesson): `due_at = now() + 4 hours` then 1 day (document and test this).
- Update easiness, interval, repetitions per SM-2; `due_at = now() + interval`.
- Wrong in review: reset repetitions, short interval (10 min or 1 day min).

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/v1/review/queue` | yes | `?course_slug=&limit=15` due cards as stripped exercise stems (generate from lexeme + templates if no stored exercise). |
| POST | `/api/v1/review/start` | yes | Session of kind review. |
| POST | `/api/v1/review/grade` | yes | `{card_id, grade or submitted}` update scheduling; award modest XP (e.g. 5). |

**Leaderboard**

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/v1/leaderboard` | yes | Query: `scope=weekly|friends|league`, `course_slug?`. Return ranked rows `{rank, user_id, display_name, username, avatar_url, xp}` and the caller’s row even if outside the top 50. |

**Admin content CRUD** (author/admin JWT)

| Method | Path | Purpose |
|---|---|---|
| GET/POST | `/api/v1/admin/courses` | List all (incl. unpublished), create. |
| GET/PATCH | `/api/v1/admin/courses/{id}` | Update metadata, publish flag. |
| POST | `/api/v1/admin/units` | Create. |
| PATCH/DELETE | `/api/v1/admin/units/{id}` | Update / soft or hard delete if unused. |
| POST/PATCH/DELETE | `/api/v1/admin/skills/{id?}` | Same. |
| POST/PATCH/DELETE | `/api/v1/admin/lessons/{id?}` | Same. |
| POST/PATCH/DELETE | `/api/v1/admin/exercises/{id?}` | Validate payload schema by type. |
| POST/PATCH/DELETE | `/api/v1/admin/lexemes/{id?}` | Lexemes + senses. |
| POST | `/api/v1/admin/import` | Multipart or repo-path import of a course directory (protected). Dry-run flag. |
| POST | `/api/v1/admin/audio/tts` | Generate+store TTS for missing audio_keys (admin). |

Return 422 with field errors on invalid payloads. All admin writes are audited in `admin_audit_log`.

### 9.3 XP and gem economy (v1 numbers)

| Event | XP | Gems |
|---|---:|---:|
| Correct exercise | item `xp` (default 10) | 0 |
| Lesson complete bonus | 5 | 1 |
| Perfect lesson | +5 | +1 |
| Daily goal reached | 0 extra XP (the goal is the XP itself) | 2 |
| Achievement | per row | per row |
| Review item correct | 5 | 0 |

Heart refill: 10 gems. Streak freeze: 10 gems. Starting gems: 0. Starting hearts: 5. Regen 1 per 30 minutes.

---

## 10. Frontend architecture

### 10.1 Stack and patterns

- Vite + React 18+ + TypeScript, `strict` true.
- React Router 6 (or 7). File-organized `pages/` + `features/`.
- TanStack Query for server state. Zustand for client/session UI state (lesson session, sound mute, modal stack, temporary IAST reveals).
- Tailwind CSS + CSS variables for brand tokens.
- Forms: controlled components + zod validation.
- API client: fetch wrapper that attaches the Supabase access token, refreshes once on 401, types all responses.
- Path alias `@/` → `src/`.

### 10.2 Routes / pages

| Route | Page | Notes |
|---|---|---|
| `/` | Marketing landing | Hero, “Learn Sanskrit in minutes a day”, sample Devanagari, CTA sign up / log in. If session exists, redirect to `/learn`. |
| `/login` `/signup` | Auth | **Email/password and Continue with Google** (both required in v1). Magic link optional. Password rules shown. |
| `/forgot-password` `/reset-password` | Auth | Supabase recovery. |
| `/onboarding` | First-run | Timezone detect, daily goal picker, short explanation of fading IAST / tap-to-reveal, enroll in sa-en. |
| `/learn` | Home / path | Vertical unit path, skill nodes with crowns, locked/unlocked, Review node, daily goal ring, streak flame, hearts, gems. |
| `/lesson/:lessonId` | Lesson player | Full-screen mobile-first player (see §10.4). |
| `/review` | Review player | Same shell as lesson, SRS queue. |
| `/leaderboard` | Leagues / weekly XP | Tabs: weekly global for MVP, friends if any. |
| `/profile` | Profile | Name, username, avatar, stats, achievements, settings links. |
| `/settings` | Settings | Always-show-IAST (a11y), autoplay, daily goal, timezone, sound, account, logout, danger zone. |
| `/shop` | Shop | Streak freeze and heart refill only in MVP (gems, not USD). |
| `/admin` | Admin home | Guarded. |
| `/admin/courses/...` | Content CRUD | Enough to edit a lesson and import YAML. |
| `*` | 404 | Friendly, with Devanagari typography. |

### 10.3 Component inventory (minimum)

- `AppShell`, `TopBar` (streak, hearts, gems), `TabBar` (Learn, Review, Leaderboard, Profile) on mobile.
- `PathView`, `UnitHeader`, `SkillNode`, `CrownPips`, `LockOverlay`, `ReviewNode`.
- `LessonPlayer`, `ProgressBar`, `ExerciseHost`, then one component per exercise type.
- `DevanagariText` (font, size, per-word IAST by mastery, tap-to-reveal), `LetterMasteryGrid`, `AudioButton`, `SlowAudioButton`.
- `AksharaKeyboard`, `LatinAnswerInput`, `WordBank`, `ChoiceGrid`, `MatchBoard`, `TraceOrReveal`.
- `FeedbackBanner` (correct / incorrect / explanation), `HintButton`, `QuitConfirm`.
- `CelebrationModal` (XP, perfect, streak, unlocks, badges).
- `DailyGoalRing`, `StreakCalendar` (simple), `AchievementGrid`, `LeaderboardList`.
- `AuthForm`, `OnboardingWizard`, `EmptyState`, `ErrorBoundary`, `Toast`.
- Admin: `CourseTree`, `ExerciseEditor` (JSON validated by zod), `ImportPanel`.

### 10.4 Lesson player UX

- Full viewport, no site tab bar during a lesson.
- Top: close (X with confirm), progress bar, hearts (hidden or infinite icon when `heart_mode=infinite`).
- Center: prompt, audio, interactive area.
- Bottom sticky: Check (disabled until an answer is present) → after grade, Continue.
- Correct: brief positive animation + sound, green banner, explanation optional.
- Incorrect: shake + soft negative sound, red banner, show correct answer, Continue (item requeued).
- End: celebration with XP breakdown, streak, gems, CTA “Continue” back to path.

### 10.5 Visual design (original — do not copy Duolingo assets)

- **Palette (suggested tokens):** deep ink green `#0F3D33`, lotus saffron `#E07A3D`, palm cream `#F7F1E3`, leaf `#2B8A6E`, alert rose `#C64B4B`, gold `#D4A017`, ink `#1A1A1A`. Dark mode in Phase 2; design tokens should make it possible.
- Rounded skill nodes, a gently winding vertical path, generous tap targets (≥ 44px).
- Motion: 150–250ms easing on tiles and banners. `prefers-reduced-motion: reduce` disables decorative motion and lesson celebrations beyond opacity.
- Sounds: short royalty-free or original SFX for correct, incorrect, complete, streak. Mute toggle persisted. Never autoplay SFX before a user gesture if the browser would block it; bundle a first-interaction unlock.
- Illustrations: simple geometric / botanical motifs (lotus, peepal, manuscript marks) — original or permissively licensed. No sacred imagery used as comic stickers. Do not copy Abhyāsapustakam line drawings.

### 10.6 Accessibility

- Color contrast ≥ WCAG 2.2 AA.
- All icon buttons have accessible names. Hearts, gems, streak have text alternatives.
- Keyboard: lesson fully completable without a pointer (except `script_trace` drawing, which must have a non-pointer alternative — the recognize fallback).
- Focus visible. Manage focus when the feedback banner appears and when the next exercise mounts.
- Screen reader: announce correct/incorrect and the correct answer. `aria-live` polite for feedback.
- Devanagari marked with `lang="sa"` (or `lang="sa-Deva"`). English with `lang="en"`.
- Do not use color alone for correct/incorrect.
- IAST + English prompt is the transcript for audio; show on request.

### 10.7 Mobile-first and PWA

- Layouts first at 360–430px width, then tablet, then desktop (path can become two-column on large screens).
- Safe-area insets. Avoid hover-only actions.
- `manifest.webmanifest`, theme-color, apple-touch-icon, service worker optional in MVP (cache shell + fonts; do not cache API grading).
- Input font size ≥ 16px so iOS does not zoom unexpectedly.

### 10.8 State management notes

- Auth session from Supabase; listen to `onAuthStateChange`.
- Query keys: `['me']`, `['course', slug]`, `['leaderboard', scope]`, `['review', slug]`.
- Invalidate `me`, `course`, `review` after lesson complete.
- Lesson session state in a Zustand store: session id, index, queue (including requeued misses), selected answer, last grade, mute.
- Cache `script-mastery` with the `['me']` and `['script-mastery']` query keys; invalidate after lesson complete. Optimistic `always_show_iast` with rollback on PATCH failure. Temporary per-word IAST reveals live only in the lesson/store session.

---


## 11. Content authoring workflow

1. Authors write / edit YAML (or JSON) under `content/courses/<course-slug>/` as in §8. Prefer YAML for readability. JSON is accepted by the same importer.
2. Schema: a shared JSON Schema or Pydantic/zod model in `content/schema` (or backend package) used by both the importer and a `pnpm`/`uv` validate command.
3. `python content/import.py --course sa-en --env local|prod --dry-run` validates, prints a diff (new/updated/deleted slugs), and exits non-zero on errors (missing correct answers, unknown audio_key unless `--allow-missing-audio`, duplicate slugs, unpublished parent, bad IAST characters, empty lessons).
4. Without `--dry-run`, upsert by slug, then optionally call TTS for missing media. For the first production seed, the owner may run this against Supabase using the service role from a local machine after completing `SUPABASE_SETUP.md`.
5. Never delete an exercise that has attempts without a `--prune` flag. Default is unpublish-missing.
6. Document this in `docs/CONTENT_AUTHORING.md` with a complete example lesson.
7. Admin UI can edit one exercise at a time and can trigger import from a committed path or uploaded zip (admin only).
8. English copy editing and Sanskrit forms should be double-checked: inherent-a, visarga, and IAST diacritics (ā ī ū ṛ ṣ ś ṭ ḍ ṇ ṃ ḥ). Add a linter that flags ASCII `aa`/`sh` when IAST is expected, and unbalanced Devanagari virama.
9. Follow §3.0.6: YAML files must be fully original. Do not adapt book wording or add source-credit fields.

---

## 12. Testing

### 12.1 Backend — pytest

Must include:

- JWT auth: missing, invalid, expired, valid; admin vs learner on admin routes.
- Grading for each exercise type, including IAST/Devanagari normalization and accepted alternates.
- Heart decrement, infinite heart mode, out-of-hearts, gem refill, regen helper.
- XP awarded once per exercise per session; complete bonuses; no double complete.
- Streak: first day, consecutive day, missed day reset, freeze consumption, timezone (e.g. `America/Chicago` vs `Asia/Kolkata`) around midnight.
- SRS interval updates for grades 0–3.
- Unlock rules: cannot start a locked skill’s lesson.
- Importer dry-run and upsert.
- Letter mastery: evidence updates, is_mastered threshold, IAST annotation for mixed-mastery sentences, always_show_iast override.
- RLS tests (documented SQL test or integration test with anon/auth/service keys): learner cannot read `exercises.payload` answer keys or update their wallet.

Target: meaningful coverage of `services/` and grading ≥ 80%.

### 12.2 Frontend — Vitest + Testing Library

- `DevanagariText`: shows IAST when any letter is unmastered; hides it when all letters are mastered; tap reveals IAST; `always_show_iast` forces IAST on.
- Akshara segmenter unit tests (kā, kṛ, visarga, conjuncts).
- Mastery score thresholds (grant, decay below 0.50).
- Word bank add/remove and submit payload.
- Match pairs interaction.
- Lesson player: check disabled, correct/incorrect banners, requeue behavior (mock API).
- Auth route guards.
- Keyboard component emits expected characters (at least vowels + ka + mātrā + virāma).

### 12.3 E2E — Playwright

Against a disposable/local stack (compose or Supabase local + backend + vite preview):

1. Sign up → onboarding → land on `/learn`.
2. Complete the first Unit 1 lesson (a seeded “fast path” fixture with 3 exercises is acceptable in CI; also run one full lesson locally).
3. Assert XP and streak increment on `/learn` or `/profile`.
4. Log in as admin (seeded user) and open `/admin`.
5. After a fixture that marks the letters of a short word mastered, that word’s IAST is hidden and reappears on tap; `always_show_iast` persists after reload.

Provide `make test` or npm/uv scripts that run unit tests locally without cloud credentials. Document how to run e2e.

---

## 13. CI — GitHub Actions

`.github/workflows/ci.yml` on pull request and `main` of the `vidyagamishere` repo:

1. Checkout, cache pnpm and uv/pip.
2. Frontend: install, `lint`, `tsc --noEmit`, `vitest run`, `vite build`.
3. Backend: `ruff check`, `pytest`.
4. Content: importer `--dry-run` on `sa-en`.
5. Fail the job on any step failure.

`.github/workflows/e2e.yml` may run on main or nightly; if it needs secrets, use GitHub Actions secrets, not values in the workflow file.

Vercel and Railway auto-deploy from `main` once connected to the GitHub repo. Still document the production branch (`main`).

Branch protection recommendation (document, do not secretly change org settings): require CI on `main`.

---


## 14. Deployment

### 14.0 Accounts already decided by the owner

| Service | Decision |
|---|---|
| GitHub | Create and push a **private** monorepo under **[vidyagamishere](https://github.com/vidyagamishere)**. Suggested name: `sanskritpath` (`https://github.com/vidyagamishere/sanskritpath`). `main` is production. Feature branches + PRs. The implementing agent may create this repo through the already-connected GitHub account when the owner has approved the build. |
| Vercel | The owner’s Vercel account is already connected to the same GitHub login. Import `vidyagamishere/sanskritpath`, set the root directory to `frontend/`. |
| Railway | Sign in / connect with the **same GitHub account** (`vidyagamishere`). New project from that repo; root directory `backend/`. |
| Supabase | **The owner sets this up manually.** Do not assume a Supabase management token. Follow §14.2 in this file, or the standalone checklist `/workspace/sanskrit-app/SUPABASE_SETUP.md` (copy it into the repo as `docs/SUPABASE_SETUP.md`). |

Never commit `.env`. Provide `.env.example` in `frontend/` and `backend/`.

### 14.1 GitHub (vidyagamishere)

1. Create a **private** repo `sanskritpath` on `vidyagamishere`.
2. Push the monorepo (`frontend/`, `backend/`, `supabase/`, `content/`, `docs/`).
3. Enable GitHub Actions (CI from §13).
4. Connect Vercel and Railway to this repo (they already use this GitHub identity).
5. Add `docs/SUPABASE_SETUP.md` so the owner can follow setup after the first push.

### 14.2 Supabase manual setup

> This subsection is the owner’s click-through guide. Keep it in sync with `docs/SUPABASE_SETUP.md` / `/workspace/sanskrit-app/SUPABASE_SETUP.md`. The owner will create the project, run SQL in the dashboard SQL Editor, enable auth, copy keys, and paste env vars into Vercel and Railway.

#### 1. Create the Supabase project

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

#### 2. Copy API URL and keys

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

#### 3. Enable auth providers

1. Open **Authentication** → **Providers** (or **Sign In / Providers**).
2. **Email** — enable it. **Email + password is required for v1.**
   - For development you may turn **Confirm email** off so you can sign up without an inbox. For production, leave **Confirm email** **on** and (optional) customize the email template.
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
     - `https://<YOUR_VERCEL_PROD_DOMAIN>/**`
     - `https://<YOUR_VERCEL_PROD_DOMAIN>/reset-password`
     - `https://*-<YOUR_VERCEL_TEAM>.vercel.app/**` (optional, for preview deploys)
5. Save. Until these URLs are listed, sign-up confirmation and OAuth redirects will fail.

---

#### 4. Run SQL migrations in the SQL Editor

The schema, helpers, and RLS policies live in the repo under `supabase/migrations/`, in timestamp order. Because you are setting Supabase up manually, you will paste and run these files in the dashboard **SQL Editor**, **one file at a time, in filename order**.

1. Open the GitHub repo (or a local clone) and go to `supabase/migrations/`.
2. In Supabase, open **SQL Editor** → **New query**.
3. Run the files in this order (names may match the prompt’s examples; use whatever the repo actually contains, sorted ascending):

   | Order | Typical filename | What it does |
   |---|---|---|
   | 1 | `20240101000000_extensions.sql` | `pgcrypto`, `citext`, `pg_trgm`, `set_updated_at()` |
   | 2 | `20240101000010_languages_and_courses.sql` | languages, courses, units, skills, lessons, exercises |
   | 3 | `20240101000020_lexemes.sql` | lexemes, senses, course_lexemes, media_assets |
   | 4 | `20240101000030_profiles_and_progress.sql` | profiles, wallets, streaks, signup trigger, enrollments, XP, progress, sessions, attempts |
   | 5 | `20240101000040_srs_achievements_leagues.sql` | review_cards, achievements, leagues, friendships, admin_audit_log |
   | 6 | `20240101000050_helpers_and_views.sql` | `regenerate_hearts`, `xp_on_local_date`, leaderboard view |
   | 7 | `20240101000060_rls.sql` | **Row Level Security** policies on every table |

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

#### 5. Confirm Row Level Security (do not skip)

RLS is what stops a learner from writing their own gems, reading exercise answer keys, or editing someone else’s streak.

After step 4:

1. In **SQL Editor**, confirm `rowsecurity` is true for all `public` tables (query above).
2. Spot-check that `public.exercises` has **no** policy allowing ordinary authenticated users to `SELECT` the raw `payload` (answers live there). The backend must read exercises with the **service role**.
3. Spot-check that `public.wallets` allows learners to **SELECT** their own row only, and has **no** `INSERT`/`UPDATE` policy for the `anon` or `authenticated` roles. Wallet changes go through Railway / FastAPI.
4. Do **not** turn off RLS “just to test” on the production project.

---

#### 6. Storage buckets

1. Open **Storage** → **New bucket**.
2. Create a bucket named `audio`:
   - Public read is OK if lesson audio is not sensitive (simpler for the frontend). Otherwise keep it private and have the API issue signed URLs.
   - Allow uploads only with the service role (backend import / TTS job), not from anonymous browsers.
3. Create a bucket named `avatars`:
   - Public read is OK for avatars.
   - Policy: an authenticated user may upload only under `avatars/<their-user-id>/**`.
4. Paste/create the storage policies described in the build prompt (path-scoped). Test that you cannot overwrite another user’s avatar.

---

#### 7. Seed languages, achievements, and course content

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

#### 8. Where each env var goes

Paste values into the hosting dashboards. Do not put secrets in GitHub files or in PR comments.

##### 8.1 Vercel (frontend) — Project → Settings → Environment Variables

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

##### 8.2 Railway (backend) — Service → Variables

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
| `TTS_PROVIDER` | `bodhan` | Recommended Sanskrit provider. `google` and `azure` only have Hindi voices. `none` uses Web Speech `hi-IN`. |
| `BODHAN_API_KEY` | Bodhan secret | Server only. |
| `TTS_API_KEY` | if Google or Azure | Server only. Not used by Bodhan. |
| `TTS_LANGUAGE` | `sa` | Bodhan. Use `hi-IN` for Google or Azure. |
| `TTS_VOICE` | `Bharati` | Or `Aryaman`. Hindi providers use `hi-IN-Wavenet-A` or `hi-IN-MadhurNeural`. |
| `LOG_LEVEL` | `INFO` | |
| `SENTRY_DSN` | optional | |

Railway provides `PORT`. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

##### 8.3 Local development (your laptop or the agent’s box)

`frontend/.env.local` and `backend/.env` — same names as above, with `VITE_API_BASE_URL=http://localhost:8000` and `CORS_ORIGINS=http://localhost:5173`. Copy from `.env.example`. Never commit the filled files.

##### 8.4 Wiring order (avoids a chicken-and-egg)

1. Finish Supabase steps 1–7 (you can seed after the first backend deploy if you prefer).
2. Deploy Railway with Supabase server env vars; copy the Railway public URL.
3. Deploy (or redeploy) Vercel with `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and `VITE_API_BASE_URL`.
4. Put the Vercel domain into Supabase **Site URL** + **Redirect URLs**, and into Railway `CORS_ORIGINS`; redeploy Railway if CORS changed.
5. Sign up a test user on the live site, run one Unit 1 lesson, and confirm a row appears in `profiles`, `wallets`, `xp_events`.

---

#### 9. Smoke checks

- **Auth:** sign up with email **and** sign in with Google; in both cases a `profiles` row, a `wallets` row, and a `streaks` row exist for that user.
- **RLS:** in the SQL Editor, as a sanity check, do **not** expect the anon key to `update` `wallets` or `select` `exercises.payload`.
- **API:** `GET https://<railway>/health` returns 200; `GET https://<railway>/api/v1/me` without a token returns 401; with a valid Supabase access token it returns your profile.
- **Frontend:** the Vercel site loads, login works, `/learn` shows the path after onboarding.

If something fails, the usual causes are: wrong key on the wrong host, `VITE_*` not redeployed, Site URL / redirect mismatch, or `CORS_ORIGINS` missing the Vercel domain.

---

#### 10. What you should never do

- Do not paste the service role key or JWT secret into Vercel, the frontend repo, or a GitHub issue.
- Do not disable RLS on production.
- Do not use the production service role in a public CI log or a preview frontend.
- Do not commit `.env` files.
- If a secret leaks, rotate it immediately: **Project Settings → API → Generate new service role / JWT** (and update Railway), and reset the database password if that leaked too.

### 14.3 Railway (backend)

1. Log in to Railway with the **vidyagamishere** GitHub account.
2. **New project** → **Deploy from GitHub** → select `vidyagamishere/sanskritpath`.
3. Set **root directory** to `backend/`.
4. Build: install deps from `pyproject.toml`. Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
5. Paste the backend env vars from §14.2 / §15 (especially `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `CORS_ORIGINS`).
6. Generate a public domain (e.g. `sanskritpath-api.up.railway.app`). Enable an HTTP health check on `/health`.
7. Copy that origin into Vercel `VITE_API_BASE_URL` and into `CORS_ORIGINS` (with the Vercel domain).

### 14.4 Vercel (frontend)

1. Log in to Vercel with the **vidyagamishere** GitHub account (already connected).
2. **Add New Project** → import `vidyagamishere/sanskritpath`.
3. Set **root directory** to `frontend/`. Framework preset: Vite. Build `pnpm build` (or npm), output `dist`.
4. Set the `VITE_*` env vars from §14.2 / §15. Remember they are baked in at build time; a change requires redeploy.
5. `vercel.json` SPA fallback: all routes → `index.html`.
6. After the first URL is assigned, add it to Supabase Redirect URLs and Railway `CORS_ORIGINS`.
7. Optional preview deploys per PR; prefer a staging Supabase project if preview builds would otherwise share production secrets (the frontend must still never receive the service role).

### 14.5 Environment wiring checklist

- Frontend `VITE_API_BASE_URL` → Railway origin, no trailing slash.
- Frontend `VITE_SUPABASE_URL` + `VITE_SUPABASE_ANON_KEY`.
- Backend `CORS_ORIGINS` includes production Vercel and `http://localhost:5173`.
- Backend uses the service role; the frontend never does.
- Auth redirect URLs updated after the first Vercel domain is assigned.

### 14.6 Local development

```bash
# backend
cd backend && cp .env.example .env   # point at the manual Supabase project
uv sync && uv run uvicorn app.main:app --reload --port 8000

# frontend
cd frontend && cp .env.example .env.local
pnpm install && pnpm dev

# content
python content/import.py --course sa-en --dry-run
```

`docs/DEPLOYMENT.md` must repeat these steps, plus a link to `docs/SUPABASE_SETUP.md`.

---

## 15. Required accounts and environment variables

### 15.1 Accounts

1. **GitHub** — `vidyagamishere`. Repo, Actions CI, source for Vercel and Railway.
2. **Vercel** — already connected to that GitHub account. Frontend hosting and `VITE_*` project env vars.
3. **Railway** — connect with the same GitHub account. Backend hosting and server env vars.
4. **Supabase** — owner creates manually (see §14.2 and `SUPABASE_SETUP.md`).
5. **Bodhan** — Indic-Speak account and `BODHAN_API_KEY` for Sanskrit audio (Bharati, Aryaman). Google Cloud TTS and Azure Speech are optional and only have Hindi voices.
6. **Optional:** a custom domain + DNS.

No payment integration is required for MVP. Hosting plans may still require the owner’s billing on Vercel/Railway/Supabase.

### 15.2 Frontend (`frontend/.env.example`)

```
VITE_SUPABASE_URL=https://YOUR_PROJECT.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...          # public anon key, safe for the browser
VITE_API_BASE_URL=http://localhost:8000
VITE_APP_NAME=SanskritPath
VITE_DEFAULT_COURSE=sa-en
```

### 15.3 Backend (`backend/.env.example`)

```
APP_ENV=development                    # development | production
APP_NAME=SanskritPath
API_PREFIX=/api/v1
CORS_ORIGINS=http://localhost:5173,https://YOUR_VERCEL_DOMAIN

SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_ANON_KEY=eyJ...               # only if the backend also acts as a user client
SUPABASE_SERVICE_ROLE_KEY=eyJ...       # SERVER ONLY — never prefix with VITE_
SUPABASE_JWT_SECRET=your-jwt-secret    # from Supabase project API settings
DATABASE_URL=postgresql://...          # optional direct/pooled Postgres for scripts/tests

# If using JWT verification via JWKS instead of the secret:
# SUPABASE_JWT_AUD=authenticated

HEARTS_MAX=5
HEARTS_REGEN_MINUTES=30
GEMS_HEART_REFILL_COST=10
GEMS_STREAK_FREEZE_COST=10
STREAK_FREEZE_MAX=2
DAILY_GOAL_DEFAULT=20

TTS_PROVIDER=bodhan                    # bodhan | google | azure | none
BODHAN_API_KEY=                        # Indic-Speak. Sanskrit voices only
TTS_API_KEY=                           # Google or Azure. Those catalogs only have Hindi voices
TTS_LANGUAGE=sa                        # Bodhan: sa. Google/Azure: hi-IN
TTS_VOICE=Bharati                      # Bharati (F) or Aryaman (M). Hindi: hi-IN-Wavenet-A / hi-IN-MadhurNeural

LOG_LEVEL=INFO
SENTRY_DSN=                            # optional
```

### 15.4 CI secrets (GitHub Actions, only if e2e hits a real project)

```
SUPABASE_URL
SUPABASE_ANON_KEY
SUPABASE_SERVICE_ROLE_KEY              # use a staging project, never blindly against prod
API_BASE_URL
```

### 15.5 Secrets hygiene

- Rotate any key that is ever committed or pasted into a ticket.
- Vercel “Preview” env should point at a staging Supabase project if possible, not production service role (frontend should not have the service role in any case).
- Railway variables and the owner’s password manager are the only places besides local `.env` for `SUPABASE_SERVICE_ROLE_KEY`.

---

## 16. Phased milestones

Do not start Phase 2 until the MVP acceptance criteria in §17 pass.

### Phase 0 — Foundations (days 1–2)

- Monorepo skeleton, lint/format, README, `.env.example`, CI that runs empty/hello tests.
- Repo on `vidyagamishere` GitHub; owner completes `SUPABASE_SETUP.md` (extensions + all migrations + RLS in the SQL Editor).
- FastAPI health + JWT “whoami”.
- React app on Vercel as a shell with routing, typography (Devanagari + Latin), design tokens, auth sign-in/up against the manual Supabase project.
- Railway service from the same GitHub repo, CORS and health check working.

### Phase 1 — MVP (the first real product)

- Content importer + full original seed for Units 1 and 2 + lexemes + achievements, following the source-book map in §3.0 (script first, fun first-words and a first sentence at the end of Unit 2).
- Catalog API + path UI with locks/crowns (crown 0–1 is enough if 2–5 practice generation is thin).
- Lesson player with all MVP exercise types (tracing may use reveal-then-recognize).
- Server-side grading, hearts (infinite on script teach lessons), XP, daily goal, streaks + freeze purchase, gems, wallet refill.
- Review queue (even if templates are simple listen/choose or type-the-word).
- Weekly global leaderboard.
- Achievements awarding.
- Settings: always-show-IAST (a11y), audio, goal, timezone.
- Per-letter mastery tracking and adaptive IAST fading with tap-to-reveal.
- Admin: import + light CRUD.
- Tests listed in §12, plus Playwright happy path.
- Production deploy: Vercel + Railway + owner-managed Supabase, CORS and Auth URLs correct.
- PWA manifest, empty states, error boundaries, 404. No source-credits page.

**MVP explicitly includes** Units 1–2 playable by a new user from sign-up to checkpoint, with audio (TTS acceptable).

### Phase 1.1 — Language meat

- Units 3–7 from §3.0.5 fully authored (conjuncts, greetings, this/that, things around us, doing words).
- Noun and verb units at least through Units 8–11 (numbers, a-stems, plurals, pronouns).
- Crown levels 2–5 practice sessions.
- Better recorded audio where TTS is weak (retroflex, vocalic ṛ).

### Phase 2 — Habit and depth

- Units 12–22 (cases, questions, family, sandhi, past/future, gerunds, complex sentences).
- Leagues with weekly grouping, promotion/relegation.
- Daily quests, friend codes, profile sharing.
- Real SVG script tracing + handwriting recognition score.
- Stories / short public-domain shloka reading mode (word-by-word, recitation).
- Dark mode, localization of the *instruction* UI (not just course content).
- Table drills, timed practice.
- Richer admin CMS.

### Phase 3 — Platform

- Second course (e.g. Hindi through English, or Sanskrit through Hindi) proving the content model.
- Subscription / gem packs only if the owner explicitly asks later.
- Native wrappers or a true offline lesson pack.
- Classroom / teacher tools.

---

## 17. Acceptance criteria (MVP)

A reviewer (human or agent) can check these boxes on a production-like deploy:

**Product**

- [ ] A new user can sign up, complete onboarding, and see the Sanskrit path.
- [ ] Unit 1 (vowels) and Unit 2 (consonants + first words / first sentences) are visible, ordered, and playable; later roadmap units from §3.0.5 show as coming soon or locked stubs.
- [ ] Learning is fun from the start: script lessons mix listen/match/trace, and **Unit 1 already includes tiny traditional conversations/greetings**; Unit 2 continues with first real sentences (e.g. *mama nāma …* or *tat pustakam*).
- [ ] Every Sanskrit word shows Devanagari plus IAST until all of its letters are mastered; then IAST is hidden and returns on tap-to-reveal. A newly signed-up learner sees IAST on all Sanskrit. `always_show_iast` forces IAST on and persists. There is no global “hide all IAST” control.
- [ ] At least one lesson in Unit 1 and one in Unit 2 can be completed on a phone-width viewport.
- [ ] Exercise types in those lessons include at least: multiple choice, match pairs, listen-and-choose or listen-and-type, script recognition, and (in Unit 2) word bank or fill-in-the-blank.
- [ ] Audio plays for Sanskrit prompts when assets exist; missing audio does not crash the lesson.
- [ ] A virtual Devanagari keyboard appears for type-Sanskrit items; IAST answers are accepted where specified.
- [ ] Wrong answers show the correct answer and a short English explanation; the item is retried before lesson end.
- [ ] Hearts decrement on mistakes in `standard` lessons and do not block `infinite` script lessons.
- [ ] Completing a lesson awards XP, may award gems, and updates a daily-goal indicator.
- [ ] Completing the daily goal increments the streak; streak is timezone-correct for a non-UTC timezone.
- [ ] A streak freeze can be purchased with gems and is capped at 2.
- [ ] Achievements appear on the profile when their rules are met (at least first-lesson).
- [ ] A weekly leaderboard page shows the current user and XP.
- [ ] A Review entry point lists due items after the user has completed lessons that introduce lexemes; grading updates due dates.
- [ ] The product does not use Duolingo trademarks, characters, or copied art, and does not ship copyrighted book pages or Abhyāsapustakam illustrations.
- [ ] All lesson text and examples are original. There is no credits/attribution page or YAML source credit for the reference books or learnsanskrit.org.

**Engineering**

- [ ] Repo lives under `vidyagamishere` and matches §2 (frontend/backend/supabase/content are separate).
- [ ] All tables have RLS enabled; learners cannot read hidden answer keys or set their own gems/hearts/XP via the anon key.
- [ ] FastAPI verifies Supabase JWTs; unauthenticated grading/progress routes fail with 401.
- [ ] Grading and wallet changes are server-authoritative and covered by tests.
- [ ] Importer can load Units 1–2 from YAML in a dry-run and a real upsert.
- [ ] CI runs lint, unit tests, and content validation on PRs.
- [ ] Frontend is on Vercel, API on Railway, DB/Auth on the owner’s manual Supabase project; `docs/DEPLOYMENT.md` and `docs/SUPABASE_SETUP.md` list every env var and where it is pasted.
- [ ] `.env.example` files exist; secrets are not in git.
- [ ] Basic a11y: named controls, focus, `lang` attributes, reduced-motion handling.
- [ ] README explains local setup in under 20 steps.

---

## 18. Coding standards and quality bar

- TypeScript `strict`. No `any` without a justification comment.
- Python 3.12 typings; ruff-clean; no bare `except`.
- Conventional, boring names. Functions under ~80 lines when practical.
- Comments explain “why”, not “what”. Sanskrit linguistic comments are welcome (e.g. why an alternate visarga form is accepted).
- Do not add a new exercise type without schema + grader + UI + tests + a content example.
- Do not fetch the service role from the client “temporarily.”
- Commit messages: imperative, scoped (`feat(player): requeue missed exercises`).
- Generate `docs/API.md` from OpenAPI (`FastAPI` built-in `/openapi.json`) or keep it in sync by hand at milestone end.
- Record architecture choices in `docs/DECISIONS.md` (ADR-lite).

### Security and privacy

- No PII in client logs. Email is not on `profiles` and not on leaderboards.
- Rate-limit auth (Supabase) and grade endpoints (basic IP/user throttle in FastAPI or a gateway).
- Sanitize admin YAML/JSON; no arbitrary code execution in import.
- Content security: standard HTTP security headers on API and, where possible, Vercel.
- User-generated display names: length limits, strip control characters, reject impersonation of “admin”.

### Legal / content caution

- Follow §3.0.6. Do not paste copyrighted translations of the Bhagavad Gita or other texts. Use original glosses, public-domain sources, or short quotations that the owner has rights to.
- Pronunciation recordings must have a license recorded in `media_assets`.
- Do not adapt CC BY material (including learnsanskrit.org) and do not add source credits. Follow §3.0.6.

---

## 19. First implementation slice (suggested order inside Phase 1)

If you are an autonomous coding agent, work in this order and keep the tree green:

1. Monorepo skeleton + CI; create/push `vidyagamishere/sanskritpath` when authorized.
2. Hand the owner `docs/SUPABASE_SETUP.md`; once they have a project URL and keys, continue against that project. Migrations must be runnable by paste-in-SQL-Editor (documented order).
3. Backend config, JWT, `/me`, enroll.
4. Importer + Unit 1–2 YAML (original content; counts from §8).
5. Catalog endpoints + `/learn` path UI.
6. `start` / `attempts` / `complete` + two exercise UIs, then the rest of the types.
7. XP, hearts, streaks, gems, celebrations.
8. Review, leaderboard, achievements, settings, shop (refill/freeze).
9. Admin import + tests + CI + Playwright.
10. Wire Vercel + Railway env vars with the owner; do not invent credentials.

When blocked on a credential (Supabase keys, a Vercel confirm), finish all local work and document exactly what the human must click.

---

## 20. Definition of done for this prompt

The implementing agent is done with MVP when §17 is satisfied, the monorepo is on GitHub at `vidyagamishere`, the frontend is reachable on a Vercel URL, the API on a Railway URL, the owner’s Supabase project is migrated and RLS-on, and a reviewer can create an account and finish a Unit 1 lesson with audio, XP, and a streak of 1.

Good luck — build something respectful, sturdy, and delightful to open every day.
