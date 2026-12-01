// Portfólio v2 — relógio, tema, entradas, revelação no scroll, título deslizante,
// prévia que segue o cursor e transição que expande a imagem ao abrir um projeto.
(function () {
  var root = document.documentElement;
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var canHover = matchMedia('(hover: hover) and (pointer: fine)').matches;

  // ---------- relógio de São Paulo ----------
  var clock = document.querySelector('[data-clock]');
  function tick() {
    if (!clock) return;
    try {
      clock.textContent = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit', timeZone: 'America/Sao_Paulo' }).format(new Date());
    } catch (e) { clock.textContent = ''; }
  }
  tick(); setInterval(tick, 15000);

  // ---------- tema claro/escuro ----------
  function setTheme(t) {
    root.dataset.theme = t;
    try { localStorage.setItem('theme', t); } catch (e) {}
    document.querySelectorAll('[data-theme-set]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.dataset.themeSet === t);
    });
  }
  document.querySelectorAll('[data-theme-set]').forEach(function (b) {
    b.addEventListener('click', function () { setTheme(b.dataset.themeSet); });
  });
  setTheme(root.dataset.theme || 'light');

  // ---------- entrada do título ----------
  requestAnimationFrame(function () { requestAnimationFrame(function () { document.body.classList.add('is-in'); }); });

  // ---------- revelação no scroll ----------
  var rio = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); rio.unobserve(e.target); } });
  }, { rootMargin: '0px 0px -8% 0px' });
  document.querySelectorAll('[data-r]').forEach(function (el) { rio.observe(el); });

  // ---------- vídeos: só tocam quando visíveis ----------
  var vio = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      var v = e.target;
      if (e.isIntersecting) {
        if (!v.src && v.dataset.src) v.src = v.dataset.src;
        var p = v.play(); if (p && p.catch) p.catch(function () {});
      } else if (!v.paused) v.pause();
    });
  }, { rootMargin: '200px 0px' });
  document.querySelectorAll('video').forEach(function (v) { vio.observe(v); });

  // ---------- título do projeto desliza com a rolagem ----------
  var track = document.querySelector('[data-slide]');
  var ticking = false;
  function onScroll() {
    ticking = false;
    if (!track || reduce) return;
    var r = track.parentElement.getBoundingClientRect();
    var p = (innerHeight - r.top) / (innerHeight + r.height); // 0 → 1 enquanto passa pela tela
    track.style.transform = 'translate3d(' + (-p * 35) + '%,0,0)';
  }
  addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  // ---------- prévia que segue o cursor ----------
  var pv = document.querySelector('.pv');
  var rowsWithMedia = document.querySelectorAll('[data-media]');
  if (pv && canHover && rowsWithMedia.length) {
    var x = innerWidth / 2, y = innerHeight / 2, tx = x, ty = y, raf = null, current = null;
    var cache = {};
    function mediaEl(src, kind) {
      if (cache[src]) return cache[src];
      var el;
      if (kind === 'vid') {
        el = document.createElement('video');
        el.muted = true; el.loop = true; el.playsInline = true; el.preload = 'auto'; el.src = src;
      } else {
        el = document.createElement('img'); el.src = src; el.alt = '';
      }
      cache[src] = el;
      return el;
    }
    function loop() {
      x += (tx - x) * 0.16; y += (ty - y) * 0.16;
      pv.style.left = x + 'px'; pv.style.top = y + 'px';
      raf = Math.abs(tx - x) + Math.abs(ty - y) > 0.3 ? requestAnimationFrame(loop) : null;
    }
    addEventListener('mousemove', function (e) {
      tx = e.clientX; ty = e.clientY;
      if (!raf) raf = requestAnimationFrame(loop);
    }, { passive: true });
    rowsWithMedia.forEach(function (a) {
      a.addEventListener('mouseenter', function () {
        var el = mediaEl(a.dataset.media, a.dataset.kind);
        if (current !== el) {
          pv.replaceChildren(el); current = el;
          if (el.play) { var p = el.play(); if (p && p.catch) p.catch(function () {}); }
        }
        pv.classList.add('on');
        pv.style.transform = 'translate3d(-50%,-50%,0) scale(1)';
      });
      a.addEventListener('mouseleave', function () {
        pv.classList.remove('on');
        pv.style.transform = 'translate3d(-50%,-50%,0) scale(.6)';
      });
      // ao clicar, a prévia cresce até ocupar a tela e o projeto abre
      a.addEventListener('click', function (e) {
        if (reduce || e.metaKey || e.ctrlKey || e.shiftKey || !pv.classList.contains('on')) return;
        e.preventDefault();
        var r = pv.getBoundingClientRect();
        pv.classList.add('expand');
        pv.style.width = r.width + 'px'; pv.style.height = r.height + 'px';
        pv.style.transform = 'translate3d(-50%,-50%,0)';
        requestAnimationFrame(function () {
          pv.style.left = innerWidth / 2 + 'px'; pv.style.top = innerHeight / 2 + 'px';
          pv.style.width = innerWidth + 'px'; pv.style.height = innerHeight + 'px';
        });
        setTimeout(function () { location.href = a.href; }, 720);
      });
    });
    // ao voltar pelo botão do navegador, desfaz a expansão
    addEventListener('pageshow', function () {
      pv.classList.remove('expand', 'on');
      pv.style.width = pv.style.height = '';
    });
  }
})();
