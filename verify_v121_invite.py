#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.2.1 — Playwright 헤드리스 전수 검증 (verify_v121_invite.py · v1.2.2 에서도 실행)

검증 범위
  A. 부팅·버전(v1.2.2)·서비스워커 캐시·기본 테마 다크(default)·다크/라이트 즉시 전환·헤더 토글 라벨/aria-label
     · 소스에 Firebase 키/프로젝트 ID 하드코딩 0
  B. 원클릭 초대 링크 생성: ?join=<orgId>&code=<inviteCode>#cfg=<base64url(JSON)>
     · base64url 왕복 일치 · clipboard 복사(링크 한 줄) · 안내 문구 갱신
     · config 없음/너무 길 때 ?join= fallback · 손상 입력 디코드 거부
  C. 새 깨끗한 컨텍스트에서 초대 링크 접속:
     · 기본 테마 dark · firebaseConfig 자동 입력·localStorage 저장 · 팀 ID·초대 코드 자동 입력
     · 🎉 안내 배너 · ④ 설정 → 팀 공유 자동 펼침 · ② 로그인 · 팀 합류(로그인 폼) 자동 오픈
     · 주소창 #cfg= 정리 · 새로고침 후에도 설정 유지 · 390/1280 가로 넘침 0 · 스크린샷
  D. 손상된 #cfg (INVALID·빈 값·깨진 base64·깨진 JSON·join 없음) → 크래시 0 · 친절 오류 · 온보딩 계속 가능
  E. 이미 로그인된 상태에서 초대 링크 → 현재 계정 보호·안내만 (다른 팀/같은 팀)
  F. 구버전 ?join=<orgId> 링크 하위 호환
  H. 콘솔·페이지 오류 0

실행:  work/pw work/my-council-app/verify_v121_invite.py
산출:  tool-results/pwa_council_v121_invite_results.json
       tool-results/pwa_council_v121_invite_390_dark.png
"""
import base64
import functools
import http.server
import json
import socketserver
import threading
import traceback
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)

APP_BASE = "https://sajo2210-star.github.io/my-council-app/"
SHOT = OUT / "pwa_council_v121_invite_390_dark.png"
RESULT_JSON = OUT / "pwa_council_v121_invite_results.json"

RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "ok": ok, "detail": "" if ok else str(detail)[:500]})
    print(("  PASS " if ok else "  FAIL ") + name + (("  | " + str(detail)[:300]) if (detail and not ok) else ""))
    return ok


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def b64url_encode(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def b64url_decode(s: str):
    pad = "=" * ((4 - len(s) % 4) % 4)
    raw = base64.urlsafe_b64decode(s + pad)
    return json.loads(raw.decode("utf-8"))


# 가짜 테스트 설정 (실제 프로젝트 아님 — 7개 키 전부)
CFG = {
    "apiKey": "AIzaSyTEST-fake-key-1234567890abcd",
    "authDomain": "demo-council.firebaseapp.com",
    "projectId": "demo-council",
    "storageBucket": "demo-council.appspot.com",
    "messagingSenderId": "123456789012",
    "appId": "1:123456789012:web:abcdef123456",
    "measurementId": "G-TEST12345",
}
CFG_OTHER = {
    "apiKey": "AIzaSyOTHER-fake-key-9999999999",
    "authDomain": "other-team.firebaseapp.com",
    "projectId": "other-team",
    "storageBucket": "other-team.appspot.com",
    "messagingSenderId": "999999999999",
    "appId": "1:999999999999:web:999999",
}


def main():
    srv, port = start_server()
    base = f"http://127.0.0.1:{port}/index.html"
    console_errors = []
    page_errors = []

    def attach(p, tag=""):
        p.on("console", lambda m: console_errors.append(tag + "console:" + m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: page_errors.append(tag + "pageerror:" + str(e)))

    def local_url(link: str) -> str:
        assert link.startswith(APP_BASE), link[:80]
        return base + link[len(APP_BASE):]

    def new_ctx(browser, width=390, height=844, scheme="light"):
        return browser.new_context(viewport={"width": width, "height": height}, timezone_id="Asia/Seoul",
                                   locale="ko-KR", color_scheme=scheme)

    def read_state(p):
        return p.evaluate("""() => {
          const c = Council.collab.state;
          let stored = null;
          try { stored = JSON.parse(localStorage.getItem('council_app_v1_state') || 'null'); } catch (e) {}
          return {configured: c.configured, status: c.status, config: c.config, orgId: c.orgId,
            enteredInvite: c.enteredInvite, joinFromLink: c.joinFromLink, uid: c.uid, email: c.email,
            role: c.role, latestInvite: c.inviteCode,
            dark: Council.state.settings.dark,
            storedConfig: stored && stored.settings && stored.settings.collab ? stored.settings.collab.config : null,
            storedDark: stored && stored.settings ? stored.settings.dark : null,
            theme: document.documentElement.getAttribute('data-theme')};
        }""")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # =====================================================================
        # A. 부팅 · 버전 · 기본 다크모드 · 토글 · 소스 하드코딩 0
        # =====================================================================
        print("\n[A] 부팅 · 버전(v1.2.2) · 기본 테마 다크 · 토글 · 소스 하드코딩 0")
        ctx_a = new_ctx(browser, scheme="light")  # OS(브라우저)는 라이트인데 앱 기본은 다크여야 한다
        ctx_a.grant_permissions(["clipboard-read", "clipboard-write"])
        page = ctx_a.new_page()
        attach(page, "A:")
        try:
            page.goto(base, wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(300)
            check("A1 타이틀·하단 버전 v1.2.2·Council.version v1.2.2",
                  "학생회 자동화" in page.title() and page.locator("#version").inner_text().strip() == "v1.2.2"
                  and page.evaluate("Council.version") == "v1.2.2",
                  (page.title(), page.locator("#version").inner_text(), page.evaluate("Council.version")))
            sw_txt = (ROOT / "sw.js").read_text(encoding="utf-8")
            check("A2 sw.js CACHE_NAME = \"my-council-app-v1.2.2\"",
                  'CACHE_NAME = "my-council-app-v1.2.2"' in sw_txt, sw_txt[:120])
            html_txt = (ROOT / "index.html").read_text(encoding="utf-8")
            check("A3 index.html 기본 테마 = data-theme=\"dark\" (첫 로드부터 다크)",
                  '<html lang="ko" data-theme="dark">' in html_txt, html_txt[:120])
            a4 = read_state(page)
            check("A4 새 깨끗한 컨텍스트: OS 라이트여도 앱 기본은 dark (data-theme=dark · settings.dark=true)",
                  a4["theme"] == "dark" and a4["dark"] is True, a4)
            btn = page.evaluate("""() => { const b = document.getElementById('btnTheme'); return {text: b.textContent.trim(), aria: b.getAttribute('aria-label'), pressed: b.getAttribute('aria-pressed'), title: b.title}; }""")
            check("A5 헤더 테마 버튼: 현재 다크 → '☀️ 라이트' 라벨 + aria-label에 '라이트' + aria-pressed=true",
                  "☀️" in btn["text"] and "라이트" in btn["text"] and btn["aria"] and "라이트" in btn["aria"] and btn["pressed"] == "true", btn)
            page.click("#btnOnboardDefault"); page.wait_for_timeout(300)  # 온보딩(첫 시작) 뒤 헤더 조작 가능
            # 한 번 탭 → 라이트 즉시 전환·저장
            page.click("#btnTheme"); page.wait_for_timeout(300)
            a6 = page.evaluate("""() => { const b = document.getElementById('btnTheme'); return {theme: document.documentElement.getAttribute('data-theme'), text: b.textContent.trim(), aria: b.getAttribute('aria-label'), pressed: b.getAttribute('aria-pressed'), stored: JSON.parse(localStorage.getItem('council_app_v1_state')).settings.dark}; }""")
            check("A6 테마 버튼 1탭 → 즉시 라이트 전환·저장(data-theme=light · settings.dark=false)",
                  a6["theme"] == "light" and a6["stored"] is False, a6)
            check("A7 라이트 상태 버튼 라벨: '🌙 다크' + aria-label에 '다크' + aria-pressed=false",
                  "🌙" in a6["text"] and "다크" in a6["text"] and a6["aria"] and "다크" in a6["aria"] and a6["pressed"] == "false", a6)
            # 직접 고른 라이트는 새로고침해도 유지
            page.reload(wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(300)
            a8 = read_state(page)
            check("A8 사용자가 직접 고른 라이트는 새로고침 후에도 유지(data-theme=light)",
                  a8["theme"] == "light" and a8["storedDark"] is False, a8)
            # 다시 1탭 → 다크 복귀·저장
            page.click("#btnTheme"); page.wait_for_timeout(300)
            a9 = page.evaluate("""() => ({theme: document.documentElement.getAttribute('data-theme'), stored: JSON.parse(localStorage.getItem('council_app_v1_state')).settings.dark, text: document.getElementById('btnTheme').textContent.trim()})""")
            check("A9 다시 1탭 → 다크 복귀·저장(data-theme=dark · settings.dark=true · '☀️ 라이트')",
                  a9["theme"] == "dark" and a9["stored"] is True and "☀️ 라이트" == a9["text"], a9)
            # 소스 하드코딩 0 (배포 파일)
            shipped = ["app.js", "index.html", "sw.js", "styles.css", "manifest.webmanifest"]
            bad = []
            import re
            for fn in shipped:
                t = (ROOT / fn).read_text(encoding="utf-8")
                if re.search(r"AIza[0-9A-Za-z_\-]{10,}", t) or "demo-council" in t or "firebaseapp.com" in t:
                    bad.append(fn)
            check("A10 배포 소스(app.js·index.html·sw.js 등)에 Firebase 키/프로젝트 ID 하드코딩 0 (100% BYO)",
                  not bad, bad)
            a11 = page.evaluate("""() => ({cfgIn: !!document.querySelector('[data-ent="collabConfigInput"]'), hasCfgRe: '#cfg='.length})""")
            app_txt = (ROOT / "app.js").read_text(encoding="utf-8")
            check("A11 app.js 에 #cfg= 인코딩·해시 처리·길이 제한(INVITE_CFG_MAX) 구현 존재",
                  "#cfg=" in app_txt and "INVITE_CFG_MAX" in app_txt and "history.replaceState" in app_txt)
        except Exception:
            check("A 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # =====================================================================
        # B. 원클릭 초대 링크 생성 (회장 기기 역할)
        # =====================================================================
        print("\n[B] 원클릭 초대 링크 생성 · base64url 왕복 · 안내 문구 · fallback")
        link = ""
        try:
            page.goto(base, wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(250)
            if page.locator("#btnOnboardDefault").count() > 0:
                page.click("#btnOnboardDefault"); page.wait_for_timeout(250)
            # 실제 firebaseConfig 대신 같은 7개 키의 가짜 테스트 config 주입
            page.evaluate("""(cfg) => {
              const c = Council.collab.state;
              Object.assign(c, {configured: true, config: cfg, orgId: 'demo-team', orgName: '데모 학생회',
                inviteCode: 'ABC123', status: 'need_login', uid: '', role: '', sim: '', joined: ''});
              Council.collab.setStatus('need_login', '로그인이 필요합니다');
            }""", CFG)
            page.wait_for_timeout(250)
            link = page.evaluate("Council.collab.inviteLink('demo-team')")
            u = urlparse(link)
            qs = parse_qs(u.query)
            frag = u.fragment
            payload = frag[4:] if frag.startswith("cfg=") else ""
            check("B1 초대 링크 형식 = https://…/?join=<orgId>&code=<inviteCode>#cfg=<base64url>",
                  link.startswith(APP_BASE + "?join=demo-team&code=ABC123#cfg=")
                  and qs.get("join") == ["demo-team"] and qs.get("code") == ["ABC123"]
                  and frag.startswith("cfg="), link[:160])
            import re
            check("B2 #cfg= 값은 URL 안전 base64url 문자만 사용(+, /, = 없음)",
                  bool(payload) and re.fullmatch(r"[A-Za-z0-9_\-]+", payload) is not None, payload[:80])
            try:
                decoded = b64url_decode(payload)
            except Exception as e:
                decoded = {"_error": str(e)}
            check("B3 base64url 디코드 JSON = 현재 기기 firebaseConfig 7개 키와 정확히 일치", decoded == CFG, decoded)
            check("B4 해시(#cfg=)에는 키 7개만·비밀값/기타 키 없음, apiKey·projectId 포함",
                  set(decoded.keys()) == set(CFG.keys()) and decoded.get("apiKey") == CFG["apiKey"]
                  and decoded.get("projectId") == "demo-council" and "secret" not in decoded)
            rt = page.evaluate("""(cfg) => {
              const enc = Council.collab.encodeInviteConfig(cfg);
              const dec = Council.collab.decodeInviteConfig(enc);
              const s = Council.collab.b64urlEncode('한글✓테스트 123');
              const back = Council.collab.b64urlDecode(s);
              const extra = Council.collab.encodeInviteConfig(Object.assign({secret: 'zzz', other: 1}, cfg));
              let errs = [];
              const bads = ['INVALID', '', '!!!@@@', Council.collab.b64urlEncode('{broken'), Council.collab.b64urlEncode(JSON.stringify({apiKey: 'k'}))];
              for (const b of bads) { try { Council.collab.decodeInviteConfig(b); errs.push('NOERR:' + b); } catch (e) { if (!/초대 링크|apiKey|projectId|건강|손상|형식|비어/.test(e.message)) errs.push('MSG:' + e.message); } }
              return {dec, utf8ok: back === '한글✓테스트 123', extra: Council.collab.decodeInviteConfig(extra), errs};
            }""", CFG)
            check("B5 앱 내 encode→decode 왕복 일치(UTF-8 한글 포함)",
                  rt["dec"] == CFG and rt["utf8ok"] is True, rt)
            check("B6 여분 키(secret 등)는 링크에 담지 않음(화이트리스트 7개 키)", "secret" not in rt["extra"] and len(rt["extra"]) == 7, rt["extra"])
            check("B7 손상/필수값 누락 cfg 5종 → 모두 예외·친절 메시지(크래시 없음)", rt["errs"] == [], rt["errs"])

            # UI: 카드 ③ 팀원 초대 · 안내 문구 · 복사 버튼
            page.evaluate("App.openCollab()"); page.wait_for_timeout(300)
            box = page.locator("#collabInviteLink").inner_text().strip()
            check("B8 ③ 팀원 초대 링크 표시 = 원클릭 초대 링크(#cfg= 포함)", box == link, box[:160])
            guide = page.locator("#collabInviteGuide").inner_text().strip()
            check("B9 ③ 안내 문구: '팀원은 링크만 누르면 자동 연결 → 이메일·비밀번호 입력 후 가입 → 회장 승인 후 사용합니다.'",
                  "링크만 누르면 자동 연결" in guide and "이메일·비밀번호 입력 후 가입" in guide and "회장 승인 후 사용" in guide
                  and page.locator("#collabInviteGuide b").inner_text().strip() == "링크만 누르면 자동 연결", guide)
            page.click("#btnCopyInvite"); page.wait_for_timeout(300)
            clip = page.evaluate("navigator.clipboard.readText()")
            check("B10 [📋 초대 링크 복사] 클립보드 = 링크 한 줄만(팀 ID·코드 줄 없음)", clip == link, clip[:200])
            toast = page.locator("#toast").inner_text()
            check("B11 복사 토스트: 원클릭 초대 링크 안내", "원클릭 초대 링크를 복사했습니다" in toast, toast)

            # fallback: config 없음 / 너무 길 때 / 코드 없음
            fb = page.evaluate("""() => {
              const c = Council.collab.state;
              const keep = {config: c.config, inviteCode: c.inviteCode};
              c.config = null;
              const noCfg = Council.collab.inviteLink('demo-team');
              c.config = keep.config; c.inviteCode = '';
              const noCode = Council.collab.inviteLink('demo-team');
              c.config = Object.assign({}, keep.config, {measurementId: 'X'.repeat(2000)});
              const tooLong = Council.collab.inviteLink('demo-team');
              c.config = keep.config; c.inviteCode = keep.inviteCode;
              const ok = Council.collab.inviteLink('demo-team');
              return {noCfg, noCode, tooLong, ok, max: Council.collab.INVITE_CFG_MAX};
            }""")
            check("B12 firebaseConfig 없을 때 fallback: ?join=<orgId>&code= ( #cfg= 없음 )",
                  fb["noCfg"] == APP_BASE + "?join=demo-team&code=ABC123", fb["noCfg"])
            check("B13 초대 코드 없을 때 형식: ?join=<orgId>#cfg= (구버전과 같은 쿼리 형태)",
                  fb["noCode"].startswith(APP_BASE + "?join=demo-team#cfg=") and "&code=" not in fb["noCode"], fb["noCode"][:120])
            check("B14 cfg 인코딩이 너무 길면(>1,500자) #cfg= 생략하고 ?join= 형태로 안전 fallback",
                  "#cfg=" not in fb["tooLong"] and fb["tooLong"].startswith(APP_BASE + "?join=demo-team") and fb["max"] == 1500,
                  (fb["tooLong"][:120], fb["max"]))
            check("B15 다시 정상 config 복구 시 #cfg= 포함 링크 복원", fb["ok"] == link)
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # =====================================================================
        # C. 새 깨끗한 컨텍스트로 초대 링크 접속
        # =====================================================================
        print("\n[C] 새 깨끗한 컨텍스트에서 초대 링크 접속 — 자동 적용·자동 연결·로그인 폼·다크 기본")
        ctx_c = new_ctx(browser, scheme="light")
        pc = ctx_c.new_page()
        attach(pc, "C:")
        try:
            invite_local = local_url(link)
            pc.goto(invite_local, wait_until="load")
            pc.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pc.wait_for_timeout(2500)
            c1 = pc.evaluate("""() => ({
              ready: window.__councilReady === true,
              theme: document.documentElement.getAttribute('data-theme'),
              dark: Council.state.settings.dark,
              onb: !!document.getElementById('onboarding') && document.getElementById('onboarding').offsetParent !== null,
              tab: (document.querySelector('#tabs button.on') || {}).dataset ? document.querySelector('#tabs button.on').dataset.tab : ''
            })""")
            check("C1 새 깨끗한 컨텍스트(OS 라이트)로 초대 링크 접속: 부팅·기본 테마 dark·온보딩 건너뛰고 ④ 설정 탭",
                  c1["ready"] and c1["theme"] == "dark" and c1["dark"] is True and c1["onb"] is False and c1["tab"] == "settings", c1)
            st = read_state(pc)
            check("C2 firebaseConfig 자동 적용·저장(상태 + localStorage 모두 7개 키 일치)",
                  st["configured"] is True and st["config"] == CFG and st["storedConfig"] == CFG, st)
            cfg_val = pc.locator("#collabConfigInput").input_value()
            try:
                cfg_in = json.loads(cfg_val)
            except Exception:
                cfg_in = {"_raw": cfg_val[:80]}
            check("C3 ① firebaseConfig 입력칸 자동 채움(JSON = 테스트 config)",
                  cfg_in == CFG, cfg_in)
            check("C4 팀 ID·초대 코드 자동 입력(상태 + 입력칸)",
                  st["orgId"] == "demo-team" and st["enteredInvite"] == "ABC123" and st["joinFromLink"] == "demo-team"
                  and pc.locator("#collabOrgIdInput").input_value() == "demo-team"
                  and pc.locator("#collabInviteInput").input_value() == "ABC123",
                  (st["orgId"], st["enteredInvite"], pc.locator("#collabOrgIdInput").input_value(), pc.locator("#collabInviteInput").input_value()))
            banner_txt = pc.locator("#inviteBanner").inner_text() if pc.locator("#inviteBanner").count() else ""
            check("C5 상단 초록 배너: “🎉 팀 초대 링크가 자동 적용됐어요! 이메일·비밀번호만 입력하고 [처음이면 계정 만들기]를 눌러 주세요.”",
                  pc.locator("#inviteBanner").is_visible() and "🎉 팀 초대 링크가 자동 적용됐어요!" in banner_txt
                  and "이메일·비밀번호만 입력하고 [처음이면 계정 만들기]를 눌러 주세요." in banner_txt
                  and "ok" in (pc.locator("#inviteBanner").get_attribute("class") or ""), banner_txt)
            c6 = pc.evaluate("""() => ({
              foldOpen: !!document.getElementById('foldCollab') && document.getElementById('foldCollab').open,
              foldTxt: (document.getElementById('foldCollab') || {}).innerText || '',
              email: !!document.getElementById('collabEmail') && document.getElementById('collabEmail').offsetParent !== null,
              pw: !!document.getElementById('collabPassword') && document.getElementById('collabPassword').offsetParent !== null,
              login: !!document.getElementById('btnCollabLogin') && document.getElementById('btnCollabLogin').offsetParent !== null,
              signup: !!document.getElementById('btnCollabSignUp') && document.getElementById('btnCollabSignUp').offsetParent !== null,
              google: !!document.getElementById('btnCollabGoogle') && document.getElementById('btnCollabGoogle').offsetParent !== null,
              guide: !!document.getElementById('collabGuide')
            })""")
            check("C6 ④ 설정 → 팀 공유 카드 자동 펼침 + '② 로그인 · 팀 합류' 섹션 표시",
                  c6["foldOpen"] and "② 로그인 · 팀 합류" in c6["foldTxt"] and c6["guide"] is False, c6)
            check("C7 ② 로그인 폼 바로 열림(이메일·비밀번호·[이메일로 로그인]·[처음이면 계정 만들기]·[Google로 로그인] 표시)",
                  c6["email"] and c6["pw"] and c6["login"] and c6["signup"] and c6["google"], c6)
            check("C8 주소창 #cfg= 정리(history.replaceState) — URL에 cfg=·join=·code= 없음",
                  "#cfg=" not in pc.url and "cfg=" not in pc.url and "join=" not in pc.url and "code=" not in pc.url, pc.url)
            c9 = pc.evaluate("""() => ({status: Council.collab.state.status, chip: document.getElementById('topSync').dataset.syncState, toast: document.getElementById('toast').textContent})""")
            check("C9 자동 연결 실행됨: 상태가 로컬 전용(local)이 아님(need_login/connecting) · 크래시 없음",
                  c9["status"] in ("need_login", "connecting") and c9["chip"] in ("need_login", "connecting"), c9)
            # 390 넘침 + 다크 스크린샷
            ov390 = pc.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("C10 390px · 배너+팀 공유 카드 펼침: 가로 넘침 0", ov390 <= 1, ov390)
            pc.wait_for_timeout(2600)  # 토스트 사라진 뒤
            pc.screenshot(path=str(SHOT), full_page=False)
            check("C11 스크린샷 pwa_council_v121_invite_390_dark.png 저장(다크·초록 배너·로그인 폼)",
                  SHOT.exists() and SHOT.stat().st_size > 12000, SHOT.stat().st_size if SHOT.exists() else 0)
            pc.set_viewport_size({"width": 1280, "height": 900}); pc.wait_for_timeout(300)
            ov1280 = pc.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("C12 1280px · 배너+팀 공유 카드: 가로 넘침 0", ov1280 <= 1, ov1280)
            pc.set_viewport_size({"width": 390, "height": 844}); pc.wait_for_timeout(200)

            # 새로고침(깨끗해진 주소) 후에도 설정 유지 + 로그인 폼 유지 + 배너는 재등장하지 않음
            pc.reload(wait_until="load")
            pc.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pc.wait_for_timeout(1800)
            pc.evaluate("App.openCollab()"); pc.wait_for_timeout(250)
            c13 = pc.evaluate("""() => ({
              configured: Council.collab.state.configured, config: Council.collab.state.config,
              orgId: Council.collab.state.orgId, enteredInvite: Council.collab.state.enteredInvite,
              email: !!document.getElementById('collabEmail') && document.getElementById('collabEmail').offsetParent !== null,
              banner: !!document.getElementById('inviteBanner'), theme: document.documentElement.getAttribute('data-theme')
            })""")
            check("C13 새로고침 후에도 firebaseConfig·팀 ID·초대 코드 유지 + 로그인 폼 표시(자동 재연결) · 테마 dark 유지",
                  c13["configured"] is True and c13["config"] == CFG and c13["orgId"] == "demo-team"
                  and c13["enteredInvite"] == "ABC123" and c13["email"] and c13["banner"] is False and c13["theme"] == "dark", c13)
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # =====================================================================
        # D. 손상된 #cfg 링크 → 크래시 0 · 친절 오류
        # =====================================================================
        print("\n[D] 손상된 초대 링크(#cfg=INVALID 등) → 크래시 0 · 친절 오류")
        ctx_d = new_ctx(browser)
        pd = ctx_d.new_page()
        attach(pd, "D:")
        try:
            pd.goto(base + "?join=demo-team&code=ABC123#cfg=INVALID", wait_until="load")
            pd.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pd.wait_for_timeout(500)
            d1 = pd.evaluate("""() => {
              const c = Council.collab.state;
              const b = document.getElementById('inviteBanner');
              return {ready: window.__councilReady === true, url: location.href,
                banner: b ? b.textContent : '', bannerVis: !!(b && b.offsetParent !== null),
                bannerCls: b ? b.className : '', kind: Council.collab.inviteNotice.kind,
                configured: c.configured, config: c.config, orgId: c.orgId, enteredInvite: c.enteredInvite,
                onb: !!document.getElementById('onboarding')};
            }""")
            check("D1 #cfg=INVALID: 크래시 0(__councilReady) · 자동 연결 안 함(configured=false·config=null)",
                  d1["ready"] is True and d1["configured"] is False and d1["config"] is None, d1)
            check("D2 친절 오류 배너 표시(보임·빨간 배너): '초대 링크의 Firebase 설정(#cfg)이 손상되어 읽을 수 없습니다' + '다시 눌러 주세요'",
                  d1["bannerVis"] is True and "초대 링크의 Firebase 설정(#cfg)이 손상되어" in d1["banner"]
                  and "다시" in d1["banner"] and "err" in d1["bannerCls"] and d1["kind"] == "error", d1)
            check("D3 손상 링크에서도 팀 ID·초대 코드는 채워 둠(수동 연결 가능)",
                  d1["orgId"] == "demo-team" and d1["enteredInvite"] == "ABC123", d1)
            check("D4 주소창 정리: #cfg= 제거됨(쿼리 ?join=&code= 유지)", "#cfg=" not in d1["url"] and "join=demo-team" in d1["url"], d1["url"])

            # 여러 손상 변형
            variants = [
                ("빈 값", base + "?join=demo-team#cfg=", "비어 있습니다"),
                ("기호", base + "?join=demo-team#cfg=!!!@@@", "형식이 올바르지"),
                ("깨진 JSON", base + "?join=demo-team#cfg=" + base64.urlsafe_b64encode(b"{broken").decode().rstrip("="), "손상"),
                ("apiKey만·projectId 없음", base + "?join=demo-team#cfg=" + b64url_encode({"apiKey": "AIzaSyONLYKEY-1234567890"}), "apiKey 또는 projectId"),
            ]
            okv = True
            detv = []
            for nm, u, kw in variants:
                pd.goto("about:blank")
                pd.goto(u, wait_until="load")
                pd.wait_for_function("() => window.__councilReady === true", timeout=8000)
                pd.wait_for_timeout(250)
                r = pd.evaluate("""() => ({ready: window.__councilReady === true, n: Council.collab.inviteNotice, cfg: Council.collab.state.configured, b: (document.getElementById('inviteBanner')||{}).textContent||''})""")
                good = r["ready"] and r["cfg"] is False and r["n"]["kind"] == "error" and kw in r["n"]["text"] and kw in r["b"]
                if not good:
                    okv = False
                    detv.append((nm, kw, r))
            check("D5 손상 변형 4종(빈 값·기호·깨진 JSON·projectId 누락) 모두 크래시 0 · 친절 오류", okv, detv)

            # join 없는 #cfg=만 있는 링크
            pd.goto("about:blank")
            pd.goto(base + "#cfg=" + b64url_encode(CFG), wait_until="load")
            pd.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pd.wait_for_timeout(250)
            d6 = pd.evaluate("""() => ({ready: window.__councilReady === true, n: Council.collab.inviteNotice, cfg: Council.collab.state.configured, url: location.href})""")
            check("D6 #cfg=만 있고 ?join= 없는 링크: 크래시 0 · '팀 ID(?join=)가 없어' 친절 오류 · 자동 연결 안 함 · #cfg= 제거",
                  d6["ready"] and d6["cfg"] is False and d6["n"]["kind"] == "error" and "팀 ID(?join=)" in d6["n"]["text"] and "#cfg=" not in d6["url"], d6)

            # 손상 링크 뒤에도 온보딩 계속 가능
            pd.goto("about:blank")
            pd.goto(base + "?join=demo-team&code=ABC123#cfg=INVALID", wait_until="load")
            pd.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pd.wait_for_timeout(300)
            pd.click("#btnOnboardDefault"); pd.wait_for_timeout(300)
            d7 = pd.evaluate("""() => ({ready: window.__councilReady === true, onboarded: Council.state.onboarded, tab: (document.querySelector('#tabs button.on')||{}).dataset ? document.querySelector('#tabs button.on').dataset.tab : '', onb: !!document.getElementById('onboarding'), bannerVis: !!document.getElementById('inviteBanner') && document.getElementById('inviteBanner').offsetParent !== null, viewLen: (document.getElementById('view')||{}).innerText.length || 0})""")
            check("D7 손상 링크 뒤에도 온보딩 계속 가능(기본 프리셋 시작 · 온보딩 닫힘 · 오류 배너 유지 · 화면 정상)",
                  d7["ready"] and d7["onboarded"] is True and d7["onb"] is False and d7["bannerVis"] is True
                  and d7["tab"] in ("events", "settings") and d7["viewLen"] > 50, d7)
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # =====================================================================
        # E. 이미 로그인된 상태에서 초대 링크 → 안전 처리
        # =====================================================================
        print("\n[E] 이미 로그인된 상태에서 초대 링크 → 계정 보호·안내")
        ctx_e = new_ctx(browser)
        pe = ctx_e.new_page()
        attach(pe, "E:")
        try:
            pe.goto(base, wait_until="load")
            pe.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pe.click("#btnOnboardDefault"); pe.wait_for_timeout(250)
            pe.evaluate("""(cfg) => {
              const c = Council.collab.state;
              Object.assign(c, {configured: true, config: cfg, uid: 'u-pres', email: 'pres@example.com', role: 'president',
                roleName: '회장', orgId: 'other-team', orgName: '다른 팀', inviteCode: 'ZZZ999', sim: ''});
              Council.collab.setStatus('online', '실시간 동기화 중');
            }""", CFG_OTHER)
            pe.wait_for_timeout(250)
            pe.goto(local_url(link), wait_until="load")
            pe.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pe.wait_for_timeout(500)
            e1 = pe.evaluate("""() => {
              const c = Council.collab.state; const b = document.getElementById('inviteBanner');
              return {ready: window.__councilReady === true, uid: c.uid, email: c.email, orgId: c.orgId, projectId: c.config && c.config.projectId,
                kind: Council.collab.inviteNotice.kind, banner: b ? b.textContent : '', bannerVis: !!(b && b.offsetParent !== null),
                foldOpen: !!document.getElementById('foldCollab') && document.getElementById('foldCollab').open,
                tab: (document.querySelector('#tabs button.on') || {}).dataset ? document.querySelector('#tabs button.on').dataset.tab : ''};
            }""")
            check("E1 이미 다른 팀에 로그인된 상태: 현재 계정·팀·설정을 덮어쓰지 않음(uid·orgId·projectId 유지)",
                  e1["ready"] and e1["uid"] == "u-pres" and e1["email"] == "pres@example.com"
                  and e1["orgId"] == "other-team" and e1["projectId"] == "other-team", e1)
            check("E2 이미 로그인 안내 배너: 계정·현재 팀·로그아웃 후 다시 열기 안내 + 카드 펼침",
                  e1["bannerVis"] and e1["kind"] == "warn" and "이미" in e1["banner"] and "pres@example.com" in e1["banner"]
                  and "로그아웃" in e1["banner"] and e1["foldOpen"] and e1["tab"] == "settings", e1)

            # 같은 팀에 이미 로그인
            pe.evaluate("""(cfg) => {
              const c = Council.collab.state;
              Object.assign(c, {configured: true, config: cfg, uid: 'u-pres2', email: 'member@example.com', role: 'president',
                roleName: '회장', orgId: 'demo-team', orgName: '데모 학생회', inviteCode: 'ABC123', sim: ''});
              Council.collab.setStatus('online', '실시간 동기화 중');
            }""", CFG)
            pe.wait_for_timeout(200)
            pe.goto("about:blank")
            pe.goto(local_url(link), wait_until="load")
            pe.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pe.wait_for_timeout(500)
            e3 = pe.evaluate("""() => {
              const c = Council.collab.state; const b = document.getElementById('inviteBanner');
              return {ready: window.__councilReady === true, uid: c.uid, email: c.email, orgId: c.orgId, projectId: c.config && c.config.projectId,
                kind: Council.collab.inviteNotice.kind, banner: b ? b.textContent : '', bannerVis: !!(b && b.offsetParent !== null), url: location.href};
            }""")
            check("E3 같은 팀에 이미 로그인: 계정 유지 + '이미 … 계정으로 이 팀에 로그인되어 있어요' 안내 + #cfg= 정리",
                  e3["ready"] and e3["uid"] == "u-pres2" and e3["orgId"] == "demo-team" and e3["projectId"] == "demo-council"
                  and e3["kind"] == "ok" and e3["bannerVis"] and "이미" in e3["banner"] and "로그인되어 있어요" in e3["banner"]
                  and "#cfg=" not in e3["url"], e3)
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # =====================================================================
        # F. 구버전 ?join=<orgId> 링크 하위 호환
        # =====================================================================
        print("\n[F] 구버전 ?join=<orgId>(+code) 링크 하위 호환")
        ctx_f = new_ctx(browser)
        pf = ctx_f.new_page()
        attach(pf, "F:")
        try:
            pf.goto(base, wait_until="load")
            pf.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pf.click("#btnOnboardDefault"); pf.wait_for_timeout(250)
            pf.goto(base + "?join=legacy-team&code=XYZ789", wait_until="load")
            pf.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pf.wait_for_timeout(400)
            f1 = pf.evaluate("""() => {
              const c = Council.collab.state; const b = document.getElementById('collabJoinBanner');
              return {ready: window.__councilReady === true, banner: b ? b.textContent : '', bannerVis: !!(b && b.offsetParent !== null),
                orgVal: (document.getElementById('collabOrgIdInput')||{}).value, invVal: (document.getElementById('collabInviteInput')||{}).value,
                join: c.joinFromLink, orgId: c.orgId, entered: c.enteredInvite, configured: c.configured,
                tab: (document.querySelector('#tabs button.on') || {}).dataset ? document.querySelector('#tabs button.on').dataset.tab : '',
                foldOpen: !!document.getElementById('foldCollab') && document.getElementById('foldCollab').open};
            }""")
            check("F1 ?join=legacy-team&code=XYZ789: 구버전 배너·팀 ID·초대 코드 프리필(상태)·설정 탭·카드 열림·자동 연결 안 함",
                  f1["ready"] and f1["bannerVis"] and "legacy-team" in f1["banner"] and f1["orgVal"] == "legacy-team"
                  and f1["join"] == "legacy-team" and f1["entered"] == "XYZ789"
                  and f1["configured"] is False and f1["tab"] == "settings" and f1["foldOpen"] is True, f1)
            check("F2 구버전 링크에서는 새 자동 배너(#inviteBanner) 없음",
                  pf.locator("#inviteBanner").count() == 0)
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # =====================================================================
        # H. 콘솔 · 페이지 오류
        # =====================================================================
        print("\n[H] 콘솔·페이지 오류")
        check("H1 콘솔 오류 0건(모든 컨텍스트 합계)", len(console_errors) == 0, console_errors[:6])
        check("H2 페이지 오류(uncaught) 0건(모든 컨텍스트 합계)", len(page_errors) == 0, page_errors[:6])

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
