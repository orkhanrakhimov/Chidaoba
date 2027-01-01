#!/usr/bin/env python3
"""Static page generator for chidaoba.com (Phase 1).

Run from the repo root:  python3 _src/build.py
Writes index.html, culture/, camps/, community/, journal/, shop/, privacy/ and 404.html.
Folders starting with "_" are not published by GitHub Pages (Jekyll), so this source stays private to the repo.
"""
import os, html, re, json
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYM = open(os.path.join(ROOT, "_src", "symbol_path.txt")).read().strip()
IG = "https://www.instagram.com/chidaobaculture/"
IG_HANDLE = "@chidaobaculture"
FB = "https://www.facebook.com/chidaoba"
YT = "https://www.youtube.com/@chidaobaculture"
XT = "https://x.com/chidaobaculture"
TT = "https://www.tiktok.com/@chidaobaculture"
RD = "https://www.reddit.com/r/Chidaoba/"
EMAIL = "chidaobaculture@gmail.com"
WA_NUM = "995595606670"
WA_SHOW = "+995 595 606 670"
WA = "/wa/?text=" + "Hi%20CHIDAOBA%2C%20"
UNESCO = "https://ich.unesco.org/en/RL/chidaoba-wrestling-in-georgia-01371"

NAV = [("/", "Home"), ("/culture/", "Our story"), ("/georgia/", "Why Georgia"), ("/camps/", "Camps"), ("/seminars/", "Seminars"),
       ("/shop/", "Shop"), ("/partners/", "Partners"), ("/contact/", "Contact")]

def hero_draw(cls="hero-sym hero-draw"):
    # three pen strokes (bar and curve, tail and bowl, then the head) under a mask of the exact symbol: the letter is written, then the real shape takes over
    s1 = "M760,232 L344,232 C250,232 209,290 209,340 C209,415 285,459 375,459 C430,459 470,445 500,425"
    s2 = "M546,300 L546,330 C546,390 585,430 625,485 C680,560 705,610 705,680 C705,800 600,862 470,862 C330,862 246,790 246,720 L246,600"
    s3 = "M545,10 L545,170"
    return (f'<svg class="{cls}" viewBox="130 10 670 940" aria-hidden="true" focusable="false">'
            f'<defs><mask id="hs-m" maskUnits="userSpaceOnUse" x="130" y="10" width="670" height="940"><path d="{SYM}" fill="#fff" fill-rule="evenodd"/></mask></defs>'
            f'<g mask="url(#hs-m)"><path class="hs-s hs-1" pathLength="1" d="{s1}"/><path class="hs-s hs-2" pathLength="1" d="{s2}"/>'
            f'<path class="hs-s hs-3" pathLength="1" d="{s3}"/><path class="hs-p hs-1" pathLength="1" d="{s1}"/><path class="hs-p hs-2" pathLength="1" d="{s2}"/></g>'
            f'<path class="hs-full" d="{SYM}" fill-rule="evenodd"/></svg>')

def sym_svg(cls, extra=""):
    return f'<svg class="{cls}" viewBox="130 10 670 940" aria-hidden="true" focusable="false"{extra}><path d="{SYM}" fill-rule="evenodd"/></svg>'

RING_N = [0]
RING_L = 2714.34  # length of one turn of the circle (radius 432)
def ring(sets, img, alt="", cls="", sm="", photo_cls="", inner=""):
    """The circle: a round picture with words set around it, the way chidaoba is wrestled inside a ring of people.
    Each word and dot is placed on its own at a fixed point of the circle (the page script evens out the gaps),
    so words can never run into each other. The path goes round twice and everything sits in the middle turn."""
    RING_N[0] += 1
    rid = f"rp{RING_N[0]}"
    words = sets[0][1] * 2  # the four sports twice round the circle
    w = [len(x) * 0.86 * 40 for x in words]  # rough widths; the script measures the real ones
    gap = (RING_L - sum(w)) / len(words)
    pos, items = RING_L * 0.5, ""
    for x, wi in zip(words, w):
        items += f'<text class="rw"><textPath href="#{rid}" startOffset="{pos + wi / 2:.1f}" text-anchor="middle">{x}</textPath></text>'
        pos += wi + gap
        items += f'<text class="rd"><textPath href="#{rid}" startOffset="{pos - gap / 2:.1f}" text-anchor="middle">●</textPath></text>'
    srcset = f' srcset="{sm} 720w, {img} 1600w" sizes="(max-width:800px) 80vw, 40vw"' if sm else ""
    pic = inner or f'<img src="{img}"{srcset} alt="{alt}" decoding="async">'
    loop = "a432,432 0 1,1 864,0 a432,432 0 1,1 -864,0"
    return (f'<div class="ring {cls}"><div class="ring-ph {photo_cls}">{pic}</div>'
            f'<svg class="ring-t" viewBox="0 0 1000 1000" aria-hidden="true" focusable="false"><defs><path id="{rid}" d="M500,500 m-432,0 {loop} {loop}"/></defs>{items}</svg></div>')

BAG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">'
       '<path d="M5 8h14l-1.2 12H6.2L5 8Z"/><path d="M9 8V6.5a3 3 0 0 1 6 0V8"/></svg>')

SITE = "https://chidaoba.com"

def og_img(path):
    k = {"/": "home.png", "/camps/": "camps.jpg", "/camps/camp/": "camps.jpg", "/camps/spring-2027/": "spring.jpg", "/camps/bakuriani-winter-2027/": "bakuriani.jpg", "/seminars/andre-galvao-tbilisi/": "galvao.jpg",
         "/camps/bjj-grappling-georgia/": "camps.jpg", "/camps/wrestling-georgia/": "camps.jpg", "/camps/judo-georgia/": "camps.jpg", "/camps/venue/": "camps.jpg",
         "/shop/": "shop.png", "/culture/": "culture.png", "/georgia/": "georgia.png", "/seminars/": "seminars-2.jpg", "/partners/": "partners.jpg", "/contact/": "contact.jpg"}.get(path)
    return f"og-{k}" if k else "og.png"

OG_ABS = {}   # event pages made from the data: their cover photo is the link preview
OG_V = "2"  # bump when the preview images change, so WhatsApp, Facebook and Telegram fetch them again
def og_url(path):
    u = OG_ABS.get(path) or f"https://chidaoba.com/assets/img/{og_img(path)}"
    return u + ("&" if "?" in u else "?") + "v=" + OG_V if u.startswith("https://chidaoba.com/") else u

ORG_DESC = ("CHIDAOBA runs BJJ, grappling, wrestling and judo training camps and seminars in Georgia (the country), "
            "with local coaches, accommodation and meals, and sells gear from its partners ABJARI and Sakura. "
            "It is named after chidaoba, the traditional Georgian wrestling listed by UNESCO.")
SAME_AS = [IG, FB, YT, XT, TT, RD]
EUR_PER_GEL = 0.34  # rough rate for "about €" next to lari prices (Jan 2027); keep in step with assets/js/data.js
def eur(n, cur="GEL"):
    """'about €310' for a lari price, so visitors from abroad see what it costs them."""
    if cur != "GEL" or not n: return ""
    return f"about €{int(round(float(n) * EUR_PER_GEL / 10.0) * 10):,}"

def org_ld():
    d = {"@context": "https://schema.org", "@graph": [
        {"@type": "SportsOrganization", "@id": "https://chidaoba.com/#org", "name": "CHIDAOBA", "url": "https://chidaoba.com/",
         "logo": "https://chidaoba.com/assets/img/icon-512.png", "image": "https://chidaoba.com/assets/img/og-home.png", "email": EMAIL,
         "description": ORG_DESC, "foundingLocation": {"@type": "Place", "name": "Tbilisi, Georgia"},
         "areaServed": {"@type": "Country", "name": "Georgia"}, "sport": ["Brazilian jiu-jitsu", "Grappling", "Wrestling", "Judo"],
         "knowsAbout": ["Brazilian jiu-jitsu", "No-gi grappling", "Freestyle wrestling", "Greco-Roman wrestling", "Judo", "Chidaoba, Georgian folk wrestling", "Training camps in Georgia"],
         "sameAs": SAME_AS, "address": {"@type": "PostalAddress", "addressLocality": "Tbilisi", "addressCountry": "GE"},
         "contactPoint": {"@type": "ContactPoint", "contactType": "customer service", "email": EMAIL, "availableLanguage": ["English", "Georgian", "Russian"]}},
        {"@type": "WebSite", "@id": "https://chidaoba.com/#site", "name": "CHIDAOBA", "url": "https://chidaoba.com/",
         "inLanguage": "en", "publisher": {"@id": "https://chidaoba.com/#org"}}]}
    return '\n<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>'

def supa_hint(path):
    # pages that read camps or products: open the connection to the database early, and start the venue cover at once
    if path not in ("/", "/camps/", "/camps/camp/", "/camps/spring-2027/", "/camps/bakuriani-winter-2027/", "/seminars/andre-galvao-tbilisi/", "/camps/venue/", "/shop/") and path not in OG_ABS: return ""
    out = '<link rel="preconnect" href="https://tptxyvslbdkyypkmemig.supabase.co" crossorigin>\n'
    if path in ("/camps/spring-2027/", "/camps/venue/"):
        out += '<link rel="preload" as="image" href="/assets/venues/mulakhi/summer-pitch.webp" fetchpriority="high">\n'
    if path in OG_ABS and OG_ABS[path].startswith("https://chidaoba.com/"):
        out += f'<link rel="preload" as="image" href="{OG_ABS[path][len("https://chidaoba.com"):]}" fetchpriority="high">\n'
    if path == "/seminars/andre-galvao-tbilisi/":
        out += '<link rel="preload" as="image" href="/assets/img/seminars/galvao-2026/cover.jpg" fetchpriority="high">\n'
    if path == "/camps/bakuriani-winter-2027/":
        out += '<link rel="preload" as="image" href="/assets/img/camps/bakuriani/eurika-hotel-snow.jpg" fetchpriority="high">\n'
    return out

def head(title, desc, path):
    url = "https://chidaoba.com" + path
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="CHIDAOBA">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_url(path)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{title}">
<meta property="og:locale" content="en_US">
{'<meta property="og:locale:alternate" content="ka_GE">' + chr(10) if KA_ON else ""}{GOOGLE_TAG}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{og_url(path)}">{org_ld() if path == "/" else ""}
<meta name="theme-color" content="#0A0A0A">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/archivo-latin.woff2" as="font" type="font/woff2" crossorigin>
{supa_hint(path)}<link rel="stylesheet" href="/assets/css/site.css?v={ASSET_V}">
<!--ALT-->

</head>
<body id="top">
<a class="skip" href="#main">Skip to content</a>
"""

def header(path):
    links = "".join(f'<a href="{h}"{" aria-current=\"page\"" if h == path else ""}>{t}</a>' for h, t in NAV[1:])
    mlinks = "".join(f'<a href="{h}"{" aria-current=\"page\"" if h == path else ""}>{t}</a>' for h, t in NAV)
    return f"""<header class="site-head">
  <div class="wrap">
    <a class="brand" href="/" aria-label="CHIDAOBA home"><img src="/assets/img/symbol-chalk.svg" alt="CHIDAOBA" width="26" height="36"></a>
    <nav class="nav" aria-label="Main">{links}</nav>
    <div class="head-tools">
      <!--LANGSW-->
      <a class="bag" href="/shop/#bag" aria-label="Bag">{BAG}<b class="bag-n" data-bag-n hidden>0</b></a>
      <button class="burger" type="button" aria-label="Menu" aria-expanded="false" aria-controls="mobile-menu"><span></span><span></span><span></span></button>
    </div>
  </div>
</header>
<div class="mobile-menu" id="mobile-menu">
  <nav aria-label="Mobile">{mlinks}</nav>
  {socials("socials socials-menu")}
</div>
"""

WA_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.1 5.1 0 0 0 1.1 2.7 11.6 11.6 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6a2.7 2.7 0 0 0 1.8-1.3 2.2 2.2 0 0 0 .1-1.3c0-.1-.2-.2-.4-.3Z"/></svg>')

IG_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8">'
           '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.4" cy="6.6" r="1.1" fill="currentColor" stroke="none"/></svg>')
FB_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22"><path fill="currentColor" '
           'd="M13.5 21.5v-8h2.7l.4-3.2h-3.1V8.3c0-.9.3-1.5 1.6-1.5h1.7V4a22 22 0 0 0-2.5-.1c-2.5 0-4.2 1.5-4.2 4.3v2.1H7.4v3.2h2.7v8Z"/></svg>')
MAIL_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8">'
             '<rect x="3" y="5" width="18" height="14" rx="1.5"/><path d="m3.5 6 8.5 7 8.5-7"/></svg>')

FLAG = ('<svg class="flag" viewBox="0 0 30 20" width="21" height="14" role="img" aria-label="Georgia"><rect width="30" height="20" fill="#fff"/>'
        '<path fill="#E8112D" d="M13 0h4v20h-4zM0 8h30v4H0z"/>'
        + "".join(f'<path fill="#E8112D" d="M{x-.6} {y-2.4}h1.2v1.8h1.8v1.2h-1.8v1.8h-1.2v-1.8h-1.8v-1.2h1.8z"/>' for x, y in [(6.5, 4), (23.5, 4), (6.5, 16), (23.5, 16)])
        + '</svg>')

YT_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22"><path fill="currentColor" d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12a31 31 0 0 0 .5 4.8 3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8zM9.7 15.1V8.9L15.5 12z"/></svg>')
XT_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="20" height="20"><path fill="currentColor" d="M17.8 2.5h3.3l-7.2 8.2 8.5 10.8h-6.6l-5.2-6.8-6 6.8H1.3l7.7-8.8L.9 2.5h6.8l4.7 6.2zm-1.2 17.1h1.8L6.6 4.3H4.6z"/></svg>')
TT_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="21" height="21"><path fill="currentColor" d="M16.6 2h-3.4v13.4a2.9 2.9 0 1 1-2.9-2.9c.3 0 .6 0 .9.1V9.1a6.4 6.4 0 1 0 5.4 6.3V8.6a8.2 8.2 0 0 0 4.8 1.5V6.7a4.8 4.8 0 0 1-4.8-4.7z"/></svg>')
RD_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22"><path fill="currentColor" d="M22 12.1a2.2 2.2 0 0 0-3.7-1.6 10.8 10.8 0 0 0-5.8-1.8l1-4.6 3.2.7a1.6 1.6 0 1 0 .2-1l-3.6-.8a.5.5 0 0 0-.6.4l-1.1 5.3a10.9 10.9 0 0 0-5.9 1.8 2.2 2.2 0 1 0-2.4 3.6 4.3 4.3 0 0 0 0 .6c0 3.2 3.7 5.8 8.3 5.8s8.3-2.6 8.3-5.8v-.6a2.2 2.2 0 0 0 2.1-2zM7.8 13.7a1.5 1.5 0 1 1 1.5 1.5 1.5 1.5 0 0 1-1.5-1.5zm8.5 4c-1 .8-2.6 1.2-4.3 1.2s-3.3-.4-4.3-1.2a.5.5 0 0 1 .7-.7c.8.6 2.1.9 3.6.9s2.8-.3 3.6-.9a.5.5 0 0 1 .7.7zm-.3-2.5a1.5 1.5 0 1 1 1.5-1.5 1.5 1.5 0 0 1-1.5 1.5z"/></svg>')
def reviews_band(tone="alt", what="camp or seminar"):
    """Reviews live on the CHIDAOBA Reddit community, where anyone can read them."""
    return f"""
<section class="section {tone} reviews-sec" aria-labelledby="rv-t-{tone}">
  <div class="wrap rv-in">
    <div class="rv-txt"><h2 id="rv-t-{tone}" class="display h-md">Reviews</h2>
      <p class="body">Trained with us? Tell others how your {what} went. Reviews of CHIDAOBA camps and seminars are on our Reddit community, where anyone can read them, the good and the bad.</p></div>
    <div class="rv-act"><a class="btn btn-primary" href="{RD}submit" rel="noopener">{RD_ICON}<span>Leave a review</span></a>
      <a class="btn btn-ghost" href="{RD}" rel="noopener">Read reviews</a></div>
  </div>
</section>"""

def socials(cls="socials"):
    items = [(WA, "WhatsApp", WA_ICON), (IG, "Instagram", IG_ICON), (FB, "Facebook", FB_ICON), (YT, "YouTube", YT_ICON), (TT, "TikTok", TT_ICON), (XT, "X", XT_ICON), (RD, "Reddit", RD_ICON), (f"mailto:{EMAIL}", "Email", MAIL_ICON)]
    return f'<div class="{cls}">' + "".join(
        f'<a href="{u}"{"" if u.startswith("mailto") else " rel=\"noopener\""} aria-label="{n}" title="{n}">{i}</a>' for u, n, i in items) + "</div>"

def newsletter_form(where, interests=("camps", "shop"), title="The Culture Letter", sub="New camps and new products, first. A few emails a year.", btn="Subscribe", hidden=()):
    big = where != "foot"
    names = {"camps": "Camp dates", "shop": "Shop news", "news": "Stories", "bjj": "BJJ", "wrestling": "Wrestling", "judo": "Judo"}
    chips = "".join(f'<label class="news-int"><input type="checkbox" name="interest" value="{k}" checked><span>{names[k]}</span></label>' for k in interests)
    return f"""<form class="js-form news{' news-big' if big else ''}" data-db="subscribe" data-source="{where}" data-key="{WEB3FORMS_KEY}" data-ok-text="Thank you. You’re on the list." novalidate>
      <input type="hidden" name="subject" value="Email signup, chidaoba.com">
      <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">{"".join(f'<input type="hidden" name="interest" value="{h}">' for h in hidden)}
      <label class="news-label" for="nl-{where}">{title}</label>
      <p class="news-sub">{sub}</p>
      <p class="news-hint" id="nh-{where}">Tap to choose one or more:</p>
      <div class="news-ints" role="group" aria-labelledby="nh-{where}">{chips}</div>
      <div class="news-row"><input id="nl-{where}" name="email" type="email" autocomplete="email" placeholder="Your email" required>
      <button class="btn btn-primary" type="submit">{btn}</button></div>
      <label class="news-consent"><input type="checkbox" name="consent" value="yes" required><span>I agree to receive emails and accept the <a href="/privacy/">privacy policy</a>. Unsubscribe any time.</span></label>
      <p class="form-msg" aria-live="polite"></p>
    </form>"""

def footer(path=""):
    cta = "" if path.startswith("/camps/") or path in ("/admin/", "/", "/unsubscribe/", "/ig/") else f"""
    <div class="foot-cta">
      <h2 class="display">Train with us<br>in Georgia</h2>
      <div class="foot-cta-btns">
        <a class="btn btn-primary" href="/camps/">See camps {arrow()}</a>
        <a class="btn btn-ghost" href="/contact/">Contact us {arrow()}</a>
      </div>
    </div>"""
    news = "" if path in ("/", "/unsubscribe/", "/ig/") else f'<!--FN--><div class="foot-news">{newsletter_form("foot")}</div><!--/FN-->'
    home = " is-home" if path == "/" else ""
    return f"""<footer class="site-foot{home}">
  <div class="wrap">{cta}
    <div class="foot-grid">
      {news}
      <nav class="foot-col" aria-label="Explore"><h3>Explore</h3><ul>
        <li><a href="/culture/">Our story</a></li><li><a href="/camps/">Camps</a></li><li><a href="/seminars/">Seminars</a></li><li><a href="/camps/bjj-grappling-georgia/">BJJ and grappling camps</a></li><li><a href="/camps/wrestling-georgia/">Wrestling camps</a></li><li><a href="/camps/judo-georgia/">Judo camps</a></li><li><a href="/camps/prepare/">Before you go</a></li>
        <li><a href="/georgia/">Why Georgia</a></li><li><a href="/shop/">Shop</a></li><li><a href="/partners/">Partners</a></li></ul></nav>
      <div class="foot-col"><h3>Connect</h3>{socials()}<ul style="margin-top:22px"><li><a href="/contact/">Contact</a></li></ul></div>
      <div class="foot-col"><h3>Legal</h3><ul><li><a href="/privacy/">Privacy</a></li></ul></div>
    </div>
  </div>
  <div class="foot-mark" aria-hidden="true"><svg viewBox="0 0 1000 150" preserveAspectRatio="xMidYMid meet"><text x="0" y="128" textLength="1000" lengthAdjust="spacingAndGlyphs">CHIDAOBA</text></svg></div>
  <div class="wrap">
    <div class="foot-bottom label"><span class="foot-copy">© <span data-year>2026</span> CHIDAOBA {FLAG}</span><a class="foot-top" href="#top">Back to top ↑</a></div>
  </div>
</footer>
<a class="wa-float" href="{WA}" rel="noopener" aria-label="Message us on WhatsApp">{WA_ICON}<span>WhatsApp</span></a>
<script src="/assets/js/site.js?v={ASSET_V}" defer></script>
</body>
</html>
"""

ASSET_V = "187"
# Georgian pages are switched off while the site is being built (owner, 13 Dec 2026).
# The translations stay in _src/i18n/ka.json; set True to publish /ka/ again.
KA_ON = False
# Google Search Console: paste the code from the "HTML tag" method between the quotes (it is not a secret).
GOOGLE_VERIFY = ""
GOOGLE_TAG = f'<meta name="google-site-verification" content="{GOOGLE_VERIFY}">\n' if GOOGLE_VERIFY else ""
EXTRA_JS = {"/seminars/": ["config", "venues", "data", "camps"], "/": ["config", "venues", "data", "camps"], "/camps/": ["config", "venues", "data", "camps"], "/camps/camp/": ["config", "venues", "catalog", "data", "camps"], "/camps/spring-2027/": ["config", "venues", "catalog", "data", "camps"], "/camps/bakuriani-winter-2027/": ["config", "venues", "catalog", "data", "camps"], "/seminars/andre-galvao-tbilisi/": ["config", "venues", "catalog", "data", "camps"], "/camps/venue/": ["config", "venues", "data", "camps"], "/camps/bjj-grappling-georgia/": ["config", "venues", "data", "camps"], "/camps/wrestling-georgia/": ["config", "venues", "data", "camps"], "/camps/judo-georgia/": ["config", "venues", "data", "camps"], "/admin/": ["config", "venues", "catalog", "data", "admin"], "/shop/": ["config", "catalog", "shop"]}

def page(path, title, desc, main):
    names = EXTRA_JS.get(path, [])
    names = names if "config" in names else ["config"] + names
    names = ["config", "guard"] + [n for n in names if n != "config"]  # guard: bot check for the forms, right after the settings
    js = "".join(f'<script src="/assets/js/{n}.js?v={ASSET_V}" defer></script>' for n in names)
    if "camps" in names or path == "/admin/": js = '<script>window.CHD_URLS=' + json.dumps(CAMP_URLS) + '</script>' + js
    out = head(title, desc, path) + header(path) + f'<main id="main">{main}</main>\n' + footer(path)
    if path == "/admin/":
        out = head(title, desc, path).replace('<meta name="viewport"', '<meta name="robots" content="noindex,nofollow">\n<meta name="viewport"') + f'<main id="admin" class="adm"></main>' + f'<script src="/assets/js/site.js?v={ASSET_V}" defer></script></body></html>'
    if path in ("/unsubscribe/", "/ig/", "/camps/camp/"):
        out = out.replace('<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"', 1)
    tag = f'<script src="/assets/js/site.js?v={ASSET_V}" defer></script>'
    return out.replace(tag, js + tag)

def arrow(): return ''

CATS = ["Training Camps", "Wrestling Seminars", "BJJ / No-Gi Camps",
        "Competitions", "Open Mats", "Cultural Experiences"]
JCATS = ["Heritage", "Wrestling", "Grappling", "Training", "Athletes", "Culture", "Interviews"]

# ------------------------------------------------------------------ home

SHOP_RUN = ["Gis", "Rashguards", "Fight shorts", "Spats", "Belts", "Training wear", "Order on WhatsApp"]

def camp_run_items():
    """Words for the moving line on the home page Camps button, from the camp data: place and dates of each upcoming camp."""
    out = []
    try:
        camps = json.load(open(os.path.join(ROOT, "_src", "data", "camps.json"), encoding="utf-8"))
    except Exception:
        camps = []
    for c in camps:
        if c.get("status") == "completed": continue
        place = (c.get("city") or "").split(",")[-1].strip() or "Georgia"
        if c.get("start_date"):
            a, b = c["start_date"].split("-"), (c.get("end_date") or c["start_date"]).split("-")
            when = f"{int(a[2])}–{int(b[2])}.{b[1]}.{b[0]}" if a[:2] == b[:2] else f"{int(a[2])}.{a[1]}–{int(b[2])}.{b[1]}.{b[0]}"
        else:
            when = c.get("dates_note") or ""
        out += [place, when]
    return (out or ["Georgia"]) + ["BJJ", "Grappling", "Wrestling", "Judo"]

def portal_run(items):
    return "".join(f'<span>{t}</span><i aria-hidden="true">/</i>' for t in items if t)

def door_art():
    from shop_art import art
    out = ""
    for name in ("BJJ gi", "Wrestling singlet", "Rashguard, long sleeve"):
        p = next(x for x in PRODUCTS if x[0] == name)
        out += f'<span class="da">{art(p[8], p[6][0])}</span>'
    return out

def home_picks():
    from shop_art import art
    picks = [("BJJ gi", "bjj"), ("Rashguard, long sleeve", "train"), ("Wrestling singlet", "wrestling"), ("Judogi", "judo")]
    out = ""
    for name, sp in picks:
        p = next(x for x in PRODUCTS if x[0] == name)
        out += f'<a class="hpick" href="/shop/?sport={sp}#{slugify(name)}"><div class="hpick-art">{art(p[8], p[6][0])}</div><b>{name}</b><span>{dict((k, n) for k, n, _ in SPORTS)[sp]}</span></a>'
    return out

def home():
    chips = "".join(f"<li>{c}</li>" for c in CATS)
    jchips = "".join(f"<li>{c}</li>" for c in JCATS)
    return f"""
<section class="hero dark home-ring" aria-labelledby="hero-title">
  <div class="wrap hr-grid">
    <div class="hr-text">
      <h1 id="hero-title" class="display hr-h">Train in Georgia</h1>
      <p class="lead hr-lead">Training camps and seminars for BJJ, wrestling and judo, and gear for the mats.</p>
      <div class="hero-go">
        <a class="hg hg-red" href="/camps/"><span>Camps</span><svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 7h10M8 3l4 4-4 4"/></svg></a>
        <a class="hg hg-line" href="/seminars/"><span>Seminars</span><svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 7h10M8 3l4 4-4 4"/></svg></a>
        <a class="hg hg-white" href="/shop/"><span>Shop</span><svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 7h10M8 3l4 4-4 4"/></svg></a>
      </div>
    </div>
    {ring([("p", ["Wrestling", "Grappling", "Jiu-jitsu", "Judo"])], "", "", "hr-ring", "", "ring-logo", hero_draw())}
  </div>
</section>

<section class="section light" aria-labelledby="intro-title">
  <div class="wrap">
    <div class="intro">
      <h2 id="intro-title" class="display h-lg reveal">Our roots<span class="dot">.</span></h2>
      <div class="text reveal">
        <p class="scrub scrub-sm">Chidaoba is the traditional wrestling of Georgia. Our brand takes its name and values from it.</p>
        <p class="body muted">We connect this heritage with the sports people train today: wrestling, judo, Brazilian jiu-jitsu and grappling.</p>
        <a class="link link-go" href="/culture/">What is Chidaoba</a>
      </div>
      <figure class="roots-pic reveal"><img src="/assets/img/heritage/championship-today.webp" srcset="/assets/img/heritage/championship-today-sm.webp 720w, /assets/img/heritage/championship-today.webp 1600w" sizes="(max-width:800px) 100vw, 92vw" width="1600" height="900" alt="Wrestlers in a circle of straw surrounded by spectators" loading="lazy" decoding="async"><figcaption>An open-air chidaoba championship in Georgia.</figcaption></figure>
      <div class="stats stats-3 stagger">
        <div class="stat"><b data-count="9">9</b><span>Olympic gold medals for Georgia in judo and wrestling</span></div>
        <div class="stat"><b>1 : 82,000</b><span>One Olympic medal for every 82,000 people</span></div>
        <div class="stat"><b>2018</b><span>Chidaoba added to UNESCO’s list of intangible cultural heritage</span></div>
      </div>
      <a class="link link-go home-why" href="/georgia/">Why train in Georgia</a>
    </div>
  </div>
</section>

<section class="section dark" aria-labelledby="camps-title">
  <div class="wrap">
    <div class="sec-head">
      <h2 id="camps-title" class="display h-lg reveal">Training camps in Georgia</h2>
      <p class="body soft reveal">Camps for BJJ and grappling, wrestling and judo, with local coaches, accommodation and meals.</p>
    </div>
    <div id="home-camps" class="camp-list" hidden></div>
    <div class="camp-list" id="home-camps-soon"><!--CAMPLIST:all--></div>
  </div>
</section>

<section class="section light home-shop" aria-labelledby="drop-title">
  <div class="wrap">
    <div class="sec-head">
      <h2 id="drop-title" class="display h-lg reveal">Shop</h2>
      <p class="body muted reveal">Gis, singlets, judogi, training wear and gear for men, women and kids. Choose your size and colour, then order on WhatsApp.</p>
    </div>
    <div class="hpicks stagger">{home_picks()}</div>
    <div class="home-shop-foot reveal">
      <ul class="hs-cats">
        <li><a href="/shop/?sport=bjj">BJJ &amp; grappling</a></li>
        <li><a href="/shop/?sport=wrestling">Wrestling</a></li>
        <li><a href="/shop/?sport=judo">Judo</a></li>
        <li><a href="/shop/?sport=train">Training wear</a></li>
      </ul>
      <a class="btn btn-primary" href="/shop/">View the shop {arrow()}</a>
    </div>
  </div>
</section>

<section class="section dark invite" aria-labelledby="invite-title" style="border-top:1px solid var(--carbon-line)">
  <div class="wrap invite-grid">
    <div class="invite-l reveal">
      <h2 id="invite-title" class="display h-lg">Train with us<br>in Georgia</h2>
      <div class="foot-cta-btns">
        <a class="btn btn-primary" href="/camps/">See camps {arrow()}</a>
        <a class="btn btn-ghost" href="/contact/">Contact us {arrow()}</a>
      </div>
    </div>
    <div class="news-wrap reveal">{newsletter_form("home")}</div>
  </div>
</section>
"""

# ------------------------------------------------------------------ inner pages
def inner(label, title, lead, what, what_items, cta_html, extra=""):
    items = "".join(f"<li>{i}</li>" for i in what_items)
    return f"""
<section class="page-hero dark">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap" style="position:relative">
    <h1 class="display h-xl">{title}</h1>
    <p class="lead soft">{lead}</p>
  </div>
</section>
{extra}
<section class="section light">
  <div class="wrap status">
    <div>
      <span class="pill" style="border-color:var(--chalk-line)"><i></i>In progress</span>
      <h2 class="display h-md" style="margin-top:22px">{what}</h2>
    </div>
    <div>
      <ul class="chips">{items}</ul>
      <div style="display:flex;gap:14px;flex-wrap:wrap">{cta_html}</div>
    </div>
  </div>
</section>
"""

def ig_btn(text="Follow on Instagram"):
    return f'<a class="btn btn-primary" href="{IG}" rel="noopener">{text} {arrow()}</a>'

UNESCO_DEC = "https://ich.unesco.org/en/Decisions/13.COM/10.b.15"
AFP = "https://en.prothomalo.com/sports/Chidaoba-wrestling-gets-UNESCO-protected-status"

def culture():
    story = [
        ("Long before it was a sport, Chidaoba was preparation for battle, a skill it kept until the late Middle Ages.", "UNESCO"),
        ("Later it became a public sport. Tournaments were held in open-air arenas in villages and towns, in front of large crowds.", "UNESCO; AFP, 2018"),
        ("Bouts were accompanied by traditional music played on the zurna and the doli.", "UNESCO"),
        ("The rules were based on fairness and respect for the opponent and the audience.", "UNESCO Decision 13.COM 10.b.15"),
        ("The skills were passed down through families, schools and village clubs.", "UNESCO; AFP, 2018"),
        ("Today there is a wrestling club in almost every village and city in Georgia.", "UNESCO"),
    ]
    st = "".join(f'<div class="scrub-item"><span class="n">{i+1:02d}</span><p class="scrub">{t}</p></div>'
                 for i, (t, src) in enumerate(story))
    disc = [("Wrestling", "", False), ("Grappling", "", False),
            ("Brazilian Jiu-Jitsu", "", False), ("Judo", "", False), ("Related combat &amp; grappling sports", "", False)]
    dl = "".join(f'<li{" class=\"root\"" if r else ""}><span>{t}</span>{f"<small>{tag}</small>" if tag else ""}</li>' for t, tag, r in disc)
    mq_items = ['<span class="k">ჭიდაობა</span>', '<span>Wrestling</span>', '<span class="d">·</span>', '<span>Grappling</span>',
                '<span class="d">·</span>', '<span>Jiu-Jitsu</span>', '<span class="d">·</span>', '<span>Judo</span>', '<span class="d">·</span>']
    mq = "".join(mq_items) * 2
    return f"""
<div class="cx">
<section class="cx-hero dark" aria-labelledby="c-title">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap">
    <h1 id="c-title" class="display"><span class="ln"><span>About Chidaoba</span></span></h1>
    <p class="lead soft fade-load">Chidaoba is the traditional wrestling of Georgia. Standing bouts in a short jacket, open-air arenas and live music. This is where our name comes from.</p>
  </div>
</section>

<section class="story dark" aria-labelledby="story-title">
  <div class="wrap">
    <h2 id="story-title" class="display h-md story-h">The story of Chidaoba</h2>
    <div class="scrub-list">{st}</div>
  </div>
</section>


<section class="section alt hx" aria-labelledby="hx-title">
  <div class="wrap">
    <div class="sec-head" style="margin-bottom:48px">
      <h2 id="hx-title" class="display h-lg">Chidaoba through the centuries</h2>
    </div>
    <div class="hx-grid stagger">
      <figure class="hx-a"><img src="/assets/img/heritage/fresco-alaverdi.webp" srcset="/assets/img/heritage/fresco-alaverdi-sm.webp 720w, /assets/img/heritage/fresco-alaverdi.webp 954w" sizes="(max-width:800px) 100vw, 62vw" width="954" height="655" alt="Fresco of two wrestlers gripping each other" loading="lazy" decoding="async"><figcaption><b>15th century</b><span>Two wrestlers on a fresco at Alaverdi Monastery in Kakheti.</span></figcaption></figure>
      <figure class="hx-b"><img src="/assets/img/heritage/wrestlers-ermakov.webp" srcset="/assets/img/heritage/wrestlers-ermakov-sm.webp 720w, /assets/img/heritage/wrestlers-ermakov.webp 719w" sizes="(max-width:800px) 100vw, 32vw" width="719" height="913" alt="Two Georgian wrestlers posing in a photo studio" loading="lazy" decoding="async"><figcaption><b>Late 19th century</b><span>Georgian wrestlers, photographed in the studio of Dmitri Ermakov.</span></figcaption></figure>
      <figure class="hx-c"><img src="/assets/img/heritage/festival-archive.webp" srcset="/assets/img/heritage/festival-archive-sm.webp 720w, /assets/img/heritage/festival-archive.webp 1145w" sizes="(max-width:800px) 100vw, 40vw" width="1145" height="800" alt="A large crowd around two wrestlers, with people watching from the trees" loading="lazy" decoding="async"><figcaption><b>20th century</b><span>A bout at a village festival. People climb the trees to see it.</span></figcaption></figure>
      <figure class="hx-d"><img src="/assets/img/heritage/championship-today.webp" srcset="/assets/img/heritage/championship-today-sm.webp 720w, /assets/img/heritage/championship-today.webp 1600w" sizes="(max-width:800px) 100vw, 55vw" width="1600" height="900" alt="Wrestlers in a circle of straw surrounded by spectators" loading="lazy" decoding="async"><figcaption><b>Today</b><span>An open-air chidaoba championship.</span></figcaption></figure>
    </div>
  </div>
</section>

<section class="section light" aria-labelledby="details-title">
  <div class="wrap">
    <div class="sec-head" style="margin-bottom:48px">
      <h2 id="details-title" class="display h-lg">How Chidaoba works</h2>
    </div>
    <div class="cf-top reveal"><b>2018</b><p>Chidaoba was added to UNESCO’s Representative List of the Intangible Cultural Heritage of Humanity.</p></div>
    <div class="cf-grid stagger"><div><span class="label">Uniform</span><b>The chokha</b><p>A short, sleeveless wrestling jacket tied with a belt. Wrestlers compete barefoot.</p></div><div><span class="label">Grips</span><b>Jacket and belt</b><p>Wrestlers grip the chokha and the belt. Grabbing the trousers is not allowed.</p></div><div><span class="label">Winning</span><b>A clean throw</b><p>Bouts are fought standing. Throwing the opponent flat onto his back wins the bout.</p></div><div><span class="label">Arena</span><b>Open air</b><p>Held outdoors on grass, hay or sawdust, with spectators standing in a circle around the wrestlers.</p></div><div><span class="label">Music</span><b>Zurna and doli</b><p>A wind instrument and a drum open the contest and keep the rhythm during the bouts.</p></div><div><span class="label">Code</span><b>Respect</b><p>Fairness and respect for the opponent are part of the rules. Dishonest techniques are not accepted.</p></div><div><span class="label">Regions</span><b>Many styles</b><p>Kartli, Kakheti, Svaneti, Racha, Imereti and Guria each developed their own way of wrestling.</p></div><div><span class="label">Legacy</span><b>Roots of sambo</b><p>Chidaoba is one of the regional wrestling styles that shaped sambo in the 20th century.</p></div></div>
  </div>
</section>

<section class="section dark why" aria-labelledby="why-title">
  <div class="wrap">
    <div class="why-grid">
      <h2 id="why-title" class="display h-lg stagger"><span>Why the name Chidaoba</span></h2>
      <div class="text stagger">
        <p class="lead soft">In Georgian, ჭიდაობა (Chidaoba) means wrestling. It is an everyday word that every Georgian knows.</p>
        <p class="body soft">We chose this name because it connects our brand to the Georgian wrestling tradition. Our goal is to make it known internationally.</p>
      </div>
    </div>
  </div>
</section>




</div>
"""

WEB3FORMS_KEY = ""  # paste the Web3Forms access key here to switch the camp form on

FORMATS = [
    ("Training Camps", "Several days of focused training in Georgia, two sessions a day with local coaches, plus time to recover and explore."),
    ("Wrestling Seminars", "Technical sessions with Georgian wrestling coaches, built around specific positions and throws."),
    ("BJJ / No-Gi Camps", "Grappling camps where Georgian wrestling meets Brazilian Jiu-Jitsu and no-gi, from takedowns to the ground."),
    ("Competitions", "Tournaments and challenge matches, from friendly club events to open competitions."),
    ("Open Mats", "Drop-in sessions to roll, drill and meet local grapplers. No programme, just training."),
    ("Cultural Experiences", "Time off the mat: Georgian food, landscapes, music and the places where the tradition lives."),
    ("Other Events", "Talks, screenings, team trips and collaborations with clubs and academies."),
]

CAMP_FAQS = [
        ("How do I sign up?", "Choose your sport, open a camp, pick a package and press Request a spot. Fill in a short form and send it. We reply within 24 hours by WhatsApp or email to confirm your place."),
        ("Do I pay anything when I send a request?", "No. Sending a request is free and does not commit you to anything. We confirm your spot and the payment details with you personally."),
        ("What if the camp is full?", "Join the waitlist from the camp page. If a spot opens, we contact waitlisted people in order."),
        ("Do I need experience?", "Every camp shows its level. Many are open to all levels; tell us your experience when you book."),
        ("Do I need to speak Georgian?", "No. Sessions and communication for international guests are in English."),
        ("How do I get to Georgia?", "Georgia has international airports in Tbilisi, Kutaisi and Batumi. Each camp page says where it is and whether transfers are available as an add-on. Please check the visa rules for your passport."),
        ("What if I need to cancel?", "Each camp has its own terms. We go through them with you when we confirm your spot."),
        ("Do I need to sign a waiver?", "Yes. Every participant signs a waiver before the first session: the adult waiver from 18, or the under 18 waiver signed by a parent or guardian. You can download and print both on the waivers page."),
        ("Do I need insurance?", "We strongly recommend travel insurance that covers sports injuries. Medical costs are not included in the camp price. Georgia's entry rules also call for health and accident cover of at least 30,000 GEL for foreign visitors, so check them before you fly."),
        ("Can I bring my team?", "Yes. Camps with a group discount show it on the camp page, and we can build a private camp for your club. Get in touch."),
    ]

# One page per sport, each written for the search "<sport> camps in Georgia".
SPORT_PAGES = {
  "wrestling": dict(path="/camps/wrestling-georgia/", disc="wrestling",
    title="Wrestling Camps in Georgia: Freestyle and Greco-Roman | CHIDAOBA",
    desc="Freestyle and Greco-Roman wrestling camps in Georgia, the country of chidaoba. Train with Georgian coaches, with accommodation and meals in one place.",
    h1="Wrestling camps in Georgia",
    lead="Freestyle and Greco-Roman wrestling camps in the country of chidaoba, with experienced local coaches. Training, accommodation and meals in one place.",
    why_h="Why train wrestling in Georgia",
    why=[("A wrestling country", "Wrestling has been part of Georgian life for centuries. Chidaoba, the traditional Georgian wrestling, is on the UNESCO list of intangible cultural heritage, and almost every town and village has a wrestling club."),
         ("Olympic champions", "Georgian wrestlers have won Olympic gold in freestyle and Greco-Roman, from Levan Tediashvili in 1972 and 1976 to Geno Petriashvili in Paris 2024."),
         ("Two sessions a day", "A camp day has technique in the morning and live wrestling in the evening, with rest, meals and recovery in between.")],
    champ_h="Georgian Olympic champions in wrestling",
    champs=[("Manuchar Kvirkvelia", "Greco-Roman, 74 kg", "2008"), ("Revaz Mindorashvili", "Freestyle, 84 kg", "2008"), ("Vladimer Khinchegashvili", "Freestyle, 57 kg", "2016"), ("Geno Petriashvili", "Freestyle, 125 kg", "2024")],
    empty_h="No wrestling camp dates yet", interest="Future wrestling camps",
    when="Dates are not set yet. Leave your details and we write to you first when registration opens."),
  "judo": dict(path="/camps/judo-georgia/", disc="judo",
    title="Judo Camps in Georgia | CHIDAOBA",
    desc="Judo camps in Georgia, home of Olympic and world judo champions. Train with Georgian coaches, with accommodation and meals in one place.",
    h1="Judo camps in Georgia",
    lead="Judo camps in one of the strongest judo countries in the world, with experienced local coaches. Training, accommodation and meals in one place.",
    why_h="Why train judo in Georgia",
    why=[("World champions every year", "Georgian judoka won world titles every year from 2022 to 2026. Tato Grigalashvili alone won four at 81 kg."),
         ("Olympic gold", "Five Olympic judo titles since 2004, most recently Lasha Bekauri at 90 kg in 2020 and 2024."),
         ("Grips and throws", "Chidaoba, the traditional Georgian jacket wrestling, shaped the grips and throws of Georgian judo. A camp day has technique in the morning and randori in the evening.")],
    champ_h="Georgian Olympic champions in judo",
    champs=[("Zurab Zviadauri", "90 kg", "2004"), ("Irakli Tsirekidze", "90 kg", "2008"), ("Lasha Shavdatuashvili", "66 kg", "2012"), ("Lasha Bekauri", "90 kg", "2020, 2024")],
    empty_h="No judo camp dates yet", interest="Future judo camps",
    when="Dates are not set yet. Leave your details and we write to you first when registration opens."),
  "bjj": dict(path="/camps/bjj-grappling-georgia/", disc="bjj",
    title="BJJ Camps in Georgia 2027: Jiu-Jitsu Camp in Bakuriani | CHIDAOBA",
    desc="BJJ camps in Georgia (the country). Winter camp in Bakuriani, 19 to 24 January 2027: six days, three sessions and three meals a day, 900 GEL (about €310), 2.5 hours from Tbilisi. Spring camp in Svaneti.",
    h1="BJJ camps in Georgia",
    lead="Brazilian jiu-jitsu and no-gi grappling camps in Georgia, the country in the Caucasus. The next camp is in Bakuriani, a ski resort about 2.5 hours from Tbilisi, from 19 to 24 January 2027: 900 GEL (about €310) with hotel, meals and training. A spring camp in the mountains of Svaneti follows.",
    why_h="Why train jiu-jitsu in Georgia",
    why=[("A growing BJJ community", "Brazilian jiu-jitsu and no-gi grappling are growing quickly in Georgia. New academies are opening in Tbilisi, and international tournaments are now held in the city."),
         ("Wrestlers and judoka", "Many Georgian grapplers come from wrestling or judo, so training is technical and physically demanding, with strong takedowns."),
         ("Two mountain venues", "The winter camp is at Hotel Eurika in Bakuriani, with the tatami hall inside the hotel. The spring camp venue in Svaneti has an 800 m² hall with tatami, a gym, sauna and pool, with rooms and 3-4 meals a day on site.")],
    champ_h="", champs=[],
    faq_extra=[("How much does a BJJ camp in Georgia cost?", "The Bakuriani winter camp costs 900 GEL (about €310) for six days: five nights at the hotel, three meals a day, three training sessions a day and the bus. Ski passes are not included. The spring camp price is published on its page when registration opens."),
               ("How far is the camp from Tbilisi?", "Bakuriani is about 170 km from Tbilisi, roughly 2.5 hours by road. The camp bus leaves from Rustavi, next to Tbilisi, and brings the group back at the end. Flying in? Fly to Tbilisi and message us; we help you get to the bus."),
               ("Is there a BJJ camp in Tbilisi?", "Our camps are in the mountains, in Bakuriani in winter and Svaneti in spring, with Tbilisi as the arrival city. Tbilisi also has several BJJ academies that welcome visitors for drop-in classes.")],
    empty_h="No BJJ camp dates yet", interest="Future BJJ and grappling camps",
    when="The next camp is in Bakuriani from 19 to 24 January 2027. The spring camp in Svaneti follows; its dates are published on the camp page as soon as they are set."),
}
SPORT_NAV = [("bjj", "BJJ and grappling"), ("wrestling", "Wrestling"), ("judo", "Judo")]

SP_RING = {'bjj': ('/assets/img/camps/bakuriani/eurika-hotel-snow.jpg', ['Jiu-jitsu', 'Grappling', 'Bakuriani', 'Svaneti', 'Georgia']), 'wrestling': ('/assets/img/heritage/championship-today.webp', ['Wrestling', 'Freestyle', 'Greco-Roman', 'Chidaoba', 'Georgia']), 'judo': ('/assets/img/heritage/festival-archive.webp', ['Judo', 'Tbilisi', 'Georgia', 'Judo', 'Chidaoba'])}
def sport_page(key):
    s = SPORT_PAGES[key]
    why = "".join(f'<div><h3>{t}</h3><p>{d}</p></div>' for t, d in s["why"])
    champs = ""
    if s["champs"]:
        li = "".join(f'<li><b>{n}</b><span>{w}</span><em>{y}</em></li>' for n, w, y in s["champs"])
        champs = f'<div class="sp-champs"><h3 class="display h-md">{s["champ_h"]}</h3><ul>{li}</ul><a class="link link-go" href="/georgia/#champions">All Georgian champions</a></div>'
    faqs = s.get("faq_extra", []) + [("When are the camps?", s["when"]),
            ("Where do the camps take place?", "Each camp page shows where the camp takes place. The January camp is at Hotel Eurika in Bakuriani, and the spring camp is at a sports complex in Svaneti, in the mountains of north-west Georgia."),
            CAMP_FAQS[3], CAMP_FAQS[4],
            ("Is Georgia safe to visit?", "Yes. The US State Department rates Georgia Level 1, the lowest of its four risk levels. Visas, insurance and flights are covered on the Why Georgia page."),
            CAMP_FAQS[0], CAMP_FAQS[1]]
    fq = "".join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs)
    ld = [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
              {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Camps", "item": SITE + "/camps/"},
              {"@type": "ListItem", "position": 2, "name": s["h1"], "item": SITE + s["path"]}]}]
    ld_html = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + '</script>' for x in ld)
    others = "".join(f'<a href="{SPORT_PAGES[k]["path"]}"><b>{SPORT_PAGES[k]["h1"]}</b><span>{SPORT_PAGES[k]["lead"].split(".")[0]}.</span></a>' for k, _ in SPORT_NAV if k != key)
    return f"""
<section class="page-hero dark camps-hero sp-hero">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap" style="position:relative">
    <p class="label soft sp-crumb"><a href="/camps/">Camps</a></p>
    <h1 class="display h-xl"><span class="ln"><span>{s["h1"]}</span></span></h1>
    <p class="lead soft fade-load">{s["lead"]}</p>
  </div>
</section>

<section class="section dark cz" aria-labelledby="sp-camps">
  <div class="wrap">
    <div class="cz-head"><h2 id="sp-camps" class="display h-lg">Upcoming camps</h2></div>
    <div id="sport-camps" class="camp-list" data-sport="{s["disc"]}" data-interest="{s["interest"]}" aria-live="polite"><p class="sp-empty-h" hidden>{s["empty_h"]}</p><!--CAMPLIST:{s["disc"]}--></div>
  </div>
</section>

<section class="section light" aria-labelledby="sp-why">
  <div class="wrap">
    <div class="cz-head"><h2 id="sp-why" class="display h-lg">{s["why_h"]}</h2></div>
    <div class="sp-why stagger">{why}</div>
    {champs}
  </div>
</section>

<section class="section light sp-faq-sec" aria-labelledby="sp-faq">
  <div class="wrap">
    <div class="cz-head"><h2 id="sp-faq" class="display h-lg">Questions</h2></div>
    <div class="faq sp-faq">{fq}</div>{ld_html}
  </div>
</section>

<section class="section dark cz" aria-labelledby="sp-more">
  <div class="wrap">
    <div class="cz-head"><h2 id="sp-more" class="display h-lg">Other camps</h2></div>
    <div class="cz-before cz-more">{others}<a href="/georgia/"><b>Why train in Georgia</b><span>Champions, food, travel and safety.</span></a></div>
  </div>
</section>
"""

def camps():
    faqs = CAMP_FAQS
    fq = "".join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs)
    faq_ld = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}, ensure_ascii=False) + '</script>'
    tabs = [("all", "All camps", "Every sport"), ("bjj", "BJJ &amp; Grappling", "Gi and no-gi"), ("wrestling", "Wrestling", "Freestyle &amp; Greco-Roman"), ("judo", "Judo", "Throws and groundwork")]
    tb = "".join(f'<button type="button" data-f="{k}" aria-pressed="{"true" if k == "all" else "false"}"><b>{t}</b><span>{sub}</span><em data-n="{k}"></em></button>' for k, t, sub in tabs)
    chapters = [("camps", "Camps"), ("venues", "Venues"), ("coaches", "Coaches"), ("how", "How to sign up"), ("before", "Before you go"), ("club", "Club camps")]
    ch = "".join(f'<a href="#{k}"><b>{i+1:02d}</b> {t}</a>' for i, (k, t) in enumerate(chapters))
    return f"""
<section class="page-hero dark camps-hero">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap" style="position:relative">
    <h1 class="display h-xl"><span class="ln"><span>Camps in Georgia</span></span></h1>
    <p class="lead soft fade-load">Training camps for BJJ and grappling, freestyle and Greco-Roman wrestling, and judo, with experienced local coaches.</p>
    <a class="hero-story fade-load" href="/georgia/" style="margin-top:22px">Why train in Georgia {arrow()}</a>
  </div>
</section>

<section class="section dark camps-list-sec cz" id="camps" aria-labelledby="cz-camps">
  <div class="wrap">
    <div class="cz-head"><h2 id="cz-camps" class="display h-lg">Upcoming camps</h2><p class="body soft" id="camps-sum"></p></div>
    <div class="disc-tabs sport-pick" role="group" aria-label="Choose your sport" hidden>{tb}</div>
    <div id="camp-list" class="camp-list" aria-live="polite"><!--CAMPLIST:all--></div>
    <div id="venue-strip" class="cz-vstrip" hidden></div>
  </div>
</section>

<section class="section light venues-sec cz" id="venues" aria-labelledby="cz-venues" hidden>
  <div class="wrap">
    <div class="cz-head"><h2 id="cz-venues" class="display h-lg">Venues</h2><p class="body muted">Where we train: halls, accommodation and meals in one place.</p></div>
    <div id="venue-list" class="venue-list"></div>
  </div>
</section>

<section class="section dark coaches-sec cz" id="coaches" aria-labelledby="co-title" hidden>
  <div class="wrap">
    <div class="cz-head"><h2 id="co-title" class="display h-lg">Coaches</h2><p class="body soft">The coaches who lead our camps, with their titles and experience.</p></div>
    <div class="co-tabs" role="group" aria-label="Coaches by sport">
      <button type="button" data-f="all" aria-pressed="true">All</button><button type="button" data-f="bjj" aria-pressed="false">BJJ &amp; grappling</button><button type="button" data-f="wrestling" aria-pressed="false">Wrestling</button><button type="button" data-f="judo" aria-pressed="false">Judo</button>
    </div>
    <div id="coach-list" class="co-grid" aria-live="polite"></div>
  </div>
</section>

<section class="section light cz" id="how" aria-labelledby="cz-how">
  <div class="wrap">
    <div class="cz-head"><h2 id="cz-how" class="display h-lg">How to sign up</h2><p class="body muted">Three steps, and nothing to pay when you send a request.</p></div>
    <div class="steps stagger">
      <div><span class="n">01</span><h3>Choose</h3><p>Pick your sport and open the camp that suits you. Each camp page shows the dates, programme, coaches and price.</p></div>
      <div><span class="n">02</span><h3>Request</h3><p>Fill in a short form and send it. It takes a minute and there is no payment.</p></div>
      <div><span class="n">03</span><h3>Train</h3><p>We confirm your spot on WhatsApp or email within 24 hours and send everything you need before you arrive.</p></div>
    </div>
  </div>
</section>

{reviews_band("alt", "camp")}
<section class="section dark cz cz-int-sec" id="interest" aria-labelledby="cz-int">
  <div class="wrap">
    <div class="cz-interest">
      <div class="ci-t"><h2 id="cz-int" class="display h-md">Interested in a camp?</h2><p class="body soft">Tell us a little about yourself. We write to you on WhatsApp with the details and you decide later. Nothing to pay and no commitment.</p></div>
      <form class="js-form ci-form" data-db="interest" data-done="interest-done" novalidate>
        <input type="hidden" name="subject" value="Camp interest, chidaoba.com">
        <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
        <div class="field"><label for="ci-name">Name</label><input id="ci-name" name="name" autocomplete="name" required></div>
        <div class="field"><label for="ci-phone">WhatsApp number</label><input id="ci-phone" name="phone" type="tel" autocomplete="tel" inputmode="tel" placeholder="+995 ..." required pattern=".*[0-9].*[0-9].*[0-9].*[0-9].*[0-9].*[0-9].*[0-9].*"></div>
        <div class="field full"><label for="ci-camp">Camp</label><select id="ci-camp" name="camp"><optgroup label="Future camps" id="ci-future"><option value="Any camp">Any camp</option><option value="Future BJJ and grappling camps">BJJ and grappling</option><option value="Future wrestling camps">Wrestling</option><option value="Future judo camps">Judo</option></optgroup></select></div>
        <div class="field"><label for="ci-country">Country</label><input id="ci-country" name="country" autocomplete="country-name" required></div>
        <div class="field"><label for="ci-exp">Experience</label><select id="ci-exp" name="experience" required><option value="">Select…</option><option>Beginner</option><option>Under 1 year</option><option>1 to 3 years</option><option>3 to 5 years</option><option>5+ years</option><option>Competitive athlete</option></select></div>
        <div class="field"><label for="ci-level">Belt / level <em>optional</em></label><input id="ci-level" name="level"></div>
        <div class="field"><label for="ci-club">Club or academy <em>optional</em></label><input id="ci-club" name="club" autocomplete="organization"></div>
        <div class="field full"><label for="ci-why">Why do you want to come?</label><textarea id="ci-why" name="message" rows="3" maxlength="1500" required minlength="10" placeholder="What you hope to get from the camp, who you are coming with, any questions."></textarea></div>
        <div class="field full" id="notify"><label for="ci-email">Email</label><input id="ci-email" name="email" type="email" autocomplete="email" required></div>
        <label class="consent"><input type="checkbox" name="camp_news" value="yes"><span>Also email me new camp dates. You can unsubscribe at any time.</span></label>
        <label class="consent"><input type="checkbox" name="consent" value="yes" required><span>I agree that CHIDAOBA may use these details to reply to me, as described in the <a href="/privacy/">privacy notice</a>.</span></label>
        <div class="form-foot"><button class="btn btn-primary" type="submit">I am interested</button><p class="form-msg" aria-live="polite"></p></div>
      </form>
      <div class="done" id="interest-done" role="status"><h3 class="display h-md">Thank you<span class="dot">.</span></h3><p class="body soft">We will write to you on WhatsApp, usually within a day.</p></div>
    </div>
  </div>
</section>

<section class="section light cz" id="before" aria-labelledby="cz-before">
  <div class="wrap">
    <div class="cz-head"><h2 id="cz-before" class="display h-lg">Good to know</h2></div>
    <div class="cz-before cz-more">
      <a href="/camps/prepare/"><b>Before you go</b><span>The waiver to sign, what to expect and what to bring.</span></a>
      <a href="/camps/waivers/"><b>Waivers</b><span>Adult and under 18, ready to download and print.</span></a>
      <a href="/contact/?about=club#ask"><b>Camps for your club</b><span>We can build a private camp around your team’s level, dates and budget.</span></a>
    </div>
  </div>
</section>
"""

# ---- camp details written into the HTML (from _src/data/camps.json, refreshed by a GitHub job) ----
def _camps():
    p = os.path.join(ROOT, "_src", "data", "camps.json")
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return []
CAMP_URLS = {"bjj-grappling-spring-2027": "/camps/spring-2027/", "bakuriani-winter-2027": "/camps/bakuriani-winter-2027/", "andre-galvao-seminar-tbilisi": "/seminars/andre-galvao-tbilisi/"}
MONTHS = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
          "ka": ["იანვარი", "თებერვალი", "მარტი", "აპრილი", "მაისი", "ივნისი", "ივლისი", "აგვისტო", "სექტემბერი", "ოქტომბერი", "ნოემბერი", "დეკემბერი"]}
SL = {"en": {"all": "All camps", "dates": "Dates", "where": "Where", "level": "Level", "soon": "Dates coming soon", "inc": "Included", "exc": "Not included",
             "what": "What’s included", "day": "A day at camp", "faq": "Questions", "view": "View camp"},
      "ka": {"all": "ყველა ბანაკი", "dates": "თარიღები", "where": "სად", "level": "დონე", "soon": "თარიღები მალე გამოცხადდება", "inc": "შედის", "exc": "არ შედის",
             "what": "რა შედის", "day": "ბანაკის დღე", "faq": "კითხვები", "view": "ბანაკის ნახვა"}}
def _loc(c, lang):
    if lang != "ka":
        return c
    def li(o):
        if isinstance(o, list): return [li(x) for x in o]
        if not isinstance(o, dict): return o
        r = {k: li(v) for k, v in o.items() if not k.endswith("_ka")}
        for k, v in o.items():
            if k.endswith("_ka") and (v if isinstance(v, list) else (v is not None and str(v).strip())):
                r[k[:-3]] = li(v)
        return r
    r = li(c)
    for f, v in (c.get("ka") or {}).items():
        if v if isinstance(v, list) else (v is not None and str(v).strip()):
            r[f] = v
    return r
def _date(d, lang):
    y, m, dd = (int(x) for x in d[:10].split("-")); return f"{dd} {MONTHS[lang][m-1]} {y}"
def _dates(c, lang):
    s, e2 = c.get("start_date"), c.get("end_date")
    if not s: return c.get("dates_note") or SL[lang]["soon"]
    return _date(s, lang) + (" – " + _date(e2, lang) if e2 and e2 != s else "")
def _url(c, lang):
    u = CAMP_URLS.get(c["slug"], "/camps/camp/?c=" + c["slug"])
    return ("/ka" + u) if lang == "ka" else u
def _e(s): return html.escape(str(s or ""))
DISC_LD = {"bjj": "Brazilian jiu-jitsu", "grappling": "Grappling", "wrestling": "Wrestling", "judo": "Judo"}
def event_ld(slug):
    """A camp's or seminar's own questions and answers as structured data, read by Google and AI assistants."""
    c = next((x for x in _camps() if x.get("slug") == slug), None)
    if not c or c.get("status") != "published": return ""
    qa = [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in (c.get("faq") or []) if f.get("q") and f.get("a")]
    if not qa: return ""
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": qa}, ensure_ascii=False) + '</script>'

def camp_static(slug, lang):
    """The main facts of one camp as plain HTML. The camp script replaces it with the full page."""
    c = next((x for x in _camps() if x.get("slug") == slug), None)
    if not c: return ""
    c, L = _loc(c, lang), SL[lang]
    where = ", ".join(x for x in (c.get("venue"), c.get("city"), c.get("country")) if x)
    facts = f'<div class="facts-row"><div class="fact"><span class="label">{L["dates"]}</span><b>{_e(_dates(c, lang))}</b></div>' + \
            (f'<div class="fact"><span class="label">{L["where"]}</span><b>{_e(where)}</b></div>' if where else "") + \
            (f'<div class="fact"><span class="label">{L["level"]}</span><b>{_e(c.get("level"))}</b></div>' if c.get("level") else "") + "</div>"
    sem = (c.get("kind") or "camp") == "seminar"
    out = f'<section class="camp-hero dark"><div class="wrap"><a class="back label muted" href="{"/ka" if lang == "ka" else ""}/{"seminars" if sem else "camps"}/">← {"All seminars" if sem and lang == "en" else L["all"]}</a><h1 class="display h-lg">{_e(c.get("title"))}</h1>{facts}</div></section>'
    body = ""
    if c.get("summary"): body += f'<p class="lead">{_e(c["summary"])}</p>'
    if c.get("description"): body += "".join(f"<p>{_e(p)}</p>" for p in str(c["description"]).split("\n") if p.strip())
    inc, exc = c.get("included") or [], c.get("excluded") or []
    if inc or exc:
        body += f'<div class="camp-block"><h2 class="display h-md">{L["what"]}</h2><h3>{L["inc"]}</h3><ul>' + "".join(f"<li>{_e(t)}</li>" for t in inc) + \
                f'</ul><h3>{L["exc"]}</h3><ul>' + "".join(f"<li>{_e(t)}</li>" for t in exc) + "</ul></div>"
    day = next((d for d in (c.get("schedule") or []) if d and d.get("items")), None)
    if day:
        body += f'<div class="camp-block"><h2 class="display h-md">{L["day"]}</h2><ul>' + "".join(f'<li>{_e(i.get("time"))} {_e(i.get("title"))}</li>' for i in day["items"]) + "</ul></div>"
    if c.get("faq"):
        body += f'<div class="camp-block"><h2 class="display h-md">{L["faq"]}</h2><div class="faq">' + "".join(f'<details><summary>{_e(f.get("q"))}</summary><p>{_e(f.get("a"))}</p></details>' for f in c["faq"]) + "</div></div>"
    out += f'<section class="section light camp-body"><div class="wrap"><div class="camp-main">{body}</div></div></section>'
    if c.get("start_date"):
        ev = {"@context": "https://schema.org", "@type": "Event", "name": c.get("title"), "startDate": c["start_date"][:10], "endDate": (c.get("end_date") or c["start_date"])[:10],
              "eventStatus": "https://schema.org/EventCancelled" if c.get("status") == "cancelled" else "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
              "location": {"@type": "Place", "name": c.get("venue") or where, "address": {"@type": "PostalAddress", "addressLocality": c.get("city") or where, "addressCountry": "GE",
                           **({"streetAddress": c["address"]} if c.get("address") else {})}}, "description": c.get("summary") or "",
              "sport": DISC_LD.get(c.get("discipline"), "Martial arts"),
              "organizer": {"@type": "SportsOrganization", "@id": SITE + "/#org", "name": "CHIDAOBA", "url": SITE}, "url": SITE + _url(c, lang)}
        if c.get("age_min"): ev["typicalAgeRange"] = str(c["age_min"]) + "-"
        if c.get("cover_url"): ev["image"] = [c["cover_url"]]
        pr = [p.get("price") for p in (c.get("packages") or []) if p.get("price") is not None]
        # when booking opened: the first day the camp page was published (kept in first_seen.json), so the date stays fixed
        try: _first = json.load(open(os.path.join(ROOT, "_src", "data", "first_seen.json"), encoding="utf-8"))
        except Exception: _first = {}
        _vf = _first.get(c.get("slug"))
        if not _vf:
            _vf = str(__import__("datetime").date.today()); _first[c.get("slug")] = _vf
            json.dump(_first, open(os.path.join(ROOT, "_src", "data", "first_seen.json"), "w", encoding="utf-8"), indent=1, sort_keys=True)
        if pr: ev["offers"] = [{"@type": "Offer", "name": p.get("name"), "price": p["price"], "priceCurrency": c.get("currency") or "EUR", "availability": "https://schema.org/InStock", "url": SITE + _url(c, lang), "validFrom": _vf}
                               for p in (c.get("packages") or []) if p.get("price") is not None]
        co = [k.get("name") for k in (c.get("coaches") or []) if k.get("name")]
        if co: ev["performer"] = [{"@type": "Person", "name": n} for n in co]
        out += '<script type="application/ld+json">' + json.dumps(ev, ensure_ascii=False) + "</script>"
    return out
def camps_static_list(lang, disc=None, kind="camp"):
    """Plain links to the upcoming camps, replaced by the camp cards once the page script runs."""
    L = SL[lang]
    cs = [_loc(c, lang) for c in _camps() if c.get("status") != "completed" and (c.get("kind") or "camp") == kind and (not disc or c.get("discipline") == disc)]
    def cover(c):
        u = c.get("cover_url") or next((g.get("url") for g in (c.get("gallery") or []) if g.get("url")), None) or ({"mulakhi": "/assets/venues/mulakhi/exterior.webp"}.get(c.get("venue_key") or ""))
        return (u or "").replace(SITE, "")
    return "".join(f'<a class="camp-card camp-pre" href="{_url(c, lang)}">' + (f'<div class="cp-img"><img src="{_e(cover(c))}" alt="" loading="lazy" decoding="async"></div>' if cover(c) else "") + f'<div class="cc-body"><h3 class="display h-md">{_e(c.get("title"))}</h3>'
                   f'<p class="body">{_e(_dates(c, lang))}{(" · " + _e(", ".join(x for x in (c.get("venue"), c.get("city")) if x))) if c.get("venue") or c.get("city") else ""}</p>'
                   f'<span class="link link-go">{L["view"]}</span></div></a>' for c in cs)

NX = {"en": {"from": "from", "days": "days", "req": "Request a spot", "see": "See camp", "none": "No {s} camp dates yet", "noneb": "Tell us you are interested and we will write when dates open.",
             "int": "I am interested", "also": "Also", "soon": "Dates coming soon"},
      "ka": {"from": "ფასი", "days": "დღე", "req": "ადგილის მოთხოვნა", "see": "ბანაკის ნახვა", "none": "{s}: ბანაკის თარიღები ჯერ არ არის", "noneb": "გვითხარით, რომ დაინტერესებული ხართ და მოგწერთ, როცა თარიღები გამოცხადდება.",
             "int": "დაინტერესებული ვარ", "also": "ასევე", "soon": "თარიღები მალე გამოცხადდება"}}
NX_SPORTS = [("bjj", "BJJ", "BJJ"), ("wrestling", "Wrestling", "ჭიდაობა"), ("judo", "Judo", "ძიუდო")]
def next_camps(lang):
    L, pre = NX[lang], ("/ka" if lang == "ka" else "")
    allc = [c for c in _camps() if c.get("status") == "published"]
    allc.sort(key=lambda c: c.get("start_date") or "9999")
    out = ""
    for k, en, ka in NX_SPORTS:
        name = ka if lang == "ka" else en
        cs = [_loc(c, lang) for c in allc if c.get("discipline") == k]
        if cs:
            c = cs[0]
            s, e2 = c.get("start_date"), c.get("end_date")
            if s:
                y, m, d = (int(x) for x in s[:10].split("-"))
                d2 = int(e2[8:10]) if e2 and e2[:7] == s[:7] else None
                big = f"{d}–{d2}" if d2 and d2 != d else str(d)
                small = f"{MONTHS[lang][m-1]} {y}"
            else:
                big, small = "", _e(c.get("dates_note") or L["soon"])
            days = ""
            if s and e2:
                from datetime import date as _d
                n = (_d.fromisoformat(e2[:10]) - _d.fromisoformat(s[:10])).days + 1
                days = f"{n} {L['days']}"
            prices = [p.get("price") for p in (c.get("packages") or []) if p.get("price")]
            price = f"{L['from']} {min(prices):g} {c.get('currency') or ''}".strip() if prices else ""
            if prices and lang == "en" and eur(min(prices), c.get("currency")): price += f" ({eur(min(prices), c.get('currency'))})"
            where = ", ".join(x for x in (c.get("venue"), c.get("city")) if x)
            meta = " · ".join(x for x in (where, days, price) if x)
            more = "".join(f'<a class="nx-more" href="{_url(o, lang)}">{L["also"]}: {_e(o.get("title"))}</a>' for o in cs[1:3])
            date = (f'<div class="nx-d"><b>{big}</b><span>{small}</span></div>' if big else f'<div class="nx-d nx-d-soon"><span>{small}</span></div>')
            body = (f'{date}<div class="nx-b"><h3>{_e(c.get("title"))}</h3><p>{_e(meta)}</p></div>'
                    f'<a class="btn btn-primary nx-go" href="{_url(c, lang)}#book">{L["req"]}</a>{more}')
        else:
            body = (f'<div class="nx-b nx-none"><h3>{L["none"].replace("{s}", name)}</h3><p>{L["noneb"]}</p></div>'
                    f'<a class="btn btn-ghost nx-go" href="{pre}/camps/?interest={k}#interest">{L["int"]}</a>')
        out += f'<div class="nx-p" data-nx-p="{k}">{body}</div>'
    return out

def camp_detail():
    return '<div id="camp-root"><!--CAMPSTATIC--></div>' + reviews_band("alt", "camp") + \
        f'<section class="section dark notify-sec" id="notify"><div class="wrap notify-in">{newsletter_form("camp", interests=("bjj", "wrestling", "judo"), title="Hear about the next camps", sub="We email you when new dates open for your sports.", btn="Notify me", hidden=("camps",))}</div></section>'

def venue_page():
    return '<div id="venue-root"><section class="page-hero dark"><div class="wrap"><p class="body soft">Loading venue…</p></div></section></div>'

def admin():
    return ""

def community():
    return inner("Community", "Community",
                 "Athletes, coaches and clubs from Georgia and abroad.",
                 "Athlete profiles and a club directory are coming soon<span class=\"dot\">.</span>",
                 ["Athletes", "Coaches", "Clubs &amp; Academies", "International Community"],
                 ig_btn("Get in touch on Instagram"))

def journal():
    return inner("Journal", "Journal<span class=\"dot\">.</span>",
                 "Articles about Georgian wrestling and grappling: history, technique, training and interviews.",
                 "The first articles are coming soon<span class=\"dot\">.</span>",
                 ["Heritage", "Technique", "Training", "Interviews", "Athletes", "Events", "Culture", "News"], ig_btn())

def georgia():
    roots = [
        "Wrestling has been part of Georgian life for centuries.",
        "Chidaoba, the traditional Georgian wrestling, was used to prepare soldiers and later became a popular public sport.",
        "Today almost every village and city has a wrestling club, and many children start training at a young age.",
        "Training here means training in a country where these sports are taken seriously.",
    ]
    rt = "".join(f'<div class="scrub-item"><span class="n">{i+1:02d}</span><p class="scrub">{t}</p></div>' for i, t in enumerate(roots))
    chapters = [("champions", "Champions"), ("newwave", "BJJ and grappling"), ("land", "Nature"),
                ("table", "Food"), ("people", "Hospitality"), ("know", "Travel and safety")]
    ch = "".join(f'<a href="#{k}"><b>{i+1:02d}</b> {t}</a>' for i, (k, t) in enumerate(chapters))
    day = [("08:00", "Breakfast"), ("10:00", "Morning session: technique"),
           ("13:00", "Lunch"), ("14:00", "Rest and free time"),
           ("18:00", "Evening session: sparring"), ("20:30", "Dinner")]
    dl = "".join(f'<li><span>{t}</span><b>{x}</b></li>' for t, x in day)
    food = [("Khinkali", "Dumplings filled with spiced meat and broth."),
            ("Khachapuri", "Bread baked with cheese. The Adjarian version is topped with egg and butter."),
            ("Mtsvadi", "Grilled meat, traditionally cooked over vine branches."),
            ("Pkhali &amp; badrijani", "Vegetables with walnut paste, and fried aubergine rolls with walnut filling."),
            ("Lobio", "Bean stew cooked in a clay pot, served with cornbread."),
            ("Churchkhela", "Walnuts coated in thickened grape juice. A traditional snack.")]
    fd = "".join(f'<div class="food"><h3>{n}</h3><p>{d}</p></div>' for n, d in food)
    know = [("Is it safe?", "Yes. Georgia is a safe country for visitors. The US State Department rates it Level 1, the lowest of its four risk levels. Foreign governments advise against travel to the two Russian-occupied regions, Abkhazia and South Ossetia. No camp takes place there. Use the same care you would in any country you do not know."),
            ("Insurance", "Strongly recommended. Choose a policy that covers sports injuries. Since 1 January 2026 Georgia's entry rules call for health and accident cover of at least 30,000 GEL for the whole stay, and border officers can ask for the policy. A PDF on your phone, in English or Georgian, is accepted."),
            ("Visa", "Citizens of many countries, including the EU, UK and US, can stay without a visa for up to a year. Check the rules for your passport before you book."),
            ("Flights", "International airports in Tbilisi, Kutaisi and Batumi, with direct routes from across Europe and the Middle East."),
            ("Getting to camp", "Every camp page shows where the camp takes place. Everyone registered gets travel details and transfer options from us before the camp."),
            ("Health and emergencies", "The emergency number is 112, for police, ambulance and fire. Larger towns have hospitals and pharmacies. If you take prescription medicine, check Georgia's rules before you travel and carry the prescription."),
            ("Money", "The Georgian lari (GEL). Cards work almost everywhere in cities. Bring some cash for villages and markets."),
            ("Language", "Georgian, with its own alphabet. Many young people speak English, and our team is with you the whole camp."),
            ("When to come", "Late spring to early autumn for mountain camps. Tbilisi works all year. The time zone is GMT+4, with no clock changes.")]
    kn = "".join(f'<div><h3 class="kn-h">{t}</h3><p>{d}</p></div>' for t, d in know)
    return f"""
<div class="cx gx">
<section class="cx-hero dark" aria-labelledby="g-title">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap">
    <h1 id="g-title" class="display"><span class="ln"><span>Why train in Georgia</span></span></h1>
    <p class="lead soft fade-load">Georgia has a long wrestling tradition, world-class judo and wrestling athletes and a growing BJJ community. It is also an easy and affordable country to visit, with mountains, sea and great food.</p>
  </div>
</section>

<nav class="chapters" aria-label="Chapters"><div class="wrap">{ch}</div></nav>


<section class="section light" id="champions" aria-labelledby="champ-title">
  <div class="wrap">
    <div class="sec-head" style="margin-bottom:48px">
      <h2 id="champ-title" class="display h-lg">A small country with many champions</h2>
      <p class="body muted">Most of Georgia's Olympic medals come from judo and wrestling.</p>
    </div>
    <div class="ch-stats stagger">
      <div><b>3.9M</b><span>People living in Georgia</span></div>
      <div><b data-count="48">48</b><span>Olympic medals since 1996, 36 of them in judo and wrestling</span></div>
      <div><b data-count="9">9</b><span>Olympic gold medals in judo and wrestling</span></div>
      <div><b>1 : 82,000</b><span>One Olympic medal for every 82,000 people</span></div>
    </div>
    <div class="ch-tabs" data-tabs>
    <div class="ch-tablist" role="tablist" aria-label="Champions">
      <button type="button" role="tab" id="cht-1" aria-controls="chp-1" aria-selected="true">Olympic</button>
      <button type="button" role="tab" id="cht-2" aria-controls="chp-2" aria-selected="false" tabindex="-1">World</button>
      <button type="button" role="tab" id="cht-3" aria-controls="chp-3" aria-selected="false" tabindex="-1">European</button>
    </div>
    <div class="ch-eu ch-first" role="tabpanel" id="chp-1" aria-labelledby="cht-1">
      <h3>Olympic champions</h3><p class="body muted">All Olympic titles in judo and wrestling</p>
      <div class="ch-lists ch-lists-eu">
        <div><h4>Judo</h4><ul><li><b>Zurab Zviadauri</b><span>90 kg</span><em>2004</em></li><li><b>Irakli Tsirekidze</b><span>90 kg</span><em>2008</em></li><li><b>Lasha Shavdatuashvili</b><span>66 kg</span><em>2012</em></li><li><b>Lasha Bekauri</b><span>90 kg</span><em>2020, 2024</em></li></ul></div>
        <div><h4>Wrestling</h4><ul><li><b>Manuchar Kvirkvelia</b><span>Greco-Roman, 74 kg</span><em>2008</em></li><li><b>Revaz Mindorashvili</b><span>Freestyle, 84 kg</span><em>2008</em></li><li><b>Vladimer Khinchegashvili</b><span>Freestyle, 57 kg</span><em>2016</em></li><li><b>Geno Petriashvili</b><span>Freestyle, 125 kg</span><em>2024</em></li></ul></div>
      </div>
    </div>
    <div class="ch-eu" role="tabpanel" id="chp-2" aria-labelledby="cht-2">
      <h3>World champions</h3><p class="body muted">Senior world titles, 2022 to 2026</p>
      <div class="ch-lists ch-lists-eu">
        <div><h4>Judo</h4><ul><li><b>Tato Grigalashvili</b><span>81 kg</span><em>2022, 2023, 2024, 2026</em></li><li><b>Luka Maisuradze</b><span>90 kg</span><em>2023</em></li><li><b>Giorgi Sardalashvili</b><span>60 kg</span><em>2024</em></li><li><b>Eteri Liparteliani</b><span>57 kg</span><em>2025</em></li><li><b>Georgia national team</b><span>Mixed team</span><em>2025</em></li><li><b>Ilia Sulamanidze</b><span>100 kg</span><em>2026</em></li></ul></div>
        <div><h4>Wrestling</h4><ul><li><b>Leri Abuladze</b><span>Greco-Roman, 63 kg</span><em>2023</em></li><li><b>Vakhtang Lolua</b><span>Greco-Roman, 55 kg</span><em>2025</em></li></ul></div>
      </div>
    </div>
    <div class="ch-eu" role="tabpanel" id="chp-3" aria-labelledby="cht-3">
      <h3>European champions</h3><p class="body muted">Senior European titles, 2022 to 2026</p>
      <div class="ch-lists ch-lists-eu">
        <div><h4>Judo</h4><ul><li><b>Tato Grigalashvili</b><span>81 kg</span><em>2022, 2024</em></li><li><b>Luka Maisuradze</b><span>90 kg</span><em>2022, 2026</em></li><li><b>Vazha Margvelashvili</b><span>66 kg</span><em>2024</em></li><li><b>Giorgi Sardalashvili</b><span>60 kg</span><em>2025</em></li><li><b>Ilia Sulamanidze</b><span>100 kg</span><em>2025</em></li><li><b>Georgia national team</b><span>Mixed team</span><em>2023, 2025</em></li><li><b>Eteri Liparteliani</b><span>57 kg</span><em>2026</em></li><li><b>Lasha Shavdatuashvili</b><span>73 kg</span><em>2026</em></li><li><b>Guram Tushishvili</b><span>Over 100 kg</span><em>2026</em></li></ul></div>
        <div><h4>Wrestling</h4><ul><li><b>Leri Abuladze</b><span>Greco-Roman, 63 kg</span><em>2022, 2023</em></li><li><b>Zurabi Iakobishvili</b><span>Freestyle, 70 kg</span><em>2022</em></li><li><b>Givi Matcharashvili</b><span>Freestyle, 97 kg</span><em>2023, 2024, 2025</em></li></ul></div>
      </div>
    </div>
    </div>
    <div class="ch-history">
      <h3 class="display h-md">Judo and wrestling are national sports</h3>
      <div class="ch-history-t">
        <p>Wrestling has been part of Georgian life for centuries. Chidaoba, the traditional wrestling, was the highlight of village festivals, and its grips and throws carried over into sambo, judo and Olympic wrestling.</p>
        <p>In the Soviet era Georgians were among the strongest wrestlers and judoka of the whole union. Anzor Kiknadze and Parnaoz Chikviladze won bronze at the first Olympic judo event in 1964, and Levan Tediashvili won Olympic freestyle gold in 1972 and 1976.</p>
        <p>Today judo and wrestling are national sports. There are clubs in towns and villages across the country, children start young, and every Olympic or world medal is national news.</p>
      </div>
    </div>
  </div>
</section>

<section class="section dark" id="newwave" aria-labelledby="nw-title">
  <div class="wrap gx-split">
    <div class="stagger">
      <h2 id="nw-title" class="display h-lg">A growing BJJ community</h2>
    </div>
    <div class="stagger">
      <p class="lead soft">Brazilian jiu-jitsu and no-gi grappling are growing quickly in Georgia. New academies are opening in Tbilisi, and international tournaments are now held in the city.</p>
      <p class="body soft">Many local athletes also have a wrestling or judo background, so training is technical and physically demanding.</p>
      <ul class="chips gx-chips"><li>Brazilian jiu-jitsu</li><li>No-gi</li><li>Freestyle</li><li>Greco-Roman</li><li>Judo</li></ul>
    </div>
  </div>
</section>


<section class="section light" id="land" aria-labelledby="land-title">
  <div class="wrap">
    <div class="sec-head" style="margin-bottom:48px">
      <h2 id="land-title" class="display h-lg">Mountains, sea and good weather</h2>
      <p class="body muted">Georgia is a small country with a lot of variety. The mountains and the Black Sea coast are both a few hours from Tbilisi.</p>
    </div>
    <div class="pillars stagger gx-land">
      <div><b>The mountains</b><p>The Greater Caucasus runs along the north of the country, with peaks above 5,000 m. Mountain regions such as Svaneti stay cool in summer, which makes them good for training.</p></div>
      <div><b>The sea</b><p>The Black Sea coast around Batumi has beaches and warm water in summer. A good option for rest days or after the camp.</p></div>
      <div><b>The seasons</b><p>Summers are warm and sunny, spring and autumn are mild, and winters bring snow to the mountains. Most camps run from late spring to early autumn.</p></div>
    </div>
  </div>
</section>

<section class="section dark why" id="table" aria-labelledby="table-title">
  <div class="wrap">
    <div class="why-grid">
      <h2 id="table-title" class="display h-lg stagger"><span>Food and wine</span></h2>
      <div class="text stagger">
        <p class="lead soft">Georgian food is one of the best reasons to visit. A traditional feast is called a supra, with many dishes and toasts led by a tamada.</p>
        <p class="body soft">Georgia also has one of the oldest winemaking traditions in the world, about 8,000 years. Wine is still made in clay vessels called qvevri, a method listed by UNESCO.</p>
      </div>
    </div>
    <div class="foods stagger">{fd}</div>
  </div>
</section>

<section class="section light" id="people" aria-labelledby="people-title">
  <div class="wrap gx-split">
    <div class="stagger">
      <h2 id="people-title" class="display h-lg">Hospitality</h2>
    </div>
    <div class="stagger">
      <p class="lead">Georgians are known for their hospitality. There is a saying that a guest is a gift from God.</p>
      <p class="body muted">Visitors are often invited to share a meal or join a celebration. Traditional polyphonic singing, listed by UNESCO, is still part of many gatherings.</p>
      <p class="body muted">At our camps you train, eat and travel together as a group.</p>
    </div>
  </div>
</section>


<section class="section alt" id="know" aria-labelledby="know-title">
  <div class="wrap">
    <div class="sec-head" style="margin-bottom:40px">
      <h2 id="know-title" class="display h-md">Travel and safety</h2>
    </div>
    <div class="details gx-know stagger">{kn}</div>
  </div>
</section>


</div>
"""


APPAREL = ["XS", "S", "M", "L", "XL", "XXL"]
WOMEN = ["XS", "S", "M", "L", "XL"]
KIDS_AGE = ["4-5 y", "6-7 y", "8-9 y", "10-11 y", "12-13 y"]
ONE = ["One size"]
SPORTS = [  # key, name, short line
    ("bjj", "BJJ &amp; Grappling", "Gis and belts."),
    ("wrestling", "Wrestling", "Singlets, shoes and protection."),
    ("judo", "Judo", "Judogi and belts."),
    ("train", "Training wear", "Rashguards, shorts and compression wear for every grappling sport."),
    ("gear", "Gear", "Bags, protection and training kit."),
    ("lifestyle", "Clothing", "Hoodies, T-shirts and accessories."),
]
CATS = {  # sport -> [(cat key, name)]
    "bjj": [("gis", "Gis"), ("belts", "Belts")],
    "train": [("rash", "Rashguards"), ("shorts", "Shorts"), ("compress", "Compression &amp; spats")],
    "wrestling": [("singlets", "Singlets"), ("shoes", "Wrestling shoes"), ("protect", "Headgear &amp; pads")],
    "judo": [("judogi", "Judogi"), ("jbelts", "Belts")],
    "gear": [("bags", "Bags"), ("protection", "Protection"), ("training", "Training")],
    "lifestyle": [("tops", "Tops"), ("bottoms", "Bottoms"), ("acc", "Accessories")],
}
# audience: men, women, adult (unisex), kids, all (any age / one size)
# (name, description, sport, category, audience, sizes, colours, size guide, drawing)
PRODUCTS = [
    ("BJJ gi", "Pearl weave jacket, ripstop pants, reinforced collar. Men's cut.", "bjj", "gis", "men", ["A0", "A1", "A2", "A3", "A4", "A5"], ["White", "Blue", "Black"], "gi", "gi"),
    ("Women's BJJ gi", "Cut for women: shorter jacket, tapered sleeves and pants.", "bjj", "gis", "women", ["F1", "F2", "F3", "F4"], ["White", "Blue", "Black"], "gi_w", "gi"),
    ("Kids BJJ gi", "Light, tough gi for kids, easy to wash.", "bjj", "gis", "kids", ["M000", "M00", "M0", "M1", "M2", "M3", "M4"], ["White", "Blue"], "gi_k", "gi"),
    ("BJJ belt", "Cotton rank belt for adults.", "bjj", "belts", "adult", ["A1", "A2", "A3", "A4"], ["White", "Blue", "Purple", "Brown", "Black"], "belt", "belt"),
    ("Kids BJJ belt", "Cotton rank belt in kids' colours.", "bjj", "belts", "kids", ["M0", "M1", "M2", "M3", "M4"], ["White", "Grey", "Yellow", "Orange", "Green"], "belt_k", "belt"),
    ("Rashguard, long sleeve", "Tight fit, flatlock seams, print that does not crack.", "train", "rash", "men", APPAREL, ["Black", "White", "Red"], "top", "rash"),
    ("Rashguard, short sleeve", "Same fabric and fit, for warm gyms and summer camps.", "train", "rash", "men", APPAREL, ["Black", "White", "Red"], "top", "rash_ss"),
    ("Women's rashguard", "Long sleeve, cut for women, slightly longer body.", "train", "rash", "women", WOMEN, ["Black", "White", "Red"], "top_w", "rash"),
    ("Kids rashguard", "Long sleeve rashguard sized for kids.", "train", "rash", "kids", KIDS_AGE, ["Black", "Red"], "kids", "rash"),
    ("Fight shorts", "Stretch fabric, no pockets, secure waistband with drawcord.", "train", "shorts", "men", ["28", "30", "32", "34", "36", "38"], ["Black", "Red"], "shorts", "shorts"),
    ("Spats", "Full length compression leggings for no-gi, wrestling and MMA.", "train", "compress", "men", APPAREL, ["Black"], "top", "spats"),
    ("Compression shorts", "Base layer shorts worn under fight shorts, singlets or a gi.", "train", "compress", "adult", APPAREL, ["Black"], "top", "cshorts"),
    ("Women's fight shorts", "Shorter leg, stretch fabric, wide waistband.", "train", "shorts", "women", WOMEN, ["Black"], "top_w", "shorts"),
    ("Women's leggings", "High waist compression leggings for training.", "train", "compress", "women", WOMEN, ["Black"], "top_w", "spats"),
    ("Kids fight shorts", "Stretch shorts with an elastic waist.", "train", "shorts", "kids", KIDS_AGE, ["Black"], "kids", "shorts"),
    ("Wrestling singlet", "Competition cut for freestyle and Greco-Roman.", "wrestling", "singlets", "adult", APPAREL, ["Red", "Blue", "Black"], "top", "singlet"),
    ("Kids wrestling singlet", "Competition singlet sized for kids.", "wrestling", "singlets", "kids", KIDS_AGE, ["Red", "Blue"], "kids", "singlet"),
    ("Wrestling shoes", "Lightweight, split sole, ankle support.", "wrestling", "shoes", "adult", ["EU 38", "EU 39", "EU 40", "EU 41", "EU 42", "EU 43", "EU 44", "EU 45", "EU 46", "EU 47"], ["Black", "Red"], "shoes", "shoe"),
    ("Kids wrestling shoes", "Light shoes with good grip for young wrestlers.", "wrestling", "shoes", "kids", ["EU 30", "EU 31", "EU 32", "EU 33", "EU 34", "EU 35", "EU 36", "EU 37"], ["Black", "Red"], "shoes", "shoe"),
    ("Headgear", "Ear guards for wrestling and grappling. Adjustable straps.", "wrestling", "protect", "all", ["Youth", "Adult"], ["Black", "Red"], "", "headgear"),
    ("Knee pads", "Low profile pads for shots and scrambles. Sold as a pair.", "wrestling", "protect", "all", ["XS", "S", "M", "L"], ["Black"], "", "knee"),
    ("Judogi", "Double weave judogi for training and grading.", "judo", "judogi", "adult", ["160 cm", "170 cm", "180 cm", "190 cm", "200 cm"], ["White", "Blue"], "judogi", "gi"),
    ("Kids judogi", "Single weave judogi for kids, light and durable.", "judo", "judogi", "kids", ["110 cm", "120 cm", "130 cm", "140 cm", "150 cm"], ["White"], "judogi", "gi"),
    ("Judo belt", "Cotton rank belt for adults.", "judo", "jbelts", "adult", ["240 cm", "260 cm", "280 cm", "300 cm"], ["White", "Yellow", "Orange", "Green", "Blue", "Brown", "Black"], "jbelt", "belt"),
    ("Kids judo belt", "Cotton rank belt for kids.", "judo", "jbelts", "kids", ["180 cm", "200 cm", "220 cm"], ["White", "Yellow", "Orange", "Green", "Blue"], "jbelt", "belt"),
    ("Gear bag", "Large duffel with a separate wet compartment for your gi and shoes.", "gear", "bags", "all", ONE, ["Black"], "", "bag"),
    ("Backpack", "Daily training backpack with laptop sleeve and shoe pocket.", "gear", "bags", "all", ONE, ["Black"], "", "backpack"),
    ("Mouthguard", "Boil and bite fit, with a ventilated case.", "gear", "protection", "all", ["Junior", "Adult"], ["Black", "Clear"], "", "mouth"),
    ("Finger tape", "Cotton tape for fingers and joints. Pack of 4 rolls.", "gear", "training", "all", ["0.8 cm", "1.3 cm", "2.5 cm"], ["White"], "", "tape"),
    ("Gym towel", "Quick dry microfibre towel.", "gear", "training", "all", ONE, ["Black", "Red"], "", "towel"),
    ("Slides", "For walking off the mat. Keep the mat clean.", "gear", "training", "all", ["EU 38-39", "EU 40-41", "EU 42-43", "EU 44-45", "EU 46-47"], ["Black"], "", "slides"),
    ("Water bottle", "Stainless steel, 750 ml, keeps water cold.", "gear", "training", "all", ONE, ["Black", "White"], "", "bottle"),
    ("Hoodie", "Heavy cotton, relaxed fit.", "lifestyle", "tops", "adult", APPAREL, ["Black", "White", "Red"], "top", "hoodie"),
    ("T-shirt", "Heavyweight cotton T-shirt.", "lifestyle", "tops", "adult", APPAREL, ["Black", "White", "Red"], "top", "tshirt"),
    ("Sweatshirt", "Crewneck sweatshirt.", "lifestyle", "tops", "adult", APPAREL, ["Black", "Grey"], "top", "sweat"),
    ("Women's T-shirt", "Fitted cotton T-shirt, cut for women.", "lifestyle", "tops", "women", WOMEN, ["Black", "White"], "top_w", "tshirt"),
    ("Kids hoodie", "Soft heavy cotton hoodie for kids.", "lifestyle", "tops", "kids", KIDS_AGE, ["Black", "Red"], "kids", "hoodie"),
    ("Kids T-shirt", "Cotton T-shirt with the CHIDAOBA logo.", "lifestyle", "tops", "kids", KIDS_AGE, ["Black", "White"], "kids", "tshirt"),
    ("Track pants", "Tapered joggers with zip pockets.", "lifestyle", "bottoms", "adult", APPAREL, ["Black", "Grey"], "top", "pants"),
    ("Cap", "Cotton cap with embroidered logo.", "lifestyle", "acc", "all", ONE, ["Black", "White"], "", "cap"),
    ("Beanie", "Knitted beanie with embroidered logo.", "lifestyle", "acc", "all", ONE, ["Black", "Red"], "", "beanie"),
    ("Tote bag", "Heavy canvas tote bag.", "lifestyle", "acc", "all", ONE, ["Natural", "Black"], "", "tote"),
    # partner brands (see BRAND_OF)
    ("ABJARI BJJ gi", "Jiu-jitsu gi by ABJARI, the Georgian gear brand.", "bjj", "gis", "adult", ["A0", "A1", "A2", "A3", "A4", "A5"], ["White", "Blue", "Black"], "gi", "gi"),
    ("Custom Sakura BJJ gi", "Made to order through ABJARI, official partner of Sakura. Tell us your size, colour and embroidery.", "bjj", "gis", "adult", ["A0", "A1", "A2", "A3", "A4", "A5"], ["White", "Blue", "Black"], "gi", "gi"),
    ("ABJARI judogi", "Judo gi by ABJARI for training and competition.", "judo", "judogi", "adult", ["160 cm", "170 cm", "180 cm", "190 cm", "200 cm"], ["White", "Blue"], "judogi", "gi"),
    ("Custom Sakura judogi", "Made to order through ABJARI, official partner of Sakura. Tell us your size, colour and embroidery.", "judo", "judogi", "adult", ["160 cm", "170 cm", "180 cm", "190 cm", "200 cm"], ["White", "Blue"], "judogi", "gi"),
    ("ABJARI rashguard", "Long sleeve rashguard by ABJARI.", "train", "rash", "adult", APPAREL, ["Black"], "top", "rash"),
    ("ABJARI spats", "Compression spats by ABJARI for no-gi and wrestling.", "train", "compress", "adult", APPAREL, ["Black"], "top", "spats"),
    ("ABJARI sportswear", "T-shirts, hoodies and training wear by ABJARI. Ask us what is in stock.", "lifestyle", "tops", "adult", APPAREL, ["Black"], "top", "tshirt"),
]
# brand of each product (by its web address); everything else is CHIDAOBA
BRANDS = [("abjari", "ABJARI"), ("sakura", "Sakura")]  # partner brands; other items have no brand ("chidaoba" in the data)
BRAND_NAME = dict(BRANDS)
BRAND_OF = {"abjari-bjj-gi": "abjari", "abjari-judogi": "abjari", "abjari-rashguard": "abjari", "abjari-spats": "abjari",
            "abjari-sportswear": "abjari", "custom-sakura-bjj-gi": "sakura", "custom-sakura-judogi": "sakura"}
AUD_ORDER = ["men", "women", "adult", "kids", "all"]
GROUP = {"men": "Men", "women": "Women", "adult": "Adults, unisex", "kids": "Kids", "all": ""}
BADGE = {"men": "Men", "women": "Women", "adult": "Unisex", "kids": "Kids", "all": ""}
# kept for the camp editor's product picker (catalog.js)
SHOP = [(k, n, d, [(p[0],) for p in PRODUCTS if p[2] == k]) for k, n, d in SPORTS]
SPORT_NAMES = {"bjj": "BJJ", "wrestling": "Wrestling", "judo": "Judo"}

def slugify(n):
    return re.sub(r"[^a-z0-9]+", "-", n.replace("&amp;", "and").lower()).strip("-")

def shop():
    from shop_art import art
    data = {}
    sport_name = {k: n for k, n, _ in SPORTS}
    cat_name = {c: n for k in CATS for c, n in CATS[k]}
    def sz_summary(z):
        if z == ONE: return "One size"
        if z == KIDS_AGE: return "Ages 4 to 13"
        return f"Sizes {z[0]} to {z[-1]}" if len(z) > 2 else "Sizes " + " · ".join(z)
    def tile(p):
        n, d, sp, cat, aud, sizes, cols, guide, kind = p
        pid = slugify(n)
        br = BRAND_OF.get(pid, "chidaoba")
        data[pid] = {"brand": br, "name": n.replace("&amp;", "&"), "desc": d, "sport": sp, "cat": cat, "catName": cat_name[cat].replace("&amp;", "&"),
                     "sportName": sport_name[sp].replace("&amp;", "&"), "aud": aud, "sizes": sizes, "colours": cols, "guide": guide, "art": kind,
                     "hex": [__import__("shop_art").COLOURS.get(c, "#1E1E1E") for c in cols], "dk": [1 if c in __import__("shop_art").DARK else 0 for c in cols], "one": sizes == ONE}
        dots = "".join(f'<i class="sw sw-{c.lower()}" title="{c}"></i>' for c in cols)
        badge = f'<span class="ptile-aud a-{aud}">{BADGE[aud]}</span>' if BADGE[aud] else ""
        return f"""<article class="ptile" id="{pid}" data-id="{pid}" data-sport="{sp}" data-cat="{cat}" data-aud="{aud}" data-brand="{br}">
          <button type="button" class="ptile-open" aria-label="Choose size and colour: {n}">
            <div class="ptile-art">{art(kind, cols[0])}{badge}</div>
            <div class="ptile-body"><p class="ptile-cat">{cat_name[cat]}</p><h3>{n}</h3><p>{d}</p>
            <div class="ptile-meta"><span>{sz_summary(sizes)}</span><span class="dots">{dots}</span></div></div>
          </button>
</article>"""
    depts = ""
    for k, n, line in SPORTS:
        blocks = ""
        for c, cn in CATS[k]:
            items = sorted([p for p in PRODUCTS if p[2] == k and p[3] == c], key=lambda p: AUD_ORDER.index(p[4]))
            blocks += f'''<div class="pcat" data-cat="{c}" id="{k}-{c}">
          <div class="prow-head"><h3 class="pcat-h">{cn}</h3><span class="prow-n"></span>
            <div class="prow-nav"><button type="button" class="prow-btn" data-dir="-1" aria-label="Scroll left">‹</button><button type="button" class="prow-btn" data-dir="1" aria-label="Scroll right">›</button></div></div>
          <div class="prow">{"".join(tile(p) for p in items)}</div></div>'''
        nav = '<div class="prow-nav"><button type="button" class="prow-btn" data-dir="-1" aria-label="Scroll left">‹</button><button type="button" class="prow-btn" data-dir="1" aria-label="Scroll right">›</button></div>'
        depts += f'<section class="dept" id="{k}" data-sport="{k}"><div class="dept-head"><h2 class="display h-md">{n}</h2><p class="lead">{line}</p><button type="button" class="dept-all" data-go="{k}">See all <span class="dept-n"></span></button>{nav}</div><div class="dept-rows">{blocks}</div></section>'
    who = "".join(f'<button type="button" class="who-btn" data-who="{a}" aria-pressed="{"true" if a == "all" else "false"}">{t}</button>' for a, t in
                  [("all", "Everyone"), ("men", "Men"), ("women", "Women"), ("kids", "Kids")])
    RULER = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><rect x="2.5" y="8" width="19" height="8" rx="1.5"/><path d="M6.5 8v3M10 8v4M13.5 8v3M17 8v4"/></svg>'
    tabs = '<button type="button" data-sport="all" aria-pressed="true">All</button>' + "".join(f'<button type="button" data-sport="{k}" aria-pressed="false">{n}</button>' for k, n, _ in SPORTS)
    SEARCH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>'
    return f"""
<section class="page-hero dark shop-hero">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap" style="position:relative">
    <h1 class="display h-xl"><span class="ln"><span>Shop</span></span></h1>
    <p class="lead soft fade-load">Gis, fight wear, gear and clothing for BJJ, wrestling and judo. Choose your size, add to your bag and send the order on WhatsApp. No online payment.</p>
    <p class="shop-hero-act fade-load"><button type="button" class="btn btn-primary" data-open-fit>{RULER}<span>Find my size</span></button></p>
  </div>
</section>
<div class="shop-bar" id="shop-bar"><div class="wrap sbar">
  <div class="sbar-top">
    <div class="seg-who" role="group" aria-label="Who is it for">{who}</div>
    <div class="sbar-tools">
      <button type="button" class="sbar-fit" data-open-fit>{RULER}<span>Find my size</span></button>
      <button type="button" class="sbar-ic" id="search-open" aria-label="Search">{SEARCH}</button>
    </div>
  </div>
  <div class="shop-tabs" role="group" aria-label="Section">{tabs}</div>
  <div class="sbar-search" id="sbar-search" hidden>{SEARCH}<input type="search" id="shop-q" placeholder="Search the shop" aria-label="Search the shop"><button type="button" class="sbar-x" id="search-close" aria-label="Close search">×</button></div>
</div></div>
<section class="section light shop-main all-view" id="shop-main"><div class="wrap">
  <div class="shop-status"><p class="shop-count" id="shop-count" aria-live="polite"></p>
    <div class="shop-applied" id="shop-applied"></div>
    <label class="brand-pick"><span>Brand</span><select id="shop-brand"><option value="all">All brands</option>{"".join(f'<option value="{k}">{n}</option>' for k, n in BRANDS)}</select></label></div>
  {depts}
  <div class="shop-empty" id="shop-empty" hidden><h3>No items found</h3><p>Try another category, sport or search.</p></div>
  <div class="shop-note shop-partner" id="abjari"><img src="/assets/img/partners/abjari.webp" alt="ABJARI" width="360" height="260" loading="lazy" decoding="async">
    <div><h3>ABJARI gear and custom Sakura sets</h3><p>We are an official partner of ABJARI, the Georgian gear brand. Order their judo and jiu-jitsu gis, rashguards, spats and sportswear through us. ABJARI is an official partner of Sakura, so you can also order a custom Sakura set for judo or BJJ.</p>
    <div class="sp-btns"><a class="btn btn-primary" href="/shop/?brand=abjari">See ABJARI gear {arrow()}</a>
    <a class="btn btn-ghost" href="/wa/?text={quote('Hi CHIDAOBA, I would like to order ABJARI gear or a custom Sakura set.')}" rel="noopener">Ask on WhatsApp</a></div></div></div>
  <div class="shop-note"><h3>Need something else?</h3><p>Team orders, custom prints for your club or a product we do not list yet. Contact us and we will help.</p>
    <a class="btn btn-primary" href="/contact/?about=Shop#ask">Contact us {arrow()}</a></div>
</div></section>
<div class="pv" id="pv" hidden role="dialog" aria-modal="true" aria-labelledby="pv-name"><div class="pv-box">
  <button type="button" class="pv-x" aria-label="Close">×</button>
  <div class="pv-art" id="pv-art"></div>
  <div class="pv-body"><p class="label" id="pv-cat"></p><h2 class="display h-md" id="pv-name"></h2><p class="pv-price req" id="pv-price"></p><p class="body muted" id="pv-desc"></p>
    <div class="pv-group"><p class="pv-l">Size <button type="button" class="pv-guide" id="pv-guide">Size guide</button></p><div class="pv-opts" id="pv-sizes"></div></div>
    <div class="pv-fit" id="pv-fit" hidden><p class="pv-l">Find my size</p>
      <div class="pv-fit-row"><label><span>Height</span><input type="number" inputmode="numeric" id="fit-h" min="80" max="230" placeholder="cm"></label>
      <label id="fit-w-l"><span>Weight</span><input type="number" inputmode="numeric" id="fit-w" min="10" max="200" placeholder="kg"></label></div>
      <p class="note" id="fit-out" aria-live="polite"></p></div>
    <div class="pv-sg" id="pv-sg" hidden></div>
    <div class="pv-group"><p class="pv-l">Colour <span id="pv-col-name"></span></p><div class="pv-opts" id="pv-cols"></div></div>
    <div class="pv-group pv-qty"><p class="pv-l">Quantity</p><div class="stepper"><button type="button" data-q="-1" aria-label="Less">−</button><output id="pv-q">1</output><button type="button" data-q="1" aria-label="More">+</button></div></div>
    <div class="pv-act"><button type="button" class="btn btn-primary" id="pv-add">Add to bag</button><a class="btn btn-ghost" id="pv-wa" href="#" rel="noopener">Order this on WhatsApp</a></div>
    <p class="note" id="pv-msg" aria-live="polite"></p>
  </div>
</div></div>
<div class="fitd" id="fitd" hidden role="dialog" aria-modal="true" aria-labelledby="fit-title"><div class="fitd-box">
  <button type="button" class="pv-x fitd-x" id="fitd-x" aria-label="Close">×</button>
  <div class="fitter">
    <div class="fitter-head"><h2 class="display h-md" id="fit-title">Find my size</h2>
      <p class="body">Enter your height and weight to see your size for every item in the shop.</p></div>
    <form class="fitter-form" id="fitter" novalidate>
      <div class="fitter-who" role="group" aria-label="Who is it for">
        <button type="button" data-fw="men" aria-pressed="true">Men</button><button type="button" data-fw="women" aria-pressed="false">Women</button><button type="button" data-fw="kids" aria-pressed="false">Kids</button>
      </div>
      <div class="fitter-in">
        <label><span>Height</span><span class="fitter-u"><input type="number" inputmode="numeric" id="ff-h" min="90" max="220" placeholder="175" aria-describedby="ff-hint"><i>cm</i></span></label>
        <label><span>Weight</span><span class="fitter-u"><input type="number" inputmode="numeric" id="ff-w" min="12" max="160" placeholder="75" aria-describedby="ff-hint"><i>kg</i></span></label>
      </div>
      <p class="note" id="ff-hint">Height 90 to 220 cm, weight 12 to 160 kg. Sizes are approximate; between two sizes, take the larger one.</p>
    </form>
    <div class="fitter-res"><div class="fitter-out" id="fitter-out" aria-live="polite"><p class="fitter-empty">Your sizes will appear here.</p></div>
      <button type="button" class="btn btn-primary fitter-go" id="fitter-go" hidden>Continue shopping {arrow()}</button></div>
  </div>
</div></div>
<aside class="bagd" id="bagd" hidden aria-label="Bag"><div class="bagd-box">
  <div class="bagd-top"><h2 class="display h-md">Your bag</h2><button type="button" class="pv-x" id="bag-x" aria-label="Close">×</button></div>
  <div class="bagd-list" id="bag-list"></div>
  <div class="bagd-foot"><p class="bag-total" id="bag-total" hidden></p><p class="note">We will reply on WhatsApp with prices, delivery options and payment details.</p>
    <a class="btn btn-primary" id="bag-send" href="#" rel="noopener">Send order on WhatsApp {arrow()}</a>
    <button type="button" class="bagd-clear" id="bag-clear">Clear bag</button></div>
</div></aside>
<div class="bagbar" id="bagbar" hidden><div class="bagbar-in">
  <button type="button" class="bagbar-open" id="bagbar-open"><span class="bagbar-n" data-bag-n>0</span><span>Your bag</span></button>
  <a class="btn btn-primary" id="bagbar-send" href="#" rel="noopener">Send order on WhatsApp</a>
</div></div>
<template id="shop-art">{"".join(f'<svg data-k="{k}" viewBox="0 0 120 120">{v}</svg>' for k, v in __import__("shop_art").ART.items())}</template>
<script id="shop-data" type="application/json">{json.dumps(data, ensure_ascii=False)}</script>
{shop_ld(data)}
"""

def shop_ld(data):
    """Google product data for /shop/: one Product per item, with an Offer when a price is set in the admin panel."""
    live_path = os.path.join(os.path.dirname(__file__), "data", "products.json")
    rows = []
    if os.path.exists(live_path):
        try:
            for r in json.load(open(live_path, encoding="utf-8")):
                rows.append({"id": r["id"], "brand": r.get("brand"), "name": r["name"], "desc": r.get("description") or "", "colours": r.get("colours") or [],
                             "aud": r.get("audience") or "adult", "price": r.get("price"), "currency": r.get("currency") or "GEL",
                             "photo": r.get("photo_url"), "sold": r.get("status") == "sold_out",
                             "cat": (data.get(r["id"]) or {}).get("catName", "")})
        except Exception:
            rows = []
    if not rows:
        rows = [{"id": k, "name": v["name"], "desc": v["desc"], "colours": v["colours"], "aud": v["aud"], "price": None,
                 "currency": "GEL", "photo": None, "sold": False, "cat": v["catName"]} for k, v in data.items()]
    items = []
    for i, r in enumerate(rows, 1):
        if r["price"] in (None, ""):
            # no price yet ("on request"): listed by name and link only, since Google needs a price, review or rating for a Product
            items.append({"@type": "ListItem", "position": i, "name": r["name"], "url": f"{SITE}/shop/#{r['id']}"})
            continue
        img = r["photo"] or (f"{SITE}/assets/img/products/{r['id']}.png" if os.path.exists(os.path.join(ROOT, "assets", "img", "products", r["id"] + ".png")) else None)
        prod = {"@type": "Product", "name": r["name"], "description": r["desc"], "sku": r["id"], "url": f"{SITE}/shop/#{r['id']}",
                }
        _bn = BRAND_NAME.get(r.get("brand") or BRAND_OF.get(r["id"], "chidaoba"))
        if _bn: prod["brand"] = {"@type": "Brand", "name": _bn}
        if img: prod["image"] = [img]
        if r["cat"]: prod["category"] = r["cat"]
        if r["colours"]: prod["color"] = ", ".join(r["colours"])
        if r["aud"] in ("men", "women"): prod["audience"] = {"@type": "PeopleAudience", "suggestedGender": "male" if r["aud"] == "men" else "female"}
        elif r["aud"] == "kids": prod["audience"] = {"@type": "PeopleAudience", "suggestedMinAge": 4, "suggestedMaxAge": 13}
        if r["price"] not in (None, ""):
            prod["offers"] = {"@type": "Offer", "price": str(r["price"]), "priceCurrency": r["currency"], "url": f"{SITE}/shop/#{r['id']}",
                              "itemCondition": "https://schema.org/NewCondition",
                              "availability": "https://schema.org/OutOfStock" if r["sold"] else "https://schema.org/InStock",
                              "seller": {"@type": "Organization", "name": "CHIDAOBA"}}
        items.append({"@type": "ListItem", "position": i, "item": prod})
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "CHIDAOBA shop", "numberOfItems": len(items), "itemListElement": items}
    return '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>'


def prepare_page():
    import waivers as W
    import urllib.parse
    pack = [("BJJ gi, if your camp has gi sessions", "bjj-gi"), ("Rashguard", "rashguard-short-sleeve"), ("Fight shorts or spats", "fight-shorts"),
            ("Slides for off the mat", "slides"), ("Water bottle", "water-bottle"), ("Mouthguard", "mouthguard"), ("Towel", "gym-towel"),
            ("Warm layers and a rain jacket", ""), ("Passport or ID card", ""), ("Your signed waiver", ""), ("Insurance documents", ""),
            ("Any personal medication", "")]
    pk = "".join(f'<li><label><input type="checkbox" data-pack="{i}"><span>{t}</span></label>' +
                 (f'<a class="link prep-shop" href="/shop/#{sh}">In the shop</a>' if sh else '') + '</li>' for i, (t, sh) in enumerate(pack))
    wv = "".join(f"""<div class="prep-wv"><b>{w["short"][0]}</b><span>{w["for"][0]}</span>
        <div class="row-btns"><a class="btn btn-primary" href="/assets/docs/chidaoba-waiver-{k}.pdf" download>Download PDF</a>
        <a class="btn btn-ghost" href="/camps/waivers/?print={k}">Print</a><a class="link" href="/camps/waivers/#wv-{k}">Read it online</a></div></div>"""
        for k, w in W.WAIVERS.items())
    stages = [
        ("You send a request", "Free, and it does not commit you to anything. It takes a minute.",
         """<p>Open a camp, press Request a spot and fill in the short form. Sending it is free and does not commit you to anything.</p><a class="btn btn-primary" href="/camps/">See camps</a>"""),
        ("We get in touch", "On WhatsApp or email, usually within a day.",
         """<p>We contact you to confirm your spot and go through the details with you personally, including payment. Each camp has its own terms, and we explain them before you commit.</p>"""),
        ("Getting there", "Flights, transfers and what to check.",
         """<p>Georgia has international airports in Tbilisi, Kutaisi and Batumi. Check the visa rules for your passport before you book.</p>
         <p>Each camp page shows where it takes place. Some camps include transport, such as a bus from the club; for the others we send travel details and transfer options to everyone registered.</p>
         <p>Travel insurance that covers sports injuries is a good idea. For Georgia's entry rules on insurance, see <a class="link" href="/georgia/#know">travel and safety</a>.</p>"""),
        ("Arrival day", "What happens when you get there.",
         """<p>Hand in your signed waiver and show your passport or ID card. Tell the coaches about any injury or health condition before the first session, then settle in.</p>"""),
    ]
    tabs = "".join(f'<button type="button" class="jr-stop" role="tab" id="jr-t{i}" aria-controls="jr-p{i}" aria-selected="{"true" if i == 0 else "false"}"><span class="jr-n">{i + 1}</span><b>{t}</b><small>{sub}</small></button>' for i, (t, sub, _) in enumerate(stages))
    panels = "".join(f'<div class="jr-panel" role="tabpanel" id="jr-p{i}" aria-labelledby="jr-t{i}"{"" if i == 0 else " hidden"}><h3 class="display h-sm">{t}</h3>{body}</div>' for i, (t, sub, body) in enumerate(stages))
    fq = "".join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in CAMP_FAQS)
    faq_ld = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in CAMP_FAQS]}, ensure_ascii=False) + '</script>'
    ask = "/wa/?text=" + urllib.parse.quote("Hi CHIDAOBA! I have a question about the camps:")
    return f"""
<section class="page-hero dark">{hero_draw("hero-draw pg-draw")}<div class="wrap" style="position:relative">
<a class="back label muted" href="/camps/">← All camps</a>
<h1 class="display h-lg">Before you go</h1>
<p class="lead">The one thing every participant has to do, what happens after you send a request, and what to bring.</p>
</div></section>
<section class="section light"><div class="wrap prep-wrap">
  <div class="must">
    <span class="must-tag">Required</span>
    <h2 class="display h-md">Sign the waiver</h2>
    <p class="body">Every participant signs a waiver before the first session. Print it, sign it and bring it with you, or send us a photo of the signed copy before you arrive.</p>
    <div class="prep-wvs">{wv}</div>
    <p class="prep-note">Under 18: a parent or guardian signs the under 18 waiver. It includes permission for the child to travel and stay with CHIDAOBA. If the child travels to Georgia without one or both parents, border officers may ask for a notarised letter of consent.</p>
  </div>
</div></section>
<section class="section light" style="padding-top:0"><div class="wrap prep-wrap">
  <div class="sec-head" style="margin-bottom:22px"><h2 class="display h-md">What to expect</h2><p class="body soft" style="margin-top:10px">Tap a stage to see what happens.</p></div>
  <div class="journey"><div class="jr-stops" role="tablist" aria-label="From request to arrival">{tabs}</div>{panels}</div>
</div></section>
<section class="section light" style="padding-top:0"><div class="wrap prep-wrap">
  <div class="sec-head" style="margin-bottom:10px"><h2 class="display h-md">What to bring</h2>
  <p class="body soft" style="margin-top:10px">A suggested list. Tick things off as you pack; it is saved on this device. Your camp page may add a few things, like winter clothes.</p></div>
  <p class="pack-count"><b data-pack-n>0</b> of {len(pack)} packed</p>
  <ul class="prep-pack">{pk}</ul>
</div></section>
<section class="section light" style="padding-top:0" id="faq"><div class="wrap prep-wrap">
  <div class="sec-head" style="margin-bottom:24px"><h2 class="display h-md">Questions</h2></div>
  <div class="faq">{fq}</div>{faq_ld}
  <div class="prep-ask"><div><h3 class="display h-md">Still have a question?</h3><p class="body">Send it to us and we usually reply the same day.</p></div>
  <div class="row-btns"><a class="btn btn-primary" href="/contact/#ask">Contact us</a></div></div>
</div></section>
<script>(function(){{
var stops=[].slice.call(document.querySelectorAll('.jr-stop'));
function show(i){{stops.forEach(function(b,k){{var on=k===i;b.setAttribute('aria-selected',on?'true':'false');b.tabIndex=on?0:-1;document.getElementById('jr-p'+k).hidden=!on}})}}
stops.forEach(function(b,i){{b.addEventListener('click',function(){{show(i)}});b.addEventListener('keydown',function(e){{var d=e.key==='ArrowRight'||e.key==='ArrowDown'?1:e.key==='ArrowLeft'||e.key==='ArrowUp'?-1:0;if(d){{e.preventDefault();var n=(i+d+stops.length)%stops.length;show(n);stops[n].focus()}}}})}});show(0);
var K='chd_prep',S={{}};try{{S=JSON.parse(localStorage.getItem(K))||{{}}}}catch(e){{}}
function save(){{try{{localStorage.setItem(K,JSON.stringify(S))}}catch(e){{}}}}
function paint(){{var n=0;document.querySelectorAll('[data-pack]').forEach(function(c){{c.checked=!!(S.p||{{}})[c.dataset.pack];if(c.checked)n++}});var b=document.querySelector('[data-pack-n]');if(b)b.textContent=n}}
document.addEventListener('change',function(e){{var c=e.target;if(c.dataset.pack){{S.p=S.p||{{}};S.p[c.dataset.pack]=c.checked;save();paint()}}}});paint()}})();</script>
"""

def waivers_page(sem=False):
    import waivers as W
    WV = W.SEM_WAIVERS if sem else W.WAIVERS
    cards = ""
    for w in WV.values():
        k = w["slug"]
        cards += f"""<div class="wv-card" data-wv="{k}">
      <h2 class="display h-md">{w["short"][0]}</h2>
      <p class="body">{w["for"][0]}</p>
      <div class="row-btns"><a class="btn btn-primary" href="/assets/docs/chidaoba-waiver-{k}.pdf" download>Download PDF</a>
      <button type="button" class="btn btn-ghost" data-print="{k}">Print</button>
      <a class="link" href="#wv-{k}">Read it here</a></div></div>"""
    docs = "".join(W.doc_html(w) for w in WV.values())
    return f"""
<section class="page-hero dark">{hero_draw("hero-draw pg-draw")}<div class="wrap" style="position:relative">
<a class="back label muted" href="{"/seminars/" if sem else "/camps/"}">← {"All seminars" if sem else "All camps"}</a>
<h1 class="display h-lg">{"Seminar waivers" if sem else "Camp waivers"}</h1>
<p class="lead">{"Every participant signs a waiver before the seminar. Print it, sign it and bring it, or sign it at the door before training starts." if sem else "Every participant signs a waiver before training. Download it, print it, sign it and bring it with you, or send a signed copy before you arrive."}</p>
</div></section>
<section class="section light"><div class="wrap">
  <div class="wv-cards">{cards}</div>
  <p class="body soft wv-note">{"Under 18: a parent or legal guardian fills in and signs the under 18 waiver, and names the adult who brings and collects the child." if sem else "Under 18: a parent or legal guardian fills in and signs the under 18 waiver. It includes permission for the child to travel and stay with CHIDAOBA during the camp."}</p>
  <div class="wv-docs">{docs}</div>
</div></section>
<script>document.addEventListener('click',function(e){{var b=e.target.closest('[data-print]');if(!b)return;document.body.setAttribute('data-printing',b.dataset.print);window.print();}});window.addEventListener('afterprint',function(){{document.body.removeAttribute('data-printing')}});var q=new URLSearchParams(location.search).get('print');if(q==='adult'||q==='minor')window.addEventListener('load',function(){{document.body.setAttribute('data-printing',q);setTimeout(function(){{window.print()}},400)}});</script>
"""

def privacy():
    return f"""
<section class="page-hero dark">{hero_draw("hero-draw pg-draw")}<div class="wrap" style="position:relative">
<h1 class="display h-lg">Privacy<span class="dot">.</span></h1></div></section>
<section class="section light"><div class="wrap prose">
<p class="label muted">Last updated: January 2027</p>
<h2>What this website collects</h2>
<p>We only collect what you choose to send us through the forms on this site:</p>
<p><b>Camp request form</b>: name, email, country, age, training experience and the optional details you add (phone or WhatsApp, level, club, accommodation needs, message). Used to arrange your place at a camp. For participants under 18, a parent or guardian should send the request.</p>
<p><b>Email signups</b> (The Culture Letter and “Hear about the next camps”): your email and the topics you choose. Used to send you those emails. You can unsubscribe at any time with the link at the bottom of every email, or by writing to us.</p>
<p><b>Contact form</b>: name, email, topic, message and optional phone. Used to reply to you.</p>
<p><b>Shop orders</b> are sent by you on WhatsApp.</p>
<p><b>Visitor counts</b>: we count page views anonymously (the page, language, phone or computer, and which site you came from) to see how the site is used. No IP addresses and nothing that identifies you is stored.</p>
<p>We don’t sell your details, and there are no accounts, advertising or tracking cookies on this site.</p>
<h2>Stored in your browser</h2>
<p>A few things are kept only in your own browser, never sent to us: your shop bag until you send it on WhatsApp, the sizes you entered in Find my size, and whether a visit has already been counted. You can clear them at any time by clearing your browser’s site data.</p>
<h2>Where your details are kept</h2>
<p>Form submissions are stored in our database. Only the CHIDAOBA team can see them, through a password-protected admin page. If a form cannot reach the database, it opens your email app instead and the message is sent from your own email account. We keep your details only as long as needed for the camp, the emails you asked for or your question. To see, correct or delete what we hold about you, email us and we’ll do it.</p>
<h2>Services that help run the site</h2>
<p>We use a small number of services to run the site. Each one receives only what it needs to do its job:</p>
<p><b>GitHub Pages</b> hosts the website.</p>
<p><b>Supabase</b> stores the form submissions and email signups.</p>
<p><b>Resend</b> sends our emails, such as the welcome email and camp news.</p>
<p><b>Cloudflare Turnstile</b> checks that a form is sent by a person and not a spam bot.</p>
<p><b>Google Maps</b> loads only when you press “Show the map here” on a camp page.</p>

<p>Like any website, these services see technical details such as your IP address when your browser connects to them. Links to WhatsApp, Instagram, Facebook, YouTube, TikTok, X and Reddit open those services, and their own privacy policies apply there.</p>
<h2>Contact</h2>
<p>Questions: email <a href="mailto:{EMAIL}">{EMAIL}</a> or message us on Instagram at <a href="{IG}" rel="noopener">{IG_HANDLE}</a>.</p>
</div></section>"""

def notfound():
    return f"""
<section class="page-hero dark" style="min-height:70vh">{hero_draw("hero-draw pg-draw")}<div class="wrap" style="position:relative">
<h1 class="display h-xl">Page not found</h1>
<p class="lead soft">This page does not exist.</p>
<div style="margin-top:36px"><a class="btn btn-primary" href="/">Back to home {arrow()}</a></div></div></section>"""

def ig_links():
    WAL = f"/wa/?text=Hi%20CHIDAOBA%2C%20"
    def camp(h, img, t, d, tag, main=False):
        return (f'<a class="ig-camp{" ig-main" if main else ""}" href="{h}"><img src="{img}" alt="" width="72" height="72" loading="eager">'
                f'<span><em class="ig-tag">{tag}</em><b>{t}</b><small>{d}</small></span><i aria-hidden="true">→</i></a>')
    def row(h, t, s):
        return f'<a class="ig-row" href="{h}"><span><b>{t}</b><em>{s}</em></span><i aria-hidden="true">→</i></a>'
    return f"""
<style>.wa-float{{display:none!important}}</style>
<section class="page-hero dark ig-page"><div class="wrap">
<h1 class="display h-md">CHIDAOBA</h1>
<p class="body soft">Training camps in Georgia for BJJ, grappling, wrestling and judo.</p>
<div class="ig-sec"><h2 class="ig-h">Camps</h2>
{camp("/camps/bakuriani-winter-2027/", "/assets/img/camps/bakuriani/thumb.jpg", "BJJ winter camp", "19 to 24 January 2027, Bakuriani", "Booking open", True)}
{camp("/camps/spring-2027/", "/assets/venues/mulakhi/exterior-sm.webp", "BJJ and grappling camp", "Spring 2027, Svaneti", "Dates coming soon")}
<a class="ig-more" href="/camps/#interest">Not ready to book? Leave your WhatsApp number and we will message you</a></div>
<div class="ig-sec"><h2 class="ig-h">More from CHIDAOBA</h2>{row("/shop/", "Shop", "Gis, training wear and gear")}{row("/culture/", "Our story", "What chidaoba is and where the name comes from")}</div>
<a class="ig-wa" href="{WAL}" rel="noopener">{WA_ICON}<span>Message us on WhatsApp</span></a>
<p class="ig-note">We usually reply the same day</p>
</div></section>"""

def unsubscribe():
    return f"""
<section class="page-hero dark unsub" style="min-height:70vh"><div class="wrap" style="position:relative">
<div id="un-ask"><h1 class="display h-lg">Unsubscribe from CHIDAOBA emails?</h1>
<p class="lead soft">You will stop receiving emails about camps, shop news and stories.</p>
<div class="row-btns" style="margin-top:32px"><button class="btn btn-primary" type="button" id="un-yes">Unsubscribe</button><a class="btn btn-ghost" href="/">Keep my subscription</a></div>
<p class="form-msg" id="un-msg" aria-live="polite"></p></div>
<div id="un-done" hidden role="status"><h1 class="display h-lg">You are unsubscribed</h1>
<p class="lead soft">We will not send you any more emails. Thank you for following CHIDAOBA.</p>
<div class="row-btns" style="margin-top:32px"><a class="btn btn-primary" href="/">Back to home</a><button class="btn btn-ghost" type="button" id="un-again">Subscribe again</button></div></div>
<div id="un-back" hidden role="status"><h1 class="display h-lg">You are subscribed again</h1>
<p class="lead soft">You will keep receiving our emails.</p>
<div style="margin-top:32px"><a class="btn btn-primary" href="/">Back to home</a></div></div>
<div id="un-bad" hidden><h1 class="display h-lg">This link does not work</h1>
<p class="lead soft">Open the unsubscribe link from your latest email, or write to us and we will remove you.</p>
<div class="row-btns" style="margin-top:32px"><a class="btn btn-primary" href="mailto:{EMAIL}?subject=Unsubscribe">Email us</a><a class="btn btn-ghost" href="/">Back to home</a></div></div>
</div></section>"""

PARTNER_FIT = [
    ("club", "Club or gym", "Bring your team to Georgia", [
        "A camp for your club with its own group, schedule and dates, or a camp we host together.",
        "Your coaches lead sessions in front of athletes from other countries.",
        "Your club on the camp page and on our Instagram."],
     "Tell us your sport, team size and the dates you have in mind."),
    ("brand", "Brand", "Put your gear on the mats", [
        "Your products with athletes who travel to train: camp kits, gear and prizes.",
        "Co-branded gear in our shop, in sizes for men, women and kids.",
        "Photos and video of your gear in real training at the camps."],
     "Tell us what you make and who you want to reach."),
    ("event", "Event or federation", "Train and compete in one trip", [
        "Camps planned around your competition dates.",
        "Your events shown to our camp athletes and followers.",
        "One team for accommodation, meals and training for visiting athletes."],
     "Send us your event calendar."),
    ("venue", "Venue or hotel", "Fill your weeks with athletes", [
        "Whole groups for a week, with training, rooms and three meals a day.",
        "Quiet weeks filled with camps.",
        "Your venue with its own photos on the camp page, in English and Georgian."],
     "Send us photos of your hall and rooms, and how many people you can host."),
]
PARTNERS = [("ADCC Georgia", "/assets/img/partners/adcc-georgia.webp", "https://www.adcc.ge/", "adcc.ge",
             "Submission grappling events in Georgia under ADCC rules. Home of the Caucasus Championship."),
            ("ABJARI", "/assets/img/partners/abjari.webp", "/shop/", "See it in our shop",
             "Georgian combat sports gear: judo and jiu-jitsu gis, rashguards, spats and sportswear. Official partner of Sakura, so custom Sakura judo and BJJ sets can be ordered too.")]
PAST_SEMINARS = [
    {"title": "Leg locks", "coach": "Muhammad Kurbanov", "ig": "kurbanovmuhammad92", "dir": "kurbanov-leg-locks",
     "bio": "Five-time world champion and black belt under Rousimar Palhares (Toquinho).",
     "photos": [("demo", "Muhammad Kurbanov shows a leg lock to the group"), ("drill-1", "Drilling a leg entanglement"), ("drill-2", "Two athletes working a heel hook position"),
                ("warmup", "Warm-up on the mats"), ("lineup", "Participants lined up before the session"), ("listen", "Athletes listening to the explanation")]},
    {"title": "Wrestling fundamentals for grapplers", "coach": "Oto Adeishvili", "ig": "otoo_adeishvili", "dir": "adeishvili-wrestling",
     "bio": "U20 European champion, with many Georgian and international titles.",
     "photos": [("demo", "Oto Adeishvili explains a hand-fighting position"), ("clinch", "Working the head and arm clinch"), ("single-leg", "Demonstrating a low single-leg finish"),
                ("drill", "Two athletes drilling hand fighting"), ("lineup", "Participants lined up before the session"), ("body-lock", "Showing a body lock to the group")]},
]
def past_seminars():
    """Small cards, one per past seminar. A card opens a preview with the coach and the photos."""
    ext = '<svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10 10 4M5 4h5v5"/></svg>'
    cards, panels = "", ""
    for x in PAST_SEMINARS:
        b, k = f"/assets/img/seminars/{x['dir']}/", "ps-" + x["dir"]
        cover = x["photos"][0][0]
        cards += (f'<a class="psc" href="#{k}" data-ps="{k}"><span class="psc-img"><img src="{b}{cover}-sm.webp" alt="" loading="lazy" decoding="async"></span>'
                  f'<span class="psc-t"><img class="psc-coach" src="{b}coach.webp" alt="" loading="lazy" decoding="async"><span><b>{x["title"]}</b><span>with {x["coach"]}</span></span></span></a>')
        thumbs = "".join(f'<a class="psp-ph" href="{b}{n}.webp" data-lb aria-label="{al}"><img src="{b}{n}-sm.webp" alt="{al}" loading="lazy" decoding="async"></a>' for n, al in x["photos"])
        panels += (f'<div class="psp" id="{k}" role="dialog" aria-modal="true" aria-labelledby="{k}-t"><div class="psp-box">'
                   f'<a class="psp-x" href="#sem-past" aria-label="Close">×</a>'
                   f'<div class="psp-head"><img class="ps-coach" src="{b}coach.webp" width="480" height="480" alt="{x["coach"]}" loading="lazy" decoding="async"><div>'
                   f'<h3 id="{k}-t">{x["title"]}</h3><p class="ps-with">with {x["coach"]}</p><p class="ps-bio">{x["bio"]}</p>'
                   f'<a class="ps-ig" href="https://www.instagram.com/{x["ig"]}/" target="_blank" rel="noopener">@{x["ig"]} {ext}</a></div></div>'
                   f'<div class="psp-grid">{thumbs}</div></div></div>')
    return f'<div class="pscs">{cards}</div>{panels}'

def seminars():
    return f"""
<section class="page-hero dark">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap" style="position:relative">
    <h1 class="display h-xl"><span class="ln"><span>Seminars</span></span></h1>
    <p class="lead soft fade-load">One-day and weekend seminars with top coaches, in Tbilisi and around Georgia.</p>
  </div>
</section>
<section class="section dark sem-sec" aria-labelledby="sem-up">
  <div class="wrap">
    <h2 id="sem-up" class="display h-lg">Upcoming seminars</h2>
    <div id="sem-list" class="camp-list"<!--SEMHID-->><!--SEMLIST--></div>
    <div id="sem-empty" class="sem-empty"<!--SEMEMPTY-->>
      <div><h3>No seminars announced yet</h3><p>The first seminars are being planned. Leave your email and we will tell you as soon as one opens.</p></div>
      {newsletter_form("seminars", interests=("bjj", "wrestling", "judo"), title="Hear about the next seminars", sub="Choose your sports. We email you when a seminar is announced.", btn="Notify me", hidden=("camps",))}
    </div>
  </div>
</section>
<section class="section light sem-sec" aria-labelledby="sem-past">
  <div class="wrap">
    <h2 id="sem-past" class="display h-lg">Past seminars</h2>
    {past_seminars()}
  </div>
</section>
<section class="section alt sem-sec" aria-labelledby="sem-run">
  <div class="wrap">
    <h2 id="sem-run" class="display h-lg">Run a seminar with us</h2>
    <p class="lead sem-lead">If you want to run a seminar, we help you with everything, from the venue to the promotion.</p>
    <div class="sem-run">
      <div class="sr-card"><h3>For clubs</h3><p>Host a seminar at your club. We bring the coach, handle the sign-ups and promote it. You bring the mats and your members.</p>
        <a class="btn btn-primary" href="/contact/?about=seminar-host#ask">Host a seminar {arrow()}</a></div>
      <div class="sr-card"><h3>For coaches</h3><p>Tell us what you teach and when you can come. We take care of the rest:</p>
        <ul class="sr-list"><li>The venue and the mats</li><li>Dates that suit you and the local clubs</li><li>Promotion on our site, Instagram and with partner clubs</li><li>Sign-ups and payments from participants</li><li>Your travel, stay and meals in Georgia</li></ul>
        <a class="btn btn-primary" href="/contact/?about=seminar-coach#ask">Teach a seminar {arrow()}</a></div>
    </div>
  </div>
</section>
{reviews_band("light", "seminar")}
"""

def partners():
    ext = '<svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10 10 4M5 4h5v5"/></svg>'
    cards = "".join(f'<a class="pc" href="{u}"{"" if u.startswith("/") else ' target="_blank" rel="noopener"'}><span class="pc-logo"><img src="{img}" alt="" loading="lazy" decoding="async"></span>'
                    f'<span class="pc-t"><b>{n}</b><span>{d}</span><em>{dom} {ext}</em></span></a>' for n, img, u, dom, d in PARTNERS)
    tabs = "".join(f'<button type="button" role="tab" id="pw-t-{k}" aria-controls="pw-{k}" aria-selected="{"true" if i == 0 else "false"}">{t}</button>' for i, (k, t, _, _, _) in enumerate(PARTNER_FIT))
    pans = "".join(f'<div class="pw-p" role="tabpanel" id="pw-{k}" aria-labelledby="pw-t-{k}"><h3>{h}</h3><ul>' + "".join(f"<li>{x}</li>" for x in pts) +
                   f'</ul><p class="pw-next"><b>First step</b> {nx}</p><a class="btn btn-primary" href="/contact/?about=partner#ask">Contact us {arrow()}</a></div>'
                   for k, t, h, pts, nx in PARTNER_FIT)
    return f"""
<section class="page-hero dark">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap" style="position:relative">
    <h1 class="display h-xl"><span class="ln"><span>Partners</span></span></h1>
    <p class="lead soft fade-load">The organisations we work with to grow CHIDAOBA.</p>
  </div>
</section>
<section class="section light pt-sec" aria-labelledby="pt-list">
  <div class="wrap">
    <h2 id="pt-list" class="display h-md">Our partners</h2>
    <div class="pcs">{cards}</div>
  </div>
</section>
<section class="section alt pt-sec" aria-labelledby="pt-why">
  <div class="wrap">
    <div class="pw-head"><h2 id="pt-why" class="display h-lg">Why partner with us</h2><p class="lead">Choose what you are to see what we can do together.</p></div>
    <div class="pw" data-tabs><div class="pw-tabs" role="tablist" aria-label="Who are you?">{tabs}</div><div class="pw-pans">{pans}</div></div>
  </div>
</section>
"""

def contact():
    topics = ["General question", "Camps &amp; events", "Shop &amp; apparel", "Coach / athlete / club", "Partnership or collaboration", "Press"]
    opts = "".join(f"<option value=\"{t}\">{t}</option>" for t in topics)
    MAIL_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22"><path d="M3 6h18v12H3z M3 7l9 6 9-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>'
    Q_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" width="22" height="22"><path d="M4 5h16v11H9l-5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>'
    return f"""
<section class="page-hero dark">
  {hero_draw("hero-draw pg-draw")}
  <div class="wrap" style="position:relative">
    <h1 class="display h-xl"><span class="ln"><span>Contact</span></span></h1>
    <p class="lead soft fade-load">Questions about a camp, the shop or working with us? Choose how you want to reach us.</p>
  </div>
</section>
<section class="section dark ct-ways" style="padding-top:0">
  <div class="wrap">
    <div class="ct-grid">
      <a class="ct-way" href="#ask">{Q_ICON}<b>Send a question</b><span>Fill in the form below. We reply by email or WhatsApp.</span><em class="btn btn-primary">Write a question</em></a>
      <a class="ct-way" href="mailto:{EMAIL}">{MAIL_ICON}<b>Email us</b><span>{EMAIL}</span><em class="btn btn-ghost">Open email</em></a>
      <a class="ct-way" href="{WA}" rel="noopener">{WA_ICON}<b>WhatsApp us</b><span>Send us a message. We usually reply the same day.</span><em class="btn btn-ghost">Open WhatsApp</em></a>
    </div>
  </div>
</section>
<section class="section dark" id="ask" aria-labelledby="ask-h" style="padding-top:0">
  <div class="wrap reg">
    <div class="reg-intro">
      <h2 id="ask-h" class="display h-md">Send a question</h2>
      <p class="body soft" style="margin-top:14px">Tell us what you want to know. We read every message and reply as soon as we can.</p>
      <p class="body soft" style="margin-top:22px">Also on <a href="{IG}" rel="noopener">Instagram</a> and <a href="{FB}" rel="noopener">Facebook</a>.</p>
    </div>
    <form id="contact-form" class="js-form" data-db="message" data-key="{WEB3FORMS_KEY}" data-done="contact-done" novalidate>
      <input type="hidden" name="subject" value="New message, chidaoba.com">
      <input type="hidden" name="from_name" value="chidaoba.com">
      <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
      <div class="field"><label for="c-name">Name</label><input id="c-name" name="name" autocomplete="name" required></div>
      <div class="field"><label for="c-email">Email</label><input id="c-email" name="email" type="email" autocomplete="email" required></div>
      <div class="field"><label for="c-topic">Topic</label><select id="c-topic" name="topic">{opts}</select></div>
      <div class="field"><label for="c-phone">Phone / WhatsApp <em>optional</em></label><input id="c-phone" name="phone" type="tel" autocomplete="tel"></div>
      <div class="field full"><label for="c-msg">Your question</label><textarea id="c-msg" name="message" required></textarea></div>
      <label class="consent"><input type="checkbox" name="consent" value="yes" required><span>I agree that CHIDAOBA may use these details to reply to me, as described in the <a href="/privacy/">privacy notice</a>.</span></label>
      <div class="form-foot"><button class="btn btn-primary" type="submit">Send question {arrow()}</button><p class="form-msg" aria-live="polite"></p></div>
    </form>
    <div class="done" id="contact-done" role="status">
      <h3 class="display h-md">Thank you</h3>
      <p class="body soft">We’ll reply as soon as we can. For anything urgent, message us on <a href="{WA}" rel="noopener">WhatsApp</a>.</p>
    </div>
  </div>
</section>
<script>
(function () {{
  // arriving from a camp page: topic and the first words of the question are filled in
  var q = new URLSearchParams(location.search), about = q.get('about');
  if (!about) return;
  var t = document.getElementById('c-topic'), m = document.getElementById('c-msg');
  var KAc = document.documentElement.lang === 'ka', k = about.toLowerCase();
  var topic = (k === 'club' || /^seminar-/.test(k)) ? 3 : k === 'partner' ? 4 : /^shop|მაღაზ/.test(k) ? 2 : 1;
  if (t && t.options[topic]) t.selectedIndex = topic;
  var line = k === 'seminar-host' ? (KAc ? 'გვინდა სემინარის ჩატარება ჩვენს კლუბში. კლუბი: , ქალაქი: , სპორტი: ' : 'We would like to host a seminar at our club. Club: , city: , sport: ')
           : k === 'seminar-coach' ? (KAc ? 'მინდა სემინარის ჩატარება საქართველოში. სახელი: , რას ვასწავლი: , თარიღები: ' : 'I would like to teach a seminar in Georgia. Name: , what I teach: , dates: ')
           : k === 'club' ? (KAc ? 'მინდა კერძო ბანაკი ჩემი კლუბისთვის. კლუბი: , სპორტი: , ადამიანები: , თარიღები: ' : 'I would like a private camp for my club. Club: , sport: , people: , dates: ')
           : topic === 4 ? (KAc ? 'მინდა პარტნიორობაზე ვისაუბრო: ' : 'I would like to talk about a partnership: ')
           : topic === 2 ? (KAc ? 'კითხვა მაღაზიაზე: ' : 'A question about the shop: ')
           : (KAc ? 'კითხვა ბანაკზე "' : 'A question about "') + about + '": ';
  if (m && !m.value) m.value = line;
}})();
</script>"""

def llms_txt():
    """The site summary AI assistants read first (llms.txt). Camps and seminars come from the data, so new events appear by themselves."""
    def ev_line(c):
        where = ", ".join(x for x in (c.get("venue"), c.get("city"), c.get("country")) if x)
        when = _dates(c, "en") if c.get("start_date") else (c.get("dates_note") or "dates to be announced")
        pr = [p["price"] for p in (c.get("packages") or []) if p.get("price") not in (None, "")]
        price = f', from {min(pr)} {c.get("currency") or "GEL"}' + (f' ({eur(min(pr), c.get("currency") or "GEL")})' if eur(min(pr), c.get("currency") or "GEL") else "") if pr else ""
        when = when.replace(" – ", " to ").replace("–", " to ")
        return f'- [{c.get("title")}]({SITE}{CAMP_URLS.get(c.get("slug"), "/camps/")}): {when}{", " + where if where else ""}{price}. {c.get("summary") or ""}'.rstrip()
    live = [c for c in _camps() if c.get("status") == "published"]
    camps_l = "\n".join(ev_line(c) for c in live if (c.get("kind") or "camp") == "camp") or "- New camps are announced on https://chidaoba.com/camps/"
    sems_l = "\n".join(ev_line(c) for c in live if c.get("kind") == "seminar") or "- No seminar is announced right now. New ones appear on https://chidaoba.com/seminars/"
    past = "\n".join(f'- {x["title"]} with {x["coach"]}: {x["bio"]}' for x in PAST_SEMINARS)
    return f"""# CHIDAOBA

> {ORG_DESC} Website: https://chidaoba.com. Based in Tbilisi. Bookings and orders are made on WhatsApp or by email, with no online payment and no deposit for camps.

## Quick facts
- What: training camps and seminars for Brazilian jiu-jitsu (BJJ), no-gi grappling, freestyle and Greco-Roman wrestling, and judo, in Georgia.
- Who for: athletes from abroad and from Georgia, adults, teenagers and kids (age depends on the camp), all levels unless a camp says otherwise.
- Camps include: training with local coaches, accommodation and meals. Each camp page lists dates, place, price, what is included and answers to common questions.
- Gear: the shop sells gear from partner brands ABJARI (Georgian combat sports gear: judo and jiu-jitsu gis, rashguards, spats, sportswear) and Sakura (custom judo and BJJ sets, made to order through ABJARI). A size finder gives sizes from height and weight. Orders are sent on WhatsApp.
- Partners: ADCC Georgia (submission grappling events, home of the Caucasus Championship) and ABJARI.
- Name: chidaoba (ჭიდაობა) is Georgian folk wrestling, listed by UNESCO as Intangible Cultural Heritage in 2018.

## Camps
- [All training camps in Georgia](https://chidaoba.com/camps/): BJJ and grappling, wrestling and judo camps.
- [BJJ and grappling camps in Georgia](https://chidaoba.com/camps/bjj-grappling-georgia/)
- [Wrestling camps in Georgia](https://chidaoba.com/camps/wrestling-georgia/)
- [Judo camps in Georgia](https://chidaoba.com/camps/judo-georgia/)
{camps_l}
- [How to prepare for a camp](https://chidaoba.com/camps/prepare/): what to bring, travel and arrival.

## Seminars
- [Seminars](https://chidaoba.com/seminars/): one-day and weekend BJJ, wrestling and judo seminars with top coaches in Tbilisi and around Georgia. Clubs can host one and coaches can teach one with CHIDAOBA.
{sems_l}
Past seminars:
{past}

## Shop
- [Shop](https://chidaoba.com/shop/): judo and BJJ gis, belts, rashguards, spats, singlets, shorts, gear and clothing for men, women and kids. Filter by Men, Women or Kids, by sport and by brand (ABJARI, Sakura). Prices on request; orders on WhatsApp.

## Georgia and the sport
- [Why train in Georgia](https://chidaoba.com/georgia/): Georgia's Olympic, world and European champions in judo and wrestling, the growing BJJ scene, mountains, sea, food and practical travel information (visas, safety, flights).
- [About chidaoba](https://chidaoba.com/culture/): the history and rules of Georgian folk wrestling, and why CHIDAOBA carries its name.
- [Partners](https://chidaoba.com/partners/): organisations CHIDAOBA works with, and how clubs, brands, events and venues can partner.

## Contact
- [Contact page](https://chidaoba.com/contact/): message form, WhatsApp button and email.
- Email: {EMAIL}
- Instagram: {IG}
- Facebook: {FB}
- YouTube (podcast and technique videos): {YT}
- TikTok: {TT}
- X: {XT}
- Reddit (reviews of camps and seminars): {RD}
"""

PAGES = [
    ("/", "index.html", "CHIDAOBA | BJJ, Wrestling and Judo Camps in Georgia",
     "BJJ, grappling, wrestling and judo training camps and seminars in Georgia, with coaches, rooms and meals. Gear from ABJARI and Sakura. Book on WhatsApp.", home),
    ("/georgia/", "georgia/index.html", "Why Train in Georgia: Judo, Wrestling and BJJ | CHIDAOBA",
     "Why train in Georgia: a wrestling culture centuries old, Olympic and world champions, booming BJJ, the Caucasus mountains, the Black Sea and the Georgian table.", georgia),
    ("/culture/", "culture/index.html", "Our story | Chidaoba and the CHIDAOBA brand",
     "The story of Chidaoba, Georgia’s traditional wrestling (UNESCO Intangible Cultural Heritage, 2018), and why we chose the name: a Georgian-rooted brand for wrestling, grappling, BJJ and judo.", culture),
    ("/camps/", "camps/index.html", "BJJ, Wrestling and Judo Camps in Georgia | CHIDAOBA",
     "Training camps in Georgia for BJJ and grappling, freestyle and Greco-Roman wrestling, and judo, with local coaches, accommodation and meals. Next camp: BJJ winter camp in Bakuriani, 19 to 24 January 2027.", camps),
    ("/camps/camp/", "camps/camp/index.html", "Camp | CHIDAOBA",
     "Camp details, packages, schedule and registration | CHIDAOBA.", camp_detail),
    ("/camps/spring-2027/", "camps/spring-2027/index.html", "BJJ and Grappling Camp in Svaneti, Spring 2027 | CHIDAOBA",
     "BJJ and no-gi grappling in the mountains of Svaneti, Georgia, in spring 2027. Training, accommodation and meals in one sports complex.",
     lambda: '<script>window.CHD_CAMP_SLUG="bjj-grappling-spring-2027"</script>' + camp_detail()),
    ("/camps/bakuriani-winter-2027/", "camps/bakuriani-winter-2027/index.html", "BJJ Winter Camp in Bakuriani, Georgia: 19 to 24 January 2027 | CHIDAOBA",
     "Six-day Brazilian jiu-jitsu winter camp in Bakuriani, Georgia, run by Black Eagle BJJ. For kids from 7, teenagers and adults. Three sessions and three meals a day, 900 GEL (about €310). 2.5 hours from Tbilisi.",
     lambda: '<script>window.CHD_CAMP_SLUG="bakuriani-winter-2027"</script>' + camp_detail()),
    ("/seminars/andre-galvao-tbilisi/", "seminars/andre-galvao-tbilisi/index.html", "Andre Galvão No-Gi Seminar in Tbilisi, 26 December 2026 | CHIDAOBA",
     "Two-hour no-gi seminar with Andre Galvão, 6x ADCC and 6x IBJJF world champion, at Grapple Street, Tbilisi. Saturday 26 December 2026, 9:00 to 11:00 AM. All levels, 100 USD.",
     lambda: '<script>window.CHD_CAMP_SLUG="andre-galvao-seminar-tbilisi"</script>' + camp_detail()),
    ("/camps/bjj-grappling-georgia/", "camps/bjj-grappling-georgia/index.html", SPORT_PAGES["bjj"]["title"], SPORT_PAGES["bjj"]["desc"], lambda: sport_page("bjj")),
    ("/camps/wrestling-georgia/", "camps/wrestling-georgia/index.html", SPORT_PAGES["wrestling"]["title"], SPORT_PAGES["wrestling"]["desc"], lambda: sport_page("wrestling")),
    ("/camps/judo-georgia/", "camps/judo-georgia/index.html", SPORT_PAGES["judo"]["title"], SPORT_PAGES["judo"]["desc"], lambda: sport_page("judo")),
    ("/camps/venue/", "camps/venue/index.html", "Ilia Gabliani Sports Complex, Svaneti | CHIDAOBA",
     "Where we train: Ilia Gabliani Sports Complex in Mulakhi, Svaneti. Training hall, rooms for 40, meals, pool and mountain views.", venue_page),
    ("/admin/", "admin/index.html", "Admin | CHIDAOBA", "Admin.", admin),
    ("/seminars/", "seminars/index.html", "BJJ, Wrestling and Judo Seminars in Georgia | CHIDAOBA",
     "One-day and weekend BJJ, wrestling and judo seminars with top coaches in Tbilisi and around Georgia. Host a seminar at your club or teach one in Georgia.", seminars),
    ("/partners/", "partners/index.html", "Partners: ADCC Georgia and ABJARI | CHIDAOBA",
     "The organisations we work with to grow CHIDAOBA, including ADCC Georgia, home of the Caucasus Championship, and ABJARI, our gear partner.", partners),
    ("/shop/", "shop/index.html", "BJJ Gis, Rashguards and Wrestling Gear | CHIDAOBA Shop", "BJJ gis and belts, judogi, wrestling singlets and shoes, rashguards, fight shorts and training gear for men, women and kids. Order on WhatsApp, delivery in Georgia.", shop),
    ("/camps/prepare/", "camps/prepare/index.html", "Before you go: steps to join a camp | CHIDAOBA",
     "Before a CHIDAOBA camp: the waiver every participant signs, what happens after you request a spot, getting to Georgia, a packing list and answers to common questions.", prepare_page),
    ("/seminars/waivers/", "seminars/waivers/index.html", "Seminar waivers for adults and under 18s | CHIDAOBA",
     "Download and print the CHIDAOBA seminar waivers: one for adults and the parent or guardian consent for participants under 18.", lambda: waivers_page(True)),
    ("/camps/waivers/", "camps/waivers/index.html", "Camp waivers for adults and under 18s | CHIDAOBA",
     "Download and print the CHIDAOBA camp waivers: the participant waiver for adults and the parent or guardian consent and waiver for participants under 18.", waivers_page),
    ("/contact/", "contact/index.html", "Contact | CHIDAOBA",
     "Contact CHIDAOBA: email chidaobaculture@gmail.com, WhatsApp or Instagram @chidaobaculture.", contact),
    ("/privacy/", "privacy/index.html", "Privacy | CHIDAOBA", "Privacy information for chidaoba.com.", privacy),
    ("/ig/", "ig/index.html", "CHIDAOBA | Camps, shop and contact", "Training camps in Georgia for BJJ, grappling, wrestling and judo. Camps, shop and contact in one place.", ig_links),
    ("/unsubscribe/", "unsubscribe/index.html", "Unsubscribe | CHIDAOBA", "Unsubscribe from CHIDAOBA emails.", unsubscribe),
    ("/404.html", "404.html", "Not found | CHIDAOBA", "Page not found.", notfound),
]

# Every camp or seminar in the data gets its own page, address and link preview, with no code per event.
# Camps: /camps/<web address>/, seminars: /seminars/<web address>/. The three pages above keep their addresses.
RESERVED = {"camp", "venue", "prepare", "waivers", "bjj-grappling-georgia", "wrestling-georgia", "judo-georgia", "spring-2027", "bakuriani-winter-2027"}
for _c in _camps():
    _s = _c.get("slug") or ""
    if not re.fullmatch(r"[a-z0-9-]{3,80}", _s) or _s in CAMP_URLS or _s in RESERVED: continue
    _sem = (_c.get("kind") or "camp") == "seminar"
    _p = ("/seminars/" if _sem else "/camps/") + _s + "/"
    CAMP_URLS[_s] = _p
    _where = ", ".join(x for x in (_c.get("city"), _c.get("country")) if x)
    _when = _dates(_c, "en")
    _title = f'{_c.get("title") or _s}{", " + _when if _c.get("start_date") else ""} | CHIDAOBA'
    _desc = (_c.get("summary") or f'{_c.get("title")}, {_when}{", " + _where if _where else ""}.').replace('"', "'")
    _desc = _desc if len(_desc) <= 160 else _desc[:157].rsplit(" ", 1)[0] + "..."
    if _c.get("cover_url"): OG_ABS[_p] = _c["cover_url"]
    EXTRA_JS[_p] = ["config", "venues", "catalog", "data", "camps"]
    PAGES.append((_p, _p.strip("/") + "/index.html", html.escape(_title), html.escape(_desc),
                  (lambda s=_s: f'<script>window.CHD_CAMP_SLUG="{s}"</script>' + camp_detail())))

# An event deleted in the admin page: its address forwards to the list, so posters and shared links still work.
_have = {c.get("slug") for c in _camps()}
GONE = {}
if _have:   # only when the data copy loaded
    for _slug, _path in list(CAMP_URLS.items()):
        if _slug not in _have:
            GONE[_path] = "/seminars/" if _path.startswith("/seminars/") else "/camps/"
            CAMP_URLS.pop(_slug)
    PAGES = [p for p in PAGES if p[0] not in GONE]
    # event pages made earlier whose event has since been deleted
    _live = {p[0] for p in PAGES}
    for _top in ("camps", "seminars"):
        _d = os.path.join(ROOT, _top)
        for _n in (os.listdir(_d) if os.path.isdir(_d) else []):
            _f = os.path.join(_d, _n, "index.html")
            _path = f"/{_top}/{_n}/"
            if _path not in _live and os.path.isfile(_f) and "CHD_CAMP_SLUG" in open(_f, encoding="utf-8").read():
                GONE[_path] = f"/{_top}/"

if __name__ == "__main__":
    import i18n
    trs = {l: i18n.Tr(l) for l in i18n.LANGS}
    import waivers as _W
    trs["ka"].d.update(_W.pairs())
    cat = {slugify(p[0]): {"name": p[0].replace("&amp;", "&"), "cat": {k: n for k, n, _ in SPORTS}[p[2]].replace("&amp;", "&")} for p in PRODUCTS}
    import shop_art
    _ka = json.load(open(os.path.join(ROOT, "_src", "i18n", "ka.json"), encoding="utf-8"))
    seed = [{"id": slugify(p[0]), "name": p[0], "name_ka": _ka.get(p[0]), "description": p[1], "description_ka": _ka.get(p[1]), "sport": p[2], "category": p[3],
             "audience": p[4], "sizes": p[5], "colours": p[6], "size_guide": p[7] or None, "drawing": p[8], "price": None, "currency": "GEL",
             "photo_url": None, "status": "active", "sort": i * 10, "brand": BRAND_OF.get(slugify(p[0]), "chidaoba")} for i, p in enumerate(PRODUCTS)]
    meta = {"sports": [[k, n.replace("&amp;", "&")] for k, n, _ in SPORTS],
            "cats": {k: [[c, n.replace("&amp;", "&")] for c, n in v] for k, v in CATS.items()},
            "audience": {"men": "Men", "women": "Women", "adult": "Adults, unisex", "kids": "Kids", "all": "Everyone (one size / any age)"},
            "guides": {"": "None", "gi": "BJJ gi (A0 to A5)", "gi_w": "Women's gi (F1 to F4)", "gi_k": "Kids gi (M000 to M4)", "belt": "BJJ belt", "belt_k": "Kids BJJ belt",
                       "judogi": "Judogi (by height)", "jbelt": "Judo belt", "top": "Tops (XS to XXL)", "top_w": "Women's tops (XS to XL)", "kids": "Kids clothing (by age)",
                       "shorts": "Shorts (waist in inches)", "shoes": "Shoes (EU sizes)"},
            "drawings": sorted(shop_art.ART.keys()), "art": shop_art.ART, "colours": shop_art.COLOURS, "dark": sorted(shop_art.DARK),
            "brands": {"chidaoba": "No brand", **dict(BRANDS)}, "sizesets": {"Adult XS to XXL": APPAREL, "Women XS to XL": WOMEN, "Kids by age": KIDS_AGE, "One size": ONE}}
    open(os.path.join(ROOT, "assets", "js", "catalog.js"), "w", encoding="utf-8").write(
        "// Generated by _src/build.py: shop catalogue. The live shop reads products from the database;\n"
        "// this copy is the fallback and the starting set.\nwindow.CHD_SHOP=" + json.dumps(cat, ensure_ascii=False) + ";\n"
        "window.CHD_PRODUCTS=" + json.dumps(seed, ensure_ascii=False) + ";\nwindow.CHD_SHOP_META=" + json.dumps(meta, ensure_ascii=False) + ";\n")
    os.makedirs(os.path.join(ROOT, "assets", "i18n"), exist_ok=True)
    for l in i18n.LANGS:
        open(os.path.join(ROOT, "assets", "i18n", l + ".js"), "w", encoding="utf-8").write(i18n.runtime_js(l))
    multi = []
    for path, out, title, desc, fn in PAGES:
        doc = page(path, html.escape(title, quote=False), html.escape(desc), fn())
        ml = path not in ("/admin/", "/404.html")
        def fin(d, lang):
            # camp details from the database copy, in the page's language (placed after translation)
            slug = re.search(r'CHD_CAMP_SLUG="([^"]+)"', d)
            d = d.replace("<!--CAMPSTATIC-->", camp_static(slug.group(1), lang) if slug else "")
            if slug and lang == "en": d = d.replace("</body>", event_ld(slug.group(1)) + "</body>", 1)
            d = re.sub(r"<!--CAMPLIST:(\w+)-->", lambda m: camps_static_list(lang, None if m.group(1) == "all" else m.group(1)), d)
            sem = camps_static_list(lang, kind="seminar")
            d = d.replace("<!--SEMLIST-->", sem).replace("<!--SEMEMPTY-->", " hidden" if sem else "").replace("<!--SEMHID-->", "" if sem else " hidden")
            d = d.replace("<!--NEXTCAMPS-->", next_camps(lang))
            # one email sign-up per page: when the page has its own, the footer one is left out
            d = re.sub(r"<!--FN-->.*?<!--/FN-->", "", d, flags=re.S) if d.count('class="news-ints"') > 1 else d.replace("<!--FN-->", "").replace("<!--/FN-->", "")
            d = re.sub(r'<svg class="ring-t".*?</svg>', lambda m: re.sub(r'<span class="nw">(.*?)</span>', r"\1", m.group(0)), d, flags=re.S)
            d = d.replace("<!--LANGSW-->", i18n.switcher(path, lang) if ml and KA_ON else "")
            return d.replace("<!--ALT-->", i18n.alternates(path) if ml and KA_ON else "")
        outs = [(out, fin(doc, "en"))]
        if ml:
            multi.append(path)
            for l, t in trs.items():
                if not KA_ON:  # old Georgian links open the English page
                    outs.append((os.path.join(l, out), f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CHIDAOBA</title><meta name="robots" content="noindex">'
                                 f'<link rel="canonical" href="https://chidaoba.com{path}"><meta http-equiv="refresh" content="0;url={path}">'
                                 f'<script>location.replace("{path}"+location.search+location.hash)</script></head><body><a href="{path}">CHIDAOBA</a></body></html>'))
                    continue
                d = t.page(doc, path)
                if l == "ka":  # WhatsApp messages written in Georgian
                    d = d.replace("?text=Hi%20CHIDAOBA%2C%20", "?text=%E1%83%92%E1%83%90%E1%83%9B%E1%83%90%E1%83%A0%E1%83%AF%E1%83%9D%E1%83%91%E1%83%90%20CHIDAOBA%2C%20").replace("Hi%20CHIDAOBA%21%20I%20would%20like%20a%20private%20camp%20for%20my%20club.%20Club%3A%20%2C%20sport%3A%20%2C%20people%3A%20%2C%20dates%3A%20", "%E1%83%92%E1%83%90%E1%83%9B%E1%83%90%E1%83%A0%E1%83%AF%E1%83%9D%E1%83%91%E1%83%90%20CHIDAOBA%21%20%E1%83%9B%E1%83%98%E1%83%9C%E1%83%93%E1%83%90%20%E1%83%99%E1%83%94%E1%83%A0%E1%83%AB%E1%83%9D%20%E1%83%91%E1%83%90%E1%83%9C%E1%83%90%E1%83%99%E1%83%98%20%E1%83%A9%E1%83%94%E1%83%9B%E1%83%98%20%E1%83%99%E1%83%9A%E1%83%A3%E1%83%91%E1%83%98%E1%83%A1%E1%83%97%E1%83%95%E1%83%98%E1%83%A1.%20%E1%83%99%E1%83%9A%E1%83%A3%E1%83%91%E1%83%98%3A%20%2C%20%E1%83%A1%E1%83%90%E1%83%AE%E1%83%94%E1%83%9D%E1%83%91%E1%83%90%3A%20%2C%20%E1%83%A0%E1%83%90%E1%83%9D%E1%83%93%E1%83%94%E1%83%9C%E1%83%9D%E1%83%91%E1%83%90%3A%20%2C%20%E1%83%97%E1%83%90%E1%83%A0%E1%83%98%E1%83%A6%E1%83%94%E1%83%91%E1%83%98%3A%20").replace("Hi%20CHIDAOBA%21%20I%20have%20a%20question%20about%20the%20camps%3A", "%E1%83%92%E1%83%90%E1%83%9B%E1%83%90%E1%83%A0%E1%83%AF%E1%83%9D%E1%83%91%E1%83%90%20CHIDAOBA%21%20%E1%83%99%E1%83%98%E1%83%97%E1%83%AE%E1%83%95%E1%83%90%20%E1%83%9B%E1%83%90%E1%83%A5%E1%83%95%E1%83%A1%20%E1%83%91%E1%83%90%E1%83%9C%E1%83%90%E1%83%99%E1%83%94%E1%83%91%E1%83%98%E1%83%A1%20%E1%83%A8%E1%83%94%E1%83%A1%E1%83%90%E1%83%AE%E1%83%94%E1%83%91%3A")
                if l == "ka":  # Georgian waiver PDFs
                    d = re.sub(r'/assets/docs/chidaoba-waiver-(\w+)\.pdf', r'/assets/docs/chidaoba-waiver-\1-ka.pdf', d)
                if l == "ka":  # FAQ data in Georgian, matching the visible answers
                    def _faq(m):
                        dd = json.loads(m.group(1))
                        if dd.get("@type") == "FAQPage":
                            for q in dd["mainEntity"]:
                                q["name"] = _ka.get(q["name"], q["name"]); q["acceptedAnswer"]["text"] = _ka.get(q["acceptedAnswer"]["text"], q["acceptedAnswer"]["text"])
                        return '<script type="application/ld+json">' + json.dumps(dd, ensure_ascii=False) + '</script>'
                    d = re.sub(r'<script type="application/ld\+json">(.*?)</script>', _faq, d, flags=re.S)
                if l == "ka":  # Georgian link previews
                    d = re.sub(r'/assets/img/og-(\w+)\.(png|jpg)', r'/assets/img/og-\1-ka.\2', d)
                    d = d.replace('<meta property="og:locale" content="en_US">\n<meta property="og:locale:alternate" content="ka_GE">',
                                  '<meta property="og:locale" content="ka_GE">\n<meta property="og:locale:alternate" content="en_US">')
                if l == "ka":  # numbers the text translator skips
                    d = d.replace("<b>3.9M</b>", "<b>3.9 მლნ</b>").replace("1 : 82,000", "1 : 82 000")
                d = d.replace("<script ", f'<script src="/assets/i18n/{l}.js?v={ASSET_V}"></script>\n<script ', 1) if "<script " in d else d
                outs.append((os.path.join(l, out), fin(d, l)))
        for o, d in outs:
            full = os.path.join(ROOT, o)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(d)
    for l, t in trs.items():
        miss = sorted(t.missing)
        json.dump(miss, open(f"/tmp/i18n-missing-{l}.json", "w"), ensure_ascii=False, indent=0)
        print(l, "missing", len(miss))
    import datetime
    today = datetime.date.today().isoformat()
    urls = [pre + p for p in multi if p not in ("/camps/camp/", "/unsubscribe/", "/ig/") for pre in (("", "/ka") if KA_ON else ("",))]
    # each page keeps the date its content last changed (asset version numbers ignored), so Google can trust the dates
    import hashlib
    _lm_path = os.path.join(ROOT, "_src", "data", "lastmod.json")
    try: _lm = json.load(open(_lm_path, encoding="utf-8"))
    except Exception: _lm = {}
    def _page_date(u):
        f = os.path.join(ROOT, u.strip("/"), "index.html")
        try: body = re.sub(r"\?v=[0-9a-z]+", "", open(f, encoding="utf-8").read())
        except Exception: return today
        h = hashlib.sha1(body.encode("utf-8")).hexdigest()[:16]
        old = _lm.get(u)
        if not old or old.get("h") != h: _lm[u] = {"h": h, "d": str(today)}
        return _lm[u]["d"]
    sm = "".join(f"<url><loc>https://chidaoba.com{html.escape(u)}</loc><lastmod>{_page_date(u)}</lastmod></url>" for u in urls)
    json.dump(_lm, open(_lm_path, "w", encoding="utf-8"), indent=1, sort_keys=True)
    _n = WA_NUM[::-1]
    os.makedirs(os.path.join(ROOT, "wa"), exist_ok=True)
    open(os.path.join(ROOT, "wa", "index.html"), "w", encoding="utf-8").write(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CHIDAOBA</title><meta name="robots" content="noindex,nofollow">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="font-family:sans-serif;background:#0A0A0A;color:#fff;text-align:center;padding:40px 20px">'
        '<p>Opening WhatsApp…</p><script>var n="' + _n[:6] + '"+"' + _n[6:] + '";location.replace("https://wa.me/"+n.split("").reverse().join("")+location.search)</script></body></html>')
    for _path, _to in GONE.items():
        for _pre in ("", "ka"):
            _f = os.path.join(ROOT, _pre, _path.strip("/"), "index.html")
            os.makedirs(os.path.dirname(_f), exist_ok=True)
            open(_f, "w", encoding="utf-8").write(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CHIDAOBA</title><meta name="robots" content="noindex">'
                f'<link rel="canonical" href="https://chidaoba.com{_to}"><meta http-equiv="refresh" content="0;url={_to}">'
                f'<script>location.replace("{_to}")</script></head><body><a href="{_to}">CHIDAOBA</a></body></html>')
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    bots = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User",
            "Google-Extended", "Applebot", "Applebot-Extended", "DuckAssistBot", "Meta-ExternalAgent", "MistralAI-User", "CCBot", "*"]
    open(os.path.join(ROOT, "robots.txt"), "w").write("".join(f"User-agent: {b}\nAllow: /\nDisallow: /admin/\n\n" for b in bots) +
        "User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: https://chidaoba.com/sitemap.xml\n")
    open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8").write(llms_txt())
    print("built", len(PAGES), "pages x", 1 + len(trs), "languages")
