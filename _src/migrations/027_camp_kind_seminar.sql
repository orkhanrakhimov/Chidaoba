-- 027: seminars live in the camps table. kind = 'camp' (several days, travel) or 'seminar' (one day or a weekend).
-- Safe to run twice.
alter table public.camps add column if not exists kind text not null default 'camp';
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'camps_kind_check') then
    alter table public.camps add constraint camps_kind_check check (kind in ('camp','seminar'));
  end if;
end $$;
create index if not exists camps_kind_idx on public.camps (kind);
