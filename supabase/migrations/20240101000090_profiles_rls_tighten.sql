-- Profiles were readable by anon and by every authenticated user.
-- "profiles read own or public subset" used USING (true), so a browser could
-- select every row (name, timezone, role, settings).
--
-- The app does not read other people's profiles from the client.
-- Leagues and the leaderboard go through the API, which uses the service role
-- (BYPASSRLS) and returns only display_name, username, avatar_url, and xp.
-- No extra public profile view or RPC is added.
--
-- leaderboard_weekly joins profiles. As a default security-definer view it
-- would keep exposing those columns after this policy change, so it is marked
-- security_invoker and anon loses SELECT on it.
--
-- Safe to re-run.

alter table public.profiles enable row level security;

drop policy if exists "profiles read own or public subset" on public.profiles;

do $$
declare
  pol record;
begin
  for pol in
    select policyname
    from pg_policies
    where schemaname = 'public'
      and tablename = 'profiles'
      and cmd in ('SELECT', 'ALL')
      and (
        coalesce(qual, '') in ('true', '(true)')
        or policyname = 'profiles read own or public subset'
      )
  loop
    execute format('drop policy if exists %I on public.profiles', pol.policyname);
  end loop;
end
$$;

drop policy if exists "profiles select own" on public.profiles;

create policy "profiles select own"
  on public.profiles
  for select
  to authenticated
  using ((select auth.uid()) = id);

-- anon: no SELECT grant and no SELECT policy.
revoke select on table public.profiles from anon;
revoke select on table public.profiles from public;

-- authenticated: table privilege stays; the policy above limits rows.
grant select on table public.profiles to authenticated;

-- service_role bypasses RLS and still needs the table privileges.
grant select, insert, update, delete on table public.profiles to service_role;

alter view public.leaderboard_weekly set (security_invoker = true);

revoke select on table public.leaderboard_weekly from anon;
revoke select on table public.leaderboard_weekly from public;
grant select on table public.leaderboard_weekly to authenticated;
grant select on table public.leaderboard_weekly to service_role;
