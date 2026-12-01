#!/usr/bin/env python3
"""Mockups do Cafonada montados em código, com as peças reais da identidade.

1. players: três celulares com a tela do episódio tocando (estilo editorial)
2. poster-editorial: retrato em quadro arredondado + textos pequenos nos cantos
3. poster-duotone: foto em duotone ferrugem + bloco lilás com logo e plataformas
Uso: python3 tools/cafonada_mockups.py
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'media', '11-cafonada')
OUT = os.path.join(D, 'mockups')
os.makedirs(OUT, exist_ok=True)
F = os.path.join(D, 'fonts')
JUNKY = os.path.join(F, 'JunkyNotes-Bold.ttf')
ARCH = os.path.join(F, 'Archivo-Regular.ttf')
ARCHB = os.path.join(F, 'Archivo-Bold.ttf')
ARCHK = os.path.join(F, 'Archivo-Black.ttf')

PAL = {'lilas': '#E3D5F8', 'ferrugem': '#AF5C26', 'mostarda': '#D99528',
       'preto': '#232220', 'off': '#F1EAE3', 'roxo': '#62498F', 'branco': '#FFFFFF'}


def c(name, a=255):
    h = PAL.get(name, name).lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def font(path, size):
    return ImageFont.truetype(path, size)


def logo(color, width):
    im = Image.open(os.path.join(D, 'logo-preto.png')).convert('RGBA')
    out = Image.new('RGBA', im.size, c(color))
    out.putalpha(im.split()[3])
    return out.resize((width, round(width * im.height / im.width)), Image.LANCZOS)


def hen(file, color, height):
    src = Image.open(os.path.join(D, 'galinhas', file)).convert('RGBA')
    a = ImageChops.multiply(ImageOps.invert(src.convert('L')), src.split()[3])
    out = Image.new('RGBA', src.size, c(color))
    out.putalpha(a)
    return out.resize((round(src.width * height / src.height), height), Image.LANCZOS)


def rounded_mask(size, r):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def cover(im, size):
    """Recorta a imagem para preencher `size` (como object-fit: cover)."""
    return ImageOps.fit(im, size, Image.LANCZOS, centering=(0.5, 0.4))


def shadow(canvas, box, r, blur=40, alpha=70, dy=24):
    sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = box
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + dy, x1, y1 + dy), r, fill=(30, 20, 10, alpha))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))


def hosts_card(bg, hen_file, hen_col, size, cuts=('cut-fub-L.png', 'cut-fub-R.png'), border='off'):
    """Retrato dos dois apresentadores sobre cor da paleta, com galinha e borda adesivo."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('th', os.path.join(ROOT, 'tools', 'cafonada_thumbs.py'))
    th = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(th)
    w, h = size
    card = Image.new('RGBA', size, c(bg))
    hn = hen(hen_file, hen_col, int(h * 0.78))
    card.alpha_composite(hn, ((w - hn.width) // 2, h - hn.height + int(h * 0.04)))
    L, R = (th.upper_body(os.path.join(D, 'thumbs', x)) for x in cuts)
    hh = int(h * (0.48 if w / h < 1 else 0.74))
    L, R = th.fit_h(L, hh), th.fit_h(R, hh)
    L, R = th.with_border(L, PAL.get(border, border), size=max(9, hh // 40 * 2 + 1)), th.with_border(R, PAL.get(border, border), size=max(9, hh // 40 * 2 + 1))
    card.alpha_composite(L, (int(-w * 0.06), h - L.height + 20))
    card.alpha_composite(R, (w - R.width + int(w * 0.06), h - R.height + 20))
    return card


# ------------------------------------------------------------------ 1. players

def phone(screen, w=620):
    """Celular genérico (moldura escura, cantos arredondados) com a tela dada."""
    h = round(w * 2.1)
    bez = 22
    ph = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 92, fill=c('#161514'))
    d.rounded_rectangle((3, 3, w - 4, h - 4), 89, outline=(70, 66, 62, 255), width=3)
    sw, sh = w - bez * 2, h - bez * 2
    scr = cover(screen, (sw, sh))
    ph.paste(scr, (bez, bez), rounded_mask((sw, sh), 72))
    d.rounded_rectangle((w // 2 - 70, bez + 22, w // 2 + 70, bez + 64), 21, fill=c('#000000'))  # ilha
    return ph


def player_screen(bg, ink, accent, thumb, title, ep, w=576, h=1258):
    s = Image.new('RGBA', (w, h), c(bg))
    d = ImageDraw.Draw(s)
    fa, fb, fk = font(ARCH, 22), font(ARCHB, 22), font(ARCHK, 26)
    d.text((40, 70), '9:41', font=fb, fill=c(ink))
    d.text((w - 40, 70), '100%', font=fa, fill=c(ink), anchor='ra')
    d.text((w // 2, 150), 'TOCANDO AGORA', font=fa, fill=c(ink), anchor='ma')
    lg = logo(ink, 210)
    s.alpha_composite(lg, ((w - lg.width) // 2, 186))
    # capa do episódio (a thumb nova), cantos arredondados
    cw = w - 80
    ch = round(cw * 9 / 16)
    cov = cover(Image.open(thumb).convert('RGBA'), (cw, ch))
    s.paste(cov, (40, 290), rounded_mask((cw, ch), 26))
    y = 290 + ch + 50
    d.text((40, y), ep, font=fa, fill=c(ink))
    ft = font(JUNKY, 54)
    for ln in title:
        y += 40 if ln is title[0] else 58
        d.text((40, y), ln, font=ft, fill=c(ink))
    y += 92
    d.text((40, y), 'Rau Marques e Didi Oliveira', font=fa, fill=c(ink))
    # barra de progresso
    y += 70
    d.rounded_rectangle((40, y, w - 40, y + 8), 4, fill=c(ink, 60))
    d.rounded_rectangle((40, y, 40 + int((w - 80) * 0.38), y + 8), 4, fill=c(ink))
    d.ellipse((40 + int((w - 80) * 0.38) - 12, y - 8, 40 + int((w - 80) * 0.38) + 12, y + 16), fill=c(ink))
    d.text((40, y + 26), '17:42', font=fa, fill=c(ink))
    d.text((w - 40, y + 26), '-29:31', font=fa, fill=c(ink), anchor='ra')
    # controles
    cy = y + 150
    cx = w // 2
    d.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), fill=c(accent))
    d.rectangle((cx - 20, cy - 26, cx - 7, cy + 26), fill=c(bg))
    d.rectangle((cx + 7, cy - 26, cx + 20, cy + 26), fill=c(bg))
    for sx in (-1, 1):
        x = cx + sx * 150
        d.text((x, cy), '15', font=fk, fill=c(ink), anchor='mm')
        d.arc((x - 34, cy - 34, x + 34, cy + 34), 200 if sx < 0 else -20, 520 if sx < 0 else 300, fill=c(ink), width=4)
    # galinha espiando no rodapé
    hn = hen('galinha-10.png', ink, 130)
    s.alpha_composite(hn, ((w - hn.width) // 2, h - hn.height - 40))
    return s


def build_players():
    W, H = 2400, 1600
    bg = Image.new('RGBA', (W, H), c('off'))
    T = os.path.join(D, 'thumbs')
    screens = [
        player_screen('lilas', 'preto', 'roxo', os.path.join(T, 'thumb-bingo.jpg'), ['BINGO', 'FISTING?'], 'EPISÓDIO'),
        player_screen('mostarda', 'preto', 'preto', os.path.join(T, 'thumb-fubangas.jpg'), ['FUBANGAS?'], 'EPISÓDIO'),
        player_screen('ferrugem', 'off', 'off', os.path.join(T, 'thumb-decepcao.jpg'), ['A DECEPÇÃO NUNCA', 'DECEPCIONA?'], 'EPISÓDIO · PARTE 1'),
    ]
    pw = 600
    phones = [phone(s, pw) for s in screens]
    gap = 120
    total = pw * 3 + gap * 2
    x0 = (W - total) // 2
    for i, p in enumerate(phones):
        x = x0 + i * (pw + gap)
        y = (H - p.height) // 2 + (-60 if i == 1 else 40)
        shadow(bg, (x + 20, y + 20, x + pw - 20, y + p.height - 20), 90)
        bg.alpha_composite(p, (x, y))
    out = os.path.join(OUT, 'players.jpg')
    bg.convert('RGB').save(out, quality=90)
    return out


# ------------------------------------------------------------------ 2. pôster editorial

def build_editorial():
    W, H = 1600, 2000
    bg = Image.new('RGBA', (W, H), c('#E9E4F2'))
    # leve degradê vertical
    grad = Image.linear_gradient('L').resize((W, H))
    bg = Image.composite(Image.new('RGBA', (W, H), c('#F3EFF7')), bg, grad)
    card = hosts_card('mostarda', 'galinha-04.png', 'off', (900, 1060), border='lilas')
    x, y = (W - 900) // 2, (H - 1060) // 2 + 20
    shadow(bg, (x, y, x + 900, y + 1060), 110, blur=50, alpha=55)
    bg.paste(card, (x, y), rounded_mask((900, 1060), 120))
    d = ImageDraw.Draw(bg)
    f = font(ARCH, 30)
    sp = 6

    def txt(xy, lines, anchor='la'):
        xx, yy = xy
        for ln in lines:
            d.text((xx, yy), ln.upper(), font=f, fill=c('preto'), anchor=anchor, spacing=sp)
            yy += 42
    m = 110
    txt((m, 120), ['Conversas sobre vida,', 'entretenimento e', 'outros assuntos'])
    txt((W - m, 120), ['Novos episódios', 'toda semana'], 'ra')
    txt((m, H // 2 - 30), ['Cafonada', 'Podcast'])
    txt((W - m, H // 2 - 30), ['Nova identidade', 'YouTube · Spotify'], 'ra')
    txt((m, H - 210), ['Apresentação', 'Rau Marques e Didi Oliveira'])
    txt((W - m, H - 210), ['Siga nas redes', '@cafonada'], 'ra')
    out = os.path.join(OUT, 'poster-editorial.jpg')
    bg.convert('RGB').save(out, quality=90)
    return out


# ------------------------------------------------------------------ 3. pôster duotone

def duotone(im, dark, light):
    g = ImageOps.grayscale(im)
    g = ImageOps.autocontrast(g, cutoff=1)
    return ImageOps.colorize(g, c(dark)[:3], c(light)[:3]).convert('RGBA')


def build_duotone():
    W, H = 1600, 2000
    bg = Image.new('RGBA', (W, H), c('ferrugem'))
    src = Image.open(os.path.join(D, 'thumbs', 'src-fubangas.png')).convert('RGB')
    # cena original em duotone (o logo antigo fica fora do recorte)
    crop = src.crop((0, 0, src.width, int(src.height * 0.80)))
    photo = duotone(crop, '#3A1A08', '#F2B48A')
    photo = cover(photo, (W, 1380))
    bg.alpha_composite(photo, (0, 0))
    d = ImageDraw.Draw(bg)
    # bloco lilás com recorte em degrau (estilo editorial)
    d.polygon([(0, 1240), (330, 1240), (450, 1360), (1150, 1360), (1270, 1240), (W, 1240), (W, H), (0, H)], fill=c('lilas'))
    lg = logo('ferrugem', 860)
    bg.alpha_composite(lg, (100, 1470))
    f = font(JUNKY, 64)
    d.text((100, 1745), 'com Rau Marques', font=f, fill=c('ferrugem'))
    d.text((100, 1815), 'e Didi Oliveira', font=f, fill=c('ferrugem'))
    # plataformas: YouTube e Spotify (ícones simples)
    for i, kind in enumerate(['yt', 'sp']):
        cx, cy, r = W - 330 + i * 170, 1800, 66
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c('ferrugem'))
        if kind == 'yt':
            d.rounded_rectangle((cx - 38, cy - 26, cx + 38, cy + 26), 12, fill=c('lilas'))
            d.polygon([(cx - 10, cy - 14), (cx - 10, cy + 14), (cx + 16, cy)], fill=c('ferrugem'))
        else:
            for k, (rw, wd) in enumerate([(34, 9), (28, 8), (22, 7)]):
                yy = cy - 20 + k * 16
                d.arc((cx - rw, yy, cx + rw, yy + 40), 205, 335, fill=c('lilas'), width=wd)
    # selo circular com galinha sobre a foto
    hn = hen('galinha-03.png', 'lilas', 300)
    bg.alpha_composite(hn, (W - hn.width - 120, 120))
    out = os.path.join(OUT, 'poster-duotone.jpg')
    bg.convert('RGB').save(out, quality=90)
    return out


if __name__ == '__main__':
    for fn in (build_players, build_editorial, build_duotone):
        print(fn())
