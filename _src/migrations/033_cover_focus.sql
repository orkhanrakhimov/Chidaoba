-- CHIDAOBA update 033: which part of a cover photo stays in view when the page crops it (CSS object-position, e.g. '68% 20%').
-- Set for the Andre Galvão seminar so his face shows in the wide banner. Safe to run more than once.
alter table public.camps add column if not exists cover_pos text;
update public.camps set cover_pos = '68% 20%', updated_at = now()
where slug = 'andre-galvao-seminar-tbilisi' and cover_pos is null;
