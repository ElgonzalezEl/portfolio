"""Celular: recolhe o espaço vazio que o logo e o texto de abertura de cada capítulo deixaram
(eles foram para a área branca do topo, mas o fundo colorido continuava reservando o lugar).

Roda uma vez sobre as páginas geradas (marca a seção com data-pcut para não cortar duas vezes).
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'readymag-backup', 'data')
PAGES = {'02-jack': 'jack-daniels', '03-breton': 'breton-casa', '04-beyoung': 'beyoung',
         '05-loccitanebresil': 'loccitane-au-bresil', '06-botteh': 'botteh', '07-doterra': 'doterra',
         '08-basico': 'basico'}
# mesmas listas do gerador (textos que subiram para o topo, cópias só do celular e logos retirados)
REMOVED = {
    '02-jack': ['6ac416730e44151f9296b4cf', '6ac416730e44151f9296b4d0'],
    '03-breton': ['69af838811f23697d2b647a0', '69af83891234d667b55848d8', '69b30365d927e9e564ce1107'],
    '04-beyoung': ['69af7c067a8f92add1e54ebf', '69af7c071234d667b5565752', '69b5598e67de90b6fe9d82c8', '69b5598eeed180be6d88a27d'],
    '05-loccitanebresil': ['69af8020e7c4f5fd589f3d54', '69af8020a35cee2b15457a82', '69c48897e709b860e94a54c2',
                           '69c48897ce02c956d68001ea', '69c48c41ececf9126ffec1c5', '69c48c411bcaaf622c22d39f'],
    '06-botteh': ['699f00a13303c893640c9544', '699f00a1de95cee271e5de12'],
    '07-doterra': ['69af7eac11f23697d2b42641', '69af7ead9823dc8dd9b5bc7f'],
    '08-basico': ['69b4947c48c42b06caa4e012', '69b4947c48c42b06caa4e013', '69b5dbf320c33fc6f2ef56ff', '69b5dbf3ee90a2cf26d8a4cf',
                  '69b4ab67f59bf3bf24247098', '69b4ab67891c0e04bf157ca7', '69b5e66748c42b06caf86a75', '69b5e6677d943ad7244cf602'],
}
LOGOS = {
    '6ac41830293ccce49425414c', '69adc2ae616a0bb3ee6482f4', '69b248e3a10d9d2db250de76', '69b5598e7d943ad7241dec67',
    '69a6f848a181301b7841c41b', '69c4892de709b860e94ab0c7', '699f00a0a86ea69874f45342', '69a304cd1a334a69139d9f49',
    '69b494ac8950708798ecd04a', '69b5e45567de90b6fecd075f', '69c47865069acd678fd1249b',
}
KEEP = 60  # faixa de cor que sobra entre um bloco e outro


def geo(w):
    ph = w.get('viewport_phone_portrait') or {}
    g = lambda k: ph.get(k, w.get(k))  # noqa: E731
    return g('x'), g('y'), g('w'), g('h'), ph.get('hidden', w.get('hidden')) is True


def num(st, k):
    m = re.search(r'--' + k + r':(-?[\d.]+)px', st)
    return float(m.group(1)) if m else None


for key, slug in PAGES.items():
    path = os.path.join(ROOT, 'v2', slug + '.html')
    doc = open(path, encoding='utf-8').read()
    if 'data-pcut' in doc:
        print(slug, 'já recolhido')
        continue
    ws = json.load(open(os.path.join(DATA, key + '.json')))
    gone = set(REMOVED.get(key, [])) | LOGOS
    rem = sorted((geo(w)[1], geo(w)[1] + geo(w)[3]) for w in ws
                 if w['_id'] in gone and geo(w)[1] is not None and not geo(w)[4])
    media = [w for w in ws if w['type'] in ('picture', 'video', 'text') and w['_id'] not in gone
             and geo(w)[1] is not None and not geo(w)[4] and w.get('fixed_position') != 'n']
    # elementos do HTML: (início da tag, estilo)
    els = [(m.start(1), m.end(1), m.group(1)) for m in re.finditer(r'<div class="el el-[^"]*" style="([^"]*)"', doc)]

    def html_of(w):
        x, _, ww, hh, _ = geo(w)
        for _, _, st in els:
            if (num(st, 'px') is not None and abs(num(st, 'px') - x) < .6 and abs(num(st, 'pw') - ww) < .6
                    and abs((num(st, 'ph') or 0) - hh) < .6):
                return num(st, 'py'), num(st, 'ph')
        return None
    # agrupa as peças retiradas por região
    groups = []
    for a, b in rem:
        if groups and a - groups[-1][1] < 200:
            groups[-1][1] = max(groups[-1][1], b)
        else:
            groups.append([a, b])
    cuts = []
    for a, b in groups:
        above = [w for w in media if geo(w)[1] + geo(w)[3] <= a + 5]
        below = [w for w in media if geo(w)[1] >= b - 5]
        if not above or not below:
            continue  # topo da página: já recolhido pelo corte do topo
        up_w = max(above, key=lambda w: geo(w)[1] + geo(w)[3])
        dn_w = min(below, key=lambda w: geo(w)[1])
        hu, hd = html_of(up_w), html_of(dn_w)
        if not hu or not hd:
            print(slug, 'sem par para a região', a)
            continue
        pu, pd = hu[0] + hu[1], hd[0]
        band = pd - pu
        if band > KEEP + 60:
            cuts.append((pu + KEEP / 2, band - KEEP))
    if not cuts:
        print(slug, 'nada a recolher')
        continue

    def shift(y):
        return y - sum(r for c, r in cuts if y >= c)
    out, pos = [], 0
    for s, e, st in els:
        py, ph = num(st, 'py'), num(st, 'ph')
        if py is None:
            continue
        npy = shift(py)
        nph = ph
        if ph is not None:
            nph = max(1, shift(py + ph) - npy) if any(py < c < py + ph for c, _ in cuts) else ph
        st2 = re.sub(r'--py:-?[\d.]+px', f'--py:{npy:g}px', st)
        if ph is not None:
            st2 = re.sub(r'--ph:-?[\d.]+px', f'--ph:{nph:g}px', st2)
        out.append(doc[pos:s] + st2)
        pos = e
    out.append(doc[pos:])
    doc = ''.join(out)
    tot = sum(r for _, r in cuts)
    doc = re.sub(r'--ph-p:([\d.]+)px', lambda m: f'--ph-p:{float(m.group(1)) - tot:g}px', doc, count=1)
    doc = doc.replace('<section class="page" ', '<section class="page" data-pcut="1" ', 1)
    open(path, 'w', encoding='utf-8').write(doc)
    print(slug, 'recolhido:', [(round(c), round(r)) for c, r in cuts])
