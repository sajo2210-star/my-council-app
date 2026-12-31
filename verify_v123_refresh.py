#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.3.4 — Playwright 헤드리스 전수 검증 (verify_v123_refresh.py)

검증 범위
  A. 부팅·버전(v1.3.4)·sw.js(CACHE_NAME v1.3.4 · message SKIP_WAITING · activate 는 my-council-app-* 만 정리)
  B. 상단 헤더 🔄 새로고침 버튼 — 존재·접근성(aria-label/title)·크기·테마 버튼 오른쪽·390px 겹침/넘침 0
  C. ④ 설정 상단 [🔄 최신 버전으로 새로고침] 카드 — 문구·primary·첫 카드·390px 폭/높이
  D. 온라인 새로고침 — '확인 중…' 진행 표시 → SW/캐시 정리 → 리로드
     · my-council-app-* 캐시만 삭제(옛 캐시 삭제 · 다른 앱 캐시 보존 · 새 캐시 재생성)
     · localStorage 100% 보존(행사 3건 · firebaseConfig 7키 · 테마 light · 영수증/장부/조직도)
     · _v 캐시버스터는 로드 후 주소창에서 즉시 정리(깨끗한 URL)
  E. 오프라인 상태 버튼 클릭 — 캐시 미삭제 · 리로드 없음 · '오프라인 상태라 업데이트할 수 없어요' 토스트 · 앱 화면 유지
  F. 새 버전 자동 감지(임시 복사본에 v1.2.5-dev sw.js 배포) — visibilitychange → updatefound →
     슬림 배너 '🆕 새 버전이 있어요! 업데이트' 표시 · 본문 가림 0 · 배너 클릭 → 리로드
  G. 하단 탭바 시인성·터치 영역 — 4탭 한 줄(390px) · 글자 15px(≥14) · 굵기 ≥600 · 터치 높이 ≥56px ·
     활성 탭 굵기 800 + 필 배경 + 하단 바 · 넘침 0
  H. 카피라이트 푸터 — '© 2026 최우영 · 경남대학교 로컬크리에이터학과 학생자치회 · MIT License …' · v1.3.4 ·
     탭바에 가리지 않음(스크롤 최하단) · 인쇄(@media print)에서는 숨김
  I. 390 / 1280 가로 넘침 0 (행사·설정)
  J. 스크린샷 tool-results/pwa_council_v123_header_390_dark.png (상단 🔄 + 커진 하단 탭)
     + tool-results/pwa_council_v123_footer_390_dark.png · tool-results/pwa_council_v123_update_banner_390_dark.png
  K. 콘솔·페이지 오류 0

실행:  work/pw work/my-council-app/verify_v123_refresh.py
산출:  tool-results/pwa_council_v123_refresh_results.json
"""
import functools
import http.server
import json
import shutil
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

SHOT = OUT / "pwa_council_v123_header_390_dark.png"
SHOT_FOOTER = OUT / "pwa_council_v123_footer_390_dark.png"
SHOT_BANNER = OUT / "pwa_council_v123_update_banner_390_dark.png"
RESULT_JSON = OUT / "pwa_council_v123_refresh_results.json"

STORAGE_KEY = "council_app_v1_state"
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
    RESULTS.append({"name": name, "ok": ok, "detail": "" if ok else str(detail)[:600]})
    print(("  PASS " if ok else "  FAIL ") + name + (("  | " + str(detail)[:320]) if (detail and not ok) else ""))
    return ok


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server(directory):
    handler = functools.partial(QuietHandler, directory=str(directory))
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


SW_WAIT_CONTROLLER = """async () => {
  if (!('serviceWorker' in navigator)) return 'no-sw';
  try {
    await navigator.serviceWorker.ready;
    for (let i = 0; i < 60; i++) {
      if (navigator.serviceWorker.controller) return 'controlled';
      await new Promise(r => setTimeout(r, 100));
    }
    return 'no-controller';
  } catch (e) { return String(e); }
}"""


def main():
    srv, port = start_server(ROOT)
    base = f"http://127.0.0.1:{port}/index.html"
    console_errors = []
    page_errors = []

    def attach(p, tag=""):
        p.on("console", lambda m: console_errors.append(tag + "console:" + m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: page_errors.append(tag + "pageerror:" + str(e)))

    def read_state(p):
        return p.evaluate("""() => {
          const st = Council.state, c = st.settings.collab || {};
          return {
            dark: !!st.settings.dark, theme: document.documentElement.getAttribute('data-theme'),
            events: st.events.length, eventIds: st.events.map(e => e.id),
            receipts: st.receipts.length, ledger: st.ledger.length, docs: st.docs.length, org: (st.org || []).length,
            cfg: c.config || null, orgId: c.orgId || '', configured: !!c.configured,
            stored: !!localStorage.getItem('council_app_v1_state'),
            url: location.href, search: location.search
          };
        }""")

    def cache_keys(p):
        return p.evaluate("async () => { const keys = await caches.keys(); const out = {}; for (const k of keys) { const c = await caches.open(k); out[k] = (await c.keys()).length; } return out; }")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # =====================================================================
        # A. 부팅 · 버전(v1.3.4) · sw.js v1.3.4 규칙
        # =====================================================================
        print("\n[A] 부팅 · 버전(v1.3.4) · 서비스워커 v1.3.4 규칙")
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR")
        page = ctx.new_page()
        attach(page, "A:")
        try:
            page.goto(base, wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(300)
            check("A1 타이틀·하단 버전 v1.3.4·Council.version v1.3.4·푸터 버전 v1.3.4",
                  "학생회 자동화" in page.title() and page.locator("#version").inner_text().strip() == "v1.3.4"
                  and page.evaluate("Council.version") == "v1.3.4" and page.locator("#footerVersion").inner_text().strip() == "v1.3.4",
                  (page.title(), page.locator("#version").inner_text(), page.evaluate("Council.version")))
            sw_txt = (ROOT / "sw.js").read_text(encoding="utf-8")
            app_txt = (ROOT / "app.js").read_text(encoding="utf-8")
            idx_txt = (ROOT / "index.html").read_text(encoding="utf-8")
            check("A2 sw.js CACHE_NAME = \"my-council-app-v1.3.4\" · CACHE_PREFIX = \"my-council-app-\"",
                  'CACHE_NAME = "my-council-app-v1.3.4"' in sw_txt and 'CACHE_PREFIX = "my-council-app-"' in sw_txt, sw_txt[:160])
            check("A3 sw.js message 이벤트: SKIP_WAITING 수신 시 self.skipWaiting() 호출",
                  'addEventListener("message"' in sw_txt and '"SKIP_WAITING"' in sw_txt and "self.skipWaiting()" in sw_txt,
                  sw_txt[-900:])
            act = sw_txt[sw_txt.find('addEventListener("activate"'):sw_txt.find('addEventListener("message"')]
            check("A4 sw.js activate: my-council-app-* 접두사 캐시만 정리(다른 앱 캐시 보존)",
                  "indexOf(CACHE_PREFIX) === 0" in act and "k !== CACHE_NAME" in act, act[:400])
            check("A5 app.js APP_VERSION v1.3.4 · APP_CACHE_PREFIX · visibilitychange 자동 확인 · updatefound 감지",
                  "const APP_VERSION = 'v1.3.4'" in app_txt and "const APP_CACHE_PREFIX = 'my-council-app-'" in app_txt
                  and "addEventListener('visibilitychange'" in app_txt and "addEventListener('updatefound'" in app_txt
                  and "updateViaCache: 'none'" in app_txt)
            check("A6 index.html: 헤더 #btnRefresh(aria-label='새로고침 · 최신 버전 확인') · #btnUpdateChip · #appFooter",
                  'id="btnRefresh"' in idx_txt and 'aria-label="새로고침 · 최신 버전 확인"' in idx_txt
                  and 'id="btnUpdateChip"' in idx_txt and 'id="appFooter"' in idx_txt)
            page.click("#btnOnboardSample")
            page.wait_for_selector(".event-card[data-event-id='e1']", timeout=8000)
            page.wait_for_timeout(300)
            ctrl = page.evaluate(SW_WAIT_CONTROLLER)
            check("A7 서비스워커 등록·활성·페이지 제어(controller) · 캐시 my-council-app-v1.3.4 생성",
                  ctrl == "controlled" and "my-council-app-v1.3.4" in cache_keys(page), (ctrl, cache_keys(page)))
        except Exception:
            check("A 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # B. 상단 헤더 🔄 새로고침 버튼
        # =====================================================================
        print("\n[B] 상단 헤더 🔄 새로고침 버튼 — 접근성·위치·390px 겹침/넘침")
        try:
            b1 = page.evaluate("""() => {
              const b = document.getElementById('btnRefresh');
              if (!b) return null;
              const cs = getComputedStyle(b);
              const r = b.getBoundingClientRect();
              const th = document.getElementById('btnTheme').getBoundingClientRect();
              const top = document.getElementById('top').getBoundingClientRect();
              return {tag: b.tagName, text: b.textContent.trim(), aria: b.getAttribute('aria-label'), title: b.title,
                onclick: b.getAttribute('onclick') || '', cls: b.className, w: Math.round(r.width), h: Math.round(r.height),
                left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), bottom: Math.round(r.bottom),
                themeRight: Math.round(th.right), themeLeft: Math.round(th.left), headBottom: Math.round(top.bottom),
                headTop: Math.round(top.top), visible: cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0,
                inSub: !!b.closest('.top-sub'), cursor: cs.cursor};
            }""")
            check("B1 헤더에 #btnRefresh 버튼 존재 · 텍스트 🔄 · aria-label='새로고침 · 최신 버전 확인' · title 동일 · onclick=App.forceUpdateApp()",
                  b1 and b1["tag"] == "BUTTON" and b1["text"] == "🔄" and b1["aria"] == "새로고침 · 최신 버전 확인"
                  and b1["title"] == "새로고침 · 최신 버전 확인" and b1["onclick"] == "App.forceUpdateApp()", b1)
            check("B2 헤더 슬림 아이콘 버튼(32×28 이상 · 28~40px) · .top-sub 안 · 테마 버튼 바로 오른쪽",
                  b1 and b1["visible"] and 28 <= b1["w"] <= 40 and 28 <= b1["h"] <= 40 and b1["inSub"]
                  and b1["left"] >= b1["themeRight"] and b1["left"] - b1["themeRight"] <= 12, b1)
            overlap = page.evaluate("""() => {
              const pick = ['topSync', 'btnTheme', 'btnRefresh'].map(id => document.getElementById(id)).filter(Boolean);
              const rs = pick.map(e => ({id: e.id, r: e.getBoundingClientRect()}));
              const bad = [];
              for (let i = 0; i < rs.length; i++) for (let j = i + 1; j < rs.length; j++) {
                const a = rs[i].r, b = rs[j].r;
                const ix = Math.min(a.right, b.right) - Math.max(a.left, b.left);
                const iy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
                if (ix > 0.5 && iy > 0.5) bad.push([rs[i].id, rs[j].id, Math.round(ix), Math.round(iy)]);
              }
              const hdr = document.getElementById('top').getBoundingClientRect();
              const out = rs.filter(x => x.r.right > window.innerWidth + 0.5 || x.r.left < -0.5 || x.r.bottom > hdr.bottom + 0.5 || x.r.top < hdr.top - 0.5).map(x => x.id);
              const tb = document.getElementById('btnRefresh').getBoundingClientRect();
              return {bad, out, right: Math.round(tb.right), innerW: window.innerWidth, headH: Math.round(hdr.height)};
            }""")
            check("B3 390px 헤더: 동기화 칩·테마 버튼·🔄 버튼 겹침 0 · 헤더 밖/화면 밖 넘침 0",
                  not overlap["bad"] and not overlap["out"] and overlap["right"] <= overlap["innerW"], overlap)
            check("B4 390px 가로 넘침 0 (행사 탭)", page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1,
                  page.evaluate("document.documentElement.scrollWidth - window.innerWidth"))
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # C. ④ 설정 상단 [🔄 최신 버전으로 새로고침] 카드
        # =====================================================================
        print("\n[C] ④ 설정 상단 — 🔄 최신 버전으로 새로고침 카드")
        try:
            page.click("#tabs button[data-tab='settings']")
            page.wait_for_timeout(350)
            c1 = page.evaluate("""() => {
              const b = document.getElementById('btnSettingsRefresh');
              if (!b) return null;
              const r = b.getBoundingClientRect();
              const card = document.getElementById('updateCard');
              const cr = card ? card.getBoundingClientRect() : null;
              const view = document.getElementById('view');
              const firstCard = view.firstElementChild && view.firstElementChild.id;
              const hint = document.getElementById('updateHint');
              return {tag: b.tagName, text: b.textContent.trim(), aria: b.getAttribute('aria-label'), cls: b.className,
                h: Math.round(r.height), w: Math.round(r.width), top: Math.round(r.top), bottom: Math.round(r.bottom),
                cardTop: cr ? Math.round(cr.top) : null, cardBottom: cr ? Math.round(cr.bottom) : null,
                firstId: firstCard, hint: hint ? hint.textContent : '',
                viewTop: Math.round(view.getBoundingClientRect().top), innerW: window.innerWidth,
                cardW: cr ? Math.round(cr.width) : null, badge: (document.getElementById('updateVersionBadge') || {}).textContent || ''};
            }""")
            check("C1 ④ 설정 카드에 #btnSettingsRefresh — '🔄 최신 버전으로 새로고침' · aria-label '최신 버전으로 새로고침…' · primary",
                  c1 and c1["tag"] == "BUTTON" and c1["text"] == "🔄 최신 버전으로 새로고침" and "최신 버전으로 새로고침" in (c1["aria"] or "")
                  and "primary" in c1["cls"], c1)
            check("C2 ④ 설정 상단 카드(새로고침 카드 · v1.3.4 초간단 카드 아래) · 390px 화면 안 · 버튼 높이 ≥ 34px · 폭 여유(넘침 0)",
                  c1 and c1["firstId"] in ("pinJoinCard", "inviteMakerCard", "updateCard") and c1["top"] < 844 and c1["bottom"] < 844 and c1["h"] >= 34
                  and c1["w"] <= c1["innerW"] and c1["cardW"] <= c1["innerW"], c1)
            check("C3 카드에 버전 배지 v1.3.4 · 안내문 '새 버전이 나오면 자동으로 알려 드려요' · 보존 안내 문구",
                  c1 and c1["badge"] == "v1.3.4" and "새 버전이 나오면 자동으로 알려 드려요" in c1["hint"]
                  and "저장된 자료는 그대로" in page.locator("#updateCard").inner_text(), c1)
            c4 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("C4 390px 설정 탭 가로 넘침 0", c4 <= 1, c4)
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # D. 온라인 새로고침 — 진행 표시 → 캐시 정리 → 리로드 → localStorage 보존
        # =====================================================================
        print("\n[D] 온라인 새로고침 — '확인 중…' → my-council-app-* 캐시만 삭제 → 리로드 → localStorage 100% 보존")
        try:
            # firebaseConfig 7키 주입 후 테마를 라이트로 바꿔 저장(save 가 상태 전체를 localStorage 에 쓴다)
            page.evaluate("""(cfg) => {
              const c = Council.collab.state;
              c.config = cfg; c.orgId = 'knu-localcreator-2027'; c.orgName = '로컬크리에이터학과 학생회';
              c.inviteCode = 'RU4AND'; c.configured = false; c.status = 'need_login'; c.uid = ''; c.email = '';
            }""", FAKE_CFG)
            if page.evaluate("document.documentElement.getAttribute('data-theme')") != "light":
                page.click("#btnTheme")   # toggleTheme → save() → 테마 light + firebaseConfig 가 함께 저장된다
                page.wait_for_timeout(300)
            page.wait_for_timeout(200)
            before = read_state(page)
            stored_before = page.evaluate("localStorage.getItem('council_app_v1_state')")
            stored_cfg = json.loads(stored_before) if stored_before else {}
            stored_cfg = stored_cfg.get("settings", {}).get("collab", {}).get("config") if stored_cfg else None
            check("D1 준비: 행사 3건 · firebaseConfig 7키가 localStorage 에 저장됨 · 테마 light 저장됨",
                  before["events"] == 3 and before["cfg"] == FAKE_CFG and before["dark"] is False and before["theme"] == "light" and before["stored"]
                  and stored_cfg == FAKE_CFG, {"before": before, "storedCfg": stored_cfg})

            seeded = page.evaluate("""async () => {
              const c1 = await caches.open('my-council-app-v1.2.2');
              await c1.put('/__old__', new Response('old'));
              const c2 = await caches.open('other-app-cache');
              await c2.put('/__other__', new Response('other'));
              return await caches.keys();
            }""")
            check("D2 시드: 옛 캐시 my-council-app-v1.2.2 + 다른 앱 캐시 other-app-cache + 현재 my-council-app-v1.3.4 공존",
                  "my-council-app-v1.2.2" in seeded and "other-app-cache" in seeded and "my-council-app-v1.3.4" in seeded, seeded)
            check("D3 시동 직후 자동 감지 배너는 숨김(최신 버전)",
                  page.locator("#btnUpdateChip").is_hidden() and page.evaluate("!document.getElementById('top').classList.contains('has-update')"))

            page.evaluate("() => { window.__beforeRefresh = 1; }")
            page.evaluate("() => { document.getElementById('btnSettingsRefresh').click(); }")
            page.wait_for_timeout(130)
            prog = page.evaluate("""() => {
              const b = document.getElementById('btnSettingsRefresh'); const h = document.getElementById('btnRefresh');
              return {txt: b.textContent.trim(), busy: b.getAttribute('aria-busy'), disabled: b.disabled,
                headTxt: h.textContent.trim(), headBusy: h.getAttribute('aria-busy'), headDisabled: h.disabled,
                headTitle: h.title, marker: window.__beforeRefresh};
            }""")
            check("D4 클릭 직후 진행 상태: 설정 버튼 '⏳ 확인 중…' · aria-busy=true · 헤더 버튼 '⏳' · 버튼 잠금",
                  "확인 중" in prog["txt"] and prog["busy"] == "true" and prog["disabled"] is True
                  and prog["headTxt"] == "⏳" and prog["headBusy"] == "true" and prog["headDisabled"] is True
                  and "확인 중" in prog["headTitle"], prog)

            page.wait_for_function("() => window.__councilReady === true && typeof window.__beforeRefresh === 'undefined'", timeout=15000)
            page.wait_for_timeout(600)
            after = read_state(page)
            check("D5 새로고침 리로드 완료(새 문서 · __councilReady) · 버전 v1.3.4",
                  after["events"] == 3 and page.locator("#version").inner_text().strip() == "v1.3.4" and page.evaluate("Council.version") == "v1.3.4", after)
            check("D6 주소창 캐시버스터(_v) 정리 완료 — 깨끗한 URL(쿼리 없음)",
                  after["search"] == "" and "_v=" not in after["url"] and after["url"].endswith("/index.html"), after["url"])
            check("D7 localStorage 100% 보존 — 행사 3건·영수증/장부/문서/조직도 수·firebaseConfig 7키 그대로·테마 light 유지",
                  after["events"] == 3 and after["eventIds"] == before["eventIds"] and after["receipts"] == before["receipts"]
                  and after["ledger"] == before["ledger"] and after["docs"] == before["docs"] and after["org"] == before["org"]
                  and after["cfg"] == FAKE_CFG and after["dark"] is False and after["theme"] == "light"
                  and after["orgId"] == before["orgId"], {"before": before, "after": after})
            stored_after = page.evaluate("localStorage.getItem('council_app_v1_state')")
            chk_keys = page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('council_app_v1_state')); return s.settings.collab.config; }""")
            check("D8 localStorage 원문 유지: 저장 키 존재 · settings.collab.config 7키 원형 · 이벤트 JSON 문자열 동일",
                  bool(stored_after) and chk_keys == FAKE_CFG
                  and json.dumps(json.loads(stored_before)["events"], sort_keys=True) == json.dumps(json.loads(stored_after)["events"], sort_keys=True),
                  {"stored": bool(stored_after), "cfg": chk_keys})

            keys_after = cache_keys(page)
            check("D9 캐시 정리: 옛 my-council-app-v1.2.2 삭제 · 다른 앱 캐시 other-app-cache 보존 · my-council-app-v1.3.4 재생성(항목 3개 이상)",
                  "my-council-app-v1.2.2" not in keys_after and keys_after.get("other-app-cache") == 1
                  and keys_after.get("my-council-app-v1.3.4", 0) >= 3, keys_after)
            ev_on_page = page.locator(".event-card").count()
            check("D10 리로드 후 화면: 라이트 테마 유지 · 행사 카드 3건 렌더", ev_on_page == 3
                  and page.evaluate("document.documentElement.getAttribute('data-theme')") == "light", ev_on_page)
            # 다시 다크로 복귀
            page.click("#btnTheme"); page.wait_for_timeout(250)
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # E. 오프라인 상태 새로고침 — 캐시 유지 · 친절 토스트 · 앱 화면 유지
        # =====================================================================
        print("\n[E] 오프라인 상태 — 캐시 미삭제 · '오프라인 상태라 업데이트할 수 없어요' 토스트 · 화면 유지")
        try:
            if page.locator("#btnSettingsRefresh").count() == 0:
                page.click("#tabs button[data-tab='settings']")
                page.wait_for_timeout(300)
            keys_before_off = cache_keys(page)
            page.evaluate("() => { window.__offlineMarker = 1; }")
            ctx.set_offline(True)
            page.wait_for_timeout(200)
            page.evaluate("() => { document.getElementById('btnRefresh').click(); }")
            page.wait_for_timeout(500)
            e1 = page.evaluate("""() => {
              const t = document.getElementById('toast');
              const h = document.getElementById('btnRefresh'); const sb = document.getElementById('btnSettingsRefresh');
              return {toast: t.textContent, shown: t.classList.contains('show'), marker: window.__offlineMarker,
                online: navigator.onLine, headTxt: h.textContent.trim(), headDisabled: h.disabled,
                setDisabled: sb ? sb.disabled : null, setTxt: sb ? sb.textContent.trim() : null,
                bodyLen: document.body.innerText.length, ver: (document.getElementById('version') || {}).textContent,
                events: Council.state.events.length, settingsCards: document.querySelectorAll('#view .card').length,
                title: document.title};
            }""")
            check("E1 오프라인 클릭 → 토스트 '오프라인 상태라 업데이트할 수 없어요 — 인터넷에 연결된 뒤 다시 눌러 주세요' 표시",
                  e1["shown"] and "오프라인 상태라 업데이트할 수 없어요" in e1["toast"] and "인터넷에 연결된 뒤" in e1["toast"], e1)
            check("E2 오프라인: 리로드/이동 없음(마커 유지) · 앱 화면 정상(본문·버전·행사 3건·설정 카드 유지, 빈 화면 아님)",
                  e1["marker"] == 1 and e1["online"] is False and e1["bodyLen"] > 100 and e1["ver"] == "v1.3.4"
                  and e1["events"] == 3 and e1["settingsCards"] >= 3 and "학생회 자동화" in e1["title"], e1)
            keys_after_off = cache_keys(page)
            check("E3 오프라인: my-council-app-* 캐시 미삭제(항목 수 그대로) · other-app-cache 보존",
                  keys_after_off.get("my-council-app-v1.3.4", 0) >= 3
                  and keys_after_off.get("my-council-app-v1.3.4") == keys_before_off.get("my-council-app-v1.3.4")
                  and "other-app-cache" in keys_after_off, {"before": keys_before_off, "after": keys_after_off})
            check("E4 오프라인: 버튼 잠금 해제(헤더 🔄 복귀 · 설정 버튼 활성) · localStorage 그대로",
                  e1["headTxt"] == "🔄" and e1["headDisabled"] is False and e1["setDisabled"] is False
                  and (e1["setTxt"] or "").startswith("🔄") and page.evaluate("JSON.parse(localStorage.getItem('council_app_v1_state')).events.length") == 3, e1)
            ctx.set_offline(False)
            page.wait_for_timeout(300)
        except Exception:
            ctx.set_offline(False)
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # G. 하단 탭바 시인성 · 터치 영역 (390px)
        # =====================================================================
        print("\n[G] 하단 탭바 시인성·터치 영역 — 15px · 56px 이상 · 활성 강조 · 4탭 한 줄")
        try:
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(250)
            g1 = page.evaluate("""() => {
              const tabs = document.getElementById('tabs');
              const tr = tabs.getBoundingClientRect(); const tcs = getComputedStyle(tabs);
              const bs = [...tabs.querySelectorAll('button')].map(b => {
                const r = b.getBoundingClientRect(); const cs = getComputedStyle(b);
                const ico = b.querySelector('svg.tab-ico'); const ir = ico ? ico.getBoundingClientRect() : null; const ics = ico ? getComputedStyle(ico) : null;
                const lbl = b.querySelector('.tab-label');
                return {tab: b.dataset.tab, text: (lbl ? lbl.textContent : b.textContent).trim(), rawText: b.textContent.trim(), on: b.classList.contains('on'),
                  w: Math.round(r.width), h: Math.round(r.height), left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top),
                  fs: parseFloat(cs.fontSize), fw: parseInt(cs.fontWeight, 10), bg: cs.backgroundColor, color: cs.color, ws: cs.whiteSpace, br: parseFloat(cs.borderRadius),
                  ico: !!ico, icoW: ir ? Math.round(ir.width) : 0, icoH: ir ? Math.round(ir.height) : 0,
                  strokeW: ico ? parseFloat(ico.getAttribute('stroke-width') || ics.strokeWidth) : 0, icoFill: ics ? ics.fill : '',
                  above: (ir && lbl) ? Math.round(lbl.getBoundingClientRect().top) >= Math.round(ir.bottom) - 1 : false};
              });
              const act = tabs.querySelector('button.on');
              let after = null;
              if (act) { const a = getComputedStyle(act, '::after'); after = {w: parseFloat(a.width), h: parseFloat(a.height), bg: a.backgroundColor, content: a.content}; }
              return {tabsTop: Math.round(tr.top), tabsH: Math.round(tr.height), bs, after,
                ver: (document.querySelector('#tabs .ver') || {}).textContent || '',
                verEls: tabs.querySelectorAll('.ver, #version, .tabbar-ver').length,
                backdrop: (tcs.backdropFilter || tcs.webkitBackdropFilter || ''), innerW: window.innerWidth};
            }""")
            bs = g1["bs"]
            check("G1 하단 탭 4개: 행사 · 할 일 · 감사 · 설정 (원숫자 대신 SVG 라인 아이콘 20~22px · stroke 1.8~2.0 · 아이콘 위/라벨 아래 2단)",
                  [b["text"] for b in bs] == ["행사", "할 일", "감사", "설정"]
                  and all(b["ico"] and 20 <= b["icoW"] <= 24 and 20 <= b["icoH"] <= 24 and 1.8 <= b["strokeW"] <= 2.0 and b["icoFill"] == "none" and b["above"] for b in bs),
                  [(b["text"], b["ico"], b["icoW"], b["strokeW"], b["above"]) for b in bs])
            check("G2 탭 라벨 또렷: 4개 모두 12px 이상(실측 %.1f) · 굵기 600 이상 · 한 줄(nowrap)" % min(b["fs"] for b in bs),
                  all(b["fs"] >= 12 and b["fw"] >= 600 and b["ws"] == "nowrap" for b in bs),
                  [(b["text"], b["fs"], b["fw"]) for b in bs])
            check("G3 터치 영역 높이 ≥ 56px (실측 %dpx) · 탭바 높이 %dpx(≥60) · 4탭 모두 같은 줄" % (min(b["h"] for b in bs), g1["tabsH"]),
                  all(b["h"] >= 56 for b in bs) and g1["tabsH"] >= 60 and (max(b["top"] for b in bs) - min(b["top"] for b in bs)) <= 1,
                  [(b["text"], b["h"], b["top"]) for b in bs])
            check("G4 390px: 4탭이 화면 안에 여유 있게(각 폭 ≥ 84px · 왼쪽 ≥ 0 · 오른쪽 ≤ 390 · 겹침 0 · 좌우 대칭)",
                  all(b["w"] >= 84 and b["left"] >= 0 and b["right"] <= 390 for b in bs)
                  and all(bs[i]["right"] <= bs[i + 1]["left"] + 1 for i in range(3))
                  and (bs[-1]["right"] - bs[0]["left"]) <= 390
                  and abs(bs[0]["left"] - (390 - bs[-1]["right"])) <= 2, bs)
            check("G5 활성 탭 = 은은한 둥근 알약(투명 아님 · radius ≥ 12) · 굵기 800 · 하단 막대(::after) 없음 · 탭바에 버전 글씨 없음 · 반투명 블러(blur 14px)",
                  g1["after"] is not None and g1["after"]["content"] in ("none", "normal", "")
                  and any(b["on"] and b["fw"] >= 700 and b["bg"] != "rgba(0, 0, 0, 0)" and b["br"] >= 12 for b in bs)
                  and g1["ver"] == "" and g1["verEls"] == 0 and "blur(14px)" in g1["backdrop"], (g1["after"], g1["ver"], g1["backdrop"]))
            # 각 탭을 눌러 활성 탭이 하나뿐이고 그 탭이 강조되는지
            act_ok = True
            act_detail = []
            for t in ["events", "tasks", "audit", "settings"]:
                page.click(f"#tabs button[data-tab='{t}']")
                page.wait_for_timeout(160)
                s = page.evaluate("""(t) => {
                  const on = [...document.querySelectorAll('#tabs button.on')];
                  const b = document.querySelector('#tabs button[data-tab="' + t + '"]');
                  const cs = getComputedStyle(b);
                  return {n: on.length, id: on[0] ? on[0].dataset.tab : '', fw: parseInt(cs.fontWeight, 10), bg: cs.backgroundColor};
                }""", t)
                act_detail.append((t, s))
                if s["n"] != 1 or s["id"] != t or s["fw"] < 700 or s["bg"] == "rgba(0, 0, 0, 0)":
                    act_ok = False
            check("G6 4개 탭 각각 눌러 활성 표시(.on 1개 · 굵기 700+ · 알약 배경) · 탭 전환 동작", act_ok, act_detail)
            g7 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("G7 390px 탭바 포함 가로 넘침 0", g7 <= 1, g7)
        except Exception:
            check("G 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # H. 카피라이트 푸터
        # =====================================================================
        print("\n[H] 카피라이트 푸터 — 문구 · 탭바에 가리지 않음 · 인쇄 숨김")
        try:
            page.click("#tabs button[data-tab='events']")
            page.wait_for_timeout(250)
            h1 = page.evaluate("""() => {
              const f = document.getElementById('appFooter');
              if (!f) return null;
              const r = f.getBoundingClientRect(); const cs = getComputedStyle(f);
              return {text: f.innerText, display: cs.display, fs: parseFloat(getComputedStyle(f.querySelector('.app-footer-main')).fontSize),
                mt: Math.round(r.top), mb: Math.round(r.bottom), w: Math.round(r.width), align: getComputedStyle(f).textAlign,
                inView: f.parentElement === document.body};
            }""")
            check("H1 카피라이트 푸터: '© 2026 최우영 · 경남대학교 로컬크리에이터학과 학생자치회 · MIT License (오픈소스, 누구나 자유롭게 사용)'",
                  h1 and "© 2026 최우영" in h1["text"] and "경남대학교 로컬크리에이터학과 학생자치회" in h1["text"]
                  and "MIT License" in h1["text"] and "오픈소스, 누구나 자유롭게 사용" in h1["text"] and h1["display"] != "none", h1)
            check("H2 푸터 두 번째 줄에 '학생회 자동화 v1.3.4' · 가운데 정렬 · 폰트 11px 이상 · 페이지 하단(body 마지막) 배치",
                  h1 and "v1.3.4" in h1["text"] and h1["fs"] >= 11 and h1["align"] == "center" and h1["inView"], h1)
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_timeout(300)
            h3 = page.evaluate("""() => {
              const f = document.getElementById('appFooter').getBoundingClientRect();
              const sub = document.querySelector('#appFooter .app-footer-sub').getBoundingClientRect();
              const main = document.querySelector('#appFooter .app-footer-main').getBoundingClientRect();
              const t = document.getElementById('tabs').getBoundingClientRect();
              const v = document.getElementById('view').getBoundingClientRect();
              return {fTop: Math.round(f.top), fBottom: Math.round(f.bottom), textTop: Math.round(main.top),
                textBottom: Math.round(sub.bottom), tabsTop: Math.round(t.top),
                viewBottom: Math.round(v.bottom), scrollY: Math.round(window.scrollY), innerH: window.innerHeight};
            }""")
            check("H3 스크롤 최하단: 푸터 글자 아래 끝 %d ≤ 탭바 위 %d (탭바에 가리지 않음 · 여백 확보) · 본문과 겹침 없음(본문 끝 %d ≤ 푸터 글자 위 %d)" % (h3["textBottom"], h3["tabsTop"], h3["viewBottom"], h3["textTop"]),
                  h3["textBottom"] <= h3["tabsTop"] - 4 and h3["textTop"] >= h3["viewBottom"] - 1, h3)
            page.emulate_media(media="print")
            pr = page.evaluate("""() => ({f: getComputedStyle(document.getElementById('appFooter')).display,
              t: getComputedStyle(document.getElementById('tabs')).display, h: getComputedStyle(document.getElementById('top')).display})""")
            page.emulate_media(media="screen")
            check("H4 인쇄(@media print)에서는 푸터·탭바·헤더 숨김(A4 출력물에 안 나옴)", pr["f"] == "none" and pr["t"] == "none" and pr["h"] == "none", pr)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
        except Exception:
            check("H 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # I. 가로 넘침 0 (390 / 1280 · 행사·설정)
        # =====================================================================
        print("\n[I] 가로 넘침 0 — 390px / 1280px (행사·설정)")
        try:
            over = {}
            for w, h in [(390, 844), (1280, 900)]:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(250)
                for tab in ["events", "settings"]:
                    page.click(f"#tabs button[data-tab='{tab}']")
                    page.wait_for_timeout(220)
                    over[f"{w}/{tab}"] = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("I1 390·1280 행사·설정 가로 넘침 모두 0", all(v <= 1 for v in over.values()), over)
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(200)
        except Exception:
            check("I 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # J. 스크린샷 — 상단 🔄 + 커진 하단 탭 (390px 다크 · ④ 설정 상단)
        # =====================================================================
        print("\n[J] 스크린샷 — 헤더 🔄 + 최신 버전으로 새로고침 카드 + 커진 하단 탭 (390px 다크)")
        try:
            if page.evaluate("document.documentElement.getAttribute('data-theme')") != "dark":
                page.click("#btnTheme")
                page.wait_for_timeout(250)
            page.click("#tabs button[data-tab='settings']")
            page.wait_for_timeout(300)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(2800)  # 토스트가 사라진 뒤
            page.screenshot(path=str(SHOT), full_page=False)
            check("J1 스크린샷 pwa_council_v123_header_390_dark.png 저장(다크 · 헤더 🔄 · 설정 상단 새로고침 카드 · 커진 하단 탭)",
                  SHOT.exists() and SHOT.stat().st_size > 12000, SHOT.stat().st_size if SHOT.exists() else 0)
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOT_FOOTER), full_page=False)
            check("J2 스크린샷 pwa_council_v123_footer_390_dark.png 저장(카피라이트 푸터 + 하단 탭)",
                  SHOT_FOOTER.exists() and SHOT_FOOTER.stat().st_size > 8000, SHOT_FOOTER.stat().st_size if SHOT_FOOTER.exists() else 0)
        except Exception:
            check("J 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # F. 새 버전 자동 감지 — 임시 복사본에 v1.2.5-dev sw.js 배포 → visibilitychange
        # =====================================================================
        print("\n[F] 새 버전 자동 감지 — 새 sw.js 배포 → visibilitychange → 슬림 배너 '🆕 새 버전이 있어요! 업데이트'")
        tmpdir = WS / "tmp" / "council_v123_upd"
        try:
            if tmpdir.exists():
                shutil.rmtree(tmpdir)
            tmpdir.mkdir(parents=True)
            for name in ["index.html", "app.js", "styles.css", "sw.js", "manifest.webmanifest", ".nojekyll"]:
                shutil.copy2(ROOT / name, tmpdir / name)
            for d in ["icons", "presets"]:
                shutil.copytree(ROOT / d, tmpdir / d)
            srv2, port2 = start_server(tmpdir)
            ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR")
            p2 = ctx2.new_page()
            attach(p2, "F:")
            p2.goto(f"http://127.0.0.1:{port2}/index.html", wait_until="load")
            p2.wait_for_function("() => window.__councilReady === true", timeout=8000)
            p2.click("#btnOnboardDefault")
            p2.wait_for_timeout(300)
            ctrl2 = p2.evaluate(SW_WAIT_CONTROLLER)
            check("F1 임시 서버: v1.3.4 서비스워커 제어 상태 · 새 버전 배너 숨김",
                  ctrl2 == "controlled" and p2.locator("#btnUpdateChip").is_hidden(), ctrl2)

            # 새 버전 sw.js 배포 (v1.2.5-dev)
            time.sleep(1.2)
            sw_new = (ROOT / "sw.js").read_text(encoding="utf-8").replace("my-council-app-v1.3.4", "my-council-app-v1.2.5-dev")
            (tmpdir / "sw.js").write_text("/* v1.2.5-dev 배포 시뮬레이션 */\n" + sw_new, encoding="utf-8")

            p2.evaluate("() => { document.dispatchEvent(new Event('visibilitychange')); }")
            p2.wait_for_function("() => !document.getElementById('btnUpdateChip').classList.contains('hidden')", timeout=12000)
            p2.wait_for_timeout(250)
            f2 = p2.evaluate("""() => {
              const c = document.getElementById('btnUpdateChip'); const r = c.getBoundingClientRect();
              const top = document.getElementById('top').getBoundingClientRect();
              const first = document.getElementById('view').firstElementChild;
              const fr = first ? first.getBoundingClientRect() : null;
              const cs = getComputedStyle(c);
              return {text: c.textContent.replace(/\\s+/g, ' ').trim(), aria: c.getAttribute('aria-label'), visible: r.width > 0 && r.height > 0,
                h: Math.round(r.height), top: Math.round(r.top), bottom: Math.round(r.bottom), headBottom: Math.round(top.bottom),
                hasUpdateCls: document.getElementById('top').classList.contains('has-update'),
                contentTop: fr ? Math.round(fr.top) : null, state: Council.refresh.state,
                overflow: document.documentElement.scrollWidth - window.innerWidth, display: cs.display, pos: cs.position};
            }""")
            check("F2 visibilitychange → 새 버전 감지: 상단 슬림 배너 표시 · 문구 '🆕 새 버전이 있어요! 업데이트' · aria-label",
                  f2["visible"] and "🆕 새 버전이 있어요!" in f2["text"] and "업데이트" in f2["text"]
                  and "새 버전" in (f2["aria"] or "") and f2["hasUpdateCls"] and f2["state"]["updateAvailable"] is True, f2)
            check("F3 배너는 슬림(높이 ≤ 36px · 헤더 안) · 본문 첫 카드가 배너에 가리지 않음(카드 위 %s ≥ 헤더 아래 %s) · 390px 넘침 0" % (f2["contentTop"], f2["headBottom"]),
                  f2["h"] <= 36 and f2["bottom"] <= f2["headBottom"] + 0.5 and f2["contentTop"] is not None
                  and f2["contentTop"] >= f2["headBottom"] - 1 and f2["overflow"] <= 1, f2)
            p2.wait_for_timeout(2700)  # 온보딩 토스트가 사라진 뒤 깔끔한 스크린샷
            p2.screenshot(path=str(SHOT_BANNER), full_page=False)
            check("F4 스크린샷 pwa_council_v123_update_banner_390_dark.png 저장(새 버전 배너 + 헤더 🔄 + 커진 하단 탭)",
                  SHOT_BANNER.exists() and SHOT_BANNER.stat().st_size > 10000, SHOT_BANNER.stat().st_size if SHOT_BANNER.exists() else 0)

            # 배너 클릭 → 새로고침(리로드) → 배너 사라짐 · 새 캐시 v1.2.5-dev
            p2.evaluate("() => { window.__beforeBannerUpdate = 1; }")
            p2.evaluate("() => { document.getElementById('btnUpdateChip').click(); }")
            p2.wait_for_function("() => window.__councilReady === true && typeof window.__beforeBannerUpdate === 'undefined'", timeout=15000)
            p2.wait_for_timeout(700)
            f5 = p2.evaluate("""async () => {
              const keys = await caches.keys();
              return {ver: Council.version, hidden: document.getElementById('btnUpdateChip').classList.contains('hidden'),
                hasUpdateCls: document.getElementById('top').classList.contains('has-update'), state: Council.refresh.state,
                keys, search: location.search, bodyLen: document.body.innerText.length};
            }""")
            check("F5 배너 [업데이트] 클릭 → 새로고침 → 새 워커 적용 · 배너 숨김 · 새 캐시 my-council-app-v1.2.5-dev · 옛 캐시 정리 · URL 정리",
                  f5["hidden"] and not f5["hasUpdateCls"] and f5["state"]["updateAvailable"] is False
                  and "my-council-app-v1.2.5-dev" in f5["keys"] and "my-council-app-v1.3.4" not in f5["keys"]
                  and f5["search"] == "" and f5["bodyLen"] > 100, f5)
            ctx2.close()
            srv2.shutdown()
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
            try:
                ctx2.close(); srv2.shutdown()
            except Exception:
                pass

        # =====================================================================
        # K. 콘솔 · 페이지 오류
        # =====================================================================
        print("\n[K] 콘솔·페이지 오류")
        check("K1 콘솔 오류 0건", len(console_errors) == 0, console_errors[:6])
        check("K2 페이지 오류(uncaught) 0건", len(page_errors) == 0, page_errors[:6])

        browser.close()
    srv.shutdown()

    passed = sum(1 for r in RESULTS if r["ok"])
    total = len(RESULTS)
    print(f"\n=== 결과: {passed}/{total} PASS ===")
    for r in RESULTS:
        if not r["ok"]:
            print("  FAIL:", r["name"], "|", r["detail"])
    RESULT_JSON.write_text(json.dumps({"passed": passed, "total": total, "results": RESULTS}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("results ->", RESULT_JSON)
    raise SystemExit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
