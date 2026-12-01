// رقم النسخة يتغير تلقائياً عند تشغيل tools/build.py
const VERSION = 'tahsili-a139e404';
// أضف هنا اسم صفحة كل مادة جديدة بدون .html (مثل './chemistry')
const PAGES = ['./physics', './chemistry', './math'];
const FILES = ['./', ...PAGES, './manifest.json', './icon-192.png', './icon-512.png'];

// Cloudflare يحوّل الروابط (مثل chemistry.html إلى chemistry)؛ نزيل علامة التحويل قبل الحفظ والعرض
async function clean(res) {
  if (!res || !res.redirected) return res;
  const body = await res.blob();
  return new Response(body, { status: res.status, statusText: res.statusText, headers: res.headers });
}

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const cache = await caches.open(VERSION);
    for (const f of FILES) {
      try {
        let r = await clean(await fetch(f, { cache: 'reload' }));
        // GitHub Pages لا يدعم الروابط بدون .html ، فنجرب الاسم مع .html
        if (!r.ok && PAGES.includes(f)) r = await clean(await fetch(f + '.html', { cache: 'reload' }));
        if (r.ok) await cache.put(f, r);
      } catch (err) {}
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)));
    await self.clients.claim();
  })());
});

function keyFor(req) {
  const u = new URL(req.url);
  let p = u.pathname.replace(/\/index\.html$/, '/').replace(/\.html$/, '');
  return u.origin + p;
}

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || !e.request.url.startsWith(self.location.origin)) return;
  e.respondWith((async () => {
    const cache = await caches.open(VERSION);
    const key = keyFor(e.request);
    const cached = await cache.match(key);
    const net = fetch(e.request).then(clean).then(res => {
      if (res && res.ok) cache.put(key, res.clone());
      return res;
    }).catch(() => cached);
    return cached || net;
  })());
});
