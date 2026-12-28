/* 아침나무 service worker — app shell cache, network-first so updates arrive */
var CACHE = 'habitgarden-20261228-79';
var ASSETS = [
  './',
  './index.html',
  './styles.css',
  './js/data.js',
  './js/store.js',
  './js/ai.js',
  './js/app.js',
  './js/native-bridge.js',
  './manifest.json?v=20261228-79',
  './icons/icon-192.png?v=20261228-79',
  './icons/icon-512.png?v=20261228-79',
  './icons/icon-maskable-512.png?v=20261228-79',
  './icons/apple-touch-icon.png?v=20261228-79',
  './icons/favicon-64.png?v=20261228-79',
  './assets/trees/seed.webp?v=20261228-79',
  './assets/trees/sprout.webp?v=20261228-79',
  './assets/trees/sapling.webp?v=20261228-79',
  './assets/trees/tree.webp?v=20261228-79',
  './assets/trees/flower.webp?v=20261228-79',
  './assets/trees/fruit.webp?v=20261228-79',
  './assets/trees/logo.webp?v=20261228-79'
];
/* v20261228-70: 기상송 5곡(mp3, 각 ~1.1MB)은 설치를 느리게 하지 않도록 프리캐시(ASSETS)에서 빼고,
   실제로 미리듣기·재생할 때만(fetch 핸들러의 network-first) 캐시에 담습니다. */

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return Promise.all(ASSETS.map(function (url) {
        return cache.add(new Request(url, { cache: 'reload' })).catch(function () { /* individual miss is fine */ });
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        if (k !== CACHE) return caches.delete(k);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req).then(function (res) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put('./index.html', copy); }).catch(function () {});
        return res;
      }).catch(function () {
        return caches.match('./index.html', { ignoreSearch: true }).then(function (hit) {
          return hit || caches.match('./');
        });
      })
    );
    return;
  }

  event.respondWith(
    fetch(req).then(function (res) {
      if (res && res.status === 200) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
      }
      return res;
    }).catch(function () {
      return caches.match(req, { ignoreSearch: true });
    })
  );
});
