#!/usr/bin/env python3
"""Gera versões leves das mídias para o site, em site-media/.

- Imagens -> WebP (mantém transparência), na maior largura em que aparecem
  no site (computador a 1440px e celular a ~430px), x2 para telas retina.
- Vídeos -> MP4 H.264 sem áudio (no site eles sempre tocam mudos).
- Os originais em media/ não são alterados.

Uso: python3 tools/optimize.py
"""
import glob
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BK = os.path.join(ROOT, 'readymag-backup')
VID = 'https://v-p.rmcdn1.net/'
MEDIA = json.load(open(os.path.join(BK, 'media-map.json')))

DESK_SCALE = 1440 / 1224   # maior ampliação no computador
PHONE_SCALE = 430 / 320    # celular grande
RETINA = 2
IMG_MAX, VID_MAX = 2560, 1280

need = {}  # caminho local -> largura necessária (px do arquivo)


def want(url, px):
    path = MEDIA.get(url)
    if path and px:
        need[path] = max(need.get(path, 0), px)


def crop_frac(w):
    cw, ow = w.get('cropW'), w.get('originalW')
    return (cw / ow) if cw and ow else 1


for f in glob.glob(os.path.join(BK, 'data', '*.json')):
    for w in json.load(open(f)):
        ph = w.get('viewport_phone_portrait') or {}
        dw = (w.get('w') or 0) * DESK_SCALE
        pw = (ph.get('w') or w.get('w') or 0) * PHONE_SCALE
        if w['type'] == 'picture':
            for src in (w, {**w, **ph}):
                pic = src.get('picture') or {}
                if pic.get('url'):
                    want(pic['url'], max(dw, pw) * RETINA / crop_frac(src))
        elif w['type'] == 'video' and w.get('file_meta'):
            want(VID + w['file_meta']['url'], max(dw, pw) * 1.5)
            if w.get('thumbnail_url'):
                want(VID + w['thumbnail_url'], max(dw, pw) * 1.5)


def out_path(path):
    rel = os.path.relpath(path, 'media')
    base, ext = os.path.splitext(rel)
    return os.path.join('site-media', base + (ext if ext in ('.mp4', '.gif') else '.webp'))


def probe_w(path):
    r = subprocess.run(['identify', '-format', '%w %h\n', path + ('[0]' if path.endswith('.gif') else '')],
                       capture_output=True, text=True)
    w, h = r.stdout.split()[:2]
    return int(w), int(h)


def do_image(path, px):
    out = out_path(path)
    if os.path.exists(out):
        return out, 0
    os.makedirs(os.path.dirname(out), exist_ok=True)
    w, _ = probe_w(path)
    target = int(min(w, IMG_MAX, max(px, 64)))
    if path.endswith('.gif'):
        # GIF animado: mantido como está (já é leve)
        import shutil
        shutil.copyfile(path, out)
        return out, w
    else:
        cmd = ['convert', path, '-resize', f'{target}x>', '-strip', '-quality', '82',
               '-define', 'webp:method=6', '-define', 'webp:alpha-quality=90', out]
    subprocess.run(cmd, check=True)
    return out, target


def do_video(path, px):
    out = out_path(path)
    if os.path.exists(out):
        return out, 0
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height', '-of', 'csv=p=0', path], capture_output=True, text=True)
    w, h = map(int, r.stdout.strip().split(','))
    target = int(min(w, max(px, 480)))
    # limita o lado maior
    if max(target, target * h / w) > VID_MAX:
        target = int(VID_MAX if w >= h else VID_MAX * w / h)
    target -= target % 2
    tmp = out + '.tmp.mp4'
    subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', path, '-an',
                    '-vf', f'scale={target}:-2', '-c:v', 'libx264', '-preset', 'slow', '-crf', '26',
                    '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, out)
    return out, target


def main():
    os.chdir(ROOT)
    imgs = {p: px for p, px in need.items() if not p.endswith('.mp4')}
    vids = {p: px for p, px in need.items() if p.endswith('.mp4')}
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda kv: do_image(*kv), imgs.items()))
    for p, px in vids.items():  # ffmpeg já usa vários núcleos
        do_video(p, px)

    def size(paths):
        return sum(os.path.getsize(p) for p in paths if os.path.exists(p)) / 1e6
    print(f'imagens: {len(imgs)}  {size(imgs):.0f} MB -> {size(map(out_path, imgs)):.0f} MB')
    print(f'vídeos:  {len(vids)}  {size(vids):.0f} MB -> {size(map(out_path, vids)):.0f} MB')


if __name__ == '__main__':
    main()
