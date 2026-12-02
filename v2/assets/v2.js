// Portfólio v2 — relógio, entradas, linhas do título que deslizam com a rolagem, trilha de fotos
// analógicas, revelação no scroll, título do projeto deslizante, texto que se preenche (Sobre),
// prévia que segue o cursor e transição suave entre as páginas.
(function () {
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var canHover = matchMedia('(hover: hover) and (pointer: fine)').matches;

  // ---------- páginas de projeto: diagramação original escalada (igual ao site atual) ----------
  var rm = document.querySelector('.rm');
  var rmEls = [];
  function rmLayout() {
    if (!rm) return;
    var vw = document.documentElement.clientWidth, s, ox;
    if (vw <= 700) { s = vw / 320; ox = 0; } else { s = Math.min(vw, 1440) / 1224; ox = (vw - 1024 * s) / 2; }
    rm.style.setProperty('--s', s); rm.style.setProperty('--ox', ox + 'px');
    rm.dataset.s = s;
    rmEls.forEach(function (o) { o.top = o.el.closest('.canvas').getBoundingClientRect().top + scrollY + o.el.offsetTop * s; });
  }
  // no celular valem as animações feitas para o celular no Readymag (data-anim-p); no computador, as do computador
  var rmPhone = null;
  function rmBind() {
    var phone = document.documentElement.clientWidth <= 700;
    if (phone === rmPhone) return;
    rmPhone = phone; rmEls = [];
    rm.querySelectorAll('[data-anim],[data-anim-p]').forEach(function (el) {
      el.style.translate = ''; el.style.scale = '';
      var src = phone && el.dataset.animP != null ? el.dataset.animP : el.dataset.anim;
      if (!src) return;
      JSON.parse(src).forEach(function (a) {
        if (a.type === 'scroll' && (a.dx || a.dy || a.scale)) rmEls.push({ el: el, a: a, top: 0 });
        else if (a.type === 'hover' && a.opacity != null && a.fromOpacity != null && canHover && !el.dataset.hov) {
          el.dataset.hov = '1';
          el.style.transition = 'opacity .35s ease'; el.style.opacity = a.fromOpacity / 100;
          el.addEventListener('mouseenter', function () { el.style.opacity = a.opacity / 100; });
          el.addEventListener('mouseleave', function () { el.style.opacity = a.fromOpacity / 100; });
        }
      });
    });
  }
  if (rm) {
    rmBind(); rmLayout();
    addEventListener('resize', function () { rmBind(); rmLayout(); });
    addEventListener('load', rmLayout);
  }
  function rmScroll() {
    if (!rmEls.length || reduce) return;
    var y = scrollY, vh = innerHeight, s = Number(rm.dataset.s) || 1;
    rmEls.forEach(function (o) {
      var a = o.a;
      var start = Math.max(0, o.top - vh + (a.offset || 0) * s);
      var d = Math.max(0, (y - start) / s) * (a.speed || 1);
      var len = Math.hypot(a.dx || 0, a.dy || 0) || 300;
      var t = Math.min(1, d / len);
      if (rmPhone) t = t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; // ease-both, como no Readymag
      if (a.dx || a.dy) o.el.style.translate = (a.dx * t).toFixed(1) + 'px ' + (a.dy * t).toFixed(1) + 'px';
      if (a.scale) o.el.style.scale = 1 + (a.scale / 100 - 1) * t;
    });
  }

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
  // Off: as peças saem de trás da palavra conforme a rolagem
  var burst = document.querySelector('[data-burst]');
  var bursts = burst ? burst.querySelectorAll('.ob') : [];
  var word = burst ? burst.querySelector('.offx-word') : null;
  var loose = document.querySelectorAll('.ol[data-speed]');
  var linesReady = false;
  setTimeout(function () { linesReady = true; lines.forEach(function (l) { l.classList.add('moving'); }); onScroll(); }, 1500);

  var ticking = false;
  function onScroll() {
    ticking = false;
    rmScroll();
    if (reduce) return;
    var y = scrollY, vh = innerHeight;
    // título da home: linhas se afastam em direções opostas
    if (linesReady) {
      lines.forEach(function (l, i) {
        var dir = i % 2 === 0 ? -1 : 1;
        l.style.setProperty('--sx', (dir * y * 0.18).toFixed(1) + 'px');
      });
    }
    if (burst) {
      var br = burst.getBoundingClientRect();
      var prog = Math.min(1, Math.max(0, -br.top / (br.height - vh)));
      bursts.forEach(function (el, i) {
        var t = Math.min(1, Math.max(0, (prog - i * 0.045) / 0.55));
        t = 1 - Math.pow(1 - t, 3);
        el.style.setProperty('--t', t.toFixed(4));
        el.style.setProperty('--o', Math.min(1, t * 4).toFixed(3));
      });
      if (word) word.style.setProperty('--ws', (1 - prog * 0.18).toFixed(4));
    }
    if (loose.length) {
      loose.forEach(function (el) {
        var r = el.getBoundingClientRect();
        var off = (r.top + r.height / 2 - vh / 2) * Number(el.dataset.speed);
        el.style.setProperty('--py', (-off).toFixed(1) + 'px');
        if (el.classList.contains('in')) el.style.transform = 'translateY(' + (-off).toFixed(1) + 'px)';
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
    });
  }

  // ---------- clique simples e suave: a página some e a próxima aparece ----------
  document.querySelectorAll('a[href$=".html"]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      if (reduce || e.metaKey || e.ctrlKey || e.shiftKey || a.target === '_blank') return;
      e.preventDefault();
      if (pv) { pv.classList.remove('on'); pv.style.opacity = '0'; }
      document.body.classList.add('leaving');
      setTimeout(function () { location.href = a.href; }, 320);
    });
  });
  addEventListener('pageshow', function (ev) {
    document.body.classList.remove('leaving');
    if (pv) pv.style.opacity = '';
  });
  // celular: cabeçalho some ao rolar para baixo e volta ao rolar para cima (deixa as imagens à vista)
  var hd = document.querySelector('.hd'), lastY = scrollY;
  if (hd) addEventListener('scroll', function () {
    var y = scrollY;
    if (innerWidth <= 700 && y > 120 && y > lastY + 4) hd.classList.add('hd-hide');
    else if (y < lastY - 4 || y <= 120) hd.classList.remove('hd-hide');
    lastY = y;
  }, { passive: true });
})();
