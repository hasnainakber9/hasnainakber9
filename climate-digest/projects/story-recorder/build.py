"""Join the parts into one page. `python3 build.py` writes site/ (the installable page: works
offline once opened) and preview.html (one file, for a private preview)."""
import base64, hashlib, json, os, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
read = lambda f: open(os.path.join(HERE, f), encoding="utf-8").read()
js = "\n".join(read(f) for f in ("words.js", "core.js", "app.js"))
assert "</script" not in js.lower().replace("<\\/script", "")


def page(head):
    return f"""<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Story recorder</title>
<meta name="description" content="Record elders' stories and words in a small language. Asks for consent first. Works without internet.">
{head}<style>
{read("style.css")}</style>
</head>
<body>
<header id="top"></header>
<main id="main"></main>
<div id="toast" role="alert" dir="auto"></div>
<script>
{js}
</script>
</body>
</html>
"""


def icon(size):
    """A flame-coloured dot on dark blue, the same mark as in the page."""
    rows = b""
    for y in range(size):
        rows += b"\0"
        for x in range(size):
            d = ((x - size / 2 + .5) ** 2 + (y - size / 2 + .5) ** 2) ** .5 / size
            a = max(0, min(1, (.26 - d) * size))
            rows += bytes(round(p * a + q * (1 - a)) for p, q in zip((255, 122, 69), (20, 32, 46)))
    chunk = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


out = os.path.join(HERE, "site"); os.makedirs(out, exist_ok=True)
html = page('<link rel="manifest" href="manifest.webmanifest">\n<link rel="icon" href="icon-192.png">\n<link rel="apple-touch-icon" href="icon-192.png">\n<meta name="theme-color" content="#14202e">\n')
manifest = json.dumps({"name": "Story recorder", "short_name": "Stories", "start_url": "./", "scope": "./", "display": "standalone", "background_color": "#14202e", "theme_color": "#14202e",
                       "icons": [{"src": f"icon-{s}.png", "sizes": f"{s}x{s}", "type": "image/png", "purpose": p} for s in (192, 512) for p in ("any", "maskable")]}, indent=1)
version = hashlib.sha256((html + manifest).encode()).hexdigest()[:12]
sw = f"""// Keeps a copy of the page on the phone, so it opens without a signal.
const V = "stories-{version}", FILES = ["./", "index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png"];
self.addEventListener("install", e => e.waitUntil(caches.open(V).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith("stories-") && x !== V).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {{ if (e.request.method === "GET" && new URL(e.request.url).origin === location.origin) e.respondWith(caches.match(e.request, {{ ignoreSearch: true }}).then(r => r || fetch(e.request))); }});
"""
for name, body in (("index.html", html), ("manifest.webmanifest", manifest), ("sw.js", sw)):
    open(os.path.join(out, name), "w", encoding="utf-8").write(body)
for s in (192, 512): open(os.path.join(out, f"icon-{s}.png"), "wb").write(icon(s))
open(os.path.join(HERE, "preview.html"), "w", encoding="utf-8").write(page('<meta name="claude:search" content="A phone page for recording elders telling stories in a small language, set up for Balti. It asks for consent first, records stories and 100 words, helps to write them down line by line, and saves everything as one zip file with WAV, ELAN and table files. In English and Urdu.">\n'))
print("site", len(html) // 1024, "KB, version", version)
