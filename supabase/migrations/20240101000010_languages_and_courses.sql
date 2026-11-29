-- Languages, courses, units, skills, lessons, exercises.

create table public.languages (
  code            text primary key,
  name_en         text not null,
  native_name     text not null,
  script          text,
  is_target       boolean not null default false,
  is_instruction  boolean not null default false,
  created_at      timestamptz not null default now()
);

create table public.courses (
  id                uuid primary key default gen_random_uuid(),
  slug              text not null unique,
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
  color          text,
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
  payload          jsonb not null,
  xp               int not null default 10,
  difficulty       int not null default 1 check (difficulty between 1 and 5),
  tags             text[] not null default '{}',
  audio_url        text,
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
