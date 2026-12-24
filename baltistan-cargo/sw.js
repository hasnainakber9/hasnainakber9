// Offline support. Pages and scripts load from the network when it answers quickly,
// and from the last saved copy when it does not, so prices and booking keep working
// through data cuts. Bump VERSION to drop old copies.
const VERSION = "bc-v3";
const PRECACHE = ["/", "/styles.css", "/home.css", "/config.js", "/core.js", "/i18n.js", "/app.js", "/manifest.webmanifest", "/icon.svg", "/icon-192.png", "/address", "/address.js"];
const NETWORK_WAIT_MS = 4000; // on a weak 2G signal, fall back to the saved copy instead of hanging

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

function fromCache(req) {
  // "/?lang=ur" and "/" are the same page.
  return caches.match(req, { ignoreSearch: req.mode === "navigate" });
}

async function networkFirst(req) {
  const cache = await caches.open(VERSION);
  const network = fetch(req).then((res) => {
    // Only keep good same-site answers; a login prompt (401) is never saved.
    if (res.ok && res.type === "basic") cache.put(req, res.clone());
    return res;
  });
  const timeout = new Promise((resolve) => setTimeout(resolve, NETWORK_WAIT_MS));
  try {
    const first = await Promise.race([network, timeout]);
    if (first) return first;
    return (await fromCache(req)) || (await network);
  } catch {
    const saved = await fromCache(req);
    if (saved) return saved;
    throw new Error("offline and not saved");
  }
}

async function fontCacheFirst(req) {
  const saved = await caches.match(req);
  if (saved) return saved;
  const res = await fetch(req);
  (await caches.open(VERSION)).put(req, res.clone());
  return res;
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin === location.origin) e.respondWith(networkFirst(req));
  else if (url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com") e.respondWith(fontCacheFirst(req));
});
