// オフラインでも最後に読んだ内容を表示するためのサービスワーカー(共通の土台)
// APP はアプリごとに変える。同じ takei-ysk.github.io の上のアプリはキャッシュの置き場所を共有するので、
// 消すのは「自分の名前で始まる古いキャッシュ」だけにする(他のアプリのキャッシュを消さない)。
const APP = 'secdigest';
const CACHE = APP + '-v2';
const SHELL = ['./', 'index.html', 'core.js', 'manifest.webmanifest', 'icons/icon-180.png', 'icons/icon-192.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).catch(() => {})); self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith(APP + '-') && k !== CACHE).map(k => caches.delete(k)))));
  self.clients.claim();
});
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const scope = new URL(self.registration.scope).pathname;
  if (!u.pathname.startsWith(scope)) return;  // 他のアプリのファイルには関わらない
  // 画面もデータも「まずネット、だめなら保存済み」
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(u.pathname, copy)); }
    return r;
  }).catch(() => caches.match(u.pathname).then(r => r || caches.match(scope + 'index.html'))));
});
