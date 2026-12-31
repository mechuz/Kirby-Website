/* Daily Rounds service worker. Built from templates/rounds-sw.js by build.py.
   Keeps only the app's own public files (page shell, scripts, styles, icons) so it
   opens fast and shows a clear message offline. It never handles requests to the
   database, so no checklist, finding or resident information is stored here. */
const CACHE = "daily-rounds-47083ed5f9";
const PAGES = ["/rounds/", "/rounds/demo/"];
const ASSETS = ["/assets/css/mock-survey.css?v=999c5ba1", "/assets/css/rounds-kirby.css?v=caa48af9", "/assets/fonts/outfit-400.ttf", "/assets/fonts/outfit-500.ttf", "/assets/fonts/outfit-600.ttf", "/assets/fonts/outfit-700.ttf", "/assets/img/favicon-32.png", "/assets/img/kirby-mark.png", "/assets/img/mock-survey-180.png", "/assets/img/mock-survey-192.png", "/assets/js/mock-survey-config.js?v=3e3686b6", "/assets/js/mock-survey.js?v=a4c4c2d3", "/assets/js/rounds-demo-backend.js?v=d179741c", "/assets/js/vendor/supabase-2.119.2.js", "/rounds/manifest.webmanifest"];
const KNOWN = new Set(ASSETS);
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(PAGES.concat(ASSETS).map(u => new Request(u, {cache:"reload"})))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("daily-rounds-") && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== self.location.origin) return;
  if (req.mode === "navigate") {
    if (!PAGES.includes(url.pathname)) return;
    // Newest page first; the saved copy only when the network fails or is very slow.
    e.respondWith(new Promise((resolve, reject) => {
      const saved = () => caches.match(url.pathname, {cacheName: CACHE});
      const timer = setTimeout(() => saved().then(r => { if (r) resolve(r); }), 4000);
      fetch(req).then(r => { clearTimeout(timer); resolve(r); },
        err => { clearTimeout(timer); saved().then(r => r ? resolve(r) : reject(err)); });
    }));
    return;
  }
  if (KNOWN.has(url.pathname + url.search)) {
    e.respondWith(caches.match(req, {cacheName: CACHE}).then(r => r || fetch(req)));
  }
});
