-- 028: bot protection for the public forms (camp requests, interest, email sign-up, contact messages).
-- Normal visitors see nothing. A submission looks suspicious when it is sent too fast after the page opened,
-- arrives without the page's timing, or when the same connection sends many forms in a short time.
-- Suspicious submissions must pass a Cloudflare Turnstile check ("are you a robot?") when its secret is in the Vault
-- (name: turnstile_secret); until then they are refused with a "try again in a few minutes" message.
-- Only a salted hash of the connection address is stored, for two days. Safe to run twice.

create table if not exists public.form_hits (
  id      bigserial primary key,
  who     text not null,            -- salted hash of the connection address, never the address itself
  fn      text not null,
  at      timestamptz not null default now(),
  outcome text not null default 'ok'
);
create index if not exists form_hits_who_at on public.form_hits (who, at);
alter table public.form_hits enable row level security;   -- no policies: only the guard (security definer) reads or writes it

create table if not exists public.form_guard_salt (salt text not null);
insert into public.form_guard_salt (salt) select md5(random()::text || clock_timestamp()::text) where not exists (select 1 from public.form_guard_salt);
alter table public.form_guard_salt enable row level security;

do $$ begin
  begin create extension if not exists http with schema extensions; exception when others then raise notice 'http extension not available here: %', sqlerrm; end;
end $$;

create or replace function public.turnstile_ok(token text) returns boolean
language plpgsql security definer set search_path = public as $$
declare sec text; res jsonb;
begin
  if coalesce(token, '') = '' then return false; end if;
  begin
    execute 'select decrypted_secret from vault.decrypted_secrets where name = ''turnstile_secret'' limit 1' into sec;
  exception when others then return false; end;
  if coalesce(sec, '') = '' then return false; end if;
  begin
    execute 'select content::jsonb from extensions.http_post(''https://challenges.cloudflare.com/turnstile/v0/siteverify'', $1, ''application/x-www-form-urlencoded'')'
      into res using 'secret=' || sec || '&response=' || token;
  exception when others then return false; end;
  return coalesce((res->>'success')::boolean, false);
end; $$;

create or replace function public.turnstile_on() returns boolean
language plpgsql security definer set search_path = public as $$
declare sec text;
begin
  begin execute 'select decrypted_secret from vault.decrypted_secrets where name = ''turnstile_secret'' limit 1' into sec;
  exception when others then return false; end;
  return coalesce(sec, '') <> '';
end; $$;

create or replace function public.form_guard(p jsonb, fn text) returns void
language plpgsql security definer set search_path = public as $$
declare
  hdr jsonb; ip text; v_who text; n10 int; n24 int; el numeric; why text := null;
begin
  if coalesce(p->>'website', '') <> '' then        -- hidden field only robots fill in
    raise exception 'rejected';
  end if;
  begin hdr := current_setting('request.headers', true)::jsonb; exception when others then hdr := null; end;
  ip := coalesce(hdr->>'cf-connecting-ip', split_part(coalesce(hdr->>'x-forwarded-for', ''), ',', 1), 'unknown');
  v_who := md5(trim(ip) || (select salt from public.form_guard_salt limit 1));

  delete from public.form_hits where at < now() - interval '2 days';
  select count(*) filter (where at > now() - interval '10 minutes'), count(*) into n10, n24
    from public.form_hits h where h.who = v_who and at > now() - interval '24 hours' and outcome = 'ok';

  begin el := nullif(p->>'elapsed', '')::numeric; exception when others then el := null; end;
  if n10 >= 4 then why := 'many';
  elsif n24 >= 15 then why := 'many';
  elsif el is not null and el < 2500 then why := 'fast';
  elsif el is null then why := 'no_timing';
  end if;

  if why is not null then
    if public.turnstile_ok(p->>'captcha') then
      why := null;
    elsif public.turnstile_on() then
      insert into public.form_hits (who, fn, outcome) values (v_who, fn, 'asked');
      raise exception 'verify_human';
    elsif why <> 'no_timing' then
      insert into public.form_hits (who, fn, outcome) values (v_who, fn, 'refused');
      raise exception 'too_many_attempts';
    end if;
  end if;
  insert into public.form_hits (who, fn) values (v_who, fn);
end; $$;
revoke all on function public.form_guard(jsonb, text) from public, anon, authenticated;
revoke all on function public.turnstile_ok(text) from public, anon, authenticated;
revoke all on function public.turnstile_on() from public, anon, authenticated;

-- put the guard at the start of each public form function (once), keeping each function's own logic as it is
do $$
declare f text; def text;
begin
  foreach f in array array['register_for_camp', 'camp_interest', 'subscribe', 'send_message'] loop
    select pg_get_functiondef(('public.' || f || '(jsonb)')::regprocedure) into def;
    if def is not null and position('form_guard' in def) = 0 then
      def := regexp_replace(def, '\mbegin\M', 'begin' || chr(10) || '  perform public.form_guard(p, ''' || f || ''');', 'i');
      execute def;
    end if;
  end loop;
end $$;
