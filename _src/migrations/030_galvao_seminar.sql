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
