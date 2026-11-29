-- Review cards, achievements, leagues, friendships, admin audit.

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
  id          uuid primary key default gen_random_uuid(),
  slug        text not null unique,
  title       text not null,
  description text not null,
  icon_key    text,
  xp_reward   int not null default 0,
  gem_reward  int not null default 0,
  rule        jsonb not null
);

create table public.user_achievements (
  user_id        uuid not null references public.profiles(id) on delete cascade,
  achievement_id uuid not null references public.achievements(id) on delete cascade,
  unlocked_at    timestamptz not null default now(),
  primary key (user_id, achievement_id)
);

create table public.leagues (
  id         uuid primary key default gen_random_uuid(),
  slug       text not null unique,
  title      text not null,
  sort_order int not null,
  min_xp     int not null default 0
);

create table public.league_weeks (
  id        uuid primary key default gen_random_uuid(),
  starts_at timestamptz not null,
  ends_at   timestamptz not null,
  unique (starts_at)
);

create table public.league_groups (
  id        uuid primary key default gen_random_uuid(),
  league_id uuid not null references public.leagues(id),
  week_id   uuid not null references public.league_weeks(id),
  group_no  int not null
);

create table public.league_memberships (
  group_id  uuid not null references public.league_groups(id) on delete cascade,
  user_id   uuid not null references public.profiles(id) on delete cascade,
  weekly_xp int not null default 0,
  primary key (group_id, user_id)
);

create index league_memberships_xp_idx on public.league_memberships(group_id, weekly_xp desc);

create table public.friendships (
  user_id    uuid not null references public.profiles(id) on delete cascade,
  friend_id  uuid not null references public.profiles(id) on delete cascade,
  status     text not null check (status in ('pending','accepted')),
  created_at timestamptz not null default now(),
  primary key (user_id, friend_id),
  check (user_id <> friend_id)
);

create table public.admin_audit_log (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references public.profiles(id),
  action      text not null,
  entity_type text not null,
  entity_id   uuid,
  before      jsonb,
  after       jsonb,
  created_at  timestamptz not null default now()
);
