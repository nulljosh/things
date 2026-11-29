#!/usr/bin/env python3
"""Sync the Books shelf with Goodreads (user 62164337), then rebuild: python3 tools/goodreads.py

Shelves come from the RSS feed (review/list_rss) when the Goodreads profile is public to "anyone". While it is
members-only, the feed 404s and the shelf lists ask for a sign-in, so it falls back to the public profile page, which
shows what is currently being read. Books Goodreads knows are added with their covers; books on Goodreads' currently-reading
shelf get "reading": true (the page marks them). Hand-added books stay."""
import json, os, re, html, subprocess, sys, urllib.request, xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER = '62164337'
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15'}
SHELVES = ['currently-reading', 'read']

def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b''

def from_rss(shelf):
    code, body = get(f'https://www.goodreads.com/review/list_rss/{USER}?shelf={shelf}&per_page=200')
    if code != 200 or b'<rss' not in body[:400]:
        return None
    out = []
    for it in ET.fromstring(body).iter('item'):
        f = lambda k: (it.findtext(k) or '').strip()
        out.append({'name': html.unescape(f('title')), 'by': html.unescape(f('author_name')),
                    'cover': f('book_large_image_url') or f('book_image_url'), 'id': f('book_id')})
    return out

def from_profile():
    code, body = get(f'https://www.goodreads.com/user/show/{USER}')
    if code != 200:
        sys.exit(f'Goodreads profile returned {code}')
    s = body.decode('utf-8', 'replace')
    box = s[s.find('id="currentlyReadingReviews"'):]
    box = box[:box.find('bigBoxBottom')]
    out = []
    for m in re.finditer(r'<img alt="[^"]*" src="([^"]+)".*?class="bookTitle" href="/book/show/(\d+)[^"]*">([^<]+)</a>.*?class="authorName"[^>]*>([^<]+)</a>', box, re.S):
        cover, bid, title, author = m.groups()
        out.append({'name': html.unescape(title).strip(), 'by': html.unescape(author).strip(), 'cover': cover, 'id': bid})
    return out

def big_cover(url):
    return re.sub(r'\._S[XY]\d+_', '', url)   # drop the thumbnail size suffix for the full cover

def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:60]

def key(t):
    return re.sub(r'[^a-z0-9]', '', re.split(r'[:(]', t.lower())[0])

def main():
    found = {s: from_rss(s) for s in SHELVES}
    if found['currently-reading'] is None:
        print('Goodreads feed is closed (profile not public to "anyone"); using the public profile, currently reading only.')
        found = {'currently-reading': from_profile(), 'read': []}
    data = json.load(open(os.path.join(ROOT, 'things.json')))
    books = next(s for s in data if s['shelf'] == 'Books')['items']
    have = {key(b['name']): b for b in books}
    reading = {key(b['name']) for b in found['currently-reading']}
    added = 0
    for b in found['currently-reading'] + found['read']:
        k = key(b['name'])
        if k in have:
            continue
        name = re.sub(r'\s*\([^)]*#?\d*\)$', '', b['name']).strip()   # drop "(Series, #2)"
        path = f'images/{slug(name)}.jpg'
        code, img = get(big_cover(b['cover']))
        if code == 200 and img:
            open(os.path.join(ROOT, path), 'wb').write(img)
        else:
            path = None
        item = {'name': name, 'by': b['by'], 'img': path, 'goodreads': b['id']}
        books.insert(0, item); have[k] = item; added += 1
    for b in books:
        b.pop('reading', None)
        if key(b['name']) in reading:
            b['reading'] = True
    books.sort(key=lambda b: not b.get('reading'))   # reading now comes first, the rest keep their order
    json.dump(data, open(os.path.join(ROOT, 'things.json'), 'w'), indent=1, ensure_ascii=False)
    print(f'Goodreads: {len(reading)} reading now, {added} added, {len(books)} books on the shelf')
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build.py')], check=True)

if __name__ == '__main__':
    main()
