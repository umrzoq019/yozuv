// Offline support for the yozuv app: the converter runs in the page, so caching these files is enough.
// Network first (updates arrive at once), the cache when offline. /api and /mcp are never cached.
const CACHE = "yozuv-v11";
const FILES = ["/", "/app/", "/yozuv/index.js", "/yozuv/cyrillic-words.js", "/yozuv/brands.js", "/files.js", "/vendor/fflate.js",
  "/converter.js", "/converter.css", "/i18n.js", "/downloads.js", "/icon.svg",
  "/manifest.webmanifest",
  "/icon-192.png", "/icon-512.png", "/apple-touch-icon.png", "/icon.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.startsWith("/api") || url.pathname.startsWith("/mcp")) return;
  const key = e.request.mode === "navigate" ? url.pathname : e.request;   // /app/?text=… still opens offline
  e.respondWith(
    fetch(e.request)
      .then((res) => {
        if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(key, copy)); }
        return res;
      })
      .catch(() => caches.match(key, { ignoreSearch: true }).then((hit) => hit || caches.match("/app/")))
  );
});
