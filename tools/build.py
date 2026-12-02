#!/usr/bin/env python3
"""Gera o index.html do portfólio a partir dos dados exportados do Readymag.

Uso:  python3 tools/build.py [pagina1 pagina2 ...]
      (sem argumentos: todas as páginas)

Lê   readymag-backup/data/*.json, readymag-backup/serverdata.json, readymag-backup/media-map.json
Gera index.html na raiz do repositório.
"""
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BK = os.path.join(ROOT, 'readymag-backup')
VID = 'https://v-p.rmcdn1.net/'

SD = json.load(open(os.path.join(BK, 'serverdata.json')))['mags']['mag']
MEDIA = {u: p for u, p in json.load(open(os.path.join(BK, 'media-map.json'))).items()}

FONTS = {
    'Proto Grotesk': "var(--font-main)",
    'Roboto': "'Roboto', sans-serif",
}


def esc(s):
    return html.escape(s, quote=True)


def media(url):
    if not url:
        return None
    if url.startswith('//'):
        url = 'https:' + url
    path = MEDIA.get(url)
    if not path:
        return None
    # usa a versão otimizada (tools/optimize.py) quando existir
    base, ext = os.path.splitext(os.path.relpath(path, 'media'))
    opt = os.path.join('site-media', base + (ext if ext in ('.mp4', '.gif') else '.webp'))
    return opt if os.path.exists(os.path.join(ROOT, opt)) else path


def color(c, alpha=None):
    """'FFFFFF64' (RRGGBB + opacidade 0-100 em hex) -> rgba()."""
    c = str(c or '000000')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    a = int(c[6:8], 16) / 100 if len(c) >= 8 else 1
    if alpha is not None:
        a *= alpha
    if a >= 1:
        return f'#{c[:6].lower()}'
    return f'rgba({r},{g},{b},{a:.2f})'


def num(v):
    v = float(v)
    return str(int(v)) if v == int(v) else f'{v:.2f}'.rstrip('0').rstrip('.')


# ---------------------------------------------------------------- texto

def run_css(st):
    css = []
    for k, v in st.items():
        if k == 'FONT_FAMILY':
            css.append(f'font-family:{FONTS.get(v, repr(v))}')
        elif k == 'FONT_SIZE':
            css.append(f'font-size:{num(v)}px')
        elif k == 'FONT_WEIGHT':
            css.append(f'font-weight:{v}')
        elif k == 'FONT_STYLE' and v != 'normal':
            css.append(f'font-style:{v}')
        elif k == 'COLOR':
            css.append(f'color:{color(v)}')
        elif k == 'LETTER_SPACING' and float(v or 0):
            css.append(f'letter-spacing:{num(v)}px')
        elif k == 'TRANSFORM' and v:
            css.append(f'text-transform:{v}')
    return ';'.join(css)


def link_href(ent):
    d = ent.get('data', {})
    t = d.get('type')
    if t == 'Page':
        return '#' + d.get('url', ''), None
    if t == 'Email':
        u = d.get('url', '')
        return (u if u.startswith('mailto:') else 'mailto:' + u), None
    return d.get('url', '#'), '_blank'


def render_blocks(w, styles, metas):
    smap = {s['key']: s for s in styles or []}
    mmap = {m['key']: m.get('data', {}) for m in metas or []}
    ents = w.get('entityMap') or {}
    out = []
    for blk in w.get('blocks', []):
        text = blk['text']
        st = smap.get(blk['key'], {}).get('inlineStyles', {})
        keys, vals = st.get('keys', []), st.get('values', [])
        per = [dict() for _ in text]
        for rng in st.get('styles', []):
            for i in range(rng['offset'], min(len(text), rng['offset'] + rng['length'])):
                for pair in rng['styles']:
                    ki, vi = pair.split(';')
                    per[i][keys[int(ki)]] = vals[int(vi)]
        ent_at = [None] * len(text)
        for er in blk.get('entityRanges', []):
            for i in range(er['offset'], min(len(text), er['offset'] + er['length'])):
                ent_at[i] = str(er['key'])
        # agrupa caracteres consecutivos com o mesmo estilo/link
        runs = []
        for i, ch in enumerate(text):
            key = (json.dumps(per[i], sort_keys=True), ent_at[i])
            if runs and runs[-1][0] == key:
                runs[-1][1].append(ch)
            else:
                runs.append([key, [ch]])
        meta = mmap.get(blk['key'], {})
        lh = meta.get('lineHeight')
        align = (meta.get('align') or 'align-left').replace('align-', '')
        first = per[0] if per else {}
        pcss = [f'text-align:{align}']
        if lh:
            pcss.append(f'line-height:{num(lh)}px;min-height:{num(lh)}px')
        if first.get('FONT_SIZE'):
            pcss.append(run_css({k: first[k] for k in ('FONT_SIZE', 'FONT_FAMILY') if k in first}))
        inner = []
        for (sk, ek), chars in runs:
            s = ''.join(chars).replace('‍', '')
            span = f'<span style="{run_css(json.loads(sk))}">{esc(s)}</span>' if s else ''
            if ek is not None and ek in ents and ents[ek].get('type') == 'LINK':
                href, target = link_href(ents[ek])
                tgt = f' target="{target}" rel="noopener"' if target else ''
                span = f'<a href="{esc(href)}"{tgt}>{span}</a>'
            inner.append(span)
        out.append(f'<p style="{";".join(pcss)}">{"".join(inner)}</p>')
    return ''.join(out)


# ---------------------------------------------------------------- widgets

def geo_vars(w):
    ph = w.get('viewport_phone_portrait') or {}
    v = {}
    for k in ('x', 'y', 'w', 'h'):
        if w.get(k) is not None:
            v[k] = w[k]
    for k in ('x', 'y', 'w', 'h'):
        pv = ph.get(k, v.get(k))
        if pv is not None:
            v['p' + k] = pv
    if 'py' in v and PHONE_SHIFT:
        # usa o centro do elemento para decidir em que lado do vão ele está
        c = v['py'] + (v.get('ph') or 0) / 2
        if w.get('type') == 'shape' and (v.get('ph') or 0) > 300:
            c = v['py'] + 1  # blocos de fundo acompanham pelo topo
        v['py'] = v['py'] - (c - phone_shift(c))
    a = w.get('angle') or 0
    pa = ph.get('angle', a) or 0
    css = ';'.join(f'--{k}:{num(val)}px' for k, val in v.items())
    if a or pa:
        css += f';--a:{num(a)}deg;--pa:{num(pa)}deg'
    css += f';z-index:{w.get("z", 1)};--pz:{ph.get("z", w.get("z", 1))}'
    return css


def anim_attr(w, phone=False):
    if phone:
        ph = w.get('viewport_phone_portrait') or {}
        if 'animation' not in ph:
            return ''
        anims = ph.get('animation') or []
        if not anims:
            return " data-anim-p='[]'" if w.get('animation') else ''
    else:
        anims = w.get('animation') or []
    keep = []
    for a in anims:
        s = (a.get('steps') or [{}])[0]
        keep.append({
            'type': a['type'], 'dx': s.get('dx', 0) if s.get('use_move') else 0,
            'dy': s.get('dy', 0) if s.get('use_move') else 0,
            'speed': s.get('speed', 1), 'offset': s.get('start_offset', 0),
            'start': s.get('start_point', 'bottom'),
            'scale': s.get('scale') if s.get('use_scale') else None,
            'opacity': s.get('opacity') if s.get('use_opacity') else None,
            'fromOpacity': s.get('from_opacity'),
            'duration': s.get('duration'), 'loop': s.get('loop'),
        })
    name = 'data-anim-p' if phone else 'data-anim'
    return f" {name}='{esc(json.dumps(keep))}'" if keep else ''


def vis_class(w):
    ph = w.get('viewport_phone_portrait') or {}
    cls = []
    if w.get('hidden') is True:
        cls.append('hide-d')
    if ph.get('hidden', w.get('hidden')) is True:
        cls.append('hide-p')
    return cls


def picture_inner(w):
    """Imagem com recorte; se o celular usa outro arquivo/recorte, gera as duas versões."""
    d = picture_img(w)
    ph = w.get('viewport_phone_portrait') or {}
    if d and ph.get('picture'):
        merged = {**w, **{k: v for k, v in ph.items() if k.startswith(('crop', 'original')) or k == 'picture'}}
        p = picture_img(merged)
        if p and p != d:
            return d.replace('<img ', '<img class="only-d" ', 1) + p.replace('<img ', '<img class="only-p" ', 1)
    return d


def picture_img(w):
    src = media((w.get('picture') or {}).get('url'))
    if not src:
        return None
    cw, chh = w.get('cropW') or w.get('originalW'), w.get('cropH') or w.get('originalH')
    ow, oh = w.get('originalW'), w.get('originalH')
    cx, cy = w.get('cropX') or 0, w.get('cropY') or 0
    if cw and ow and (cx or cy or cw != ow or chh != oh):
        # recorte: imagem posicionada em % do quadro, vale para desktop e celular
        st = (f'width:{ow / cw * 100:.3f}%;height:{oh / chh * 100:.3f}%;'
              f'left:{-cx / cw * 100:.3f}%;top:{-cy / chh * 100:.3f}%')
    else:
        st = 'width:100%;height:100%;left:0;top:0'
    return f'<img src="{esc(src)}" alt="" loading="lazy" decoding="async" style="{st}">'


# Ajustes manuais na versão de celular, por id do elemento do Readymag.
PHONE_FIXES = {
    # Jack Daniel's: degradê preto→roxo usa o mesmo trecho do computador,
    # para terminar no mesmo roxo (#240C24) do bloco de baixo, sem "quebra".
    # No celular a imagem girada deixava uma emenda; é trocada por um degradê em CSS
    # cobrindo a mesma área (y 1913→3015), do preto ao roxo do bloco de baixo.
    '6ac52f84ad5d6ecbadc12771': {'gradient': {'x': -205, 'y': 1913, 'w': 704, 'h': 1102,
                                              'from': '#000000', 'to': '#240c24', 'z': 301}},
    # Sobre: "Let's work together" — a fonte substituta é mais larga; reduz um pouco no celular.
    '69b2e35c17d92c5c5d1b2c42': {'phone_class': 'fix-lwt'},
}

# Vãos verticais vazios maiores que isso (em px da prancheta de celular, 320 de largura)
# são encurtados para GAP_KEEP, deixando a rolagem no celular mais fluida.
GAP_MAX = 300
GAP_KEEP = 120
PHONE_SHIFT = []   # [(y_fim_do_vao, quanto_removido)] da página atual


def phone_shift(y):
    return y - sum(rem for end, rem in PHONE_SHIFT if y >= end)


def phone_ranges(widgets):
    """Faixas verticais ocupadas por elementos visíveis no celular."""
    import math
    out = []
    for w in widgets:
        if w['type'] == 'background' or w.get('fixed_position') == 'n':
            continue
        ph = w.get('viewport_phone_portrait') or {}
        if ph.get('hidden', w.get('hidden')) is True:
            continue
        y, h, wd = ph.get('y', w.get('y')), ph.get('h', w.get('h')), ph.get('w', w.get('w'))
        if y is None or h is None:
            continue
        a = math.radians(ph.get('angle', w.get('angle')) or 0)
        hh = abs(h * math.cos(a)) + abs((wd or 0) * math.sin(a))  # caixa girada
        cy = y + h / 2
        out.append((cy - hh / 2, cy + hh / 2))
    fix = [PHONE_FIXES[w['_id']]['gradient'] for w in widgets if 'gradient' in PHONE_FIXES.get(w.get('_id'), {})]
    out += [(g['y'], g['y'] + g['h']) for g in fix]
    return sorted(out)


def compute_gaps(widgets, page_h):
    gaps, cur = [], 0
    for a, b in phone_ranges(widgets) + [(page_h, page_h)]:
        if a - cur > GAP_MAX:
            gaps.append((a, a - cur - GAP_KEEP))
        cur = max(cur, b)
    return gaps



def page_dir(uri):
    for p in SD['pages']:
        if p['uri'] == uri:
            return f"{p['num']:02d}-{uri}"
    return uri


# Textos atualizados em relação ao Readymag: (id do elemento, texto antigo, texto novo)
TEXT_EDITS = [
    ('699efc4d22db6a84ff4f502e',
     'Há mais de 13 anos criando identidades visuais, campanhas e experiências digitais para marcas de moda, beleza, tecnologia e varejo.',
     'Brand designer e diretor de arte.\n14 anos criando marcas, campanhas e experiências digitais para moda, beleza, tecnologia e varejo.'),
    ('69b25a11a253170d0bd87325', 'designer e diretor de arte nascido', 'brand designer e diretor de arte nascido'),
    ('69b25a11a253170d0bd87325', 'Há mais de 13 anos crio', 'Há 14 anos crio'),
]
MARQUEE_ID = '699efbeba2a046ce5eed0b6b'
MARQUEE_TEXT = 'Brand Designer & Diretor de Arte → '
MARQUEE_REPEAT = 14


def apply_text_edits(w):
    """Troca trechos de texto ajustando os intervalos de estilo/link do Readymag."""
    import copy
    edits = [e for e in TEXT_EDITS if e[0] == w.get('_id')]
    if w.get('_id') == MARQUEE_ID:
        old = w['blocks'][0]['text']
        edits = [(MARQUEE_ID, old, MARQUEE_TEXT * MARQUEE_REPEAT)]
    if not edits:
        return w
    w = copy.deepcopy(w)
    style_lists = [w.get('styles') or [], (w.get('viewport_phone_portrait') or {}).get('styles') or []]
    for _, old, new in edits:
        for blk in w.get('blocks', []):
            i = blk['text'].find(old)
            if i < 0:
                continue
            d = len(new) - len(old)
            blk['text'] = blk['text'][:i] + new + blk['text'][i + len(old):]
            ranges = list(blk.get('entityRanges', []))
            for sl in style_lists:
                for st in sl:
                    if st.get('key') == blk['key']:
                        ranges += st.get('inlineStyles', {}).get('styles', [])
            for r in ranges:
                if r['offset'] > i:
                    r['offset'] += d
                elif r['offset'] + r['length'] > i:
                    r['length'] += d
    return w


def render_widget(w, page_uri):
    w = apply_text_edits(w)
    if w.get('_id') == MARQUEE_ID:
        w = {**w, 'marquee': MARQUEE_REPEAT}
    fix = PHONE_FIXES.get(w.get('_id'), {})
    if 'gradient' in fix:
        g = fix['gradient']
        ph = {**(w.get('viewport_phone_portrait') or {}), 'hidden': True}
        img = render_widget({**w, '_id': None, 'viewport_phone_portrait': ph}, page_uri)
        div = (f'<div class="el el-shape hide-d" style="--x:0px;--y:0px;--w:0px;--h:0px;'
               f'--px:{g["x"]}px;--py:{phone_shift(g["y"] + g["h"] / 2) - g["h"] / 2}px;--pw:{g["w"]}px;--ph:{g["h"]}px;z-index:{g["z"]};'
               f'background:linear-gradient(to bottom,{g["from"]},{g["to"]})"></div>')
        return img + '\n' + div
    t = w['type']
    if t == 'background':
        return ''
    if t == 'picture' and 'picture' not in w and 'picture' not in (w.get('viewport_phone_portrait') or {}):
        return ''
    vc = vis_class(w)
    if 'hide-d' in vc and 'hide-p' in vc:
        return ''
    if 'hide-d' in vc:
        # elemento só do celular: o conteúdo e a posição estão na versão de celular
        ph = w.get('viewport_phone_portrait') or {}
        w = {**w, **ph}
        w['viewport_phone_portrait'] = ph
    cls = ['el', 'el-' + t] + vc
    if PHONE_FIXES.get(w.get('_id'), {}).get('phone_class'):
        cls.append(PHONE_FIXES[w['_id']]['phone_class'])
    style = geo_vars(w)
    attrs = anim_attr(w) + anim_attr(w, True)
    if w.get('marquee'):
        attrs += f' data-marquee="{w["marquee"]}"'
    if w.get('phone_static'):
        attrs += ' data-pstatic="1"'
    if t == 'text':
        ph = w.get('viewport_phone_portrait') or {}
        d_html = render_blocks(w, w.get('styles'), w.get('blocksMeta'))
        if ph.get('styles') or ph.get('blocksMeta'):
            p_html = render_blocks(w, ph.get('styles') or w.get('styles'), ph.get('blocksMeta') or w.get('blocksMeta'))
            inner = f'<div class="only-d">{d_html}</div><div class="only-p">{p_html}</div>'
        else:
            inner = d_html
        return f'<div class="{" ".join(cls)}" style="{style}"{attrs}>{inner}</div>'
    if t == 'picture':
        inner = picture_inner(w)
        if not inner:
            return ''
        op = w.get('opacity')
        if op is not None and op < 1:
            style += f';opacity:{op}'
        if w.get('css_filter'):
            style += f';filter:{w["css_filter"]}'
        return f'<div class="{" ".join(cls)}" style="{style}"{attrs}>{inner}</div>'
    if t == 'video':
        if w.get('provider_name') == 'File':
            src = media(VID + w['file_meta']['url'])
            poster = media(VID + (w.get('thumbnail_url') or ''))
            loop = ' loop' if w.get('loop', True) else ''
            inner = (f'<video muted playsinline{loop} preload="none" data-src="{esc(src)}"'
                     + (f' poster="{esc(poster)}"' if poster else '') + '></video>')
        else:
            url = w.get('url', '')
            vid = ''
            if 'youtube.com' in url and 'v=' in url:
                vid = url.split('v=')[1].split('&')[0]
            elif 'youtu.be/' in url:
                vid = url.split('youtu.be/')[1].split('?')[0]
            # capa local + botão de play que abre o vídeo no YouTube (players externos
            # não carregam em todo lugar, ex.: na prévia do claude.ai)
            cover = f'site-media/{page_dir(page_uri)}/img/youtube-{vid}.webp'
            if os.path.exists(os.path.join(ROOT, cover)):
                inner = (f'<a class="yt-card" href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener" '
                         f'><img src="{cover}" alt="" loading="lazy">'
                         '<span class="yt-play">Assistir no YouTube</span></a>')
            else:
                inner = (f'<iframe src="https://www.youtube-nocookie.com/embed/{vid}" loading="lazy" '
                         'allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>')
        return f'<div class="{" ".join(cls)}" style="{style}"{attrs}>{inner}</div>'
    if t == 'shape':
        tp = w.get('tp')
        css = []
        if tp == 'line':
            css.append(f'border-top:{num(w.get("weight", 1))}px {w.get("stroke", "solid")} {color(w.get("color"), w.get("opacity", 1))}')
            css.append('height:0')
        else:
            css.append(f'background:{color(w.get("bg_color"), w.get("bg_opacity", 1))}')
            if w.get('borders'):
                css.append(f'border:{num(w["borders"])}px solid {color(w.get("color"), w.get("opacity", 1))}')
            if w.get('radius'):
                css.append(f'border-radius:{num(w["radius"])}px')
            if tp == 'ellipse':
                css.append('border-radius:50%')
        return f'<div class="{" ".join(cls)}" style="{style};{";".join(css)}"{attrs}></div>'
    if t == 'audio':
        return ''  # players do SoundCloud removidos a pedido
    if t == 'audio-soundcloud':
        url = w.get('url', '').split('?')[0]
        src = ('https://w.soundcloud.com/player/?url=' + html.escape(url)
               + '&visual=true&show_comments=false&show_user=false&show_reposts=false&hide_related=true')
        return (f'<div class="{" ".join(cls)}" style="{style}"{attrs}>'
                f'<iframe src="{src}" loading="lazy" allow="autoplay"></iframe></div>')
    return ''


# ---------------------------------------------------------------- páginas

def page_bg(widgets):
    for w in widgets:
        if w['type'] == 'background':
            return color(w.get('color', '000000'), w.get('opacity', 1))
    return '#000'


PROJECTS = [
    ('jack', "Jack Daniel's", 'Key visual · OOH · Campanha'),
    ('breton', 'Breton Casa', 'Branding · E-commerce'),
    ('beyoung', 'Beyoung', 'Key visual · Campanha'),
    ('loccitanebresil', "L'Occitane au Brésil", 'Campanha digital'),
    ('botteh', 'Botteh', 'Identidade visual'),
    ('doterra', 'dōTERRA', 'Social · Identidade'),
    ('basico', 'basico.com', 'Conceito · Fotografia'),
]


def menu_items(pages):
    have = {p['uri'] for p in pages}
    return '\n'.join(
        f'      <li><a href="#{uri}"><span class="mp-name">{esc(name)}</span>'
        f'<span class="mp-tags">{esc(tags)}</span></a></li>'
        for uri, name, tags in PROJECTS if uri in have)


def menu_pages(pages):
    have = {p['uri'] for p in pages}
    items = [('home', 'Início'), ('sobre', 'Sobre'), ('off', 'Off')]
    return '\n'.join(f'      <li><a href="#{u}">{n}</a></li>' for u, n in items if u in have)


def build(selected):
    pages = SD['pages']
    if selected:
        pages = [p for p in pages if p['uri'] in selected]
    sections = []
    for p in pages:
        f = os.path.join(BK, 'data', f"{p['num']:02d}-{p['uri']}.json")
        widgets = json.load(open(f))
        ph = (p.get('viewport_phone_portrait') or {}).get('height') or p['height']
        PHONE_SHIFT[:] = compute_gaps(widgets, ph)
        ph -= sum(r for _, r in PHONE_SHIFT)
        if PHONE_SHIFT:
            print(f"  {p['uri']}: celular encurtado em {sum(r for _, r in PHONE_SHIFT):.0f}px ({len(PHONE_SHIFT)} vãos)")
        # widgets fixos (menu/e-mail) são desenhados uma vez no cabeçalho
        body = '\n'.join(filter(None, (render_widget(w, p['uri']) for w in widgets
                                        if w.get('fixed_position') != 'n')))
        sections.append(
            f'<section class="page" id="{p["uri"]}" style="--ph-d:{p["height"]}px;--ph-p:{ph}px;background:{page_bg(widgets)}">'
            f'<div class="canvas">\n{body}\n</div></section>')
    title = 'Bruno Gonzalez — Brand Designer & Diretor de Arte'
    desc = ('Brand designer e diretor de arte. 14 anos criando marcas, campanhas e experiências '
            'digitais para moda, beleza, tecnologia e varejo.')
    favicon = media(SD.get('opts', {}).get('favicon')) or ''
    doc = f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
{f'<link rel="icon" href="{esc(favicon)}">' if favicon else ''}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@300;400&family=Roboto:wght@400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<header class="site-header">
  <button class="menu-btn" type="button" aria-label="Abrir menu" aria-expanded="false" aria-controls="menu">
    <span></span><span></span><span></span>
  </button>
</header>
<nav class="menu" id="menu" aria-label="Menu" hidden>
  <div class="menu-inner">
    <ol class="menu-projects">
{menu_items(pages)}
    </ol>
    <ul class="menu-pages">
{menu_pages(pages)}
    </ul>
    <div class="menu-contact">
      <a href="mailto:brunoelgonzalez@gmail.com">brunoelgonzalez@gmail.com</a>
      <a href="https://www.linkedin.com/in/el-bruno-gonzalez" target="_blank" rel="noopener">LinkedIn</a>
      <a href="https://wa.me/5511971295115" target="_blank" rel="noopener">WhatsApp</a>
      <span>São Paulo, Brasil</span>
    </div>
  </div>
</nav>
<main>
{chr(10).join(sections)}
</main>
<script src="assets/site.js" defer></script>
</body>
</html>
'''
    open(os.path.join(ROOT, 'index.html'), 'w').write(doc)
    print('index.html gerado com', len(pages), 'páginas:', ', '.join(p['uri'] for p in pages))


if __name__ == '__main__':
    build(sys.argv[1:])
