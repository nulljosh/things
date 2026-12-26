#!/usr/bin/env python3
"""Build index.html from things.json. Run after editing the list: python3 tools/build.py

Icons are sized by visual area, not by box: a tall phone and a wide keyboard get the same amount of ink, so no
object looks smaller than its neighbours. Counts in the title, hero and facts come from the list itself."""
import json, os, re, struct, html, datetime, hashlib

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

BOOK_AREA, BOOK_W, BOOK_H = 11200, 100, 144

def icon_dims(path, scale=1):   # scale: a group of things needs more room than one
    w, h = webp_size(os.path.join(ROOT, path))
    s = (AREA / (w * h)) ** .5 * scale
    s = min(s, MAX_W / w, MAX_H / h)
    return round(w * s), round(h * s)

def cover_dims(path):
    """A cover's own shape, sized so every book looks about the same distance away."""
    b = open(os.path.join(ROOT, path), 'rb').read()
    if path.endswith('.svg'):
        w, h = map(float, re.search(rb'viewBox="0 0 ([\d.]+) ([\d.]+)"', b).groups())
    else:
        i = 2
        while not 0xC0 <= b[i + 1] <= 0xC3:
            i += 2 + int.from_bytes(b[i + 2:i + 4], 'big')
        h, w = struct.unpack('>HH', b[i + 5:i + 9])
    s = min((BOOK_AREA / (w * h)) ** .5, BOOK_W / w, BOOK_H / h)
    return round(w * s), round(h * s)

def ver(path):
    """path?v=hash, so a changed file gets a new URL and an unchanged one stays cached."""
    return f"{path}?v={hashlib.md5(open(os.path.join(ROOT, path), 'rb').read()).hexdigest()[:8]}"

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
            w, h = cover_dims(it['img']) if it.get('img') else (90, 136)
            cover = (f'<img class="cover" src="{ver(it["img"])}" alt="" width="{w}" height="{h}" loading="lazy" decoding="async">' if it.get('img')
                     else f'<span class="cover blank" style="width:{w}px;height:{h}px">{e(it["name"])}</span>')
            out.append(f'<li><div class="stand"><span class="book">{now}{cover}</span></div><b>{e(it["name"])}</b>{by}</li>')
        else:
            w, h = icon_dims(it['img'], it.get('scale', 1))
            tag, end = (f'a class="tile" href="{e(it["url"])}" aria-label="{e(it["name"])}, the project"', 'a') if it.get('url') else ('div class="tile"', 'div')
            out.append(f'<li><{tag}><img src="{ver(it["img"])}" alt="" width="{w}" height="{h}" loading="lazy" decoding="async"></{end}><b>{e(it["name"])}</b>{by}</li>')
    out += ['</ul>', '</section>']
    return '\n'.join(out)

def main():
    data = json.load(open(os.path.join(ROOT, 'things.json')))
    total = sum(len(s['items']) for s in data)
    books = sum(len(s['items']) for s in data if s['shelf'] == 'Books')
    now = sum(bool(it.get('reading')) for s in data if s['shelf'] == 'Books' for it in s['items'])
    brands = len({it['by'] for s in data if s['shelf'] != 'Books' for it in s['items'] if it.get('by')})
    # the objects that float around the headline: icon, x%, y%, depth 1-3, size px, tilt deg, then x%, y%, size on a phone (None: not on phones)
    sky = [('mac-mini-m4', 9, 14, 2, 118, -6, (17, 17, 84)), ('acoustic-guitar', 90, 25, 3, 138, 8, (85, 18, 54)), ('yeti', 12, 68, 3, 104, 4, (15, 88, 50)),
           ('apple-watch-ultra', 88, 67, 2, 96, -8, (51, 17, 56)), ('992', 5.5, 42, 1, 92, 10, None), ('classic-pencils', 95, 48, 1, 78, -14, None),
           ('yankees-cap', 23, 21, 1, 74, 6, None), ('studio3', 71, 86, 1, 84, 12, None), ('notebook', 29, 88, 2, 80, -10, (49, 89, 56)),
           ('pinocchio-puppet', 76, 17, 1, 70, -4, None), ('tortoise-shell-rounds', 50, 93, 1, 84, 0, None), ('air96-v2', 91, 88, 2, 120, -6, (82, 89, 88))]
    def float_img(i, n, x, y, d, w, r, ph):
        W, H = webp_size(os.path.join(ROOT, f'images/icons/{n}.webp'))
        phone = f';--px:{ph[0]}%;--py:{ph[1]}%;--pw:{ph[2]}px' if ph else ''
        return (f'<img class="float d{d}{" ph" if ph else ""}" src="{ver(f"images/icons/{n}.webp")}" alt="" width="{w}" height="{round(w * H / W)}" '
                f'style="--x:{x}%;--y:{y}%;--w:{w}px;--ar:{H / W:.3f};--r:{r}deg;--dl:-{i * 1.7 % 6:.1f}s{phone}">')
    sky_html = '\n'.join(float_img(i, *f) for i, f in enumerate(sky))
    nav = ''.join(f'<a href="#{slug(s["shelf"])}">{e(s["shelf"])}</a>' for s in data)
    shelves = '\n'.join(shelf(i + 1, s) for i, s in enumerate(data))
    page = open(os.path.join(ROOT, 'tools', 'page.html')).read()
    for k, v in {'TOTAL': str(total), 'SHELVES': str(len(data)), 'BOOKS': str(books), 'BRANDS': str(brands), 'BOOKLINE': f'books, {now} on the go' if now else 'books',
                 'TOKENS': ver('brand/tokens.css'), 'OG': ver('pwa/og-image.jpg'), 'NAV': nav, 'SKY': sky_html, 'LIST': shelves,
                 'VERSION': open(os.path.join(ROOT, 'VERSION')).read().strip(),
                 'UPDATED': datetime.date.today().strftime('%-d %b %Y')}.items():
        page = page.replace('{{' + k + '}}', v)
    open(os.path.join(ROOT, 'index.html'), 'w').write(page)
    print(f'index.html: {total} things on {len(data)} shelves')

if __name__ == '__main__':
    main()
