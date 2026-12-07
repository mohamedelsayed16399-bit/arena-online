// مسودة service worker محلية — دورة تطوير ثانية في حلقة 2026-11-30_0359 (مشتقة من قائمة ملفات المصدر الحقيقي، لم تُختبر بالتشغيل)
// المشروع: arena-online | الكاش: arena-online-v2 | CORE من لقطة المصدر الحقيقي (sources/arena-online/) فقط
const CACHE = 'arena-online-classic-v8';
const PREFIX = 'arena-online-classic-';
const LEGACY = ['arena-online-v6'];
function isOwnCache(k) { return (k.startsWith(PREFIX) || LEGACY.indexOf(k) !== -1) && k !== CACHE; }
const CORE = ['./', './index.html', './README.md', './app.js', './firebase-config.js', './game.js', './style.css'];
self.addEventListener('install', (e) => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE))); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter(isOwnCache).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => { e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request).catch(() => caches.match('./index.html')))); });
// offline fallback: عند فشل الشبكة يُقدَّم index.html من الكاش إن وُجد (offline)
