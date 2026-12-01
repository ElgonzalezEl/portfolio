// Escala das pranchetas, vídeos sob demanda e animações (rolagem, entrada e hover).
(function () {
  var root = document.documentElement;
  var PHONE = 700;
  var s = 1;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------- escala ----------
  function layout() {
    var vw = root.clientWidth;
    var ox;
    if (vw <= PHONE) {
      s = vw / 320;
      ox = 0;
    } else {
      // Igual ao Readymag: moldura de 1224px ampliada até a tela ter 1440px,
      // com a área de conteúdo (1024px) centralizada.
      s = Math.min(vw, 1440) / 1224;
      ox = (vw - 1024 * s) / 2;
    }
    root.style.setProperty('--s', s);
    root.style.setProperty('--ox', ox + 'px');
    measure();
    onScroll();
  }

  // ---------- vídeos: só carregam/tocam quando aparecem na tela ----------
  var videos = document.querySelectorAll('video[data-src]');
  var vio = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      var v = e.target;
      if (e.isIntersecting) {
        if (!v.src) { v.src = v.dataset.src; }
        var p = v.play();
        if (p && p.catch) p.catch(function () {});
      } else if (!v.paused) {
        v.pause();
      }
    });
  }, { rootMargin: '300px 0px' });
  videos.forEach(function (v) { vio.observe(v); });

  // ---------- animações ----------
  var scrollEls = [];
  document.querySelectorAll('[data-anim]').forEach(function (el) {
    var anims = JSON.parse(el.dataset.anim);
    anims.forEach(function (a) {
      if (a.type === 'scroll' && (a.dx || a.dy || a.scale)) {
        scrollEls.push({ el: el, a: a, top: 0 });
      } else if (a.type === 'load' && el.dataset.marquee && !reduce) {
        // faixa contínua: anda um número inteiro de repetições do texto, sem "pulo" no loop
        var run = function () {
          var span = el.querySelector('p');
          var seg = span.scrollWidth / Number(el.dataset.marquee);
          var k = Math.max(1, Math.round(Math.abs(a.dx) / seg));
          var dur = (a.duration || 20) * 1000 * (seg * k) / Math.abs(a.dx || seg);
          el.getAnimations().forEach(function (an) { an.cancel(); });
          el.animate([{ translate: '0 0' }, { translate: (-seg * k) + 'px 0' }],
            { duration: dur, iterations: Infinity, easing: 'linear' });
        };
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(run); else run();
      } else if (a.type === 'load' && (a.dx || a.dy) && !reduce) {
        el.animate(
          [{ translate: '0 0' }, { translate: a.dx + 'px ' + a.dy + 'px' }],
          { duration: (a.duration || 1) * 1000, iterations: a.loop ? Infinity : 1, easing: 'linear', fill: 'forwards' }
        );
      } else if (a.type === 'hover') {
        var canHover = window.matchMedia('(hover: hover)').matches;
        if (a.opacity != null && a.fromOpacity != null && canHover) {
          el.style.transition = 'opacity .35s ease';
          el.style.opacity = a.fromOpacity / 100;
          el.addEventListener('mouseenter', function () { el.style.opacity = a.opacity / 100; });
          el.addEventListener('mouseleave', function () { el.style.opacity = a.fromOpacity / 100; });
        }
        if ((a.dx || a.dy) && canHover) {
          el.style.transition = (el.style.transition ? el.style.transition + ', ' : '') + 'translate .4s ease';
          el.addEventListener('mouseenter', function () { el.style.translate = a.dx + 'px ' + a.dy + 'px'; });
          el.addEventListener('mouseleave', function () { el.style.translate = '0 0'; });
        }
      }
    });
  });

  // posição de cada elemento no documento (sem a animação aplicada)
  function measure() {
    scrollEls.forEach(function (o) {
      var page = o.el.closest('.page');
      o.top = page.offsetTop + o.el.offsetTop * s;
    });
  }

  // Readymag: o movimento começa quando o elemento entra pela parte de baixo da tela
  // e avança proporcionalmente à rolagem (speed), até completar o deslocamento (dx, dy).
  var ticking = false;
  function onScroll() {
    ticking = false;
    if (reduce) return;
    var y = window.scrollY, vh = window.innerHeight;
    scrollEls.forEach(function (o) {
      var a = o.a;
      // elementos já visíveis ao abrir a página começam o movimento a partir do topo
      var start = Math.max(0, o.top - (a.start === 'top' ? 0 : a.start === 'center' ? vh / 2 : vh) + (a.offset || 0) * s);
      var d = Math.max(0, (y - start) / s) * (a.speed || 1);
      var len = Math.hypot(a.dx || 0, a.dy || 0) || 300;
      var t = Math.min(1, d / len);
      if (a.dx || a.dy) o.el.style.translate = (a.dx * t).toFixed(1) + 'px ' + (a.dy * t).toFixed(1) + 'px';
      if (a.scale) o.el.style.scale = 1 + (a.scale / 100 - 1) * t;
    });
  }
  window.addEventListener('scroll', function () {
    if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
  }, { passive: true });

  // ---------- menu hambúrguer ----------
  var btn = document.querySelector('.menu-btn');
  var menu = document.getElementById('menu');
  function setMenu(open) {
    if (open) {
      menu.hidden = false;
      requestAnimationFrame(function () { menu.classList.add('is-open'); });
    } else {
      menu.classList.remove('is-open');
      setTimeout(function () { if (!menu.classList.contains('is-open')) menu.hidden = true; }, reduce ? 0 : 350);
    }
    document.body.classList.toggle('menu-open', open);
    btn.setAttribute('aria-expanded', open);
    btn.setAttribute('aria-label', open ? 'Fechar menu' : 'Abrir menu');
    if (open) { var first = menu.querySelector('a'); if (first) first.focus({ preventScroll: true }); }
  }
  if (btn && menu) {
    btn.addEventListener('click', function () { setMenu(btn.getAttribute('aria-expanded') !== 'true'); });
    menu.addEventListener('click', function (e) { if (e.target.closest('a[href^="#"]')) setMenu(false); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && btn.getAttribute('aria-expanded') === 'true') { setMenu(false); btn.focus(); }
    });
  }

  window.addEventListener('resize', layout);
  window.addEventListener('load', function () { measure(); onScroll(); });
  layout();
})();
