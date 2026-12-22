// PK-64: PatiKap service worker
// Sayfalar ve API için önce ağ, ağ yoksa son kaydedilen hâl. Statik dosyalar için önce önbellek.
const SURUM = "patikap-v68";
const KABUK = ["/", "/harita", "/veteriner", "/gonullu", "/etki", "/static/img/ikon-192.png"];

self.addEventListener("install", (olay) => {
  olay.waitUntil(caches.open(SURUM).then((c) => c.addAll(KABUK)).catch(() => {}));
  self.skipWaiting();
});

self.addEventListener("activate", (olay) => {
  olay.waitUntil(caches.keys().then((adlar) =>
    Promise.all(adlar.filter((a) => a !== SURUM).map((a) => caches.delete(a)))));
  self.clients.claim();
});

self.addEventListener("fetch", (olay) => {
  const istek = olay.request;
  if (istek.method !== "GET") return;                       // bildirimler, girişler hiçbir zaman önbelleğe girmez
  const url = new URL(istek.url);
  if (url.origin !== location.origin) return;
  if (istek.headers.get("Authorization")) return;             // kişiye özel yanıtlar önbelleğe alınmaz
  if (url.pathname.startsWith("/api/panel") || url.pathname.startsWith("/api/auth")) return;

  if (url.pathname.startsWith("/static/")) {
    olay.respondWith(caches.match(istek).then((kayit) => kayit || fetch(istek).then((yanit) => {
      if (yanit.ok) caches.open(SURUM).then((c) => c.put(istek, yanit.clone()));
      return yanit;
    })));
    return;
  }
  olay.respondWith(fetch(istek).then((yanit) => {
    if (yanit.ok) { const kopya = yanit.clone(); caches.open(SURUM).then((c) => c.put(istek, kopya)); }
    return yanit;
  }).catch(() => caches.match(istek).then((kayit) => kayit || caches.match("/"))));
});

// Bildirime dokununca ilgili sayfayı aç
self.addEventListener("notificationclick", (olay) => {
  olay.notification.close();
  olay.waitUntil(self.clients.openWindow(olay.notification.data?.url || "/veteriner"));
});
