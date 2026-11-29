-- Row Level Security. Learners cannot read exercise payloads or write wallets.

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

-- No learner SELECT on public.exercises. Answers live in payload.
create policy "exercises admin read write" on public.exercises
  for all using (public.is_admin()) with check (public.is_admin());

create policy "script_units read" on public.script_units for select using (true);
create policy "script_units admin write" on public.script_units
  for all using (public.is_admin()) with check (public.is_admin());

create policy "letter_mastery own select" on public.letter_mastery
  for select using (auth.uid() = user_id or public.is_admin());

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
  for select using (true);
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
