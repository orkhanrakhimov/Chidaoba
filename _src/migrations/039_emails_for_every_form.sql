-- 039: everyone who sends a form on chidaoba.com gets an email.
--  * Camp and seminar requests: "We got your request" with the camp, package, people, total and what happens next.
--  * Contact form and "I'm interested" form: "We got your message" / "Thanks for your interest".
--  * Email signups: the welcome email is sent again when someone signs up again after unsubscribing,
--    or after more than a day since their last welcome email (never twice in one day).
--  * The welcome email that never went out (signups from before sending was switched on) is sent now.
-- Emails go through Resend with the key in the Vault (resend_api_key), from and reply-to as in mail_settings.
-- Sending never blocks a form: any problem is written to mail_log and the form still goes through.
-- mail_log keeps no email addresses: only the kind of email, the form row, the Resend request and any error.
-- Safe to run twice.

create table if not exists public.mail_log (
  id    bigserial primary key,
  at    timestamptz not null default now(),
  kind  text not null,            -- request, message, interest
  ref   uuid,                     -- the form row it answers
  req   bigint,                   -- pg_net request id, to read Resend's reply
  error text
);
alter table public.mail_log enable row level security;   -- no policies: only the sending functions use it
revoke all on public.mail_log from anon, authenticated;

create or replace function public.mail_esc(t text) returns text
language sql immutable set search_path = public as $$
  select replace(replace(replace(replace(coalesce(t, ''), '&', '&amp;'), '<', '&lt;'), '>', '&gt;'), '"', '&quot;')
$$;

-- the same frame as the welcome email: black header with the logo, white card, red button, small footer
create or replace function public.mail_frame(p_h text, p_body text, p_btn text, p_url text, p_why text) returns text
language sql immutable set search_path = public as $$
  select '<div style="margin:0;padding:24px 12px;background:#F2F2F2">'
 || '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;font-family:Arial,Helvetica,sans-serif;color:#0A0A0A">'
 || '<tr><td style="background:#0A0A0A;border-radius:18px 18px 0 0;padding:22px 32px">'
 || '<a href="https://chidaoba.com/" style="color:#FFFFFF;text-decoration:none;font-size:20px;font-weight:bold;letter-spacing:3px">'
 || '<img src="https://chidaoba.com/assets/img/email-logo.png?v=2" width="201" height="44" alt="CHIDAOBA" style="display:block;border:0;width:201px;height:44px;color:#FFFFFF;font-size:20px;font-weight:bold;letter-spacing:3px"></a></td></tr>'
 || '<tr><td style="background:#FFFFFF;border-radius:0 0 18px 18px;padding:34px 32px 24px">'
 || '<h1 style="margin:0 0 14px;font-size:26px;line-height:1.25;color:#0A0A0A">' || p_h || '</h1>'
 || p_body
 || case when p_btn is null then '' else
      '<div style="font-size:0;line-height:0;margin-top:8px"><a href="' || p_url || '" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;text-align:center;background:#E0201B;border:2px solid #E0201B;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || p_btn || '</a></div>' end
 || '</td></tr>'
 || '<tr><td style="padding:18px 32px 0;font-size:12px;line-height:1.6;color:#767676">' || p_why
 || '<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#767676">@chidaobaculture</a> &nbsp; <a href="https://chidaoba.com/" style="color:#767676">chidaoba.com</a></td></tr>'
 || '</table></div>'
$$;

create or replace function public.mail_p(t text) returns text
language sql immutable set search_path = public as $$
  select '<p style="margin:0 0 16px;font-size:16px;line-height:1.6">' || t || '</p>'
$$;

-- send one email; returns nothing, never raises
create or replace function public.mail_send(p_to text, p_subject text, p_html text, p_kind text, p_ref uuid) returns void
language plpgsql security definer set search_path = public, extensions as $$
declare k text; m public.mail_settings; rid bigint;
begin
  if coalesce(p_to, '') !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    insert into public.mail_log (kind, ref, error) values (p_kind, p_ref, 'no valid address'); return;
  end if;
  select * into m from public.mail_settings where id = 1;
  if m.id is null or not m.enabled then
    insert into public.mail_log (kind, ref, error) values (p_kind, p_ref, 'sending switched off'); return;
  end if;
  select decrypted_secret into k from vault.decrypted_secrets where name = 'resend_api_key' limit 1;
  if k is null then
    insert into public.mail_log (kind, ref, error) values (p_kind, p_ref, 'no email key'); return;
  end if;
  if (select count(*) from public.mail_log where at > now() - interval '1 hour' and error is null) >= 100 then
    insert into public.mail_log (kind, ref, error) values (p_kind, p_ref, 'hourly limit'); return;
  end if;
  select net.http_post(
    url := 'https://api.resend.com/emails',
    headers := jsonb_build_object('Authorization', 'Bearer ' || k, 'Content-Type', 'application/json'),
    body := jsonb_build_object('from', m.from_addr, 'to', jsonb_build_array(p_to), 'reply_to', m.reply_to,
                               'subject', p_subject, 'html', p_html)) into rid;
  insert into public.mail_log (kind, ref, req) values (p_kind, p_ref, rid);
exception when others then
  begin insert into public.mail_log (kind, ref, error) values (p_kind, p_ref, left(sqlerrm, 200)); exception when others then null; end;
end; $$;
revoke all on function public.mail_send(text, text, text, text, uuid) from public, anon, authenticated;

-- camp and seminar requests
create or replace function public.mail_request() returns trigger
language plpgsql security definer set search_path = public as $$
declare c public.camps; sem boolean; what text; first text; cur text; money text; url text; body text; subj text; h text;
begin
  select * into c from public.camps where id = new.camp_id;
  sem   := coalesce(new.camp_kind, c.kind, 'camp') = 'seminar';
  what  := coalesce(new.camp_title, c.title, case when sem then 'the seminar' else 'the camp' end);
  first := split_part(trim(new.full_name), ' ', 1);
  cur   := coalesce(new.camp_currency, c.currency, 'GEL');
  money := case when new.total is null then null
                when cur = 'GEL' then trim(to_char(new.total, 'FM999G999D00')) || ' GEL'
                when cur = 'EUR' then '€' || trim(to_char(new.total, 'FM999G999D00'))
                when cur = 'USD' then '$' || trim(to_char(new.total, 'FM999G999D00'))
                else trim(to_char(new.total, 'FM999G999D00')) || ' ' || cur end;
  money := regexp_replace(coalesce(money, ''), '\.00( |$)', '\1');
  url   := 'https://chidaoba.com/camps/camp/?c=' || coalesce(c.slug, '');
  if new.status = 'waitlist' then
    subj := 'You are on the waitlist: ' || what;
    h    := 'You are on the waitlist';
    body := public.mail_p('Hi ' || public.mail_esc(first) || ', thank you for your interest in <b>' || public.mail_esc(what) || '</b>. It is full right now, so you are on the waitlist.')
         || public.mail_p('If a spot opens, we contact waitlisted people in order, on WhatsApp or by email.');
  else
    subj := 'We got your request: ' || what;
    h    := 'We got your request';
    body := public.mail_p('Hi ' || public.mail_esc(first) || ', thank you for your request for <b>' || public.mail_esc(what) || '</b>.')
         || '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 18px;font-size:15px;line-height:1.6">'
         || case when coalesce(new.package_name, '') = '' then '' else '<tr><td style="padding:2px 18px 2px 0;color:#767676">Package</td><td><b>' || public.mail_esc(new.package_name) || '</b></td></tr>' end
         || '<tr><td style="padding:2px 18px 2px 0;color:#767676">People</td><td><b>' || new.people || '</b></td></tr>'
         || case when money = '' then '' else '<tr><td style="padding:2px 18px 2px 0;color:#767676">Estimated total</td><td><b>' || money || '</b></td></tr>' end
         || '<tr><td style="padding:2px 18px 2px 0;color:#767676">Reference</td><td><b>' || public.mail_esc(new.ref) || '</b></td></tr>'
         || '</table>'
         || public.mail_p('<b>What happens next:</b> we confirm your spot on WhatsApp or email within 24 hours, with the payment details. You do not need to pay anything now.');
  end if;
  perform public.mail_send(new.email, subj,
    public.mail_frame(h, body, case when sem then 'See the seminar' else 'See the camp' end, url,
                      'You receive this email because you sent a request at chidaoba.com. Questions? Just reply to this email.'),
    'request', new.id);
  return new;
exception when others then
  return new;   -- never block a request
end; $$;
drop trigger if exists registrations_mail on public.registrations;
create trigger registrations_mail after insert on public.registrations for each row execute function public.mail_request();

-- contact messages and "I'm interested" messages
create or replace function public.mail_message() returns trigger
language plpgsql security definer set search_path = public as $$
declare interest boolean := coalesce(new.topic, '') = 'Camp interest';
        first text := split_part(trim(new.name), ' ', 1);
        what text; body text;
begin
  if interest then
    what := nullif(trim(substring(new.message from '^Interested in: ([^\n]*)')), '');
    body := public.mail_p('Hi ' || public.mail_esc(first) || ', thank you for your interest'
                          || case when what is null or what = 'Any camp' then ' in our camps' else ' in <b>' || public.mail_esc(what) || '</b>' end || '.')
         || public.mail_p('We will write to you first when the dates and prices are out. If you have a question in the meantime, just reply to this email.');
    perform public.mail_send(new.email, 'Thanks for your interest in CHIDAOBA camps',
      public.mail_frame('Thanks for your interest', body, 'See the camps', 'https://chidaoba.com/camps/',
                        'You receive this email because you sent the interest form at chidaoba.com.'),
      'interest', new.id);
  else
    body := public.mail_p('Hi ' || public.mail_esc(first) || ', thank you for writing to CHIDAOBA. We got your message and usually reply the same day.')
         || '<p style="margin:0 0 18px;padding:12px 16px;background:#F2F2F2;border-radius:12px;font-size:14px;line-height:1.6;color:#3A3A3A">'
         || replace(public.mail_esc(left(new.message, 600)), E'\n', '<br>') || case when length(new.message) > 600 then '…' else '' end || '</p>';
    perform public.mail_send(new.email, 'We got your message',
      public.mail_frame('We got your message', body, null, null,
                        'You receive this email because you sent the contact form at chidaoba.com. To add anything, just reply to this email.'),
      'message', new.id);
  end if;
  return new;
exception when others then
  return new;
end; $$;
drop trigger if exists messages_mail on public.messages;
create trigger messages_mail after insert on public.messages for each row execute function public.mail_message();

-- signing up again sends the welcome email again (after unsubscribing, or after more than a day)
create or replace function public.subscribe(p jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v_email text := lower(trim(p->>'email'));
        v_int text[];
        v_old public.subscribers;
        v_id uuid;
begin
  perform public.form_guard(p, 'subscribe');   -- the bot check from update 028 stays first
  if v_email is null or length(v_email) > 200 or v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('error', 'Please enter a valid email address.');
  end if;
  if coalesce(p->>'consent', '') not in ('true', 'yes', '1') then
    return jsonb_build_object('error', 'Please accept the privacy notice.');
  end if;
  select coalesce(array_agg(distinct x), '{}') into v_int
    from jsonb_array_elements_text(coalesce(p->'interests', '[]'::jsonb)) x
   where x in ('camps', 'bjj', 'wrestling', 'judo', 'shop', 'news');
  select * into v_old from public.subscribers where email = v_email;
  insert into public.subscribers (email, name, interests, source, lang)
  values (v_email, nullif(left(trim(p->>'name'), 120), ''), v_int, left(p->>'source', 40), left(p->>'lang', 5))
  on conflict (email) do update
     set interests = (select coalesce(array_agg(distinct i), '{}') from unnest(public.subscribers.interests || excluded.interests) i),
         name      = coalesce(excluded.name, public.subscribers.name),
         status    = 'active'
  returning id into v_id;
  if v_old.id is not null then
    if v_old.status <> 'active' or v_old.welcomed_at is null or v_old.welcomed_at < now() - interval '1 day' then
      update public.subscribers set welcomed_at = null, welcome_error = null where id = v_id;
      perform public.welcome_send(v_id);
    end if;
  end if;
  return jsonb_build_object('ok', true, 'email', v_email,
                            'already', v_old.id is not null and v_old.status = 'active');
end; $$;
revoke all on function public.subscribe(jsonb) from public;
grant execute on function public.subscribe(jsonb) to anon, authenticated;

-- the welcome email for active signups that never got one
do $$ declare r record; begin
  for r in select id from public.subscribers where status = 'active' and welcomed_at is null loop
    perform public.welcome_send(r.id);
  end loop;
end $$;
