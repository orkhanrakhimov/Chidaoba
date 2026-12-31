-- 038: brands in the shop. Every product gets a brand (CHIDAOBA unless set), the admin product editor
-- saves it, and ABJARI gear plus custom Sakura sets (ordered through ABJARI) are added as products.
-- Safe to run twice: the column is added only once, products are only inserted when missing.

alter table public.products add column if not exists brand text not null default 'chidaoba';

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
                                    size_guide, drawing, price, currency, photo_url, status, sort, brand)
  values (v_id, p->>'name', nullif(p->>'name_ka', ''), nullif(p->>'description', ''), nullif(p->>'description_ka', ''),
          p->>'sport', p->>'category', coalesce(nullif(p->>'audience', ''), 'adult'),
          coalesce((select array_agg(x) from jsonb_array_elements_text(p->'sizes') x), '{}'),
          coalesce((select array_agg(x) from jsonb_array_elements_text(p->'colours') x), '{}'),
          nullif(p->>'size_guide', ''), nullif(p->>'drawing', ''), nullif(p->>'price', '')::numeric,
          coalesce(nullif(p->>'currency', ''), 'GEL'), nullif(p->>'photo_url', ''), coalesce(nullif(p->>'status', ''), 'active'),
          coalesce(nullif(p->>'sort', '')::int, 0), coalesce(nullif(p->>'brand', ''), 'chidaoba'))
  on conflict (id) do update set
    name = excluded.name, name_ka = excluded.name_ka, description = excluded.description, description_ka = excluded.description_ka,
    sport = excluded.sport, category = excluded.category, audience = excluded.audience, sizes = excluded.sizes, colours = excluded.colours,
    size_guide = excluded.size_guide, drawing = excluded.drawing, price = excluded.price, currency = excluded.currency,
    photo_url = excluded.photo_url, status = excluded.status, sort = excluded.sort,
    brand = coalesce(nullif(p->>'brand', ''), t.brand)
  returning t.* into r;
  return r;
end; $$;
grant execute on function public.admin_save_product(text, jsonb) to anon, authenticated;

insert into public.products (id, brand, name, name_ka, description, description_ka, sport, category, audience, sizes, colours, size_guide, drawing, sort) values
 ('abjari-bjj-gi', 'abjari', 'ABJARI BJJ gi', 'ABJARI ჯიუ-ჯიცუს კიმონო',
  'Jiu-jitsu gi by ABJARI, the Georgian gear brand.', 'ჯიუ-ჯიცუს კიმონო ქართული ბრენდისგან ABJARI.',
  'bjj', 'gis', 'adult', '{A0,A1,A2,A3,A4,A5}', '{White,Blue,Black}', 'gi', 'gi', 900),
 ('custom-sakura-bjj-gi', 'sakura', 'Custom Sakura BJJ gi', 'Sakura-ს ინდივიდუალური ჯიუ-ჯიცუს კიმონო',
  'Made to order through ABJARI, official partner of Sakura. Tell us your size, colour and embroidery.',
  'მზადდება შეკვეთით ABJARI-ს მეშვეობით, რომელიც Sakura-ს ოფიციალური პარტნიორია. მოგვწერეთ ზომა, ფერი და ნაქარგობა.',
  'bjj', 'gis', 'adult', '{A0,A1,A2,A3,A4,A5}', '{White,Blue,Black}', 'gi', 'gi', 910),
 ('abjari-judogi', 'abjari', 'ABJARI judogi', 'ABJARI ძიუდოს კიმონო',
  'Judo gi by ABJARI for training and competition.', 'ძიუდოს კიმონო ABJARI-სგან ვარჯიშისა და შეჯიბრისთვის.',
  'judo', 'judogi', 'adult', '{160 cm,170 cm,180 cm,190 cm,200 cm}', '{White,Blue}', 'judogi', 'gi', 900),
 ('custom-sakura-judogi', 'sakura', 'Custom Sakura judogi', 'Sakura-ს ინდივიდუალური ძიუდოს კიმონო',
  'Made to order through ABJARI, official partner of Sakura. Tell us your size, colour and embroidery.',
  'მზადდება შეკვეთით ABJARI-ს მეშვეობით, რომელიც Sakura-ს ოფიციალური პარტნიორია. მოგვწერეთ ზომა, ფერი და ნაქარგობა.',
  'judo', 'judogi', 'adult', '{160 cm,170 cm,180 cm,190 cm,200 cm}', '{White,Blue}', 'judogi', 'gi', 910),
 ('abjari-rashguard', 'abjari', 'ABJARI rashguard', 'ABJARI რაშგარდი',
  'Long sleeve rashguard by ABJARI.', 'გრძელსახელოიანი რაშგარდი ABJARI-სგან.',
  'train', 'rash', 'adult', '{XS,S,M,L,XL,XXL}', '{Black}', 'top', 'rash', 900),
 ('abjari-spats', 'abjari', 'ABJARI spats', 'ABJARI სპატსები',
  'Compression spats by ABJARI for no-gi and wrestling.', 'კომპრესიული სპატსები ABJARI-სგან ნო-გისა და ჭიდაობისთვის.',
  'train', 'compress', 'adult', '{XS,S,M,L,XL,XXL}', '{Black}', 'top', 'spats', 900),
 ('abjari-sportswear', 'abjari', 'ABJARI sportswear', 'ABJARI სპორტული ტანსაცმელი',
  'T-shirts, hoodies and training wear by ABJARI. Ask us what is in stock.', 'მაისურები, ჰუდები და სავარჯიშო ტანსაცმელი ABJARI-სგან. გვკითხეთ, რა არის მარაგში.',
  'lifestyle', 'tops', 'adult', '{XS,S,M,L,XL,XXL}', '{Black}', 'top', 'tshirt', 900)
on conflict (id) do nothing;
