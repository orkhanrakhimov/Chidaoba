-- 041: the email header is now one picture (black bar with the logo), so it stays black in Gmail's dark mode on
-- phones, which recolours backgrounds but never pictures. Before, the bar turned white and the white logo vanished.
-- Safe to run twice (replaces the functions).
create or replace function public.mail_frame(p_h text, p_body text, p_btn text, p_url text, p_why text) returns text
language sql stable set search_path = public as $$
  select '<div style="margin:0;padding:24px 12px;background:#F2F2F2">'
 || '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;font-family:Arial,Helvetica,sans-serif;color:#0A0A0A">'
 || '<tr><td style="background:#0A0A0A;border-radius:18px 18px 0 0;padding:0;line-height:0;font-size:0">'
 || '<a href="https://chidaoba.com/" style="color:#FFFFFF;text-decoration:none;font-size:20px;font-weight:bold;letter-spacing:3px">'
 || '<img src="https://chidaoba.com/assets/img/email-header.png" width="560" alt="CHIDAOBA" style="display:block;width:100%;max-width:560px;height:auto;border:0;border-radius:18px 18px 0 0;background:#0A0A0A;color:#FFFFFF;font-size:20px;font-weight:bold;letter-spacing:3px"></a></td></tr>'
 || '<tr><td style="background:#FFFFFF;border-radius:0 0 18px 18px;padding:34px 32px 24px">'
 || '<h1 style="margin:0 0 14px;font-size:26px;line-height:1.25;color:#0A0A0A">' || p_h || '</h1>'
 || p_body
 || case when p_btn is null then '' else
      '<div style="font-size:0;line-height:0;margin-top:8px"><a href="' || p_url || '" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;text-align:center;background:#E0201B;border:2px solid #E0201B;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || p_btn || '</a></div>' end
 || '</td></tr>'
 || '<tr><td style="padding:18px 32px 0;font-size:12px;line-height:1.6;color:#767676">' || p_why
 || '<br>Questions? Write to <a href="mailto:' || coalesce((select reply_to from public.mail_settings where id = 1), 'chidaobaculture@gmail.com') || '" style="color:#767676">' || coalesce((select reply_to from public.mail_settings where id = 1), 'chidaobaculture@gmail.com') || '</a>'
 || '<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#767676">@chidaobaculture</a> &nbsp; <a href="https://chidaoba.com/" style="color:#767676">chidaoba.com</a></td></tr>'
 || '</table></div>'
$$;

create or replace function public.welcome_email(s public.subscribers) returns jsonb
language plpgsql stable set search_path = public as $$
declare ka boolean := coalesce(s.lang, 'en') = 'ka';
        site text := case when ka then 'https://chidaoba.com/ka' else 'https://chidaoba.com' end;
        unsub text := site || '/unsubscribe/?t=' || s.unsub_token::text;
        t_subject text; t_h text; t_p1 text; t_btn text; t_btn2 text; t_why text; t_un text; t_q text; html text;
        rt text := coalesce((select reply_to from public.mail_settings where id = 1), 'chidaobaculture@gmail.com');
begin
  if ka then
    t_subject := 'მოგესალმებით CHIDAOBA-ში';
    t_h   := 'გმადლობთ';
    t_p1  := 'ახალი ბანაკების, სიახლეებისა და ახალი პროდუქციის შესახებ პირველი თქვენ შეიტყობთ.';
    t_btn := 'ბანაკები';
    t_btn2 := 'მაღაზია';
    t_why := 'ამ წერილს იღებთ, რადგან chidaoba.com-ზე გამოიწერეთ სიახლეები.';
    t_un  := 'გამოწერის გაუქმება';
    t_q   := 'კითხვები? მოგვწერეთ:';
  else
    t_subject := 'Welcome to CHIDAOBA';
    t_h   := 'Thank you';
    t_p1  := 'You will be the first to hear about upcoming camps, news and new merch drops.';
    t_btn := 'Camps';
    t_btn2 := 'Shop';
    t_why := 'You receive this email because you signed up at chidaoba.com.';
    t_un  := 'Unsubscribe';
    t_q   := 'Questions? Write to';
  end if;
  html :=
    '<div style="margin:0;padding:24px 12px;background:#F2F2F2">'
 || '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;font-family:Arial,Helvetica,sans-serif;color:#0A0A0A">'
 || '<tr><td style="background:#0A0A0A;border-radius:18px 18px 0 0;padding:0;line-height:0;font-size:0">'
 || '<a href="' || site || '/" style="color:#FFFFFF;text-decoration:none;font-size:20px;font-weight:bold;letter-spacing:3px">'
 || '<img src="https://chidaoba.com/assets/img/email-header.png" width="560" alt="CHIDAOBA" style="display:block;width:100%;max-width:560px;height:auto;border:0;border-radius:18px 18px 0 0;background:#0A0A0A;color:#FFFFFF;font-size:20px;font-weight:bold;letter-spacing:3px"></a></td></tr>'
 || '<tr><td style="background:#FFFFFF;border-radius:0 0 18px 18px;padding:34px 32px 24px">'
 || '<h1 style="margin:0 0 14px;font-size:28px;line-height:1.2;color:#0A0A0A">' || t_h || '</h1>'
 || '<p style="margin:0 0 28px;font-size:17px;line-height:1.6">' || t_p1 || '</p>'
 || '<div style="font-size:0;line-height:0">'
 || '<a href="' || site || '/camps/" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;min-width:72px;text-align:center;background:#E0201B;border:2px solid #E0201B;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || t_btn || '</a>'
 || '<a href="' || site || '/shop/" style="display:inline-block;margin:0 10px 10px 0;line-height:1.2;min-width:72px;text-align:center;background:#0A0A0A;border:2px solid #0A0A0A;color:#FFFFFF;text-decoration:none;font-size:16px;font-weight:bold;padding:12px 22px;border-radius:999px">' || t_btn2 || '</a>'
 || '</div>'
 || '</td></tr>'
 || '<tr><td style="padding:18px 32px 0;font-size:12px;line-height:1.6;color:#767676">' || t_why
 || ' <a href="' || unsub || '" style="color:#767676;text-decoration:underline">' || t_un || '</a>'
 || '<br>' || t_q || ' <a href="mailto:' || rt || '" style="color:#767676">' || rt || '</a>' 
 || '<br><a href="https://www.instagram.com/chidaobaculture/" style="color:#767676">@chidaobaculture</a> &nbsp; <a href="' || site || '/" style="color:#767676">chidaoba.com</a></td></tr>'
 || '</table></div>';
  return jsonb_build_object('subject', t_subject, 'html', html, 'unsubscribe', unsub);
end; $$;
