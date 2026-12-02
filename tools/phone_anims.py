"""Leva as animações de celular do Readymag (viewport_phone_portrait.animation) para as páginas de projeto já geradas.

Cada peça no HTML é reconhecida pelas medidas (desktop e celular) e recebe data-anim-p.
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'readymag-backup', 'data')
PAGES = {'03-breton': 'breton-casa', '04-beyoung': 'beyoung', '05-loccitanebresil': 'loccitane-au-bresil',
         '06-botteh': 'botteh', '07-doterra': 'doterra', '08-basico': 'basico', '02-jack': 'jack-daniels'}


def encode(anims):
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
    return keep


def num(st, k):
    m = re.search(r'--' + k + r':(-?[\d.]+)px', st)
    return float(m.group(1)) if m else None


for key, slug in PAGES.items():
    path = os.path.join(ROOT, 'v2', slug + '.html')
    doc = open(path, encoding='utf-8').read()
    doc = re.sub(r" data-anim-p='[^']*'", '', doc)
    targets = []
    for w in json.load(open(os.path.join(DATA, key + '.json'))):
        ph = w.get('viewport_phone_portrait') or {}
        if 'animation' not in ph or (not ph['animation'] and not w.get('animation')):
            continue
        g = lambda k: ph.get(k, w.get(k))  # noqa: E731
        targets.append({'d': (w.get('w'), w.get('h')), 'p': (g('x'), g('w'), g('h')),
                        'attr': json.dumps(encode(ph['animation'] or []))})
    out, n = [], 0
    pos = 0
    for m in re.finditer(r'<div class="el el-[^"]*" style="([^"]*)"', doc):
        st = m.group(1)
        px, pw, phh, ww, hh = (num(st, k) for k in ('px', 'pw', 'ph', 'w', 'h'))
        hit = None
        for t in targets:
            try:
                if (abs(t['p'][0] - px) < .6 and abs(t['p'][1] - pw) < .6 and abs(t['p'][2] - phh) < .6
                        and (t['d'][0] is None or abs(t['d'][0] - ww) < .6 or abs(t['p'][1] - ww) < .6)):
                    hit = t
                    break
            except TypeError:
                continue
        if hit:
            targets.remove(hit)
            end = m.end()
            out.append(doc[pos:end] + f" data-anim-p='{html.escape(hit['attr'], quote=True)}'")
            pos = end
            n += 1
    out.append(doc[pos:])
    open(path, 'w', encoding='utf-8').write(''.join(out))
    print(slug, 'animações de celular:', n, 'sem par:', len(targets))
