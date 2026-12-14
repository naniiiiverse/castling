/* Castling service worker: offline app shell only.
   Private/authenticated routes are never cached. */
/* The registration URL carries ?v=<asset hash>, so every deploy creates a
   fresh cache and the activate handler below deletes all older ones. */
var VERSION = new URL(self.location.href).searchParams.get('v') || 'dev';
var CACHE = 'castling-' + VERSION;
var SHELL = [
  '/', '/legal', '/manifest.webmanifest',
  '/static/css/style.css?v=' + VERSION,
  '/static/js/theme.js?v=' + VERSION,
  '/static/js/upload.js?v=' + VERSION,
  '/static/icons/icon.svg?v=' + VERSION
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) { return cache.addAll(SHELL); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (key) { return key !== CACHE; })
        .map(function (key) { return caches.delete(key); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var request = event.request;
  if (request.method !== 'GET') return;
  var url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  var path = url.pathname;
  var isStatic = path.indexOf('/static/') === 0;
  var isPublic = path === '/' || path === '/legal' ||
                 path === '/manifest.webmanifest' || path === '/sw.js';
  if (!isStatic && !isPublic) return; // never touch profiles, DMs, uploads or admin

  if (isStatic) {
    event.respondWith(
      caches.match(request).then(function (cached) {
        return cached || fetch(request).then(function (response) {
          if (response.ok) {
            caches.open(CACHE).then(function (cache) { cache.put(request, response.clone()); });
          }
          return response;
        });
      })
    );
    return;
  }

  event.respondWith(
    fetch(request).then(function (response) {
      if (response.ok) {
        caches.open(CACHE).then(function (cache) { cache.put(request, response.clone()); });
      }
      return response;
    }).catch(function () { return caches.match(request); })
  );
});
