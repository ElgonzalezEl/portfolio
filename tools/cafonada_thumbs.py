#!/usr/bin/env python3
"""Thumbs do YouTube do Cafonada (1280x720), refeitas com a identidade.

Apresentadores recortados (da cintura para cima), título na Junky Notes,
logo pequeno num canto fixo e uma galinha da família como elemento gráfico.
Uso: python3 tools/cafonada_thumbs.py
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'media', '11-cafonada')
T = os.path.join(D, 'thumbs')
FONT = os.path.join(D, 'fonts', 'JunkyNotes-Bold.ttf')
W, H = 1280, 720

PAL = {'lilas': '#E3D5F8', 'ferrugem': '#AF5C26', 'mostarda': '#D99528',
       'preto': '#232220', 'off': '#F1EAE3', 'roxo': '#62498F'}

THUMBS = [
    # nome, fundo, cor do título, cor da galinha, galinha, linhas do título, recortes (esq, dir)
    ('decepcao', 'ferrugem', 'off', 'preto', 'galinha-05.png',
     ['A DECEPÇÃO', 'NUNCA', 'DECEPCIONA?'], ('cut-dec-L.png', 'cut-dec-R.png'), '(PARTE 1)'),
    ('fubangas', 'mostarda', 'preto', 'off', 'galinha-04.png',
     ['FUBANGAS?'], ('cut-fub-L.png', 'cut-fub-R.png'), None),
    ('bingo', 'lilas', 'preto', 'roxo', 'galinha-03.png',
     ['BINGO', 'FISTING?'], ('cut-bin-L.png', 'cut-bin-R.png'), None),
]


def hexrgb(h):
    h = PAL.get(h, h).lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tinted(path, color, alpha_from_dark=True):
    """Desenho preto/branco -> silhueta colorida com fundo transparente."""
    src = Image.open(path).convert('RGBA')
    lum = src.convert('L')
    dark = ImageOps.invert(lum) if alpha_from_dark else lum
    from PIL import ImageChops
    a = ImageChops.multiply(dark, src.split()[3])
    out = Image.new('RGBA', src.size, hexrgb(color) + (255,))
    out.putalpha(a)
    return out


def upper_body(path, keep=0.60):
    im = Image.open(path).convert('RGBA')
    w, h = im.size
    return im.crop((0, 0, w, int(h * keep)))


def with_border(im, color, size=15, dx=9, dy=0):
    """Contorno sólido levemente deslocado atrás do recorte (efeito adesivo)."""
    from PIL import ImageFilter
    a = im.split()[3].point(lambda v: 255 if v > 40 else 0)
    grown = a.filter(ImageFilter.MaxFilter(size)).filter(ImageFilter.GaussianBlur(1))
    pad = size + abs(dx) + 2
    out = Image.new('RGBA', (im.width + pad * 2, im.height + pad), (0, 0, 0, 0))
    border = Image.new('RGBA', im.size, hexrgb(color) + (255,))
    border.putalpha(grown)
    out.alpha_composite(border, (pad + dx, pad + dy))
    out.alpha_composite(im, (pad, pad))
    return out.crop((0, 0, out.width, out.height))


def fit_h(im, h):
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def logo(color, width):
    im = Image.open(os.path.join(D, 'logo-preto.png')).convert('RGBA')
    a = im.split()[3]
    out = Image.new('RGBA', im.size, hexrgb(color) + (255,))
    out.putalpha(a)
    return out.resize((width, round(width * im.height / im.width)), Image.LANCZOS)


def build(name, bg, ink, hen_color, hen_file, lines, cuts, small):
    canvas = Image.new('RGBA', (W, H), hexrgb(bg) + (255,))
    # galinha grande ao fundo, saindo do centro
    hen = tinted(os.path.join(D, 'galinhas', hen_file), hen_color)
    hen = fit_h(hen, 600 if len(lines) == 1 else 470)
    canvas.alpha_composite(hen, ((W - hen.width) // 2, H - hen.height + 30))
    # apresentadores, ancorados na base
    L, R = (upper_body(os.path.join(T, c)) for c in cuts)
    hh = {1: 520, 2: 470, 3: 430}[len(lines)]
    L, R = fit_h(L, hh), fit_h(R, hh)
    bcol = '#FFFFFF' if bg == 'lilas' else ('lilas' if bg == 'ferrugem' else 'off')
    L, R = with_border(L, bcol), with_border(R, bcol)
    canvas.alpha_composite(L, (-40 - 26, H - L.height + 26))
    canvas.alpha_composite(R, (W - R.width + 40 + 26, H - R.height + 26))
    # título na manuscrita, centralizado no topo, com contorno na cor do fundo
    d = ImageDraw.Draw(canvas)
    size = 128 if len(lines) == 1 else (104 if len(lines) == 2 else 74)
    f = ImageFont.truetype(FONT, size)
    y = (64 if len(lines) == 1 else 40) if len(lines) < 3 else 30
    for ln in lines:
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y), ln, font=f, fill=hexrgb(ink), stroke_width=10, stroke_fill=hexrgb(bg))
        y += int(size * 0.98)
    if small:
        fs = ImageFont.truetype(FONT, 38)
        tw = d.textlength(small, font=fs)
        d.text(((W - tw) / 2, y + 2), small, font=fs, fill=hexrgb(ink), stroke_width=6, stroke_fill=hexrgb(bg))
    # logo pequeno, canto superior esquerdo
    lg = logo(ink if bg != 'lilas' else 'preto', 190)
    canvas.alpha_composite(lg, (36, 32))
    out = os.path.join(T, f'thumb-{name}.jpg')
    canvas.convert('RGB').save(out, quality=92)
    return out


if __name__ == '__main__':
    for t in THUMBS:
        print(build(*t))
