// 電波がなくてもアプリを開けるようにする（Service Worker）
// ・アプリのページは、まず新しいものを取りにいき、取れないとき（3秒で返事がないときも）は保存してあるものを出す
// ・記録の送り先（script.google.com など、ほかのサイト）は、一切保存しない
const CACHE_NAME = "benkyo-kid-app-v1";
const APP_FILES = ["./", "./index.html", "./manifest.webmanifest"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE_NAME).then(c => c.addAll(APP_FILES)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

function fromNetwork(req) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("timeout")), 3000);
    fetch(req).then(res => { clearTimeout(timer); resolve(res); }, err => { clearTimeout(timer); reject(err); });
  });
}

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return; // ほかのサイトはそのまま通す
  e.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME);
    try {
      const res = await fromNetwork(req);
      if (res && res.ok) cache.put(req.mode === "navigate" ? "./index.html" : req, res.clone());
      return res;
    } catch (err) {
      const hit = await cache.match(req, { ignoreSearch: true }) || (req.mode === "navigate" ? await cache.match("./index.html") : null);
      if (hit) return hit;
      throw err;
    }
  })());
});
