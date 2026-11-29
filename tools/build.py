#!/usr/bin/env python3
"""Build index.html from things.json. Run after editing the list: python3 tools/build.py

Icons are sized by visual area, not by box: a tall phone and a wide keyboard get the same amount of ink, so no
object looks smaller than its neighbours. Counts in the title, hero and facts come from the list itself."""
import json, os, struct, html, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AREA, MAX_W, MAX_H = 104 * 76, 150, 112   # css px

def webp_size(path):
    b = open(path, 'rb').read(30)
    kind = b[12:16]
    if kind == b'VP8X':
        return 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little')
    if kind == b'VP8 ':
        w, h = struct.unpack('<HH', b[26:30]); return w & 0x3fff, h & 0x3fff
    if kind == b'VP8L':
        n = int.from_bytes(b[21:25], 'little'); return (n & 0x3fff) + 1, ((n >> 14) & 0x3fff) + 1
    raise ValueError(path)

def icon_dims(path):
    w, h = webp_size(os.path.join(ROOT, path))
    s = (AREA / (w * h)) ** .5
    s = min(s, MAX_W / w, MAX_H / h)
    return round(w * s), round(h * s)

e = lambda t: html.escape(t, quote=True)
slug = lambda t: ''.join(c if c.isalnum() else '-' for c in t.lower()).strip('-')

def shelf(i, sh):
    items, books = sh['items'], sh['shelf'] == 'Books'
    out = [f'<section class="shelf{" books" if books else ""}" id="{slug(sh["shelf"])}" aria-labelledby="h-{slug(sh["shelf"])}">',
           f'<header class="shelf-head"><span class="num">{i:02d}</span><h2 id="h-{slug(sh["shelf"])}">{e(sh["shelf"])}</h2>'
           f'<span class="count">{len(items)} {"thing" if len(items) == 1 else "things"}</span></header>', '<ul class="grid">']
    for it in items:
        by = f'<span>{e(it["by"])}</span>' if it.get('by') else ''
        if books:
            now = '<i class="now">Reading now</i>' if it.get('reading') else ''
            cover = (f'<img class="cover" src="{it["img"]}" alt="" width="90" height="136" loading="lazy" decoding="async">' if it.get('img')
                     else f'<span class="cover blank">{e(it["name"])}</span>')
            out.append(f'<li>{now}{cover}<b>{e(it["name"])}</b>{by}</li>')
        else:
            w, h = icon_dims(it['img'])
            out.append(f'<li><div class="tile"><img src="{it["img"]}" alt="" width="{w}" height="{h}" loading="lazy" decoding="async"></div><b>{e(it["name"])}</b>{by}</li>')
    out += ['</ul>', '</section>']
    return '\n'.join(out)

def main():
    data = json.load(open(os.path.join(ROOT, 'things.json')))
    total = sum(len(s['items']) for s in data)
    books = sum(len(s['items']) for s in data if s['shelf'] == 'Books')
    brands = len({it['by'] for s in data if s['shelf'] != 'Books' for it in s['items'] if it.get('by')})
    # the objects that float around the headline: (icon, x%, y%, depth 1-3, size px, tilt deg)
    sky = [('mac-mini-m4', 8, 11, 2, 118, -6), ('acoustic-guitar', 88, 22, 3, 150, 8), ('yeti', 18, 66, 3, 108, 4),
           ('apple-watch-ultra', 87, 62, 2, 96, -8), ('992', 4, 44, 1, 92, 10), ('classic-pencils', 95, 47, 1, 78, -14),
           ('yankees-cap', 29, 12, 1, 74, 6), ('studio3', 70, 84, 1, 84, 12), ('notebook', 30, 86, 2, 80, -10),
           ('pinocchio-puppet', 68, 10, 1, 78, -4), ('tortoise-shell-rounds', 50, 92, 1, 84, 0), ('air96-v2', 92, 82, 2, 120, -6)]
    sky_html = '\n'.join(f'<img class="float d{d}{" mid" if 20 < y < 80 else ""}" src="images/icons/{n}.webp" alt="" style="--x:{x}%;--y:{y}%;--w:{w}px;--r:{r}deg;--dl:-{i * 1.7 % 6:.1f}s">'
                         for i, (n, x, y, d, w, r) in enumerate(sky))
    nav = ''.join(f'<a href="#{slug(s["shelf"])}">{e(s["shelf"])}</a>' for s in data)
    shelves = '\n'.join(shelf(i + 1, s) for i, s in enumerate(data))
    page = open(os.path.join(ROOT, 'tools', 'page.html')).read()
    for k, v in {'TOTAL': str(total), 'SHELVES': str(len(data)), 'BOOKS': str(books), 'BRANDS': str(brands),
                 'NAV': nav, 'SKY': sky_html, 'LIST': shelves,
                 'VERSION': open(os.path.join(ROOT, 'VERSION')).read().strip(),
                 'UPDATED': datetime.date.today().strftime('%-d %b %Y')}.items():
        page = page.replace('{{' + k + '}}', v)
    open(os.path.join(ROOT, 'index.html'), 'w').write(page)
    print(f'index.html: {total} things on {len(data)} shelves')

if __name__ == '__main__':
    main()
