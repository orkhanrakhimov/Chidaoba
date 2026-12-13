/* CHIDAOBA: bot check for the public forms.
   Every form send carries how long the page has been open. When the database finds a send suspicious
   (too fast, or many sends from one connection), it answers "verify_human": we show an "are you a robot?"
   check (Cloudflare Turnstile) and send again with its token. Normal visitors never see it. */
(function () {
  var FORMS = /\/rest\/v1\/rpc\/(register_for_camp|camp_interest|subscribe|send_message)$/;
  var C = window.CHD_CONFIG || {}, orig = window.fetch;
  if (!orig) return;
  var t0 = Date.now();

  function addFields(body, extra) {
    try { var j = JSON.parse(body); var p = j.p || j; p.elapsed = Date.now() - t0; for (var k in extra) p[k] = extra[k]; return JSON.stringify(j); } catch (e) { return body; }
  }
  var box = null;
  function ui() {
    if (box) return box;
    box = document.createElement('div'); box.className = 'hv'; box.hidden = true; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-labelledby', 'hv-t');
    box.innerHTML = '<div class="hv-box"><h3 id="hv-t">Quick check</h3><p class="hv-p">Please confirm you are not a robot. Then we send your form.</p><div class="hv-w"></div><button type="button" class="hv-x">Cancel</button></div>';
    document.body.appendChild(box); return box;
  }
  function note(text) {
    var b = ui(); b.querySelector('#hv-t').textContent = 'Please wait a moment';
    b.querySelector('.hv-p').textContent = text; b.querySelector('.hv-w').innerHTML = ''; b.querySelector('.hv-x').textContent = 'OK';
    b.hidden = false; b.querySelector('.hv-x').onclick = function () { b.hidden = true; }; b.querySelector('.hv-x').focus();
  }
  var ts = null;
  function loadTs() {
    if (ts) return ts;
    ts = new Promise(function (ok, no) {
      window.__chdTs = function () { ok(window.turnstile); };
      var s = document.createElement('script'); s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=__chdTs'; s.async = true;
      s.onerror = function () { ts = null; no(new Error('ts')); }; document.head.appendChild(s);
    });
    return ts;
  }
  function ask() {
    return new Promise(function (ok, no) {
      if (!C.TURNSTILE_SITE_KEY) return no(new Error('nokey'));
      var b = ui(); b.querySelector('#hv-t').textContent = 'Quick check';
      b.querySelector('.hv-p').textContent = 'Please confirm you are not a robot. Then we send your form.';
      var w = b.querySelector('.hv-w'); w.innerHTML = ''; var x = b.querySelector('.hv-x'); x.textContent = 'Cancel';
      b.hidden = false;
      x.onclick = function () { b.hidden = true; no(new Error('cancel')); };
      loadTs().then(function (T) {
        T.render(w, { sitekey: C.TURNSTILE_SITE_KEY, callback: function (tok) { b.hidden = true; ok(tok); }, 'error-callback': function () { b.hidden = true; no(new Error('ts')); } });
      }, function () { b.hidden = true; no(new Error('ts')); });
    });
  }
  window.fetch = function (url, opt) {
    var u = typeof url === 'string' ? url : (url && url.url) || '';
    if (!FORMS.test(u) || !opt || typeof opt.body !== 'string') return orig.apply(this, arguments);
    var send = function (extra) { var o = Object.assign({}, opt, { body: addFields(opt.body, extra || {}) }); return orig.call(window, url, o); };
    return send().then(function (r) {
      if (r.ok) return r;
      return r.clone().text().then(function (t) {
        if (/verify_human/.test(t)) return ask().then(function (tok) { return send({ captcha: tok }); }, function () { return r; });
        if (/too_many_attempts/.test(t)) note('Too many forms were sent from this connection. Please wait a few minutes and try again, or write to us on WhatsApp.');
        return r;
      });
    });
  };
})();
