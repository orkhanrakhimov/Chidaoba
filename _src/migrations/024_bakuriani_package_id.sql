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
