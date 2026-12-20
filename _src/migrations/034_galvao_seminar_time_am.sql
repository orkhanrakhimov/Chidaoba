-- CHIDAOBA update 034: Andre Galvão seminar time written with AM on the English site, as on the English poster.
-- Safe to run more than once.
update public.camps set
  schedule = replace(schedule::text, '"time": "09:00-11:00"', '"time": "9:00-11:00 AM"')::jsonb,
  updated_at = now()
where slug = 'andre-galvao-seminar-tbilisi';
