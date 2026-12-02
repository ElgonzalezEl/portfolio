#!/usr/bin/env python3
"""Layout novo (v2): site em páginas separadas, gerado a partir dos dados do Readymag.

Uso:  python3 tools/build_v2.py
Gera: v2/index.html, v2/<projeto>.html, v2/sobre.html, v2/off.html
      (os arquivos de v2/assets/ são escritos à mão; as mídias vêm de site-media/)
"""
import html
import json
import os
import subprocess
import sys
from functools import lru_cache

sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (reaproveita o mapa de mídias otimizadas)

ROOT = build.ROOT
OUT = os.path.join(ROOT, 'v2')
DATA = os.path.join(ROOT, 'readymag-backup', 'data')

EMAIL = 'brunoelgonzalez@gmail.com'
LINKEDIN = 'https://www.linkedin.com/in/el-bruno-gonzalez'
WHATSAPP = 'https://wa.me/5511971295115'
YEAR = 2026

# (arquivo de dados, endereço da página, nome, títulos dos capítulos quando há mais de um)
PROJECTS = [
    ('02-jack', 'jack-daniels', "Jack Daniel's", []),
    ('03-breton', 'breton-casa', 'Breton Casa', []),
    ('04-beyoung', 'beyoung', 'Beyoung', ['Hydra', 'Lash Care Duo']),
    ('05-loccitanebresil', 'loccitane-au-bresil', "L'Occitane au Brésil", ['Brésil', 'Programa de fidelidade']),
    ('06-botteh', 'botteh', 'Botteh', []),
    ('07-doterra', 'doterra', 'dōTERRA', []),
    ('08-basico', 'basico', 'basico.com', ['Jeans', 'Botânico', '#telaembranco']),
]

# prévias escolhidas à mão (vídeos mais limpos)
HERO_PICK = {
    'basico': {'kind': 'vid', 'src': 'site-media/extra/basico-hover.mp4',
               'poster': 'site-media/extra/basico-hover.webp'},
    'beyoung': {'kind': 'vid', 'src': 'site-media/extra/beyoung-hover.mp4',
                'poster': 'site-media/extra/beyoung-hover.webp'},
}

TAG_PT = {
    'ART DIRECTION': 'Direção de arte', 'KEY VISUAL': 'Key visual', 'OOH': 'OOH', 'CAMPAIGN': 'Campanha',
    'PRODUCT LAUNCH': 'Lançamento', 'SOCIAL CONTENT': 'Social', 'BRANDING': 'Branding',
    'DIGITAL EXPERIENCE': 'Experiência digital', 'E-COMMERCE': 'E-commerce', 'PHOTOGRAPHY': 'Fotografia',
    'DIGITAL CAMPAIGN': 'Campanha digital', 'BEAUTY': 'Beleza', 'SOCIAL MEDIA': 'Social',
    'DIGITAL DESIGN': 'Design digital', 'VISUAL IDENTITY': 'Identidade visual', 'CONCEPT': 'Conceito',
    'LANDING PAGE': 'Landing page',
}


def esc(s):
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- mídias

@lru_cache(None)
def dims(path):
    full = os.path.join(ROOT, path)
    if path.endswith('.mp4'):
        r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                            'stream=width,height', '-of', 'csv=p=0', full], capture_output=True, text=True)
        w, h = r.stdout.strip().split(',')[:2]
    else:
        r = subprocess.run(['identify', '-format', '%w %h\n', full + '[0]'], capture_output=True, text=True)
        w, h = r.stdout.split()[:2]
    return int(w), int(h)


@lru_cache(None)
def img_kind(path):
    """'' = foto normal; 'cut' = recorte com fundo transparente; 'dark' = recorte claro (logo branco),
    que precisa de fundo escuro para aparecer; 'skip' = degradê decorativo sem conteúdo."""
    if path.endswith(('.mp4', '.gif')):
        return ''
    full = os.path.join(ROOT, path)
    r = subprocess.run(['convert', full, '-alpha', 'extract', '-format', '%[fx:mean]', 'info:'],
                       capture_output=True, text=True)
    alpha = float(r.stdout or 1)
    r = subprocess.run(['convert', full, '-background', 'black', '-alpha', 'remove', '-colorspace', 'gray',
                        '-format', '%[fx:mean] %[fx:standard_deviation]', 'info:'], capture_output=True, text=True)
    mean, sd = (float(x) for x in (r.stdout.split() or [0, 1]))
    if sd < 0.05:
        return 'skip'
    if alpha < 0.95:
        return 'dark' if mean / max(alpha, 0.01) > 0.62 else 'cut'
    return ''


def media_item(w):
    if w['type'] == 'video' and w.get('file_meta'):
        src = build.media(build.VID + w['file_meta']['url'])
        poster = build.media(build.VID + (w.get('thumbnail_url') or ''))
        return {'kind': 'vid', 'src': src, 'poster': poster}
    if w['type'] == 'picture' and 'picture' in w:
        src = build.media(w['picture']['url'])
        if src:
            return {'kind': 'img', 'src': src}
    if w['type'] == 'video' and w.get('provider_name') != 'File':
        url = w.get('url', '')
        vid = url.split('v=')[1].split('&')[0] if 'v=' in url else ''
        cover = f'site-media/05-loccitanebresil/img/youtube-{vid}.webp'
        if vid and os.path.exists(os.path.join(ROOT, cover)):
            return {'kind': 'yt', 'src': cover, 'href': f'https://www.youtube.com/watch?v={vid}'}
    return None


def figure(m, cls='', sizes='', eager=False):
    w, h = dims(m['src'])
    ratio = f'{w} / {h}'
    load = '' if eager else ' loading="lazy"'
    if m['kind'] == 'vid':
        poster = f' poster="{esc(m["poster"])}"' if m.get('poster') else ''
        inner = (f'<video muted loop playsinline preload="none" data-src="{esc(m["src"])}"{poster}></video>')
    elif m['kind'] == 'yt':
        inner = (f'<a class="yt" href="{esc(m["href"])}" target="_blank" rel="noopener">'
                 f'<img src="{esc(m["src"])}" alt=""{load} decoding="async"><span>Assistir no YouTube ↗</span></a>')
    else:
        inner = f'<img src="{esc(m["src"])}" alt=""{load} decoding="async">'
    cls = (cls + ' ' + m.get('cls', '')).strip()
    return f'<figure class="m {cls}" style="aspect-ratio:{ratio}" data-r>{inner}</figure>'


# ---------------------------------------------------------------- conteúdo dos projetos

def block_text(w):
    return [b['text'].replace('‍', '').strip() for b in w.get('blocks', [])]


def load_project(key, titles):
    ws = [w for w in json.load(open(os.path.join(DATA, key + '.json'))) if w.get('hidden') is not True]
    texts = sorted([w for w in ws if w['type'] == 'text'], key=lambda w: w.get('y', 0))
    tag_ws = [w for w in texts if '•' in ' '.join(block_text(w))]
    chapters = []
    used = set()
    for tw in tag_ws:
        # descrição = texto mais próximo acima das tags
        cands = [w for w in texts if w is not tw and w.get('y', 0) < tw['y'] and tw['y'] - w.get('y', 0) < 400
                 and id(w) not in used and len(' '.join(block_text(w))) > 60]
        desc_w = max(cands, key=lambda w: w['y']) if cands else None
        used.update({id(tw)} | ({id(desc_w)} if desc_w else set()))
        paras, credits = [], []
        lines = [ln.strip() for t in (block_text(desc_w) if desc_w else []) for ln in t.split('\n')]
        for t in lines:
            if not t:
                continue
            if ':' in t and len(t) < 40:
                k, v = t.split(':', 1)
                credits.append((k.strip(), v.strip()))
            else:
                paras.append(t)
        # junta linhas quebradas no meio da frase (quebras manuais do Readymag)
        joined = []
        for t in paras:
            if joined and not joined[-1].rstrip().endswith(('.', '!', '?', ':')):
                joined[-1] = joined[-1].rstrip() + ' ' + t
            else:
                joined.append(t)
        paras = joined
        tags = [TAG_PT.get(t.strip().upper(), t.strip().title()) for t in ' '.join(block_text(tw)).split('•') if t.strip()]
        tags = list(dict.fromkeys(tags))
        start = (desc_w or tw)['y']
        chapters.append({'start': start, 'paras': paras, 'credits': credits, 'tags': tags})
    chapters.sort(key=lambda c: c['start'])
    for i, c in enumerate(chapters):
        c['title'] = titles[i] if i < len(titles) else ''
        c['lo'] = -1e9 if i == 0 else c['start'] - 250
        c['hi'] = chapters[i + 1]['start'] - 250 if i + 1 < len(chapters) else 1e9
        c['items'] = []
    # demais textos viram legendas no meio das imagens
    captions = [w for w in texts if id(w) not in used]
    seen = set()
    flow = []
    for w in ws:
        if w['type'] in ('picture', 'video'):
            m = media_item(w)
            if not m or m['src'] in seen:
                continue
            if m['kind'] == 'img':
                k = img_kind(m['src'])
                if k == 'skip':
                    continue
                m['cls'] = k
            seen.add(m['src'])
            flow.append((w.get('y', 0), w.get('x', 0), m))
    for w in captions:
        t = ''
        for x in (ln.strip() for b in block_text(w) for ln in b.split('\n')):
            if not x:
                continue
            t = (t + (' ' if t and not t.endswith(('.', '!', '?', ':')) else '\n') + x) if t else x
        if t:
            flow.append((w.get('y', 0), w.get('x', 0), {'kind': 'text', 'text': t}))
    for y, x, m in sorted(flow, key=lambda f: (f[0], f[1])):
        for c in chapters:
            if c['lo'] <= y < c['hi']:
                c['items'].append(m)
                break
    return chapters


def rows(items):
    """Distribui as mídias num grid editorial de 12 colunas, alternando composições."""
    out, i, n = [], 0, 0
    while i < len(items):
        m = items[i]
        if m['kind'] == 'text':
            side = 'r' if n % 2 == 0 else 'l'
            paras = ''.join(f'<p>{esc(p)}</p>' for p in m['text'].split('\n'))
            out.append(f'<div class="row row-text {side}" data-r>{paras}</div>')
            i += 1
            n += 1
            continue
        w, h = dims(m['src'])
        land = w / h > 1.15
        nxt = [x for x in items[i:i + 3] if x['kind'] != 'text']
        if land:
            pair = items[i + 1] if i + 1 < len(items) and items[i + 1]['kind'] != 'text' else None
            if pair and dims(pair['src'])[0] / dims(pair['src'])[1] > 1.15 and n % 3 == 1:
                out.append(f'<div class="row row-2l">{figure(m)}{figure(pair)}</div>')
                i += 2
            else:
                out.append(f'<div class="row row-1 {"a" if n % 2 == 0 else "b"}">{figure(m)}</div>')
                i += 1
        else:
            run = []
            while i < len(items) and len(run) < 3 and items[i]['kind'] != 'text':
                ww, hh = dims(items[i]['src'])
                if ww / hh > 1.15:
                    break
                run.append(items[i])
                i += 1
            cls = {1: 'row-p1', 2: 'row-p2', 3: 'row-p3'}[len(run)]
            out.append(f'<div class="row {cls} {"a" if n % 2 == 0 else "b"}">{"".join(figure(x) for x in run)}</div>')
        n += 1
    return '\n'.join(out)


def first_video(chapters):
    for c in chapters:
        for m in c['items']:
            if m['kind'] == 'vid':
                return m
    for c in chapters:
        for m in c['items']:
            if m['kind'] == 'img':
                return m
    return None


# ---------------------------------------------------------------- moldura das páginas

def asset_v(name):
    """Versão do arquivo (hash do conteúdo) para o navegador nunca usar um estilo antigo em cache."""
    import hashlib
    return hashlib.md5(open(os.path.join(OUT, 'assets', name), 'rb').read()).hexdigest()[:8]


def page(title, body, desc='', cls='', current='', path=''):
    def nav(href, label, key):
        cur = ' aria-current="page"' if key == current else ''
        return f'<a href="{href}"{cur}>{label}</a>'
    return f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="https://www.elgonzalez.me/{path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Bruno Gonzalez">
<meta property="og:locale" content="pt_BR">
<meta property="og:url" content="https://www.elgonzalez.me/{path}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="https://www.elgonzalez.me/assets/share.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Bruno Gonzalez, Brand Designer e Diretor de Arte">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="https://www.elgonzalez.me/assets/share.jpg">
<link rel="icon" type="image/png" sizes="64x64" href="assets/favicon.png">
<link rel="icon" type="image/png" sizes="512x512" href="assets/icon-512.png">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<meta name="theme-color" content="#ffffff">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:ital,wght@0,300;0,400;0,500;0,600;1,400&family=Hanken+Grotesk:wght@300;400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/v2.css?v={asset_v('v2.css')}">
</head>
<body class="{cls}">
<header class="hd">
  <a class="hd-c hd-name" href="index.html"><span class="lbl">Bruno Gonzalez</span><span>Brand Designer &amp; Diretor de Arte</span></a>
  <nav class="hd-c hd-nav" aria-label="Navegação"><span class="lbl">Navegação</span><span>{nav('index.html#work', 'Work', 'work')}, {nav('sobre.html', 'Sobre', 'sobre')}, {nav('off.html', 'Off', 'off')}</span></nav>
  <a class="hd-c hd-mail" href="mailto:{EMAIL}"><span class="lbl">Contato</span><span>{EMAIL}</span></a>
</header>
<main>
{body}
</main>
<footer class="ft">
  <div class="ft-row">
    <a href="mailto:{EMAIL}">{EMAIL}</a>
    <a href="{LINKEDIN}" target="_blank" rel="noopener">LinkedIn ↗</a>
    <a href="{WHATSAPP}" target="_blank" rel="noopener">WhatsApp ↗</a>
    <span>© {YEAR} Bruno Gonzalez</span>
  </div>
</footer>
<div class="pv" aria-hidden="true"></div>
<script src="assets/v2.js?v={asset_v('v2.js')}" defer></script>
</body>
</html>
'''


def words(text):
    """Cada palavra num <span> para a animação de entrada do título."""
    return ' '.join(f'<span class="w"><span>{esc(t)}</span></span>' for t in text.split())


ANALOG = [  # fotografias analógicas (vinham da colagem do Sobre e do GIF da home)
    'image-13007d3d-b844-45d3-b052-7124f000133a', 'image-24217b37-e62c-42c5-ad94-f4a4b42ddd02',
    'image-727fc5af-4df8-457b-a12c-f45f97737304', 'image-735c5132-ed9f-469d-b1b4-084b27709e76',
    'image-b70ee22f-c508-4be7-a3aa-b5ec63e52545', 'image-2a29dc0f-4423-412c-ad13-1451b355f520',
    'image-ddfa3b54-4eae-4875-8e50-6c42dedbcfd7', 'image-906f0b93-981a-4d2f-b936-30e4aca354f3',
    'image-5e8c8c7c-bde5-41f1-8d7b-3d5bb1dee095', 'image-e13cd4df-3d71-48d0-a53a-dfa05685344c',
    'image-62267ff6-f68f-4a5e-b222-585de7f89ce3',
]
SOBRE_ROW = {'slug': 'sobre', 'name': 'Sobre', 'tags': ['Bio', 'Contato'],
             'hero': {'kind': 'img', 'src': 'site-media/extra/bruno.webp'}}
OFF_ROW = {'slug': 'off', 'name': 'Off', 'tags': ['Experimentos', 'IA'],
           'hero': {'kind': 'vid', 'src': 'site-media/10-off/video/FPaukxGakPevQXI8od9Rw.mp4',
                    'poster': 'site-media/10-off/poster/FPaukxGakPevQXI8od9Rw.webp'}}


def build_home(projects):
    swap = {'image-13007d3d': 'site-media/extra/montanha.webp', 'image-735c5132': 'site-media/extra/feira.webp',
            'image-2a29dc0f': 'site-media/extra/tunel-paulista.webp', 'image-5e8c8c7c': 'site-media/extra/masp.webp'}
    photos = [swap.get(n[:14], f'site-media/09-sobre/img/{n}.webp') for n in ANALOG]
    hero = '''<h1 class="ht" aria-label="Brand designer e diretor de arte.">
    <span class="ln l1" aria-hidden="true">Brand designer</span>
    <span class="ln l2" aria-hidden="true">e diretor</span>
    <span class="ln l3" aria-hidden="true">de arte.</span>
  </h1>'''
    rows_html = []
    for i, p in enumerate(projects + [OFF_ROW, SOBRE_ROW]):
        m = p['hero']
        data = (f' data-media="{esc(m["src"])}" data-kind="{m["kind"]}"' if m else '') + f' data-name="{esc(p["name"])}"'
        thumb = ''
        if m:
            thumb = (f'<span class="thumb"><video muted loop playsinline preload="none" data-src="{esc(m["src"])}"'
                     + (f' poster="{esc(m["poster"])}"' if m.get('poster') else '') + '></video></span>'
                     if m['kind'] == 'vid' else f'<span class="thumb"><img src="{esc(m["src"])}" alt="" loading="lazy"></span>')
        rows_html.append(
            f'<li data-r><a class="row" href="{p["slug"]}.html"{data}>'
            f'<span class="n">{i + 1:02d}</span><span class="nm">{esc(p["name"])}</span>'
            f'<span class="sc">{esc(", ".join(p["tags"][:3]))}</span>{thumb}</a></li>')
    body = f'''<section class="hero" data-trail='{esc(json.dumps(photos))}'>
  {hero}
  <div class="hero-foot">
    <p class="hero-s">14 anos criando marcas, campanhas e experiências digitais para moda, beleza, tecnologia e varejo.</p>
    <a class="hero-down" href="#work">Projetos ↓</a>
  </div>
</section>
<section class="work" id="work">
  <div class="work-head" data-r><h2 class="big">Work</h2><span class="count">({len(projects) + 1:02d})</span></div>
  <div class="th"><span>Nº</span><span>Projeto</span><span>Escopo</span></div>
  <ul class="list">
    {chr(10).join(rows_html)}
  </ul>
</section>'''
    desc = ('Brand designer e diretor de arte. 14 anos criando marcas, campanhas e experiências digitais '
            'para moda, beleza, tecnologia e varejo.')
    return page('Bruno Gonzalez — Brand Designer & Diretor de Arte', body, desc, 'home', 'work', '')


MONO_DROP = {'image-ab53ec6f-37d5-4cc5-88e1-c5fcc756ce48'}  # degradê roxo decorativo da Jack Daniel's


def lum(hexc):
    h = (hexc or '000000')[:6]
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@lru_cache(None)
def pic_stats(path):
    r = subprocess.run(['convert', os.path.join(ROOT, path), '-alpha', 'extract', '-format', '%[fx:mean]', 'info:'],
                       capture_output=True, text=True)
    alpha = float(r.stdout or 1)
    r = subprocess.run(['convert', os.path.join(ROOT, path), '-background', 'black', '-alpha', 'remove', '-resize', '64x64!',
                        '-format', '%[fx:standard_deviation]', 'info:'], capture_output=True, text=True)
    return alpha, float(r.stdout or 1)


MONO_TESTS = False  # True gera as páginas de teste <projeto>-pb.html e <projeto>-cinza.html
MONO_MODES = {
    # sufixo: (fundo, texto) — None no fundo = preto ou branco conforme a cor original da marca
    'pb': None,
    'cinza': ('E3E3E3', '111111'),
}


def mono_widgets(widgets, mode='pb'):
    """Testes sem as cores das marcas: fundo, textos e blocos neutros; logos em uma cor para dar leitura."""
    import copy
    if MONO_MODES[mode]:
        bg, ink = MONO_MODES[mode]
    else:
        bgc = next((w.get('color') for w in widgets if w['type'] == 'background'), '000000')
        bg, ink = ('000000', 'FFFFFF') if lum(bgc) < 0.55 else ('FFFFFF', '111111')
    logo_filter = 'brightness(0) invert(1)' if ink == 'FFFFFF' else 'brightness(0)'
    out = []
    for w in copy.deepcopy(widgets):
        if w['type'] == 'background':
            w['color'] = bg
            (w.get('viewport_phone_portrait') or {})['color'] = bg
        elif w['type'] == 'shape':
            if w.get('tp') == 'line':
                w['color'] = ink
            else:
                w['bg_color'] = bg
                (w.get('viewport_phone_portrait') or {}).pop('bg_color', None)
        elif w['type'] == 'picture' and 'picture' in w:
            if any(d in json.dumps(w['picture']) for d in MONO_DROP):
                continue
            src = build.media(w['picture']['url'])
            if src and not src.endswith('.gif'):
                alpha, sd = pic_stats(src)
                if alpha > 0.98 and sd < 0.06:
                    continue  # bloco de cor lisa da marca
                if alpha < 0.6 and (w.get('h') or 999) <= 80:
                    w['css_filter'] = logo_filter  # logo
        for st in (w.get('styles') or []) + ((w.get('viewport_phone_portrait') or {}).get('styles') or []):
            i = st.get('inlineStyles', {})
            ks = i.get('keys', [])
            i['values'] = [ink + v[6:] if n < len(ks) and ks[n] == 'COLOR' else v for n, v in enumerate(i.get('values', []))]
        out.append(w)
    return out, '#' + bg


# Textos de abertura que sobem para a área branca, ao lado do nome: (texto, tags) — no máximo 2 por projeto
TOP_TEXT = {
    '02-jack': [('6ac416730e44151f9296b4cf', '6ac416730e44151f9296b4d0')],
    '03-breton': [('69af838811f23697d2b647a0', '69af83891234d667b55848d8'), ('69b30365d927e9e564ce1107', None)],
    '04-beyoung': [('69af7c067a8f92add1e54ebf', '69af7c071234d667b5565752'),
                   ('69b5598e67de90b6fe9d82c8', '69b5598eeed180be6d88a27d')],
    '05-loccitanebresil': [('69af8020e7c4f5fd589f3d54', '69af8020a35cee2b15457a82'),
                           ('69c48897e709b860e94a54c2', '69c48897ce02c956d68001ea')],
    '06-botteh': [('699f00a13303c893640c9544', '699f00a1de95cee271e5de12')],
    '07-doterra': [('69af7eac11f23697d2b42641', '69af7ead9823dc8dd9b5bc7f')],
    '08-basico': [('69b4947c48c42b06caa4e012', '69b4947c48c42b06caa4e013'),
                  ('69b5dbf320c33fc6f2ef56ff', '69b5dbf3ee90a2cf26d8a4cf')],
}
# cópias dos textos de abertura que só existiam na versão de celular: saem também
PHONE_DUPS = {
    '05-loccitanebresil': ['69c48c41ececf9126ffec1c5', '69c48c411bcaaf622c22d39f'],
    '08-basico': ['69b4ab67f59bf3bf24247098', '69b4ab67891c0e04bf157ca7', '69b5e66748c42b06caf86a75', '69b5e6677d943ad7244cf602'],
}
# logos das marcas: saem das páginas
BRAND_LOGOS = {
    '6ac41830293ccce49425414c', '69adc2ae616a0bb3ee6482f4', '69b248e3a10d9d2db250de76', '69b5598e7d943ad7241dec67',
    '69a6f848a181301b7841c41b', '69c4892de709b860e94ab0c7', '699f00a0a86ea69874f45342', '69a304cd1a334a69139d9f49',
    '69b494ac8950708798ecd04a', '69b5e45567de90b6fecd075f', '69c47865069acd678fd1249b',
}


def top_blocks(key, titles):
    """Parágrafos de abertura (texto corrido, créditos e tags) para a área branca do topo."""
    ws = {w['_id']: w for w in json.load(open(os.path.join(DATA, key + '.json')))}
    out = []
    for n, (tid, gid) in enumerate(TOP_TEXT.get(key, [])):
        lines = [ln.strip() for b in block_text(ws[tid]) for ln in b.split('\n') if ln.strip()]
        paras, credits = [], []
        for t in lines:
            if ':' in t and len(t) < 40:
                k, v = t.split(':', 1)
                credits.append((k.strip(), v.strip()))
            elif paras and not paras[-1].rstrip().endswith(('.', '!', '?', ':')):
                paras[-1] = paras[-1].rstrip() + ' ' + t
            else:
                paras.append(t)
        tags = ' '.join(block_text(ws[gid])).strip() if gid else ''
        out.append({'title': titles[n] if len(TOP_TEXT[key]) > 1 and n < len(titles) else '',
                    'paras': paras, 'credits': credits, 'tags': tags})
    return out


def fix_phone_layout(widgets):
    """Celular: mantém a diagramação do Readymag, mas
    1) peças com animação horizontal (saem pelas laterais) viram uma grade vertical de 2 colunas;
    2) foto/vídeo que cobre muito outra foto/vídeo desce até mostrar a de baixo (sobreposição leve);
    devolve (widgets ajustados, altura extra da página)."""
    import copy
    ws = copy.deepcopy(widgets)

    def P(w):
        ph = w.setdefault('viewport_phone_portrait', {})
        return ph

    def g(w, k):
        return P(w).get(k, w.get(k))

    def vis(w):
        return (g(w, 'hidden') is not True and w['type'] not in ('background',) and w.get('fixed_position') != 'n'
                and g(w, 'y') is not None and g(w, 'h'))

    def opaque(w):
        if w['type'] == 'video':
            return True
        if w['type'] != 'picture' or 'picture' not in w:
            return False
        src = build.media(w['picture']['url'])
        return bool(src) and img_kind(src) == ''

    def hanim(w):
        for a in w.get('animation') or []:
            st = (a.get('steps') or [{}])[0]
            if a.get('type') == 'scroll' and st.get('use_move') and abs(st.get('dx', 0)) > 150 and abs(st.get('dx', 0)) > abs(st.get('dy', 0)):
                return True
        return False

    shifts = []  # (y_original, delta): soma em quem está em y >= y_original

    def apply_shifts(skip=()):
        for w in ws:
            if id(w) in skip or not vis(w):
                continue
            y0 = w.setdefault('_py0', g(w, 'y'))
            P(w)['y'] = y0 + sum(d for t, d in shifts if y0 >= t)

    # 1) grupos com animação horizontal -> grade vertical
    hs = sorted([w for w in ws if vis(w) and hanim(w)], key=lambda w: g(w, 'y'))
    groups = []
    for w in hs:
        if groups and g(w, 'y') - groups[-1][-1]['_gy'] < 400:
            groups[-1].append(w)
        else:
            groups.append([w])
        w['_gy'] = g(w, 'y')
    placed = set()
    for grp in groups:
        top = min(g(w, 'y') for w in grp)
        bot0 = max(g(w, 'y') + g(w, 'h') for w in grp)
        grp.sort(key=lambda w: (round(g(w, 'y') / 80), g(w, 'x')))
        colw, gap, x0 = 148, 10, 7
        y = [top, top + 30]
        for k, w in enumerate(grp):
            c = k % 2
            h = round(colw * g(w, 'h') / g(w, 'w'))
            P(w).update({'x': x0 + c * (colw + gap), 'y': y[c], 'w': colw, 'h': h, 'angle': 0})
            w['_py0'] = y[c]
            w['_nohanim'] = True
            y[c] += h + gap
            placed.add(id(w))
        delta = max(y) - bot0
        if delta > 0:
            shifts.append((bot0 - 1, delta))
    apply_shifts(placed)

    # 2) foto/vídeo cobrindo outra foto/vídeo: desce a de cima
    meds = sorted([w for w in ws if vis(w) and opaque(w) and id(w) not in placed], key=lambda w: (g(w, 'y'), g(w, 'x')))
    for i, top_w in enumerate(meds):
        for low in meds[:i]:
            ax0, ay0, ax1, ay1 = g(low, 'x'), g(low, 'y'), g(low, 'x') + g(low, 'w'), g(low, 'y') + g(low, 'h')
            bx0, by0, bx1, by1 = g(top_w, 'x'), g(top_w, 'y'), g(top_w, 'x') + g(top_w, 'w'), g(top_w, 'y') + g(top_w, 'h')
            iw, ih = min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0)
            if iw <= 0 or ih <= 0:
                continue
            area = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
            if (top_w.get('z') or 0) >= (low.get('z') or 0) and iw * ih > 0.3 * area:
                d = ay1 - round(0.08 * (ay1 - ay0)) - by0
                if d > 0:
                    shifts.append((top_w['_py0'], d))
                    apply_shifts(placed)
    extra = sum(d for _, d in shifts)
    for w in ws:
        if w.get('_nohanim'):
            w['phone_static'] = True
    return ws, extra


def center_first_row(key, widgets):
    """Sem o texto/logo à esquerda, a primeira composição fica centralizada (só no computador)."""
    import copy
    pairs = TOP_TEXT.get(key)
    if not pairs:
        return widgets
    src = {w['_id']: w for w in json.load(open(os.path.join(DATA, key + '.json')))}
    bottom = max(src[i]['y'] + src[i]['h'] for i in pairs[0] if i)
    grp = [w for w in widgets if w['type'] in ('picture', 'video', 'text', 'shape') and w.get('hidden') is not True
           and w.get('y') is not None and w['y'] < bottom + 20 and (w.get('w') or 0) < 1100]
    if not grp:
        return widgets
    dx = 512 - (min(w['x'] for w in grp) + max(w['x'] + w['w'] for w in grp)) / 2
    ids = {w['_id'] for w in grp}
    out = []
    for w in widgets:
        if w['_id'] in ids:
            w = copy.deepcopy(w)
            ph = w.setdefault('viewport_phone_portrait', {})
            ph.setdefault('x', w['x'])  # celular mantém a posição original
            w['x'] = w['x'] + dx
        out.append(w)
    return out


def phone_gaps(key, widgets, page_h):
    """Como build.compute_gaps, mas também recolhe (no celular) os vãos deixados pelos textos que subiram."""
    src = {w['_id']: w for w in json.load(open(os.path.join(DATA, key + '.json')))}
    moved = []
    for pair in TOP_TEXT.get(key, []) + [(d,) for d in PHONE_DUPS.get(key, [])]:
        for i in pair:
            if i and i in src:
                ph_ = src[i].get('viewport_phone_portrait') or {}
                y, h = ph_.get('y', src[i].get('y')), ph_.get('h', src[i].get('h'))
                if y is not None and h:
                    moved.append((y, y + h))
    gaps, cur = [], 0
    for a, b_ in build.phone_ranges(widgets) + [(page_h, page_h)]:
        g = a - cur
        if g > build.GAP_MAX:
            gaps.append((a, g - build.GAP_KEEP))
        elif g > 80 and any(m0 < a and m1 > cur for m0, m1 in moved):
            gaps.append((a, g - 50))
        cur = max(cur, b_)
    return gaps


def mobile_section(key):
    """Diagramação própria do celular: peças em sequência, sem sobreposição, fotos inteiras."""
    uri = key.split('-', 1)[1]
    drop = BRAND_LOGOS | {i for pair in TOP_TEXT.get(key, []) for i in pair if i} | set(PHONE_DUPS.get(key, []))
    ws = [w for w in json.load(open(os.path.join(DATA, key + '.json'))) if w.get('_id') not in drop]
    bg = build.page_bg(ws)
    hexbg = bg.lstrip('#')[:6] if bg.startswith('#') else '000000'
    dark = (0.2126 * int(hexbg[0:2], 16) + 0.7152 * int(hexbg[2:4], 16) + 0.0722 * int(hexbg[4:6], 16)) / 255 < 0.55
    ink = '#F1EAE3' if dark else '#232220'

    def pos(w):
        ph = w.get('viewport_phone_portrait') or {}
        return (ph.get('y', w.get('y') or 0), ph.get('x', w.get('x') or 0))
    items, seen = [], set()
    for w in sorted(ws, key=pos):
        ph = w.get('viewport_phone_portrait') or {}
        if ph.get('hidden', w.get('hidden')) is True and w.get('hidden') is True:
            continue
        if w['type'] in ('picture', 'video'):
            m = media_item(w)
            if not m or m['src'] in seen:
                continue
            if m['kind'] == 'img':
                k = img_kind(m['src'])
                if k == 'skip':
                    continue
                m['cls'] = k
            seen.add(m['src'])
            items.append(m)
        elif w['type'] == 'text':
            t = ' '.join(x for b in block_text(w) for x in b.split('\n') if x.strip()).strip()
            if t and t not in seen:
                seen.add(t)
                items.append({'kind': 'text', 'text': t})
    out, i = [], 0
    while i < len(items):
        m = items[i]
        if m['kind'] == 'text':
            cls = 'mm-txt mm-tag' if (len(m['text']) < 40 or '•' in m['text']) else 'mm-txt'
            out.append(f'<p class="{cls}" data-r>{esc(m["text"])}</p>')
            i += 1
            continue
        w, h = dims(m['src'])
        nxt = items[i + 1] if i + 1 < len(items) else None
        portrait = h / w > 1.1 and m.get('cls') not in ('cut',)
        if (portrait and nxt and nxt['kind'] != 'text' and nxt.get('cls') not in ('cut',)
                and dims(nxt['src'])[1] / dims(nxt['src'])[0] > 1.1):
            out.append(f'<div class="mm-pair">{figure(m)}{figure(nxt)}</div>')
            i += 2
            continue
        cls = 'mm-cut' if m.get('cls') in ('cut', 'dark') else 'mm-full'
        out.append(f'<div class="{cls}">{figure(m)}</div>')
        i += 1
    return f'<section class="rm-m" style="background:{bg};color:{ink}">\n' + '\n'.join(out) + '\n</section>'


def rm_section(key, mono=None):
    """A página do projeto exatamente como no site atual (mesmo gerador do site no ar)."""
    uri = key.split('-', 1)[1]
    pg = next(x for x in build.SD['pages'] if x['uri'] == uri)
    drop = BRAND_LOGOS | {i for pair in TOP_TEXT.get(key, []) for i in pair if i} | set(PHONE_DUPS.get(key, []))
    widgets = [w for w in json.load(open(os.path.join(DATA, key + '.json'))) if w.get('_id') not in drop]
    widgets = center_first_row(key, widgets)
    extra_p = 0  # fix_phone_layout desligado: celular segue a diagramação original
    saved_fix = dict(build.PHONE_FIXES)
    if mono:
        widgets, bgcol = mono_widgets(widgets, mono)
        for k, v in list(build.PHONE_FIXES.items()):
            if 'gradient' in v:
                build.PHONE_FIXES[k] = {'gradient': {**v['gradient'], 'from': bgcol, 'to': bgcol}}
    ph = ((pg.get('viewport_phone_portrait') or {}).get('height') or pg['height']) + extra_p
    build.PHONE_SHIFT[:] = phone_gaps(key, widgets, ph)
    ph -= sum(r for _, r in build.PHONE_SHIFT)
    inner = '\n'.join(filter(None, (build.render_widget(w, uri) for w in widgets if w.get('fixed_position') != 'n')))
    build.PHONE_FIXES.clear(); build.PHONE_FIXES.update(saved_fix)
    # recolhe o espaço vazio no topo deixado pelo texto/logo que subiram para a área branca
    def vis_top(phone):
        ys = []
        for w in widgets:
            if w['type'] not in ('picture', 'video', 'text') or w.get('fixed_position') == 'n':
                continue
            ph_ = w.get('viewport_phone_portrait') or {}
            hid = ph_.get('hidden', w.get('hidden')) if phone else w.get('hidden')
            if hid is True:
                continue
            y = ph_.get('y', w.get('y')) if phone else w.get('y')
            if y is not None:
                ys.append(y)
        return min(ys) if ys else 0
    cut_d = max(0, int(vis_top(False)) - 90) if key in TOP_TEXT else 0
    cut_p = max(0, int(build.phone_shift(vis_top(True))) - 40) if key in TOP_TEXT else 0
    return (f'<section class="page" style="--ph-d:{pg["height"]}px;--ph-p:{ph}px;--cut-d:{cut_d}px;--cut-p:{cut_p}px;background:{build.page_bg(widgets)}">'
            f'<div class="canvas">\n{inner}\n</div></section>')


def build_project(p, i, projects, mono=None):
    nxt = projects[(i + 1) % len(projects)]
    sfx = f'-{mono}' if mono else ''
    name = esc(p['name'])
    nm = f' data-media="{esc(nxt["hero"]["src"])}" data-kind="{nxt["hero"]["kind"]}"' if nxt['hero'] else ''
    titles = next((t for k, sl, nmx, t in PROJECTS if k == p['key']), [])
    blocks = top_blocks(p['key'], titles)
    cols = ''
    for b in blocks:
        ttl = f'<span class="pt-ttl">{esc(b["title"])}</span>' if b['title'] else ''
        paras = ''.join(f'<p>{esc(t)}</p>' for t in b['paras'])
        cred = ''.join(f'<span>{esc(a)}: {esc(v)}</span>' for a, v in b['credits'])
        cred = f'<div class="pt-cred">{cred}</div>' if cred else ''
        tags = f'<div class="pt-tags">{esc(b["tags"])}</div>' if b['tags'] else ''
        cols += f'<div class="pt-col" data-r>{ttl}{paras}{cred}{tags}</div>'
    body = f'''<section class="p-title pt-split"><div class="pt-head"><span class="p-num">{i + 1:02d} / {len(projects):02d}</span><h1 class="p-name">{name}</h1></div><div class="pt-text pt-n{len(blocks)}">{cols}</div></section>
<div class="rm">
{rm_section(p['key'], mono)}
</div>
<a class="next" href="{nxt["slug"]}{sfx}.html"{nm} data-name="{esc(nxt["name"])}" data-r>
  <span class="lbl">Próximo projeto</span><span class="next-nm">{esc(nxt["name"])}</span>
</a>'''
    desc = (p['chapters'][0]['paras'][0] if p['chapters'] and p['chapters'][0]['paras'] else '')
    if len(desc) > 158:
        desc = desc[:158].rsplit(' ', 1)[0].rstrip(',.;:') + '…'
    return page(f'{p["name"]} — Bruno Gonzalez', body, desc, 'project' + (f' mono-{mono}' if mono else ''), 'work', p['slug'])


def build_sobre():
    photo = 'site-media/extra/bruno.webp'
    halftone = 'site-media/extra/bruno-halftone.webp'
    brands = ["Jack Daniel's", 'Breton', "L'Occitane au Brésil", 'Leroy Merlin', 'basico.com', 'Westwing',
              'dōTERRA', 'Beyoung', 'Makro Portugal']
    areas = ['Branding', 'Identidade visual', 'Campanhas', 'Design digital', 'E-commerce', 'UI']
    tools = ['Photoshop', 'Illustrator', 'InDesign', 'Figma', 'Magnific', 'Claude Design']
    w, h = dims(photo)
    bio = ('Há 14 anos crio identidades visuais, campanhas e experiências digitais para marcas de moda, beleza, '
           'tecnologia e varejo. Passei por agências, estúdios e também dentro de marcas, sempre unindo conceito '
           'criativo, estratégia e senso estético, do branding ao e-commerce, passando por interfaces, campanhas e '
           'redes sociais. Também liderei times de criação e acompanhei projetos do conceito à execução.')
    fill = ' '.join(f'<span>{esc(t)}</span>' for t in bio.split())

    def lst(xs):
        return '<ul>' + ''.join(f'<li>{esc(x)}</li>' for x in xs) + '</ul>'
    body = f'''<section class="ab2">
  <p class="ab2-intro" data-r>Sou Bruno Gonzalez, brand designer e diretor de arte nascido em Osasco, a terra do cachorro-quente.</p>
  <figure class="ab2-photo" style="aspect-ratio:{w} / {h}" data-r>
    <img src="{halftone}" alt="Bruno Gonzalez">
    <img src="{photo}" alt="" class="ab2-real" aria-hidden="true">
  </figure>
  <p class="ab2-bio fill" data-fill>{fill}</p>
  <div class="ab2-c ab2-brands" data-r><span class="lbl">Marcas</span>{lst(brands)}</div>
  <div class="ab2-c ab2-areas" data-r><span class="lbl">Áreas</span>{lst(areas)}</div>
  <div class="ab2-c ab2-tools" data-r><span class="lbl">Ferramentas</span>{lst(tools)}</div>
  <p class="ab2-c ab2-off" data-r><span class="lbl">Fora do trabalho</span>Fotografia analógica e cidades pelo mundo. Muitas das referências que alimentam meu trabalho vêm dessas caminhadas, quase sempre ao lado do meu cachorro Jorge.</p>
</section>'''
    return page('Sobre — Bruno Gonzalez', body, 'Brand designer e diretor de arte em São Paulo. 14 anos criando marcas, campanhas e experiências digitais.', 'sobre', 'sobre', 'sobre')


OFF_BURST = [  # (x em vw, y em vh a partir do centro, largura em vw, rotação)
    (-32, -20, 19, -4), (30, -24, 16, 3), (-38, 20, 15, 2), (34, 20, 18, -3),
    (-6, -34, 12, 2), (8, 36, 14, -2), (-18, 40, 11, -1), (44, -2, 11, 4),
]
# vídeos com faixas pretas gravadas: mostra só a área da imagem (largura, altura útil)
LETTERBOX = {'amMSW1Hcpl7J2RA98HVrG': (462, 254, 90, 54), 'eyvTxFJ2pxA2LEp4mp98i': (722, 394, 142, 86),
             'rp1uQge4oCrHuYjD9pzpj': (722, 406, 142, 80), 'zmFGJb7BnFS0wj48wcqnZ': (462, 258, 90, 52)}
BURST_PICK = ['off-1', 'FPaukxGakPevQXI8od9Rw', 'off-2', 'rWA4Sgxn3nMDwllbarydV', 'Z-DXhf5jE2laD6U_RuVjO',
              'off-3', '-ID0RwRA43v_iIEVnrctt']
LOOSE_FIRST = 'hgK-62OFflZ_D7wScUHr2'  # vídeo da bota: grande, abrindo a parte solta
OFF_LOOSE = [  # (coluna inicial, colunas, deslocamento vertical em vh, velocidade do parallax)
    (2, 4, 0, .10), (8, 3, 14, -.06), (5, 3, 6, .14), (10, 3, 8, .04),
    (1, 3, 18, -.08), (6, 4, 4, .08), (11, 2, 22, .16), (3, 3, 0, -.04),
    (8, 4, 10, .12), (1, 4, 6, .06), (8, 4, -20, -.05), (4, 4, 8, .09),
    (9, 3, 16, -.07), (1, 3, 4, .11), (7, 4, 12, -.03),
]


def off_media(m, cls, style, extra=''):
    w, h = dims(m['src'])
    key = os.path.splitext(os.path.basename(m['src']))[0]
    vstyle = ''
    if key in LETTERBOX:
        cw, ch, cx, cy = LETTERBOX[key]
        cw, ch, cx, cy = cw - 6, ch - 6, cx + 3, cy + 3  # margem para não sobrar fio preto
        vstyle = (f' style="position:absolute;width:{w / cw * 100:.2f}%;height:{h / ch * 100:.2f}%;'
                  f'left:{-cx / cw * 100:.2f}%;top:{-cy / ch * 100:.2f}%;max-width:none"')
        w, h = cw, ch
    if m['kind'] == 'vid':
        poster = f' poster="{esc(m["poster"])}"' if m.get('poster') else ''
        inner = f'<video muted loop playsinline preload="none" data-src="{esc(m["src"])}"{poster}{vstyle}></video>'
    else:
        inner = f'<img src="{esc(m["src"])}" alt="" loading="lazy" decoding="async">'
    return f'<figure class="{cls}" style="aspect-ratio:{w} / {h};{style}"{extra}>{inner}</figure>'


def build_off():
    ws = [w for w in json.load(open(os.path.join(DATA, '10-off.json'))) if w.get('hidden') is not True]
    items = [{'kind': 'vid', 'src': f'site-media/extra/off/off-{k}.mp4', 'poster': f'site-media/extra/off/off-{k}.webp'}
             for k in (1, 2, 3, 7, 8, 9, 10, 4, 5, 6)]  # mais novos primeiro na parte solta
    seen = set()
    for w in sorted(ws, key=lambda w: (w.get('y', 0), w.get('x', 0))):
        m = media_item(w) if w['type'] in ('picture', 'video') else None
        if m and m['src'] not in seen:
            seen.add(m['src'])
            items.append(m)
    # vídeos repetidos (mesma cena) ficam de fora da explosão
    by_key = {os.path.splitext(os.path.basename(m['src']))[0]: m for m in items}
    burst = [by_key[k] for k in BURST_PICK if k in by_key]
    rest = [m for m in items if m not in burst]
    first = by_key.get(LOOSE_FIRST)
    if first:
        rest.remove(first)
    burst_html = '\n'.join(
        off_media(m, 'ob', f'--x:{x}vw;--y:{y}vh;--w:{w}vw;--r:{r}deg', f' data-i="{k}"')
        for k, (m, (x, y, w, r)) in enumerate(zip(burst, OFF_BURST)))
    loose_html = '\n'.join(
        off_media(m, 'ol', f'grid-column:{c} / span {sp};margin-top:{dy}vh', f' data-speed="{sp_}" data-r')
        for m, (c, sp, dy, sp_) in ((m, OFF_LOOSE[k % len(OFF_LOOSE)]) for k, m in enumerate(rest)))
    body = f'''<section class="offx" data-burst>
  <div class="offx-stage">
    {burst_html}
    <h1 class="offx-word">Off</h1>
    <p class="offx-lead">Aqui, nem tudo precisa fazer sentido ainda.</p>
  </div>
</section>
<section class="offx-txt" data-r>
  <p>Um lugar onde testo ideias, exploro caminhos e coloco em prática tudo que venho estudando sobre inteligência artificial nos últimos meses. Nem tudo nasce pronto. Tem tentativa, erro, ajuste e descoberta. Às vezes começa no papel, às vezes direto no digital. O importante aqui é experimentar sem muita regra.</p>
</section>
<section class="offx-loose">
{off_media(first, 'ol ol-big', 'grid-column:3 / span 8;margin-top:0', ' data-speed="0.05" data-r') if first else ''}
{loose_html}
</section>'''
    return page('Off — Bruno Gonzalez', body, 'Experimentos e estudos com inteligência artificial.', 'offp', 'off', 'off')


def main():
    os.makedirs(OUT, exist_ok=True)
    projects = []
    for key, slug, name, titles in PROJECTS:
        chapters = load_project(key, titles)
        tags = list(dict.fromkeys(t for c in chapters for t in c['tags'] if t != 'Direção de arte'))
        p = {'key': key, 'slug': slug, 'name': name, 'chapters': chapters, 'tags': tags}
        p['hero'] = first_video(chapters)
        if slug in HERO_PICK:
            p['hero'] = HERO_PICK[slug]
        if p['hero']:
            for c in chapters:
                c['items'] = [m for m in c['items'] if m.get('src') != p['hero']['src']]
        projects.append(p)
    pages = {'index.html': build_home(projects), 'sobre.html': build_sobre(), 'off.html': build_off()}
    for i, p in enumerate(projects):
        pages[p['slug'] + '.html'] = build_project(p, i, projects)
        if MONO_TESTS:  # testes sem as cores das marcas (desligados)
            for mode in MONO_MODES:
                pages[f"{p['slug']}-{mode}.html"] = build_project(p, i, projects, mono=mode)
    for fn, doc in pages.items():
        open(os.path.join(OUT, fn), 'w').write(doc)
    urls = [''] + [fn[:-5] for fn in pages if fn != 'index.html']
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>https://www.elgonzalez.me/{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    open(os.path.join(OUT, 'robots.txt'), 'w').write('User-agent: *\nAllow: /\nSitemap: https://www.elgonzalez.me/sitemap.xml\n')
    print('v2 gerado:', ', '.join(pages))


if __name__ == '__main__':
    main()
