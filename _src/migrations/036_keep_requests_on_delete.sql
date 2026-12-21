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
