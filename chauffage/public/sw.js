const C = 'chauffage-v1', FILES = ['/', '/app.js', '/manifest.json', '/icon.svg'];
self.addEventListener('install', e => e.waitUntil(caches.open(C).then(c => c.addAll(FILES))));
self.addEventListener('fetch', e => {
  if (new URL(e.request.url).pathname.startsWith('/api/')) return; // jamais en cache
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
