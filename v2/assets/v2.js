// Portfólio v2 — relógio, entradas, linhas do título que deslizam com a rolagem, trilha de fotos
// analógicas, revelação no scroll, título do projeto deslizante, texto que se preenche (Sobre),
// prévia que segue o cursor e transição que expande a imagem ao abrir um projeto.
(function () {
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

  // ---------- entrada ----------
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

  // ---------- efeitos ligados à rolagem ----------
  var lines = document.querySelectorAll('.ht .ln');
  // nome do projeto: ajusta o tamanho para caber inteiro na largura, sem cortar
  var fitEl = document.querySelector('[data-fit]');
  function fit() {
    if (!fitEl) return;
    fitEl.style.fontSize = '100px';
    var avail = fitEl.parentElement.clientWidth - parseFloat(getComputedStyle(fitEl.parentElement).paddingLeft) * 2;
    fitEl.style.fontSize = Math.min(100 * avail / fitEl.scrollWidth, innerHeight * 0.42) + 'px';
  }
  fit(); addEventListener('resize', fit);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
  var photo = document.querySelector('[data-parallax]');
  var fill = document.querySelector('[data-fill]');
  var fillWords = fill ? fill.querySelectorAll('span') : [];
  var linesReady = false;
  setTimeout(function () { linesReady = true; lines.forEach(function (l) { l.classList.add('moving'); }); onScroll(); }, 1500);

  var ticking = false;
  function onScroll() {
    ticking = false;
    if (reduce) return;
    var y = scrollY, vh = innerHeight;
    // título da home: linhas se afastam em direções opostas
    if (linesReady) {
      lines.forEach(function (l, i) {
        var dir = i % 2 === 0 ? -1 : 1;
        l.style.setProperty('--sx', (dir * y * 0.18).toFixed(1) + 'px');
      });
    }
    // foto do Sobre: leve parallax
    if (photo) {
      photo.style.transform = 'scale(1.12) translate3d(0,' + (y * 0.06).toFixed(1) + 'px,0)';
    }
    // texto do Sobre: palavras escurecem conforme a leitura
    if (fill) {
      var r = fill.getBoundingClientRect();
      var p = Math.min(1, Math.max(0, (vh * 0.8 - r.top) / (r.height + vh * 0.3)));
      var n = Math.round(p * fillWords.length);
      fillWords.forEach(function (w, i) { w.classList.toggle('on', i < n); });
    }
  }
  addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  addEventListener('resize', onScroll);
  onScroll();

  // ---------- trilha de fotos analógicas na home ----------
  var hero = document.querySelector('[data-trail]');
  if (hero && !reduce) {
    var photos = JSON.parse(hero.dataset.trail);
    var idx = 0, lastX = -999, lastY = -999;
    photos.forEach(function (src) { var i = new Image(); i.src = src; }); // pré-carrega
    function spawn(x, y) {
      var f = document.createElement('figure');
      f.className = 'trail';
      f.style.left = x + 'px'; f.style.top = y + 'px';
      f.style.setProperty('--r', (Math.random() * 14 - 7).toFixed(1) + 'deg');
      var im = document.createElement('img'); im.src = photos[idx++ % photos.length]; im.alt = '';
      f.appendChild(im); hero.appendChild(f);
      setTimeout(function () { f.remove(); }, 1700);
    }
    if (canHover) {
      hero.addEventListener('mousemove', function (e) {
        var r = hero.getBoundingClientRect();
        var x = e.clientX - r.left, y = e.clientY - r.top;
        if (Math.hypot(x - lastX, y - lastY) > 110) { spawn(x, y); lastX = x; lastY = y; }
      });
    } else {
      // celular: as fotos aparecem sozinhas e também ao tocar
      var auto = setInterval(function () {
        if (scrollY > innerHeight) return;
        var r = hero.getBoundingClientRect();
        spawn(r.width * (0.2 + Math.random() * 0.6), r.height * (0.2 + Math.random() * 0.45));
      }, 1100);
      hero.addEventListener('click', function (e) {
        var r = hero.getBoundingClientRect(); spawn(e.clientX - r.left, e.clientY - r.top);
      });
    }
  }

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
      } else { el = document.createElement('img'); el.src = src; el.alt = ''; }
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
    addEventListener('pageshow', function () {
      pv.classList.remove('expand', 'on');
      pv.style.width = pv.style.height = '';
    });
  }
})();
