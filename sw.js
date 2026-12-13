const CACHE_NAME = 'journal-pwa-v76.12.3.1';
const APP_SHELL = [
  '/index.html',
  '/manifest.json',
  '/icon-192.png',
  '/icon-512.png'
];

function openAppCache() {
  return caches.open(CACHE_NAME);
}

function refreshAppDocument() {
  return fetch('/index.html', {
    cache: 'no-store',
    credentials: 'same-origin'
  }).then(async response => {
    const responseUrl = new URL(response.url);
    const contentType = response.headers.get('content-type') || '';

    // Never replace the offline shell with a login page or an external redirect.
    if (
      !response.ok ||
      response.type !== 'basic' ||
      responseUrl.origin !== self.location.origin ||
      !contentType.includes('text/html')
    ) {
      throw new Error('Invalid app shell response');
    }

    const cache = await openAppCache();
    await cache.put('/index.html', response.clone());
    return response;
  });
}

self.addEventListener('install', event => {
  event.waitUntil(
    openAppCache()
      .then(cache => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys =>
        Promise.all(
          keys
            .filter(key => key.startsWith('journal-pwa-') && key !== CACHE_NAME)
            .map(key => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const request = event.request;

  // Do not interfere with non-GET requests or third-party/API traffic.
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Navigation: show the cached app immediately and refresh it in the background.
  // This avoids waiting for iOS Safari to time out when the network is unavailable.
  if (request.mode === 'navigate') {
    const update = refreshAppDocument();
    event.waitUntil(update.catch(() => undefined));
    event.respondWith(
      openAppCache()
        .then(cache => cache.match('/index.html'))
        .then(cached => cached || update)
    );
    return;
  }

  // Local static assets: cache first, then network and cache successful responses.
  event.respondWith(
    caches.match(request).then(cached => {
      if (cached) return cached;

      return fetch(request).then(response => {
        const responseUrl = new URL(response.url);
        if (
          response &&
          response.ok &&
          response.type === 'basic' &&
          responseUrl.origin === self.location.origin
        ) {
          const copy = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(request, copy));
        }
        return response;
      });
    })
  );
});
