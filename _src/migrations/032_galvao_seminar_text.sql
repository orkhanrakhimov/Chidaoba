-- CHIDAOBA update 032: Andre Galvão seminar page text. The lead line already says what, who, where and for whom,
-- so the longer text that repeated it and the "included" list that repeated the price box are removed.
-- Safe to run more than once.
update public.camps set
  description = null,
  included = '[]'::jsonb,
  ka = (ka - 'description') - 'included',
  updated_at = now()
where slug = 'andre-galvao-seminar-tbilisi';
