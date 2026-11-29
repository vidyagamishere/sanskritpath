-- Heart regen, local-date XP, weekly leaderboard view.
-- regenerate_hearts is security definer, so it refuses cross-user calls from browsers.
-- The service role (Railway) may pass any user id.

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
  if auth.role() is distinct from 'service_role'
     and auth.uid() is distinct from p_user then
    raise exception 'forbidden' using errcode = '42501';
  end if;

  select * into w from public.wallets where user_id = p_user for update;
  if not found then
    raise exception 'wallet not found';
  end if;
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
