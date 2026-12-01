// Service worker: guarda a app e os dados no telemovel para funcionar sem internet.
// Mude a versao sempre que actualizar os dados (en1_alertas.json) para forcar a actualizacao.
const CACHE = "estrada-segura-v2";
const FILES = ["./", "index.html", "manifest.webmanifest", "dados/en1_alertas.json", "icone-192.png", "icone-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

// Primeiro a copia guardada (funciona offline); se houver rede, actualiza a copia em segundo plano.
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  e.respondWith(
    caches.match(e.request, { ignoreSearch: true }).then(cached => {
      const net = fetch(e.request).then(res => {
        if (res.ok && new URL(e.request.url).origin === location.origin) {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put(e.request, copy));
        }
        return res;
      }).catch(() => cached);
      return cached || net;
    })
  );
});
