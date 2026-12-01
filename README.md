# Portfólio — Bruno Gonzalez

Site do portfólio (elgonzalez.me), remontado a partir do Readymag.

## Estrutura

- `index.html` — o site (gerado; não editar à mão)
- `assets/` — `site.css` e `site.js`
- `site-media/` — fotos (WebP) e vídeos (MP4) otimizados, usados pelo site
- `media/` — originais em resolução máxima (backup, não vão para o ar)
- `readymag-backup/` — dados exportados do Readymag (textos, posições, layout)
- `tools/build.py` — gera o `index.html` a partir dos dados do Readymag
- `tools/optimize.py` — gera `site-media/` a partir de `media/`
- `vercel.json` — publicação na Vercel (só `index.html`, `assets/` e `site-media/`)

## Atualizar o site

```
python3 tools/optimize.py   # só se mudar alguma mídia
python3 tools/build.py      # gera o index.html
```

Ao enviar para a ramificação `main` do GitHub, a Vercel publica sozinha.
