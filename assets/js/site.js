// CHIDAOBA, site behaviours
try { (function () {
  var body = document.body;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var EMAIL = 'chidaobaculture@gmail.com';

  // ---------- mobile menu ----------
  var burger = document.querySelector('.burger');
  if (burger) {
    burger.addEventListener('click', function () {
      var open = body.classList.toggle('menu-open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && body.classList.contains('menu-open')) {
        body.classList.remove('menu-open'); burger.setAttribute('aria-expanded', 'false'); burger.focus();
      }
    });
  }
  document.querySelectorAll('[data-year]').forEach(function (el) { el.textContent = new Date().getFullYear(); });

  // ---------- load reveal ----------
  requestAnimationFrame(function () { body.classList.add('loaded'); });

  // ---------- word scrub (split into words) ----------
  var scrubs = [].slice.call(document.querySelectorAll('.scrub'));
  scrubs.forEach(function (el) {
    var text = el.textContent.trim();
    el.setAttribute('aria-label', text);
    el.innerHTML = text.split(/\s+/).map(function (w) { return '<span class="w" aria-hidden="true">' + w + '</span>'; }).join(' ');
  });

  // ---------- reveal / stagger / counters ----------
  function count(scope) {
    scope.querySelectorAll('[data-count]').forEach(function (el) {
      var end = +el.dataset.count, pre = el.dataset.pre || '', start = +(el.dataset.from || 0);
      if (reduce) { el.textContent = pre + end; return; }
      var t0 = null;
      function step(t) { if (!t0) t0 = t; var p = Math.min(1, (t - t0) / 1400); p = 1 - Math.pow(1 - p, 3);
        el.textContent = pre + Math.round(start + (end - start) * p); if (p < 1) requestAnimationFrame(step); }
      requestAnimationFrame(step);
    });
  }
  var watch = document.querySelectorAll('.reveal, .stagger, .disc');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); count(e.target); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -10% 0px' });
    watch.forEach(function (el) { io.observe(el); });
  } else {
    watch.forEach(function (el) { el.classList.add('in'); count(el); });
  }

  // ---------- scroll-linked: scrub words, parallax ----------
  var pars = [].slice.call(document.querySelectorAll('[data-par]'));
  var ghost = document.querySelector('.ghost-word'), why = document.querySelector('.why-word');
  if (reduce) {
    document.querySelectorAll('.scrub .w').forEach(function (w) { w.classList.add('on'); });
  } else {
    var ticking = false;
    var frame = function () {
      ticking = false;
      var vh = window.innerHeight;
      scrubs.forEach(function (el) {
        var r = el.getBoundingClientRect();
        var p = Math.max(0, Math.min(1, (vh * 0.82 - r.top) / (r.height + vh * 0.3)));
        var ws = el.children, n = Math.round(p * ws.length);
        if (el._n === n) return; el._n = n;            // only touch the words when the count changes
        for (var i = 0; i < ws.length; i++) ws[i].classList.toggle('on', i < n);
      });
      pars.forEach(function (im) {
        var r3 = im.parentNode.getBoundingClientRect();
        if (r3.bottom < 0 || r3.top > vh) return;
        im.style.transform = 'translateY(' + (((r3.top + r3.height / 2) - vh / 2) / vh * -10) + '%)';
      });
      if (ghost) ghost.style.transform = 'translateY(' + (window.scrollY * 0.18) + 'px)';
      if (why) {
        var r2 = why.getBoundingClientRect();
        why.style.transform = 'translateX(' + ((0.5 - (vh - r2.top) / (vh + r2.height)) * 30) + '%)';
      }
    };
    var onScroll = function () { if (!ticking) { ticking = true; requestAnimationFrame(frame); } };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    frame();
  }

  // ---------- culture chapters (if present) ----------
  var links = document.querySelectorAll('.chapters a');
  if (links.length && 'IntersectionObserver' in window) {
    var map = {};
    links.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    var cio = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        links.forEach(function (a) { a.classList.remove('on'); });
        var a = map[en.target.id]; if (a) { a.classList.add('on'); a.parentNode.scrollTo({ left: a.offsetLeft - 40, behavior: 'smooth' }); }
      });
    }, { rootMargin: '-40% 0px -55% 0px' });
    Object.keys(map).forEach(function (id) { var el = document.getElementById(id); if (el) cio.observe(el); });
  }

  // ---------- forms: saved in our database; if that is not possible, open the visitor's email app ----------
  var CFG = window.CHD_CONFIG || {};
  var KA = document.documentElement.lang === 'ka';
  var TT = function (en, ka) { return KA ? ka : en; };
  var KA_ERR = { 'Please tell us why you want to come.': 'მოგვწერეთ, რატომ გსურთ მონაწილეობა.', 'Please fill in your name.': 'შეიყვანეთ სახელი.', 'Please enter your WhatsApp number with the country code.': 'შეიყვანეთ WhatsApp-ის ნომერი ქვეყნის კოდით.', 'Please enter a valid email address.': 'შეიყვანეთ სწორი ელფოსტა.', 'Please accept the privacy notice.': 'დაეთანხმეთ კონფიდენციალურობის პოლიტიკას.',
    'Please fill in your name and message.': 'შეავსეთ სახელი და შეტყობინება.', 'Too many messages. Please try again later or write to us on WhatsApp.': 'ძალიან ბევრი შეტყობინებაა. სცადეთ მოგვიანებით ან მოგვწერეთ WhatsApp-ზე.' };
  function rpc(fn, body) {
    if (!CFG.SUPABASE_URL || !CFG.SUPABASE_ANON_KEY) return Promise.reject(new Error('offline'));
    return fetch(CFG.SUPABASE_URL.replace(/\/$/, '') + '/rest/v1/rpc/' + fn, {
      method: 'POST', headers: { apikey: CFG.SUPABASE_ANON_KEY, Authorization: 'Bearer ' + CFG.SUPABASE_ANON_KEY, 'Content-Type': 'application/json' },
      body: JSON.stringify({ p: body })
    }).then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok) throw new Error(/too_many_attempts|verify_human/.test((j && j.message) || '') ? 'guard' : 'offline'); return j || {}; }); });
  }
  window.CHD_RPC = rpc;
  function mailto(data, subject) {
    var lines = [];
    data.forEach(function (v, k) { if (['subject', 'from_name', 'botcheck', 'access_key'].indexOf(k) < 0 && v) lines.push(k.replace(/_/g, ' ') + ': ' + v); });
    window.location.href = 'mailto:' + EMAIL + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(lines.join('\n'));
  }
  document.querySelectorAll('form.js-form').forEach(function (form) {
    var msg = form.querySelector('.form-msg');
    var btn = form.querySelector('button[type="submit"]');
    var done = form.dataset.done ? document.getElementById(form.dataset.done) : null;
    function say(t, cls) { if (msg) { msg.className = 'form-msg' + (cls ? ' ' + cls : ''); msg.textContent = t; } }
    function ok(text) {
      if (done) { form.style.display = 'none'; done.classList.add('show'); done.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
      else { form.reset(); form.querySelectorAll('input[name="interest"]').forEach(function (c) { c.checked = true; }); btn.disabled = false; say(text || TT(form.dataset.okText || 'Thank you.', 'გმადლობთ. თქვენ სიაში ხართ.'), 'ok'); }
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!form.checkValidity()) { form.reportValidity(); return; }
      var data = new FormData(form);
      if (data.get('botcheck')) return;
      var subject = data.get('subject') || 'Message from chidaoba.com';
      var kind = form.dataset.db;
      if (kind) {
        var body = { consent: data.get('consent') ? 'yes' : '', lang: document.documentElement.lang || 'en' };
        if (kind === 'subscribe') {
          body.email = data.get('email'); body.name = data.get('name') || ''; body.source = form.dataset.source || '';
          body.interests = data.getAll('interest').concat(data.getAll('sport'));
          if (!body.interests.length) body.interests = ['news'];
        } else {
          ['name', 'email', 'phone', 'topic', 'message'].forEach(function (k) { body[k] = data.get(k) || ''; });
        }
        var wantNews = kind === 'interest' && data.get('camp_news');
        if (wantNews && !body.email) { say(TT('Add your email to get new camp dates.', 'ახალი თარიღების მისაღებად მიუთითეთ ელფოსტა.'), 'err'); var em = form.querySelector('[name="email"]'); if (em) em.focus(); return; }
        btn.disabled = true; say(TT('Sending…', 'იგზავნება…'));
        if (kind === 'interest') ['camp', 'country', 'experience', 'level', 'club'].forEach(function (k) { body[k] = data.get(k) || ''; });
        rpc(kind === 'subscribe' ? 'subscribe' : kind === 'interest' ? 'camp_interest' : 'send_message', body).then(function (j) {
          if (j.error) { btn.disabled = false; say(KA ? (KA_ERR[j.error] || j.error) : j.error, 'err'); return; }
          if (wantNews) rpc('subscribe', { email: body.email, name: body.name, source: 'camps', interests: ['camps'], consent: 'yes', lang: body.lang }).catch(function () { });
          if (kind === 'subscribe') {
            var em = j.email || String(body.email || '').trim().toLowerCase();
            ok(j.already
              ? TT(em + ' is already subscribed.', em + ' უკვე გამოწერილია.')
              : TT('Subscribed: ' + em + '. A welcome email is on its way. Wrong address? Enter it again.', 'გამოწერილია: ' + em + '. მისასალმებელი წერილი უკვე გზაშია. მისამართი არასწორია? შეიყვანეთ ხელახლა.'));
            return;
          }
          ok();
        }).catch(function (er) {
          btn.disabled = false; if (er && er.message === 'guard') return; mailto(data, subject);
          say(TT('Your email app should open with the message ready. Just press send.', 'გაიხსნება თქვენი ელფოსტის აპი მზა შეტყობინებით. უბრალოდ დააჭირეთ გაგზავნას.'), 'ok');
        });
        return;
      }
      mailto(data, subject);
      say(TT('Your email app should open with the message ready. Just press send.', 'გაიხსნება თქვენი ელფოსტის აპი მზა შეტყობინებით. უბრალოდ დააჭირეთ გაგზავნას.'), 'ok');
    });
  });
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

// footer: live Tbilisi time
try { (function () {
  var el = document.querySelector('[data-tbilisi-time]'); if (!el) return;
  function tick() {
    try { el.textContent = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Tbilisi' }).format(new Date()) + ' local time, GMT+4'; } catch (e) { }
  }
  tick(); setInterval(tick, 30000);
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

// header bag count (shop bag is stored in this browser)
try { (function () {
  try {
    var b = JSON.parse(localStorage.getItem('chd_bag') || '[]'), n = b.reduce(function (s, i) { return s + (i.q || 0); }, 0);
    document.querySelectorAll('[data-bag-n]').forEach(function (x) { x.textContent = n; x.hidden = !n; });
  } catch (e) { }
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

// language switcher: keep ?query (e.g. /camps/camp/?c=...) and remember choice
try { (function () {
  document.querySelectorAll('.lang-dd a').forEach(function (a) {
    if (location.search) a.setAttribute('href', a.getAttribute('href').split('?')[0] + location.search);
    a.addEventListener('click', function () { try { localStorage.setItem('chd_lang', a.getAttribute('hreflang')); } catch (e) { } });
  });
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

// close the language dropdown when clicking elsewhere
document.addEventListener('click', function (ev) {
  document.querySelectorAll('.lang-dd[open]').forEach(function (d) { if (!d.contains(ev.target)) d.removeAttribute('open'); });
});

// visitor stats: page views and a few actions, no cookies, nothing personal (Admin → Visitors)
try { (function () {
  var C = window.CHD_CONFIG || {};
  var host = location.hostname;
  var on = /(^|\.)chidaoba\.com$/.test(host);
  try { if (localStorage.getItem('chd_track_test') === '1') on = true; if (localStorage.getItem('chd_notrack') === '1') on = false; } catch (e) { }
  if (location.pathname.indexOf('/admin') === 0) { try { localStorage.setItem('chd_notrack', '1'); } catch (e) { } on = false; }
  if (!on || !C.SUPABASE_URL || navigator.webdriver && !host.match(/localhost|127\./)) { window.CHD_TRACK = function () { }; return; }
  var lang = document.documentElement.lang || 'en';
  var device = Math.min(screen.width || 9999, window.innerWidth || 9999) < 760 ? 'mobile' : 'desktop';
  function send(body) {
    try {
      fetch(C.SUPABASE_URL.replace(/\/$/, '') + '/rest/v1/rpc/track', {
        method: 'POST', keepalive: true,
        headers: { apikey: C.SUPABASE_ANON_KEY, Authorization: 'Bearer ' + C.SUPABASE_ANON_KEY, 'Content-Type': 'application/json' },
        body: JSON.stringify({ p: body })
      }).catch(function () { });
    } catch (e) { }
  }
  var ref = '';
  try {
    var q = new URLSearchParams(location.search).get('utm_source');
    if (q) ref = q.toLowerCase();
    else if (/^(\/ka)?\/ig\/$/.test(location.pathname)) ref = 'instagram';   // the link in the Instagram bio
    else if (document.referrer) { var h = new URL(document.referrer).hostname; if (h !== host) ref = h.replace(/^(www|l|lm|m|mobile)\./, ''); }
  } catch (e) { }
  var first = false;
  try { first = !sessionStorage.getItem('chd_visit'); sessionStorage.setItem('chd_visit', '1'); } catch (e) { }
  send({ kind: 'view', path: location.pathname, lang: lang, ref: first ? ref : '', device: device, new_visit: first });
  window.CHD_TRACK = function (kind, item) { send({ kind: kind, item: item || '', path: location.pathname, lang: lang, device: device }); };
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[href*="wa.me/"], a[href^="/wa/"]');
    if (a && a.id !== 'bag-send' && a.id !== 'pv-wa') window.CHD_TRACK('wa');
  }, true);
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }
// the floating WhatsApp button steps aside while a form, the footer or another WhatsApp button is on screen
try { (function () {
  var f = document.querySelector('.wa-float');
  if (!f || !('IntersectionObserver' in window)) return;
  var seen = [];
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (en) { var i = seen.indexOf(en.target); if (en.isIntersecting && i < 0) seen.push(en.target); else if (!en.isIntersecting && i >= 0) seen.splice(i, 1); });
    f.classList.toggle('wa-away', seen.length > 0);
  }, { rootMargin: '0px 0px -40px 0px' });
  function watch() {
    [].forEach.call(document.querySelectorAll('.site-foot, main form, .foot-cta, a.btn[href*="wa.me/"], a.btn[href^="/wa/"], .btn-wa, .feature-body .row-btns, .book'), function (el) {
      if (el !== f && !el._waW) { el._waW = 1; io.observe(el); }
    });
  }
  watch(); setTimeout(watch, 2500);
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }
// tabs: [data-tabs] with role=tab buttons and role=tabpanel panels. Without script every panel stays visible.
try { (function () {
  [].forEach.call(document.querySelectorAll('[data-tabs]'), function (box) {
    var tabs = [].slice.call(box.querySelectorAll('[role="tab"]'));
    if (!tabs.length) return;
    function pick(t, focus) {
      tabs.forEach(function (x) {
        var on = x === t, p = document.getElementById(x.getAttribute('aria-controls'));
        x.setAttribute('aria-selected', on ? 'true' : 'false'); x.tabIndex = on ? 0 : -1;
        if (p) p.hidden = !on;
      });
      if (focus) t.focus();
    }
    box.classList.add('tabs-on'); pick(tabs[0]);
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { pick(t); });
      t.addEventListener('keydown', function (ev) {
        var d = ev.key === 'ArrowRight' ? 1 : ev.key === 'ArrowLeft' ? -1 : 0;
        if (d) { ev.preventDefault(); pick(tabs[(i + d + tabs.length) % tabs.length], true); }
      });
    });
  });
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }
// home hero: the symbol writes itself. First visit of a session: it is written large in the middle of a clear
// screen, then moves to its place while the page appears. Later: a quiet redraw. Desktop: it leans toward the pointer.
try { (function () {
  var s = document.querySelector('.hero-draw'); if (!s) return;
  var root = document.documentElement, hero = s.closest('section') || document.body;
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function play() { s.classList.remove('go'); s.classList.remove('drawn'); void s.getBoundingClientRect(); s.classList.add('go'); }
  function lean() {
    if (!(window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches)) return;
    hero.addEventListener('pointermove', function (ev) {
      var r = hero.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width - .5, y = (ev.clientY - r.top) / r.height - .5;
      s.style.transform = 'translate(' + (x * -26).toFixed(1) + 'px,' + (y * -18).toFixed(1) + 'px)';
    });
    hero.addEventListener('pointerleave', function () { s.style.transform = ''; });
  }
  function watch() {
    if (!('IntersectionObserver' in window)) return;
    var seen = true;
    new IntersectionObserver(function (es) { es.forEach(function (en) { if (en.isIntersecting && !seen) { seen = true; play(); } else if (!en.isIntersecting) seen = false; }); }, { threshold: .35 }).observe(hero);
  }
  var rg = s.closest('.ring');
  if (rg && !still) {
    var inView = true;
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { inView = es[0].isIntersecting; rg.classList.toggle('paused', !inView); }).observe(rg);
    rg.addEventListener('mouseenter', play); rg.addEventListener('click', play);
    setInterval(function () { if (!document.hidden && inView) play(); }, 9000);
  }
  if (still) { root.classList.remove('op-in'); return; }
  if (!root.classList.contains('op-in')) { play(); watch(); lean(); return; }
  // intro
  var done = false;
  function finish() {
    if (done) return; done = true;
    try { sessionStorage.setItem('chd_intro', '1'); } catch (e) { }
    var a = s.getBoundingClientRect();
    s.style.transition = 'none';
    root.classList.add('op-out'); root.classList.remove('op-in');
    var b = s.getBoundingClientRect();
    if (b.height > 0 && a.height > 0) {
      s.style.transformOrigin = '50% 50%';
      s.style.transform = 'translate(' + ((a.left + a.width / 2) - (b.left + b.width / 2)).toFixed(1) + 'px,' + ((a.top + a.height / 2) - (b.top + b.height / 2)).toFixed(1) + 'px) scale(' + (a.height / b.height).toFixed(4) + ')';
      void s.getBoundingClientRect();
    }
    s.style.transition = ''; s.style.transform = '';
    setTimeout(function () { s.classList.add('drawn'); s.classList.remove('go'); root.classList.remove('op-out'); watch(); lean(); }, 900);
  }
  play();
  setTimeout(finish, 1450);
  ['pointerdown', 'keydown', 'wheel', 'touchstart'].forEach(function (t) { window.addEventListener(t, finish, { once: true, passive: true }); });
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

// unsubscribe page: the link in our emails carries a private code (?t=...)
try { (function () {
  var ask = document.getElementById('un-ask'); if (!ask) return;
  var t = new URLSearchParams(location.search).get('t'), msg = document.getElementById('un-msg');
  function show(id) { ['un-ask', 'un-done', 'un-back', 'un-bad'].forEach(function (k) { document.getElementById(k).hidden = k !== id; }); }
  if (!t) { show('un-bad'); return; }
  function go(again, btn) {
    btn.disabled = true;
    window.CHD_RPC('unsubscribe', again ? { t: t, again: true } : { t: t }).then(function (j) {
      if (j.error) { show('un-bad'); return; }
      show(again ? 'un-back' : 'un-done');
    }).catch(function () { btn.disabled = false; if (msg) { msg.className = 'form-msg err'; msg.textContent = document.documentElement.lang === 'ka' ? 'ვერ მოხერხდა. სცადეთ ხელახლა.' : 'That did not work. Please try again.'; } });
  }
  document.getElementById('un-yes').addEventListener('click', function () { go(false, this); });
  document.getElementById('un-again').addEventListener('click', function () { go(true, this); });
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

// phones: never let a word split across lines. If a word in a heading, button or label is wider
// than its line, the text is made slightly smaller until every word fits on one line.
try { (function () {
  var SEL = 'h1,h2,h3,h4,.display,.btn,.label,.lead,.cc-status,.ig-row b,a[href^="mailto:"] b,a[href^="tel:"] b,.stat b,.ch-stats b,summary,th,dt,.foot-col a,.who-btn b,.door-txt b,.fit-what,.fit-size,.ptile h3,.pcat-h,.nav a';
  var KAP = document.documentElement.lang === 'ka';
  function split(el) {
    var w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), n, re = /[^\s\-\/–·]+/g, m, r = document.createRange();
    while ((n = w.nextNode())) {
      re.lastIndex = 0;
      while ((m = re.exec(n.nodeValue))) {
        if (m[0].length < 2) continue;
        r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);
        var rs = r.getClientRects(), top = null, box = el.getBoundingClientRect();
        if (rs.length && (rs[rs.length - 1].right > box.right + 1 || rs[rs.length - 1].right > window.innerWidth)) return true;
        for (var i = 0; i < rs.length; i++) { if (rs[i].width < 0.5) continue; var t = Math.round(rs[i].top); if (top === null) top = t; else if (Math.abs(t - top) > 2) return true; }
      }
    }
    return false;
  }
  function fit(el) {
    if (el.dataset.fit) { el.style.removeProperty('font-size'); el.style.removeProperty('max-width'); delete el.dataset.fit; }
    if (!el.offsetParent || !el.textContent.trim()) return;
    if (!split(el)) return;
    // first let the text use the full width of its container (some headings are capped in characters)
    el.style.setProperty('max-width', 'none', 'important'); el.dataset.fit = '1';
    for (var i = 0; i < 8 && split(el); i++) {
      el.style.setProperty('font-size', (parseFloat(getComputedStyle(el).fontSize) * 0.94).toFixed(2) + 'px', 'important');
      el.dataset.fit = '1';
    }
  }
  var busy = false, timer;
  function run() {
    if (window.innerWidth > 820 && !KAP) return;
    busy = true;
    try { document.querySelectorAll(SEL).forEach(fit); } catch (e) { }
    setTimeout(function () { busy = false; }, 0);
  }
  function later() { clearTimeout(timer); timer = setTimeout(run, 200); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', later); else later();
  window.addEventListener('load', later);
  window.addEventListener('resize', later);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(later);
  if ('MutationObserver' in window) new MutationObserver(function () { if (!busy) later(); }).observe(document.documentElement, { childList: true, subtree: true });
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

/* home: choose a sport, see its next camp and its words around the circle */
try { (function () {
  var box = document.querySelector('.nx'); if (!box) return;
  var tabs = box.querySelectorAll('[data-nx]'), ring = document.querySelector('.hr-ring');
  box.classList.add('js-nx');
  function show(k) {
    tabs.forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.nx === k ? 'true' : 'false'); });
    box.querySelectorAll('[data-nx-p]').forEach(function (p) { p.classList.toggle('on', p.dataset.nxP === k); });
  }
  tabs.forEach(function (b) { b.addEventListener('click', function () { show(b.dataset.nx); }); });
  show('bjj');
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

/* the circle: measure each word and space them evenly round the ring, in either language */
try { (function () {
  var L = 2714.34;
  function place() {
    document.querySelectorAll('.ring-t').forEach(function (svg) {
      var ws = [].slice.call(svg.querySelectorAll('text.rw')), ds = [].slice.call(svg.querySelectorAll('text.rd'));
      if (!ws.length || !ws[0].getComputedTextLength) return;
      ws.forEach(function (t) { t.style.fontSize = ''; });
      var len = function () { return ws.map(function (t) { return t.getComputedTextLength(); }); };
      var w = len(), sum = w.reduce(function (a, b) { return a + b; }, 0);
      if (!sum) return;
      var k = L * 0.84 / sum; if (Math.abs(k - 1) > .03) { ws.forEach(function (t) { t.style.fontSize = Math.min(54, parseFloat(getComputedStyle(t).fontSize) * k) + 'px'; }); w = len(); sum = w.reduce(function (a, b) { return a + b; }, 0); }
      var gap = (L - sum) / ws.length, pos = L * 0.5;
      ws.forEach(function (t, i) {
        t.firstElementChild.setAttribute('startOffset', (pos + w[i] / 2).toFixed(1));
        pos += w[i] + gap;
        if (ds[i]) ds[i].firstElementChild.setAttribute('startOffset', (pos - gap / 2).toFixed(1));
      });
    });
  }
  place();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(place);
  window.addEventListener('load', place);
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

/* photo viewer for galleries marked data-lb: tap a photo to see it full screen, then the arrows, a swipe or the
   keyboard for the next one, and the cross, Esc or a tap on the dark area to close. One listener on the page,
   so it works for every photo whenever it appears. */
try { (function () {
  var KA = document.documentElement.lang === 'ka', box = null, img, cnt, list = [], i = 0, last = null, x0 = null, y0 = null;
  function build() {
    box = document.createElement('div'); box.className = 'lb lb2'; box.hidden = true;
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', KA ? 'ფოტო' : 'Photo');
    box.innerHTML = '<img alt=""><span class="lb-c" aria-live="polite"></span>' +
      '<button type="button" class="lb-x" aria-label="' + (KA ? 'დახურვა' : 'Close') + '">×</button>' +
      '<button type="button" class="lb-p" aria-label="' + (KA ? 'წინა' : 'Previous') + '">‹</button>' +
      '<button type="button" class="lb-n" aria-label="' + (KA ? 'შემდეგი' : 'Next') + '">›</button>';
    document.body.appendChild(box);
    img = box.querySelector('img'); cnt = box.querySelector('.lb-c');
    box.querySelector('.lb-x').addEventListener('click', close);
    box.querySelector('.lb-p').addEventListener('click', function (ev) { ev.stopPropagation(); show(i - 1); });
    box.querySelector('.lb-n').addEventListener('click', function (ev) { ev.stopPropagation(); show(i + 1); });
    box.addEventListener('click', function (ev) { if (ev.target === box) close(); });
    box.addEventListener('touchstart', function (ev) { x0 = ev.touches[0].clientX; y0 = ev.touches[0].clientY; }, { passive: true });
    box.addEventListener('touchend', function (ev) {
      if (x0 === null) return; var dx = ev.changedTouches[0].clientX - x0, dy = ev.changedTouches[0].clientY - y0; x0 = y0 = null;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) show(i + (dx < 0 ? 1 : -1));
      else if (dy > 80 && Math.abs(dy) > Math.abs(dx)) close();          // swipe down closes, like a phone photo app
    });
  }
  function show(n) {
    i = (n + list.length) % list.length;
    img.src = list[i].getAttribute('href'); img.alt = list[i].getAttribute('aria-label') || '';
    cnt.textContent = list.length > 1 ? (i + 1) + ' / ' + list.length : '';
    box.classList.toggle('one', list.length < 2);
  }
  function open(a) {
    if (!box) build();
    var group = a.closest('.psp, .ps-grid, .pscs, section') || document;
    list = [].slice.call(group.querySelectorAll('a[data-lb]'));
    last = document.activeElement; show(Math.max(0, list.indexOf(a)));
    box.hidden = false; document.documentElement.classList.add('lb-open'); box.querySelector('.lb-x').focus();
  }
  function close() { if (!box || box.hidden) return; box.hidden = true; document.documentElement.classList.remove('lb-open'); if (last && last.focus) last.focus(); }
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[data-lb]');
    if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
    ev.preventDefault(); open(a);
  });
  document.addEventListener('keydown', function (ev) {
    if (!box || box.hidden) return;
    if (ev.key === 'Escape') { ev.stopImmediatePropagation(); close(); }
    if (ev.key === 'ArrowLeft') show(i - 1);
    if (ev.key === 'ArrowRight') show(i + 1);
  }, true);
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }

/* past seminars: a card opens its preview without jumping the page; Esc, the cross or the dark area close it */
try { (function () {
  var cards = document.querySelectorAll('[data-ps]'); if (!cards.length) return;
  var open = null, back = null;
  function close() { if (!open) return; open.classList.remove('on'); document.body.style.overflow = ''; open = null; if (back) back.focus(); }
  cards.forEach(function (c) {
    c.addEventListener('click', function (ev) {
      var p = document.getElementById(c.dataset.ps); if (!p) return;
      ev.preventDefault(); back = c; open = p; p.classList.add('on'); document.body.style.overflow = 'hidden';
      var x = p.querySelector('.psp-x'); if (x) x.focus();
    });
  });
  document.querySelectorAll('.psp').forEach(function (p) {
    p.addEventListener('click', function (ev) { if (ev.target === p || ev.target.closest('.psp-x')) { ev.preventDefault(); close(); } });
  });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && open) close(); });
})(); } catch (e) { if (window.console) console.error('CHIDAOBA: a script part failed', e); }
