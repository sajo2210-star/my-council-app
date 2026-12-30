/* 학생회 자동화 — 오프라인 앱 셸 서비스 워커 (같은 출처만 캐시, 네트워크 우선 → 실패 시 캐시) */
/* v1.3.2: CACHE_NAME 갱신 — 읽기 전용(viewer) 권한 오류 배지 수정 (members 목록 구독은 회장·감사만 · members 권한 오류 방어) · message SKIP_WAITING → self.skipWaiting() · activate 는 my-council-app-* 캐시만 정리(다른 앱 캐시 보호) */
const CACHE_PREFIX = "my-council-app-";
const CACHE_NAME = "my-council-app-v1.3.2";
const APP_SHELL = [
  "./",
  "./index.html",
  "./styles.css",
  "./app.js",
  "./manifest.webmanifest",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/icon.svg",
  "./presets/rulepack_gyeongnam_localcreator_2026.json",
  "./presets/sample_2026_masked.json"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k.indexOf(CACHE_PREFIX) === 0 && k !== CACHE_NAME).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

/* v1.2.3: 페이지의 [🔄 새로고침] 이 대기 중인 새 워커에 SKIP_WAITING 을 보내면 즉시 활성화 */
self.addEventListener("message", (event) => {
  const data = event.data;
  const type = (data && typeof data === "object") ? data.type : data;
  if (type === "SKIP_WAITING") {
    self.skipWaiting();
  }
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res && res.ok && res.type === "basic") {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(() =>
        caches.match(req).then((hit) => {
          if (hit) return hit;
          if (req.mode === "navigate") return caches.match("./index.html");
          return new Response("offline", { status: 503, statusText: "Offline" });
        })
      )
  );
});
