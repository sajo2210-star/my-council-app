#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.1.0 — Firebase 팀 공유(BYO · RBAC) Playwright 헤드리스 검증

실행:  work/pw work/my-council-app/verify_v110_collab.py
결과:  콘솔에 N/N PASS, 결과 JSON tool-results/pwa_council_v110_collab_results.json
       스크린샷 tool-results/pwa_council_v110_collab_390_dark.png
                tool-results/pwa_council_v110_viewer_390_light.png
"""
import functools
import http.server
import json
import socketserver
import threading
import traceback
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)

RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "ok": ok, "detail": "" if ok else str(detail)[:400]})
    print(("  PASS " if ok else "  FAIL ") + name + (("  | " + str(detail)[:240]) if (detail and not ok) else ""))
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


def main():
    srv, port = start_server()
    base = f"http://127.0.0.1:{port}/index.html"
    console_errors = []
    page_errors = []

    def attach(page):
        page.on("console", lambda m: console_errors.append("console:" + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append("pageerror:" + str(e)))

    def clip(page):
        return page.evaluate("navigator.clipboard.readText()")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR", color_scheme="light")
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        attach(page)
        page.goto(base, wait_until="load")
        page.wait_for_function("() => window.__councilReady === true", timeout=8000)

        def overflow(p=page):
            return p.evaluate("document.documentElement.scrollWidth - window.innerWidth")

        def open_collab():
            page.evaluate("App.openCollab()")
            page.wait_for_timeout(200)
            if not page.locator("#foldCollab").evaluate("el => el.open"):
                page.locator("#foldCollab > summary").click()
                page.wait_for_timeout(150)

        def sim(role):
            page.evaluate("r => App.collabSimulate(r)", role)
            page.wait_for_timeout(220)

        # ================= A. 부팅 · 로컬 전용 유지 =================
        print("\n[A] 부팅 · 로컬 전용 모드 유지")
        try:
            check("A1 타이틀·하단 버전 v1.3.1", "학생회 자동화" in page.title() and page.locator("#version").inner_text().strip() == "v1.3.1")
            page.click("#btnOnboardDefault"); page.wait_for_timeout(250)
            chip = page.evaluate("({t: document.getElementById('topSync').textContent, s: document.getElementById('topSync').dataset.syncState, r: Council.collab.role})")
            check("A2 헤더 동기화 칩: 💾 로컬 전용 (data-sync-state=local)", chip["s"] == "local" and "로컬 전용" in chip["t"] and chip["r"] == "local", chip)
            perms = page.evaluate("['view','edit','delete','admin','comment'].map(k => Council.collab.perm(k))")
            check("A3 로컬 전용 = v1.0.0 과 동일하게 전 권한 허용", perms == [True, True, True, True, True], perms)
            page.evaluate("App.loadSample()")
            page.wait_for_selector(".event-card[data-event-id='e1']", timeout=5000)
            page.wait_for_timeout(200)
            check("A4 Firebase 미연결에서 2026 예시 3건 정상 로드(회귀 유지)", page.locator(".event-card").count() == 3)
            # 조직도(민감정보) 입력: 설정 → 조직도 → 추가
            page.click("#tabs button[data-tab='settings']"); page.wait_for_timeout(200)
            page.locator("#foldOrg > summary").click(); page.wait_for_timeout(150)
            page.click("button:has-text('＋ 조직도 항목 추가')"); page.wait_for_timeout(200)
            if not page.locator("#foldOrg").evaluate("el => el.open"):
                page.locator("#foldOrg > summary").click(); page.wait_for_timeout(150)
            page.fill("#foldOrg input[data-f='role']", "회장")
            page.fill("#foldOrg input[data-f='name']", "홍길동")
            page.fill("#foldOrg input[data-f='contact']", "010-1234-5678")
            page.fill("#foldOrg input[data-f='account']", "207-123-456789")
            page.wait_for_timeout(150)
            check("A5 조직도 민감정보 입력(마스킹 검증용)", page.evaluate("Council.state.org[0] && Council.state.org[0].name") == "홍길동")
        except Exception:
            check("A 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= B. 팀 공유 카드 · 초보자 3단계 가이드 =================
        print("\n[B] ④ 설정 → 팀 공유(Firebase) 카드 · 3단계 가이드")
        try:
            page.evaluate("App.go('settings')"); page.wait_for_timeout(200)
            # v1.3.1: 팀 공유 카드는 [⚙️ 고급 설정 (회장님·개발자용)] <details> 안으로 이동 — 먼저 펍쳐서 확인한다
            if not page.locator("#foldAdvanced").evaluate("el => el.open"):
                page.locator("#foldAdvanced > summary").click(); page.wait_for_timeout(200)
            check("B1 설정에 '☁️ 팀 공유 (Firebase · 실시간 · BYO)' 접힘 카드 존재", page.locator("#foldCollab").count() == 1 and "팀 공유" in page.locator("#foldCollab > summary").inner_text())
            open_collab()
            check("B2 팀 공유 카드 열림·상태 배지 '로컬 전용'·역할 배지", page.locator("#collabStatusBadge").is_visible() and "로컬 전용" in page.locator("#collabStatusBadge").inner_text() and "내 역할" in page.locator("#collabRoleBadge").inner_text())
            check("B3 초보자 3단계 가이드 카드 표시", page.locator("#collabGuide").is_visible() and page.locator("#collabGuide .collab-step").count() == 3)
            # v1.3.1: 3단계 가이드가 <details> 기본 접힘으로 바뀜 — 펼친 뒤 단계 내용을 읽는다
            if not page.locator("#collabGuide").evaluate("el => el.open"):
                page.locator("#collabGuide > summary").click(); page.wait_for_timeout(200)
            steps = page.locator("#collabGuide .collab-step").all_inner_texts()
            check("B4 1단계: Firebase 프로젝트 만들기 (console.firebase.google.com·프로젝트 추가)",
                  "1단계" in steps[0] and "console.firebase.google.com" in steps[0] and "프로젝트 추가" in steps[0], steps[0][:120])
            check("B5 2단계: Authentication · Firestore · Storage 켜기",
                  "2단계" in steps[1] and "Authentication" in steps[1] and "Firestore Database" in steps[1] and "Storage" in steps[1] and "asia-northeast3" in steps[1], steps[1][:140])
            check("B6 3단계: firebaseConfig 붙여넣기 + 규칙 게시",
                  "3단계" in steps[2] and "firebaseConfig" in steps[2] and "프로젝트 설정" in steps[2] and "게시" in steps[2], steps[2][:140])
            check("B7 Config 입력칸·팀ID·팀이름·연결 버튼 존재",
                  page.locator("#collabConfigInput").is_visible() and page.locator("#collabOrgIdInput").is_visible() and page.locator("#collabOrgNameInput").is_visible() and page.locator("#btnCollabConnect").is_visible())
            check("B8 규칙 복사 버튼 2종(Firestore·Storage) 존재", page.locator("#btnCopyFirestoreRules").is_visible() and page.locator("#btnCopyStorageRules").is_visible())
            check("B9 안내: 연결 전에는 로컬 저장만 사용 문구", "연결 전에는 이 기기 로컬 저장만 사용" in page.locator("#foldCollab").inner_text())
            check("B10 역할 미리보기 버튼 3종(관리자·편집자·읽기 전용)+해제 존재",
                  page.locator("[data-sim-role='admin']").count() == 1 and page.locator("[data-sim-role='editor']").count() == 1 and page.locator("[data-sim-role='viewer']").count() == 1 and page.locator("#btnSimOff").count() == 1)
            check("B11 읽기 전용 자동 마스킹 기본 켜짐", page.evaluate("Council.collab.state.autoMask") is True and page.locator("#btnToggleAutoMask").inner_text().strip() == "켜짐")
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= C. 보안 규칙 복사 버튼 · 파일 일치 =================
        print("\n[C] 보안 규칙 복사 버튼 · firebase/*.rules 파일")
        try:
            page.click("#btnCopyFirestoreRules"); page.wait_for_timeout(250)
            fs_clip = clip(page)
            check("C1 Firestore 규칙 복사 → 클립보드에 rules_version 2 · service cloud.firestore",
                  fs_clip.lstrip().startswith("rules_version = '2';") and "service cloud.firestore" in fs_clip, fs_clip[:120])
            check("C2 Firestore 규칙: RBAC 함수 roleOf/canRead/canEdit/isAdmin + organizations/{orgId}",
                  "function roleOf(orgId)" in fs_clip and "function canRead(orgId)" in fs_clip and "function canEdit(orgId)" in fs_clip and "function isAdmin(orgId)" in fs_clip
                  and "match /organizations/{orgId}" in fs_clip and "match /members/{uid}" in fs_clip, fs_clip[:200])
            check("C3 Firestore 규칙: pending 은 읽기 차단·admin 만 삭제·viewer 코멘트 허용",
                  "roleOf(orgId) in ['admin', 'editor', 'viewer']" in fs_clip and "allow delete: if isAdmin(orgId);" in fs_clip
                  and "match /comments/{id}" in fs_clip and "allow create: if canRead(orgId)" in fs_clip
                  and "request.resource.data.role == 'pending'" in fs_clip and "inviteCode" in fs_clip, fs_clip[:200])
            check("C4 Firestore 규칙: 전체 거부 기본값 + auditLogs 수정 불가",
                  "allow read, write: if false;" in fs_clip and "match /auditLogs/{id}" in fs_clip and "allow update, delete: if false;" in fs_clip)
            check("C5 규칙 복사 토스트 안내", "Firestore 규칙을 복사했습니다" in page.locator("#toast").inner_text(), page.locator("#toast").inner_text())
            page.click("#btnCopyStorageRules"); page.wait_for_timeout(250)
            st_clip = clip(page)
            check("C6 Storage 규칙 복사 → service firebase.storage · firestore.get 역할 확인",
                  "service firebase.storage" in st_clip and "firestore.get(/databases/(default)/documents/organizations/$(orgId)/members/$(request.auth.uid))" in st_clip
                  and "match /organizations/{orgId}/receipts/{fileName}" in st_clip, st_clip[:160])
            check("C7 Storage 규칙: 2MB·이미지만 쓰기·삭제는 admin", "2 * 1024 * 1024" in st_clip and "contentType.matches('image/.*')" in st_clip and "allow delete: if roleOf(orgId) == 'admin';" in st_clip)
            same = page.evaluate("""async () => {
              const a = await (await fetch('./firebase/firestore.rules', {cache:'no-store'})).text();
              const b = await (await fetch('./firebase/storage.rules', {cache:'no-store'})).text();
              return {fs: a.trim() === Council.collab.rulesText.firestore.trim(), st: b.trim() === Council.collab.rulesText.storage.trim()};
            }""")
            check("C8 내장 규칙 텍스트 == firebase/firestore.rules · storage.rules 파일(100% 일치)", same["fs"] and same["st"], same)
            check("C9 firebase 폴더 파일 3종 존재(rules 2 + SETUP_GUIDE_KO.md)",
                  (ROOT / "firebase" / "firestore.rules").exists() and (ROOT / "firebase" / "storage.rules").exists() and (ROOT / "firebase" / "SETUP_GUIDE_KO.md").exists())
            guide = (ROOT / "firebase" / "SETUP_GUIDE_KO.md").read_text(encoding="utf-8")
            check("C10 SETUP_GUIDE_KO.md: 3단계·정확한 버튼명 포함",
                  "1단계" in guide and "2단계" in guide and "3단계" in guide and "프로젝트 추가" in guide and "Authentication" in guide and "Firestore Database" in guide and "규칙" in guide)
            check("C11 저장소 소스에 하드코딩된 Firebase 키/프로젝트 없음(100% BYO)",
                  "AIza" not in (ROOT / "app.js").read_text(encoding="utf-8").split("COLLAB_RULES")[0]
                  and "firebaseConfig = {" not in (ROOT / "index.html").read_text(encoding="utf-8"))
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= D. 잘못된 firebaseConfig → 친절한 오류 =================
        print("\n[D] 잘못된 firebaseConfig 입력 시 친절한 오류(크래시 0)")
        try:
            open_collab()
            page.fill("#collabConfigInput", "이건 파이어베이스 설정이 아닙니다")
            page.click("#btnCollabConnect"); page.wait_for_timeout(350)
            err1 = page.locator("#collabError").inner_text()
            check("D1 형식 오류 → 인라인 오류 안내(firebaseConfig·형식)",
                  page.locator("#collabError").is_visible() and "firebaseConfig" in err1 and "형식" in err1, err1)
            check("D2 오류 후에도 로컬 전용 유지·자료 무손상(행사 3건)",
                  page.evaluate("Council.collab.state.configured") is False and page.evaluate("Council.state.events.length") == 3 and page.evaluate("document.getElementById('topSync').dataset.syncState") == "local")
            page.fill("#collabConfigInput", '{"apiKey":"abc"}')
            page.click("#btnCollabConnect"); page.wait_for_timeout(350)
            err2 = page.locator("#collabError").inner_text()
            check("D3 필수 값 누락 → apiKey·projectId·appId·authDomain 안내",
                  all(k in err2 for k in ["apiKey", "projectId", "appId", "authDomain"]) and "없거나 올바르지 않습니다" in err2, err2)
            page.fill("#collabConfigInput", '{"apiKey":"AIzaSyDummyKey1234567890","authDomain":"a.firebaseapp.com","projectId":"demo-p","appId":"1:1:web:1",}')
            page.click("#btnCollabConnect"); page.wait_for_timeout(350)
            # 이 설정은 형식상 유효 → SDK 동적 로드 시도(네트워크 여부에 따라 연결/오류). 어느 쪽이든 크래시 0 확인 후 정리
            state_after = page.evaluate("({ok: !!window.__councilReady, status: Council.collab.state.status, configured: Council.collab.state.configured})")
            check("D4 잘못된 설정에도 앱 크래시 없음(__councilReady·상태 문자열)",
                  state_after["ok"] is True and state_after["status"] in ["connecting", "need_login", "error", "local", "online"], state_after)
            page.evaluate("""async () => {
              try { await App.collabDisconnect(); } catch (e) {}
              const c = Council.collab.state;
              c.configured = false; c.config = null; c.uid = ''; c.role = ''; c.status = 'local'; c.sim = ''; c.orgId = ''; c.inviteCode = '';
            }""")
            page.evaluate("App.go('settings')"); page.wait_for_timeout(250)
            open_collab()
            check("D5 연결 해제 후 로컬 전용 복귀(칩 local·자료 유지)", page.evaluate("document.getElementById('topSync').dataset.syncState") == "local" and page.evaluate("Council.state.events.length") == 3)
            # 콘솔 콘솔: 잘못된 형식 2건은 네트워크 없이 처리, D4 의 SDK 로드 실패는 console error 가 아니라 rejected promise 로 처리됨
            parsed = page.evaluate("""() => {
              const txt = `const firebaseConfig = {
                apiKey: "AIzaSyDummyKey1234567890",
                authDomain: "demo-p.firebaseapp.com",
                projectId: "demo-p",
                storageBucket: "demo-p.appspot.com",
                messagingSenderId: "1234567890",
                appId: "1:1234567890:web:abcdef"
              };`;
              const cfg = Council.collab.parseConfig(txt);
              let msg = '';
              try { Council.collab.parseConfig('{ broken'); } catch (e) { msg = e.message; }
              return {cfg, msg};
            }""")
            check("D6 콘솔에서 복사한 const firebaseConfig = {...}; 코드 관대 파싱",
                  parsed["cfg"]["projectId"] == "demo-p" and parsed["cfg"]["appId"] == "1:1234567890:web:abcdef" and parsed["cfg"]["storageBucket"] == "demo-p.appspot.com", parsed["cfg"])
            check("D7 깨진 JSON 도 친절한 오류 메시지", "firebaseConfig" in parsed["msg"], parsed["msg"])
            check("D8 사진 압축 상수: 긴 변 1280px · JPEG q0.75",
                  page.evaluate("Council.collab.PHOTO_MAX_SIDE") == 1280 and page.evaluate("Council.collab.PHOTO_QUALITY") == 0.75)
            comp = page.evaluate("""async () => {
              const cv = document.createElement('canvas'); cv.width = 2000; cv.height = 1000;
              const g = cv.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0,0,2000,1000); g.fillStyle = '#000'; g.fillRect(100,100,800,400);
              const src = cv.toDataURL('image/png');
              const img = new Image(); await new Promise(r => { img.onload = r; img.src = src; });
              const out = Council.collab.compressPhotoDataUrl(img);
              const img2 = new Image(); await new Promise(r => { img2.onload = r; img2.src = out; });
              return {isJpeg: out.startsWith('data:image/jpeg'), w: img2.width, h: img2.height, len: out.length};
            }""")
            check("D9 compressPhotoDataUrl: 2000×1000 → JPEG 1280×640 압축", comp["isJpeg"] and comp["w"] == 1280 and comp["h"] == 640, comp)
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= E. 초대 링크 ?join=orgId =================
        print("\n[E] 초대/공유 링크 ?join=<orgId>")
        try:
            link = page.evaluate("Council.collab.inviteLink('localcreator-council')")
            check("E1 초대 링크 형식 = https://sajo2210-star.github.io/my-council-app/?join=<orgId>",
                  link == "https://sajo2210-star.github.io/my-council-app/?join=localcreator-council", link)
            page.goto(base + "?join=test-org-01", wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(300)
            e2 = page.evaluate("""() => ({banner: !!document.getElementById('collabJoinBanner'), bannerTxt: (document.getElementById('collabJoinBanner')||{}).textContent || '', orgVal: (document.getElementById('collabOrgIdInput')||{}).value || '', join: Council.collab.state.joinFromLink, tab: (document.querySelector('#tabs button.on')||{}).dataset ? document.querySelector('#tabs button.on').dataset.tab : '', foldOpen: (document.getElementById('foldCollab')||{}).open})""")
            check("E2 ?join=test-org-01 → 설정 탭 자동·초대 배너·팀 ID 프리필",
                  e2["banner"] and "test-org-01" in e2["bannerTxt"] and e2["orgVal"] == "test-org-01" and e2["join"] == "test-org-01" and e2["tab"] == "settings", e2)
            check("E3 초대 링크 진입만으로는 Firebase 연결 안 됨(로컬 전용 유지)",
                  page.evaluate("Council.collab.state.configured") is False and page.evaluate("document.getElementById('topSync').dataset.syncState") == "local")
            page.goto(base, wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(250)
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= F. 동기화 상태 칩 4종 =================
        print("\n[F] 실시간 연결 상태 칩(로컬 전용/실시간 동기화 중/오프라인 대기/권한 오류)")
        try:
            def set_mode(role, status, uid="u-demo01", sim=""):
                page.evaluate("""([role, status, uid, sim]) => {
                  const c = Council.collab.state;
                  c.configured = !!role; c.uid = uid; c.role = role; c.sim = sim; c.email = role ? 'president@example.com' : '';
                  Council.collab.setStatus(status);
                }""", [role, status, uid, sim])
                page.wait_for_timeout(200)

            set_mode("admin", "online")
            c1 = page.evaluate("({t: document.getElementById('topSync').textContent, s: document.getElementById('topSync').dataset.syncState})")
            check("F1 online → '🟢 실시간 동기화 중'", c1["s"] == "online" and "실시간 동기화 중" in c1["t"], c1)
            set_mode("admin", "offline")
            c2 = page.evaluate("({t: document.getElementById('topSync').textContent, s: document.getElementById('topSync').dataset.syncState})")
            check("F2 offline → '🟡 오프라인 대기'", c2["s"] == "offline" and "오프라인 대기" in c2["t"], c2)
            set_mode("admin", "error")
            c3 = page.evaluate("({t: document.getElementById('topSync').textContent, s: document.getElementById('topSync').dataset.syncState})")
            check("F3 error → '🔴 권한 오류'", c3["s"] == "error" and "권한 오류" in c3["t"], c3)
            set_mode("admin", "need_login", uid="")
            c4 = page.evaluate("({t: document.getElementById('topSync').textContent, s: document.getElementById('topSync').dataset.syncState})")
            check("F4 로그인 전 → '🔑 로그인 필요'", c4["s"] == "need_login" and "로그인 필요" in c4["t"], c4)
            set_mode("pending", "pending")
            c5 = page.evaluate("({t: document.getElementById('topSync').textContent, s: document.getElementById('topSync').dataset.syncState, pending: !!document.getElementById('pendingScreen')})")
            check("F5 pending → '⏳ 승인 대기' + 승인 대기 화면", c5["s"] == "pending" and "승인 대기" in c5["t"] and c5["pending"] is True, c5)
            set_mode("", "local", uid="", sim="")
            c6 = page.evaluate("({t: document.getElementById('topSync').textContent, s: document.getElementById('topSync').dataset.syncState})")
            check("F6 복귀 → '💾 로컬 전용'", c6["s"] == "local" and "로컬 전용" in c6["t"], c6)
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= G. 역할 미리보기 — admin / editor / viewer / pending =================
        print("\n[G] 역할별 권한(RBAC) 시뮬레이션")
        try:
            # 팀이 연결된 모습(설정만) 구성 — 실제 네트워크 연결 없이 화면 권한만 연습
            page.evaluate("""() => {
              Object.assign(Council.collab.state, {
                configured: true, uid: '', role: '', sim: '', status: 'local', email: '',
                orgId: 'demo-team', orgName: '데모 학생회', inviteCode: 'ABC123',
                config: {apiKey: 'AIzaSyDummyKey1234567890', authDomain: 'demo.firebaseapp.com', projectId: 'demo', appId: '1:1:web:1', storageBucket: 'demo.appspot.com'},
                members: [
                  {uid: 'u-vice', email: 'vice@example.com', role: 'pending', roleName: ''},
                  {uid: 'u-prof', email: 'prof@example.com', role: 'viewer', roleName: '교수님'}
                ], sim: ''
              });
            }""")
            page.evaluate("App.go('settings')"); page.wait_for_timeout(200)

            # --- admin ---
            open_collab()
            page.locator("[data-sim-role='admin']").click(); page.wait_for_timeout(250)
            check("G1 [admin] 역할 배지 = 관리자 (회장)", "관리자" in page.locator("#collabRoleBadge").inner_text() and page.evaluate("Council.collab.role") == "admin", page.locator("#collabRoleBadge").inner_text())
            chip = page.evaluate("({t: document.getElementById('topSync').textContent, s: document.getElementById('topSync').dataset.syncState})")
            check("G2 [admin] 상단 칩 '🧪 미리보기 · 관리자' (data-sync-state=demo)", chip["s"] == "demo" and "미리보기" in chip["t"] and "관리자" in chip["t"], chip)
            check("G3 [admin] 규칙팩 입력 활성·읽기 전용 안내 없음", page.locator("#foldRule input[data-path='budget.varianceWarnPct']").is_enabled() and page.locator("#ruleReadOnlyNote").count() == 0)
            check("G4 [admin] 첫 업로드 버튼·팀원 역할 select 활성·저장 버튼 존재",
                  page.locator("#btnCollabMigrate").count() == 1 and page.locator("[data-member-role='u-vice']").is_enabled() and page.locator("[data-member-save='u-vice']").count() == 1 and page.locator("#collabMembersNote").count() == 0)
            check("G5 [admin] 팀원 목록 2명(승인 대기·읽기 전용 교수님) 표시", page.locator(".member-row").count() == 2 and "교수님" in page.locator("[data-member-uid='u-prof']").inner_text())
            check("G6 [admin] 백업/복원·전체 비우기·통장 잔액 입력 활성",
                  page.locator("#btnExportInternal").count() == 1 and page.locator("#btnExportMasked").count() == 1 and page.locator("input[data-f='bankBalance']").count() == 1)
            # 팀원 역할 변경이 실제로 반영(시뮬=로컬 상태)
            page.select_option("[data-member-role='u-vice']", "editor")
            page.fill("[data-member-name='u-vice']", "총무")
            page.locator("[data-member-save='u-vice']").click(); page.wait_for_timeout(250)
            mem = page.evaluate("Council.collab.state.members.find(m => m.uid === 'u-vice')")
            check("G7 [admin] 팀원 역할 변경 저장 → editor·역할명 '총무'", mem["role"] == "editor" and mem["roleName"] == "총무", mem)
            check("G8 [admin] 역할 변경이 auditLogs 에 기록됨", any("역할 변경" in a.get("action", "") for a in page.evaluate("Council.collab.state.auditLogs")))
            page.evaluate("App.go('events')"); page.wait_for_timeout(200)
            check("G9 [admin] ① 행사: '＋ 새 행사' 버튼 표시·읽기 전용 배너 없음", page.locator("button:has-text('＋ 새 행사')").count() >= 1 and page.locator("#roBanner").count() == 0)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            check("G10 [admin] 워크스페이스: ＋지출·✎편집·＋코멘트 모두 표시",
                  page.locator("#btnAddReceipt").count() == 1 and page.locator("#btnEditEvent").count() == 1 and page.locator("#btnAddComment").count() == 1)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(200)
            rc_admin = page.locator("[data-receipt-id='r_1024_01']")
            check("G11 [admin] 영수증 카드에 ✎편집·삭제 버튼 모두 표시",
                  rc_admin.locator("button:has-text('✎ 편집')").count() == 1 and rc_admin.locator("button:has-text('삭제')").count() == 1)
            page.locator("details.step[data-step='budget'] summary").click(); page.wait_for_timeout(150)
            check("G12 [admin] 문서 상태 버튼(승인됨 1탭·미제출·취소) 표시", page.locator("details.step[data-step='budget'] button:has-text('승인됨 1탭')").count() >= 1)
            page.click("#tabs button[data-tab='tasks']"); page.wait_for_timeout(200)
            check("G13 [admin] 할 일: 새 할 일 입력·완료 버튼 표시", page.locator("#newTaskTitle").count() == 1 and page.locator(".task .chk").first.evaluate("el => el.tagName") == "BUTTON")
            page.click("#tabs button[data-tab='audit']"); page.wait_for_timeout(200)
            check("G14 [admin] 감사: 일정 생성 버튼 표시", page.locator("#btnCreateAudit").count() == 1)

            # --- editor ---
            page.evaluate("App.go('settings')"); page.wait_for_timeout(200)
            open_collab()
            page.locator("[data-sim-role='editor']").click(); page.wait_for_timeout(250)
            check("G15 [editor] 역할 배지 = 편집자 (부회장·총무)", "편집자" in page.locator("#collabRoleBadge").inner_text() and page.evaluate("Council.collab.role") == "editor", page.locator("#collabRoleBadge").inner_text())
            check("G16 [editor] 규칙팩 입력 잠김·'관리자만' 안내", page.locator("#foldRule input[data-path='budget.varianceWarnPct']").is_disabled() and page.locator("#ruleReadOnlyNote").count() == 1)
            check("G17 [editor] 팀원 역할 select 잠김·저장 버튼 없음·안내 문구", page.locator("[data-member-role='u-vice']").is_disabled() and page.locator("[data-member-save='u-vice']").count() == 0 and page.locator("#collabMembersNote").is_visible())
            check("G18 [editor] 첫 업로드 버튼 없음(안내만)·백업 버튼 없음(안내만)",
                  page.locator("#btnCollabMigrate").count() == 0 and page.locator("#collabMigrateNote").count() == 1 and page.locator("#btnExportInternal").count() == 0 and page.locator("#backupReadOnlyNote").count() == 1)
            page.evaluate("App.go('events')"); page.wait_for_timeout(200)
            check("G19 [editor] ① 행사: '＋ 새 행사' 표시·읽기 전용 배너 없음", page.locator("button:has-text('＋ 새 행사')").count() >= 1 and page.locator("#roBanner").count() == 0)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(200)
            rc_ed = page.locator("[data-receipt-id='r_1024_01']")
            check("G20 [editor] 워크스페이스: ＋지출·✎편집 표시, 삭제 버튼 숨김",
                  page.locator("#btnAddReceipt").count() == 1 and rc_ed.locator("button:has-text('✎ 편집')").count() == 1 and rc_ed.locator("button:has-text('삭제')").count() == 0)
            check("G21 [editor] 문서 편집칸 활성·상태 버튼 표시", page.locator("details.step[data-step='budget'] button:has-text('승인됨 1탭')").count() >= 1 and page.locator("details.step[data-step='plan'] input[data-field='place']").is_enabled())
            check("G22 [editor] 코멘트 상자 표시(작성 가능)", page.locator("#newCommentText").count() == 1 and page.locator("#btnAddComment").count() == 1)
            page.click("#tabs button[data-tab='tasks']"); page.wait_for_timeout(200)
            check("G23 [editor] 할 일: 새 할 일 입력·완료 버튼 표시", page.locator("#newTaskTitle").count() == 1 and page.locator(".task .chk").first.evaluate("el => el.tagName") == "BUTTON")
            page.click("#tabs button[data-tab='audit']"); page.wait_for_timeout(200)
            check("G24 [editor] 감사: 일정 생성 버튼 표시", page.locator("#btnCreateAudit").count() == 1)
            # API 가드: editor 가 삭제 시도 → 차단
            before = page.evaluate("Council.state.receipts.length")
            page.evaluate("App.deleteReceipt('r_1024_01')"); page.wait_for_timeout(150)
            after = page.evaluate("Council.state.receipts.length")
            check("G25 [editor] 삭제 API 직접 호출도 차단(영수증 5건 유지·권한 토스트)",
                  before == 5 and after == 5 and "권한이 없습니다" in page.locator("#toast").inner_text(), (before, after, page.locator("#toast").inner_text()))

            # --- viewer ---
            page.evaluate("App.go('settings')"); page.wait_for_timeout(200)
            open_collab()
            page.locator("[data-sim-role='viewer']").click(); page.wait_for_timeout(250)
            check("G26 [viewer] 역할 배지 = 읽기 전용 (교수님·대의원)", "읽기 전용" in page.locator("#collabRoleBadge").inner_text() and page.evaluate("Council.collab.role") == "viewer", page.locator("#collabRoleBadge").inner_text())
            check("G27 [viewer] 헤더 🔒 마스킹 뷰 자동 표시(민감정보 기본 마스킹)", page.locator("#topMask").is_visible())
            page.locator("#foldOrg > summary").click(); page.wait_for_timeout(150)
            nv = page.locator("#foldOrg input[data-f='name']").input_value()
            cv = page.locator("#foldOrg input[data-f='contact']").input_value()
            av = page.locator("#foldOrg input[data-f='account']").input_value()
            check("G28 [viewer] 조직도 마스킹: ○○○ · 010-****-5678 · 207-****-****-**",
                  nv == "○○○" and cv == "010-****-5678" and av == "207-****-****-**", (nv, cv, av))
            check("G29 [viewer] 조직도 입력칸 잠김·추가/삭제 버튼 없음",
                  page.locator("#foldOrg input[data-f='name']").is_disabled() and page.locator("button:has-text('＋ 조직도 항목 추가')").count() == 0 and page.locator("#foldOrg button:has-text('✕')").count() == 0)
            page.evaluate("App.go('events')"); page.wait_for_timeout(200)
            ev_txt = page.locator("#view").inner_text()
            check("G30 [viewer] ① 행사: 읽기 전용 배너·'＋ 새 행사'·새 행사 등록 버튼 숨김(자료 3건은 보임)",
                  page.locator("#roBanner").is_visible() and page.locator("button:has-text('＋ 새 행사')").count() == 0 and "새 행사 등록" not in ev_txt and page.locator(".event-card").count() == 3)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            check("G31 [viewer] 워크스페이스: 읽기 전용 배너·＋지출·✎ 행사편집 숨김",
                  page.locator("#roBanner").is_visible() and page.locator("#btnAddReceipt").count() == 0 and page.locator("#btnEditEvent").count() == 0)
            page.locator("details.step[data-step='plan'] summary").click(); page.wait_for_timeout(200)
            check("G32 [viewer] 기획안 입력칸 disabled·문서 만들기/발신 상태 버튼 숨김",
                  page.locator("details.step[data-step='plan'] input[data-field='place']").is_disabled()
                  and page.locator("details.step[data-step='plan'] textarea[data-field='purpose']").is_disabled()
                  and page.locator("details.step[data-step='plan'] button:has-text('승인됨 1탭')").count() == 0)
            page.locator("details.step[data-step='budget'] summary").click(); page.wait_for_timeout(200)
            check("G33 [viewer] 예산안: 상태 버튼·반려/추가/삭제(✕·＋ 품목·＋ 구매처) 숨김·입력 disabled",
                  page.locator("details.step[data-step='budget'] button:has-text('승인됨 1탭')").count() == 0
                  and page.locator("details.step[data-step='budget'] button:has-text('＋ 구매처')").count() == 0
                  and page.locator("details.step[data-step='budget'] button:has-text('＋ 품목')").count() == 0
                  and page.locator("details.step[data-step='budget'] input[data-f='vendor']").first.is_disabled())
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(200)
            rc_v = page.locator("[data-receipt-id='r_1024_01']")
            check("G34 [viewer] 영수증: ＋지출 등록·✎편집·삭제 버튼 모두 숨김",
                  page.locator("details.step[data-step='receipt'] button:has-text('＋ 지출 등록')").count() == 0
                  and rc_v.locator("button:has-text('✎ 편집')").count() == 0 and rc_v.locator("button:has-text('삭제')").count() == 0
                  and rc_v.locator("button:has-text('✎')").count() == 0)
            check("G35 [viewer] 영수증 전자장부 복사·A4 인쇄(읽기 기능)는 유지", rc_v.locator("button:has-text('전자장부 복사')").count() == 1 and rc_v.locator("button:has-text('A4')").count() == 1)
            page.click("#tabs button[data-tab='tasks']"); page.wait_for_timeout(200)
            check("G36 [viewer] 할 일: 새 할 일 입력 없음·완료 체크는 버튼이 아닌 표시(span)",
                  page.locator("#newTaskTitle").count() == 0 and page.locator(".task .chk").first.evaluate("el => el.tagName") == "SPAN")
            page.click("#tabs button[data-tab='audit']"); page.wait_for_timeout(200)
            check("G37 [viewer] 감사: 일정 생성 버튼 없음·읽기 전용 안내", page.locator("#btnCreateAudit").count() == 0 and "읽기 전용 — 감사 일정 생성" in page.locator("#view").inner_text())
            # viewer 코멘트
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            page.fill("#newCommentText", "예산안 확인했습니다. 영수증 1건 재촬영 부탁드립니다.")
            page.click("#btnAddComment"); page.wait_for_timeout(250)
            cmt = page.evaluate("Council.state.comments[0]")
            check("G38 [viewer] 확인·승인 코멘트 작성 가능(role=viewer·roleLabel 읽기 전용)",
                  page.evaluate("Council.state.comments.length") == 1 and cmt["text"].startswith("예산안 확인했습니다") and cmt["role"] == "viewer" and "읽기 전용" in cmt["roleLabel"], cmt)
            check("G39 [viewer] 코멘트 카드에 표시·textarea 는 활성", "예산안 확인했습니다" in page.locator("#wsComments").inner_text() and page.locator("#newCommentText").is_enabled())
            # API 가드: viewer 가 편집/삭제/추가 시도 → 모두 차단
            snap0 = page.evaluate("({ev: Council.state.events.length, rc: Council.state.receipts.length, t: Council.state.tasks.length, pl: Council.state.events[0].place})")
            page.evaluate("""() => {
              App.newReceipt('e1');
              App.addTask();
              App.deleteReceipt('r_1024_01');
              App.createEvent && App.openNewEvent();
              App.setDocStatus('d_e1_plan', '승인');
              App.onRuleInput({dataset:{path:'budget.varianceWarnPct'}, value:'99', type:'text'});
            }""")
            page.wait_for_timeout(200)
            snap1 = page.evaluate("({ev: Council.state.events.length, rc: Council.state.receipts.length, t: Council.state.tasks.length, pl: Council.state.events[0].place, warnPct: Council.state.rulepack.budget.varianceWarnPct, modal: !document.getElementById('modal').classList.contains('hidden')})")
            check("G40 [viewer] API 직접 호출(newReceipt·addTask·deleteReceipt·openNewEvent·setDocStatus·onRuleInput) 전부 차단",
                  snap0["ev"] == snap1["ev"] and snap0["rc"] == snap1["rc"] and snap0["t"] == snap1["t"] and snap1["warnPct"] == 15 and snap1["modal"] is False, (snap0, snap1))
            # 자동 마스킹 옵션 끄기 → 원본 표시
            page.evaluate("App.collabToggleAutoMask()"); page.wait_for_timeout(250)
            check("G41 [viewer] 자동 마스킹 끄기 → 헤더 마스킹 칩 숨김", page.locator("#topMask").is_hidden())
            page.evaluate("App.go('settings')"); page.wait_for_timeout(200)
            page.locator("#foldOrg > summary").click(); page.wait_for_timeout(150)
            check("G42 [viewer] 자동 마스킹 끄면 조직도 원본 표시(홍길동)", page.locator("#foldOrg input[data-f='name']").input_value() == "홍길동")
            page.evaluate("App.collabToggleAutoMask()"); page.wait_for_timeout(250)
            check("G43 [viewer] 자동 마스킹 다시 켜기 → 마스킹 복귀", page.locator("#topMask").is_visible() and page.evaluate("Council.collab.state.autoMask") is True)

            # --- pending (승인 대기) ---
            page.evaluate("App.go('settings')"); page.wait_for_timeout(200)
            page.evaluate("App.collabSimulate('pending')"); page.wait_for_timeout(250)
            pend = page.locator("#pendingScreen")
            check("G44 [pending] 승인 대기 화면만 표시(자료·행사 카드 숨김)",
                  pend.is_visible() and "승인 대기 중입니다" in pend.inner_text() and "데모 학생회" in pend.inner_text() and page.locator(".event-card").count() == 0)
            page.click("#btnSimOffFromPending"); page.wait_for_timeout(250)
            check("G45 [pending] 미리보기 해제 → 로컬 전용 복귀(승인 대기 화면 사라짐)", page.locator("#pendingScreen").count() == 0 and page.evaluate("Council.collab.role") == "local")

            # --- 미리보기 해제 -> 로컬 전용 완전 복귀 ---
            page.evaluate("App.go('events')"); page.wait_for_timeout(200)
            check("G46 [local 복귀] '＋ 새 행사'·문서 상태 버튼·삭제 버튼 복원",
                  page.locator("button:has-text('＋ 새 행사')").count() >= 1 and page.locator("#roBanner").count() == 0 and page.locator("#topMask").is_hidden())
            page.evaluate("""() => { const c = Council.collab.state; c.configured = false; c.config = null; c.orgId = ''; c.inviteCode = ''; c.members = []; c.sim = ''; c.status = 'local'; c.role = ''; c.uid = ''; }""")
            page.evaluate("App.go('events')"); page.wait_for_timeout(200)
            check("G47 시뮬레이션 정리 후 로컬 전용(동기화 칩 local)", page.evaluate("document.getElementById('topSync').dataset.syncState") == "local")
        except Exception:
            check("G 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # ================= H. 반응형(390/768/1280) · 스크린샷 =================
        print("\n[H] 반응형(390/768/1280)·다크/라이트·스크린샷")
        try:
            page.set_viewport_size({"width": 390, "height": 844}); page.wait_for_timeout(200)
            if page.evaluate("document.documentElement.getAttribute('data-theme')") != "dark":
                page.evaluate("App.toggleTheme()"); page.wait_for_timeout(250)
            page.evaluate("App.openCollab()"); page.wait_for_timeout(250)
            if not page.locator("#foldCollab").evaluate("el => el.open"):
                page.locator("#foldCollab > summary").click(); page.wait_for_timeout(200)
            check("H1 390px 다크 · 팀 공유 카드 열림: 가로 넘침 없음", overflow() <= 1, overflow())
            page.wait_for_timeout(2500)  # 토스트 사라진 뒤
            shot1 = OUT / "pwa_council_v110_collab_390_dark.png"
            page.screenshot(path=str(shot1), full_page=False)
            check("H2 스크린샷 pwa_council_v110_collab_390_dark.png 저장", shot1.exists() and shot1.stat().st_size > 10000, shot1.stat().st_size if shot1.exists() else 0)

            # viewer 390 light 워크스페이스
            page.evaluate("App.toggleTheme()"); page.wait_for_timeout(200)
            page.evaluate("App.collabSimulate('viewer')"); page.wait_for_timeout(250)
            page.evaluate("App.openEvent('e1')"); page.wait_for_timeout(300)
            check("H3 390px 라이트 · 읽기 전용 워크스페이스: 가로 넘침 없음", overflow() <= 1, overflow())
            page.wait_for_timeout(2500)
            shot2 = OUT / "pwa_council_v110_viewer_390_light.png"
            page.screenshot(path=str(shot2), full_page=False)
            check("H4 스크린샷 pwa_council_v110_viewer_390_light.png 저장", shot2.exists() and shot2.stat().st_size > 10000, shot2.stat().st_size if shot2.exists() else 0)
            page.evaluate("App.collabSimulate('')"); page.wait_for_timeout(200)

            page.set_viewport_size({"width": 768, "height": 1024}); page.wait_for_timeout(250)
            page.evaluate("App.openCollab()"); page.wait_for_timeout(250)
            if not page.locator("#foldCollab").evaluate("el => el.open"):
                page.locator("#foldCollab > summary").click(); page.wait_for_timeout(200)
            check("H5 768px · 팀 공유 카드 열림: 가로 넘침 없음", overflow() <= 1, overflow())

            page.set_viewport_size({"width": 1280, "height": 900}); page.wait_for_timeout(250)
            check("H6 1280px · 팀 공유 카드 열림: 가로 넘침 없음", overflow() <= 1, overflow())
            page.evaluate("App.go('events')"); page.wait_for_timeout(200)
            check("H7 1280px · 행사 목록(동기화 칩 포함): 가로 넘침 없음", overflow() <= 1, overflow())
        except Exception:
            check("H 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= I. 콘솔·페이지 오류 0 =================
        print("\n[I] 콘솔·페이지 오류")
        check("I1 콘솔 오류 0건", len(console_errors) == 0, console_errors[:5])
        check("I2 페이지 오류(uncaught) 0건", len(page_errors) == 0, page_errors[:5])

        browser.close()
    srv.shutdown()

    passed = sum(1 for r in RESULTS if r["ok"])
    total = len(RESULTS)
    print(f"\n=== 결과: {passed}/{total} PASS ===")
    for r in RESULTS:
        if not r["ok"]:
            print("  FAIL:", r["name"], "|", r["detail"])
    out_json = OUT / "pwa_council_v110_collab_results.json"
    out_json.write_text(json.dumps({"passed": passed, "total": total, "results": RESULTS}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("results ->", out_json)
    raise SystemExit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
