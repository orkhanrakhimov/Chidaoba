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
