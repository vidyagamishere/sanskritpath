-- Profiles, wallets, streaks, signup trigger, progress, sessions, attempts.
-- letter_mastery is created here, after profiles exist.

create table public.profiles (
  id               uuid primary key references auth.users(id) on delete cascade,
  username         citext unique,
  display_name     text,
  avatar_url       text,
  locale           text not null default 'en',
  timezone         text not null default 'America/Chicago',
  always_show_iast boolean not null default false,
  autoplay_audio   boolean not null default true,
  daily_goal_xp    int not null default 20 check (daily_goal_xp in (10,20,30,50)),
  role             text not null default 'learner' check (role in ('learner','admin','author')),
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now()
);

create trigger profiles_updated_at
  before update on public.profiles
  for each row execute function public.set_updated_at();

create table public.enrollments (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references public.profiles(id) on delete cascade,
  course_id    uuid not null references public.courses(id) on delete cascade,
  is_active    boolean not null default true,
  started_at   timestamptz not null default now(),
  unique (user_id, course_id)
);

create table public.wallets (
  user_id           uuid primary key references public.profiles(id) on delete cascade,
  gems              int not null default 0 check (gems >= 0),
  hearts            int not null default 5 check (hearts between 0 and 5),
  hearts_max        int not null default 5,
  hearts_updated_at timestamptz not null default now(),
  streak_freezes    int not null default 0 check (streak_freezes between 0 and 2),
  updated_at        timestamptz not null default now()
);

create table public.streaks (
  user_id        uuid primary key references public.profiles(id) on delete cascade,
  current_count  int not null default 0,
  longest_count  int not null default 0,
  last_goal_date date,
  last_timezone  text,
  updated_at     timestamptz not null default now()
);

-- Installed only after wallets and streaks exist.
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
  reason       text not null,
  source_id    uuid,
  created_at   timestamptz not null default now()
);

create index xp_events_user_created_idx on public.xp_events(user_id, created_at desc);
create index xp_events_user_day_idx on public.xp_events(user_id, created_at);

create table public.skill_progress (
  user_id           uuid not null references public.profiles(id) on delete cascade,
  skill_id          uuid not null references public.skills(id) on delete cascade,
  crown_level       int not null default 0,
  completed_lessons int not null default 0,
  unlocked_at       timestamptz,
  last_practiced_at timestamptz,
  primary key (user_id, skill_id)
);

create table public.lesson_progress (
  user_id       uuid not null references public.profiles(id) on delete cascade,
  lesson_id     uuid not null references public.lessons(id) on delete cascade,
  status        text not null default 'not_started'
                check (status in ('not_started','in_progress','completed')),
  high_score    int,
  mistake_count int not null default 0,
  completed_at  timestamptz,
  updated_at    timestamptz not null default now(),
  primary key (user_id, lesson_id)
);

create table public.lesson_sessions (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references public.profiles(id) on delete cascade,
  lesson_id     uuid not null references public.lessons(id),
  started_at    timestamptz not null default now(),
  completed_at  timestamptz,
  hearts_start  int,
  hearts_end    int,
  xp_earned     int not null default 0,
  mistake_count int not null default 0,
  status        text not null default 'active'
                check (status in ('active','completed','abandoned','out_of_hearts'))
);

create index lesson_sessions_user_idx on public.lesson_sessions(user_id, started_at desc);

create table public.attempts (
  id          uuid primary key default gen_random_uuid(),
  session_id  uuid not null references public.lesson_sessions(id) on delete cascade,
  user_id     uuid not null references public.profiles(id) on delete cascade,
  exercise_id uuid not null references public.exercises(id),
  submitted   jsonb not null,
  is_correct  boolean not null,
  xp_awarded  int not null default 0,
  created_at  timestamptz not null default now()
);

create index attempts_session_idx on public.attempts(session_id, created_at);

-- Per-learner letter mastery. distinct_session_count supports the two-session rule.
create table public.letter_mastery (
  user_id                 uuid not null references public.profiles(id) on delete cascade,
  script_unit_id          uuid not null references public.script_units(id) on delete cascade,
  seen_count              int not null default 0,
  correct_count           int not null default 0,
  first_try_correct_count int not null default 0,
  incorrect_count         int not null default 0,
  distinct_types          text[] not null default '{}',
  distinct_session_days   int not null default 0,
  distinct_session_count  int not null default 0,
  last_session_date       date,
  last_session_id         uuid,
  mastery_score           numeric(4,3) not null default 0
                          check (mastery_score >= 0 and mastery_score <= 1),
  is_mastered             boolean not null default false,
  mastered_at             timestamptz,
  last_evidence_at        timestamptz,
  updated_at              timestamptz not null default now(),
  primary key (user_id, script_unit_id)
);

create index letter_mastery_user_idx on public.letter_mastery(user_id, is_mastered);
