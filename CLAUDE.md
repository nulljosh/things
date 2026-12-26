# Things

Static page for things.jaybulb.com: everything Joshua uses.

- The list lives in `things.json` (shelves, items, icon paths). `index.html` is generated: edit `things.json` or `tools/page.html`, then `python3 tools/build.py`. Counts in the title, hero and facts come from the list.
- Icons: one transparent WebP per item in `images/icons/` (Higgsfield, GPT Image 2.6, high, transparent bg: "Photoreal 3D product render, soft even studio lighting, three-quarter view, no text, no logos"), cropped to the object and 2x for a ~110px box. build.py sizes each by visual area so tall and wide objects look equal.
- Book covers are JPGs in `images/`. Styles: `brand/tokens.css` (copy of the portfolio's) plus the page's own CSS. White and cool greys, bulb yellow accent; no beige.
- Deploy: `npx wrangler deploy`. jaybulb.com/things.html redirects here.
- Books sync with Goodreads: `python3 tools/goodreads.py` (adds books with covers, tags currently-reading, rebuilds). Full shelves need the Goodreads profile public to "anyone"; until then only currently-reading syncs. Since 1.11.0 the shelf is hand-picked: the sync adds every currently-reading book and tags them all, so check the list before publishing.
