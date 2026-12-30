#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.3.0 — Playwright 헤드리스 전수 검증 (verify_v124_role_invite.py)

검증 범위
  A. 부팅·버전(v1.3.0)·서비스워커 캐시·새 하단 탭바(원숫자 없음 · SVG 아이콘 4종 · 라벨 행사/할 일/감사/설정 · 탭바 버전 글씨 없음)
  B. 3단계 Firebase 가이드 기본 접힘(<details id="collabGuide"> open=false · summary 문구 · 규칙 복사 버튼은 항상 보임)
  C. ③ 팀원 초대 — 직위 선택 칩(총무부장/부회장/교수님/대의원/승인대기(기본) · admin 없음)
     · 로컬 전용 모드 안내 · 📋 [직위] 초대 링크 생성·복사 · invites/{code} 문서 필드 · 링크 형식(?join=&code=&role=#cfg=)
     · 활성 초대 목록 · 취소(비활성화) · 권한 없는 역할(편집자 미리보기)은 만들 수 없음
  D. 직위 지정 초대 링크로 새 컨텍스트 진입 → 🎉 [총무부장] 직위로 초대받으셨어요! 배너 · 가이드 기본 접힘 · 로그인 폼 · 390/1280 넘침 0 · 스크린샷
  E. 범용 커스텀 직위 — ① 새 직위(홍보부장) 추가 ② 총무부장 → 재무국장 이름 수정 ③ 회장 → 학생회장 이름 수정(권한·삭제 보호)
     · ③ 초대 칩·링크(role·rl)·배너 / ⑤ 팀원 역할 관리 드롭다운·배지 / 역할 미리보기 버튼에 즉시 반영
     · 커스텀 직위 삭제(연결된 팀원·초대 안내 2단계 확인) · 회장 직위 삭제 불가
  F. 자동 부여 로직 — inviteMemberPayload / validInviteDoc (유효 editor·viewer·pending · 비활성·admin·presetKey admin 차단)
  G. firebase/firestore.rules — invites 단건 get / list·쓰기 admin만 · role 등급(editor|viewer|pending)만 · admin 차단
     · members/{uid} create: invite.role == member.role · inviteCode 일치 · active == true · 중괄호 균형
  H. 콘솔·페이지 오류 0

실행:  work/pw work/my-council-app/verify_v124_role_invite.py
산출:  tool-results/pwa_council_v124_role_invite_results.json
       tool-results/pwa_council_v124_role_invite_390_dark.png
       tool-results/pwa_council_v124_setup_collapsed_390_dark.png
"""
import base64
import functools
import http.server
import json
import re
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
SHOT_ROLE = OUT / "pwa_council_v124_role_invite_390_dark.png"
SHOT_SETUP = OUT / "pwa_council_v124_setup_collapsed_390_dark.png"
RESULT_JSON = OUT / "pwa_council_v124_role_invite_results.json"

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


def b64url_decode(s: str):
    pad = "=" * ((4 - len(s) % 4) % 4)
    raw = base64.urlsafe_b64decode(s + pad)
    return json.loads(raw.decode("utf-8"))


CFG = {
    "apiKey": "AIzaSyTEST-fake-key-1234567890abcd",
    "authDomain": "demo-council.firebaseapp.com",
    "projectId": "demo-council",
    "storageBucket": "demo-council.appspot.com",
    "messagingSenderId": "123456789012",
    "appId": "1:123456789012:web:abcdef123456",
    "measurementId": "G-TEST12345",
}

FAKE_STORE_JS = """() => {
  window.__invites = {};
  window.__inviteCalls = [];
  Council.collab.setInviteStore({
    async save(orgId, code, data) { window.__inviteCalls.push(['save', orgId, code]); window.__invites[code] = Object.assign({}, data); return true; },
    async update(orgId, code, patch) { window.__inviteCalls.push(['update', orgId, code]); window.__invites[code] = Object.assign({}, window.__invites[code], patch); return true; },
    async load(orgId) { window.__inviteCalls.push(['load', orgId]); return Object.values(window.__invites || {}); }
  });
  return true;
}"""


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

    def boot(p, url=base):
        p.goto("about:blank")
        p.goto(url, wait_until="load")
        p.wait_for_function("() => window.__councilReady === true", timeout=8000)
        p.wait_for_timeout(250)

    def onboard_default(p):
        if p.locator("#btnOnboardDefault").count() > 0:
            p.click("#btnOnboardDefault"); p.wait_for_timeout(250)

    def enter_admin_state(p):
        """실제 Firebase 없이 '회장으로 연결된 상태'를 주입 (초대 저장소는 가짜 스토어)"""
        p.evaluate(FAKE_STORE_JS)
        p.evaluate("""(cfg) => {
          const c = Council.collab.state;
          Object.assign(c, {configured: true, config: cfg, orgId: 'demo-team', orgName: '데모 학생회', inviteCode: 'ABC123',
            status: 'online', statusMsg: '실시간 동기화 중', uid: 'u-pres', email: 'pres@example.com', displayName: '회장',
            role: 'president', roleName: '회장', roleLabel: '회장', presetKey: 'admin', sim: '', invites: [],
            members: [
              {uid: 'u-t', email: 'treasurer@example.com', role: 'editor', roleName: '총무부장', roleLabel: '총무부장', presetKey: 'editor'},
              {uid: 'u-d', email: 'delegate@example.com', role: 'viewer', roleName: '대의원', roleLabel: '대의원', presetKey: 'delegate'}
            ]});
        }""", CFG)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # =====================================================================
        # A. 부팅 · 버전 · 탭바
        # =====================================================================
        print("\n[A] 부팅 · 버전(v1.3.0) · 새 하단 탭바")
        ctx_a = new_ctx(browser)
        pa = ctx_a.new_page()
        attach(pa, "A:")
        try:
            boot(pa)
            check("A1 타이틀·#version v1.3.0·Council.version v1.3.0·푸터 버전 v1.3.0",
                  "학생회 자동화" in pa.title() and pa.locator("#version").inner_text().strip() == "v1.3.0"
                  and pa.evaluate("Council.version") == "v1.3.0" and pa.locator("#footerVersion").inner_text().strip() == "v1.3.0",
                  (pa.title(), pa.locator("#version").inner_text(), pa.locator("#footerVersion").inner_text()))
            sw_txt = (ROOT / "sw.js").read_text(encoding="utf-8")
            app_txt = (ROOT / "app.js").read_text(encoding="utf-8")
            check("A2 sw.js CACHE_NAME = my-council-app-v1.3.0 · app.js APP_VERSION v1.3.0",
                  'CACHE_NAME = "my-council-app-v1.3.0"' in sw_txt and "const APP_VERSION = 'v1.3.0'" in app_txt, sw_txt[:120])
            html_txt = (ROOT / "index.html").read_text(encoding="utf-8")
            check("A3 index.html 탭바: 원숫자(①②③④) 없음 · 탭바 안 .ver/#version 없음 · SVG tab-ico 4개 · 라벨 행사/할 일/감사/설정",
                  "①" not in html_txt and "②" not in html_txt and "③" not in html_txt and "④" not in html_txt
                  and html_txt.count('class="tab-ico"') == 4
                  and 'class="tab-label">행사<' in html_txt and 'class="tab-label">할 일<' in html_txt
                  and 'class="tab-label">감사<' in html_txt and 'class="tab-label">설정<' in html_txt)
            tab = pa.evaluate("""() => {
              const tabs = document.getElementById('tabs');
              const bs = [...tabs.querySelectorAll('button')];
              const act = tabs.querySelector('button.on');
              const cs = getComputedStyle(act);
              const ics = getComputedStyle(act.querySelector('svg'));
              return {n: bs.length, labels: bs.map(b => b.querySelector('.tab-label').textContent.trim()),
                aria: bs.map(b => b.getAttribute('aria-label')),
                svgs: bs.map(b => b.querySelectorAll('svg path, svg rect, svg circle').length),
                icons: bs.map(b => Math.round(b.querySelector('svg').getBoundingClientRect().width)),
                tabsVer: tabs.querySelectorAll('.ver, #version').length,
                onBg: cs.backgroundColor, onBr: parseFloat(cs.borderRadius), strokeW: parseFloat(ics.strokeWidth),
                afterContent: getComputedStyle(act, '::after').content,
                tabH: Math.round(tabs.getBoundingClientRect().height)};
            }""")
            check("A4 하단 탭 4개: 라벨 = 행사·할 일·감사·설정 (aria-label 동일) · 각 아이콘 22px · 활성 알약(bg 비투명·radius 14) · ::after 하단막대 없음 · 탭바 버전 0개",
                  tab["n"] == 4 and tab["labels"] == ["행사", "할 일", "감사", "설정"] and tab["aria"] == ["행사", "할 일", "감사", "설정"]
                  and all(x >= 2 for x in tab["svgs"]) and all(20 <= x <= 24 for x in tab["icons"])
                  and tab["tabsVer"] == 0 and "rgba(0, 0, 0, 0)" not in tab["onBg"] and tab["onBr"] >= 12
                  and tab["afterContent"] in ("none", "normal") and 1.8 <= tab["strokeW"] <= 2.0 and tab["tabH"] >= 60, tab)
        except Exception:
            check("A 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # B. 3단계 가이드 기본 접힘
        # =====================================================================
        print("\n[B] 3단계 Firebase 가이드 기본 접힘(<details>) · 규칙 복사 버튼은 항상 보임")
        ctx_b = new_ctx(browser)
        pb = ctx_b.new_page()
        attach(pb, "B:")
        try:
            boot(pb)
            onboard_default(pb)
            pb.evaluate("App.openCollab()"); pb.wait_for_timeout(300)
            b1 = pb.evaluate("""() => {
              const d = document.getElementById('collabGuide');
              const s = document.getElementById('collabGuideSummary');
              return {tag: d ? d.tagName : '', open: d ? d.open : null, openAttr: d ? d.hasAttribute('open') : null,
                summary: s ? s.textContent.trim() : '', steps: d ? d.querySelectorAll('.collab-step').length : 0,
                stepTextLen: d ? [...d.querySelectorAll('.collab-step')].map(el => el.innerText.trim().length) : null,
                copyFs: !!document.getElementById('btnCopyFirestoreRules') && document.getElementById('btnCopyFirestoreRules').offsetParent !== null,
                copySt: !!document.getElementById('btnCopyStorageRules') && document.getElementById('btnCopyStorageRules').offsetParent !== null};
            }""")
            check("B1 3단계 가이드 = <details id=\"collabGuide\"> · 기본 닫힘(open=false, open 속성 없음) · 단계 내용은 접혀서 안 보임(3단계 존재)",
                  b1["tag"] == "DETAILS" and b1["open"] is False and b1["openAttr"] is False and b1["steps"] == 3
                  and all(x == 0 for x in (b1["stepTextLen"] or [1])), b1)
            check("B2 <summary> 문구 = '▶ 새 팀을 처음 만드는 회장님만 펼쳐 보세요 (무료 Spark 요금제)'",
                  b1["summary"] == "▶ 새 팀을 처음 만드는 회장님만 펼쳐 보세요 (무료 Spark 요금제)", b1["summary"])
            check("B3 규칙 복사 버튼 2종(Firestore·Storage)은 접힘과 무관하게 항상 보임", b1["copyFs"] and b1["copySt"], b1)
            pb.locator("#collabGuide > summary").click(); pb.wait_for_timeout(250)
            b4 = pb.evaluate("""() => {
              const d = document.getElementById('collabGuide');
              const steps = [...d.querySelectorAll('.collab-step')].map(el => el.innerText);
              return {open: d.open, ok: steps.length === 3 && steps[0].includes('1단계') && steps[2].includes('firebaseConfig'), len: steps.join('').length};
            }""")
            check("B4 summary 클릭 → 펼쳐짐(open=true) · 1~3단계 내용 표시", b4["open"] is True and b4["ok"], b4)
            # 로컬 전용 모드에서는 ③ 직위 지정 초대 자리에 안내가 표시된다
            b5 = pb.evaluate("""() => {
              const n = document.getElementById('roleInviteNote');
              const btn = document.getElementById('btnCreateRoleInvite');
              const chips = document.querySelectorAll('#inviteRoleChips [data-invite-role]').length;
              return {note: n ? n.textContent : '', btn: !!btn, chips: chips};
            }""")
            check("B5 로컬 전용 모드 ③ 직위 지정 초대: 직위 칩 5개 + 안내 문구('로컬 전용 모드예요 … Firebase 연결 후 초대 링크를 만들 수 있어요')",
                  b5["btn"] and b5["chips"] == 5 and "로컬 전용 모드" in b5["note"] and "Firebase" in b5["note"], b5)
            pb.click("#btnCreateRoleInvite"); pb.wait_for_timeout(300)
            b6 = pb.evaluate("""() => ({toast: document.getElementById('toast').textContent,
              note: document.getElementById('roleInviteNote').textContent, noteCls: document.getElementById('roleInviteNote').className,
              items: document.querySelectorAll('#roleInviteList .invite-item').length})""")
            check("B6 로컬 전용에서 생성 클릭 → 만들지 않고 안내(토스트 + 경고 문구) · 초대 0건",
                  "로컬 전용" in b6["toast"] and "로컬 전용" in b6["note"] and "warn" in b6["noteCls"] and b6["items"] == 0, b6)
            pb.wait_for_timeout(2600)
            pb.click("#tabs button[data-tab='settings']"); pb.wait_for_timeout(300)
            pb.screenshot(path=str(SHOT_SETUP), full_page=False)
            check("B7 스크린샷 pwa_council_v124_setup_collapsed_390_dark.png 저장(접힌 3단계 가이드 + 새 탭바)",
                  SHOT_SETUP.exists() and SHOT_SETUP.stat().st_size > 12000, SHOT_SETUP.stat().st_size if SHOT_SETUP.exists() else 0)
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # C. ③ 팀원 초대 — 직위 선택 · 링크 생성 · 활성 목록 · 취소
        # =====================================================================
        print("\n[C] ③ 팀원 초대 — 직위 선택 칩 · [직위] 초대 링크 생성·복사 · invites 문서 · 활성 목록 · 취소(비활성화)")
        link_editor = ""
        link_vice = ""
        try:
            ctx_c = new_ctx(browser)
            pc = ctx_c.new_page()
            attach(pc, "C:")
            ctx_c.grant_permissions(["clipboard-read", "clipboard-write"])
            boot(pc)
            onboard_default(pc)
            enter_admin_state(pc)
            pc.evaluate("App.openCollab()"); pc.wait_for_timeout(400)

            c1 = pc.evaluate("""() => {
              const chips = [...document.querySelectorAll('#inviteRoleChips [data-invite-role]')];
              return {keys: chips.map(b => b.dataset.inviteRole), texts: chips.map(b => b.textContent.trim()),
                pressed: chips.filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.inviteRole),
                adminChip: !!document.querySelector('[data-invite-role="admin"]'),
                btn: document.getElementById('btnCreateRoleInvite').textContent.trim(),
                hint: document.getElementById('roleInviteSelHint').textContent.trim()};
            }""")
            check("C1 ③ 직위 선택 칩 = 총무부장·부회장·교수님·대의원·승인대기(기본) — 5개 · 회장(admin) 칩 없음 · 기본 선택 = 승인대기",
                  c1["keys"] == ["editor", "vice_president", "viewer", "delegate", "pending"] and c1["adminChip"] is False
                  and all(x in " ".join(c1["texts"]) for x in ["총무부장", "부회장", "교수님", "대의원", "승인대기(기본)"])
                  and c1["pressed"] == ["pending"] and c1["btn"] == "📋 [승인대기] 초대 링크 생성·복사", c1)

            pc.click('[data-invite-role="editor"]'); pc.wait_for_timeout(250)
            c2 = pc.evaluate("""() => ({btn: document.getElementById('btnCreateRoleInvite').textContent.trim(),
              pressed: [...document.querySelectorAll('#inviteRoleChips [data-invite-role]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.inviteRole),
              hint: document.getElementById('roleInviteSelHint').textContent.trim()})""")
            check("C2 총무부장 칩 클릭 → 버튼 '📋 [총무부장] 초대 링크 생성·복사' · 권한 힌트 '편집 가능·감사'",
                  c2["btn"] == "📋 [총무부장] 초대 링크 생성·복사" and c2["pressed"] == ["editor"]
                  and "편집 가능" in c2["hint"] and "감사" in c2["hint"], c2)

            pc.click("#btnCreateRoleInvite"); pc.wait_for_timeout(500)
            c3 = pc.evaluate("""async () => {
              const codes = Object.keys(window.__invites || {});
              const code = codes[0] || ''; const d = window.__invites[code] || {};
              return {codes, doc: d, clip: await navigator.clipboard.readText(), toast: document.getElementById('toast').textContent,
                items: [...document.querySelectorAll('#roleInviteList .invite-item')].map(el => ({code: el.dataset.inviteCode, text: el.innerText})),
                linkBox: (document.querySelector('[data-invite-link]') || {}).textContent || ''};
            }""")
            doc = c3["doc"] if isinstance(c3.get("doc"), dict) else {}
            check("C3 생성 클릭 → invites/{code} 문서 저장: role=editor·roleLabel=총무부장·presetKey=editor·canAudit=true·maskSensitive=false·active=true·createdBy·createdAt·code",
                  len(c3["codes"]) == 1 and re.fullmatch(r"[A-Z0-9]{6}", c3["codes"][0] or "") is not None
                  and doc.get("code") == c3["codes"][0] and doc.get("role") == "editor" and doc.get("roleLabel") == "총무부장"
                  and doc.get("presetKey") == "editor" and doc.get("canAudit") is True and doc.get("maskSensitive") is False
                  and doc.get("active") is True and doc.get("createdBy") and doc.get("createdAt"), c3)
            code1 = c3["codes"][0] if c3["codes"] else ""
            link_editor = c3["clip"]
            u = urlparse(link_editor)
            qs = parse_qs(u.query)
            frag = u.fragment
            payload = frag[4:] if frag.startswith("cfg=") else ""
            try:
                dec = b64url_decode(payload)
            except Exception as e:
                dec = {"_error": str(e)}
            check("C4 클립보드 링크 = https://…/?join=demo-team&code=<code>&role=editor#cfg=<base64url> · #cfg 디코드 = firebaseConfig 7키",
                  link_editor.startswith(APP_BASE + "?join=demo-team&code=" + code1 + "&role=editor#cfg=")
                  and qs.get("join") == ["demo-team"] and qs.get("code") == [code1] and qs.get("role") == ["editor"]
                  and "rl" not in qs and bool(payload) and re.fullmatch(r"[A-Za-z0-9_\-]+", payload) is not None and dec == CFG,
                  (link_editor[:160], dec))
            check("C5 생성 토스트: '[총무부장] 직위 초대 링크를 만들고 복사' · 활성 초대 목록 1건(총무부장 배지·코드·링크 칸) = 방금 링크",
                  "[총무부장]" in c3["toast"] and "복사" in c3["toast"] and len(c3["items"]) == 1
                  and c3["items"][0]["code"] == code1 and "총무부장" in c3["items"][0]["text"] and c3["linkBox"] == link_editor,
                  (c3["toast"], c3["items"], c3["linkBox"][:80]))

            # 부회장 초대 추가
            pc.click('[data-invite-role="vice_president"]'); pc.wait_for_timeout(200)
            pc.click("#btnCreateRoleInvite"); pc.wait_for_timeout(500)
            c6 = pc.evaluate("""async () => {
              const codes = Object.keys(window.__invites || {});
              const vice = Object.values(window.__invites).find(d => d.presetKey === 'vice_president') || {};
              return {n: codes.length, vice, clip: await navigator.clipboard.readText(),
                items: document.querySelectorAll('#roleInviteList .invite-item').length};
            }""")
            link_vice = c6["clip"]
            check("C6 부회장 초대 추가 → 문서 role=viewer(권한 등급)·presetKey=vice_president·roleLabel=부회장 · 목록 2건 · 링크 &role=vice_president",
                  c6["n"] == 2 and c6["vice"].get("role") == "viewer" and c6["vice"].get("presetKey") == "vice_president"
                  and c6["vice"].get("roleLabel") == "부회장" and c6["vice"].get("canAudit") is False and c6["items"] == 2
                  and "&role=vice_president#cfg=" in link_vice, c6)

            # 취소(비활성화)
            pc.click('[data-invite-cancel="' + code1 + '"]'); pc.wait_for_timeout(450)
            c7 = pc.evaluate("""(code) => ({active: window.__invites[code] ? window.__invites[code].active : null,
              cancelledAt: window.__invites[code] ? window.__invites[code].cancelledAt : '',
              items: document.querySelectorAll('#roleInviteList .invite-item').length,
              codes: [...document.querySelectorAll('#roleInviteList .invite-item')].map(el => el.dataset.inviteCode),
              toast: document.getElementById('toast').textContent})""", code1)
            check("C7 [취소(비활성화)] 클릭 → invites/{code}.active=false 저장 · 목록에서 제거(1건) · 토스트 안내",
                  c7["active"] is False and bool(c7["cancelledAt"]) and c7["items"] == 1 and code1 not in c7["codes"]
                  and "취소" in c7["toast"], c7)

            # 편집자(총무부장) 계정으로 로그인된 상태에서는 직위 초대를 만들 수 없다
            pc.evaluate("""() => {
              const c = Council.collab.state;
              Object.assign(c, {uid: 'u-t', email: 'treasurer@example.com', role: 'editor', roleName: '총무부장', roleLabel: '총무부장', presetKey: 'editor', sim: ''});
            }""")
            pc.wait_for_timeout(200)
            pc.evaluate("App.openCollab()"); pc.wait_for_timeout(300)
            c8 = pc.evaluate("""() => ({note: !!document.getElementById('roleInviteAdminNote'), box: !!document.getElementById('roleInviteBox'),
              btn: !!document.getElementById('btnCreateRoleInvite'), role: Council.collab.role, admin: Council.collab.perm('admin'),
              migrateNote: (document.getElementById('collabMigrateNote') || {}).textContent || ''})""")
            check("C8 편집자(총무부장) 계정: ③ 직위 지정 초대는 관리자만 가능 안내 · 생성 버튼 없음 · admin 권한 없음",
                  c8["note"] and c8["box"] is False and c8["btn"] is False and c8["role"] == "editor" and c8["admin"] is False, c8)
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])

        # =====================================================================
        # D. 직위 지정 초대 링크로 새 컨텍스트 진입
        # =====================================================================
        print("\n[D] 직위 지정 초대 링크 진입 — [총무부장] 배너 · 가이드 기본 접힘 · 로그인 폼 · 390/1280")
        try:
            ctx_d = new_ctx(browser)
            pd = ctx_d.new_page()
            attach(pd, "D:")
            pd.goto(local_url(link_editor), wait_until="load")
            pd.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pd.wait_for_timeout(900)
            d1 = pd.evaluate("""() => {
              const c = Council.collab.state; const b = document.getElementById('inviteBanner');
              const det = document.getElementById('collabGuide');
              return {ready: window.__councilReady === true, banner: b ? b.innerText : '', bannerVis: !!(b && b.offsetParent !== null),
                bannerCls: b ? b.className : '', kind: Council.collab.inviteNotice.kind,
                enteredInvite: c.enteredInvite, orgId: c.orgId, configured: c.configured,
                presetKey: c.invitePresetKey, roleLabel: c.inviteRoleLabel, config: c.config,
                guideEl: !!det, guideOpen: det ? det.open : null, guideSteps: det ? det.querySelectorAll('.collab-step').length : 0,
                email: !!document.getElementById('collabEmail') && document.getElementById('collabEmail').offsetParent !== null,
                signup: !!document.getElementById('btnCollabSignUp') && document.getElementById('btnCollabSignUp').offsetParent !== null,
                tab: (document.querySelector('#tabs button.on') || {}).dataset ? document.querySelector('#tabs button.on').dataset.tab : '',
                theme: document.documentElement.getAttribute('data-theme'),
                url: location.href,
                roleNote: (document.getElementById('collabInviteRoleNote') || {}).textContent || ''};
            }""")
            check("D1 배너 = '🎉 [총무부장] 직위로 초대받으셨어요! 이메일·비밀번호만 입력하면 바로 업무를 시작할 수 있어요.' (초록 ok 배너)",
                  d1["bannerVis"] and "ok" in d1["bannerCls"] and d1["kind"] == "ok"
                  and "[총무부장] 직위로 초대받으셨어요!" in d1["banner"]
                  and "이메일·비밀번호만 입력하면 바로 업무를 시작할 수 있어요." in d1["banner"], d1["banner"])
            check("D2 링크 자동 적용: firebaseConfig 7키·팀 ID demo-team·초대 코드·초대 직위 힌트(총무부장) 저장 · ④ 설정 탭 · 주소창 정리",
                  d1["configured"] is True and d1["config"] == CFG and d1["orgId"] == "demo-team"
                  and d1["enteredInvite"] == code1 and d1["presetKey"] == "editor" and d1["roleLabel"] == "총무부장"
                  and d1["tab"] == "settings" and "#cfg=" not in d1["url"] and "role=" not in d1["url"], {k: d1[k] for k in ("configured", "orgId", "enteredInvite", "presetKey", "roleLabel", "tab", "url")})
            check("D3 3단계 가이드 기본 접힘(자동 연결돼 configured=true → 가이드 미표시) · ② 로그인 폼 바로 열림(이메일·[처음이면 계정 만들기])",
                  d1["guideEl"] is False and d1["email"] and d1["signup"] and "총무부장" in d1["roleNote"], d1)
            ov390 = pd.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("D4 390px · 배너+팀 공유 카드 펼침: 가로 넘침 0", ov390 <= 1, ov390)
            pd.wait_for_timeout(2200)
            pd.screenshot(path=str(SHOT_ROLE), full_page=False)
            check("D5 스크린샷 pwa_council_v124_role_invite_390_dark.png 저장([총무부장] 배너 + 로그인 폼 + 새 탭바)",
                  SHOT_ROLE.exists() and SHOT_ROLE.stat().st_size > 12000, SHOT_ROLE.stat().st_size if SHOT_ROLE.exists() else 0)
            pd.set_viewport_size({"width": 1280, "height": 900}); pd.wait_for_timeout(300)
            check("D6 1280px: 가로 넘침 0", pd.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1)
            pd.set_viewport_size({"width": 390, "height": 844}); pd.wait_for_timeout(200)

            # URL 의 ?role= 조작(admin)은 화면 안내에도, 부여에도 쓰이지 않는다
            ctx_d2 = new_ctx(browser)
            pd2 = ctx_d2.new_page()
            attach(pd2, "D2:")
            hack = link_editor.replace("&role=editor", "&role=admin")
            pd2.goto(local_url(hack), wait_until="load")
            pd2.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pd2.wait_for_timeout(600)
            d7 = pd2.evaluate("""() => ({banner: (document.getElementById('inviteBanner') || {}).innerText || '',
              oracle: Council.collab.inviteHintLabel('admin', ''), adminLabel: Council.collab.adminLabel(),
              payloadOk: Council.collab.validInviteDoc({active: true, role: 'admin', presetKey: 'admin', roleLabel: '회장'})})""")
            check("D7 ?role=admin 조작 링크: 배너에 [회장]/관리자 자동 부여 안내 없음(inviteHintLabel('admin')='') · admin role 초대 문서는 무효(validInviteDoc=false)",
                  d7["oracle"] == "" and "회장" not in d7["banner"] and "관리자" not in d7["banner"] and d7["payloadOk"] is False, d7)
            ctx_d2.close()

            # 예전 v1.2.1 평범한 초대 링크(role 없음)는 기존 배너 그대로
            plain = pc.evaluate("Council.collab.inviteLink('demo-team', 'ABC123')")
            ctx_d3 = new_ctx(browser)
            pd3 = ctx_d3.new_page()
            attach(pd3, "D3:")
            pd3.goto(local_url(plain), wait_until="load")
            pd3.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pd3.wait_for_timeout(700)
            d8 = pd3.evaluate("() => (document.getElementById('inviteBanner') || {}).innerText || ''")
            check("D8 role 없는 기존 링크: 배너 = '🎉 팀 초대 링크가 자동 적용됐어요! …' (하위 호환)",
                  "팀 초대 링크가 자동 적용됐어요!" in d8 and "[총무부장]" not in d8, d8)
            ctx_d3.close()
            ctx_d.close()
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])

        # =====================================================================
        # E. 범용 커스텀 직위 — 추가 · 이름 수정 · 삭제 · 전체 연동
        # =====================================================================
        print("\n[E] 커스텀 직위 — 홍보부장 추가 · 총무부장→재무국장 · 회장→학생회장 · 초대/역할관리/미리보기 즉시 반영 · 삭제")
        try:
            ctx_e = new_ctx(browser)
            pe = ctx_e.new_page()
            attach(pe, "E:")
            ctx_e.grant_permissions(["clipboard-read", "clipboard-write"])
            boot(pe)
            onboard_default(pe)
            enter_admin_state(pe)
            pe.evaluate("App.openCollab()"); pe.wait_for_timeout(400)

            e0 = pe.evaluate("""() => ({
              rows: [...document.querySelectorAll('#rolePresetEditor .role-preset-row')].map(el => el.dataset.presetRow),
              adminDel: !!document.querySelector('[data-preset-del="admin"]'),
              adminPermDisabled: document.querySelector('[data-preset-perm="admin"]').disabled,
              adminAuditDisabled: document.querySelector('[data-preset-audit="admin"]').disabled,
              adminLabelDisabled: document.querySelector('[data-preset-label="admin"]').disabled,
              addBox: !!document.getElementById('rolePresetAdd'),
              addPermOpts: [...document.getElementById('newRolePresetPerm').options].map(o => o.textContent)
            })""")
            check("E1 직위 관리 편집기: 기본 6개 행 · 회장(admin)은 삭제 버튼 없음·권한 토글 잠김·이름 칸은 수정 가능 · 새 직위 추가 양식(편집 가능/열람·의견/열람·의견·감사/열람·의견·자동 마스킹)",
                  e0["rows"] == ["admin", "editor", "vice_president", "viewer", "delegate", "pending"]
                  and e0["adminDel"] is False and e0["adminPermDisabled"] and e0["adminAuditDisabled"] and e0["adminLabelDisabled"] is False
                  and e0["addBox"] and e0["addPermOpts"] == ["편집 가능", "열람·의견", "열람·의견·감사", "열람·의견·자동 마스킹"], e0)

            # ① 새 직위 추가: 홍보부장 (열람·의견·감사)
            pe.fill("#newRolePresetLabel", "홍보부장")
            pe.select_option("#newRolePresetPerm", "viewer_audit")
            pe.click("#btnAddRolePreset"); pe.wait_for_timeout(400)
            e2 = pe.evaluate("""() => {
              const p = Council.collab.rolePresets.find(x => x.label === '홍보부장');
              const chips = [...document.querySelectorAll('#inviteRoleChips [data-invite-role]')].map(b => b.dataset.inviteRole);
              const chipTxt = [...document.querySelectorAll('#inviteRoleChips [data-invite-role]')].map(b => b.textContent.trim());
              const simTxt = [...document.querySelectorAll('#simRoleRow [data-sim-role]')].map(b => b.textContent.trim());
              const sel = document.querySelector('[data-member-role="u-d"]');
              const optTxt = sel ? [...sel.options].map(o => o.textContent) : [];
              const optVal = sel ? [...sel.options].map(o => o.value) : [];
              return {p, keys: Council.collab.rolePresets.map(x => x.key), chips, chipTxt, simTxt, optTxt, optVal,
                saved: JSON.parse(localStorage.getItem('council_app_v1_state')).settings.rolePresets.map(x => x.label),
                toast: document.getElementById('toast').textContent};
            }""")
            p_new = e2["p"] or {}
            check("E2 '+ 새 직위 추가' 홍보부장(열람·의견·감사) → permissionRole=viewer·canAudit=true·maskSensitive=false·builtin=false · pending 앞에 삽입",
                  p_new.get("label") == "홍보부장" and p_new.get("permissionRole") == "viewer" and p_new.get("canAudit") is True
                  and p_new.get("maskSensitive") is False and p_new.get("builtin") is False
                  and e2["keys"] == ["admin", "editor", "vice_president", "viewer", "delegate", p_new.get("key"), "pending"]
                  and "홍보부장" in " ".join(e2["saved"]), e2)
            ck = p_new.get("key")

            check("E3 추가한 직위가 즉시 반영 — ③ 초대 칩 · 역할 미리보기 버튼 · ⑤ 팀원 역할 관리 드롭다운(선택값 = 프리셋 key)",
                  any("홍보부장" in t for t in e2["chipTxt"]) and any("홍보부장" in t for t in e2["simTxt"])
                  and any("홍보부장" in t for t in e2["optTxt"]) and ck in e2["optVal"],
                  {"chips": e2["chipTxt"], "sim": e2["simTxt"], "opts": e2["optTxt"]})

            # ② 기존 직위 이름 수정: 총무부장 → 재무국장
            pe.fill('[data-preset-label="editor"]', "재무국장")
            pe.click('[data-preset-save="editor"]'); pe.wait_for_timeout(400)
            # ②-b 회장 → 학생회장 (이름만 수정 · 권한 고정)
            pe.fill('[data-preset-label="admin"]', "학생회장")
            pe.click('[data-preset-save="admin"]'); pe.wait_for_timeout(400)
            e4 = pe.evaluate("""() => {
              const ed = Council.collab.presetByKey('editor'); const ad = Council.collab.presetByKey('admin');
              const chipTxt = [...document.querySelectorAll('#inviteRoleChips [data-invite-role]')].map(b => b.textContent.trim());
              const simTxt = [...document.querySelectorAll('#simRoleRow [data-sim-role]')].map(b => b.textContent.trim());
              const optTxt = [...document.querySelectorAll('[data-member-role="u-t"] option')].map(o => o.textContent);
              const optVal = [...document.querySelectorAll('[data-member-role="u-t"] option')].map(o => o.value);
              const rowTxt = document.querySelector('[data-member-uid="u-t"]').innerText;
              return {ed, ad, chipTxt, simTxt, optTxt, optVal, rowTxt, adminLabel: Council.collab.adminLabel(),
                adminMeta: Council.collab.roleMeta('admin'), guideSummary: document.getElementById('collabGuideSummary') ? document.getElementById('collabGuideSummary').textContent : '',
                adminPerm: (() => { App.collabSimulate('admin'); const r = {view: Council.collab.perm('view'), admin: Council.collab.perm('admin'), del: Council.collab.perm('delete'), edit: Council.collab.perm('edit')}; App.collabSimulate(''); return r; })()};
            }""")
            check("E4 총무부장 → 재무국장 이름 수정: 프리셋 label=재무국장 · 권한 그대로(editor·감사) · 초대 칩·미리보기 버튼·⑤ 드롭다운(값 editor)에 '재무국장' 반영 · 회원 행 배지 '재무국장'",
                  (e4["ed"] or {}).get("label") == "재무국장" and e4["ed"].get("permissionRole") == "editor" and e4["ed"].get("canAudit") is True
                  and any("재무국장" in t for t in e4["chipTxt"]) and not any("총무부장" in t for t in e4["chipTxt"])
                  and any("재무국장" in t for t in e4["simTxt"]) and any("재무국장" in t for t in e4["optTxt"])
                  and "editor" in e4["optVal"] and "재무국장" in e4["rowTxt"], e4)
            check("E5 회장 → 학생회장 이름 수정: adminLabel()='학생회장' · 권한은 그대로 모든 권한(admin/편집/삭제) · 미리보기 버튼·회원 드롭다운에 '학생회장' 반영 · 삭제 버튼 없음",
                  e4["adminLabel"] == "학생회장" and (e4["ad"] or {}).get("label") == "학생회장"
                  and all(e4["adminPerm"][k] for k in ("view", "admin", "del", "edit"))
                  and any("학생회장" in t for t in e4["simTxt"]) and any("학생회장" in t for t in e4["optTxt"])
                  and pe.locator('[data-preset-del="admin"]').count() == 0
                  and (e4["adminMeta"] or {}).get("label") == "학생회장", e4)

            # 수정한 이름으로 초대 링크 만들기: 재무국장(editor) + 홍보부장(커스텀)
            pe.click('[data-invite-role="editor"]'); pe.wait_for_timeout(200)
            pe.click("#btnCreateRoleInvite"); pe.wait_for_timeout(450)
            e6 = pe.evaluate("""async () => {
              const clip = await navigator.clipboard.readText();
              const doc = Object.values(window.__invites).find(d => d.roleLabel === '재무국장') || {};
              const u = new URL(clip); const q = u.searchParams;
              return {clip, doc, code: q.get('code'), role: q.get('role'), rl: q.get('rl'), hasCfg: u.hash.startsWith('#cfg=')};
            }""")
            check("E6 이름 수정 직위 초대: 문서 roleLabel=재무국장·role=editor·presetKey=editor · 링크 &role=editor&rl=재무국장#cfg=…",
                  e6["doc"].get("roleLabel") == "재무국장" and e6["doc"].get("role") == "editor" and e6["doc"].get("presetKey") == "editor"
                  and e6["role"] == "editor" and e6["rl"] == "재무국장" and e6["hasCfg"] == True, e6)
            link_renamed = e6["clip"]

            pe.click('[data-invite-role="' + ck + '"]'); pe.wait_for_timeout(200)
            pe.click("#btnCreateRoleInvite"); pe.wait_for_timeout(450)
            e7 = pe.evaluate("""async (ck) => {
              const clip = await navigator.clipboard.readText();
              const doc = Object.values(window.__invites).find(d => d.presetKey === ck) || {};
              const u = new URL(clip); const q = u.searchParams;
              return {clip, doc, role: q.get('role'), rl: q.get('rl'), hasCfg: u.hash.startsWith('#cfg=')};
            }""", ck)
            check("E7 커스텀 직위(홍보부장) 초대: 문서 role=viewer(권한 등급)·presetKey=<커스텀 key>·roleLabel=홍보부장·canAudit=true · 링크 &role=<key>&rl=홍보부장#cfg=…",
                  e7["doc"].get("role") == "viewer" and e7["doc"].get("presetKey") == ck and e7["doc"].get("roleLabel") == "홍보부장"
                  and e7["doc"].get("canAudit") is True and e7["role"] == ck and e7["rl"] == "홍보부장" and e7["hasCfg"] is True, e7)
            link_custom = e7["clip"]

            # 새 컨텍스트에서 두 링크 배너 확인
            ctx_e2 = new_ctx(browser)
            pe2 = ctx_e2.new_page()
            attach(pe2, "E2:")
            pe2.goto(local_url(link_renamed), wait_until="load")
            pe2.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pe2.wait_for_timeout(700)
            r1 = pe2.evaluate("() => (document.getElementById('inviteBanner') || {}).innerText || ''")
            check("E8 이름 바꾼 직위 링크 배너: '[재무국장] 직위로 초대받으셨어요!'", "[재무국장] 직위로 초대받으셨어요!" in r1, r1)
            pe2.goto("about:blank")
            pe2.goto(local_url(link_custom), wait_until="load")
            pe2.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pe2.wait_for_timeout(700)
            r2 = pe2.evaluate("() => (document.getElementById('inviteBanner') || {}).innerText || ''")
            check("E9 커스텀 직위 링크 배너: '[홍보부장] 직위로 초대받으셨어요!' (새 기기 기본 프리셋에 없어도 &rl 힌트로 표시)", "[홍보부장] 직위로 초대받으셨어요!" in r2, r2)
            ctx_e2.close()

            # 커스텀 직위로 팀원이 들어왔을 때(초대 부여 payload) — memberRoleMeta·권한
            e10 = pe.evaluate("""(ck) => {
              const inv = {active: true, role: 'viewer', presetKey: ck, roleLabel: '홍보부장', canAudit: true, maskSensitive: false};
              const payload = Council.collab.inviteMemberPayload(inv, 'ZZZ999', {email: 'pr@example.com', displayName: '홍보'});
              const c = Council.collab.state;
              c.members.push(Object.assign({uid: 'u-h'}, payload));
              return {payload, valid: Council.collab.validInviteDoc(inv)};
            }""", ck)
            p10 = e10["payload"] or {}
            check("E10 커스텀 직위 자동 부여 payload: role=viewer·presetKey=커스텀 key·roleLabel=홍보부장·canAudit=true·maskSensitive=false·status=active·joinedVia=invite·inviteCode=ZZZ999",
                  p10.get("role") == "viewer" and p10.get("presetKey") == ck and p10.get("roleLabel") == "홍보부장"
                  and p10.get("canAudit") is True and p10.get("maskSensitive") is False and p10.get("status") == "active"
                  and p10.get("joinedVia") == "invite" and p10.get("inviteCode") == "ZZZ999" and e10["valid"] is True, e10)

            # 취소: 활성 초대 많은 상태에서 홍보부장 삭제 → 2단계 확인 안내 후 삭제
            pe.evaluate("App.collabSimulate('' )")
            pe.wait_for_timeout(200)
            # members 의 u-h 가 이 화면에서도 '홍보부장' 직위로 인식되는지(드롭다운 선택값 = 커스텀 key)
            pe.evaluate("App.go('settings')"); pe.wait_for_timeout(200)
            pe.evaluate("App.openCollab()"); pe.wait_for_timeout(300)
            e11 = pe.evaluate("""(ck) => {
              const row = document.querySelector('[data-member-uid="u-h"]');
              const sel = document.querySelector('[data-member-role="u-h"]');
              return {row: row ? row.innerText : '', sel: sel ? sel.value : ''};
            }""", ck)
            check("E11 ⑤ 팀원 역할 관리: 커스텀 직위로 들어온 팀원 행 배지 '홍보부장' · 드롭다운 선택값 = 커스텀 key",
                  "홍보부장" in e11["row"] and e11["sel"] == ck, e11)

            pe.click('[data-preset-del="' + ck + '"]'); pe.wait_for_timeout(300)
            e12 = pe.evaluate("""(ck) => {
              const btn = document.querySelector('[data-preset-del="' + ck + '"]');
              const msg = document.querySelector('[data-preset-msg="' + ck + '"]');
              return {still: !!Council.collab.presetByKey(ck), confirm: btn ? btn.dataset.confirm : '', btnTxt: btn ? btn.textContent : '',
                msg: msg ? msg.textContent : '', msgWarn: msg ? msg.classList.contains('warn') : false};
            }""", ck)
            check("E12 연결된 팀원·초대가 있는 직위 삭제 클릭 → 바로 지우지 않고 안내(팀원 N명·활성 초대 M건) + [삭제 확인] 2단계",
                  e12["still"] is True and e12["confirm"] == "1" and e12["btnTxt"] == "삭제 확인"
                  and "팀원" in e12["msg"] and "초대" in e12["msg"] and e12["msgWarn"], e12)
            pe.click('[data-preset-del="' + ck + '"]'); pe.wait_for_timeout(400)
            e13 = pe.evaluate("""(ck) => ({
              gone: !Council.collab.presetByKey(ck),
              keys: Council.collab.rolePresets.map(x => x.key),
              chipTxt: [...document.querySelectorAll('#inviteRoleChips [data-invite-role]')].map(b => b.textContent.trim()),
              simTxt: [...document.querySelectorAll('#simRoleRow [data-sim-role]')].map(b => b.textContent.trim()),
              invites: Object.values(window.__invites).filter(d => d.presetKey === ck).map(d => d.active),
              toast: document.getElementById('toast').textContent,
              fallbackPerm: (() => { App.collabSimulate('viewer'); const r = {view: Council.collab.perm('view'), edit: Council.collab.perm('edit')}; App.collabSimulate(''); return r; })()
            })""", ck)
            check("E13 [삭제 확인] → 프리셋 삭제 · 초대 칩·미리보기에서 제거 · 이 직위의 활성 초대는 서버에서도 비활성화(active=false) · 토스트",
                  e13["gone"] and ck not in e13["keys"] and not any("홍보부장" in t for t in e13["chipTxt"])
                  and not any("홍보부장" in t for t in e13["simTxt"]) and all(a is False for a in e13["invites"])
                  and "삭제" in e13["toast"], e13)

            # 회장 직위 삭제 불가 (API 직접 호출도 차단)
            pe.evaluate("App.deleteRolePreset('admin')"); pe.wait_for_timeout(250)
            e14 = pe.evaluate("() => ({admin: !!Council.collab.presetByKey('admin'), toast: document.getElementById('toast').textContent})")
            check("E14 회장(admin) 직위는 삭제 불가 (API 직접 호출도 차단) · 학생회장 이름 유지",
                  e14["admin"] is True and (pe.evaluate("Council.collab.presetByKey('admin').label") == "학생회장"), e14)
            ctx_e.close()
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])

        # =====================================================================
        # F. 자동 부여 로직 (순수 함수) — 유효/무효 초대
        # =====================================================================
        print("\n[F] 자동 부여 로직 — validInviteDoc · inviteMemberPayload (권한 상승 차단)")
        try:
            ctx_f = new_ctx(browser)
            pf = ctx_f.new_page()
            attach(pf, "F:")
            boot(pf)
            f1 = pf.evaluate("""() => {
              const V = Council.collab.validInviteDoc, P = Council.collab.inviteMemberPayload;
              const base = {active: true, role: 'editor', presetKey: 'editor', roleLabel: '총무부장', canAudit: true, maskSensitive: false};
              const cases = {
                editor: V(base), viewer: V(Object.assign({}, base, {role: 'viewer', presetKey: 'viewer', roleLabel: '교수님', canAudit: false, maskSensitive: true})),
                pending: V(Object.assign({}, base, {role: 'pending', presetKey: 'pending', roleLabel: '승인대기'})),
                inactive: V(Object.assign({}, base, {active: false})),
                activeMissing: V(Object.assign({}, base, {active: undefined})),
                roleAdmin: V(Object.assign({}, base, {role: 'admin'})),
                presetAdmin: V(Object.assign({}, base, {presetKey: 'admin'})),
                presetPresident: V(Object.assign({}, base, {presetKey: 'president'})),
                roleBad: V(Object.assign({}, base, {role: 'owner'})),
                nullDoc: V(null)
              };
              const p1 = P(base, 'AB12CD', {email: 'a@b.c', displayName: '홍길동'});
              const p2 = P(Object.assign({}, base, {role: 'pending', presetKey: 'pending', roleLabel: '승인대기'}), 'AB12CD', {email: 'a@b.c'});
              return {cases, p1, p2};
            }""")
            expect = {"editor": True, "viewer": True, "pending": True, "inactive": False, "activeMissing": False,
                      "roleAdmin": False, "presetAdmin": False, "presetPresident": False, "roleBad": False, "nullDoc": False}
            check("F1 validInviteDoc: 활성 editor/viewer/pending 만 유효 · 비활성·active 없음·role=admin·presetKey=admin/president·알 수 없는 role·null 모두 무효",
                  f1["cases"] == expect, f1["cases"])
            p1 = f1["p1"]
            check("F2 inviteMemberPayload(editor): role=editor·presetKey=editor·roleLabel=총무부장·canAudit=true·maskSensitive=false·status=active·inviteCode·joinedVia=invite·email/displayName",
                  p1["role"] == "editor" and p1["presetKey"] == "editor" and p1["roleLabel"] == "총무부장" and p1["roleName"] == "총무부장"
                  and p1["canAudit"] is True and p1["maskSensitive"] is False and p1["status"] == "active"
                  and p1["inviteCode"] == "AB12CD" and p1["joinedVia"] == "invite" and p1["email"] == "a@b.c" and p1["displayName"] == "홍길동", p1)
            p2 = f1["p2"]
            check("F3 inviteMemberPayload(pending): role=pending·status=pending (승인 대기 화면 유지)",
                  p2["role"] == "pending" and p2["status"] == "pending", p2)
            ctx_f.close()
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # G. firebase/firestore.rules 점검
        # =====================================================================
        print("\n[G] firebase/firestore.rules — invites 단건 get·admin 전용 목록/쓰기 · role 등급 · invite.role 일치 강제")
        try:
            rules_file = (ROOT / "firebase" / "firestore.rules").read_text(encoding="utf-8")
            ctx_g = new_ctx(browser)
            pg = ctx_g.new_page()
            attach(pg, "G:")
            boot(pg)
            rules_app = pg.evaluate("Council.collab.rulesText.firestore")
            ctx_g.close()
            check("G1 firebase/firestore.rules 파일 == 앱 내장 규칙 텍스트(rulesText.firestore)",
                  rules_file.strip() == rules_app.strip() and len(rules_file) > 8000, (len(rules_file), len(rules_app)))
            check("G2 문법 형태: rules_version '2' · service cloud.firestore · 중괄호/괄호 균형 · match /invites/{code} · match /members/{uid}",
                  rules_file.lstrip().startswith("rules_version = '2';") and "service cloud.firestore" in rules_file
                  and rules_file.count("{") == rules_file.count("}") and rules_file.count("(") == rules_file.count(")")
                  and "match /invites/{code}" in rules_file and "match /members/{uid}" in rules_file)
            inv_block = rules_file[rules_file.index("match /invites/{code}"): rules_file.index("match /members/{uid}")]
            check("G3 invites 규칙: 단건 get = 로그인 사용자(signedIn) · list = isAdmin · create/update/delete = isAdmin만",
                  "allow get: if signedIn();" in inv_block and "allow list: if isAdmin(orgId);" in inv_block
                  and "allow create: if isAdmin(orgId)" in inv_block and "allow update: if isAdmin(orgId)" in inv_block
                  and "allow delete: if isAdmin(orgId);" in inv_block)
            check("G4 invites 문서 검증: role 은 editor|viewer|pending 만 · role != 'admin' · presetKey != 'admin'/'president' · roleLabel 문자열 1~30자 · code == 문서 ID · active == true",
                  "request.resource.data.role in ['editor', 'viewer', 'pending']" in inv_block
                  and "request.resource.data.role != 'admin'" in inv_block
                  and "request.resource.data.presetKey != 'admin'" in inv_block and "request.resource.data.presetKey != 'president'" in inv_block
                  and "request.resource.data.roleLabel is string" in inv_block and "roleLabel.size() <= 30" in inv_block
                  and "request.resource.data.code == code" in inv_block and "request.resource.data.active == true" in inv_block)
            mem_block = rules_file[rules_file.index("match /members/{uid}"): rules_file.index("match /rulepack/{docId}")]
            check("G5 members/{uid} create 에 직위 초대 즉시 부여 조건: validInvite(exists·active==true·role!=admin) · inviteCode 형식 · role 일치 · presetKey·roleLabel·canAudit·maskSensitive 일치",
                  "function validInvite(orgId, code)" in mem_block
                  and "exists(/databases/$(database)/documents/organizations/$(orgId)/invites/$(code))" in mem_block
                  and ".data.active == true" in mem_block and ".data.role != 'admin'" in mem_block
                  and "request.resource.data.role != 'admin'" in mem_block
                  and "request.resource.data.inviteCode.matches('^[A-Z0-9]{4,12}$')" in mem_block
                  and "validInvite(orgId, request.resource.data.inviteCode)" in mem_block
                  and "request.resource.data.role == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.role" in mem_block
                  and "request.resource.data.presetKey == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.presetKey" in mem_block
                  and "request.resource.data.roleLabel == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.roleLabel" in mem_block
                  and "request.resource.data.canAudit == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.canAudit" in mem_block
                  and "request.resource.data.maskSensitive == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.maskSensitive" in mem_block)
            check("G6 기존 조건 유지: 설립자 president/admin · 일반 초대 코드 pending 생성 · 역할 변경/삭제는 isAdmin · canRead/canEdit/isAdmin/canAudit 함수 존재",
                  "get(/databases/$(database)/documents/organizations/$(orgId)).data.createdBy == request.auth.uid" in mem_block
                  and "request.resource.data.role == 'pending' &&" in mem_block
                  and "allow update: if isAdmin(orgId);" in mem_block and "allow delete: if isAdmin(orgId) && uid != request.auth.uid;" in mem_block
                  and all(x in rules_file for x in ["function canRead(orgId)", "function canEdit(orgId)", "function isAdmin(orgId)", "function canAudit(orgId)", "function canonRole(r)"]))
            check("G7 권한 상승 차단: members 의 allow update 는 isAdmin 만(본인이 스스로 역할을 바꿔 저장 불가) · 초대 문서 수정으로 role/권한 변경 불가(update 도 inviteValid 검증)",
                  "allow update: if isAdmin(orgId);" in mem_block and "allow update: if isAdmin(orgId) && inviteValid();" in inv_block)
        except Exception:
            check("G 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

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
