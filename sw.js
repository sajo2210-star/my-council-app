/* 학생회 자동화 — 오프라인 우선(캐시 우선) 서비스 워커 (같은 출처만 캐시) */
/* v1.4.0: v1.3.4의 Cache-First(Stale-While-Revalidate) 오프라인 우선을 그대로 유지한다 — 주 서버가 404·5xx·오프라인·정지 상태여도
   이미 설치한 사용자는 캐시로 앱을 100% 그대로 열고 조회·작업할 수 있다.
   · 캐시에 정상 응답이 있으면 즉시 반환하고, 백그라운드에서 조용히 최신본을 확인한다.
   · 캐시 갱신은 서버가 res.ok && res.status === 200 (HTML 은 content-type text/html) 을 준 응답일 때만 —
     404/5xx/네트워크 오류·오류 페이지로 기존 정상 캐시를 절대 덮어쓰지 않는다.
   · install 은 앱 셸 10개를 하나씩 받아 모두 200 OK 로 받은 뒤에만 새 워커로 교체한다(서버 장애 중에는 기존 정상 캐시 유지).
   · 서버가 404/5xx/무응답이면 열린 페이지에 {type:'SERVER_STATUS', ok:false, status} 를 보내 조용한 오프라인 배너를 띄운다.
   · 페이지의 서버 상태 확인용 요청(index.html?_health=…)과 sw.js 자체는 가로채지 않는다(항상 실제 서버 응답 확인).
   · message SKIP_WAITING → self.skipWaiting() · activate 는 my-council-app-* 캐시만 정리(다른 앱 캐시 보호) */
const CACHE_PREFIX = "my-council-app-";
const CACHE_NAME = "my-council-app-v1.4.0";
const SHELL_HTML = "./index.html";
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
let lastServerStatus = "";

function isHtmlPath(url){
  const p = (url && url.pathname) ? url.pathname : "";
  return p === "" || p.endsWith("/") || /\.html?$/i.test(p);
}
/* 정상 응답만 캐시한다 — 404/5xx·네트워크 오류·HTML 이 아닌 오류 페이지는 정상 캐시를 대체할 수 없다 */
function isCacheable(url, res, isNav){
  if (!res || !res.ok || res.status !== 200) return false;
  if (res.type && res.type !== "basic" && res.type !== "default") return false;
  const ct = String(res.headers.get("content-type") || "").toLowerCase();
  if ((isNav || isHtmlPath(url)) && ct.indexOf("text/html") === -1) return false;
  return true;
}
function cacheKeyFor(url, isNav){
  return isNav ? SHELL_HTML : (url.origin + url.pathname);
}
/* 열린 페이지들에 서버 상태가 바뀐 순간만 알린다 (조용한 오프라인 배너용) */
function notifyServerStatus(status){
  const key = status === 200 ? "ok" : ("down:" + status);
  if (lastServerStatus === key) return;
  lastServerStatus = key;
  try {
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
      list.forEach((c) => { try { c.postMessage({ type: "SERVER_STATUS", ok: status === 200, status: status }); } catch (e) {} });
    }).catch(() => {});
  } catch (e) {}
}

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    let allOk = true;
    await Promise.all(APP_SHELL.map(async (item) => {
      try {
        const res = await fetch(new Request(item, { cache: "reload" }));
        const u = new URL(item, self.location.href);
        const isNav = item === "./" || /\.html?$/i.test(item);
        if (!isCacheable(u, res, isNav)) { allOk = false; return; }
        await cache.put(item, res.clone());
      } catch (e) { allOk = false; }
    }));
    // 서버 장애(404/오프라인) 중에 반쪽만 받아 기존 정상 캐시를 덮어쓰지 않는다 — 설치는 실패로 끝나고 이전 워커가 그대로 일한다
    if (!allOk) throw new Error("app shell install failed — 기존 정상 캐시를 유지합니다");
    await self.skipWaiting();
  })());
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

/* 캐시에 정상 응답이 있으면 그대로 찾아준다 — 내비게이션은 검색어(_v 등)를 무시하고 index.html 로 폴백 */
async function matchShell(cache, req, isNav){
  let hit = await cache.match(req, { ignoreSearch: true });
  if (hit) return hit;
  if (isNav) {
    hit = await cache.match(SHELL_HTML);
    if (hit) return hit;
    hit = await cache.match("./");
    if (hit) return hit;
  }
  return null;
}

/* 백그라운드 재검증 — 200 OK (HTML 은 text/html) 일 때만 캐시 교체. 404/5xx/오류는 기존 캐시를 건드리지 않는다 */
async function revalidate(cache, req, url, isNav){
  try {
    const res = await fetch(new Request(req.url, { cache: "no-store" }));
    if (isCacheable(url, res, isNav)) {
      await cache.put(cacheKeyFor(url, isNav), res.clone());
      if (isNav) notifyServerStatus(200);
    } else if (isNav) {
      notifyServerStatus(res ? res.status : 0);
    }
  } catch (e) {
    if (isNav) notifyServerStatus(0);
  }
}

/* 앱 셸 10개 중 빠진 것을 조용히 채운다 — 새로고침 직후 첫 내비게이션처럼 캐시가 비어 있을 때도
   하위 자산(styles.css·app.js·아이콘·프리셋)이 곧바로 캐시에 복구된다 (모두 200 OK·text/html 규칙 통과 시에만) */
async function fillShell(cache){
  await Promise.all(APP_SHELL.map(async (item) => {
    try {
      if (item === "./" || /\.html?$/i.test(item)) return; // HTML 은 내비게이션 응답으로 방금 저장됨
      const u = new URL(item, self.location.href);
      if (await cache.match(u.origin + u.pathname)) return;
      const res = await fetch(new Request(item, { cache: "no-store" }));
      if (isCacheable(u, res, false)) await cache.put(u.origin + u.pathname, res.clone());
    } catch (e) {}
  }));
}

async function handleFetch(req, url, isNav){
  const cache = await caches.open(CACHE_NAME);
  const hit = await matchShell(cache, req, isNav);
  if (hit) {
    // 캐시 우선 — 즉시 반환하고, 최신본 확인은 뒤에서 조용히
    return { res: hit, bg: revalidate(cache, req, url, isNav), cached: true };
  }
  try {
    const res = await fetch(req);
    if (isCacheable(url, res, isNav)) {
      if (isNav) notifyServerStatus(200);
      const copy = res.clone();
      const put = cache.put(cacheKeyFor(url, isNav), copy).catch(() => {});
      // 내비게이션으로 캐시를 새로 채웠으면 나머지 앱 셸도 이어서 채운다
      return { res: res, bg: isNav ? Promise.all([put, fillShell(cache)]) : put, cached: false };
    }
    if (isNav) notifyServerStatus(res ? res.status : 0);
    return { res: res, cached: false };
  } catch (e) {
    if (isNav) notifyServerStatus(0);
    const fb = isNav ? await matchShell(cache, req, true) : null;
    if (fb) return { res: fb, cached: true };
    return { res: new Response("offline", { status: 503, statusText: "Offline" }), cached: false };
  }
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  // 서버 상태 확인 프로브와 서비스 워커 파일은 가로채지 않는다 — 항상 실제 서버 응답을 본다
  if (url.searchParams.has("_health")) return;
  try {
    if (url.pathname === new URL("./sw.js", self.location.href).pathname) return;
  } catch (e) {}
  const accept = String(req.headers.get("accept") || "");
  const isNav = req.mode === "navigate" || accept.indexOf("text/html") !== -1;

  let releaseBg = null;
  const bgDone = new Promise((resolve) => { releaseBg = resolve; });
  event.waitUntil(bgDone);
  event.respondWith(
    handleFetch(req, url, isNav).then((out) => {
      releaseBg(out && out.bg ? out.bg.catch(() => {}) : undefined);
      return out.res;
    }).catch(() => {
      releaseBg(undefined);
      return new Response("offline", { status: 503, statusText: "Offline" });
    })
  );
});
