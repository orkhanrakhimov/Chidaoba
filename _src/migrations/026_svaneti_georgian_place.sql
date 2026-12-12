-- CHIDAOBA update 026: Georgian venue, city and country for the Svaneti spring camp, so the Georgian camp list shows them in Georgian.
-- Safe to run more than once: only fills the fields that are still empty.
update public.camps
   set ka = coalesce(ka, '{}'::jsonb)
          || case when coalesce(ka->>'venue', '') = '' then '{"venue":"ილია გაბლიანის სპორტული კომპლექსი"}'::jsonb else '{}'::jsonb end
          || case when coalesce(ka->>'city', '') = '' then '{"city":"მულახი, სვანეთი"}'::jsonb else '{}'::jsonb end
          || case when coalesce(ka->>'country', '') = '' then '{"country":"საქართველო"}'::jsonb else '{}'::jsonb end
 where slug = 'bjj-grappling-spring-2027';
