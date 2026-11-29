-- Lexemes, senses, media, and the Sanskrit script-unit catalog.
-- letter_mastery lives in the next migration because it references profiles.

create table public.lexemes (
  id              uuid primary key default gen_random_uuid(),
  language_code   text not null references public.languages(code),
  slug            text not null,
  lemma           text not null,
  lemma_latin     text,
  phonetic        text,
  pos             text,
  gender          text check (gender in ('m','f','n','none') or gender is null),
  audio_key       text,
  audio_url       text,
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
  id               uuid primary key default gen_random_uuid(),
  lexeme_id        uuid not null references public.lexemes(id) on delete cascade,
  instruction_lang text not null references public.languages(code),
  gloss            text not null,
  definition       text,
  notes            text,
  examples         jsonb not null default '[]',
  sort_order       int not null default 0
);

create index lexeme_senses_lexeme_idx on public.lexeme_senses(lexeme_id);

create table public.course_lexemes (
  course_id              uuid not null references public.courses(id) on delete cascade,
  lexeme_id              uuid not null references public.lexemes(id) on delete cascade,
  introduced_in_skill_id uuid references public.skills(id),
  primary key (course_id, lexeme_id)
);

create table public.media_assets (
  id            uuid primary key default gen_random_uuid(),
  audio_key     text not null unique,
  bucket        text not null default 'audio',
  path          text not null,
  audio_url     text,
  duration_ms   int,
  license       text,
  source        text,
  created_at    timestamptz not null default now()
);

-- Letters, mātrās, marks, digits, and common conjuncts.
-- Pronunciation columns drive the in-lesson guide and audio buttons.
create table public.script_units (
  id                uuid primary key default gen_random_uuid(),
  language_code     text not null references public.languages(code),
  slug              text not null,
  glyph             text not null,
  iast              text not null,
  kind              text not null
                    check (kind in ('vowel','consonant','matra','mark','conjunct','digit')),
  sort_order        int not null,
  is_mastery_gate   boolean not null default true,
  audio_key         text,
  audio_url         text,
  approx_en         text,
  articulation      text,
  length_class      text,
  aspiration        text,
  voicing           text,
  contrast_note     text,
  created_at        timestamptz not null default now(),
  unique (language_code, slug)
);

create index script_units_kind_idx on public.script_units(language_code, kind, sort_order);
