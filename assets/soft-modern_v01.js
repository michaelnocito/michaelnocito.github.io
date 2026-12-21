/* soft modern motion v01 (2026-12-21): the homepage's color picker, press sparkle, scroll reveal and desktop card tilt
   for the sub-pages. Load at the end of <body>. Nothing hides without this script; motion is off with reduced motion.
   Color picker: added to the element marked data-sm-top (pages that already have their own #palette keep theirs).
   It reads and writes the same choice as the homepage (localStorage candy.theme.v1: flavor, and mode once picked). */
(function () {
  var R = document.documentElement, K = 'candy.theme.v1';
  var rm = matchMedia('(prefers-reduced-motion: reduce)'), mq = matchMedia('(prefers-color-scheme: dark)');

  /* ---------- color picker ---------- */
  var host = document.querySelector('[data-sm-top]');
  if (host && !document.getElementById('palette')) {
    var F = [['aqua', 'Aqua', '#6fd3ee', '#1aa3c7'], ['tangerine', 'Tangerine', '#ffc27a', '#ff9a2e'], ['grape', 'Grape', '#c3a4ea', '#8b5cc4'], ['lime', 'Lime', '#b5e58a', '#7cc242'], ['strawberry', 'Strawberry', '#f7a0b3', '#e44a6c'], ['blueberry', 'Blueberry', '#94b8f5', '#3f7be0'], ['black', 'Black', '#5c5c66', '#2b2b31'], ['slate', 'Slate', '#a3b1bf', '#5f6f80'], ['matrix', 'Matrix', '#4dff88', '#00c853']];
    var PAL = '<svg aria-hidden="true" focusable="false" width="20" height="20" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" fill="currentColor"><path d="M200.77,53.89A103.27,103.27,0,0,0,128,24h-1.07A104,104,0,0,0,24,128c0,43,26.58,79.06,69.36,94.17A32,32,0,0,0,136,192a16,16,0,0,1,16-16h46.21a31.81,31.81,0,0,0,31.2-24.88,104.43,104.43,0,0,0,2.59-24A103.28,103.28,0,0,0,200.77,53.89Zm13,93.71A15.89,15.89,0,0,1,198.21,160H152a32,32,0,0,0-32,32,16,16,0,0,1-21.31,15.07C62.49,194.3,40,164,40,128a88,88,0,0,1,87.09-88h.9a88.35,88.35,0,0,1,88,87.25A88.86,88.86,0,0,1,213.81,147.6ZM140,76a12,12,0,1,1-12-12A12,12,0,0,1,140,76ZM96,100A12,12,0,1,1,84,88,12,12,0,0,1,96,100Zm0,56a12,12,0,1,1-12-12A12,12,0,0,1,96,156Zm88-56a12,12,0,1,1-12-12A12,12,0,0,1,184,100Z"/></svg>';
    var SUN = '<svg aria-hidden="true" focusable="false" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>';
    var MOON = '<svg aria-hidden="true" focusable="false" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/></svg>';
    var t = {}; try { t = JSON.parse(localStorage.getItem(K) || '{}') || {}; } catch (e) { t = {}; }
    var saved = t.mode === 'dark' || t.mode === 'light';
    var fl = F.some(function (f) { return f[0] === t.flavor; }) ? t.flavor : 'aqua';
    var mode = saved ? t.mode : (mq.matches ? 'dark' : 'light');
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'sm-pb'; b.id = 'sm-pb'; b.setAttribute('aria-label', 'Colors'); b.setAttribute('aria-expanded', 'false'); b.setAttribute('aria-controls', 'sm-palette'); b.innerHTML = PAL;
    var p = document.createElement('div');
    p.className = 'sm-palette'; p.id = 'sm-palette'; p.setAttribute('role', 'group'); p.setAttribute('aria-label', 'Colors and light mode'); p.hidden = true;
    var live = document.createElement('p'); live.className = 'sm-live'; live.setAttribute('aria-live', 'polite');
    live.style.cssText = 'position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;margin:-1px';
    host.appendChild(b); host.appendChild(p); document.body.appendChild(live);
    var save = function () { try { var o = { flavor: fl }; if (saved) o.mode = mode; localStorage.setItem(K, JSON.stringify(o)); } catch (e) {} };
    var paint = function () {
      R.dataset.flavor = fl; R.dataset.theme = mode;
      var f = F.filter(function (x) { return x[0] === fl; })[0];
      p.innerHTML = F.map(function (x) { return '<button type="button" class="sm-dot" data-f="' + x[0] + '" aria-label="' + x[1] + '" aria-pressed="' + (x[0] === fl) + '"><span style="background:linear-gradient(160deg,' + x[2] + ',' + x[3] + ')"></span></button>'; }).join('') +
        '<span class="sm-fname">' + f[1] + '</span><button type="button" class="sm-light" id="sm-light" aria-label="Dark mode" aria-pressed="' + (mode === 'dark') + '">' + (mode === 'dark' ? SUN : MOON) + '</button>';
    };
    b.addEventListener('click', function () { p.hidden = !p.hidden; b.setAttribute('aria-expanded', String(!p.hidden)); });
    p.addEventListener('click', function (e) {
      var x = e.target.closest('button'); if (!x) return;
      if (x.id === 'sm-light') { mode = mode === 'dark' ? 'light' : 'dark'; saved = true; save(); paint(); document.getElementById('sm-light').focus(); live.textContent = mode === 'dark' ? 'Dark mode' : 'Light mode'; }
      else if (x.dataset.f) { fl = x.dataset.f; save(); paint(); var d = p.querySelector('[data-f="' + fl + '"]'); if (d) d.focus(); live.textContent = d ? d.getAttribute('aria-label') : ''; }
    });
    if (mq.addEventListener) mq.addEventListener('change', function () { if (!saved) { mode = mq.matches ? 'dark' : 'light'; paint(); } });
    paint();
  }

  /* ---------- press sparkle: dots and little pixels fly out where a link or button is pressed ---------- */
  document.addEventListener('pointerdown', function (e) {
    if (rm.matches || e.button > 0) return;
    var t = e.target.closest && e.target.closest('a,button'); if (!t) return;
    var s = document.createElement('span'); s.className = 'burst'; s.setAttribute('aria-hidden', 'true');
    s.style.left = e.clientX + 'px'; s.style.top = e.clientY + 'px';
    var h = '';
    for (var i = 0; i < 10; i++) { var a = i / 10 * Math.PI * 2 + Math.random() * .5, r = 20 + Math.random() * 18; h += '<i class="' + (i % 3 ? '' : 'px') + '" style="--dx:' + (Math.cos(a) * r).toFixed(1) + 'px;--dy:' + (Math.sin(a) * r).toFixed(1) + 'px"></i>'; }
    s.innerHTML = h; document.body.appendChild(s); setTimeout(function () { s.remove(); }, 700);
  }, { passive: true });

  /* ---------- scroll reveal: only for blocks that start below the fold and have no reveal of their own ---------- */
  if (!rm.matches && 'IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
    var vh = innerHeight, n = 0;
    document.querySelectorAll('main .card,main .kpi,main .claim,main figure,main .callout,main .panel,main .find,main .post-card,main .vcard,main .check,main .directive,main .price-card,main section.card,main .bookline,main .table-scroll,main .scroller,main .gates').forEach(function (el) {
      if (el.classList.contains('rv') || el.closest('.reveal') || el.closest('.rv')) return;
      var r = el.getBoundingClientRect(); if (r.top <= vh * 0.9) return;
      el.classList.add('rv'); el.style.transitionDelay = (n++ % 3) * 70 + 'ms'; io.observe(el);
    });
  }

  /* ---------- tilt cards toward the pointer on desktop ---------- */
  if (!rm.matches && matchMedia('(hover:hover) and (min-width:1024px)').matches) {
    var sel = 'main article.card,main a.card,main .post-card,main .kpi,main .vcard';
    document.addEventListener('pointermove', function (e) {
      if (rm.matches) return;
      var c = e.target.closest && e.target.closest(sel);
      document.querySelectorAll('[data-sm-tilt]').forEach(function (x) { if (x !== c) { x.style.transform = ''; x.removeAttribute('data-sm-tilt'); } });
      if (!c) return;
      var r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      c.setAttribute('data-sm-tilt', '');
      c.style.transform = 'perspective(800px) rotateX(' + (-y * 4).toFixed(2) + 'deg) rotateY(' + (x * 5).toFixed(2) + 'deg) translateY(-2px)';
    }, { passive: true });
  }
})();
