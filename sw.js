/* Online4Tech PWA Service Worker — Network-First for HTML/JSON, Stale-While-Revalidate for static assets */
const CACHE_NAME = 'o4t-pwa-v2';
const MAX_STATIC_ENTRIES = 120;
const SCOPE_PATH = self.location.pathname.replace(/sw\.js$/i, '');

const CORE_ASSETS = [
  SCOPE_PATH,
  SCOPE_PATH + 'index.html',
  SCOPE_PATH + 'library.html',
  SCOPE_PATH + 'plugins/index.html',
  SCOPE_PATH + 'store/index.html',
  SCOPE_PATH + 'assets/site-logo.svg',
  SCOPE_PATH + 'assets/site-header.css?v=6',
  SCOPE_PATH + 'assets/site-header.js?v=6',
  SCOPE_PATH + 'css/search.css?v=2',
  SCOPE_PATH + 'js/search.js?v=4'
];

async function trimCache(cacheName, maxEntries) {
  const cache = await caches.open(cacheName);
  const keys = await cache.keys();
  if (keys.length <= maxEntries) return;
  const excess = keys.length - maxEntries;
  await Promise.all(keys.slice(0, excess).map((req) => cache.delete(req)));
}

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(CORE_ASSETS).catch(() => {}))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  const isJson = /\.json$/i.test(url.pathname);
  const isDocOrData =
    req.mode === 'navigate' ||
    /\.html?$/i.test(url.pathname) ||
    isJson ||
    url.pathname.endsWith('/');

  if (isDocOrData) {
    // Network-first so automated feed/catalog updates are always fresh, with offline fallback
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
          }
          return res;
        })
        .catch(() =>
          caches.match(req).then((cached) => {
            if (cached) return cached;
            if (isJson) {
              return new Response(JSON.stringify({ error: 'offline' }), {
                status: 503,
                headers: { 'Content-Type': 'application/json; charset=utf-8' }
              });
            }
            return caches.match(SCOPE_PATH + 'index.html');
          })
        )
    );
    return;
  }

  // Stale-while-revalidate for CSS, JS, SVG, images
  if (/\.(css|js|svg|png|jpe?g|webp|ico|woff2?)$/i.test(url.pathname)) {
    event.respondWith(
      caches.match(req).then((cached) => {
        const net = fetch(req)
          .then((res) => {
            if (res && res.ok) {
              const copy = res.clone();
              caches.open(CACHE_NAME)
                .then((cache) => cache.put(req, copy))
                .then(() => trimCache(CACHE_NAME, MAX_STATIC_ENTRIES))
                .catch(() => {});
            }
            return res;
          })
          .catch(() => cached);
        return cached || net;
      })
    );
  }
});
