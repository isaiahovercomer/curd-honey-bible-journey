/* Cache only the shell eagerly; cards are saved as they are viewed.
   search-index.json is left to the browser HTTP cache so updates and the page's own no-cache fetch behave as before. */
const CACHE = 'curd-honey-v1.0.4';
const SHELL = ['./', './index.html', './assets/logo.png'];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => Promise.all(
    SHELL.map(url => fetch(url, {cache: 'reload'}).then(response => {
      if (response.status !== 200) throw new Error('Shell request failed');
      return cache.put(url, response);
    }))
  )).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('curd-honey-') && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  if (request.mode === 'navigate') {
    event.respondWith(fetch(request, {cache: 'no-cache'}).then(response => {
      if (response.status === 200 && (url.pathname === '/' || url.pathname.endsWith('/index.html'))) {
        const copy = response.clone();
        event.waitUntil(caches.open(CACHE).then(cache => cache.put('./index.html', copy)));
      }
      if (!response.ok) throw new Error('Navigation failed');
      return response;
    }).catch(() => caches.match('./index.html')));
    return;
  }
  if (/\/(cards|assets)\//.test(url.pathname)) {
    event.respondWith(caches.open(CACHE).then(async cache => {
      const cached = await cache.match(request);
      if (cached) return cached;
      const response = await fetch(request);
      if (response.status === 200) await cache.put(request, response.clone());
      return response;
    }));
  }
});
