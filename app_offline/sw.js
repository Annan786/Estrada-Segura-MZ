// Service worker: guarda a app e os dados no telemovel para funcionar sem internet.
// Mude a versao sempre que actualizar os dados (en1_alertas.json) para forcar a actualizacao.
const CACHE = "estrada-segura-v5";
const FILES = ["./", "index.html", "manifest.webmanifest", "dados/en1_alertas.json", "icone-192.png", "icone-512.png"];

// cache: "reload" ignora a cache HTTP do browser (o GitHub Pages guarda ficheiros 10 min) e vai buscar a versao nova
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

// Com rede: vai buscar a versao mais recente e guarda-a. Sem rede (ou rede lenta): usa a copia guardada.
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  if (url.origin !== location.origin) return;
  e.respondWith((async () => {
    const cached = await caches.match(e.request, { ignoreSearch: true });
    const net = fetch(url.href, { cache: "no-cache" }).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
      return res;
    });
    if (!cached) return net;
    // espera ate 3 s pela rede; se nao responder, mostra a copia guardada (a viagem nao fica a espera da rede)
    const timeout = new Promise(r => setTimeout(() => r(cached), 3000));
    try { return await Promise.race([net, timeout]); } catch (err) { return cached; }
  })());
});
