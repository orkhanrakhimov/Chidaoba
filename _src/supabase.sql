-- =====================================================================
-- CHIDAOBA CULTURE: camps database (Supabase / PostgreSQL)
-- Paste this whole file into Supabase → SQL Editor → New query → Run.
-- Safe to run again: it only creates what is missing and replaces functions.
-- =====================================================================

-- ---------- admins: who may use /admin ----------
create table if not exists public.admins (
  email text primary key
);
insert into public.admins (email) values ('chidaobaculture@gmail.com')
on conflict do nothing;

create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.admins a where lower(a.email) = lower(coalesce(auth.jwt() ->> 'email', '')));
$$;

-- ---------- camps ----------
create table if not exists public.camps (
  id                   uuid primary key default gen_random_uuid(),
  slug                 text unique not null check (slug ~ '^[a-z0-9-]{3,80}$'),
  title                text not null,
  discipline           text not null default 'bjj' check (discipline in ('bjj','wrestling','judo','chidaoba','other')),
  status               text not null default 'draft' check (status in ('draft','published','sold_out','cancelled','completed')),
  featured             boolean not null default false,
  start_date           date,
  end_date             date,
  city                 text,
  country              text default 'Georgia',
  venue                text,
  level                text,                      -- e.g. "All levels", "Intermediate+"
  summary              text,                      -- one or two sentences for the card
  description          text,                      -- longer text, paragraphs separated by blank lines
  capacity             integer check (capacity is null or capacity > 0),
  currency             text not null default 'EUR' check (currency in ('EUR','GEL','USD')),
  early_bird_deadline  date,
  registration_deadline date,
  deposit_pct          integer not null default 30 check (deposit_pct between 0 and 100),
  payment_days         integer not null default 7 check (payment_days between 1 and 60),
  group_min            integer check (group_min is null or group_min >= 2),
  group_discount_pct   integer not null default 0 check (group_discount_pct between 0 and 50),
  bank_details         text,                      -- shown to people after they register
  packages             jsonb not null default '[]'::jsonb,  -- [{id,name,description,price,early_price}]
  addons               jsonb not null default '[]'::jsonb,  -- [{id,name,price}]
  schedule             jsonb not null default '[]'::jsonb,  -- [{day, items:[{time,title}]}]
  included             jsonb not null default '[]'::jsonb,  -- ["Training sessions", ...]
  excluded             jsonb not null default '[]'::jsonb,
  coaches              jsonb not null default '[]'::jsonb,  -- [{name, role, bio}]
  faq                  jsonb not null default '[]'::jsonb,  -- [{q, a}]
  created_at           timestamptz not null default now(),
  updated_at           timestamptz not null default now()
);

-- ---------- registrations ----------
create table if not exists public.registrations (
  id            uuid primary key default gen_random_uuid(),
  ref           text unique not null,
  camp_id       uuid not null references public.camps(id) on delete cascade,
  created_at    timestamptz not null default now(),
  status        text not null default 'pending' check (status in ('pending','deposit_paid','paid','cancelled','waitlist')),
  full_name     text not null check (length(full_name) between 2 and 120),
  email         text not null check (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  phone         text,
  country       text,
  age           integer check (age is null or age between 6 and 99),
  experience    text,
  level         text,
  club          text,
  package_id    text,
  package_name  text,
  addons        jsonb not null default '[]'::jsonb,
  people        integer not null default 1 check (people between 1 and 30),
  accommodation text,
  notes         text check (notes is null or length(notes) <= 2000),
  unit_price    numeric(10,2),
  total         numeric(10,2),
  deposit       numeric(10,2),
  pay_by        date,
  admin_note    text
);
create index if not exists registrations_camp_idx on public.registrations(camp_id);

-- ---------- security: row-level policies ----------
alter table public.camps enable row level security;
alter table public.registrations enable row level security;
alter table public.admins enable row level security;

drop policy if exists camps_public_read on public.camps;
create policy camps_public_read on public.camps for select
  using (status in ('published','sold_out','completed') or public.is_admin());
drop policy if exists camps_admin_write on public.camps;
create policy camps_admin_write on public.camps for all
  using (public.is_admin()) with check (public.is_admin());

-- visitors never read or write registrations directly; they use register_for_camp()
drop policy if exists regs_admin_all on public.registrations;
create policy regs_admin_all on public.registrations for all
  using (public.is_admin()) with check (public.is_admin());

drop policy if exists admins_self on public.admins;
create policy admins_self on public.admins for select using (public.is_admin());

-- ---------- public spot counts (numbers only, no personal data) ----------
create or replace function public.camp_counts()
returns table (camp_id uuid, taken integer, waitlist integer)
language sql stable security definer set search_path = public as $$
  select c.id,
         coalesce(sum(r.people) filter (where r.status in ('pending','deposit_paid','paid')), 0)::int,
         coalesce(sum(r.people) filter (where r.status = 'waitlist'), 0)::int
  from public.camps c left join public.registrations r on r.camp_id = c.id
  where c.status in ('published','sold_out','completed')
  group by c.id;
$$;

-- ---------- registration: prices and spots are decided here, not in the browser ----------
create or replace function public.register_for_camp(p jsonb)
returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  c        public.camps;
  pkg      jsonb;
  ad       jsonb;
  chosen   jsonb := '[]'::jsonb;
  people   int := greatest(1, least(30, coalesce((p->>'people')::int, 1)));
  taken    int;
  early    boolean;
  unit     numeric := 0;
  extras   numeric := 0;
  disc     numeric := 0;
  total    numeric;
  dep      numeric;
  st       text := 'pending';
  newref   text;
  payby    date;
begin
  if coalesce((p->>'consent')::boolean, false) is not true then
    raise exception 'consent_required';
  end if;
  if coalesce(p->>'website', '') <> '' then      -- honeypot
    raise exception 'rejected';
  end if;

  select * into c from public.camps where slug = p->>'camp' and status = 'published' for update;
  if not found then raise exception 'camp_not_open'; end if;
  if c.registration_deadline is not null and current_date > c.registration_deadline then
    raise exception 'registration_closed';
  end if;

  select pk into pkg from jsonb_array_elements(c.packages) pk where pk->>'id' = p->>'package' limit 1;
  if pkg is null then raise exception 'package_required'; end if;

  early := c.early_bird_deadline is not null and current_date <= c.early_bird_deadline
           and nullif(pkg->>'early_price', '') is not null;
  unit := case when early then (pkg->>'early_price')::numeric else coalesce(nullif(pkg->>'price','')::numeric, 0) end;

  for ad in select a from jsonb_array_elements(c.addons) a
            where a->>'id' in (select jsonb_array_elements_text(coalesce(p->'addons', '[]'::jsonb)))
  loop
    extras := extras + coalesce(nullif(ad->>'price','')::numeric, 0);
    chosen := chosen || jsonb_build_array(jsonb_build_object('id', ad->>'id', 'name', ad->>'name', 'price', ad->>'price'));
  end loop;

  total := (unit + extras) * people;
  if c.group_min is not null and people >= c.group_min and c.group_discount_pct > 0 then
    disc := round(total * c.group_discount_pct / 100.0, 2);
    total := total - disc;
  end if;
  dep := round(total * c.deposit_pct / 100.0, 2);

  if c.capacity is not null then
    select coalesce(sum(r.people), 0) into taken from public.registrations r
      where r.camp_id = c.id and r.status in ('pending','deposit_paid','paid');
    if taken + people > c.capacity then st := 'waitlist'; end if;
  end if;

  payby := current_date + c.payment_days;
  newref := 'CHD-' || upper(substr(md5(gen_random_uuid()::text), 1, 6));

  insert into public.registrations (ref, camp_id, status, full_name, email, phone, country, age, experience, level, club,
      package_id, package_name, addons, people, accommodation, notes, unit_price, total, deposit, pay_by)
  values (newref, c.id, st, trim(p->>'full_name'), lower(trim(p->>'email')), p->>'phone', p->>'country',
      nullif(p->>'age','')::int, p->>'experience', p->>'level', p->>'club',
      pkg->>'id', pkg->>'name', chosen, people, p->>'accommodation', p->>'notes', unit, total, dep,
      case when st = 'waitlist' then null else payby end);

  return jsonb_build_object(
    'ref', newref, 'status', st, 'currency', c.currency, 'unit_price', unit, 'early', early,
    'extras', extras, 'people', people, 'discount', disc, 'total', total, 'deposit', dep,
    'deposit_pct', c.deposit_pct,
    'pay_by', case when st = 'waitlist' then null else payby end,
    'bank_details', case when st = 'waitlist' then null else c.bank_details end,
    'camp_title', c.title);
end;
$$;

-- explicit table access (works whether or not "automatically expose new tables" is on)
grant usage on schema public to anon, authenticated;
grant select on public.camps to anon, authenticated;
grant insert, update, delete on public.camps to authenticated;
grant select, update, delete on public.registrations to authenticated;
grant select on public.admins to authenticated;
revoke all on public.registrations from anon;
revoke all on public.admins from anon;
grant execute on function public.camp_counts() to anon, authenticated;
grant execute on function public.register_for_camp(jsonb) to anon, authenticated;
grant execute on function public.is_admin() to anon, authenticated;

-- keep updated_at fresh
create or replace function public.touch() returns trigger language plpgsql as $$
begin new.updated_at := now(); return new; end; $$;
drop trigger if exists camps_touch on public.camps;
create trigger camps_touch before update on public.camps for each row execute function public.touch();

-- =====================================================================
-- Update 002: camp photos, venue details and map
-- =====================================================================
alter table public.camps add column if not exists cover_url  text;
alter table public.camps add column if not exists gallery    jsonb not null default '[]'::jsonb;  -- [{url, alt}]
alter table public.camps add column if not exists address    text;
alter table public.camps add column if not exists map_url    text;
alter table public.camps add column if not exists venue_info text;
alter table public.camps add column if not exists venue_key  text;   -- preset venue, e.g. 'mulakhi'

-- public image bucket: anyone can view, only admins can upload / change / delete
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('camp-images', 'camp-images', true, 5242880, array['image/jpeg','image/png','image/webp'])
on conflict (id) do update set public = true, file_size_limit = 5242880, allowed_mime_types = array['image/jpeg','image/png','image/webp'];

drop policy if exists camp_images_read on storage.objects;
create policy camp_images_read on storage.objects for select using (bucket_id = 'camp-images');
drop policy if exists camp_images_insert on storage.objects;
create policy camp_images_insert on storage.objects for insert to authenticated with check (bucket_id = 'camp-images' and public.is_admin());
drop policy if exists camp_images_update on storage.objects;
create policy camp_images_update on storage.objects for update to authenticated using (bucket_id = 'camp-images' and public.is_admin());
drop policy if exists camp_images_delete on storage.objects;
create policy camp_images_delete on storage.objects for delete to authenticated using (bucket_id = 'camp-images' and public.is_admin());

-- =====================================================================
-- Update 003: our own admin login (does not use Supabase Auth)
-- The password is stored only as a bcrypt hash. Sessions last 12 hours.
-- =====================================================================
create table if not exists public.admin_users (
  email      text primary key,
  pass_hash  text not null,
  updated_at timestamptz not null default now()
);
create table if not exists public.admin_sessions (
  token      text primary key,
  email      text not null,
  expires_at timestamptz not null
);
create table if not exists public.admin_attempts (
  email text not null,
  at    timestamptz not null default now()
);
create table if not exists public.upload_tickets (
  folder     text primary key,
  expires_at timestamptz not null
);
alter table public.admin_users    enable row level security;
alter table public.admin_sessions enable row level security;
alter table public.admin_attempts enable row level security;
alter table public.upload_tickets enable row level security;
revoke all on public.admin_users, public.admin_sessions, public.admin_attempts, public.upload_tickets from anon, authenticated;

-- set or change the admin password (run in the SQL Editor only, never from the website)
create or replace function public.admin_set_password(p_email text, p_password text) returns text
language plpgsql security definer set search_path = public, extensions as $$
begin
  if p_password is null or length(p_password) < 8 or p_password = 'CHANGE-ME' then
    raise exception 'Pick a password with at least 8 characters.';
  end if;
  insert into public.admins (email) values (lower(trim(p_email))) on conflict do nothing;
  insert into public.admin_users (email, pass_hash, updated_at)
  values (lower(trim(p_email)), extensions.crypt(p_password, extensions.gen_salt('bf', 10)), now())
  on conflict (email) do update set pass_hash = excluded.pass_hash, updated_at = now();
  delete from public.admin_sessions where email = lower(trim(p_email));
  delete from public.admin_attempts where email = lower(trim(p_email));
  return 'Password set for ' || lower(trim(p_email)) || '. You can sign in at chidaoba.com/admin now.';
end; $$;
revoke all on function public.admin_set_password(text, text) from public, anon, authenticated;

create or replace function public.admin_login(p_email text, p_password text) returns jsonb
language plpgsql security definer set search_path = public, extensions as $$
declare v_email text := lower(trim(coalesce(p_email, ''))); v_hash text; v_tok text; v_exp timestamptz;
begin
  delete from public.admin_attempts where at < now() - interval '15 minutes';
  if (select count(*) from public.admin_attempts where email = v_email) >= 8 then
    return jsonb_build_object('error', 'Too many tries. Wait 15 minutes and try again.');
  end if;
  select pass_hash into v_hash from public.admin_users where email = v_email;
  if v_hash is null or extensions.crypt(coalesce(p_password, ''), v_hash) <> v_hash then
    insert into public.admin_attempts (email) values (v_email);
    perform pg_sleep(0.7);
    return jsonb_build_object('error', 'Wrong email or password.');
  end if;
  delete from public.admin_sessions where expires_at < now();
  v_tok := encode(extensions.gen_random_bytes(32), 'hex');
  v_exp := now() + interval '12 hours';
  insert into public.admin_sessions values (v_tok, v_email, v_exp);
  delete from public.admin_attempts where email = v_email;
  return jsonb_build_object('token', v_tok, 'email', v_email, 'expires_at', v_exp);
end; $$;

create or replace function public.admin_check(p_token text) returns text
language plpgsql stable security definer set search_path = public as $$
declare v text;
begin
  select s.email into v from public.admin_sessions s join public.admins a on lower(a.email) = s.email
   where s.token = p_token and s.expires_at > now();
  if v is null then raise exception 'Session expired. Please sign in again.'; end if;
  return v;
end; $$;

create or replace function public.admin_logout(p_token text) returns boolean
language sql security definer set search_path = public as $$
  delete from public.admin_sessions where token = p_token; select true;
$$;

create or replace function public.admin_camps(p_token text) returns setof public.camps
language plpgsql stable security definer set search_path = public as $$
begin
  perform public.admin_check(p_token);
  return query select * from public.camps order by start_date desc nulls first;
end; $$;

create or replace function public.admin_save_camp(p_token text, p jsonb) returns public.camps
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_cols text; r public.camps;
begin
  perform public.admin_check(p_token);
  p := p - 'created_at' - 'updated_at' - 'taken' - 'waitlist';
  v_id := nullif(p->>'id', '')::uuid;
  if v_id is null or not exists (select 1 from public.camps where id = v_id) then
    insert into public.camps (slug, title) values (p->>'slug', p->>'title') returning id into v_id;
  end if;
  select string_agg(quote_ident(column_name), ', ' order by ordinal_position) into v_cols
    from information_schema.columns
   where table_schema = 'public' and table_name = 'camps' and column_name not in ('id', 'created_at', 'updated_at');
  execute format('update public.camps t set (%s) = (select %s from jsonb_populate_record(t, $1) x) where t.id = $2 returning t.*',
                 v_cols, regexp_replace(v_cols, '("?[a-z_]+"?)', 'x.\1', 'g'))
    into r using (p - 'id'), v_id;
  return r;
end; $$;

create or replace function public.admin_delete_camp(p_token text, p_id uuid) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  perform public.admin_check(p_token);
  delete from public.camps where id = p_id;
  return true;
end; $$;

create or replace function public.admin_regs(p_token text, p_camp uuid default null) returns setof public.registrations
language plpgsql stable security definer set search_path = public as $$
begin
  perform public.admin_check(p_token);
  return query select * from public.registrations where p_camp is null or camp_id = p_camp order by created_at desc;
end; $$;

create or replace function public.admin_update_reg(p_token text, p_id uuid, p jsonb) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  perform public.admin_check(p_token);
  update public.registrations
     set status     = coalesce(p->>'status', status),
         admin_note = case when p ? 'admin_note' then p->>'admin_note' else admin_note end
   where id = p_id;
  return true;
end; $$;

-- photo uploads: the admin gets a one-off folder name that works for 15 minutes
create or replace function public.admin_upload_ticket(p_token text) returns text
language plpgsql security definer set search_path = public, extensions as $$
declare f text := 'u' || encode(extensions.gen_random_bytes(12), 'hex');
begin
  perform public.admin_check(p_token);
  delete from public.upload_tickets where expires_at < now();
  insert into public.upload_tickets values (f, now() + interval '15 minutes');
  return f;
end; $$;

create or replace function public.upload_ok(p_name text) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.upload_tickets
                  where folder = split_part(p_name, '/', 1) and expires_at > now());
$$;

drop policy if exists camp_images_ticket_insert on storage.objects;
create policy camp_images_ticket_insert on storage.objects for insert to anon, authenticated
  with check (bucket_id = 'camp-images' and public.upload_ok(name));

grant execute on function public.admin_login(text, text), public.admin_logout(text), public.admin_camps(text),
  public.admin_save_camp(text, jsonb), public.admin_delete_camp(text, uuid), public.admin_regs(text, uuid),
  public.admin_update_reg(text, uuid, jsonb), public.admin_upload_ticket(text), public.upload_ok(text)
  to anon, authenticated;
revoke execute on function public.admin_check(text) from public, anon, authenticated;

-- =====================================================================
-- Update 004: richer camp pages (who it's for, what to bring, reviews,
-- Georgian text). Coach photos, package features and Georgian versions of
-- list items live inside the existing JSON columns.
-- =====================================================================
alter table public.camps add column if not exists intensity    integer check (intensity is null or intensity between 1 and 5);
alter table public.camps add column if not exists age_min      integer check (age_min is null or age_min between 5 and 99);
alter table public.camps add column if not exists age_max      integer check (age_max is null or age_max between 5 and 99);
alter table public.camps add column if not exists fit_for      jsonb not null default '[]'::jsonb;  -- ["Beginners with 6+ months", ...]
alter table public.camps add column if not exists bring        jsonb not null default '[]'::jsonb;  -- [{item, item_ka, shop}]
alter table public.camps add column if not exists reviews      jsonb not null default '[]'::jsonb;  -- [{name, from, text, text_ka, rating}]
alter table public.camps add column if not exists ka           jsonb not null default '{}'::jsonb;  -- Georgian: {title, summary, description, level, venue_info, fit_for, included, excluded}
alter table public.camps add column if not exists show_urgency boolean not null default true;

-- =====================================================================
-- Update 005: email signups, contact messages and shop products
-- Run once in Supabase → SQL Editor → New query → Run. Safe to run again.
-- =====================================================================

-- ---------- email signups (newsletter + "tell me about camps") ----------
create table if not exists public.subscribers (
  id         uuid primary key default gen_random_uuid(),
  email      text not null unique,
  name       text,
  interests  text[] not null default '{}',     -- camps, bjj, wrestling, judo, shop, news
  source     text,                              -- which form: footer, home, camps, camp page
  lang       text,
  status     text not null default 'active' check (status in ('active', 'unsubscribed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- ---------- contact form messages ----------
create table if not exists public.messages (
  id         uuid primary key default gen_random_uuid(),
  name       text not null,
  email      text not null,
  phone      text,
  topic      text,
  message    text not null,
  lang       text,
  status     text not null default 'new' check (status in ('new', 'replied', 'closed')),
  admin_note text,
  created_at timestamptz not null default now()
);

-- ---------- shop products ----------
create table if not exists public.products (
  id             text primary key,                 -- web address, e.g. bjj-gi
  name           text not null,
  name_ka        text,
  description    text,
  description_ka text,
  sport          text not null,                    -- bjj, wrestling, judo, train, gear, lifestyle
  category       text not null,                    -- gis, belts, rash, shorts, ...
  audience       text not null default 'adult' check (audience in ('men', 'women', 'adult', 'kids', 'all')),
  sizes          text[] not null default '{}',
  colours        text[] not null default '{}',
  size_guide     text,
  drawing        text,
  price          numeric check (price is null or price >= 0),
  currency       text not null default 'GEL',
  photo_url      text,
  status         text not null default 'active' check (status in ('active', 'sold_out', 'hidden')),
  sort           integer not null default 0,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now()
);

alter table public.subscribers enable row level security;
alter table public.messages    enable row level security;
alter table public.products    enable row level security;

-- visitors can read products that are not hidden; signups and messages are never readable from the website
drop policy if exists products_public_read on public.products;
create policy products_public_read on public.products for select using (status <> 'hidden');
grant select on public.products to anon, authenticated;
revoke all on public.subscribers, public.messages from anon, authenticated;

drop trigger if exists products_touch on public.products;
create trigger products_touch before update on public.products for each row execute function public.touch();
drop trigger if exists subscribers_touch on public.subscribers;
create trigger subscribers_touch before update on public.subscribers for each row execute function public.touch();

-- ---------- public: sign up for emails ----------
create or replace function public.subscribe(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_email text := lower(trim(p->>'email'));
        v_int text[];
begin
  if v_email is null or length(v_email) > 200 or v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('error', 'Please enter a valid email address.');
  end if;
  if coalesce(p->>'consent', '') not in ('true', 'yes', '1') then
    return jsonb_build_object('error', 'Please accept the privacy notice.');
  end if;
  select coalesce(array_agg(distinct x), '{}') into v_int
    from jsonb_array_elements_text(coalesce(p->'interests', '[]'::jsonb)) x
   where x in ('camps', 'bjj', 'wrestling', 'judo', 'shop', 'news');
  insert into public.subscribers (email, name, interests, source, lang)
  values (v_email, nullif(left(trim(p->>'name'), 120), ''), v_int, left(p->>'source', 40), left(p->>'lang', 5))
  on conflict (email) do update
     set interests = (select coalesce(array_agg(distinct i), '{}') from unnest(public.subscribers.interests || excluded.interests) i),
         name      = coalesce(excluded.name, public.subscribers.name),
         status    = 'active';
  return jsonb_build_object('ok', true);
end; $$;

-- ---------- public: send a contact message ----------
create or replace function public.send_message(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_email text := lower(trim(p->>'email'));
begin
  if coalesce(trim(p->>'name'), '') = '' or coalesce(trim(p->>'message'), '') = '' then
    return jsonb_build_object('error', 'Please fill in your name and message.');
  end if;
  if v_email is null or v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('error', 'Please enter a valid email address.');
  end if;
  if coalesce(p->>'consent', '') not in ('true', 'yes', '1') then
    return jsonb_build_object('error', 'Please accept the privacy notice.');
  end if;
  if (select count(*) from public.messages where email = v_email and created_at > now() - interval '1 hour') >= 5 then
    return jsonb_build_object('error', 'Too many messages. Please try again later or write to us on WhatsApp.');
  end if;
  insert into public.messages (name, email, phone, topic, message, lang)
  values (left(trim(p->>'name'), 120), v_email, left(p->>'phone', 40), left(p->>'topic', 60), left(p->>'message', 5000), left(p->>'lang', 5));
  return jsonb_build_object('ok', true);
end; $$;

-- ---------- admin: signups ----------
create or replace function public.admin_subscribers(p_token text) returns setof public.subscribers
language plpgsql stable security definer set search_path = public as $$
begin perform public.admin_check(p_token); return query select * from public.subscribers order by created_at desc; end; $$;

create or replace function public.admin_update_subscriber(p_token text, p_id uuid, p jsonb) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  perform public.admin_check(p_token);
  if p ? 'delete' then delete from public.subscribers where id = p_id; return true; end if;
  update public.subscribers set status = coalesce(p->>'status', status) where id = p_id;
  return true;
end; $$;

-- ---------- admin: messages ----------
create or replace function public.admin_messages(p_token text) returns setof public.messages
language plpgsql stable security definer set search_path = public as $$
begin perform public.admin_check(p_token); return query select * from public.messages order by created_at desc; end; $$;

create or replace function public.admin_update_message(p_token text, p_id uuid, p jsonb) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  perform public.admin_check(p_token);
  if p ? 'delete' then delete from public.messages where id = p_id; return true; end if;
  update public.messages
     set status     = coalesce(p->>'status', status),
         admin_note = case when p ? 'admin_note' then p->>'admin_note' else admin_note end
   where id = p_id;
  return true;
end; $$;

-- ---------- admin: products ----------
create or replace function public.admin_products(p_token text) returns setof public.products
language plpgsql stable security definer set search_path = public as $$
begin perform public.admin_check(p_token); return query select * from public.products order by sport, category, sort, name; end; $$;

create or replace function public.admin_save_product(p_token text, p jsonb) returns public.products
language plpgsql security definer set search_path = public as $$
declare v_old text := nullif(p->>'old_id', ''); v_id text := p->>'id'; r public.products;
begin
  perform public.admin_check(p_token);
  if v_id is null or v_id !~ '^[a-z0-9-]{2,80}$' then raise exception 'Web address: lowercase letters, numbers and dashes only.'; end if;
  if v_old is not null and v_old <> v_id then
    update public.products set id = v_id where id = v_old;
  end if;
  insert into public.products as t (id, name, name_ka, description, description_ka, sport, category, audience, sizes, colours,
                                    size_guide, drawing, price, currency, photo_url, status, sort)
  values (v_id, p->>'name', nullif(p->>'name_ka', ''), nullif(p->>'description', ''), nullif(p->>'description_ka', ''),
          p->>'sport', p->>'category', coalesce(nullif(p->>'audience', ''), 'adult'),
          coalesce((select array_agg(x) from jsonb_array_elements_text(p->'sizes') x), '{}'),
          coalesce((select array_agg(x) from jsonb_array_elements_text(p->'colours') x), '{}'),
          nullif(p->>'size_guide', ''), nullif(p->>'drawing', ''), nullif(p->>'price', '')::numeric,
          coalesce(nullif(p->>'currency', ''), 'GEL'), nullif(p->>'photo_url', ''), coalesce(nullif(p->>'status', ''), 'active'),
          coalesce(nullif(p->>'sort', '')::int, 0))
  on conflict (id) do update set
    name = excluded.name, name_ka = excluded.name_ka, description = excluded.description, description_ka = excluded.description_ka,
    sport = excluded.sport, category = excluded.category, audience = excluded.audience, sizes = excluded.sizes, colours = excluded.colours,
    size_guide = excluded.size_guide, drawing = excluded.drawing, price = excluded.price, currency = excluded.currency,
    photo_url = excluded.photo_url, status = excluded.status, sort = excluded.sort
  returning t.* into r;
  return r;
end; $$;

create or replace function public.admin_delete_product(p_token text, p_id text) returns boolean
language plpgsql security definer set search_path = public as $$
begin perform public.admin_check(p_token); delete from public.products where id = p_id; return true; end; $$;

grant execute on function public.subscribe(jsonb), public.send_message(jsonb),
  public.admin_subscribers(text), public.admin_update_subscriber(text, uuid, jsonb),
  public.admin_messages(text), public.admin_update_message(text, uuid, jsonb),
  public.admin_products(text), public.admin_save_product(text, jsonb), public.admin_delete_product(text, text)
  to anon, authenticated;

-- ---------- the current shop catalogue (only added if missing, your edits are kept) ----------
insert into public.products (id, name, name_ka, description, description_ka, sport, category, audience, sizes, colours, size_guide, drawing, sort) values
  ('bjj-gi', 'BJJ gi', 'BJJ კიმონო', 'Pearl weave jacket, ripstop pants, reinforced collar. Men''s cut.', 'Pearl weave ქურთუკი, ripstop შარვალი, გამაგრებული საყელო. მამაკაცის თარგი.', 'bjj', 'gis', 'men', array['A0','A1','A2','A3','A4','A5']::text[], array['White','Blue','Black']::text[], 'gi', 'gi', 0),
  ('women-s-bjj-gi', 'Women''s BJJ gi', 'ქალის BJJ კიმონო', 'Cut for women: shorter jacket, tapered sleeves and pants.', 'ქალებისთვის: უფრო მოკლე ქურთუკი, დავიწროებული სახელოები და შარვალი.', 'bjj', 'gis', 'women', array['F1','F2','F3','F4']::text[], array['White','Blue','Black']::text[], 'gi_w', 'gi', 10),
  ('kids-bjj-gi', 'Kids BJJ gi', 'საბავშვო BJJ კიმონო', 'Light, tough gi for kids, easy to wash.', 'მსუბუქი და გამძლე კიმონო ბავშვებისთვის, ადვილად ირეცხება.', 'bjj', 'gis', 'kids', array['M000','M00','M0','M1','M2','M3','M4']::text[], array['White','Blue']::text[], 'gi_k', 'gi', 20),
  ('bjj-belt', 'BJJ belt', 'BJJ ქამარი', 'Cotton rank belt for adults.', 'ბამბის ქამარი ზრდასრულებისთვის.', 'bjj', 'belts', 'adult', array['A1','A2','A3','A4']::text[], array['White','Blue','Purple','Brown','Black']::text[], 'belt', 'belt', 30),
  ('kids-bjj-belt', 'Kids BJJ belt', 'საბავშვო BJJ ქამარი', 'Cotton rank belt in kids'' colours.', 'ბამბის ქამარი საბავშვო ფერებში.', 'bjj', 'belts', 'kids', array['M0','M1','M2','M3','M4']::text[], array['White','Grey','Yellow','Orange','Green']::text[], 'belt_k', 'belt', 40),
  ('rashguard-long-sleeve', 'Rashguard, long sleeve', 'რაშგარდი, გრძელი სახელოთი', 'Tight fit, flatlock seams, print that does not crack.', 'მჭიდრო მორგება, ბრტყელი ნაკერები, ბეჭდვა, რომელიც არ სკდება.', 'train', 'rash', 'men', array['XS','S','M','L','XL','XXL']::text[], array['Black','White','Red']::text[], 'top', 'rash', 50),
  ('rashguard-short-sleeve', 'Rashguard, short sleeve', 'რაშგარდი, მოკლე სახელოთი', 'Same fabric and fit, for warm gyms and summer camps.', 'იგივე ქსოვილი და ჭრილი, თბილი დარბაზებისა და ზაფხულის ბანაკებისთვის.', 'train', 'rash', 'men', array['XS','S','M','L','XL','XXL']::text[], array['Black','White','Red']::text[], 'top', 'rash_ss', 60),
  ('women-s-rashguard', 'Women''s rashguard', 'ქალის რაშგარდი', 'Long sleeve, cut for women, slightly longer body.', 'გრძელი სახელო, ქალებისთვის შეკერილი, ოდნავ გრძელი ტანით.', 'train', 'rash', 'women', array['XS','S','M','L','XL']::text[], array['Black','White','Red']::text[], 'top_w', 'rash', 70),
  ('kids-rashguard', 'Kids rashguard', 'საბავშვო რაშგარდი', 'Long sleeve rashguard sized for kids.', 'გრძელსახელოიანი რაშგარდი ბავშვებისთვის.', 'train', 'rash', 'kids', array['4-5 y','6-7 y','8-9 y','10-11 y','12-13 y']::text[], array['Black','Red']::text[], 'kids', 'rash', 80),
  ('fight-shorts', 'Fight shorts', 'საჭიდაო შორტები', 'Stretch fabric, no pockets, secure waistband with drawcord.', 'ელასტიური ქსოვილი, ჯიბეების გარეშე, მყარი სარტყელი თასმით.', 'train', 'shorts', 'men', array['28','30','32','34','36','38']::text[], array['Black','Red']::text[], 'shorts', 'shorts', 90),
  ('spats', 'Spats', 'სპატსები', 'Full length compression leggings for no-gi, wrestling and MMA.', 'სრული სიგრძის კომპრესიული ლეგინსი no-gi-სთვის, ჭიდაობისა და MMA-სთვის.', 'train', 'compress', 'men', array['XS','S','M','L','XL','XXL']::text[], array['Black']::text[], 'top', 'spats', 100),
  ('compression-shorts', 'Compression shorts', 'კომპრესიული შორტები', 'Base layer shorts worn under fight shorts, singlets or a gi.', 'ქვედა ფენის შორტები, რომლებიც იცმევა შორტების, ტრიკოს ან კიმონოს ქვეშ.', 'train', 'compress', 'adult', array['XS','S','M','L','XL','XXL']::text[], array['Black']::text[], 'top', 'cshorts', 110),
  ('women-s-fight-shorts', 'Women''s fight shorts', 'ქალის შორტები', 'Shorter leg, stretch fabric, wide waistband.', 'მოკლე ტოტი, ელასტიური ქსოვილი, განიერი სარტყელი.', 'train', 'shorts', 'women', array['XS','S','M','L','XL']::text[], array['Black']::text[], 'top_w', 'shorts', 120),
  ('women-s-leggings', 'Women''s leggings', 'ქალის ლეგინსი', 'High waist compression leggings for training.', 'მაღალწელიანი კომპრესიული ლეგინსი ვარჯიშისთვის.', 'train', 'compress', 'women', array['XS','S','M','L','XL']::text[], array['Black']::text[], 'top_w', 'spats', 130),
  ('kids-fight-shorts', 'Kids fight shorts', 'საბავშვო შორტები', 'Stretch shorts with an elastic waist.', 'ელასტიური შორტები რეზინიანი წელით.', 'train', 'shorts', 'kids', array['4-5 y','6-7 y','8-9 y','10-11 y','12-13 y']::text[], array['Black']::text[], 'kids', 'shorts', 140),
  ('wrestling-singlet', 'Wrestling singlet', 'საჭიდაო ტრიკო', 'Competition cut for freestyle and Greco-Roman.', 'საშეჯიბრო ჭრილი თავისუფალი და ბერძნულ-რომაული ჭიდაობისთვის.', 'wrestling', 'singlets', 'adult', array['XS','S','M','L','XL','XXL']::text[], array['Red','Blue','Black']::text[], 'top', 'singlet', 150),
  ('kids-wrestling-singlet', 'Kids wrestling singlet', 'საბავშვო საჭიდაო ტრიკო', 'Competition singlet sized for kids.', 'საშეჯიბრო ტრიკო ბავშვებისთვის.', 'wrestling', 'singlets', 'kids', array['4-5 y','6-7 y','8-9 y','10-11 y','12-13 y']::text[], array['Red','Blue']::text[], 'kids', 'singlet', 160),
  ('wrestling-shoes', 'Wrestling shoes', 'საჭიდაო ფეხსაცმელი', 'Lightweight, split sole, ankle support.', 'მსუბუქი, გაყოფილი ძირით, კოჭის მხარდაჭერით.', 'wrestling', 'shoes', 'adult', array['EU 38','EU 39','EU 40','EU 41','EU 42','EU 43','EU 44','EU 45','EU 46','EU 47']::text[], array['Black','Red']::text[], 'shoes', 'shoe', 170),
  ('kids-wrestling-shoes', 'Kids wrestling shoes', 'საბავშვო საჭიდაო ფეხსაცმელი', 'Light shoes with good grip for young wrestlers.', 'მსუბუქი ფეხსაცმელი კარგი მოჭიდებით ახალგაზრდა მოჭიდავეებისთვის.', 'wrestling', 'shoes', 'kids', array['EU 30','EU 31','EU 32','EU 33','EU 34','EU 35','EU 36','EU 37']::text[], array['Black','Red']::text[], 'shoes', 'shoe', 180),
  ('headgear', 'Headgear', 'ყურის დამცავი', 'Ear guards for wrestling and grappling. Adjustable straps.', 'ყურის დამცავი ჭიდაობისა და გრეპლინგისთვის. რეგულირებადი თასმებით.', 'wrestling', 'protect', 'all', array['Youth','Adult']::text[], array['Black','Red']::text[], null, 'headgear', 190),
  ('knee-pads', 'Knee pads', 'მუხლის დამცავები', 'Low profile pads for shots and scrambles. Sold as a pair.', 'თხელი დამცავები გასვლებისა და ბრძოლისთვის. იყიდება წყვილად.', 'wrestling', 'protect', 'all', array['XS','S','M','L']::text[], array['Black']::text[], null, 'knee', 200),
  ('judogi', 'Judogi', 'ძიუდოს კიმონო', 'Double weave judogi for training and grading.', 'ორმაგი ქსოვის კიმონო ვარჯიშისა და საატესტაციოდ.', 'judo', 'judogi', 'adult', array['160 cm','170 cm','180 cm','190 cm','200 cm']::text[], array['White','Blue']::text[], 'judogi', 'gi', 210),
  ('kids-judogi', 'Kids judogi', 'საბავშვო ძიუდოს კიმონო', 'Single weave judogi for kids, light and durable.', 'ერთმაგი ქსოვის კიმონო ბავშვებისთვის, მსუბუქი და გამძლე.', 'judo', 'judogi', 'kids', array['110 cm','120 cm','130 cm','140 cm','150 cm']::text[], array['White']::text[], 'judogi', 'gi', 220),
  ('judo-belt', 'Judo belt', 'ძიუდოს ქამარი', 'Cotton rank belt for adults.', 'ბამბის ქამარი ზრდასრულებისთვის.', 'judo', 'jbelts', 'adult', array['240 cm','260 cm','280 cm','300 cm']::text[], array['White','Yellow','Orange','Green','Blue','Brown','Black']::text[], 'jbelt', 'belt', 230),
  ('kids-judo-belt', 'Kids judo belt', 'საბავშვო ძიუდოს ქამარი', 'Cotton rank belt for kids.', 'ბამბის ქამარი ბავშვებისთვის.', 'judo', 'jbelts', 'kids', array['180 cm','200 cm','220 cm']::text[], array['White','Yellow','Orange','Green','Blue']::text[], 'jbelt', 'belt', 240),
  ('gear-bag', 'Gear bag', 'სპორტული ჩანთა', 'Large duffel with a separate wet compartment for your gi and shoes.', 'დიდი სპორტული ჩანთა სველი ნივთებისთვის ცალკე განყოფილებით, კიმონოსა და ფეხსაცმლისთვის.', 'gear', 'bags', 'all', array['One size']::text[], array['Black']::text[], null, 'bag', 250),
  ('backpack', 'Backpack', 'ზურგჩანთა', 'Daily training backpack with laptop sleeve and shoe pocket.', 'ყოველდღიური სავარჯიშო ზურგჩანთა ლეპტოპისა და ფეხსაცმლის განყოფილებით.', 'gear', 'bags', 'all', array['One size']::text[], array['Black']::text[], null, 'backpack', 260),
  ('mouthguard', 'Mouthguard', 'კაპა', 'Boil and bite fit, with a ventilated case.', 'ადუღება-მორგების ტიპის, ვენტილირებადი ქეისით.', 'gear', 'protection', 'all', array['Junior','Adult']::text[], array['Black','Clear']::text[], null, 'mouth', 270),
  ('finger-tape', 'Finger tape', 'თითების ტეიპი', 'Cotton tape for fingers and joints. Pack of 4 rolls.', 'ბამბის ტეიპი თითებისა და სახსრებისთვის. 4 რულონი შეკვრაში.', 'gear', 'training', 'all', array['0.8 cm','1.3 cm','2.5 cm']::text[], array['White']::text[], null, 'tape', 280),
  ('gym-towel', 'Gym towel', 'სპორტული პირსახოცი', 'Quick dry microfibre towel.', 'სწრაფად შრობადი მიკროფიბრის პირსახოცი.', 'gear', 'training', 'all', array['One size']::text[], array['Black','Red']::text[], null, 'towel', 290),
  ('slides', 'Slides', 'ჩუსტები', 'For walking off the mat. Keep the mat clean.', 'ხალიჩიდან გასასვლელად. ხალიჩა სუფთა დარჩება.', 'gear', 'training', 'all', array['EU 38-39','EU 40-41','EU 42-43','EU 44-45','EU 46-47']::text[], array['Black']::text[], null, 'slides', 300),
  ('water-bottle', 'Water bottle', 'წყლის ბოთლი', 'Stainless steel, 750 ml, keeps water cold.', 'უჟანგავი ფოლადი, 750 მლ, წყალს ცივად ინახავს.', 'gear', 'training', 'all', array['One size']::text[], array['Black','White']::text[], null, 'bottle', 310),
  ('hoodie', 'Hoodie', 'ჰუდი', 'Heavy cotton, relaxed fit.', 'სქელი ბამბა, თავისუფალი ჭრილი.', 'lifestyle', 'tops', 'adult', array['XS','S','M','L','XL','XXL']::text[], array['Black','White','Red']::text[], 'top', 'hoodie', 320),
  ('t-shirt', 'T-shirt', 'მაისური', 'Heavyweight cotton T-shirt.', 'სქელი ბამბის მაისური.', 'lifestyle', 'tops', 'adult', array['XS','S','M','L','XL','XXL']::text[], array['Black','White','Red']::text[], 'top', 'tshirt', 330),
  ('sweatshirt', 'Sweatshirt', 'სვიტშოტი', 'Crewneck sweatshirt.', 'მრგვალყელიანი სვიტერი.', 'lifestyle', 'tops', 'adult', array['XS','S','M','L','XL','XXL']::text[], array['Black','Grey']::text[], 'top', 'sweat', 340),
  ('women-s-t-shirt', 'Women''s T-shirt', 'ქალის მაისური', 'Fitted cotton T-shirt, cut for women.', 'მორგებული ბამბის მაისური ქალებისთვის.', 'lifestyle', 'tops', 'women', array['XS','S','M','L','XL']::text[], array['Black','White']::text[], 'top_w', 'tshirt', 350),
  ('kids-hoodie', 'Kids hoodie', 'საბავშვო ჰუდი', 'Soft heavy cotton hoodie for kids.', 'რბილი, მძიმე ბამბის ჰუდი ბავშვებისთვის.', 'lifestyle', 'tops', 'kids', array['4-5 y','6-7 y','8-9 y','10-11 y','12-13 y']::text[], array['Black','Red']::text[], 'kids', 'hoodie', 360),
  ('kids-t-shirt', 'Kids T-shirt', 'საბავშვო მაისური', 'Cotton T-shirt with the CHIDAOBA logo.', 'ბამბის მაისური CHIDAOBA-ს ლოგოთი.', 'lifestyle', 'tops', 'kids', array['4-5 y','6-7 y','8-9 y','10-11 y','12-13 y']::text[], array['Black','White']::text[], 'kids', 'tshirt', 370),
  ('track-pants', 'Track pants', 'სპორტული შარვალი', 'Tapered joggers with zip pockets.', 'ვიწროვდება ქვემოთ, ელვაშესაკრავიანი ჯიბეებით.', 'lifestyle', 'bottoms', 'adult', array['XS','S','M','L','XL','XXL']::text[], array['Black','Grey']::text[], 'top', 'pants', 380),
  ('cap', 'Cap', 'კეპი', 'Cotton cap with embroidered logo.', 'ბამბის კეპი ნაქარგი ლოგოთი.', 'lifestyle', 'acc', 'all', array['One size']::text[], array['Black','White']::text[], null, 'cap', 390),
  ('beanie', 'Beanie', 'ქუდი', 'Knitted beanie with embroidered logo.', 'ნაქსოვი ქუდი ნაქარგი ლოგოთი.', 'lifestyle', 'acc', 'all', array['One size']::text[], array['Black','Red']::text[], null, 'beanie', 400),
  ('tote-bag', 'Tote bag', 'ტილოს ჩანთა', 'Heavy canvas tote bag.', 'სქელი ტილოს ჩანთა.', 'lifestyle', 'acc', 'all', array['One size']::text[], array['Natural','Black']::text[], null, 'tote', 410)
on conflict (id) do nothing;

-- =====================================================================
-- Update 006: instant "thank you" email for new email signups
-- Sends through Resend (resend.com). Nothing is sent until you add your
-- Resend key (step at the bottom). Safe to run again.
-- =====================================================================
create extension if not exists pg_net;

-- who the email comes from (change if you like; the domain must be verified in Resend)
create table if not exists public.mail_settings (
  id        int primary key default 1 check (id = 1),
  from_addr text not null default 'CHIDAOBA <hello@chidaoba.com>',
  reply_to  text not null default 'chidaobaculture@gmail.com',
  enabled   boolean not null default true
);
insert into public.mail_settings (id) values (1) on conflict (id) do nothing;
alter table public.mail_settings enable row level security;
revoke all on public.mail_settings from anon, authenticated;

alter table public.subscribers add column if not exists welcomed_at timestamptz;

-- the email text, in English or Georgian
create or replace function public.welcome_email(s public.subscribers) returns jsonb
language plpgsql stable set search_path = public as $$
declare ka boolean := coalesce(s.lang, 'en') = 'ka'; body text;
begin
  if ka then
    body := '<p>გამარჯობა,</p>'
         || '<p>მადლობა გამოწერისთვის. ახალი ბანაკებისა და ახალი პროდუქციის შესახებ პირველი შეიტყობთ.</p>'
         || '<p>კითხვა თუ გაქვთ, უპასუხეთ ამ წერილს.</p>'
         || '<p>CHIDAOBA<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#1e1e1e">@chidaobaculture</a> · <a href="https://chidaoba.com/ka/" style="color:#1e1e1e">chidaoba.com</a></p>'
         || '<p style="color:#8a8a85;font-size:12px">გამოწერის გასაუქმებლად უპასუხეთ სიტყვით „unsubscribe“.</p>';
    return jsonb_build_object('subject', 'მოგესალმებით CHIDAOBA-ში', 'html', '<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.55;color:#1e1e1e;max-width:560px">' || body || '</div>');
  end if;
  body := '<p>Hi,</p>'
       || '<p>Thanks for signing up. You will be the first to know about new camps and new products.</p>'
       || '<p>Any questions? Just reply to this email.</p>'
       || '<p>CHIDAOBA<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#1e1e1e">@chidaobaculture</a> · <a href="https://chidaoba.com/" style="color:#1e1e1e">chidaoba.com</a></p>'
       || '<p style="color:#8a8a85;font-size:12px">To unsubscribe, reply with “unsubscribe”.</p>';
  return jsonb_build_object('subject', 'Welcome to CHIDAOBA', 'html', '<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.55;color:#1e1e1e;max-width:560px">' || body || '</div>');
end; $$;

-- send it right after a new signup is saved
create or replace function public.send_welcome() returns trigger
language plpgsql security definer set search_path = public, extensions as $$
declare k text; m public.mail_settings; e jsonb;
begin
  select * into m from public.mail_settings where id = 1;
  if m is null or not m.enabled then return new; end if;
  select decrypted_secret into k from vault.decrypted_secrets where name = 'resend_api_key' limit 1;
  if k is null then return new; end if;                       -- no key yet: do nothing
  -- simple protection against abuse: at most 60 welcome emails an hour
  if (select count(*) from public.subscribers where welcomed_at > now() - interval '1 hour') >= 60 then return new; end if;
  e := public.welcome_email(new);
  perform net.http_post(
    url := 'https://api.resend.com/emails',
    headers := jsonb_build_object('Authorization', 'Bearer ' || k, 'Content-Type', 'application/json'),
    body := jsonb_build_object('from', m.from_addr, 'to', jsonb_build_array(new.email), 'reply_to', m.reply_to,
                               'subject', e->>'subject', 'html', e->>'html'));
  update public.subscribers set welcomed_at = now() where id = new.id;
  return new;
exception when others then
  return new;                                                  -- never block a signup because of email
end; $$;

drop trigger if exists subscribers_welcome on public.subscribers;
create trigger subscribers_welcome after insert on public.subscribers for each row execute function public.send_welcome();

-- =====================================================================
-- LAST STEP (only once, after you have your Resend key):
-- replace re_XXXX with your key, select just the line below and press Run.
--
--   select vault.create_secret('re_XXXX', 'resend_api_key');
--
-- To turn the email off later:  update public.mail_settings set enabled = false;
-- To change the sender:          update public.mail_settings set from_addr = 'CHIDAOBA <hello@chidaoba.com>';
-- =====================================================================

-- =====================================================================
-- Update 007: simple visitor stats (no cookies, no personal data)
-- Counts page views and a few actions. Shown in Admin → Visitors.
-- Safe to run again.
-- =====================================================================
create table if not exists public.visits (
  id        bigserial primary key,
  at        timestamptz not null default now(),
  kind      text not null default 'view',   -- view, wa (WhatsApp click), product (shop product opened), order (bag sent), camp (camp request sent)
  path      text,                           -- page, e.g. /shop/
  item      text,                           -- product id or camp, for actions
  lang      text,                           -- en or ka
  ref       text,                           -- the site the visitor came from, e.g. instagram.com
  device    text,                           -- mobile or desktop
  new_visit boolean not null default false  -- first page of a visit
);
create index if not exists visits_at on public.visits (at);
alter table public.visits enable row level security;
revoke all on public.visits from anon, authenticated;

-- public: record one view or action
create or replace function public.track(p jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare k text := coalesce(p->>'kind', 'view');
begin
  if k not in ('view', 'wa', 'product', 'order', 'camp') then return; end if;
  insert into public.visits (kind, path, item, lang, ref, device, new_visit)
  values (k, left(p->>'path', 160), left(p->>'item', 80), left(p->>'lang', 5),
          nullif(left(lower(regexp_replace(coalesce(p->>'ref', ''), '^www\.', '')), 80), ''),
          case when p->>'device' in ('mobile', 'desktop') then p->>'device' end,
          coalesce((p->>'new_visit')::boolean, false));
  -- keep about 13 months of data
  if random() < 0.002 then delete from public.visits where at < now() - interval '400 days'; end if;
end; $$;

-- admin: stats for the last N days
create or replace function public.admin_stats(p_token text, p_days int default 30) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare since timestamptz := date_trunc('day', now() at time zone 'Asia/Tbilisi') at time zone 'Asia/Tbilisi' - make_interval(days => greatest(1, least(p_days, 400)) - 1);
begin
  perform public.admin_check(p_token);
  return (
    with v as (select * from public.visits where at >= since)
    select jsonb_build_object(
      'views',   (select count(*) from v where kind = 'view'),
      'visits',  (select count(*) from v where kind = 'view' and new_visit),
      'wa',      (select count(*) from v where kind = 'wa'),
      'orders',  (select count(*) from v where kind = 'order'),
      'camps',   (select count(*) from v where kind = 'camp'),
      'days',    (select coalesce(jsonb_agg(jsonb_build_array(d, n, s) order by d), '[]') from (
                    select to_char(g::date, 'YYYY-MM-DD') d,
                           (select count(*) from v where kind = 'view' and (at at time zone 'Asia/Tbilisi')::date = g::date) n,
                           (select count(*) from v where kind = 'view' and new_visit and (at at time zone 'Asia/Tbilisi')::date = g::date) s
                      from generate_series((since at time zone 'Asia/Tbilisi')::date, (now() at time zone 'Asia/Tbilisi')::date, interval '1 day') g) x),
      'pages',   (select coalesce(jsonb_agg(jsonb_build_array(path, n) order by n desc), '[]') from (select path, count(*) n from v where kind = 'view' group by path order by n desc limit 15) x),
      'refs',    (select coalesce(jsonb_agg(jsonb_build_array(ref, n) order by n desc), '[]') from (select coalesce(ref, '') ref, count(*) n from v where kind = 'view' and new_visit group by 1 order by n desc limit 12) x),
      'devices', (select coalesce(jsonb_object_agg(coalesce(device, 'unknown'), n), '{}') from (select device, count(*) n from v where kind = 'view' and new_visit group by device) x),
      'langs',   (select coalesce(jsonb_object_agg(coalesce(lang, 'en'), n), '{}') from (select lang, count(*) n from v where kind = 'view' and new_visit group by lang) x),
      'products',(select coalesce(jsonb_agg(jsonb_build_array(item, n) order by n desc), '[]') from (select item, count(*) n from v where kind = 'product' and item is not null group by item order by n desc limit 10) x),
      'wa_pages',(select coalesce(jsonb_agg(jsonb_build_array(path, n) order by n desc), '[]') from (select path, count(*) n from v where kind = 'wa' group by path order by n desc limit 8) x)
    ));
end; $$;

grant execute on function public.track(jsonb), public.admin_stats(text, int) to anon, authenticated;

-- ===================== update 008 =====================
-- CHIDAOBA update 008: the spring 2027 BJJ and grappling camp at the Ilia Gabliani Sports Complex.
-- Paste into Supabase > SQL Editor and run once. Running it again changes nothing.
-- Dates, prices and coaches are added later in Admin > Camps (Edit this camp).
-- Until it has a package with a price, the camp page shows "Dates and prices coming soon" and an email signup.

insert into public.camps (
  slug, title, discipline, status, featured,
  city, country, venue, venue_key, level,
  summary, description,
  currency, deposit_pct,
  included, coaches, ka
) values (
  'bjj-grappling-spring-2027',
  'BJJ and Grappling Camp, Spring 2027',
  'bjj', 'published', true,
  'Mulakhi, Svaneti', 'Georgia', 'Ilia Gabliani Sports Complex', 'mulakhi', 'All levels',
  'BJJ and no-gi grappling in the mountains of Svaneti, with training, accommodation and meals at the Ilia Gabliani Sports Complex.',
  'Our first BJJ and grappling camp takes place in spring 2027 at the Ilia Gabliani Sports Complex in Mulakhi, Upper Svaneti.

Training is on the tatami in the complex''s 800 m² hall, with accommodation and three meals a day in the same building.

Dates, prices and coaches will be announced here first. Leave your email below to hear as soon as registration opens.',
  'EUR', 0,
  '["Training sessions", "Accommodation at the complex", "Three meals a day"]'::jsonb,
  '[]'::jsonb,
  jsonb_build_object(
    'title', 'BJJ და გრეპლინგის ბანაკი, გაზაფხული 2027',
    'summary', 'BJJ და no-gi გრეპლინგი სვანეთის მთებში, ვარჯიშით, საცხოვრებლითა და კვებით ილია გაბლიანის სახელობის სპორტულ კომპლექსში.',
    'description', 'ჩვენი პირველი BJJ და გრეპლინგის ბანაკი 2027 წლის გაზაფხულზე, ილია გაბლიანის სახელობის სპორტულ კომპლექსში, მულახში (ზემო სვანეთი) გაიმართება.

ვარჯიში ტატამზე, კომპლექსის 800 მ² დარბაზში ჩატარდება. საცხოვრებელი და სამჯერადი კვება იმავე შენობაშია.

თარიღებს, ფასებსა და მწვრთნელებს პირველად აქ გამოვაქვეყნებთ. დატოვეთ ელფოსტა ქვემოთ და შეგატყობინებთ, როგორც კი რეგისტრაცია გაიხსნება.',
    'level', 'ყველა დონე',
    'included', '["სავარჯიშო სესიები", "საცხოვრებელი კომპლექსში", "სამჯერადი კვება"]'::jsonb
  )
)
on conflict (slug) do nothing;

-- ===================== update 009 =====================
-- CHIDAOBA update 009: a "dates text" for camps without exact dates yet, and the spring camp's 40 places.
-- Paste into Supabase > SQL Editor and run once. Running it again changes nothing.

alter table public.camps add column if not exists dates_note text;  -- e.g. "Spring 2027", shown until start_date is set

update public.camps
   set dates_note = 'Spring 2027',
       capacity   = 40,
       ka         = ka || jsonb_build_object('dates_note', 'გაზაფხული 2027')
 where slug = 'bjj-grappling-spring-2027';

-- ===================== update 010 =====================
-- CHIDAOBA update 010: questions, "What to bring", age and who it suits, for the spring 2027 BJJ camp.
-- Paste into Supabase > SQL Editor and run once, after updates 008 and 009. Running it again gives the same result.
-- Everything here can be edited later in Admin > Camps > Edit.

update public.camps set
  age_min = 14,
  fit_for = '["Beginners who train regularly", "Experienced BJJ and grappling athletes", "Teenagers from 14, with a parent waiver"]'::jsonb,
  excluded = '["Flights and travel to Svaneti", "Travel and medical insurance"]'::jsonb,
  bring = '[
    {"item": "BJJ gi", "item_ka": "BJJ კიმონო", "shop": "bjj-gi"},
    {"item": "Rashguard", "item_ka": "რაშგარდი", "shop": "rashguard-short-sleeve"},
    {"item": "Fight shorts or spats", "item_ka": "შორტები ან სპატსი", "shop": "fight-shorts"},
    {"item": "Slides for off the mat", "item_ka": "ჩუსტები ტატამის გარეთ", "shop": "slides"},
    {"item": "Water bottle", "item_ka": "წყლის ბოთლი", "shop": "water-bottle"},
    {"item": "Mouthguard", "item_ka": "კბილების დამცავი", "shop": "mouthguard"},
    {"item": "Warm layers and a rain jacket", "item_ka": "თბილი ტანსაცმელი და საწვიმარი"},
    {"item": "Your signed waiver", "item_ka": "ხელმოწერილი ფორმა"},
    {"item": "Any personal medication", "item_ka": "პირადი მედიკამენტები"}
  ]'::jsonb,
  faq = '[
    {"q": "Is this camp for beginners?",
     "a": "Yes, it is open to all levels. Tell us your experience when you request a spot so we can plan groups and training partners.",
     "q_ka": "ეს ბანაკი დამწყებებისთვისაც არის?",
     "a_ka": "დიახ, ბანაკი ყველა დონისთვისაა. ადგილის მოთხოვნისას მიუთითეთ თქვენი გამოცდილება, რომ ჯგუფები და პარტნიორები დავგეგმოთ."},
    {"q": "Is it gi or no-gi?",
     "a": "Both. Bring a gi, and a rashguard with shorts or spats for the no-gi sessions.",
     "q_ka": "კიმონოთი თუ კიმონოს გარეშე?",
     "a_ka": "ორივე. თან იქონიეთ კიმონო, და no-gi ვარჯიშებისთვის რაშგარდი შორტებით ან სპატსით."},
    {"q": "Can teenagers join?",
     "a": "Yes, from 14 years old, with the under 18 waiver signed by a parent or guardian. It includes permission to travel and stay with CHIDAOBA during the camp. Younger children cannot join this camp.",
     "q_ka": "შეუძლიათ მოზარდებს მონაწილეობა?",
     "a_ka": "დიახ, 14 წლიდან, მშობლის ან მეურვის მიერ ხელმოწერილი 18 წლამდე ფორმით. ის მოიცავს ნებართვას, რომ ბანაკის დროს CHIDAOBA-სთან ერთად იმგზავროს და დარჩეს. უმცროსი ასაკის ბავშვები ამ ბანაკში ვერ მიიღებენ მონაწილეობას."},
    {"q": "How do I get to Mulakhi?",
     "a": "Mulakhi is in Upper Svaneti, about half an hour by road from Mestia. You can reach Mestia by a short flight from Tbilisi or by road from Kutaisi or Zugdidi. We send travel details and transfer options to everyone registered.",
     "q_ka": "როგორ ჩავიდე მულახში?",
     "a_ka": "მულახი ზემო სვანეთშია, მესტიიდან დაახლოებით ნახევარი საათის სავალზე. მესტიაში ჩასვლა შეიძლება თბილისიდან მოკლე ფრენით ან გზით ქუთაისიდან ან ზუგდიდიდან. რეგისტრირებულ მონაწილეებს მგზავრობის დეტალებსა და ტრანსფერის ვარიანტებს გავუგზავნით."},
    {"q": "What is the weather like in spring?",
     "a": "Spring in the mountains is cool and can change quickly. Bring warm layers, a rain jacket and good walking shoes.",
     "q_ka": "როგორი ამინდია გაზაფხულზე?",
     "a_ka": "გაზაფხულზე მთაში გრილა და ამინდი სწრაფად იცვლება. თან იქონიეთ თბილი ტანსაცმელი, საწვიმარი და კომფორტული ფეხსაცმელი."},
    {"q": "What if I cancel?",
     "a": "If you cancel 60 days or more before the camp starts, we refund 80% of what you paid. From 59 to 30 days before, we refund 50%. Less than 30 days before, there is no refund. You can give your place to someone else at any time at no cost. If we cancel the camp, you get a full refund.",
     "q_ka": "რა ხდება, თუ გავაუქმებ?",
     "a_ka": "თუ ბანაკის დაწყებამდე 60 ან მეტი დღით ადრე გააუქმებთ, გადახდილი თანხის 80%-ს დაგიბრუნებთ. 59-დან 30 დღემდე ადრე 50%-ს დაგიბრუნებთ. 30 დღეზე ნაკლები დარჩენისას თანხა არ ბრუნდება. ადგილის სხვისთვის გადაცემა ნებისმიერ დროს უფასოა. თუ ბანაკს ჩვენ გავაუქმებთ, თანხას სრულად დაგიბრუნებთ."},
    {"q": "Do I need insurance?",
     "a": "We strongly recommend travel insurance that covers sports injuries. Medical costs are not included in the camp price.",
     "q_ka": "მჭირდება დაზღვევა?",
     "a_ka": "გირჩევთ სამოგზაურო დაზღვევას, რომელიც სპორტულ ტრავმებს ფარავს. სამედიცინო ხარჯები ბანაკის ფასში არ შედის."}
  ]'::jsonb,
  ka = ka || jsonb_build_object(
    'fit_for', '["დამწყებები, რომლებიც რეგულარულად ვარჯიშობენ", "გამოცდილი BJJ და გრეპლინგის სპორტსმენები", "მოზარდები 14 წლიდან, მშობლის ფორმით"]'::jsonb,
    'excluded', '["ფრენა და მგზავრობა სვანეთამდე", "სამოგზაურო და სამედიცინო დაზღვევა"]'::jsonb)
where slug = 'bjj-grappling-spring-2027';

-- ===================== update 011 =====================
-- CHIDAOBA update 011: "A day at camp" for the spring 2027 BJJ camp.
-- Paste into Supabase > SQL Editor and run once, after updates 008 to 010. Running it again gives the same result.
-- Edit it any time in Admin > Camps > Edit > Programme > Schedule (one line per item: "07:30 Title | description").

update public.camps
   set schedule = $json$[
 {
  "day": "A typical day",
  "day_ka": "ტიპური დღე",
  "items": [
   {
    "time": "07:00",
    "title": "Wake up",
    "note": "Morning in a mountain village, with the peaks of Svaneti outside the window.",
    "title_ka": "გაღვიძება",
    "note_ka": "დილა მთის სოფელში, ფანჯრიდან სვანეთის მწვერვალები ჩანს."
   },
   {
    "time": "07:30",
    "title": "Morning run in the mountains",
    "note": "An easy run or brisk walk on the village roads to wake the body up. Everyone goes at their own pace.",
    "title_ka": "დილის სირბილი მთაში",
    "note_ka": "მსუბუქი სირბილი ან სწრაფი სიარული სოფლის გზებზე, რომ სხეული გაიღვიძოს. ყველა საკუთარი ტემპით მიდის."
   },
   {
    "time": "08:30",
    "title": "Breakfast",
    "note": "A full breakfast together in the dining hall.",
    "title_ka": "საუზმე",
    "note_ka": "სრული საუზმე ერთად, სასადილო დარბაზში."
   },
   {
    "time": "10:00",
    "title": "Strength and conditioning",
    "note": "Physical training in the gym or outside: strength, mobility and the conditioning grappling needs.",
    "title_ka": "ძალა და ფიზიკური მომზადება",
    "note_ka": "ფიზიკური ვარჯიში დარბაზში ან გარეთ: ძალა, მოქნილობა და გრეპლინგისთვის საჭირო გამძლეობა."
   },
   {
    "time": "12:00",
    "title": "Rest",
    "note": "Shower, stretch, sleep or sit in the sun with a view of the mountains.",
    "title_ka": "დასვენება",
    "note_ka": "შხაპი, გაწელვა, ძილი ან მზეზე ჯდომა მთების ხედით."
   },
   {
    "time": "13:30",
    "title": "Lunch",
    "note": "Georgian food, made fresh at the complex. Time to eat well and recover.",
    "title_ka": "სადილი",
    "note_ka": "ქართული კერძები, კომპლექსში ახლად მომზადებული. დრო, რომ კარგად ჭამოთ და აღდგეთ."
   },
   {
    "time": "16:00",
    "title": "Main session: BJJ and grappling",
    "note": "The heart of the day on the tatami: technique, drilling and positional sparring with the camp coaches.",
    "title_ka": "მთავარი ვარჯიში: BJJ და გრეპლინგი",
    "note_ka": "დღის მთავარი ნაწილი ტატამზე: ტექნიკა, ილეთების დამუშავება და პოზიციური სპარინგი ბანაკის მწვრთნელებთან."
   },
   {
    "time": "18:00",
    "title": "Open mat or recovery",
    "note": "More rounds for those who want them. Stretching and the pool for those who need a break.",
    "title_ka": "თავისუფალი ტატამი ან აღდგენა",
    "note_ka": "დამატებითი რაუნდები მსურველებისთვის. გაწელვა და აუზი მათთვის, ვისაც დასვენება სჭირდება."
   },
   {
    "time": "19:30",
    "title": "Dinner",
    "note": "Everyone at one table. Stories from the mat, and training partners turning into friends.",
    "title_ka": "ვახშამი",
    "note_ka": "ყველა ერთ მაგიდასთან. ტატამის ამბები და სავარჯიშო პარტნიორები, რომლებიც მეგობრები ხდებიან."
   },
   {
    "time": "21:00",
    "title": "Evening together",
    "note": "Football on the mini stadium, the climbing wall, games, or a walk under the stars.",
    "title_ka": "საღამო ერთად",
    "note_ka": "ფეხბურთი მინი სტადიონზე, საცოცი კედელი, თამაშები ან სეირნობა ვარსკვლავების ქვეშ."
   },
   {
    "time": "23:00",
    "title": "Lights out",
    "note": "Sleep well. Tomorrow starts early.",
    "title_ka": "ძილი",
    "note_ka": "კარგად დაისვენეთ. ხვალ ადრე ვიწყებთ."
   }
  ]
 }
]$json$::jsonb
 where slug = 'bjj-grappling-spring-2027';
-- CHIDAOBA update 013: the camp FAQ now says insurance is required to enter Georgia (law in force since 1 Jan 2026).
-- Safe to run more than once.
update public.camps c
   set faq = (
     select jsonb_agg(
       case when item->>'q' = 'Do I need insurance?' then item || jsonb_build_object(
         'a', 'Yes, if you come from abroad. Since 1 January 2026 Georgia requires every foreign visitor to have health and accident insurance for the whole stay, with cover of at least 30,000 GEL. Choose a policy that also covers sports injuries. Medical costs are not included in the camp price.',
         'a_ka', 'დიახ, თუ უცხოეთიდან ჩამოდიხართ. 2026 წლის 1 იანვრიდან საქართველოში შემოსვლისას ყველა უცხოელ ვიზიტორს მოეთხოვება ჯანმრთელობისა და უბედური შემთხვევის დაზღვევა ყოფნის მთელ პერიოდზე, არანაკლებ 30 000 ლარის ლიმიტით. აირჩიეთ პოლისი, რომელიც სპორტულ ტრავმებსაც ფარავს. სამედიცინო ხარჯები ბანაკის ფასში არ შედის.')
       else item end order by ord)
     from jsonb_array_elements(c.faq) with ordinality as t(item, ord))
 where jsonb_typeof(c.faq) = 'array' and c.faq @> '[{"q": "Do I need insurance?"}]';


-- ===== update 014 =====
-- CHIDAOBA update 014: "I'm interested" form on the camps page, and the camp FAQ on insurance.
-- Safe to run more than once.

-- A short form: name, WhatsApp number, which camp. It lands in Messages in the admin panel.
create or replace function public.camp_interest(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_name  text := left(trim(coalesce(p->>'name', '')), 120);
        v_phone text := left(trim(coalesce(p->>'phone', '')), 40);
        v_email text := lower(trim(coalesce(p->>'email', '')));
        v_camp  text := left(trim(coalesce(p->>'camp', '')), 160);
        v_note  text := left(trim(coalesce(p->>'message', '')), 1000);
begin
  if v_name = '' then
    return jsonb_build_object('error', 'Please fill in your name.');
  end if;
  if length(regexp_replace(v_phone, '[^0-9]', '', 'g')) < 7 then
    return jsonb_build_object('error', 'Please enter your WhatsApp number with the country code.');
  end if;
  if v_email <> '' and v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('error', 'Please enter a valid email address.');
  end if;
  if coalesce(p->>'consent', '') not in ('true', 'yes', '1') then
    return jsonb_build_object('error', 'Please accept the privacy notice.');
  end if;
  if (select count(*) from public.messages
       where regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g') = regexp_replace(v_phone, '[^0-9]', '', 'g')
         and created_at > now() - interval '1 hour') >= 5 then
    return jsonb_build_object('error', 'Too many messages. Please try again later or write to us on WhatsApp.');
  end if;
  insert into public.messages (name, email, phone, topic, message, lang)
  values (v_name, v_email, v_phone, 'Camp interest',
          'Interested in: ' || (case when v_camp = '' then 'Any camp' else v_camp end) || (case when v_note = '' then '' else E'\n' || v_note end),
          left(p->>'lang', 5));
  return jsonb_build_object('ok', true);
end; $$;
revoke all on function public.camp_interest(jsonb) from public;
grant execute on function public.camp_interest(jsonb) to anon, authenticated;

-- Camp FAQ: the camp strongly recommends insurance; the entry rules are mentioned as something to check.
update public.camps c
   set faq = (
     select jsonb_agg(
       case when item->>'q' = 'Do I need insurance?' then item || jsonb_build_object(
         'a', 'We strongly recommend travel insurance that covers sports injuries. Medical costs are not included in the camp price. Georgia''s entry rules also call for health and accident cover of at least 30,000 GEL for foreign visitors, so check them before you fly.',
         'a_ka', 'გირჩევთ სამოგზაურო დაზღვევას, რომელიც სპორტულ ტრავმებს ფარავს. სამედიცინო ხარჯები ბანაკის ფასში არ შედის. საქართველოში შემოსვლის წესები უცხოელი ვიზიტორებისგან ასევე ითხოვს ჯანმრთელობისა და უბედური შემთხვევის დაზღვევას არანაკლებ 30 000 ლარის ლიმიტით, ამიტომ გამგზავრებამდე გადაამოწმეთ.')
       else item end order by ord)
     from jsonb_array_elements(c.faq) with ordinality as t(item, ord))
 where jsonb_typeof(c.faq) = 'array' and c.faq @> '[{"q": "Do I need insurance?"}]';

-- Meals: three to four a day (text of the camp, English and Georgian).
update public.camps
   set description = replace(description, 'three meals a day', 'three to four meals a day'),
       included    = replace(included::text, 'Three meals a day', 'Three to four meals a day')::jsonb,
       ka          = replace(ka::text, 'სამჯერადი კვება', 'დღეში 3-4 კვება')::jsonb
 where description like '%three meals a day%' or included::text like '%Three meals a day%' or ka::text like '%სამჯერადი კვება%';


-- ===== update 015 =====
-- CHIDAOBA update 015: the "I'm interested" form also asks country, experience, belt, club and why the person wants to come.
-- Safe to run more than once.
create or replace function public.camp_interest(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_name  text := left(trim(coalesce(p->>'name', '')), 120);
        v_phone text := left(trim(coalesce(p->>'phone', '')), 40);
        v_email text := lower(trim(coalesce(p->>'email', '')));
        v_camp  text := left(trim(coalesce(p->>'camp', '')), 160);
        v_note  text := left(trim(coalesce(p->>'message', '')), 1500);
        v_ctry  text := left(trim(coalesce(p->>'country', '')), 80);
        v_exp   text := left(trim(coalesce(p->>'experience', '')), 60);
        v_level text := left(trim(coalesce(p->>'level', '')), 60);
        v_club  text := left(trim(coalesce(p->>'club', '')), 120);
        v_msg   text;
begin
  if v_name = '' then
    return jsonb_build_object('error', 'Please fill in your name.');
  end if;
  if length(regexp_replace(v_phone, '[^0-9]', '', 'g')) < 7 then
    return jsonb_build_object('error', 'Please enter your WhatsApp number with the country code.');
  end if;
  if v_email <> '' and v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('error', 'Please enter a valid email address.');
  end if;
  if coalesce(p->>'consent', '') not in ('true', 'yes', '1') then
    return jsonb_build_object('error', 'Please accept the privacy notice.');
  end if;
  if (select count(*) from public.messages
       where regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g') = regexp_replace(v_phone, '[^0-9]', '', 'g')
         and created_at > now() - interval '1 hour') >= 5 then
    return jsonb_build_object('error', 'Too many messages. Please try again later or write to us on WhatsApp.');
  end if;
  v_msg := 'Interested in: ' || (case when v_camp = '' then 'Any camp' else v_camp end)
        || (case when v_ctry  = '' then '' else E'\nCountry: ' || v_ctry end)
        || (case when v_exp   = '' then '' else E'\nExperience: ' || v_exp end)
        || (case when v_level = '' then '' else E'\nBelt / level: ' || v_level end)
        || (case when v_club  = '' then '' else E'\nClub: ' || v_club end)
        || (case when v_note  = '' then '' else E'\nWhy: ' || v_note end);
  insert into public.messages (name, email, phone, topic, message, lang)
  values (v_name, v_email, v_phone, 'Camp interest', v_msg, left(p->>'lang', 5));
  return jsonb_build_object('ok', true);
end; $$;
revoke all on function public.camp_interest(jsonb) from public;
grant execute on function public.camp_interest(jsonb) to anon, authenticated;


-- ===== update 016 =====
-- CHIDAOBA update 016: a designed welcome email and a real unsubscribe link.
-- Safe to run more than once.

-- every subscriber gets a private unsubscribe code (used only in the link in their emails)
alter table public.subscribers add column if not exists unsub_token uuid not null default gen_random_uuid();
create unique index if not exists subscribers_unsub_token_idx on public.subscribers(unsub_token);

-- the unsubscribe page calls this: {"t": code} unsubscribes, {"t": code, "again": true} subscribes again
create or replace function public.unsubscribe(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_t uuid; v_n int;
begin
  begin v_t := (p->>'t')::uuid; exception when others then v_t := null; end;
  if v_t is null then return jsonb_build_object('error', 'This link is not valid.'); end if;
  update public.subscribers
     set status = case when coalesce(p->>'again', '') in ('true', 'yes', '1') then 'active' else 'unsubscribed' end
   where unsub_token = v_t;
  get diagnostics v_n = row_count;
  if v_n = 0 then return jsonb_build_object('error', 'This link is not valid.'); end if;
  return jsonb_build_object('ok', true);
end; $$;
revoke all on function public.unsubscribe(jsonb) from public;
grant execute on function public.unsubscribe(jsonb) to anon, authenticated;

-- the email, in English or Georgian
create or replace function public.welcome_email(s public.subscribers) returns jsonb
language plpgsql stable set search_path = public as $$
declare ka boolean := coalesce(s.lang, 'en') = 'ka';
        site text := case when ka then 'https://chidaoba.com/ka' else 'https://chidaoba.com' end;
        unsub text := site || '/unsubscribe/?t=' || s.unsub_token::text;
        t_subject text; t_h text; t_p1 text; t_p2 text; t_btn text; t_q text; t_why text; t_un text; html text;
begin
  if ka then
    t_subject := 'მოგესალმებით CHIDAOBA-ში';
    t_h   := 'მადლობა გამოწერისთვის';
    t_p1  := 'ახალი ბანაკისა და ახალი პროდუქციის შესახებ პირველი თქვენ შეიტყობთ.';
    t_p2  := 'წელიწადში რამდენიმე წერილს გამოგიგზავნით.';
    t_btn := 'ბანაკების ნახვა';
    t_q   := 'კითხვა გაქვთ? უპასუხეთ ამ წერილს ან მოგვწერეთ WhatsApp-ზე: +995 595 606 670.';
    t_why := 'ამ წერილს იღებთ, რადგან chidaoba.com-ზე გამოიწერეთ სიახლეები.';
    t_un  := 'გამოწერის გაუქმება';
  else
    t_subject := 'Welcome to CHIDAOBA';
    t_h   := 'Thank you for signing up';
    t_p1  := 'You will be the first to hear when a new camp opens and when new products arrive.';
    t_p2  := 'We send a few emails a year.';
    t_btn := 'See the camps';
    t_q   := 'Questions? Reply to this email or write to us on WhatsApp: +995 595 606 670.';
    t_why := 'You receive this email because you signed up at chidaoba.com.';
    t_un  := 'Unsubscribe';
  end if;
  html :=
    '<div style="margin:0;padding:24px 12px;background:#F2F1EC">'
 || '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;font-family:Arial,Helvetica,sans-serif;color:#1E1E1E">'
 || '<tr><td style="background:#1E1E1E;border-radius:18px 18px 0 0;padding:26px 32px">'
 || '<a href="' || site || '/" style="color:#F2F1EC;text-decoration:none;font-size:20px;font-weight:bold;letter-spacing:3px">CHIDAOBA</a></td></tr>'
 || '<tr><td style="background:#FFFFFF;border-radius:0 0 18px 18px;padding:34px 32px 30px">'
 || '<h1 style="margin:0 0 16px;font-size:24px;line-height:1.25;color:#1E1E1E">' || t_h || '</h1>'
 || '<p style="margin:0 0 10px;font-size:16px;line-height:1.6">' || t_p1 || '</p>'
 || '<p style="margin:0 0 26px;font-size:16px;line-height:1.6">' || t_p2 || '</p>'
 || '<a href="' || site || '/camps/" style="display:inline-block;background:#B5212F;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:14px 26px;border-radius:999px">' || t_btn || '</a>'
 || '<p style="margin:28px 0 0;padding-top:20px;border-top:1px solid #E4E2DA;font-size:14px;line-height:1.6;color:#55554F">' || t_q || '</p>'
 || '</td></tr>'
 || '<tr><td style="padding:18px 32px 0;font-size:12px;line-height:1.6;color:#77776F">' || t_why
 || ' <a href="' || unsub || '" style="color:#77776F;text-decoration:underline">' || t_un || '</a>'
 || '<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#77776F">@chidaobaculture</a> &nbsp; <a href="' || site || '/" style="color:#77776F">chidaoba.com</a></td></tr>'
 || '</table></div>';
  return jsonb_build_object('subject', t_subject, 'html', html, 'unsubscribe', unsub);
end; $$;

-- send it right after a new signup is saved (now with the unsubscribe link in the email headers too)
create or replace function public.send_welcome() returns trigger
language plpgsql security definer set search_path = public, extensions as $$
declare k text; m public.mail_settings; e jsonb;
begin
  select * into m from public.mail_settings where id = 1;
  if m is null or not m.enabled then return new; end if;
  select decrypted_secret into k from vault.decrypted_secrets where name = 'resend_api_key' limit 1;
  if k is null then return new; end if;                       -- no key yet: do nothing
  if (select count(*) from public.subscribers where welcomed_at > now() - interval '1 hour') >= 60 then return new; end if;
  e := public.welcome_email(new);
  perform net.http_post(
    url := 'https://api.resend.com/emails',
    headers := jsonb_build_object('Authorization', 'Bearer ' || k, 'Content-Type', 'application/json'),
    body := jsonb_build_object('from', m.from_addr, 'to', jsonb_build_array(new.email), 'reply_to', m.reply_to,
                               'subject', e->>'subject', 'html', e->>'html',
                               'headers', jsonb_build_object('List-Unsubscribe', '<' || (e->>'unsubscribe') || '>')));
  update public.subscribers set welcomed_at = now() where id = new.id;
  return new;
exception when others then
  return new;                                                  -- never block a signup because of email
end; $$;


-- ===== update 017 =====
-- CHIDAOBA update 017: "Why do you want to come?" is required on the interest form.
-- Safe to run more than once.
create or replace function public.camp_interest(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_name  text := left(trim(coalesce(p->>'name', '')), 120);
        v_phone text := left(trim(coalesce(p->>'phone', '')), 40);
        v_email text := lower(trim(coalesce(p->>'email', '')));
        v_camp  text := left(trim(coalesce(p->>'camp', '')), 160);
        v_note  text := left(trim(coalesce(p->>'message', '')), 1500);
        v_ctry  text := left(trim(coalesce(p->>'country', '')), 80);
        v_exp   text := left(trim(coalesce(p->>'experience', '')), 60);
        v_level text := left(trim(coalesce(p->>'level', '')), 60);
        v_club  text := left(trim(coalesce(p->>'club', '')), 120);
        v_msg   text;
begin
  if v_name = '' then
    return jsonb_build_object('error', 'Please fill in your name.');
  end if;
  if length(regexp_replace(v_phone, '[^0-9]', '', 'g')) < 7 then
    return jsonb_build_object('error', 'Please enter your WhatsApp number with the country code.');
  end if;
  if v_email <> '' and v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('error', 'Please enter a valid email address.');
  end if;
  if length(v_note) < 10 then
    return jsonb_build_object('error', 'Please tell us why you want to come.');
  end if;
  if coalesce(p->>'consent', '') not in ('true', 'yes', '1') then
    return jsonb_build_object('error', 'Please accept the privacy notice.');
  end if;
  if (select count(*) from public.messages
       where regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g') = regexp_replace(v_phone, '[^0-9]', '', 'g')
         and created_at > now() - interval '1 hour') >= 5 then
    return jsonb_build_object('error', 'Too many messages. Please try again later or write to us on WhatsApp.');
  end if;
  v_msg := 'Interested in: ' || (case when v_camp = '' then 'Any camp' else v_camp end)
        || (case when v_ctry  = '' then '' else E'\nCountry: ' || v_ctry end)
        || (case when v_exp   = '' then '' else E'\nExperience: ' || v_exp end)
        || (case when v_level = '' then '' else E'\nBelt / level: ' || v_level end)
        || (case when v_club  = '' then '' else E'\nClub: ' || v_club end)
        || (case when v_note  = '' then '' else E'\nWhy: ' || v_note end);
  insert into public.messages (name, email, phone, topic, message, lang)
  values (v_name, v_email, v_phone, 'Camp interest', v_msg, left(p->>'lang', 5));
  return jsonb_build_object('ok', true);
end; $$;
revoke all on function public.camp_interest(jsonb) from public;
grant execute on function public.camp_interest(jsonb) to anon, authenticated;


-- ===== update 018 =====
-- CHIDAOBA update 018: email is required on the interest form.
-- Safe to run more than once.
create or replace function public.camp_interest(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_name  text := left(trim(coalesce(p->>'name', '')), 120);
        v_phone text := left(trim(coalesce(p->>'phone', '')), 40);
        v_email text := lower(trim(coalesce(p->>'email', '')));
        v_camp  text := left(trim(coalesce(p->>'camp', '')), 160);
        v_note  text := left(trim(coalesce(p->>'message', '')), 1500);
        v_ctry  text := left(trim(coalesce(p->>'country', '')), 80);
        v_exp   text := left(trim(coalesce(p->>'experience', '')), 60);
        v_level text := left(trim(coalesce(p->>'level', '')), 60);
        v_club  text := left(trim(coalesce(p->>'club', '')), 120);
        v_msg   text;
begin
  if v_name = '' then
    return jsonb_build_object('error', 'Please fill in your name.');
  end if;
  if length(regexp_replace(v_phone, '[^0-9]', '', 'g')) < 7 then
    return jsonb_build_object('error', 'Please enter your WhatsApp number with the country code.');
  end if;
  if v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('error', 'Please enter a valid email address.');
  end if;
  if length(v_note) < 10 then
    return jsonb_build_object('error', 'Please tell us why you want to come.');
  end if;
  if coalesce(p->>'consent', '') not in ('true', 'yes', '1') then
    return jsonb_build_object('error', 'Please accept the privacy notice.');
  end if;
  if (select count(*) from public.messages
       where regexp_replace(coalesce(phone, ''), '[^0-9]', '', 'g') = regexp_replace(v_phone, '[^0-9]', '', 'g')
         and created_at > now() - interval '1 hour') >= 5 then
    return jsonb_build_object('error', 'Too many messages. Please try again later or write to us on WhatsApp.');
  end if;
  v_msg := 'Interested in: ' || (case when v_camp = '' then 'Any camp' else v_camp end)
        || (case when v_ctry  = '' then '' else E'\nCountry: ' || v_ctry end)
        || (case when v_exp   = '' then '' else E'\nExperience: ' || v_exp end)
        || (case when v_level = '' then '' else E'\nBelt / level: ' || v_level end)
        || (case when v_club  = '' then '' else E'\nClub: ' || v_club end)
        || (case when v_note  = '' then '' else E'\nWhy: ' || v_note end);
  insert into public.messages (name, email, phone, topic, message, lang)
  values (v_name, v_email, v_phone, 'Camp interest', v_msg, left(p->>'lang', 5));
  return jsonb_build_object('ok', true);
end; $$;
revoke all on function public.camp_interest(jsonb) from public;
grant execute on function public.camp_interest(jsonb) to anon, authenticated;
-- 019: simpler welcome email: short thank-you line and two buttons (Camps, Shop).
-- Safe to run twice (replaces the function).
create or replace function public.welcome_email(s public.subscribers) returns jsonb
language plpgsql stable set search_path = public as $$
declare ka boolean := coalesce(s.lang, 'en') = 'ka';
        site text := case when ka then 'https://chidaoba.com/ka' else 'https://chidaoba.com' end;
        unsub text := site || '/unsubscribe/?t=' || s.unsub_token::text;
        t_subject text; t_h text; t_p1 text; t_btn text; t_btn2 text; t_why text; t_un text; html text;
begin
  if ka then
    t_subject := 'მოგესალმებით CHIDAOBA-ში';
    t_h   := 'გმადლობთ';
    t_p1  := 'ახალი ბანაკების, სიახლეებისა და ახალი პროდუქციის შესახებ პირველი თქვენ შეიტყობთ.';
    t_btn := 'ბანაკები';
    t_btn2 := 'მაღაზია';
    t_why := 'ამ წერილს იღებთ, რადგან chidaoba.com-ზე გამოიწერეთ სიახლეები.';
    t_un  := 'გამოწერის გაუქმება';
  else
    t_subject := 'Welcome to CHIDAOBA';
    t_h   := 'Thank you';
    t_p1  := 'You will be the first to hear about upcoming camps, news and new merch drops.';
    t_btn := 'Camps';
    t_btn2 := 'Shop';
    t_why := 'You receive this email because you signed up at chidaoba.com.';
    t_un  := 'Unsubscribe';
  end if;
  html :=
    '<div style="margin:0;padding:24px 12px;background:#F2F1EC">'
 || '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;font-family:Arial,Helvetica,sans-serif;color:#1E1E1E">'
 || '<tr><td style="background:#1E1E1E;border-radius:18px 18px 0 0;padding:26px 32px">'
 || '<a href="' || site || '/" style="color:#F2F1EC;text-decoration:none;font-size:20px;font-weight:bold;letter-spacing:3px">CHIDAOBA</a></td></tr>'
 || '<tr><td style="background:#FFFFFF;border-radius:0 0 18px 18px;padding:34px 32px 24px">'
 || '<h1 style="margin:0 0 14px;font-size:28px;line-height:1.2;color:#1E1E1E">' || t_h || '</h1>'
 || '<p style="margin:0 0 28px;font-size:17px;line-height:1.6">' || t_p1 || '</p>'
 || '<div style="font-size:0;line-height:0">'
 || '<a href="' || site || '/camps/" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;min-width:72px;text-align:center;background:#B5212F;border:2px solid #B5212F;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || t_btn || '</a>'
 || '<a href="' || site || '/shop/" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;min-width:72px;text-align:center;background:#1E1E1E;border:2px solid #1E1E1E;color:#F2F1EC;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || t_btn2 || '</a>'
 || '</div>'
 || '</td></tr>'
 || '<tr><td style="padding:18px 32px 0;font-size:12px;line-height:1.6;color:#77776F">' || t_why
 || ' <a href="' || unsub || '" style="color:#77776F;text-decoration:underline">' || t_un || '</a>'
 || '<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#77776F">@chidaobaculture</a> &nbsp; <a href="' || site || '/" style="color:#77776F">chidaoba.com</a></td></tr>'
 || '</table></div>';
  return jsonb_build_object('subject', t_subject, 'html', html, 'unsubscribe', unsub);
end; $$;
-- 020: welcome email shows the CHIDAOBA logo (image hosted on the site) in the black bar.
-- Safe to run twice (replaces the function).
create or replace function public.welcome_email(s public.subscribers) returns jsonb
language plpgsql stable set search_path = public as $$
declare ka boolean := coalesce(s.lang, 'en') = 'ka';
        site text := case when ka then 'https://chidaoba.com/ka' else 'https://chidaoba.com' end;
        unsub text := site || '/unsubscribe/?t=' || s.unsub_token::text;
        t_subject text; t_h text; t_p1 text; t_btn text; t_btn2 text; t_why text; t_un text; html text;
begin
  if ka then
    t_subject := 'მოგესალმებით CHIDAOBA-ში';
    t_h   := 'გმადლობთ';
    t_p1  := 'ახალი ბანაკების, სიახლეებისა და ახალი პროდუქციის შესახებ პირველი თქვენ შეიტყობთ.';
    t_btn := 'ბანაკები';
    t_btn2 := 'მაღაზია';
    t_why := 'ამ წერილს იღებთ, რადგან chidaoba.com-ზე გამოიწერეთ სიახლეები.';
    t_un  := 'გამოწერის გაუქმება';
  else
    t_subject := 'Welcome to CHIDAOBA';
    t_h   := 'Thank you';
    t_p1  := 'You will be the first to hear about upcoming camps, news and new merch drops.';
    t_btn := 'Camps';
    t_btn2 := 'Shop';
    t_why := 'You receive this email because you signed up at chidaoba.com.';
    t_un  := 'Unsubscribe';
  end if;
  html :=
    '<div style="margin:0;padding:24px 12px;background:#F2F1EC">'
 || '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;font-family:Arial,Helvetica,sans-serif;color:#1E1E1E">'
 || '<tr><td style="background:#1E1E1E;border-radius:18px 18px 0 0;padding:22px 32px">'
 || '<a href="' || site || '/" style="color:#F2F1EC;text-decoration:none;font-size:20px;font-weight:bold;letter-spacing:3px">'
 || '<img src="https://chidaoba.com/assets/img/email-logo.png" width="201" height="44" alt="CHIDAOBA" style="display:block;border:0;width:201px;height:44px;color:#F2F1EC;font-size:20px;font-weight:bold;letter-spacing:3px"></a></td></tr>'
 || '<tr><td style="background:#FFFFFF;border-radius:0 0 18px 18px;padding:34px 32px 24px">'
 || '<h1 style="margin:0 0 14px;font-size:28px;line-height:1.2;color:#1E1E1E">' || t_h || '</h1>'
 || '<p style="margin:0 0 28px;font-size:17px;line-height:1.6">' || t_p1 || '</p>'
 || '<div style="font-size:0;line-height:0">'
 || '<a href="' || site || '/camps/" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;min-width:72px;text-align:center;background:#B5212F;border:2px solid #B5212F;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || t_btn || '</a>'
 || '<a href="' || site || '/shop/" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;min-width:72px;text-align:center;background:#1E1E1E;border:2px solid #1E1E1E;color:#F2F1EC;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || t_btn2 || '</a>'
 || '</div>'
 || '</td></tr>'
 || '<tr><td style="padding:18px 32px 0;font-size:12px;line-height:1.6;color:#77776F">' || t_why
 || ' <a href="' || unsub || '" style="color:#77776F;text-decoration:underline">' || t_un || '</a>'
 || '<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#77776F">@chidaobaculture</a> &nbsp; <a href="' || site || '/" style="color:#77776F">chidaoba.com</a></td></tr>'
 || '</table></div>';
  return jsonb_build_object('subject', t_subject, 'html', html, 'unsubscribe', unsub);
end; $$;
-- 021: welcome email in the new brand colours (black #0A0A0A, white, red #E0201B).
-- Safe to run twice (replaces the function).
create or replace function public.welcome_email(s public.subscribers) returns jsonb
language plpgsql stable set search_path = public as $$
declare ka boolean := coalesce(s.lang, 'en') = 'ka';
        site text := case when ka then 'https://chidaoba.com/ka' else 'https://chidaoba.com' end;
        unsub text := site || '/unsubscribe/?t=' || s.unsub_token::text;
        t_subject text; t_h text; t_p1 text; t_btn text; t_btn2 text; t_why text; t_un text; html text;
begin
  if ka then
    t_subject := 'მოგესალმებით CHIDAOBA-ში';
    t_h   := 'გმადლობთ';
    t_p1  := 'ახალი ბანაკების, სიახლეებისა და ახალი პროდუქციის შესახებ პირველი თქვენ შეიტყობთ.';
    t_btn := 'ბანაკები';
    t_btn2 := 'მაღაზია';
    t_why := 'ამ წერილს იღებთ, რადგან chidaoba.com-ზე გამოიწერეთ სიახლეები.';
    t_un  := 'გამოწერის გაუქმება';
  else
    t_subject := 'Welcome to CHIDAOBA';
    t_h   := 'Thank you';
    t_p1  := 'You will be the first to hear about upcoming camps, news and new merch drops.';
    t_btn := 'Camps';
    t_btn2 := 'Shop';
    t_why := 'You receive this email because you signed up at chidaoba.com.';
    t_un  := 'Unsubscribe';
  end if;
  html :=
    '<div style="margin:0;padding:24px 12px;background:#F2F2F2">'
 || '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;font-family:Arial,Helvetica,sans-serif;color:#0A0A0A">'
 || '<tr><td style="background:#0A0A0A;border-radius:18px 18px 0 0;padding:22px 32px">'
 || '<a href="' || site || '/" style="color:#FFFFFF;text-decoration:none;font-size:20px;font-weight:bold;letter-spacing:3px">'
 || '<img src="https://chidaoba.com/assets/img/email-logo.png?v=2" width="201" height="44" alt="CHIDAOBA" style="display:block;border:0;width:201px;height:44px;color:#FFFFFF;font-size:20px;font-weight:bold;letter-spacing:3px"></a></td></tr>'
 || '<tr><td style="background:#FFFFFF;border-radius:0 0 18px 18px;padding:34px 32px 24px">'
 || '<h1 style="margin:0 0 14px;font-size:28px;line-height:1.2;color:#0A0A0A">' || t_h || '</h1>'
 || '<p style="margin:0 0 28px;font-size:17px;line-height:1.6">' || t_p1 || '</p>'
 || '<div style="font-size:0;line-height:0">'
 || '<a href="' || site || '/camps/" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;min-width:72px;text-align:center;background:#E0201B;border:2px solid #E0201B;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || t_btn || '</a>'
 || '<a href="' || site || '/shop/" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;min-width:72px;text-align:center;background:#0A0A0A;border:2px solid #0A0A0A;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || t_btn2 || '</a>'
 || '</div>'
 || '</td></tr>'
 || '<tr><td style="padding:18px 32px 0;font-size:12px;line-height:1.6;color:#767676">' || t_why
 || ' <a href="' || unsub || '" style="color:#767676;text-decoration:underline">' || t_un || '</a>'
 || '<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#767676">@chidaobaculture</a> &nbsp; <a href="' || site || '/" style="color:#767676">chidaoba.com</a></td></tr>'
 || '</table></div>';
  return jsonb_build_object('subject', t_subject, 'html', html, 'unsubscribe', unsub);
end; $$;
-- 022: welcome email sending made traceable, and sent to people who signed up before sending was switched on.
--  * welcome_send(id): sends the welcome email once, records the request id or the error.
--  * the signup trigger uses it; subscribe() also uses it when an address that never got the email signs up again.
--  * subscribe() now says whether the address was already on the list, so the site can show it.
-- Safe to run twice.

alter table public.subscribers add column if not exists welcome_req bigint;
alter table public.subscribers add column if not exists welcome_error text;

create or replace function public.welcome_send(p_id uuid) returns void
language plpgsql security definer set search_path = public, extensions as $$
declare k text; m public.mail_settings; e jsonb; s public.subscribers; rid bigint;
begin
  select * into s from public.subscribers where id = p_id;
  if s.id is null or s.status <> 'active' or s.welcomed_at is not null then return; end if;
  select * into m from public.mail_settings where id = 1;
  if m.id is null or not m.enabled then
    update public.subscribers set welcome_error = 'sending switched off' where id = p_id; return;
  end if;
  select decrypted_secret into k from vault.decrypted_secrets where name = 'resend_api_key' limit 1;
  if k is null then
    update public.subscribers set welcome_error = 'no email key' where id = p_id; return;
  end if;
  if (select count(*) from public.subscribers where welcomed_at > now() - interval '1 hour') >= 60 then
    update public.subscribers set welcome_error = 'hourly limit' where id = p_id; return;
  end if;
  e := public.welcome_email(s);
  select net.http_post(
    url := 'https://api.resend.com/emails',
    headers := jsonb_build_object('Authorization', 'Bearer ' || k, 'Content-Type', 'application/json'),
    body := jsonb_build_object('from', m.from_addr, 'to', jsonb_build_array(s.email), 'reply_to', m.reply_to,
                               'subject', e->>'subject', 'html', e->>'html',
                               'headers', jsonb_build_object('List-Unsubscribe', '<' || (e->>'unsubscribe') || '>'))) into rid;
  update public.subscribers set welcomed_at = now(), welcome_req = rid, welcome_error = null where id = p_id;
exception when others then
  update public.subscribers set welcome_error = left(sqlerrm, 200) where id = p_id;   -- never block a signup
end; $$;
revoke all on function public.welcome_send(uuid) from public, anon, authenticated;

create or replace function public.send_welcome() returns trigger
language plpgsql security definer set search_path = public, extensions as $$
begin
  perform public.welcome_send(new.id);
  return new;
exception when others then
  return new;
end; $$;
drop trigger if exists subscribers_welcome on public.subscribers;
create trigger subscribers_welcome after insert on public.subscribers for each row execute function public.send_welcome();

create or replace function public.subscribe(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_email text := lower(trim(p->>'email'));
        v_int text[];
        v_old public.subscribers;
        v_id uuid;
begin
  if v_email is null or length(v_email) > 200 or v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('error', 'Please enter a valid email address.');
  end if;
  if coalesce(p->>'consent', '') not in ('true', 'yes', '1') then
    return jsonb_build_object('error', 'Please accept the privacy notice.');
  end if;
  select coalesce(array_agg(distinct x), '{}') into v_int
    from jsonb_array_elements_text(coalesce(p->'interests', '[]'::jsonb)) x
   where x in ('camps', 'bjj', 'wrestling', 'judo', 'shop', 'news');
  select * into v_old from public.subscribers where email = v_email;
  insert into public.subscribers (email, name, interests, source, lang)
  values (v_email, nullif(left(trim(p->>'name'), 120), ''), v_int, left(p->>'source', 40), left(p->>'lang', 5))
  on conflict (email) do update
     set interests = (select coalesce(array_agg(distinct i), '{}') from unnest(public.subscribers.interests || excluded.interests) i),
         name      = coalesce(excluded.name, public.subscribers.name),
         status    = 'active'
  returning id into v_id;
  if v_old.id is not null then
    perform public.welcome_send(v_id);   -- only sends if this address never got the welcome email
  end if;
  return jsonb_build_object('ok', true, 'email', v_email,
                            'already', v_old.id is not null and v_old.status = 'active');
end; $$;
-- CHIDAOBA update 023: Black Eagle BJJ winter camp in Bakuriani, 19 to 24 January 2027.
-- Safe to run more than once: it only adds the camp if it is not there yet, so later edits in the admin page are kept.
insert into public.camps (slug, title, discipline, status, featured, start_date, end_date, city, country, venue, address, map_url, level, age_min, currency, deposit_pct, payment_days, show_urgency, summary, description, venue_info, cover_url, packages, included, excluded, fit_for, schedule, faq, bring, gallery, ka)
values ('bakuriani-winter-2027',
  'Black Eagle BJJ Winter Camp, Bakuriani 2027',
  'bjj',
  'published',
  true,
  '2027-01-19',
  '2027-01-24',
  'Bakuriani',
  'Georgia',
  'Hotel Eurika',
  'Agmashenebeli Street 87, Bakuriani',
  'https://www.google.com/maps/search/?api=1&query=Hotel+Eurika+Bakuriani',
  'All levels',
  7,
  'GEL',
  0,
  7,
  true,
  'Six days of Brazilian jiu-jitsu in the snow, run by Black Eagle BJJ from Rustavi. Three sessions and three meals a day, with the tatami hall inside the hotel. For kids from 7, teenagers and adults.',
  'Black Eagle BJJ from Rustavi runs this winter camp in Bakuriani from 19 to 24 January 2027: six days and five nights at Hotel Eurika. The hotel is booked, so the camp goes ahead on these dates.

The camp is open to everyone, whatever your club or experience. Adults train at full intensity with technique, drilling and sparring. Kids train in their own group, build discipline and fitness, and spend their free time on snow activities and team games with friends.

The week ends with a camp championship with prizes on the last day.',
  'Hotel Eurika is on Agmashenebeli Street in Bakuriani. The tatami hall, the restaurant and the rooms are all in the same building, so nobody walks through the snow between sessions.

Rooms sleep three or four people. Upstairs there is a bright lounge with table tennis and a view of the mountains.',
  'https://chidaoba.com/assets/img/camps/bakuriani/eurika-hotel-snow.jpg',
  $j$[{"id": "camp", "name": "Full camp", "name_ka": "სრული ბანაკი", "description": "Everything listed on this page, for one person.", "description_ka": "ყველაფერი, რაც ამ გვერდზეა ჩამოთვლილი, ერთი ადამიანისთვის.", "price": 900, "early_price": null, "features": ["5 nights at Hotel Eurika", "3 meals a day", "3 training sessions a day", "Bus from Rustavi and back"], "features_ka": ["5 ღამე სასტუმრო ევრიკაში", "სამჯერადი კვება", "დღეში 3 ვარჯიში", "ავტობუსი რუსთავიდან და უკან"]}]$j$::jsonb,
  $j$["5 nights at Hotel Eurika", "Three full meals a day", "Three training sessions a day, plus open mats", "Tatami hall inside the hotel", "Camp championship with prizes on the last day", "A certificate for every participant", "Snow activities and team games", "Bus from Rustavi to Bakuriani and back"]$j$::jsonb,
  $j$["Ski passes and equipment hire", "Personal expenses"]$j$::jsonb,
  $j$["Kids from 7, in their own group", "Teenagers", "Adults of every level, from any club"]$j$::jsonb,
  $j$[{"day": "Every day", "day_ka": "ყოველდღე", "items": [{"time": "", "title": "Three training sessions", "title_ka": "სამი ვარჯიში", "note": "Technique, drilling and sparring, with separate groups for kids and adults.", "note_ka": "ტექნიკა, დრილი და სპარინგი, ბავშვებისა და ზრდასრულების ცალკე ჯგუფებით."}, {"time": "", "title": "Open mat", "title_ka": "Open mat", "note": "Free sparring on the tatami.", "note_ka": "თავისუფალი სპარინგი ტატამზე."}, {"time": "", "title": "Three full meals", "title_ka": "სამჯერადი კვება", "note": "In the hotel restaurant.", "note_ka": "სასტუმროს რესტორანში."}, {"time": "", "title": "Snow and team games", "title_ka": "თოვლი და გუნდური თამაშები", "note": "Free time outside in the snow and games together.", "note_ka": "თავისუფალი დრო თოვლში და ერთად თამაში."}]}, {"day": "24 January", "day_ka": "24 იანვარი", "items": [{"time": "", "title": "Camp championship", "title_ka": "ბანაკის ჩემპიონატი", "note": "Matches for every group, with prizes.", "note_ka": "შეჯიბრი ყველა ჯგუფისთვის, პრიზებით."}, {"time": "", "title": "Certificates and the bus home", "title_ka": "სერტიფიკატები და გზა სახლისკენ", "note": "Every participant gets a certificate before the bus back to Rustavi.", "note_ka": "ყველა მონაწილე იღებს სერტიფიკატს, შემდეგ ავტობუსით ვბრუნდებით რუსთავში."}]}]$j$::jsonb,
  $j$[{"q": "Can kids come without their parents?", "q_ka": "შეუძლიათ ბავშვებს მშობლების გარეშე წამოსვლა?", "a": "Yes, from 7 years old. Kids are with the coaches day and night. Phones stay with the coaches overnight so everyone sleeps well, and photos and videos go to the parents’ chat every day. A parent or guardian signs the under 18 waiver.", "a_ka": "დიახ, 7 წლიდან. ბავშვები მთელი დღე-ღამე მწვრთნელების მეთვალყურეობის ქვეშ არიან. ჯანსაღი ძილისთვის ტელეფონები ღამით მწვრთნელებთან ინახება, ფოტოები და ვიდეოები კი ყოველდღე მშობლების ჩათში იგზავნება. 18 წლამდე მონაწილისთვის ფორმას ხელს აწერს მშობელი ან მეურვე."}, {"q": "Do I need to train at Black Eagle BJJ?", "q_ka": "აუცილებელია Black Eagle BJJ-ში ვვარჯიშობდე?", "a": "No. The camp is open to everyone, whatever your club or experience.", "a_ka": "არა. ბანაკი ღიაა ყველასთვის, კლუბისა და გამოცდილების მიუხედავად."}, {"q": "Is there a family discount?", "q_ka": "არის ოჯახის ფასდაკლება?", "a": "Yes. The first person from a family pays 900 ₾, the second 850 ₾, and the third and every one after 800 ₾.", "a_ka": "დიახ. ოჯახიდან პირველი მონაწილე იხდის 900 ₾-ს, მეორე 850 ₾-ს, მესამე და ყოველი შემდეგი 800 ₾-ს."}, {"q": "How do I book a spot?", "q_ka": "როგორ დავჯავშნო ადგილი?", "a": "Send a request on this page. We contact you to confirm, and a 50 ₾ payment holds your spot. Spots are limited.", "a_ka": "გამოგზავნეთ მოთხოვნა ამ გვერდზე. დასადასტურებლად დაგიკავშირდებით, ადგილს კი 50 ₾-ის წინასწარი გადახდა აჯავშნის. ადგილები შეზღუდულია."}, {"q": "How do we get to Bakuriani?", "q_ka": "როგორ ჩავალთ ბაკურიანში?", "a": "A bus takes the group from Rustavi to Bakuriani and back. It is included in the price.", "a_ka": "ჯგუფს ავტობუსი წაიყვანს რუსთავიდან ბაკურიანში და უკან დააბრუნებს. ეს ფასში შედის."}]$j$::jsonb,
  $j$[{"item": "BJJ gi", "item_ka": "BJJ კიმონო", "shop": "bjj-gi"}, {"item": "Rashguard", "item_ka": "რაშგარდი", "shop": "rashguard-short-sleeve"}, {"item": "Fight shorts or spats", "item_ka": "შორტები ან სპატსი", "shop": "fight-shorts"}, {"item": "Slides for off the mat", "item_ka": "ჩუსტები ტატამის გარეთ", "shop": "slides"}, {"item": "Water bottle", "item_ka": "წყლის ბოთლი", "shop": "water-bottle"}, {"item": "Mouthguard", "item_ka": "კბილების დამცავი", "shop": "mouthguard"}, {"item": "Warm winter clothes, a hat, gloves and snow boots", "item_ka": "თბილი ზამთრის ტანსაცმელი, ქუდი, ხელთათმანები და თოვლის ფეხსაცმელი"}, {"item": "The signed waiver (under 18: signed by a parent)", "item_ka": "ხელმოწერილი ფორმა (18 წლამდე: მშობლის ხელმოწერით)"}, {"item": "Any personal medication", "item_ka": "პირადი მედიკამენტები"}]$j$::jsonb,
  $j$[{"url": "https://chidaoba.com/assets/img/camps/bakuriani/eurika-hotel-snow.jpg", "alt": "Hotel Eurika in the snow, Bakuriani", "alt_ka": "სასტუმრო ევრიკა თოვლში, ბაკურიანი"}, {"url": "https://chidaoba.com/assets/img/camps/bakuriani/lounge-mountain-view.jpg", "alt": "Lounge with table tennis and a mountain view", "alt_ka": "მისაღები მაგიდის ჩოგბურთით და მთის ხედით"}, {"url": "https://chidaoba.com/assets/img/camps/bakuriani/lounge-hall.jpg", "alt": "Upstairs lounge with big windows", "alt_ka": "ზედა სართულის მისაღები დიდი ფანჯრებით"}, {"url": "https://chidaoba.com/assets/img/camps/bakuriani/dining-hall.jpg", "alt": "Hotel restaurant", "alt_ka": "სასტუმროს რესტორანი"}, {"url": "https://chidaoba.com/assets/img/camps/bakuriani/room-private-bathroom.jpg", "alt": "Room for four with its own bathroom", "alt_ka": "ოთხადგილიანი ნომერი საკუთარი სააბაზანოთი"}, {"url": "https://chidaoba.com/assets/img/camps/bakuriani/room-three-beds.jpg", "alt": "Room with three beds", "alt_ka": "სამსაწოლიანი ნომერი"}, {"url": "https://chidaoba.com/assets/img/camps/bakuriani/room-bunk-beds.jpg", "alt": "Room with two beds and a bunk bed", "alt_ka": "ნომერი ორი საწოლით და ორსართულიანი საწოლით"}, {"url": "https://chidaoba.com/assets/img/camps/bakuriani/lobby.jpg", "alt": "Hotel lobby", "alt_ka": "სასტუმროს ფოიე"}, {"url": "https://chidaoba.com/assets/img/camps/bakuriani/upstairs-hall.jpg", "alt": "Hall and stairs", "alt_ka": "დერეფანი და კიბე"}]$j$::jsonb,
  $j${"title": "Black Eagle BJJ-ის ზამთრის ბანაკი, ბაკურიანი 2027", "level": "ყველა დონე", "city": "ბაკურიანი", "country": "საქართველო", "venue": "სასტუმრო ევრიკა", "address": "აღმაშენებლის ქუჩა 87, ბაკურიანი", "summary": "ბრაზილიური ჯიუ-ჯიცუს ექვსი დღე თოვლში, რუსთაველი Black Eagle BJJ-ისგან. დღეში სამი ვარჯიში და სამჯერადი კვება, ტატამის დარბაზი სასტუმროშივეა. ბავშვებისთვის 7 წლიდან, მოზარდებისა და ზრდასრულებისთვის.", "description": "რუსთაველი Black Eagle BJJ ბაკურიანში ზამთრის ბანაკს 2027 წლის 19-დან 24 იანვრამდე ატარებს: ექვსი დღე და ხუთი ღამე სასტუმრო ევრიკაში. სასტუმრო უკვე დაჯავშნილია, ამიტომ ბანაკი ამ თარიღებში ჩატარდება.\n\nბანაკი ღიაა ყველასთვის, კლუბისა და გამოცდილების მიუხედავად. ზრდასრულები მაქსიმალური დატვირთვით ივარჯიშებენ: ტექნიკა, დრილი და სპარინგი. ბავშვები ცალკე ჯგუფში ვარჯიშობენ, ივითარებენ დისციპლინასა და ფიზიკურ მონაცემებს, თავისუფალ დროს კი თოვლის აქტივობებსა და გუნდურ თამაშებში ატარებენ.\n\nკვირა ბოლო დღეს ბანაკის ჩემპიონატით სრულდება, პრიზებით.", "venue_info": "სასტუმრო ევრიკა ბაკურიანში, აღმაშენებლის ქუჩაზე მდებარეობს. ტატამის დარბაზი, რესტორანი და ნომრები ერთ შენობაშია, ასე რომ ვარჯიშებს შორის თოვლში სიარული არ გიწევთ.\n\nნომრები სამ ან ოთხ ადამიანზეა. ზედა სართულზე ნათელი მისაღებია მაგიდის ჩოგბურთით და მთის ხედით.", "fit_for": ["ბავშვები 7 წლიდან, ცალკე ჯგუფში", "მოზარდები", "ზრდასრულები ნებისმიერი დონისა და კლუბიდან"], "included": ["5 ღამე სასტუმრო ევრიკაში", "სამჯერადი სრულფასოვანი კვება", "დღეში სამი ვარჯიში და open mat-ები", "ტატამის დარბაზი სასტუმროშივე", "ბანაკის ჩემპიონატი პრიზებით ბოლო დღეს", "სერტიფიკატი ყველა მონაწილეს", "თოვლის აქტივობები და გუნდური თამაშები", "ავტობუსი რუსთავიდან ბაკურიანში და უკან"], "excluded": ["სათხილამურო საშვი და აღჭურვილობის ქირა", "პირადი ხარჯები"]}$j$::jsonb)
on conflict (slug) do nothing;
-- CHIDAOBA update 024: the Bakuriani package id matches what the admin page makes from its name ("Full camp" -> full-camp),
-- so saving the camp in the admin keeps the same id. Bookings already made keep their package name.
-- Safe to run more than once.
update public.camps
   set packages = (select jsonb_agg(case when pk->>'id' = 'camp' then jsonb_set(pk, '{id}', '"full-camp"') else pk end) from jsonb_array_elements(packages) pk)
 where slug = 'bakuriani-winter-2027' and packages @> '[{"id":"camp"}]';
update public.registrations r
   set package_id = 'full-camp'
  from public.camps c
 where r.camp_id = c.id and c.slug = 'bakuriani-winter-2027' and r.package_id = 'camp';
-- CHIDAOBA update 025: coach for the Bakuriani winter camp.
-- Safe to run more than once: adds the coach only if he is not on the camp yet.
update public.camps
   set coaches = coaches || $j$[{"photo": "https://chidaoba.com/assets/img/camps/coaches/amiran-svimonishvili.jpg", "name": "Amiran Svimonishvili", "name_ka": "ამირან სვიმონიშვილი", "role": "Head coach, BJJ brown belt", "role_ka": "მთავარი მწვრთნელი, BJJ ყავისფერი ქამარი", "titles": ["UWW World Championships silver medal", "AJP World Championships bronze medal", "AJP European Championships bronze medal", "Member of the Georgian national team", "Founder and head coach of Black Eagle BJJ", "Co-founder of ADCC Georgia"], "titles_ka": ["UWW-ის მსოფლიო ჩემპიონატის ვერცხლის მედალი", "AJP-ის მსოფლიო ჩემპიონატის ბრინჯაოს მედალი", "AJP-ის ევროპის ჩემპიონატის ბრინჯაოს მედალი", "საქართველოს ნაკრების წევრი", "Black Eagle BJJ-ის დამფუძნებელი და მთავარი მწვრთნელი", "ADCC Georgia-ს თანადამფუძნებელი"], "bio": "Amiran founded Black Eagle BJJ in Rustavi and leads the training at this camp.", "bio_ka": "ამირანმა რუსთავში Black Eagle BJJ დააარსა და ამ ბანაკში ვარჯიშებს ხელმძღვანელობს."}]$j$::jsonb
 where slug = 'bakuriani-winter-2027'
   and not coaches @> '[{"name":"Amiran Svimonishvili"}]';
-- CHIDAOBA update 026: Georgian venue, city and country for the Svaneti spring camp, so the Georgian camp list shows them in Georgian.
-- Safe to run more than once: only fills the fields that are still empty.
update public.camps
   set ka = coalesce(ka, '{}'::jsonb)
          || case when coalesce(ka->>'venue', '') = '' then '{"venue":"ილია გაბლიანის სპორტული კომპლექსი"}'::jsonb else '{}'::jsonb end
          || case when coalesce(ka->>'city', '') = '' then '{"city":"მულახი, სვანეთი"}'::jsonb else '{}'::jsonb end
          || case when coalesce(ka->>'country', '') = '' then '{"country":"საქართველო"}'::jsonb else '{}'::jsonb end
 where slug = 'bjj-grappling-spring-2027';

-- 027: seminars live in the camps table. kind = 'camp' (several days, travel) or 'seminar' (one day or a weekend).
-- Safe to run twice.
alter table public.camps add column if not exists kind text not null default 'camp';
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'camps_kind_check') then
    alter table public.camps add constraint camps_kind_check check (kind in ('camp','seminar'));
  end if;
end $$;
create index if not exists camps_kind_idx on public.camps (kind);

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

-- 029: remove the address used to test the robot check on 13 Dec 2026. Safe to run twice.
delete from public.subscribers where email in ('robot-test@example.com', 'robot-test-2@example.com');

-- CHIDAOBA update 030: Andre Galvão no-gi seminar at Grapple St Academy, Tbilisi, 26 December 2026, 09:00 to 11:00.
-- Safe to run more than once: it only adds the seminar if it is not there yet, so later edits in the admin page are kept.
insert into public.camps (slug, kind, title, discipline, status, featured, start_date, end_date, city, country, venue, map_url, level, currency, deposit_pct, payment_days, show_urgency, summary, description, cover_url, packages, included, fit_for, schedule, coaches, faq, bring, gallery, ka)
values ('andre-galvao-seminar-tbilisi',
  'seminar',
  'Andre Galvão No‑Gi Seminar, Tbilisi',
  'bjj',
  'published',
  true,
  '2026-12-26',
  '2026-12-26',
  'Tbilisi',
  'Georgia',
  'Grapple St Academy',
  'https://www.google.com/maps/search/?api=1&query=Grapple+St+Tbilisi',
  'All levels',
  'USD',
  0,
  3,
  false,
  'Two hours of no-gi with Andre Galvão, six-time ADCC and six-time IBJJF world champion, at Grapple St Academy in Tbilisi. Open to all levels.',
  'Andre Galvão teaches a two-hour no-gi seminar at Grapple St Academy in Tbilisi on Saturday 26 December, from 09:00 to 11:00.

He is a six-time ADCC world champion and a six-time IBJJF world champion, and one of the most successful grapplers of his generation.

The seminar is open to every level, from beginners to black belts, and to people from any club.',
  'https://chidaoba.com/assets/img/seminars/galvao-2026/cover.jpg',
  $j$[{"id": "seminar", "name": "Seminar", "name_ka": "სემინარი", "description": "The full seminar, for one person.", "description_ka": "სრული სემინარი, ერთი ადამიანისთვის.", "price": 100, "early_price": null, "features": ["Two hours on the mat with Andre Galvão", "No-gi, all levels"], "features_ka": ["ორი საათი ტატამზე ანდრე გალვაოსთან", "No-gi, ყველა დონე"]}]$j$::jsonb,
  $j$["Two-hour no-gi seminar with Andre Galvão", "Open to every level and every club"]$j$::jsonb,
  $j$["Beginners", "Experienced grapplers of every belt", "People from any club"]$j$::jsonb,
  $j$[{"day": "26 December", "day_ka": "26 დეკემბერი", "items": [{"time": "09:00-11:00", "title": "No-gi seminar with Andre Galvão", "title_ka": "No-gi სემინარი ანდრე გალვაოსთან", "note": "Grapple St Academy, Tbilisi.", "note_ka": "Grapple St აკადემია, თბილისი."}]}]$j$::jsonb,
  $j$[{"name": "Andre Galvão", "name_ka": "ანდრე გალვაო", "role": "BJJ black belt", "role_ka": "BJJ შავი ქამარი", "bio": "Andre Galvão is one of the most decorated grapplers in the world.", "bio_ka": "ანდრე გალვაო მსოფლიოს ერთ-ერთი ყველაზე ტიტულოვანი გრეპლერია.", "photo": "https://chidaoba.com/assets/img/seminars/galvao-2026/coach.jpg", "titles": ["6× ADCC world champion", "6× IBJJF world champion"], "titles_ka": ["6× ADCC მსოფლიო ჩემპიონი", "6× IBJJF მსოფლიო ჩემპიონი"]}]$j$::jsonb,
  $j$[{"q": "Do I need a gi?", "q_ka": "კიმონო მჭირდება?", "a": "No. The seminar is no-gi: bring a rashguard and shorts or spats.", "a_ka": "არა. სემინარი no-gi-ა: წამოიღეთ რაშგარდი და შორტები ან სპატსი."}, {"q": "Can beginners join?", "q_ka": "შეუძლიათ დამწყებებს მონაწილეობა?", "a": "Yes. The seminar is open to every level and every club.", "a_ka": "დიახ. სემინარი ღიაა ყველა დონისა და ყველა კლუბისთვის."}, {"q": "How do I book a spot?", "q_ka": "როგორ დავჯავშნო ადგილი?", "a": "Send a request on this page. We contact you to confirm your spot and explain how to pay.", "a_ka": "გამოგზავნეთ მოთხოვნა ამ გვერდზე. დაგიკავშირდებით ადგილის დასადასტურებლად და გადახდის წესს აგიხსნით."}]$j$::jsonb,
  $j$[{"item": "Rashguard", "item_ka": "რაშგარდი", "shop": "rashguard-short-sleeve"}, {"item": "Fight shorts or spats", "item_ka": "შორტები ან სპატსი", "shop": "fight-shorts"}, {"item": "Water bottle", "item_ka": "წყლის ბოთლი", "shop": "water-bottle"}, {"item": "Mouthguard", "item_ka": "კბილების დამცავი", "shop": "mouthguard"}]$j$::jsonb,
  $j$[{"url": "https://chidaoba.com/assets/img/seminars/galvao-2026/cover.jpg", "alt": "Andre Galvão with the ADCC belt", "alt_ka": "ანდრე გალვაო ADCC-ის ქამრით"}]$j$::jsonb,
  $j${"title": "ანდრე გალვაოს No-Gi სემინარი, თბილისი", "level": "ყველა დონე", "city": "თბილისი", "country": "საქართველო", "venue": "Grapple St აკადემია", "summary": "ორი საათი no-gi ანდრე გალვაოსთან, ექვსგზის ADCC და ექვსგზის IBJJF მსოფლიო ჩემპიონთან, Grapple St აკადემიაში, თბილისში. ღიაა ყველა დონისთვის.", "description": "ანდრე გალვაო თბილისში, Grapple St აკადემიაში, ორსაათიან no-gi სემინარს ატარებს შაბათს, 26 დეკემბერს, 09:00-დან 11:00-მდე.\n\nის ექვსგზის ADCC მსოფლიო ჩემპიონი და ექვსგზის IBJJF მსოფლიო ჩემპიონია, თავისი თაობის ერთ-ერთი ყველაზე წარმატებული გრეპლერი.\n\nსემინარი ღიაა ყველა დონისთვის, დამწყებიდან შავ ქამრამდე, და ნებისმიერი კლუბის წევრისთვის.", "fit_for": ["დამწყებები", "ნებისმიერი ქამრის გამოცდილი გრეპლერები", "ნებისმიერი კლუბის წევრები"], "included": ["ორსაათიანი no-gi სემინარი ანდრე გალვაოსთან", "ღიაა ყველა დონისა და კლუბისთვის"]}$j$::jsonb)
on conflict (slug) do nothing;

-- CHIDAOBA update 031: the Andre Galvão seminar venue is called Grapple Street; map link from the owner.
-- Safe to run more than once: the replacements find nothing the second time.
update public.camps set
  venue = 'Grapple Street',
  map_url = 'https://maps.apple/p/6Q-.pPDdZ3yuhL',
  summary = replace(summary, 'Grapple St Academy', 'Grapple Street'),
  description = replace(description, 'Grapple St Academy', 'Grapple Street'),
  schedule = replace(replace(schedule::text, 'Grapple St Academy', 'Grapple Street'), 'Grapple St აკადემია', 'Grapple Street')::jsonb,
  ka = replace(replace(replace(ka::text, 'Grapple St აკადემიაში', 'Grapple Street-ში'), 'Grapple St აკადემია', 'Grapple Street'), 'Grapple Street აკადემია', 'Grapple Street')::jsonb,
  gallery = '[{"url": "https://chidaoba.com/assets/img/seminars/galvao-2026/grapple-street.jpg", "alt": "Grapple Street, Tbilisi", "alt_ka": "Grapple Street, თბილისი"}]'::jsonb,
  updated_at = now()
where slug = 'andre-galvao-seminar-tbilisi';

-- CHIDAOBA update 032: Andre Galvão seminar page text. The lead line already says what, who, where and for whom,
-- so the longer text that repeated it and the "included" list that repeated the price box are removed.
-- Safe to run more than once.
update public.camps set
  description = null,
  included = '[]'::jsonb,
  ka = (ka - 'description') - 'included',
  updated_at = now()
where slug = 'andre-galvao-seminar-tbilisi';

-- CHIDAOBA update 033: which part of a cover photo stays in view when the page crops it (CSS object-position, e.g. '68% 20%').
-- Set for the Andre Galvão seminar so his face shows in the wide banner. Safe to run more than once.
alter table public.camps add column if not exists cover_pos text;
update public.camps set cover_pos = '68% 20%', updated_at = now()
where slug = 'andre-galvao-seminar-tbilisi' and cover_pos is null;

-- CHIDAOBA update 034: Andre Galvão seminar time written with AM on the English site, as on the English poster.
-- Safe to run more than once.
update public.camps set
  schedule = replace(schedule::text, '"time": "09:00-11:00"', '"time": "9:00-11:00 AM"')::jsonb,
  updated_at = now()
where slug = 'andre-galvao-seminar-tbilisi';

-- CHIDAOBA update 035: cancelled camps and seminars stay visible with a "Cancelled" notice, so people who saw
-- the poster or the link know. Requests are still refused for them (register_for_camp only accepts published events).
-- Safe to run more than once.
drop policy if exists camps_public_read on public.camps;
create policy camps_public_read on public.camps for select
  using (status in ('published','sold_out','completed','cancelled') or public.is_admin());

-- CHIDAOBA update 036: deleting a camp or seminar no longer deletes its requests.
-- Each request keeps the event's name and type, so the admin page still shows which event it was for.
-- Safe to run more than once.
alter table public.registrations add column if not exists camp_title text;
alter table public.registrations add column if not exists camp_kind text;
alter table public.registrations add column if not exists camp_currency text;
update public.registrations r set camp_title = c.title, camp_kind = coalesce(c.kind, 'camp'), camp_currency = c.currency
  from public.camps c where r.camp_id = c.id and (r.camp_title is null or r.camp_kind is null or r.camp_currency is null);
alter table public.registrations alter column camp_id drop not null;
do $$
declare k text;
begin
  for k in select conname from pg_constraint
            where conrelid = 'public.registrations'::regclass and contype = 'f' and confrelid = 'public.camps'::regclass loop
    execute format('alter table public.registrations drop constraint %I', k);
  end loop;
end $$;
alter table public.registrations add constraint registrations_camp_id_fkey
  foreign key (camp_id) references public.camps(id) on delete set null;

-- every new request stores the event's name and type
create or replace function public.reg_keep_event() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.camp_id is not null then
    select c.title, coalesce(c.kind, 'camp'), c.currency into new.camp_title, new.camp_kind, new.camp_currency from public.camps c where c.id = new.camp_id;
  end if;
  return new;
end; $$;
drop trigger if exists reg_keep_event on public.registrations;
create trigger reg_keep_event before insert on public.registrations for each row execute function public.reg_keep_event();

-- renaming an event updates the name stored on its requests
create or replace function public.camp_name_to_regs() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  update public.registrations set camp_title = new.title, camp_kind = coalesce(new.kind, 'camp'), camp_currency = new.currency where camp_id = new.id;
  return new;
end; $$;
drop trigger if exists camp_name_to_regs on public.camps;
create trigger camp_name_to_regs after update of title, kind, currency on public.camps for each row execute function public.camp_name_to_regs();
