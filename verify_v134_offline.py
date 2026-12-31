#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.3.4 — Playwright 헤드리스 전수 검증 (verify_v134_offline.py)

검증 범위
  A. 소스·버전(v1.3.4)·캐시 우선 서비스워커 구조(정적 검사)
     · sw.js CACHE_NAME = my-council-app-v1.3.4 · Cache-First(matchShell → 즉시 반환 + revalidate)
     · 캐시 교체 조건: res.ok && res.status === 200 (HTML 은 content-type text/html) 만
     · install 은 앱 셸 10개를 모두 200 OK 로 받아야 통과(allOk) · 404/오류 페이지로 기존 캐시를 덮어쓰지 않음
     · sw.js·_health 프로브는 가로채지 않음 · SERVER_STATUS 메시지 · SKIP_WAITING · activate 접두사 정리
     · app.js: APP_VERSION v1.3.4 · probePrimaryServer · SERVER_DOWN_UPDATE_MSG · forceUpdateApp 안전 가드(200 OK 확인 뒤에만 캐시 교체)
     · index.html: #offlineBanner '📡 오프라인 모드로 계속 쓸 수 있어요' + #btnFallbackOpen
  B. 정상 부팅 — 배너 숨김 · SW 제어 · 캐시 10개 · 레이아웃 그대로
  C. ④ 설정 [🛡️ 전체 백업·복원] 카드 — 1클릭 버튼 2개 · firebaseConfig 체크 기본 해제 · 예비 주소 https:// 검증·저장·지우기·새로고침 유지
  D. 전체 백업(JSON) 내보내기 → 전체 비우기 → 복원 라운드트립
     · 장부·행사·회비·할일·규칙팩·예비 주소 100% 복원 · firebaseConfig 는 체크해야 포함 · Gemini 키 미포함
     · 백업에 firebaseConfig 가 빠져 있으면 지금 기기의 팀 연결 설정은 그대로 유지
  E. 주 서버 404(계정 정지 모사) 생존
     · 새로고침해도 캐시로 앱 100% 오픈 · 조용한 배너 + 예비 주소 버튼 · 캐시 10개 그대로(404 본문으로 덮이지 않음)
     · 🔄 버튼: 안전 가드 — 404/500/비HTML 200 에서 캐시 미삭제·리로드 없음·친절 토스트 · 200 OK 복귀 시 정상
     · 404 중에도 새 행사 등록·저장·다시 열기 정상
  F. 완전 오프라인(context.set_offline) 생존 — 캐시로 오픈 · 배너 · 🔄 미삭제 토스트 · 오프라인 작업 저장 · 복귀 시 배너 숨김
  G. 콘솔·페이지 오류 — 페이지 오류 0 · (404/오프라인 모사 중 예상된 네트워크 실패 제외) 콘솔 오류 0
  H. 스크린샷 tool-results/pwa_council_v134_backup_card_390_dark.png · pwa_council_v134_offline_banner_390_dark.png

실행:  work/pw work/my-council-app/verify_v134_offline.py
산출:  tool-results/pwa_council_v134_offline_results.json
"""
import functools
import http.server
import json
import socketserver
import threading
import time
import traceback
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)

SHOT_BACKUP = OUT / "pwa_council_v134_backup_card_390_dark.png"
SHOT_BANNER = OUT / "pwa_council_v134_offline_banner_390_dark.png"
RESULT_JSON = OUT / "pwa_council_v134_offline_results.json"

STORAGE_KEY = "council_app_v1_state"
CACHE = "my-council-app-v1.3.4"
FALLBACK_URL = "https://backup.example.org/council/"
FAKE_CFG = {
    "apiKey": "AIzaSyTEST-fake-key-1234567890abcdefghij",
    "authDomain": "demo-council.firebaseapp.com",
    "projectId": "demo-council",
    "storageBucket": "demo-council.appspot.com",
    "messagingSenderId": "123456789012",
    "appId": "1:123456789012:web:abcdef1234567890abcdef",
    "measurementId": "G-446CJSXH2P",
}

RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "ok": ok, "detail": "" if ok else str(detail)[:700]})
    print(("  PASS " if ok else "  FAIL ") + name + (("  | " + str(detail)[:320]) if (detail and not ok) else ""))
    return ok


class ModeHandler(http.server.SimpleHTTPRequestHandler):
    """mode: ok(정상 서빙) · 404(계정 정지 모사) · 500 · text(200 이지만 HTML 아님)"""
    mode = "ok"

    def log_message(self, *args):
        pass

    def _send(self, status, body, ctype):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def do_GET(self):
        m = ModeHandler.mode
        if m == "404":
            # GitHub Pages 계정 정지 때처럼 모든 경로가 404 HTML
            self._send(404, "<!DOCTYPE html><html><head><title>404 Not Found</title></head><body><h1>404 Not Found</h1><p>site suspended</p></body></html>", "text/html; charset=utf-8")
            return
        if m == "500":
            self._send(500, "<!DOCTYPE html><html><body><h1>500 Server Error</h1></body></html>", "text/html; charset=utf-8")
            return
        if m == "text":
            self._send(200, "maintenance — not html", "text/plain; charset=utf-8")
            return
        return super().do_GET()

    def do_HEAD(self):
        if ModeHandler.mode != "ok":
            return self.do_GET()
        return super().do_HEAD()


def start_server(directory):
    handler = functools.partial(ModeHandler, directory=str(directory))
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


SW_WAIT_CONTROLLER = """async () => {
  if (!('serviceWorker' in navigator)) return 'no-sw';
  try {
    await navigator.serviceWorker.ready;
    for (let i = 0; i < 80; i++) {
      if (navigator.serviceWorker.controller) return 'controlled';
      await new Promise(r => setTimeout(r, 100));
    }
    return 'no-controller';
  } catch (e) { return String(e); }
}"""

CACHE_INFO = """async () => {
  const keys = await caches.keys();
  const out = {keys: keys};
  for (const k of keys) {
    try {
      const c = await caches.open(k);
      const reqs = await c.keys();
      out[k] = reqs.map(r => new URL(r.url).pathname);
    } catch (e) { out[k] = 'ERR ' + e; }
  }
  const mine = await caches.open('my-council-app-v1.3.4');
  const hit = await mine.match('./index.html');
  out.indexHtml = hit ? {status: hit.status, ctype: hit.headers.get('content-type') || ''} : null;
  return out;
}"""

CACHED_INDEX_TEXT = """async () => {
  const mine = await caches.open('my-council-app-v1.3.4');
  const hit = await mine.match('./index.html');
  return hit ? await hit.text() : '';
}"""

BANNER_STATE = """() => {
  const b = document.getElementById('offlineBanner');
  const top = document.getElementById('top');
  const t = document.getElementById('top').getBoundingClientRect();
  const fb = document.getElementById('btnFallbackOpen');
  const first = document.getElementById('view').firstElementChild;
  const fr = first ? first.getBoundingClientRect() : null;
  if (!b) return {exists: false};
  const r = b.getBoundingClientRect();
  return {
    exists: true, hidden: b.classList.contains('hidden'), visible: r.width > 0 && r.height > 0,
    text: b.innerText.replace(/\\s+/g, ' ').trim(),
    hasOfflineCls: top.classList.contains('has-offline'),
    bannerTop: Math.round(r.top), bannerBottom: Math.round(r.bottom),
    headBottom: Math.round(t.bottom), firstTop: fr ? Math.round(fr.top) : null,
    fbHidden: fb ? fb.classList.contains('hidden') : true, fbHref: fb ? fb.getAttribute('href') : '', fbTarget: fb ? fb.getAttribute('target') : '',
    fbVisible: fb ? (fb.getBoundingClientRect().width > 0 && fb.getBoundingClientRect().height > 0) : false,
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    headPos: getComputedStyle(top).position
  };
}"""


def attach(p, console_errors, page_errors, expected_network, tag=""):
    def on_console(m):
        if m.type != "error":
            return
        txt = m.text
        if ("Failed to load resource" in txt) or ("net::ERR" in txt):
            expected_network.append(tag + txt[:160])
        else:
            console_errors.append(tag + txt)
    p.on("console", on_console)
    p.on("pageerror", lambda e: page_errors.append(tag + "pageerror:" + str(e)))


def load_sample(page):
    page.evaluate("() => { Council.loadSample(); }")
    page.wait_for_function("() => Council.state.events.length === 3", timeout=8000)
    page.wait_for_timeout(250)


def main():
    srv, port = start_server(ROOT)
    base = f"http://127.0.0.1:{port}/index.html"
    console_errors = []
    page_errors = []
    expected_network = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # =====================================================================
        # A. 정적 검사 — 버전 · 캐시 우선 SW · 안전 가드 · 백업/예비 주소
        # =====================================================================
        print("\n[A] 정적 검사 — v1.3.4 · Cache-First SW · 200 OK 가드 · 백업/예비 주소")
        sw_txt = (ROOT / "sw.js").read_text(encoding="utf-8")
        app_txt = (ROOT / "app.js").read_text(encoding="utf-8")
        idx_txt = (ROOT / "index.html").read_text(encoding="utf-8")
        css_txt = (ROOT / "styles.css").read_text(encoding="utf-8")
        check("A1 sw.js CACHE_NAME = \"my-council-app-v1.3.4\" · CACHE_PREFIX = \"my-council-app-\"",
              'CACHE_NAME = "my-council-app-v1.3.4"' in sw_txt and 'CACHE_PREFIX = "my-council-app-"' in sw_txt, sw_txt[:200])
        check("A2 sw.js Cache-First: 캐시 히트 즉시 반환(matchShell → return { res: hit … revalidate) · 네트워크 먼저 아님",
              "const hit = await matchShell(cache, req, isNav);" in sw_txt and "if (hit) {" in sw_txt
              and "return { res: hit, bg: revalidate(" in sw_txt
              and sw_txt.find("matchShell(cache, req, isNav)") < sw_txt.find("const res = await fetch(req);"), sw_txt[:400])
        check("A3 sw.js 캐시 교체 가드 isCacheable: res.ok && res.status === 200 · HTML 은 content-type text/html 만",
              "if (!res || !res.ok || res.status !== 200) return false;" in sw_txt
              and 'ct.indexOf("text/html") === -1' in sw_txt and "function isCacheable(" in sw_txt, sw_txt[:400])
        check("A4 sw.js 200 OK 일 때만 cache.put (revalidate·miss 경로 모두 isCacheable 통과 뒤에만)",
              sw_txt.count("if (isCacheable(url, res, isNav)) {") >= 2 and sw_txt.count("cache.put(cacheKeyFor(url, isNav)") >= 2
              and "cache: \"no-store\"" in sw_txt, sw_txt[:400])
        check("A5 sw.js install: 앱 셸 10개를 하나씩 200 OK 확인 · 하나라도 실패하면 throw(기존 정상 캐시 유지 · 반쪽 교체 금지)",
              "APP_SHELL.map(async (item)" in sw_txt and "if (!allOk) throw new Error(" in sw_txt
              and sw_txt.count('"./') >= 10 and 'cache: "reload"' in sw_txt, sw_txt[:300])
        check("A6 sw.js: sw.js 자체·_health 프로브는 가로채지 않음 · 서버 상태 SERVER_STATUS 메시지 · _health 는 index.html 프로브용",
              'url.searchParams.has("_health")' in sw_txt and 'new URL("./sw.js", self.location.href).pathname' in sw_txt
              and "type: \"SERVER_STATUS\"" in sw_txt and "notifyServerStatus(404)" not in sw_txt and "notifyServerStatus(" in sw_txt)
        check("A7 sw.js: message SKIP_WAITING → self.skipWaiting() · activate 는 my-council-app-* 캐시만 정리",
              '"SKIP_WAITING"' in sw_txt and "self.skipWaiting()" in sw_txt
              and "indexOf(CACHE_PREFIX) === 0 && k !== CACHE_NAME" in sw_txt)
        check("A8 app.js: APP_VERSION = v1.3.4 · probePrimaryServer(index.html?_health=) · SERVER_DOWN_UPDATE_MSG · 200+text/html 확인",
              "const APP_VERSION = 'v1.3.4';" in app_txt and "async function probePrimaryServer()" in app_txt
              and "./index.html?_health=" in app_txt and "res.ok && res.status === 200 && ct.indexOf('text/html') !== -1" in app_txt
              and "const SERVER_DOWN_UPDATE_MSG = '📡 서버에 연결할 수 없어요" in app_txt)
        fua = app_txt[app_txt.find("async function forceUpdateApp()"):]
        fua = fua[:fua.find("\n/* 새 버전 자동 감지")]
        check("A9 app.js forceUpdateApp 안전 가드: probePrimaryServer() 200 OK 확인 → 실패 시 캐시 미삭제·리로드 없이 반환 · clearAppCaches 는 그 뒤에만",
              "const probe = await probePrimaryServer();" in fua and "if (!probe.ok) {" in fua
              and fua.find("if (!probe.ok) {") < fua.find("await clearAppCaches()")
              and "reason: 'server_down'" in fua and "toast(SERVER_DOWN_UPDATE_MSG)" in fua
              and "fetch('./sw.js?_probe=" not in fua, fua[:500])
        check("A10 app.js: 오프라인 배너 updateNetState/setOfflineBanner · SW message SERVER_STATUS 수신 · offline/online 이벤트 연결",
              "function setOfflineBanner(show)" in app_txt and "'📡 오프라인 모드로 계속 쓸 수 있어요'" in app_txt
              and "d.type !== 'SERVER_STATUS'" in app_txt and "updateNetState({ offline: true, serverOk: false, serverStatus: 0 })" in app_txt
              and "refreshServerStatus().catch(() => {})" in app_txt)
        check("A11 app.js: 전체 백업/복원 — BACKUP_SCHEMA council-backup/1.0 · buildFullBackup(기본 firebaseConfig 제외) · restoreFullBackup · 예비 주소 ^https 검증",
              "const BACKUP_SCHEMA = 'council-backup/1.0';" in app_txt and "function buildFullBackup(includeCollab)" in app_txt
              and "function restoreFullBackup(j)" in app_txt and "function validateFallbackUrl(raw)" in app_txt
              and "^https:\\/\\//i.test(s)" in app_txt and "c.config = null; c.configured = false;" in app_txt)
        check("A12 index.html: 헤더 안 #offlineBanner · 문구 '📡 오프라인 모드로 계속 쓸 수 있어요' · #btnFallbackOpen(target=_blank) · #version v1.3.4",
              'id="offlineBanner"' in idx_txt and "📡 오프라인 모드로 계속 쓸 수 있어요" in idx_txt
              and 'id="btnFallbackOpen"' in idx_txt and 'target="_blank"' in idx_txt
              and '<span id="version">v1.3.4</span>' in idx_txt)
        check("A13 styles.css: .offline-banner + .top.has-offline + .view 여유 패딩 + .backup-card 스타일",
              ".offline-banner{" in css_txt and ".top.has-offline + .view{" in css_txt and ".backup-card .backup-actions .btn{" in css_txt)

        # =====================================================================
        # B~D. 정상 서버 — 부팅 · 백업 카드 UI · 예비 주소 · 백업 라운드트립
        # =====================================================================
        print("\n[B] 정상 부팅 — 배너 숨김 · 캐시 10개 · 레이아웃 그대로")
        ctx1 = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR", accept_downloads=True)
        page = ctx1.new_page()
        attach(page, console_errors, page_errors, expected_network, "B:")
        try:
            ModeHandler.mode = "ok"
            page.goto(base, wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(300)
            check("B1 타이틀 '학생회 자동화' · 하단 버전 v1.3.4 · Council.version v1.3.4 · 푸터 'v1.3.4'",
                  "학생회 자동화" in page.title() and page.locator("#version").inner_text().strip() == "v1.3.4"
                  and page.evaluate("Council.version") == "v1.3.4" and "v1.3.4" in (page.locator("#footerVersion").inner_text() or ""),
                  (page.locator("#version").inner_text(), page.evaluate("Council.version")))
            ctrl = page.evaluate(SW_WAIT_CONTROLLER)
            page.wait_for_timeout(300)
            ci = page.evaluate(CACHE_INFO)
            check("B2 SW 등록·제어(controller) · 캐시 my-council-app-v1.3.4 에 앱 셸 10개",
                  ctrl == "controlled" and CACHE in ci["keys"] and len(ci[CACHE]) >= 10, (ctrl, ci))
            bs = page.evaluate(BANNER_STATE)
            check("B3 정상 상태: 오프라인 배너 숨김 · 헤더 has-offline 없음 · 예비 주소 버튼 숨김",
                  bs["exists"] and bs["hidden"] and not bs["visible"] and not bs["hasOfflineCls"] and bs["fbHidden"], bs)
            page.click("#btnOnboardDefault"); page.wait_for_timeout(300)
            lay = page.evaluate("""() => {
              const t = document.getElementById('top').getBoundingClientRect();
              const first = document.getElementById('view').firstElementChild;
              const fr = first ? first.getBoundingClientRect() : null;
              return {headBottom: Math.round(t.bottom), firstTop: fr ? Math.round(fr.top) : null, overflow: document.documentElement.scrollWidth - window.innerWidth};
            }""")
            check("B4 온보딩 뒤 레이아웃: 첫 카드가 헤더 아래(가림 0) · 390px 넘침 0",
                  lay["firstTop"] is not None and lay["firstTop"] >= lay["headBottom"] - 1 and lay["overflow"] <= 1, lay)
            pr = page.evaluate("() => Council.backup.probeServer()")
            ns = page.evaluate("() => Council.backup.netState")
            check("B5 서버 상태 프로브: ok true · status 200 · netState.serverOk true · bannerVisible false",
                  pr["ok"] is True and pr["status"] == 200 and ns["serverOk"] is True and page.evaluate("Council.backup.bannerVisible()") is False, (pr, ns))
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])

        print("\n[C] ④ 설정 [🛡️ 전체 백업·복원] 카드 · 예비 주소 검증")
        try:
            page.evaluate("App.go('settings')"); page.wait_for_timeout(300)
            c = page.evaluate("""() => {
              const card = document.getElementById('backupCard');
              if (!card) return {exists: false};
              const up = document.getElementById('updateCard');
              const b1 = document.getElementById('btnFullBackup'); const b2 = document.getElementById('btnFullRestore');
              const chk = document.getElementById('chkBackupCollab'); const inp = document.getElementById('fallbackUrlInput');
              const r = card.getBoundingClientRect(); const cs = getComputedStyle(card);
              return {exists: true, afterUpdate: up && up.nextElementSibling === card,
                b1: b1 ? b1.textContent.trim() : '', b1prim: b1 ? b1.classList.contains('primary') : false, b1h: b1 ? Math.round(b1.getBoundingClientRect().height) : 0,
                b2: b2 ? b2.textContent.trim() : '', b2h: b2 ? Math.round(b2.getBoundingClientRect().height) : 0,
                chk: chk ? chk.checked : null, chkType: chk ? chk.type : '',
                hasInput: !!inp, inpVal: inp ? inp.value : '', inpType: inp ? inp.type : '',
                hasSave: !!document.getElementById('btnSaveFallback'), hasClear: !!document.getElementById('btnClearFallback'),
                title: card.innerText.includes('🛡️ 전체 백업·복원'), badge: (document.getElementById('backupVersionBadge') || {}).textContent || '',
                width: Math.round(r.width), innerW: window.innerWidth, overflow: document.documentElement.scrollWidth - window.innerWidth,
                oneRow: b1 && b2 ? Math.abs(b1.getBoundingClientRect().top - b2.getBoundingClientRect().top) <= 1 : null,
                display: cs.display};
            }""")
            check("C1 #backupCard 가 #updateCard 바로 아래 · 제목 '🛡️ 전체 백업·복원' · 배지 v1.3.4 · 1클릭 버튼 2개(💾 전체 백업 (JSON) primary · 📂 백업 불러오기) 한 줄",
                  c["exists"] and c["afterUpdate"] and c["title"] and c["badge"] == "v1.3.4" and c["b1"] == "💾 전체 백업 (JSON)" and c["b1prim"]
                  and c["b2"] == "📂 백업 불러오기" and c["b1h"] >= 34 and c["b2h"] >= 34 and c["oneRow"] is True, c)
            check("C2 firebaseConfig 체크박스 기본 꺼짐(checked=false) · 예비 주소 입력칸 기본 빈 칸 · 저장 버튼 · 지우기 버튼 없음",
                  c["chk"] is False and c["chkType"] == "checkbox" and c["hasInput"] and c["inpVal"] == "" and c["inpType"] == "url"
                  and c["hasSave"] and not c["hasClear"], c)
            check("C3 390px 화면 안에 여유 있게(카드 폭 ≤ 화면 · 넘침 0)", c["width"] <= c["innerW"] and c["overflow"] <= 1, c)
            page.wait_for_timeout(2600)  # 온보딩 토스트가 사라진 뒤 깔끔한 스크린샷
            page.evaluate("() => { const el = document.getElementById('backupCard'); if (el) el.scrollIntoView({block: 'center'}); }")
            page.wait_for_timeout(250)
            page.screenshot(path=str(SHOT_BACKUP), full_page=False)
            check("C4 스크린샷 pwa_council_v134_backup_card_390_dark.png 저장(④ 설정 · 전체 백업·복원 카드 · 예비 주소)", SHOT_BACKUP.exists() and SHOT_BACKUP.stat().st_size > 10000, SHOT_BACKUP.stat().st_size if SHOT_BACKUP.exists() else 0)

            # 잘못된 예비 주소들
            bad_cases = [
                ("http://example.com/council/", "http 프로토콜"),
                ("javascript:alert(1)", "javascript 스킴"),
                ("https://", "도메인 없음"),
                ("https://nodot/council/", "점 없는 호스트"),
                ("그냥 주소 아님", "형식 오류"),
                ("https://" + "a" * 520 + ".com/", "500자 초과"),
            ]
            bad_results = []
            for val, why in bad_cases:
                page.fill("#fallbackUrlInput", val)
                page.click("#btnSaveFallback"); page.wait_for_timeout(220)
                bad_results.append(page.evaluate("""() => ({v: Council.state.settings.fallbackUrl || '', toast: document.getElementById('toast').textContent, note: (document.getElementById('fallbackNote') || {}).textContent || '', inp: (document.getElementById('fallbackUrlInput') || {}).value || ''})"""))
            check("C5 잘못된 예비 주소 6종(http·javascript·도메인 없음·점 없는 호스트·형식·500자 초과) 모두 저장 거부 · 상태 빈 칸 유지 · 오류 토스트",
                  all(r["v"] == "" for r in bad_results) and any("https://" in r["toast"] or "주소" in r["toast"] for r in bad_results)
                  and any("주소" in r["toast"] for r in bad_results), [(r["v"], r["toast"][:40]) for r in bad_results])
            v = page.evaluate("(u) => Council.backup.validateFallbackUrl(u)", "https://backup.example.org/council/")
            check("C6 validateFallbackUrl: 유효한 https 주소 ok · 빈 값은 ok+empty",
                  v["ok"] is True and v["url"] == FALLBACK_URL and page.evaluate("() => Council.backup.validateFallbackUrl('  ')")["empty"] is True, v)

            # 정상 저장
            page.fill("#fallbackUrlInput", "  " + FALLBACK_URL + "  ")
            page.click("#btnSaveFallback"); page.wait_for_timeout(350)
            sv = page.evaluate("""() => ({
              st: Council.state.settings.fallbackUrl,
              inp: (document.getElementById('fallbackUrlInput') || {}).value,
              note: (document.getElementById('fallbackNote') || {}).textContent,
              hasClear: !!document.getElementById('btnClearFallback'),
              stored: JSON.parse(localStorage.getItem('council_app_v1_state')).settings.fallbackUrl,
              toast: document.getElementById('toast').textContent
            })""")
            check("C7 유효한 예비 주소 저장: 앞뒤 공백 제거 후 state·localStorage 저장 · 입력칸 유지 · 안내 '✅ 예비 주소 저장됨' · [지우기] 버튼 등장",
                  sv["st"] == FALLBACK_URL and sv["inp"] == FALLBACK_URL and "예비 주소 저장됨" in sv["note"] and sv["hasClear"]
                  and sv["stored"] == FALLBACK_URL and "예비 주소를 저장했어요" in sv["toast"], sv)
            # 배너 숨김 상태에서는 예비 주소 버튼도 숨김
            bs2 = page.evaluate(BANNER_STATE)
            check("C8 배너가 숨겨진 정상 상태: 예비 주소 버튼은 숨김(배너가 뜰 때만 보임) · href 는 저장 주소",
                  bs2["hidden"] and bs2["fbHidden"] and bs2["fbHref"] == FALLBACK_URL, bs2)
            page.reload(wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(300)
            page.evaluate("App.go('settings')"); page.wait_for_timeout(250)
            check("C9 새로고침 뒤에도 예비 주소 유지(입력칸·state) · 배너 여전히 숨김",
                  page.locator("#fallbackUrlInput").input_value() == FALLBACK_URL and page.evaluate("Council.state.settings.fallbackUrl") == FALLBACK_URL
                  and page.locator("#offlineBanner").is_hidden(), page.locator("#fallbackUrlInput").input_value())
            # 지우기 → 다시 저장
            page.click("#btnClearFallback"); page.wait_for_timeout(300)
            check("C10 [지우기] → 예비 주소 비움 · [지우기] 버튼 사라짐 · 입력칸 빈 값",
                  page.evaluate("Council.state.settings.fallbackUrl") == "" and page.locator("#fallbackUrlInput").input_value() == ""
                  and page.locator("#btnClearFallback").count() == 0)
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])

        print("\n[D] 전체 백업(JSON) → 전체 비우기 → 복원 라운드트립")
        try:
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            load_sample(page)
            # 예비 주소·통장 잔액·조직도·할일 완료·테마 등 로컬 데이터를 골고루 만든다
            page.evaluate("""() => {
              const st = Council.state;
              st.settings.bankBalance = 2088646;
              st.settings.fallbackUrl = 'https://backup.example.org/council/';
              st.org = [{id: 'o1', role: '회장', name: '홍길동', contact: '010-1234-5678', account: '207-123-456789'}];
              const ks = Object.keys(st.taskDone || {}); if (ks.length === 0) st.taskDone = {'t-demo': true};
              localStorage.setItem('council_app_v1_gemini_key', 'AIzaSyGEMINI-fake-key-should-never-leave');
            }""")
            # 로컬 저장 + 가짜 firebaseConfig 주입 (민감정보 기본 제외 검증용)
            page.evaluate("""(cfg) => {
              const c = Council.collab.state;
              c.config = cfg; c.orgId = 'demo-team'; c.orgName = '데모 학생회'; c.configured = false;
              c.uid = 'u-demo-1'; c.email = 'tester@example.com'; c.displayName = '테스터'; c.status = 'need_login';
              App.toggleTheme(); App.toggleTheme();  // save() 강제
            }""", FAKE_CFG)
            page.wait_for_timeout(250)
            page.evaluate("App.go('settings')"); page.wait_for_timeout(350)
            snap = page.evaluate("""() => {
              const st = Council.state;
              return {events: st.events.length, docs: st.docs.length, receipts: st.receipts.length, ledger: st.ledger.length,
                tasks: st.tasks.length, taskDone: Object.keys(st.taskDone).length,
                org: st.org.length, ruleName: st.rulepack.name, ruleYears: JSON.stringify(st.rulepack.duesByCohort),
                budgetPlan: JSON.stringify(st.settings.budgetPlan), fallbackUrl: st.settings.fallbackUrl, bank: st.settings.bankBalance,
                remaining: Council.summarize().remainingAll, cfg: st.settings.collab.config ? 'yes' : 'no',
                seq: st.seq, dark: st.settings.dark};
            }""")
            check("D1 준비: 예시 데이터 3건 + 통장 잔액·예비 주소·조직도·할일 완료 + 가짜 firebaseConfig 주입 + Gemini 키 localStorage",
                  snap["events"] == 3 and snap["receipts"] >= 1 and snap["ledger"] >= 1 and snap["fallbackUrl"] == FALLBACK_URL
                  and snap["bank"] == 2088646 and snap["cfg"] == "yes" and snap["org"] == 1, snap)

            page.wait_for_timeout(200)
            # 기본(체크 해제) 전체 백업
            with page.expect_download() as d1:
                page.click("#btnFullBackup")
            path1 = d1.value.path()
            raw1 = Path(path1).read_text(encoding="utf-8")
            b1 = json.loads(raw1)
            check("D2 [💾 전체 백업 (JSON)] 1클릭 다운로드: 파일명 council_backup_full_YYYY-MM-DD.json · schema council-backup/1.0 · appVersion v1.3.4 · includesCollab false",
                  d1.value.suggested_filename.startswith("council_backup_full_") and d1.value.suggested_filename.endswith(".json")
                  and b1.get("schema") == "council-backup/1.0" and b1.get("kind") == "full-backup" and b1.get("appVersion") == "v1.3.4"
                  and b1.get("includesCollab") is False and b1.get("sensitiveExcluded") is True, d1.value.suggested_filename)
            s1 = b1["state"]
            check("D3 백업 내용 100%: 행사·문서·영수증·장부·할일·taskDone·조직도·규칙팩·회비표·예산계획·예비 주소·통장 잔액·남은 예산 그대로",
                  len(s1["events"]) == snap["events"] and len(s1["docs"]) == snap["docs"] and len(s1["receipts"]) == snap["receipts"]
                  and len(s1["ledger"]) == snap["ledger"] and len(s1["tasks"]) == snap["tasks"] and len(s1["taskDone"]) == snap["taskDone"]
                  and len(s1["org"]) == snap["org"] and s1["rulepack"]["name"] == snap["ruleName"]
                  and json.dumps(s1["rulepack"]["duesByCohort"], sort_keys=True) == json.dumps(json.loads(snap["ruleYears"]), sort_keys=True)
                  and json.dumps(s1["settings"]["budgetPlan"], sort_keys=True) == json.dumps(json.loads(snap["budgetPlan"]), sort_keys=True)
                  and s1["settings"]["fallbackUrl"] == snap["fallbackUrl"] and s1["settings"]["bankBalance"] == snap["bank"], snap)
            check("D4 기본 백업에는 민감정보 없음: firebaseConfig(apiKey) 제거·configured false·세션(uid/email) 비움",
                  s1["settings"]["collab"].get("config") is None and s1["settings"]["collab"].get("configured") is False
                  and s1["settings"]["collab"].get("uid") == "" and s1["settings"]["collab"].get("email") == "",
                  s1["settings"]["collab"].get("config"))
            check("D5 기본 백업 원문에 가짜 apiKey·Gemini 키 문자열이 전혀 없음",
                  "AIzaSyTEST" not in raw1 and "AIzaSyGEMINI" not in raw1 and "tester@example.com" not in raw1, raw1[:200])

            # 체크박스 켜고 백업
            page.check("#chkBackupCollab"); page.wait_for_timeout(150)
            with page.expect_download() as d2:
                page.click("#btnFullBackup")
            path2 = d2.value.path()
            raw2 = Path(path2).read_text(encoding="utf-8")
            b2 = json.loads(raw2)
            check("D6 firebaseConfig 체크 후 백업: includesCollab true · config 7키 그대로 포함",
                  b2.get("includesCollab") is True and b2["state"]["settings"]["collab"]["config"] == FAKE_CFG and "AIzaSyTEST" in raw2, b2.get("includesCollab"))
            page.uncheck("#chkBackupCollab"); page.wait_for_timeout(150)

            # 전체 비우기
            page.evaluate("App.resetAll()"); page.wait_for_timeout(350)
            reset = page.evaluate("""() => ({n: Council.state.events.length, rec: Council.state.receipts.length, fb: Council.state.settings.fallbackUrl || '',
              org: Council.state.org.length, cfg: Council.state.settings.collab.config, onboard: !!document.getElementById('onboarding')})""")
            check("D7 전체 비우기 → 행사 0·영수증 0·조직도 0·예비 주소 빔·firebaseConfig 없음·온보딩 화면",
                  reset["n"] == 0 and reset["rec"] == 0 and reset["fb"] == "" and reset["org"] == 0 and reset["cfg"] is None, reset)

            # 복원 (체크 해제 백업)
            page.evaluate("Council.setImportMode('full')")
            page.set_input_files("#fileImport", path1); page.wait_for_timeout(500)
            r1 = page.evaluate("""() => {
              const st = Council.state;
              return {events: st.events.length, docs: st.docs.length, receipts: st.receipts.length, ledger: st.ledger.length,
                tasks: st.tasks.length, taskDone: Object.keys(st.taskDone).length, org: st.org.length,
                orgName: (st.org[0] || {}).name, ruleName: st.rulepack.name, ruleYears: JSON.stringify(st.rulepack.duesByCohort),
                budgetPlan: JSON.stringify(st.settings.budgetPlan), fallbackUrl: st.settings.fallbackUrl, bank: st.settings.bankBalance,
                remaining: Council.summarize().remainingAll, cfg: st.settings.collab.config ? 'yes' : 'no', dark: st.settings.dark,
                toast: document.getElementById('toast').textContent, cards: document.querySelectorAll('.event-card').length};
            }""")
            check("D8 [📂 백업 불러오기] 복원 라운드트립: 행사·문서·영수증·장부·할일·조직도·규칙팩·회비표·예산계획·예비 주소·통장·남은 예산·테마 모두 백업과 동일",
                  r1["events"] == snap["events"] and r1["docs"] == snap["docs"] and r1["receipts"] == snap["receipts"]
                  and r1["ledger"] == snap["ledger"] and r1["tasks"] == snap["tasks"] and r1["taskDone"] == snap["taskDone"]
                  and r1["org"] == snap["org"] and r1["orgName"] == "홍길동" and r1["ruleName"] == snap["ruleName"]
                  and r1["ruleYears"] == snap["ruleYears"] and r1["budgetPlan"] == snap["budgetPlan"]
                  and r1["fallbackUrl"] == snap["fallbackUrl"] and r1["bank"] == snap["bank"] and r1["remaining"] == snap["remaining"]
                  and r1["dark"] == snap["dark"] and r1["cards"] == 3 and "복원했어요" in r1["toast"], r1)
            check("D9 초기화 뒤 복원(체크 해제 백업) → firebaseConfig·민감정보는 없음(로컬 모드) · Gemini 키는 기기 localStorage 에만 그대로",
                  r1["cfg"] == "no" and page.evaluate("localStorage.getItem('council_app_v1_gemini_key')") == "AIzaSyGEMINI-fake-key-should-never-leave", r1["cfg"])
            check("D10 복원 뒤 localStorage 저장본에도 같은 상태(행사 3건·예비 주소·조직도 홍길동)",
                  page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('council_app_v1_state')); return s.events.length === 3 && s.settings.fallbackUrl === 'https://backup.example.org/council/' && s.org[0].name === '홍길동'; }"""))

            # 기기 연결 보존: 현재 기기에 firebaseConfig 가 있고, 백업에 없으면 그 연결 유지
            page.evaluate("""(cfg) => { const c = Council.collab.state; c.config = cfg; c.orgId = 'demo-team'; c.orgName = '데모 학생회'; c.uid = 'u-demo-1'; c.email = 'tester@example.com'; c.role = 'admin'; c.roleLabel = '회장 (관리자)'; c.configured = false; c.status = 'need_login'; App.toggleTheme(); App.toggleTheme(); }""", FAKE_CFG)
            page.wait_for_timeout(200)
            page.evaluate("(b) => Council.backup.restore(b)", b1); page.wait_for_timeout(400)
            keep = page.evaluate("""() => { const c = Council.state.settings.collab; return {org: c.orgId, uid: c.uid, email: c.email, apiKey: c.config ? c.config.apiKey : '', events: Council.state.events.length, fb: Council.state.settings.fallbackUrl}; }""")
            check("D11 백업에 firebaseConfig 가 빠져 있어도 지금 기기의 팀 연결 설정(config·org·uid·email)은 그대로 유지 · 데이터는 백업대로 복원",
                  keep["org"] == "demo-team" and keep["uid"] == "u-demo-1" and keep["email"] == "tester@example.com" and keep["events"] == 3
                  and keep["fb"] == FALLBACK_URL and page.evaluate("Council.state.settings.collab.config && Council.state.settings.collab.config.apiKey") == FAKE_CFG["apiKey"], keep)

            # 체크한 백업(포함)으로는 새 기기에서도 연결 복원
            page.evaluate("App.resetAll()"); page.wait_for_timeout(300)
            page.evaluate("Council.setImportMode('full')")
            page.set_input_files("#fileImport", path2); page.wait_for_timeout(500)
            r2 = page.evaluate("""() => { const c = Council.state.settings.collab; return {cfg: c.config, events: Council.state.events.length, fb: Council.state.settings.fallbackUrl}; }""")
            check("D12 firebaseConfig 포함 백업 복원: 전체 비우기 뒤에도 config 7키·행사 3건·예비 주소까지 그대로 복원",
                  r2["cfg"] == FAKE_CFG and r2["events"] == 3 and r2["fb"] == FALLBACK_URL, r2.get("events"))
            # 정리: 가짜 설정·Gemini 키 제거
            page.evaluate("() => { localStorage.removeItem('council_app_v1_gemini_key'); }")
            page.evaluate("App.resetAll()"); page.wait_for_timeout(250)
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])
        ctx1.close()

        # =====================================================================
        # E. 주 서버 404(계정 정지 모사) 생존 — 캐시로 100% 오픈 · 조용한 배너 · 🔄 안전 가드
        # =====================================================================
        print("\n[E] 주 서버 404(정지 모사) 생존 — 캐시로 100% 오픈 · 조용한 배너 + 예비 주소 · 🔄 안전 가드")
        ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR")
        p2 = ctx2.new_page()
        attach(p2, console_errors, page_errors, expected_network, "E:")
        try:
            ModeHandler.mode = "ok"
            p2.goto(base, wait_until="load")
            p2.wait_for_function("() => window.__councilReady === true", timeout=8000)
            p2.wait_for_timeout(250)
            load_sample(p2)
            p2.evaluate("App.go('settings')"); p2.wait_for_timeout(250)
            p2.fill("#fallbackUrlInput", FALLBACK_URL); p2.click("#btnSaveFallback"); p2.wait_for_timeout(300)
            p2.evaluate("App.go('events')"); p2.wait_for_timeout(250)
            ctrl = p2.evaluate(SW_WAIT_CONTROLLER)
            p2.wait_for_timeout(400)
            ci0 = p2.evaluate(CACHE_INFO)
            check("E1 준비: 예시 데이터 3건 · 예비 주소 저장 · SW 제어 · 캐시 my-council-app-v1.3.4 10개 · 남은 예산 354,500원",
                  ctrl == "controlled" and CACHE in ci0["keys"] and len(ci0[CACHE]) >= 10
                  and "354,500" in p2.locator("#topRemain").inner_text() and p2.evaluate("Council.state.settings.fallbackUrl") == FALLBACK_URL,
                  (ctrl, len(ci0.get(CACHE, [])), p2.locator("#topRemain").inner_text()))

            # ---- 주 서버를 404 로 (GitHub Pages 계정 정지 모사) ----
            ModeHandler.mode = "404"
            p2.reload(wait_until="load")
            p2.wait_for_function("() => window.__councilReady === true", timeout=10000)
            p2.wait_for_function("() => !document.getElementById('offlineBanner').classList.contains('hidden')", timeout=8000)
            p2.wait_for_timeout(300)
            e2 = p2.evaluate("""() => ({title: document.title, ver: (document.getElementById('version') || {}).textContent,
              cards: document.querySelectorAll('.event-card').length, remain: document.getElementById('topRemain').textContent,
              ready: window.__councilReady === true, bodyLen: document.body.innerText.length,
              events: Council.state.events.length, rec: Council.state.receipts.length, fb: Council.state.settings.fallbackUrl})""")
            check("E2 주 서버 404 인데도 새로고침 → 앱 100% 오픈: 타이틀·v1.3.4·행사 카드 3건·남은 예산 354,500원·영수증 유지",
                  "학생회 자동화" in e2["title"] and e2["ver"] == "v1.3.4" and e2["cards"] == 3 and "354,500" in e2["remain"]
                  and e2["ready"] and e2["bodyLen"] > 300 and e2["events"] == 3 and e2["fb"] == FALLBACK_URL, e2)
            b = p2.evaluate(BANNER_STATE)
            check("E3 조용한 배너: '📡 오프라인 모드로 계속 쓸 수 있어요' 표시 · 헤더 has-offline · 배너가 헤더 안에 들어감(배너 아래 ≤ 헤더 아래)",
                  b["visible"] and "📡 오프라인 모드로 계속 쓸 수 있어요" in b["text"] and b["hasOfflineCls"]
                  and b["bannerBottom"] <= b["headBottom"] + 1 and b["bannerTop"] >= 0, b)
            check("E4 배너가 본문을 가리지 않음(첫 카드 위 ≥ 헤더 아래) · 390px 넘침 0",
                  b["firstTop"] is not None and b["firstTop"] >= b["headBottom"] - 1 and b["overflow"] <= 1, b)
            check("E5 배너에 [예비 주소로 열기] 버튼 보임 · href = 저장한 예비 주소 · 새 창(target=_blank)",
                  b["fbVisible"] and not b["fbHidden"] and b["fbHref"] == FALLBACK_URL and b["fbTarget"] == "_blank", b)
            p2.screenshot(path=str(SHOT_BANNER), full_page=False)
            check("E6 스크린샷 pwa_council_v134_offline_banner_390_dark.png 저장(404 상태 · 오프라인 배너 + 예비 주소 버튼 · 행사 카드)",
                  SHOT_BANNER.exists() and SHOT_BANNER.stat().st_size > 10000, SHOT_BANNER.stat().st_size if SHOT_BANNER.exists() else 0)

            ci1 = p2.evaluate(CACHE_INFO)
            idx_txt_cached = p2.evaluate(CACHED_INDEX_TEXT)
            check("E7 정상 캐시 보존: my-council-app-v1.3.4 항목 10개 그대로 · 캐시된 index.html status 200·text/html · 404 본문('404 Not Found')으로 덮이지 않음",
                  CACHE in ci1["keys"] and len(ci1[CACHE]) >= 10 and ci1["indexHtml"] and ci1["indexHtml"]["status"] == 200
                  and "text/html" in ci1["indexHtml"]["ctype"] and "<!DOCTYPE html>" in idx_txt_cached
                  and "학생회 자동화" in idx_txt_cached and "404 Not Found" not in idx_txt_cached, (ci1.get(CACHE), ci1.get("indexHtml")))
            check("E8 localStorage 데이터 그대로(행사 3건·영수증·예비 주소)",
                  p2.evaluate("""() => { const s = JSON.parse(localStorage.getItem('council_app_v1_state')); return s.events.length === 3 && s.receipts.length === Council.state.receipts.length && s.settings.fallbackUrl === 'https://backup.example.org/council/'; }"""))

            # 🔄 버튼 — 안전 가드
            p2.evaluate("() => { window.__m404 = 1; window.__toastBefore = document.getElementById('toast').textContent; }")
            p2.click("#btnRefresh")
            p2.wait_for_timeout(1100)
            e9 = p2.evaluate("""() => { const t = document.getElementById('toast'); const h = document.getElementById('btnRefresh'); const sb = document.getElementById('btnSettingsRefresh');
              return {toast: t.textContent, shown: t.classList.contains('show'), marker: window.__m404, headTxt: h.textContent.trim(), headDisabled: h.disabled,
                headBusy: h.getAttribute('aria-busy'), sbTxt: sb ? sb.textContent.trim() : null, sbDisabled: sb ? sb.disabled : null,
                banner: !document.getElementById('offlineBanner').classList.contains('hidden'), events: Council.state.events.length,
                ver: (document.getElementById('version') || {}).textContent, net: Council.backup.netState}; }""")
            check("E9 404 상태에서 🔄 클릭 → 안전 가드: 토스트 '📡 서버에 연결할 수 없어요 — 지금 앱(캐시)은 그대로 두고 오프라인으로 계속 쓸 수 있어요' · 리로드 없음(마커 유지) · 버튼 복귀(🔄·활성)",
                  e9["shown"] and "서버에 연결할 수 없어요" in e9["toast"] and "오프라인으로 계속 쓸 수 있어요" in e9["toast"]
                  and e9["marker"] == 1 and e9["headTxt"] == "🔄" and e9["headDisabled"] is False and e9["headBusy"] == "false"
                  and (e9["sbTxt"] is None or (e9["sbTxt"].startswith("🔄") and e9["sbDisabled"] is False)), e9)
            ci2 = p2.evaluate(CACHE_INFO)
            check("E10 🔄 클릭 뒤에도 캐시 미삭제(항목 10개 그대로) · 앱 화면 유지(v1.3.4·행사 3건·배너 표시) · netState serverOk false/404",
                  CACHE in ci2["keys"] and len(ci2[CACHE]) == len(ci1[CACHE]) and e9["ver"] == "v1.3.4" and e9["events"] == 3
                  and e9["banner"] is True and e9["net"]["serverOk"] is False and e9["net"]["serverStatus"] == 404
                  and p2.evaluate("document.body.innerText.length") > 300, (ci2.get(CACHE), e9["net"]))
            fua = p2.evaluate("() => Council.refresh.forceUpdateApp()")
            p2.wait_for_timeout(400)
            ci3 = p2.evaluate(CACHE_INFO)
            check("E11 Council.refresh.forceUpdateApp() 반환값 {ok:false, reason:'server_down', status:404} · 캐시 여전히 그대로",
                  fua.get("ok") is False and fua.get("reason") == "server_down" and fua.get("status") == 404
                  and CACHE in ci3["keys"] and len(ci3[CACHE]) == len(ci1[CACHE]), fua)

            # 404 중에도 조회·작업이 계속된다 — 새 행사 등록 → 저장 → 다시 열기
            p2.evaluate("App.openNewEvent()"); p2.wait_for_timeout(250)
            p2.fill("#ne-name", "오프라인 테스트 행사"); p2.fill("#ne-start", "2027-01-05")
            p2.click("#btnCreateEvent"); p2.wait_for_timeout(350)
            e12 = p2.evaluate("""() => { const ev = Council.state.events.find(e => e.name === '오프라인 테스트 행사');
              const s = JSON.parse(localStorage.getItem('council_app_v1_state'));
              return {found: !!ev, n: Council.state.events.length, stored: s.events.some(e => e.name === '오프라인 테스트 행사')}; }""")
            check("E12 404 중에도 작업 가능: 새 행사 '오프라인 테스트 행사' 등록 → state 4건 · localStorage 저장",
                  e12["found"] and e12["n"] == 4 and e12["stored"], e12)
            p2.reload(wait_until="load")
            p2.wait_for_function("() => window.__councilReady === true", timeout=10000)
            p2.wait_for_function("() => !document.getElementById('offlineBanner').classList.contains('hidden')", timeout=8000)
            p2.wait_for_timeout(250)
            e13 = p2.evaluate("""() => ({cards: document.querySelectorAll('.event-card').length, n: Council.state.events.length,
              banner: !document.getElementById('offlineBanner').classList.contains('hidden'), ver: (document.getElementById('version') || {}).textContent,
              hasNew: Council.state.events.some(e => e.name === '오프라인 테스트 행사')})""")
            check("E13 404 상태에서 한 번 더 새로고침 → 행사 4건(새 행사 포함) 그대로 열림 · 배너 표시 · v1.3.4",
                  e13["cards"] == 4 and e13["n"] == 4 and e13["banner"] and e13["ver"] == "v1.3.4" and e13["hasNew"], e13)
            ci4 = p2.evaluate(CACHE_INFO)
            check("E14 두 번의 404 새로고침 뒤에도 캐시 항목 10개 유지 · index.html 정상본 유지",
                  CACHE in ci4["keys"] and len(ci4[CACHE]) >= 10 and "학생회 자동화" in p2.evaluate(CACHED_INDEX_TEXT), len(ci4.get(CACHE, [])))

            # 서버 500 · 200 이지만 HTML 아님(text/plain) 도 안전 가드
            p2.evaluate("() => { window.__m5 = 1; }")
            ModeHandler.mode = "500"; p2.wait_for_timeout(100)
            f500 = p2.evaluate("() => Council.refresh.forceUpdateApp()"); p2.wait_for_timeout(300)
            ci5 = p2.evaluate(CACHE_INFO)
            check("E15 서버 500 → forceUpdateApp {ok:false, reason:'server_down', status:500} · 캐시 미삭제 · 리로드 없음(마커 유지)",
                  f500.get("ok") is False and f500.get("reason") == "server_down" and f500.get("status") == 500
                  and p2.evaluate("window.__m5") == 1 and CACHE in ci5["keys"] and len(ci5[CACHE]) == len(ci1[CACHE]), (f500, len(ci5.get(CACHE, []))))
            ModeHandler.mode = "text"; p2.wait_for_timeout(100)
            prt = p2.evaluate("() => Council.backup.probeServer()")
            ftxt = p2.evaluate("() => Council.refresh.forceUpdateApp()"); p2.wait_for_timeout(300)
            ci6 = p2.evaluate(CACHE_INFO)
            check("E16 서버가 200 이지만 HTML 이 아닌 text/plain 이면 점검/오류 페이지로 간주: probe ok false · forceUpdateApp 거부 · 캐시 미삭제",
                  prt["ok"] is False and ftxt.get("ok") is False and ftxt.get("reason") == "server_down"
                  and CACHE in ci6["keys"] and len(ci6[CACHE]) == len(ci1[CACHE]), (prt, ftxt))

            # 서버 정상 복귀 → 새로고침 → 앱 정상 · 배너 사라짐 · 캐시 정상
            ModeHandler.mode = "ok"; p2.wait_for_timeout(100)
            p2.reload(wait_until="load")
            p2.wait_for_function("() => window.__councilReady === true", timeout=10000)
            p2.wait_for_function("() => document.getElementById('offlineBanner').classList.contains('hidden')", timeout=8000)
            p2.wait_for_timeout(500)
            e17 = p2.evaluate("""async () => ({bannerHidden: document.getElementById('offlineBanner').classList.contains('hidden'),
              hasOff: document.getElementById('top').classList.contains('has-offline'), net: Council.backup.netState,
              events: Council.state.events.length, ver: (document.getElementById('version') || {}).textContent,
              cachedText: await (async () => { const c = await caches.open('my-council-app-v1.3.4'); const r = await c.match('./index.html'); return r ? (await r.text()).slice(0, 200) : ''; })()})""")
            check("E17 서버 200 OK 복귀 → 새로고침: 배너 사라짐(has-offline 해제·netState ok) · 앱 v1.3.4 · 행사 4건 유지 · 캐시 정상본",
                  e17["bannerHidden"] and not e17["hasOff"] and e17["net"]["serverOk"] is True and e17["net"]["serverStatus"] == 200
                  and e17["events"] == 4 and e17["ver"] == "v1.3.4" and "<!DOCTYPE html>" in e17["cachedText"], e17["net"])
            # 서버 정상일 때 🔄 는 기존처럼 동작 (캐시 정리 후 리로드)
            p2.evaluate("() => { window.__mok = 1; }")
            res_ok = p2.evaluate("() => Council.refresh.forceUpdateApp()")
            p2.wait_for_function("() => window.__councilReady === true && typeof window.__mok === 'undefined'", timeout=12000)
            p2.wait_for_timeout(600)
            e18 = p2.evaluate("""async () => { const keys = await caches.keys(); const c = keys.includes('my-council-app-v1.3.4') ? await caches.open('my-council-app-v1.3.4') : null;
              return {keys: keys, n: c ? (await c.keys()).length : 0, events: Council.state.events.length, ver: (document.getElementById('version') || {}).textContent}; }""")
            check("E18 서버 200 OK 일 때 🔄 는 기존대로: ok true → 캐시 재생성(my-council-app-v1.3.4) → 리로드 · 행사 4건 유지",
                  res_ok.get("ok") is True and "my-council-app-v1.3.4" in e18["keys"] and e18["n"] >= 3 and e18["events"] == 4
                  and e18["ver"] == "v1.3.4", (res_ok, e18))
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        finally:
            ModeHandler.mode = "ok"
        ctx2.close()

        # =====================================================================
        # F. 완전 오프라인(context.set_offline) 생존
        # =====================================================================
        print("\n[F] 완전 오프라인 생존 — 캐시로 오픈 · 배너 · 🔄 미삭제 토스트 · 오프라인 작업 저장 · 복귀")
        ctx3 = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR")
        p3 = ctx3.new_page()
        attach(p3, console_errors, page_errors, expected_network, "F:")
        try:
            ModeHandler.mode = "ok"
            p3.goto(base, wait_until="load")
            p3.wait_for_function("() => window.__councilReady === true", timeout=8000)
            p3.wait_for_timeout(250)
            load_sample(p3)
            ctrl = p3.evaluate(SW_WAIT_CONTROLLER)
            p3.wait_for_timeout(400)
            ci0 = p3.evaluate(CACHE_INFO)
            check("F1 준비: 예시 데이터 3건 · SW 제어 · 캐시 10개", ctrl == "controlled" and len(ci0.get(CACHE, [])) >= 10, len(ci0.get(CACHE, [])))

            ctx3.set_offline(True)
            p3.wait_for_function("() => !document.getElementById('offlineBanner').classList.contains('hidden')", timeout=5000)
            p3.wait_for_timeout(200)
            b_off = p3.evaluate(BANNER_STATE)
            check("F2 오프라인 전환(offline 이벤트) → 배너 '📡 오프라인 모드로 계속 쓸 수 있어요' 표시 · 예비 주소 없어 버튼 숨김",
                  b_off["visible"] and "📡 오프라인 모드로 계속 쓸 수 있어요" in b_off["text"] and b_off["hasOfflineCls"] and b_off["fbHidden"], b_off)

            p3.reload(wait_until="load")
            p3.wait_for_function("() => window.__councilReady === true", timeout=10000)
            p3.wait_for_timeout(350)
            f3 = p3.evaluate("""() => ({ver: (document.getElementById('version') || {}).textContent, cards: document.querySelectorAll('.event-card').length,
              remain: document.getElementById('topRemain').textContent, online: navigator.onLine, events: Council.state.events.length,
              banner: !document.getElementById('offlineBanner').classList.contains('hidden'), bodyLen: document.body.innerText.length})""")
            b3 = p3.evaluate(BANNER_STATE)
            check("F3 완전 오프라인 새로고침 → 캐시로 앱 100% 오픈: v1.3.4 · 행사 카드 3건 · 남은 예산 354,500원 · 배너 표시 · 본문 가림 0",
                  f3["ver"] == "v1.3.4" and f3["cards"] == 3 and "354,500" in f3["remain"] and f3["online"] is False and f3["events"] == 3
                  and f3["banner"] and f3["bodyLen"] > 300 and b3["firstTop"] is not None and b3["firstTop"] >= b3["headBottom"] - 1, (f3, b3))
            pr_off = p3.evaluate("() => Council.backup.probeServer()")
            check("F4 오프라인 프로브: ok false · reason 'offline' · status 0",
                  pr_off["ok"] is False and pr_off["reason"] == "offline" and pr_off["status"] == 0, pr_off)

            p3.evaluate("() => { window.__moff = 1; }")
            p3.click("#btnRefresh"); p3.wait_for_timeout(700)
            f5 = p3.evaluate("""() => { const t = document.getElementById('toast'); const h = document.getElementById('btnRefresh'); const sb = document.getElementById('btnSettingsRefresh');
              return {toast: t.textContent, shown: t.classList.contains('show'), marker: window.__moff, headTxt: h.textContent.trim(), headDisabled: h.disabled,
                sbTxt: sb ? sb.textContent.trim() : null, sbDisabled: sb ? sb.disabled : null, events: Council.state.events.length}; }""")
            ci1 = p3.evaluate(CACHE_INFO)
            check("F5 오프라인에서 🔄 클릭 → 토스트 '오프라인 상태라 업데이트할 수 없어요 — 인터넷에 연결된 뒤 다시 눌러 주세요' · 리로드 없음 · 캐시 10개 그대로",
                  f5["shown"] and "오프라인 상태라 업데이트할 수 없어요" in f5["toast"] and "인터넷에 연결된 뒤" in f5["toast"]
                  and f5["marker"] == 1 and f5["headTxt"] == "🔄" and f5["headDisabled"] is False
                  and (f5["sbTxt"] is None or (f5["sbTxt"].startswith("🔄") and f5["sbDisabled"] is False))
                  and CACHE in ci1["keys"] and len(ci1[CACHE]) == len(ci0[CACHE]), (f5, len(ci1.get(CACHE, []))))

            # 오프라인 작업: 새 행사 등록 + 탭 전환 + 저장
            p3.evaluate("App.openNewEvent()"); p3.wait_for_timeout(200)
            p3.fill("#ne-name", "오프라인 등록 행사"); p3.fill("#ne-start", "2027-01-06")
            p3.click("#btnCreateEvent"); p3.wait_for_timeout(300)
            p3.evaluate("App.go('tasks')"); p3.wait_for_timeout(250)
            f6 = p3.evaluate("""() => ({n: Council.state.events.length, has: Council.state.events.some(e => e.name === '오프라인 등록 행사'),
              stored: JSON.parse(localStorage.getItem('council_app_v1_state')).events.length, tasksLen: document.getElementById('view').innerText.length})""")
            check("F6 오프라인에서도 작업 가능: 새 행사 '오프라인 등록 행사' 등록(4건) · localStorage 저장 · 할 일 탭 정상 렌더",
                  f6["n"] == 4 and f6["has"] and f6["stored"] == 4 and f6["tasksLen"] > 50, f6)

            ctx3.set_offline(False)
            p3.wait_for_function("() => document.getElementById('offlineBanner').classList.contains('hidden')", timeout=8000)
            p3.wait_for_timeout(300)
            f7 = p3.evaluate("""() => ({online: navigator.onLine, bannerHidden: document.getElementById('offlineBanner').classList.contains('hidden'),
              net: Council.backup.netState, probe: null, hasOff: document.getElementById('top').classList.contains('has-offline')})""")
            check("F7 온라인 복귀 → 서버 200 확인 → 배너 자동으로 사라짐(has-offline 해제·serverOk true)",
                  f7["online"] is True and f7["bannerHidden"] and not f7["hasOff"] and f7["net"]["serverOk"] is True, f7)
        except Exception:
            try:
                ctx3.set_offline(False)
            except Exception:
                pass
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx3.close()

        # =====================================================================
        # G. 콘솔 · 페이지 오류
        # =====================================================================
        print("\n[G] 콘솔·페이지 오류")
        check("G1 페이지 오류(uncaught pageerror) 0건", len(page_errors) == 0, page_errors[:6])
        check("G2 콘솔 오류 0건 (404·오프라인 모사 중 예상된 'Failed to load resource' 만 제외)",
              len(console_errors) == 0, console_errors[:6])
        print(f"  (참고: 404/오프라인 모사 중 예상된 네트워크 실패 콘솔 {len(expected_network)}건은 정상으로 분류)")
        browser.close()
    srv.shutdown()

    passed = sum(1 for r in RESULTS if r["ok"])
    total = len(RESULTS)
    print(f"\n=== 결과: {passed}/{total} PASS ===")
    for r in RESULTS:
        if not r["ok"]:
            print("  FAIL:", r["name"], "|", r["detail"])
    RESULT_JSON.write_text(json.dumps({"passed": passed, "total": total, "results": RESULTS,
                                       "expected_network_console": len(expected_network)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("results ->", RESULT_JSON)
    raise SystemExit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
