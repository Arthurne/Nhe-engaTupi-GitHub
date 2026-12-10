/* Service Worker Nhe'engaTupi — cache seguro apenas de assets públicos e áudios validados (sem PII/CSRF). */

const SHELL_CACHE = "nheengatupi-shell-v2";
const AUDIO_CACHE = "nheengatupi-audio-v1";

const SHELL_ASSETS = [
  "/static/css/main.css",
  "/static/js/app.js",
  "/static/js/htmx.min.js",
  "/static/js/offline.js",
  "/manifest.webmanifest"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  const allowed = new Set([SHELL_CACHE, AUDIO_CACHE]);
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => !allowed.has(key)).map((key) => caches.delete(key)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") {
    return;
  }

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) {
    return;
  }

  // Nunca armazena páginas HTML autenticadas ou com token CSRF em cache compartilhado.
  if (url.pathname.startsWith("/audio/") && url.pathname.endsWith("/stream")) {
    event.respondWith(
      caches.open(AUDIO_CACHE).then(async (cache) => {
        const cached = await cache.match(request);
        if (cached) {
          return cached;
        }
        return fetch(request);
      })
    );
    return;
  }

  if (url.pathname.startsWith("/static/") || url.pathname === "/manifest.webmanifest") {
    event.respondWith(
      caches.open(SHELL_CACHE).then(async (cache) => {
        const cached = await cache.match(request);
        if (cached) {
          return cached;
        }
        const networkResp = await fetch(request);
        if (networkResp.ok) {
          cache.put(request, networkResp.clone());
        }
        return networkResp;
      })
    );
  }
});
