#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.4.0 — Playwright 헤드리스 전수 검증 (verify_v140_diet.py)

검증 범위
  A. 정적 검사 — v1.4.0 · sw.js CACHE_NAME my-council-app-v1.4.0 · Cache-First/200OK/install allOk/SERVER_STATUS 유지 ·
     app.js 다이어트 구조(stepAttr plan/receipt/closing 만, approval/notice 없음) · 설정 4장/고급 숨김 · README v1.4.0
  B. 정상 부팅 + 기존 데이터 보존 — 하단 4탭 · 캐시 10개 · 예시 데이터(행사 3건·문서 13·영수증 5·장부 40·남은 예산 354,500원·기한 미준수 2건)
  C. 행사 탭 — 딱 3단계(계획·예산 / 영수증 / 결산), 승인요청·공지 없음, 예산·영수증·결산 합계 일치, 엑셀(CSV)·A4 인쇄(고르기 모달→미리보기), 접힌 코멘트
  D. 할 일 탭 — 다가오는 마감 + 내 할 일 추가 딱 2칸, 규칙 코드(R-01 등) 0건, K-YOULIFE 요약/접힘 목록 1탭 완료, 완료한 마감 접힘,
     내 할 일 추가 → 새로고침 유지 → 완료/해제 → 삭제
  E. 감사 탭 — 입출금·잔액 한눈에(3개 숫자 정확) + 영수증 빠진 것만 체크(2건) + 엑셀/인쇄 3버튼 + 전자장부 접힌 1줄(40행), 열기 › 이동
  F. 설정 탭 — 기본 카드 4장 · 고급 설정(숨김) 접힘/펼침(9개 도구) · 비관리자 화면 간소화 · 예비 주소 · 전체 백업/복원 라운드트립 · 로그인·연결 열기
  S. 대표 스크린샷 4장(390×844 다크, 넘침 0) — events / tasks / audit / settings
  404. 주 서버 404(계정 정지 모사) 생존 — 캐시로 100% 오픈 · 조용한 배너 + 예비 주소 · 🔄 안전 가드 · 캐시 10개 보존 · 404 중 작업·저장
  OFF. 완전 오프라인 생존 — 캐시 오픈 · 배너 · 오프라인 작업 저장 · 복귀 시 배너 해제
  H. 실사용 흐름 — 새 행사 추가 → 1 계획·예산(예산안 품목 100,000원) → 2 영수증(품목→금액 자동 30,000원·서명·장부 체크) →
     3 결산 자동 합계(예산 100,000·지출 30,000·남음 70,000)·결산안 채우기·엑셀·A4 인쇄 → 새로고침 유지 →
     할 일 마감 체크/해제 + 내 할 일 추가/완료/삭제(규칙 코드 0) → 감사 숫자·빠진 것·엑셀/인쇄 → 재확인
  G. 콘솔·페이지 오류 — 페이지 오류 0 · (404/오프라인 모사 중 예상된 네트워크 실패 제외) 콘솔 오류 0

실행:  work/pw work/my-council-app/verify_v140_diet.py
산출:  tool-results/pwa_council_v140_diet_results.json + 대표 스크린샷 4장
"""
import functools
import http.server
import json
import re
import socketserver
import struct
import threading
import time
import traceback
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)

SHOT_EVENTS = OUT / "pwa_council_v140_events_390_dark.png"
SHOT_TASKS = OUT / "pwa_council_v140_tasks_390_dark.png"
SHOT_AUDIT = OUT / "pwa_council_v140_audit_390_dark.png"
SHOT_SETTINGS = OUT / "pwa_council_v140_settings_390_dark.png"
RESULT_JSON = OUT / "pwa_council_v140_diet_results.json"

STORAGE_KEY = "council_app_v1_state"
CACHE = "my-council-app-v1.4.0"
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
  const mine = await caches.open('my-council-app-v1.4.0');
  const hit = await mine.match('./index.html');
  out.indexHtml = hit ? {status: hit.status, ctype: hit.headers.get('content-type') || ''} : null;
  return out;
}"""

CACHED_INDEX_TEXT = """async () => {
  const mine = await caches.open('my-council-app-v1.4.0');
  const hit = await mine.match('./index.html');
  return hit ? await hit.text() : '';
}"""

BANNER_STATE = """() => {
  const b = document.getElementById('offlineBanner');
  const top = document.getElementById('top');
  const t = top.getBoundingClientRect();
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

PNG_SIZE = lambda p: (struct.unpack(">II", Path(p).read_bytes()[16:24]) if Path(p).exists() and Path(p).stat().st_size > 24 else (0, 0))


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


def load_sample(page, via_button=False):
    if via_button:
        page.click("#btnLoadSample")
    else:
        page.evaluate("() => { Council.loadSample(); }")
    page.wait_for_function("() => Council.state.events.length === 3", timeout=8000)
    page.wait_for_timeout(250)


def wait_ready(page, timeout=10000):
    page.wait_for_function("() => window.__councilReady === true", timeout=timeout)
    page.wait_for_timeout(250)


def go_tab(page, tab):
    page.click("#tabs button[data-tab='%s']" % tab)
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
        # A. 정적 검사
        # =====================================================================
        print("\n[A] 정적 검사 — v1.4.0 · sw.js v1.4.0 · 다이어트 구조")
        sw_txt = (ROOT / "sw.js").read_text(encoding="utf-8")
        app_txt = (ROOT / "app.js").read_text(encoding="utf-8")
        idx_txt = (ROOT / "index.html").read_text(encoding="utf-8")
        css_txt = (ROOT / "styles.css").read_text(encoding="utf-8")
        readme_txt = (ROOT / "README.md").read_text(encoding="utf-8")
        check("A1 sw.js CACHE_NAME = \"my-council-app-v1.4.0\" · CACHE_PREFIX 유지",
              'CACHE_NAME = "my-council-app-v1.4.0";' in sw_txt and 'CACHE_PREFIX = "my-council-app-";' in sw_txt, sw_txt[:200])
        check("A2 sw.js Cache-First(Stale-While-Revalidate) 유지 — matchShell 즉시 반환 + 백그라운드 revalidate",
              "const hit = await matchShell(cache, req, isNav);" in sw_txt and "return { res: hit, bg: revalidate(" in sw_txt,
              sw_txt[:300])
        check("A3 sw.js isCacheable: res.ok && res.status === 200 · HTML 은 content-type text/html 만",
              "if (!res || !res.ok || res.status !== 200) return false;" in sw_txt and 'ct.indexOf("text/html") === -1' in sw_txt,
              sw_txt[:300])
        check("A4 sw.js install allOk(앱 셸 10개 모두 200 OK) · 실패 시 throw(기존 캐시 유지) · SERVER_STATUS · _health/sw.js 미가로채기 · SKIP_WAITING",
              "if (!allOk) throw new Error(" in sw_txt and sw_txt.count('"./') >= 10 and "type: \"SERVER_STATUS\"" in sw_txt
              and 'url.searchParams.has("_health")' in sw_txt and '"SKIP_WAITING"' in sw_txt
              and "indexOf(CACHE_PREFIX) === 0 && k !== CACHE_NAME" in sw_txt, sw_txt[:300])
        check("A5 app.js: APP_VERSION = v1.4.0 · probePrimaryServer · forceUpdateApp 200 OK 안전 가드 순서 유지",
              "const APP_VERSION = 'v1.4.0';" in app_txt and "async function probePrimaryServer()" in app_txt
              and "if (!probe.ok) {" in app_txt and app_txt.find("if (!probe.ok) {") < app_txt.find("await clearAppCaches()")
              and "reason: 'server_down'" in app_txt and "const SERVER_DOWN_UPDATE_MSG = '📡 서버에 연결할 수 없어요" in app_txt, app_txt[:200])
        check("A6 app.js: 전체 백업/복원·예비 주소 유지 — BACKUP_SCHEMA council-backup/1.0 · buildFullBackup/restoreFullBackup · https 검증",
              "const BACKUP_SCHEMA = 'council-backup/1.0';" in app_txt and "function buildFullBackup(includeCollab)" in app_txt
              and "function restoreFullBackup(j)" in app_txt and "function validateFallbackUrl(raw)" in app_txt
              and "c.config = null; c.configured = false;" in app_txt, app_txt[:200])
        check("A7 app.js: Firebase 팀 공유·6자리 승인번호·팀원 관리·viewer 배지(🟢 실시간 동기화 중) 유지",
              "function subscribeData()" in app_txt and "createPinInvite()" in app_txt and "function teamManageCardHTML()" in app_txt
              and "🟢 실시간 동기화 중" in app_txt and "function pinJoinCardHTML()" in app_txt, app_txt[:200])
        check("A8 app.js 행사 워크스페이스는 딱 3단계 — stepAttr('plan'/'receipt'/'closing') 만, approval/notice 없음",
              "stepAttr('plan')" in app_txt and "stepAttr('receipt')" in app_txt and "stepAttr('closing')" in app_txt
              and "stepAttr('approval')" not in app_txt and "stepAttr('notice')" not in app_txt, app_txt[:200])
        check("A9 app.js 다이어트 문구·구조 — 계획·예산, 다가오는 마감, 내 할 일 추가, 입출금·잔액 한눈에, 영수증 빠진 것만 체크, 엑셀/인쇄 내려받기, 고급 설정 (숨김)",
              all(x in app_txt for x in ["계획·예산", "다가오는 마감", "내 할 일 추가", "입출금·잔액 한눈에", "영수증 빠진 것만 체크", "엑셀/인쇄 내려받기", "⚙️ 고급 설정 (숨김)", "🔄 최신 버전 새로고침", "🛡️ 백업·복원 (+ 예비 주소)"]),
              "missing some")
        check("A10 app.js 설정 고급 접힘 안에 7개 도구 + 회비·예산 입력(고급) + 감사 일정·판정(고급) — 구 백업 라벨",
              "💾 구 백업·복원" in app_txt and "id=\"foldFinanceTools\"" in app_txt and "id=\"foldAuditTools\"" in app_txt
              and "🧩 규칙팩 (범용 · JSON)" in app_txt and "📅 공휴일" in app_txt and "👥 조직도·연락처" in app_txt
              and "✨ AI 추천글" in app_txt and "🎨 표시" in app_txt, app_txt[:200])
        check("A11 index.html: 하단 4탭(events/tasks/audit/settings) · #offlineBanner · #btnFallbackOpen · 푸터 v1.4.0",
              'data-tab="events"' in idx_txt and 'data-tab="tasks"' in idx_txt and 'data-tab="audit"' in idx_txt and 'data-tab="settings"' in idx_txt
              and 'id="offlineBanner"' in idx_txt and 'id="btnFallbackOpen"' in idx_txt and '<span id="version">v1.4.0</span>' in idx_txt, idx_txt[:200])
        check("A12 styles.css: v1.4.0 다이어트 스타일(.audit-nums/.ws-summary/.task-what/.advanced-fold/.print-pick-row) · 오프라인 배너 스타일 유지",
              ".audit-nums{" in css_txt and ".ws-summary{" in css_txt and ".task-what{" in css_txt and ".advanced-fold{" in css_txt
              and ".print-pick-row{" in css_txt and ".offline-banner{" in css_txt and ".top.has-offline + .view{" in css_txt, css_txt[-300:])
        check("A13 README.md: 제목·요약 v1.4.0 · 4탭 다이어트 설명 · verify_v140_diet.py 안내",
              "v1.4.0" in readme_txt.split("\n")[0] and "4탭 화면 다이어트" in readme_txt and "verify_v140_diet.py" in readme_txt, readme_txt[:120])

        # =====================================================================
        # B~F. 정상 서버 — 부팅 · 데이터 보존 · 4탭
        # =====================================================================
        print("\n[B] 정상 부팅 + 기존 데이터(예시 3건) 보존")
        ctx1 = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR", accept_downloads=True)
        page = ctx1.new_page()
        attach(page, console_errors, page_errors, expected_network, "B:")
        try:
            ModeHandler.mode = "ok"
            page.goto(base, wait_until="load")
            wait_ready(page)
            check("B1 타이틀 '학생회 자동화' · #version v1.4.0 · Council.version v1.4.0 · 푸터 v1.4.0",
                  "학생회 자동화" in page.title() and page.locator("#version").inner_text().strip() == "v1.4.0"
                  and page.evaluate("Council.version") == "v1.4.0" and "v1.4.0" in page.locator("#footerVersion").inner_text(),
                  (page.locator("#version").inner_text(), page.evaluate("Council.version")))
            ctrl = page.evaluate(SW_WAIT_CONTROLLER)
            page.wait_for_timeout(300)
            ci = page.evaluate(CACHE_INFO)
            check("B2 SW 등록·제어 · 캐시 my-council-app-v1.4.0 앱 셸 10개",
                  ctrl == "controlled" and CACHE in ci["keys"] and len(ci[CACHE]) >= 10, (ctrl, ci))
            bs = page.evaluate(BANNER_STATE)
            check("B3 정상 상태: 오프라인 배너 숨김 · 예비 주소 버튼 숨김 · 390px 넘침 0",
                  bs["hidden"] and not bs["visible"] and bs["fbHidden"] and bs["overflow"] <= 1, bs)
            tabs = page.evaluate("Array.from(document.querySelectorAll('#tabs button')).map(b => ({t: b.dataset.tab, l: b.querySelector('.tab-label').textContent}))")
            check("B4 하단 4탭 유지 — 행사 / 할 일 / 감사 / 설정 (정확히 4개)",
                  tabs == [{"t": "events", "l": "행사"}, {"t": "tasks", "l": "할 일"}, {"t": "audit", "l": "감사"}, {"t": "settings", "l": "설정"}], tabs)
            page.click("#btnOnboardDefault")
            page.wait_for_timeout(300)
            load_sample(page, via_button=True)
            snap = page.evaluate("""() => {
              const st = Council.state; const s = Council.summarize(); const lt = Council.ledgerTotals();
              return {events: st.events.length, docs: st.docs.length, receipts: st.receipts.length, ledger: st.ledger.length,
                taskDone: Object.keys(st.taskDone).length, lateCount: s.lateCount, remainingAll: s.remainingAll,
                budgetTotalAll: s.budgetTotalAll, closingTotalAll: s.closingTotalAll,
                income: lt.income, expense: lt.expense, balance: lt.balance, rows: lt.rows, bankMatch: lt.bankMatch};
            }""")
            check("B5 예시 데이터 보존: 행사 3 · 문서 13 · 영수증 5 · 장부 40 · 남은 예산 354,500원 · 기한 미준수 2건 · 총수입 3,525,146 / 총지출 1,436,500 / 잔액 2,088,646",
                  snap["events"] == 3 and snap["docs"] == 13 and snap["receipts"] == 5 and snap["ledger"] == 40
                  and snap["lateCount"] == 2 and snap["remainingAll"] == 354500 and snap["budgetTotalAll"] == 1791000
                  and snap["closingTotalAll"] == 1436500 and snap["income"] == 3525146 and snap["expense"] == 1436500
                  and snap["balance"] == 2088646 and snap["rows"] == 40 and snap["bankMatch"] is True, snap)
            ev = page.evaluate("""() => ({cards: document.querySelectorAll('.event-card').length,
              txt: document.getElementById('view').innerText.replace(/\\s+/g, ' '), top: document.getElementById('topRemain').textContent,
              names: Array.from(document.querySelectorAll('.event-card .t')).map(e => e.textContent),
              metas: Array.from(document.querySelectorAll('.event-card')).map(e => e.innerText.replace(/\\s+/g, ' '))})""")
            check("B6 행사 탭: 카드 3건 · '행사 3' · '기한 미준수 2건' · 헤더 '남은 예산 354,500원' · 카드별 남은 예산(71,000 / 9,500 / 274,000원)",
                  ev["cards"] == 3 and "행사 3" in ev["txt"] and "기한 미준수 2건" in ev["txt"] and "354,500" in ev["top"]
                  and "남음 71,000원" in ev["metas"][0] and "남음 9,500원" in ev["metas"][1] and "남음 274,000원" in ev["metas"][2], ev)
            check("B7 localStorage 저장본도 동일(행사 3·영수증 5·장부 40)",
                  page.evaluate("() => { const s = JSON.parse(localStorage.getItem('council_app_v1_state')); return s.events.length === 3 && s.receipts.length === 5 && s.ledger.length === 40; }"))
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])

        # ---------------------------------------------------------------------
        print("\n[C] 행사 탭 — 딱 3단계 (① 계획·예산 ② 영수증 ③ 결산)")
        try:
            page.click(".event-card")
            page.wait_for_selector("#wsName")
            page.wait_for_timeout(300)
            c1 = page.evaluate("""() => Array.from(document.querySelectorAll('details.step')).map(d => ({
              step: d.dataset.step, num: (d.querySelector('.num') || {}).textContent, name: (d.querySelector('.name') || {}).textContent,
              sum: (d.querySelector('summary') || {}).innerText.replace(/\\s+/g, ' '), open: d.open}))""")
            check("C1 행사 화면(details.step)이 정확히 3단계 — 1 계획·예산 / 2 영수증 / 3 결산 (순서·번호·이름)",
                  len(c1) == 3 and [x["step"] for x in c1] == ["plan", "receipt", "closing"]
                  and [x["num"] for x in c1] == ["1", "2", "3"]
                  and [x["name"] for x in c1] == ["계획·예산", "영수증", "결산"], c1)
            wstxt = page.locator("#view").inner_text()
            check("C2 승인요청·공지 단계 없음(데이터 보존은 state 그대로) · 기본은 3단계 접힘",
                  "승인요청" not in wstxt and "공지" not in wstxt
                  and page.evaluate("document.querySelectorAll('details.step[data-step=\"approval\"], details.step[data-step=\"notice\"]').length") == 0
                  and all(not x["open"] for x in c1), wstxt[:200])
            head = page.evaluate("""() => ({remain: document.getElementById('wsRemain').innerText.replace(/\\s+/g, ' '), name: document.getElementById('wsName').textContent})""")
            check("C3 행사 헤더·단계 요약: 남은 예산 71,000원 · 1단계 '기한 미준수 · 300,000원' · 2단계 '1건 · 229,000원' · 3단계 '지출 229,000원 · 차이 -23.7%'",
                  "남은 예산 71,000원" in head["remain"] and "로컬 브랜딩" in head["name"]
                  and "기한 미준수" in c1[0]["sum"] and "300,000원" in c1[0]["sum"] and "기한 10/20" in c1[0]["sum"]
                  and "1건 · 229,000원" in c1[1]["sum"] and "서명 남음 0 · 장부 미입력 0" in c1[1]["sum"]
                  and "승인" in c1[2]["sum"] and "지출 229,000원" in c1[2]["sum"] and "-23.7%" in c1[2]["sum"], (head, [x["sum"] for x in c1]))

            # 1단계 열기
            page.click("details.step[data-step='plan'] > summary")
            page.wait_for_timeout(300)
            p1 = page.evaluate("""() => { const d = document.querySelector('details.step[data-step="plan"]');
              return {open: d.open, txt: d.innerText.replace(/\\s+/g, ' '),
                purpose: (document.getElementById('wsPurpose') || {}).value || '',
                groups: d.querySelectorAll('.group').length,
                docFields: d.querySelectorAll('[data-ent="doc"][data-field="submittedAt"]').length,
                hasTemplate: !!document.getElementById('btnAiPlanTemplate'), hasGemini: !!document.getElementById('btnAiPlanGemini'),
                overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("C4 1 계획·예산 = 기획안 + 예산안 통합 열림 — 두 섹션·목적/장소/예산 입력·예산안 품목 편집기·추천글 도우미(접힘) · 넘침 0",
                  p1["open"] and "① 기획안 · 사업 내용" in p1["txt"] and "② 예산안 — 항목별 예산" in p1["txt"]
                  and "로컬 브랜딩" in p1["purpose"] and p1["groups"] >= 1 and p1["docFields"] == 2
                  and p1["hasTemplate"] and p1["hasGemini"] and p1["overflow"] <= 1, p1)
            page.evaluate("() => App.rerender()")
            page.wait_for_timeout(150)
            check("C4b 렌더가 다시 되어도 열어 둔 단계(1 계획·예산) 유지",
                  page.evaluate("document.querySelector('details.step[data-step=\"plan\"]').open") is True)

            # 2단계 열기
            page.click("details.step[data-step='receipt'] > summary")
            page.wait_for_timeout(300)
            p2 = page.evaluate("""() => { const d = document.querySelector('details.step[data-step="receipt"]');
              const rc = d.querySelector('.receipt-card');
              return {open: d.open, cards: d.querySelectorAll('.receipt-card').length,
                id: rc ? rc.dataset.receiptId : '', txt: rc ? rc.innerText.replace(/\\s+/g, ' ') : '',
                kyOn: rc ? !!rc.querySelector('.ky-chk.on') : false,
                a4InCard: rc ? rc.querySelectorAll('button').length && rc.innerText.includes('A4') : false,
                editBtn: rc ? !!Array.from(rc.querySelectorAll('button')).find(b => b.textContent.includes('편집')) : false,
                overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("C5 2 영수증 — 영수증 카드(10-24-01 · 229,000원 · 서명 ✓ 2026-10-26 · 장부 ✓ 입력됨 · K-YOULIFE ☑) · 편집/삭제 · A4 인쇄는 결산으로 이동",
                  p2["open"] and p2["cards"] == 1 and p2["id"] == "r_1024_01"
                  and "229,000원" in p2["txt"] and "서명 ✓ 2026-10-26" in p2["txt"] and "장부 ✓ 입력됨" in p2["txt"]
                  and p2["kyOn"] and p2["editBtn"] and not p2["a4InCard"] and p2["overflow"] <= 1, p2)

            # 3단계 열기
            page.click("details.step[data-step='closing'] > summary")
            page.wait_for_timeout(300)
            p3 = page.evaluate("""() => { const d = document.querySelector('details.step[data-step="closing"]');
              return {open: d.open, sums: Array.from(d.querySelectorAll('.ws-sum-box')).map(x => x.innerText.replace(/\\s+/g, ' ')),
                txt: d.innerText.replace(/\\s+/g, ' '),
                btns: Array.from(d.querySelectorAll('.ws-export-row button')).map(b => ({id: b.id, t: b.innerText.trim()})),
                overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("C6 3 결산 — 한 장 요약(예산 300,000 / 지출 229,000 / 남은 금액 71,000) + 결산안·결과보고서 + 엑셀/A4 인쇄 버튼 3개 · 넘침 0",
                  p3["open"] and p3["sums"] == ["예산 300,000", "지출 229,000", "남은 금액 71,000"]
                  and "① 결산안" in p3["txt"] and "② 결과보고서" in p3["txt"] and "③ 내보내기 · 인쇄" in p3["txt"]
                  and [b["id"] for b in p3["btns"]] == ["btnWsExportCsv", "btnWsExportCsvMasked", "btnWsPrintReceipts"]
                  and p3["overflow"] <= 1, p3)
            # 엑셀 내려받기
            with page.expect_download() as d_csv:
                page.click("#btnWsExportCsv")
            csv_path = d_csv.value.path()
            csv_txt = Path(csv_path).read_text(encoding="utf-8")
            check("C6b 결산 [📊 엑셀(CSV)] 다운로드 — council_ledger_YYYY-MM-DD.csv · BOM · 40행 + 수입/지출/합계 꼬리말",
                  d_csv.value.suggested_filename.startswith("council_ledger_") and d_csv.value.suggested_filename.endswith(".csv")
                  and csv_txt.startswith("\ufeff") and "번호,거래분류,거래일자,행사명,통장내역,품목상세,영수증번호,거래금액,비고/기한미준수" in csv_txt
                  and "수입총액,,,,,,,3525146," in csv_txt and "지출총액,,,,,,,1436500," in csv_txt and "합계,,,,,,,2088646," in csv_txt
                  and len(csv_txt.splitlines()) == 44, (d_csv.value.suggested_filename, len(csv_txt.splitlines())))
            # A4 인쇄 — 영수증 고르기 모달 → 미리보기
            page.click("#btnWsPrintReceipts")
            page.wait_for_timeout(250)
            pc1 = page.evaluate("""() => ({sheet: !!document.getElementById('printChooserSheet'),
              n: document.querySelectorAll('#printChooserSheet [data-print-pick]').length,
              modalHidden: document.getElementById('modal').classList.contains('hidden')})""")
            page.click('#printChooserSheet [data-print-pick="r_1024_01"]')
            page.wait_for_timeout(300)
            pv = page.evaluate("""() => ({pvHidden: document.getElementById('printPreview').classList.contains('hidden'),
              sheet: !!document.querySelector('#printPreview .a4-sheet'),
              txt: (document.querySelector('#printPreview .a4-sheet') || {innerText: ''}).innerText.replace(/\\s+/g, ' '),
              modalHidden: document.getElementById('modal').classList.contains('hidden')})""")
            check("C6c 결산 [🖨 영수증 A4 인쇄] → 영수증 고르기 모달(5건) → 고르면 A4 미리보기('아라가야 냉면 창포점' · 229,000원 · 모달 닫힘)",
                  pc1["sheet"] and pc1["n"] == 5 and not pc1["modalHidden"]
                  and not pv["pvHidden"] and pv["sheet"] and "아라가야 냉면 창포점" in pv["txt"] and "229,000원" in pv["txt"] and pv["modalHidden"], (pc1, pv))
            page.evaluate("() => App.closePrint()")
            page.wait_for_timeout(150)
            check("C6d 인쇄 미리보기 닫기 → 숨김", page.evaluate("document.getElementById('printPreview').classList.contains('hidden')"))
            # 코멘트 접힘
            cm = page.evaluate("""() => { const d = document.getElementById('foldComments'); return d ? {open: d.open, sum: d.querySelector('summary').innerText} : null; }""")
            check("C7 확인·승인 코멘트는 접힌 한 줄", cm and not cm["open"] and "확인·승인 코멘트 (0)" in cm["sum"], cm)
            check("C8 열어 둔 3단계 모두 렌더 뒤에도 유지",
                  page.evaluate("""() => { App.rerender(); const o = s => document.querySelector('details.step[data-step="' + s + '"]').open; return o('plan') && o('receipt') && o('closing'); }""") is True)

            # 승인 완료된 행사(e3) 확인
            page.evaluate("() => App.go('events')")
            page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e3']")
            page.wait_for_selector("#wsName")
            page.wait_for_timeout(200)
            c9 = page.evaluate("""() => { const st = document.querySelectorAll('details.step');
              return {n: st.length, sums: Array.from(st).map(d => d.querySelector('summary').innerText.replace(/\\s+/g, ' ')),
                remain: document.getElementById('wsRemain').innerText.replace(/\\s+/g, ' '),
                overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("C9 다른 행사(종강 페스타)도 3단계 — 1·3단계 '승인' · 남은 예산 274,000원 · 넘침 0",
                  c9["n"] == 3 and "승인" in c9["sums"][0] and "800,000원" in c9["sums"][0] and "승인" in c9["sums"][2]
                  and "남은 예산 274,000원" in c9["remain"] and c9["overflow"] <= 1, c9)
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])

        # ---------------------------------------------------------------------
        print("\n[D] 할 일 탭 — 다가오는 마감 + 내 할 일 추가 딱 2칸 (규칙 코드 숨김)")
        try:
            go_tab(page, "tasks")
            d1 = page.evaluate("""() => ({secs: Array.from(document.querySelectorAll('#view h2.sec')).map(h => ({id: h.id, t: h.textContent})),
              body: document.body.innerText})""")
            check("D1 섹션 딱 2개 — '다가오는 마감' · '내 할 일 추가'",
                  d1["secs"] == [{"id": "secUpcoming", "t": "다가오는 마감"}, {"id": "secMyTasks", "t": "내 할 일 추가"}], d1["secs"])
            rcodes = re.findall(r"R-\d{2}", d1["body"])
            check("D2 화면 어디에도 규칙 코드(R-01 등) 없음 — 0건 · '규칙팩' 같은 어려운 말 없음",
                  len(rcodes) == 0 and "규칙" not in page.locator("#view").inner_text(), rcodes[:5])
            d3 = page.evaluate("""() => { const u = document.getElementById('upcomingCard');
              const ky = document.getElementById('kyPendingSummary');
              const f = document.getElementById('foldKyPending'); const fd = document.getElementById('foldDoneTasks');
              return {upTxt: u.innerText.replace(/\\s+/g, ' '), kyTxt: ky ? ky.innerText.replace(/\\s+/g, ' ') : '',
                kyFoldOpen: f ? f.open : null, kyFoldSum: f ? f.querySelector('summary').innerText : '',
                doneFoldOpen: fd ? fd.open : null, doneFoldSum: fd ? fd.querySelector('summary').innerText : ''}; }""")
            check("D3 다가오는 마감: 완료된 마감은 접고 '챙길 마감 없음' · K-YOULIFE 입력 대기 35건(기한 지남 34 · 오늘/임박 1) 쉬운 한글 요약 + 접힌 목록 · 완료한 마감 (21) 접힘",
                  "지금 챙길 마감이 없어요" in d3["upTxt"] and "K-YOULIFE 전자장부에 아직 입력하지 않은 항목 35건" in d3["kyTxt"]
                  and "기한 지남 34건" in d3["kyTxt"] and "오늘/임박 1건" in d3["kyTxt"]
                  and d3["kyFoldOpen"] is False and "K-YOULIFE 입력 대기 목록 (35건)" in d3["kyFoldSum"]
                  and d3["doneFoldOpen"] is False and "완료한 마감 (21)" in d3["doneFoldSum"], d3)
            # K-YOULIFE 목록 펼쳐 1탭 완료 → 되돌리기
            page.click("#foldKyPending > summary")
            page.wait_for_timeout(200)
            n_open = page.evaluate("document.querySelectorAll('#foldKyPending .ky-item').length")
            first_key = page.evaluate("document.querySelector('#foldKyPending .ky-item').dataset.kyItem")
            page.click("#foldKyPending .ky-item:first-child .ky-chk")
            page.wait_for_timeout(250)
            after = page.evaluate("""(id) => ({pendingTxt: document.getElementById('kyPendingSummary').innerText.replace(/\\s+/g, ' '),
              stored: JSON.parse(localStorage.getItem('council_app_v1_state')).ledger.find(l => l.id === id).kYoulifeEntered})""", first_key)
            page.evaluate("(id) => App.toggleKYoulife(id)", first_key)
            page.wait_for_timeout(250)
            back = page.evaluate("() => document.getElementById('kyPendingSummary').innerText.replace(/\\s+/g, ' ')")
            check("D4 K-YOULIFE 입력 대기 목록 35건 펼침 → 첫 항목 ☐ 1탭 완료(대기 34건·localStorage 저장) → 다시 눌러 원복(35건)",
                  n_open == 35 and "34건" in after["pendingTxt"] and after["stored"] is True and "35건" in back, (n_open, after, back))
            # 완료한 마감 펼침
            page.evaluate("() => { const f = document.getElementById('foldDoneTasks'); f.open = true; }")
            page.wait_for_timeout(200)
            dt = page.evaluate("""() => ({n: document.querySelectorAll('#foldDoneTasks .task').length,
              allDone: Array.from(document.querySelectorAll('#foldDoneTasks .task')).every(t => t.classList.contains('done')),
              sample: (document.querySelector('#foldDoneTasks .task') || {innerText: ''}).innerText.replace(/\\s+/g, ' ')})""")
            check("D5 완료한 마감 (21) 펼침 — 21개 모두 완료 표시, 무엇을·어느 행사인지 쉬운 한글",
                  dt["n"] == 21 and dt["allDone"] and ("결산안·결과보고서 제출" in dt["sample"] or "기획안·예산안 제출" in dt["sample"] or "영수증" in dt["sample"]), dt)
            # 내 할 일 추가
            page.fill("#newTaskTitle", "시험지 인쇄")
            page.click("#btnAddTask")
            page.wait_for_timeout(250)
            d6 = page.evaluate("""() => ({n: document.querySelectorAll('#myTaskCard .task').length,
              txt: (document.querySelector('#myTaskCard .task') || {innerText: ''}).innerText.replace(/\\s+/g, ' '),
              st: JSON.parse(localStorage.getItem('council_app_v1_state')).tasks})""")
            check("D6 내 할 일 추가: '시험지 인쇄' → 카드에 표시 · state·localStorage 저장",
                  d6["n"] == 1 and "시험지 인쇄" in d6["txt"] and len(d6["st"]) == 1 and d6["st"][0]["title"] == "시험지 인쇄", d6)
            # 새로고침 유지
            page.reload(wait_until="load")
            wait_ready(page)
            go_tab(page, "tasks")
            d7 = page.evaluate("""() => ({n: document.querySelectorAll('#myTaskCard .task').length,
              txt: (document.querySelector('#myTaskCard .task') || {innerText: ''}).innerText.replace(/\\s+/g, ' '),
              st: JSON.parse(localStorage.getItem('council_app_v1_state')).tasks})""")
            check("D7 새로고침 뒤에도 '시험지 인쇄' 유지",
                  d7["n"] == 1 and "시험지 인쇄" in d7["txt"] and len(d7["st"]) == 1 and d7["st"][0]["done"] is False, d7)
            # 완료 → 해제
            page.click("#myTaskCard .task [data-task-chk]")
            page.wait_for_timeout(200)
            d8 = page.evaluate("""() => ({doneCls: document.querySelector('#myTaskCard .task').classList.contains('done'),
              st: JSON.parse(localStorage.getItem('council_app_v1_state')).tasks[0].done})""")
            page.click("#myTaskCard .task [data-task-chk]")
            page.wait_for_timeout(200)
            d9 = page.evaluate("""() => ({doneCls: document.querySelector('#myTaskCard .task').classList.contains('done'),
              st: JSON.parse(localStorage.getItem('council_app_v1_state')).tasks[0].done})""")
            check("D8 내 할 일 완료 체크 → done 표시·저장 · 다시 눌러 해제",
                  d8["doneCls"] and d8["st"] is True and (not d9["doneCls"]) and d9["st"] is False, (d8, d9))
            # 삭제
            page.click("#myTaskCard .task [data-task-del]")
            page.wait_for_timeout(250)
            d10 = page.evaluate("""() => ({n: document.querySelectorAll('#myTaskCard .task').length,
              st: JSON.parse(localStorage.getItem('council_app_v1_state')).tasks.length,
              toast: document.getElementById('toast').textContent})""")
            check("D9 내 할 일 삭제(✕) → 목록·저장본에서 사라짐 · 토스트 '할 일을 삭제했어요'",
                  d10["n"] == 0 and d10["st"] == 0 and "삭제" in d10["toast"], d10)
            check("D10 삭제 뒤에도 규칙 코드 0건", len(re.findall(r"R-\d{2}", page.evaluate("document.body.innerText"))) == 0)
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])

        # ---------------------------------------------------------------------
        print("\n[E] 감사 탭 — 입출금·잔액 한눈에 + 영수증 빠진 것만 체크 + 엑셀/인쇄 3버튼")
        try:
            go_tab(page, "audit")
            e1 = page.evaluate("""() => ({secs: Array.from(document.querySelectorAll('#view section.diet-sec')).map(s => ({id: s.id, t: s.querySelector('h2').textContent})),
              fold: document.getElementById('foldLedger') ? {open: document.getElementById('foldLedger').open, sum: document.querySelector('#foldLedger summary').innerText} : null,
              overflow: document.documentElement.scrollWidth - window.innerWidth})""")
            check("E1 감사 탭 = 3요소(입출금·잔액 한눈에 / 영수증 빠진 것만 체크 / 엑셀·인쇄 내려받기) + 접힌 전자장부 한 줄 · 넘침 0",
                  [s["t"] for s in e1["secs"]] == ["입출금·잔액 한눈에", "영수증 빠진 것만 체크", "엑셀/인쇄 내려받기"]
                  and e1["fold"] and not e1["fold"]["open"] and "전자장부 전체 보기 (40행)" in e1["fold"]["sum"] and e1["overflow"] <= 1, e1)
            e2 = page.evaluate("""() => { const lt = Council.ledgerTotals();
              const txt = k => document.querySelector('[data-audit-num="' + k + '"] b').textContent;
              return {income: txt('income'), expense: txt('expense'), balance: txt('balance'), lt: lt,
                foot: document.querySelector('.audit-foot').innerText.replace(/\\s+/g, ' ')}; }""")
            fmt = lambda n: format(int(n), ",")
            check("E2 숫자 3개 정확 — 총수입 3,525,146원 · 총지출 1,436,500원 · 남은 잔액 2,088,646원 · 통장 잔액과 일치 안내",
                  e2["income"] == fmt(e2["lt"]["income"]) == "3,525,146" and e2["expense"] == fmt(e2["lt"]["expense"]) == "1,436,500"
                  and e2["balance"] == fmt(e2["lt"]["balance"]) == "2,088,646"
                  and "통장 잔액 2,088,646원과 일치해요" in e2["foot"], e2)
            e3 = page.evaluate("""() => ({heads: Array.from(document.querySelectorAll('#auditMissingCard .audit-miss-head .badge')).map(b => b.innerText),
              rows: Array.from(document.querySelectorAll('#auditMissingCard .missing-row')).map(r => r.innerText.replace(/\\s+/g, ' ')),
              kinds: Array.from(document.querySelectorAll('#auditMissingCard .missing-row')).map(r => r.dataset.missingKind)})""")
            check("E3 영수증 빠진 것만 체크: '챙길 것 2건' · '기한 미준수 2건' · 행 2개(문서 · 예산안 늦게 제출 2건)",
                  e3["heads"] == ["챙길 것 2건", "기한 미준수 2건"] and len(e3["rows"]) == 2 and e3["kinds"] == ["문서", "문서"]
                  and all("예산안" in r for r in e3["rows"]) and "10/23" in e3["rows"][0] and "10/28" in e3["rows"][1], e3)
            e4 = page.evaluate("""() => ({btns: Array.from(document.querySelectorAll('#auditExportCard button')).map(b => ({id: b.id, t: b.innerText.trim()}))})""")
            check("E4 엑셀/인쇄 내려받기 버튼 딱 3개 — 📊 엑셀(CSV) · 🔒 마스킹 엑셀(CSV) · 🖨 영수증 A4 인쇄",
                  e4["btns"] == [{"id": "btnAuditExportCsv", "t": "📊 엑셀(CSV)"}, {"id": "btnAuditExportCsvMasked", "t": "🔒 마스킹 엑셀(CSV)"}, {"id": "btnAuditPrintReceipts", "t": "🖨 영수증 A4 인쇄"}], e4)
            with page.expect_download() as d_m:
                page.click("#btnAuditExportCsvMasked")
            mtxt = Path(d_m.value.path()).read_text(encoding="utf-8")
            check("E5 [🔒 마스킹 엑셀(CSV)] 다운로드 — council_ledger_masked_….csv · 합계 2,088,646 · 44줄",
                  d_m.value.suggested_filename.startswith("council_ledger_masked_") and mtxt.startswith("\ufeff")
                  and "합계,,,,,,,2088646," in mtxt and len(mtxt.splitlines()) == 44, (d_m.value.suggested_filename, len(mtxt.splitlines())))
            page.click("#btnAuditPrintReceipts")
            page.wait_for_timeout(250)
            e6a = page.evaluate("""() => ({open: !!document.getElementById('printChooserSheet'), n: document.querySelectorAll('#printChooserSheet [data-print-pick]').length})""")
            page.click('#printChooserSheet [data-print-pick="r_1030_01"]')
            page.wait_for_timeout(300)
            e6b = page.evaluate("""() => ({pv: !document.getElementById('printPreview').classList.contains('hidden'),
              txt: (document.querySelector('#printPreview .a4-sheet') || {innerText: ''}).innerText.replace(/\\s+/g, ' ')})""")
            page.evaluate("() => App.closePrint()")
            check("E6 [🖨 영수증 A4 인쇄] → 고르기 모달 5건 → '세움 디자인' 126,500원 A4 미리보기",
                  e6a["open"] and e6a["n"] == 5 and e6b["pv"] and "세움 디자인" in e6b["txt"] and "126,500원" in e6b["txt"], (e6a, e6b))
            page.click("#foldLedger > summary")
            page.wait_for_timeout(200)
            e7 = page.evaluate("""() => ({open: document.getElementById('foldLedger').open, rows: document.querySelectorAll('#foldLedger .ledger-row').length})""")
            check("E7 전자장부 전체 보기 펼침 → 40행", e7["open"] and e7["rows"] == 40, e7)
            page.click("#auditMissingCard .missing-row .missing-open")
            page.wait_for_timeout(400)
            e8 = page.evaluate("""() => ({name: (document.getElementById('wsName') || {}).textContent || '',
              planOpen: !!document.querySelector('details.step[data-step="plan"]') && document.querySelector('details.step[data-step="plan"]').open,
              visible: !!Array.from(document.querySelectorAll('details.step[data-step="plan"] .sub')).find(x => x.offsetParent !== null && x.innerText.includes('기획안')),
              tabOn: (document.querySelector('#tabs button.on') || {}).dataset.tab})""")
            check("E8 빠진 것 [열기 ›] → 그 행사 1 계획·예산 단계로 바로 이동(열림·보임)",
                  "로컬 브랜딩" in e8["name"] and e8["planOpen"] and e8["visible"] and e8["tabOn"] == "events", e8)
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])

        # ---------------------------------------------------------------------
        print("\n[F] 설정 탭 — 기본 카드 4장 · ⚙️ 고급 설정 (숨김) 접힘 · 예비 주소 · 백업/복원")
        try:
            go_tab(page, "settings")
            f1 = page.evaluate("""() => ({order: Array.from(document.getElementById('view').children).map(c => c.tagName + '#' + c.id),
              topCards: Array.from(document.querySelectorAll('#view > .card')).filter(c => c.id).map(c => c.id),
              vis: Array.from(document.querySelectorAll('#view > .card')).filter(c => c.id).map(c => { const r = c.getBoundingClientRect(); return r.width > 0 && r.height > 0; }),
              overflow: document.documentElement.scrollWidth - window.innerWidth})""")
            check("F1 설정 기본 화면: 카드 딱 4장(#inviteMakerCard → #teamManageCard → #backupCard → #updateCard) → ⚙️ 고급 설정 → 푸터 · 넘침 0",
                  f1["topCards"] == ["inviteMakerCard", "teamManageCard", "backupCard", "updateCard"] and all(f1["vis"])
                  and f1["order"][4].startswith("DETAILS#foldAdvanced") and f1["overflow"] <= 1, f1)
            f2 = page.evaluate("""() => ({inv: (document.querySelector('#inviteMakerCard .hero-title') || {}).textContent,
              team: (document.querySelector('#teamManageCard .hero-title') || {}).textContent,
              bk: document.getElementById('backupCard').innerText.replace(/\\s+/g, ' '),
              up: document.getElementById('updateCard').innerText.replace(/\\s+/g, ' '),
              bkBadge: (document.getElementById('backupVersionBadge') || {}).textContent,
              upBadge: (document.getElementById('updateVersionBadge') || {}).textContent,
              upBtn: (document.getElementById('btnSettingsRefresh') || {}).textContent,
              openCount: Array.from(document.querySelectorAll('#view > .card')).filter(c => c.id).length})""")
            check("F2 카드 4장 내용 — 📨 초대장 만들기 · 👥 팀원 관리 · 🛡️ 백업·복원 (+ 예비 주소) v1.4.0 · 🔄 최신 버전 새로고침 v1.4.0",
                  f2["inv"] == "📨 초대장 만들기" and f2["team"] == "👥 팀원 관리"
                  and "🛡️ 백업·복원 (+ 예비 주소)" in f2["bk"] and f2["bkBadge"] == "v1.4.0"
                  and "🔄 최신 버전 새로고침" in f2["up"] and f2["upBadge"] == "v1.4.0" and f2["upBtn"].strip() == "🔄 새로고침", f2)
            f3 = page.evaluate("""() => { const d = document.getElementById('foldAdvanced');
              const folds = Array.from(d.querySelectorAll(':scope > .body > details.fold')).map(x => ({id: x.id, sum: (x.querySelector('summary') || {}).textContent}));
              return {open: d.open, sum: d.querySelector('summary').innerText, folds: folds}; }""")
            exp_ids = ["foldCollab", "foldRule", "foldHoliday", "foldOrg", "foldAi", "foldBackup", "foldView", "foldFinanceTools", "foldAuditTools"]
            check("F3 ⚙️ 고급 설정 (숨김) 기본 접힘 · 안에 9개 도구(팀 공유·규칙팩·공휴일·조직도·AI·구 백업·표시·회비/예산(고급)·감사 일정(고급))",
                  (not f3["open"]) and f3["sum"] == "⚙️ 고급 설정 (숨김)" and [x["id"] for x in f3["folds"]] == exp_ids
                  and "구 백업·복원" in f3["folds"][5]["sum"], f3)
            page.click("#foldAdvanced > summary")
            page.wait_for_timeout(250)
            f4 = page.evaluate("""() => { const d = document.getElementById('foldAdvanced');
              return {open: d.open, allVisible: Array.from(d.querySelectorAll(':scope > .body > details.fold > summary')).every(s => s.getBoundingClientRect().width > 0),
                txt: d.innerText, overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("F4 ⚙️ 고급 설정 펼침 — 9개 도구 모두 보임 · 구 백업·복원 · 넘침 0",
                  f4["open"] and f4["allVisible"] and "☁️ 팀 공유" in f4["txt"] and "💾 구 백업·복원" in f4["txt"] and "🕵️ 감사 일정·판정 (고급)" in f4["txt"] and f4["overflow"] <= 1, f4["open"])
            page.click("#foldAdvanced > summary")
            page.wait_for_timeout(200)
            check("F5 고급 설정 다시 접힘", page.evaluate("document.getElementById('foldAdvanced').open") is False)
            # 예비 주소
            b0 = page.evaluate("""() => ({val: (document.getElementById('fallbackUrlInput') || {}).value, chk: (document.getElementById('chkBackupCollab') || {}).checked, clear: !!document.getElementById('btnClearFallback')})""")
            page.fill("#fallbackUrlInput", "http://example.com/council/")
            page.click("#btnSaveFallback")
            page.wait_for_timeout(200)
            bad = page.evaluate("() => ({v: Council.state.settings.fallbackUrl || '', toast: document.getElementById('toast').textContent})")
            page.fill("#fallbackUrlInput", "  " + FALLBACK_URL + "  ")
            page.click("#btnSaveFallback")
            page.wait_for_timeout(300)
            good = page.evaluate("""() => ({v: Council.state.settings.fallbackUrl, inp: document.getElementById('fallbackUrlInput').value,
              note: document.getElementById('fallbackNote').textContent, clear: !!document.getElementById('btnClearFallback'),
              stored: JSON.parse(localStorage.getItem('council_app_v1_state')).settings.fallbackUrl})""")
            check("F6 예비 주소: 빈 칸·firebaseConfig 체크 꺼짐 · http 주소 거부 · https 주소 저장(앞뒤 공백 제거·state/localStorage·✅ 안내·지우기 버튼)",
                  b0["val"] == "" and b0["chk"] is False and not b0["clear"] and bad["v"] == "" and "https://" in bad["toast"]
                  and good["v"] == FALLBACK_URL and good["inp"] == FALLBACK_URL and "예비 주소 저장됨" in good["note"]
                  and good["clear"] and good["stored"] == FALLBACK_URL, (b0, bad, good))
            # 전체 백업 → 전체 비우기 → 복원
            pre = page.evaluate("""() => { const st = Council.state; const s = Council.summarize();
              return {events: st.events.length, docs: st.docs.length, receipts: st.receipts.length, ledger: st.ledger.length,
                tasks: st.tasks.length, taskDone: Object.keys(st.taskDone).length, remainingAll: s.remainingAll, lateCount: s.lateCount,
                fallbackUrl: st.settings.fallbackUrl, bank: st.settings.bankBalance, dark: st.settings.dark, seq: st.seq}; }""")
            with page.expect_download() as d_bk:
                page.click("#btnFullBackup")
            bk_raw = Path(d_bk.value.path()).read_text(encoding="utf-8")
            bk = json.loads(bk_raw)
            check("F7 [💾 전체 백업 (JSON)] 1클릭 — council_backup_full_YYYY-MM-DD.json · schema council-backup/1.0 · appVersion v1.4.0 · firebaseConfig 기본 제외 · Gemini 키 없음",
                  d_bk.value.suggested_filename.startswith("council_backup_full_") and bk.get("schema") == "council-backup/1.0"
                  and bk.get("kind") == "full-backup" and bk.get("appVersion") == "v1.4.0" and bk.get("includesCollab") is False
                  and bk.get("sensitiveExcluded") is True and len(bk["state"]["events"]) == 3 and len(bk["state"]["receipts"]) == 5
                  and len(bk["state"]["ledger"]) == 40 and len(bk["state"]["taskDone"]) == 5
                  and bk["state"]["settings"]["fallbackUrl"] == FALLBACK_URL and "AIzaSy" not in bk_raw, d_bk.value.suggested_filename)
            page.evaluate("() => App.resetAll()")
            page.wait_for_timeout(300)
            reset = page.evaluate("() => ({events: Council.state.events.length, onboard: !!document.getElementById('onboarding')})")
            page.evaluate("() => Council.setImportMode('full')")
            page.set_input_files("#fileImport", d_bk.value.path())
            page.wait_for_timeout(500)
            post = page.evaluate("""() => { const st = Council.state; const s = Council.summarize();
              return {events: st.events.length, docs: st.docs.length, receipts: st.receipts.length, ledger: st.ledger.length,
                tasks: st.tasks.length, taskDone: Object.keys(st.taskDone).length, remainingAll: s.remainingAll, lateCount: s.lateCount,
                fallbackUrl: st.settings.fallbackUrl, bank: st.settings.bankBalance, dark: st.settings.dark, seq: st.seq,
                toast: document.getElementById('toast').textContent,
                storedEvents: JSON.parse(localStorage.getItem('council_app_v1_state')).events.length}; }""")
            check("F8 전체 비우기(행사 0·온보딩) → [📂 백업 불러오기] 복원 라운드트립: 행사 3·문서 13·영수증 5·장부 40·taskDone 5·남은 예산 354,500원·기한 미준수 2건·예비 주소·통장 잔액 모두 동일",
                  reset["events"] == 0 and reset["onboard"] and post["events"] == 3 and post["docs"] == 13 and post["receipts"] == 5
                  and post["ledger"] == 40 and post["taskDone"] == 5 and post["remainingAll"] == 354500 and post["lateCount"] == 2
                  and post["fallbackUrl"] == FALLBACK_URL and post["bank"] == 2088646 and post["dark"] == pre["dark"]
                  and post["storedEvents"] == 3 and "복원" in post["toast"], (reset, post))
            go_tab(page, "events")
            check("F9 복원 뒤 행사 탭: 카드 3건 · 헤더 '남은 예산 354,500원'",
                  page.locator(".event-card").count() == 3 and "354,500" in page.locator("#topRemain").inner_text())
            # 비관리자(팀원) 화면 간소화 — 메모리에서만 잠시 흉내
            orig = page.evaluate("() => JSON.parse(JSON.stringify(Council.collab.state))")
            page.evaluate("""() => { const c = Council.collab.state;
              Object.assign(c, {configured: true, config: {apiKey: 'x'}, uid: 'u-viewer', email: 'helper@example.com', displayName: '대의원',
                role: 'viewer', roleLabel: '대의원', presetKey: 'delegate', status: 'online', sim: ''});
              App.go('settings'); }""")
            page.wait_for_timeout(300)
            f10 = page.evaluate("""() => ({ids: Array.from(document.querySelectorAll('#view > .card')).filter(c => c.id).map(c => c.id),
              roleTxt: (document.getElementById('myRoleCard') || {innerText: ''}).innerText.replace(/\\s+/g, ' '),
              adv: !!document.getElementById('foldAdvanced'), advOpen: document.getElementById('foldAdvanced').open})""")
            page.evaluate("""(orig) => { const c = Council.collab.state; Object.assign(c, orig); App.go('settings'); }""", orig)
            page.wait_for_timeout(250)
            check("F10 비관리자(연결된 팀원) 설정 화면은 더 심플 — 👤 내 직책 + 🔄 최신 버전 새로고침 + ⚙️ 고급 설정(접힘)만",
                  f10["ids"] == ["myRoleCard", "updateCard"] and "대의원" in f10["roleTxt"] and f10["adv"] and not f10["advOpen"], f10)
            # [회장님 로그인 · 연결 열기] → 고급+팀 공유 펼침
            page.evaluate("() => App.openCollab()")
            page.wait_for_timeout(500)
            f11 = page.evaluate("""() => ({adv: document.getElementById('foldAdvanced').open, collab: document.getElementById('foldCollab').open})""")
            check("F11 [⚙️ 회장님 로그인 · 연결 열기] → ⚙️ 고급 설정 + ☁️ 팀 공유 둘 다 펼침", f11["adv"] and f11["collab"], f11)
            check("F12 설정 화면 390px 넘침 0", page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1)
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx1.close()

        # =====================================================================
        # S. 대표 스크린샷 4장 (별도 새 컨텍스트 · 예시 데이터 그대로 · 다크)
        # =====================================================================
        print("\n[S] 대표 스크린샷 4장 (390×844 · 다크) — events / tasks / audit / settings")
        ctxs = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR")
        ps = ctxs.new_page()
        attach(ps, console_errors, page_errors, expected_network, "S:")
        try:
            ModeHandler.mode = "ok"
            ps.goto(base, wait_until="load")
            wait_ready(ps)
            ps.click("#btnOnboardDefault")
            ps.wait_for_timeout(200)
            load_sample(ps, via_button=True)
            ps.wait_for_timeout(2700)  # 예시 데이터 토스트가 사라진 뒤
            theme = ps.evaluate("document.documentElement.getAttribute('data-theme')")
            ps.click(".event-card")
            ps.wait_for_selector("#wsName")
            ps.wait_for_timeout(400)
            ov_ev = ps.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            ps.screenshot(path=str(SHOT_EVENTS))
            go_tab(ps, "tasks")
            ps.wait_for_timeout(150)
            ov_tk = ps.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            ps.screenshot(path=str(SHOT_TASKS))
            go_tab(ps, "audit")
            ps.wait_for_timeout(150)
            ov_au = ps.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            ps.screenshot(path=str(SHOT_AUDIT))
            go_tab(ps, "settings")
            ps.wait_for_timeout(150)
            ov_se = ps.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            ps.screenshot(path=str(SHOT_SETTINGS))
            shots = [("events", SHOT_EVENTS), ("tasks", SHOT_TASKS), ("audit", SHOT_AUDIT), ("settings", SHOT_SETTINGS)]
            ok_shots = all(p.exists() and p.stat().st_size > 10000 and PNG_SIZE(p) == (390, 844) for _, p in shots)
            check("S1 대표 스크린샷 4장 저장(390×844 · 10KB 이상) — events/tasks/audit/settings _390_dark.png",
                  ok_shots, [(n, (p.stat().st_size if p.exists() else 0), PNG_SIZE(p)) for n, p in shots])
            check("S2 4탭 모두 다크 테마 · 390px 넘침 0 (행사 3단계 워크스페이스 화면 포함)",
                  theme == "dark" and ov_ev <= 1 and ov_tk <= 1 and ov_au <= 1 and ov_se <= 1, (theme, ov_ev, ov_tk, ov_au, ov_se))
        except Exception:
            check("S 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctxs.close()

        # =====================================================================
        # 404. 주 서버 404(계정 정지 모사) 생존 + 🔄 안전 가드
        # =====================================================================
        print("\n[404] 주 서버 404(정지 모사) 생존 — 캐시로 100% 오픈 · 조용한 배너 + 예비 주소 · 🔄 안전 가드")
        ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR")
        p2 = ctx2.new_page()
        attach(p2, console_errors, page_errors, expected_network, "404:")
        try:
            ModeHandler.mode = "ok"
            p2.goto(base, wait_until="load")
            wait_ready(p2)
            load_sample(p2)
            p2.evaluate("() => App.go('settings')")
            p2.wait_for_timeout(200)
            p2.fill("#fallbackUrlInput", FALLBACK_URL)
            p2.click("#btnSaveFallback")
            p2.wait_for_timeout(250)
            p2.evaluate("() => App.go('events')")
            p2.wait_for_timeout(200)
            ctrl = p2.evaluate(SW_WAIT_CONTROLLER)
            p2.wait_for_timeout(350)
            ci0 = p2.evaluate(CACHE_INFO)
            check("404-1 준비: 예시 데이터 3건 · 예비 주소 저장 · SW 제어 · 캐시 my-council-app-v1.4.0 10개 · 남은 예산 354,500원",
                  ctrl == "controlled" and CACHE in ci0["keys"] and len(ci0[CACHE]) >= 10
                  and "354,500" in p2.locator("#topRemain").inner_text() and p2.evaluate("Council.state.settings.fallbackUrl") == FALLBACK_URL,
                  (ctrl, len(ci0.get(CACHE, [])), p2.locator("#topRemain").inner_text()))

            ModeHandler.mode = "404"
            p2.reload(wait_until="load")
            wait_ready(p2)
            p2.wait_for_function("() => !document.getElementById('offlineBanner').classList.contains('hidden')", timeout=8000)
            p2.wait_for_timeout(300)
            e2 = p2.evaluate("""() => ({title: document.title, ver: (document.getElementById('version') || {}).textContent,
              cards: document.querySelectorAll('.event-card').length, remain: document.getElementById('topRemain').textContent,
              bodyLen: document.body.innerText.length, events: Council.state.events.length, fb: Council.state.settings.fallbackUrl})""")
            check("404-2 서버 404 인데도 새로고침 → 캐시로 앱 100% 오픈: v1.4.0 · 행사 카드 3건 · 남은 예산 354,500원 · 데이터 유지",
                  "학생회 자동화" in e2["title"] and e2["ver"] == "v1.4.0" and e2["cards"] == 3 and "354,500" in e2["remain"]
                  and e2["bodyLen"] > 300 and e2["events"] == 3 and e2["fb"] == FALLBACK_URL, e2)
            b = p2.evaluate(BANNER_STATE)
            check("404-3 조용한 배너 '📡 오프라인 모드로 계속 쓸 수 있어요' · 헤더 안 · 본문 가림 0 · [예비 주소로 열기 ↗] 버튼(href·새 창)",
                  b["visible"] and "📡 오프라인 모드로 계속 쓸 수 있어요" in b["text"] and b["hasOfflineCls"]
                  and b["bannerBottom"] <= b["headBottom"] + 1 and b["firstTop"] >= b["headBottom"] - 1 and b["overflow"] <= 1
                  and b["fbVisible"] and not b["fbHidden"] and b["fbHref"] == FALLBACK_URL and b["fbTarget"] == "_blank", b)
            ci1 = p2.evaluate(CACHE_INFO)
            idx_txt_cached = p2.evaluate(CACHED_INDEX_TEXT)
            check("404-4 정상 캐시 보존: v1.4.0 캐시 10개 · 캐시된 index.html 200·text/html · 404 본문으로 덮이지 않음",
                  CACHE in ci1["keys"] and len(ci1[CACHE]) >= 10 and ci1["indexHtml"] and ci1["indexHtml"]["status"] == 200
                  and "text/html" in ci1["indexHtml"]["ctype"] and "<!DOCTYPE html>" in idx_txt_cached
                  and "학생회 자동화" in idx_txt_cached and "404 Not Found" not in idx_txt_cached, (ci1.get(CACHE), ci1.get("indexHtml")))
            p2.evaluate("() => { window.__m404 = 1; }")
            p2.click("#btnRefresh")
            p2.wait_for_timeout(1100)
            e9 = p2.evaluate("""() => { const t = document.getElementById('toast'); const h = document.getElementById('btnRefresh');
              return {toast: t.textContent, shown: t.classList.contains('show'), marker: window.__m404,
                headTxt: h.textContent.trim(), headDisabled: h.disabled, banner: !document.getElementById('offlineBanner').classList.contains('hidden'),
                events: Council.state.events.length, ver: (document.getElementById('version') || {}).textContent, net: Council.backup.netState}; }""")
            ci2 = p2.evaluate(CACHE_INFO)
            check("404-5 404 상태에서 🔄 클릭 → 안전 가드: '📡 서버에 연결할 수 없어요 — 지금 앱(캐시)은 그대로 두고 오프라인으로 계속 쓸 수 있어요' · 리로드 없음 · 캐시 10개 그대로",
                  e9["shown"] and "서버에 연결할 수 없어요" in e9["toast"] and "오프라인으로 계속 쓸 수 있어요" in e9["toast"]
                  and e9["marker"] == 1 and e9["headTxt"] == "🔄" and e9["headDisabled"] is False
                  and e9["banner"] and e9["events"] == 3 and e9["ver"] == "v1.4.0" and e9["net"]["serverOk"] is False
                  and e9["net"]["serverStatus"] == 404 and CACHE in ci2["keys"] and len(ci2[CACHE]) == len(ci1[CACHE]), (e9, len(ci2.get(CACHE, []))))
            fua = p2.evaluate("() => Council.refresh.forceUpdateApp()")
            p2.wait_for_timeout(350)
            ci3 = p2.evaluate(CACHE_INFO)
            check("404-6 Council.refresh.forceUpdateApp() → {ok:false, reason:'server_down', status:404} · 캐시 그대로",
                  fua.get("ok") is False and fua.get("reason") == "server_down" and fua.get("status") == 404
                  and CACHE in ci3["keys"] and len(ci3[CACHE]) == len(ci1[CACHE]), fua)
            p2.evaluate("() => App.openNewEvent()")
            p2.wait_for_timeout(200)
            p2.fill("#ne-name", "오프라인 테스트 행사")
            p2.fill("#ne-start", "2027-01-05")
            p2.click("#btnCreateEvent")
            p2.wait_for_timeout(350)
            e12 = p2.evaluate("""() => { const ev = Council.state.events.find(e => e.name === '오프라인 테스트 행사');
              const s = JSON.parse(localStorage.getItem('council_app_v1_state'));
              return {found: !!ev, n: Council.state.events.length, stored: s.events.some(e => e.name === '오프라인 테스트 행사'),
                ws: !!document.getElementById('wsName'), steps: document.querySelectorAll('details.step').length}; }""")
            check("404-7 404 중에도 새 행사 등록·저장·3단계 화면 정상: state 4건 · localStorage 저장",
                  e12["found"] and e12["n"] == 4 and e12["stored"] and e12["ws"] and e12["steps"] == 3, e12)
            p2.reload(wait_until="load")
            wait_ready(p2)
            p2.wait_for_function("() => !document.getElementById('offlineBanner').classList.contains('hidden')", timeout=8000)
            p2.wait_for_timeout(250)
            e13 = p2.evaluate("""() => ({cards: document.querySelectorAll('.event-card').length, n: Council.state.events.length,
              banner: !document.getElementById('offlineBanner').classList.contains('hidden'), ver: (document.getElementById('version') || {}).textContent,
              hasNew: Council.state.events.some(e => e.name === '오프라인 테스트 행사')})""")
            check("404-8 404 상태 한 번 더 새로고침 → 행사 4건(새 행사 포함) 그대로 열림 · 배너 · v1.4.0 · 캐시 10개 유지",
                  e13["cards"] == 4 and e13["n"] == 4 and e13["banner"] and e13["ver"] == "v1.4.0" and e13["hasNew"]
                  and len(p2.evaluate(CACHE_INFO).get(CACHE, [])) >= 10, e13)
            ModeHandler.mode = "ok"
            p2.wait_for_timeout(100)
            p2.reload(wait_until="load")
            wait_ready(p2)
            p2.wait_for_function("() => document.getElementById('offlineBanner').classList.contains('hidden')", timeout=8000)
            p2.wait_for_timeout(400)
            e17 = p2.evaluate("""() => ({hidden: document.getElementById('offlineBanner').classList.contains('hidden'),
              net: Council.backup.netState, events: Council.state.events.length, ver: (document.getElementById('version') || {}).textContent})""")
            check("404-9 서버 200 OK 복귀 → 새로고침: 배너 사라짐 · 앱 v1.4.0 · 행사 4건 유지",
                  e17["hidden"] and e17["net"]["serverOk"] is True and e17["net"]["serverStatus"] == 200 and e17["events"] == 4 and e17["ver"] == "v1.4.0", e17)
            p2.evaluate("() => { window.__mok = 1; }")
            res_ok = p2.evaluate("() => Council.refresh.forceUpdateApp()")
            p2.wait_for_function("() => window.__councilReady === true && typeof window.__mok === 'undefined'", timeout=12000)
            p2.wait_for_timeout(600)
            e18 = p2.evaluate("""async () => { const keys = await caches.keys(); const c = keys.includes('my-council-app-v1.4.0') ? await caches.open('my-council-app-v1.4.0') : null;
              return {keys: keys, n: c ? (await c.keys()).length : 0, events: Council.state.events.length, ver: (document.getElementById('version') || {}).textContent}; }""")
            check("404-10 서버 200 OK 때 🔄 는 기존대로: ok true → 캐시 재생성(v1.4.0) → 리로드 · 행사 4건 유지",
                  res_ok.get("ok") is True and CACHE in e18["keys"] and e18["n"] >= 3 and e18["events"] == 4 and e18["ver"] == "v1.4.0", (res_ok, e18))
        except Exception:
            check("404 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        finally:
            ModeHandler.mode = "ok"
        ctx2.close()

        # =====================================================================
        # OFF. 완전 오프라인 생존
        # =====================================================================
        print("\n[OFF] 완전 오프라인 생존 — 캐시로 오픈 · 배너 · 🔄 미삭제 · 오프라인 작업 저장 · 복귀")
        ctx3 = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR")
        p3 = ctx3.new_page()
        attach(p3, console_errors, page_errors, expected_network, "OFF:")
        try:
            ModeHandler.mode = "ok"
            p3.goto(base, wait_until="load")
            wait_ready(p3)
            load_sample(p3)
            ctrl = p3.evaluate(SW_WAIT_CONTROLLER)
            p3.wait_for_timeout(400)
            ci0 = p3.evaluate(CACHE_INFO)
            check("OFF-1 준비: 예시 데이터 3건 · SW 제어 · 캐시 10개", ctrl == "controlled" and len(ci0.get(CACHE, [])) >= 10, len(ci0.get(CACHE, [])))
            ctx3.set_offline(True)
            p3.wait_for_function("() => !document.getElementById('offlineBanner').classList.contains('hidden')", timeout=5000)
            p3.wait_for_timeout(200)
            b_off = p3.evaluate(BANNER_STATE)
            check("OFF-2 오프라인 전환 → 배너 표시 · 예비 주소 없어 버튼 숨김",
                  b_off["visible"] and "오프라인 모드로 계속 쓸 수 있어요" in b_off["text"] and b_off["hasOfflineCls"] and b_off["fbHidden"], b_off)
            p3.reload(wait_until="load")
            wait_ready(p3)
            p3.wait_for_timeout(300)
            f3 = p3.evaluate("""() => ({ver: (document.getElementById('version') || {}).textContent, cards: document.querySelectorAll('.event-card').length,
              remain: document.getElementById('topRemain').textContent, online: navigator.onLine, events: Council.state.events.length,
              banner: !document.getElementById('offlineBanner').classList.contains('hidden'), bodyLen: document.body.innerText.length})""")
            b3 = p3.evaluate(BANNER_STATE)
            check("OFF-3 완전 오프라인 새로고침 → 캐시로 앱 100% 오픈: v1.4.0 · 행사 카드 3건 · 남은 예산 354,500원 · 배너 · 본문 가림 0 · 넘침 0",
                  f3["ver"] == "v1.4.0" and f3["cards"] == 3 and "354,500" in f3["remain"] and f3["online"] is False and f3["events"] == 3
                  and f3["banner"] and f3["bodyLen"] > 300 and b3["firstTop"] is not None and b3["firstTop"] >= b3["headBottom"] - 1 and b3["overflow"] <= 1, (f3, b3))
            pr_off = p3.evaluate("() => Council.backup.probeServer()")
            check("OFF-4 오프라인 프로브: ok false · reason 'offline'", pr_off["ok"] is False and pr_off["reason"] == "offline", pr_off)
            p3.evaluate("() => { window.__moff = 1; }")
            p3.click("#btnRefresh")
            p3.wait_for_timeout(700)
            f5 = p3.evaluate("""() => { const t = document.getElementById('toast'); const h = document.getElementById('btnRefresh');
              return {toast: t.textContent, shown: t.classList.contains('show'), marker: window.__moff, headTxt: h.textContent.trim(), headDisabled: h.disabled}; }""")
            ci1 = p3.evaluate(CACHE_INFO)
            check("OFF-5 오프라인에서 🔄 → '오프라인 상태라 업데이트할 수 없어요 — 인터넷에 연결된 뒤 다시 눌러 주세요' · 리로드 없음 · 캐시 10개 그대로",
                  f5["shown"] and "오프라인 상태라 업데이트할 수 없어요" in f5["toast"] and "인터넷에 연결된 뒤" in f5["toast"]
                  and f5["marker"] == 1 and f5["headTxt"] == "🔄" and f5["headDisabled"] is False
                  and CACHE in ci1["keys"] and len(ci1[CACHE]) == len(ci0[CACHE]), f5)
            # 오프라인 작업: 할 일 탭에서 내 할 일 추가
            go_tab(p3, "tasks")
            p3.fill("#newTaskTitle", "오프라인 할 일")
            p3.click("#btnAddTask")
            p3.wait_for_timeout(250)
            f6 = p3.evaluate("""() => ({tasks: Council.state.tasks.length, txt: document.getElementById('myTaskCard').innerText,
              stored: JSON.parse(localStorage.getItem('council_app_v1_state')).tasks.length})""")
            check("OFF-6 오프라인에서도 작업 가능: 할 일 탭 '내 할 일 추가' → '오프라인 할 일' 저장(localStorage)",
                  f6["tasks"] == 1 and "오프라인 할 일" in f6["txt"] and f6["stored"] == 1, f6)
            ctx3.set_offline(False)
            p3.wait_for_function("() => document.getElementById('offlineBanner').classList.contains('hidden')", timeout=8000)
            p3.wait_for_timeout(300)
            f7 = p3.evaluate("""() => ({online: navigator.onLine, bannerHidden: document.getElementById('offlineBanner').classList.contains('hidden'),
              net: Council.backup.netState, hasOff: document.getElementById('top').classList.contains('has-offline')})""")
            check("OFF-7 온라인 복귀 → 서버 200 확인 → 배너 자동으로 사라짐", f7["online"] is True and f7["bannerHidden"] and not f7["hasOff"] and f7["net"]["serverOk"] is True, f7)
            p3.reload(wait_until="load")
            wait_ready(p3)
            check("OFF-8 온라인 복귀 후 새로고침에도 오프라인에 적은 할 일 유지", p3.evaluate("Council.state.tasks.length") == 1)
        except Exception:
            try:
                ctx3.set_offline(False)
            except Exception:
                pass
            check("OFF 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx3.close()

        # =====================================================================
        # H. 실사용 흐름 — 새 행사 → 3단계 입력 → 새로고침 유지 → 할 일 → 감사 → 설정
        # =====================================================================
        print("\n[H] 실사용 흐름 — 새 행사 추가 → 계획·예산 → 영수증 → 결산(자동 합계·엑셀·A4) → 새로고침 → 할 일 → 감사")
        ctx4 = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR", accept_downloads=True)
        p4 = ctx4.new_page()
        attach(p4, console_errors, page_errors, expected_network, "H:")
        try:
            ModeHandler.mode = "ok"
            p4.goto(base, wait_until="load")
            wait_ready(p4)
            p4.click("#btnOnboardDefault")
            p4.wait_for_timeout(250)
            # 1) 새 행사 추가 (화면 버튼 클릭)
            p4.click("#view button:has-text('＋ 새 행사 등록')")
            p4.wait_for_selector("#newEventSheet")
            p4.fill("#ne-name", "학기말 정리 회의")
            p4.fill("#ne-start", "2027-01-20")
            p4.fill("#ne-end", "2027-01-20")
            p4.fill("#ne-place", "고운관 206호")
            p4.fill("#ne-audience", "로컬크리에이터학과 학우")
            p4.fill("#ne-budget", "100000")
            p4.fill("#ne-purpose", "학기말 정리 회의로 학우들의 수고를 격려하고 다음 학기 계획을 나눈다.")
            p4.click("#btnCreateEvent")
            p4.wait_for_selector("#wsName")
            p4.wait_for_timeout(300)
            h1 = p4.evaluate("""() => { const ev = Council.state.events[0]; const d = document.querySelector('details.step[data-step="plan"]');
              return {n: Council.state.events.length, name: ev.name, start: ev.startDate, place: ev.place, budget: ev.budgetPlanned,
                purpose: ev.purpose, docs: Council.state.docs.filter(x => x.eventId === ev.id).length,
                steps: document.querySelectorAll('details.step').length, planOpen: d.open, evid: ev.id,
                stored: JSON.parse(localStorage.getItem('council_app_v1_state')).events.length}; }""")
            check("H1 [＋ 새 행사 등록] 모달 입력 → 등록: 행사 1건 · 문서 4종 자동 · 3단계 화면 · 1 계획·예산 자동 열림 · 저장",
                  h1["n"] == 1 and h1["name"] == "학기말 정리 회의" and h1["start"] == "2027-01-20" and h1["place"] == "고운관 206호"
                  and h1["budget"] == 100000 and h1["docs"] == 4 and h1["steps"] == 3 and h1["planOpen"] and h1["stored"] == 1, h1)
            evid = h1["evid"]
            # 2) 1 계획·예산: 목적 수정 + 예산안 구매처/품목 입력(10,000 × 10 = 100,000)
            p4.fill("#wsPurpose", "학기말 정리 회의로 학우들의 수고를 격려한다.")
            p4.click("details.step[data-step='plan'] button:has-text('＋ 구매처')")
            p4.wait_for_timeout(250)
            p4.fill("details.step[data-step='plan'] input[data-ent='docgrp'][data-f='vendor']", "문구점")
            p4.fill("details.step[data-step='plan'] input[data-ent='docgrp'][data-f='content']", "회의 준비물")
            p4.fill("details.step[data-step='plan'] input[data-ent='docline'][data-f='item']", "간식")
            p4.fill("details.step[data-step='plan'] input[data-ent='docline'][data-f='unit']", "10000")
            p4.fill("details.step[data-step='plan'] input[data-ent='docline'][data-f='qty']", "10")
            p4.wait_for_timeout(250)
            h2 = p4.evaluate("""() => { const ev = Council.state.events[0]; const s = Council.summarizeEvent(ev);
              const d = document.querySelector('details.step[data-step="plan"] [data-live^="docTotal:"]');
              const sm = document.querySelector('[data-live-step="plan"]');
              return {purpose: ev.purpose, budgetTotal: s.budgetTotal, remainTxt: document.getElementById('wsRemain').innerText.replace(/\\s+/g, ' '),
                totalTxt: d ? d.textContent : '', planSum: sm ? sm.textContent : '', overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("H2 1 계획·예산: 목적 수정 저장 · 예산안 품목(간식 10,000×10) → 합계 100,000원 자동 · 헤더 남은 예산 100,000원 · 1단계 요약도 '100,000원'으로 즉시 갱신 · 넘침 0",
                  h2["purpose"] == "학기말 정리 회의로 학우들의 수고를 격려한다." and h2["budgetTotal"] == 100000
                  and h2["totalTxt"] == "100,000원" and "남은 예산 100,000원" in h2["remainTxt"]
                  and "100,000원 · 기한" in h2["planSum"] and h2["overflow"] <= 1, h2)
            # 3) 2 영수증: 지출 등록 → 품목(김밥 5,000×6) → 금액 자동 30,000 → 서명일 → K-YOULIFE 장부 체크 → 닫기
            p4.click("details.step[data-step='receipt'] > summary")
            p4.wait_for_timeout(200)
            p4.click("#btnAddReceipt2")
            p4.wait_for_selector("#receiptForm")
            p4.fill("#receiptForm input[data-ent='rc'][data-field='merchant']", "우리동네 분식")
            p4.fill("#receiptForm input[data-ent='rc'][data-field='content']", "회의 간식")
            p4.fill("#receiptForm input[data-ent='rcline'][data-f='item']", "김밥")
            p4.fill("#receiptForm input[data-ent='rcline'][data-f='unit']", "5000")
            p4.fill("#receiptForm input[data-ent='rcline'][data-f='qty']", "6")
            p4.wait_for_timeout(250)
            h3a = p4.evaluate("""() => { const r = Council.state.receipts[0]; const row = Council.state.ledger.find(l => l.receiptId === r.id);
              return {amount: r.amount, amountInput: document.querySelector("#receiptForm input[data-ent='rc'][data-field='amount']").value,
                rcTotal: document.querySelector('#receiptForm [data-live^="rcTotal:"]').textContent,
                rowAmt: row ? row.amount : null, no: r.receiptNo, paid: r.paidDate}; }""")
            check("H3 2 영수증 등록: 품목 5,000×6 → 거래 금액 칸·상세 합계·장부 금액 모두 30,000원으로 자동(금액 직접 입력 불필요) · 오늘 날짜 자동 채번",
                  h3a["amount"] == 30000 and h3a["amountInput"] in ("30000", "30000.") and h3a["rcTotal"] == "30,000원"
                  and h3a["rowAmt"] == 30000 and h3a["no"] == "12-31-01" and h3a["paid"] == "2026-12-31", h3a)
            p4.fill("#receiptForm input[data-ent='rc'][data-field='signedAt']", "2026-12-31")
            p4.locator("#receiptForm input[data-ent='rc'][data-field='signedAt']").dispatch_event("change")
            p4.wait_for_timeout(250)
            p4.locator("#receiptForm label.checkline", has_text="K-YOULIFE 전자장부 입력 완료").locator("input").check()
            p4.wait_for_timeout(250)
            h3b = p4.evaluate("""() => { const r = Council.state.receipts[0]; const row = Council.state.ledger.find(l => l.receiptId === r.id);
              return {signed: r.signedAt, ledger: !!r.ledgerEntered, rowKy: row ? !!row.kYoulifeEntered : null}; }""")
            p4.click("#receiptForm button:has-text('닫기')")
            p4.wait_for_timeout(300)
            h3c = p4.evaluate("""() => ({sum: document.querySelector('details.step[data-step="receipt"] > summary').innerText.replace(/\\s+/g, ' '),
              cards: document.querySelectorAll('details.step[data-step="receipt"] .receipt-card').length,
              cardTxt: (document.querySelector('details.step[data-step="receipt"] .receipt-card') || {innerText: ''}).innerText.replace(/\\s+/g, ' ')})""")
            check("H4 서명일·K-YOULIFE 장부 체크 저장 → 양식 닫기: 2단계 요약 '1건 · 30,000원 · 서명 남음 0 · 장부 미입력 0'",
                  h3b["signed"] == "2026-12-31" and h3b["ledger"] and h3b["rowKy"]
                  and "1건 · 30,000원" in h3c["sum"] and "서명 남음 0 · 장부 미입력 0" in h3c["sum"] and h3c["cards"] == 1
                  and "우리동네 분식" in h3c["cardTxt"], (h3b, h3c))
            # 4) 3 결산: 자동 합계 일치 · 결산안 채우기 · 엑셀 · A4 인쇄
            p4.click("details.step[data-step='closing'] > summary")
            p4.wait_for_timeout(300)
            h4a = p4.evaluate("""() => { const d = document.querySelector('details.step[data-step="closing"]');
              return {sums: Array.from(d.querySelectorAll('.ws-sum-box')).map(x => x.innerText.replace(/\\s+/g, ' ')),
                txt: d.innerText.replace(/\\s+/g, ' '), overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("H5 3 결산 자동 합계 일치 — 예산 100,000 / 지출 30,000 / 남은 금액 70,000 · 예산 대비 -70% · 넘침 0",
                  h4a["sums"] == ["예산 100,000", "지출 30,000", "남은 금액 70,000"] and "-70%" in h4a["txt"] and h4a["overflow"] <= 1, h4a)
            p4.click("details.step[data-step='closing'] button:has-text('영수증 순서로 결산안 채우기')")
            p4.wait_for_timeout(300)
            h4b = p4.evaluate("""() => { const d = document.querySelector('details.step[data-step="closing"]');
              const cl = Council.state.docs.find(x => x.kind === '결산안');
              const g = (cl.payload.expenseItems || [])[0] || {};
              const totalEl = d.querySelector('[data-live^="docTotal:"]');
              return {groups: (cl.payload.expenseItems || []).length, vendor: g.vendor || '', totalTxt: totalEl ? totalEl.textContent : '',
                sumTxt: d.innerText.replace(/\\s+/g, ' ').includes('-70%')}; }""")
            check("H6 [영수증 순서로 결산안 채우기] → 결산안에 '우리동네 분식' 1묶음·합계 30,000원 자동 · '-70%' 표시",
                  h4b["groups"] == 1 and h4b["vendor"] == "우리동네 분식" and h4b["totalTxt"] == "30,000원" and h4b["sumTxt"], h4b)
            with p4.expect_download() as d_h:
                p4.click("#btnWsExportCsv")
            hcsv = Path(d_h.value.path()).read_text(encoding="utf-8")
            check("H7 결산 [📊 엑셀(CSV)] → 방금 쓴 영수증('우리동네 분식'·30000)이 들어간 CSV 다운로드",
                  d_h.value.suggested_filename.startswith("council_ledger_") and "우리동네 분식" in hcsv and ",30000," in hcsv
                  and "지출총액,,,,,,,30000," in hcsv and "합계,,,,,,,-30000," in hcsv, d_h.value.suggested_filename)
            p4.click("#btnWsPrintReceipts")
            p4.wait_for_timeout(250)
            h8a = p4.evaluate("() => ({open: !!document.getElementById('printChooserSheet'), n: document.querySelectorAll('#printChooserSheet [data-print-pick]').length})")
            p4.click("#printChooserSheet [data-print-pick]")
            p4.wait_for_timeout(300)
            h8b = p4.evaluate("""() => ({pv: !document.getElementById('printPreview').classList.contains('hidden'),
              txt: (document.querySelector('#printPreview .a4-sheet') || {innerText: ''}).innerText.replace(/\\s+/g, ' ')})""")
            p4.evaluate("() => App.closePrint()")
            check("H8 결산 [🖨 영수증 A4 인쇄] → 1건 고르기 → '우리동네 분식' 30,000원 A4 미리보기",
                  h8a["open"] and h8a["n"] == 1 and h8b["pv"] and "우리동네 분식" in h8b["txt"] and "30,000원" in h8b["txt"], (h8a, h8b))
            # 5) 새로고침 유지
            p4.reload(wait_until="load")
            wait_ready(p4)
            h9 = p4.evaluate("""() => { const st = Council.state; const ev = st.events[0]; const s = Council.summarizeEvent(ev);
              const ls = JSON.parse(localStorage.getItem('council_app_v1_state'));
              return {n: st.events.length, name: ev.name, purpose: ev.purpose, budgetTotal: s.budgetTotal, receiptsSum: s.receiptsSum,
                remaining: s.remaining, receipts: st.receipts.length, amount: st.receipts[0].amount, lsEvents: ls.events.length,
                lsReceipts: ls.receipts.length}; }""")
            check("H9 새로고침(재방문) 뒤에도 유지 — 행사 1 · 목적 수정 · 예산 100,000 · 지출 30,000 · 남은 70,000 · 영수증 1(30,000) · localStorage",
                  h9["n"] == 1 and h9["name"] == "학기말 정리 회의" and h9["purpose"] == "학기말 정리 회의로 학우들의 수고를 격려한다."
                  and h9["budgetTotal"] == 100000 and h9["receiptsSum"] == 30000 and h9["remaining"] == 70000
                  and h9["receipts"] == 1 and h9["amount"] == 30000 and h9["lsEvents"] == 1 and h9["lsReceipts"] == 1, h9)
            p4.evaluate("() => App.go('events')")
            p4.wait_for_timeout(200)
            p4.click(".event-card")
            p4.wait_for_selector("#wsName")
            p4.wait_for_timeout(250)
            h10 = p4.evaluate("""() => ({remain: document.getElementById('wsRemain').innerText.replace(/\\s+/g, ' '), steps: document.querySelectorAll('details.step').length,
              sums: Array.from(document.querySelectorAll('details.step[data-step="closing"] .ws-sum-box, details.step[data-step="closing"] .ws-sum-box')).length})""")
            check("H10 새로고침 뒤 행사 화면: '남은 예산 70,000원' · 3단계 그대로",
                  "남은 예산 70,000원" in h10["remain"] and h10["steps"] == 3, h10)
            # 6) 할 일 탭: 새 행사 마감 체크/해제 + 내 할 일 추가/완료/삭제 + 규칙 코드 0
            go_tab(p4, "tasks")
            pre_key = evid + ":pre"
            p4.wait_for_selector('[data-task-key="%s"]' % pre_key)
            h11a = p4.evaluate("""(k) => { const row = document.querySelector('[data-task-key="' + k + '"]');
              return {txt: row.innerText.replace(/\\s+/g, ' '), inUpcoming: !!document.getElementById('upcomingCard').querySelector('[data-task-key="' + k + '"]'),
                rc: (document.body.innerText.match(/R-\\d{2}/g) || []).length}; }""", pre_key)
            p4.click('[data-task-chk="%s"]' % pre_key)
            p4.wait_for_timeout(250)
            h11b = p4.evaluate("""(k) => ({done: !!Council.state.taskDone[k], inUpcoming: !!document.getElementById('upcomingCard').querySelector('[data-task-key="' + k + '"]'),
              inDone: !!document.getElementById('foldDoneTasks') && !!document.getElementById('foldDoneTasks').querySelector('[data-task-key="' + k + '"]'),
              stored: !!JSON.parse(localStorage.getItem('council_app_v1_state')).taskDone[k]})""", pre_key)
            p4.evaluate("() => { const d = document.getElementById('foldDoneTasks'); d.open = true; }")
            p4.wait_for_timeout(150)
            p4.click('#foldDoneTasks [data-task-chk="%s"]' % pre_key)
            p4.wait_for_timeout(250)
            h11c = p4.evaluate("""(k) => ({done: !!Council.state.taskDone[k], inUpcoming: !!document.getElementById('upcomingCard').querySelector('[data-task-key="' + k + '"]')})""", pre_key)
            check("H11 할 일 다가오는 마감: 새 행사 '기획안·예산안 제출'이 보이고(규칙 코드 0) 체크 → 완료(접힌 완료함으로) → 해제 → 다시 다가오는 마감",
                  "기획안·예산안 제출" in h11a["txt"] and "학기말 정리 회의" in h11a["txt"] and h11a["inUpcoming"] and h11a["rc"] == 0
                  and h11b["done"] and not h11b["inUpcoming"] and h11b["inDone"] and h11b["stored"]
                  and (not h11c["done"]) and h11c["inUpcoming"], (h11a, h11b, h11c))
            p4.fill("#newTaskTitle", "영수증 사본 복사")
            p4.click("#btnAddTask")
            p4.wait_for_timeout(250)
            h12a = p4.evaluate("""() => ({n: document.querySelectorAll('#myTaskCard .task').length, txt: (document.querySelector('#myTaskCard .task') || {innerText: ''}).innerText.replace(/\\s+/g, ' '),
              rc: (document.body.innerText.match(/R-\\d{2}/g) || []).length})""")
            p4.click("#myTaskCard .task [data-task-chk]")
            p4.wait_for_timeout(200)
            h12b = p4.evaluate("""() => ({done: Council.state.tasks[0].done, cls: document.querySelector('#myTaskCard .task').classList.contains('done')})""")
            p4.click("#myTaskCard .task [data-task-del]")
            p4.wait_for_timeout(250)
            h12c = p4.evaluate("""() => ({n: Council.state.tasks.length, dom: document.querySelectorAll('#myTaskCard .task').length, toast: document.getElementById('toast').textContent})""")
            check("H12 내 할 일 추가('영수증 사본 복사') → 완료 체크 → 삭제: 저장·표시 정상 · 규칙 코드 0",
                  h12a["n"] == 1 and "영수증 사본 복사" in h12a["txt"] and h12a["rc"] == 0
                  and h12b["done"] and h12b["cls"] and h12c["n"] == 0 and h12c["dom"] == 0 and "삭제" in h12c["toast"], (h12a, h12b, h12c))
            # 7) 감사 탭: 숫자 정확성 · 빠진 것 체크 · 엑셀/인쇄
            go_tab(p4, "audit")
            h13 = p4.evaluate("""() => { const lt = Council.ledgerTotals();
              const txt = k => document.querySelector('[data-audit-num="' + k + '"] b').textContent;
              const rows = Array.from(document.querySelectorAll('#auditMissingCard .missing-row')).map(r => r.innerText.replace(/\\s+/g, ' '));
              const heads = Array.from(document.querySelectorAll('#auditMissingCard .audit-miss-head .badge')).map(b => b.innerText);
              return {income: txt('income'), expense: txt('expense'), balance: txt('balance'), lt: lt, rows: rows, heads: heads,
                secs: Array.from(document.querySelectorAll('#view section.diet-sec h2')).map(h => h.textContent),
                overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            fnum = lambda n: format(int(n), ",")
            check("H13 감사 탭(새 행사 데이터): 총수입 0 · 총지출 30,000 · 남은 잔액 -30,000 (ledgerTotals와 일치) · 빠진 것에 '우리동네 분식' 표시 · 3요소 유지 · 넘침 0",
                  h13["income"] == fnum(h13["lt"]["income"]) and h13["expense"] == fnum(h13["lt"]["expense"]) == "30,000"
                  and h13["balance"] == fnum(h13["lt"]["balance"]) and any("우리동네 분식" in r for r in h13["rows"])
                  and h13["secs"] == ["입출금·잔액 한눈에", "영수증 빠진 것만 체크", "엑셀/인쇄 내려받기"] and h13["overflow"] <= 1, h13)
            with p4.expect_download() as d_h2:
                p4.click("#btnAuditExportCsv")
            hcsv2 = Path(d_h2.value.path()).read_text(encoding="utf-8")
            p4.click("#btnAuditPrintReceipts")
            p4.wait_for_timeout(200)
            h14 = p4.evaluate("() => document.querySelectorAll('#printChooserSheet [data-print-pick]').length")
            p4.click("#printChooserSheet [data-print-pick]")
            p4.wait_for_timeout(250)
            h15 = p4.evaluate("""() => ({pv: !document.getElementById('printPreview').classList.contains('hidden'),
              txt: (document.querySelector('#printPreview .a4-sheet') || {innerText: ''}).innerText.replace(/\\s+/g, ' ')})""")
            p4.evaluate("() => App.closePrint()")
            check("H14 감사 탭 엑셀(CSV)·A4 인쇄 동작: 방금 지출 포함 CSV · 영수증 고르기 1건 · '우리동네 분식' 미리보기",
                  "우리동네 분식" in hcsv2 and "지출총액,,,,,,,30000," in hcsv2 and h14 == 1 and h15["pv"] and "우리동네 분식" in h15["txt"], (h14, h15["pv"]))
        except Exception:
            check("H 그룹 예외 없이 실행", False, traceback.format_exc()[-900:])
        ctx4.close()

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
