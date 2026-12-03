/* Chalk mini-htmx: the few HTMX features the app uses (hx-get, hx-post, hx-target, hx-include, live search,
   HX-Refresh / HX-Redirect headers, htmx.ajax). Self-contained: no download, works offline. */
(function () {
  function token() { try { return JSON.parse(document.body.getAttribute('hx-headers'))['X-CSRFToken']; } catch (e) { return ''; } }
  async function send(method, url, target, body) {
    var r;
    try { r = await fetch(url, { method: method, body: body, credentials: 'same-origin', headers: { 'HX-Request': 'true', 'X-CSRFToken': token() } }); }
    catch (e) { return; }
    if (r.headers.get('HX-Refresh') === 'true') { location.reload(); return; }
    var go = r.headers.get('HX-Redirect'); if (go) { location.href = go; return; }
    if (r.redirected && /\/login\//.test(r.url)) { location.href = r.url; return; }
    var box = document.querySelector(target); if (box) box.innerHTML = await r.text();
  }
  document.addEventListener('click', function (e) {
    var el = e.target.closest('[hx-get]');
    if (!el || el.tagName === 'INPUT') return;
    e.preventDefault(); send('GET', el.getAttribute('hx-get'), el.getAttribute('hx-target') || '#drawer');
  });
  document.addEventListener('submit', function (e) {
    var f = e.target.closest('form[hx-post]'); if (!f || e.defaultPrevented) return;
    e.preventDefault(); send('POST', f.getAttribute('hx-post'), f.getAttribute('hx-target'), new FormData(f));
  });
  var timers = new WeakMap();
  document.addEventListener('input', function (e) {
    var el = e.target; if (!el.matches || !el.matches('input[hx-get][hx-trigger]')) return;
    clearTimeout(timers.get(el));
    timers.set(el, setTimeout(function () {
      var u = new URL(el.getAttribute('hx-get'), location.href); u.searchParams.set(el.name, el.value);
      var inc = el.getAttribute('hx-include');
      if (inc) document.querySelectorAll(inc).forEach(function (i) { u.searchParams.set(i.name, i.value); });
      send('GET', u.pathname + u.search, el.getAttribute('hx-target'));
    }, 200));
  });
  window.htmx = { ajax: function (m, url, target) { return send(m, url, target); } };
})();
