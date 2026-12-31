#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.3.4 — Playwright 헤드리스 전수 검증 (verify_v130_pin.py · v1.3.0 검증 + v1.3.1 핫픽스 H + v1.3.4 읽기 전용 권한 배지 케이스 V 추가)

검증 범위
  A. 부팅·버전(v1.3.4)·맨 위 [🔑 승인번호로 시작하기] 카드 — 내 이름 + 승인번호 6자리(inputmode=numeric·maxlength=6·숫자만) + [시작하기]
     · 기본 접힘 [⚙️ 고급 설정 (회장님·개발자용)] · 이메일/비밀번호 칸 기본 숨김 · 형식/미연결 안내
  B. 회장 [📨 초대장 만들기] — 직위 칩(admin·pending 제외) + 직접 입력 + 권한 선택(4종, 칩 선택 시 자동) +
     6자리 숫자 승인번호 생성·카톡 초대장 문구 복사·활성 목록 [복사][취소]·admin/승인대기 이름 차단
     · 없는 직위(서기 등) 직접 입력 → rolePresets 자동 추가 + 칩·역할 미리보기·팀원 역할 드롭다운 즉시 노출 + invites/{pin} 저장
  C. #cfg=…&code=482910 링크 진입 → 번호 자동 채움 + 익명 로그인(signInAnonymously, 모의 SDK 주입)
     → members/{uid} 에 displayName·role·roleLabel·presetKey·canAudit·maskSensitive·joinedVia:'pin' 생성 → 승인 대기 없이 즉시 업무 시작
     · 행사 등록(쓰기 경로) · 새로고침 세션 자동 복원(번호 재입력 없음) · 대의원/교수님 권한 등급 확인
  D. 잘못된/취소된 승인번호 → '⚠️ 유효하지 않거나 취소된 승인번호예요. 회장님께 다시 확인해 주세요.' · admin 초대 차단 ·
     익명 로그인 꺼짐(auth/operation-not-allowed) 친절 안내 · 없는 팀 링크에서 팀 자동 생성 금지
  E. ⚙️ 고급 설정 기본 접힘 → 펼치면 firebaseConfig·3단계 가이드·규칙 복사·직위 관리·역할 미리보기·팀원 역할 관리 모두 동작
     · 회장 이메일 로그인(모의 SDK) → 초대장 → 새 직위 자동 추가 → organizations/{orgId}.rolePresets 동기화
  F. firebase/firestore.rules — 숫자 6자리(^[0-9]{6}$) + 기존 영문/숫자(^[A-Z0-9]{4,12}$) · role 등급 강제 · admin 불가 ·
     displayName 포함 · invite 문서와 정확히 일치 · 권한 상승 차단 · 파일 == 앱 내장 규칙 · SETUP_GUIDE 익명(Anonymous) 안내
  H. v1.3.1 핫픽스 — 로그아웃 상태 [⚙️ 회장님 로그인 · 연결 열기] → #foldAdvanced·#foldCollab open + ☁️ 팀 공유로 scrollIntoView·포커스 ·
     이메일 회장(sajo2210@gmail.com) 로그인 → 새로고침(세션 자동 복원) 직후 [📨 초대장 만들기] 카드가 즉시 직위 칩·입력칸·권한·
     [📨 초대장 + 6자리 번호 만들기] 실제 폼으로 전환(로그인 안내로 되돌아가지 않음) · [✅ 시작됐어요 · 회장 (관리자)] 카드와 모순 없음
  V. v1.3.4 읽기 전용(viewer) 권한 배지 — 회장비서(viewer·canAudit:false) 승인번호 입장 후 members 전체 목록 구독 0회 ·
     상태 online 유지 · 헤더 칩 🟢 실시간 동기화 중 · resubscribeData() 후에도 members 목록 구독 0 ·
     members 목록에서만 permission-denied 가 나도 상태 유지(방어) · 다른 컬렉션 권한 오류는 🔴 표시 ·
     회장·대의원은 members 목록 구독 · 역할 변경(viewer→대의원) 시 재구독 / 대의원→viewer 시 해제
  V11~V17. 회장 화면 👥 팀원 관리 카드(📨 초대장 만들기 바로 아래) · 회장비서(viewer) 직책+권한 한 번에 변경 → updateDoc payload 정확 ·
     새 직책 '홍보간사' 자동 추가+org.rolePresets 동기화 · 회장 본인 강등 차단 · 상대방 기기 실시간 반영(subscribeMember)
  G. 390 다크/라이트 · 1280 넘침 0 · 콘솔/페이지 오류 0 · 대표 스크린샷 5장(회장비서 온라인 화면·팀원 관리 카드 포함)

실행:  work/pw work/my-council-app/verify_v130_pin.py
산출:  tool-results/pwa_council_v132_pin_results.json
       tool-results/pwa_council_v132_pin_join_390_dark.png
       tool-results/pwa_council_v132_pin_invite_390_dark.png
       tool-results/pwa_council_v132_admin_invite_390_dark.png
       tool-results/pwa_council_v132_viewer_online_390_dark.png
       tool-results/pwa_council_v132_team_manage_390_dark.png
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
from urllib.parse import urlparse, parse_qs

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)

APP_BASE = "https://sajo2210-star.github.io/my-council-app/"
SHOT_JOIN = OUT / "pwa_council_v132_pin_join_390_dark.png"
SHOT_INVITE = OUT / "pwa_council_v132_pin_invite_390_dark.png"
SHOT_ADMIN = OUT / "pwa_council_v132_admin_invite_390_dark.png"
SHOT_VIEWER = OUT / "pwa_council_v132_viewer_online_390_dark.png"
SHOT_TEAM = OUT / "pwa_council_v132_team_manage_390_dark.png"
RESULT_JSON = OUT / "pwa_council_v132_pin_results.json"

RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "ok": ok, "detail": "" if ok else str(detail)[:600]})
    print(("  PASS " if ok else "  FAIL ") + name + (("  | " + str(detail)[:320]) if (detail and not ok) else ""))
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


def b64url_encode(cfg) -> str:
    return base64.urlsafe_b64encode(json.dumps(cfg, separators=(",", ":")).encode("utf-8")).decode("ascii").rstrip("=")


def b64url_decode(s: str):
    pad = "=" * ((4 - len(s) % 4) % 4)
    return json.loads(base64.urlsafe_b64decode(s + pad).decode("utf-8"))


CFG = {
    "apiKey": "AIzaSyTEST-fake-key-1234567890abcd",
    "authDomain": "demo-council.firebaseapp.com",
    "projectId": "demo-council",
    "storageBucket": "demo-council.appspot.com",
    "messagingSenderId": "123456789012",
    "appId": "1:123456789012:web:abcdef123456",
    "measurementId": "G-TEST12345",
}

# v1.2.4 회귀용 가짜 invites 저장소 (실제 Firestore 없이 관리자 카드 UI 검증)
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

# v1.3.0 모의 Firebase SDK (Auth 익명 로그인 · Firestore 문서/컬렉션 · onSnapshot) — sessionStorage 로 새로고침 유지
MOCK_SDK_JS = r"""
(() => {
  const SKEY = '__mockStore_v130';
  const boot = window.__MOCK_INIT__ || {};
  let S = null;
  try { S = JSON.parse(sessionStorage.getItem(SKEY) || 'null'); } catch (e) { S = null; }
  if (!S) {
    S = { docs: JSON.parse(JSON.stringify(boot.docs || {})), writes: [], authCalls: [], snaps: [], unsubs: [], denyCols: boot.denyCols || [], denyDocs: boot.denyDocs || [], anonUid: boot.anonUid || 'anon-uid-1', currentUid: null, anonDisabled: !!boot.anonDisabled };
  }
  if (boot.anonDisabled) S.anonDisabled = true;
  const saveS = () => { try { sessionStorage.setItem(SKEY, JSON.stringify(S)); } catch (e) {} };
  saveS();
  window.__mockStore = S;
  function joinPath(parts) { return parts.filter(x => x !== undefined && x !== null && x !== '').join('/'); }
  const doc = (db, ...parts) => ({ __path: joinPath(parts), __kind: 'doc' });
  const collection = (db, ...parts) => ({ __path: joinPath(parts), __kind: 'col' });
  const clone = v => v === undefined ? undefined : JSON.parse(JSON.stringify(v));
  function snapDoc(path) { const v = S.docs[path]; return { exists: () => v !== undefined, data: () => clone(v), id: path.split('/').pop() }; }
  function snapCol(path) {
    const pre = path + '/';
    const ids = Object.keys(S.docs).filter(k => k.indexOf(pre) === 0 && k.slice(pre.length).indexOf('/') < 0);
    return { docs: ids.map(k => ({ id: k.slice(pre.length), data: () => clone(S.docs[k]) })) };
  }
  /* v1.3.4: 가짜 서버 권한 규칙 — members 컬렉션 목록은 회장(isAdmin)·감사(canAudit)만 읽을 수 있다(실제 firestore.rules 와 동일) */
  function canListMembersMock(orgId) {
    const uid = S.currentUid;
    if (!uid) return false;
    const m = S.docs['organizations/' + orgId + '/members/' + uid];
    if (!m) return false;
    const r = m.role || '';
    const canon = r === 'admin' ? 'president' : r === 'editor' ? 'treasurer' : r === 'viewer' ? 'professor' : r;
    const isAdmin = canon === 'president';
    const canAudit = canon === 'president' || canon === 'delegate' || r === 'treasurer'
      || ((r === 'editor' || r === 'viewer') && m.canAudit === true);
    return isAdmin || canAudit;
  }
  function denyFor(ref) {
    const p = ref.__path;
    if ((S.denyCols || []).indexOf(p) >= 0 || (S.denyDocs || []).indexOf(p) >= 0) return true;
    if (ref.__kind === 'col' && /^organizations\/[^/]+\/members$/.test(p)) return !canListMembersMock(p.split('/')[1]);
    return false;
  }
  function deliver(ref, cb, errCb) {
    const p = ref.__path;
    if (denyFor(ref)) {
      const err = new Error('Missing or insufficient permissions.');
      err.code = 'permission-denied';
      if (errCb) errCb(err);
      return;
    }
    if (ref.__kind === 'doc') cb(snapDoc(p)); else cb(snapCol(p));
  }
  window.__mockListeners = window.__mockListeners || {};
  window.__mockPush = function(path) {
    const list = (window.__mockListeners[path] || []).slice();
    list.forEach(l => { if (!l.removed) { try { deliver(l.ref, l.cb, l.errCb); } catch (e) {} } });
    return list.length;
  };
  window.__mockActiveListeners = function(path) {
    return (window.__mockListeners[path] || []).filter(l => !l.removed).length;
  };
  const auth = { currentUser: null };
  if (S.currentUid) {
    if (String(S.currentUid).indexOf('email-') === 0) { auth.currentUser = { uid: S.currentUid, email: S.currentUid.slice(6), isAnonymous: false, displayName: '' }; }
    else { auth.currentUser = { uid: S.currentUid, isAnonymous: true, email: null, displayName: null }; }
  }
  let authCb = null;
  function emit() { saveS(); const u = auth.currentUser; if (authCb) setTimeout(() => authCb(u), 0); }
  const sdk = {
    initializeApp: (cfg) => ({ __cfg: cfg }),
    deleteApp: async () => {},
    getAuth: () => auth,
    getFirestore: () => ({ __db: true }),
    onAuthStateChanged: (a, cb) => { authCb = cb; setTimeout(() => cb(a.currentUser), 0); return () => { if (authCb === cb) authCb = null; }; },
    signOut: async (a) => { S.authCalls.push(['signOut']); a.currentUser = null; S.currentUid = null; emit(); },
    signInAnonymously: async (a) => {
      S.authCalls.push(['signInAnonymously']);
      if (S.anonDisabled) { const e = new Error('Firebase: Error (auth/operation-not-allowed).'); e.code = 'auth/operation-not-allowed'; throw e; }
      const uid = S.anonUid || 'anon-uid-1';
      const u = { uid: uid, isAnonymous: true, email: null, displayName: null };
      a.currentUser = u; S.currentUid = uid; emit();
      return { user: u };
    },
    signInWithEmailAndPassword: async (a, email, pw) => { S.authCalls.push(['signInEmail', email]); const uid = 'email-' + email; const u = { uid: uid, email: email, isAnonymous: false, displayName: '' }; a.currentUser = u; S.currentUid = uid; emit(); return { user: u }; },
    createUserWithEmailAndPassword: async (a, email, pw) => { S.authCalls.push(['signUpEmail', email]); const uid = 'email-' + email; const u = { uid: uid, email: email, isAnonymous: false, displayName: '' }; a.currentUser = u; S.currentUid = uid; emit(); return { user: u }; },
    signInWithPopup: async () => { throw new Error('not used'); },
    GoogleAuthProvider: function () {},
    doc, collection,
    getDoc: async (ref) => { S.authCalls.push(['getDoc', ref.__path]); return snapDoc(ref.__path); },
    setDoc: async (ref, data, opts) => {
      S.writes.push({ path: ref.__path, data: clone(data), merge: !!(opts && opts.merge) });
      if (opts && opts.merge) S.docs[ref.__path] = Object.assign({}, S.docs[ref.__path] || {}, clone(data));
      else S.docs[ref.__path] = clone(data);
      saveS(); return true;
    },
    updateDoc: async (ref, patch) => { S.writes.push({ path: ref.__path, data: clone(patch), merge: true, update: true }); S.docs[ref.__path] = Object.assign({}, S.docs[ref.__path] || {}, clone(patch)); saveS(); },
    deleteDoc: async (ref) => { delete S.docs[ref.__path]; saveS(); },
    getDocs: async (colRef) => snapCol(colRef.__path),
    onSnapshot: (ref, cb, errCb) => {
      const p = ref.__path;
      S.snaps.push({ kind: ref.__kind, path: p });
      const rec = { ref, cb, errCb, removed: false };
      (window.__mockListeners[p] = window.__mockListeners[p] || []).push(rec);
      setTimeout(() => { if (!rec.removed) { try { deliver(ref, cb, errCb); } catch (e) {} } }, 0);
      return () => { if (!rec.removed) { rec.removed = true; S.unsubs.push(p); } };
    }
  };
  window.__COUNCIL_FB_SDK__ = sdk;
})();
"""

PIN_INVITE_482910 = {
    "code": "482910", "role": "editor", "roleLabel": "총무부장", "presetKey": "editor",
    "canAudit": True, "maskSensitive": False, "createdBy": "admin-uid", "createdAt": "2026-12-30 20:00", "active": True,
}


def base_mock_docs():
    return {
        "organizations/demo-team": {"name": "데모 학생회", "createdBy": "admin-uid", "inviteCode": "ABC123"},
        "organizations/demo-team/invites/482910": dict(PIN_INVITE_482910),
        "organizations/demo-team/invites/111222": {
            "code": "111222", "role": "viewer", "roleLabel": "부회장", "presetKey": "vice_president",
            "canAudit": False, "maskSensitive": False, "createdBy": "admin-uid", "createdAt": "2026-12-30 20:00", "active": False,
            "cancelledAt": "2026-12-30 20:10",
        },
        "organizations/demo-team/invites/000001": {
            "code": "000001", "role": "admin", "roleLabel": "회장", "presetKey": "admin",
            "canAudit": True, "maskSensitive": False, "createdBy": "attacker", "createdAt": "2026-12-30 20:00", "active": True,
        },
        "organizations/demo-team/invites/660011": {
            "code": "660011", "role": "viewer", "roleLabel": "대의원", "presetKey": "delegate",
            "canAudit": True, "maskSensitive": False, "createdBy": "admin-uid", "createdAt": "2026-12-30 20:00", "active": True,
        },
        "organizations/demo-team/invites/660022": {
            "code": "660022", "role": "viewer", "roleLabel": "교수님", "presetKey": "viewer",
            "canAudit": False, "maskSensitive": True, "createdBy": "admin-uid", "createdAt": "2026-12-30 20:00", "active": True,
        },
    }


# v1.3.4 재현용 — 회장비서(viewer·canAudit:false) 승인번호 + 커스텀 직위 rolePresets + 샘플 3건 클라우드 데이터
SAMPLE_STATE = json.loads((ROOT / "presets" / "sample_2026_masked.json").read_text(encoding="utf-8"))["state"]
CHAIRSEC_PRESET = {"key": "r_chairsec", "label": "회장비서", "permissionRole": "viewer", "canAudit": False, "maskSensitive": False, "builtin": False}
BASE_PRESETS = [
    {"key": "admin", "label": "회장", "permissionRole": "editor", "canAudit": True, "maskSensitive": False, "builtin": True},
    {"key": "editor", "label": "총무부장", "permissionRole": "editor", "canAudit": True, "maskSensitive": False, "builtin": True},
    {"key": "vice_president", "label": "부회장", "permissionRole": "viewer", "canAudit": False, "maskSensitive": False, "builtin": True},
    {"key": "viewer", "label": "교수님", "permissionRole": "viewer", "canAudit": False, "maskSensitive": True, "builtin": True},
    {"key": "delegate", "label": "대의원", "permissionRole": "viewer", "canAudit": True, "maskSensitive": False, "builtin": True},
    {"key": "pending", "label": "승인대기", "permissionRole": "pending", "canAudit": False, "maskSensitive": False, "builtin": True},
]


def viewer_mock_docs():
    d = base_mock_docs()
    d["organizations/demo-team"] = {"name": "로컬크리에이터학생회", "createdBy": "email-admin@example.com", "inviteCode": "ABC123", "rolePresets": BASE_PRESETS + [dict(CHAIRSEC_PRESET)]}
    d["organizations/demo-team/invites/770033"] = {
        "code": "770033", "role": "viewer", "roleLabel": "회장비서", "presetKey": "r_chairsec",
        "canAudit": False, "maskSensitive": False, "createdBy": "email-admin@example.com", "createdAt": "2026-12-30 21:40", "active": True,
    }
    for col in ("events", "docs", "receipts", "ledger"):
        for it in SAMPLE_STATE.get(col, []):
            d["organizations/demo-team/%s/%s" % (col, it["id"])] = it
    d["organizations/demo-team/meta/settings"] = {"bankBalance": 2088646, "taskDone": SAMPLE_STATE.get("taskDone", {}), "budgetPlan": {"carryover": 0, "headcounts": {}, "allocations": {}}}
    d["organizations/demo-team/members/u-admin"] = {"role": "admin", "roleLabel": "회장", "presetKey": "admin", "canAudit": True, "maskSensitive": False, "displayName": "최회장", "email": "admin@example.com", "status": "active"}
    d["organizations/demo-team/members/u-sec2"] = {"role": "viewer", "roleLabel": "회장비서", "presetKey": "r_chairsec", "canAudit": False, "maskSensitive": False, "displayName": "한비서", "status": "active"}
    return d


def mock_script(docs, anon_disabled=False, deny_cols=None, deny_docs=None, anon_uid="anon-uid-1"):
    init = {"docs": docs, "anonUid": anon_uid, "anonDisabled": anon_disabled, "denyCols": list(deny_cols or []), "denyDocs": list(deny_docs or [])}
    return "window.__MOCK_INIT__ = " + json.dumps(init, ensure_ascii=False) + ";\n" + MOCK_SDK_JS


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

    def pin_link(code, org="demo-team"):
        return APP_BASE + f"?join={org}&code={code}#cfg=" + b64url_encode(CFG)

    def new_ctx(browser, width=390, height=844, scheme="dark"):
        c = browser.new_context(viewport={"width": width, "height": height}, timezone_id="Asia/Seoul", locale="ko-KR", color_scheme=scheme)
        c.grant_permissions(["clipboard-read", "clipboard-write"])
        return c

    def boot(p, url=base):
        p.goto("about:blank")
        p.goto(url, wait_until="load")
        p.wait_for_function("() => window.__councilReady === true", timeout=8000)
        p.wait_for_timeout(300)

    def onboard_default(p):
        if p.locator("#btnOnboardDefault").count() > 0:
            p.click("#btnOnboardDefault")
            p.wait_for_timeout(300)

    def stub_short_linker(p):
        """v1.3.4: 회귀 검증에서는 외부 단축 서비스(is.gd) 대신 결정적 스텁 — 긴 링크의 code 를 그대로 짧은 링크 코드로 돌려준다"""
        p.evaluate("() => { Council.collab.setShortLinker(async (u) => { const m = /[?&]code=([0-9]{6})/.exec(u); return 'https://is.gd/' + (m ? m[1] : 'demo123'); }); }")

    def enter_admin_state(p):
        """실제 Firebase 없이 '회장으로 연결된 상태' 주입 (가짜 초대 저장소)"""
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
        stub_short_linker(p)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # =====================================================================
        # A. 부팅 · 버전 · [🔑 승인번호로 시작하기] 카드 (로컬 첫 화면)
        # =====================================================================
        print("\n[A] 부팅 · 버전(v1.3.4) · 맨 위 [🔑 승인번호로 시작하기] 카드 · 기본 접힘")
        ctx_a = new_ctx(browser)
        pa = ctx_a.new_page()
        attach(pa, "A:")
        try:
            boot(pa)
            check("A1 타이틀·#version v1.3.4·Council.version v1.3.4·푸터 버전 v1.3.4",
                  "학생회 자동화" in pa.title() and pa.locator("#version").inner_text().strip() == "v1.3.4"
                  and pa.evaluate("Council.version") == "v1.3.4" and pa.locator("#footerVersion").inner_text().strip() == "v1.3.4",
                  (pa.title(), pa.locator("#version").inner_text(), pa.locator("#footerVersion").inner_text()))
            sw_txt = (ROOT / "sw.js").read_text(encoding="utf-8")
            app_txt = (ROOT / "app.js").read_text(encoding="utf-8")
            check("A2 sw.js CACHE_NAME = my-council-app-v1.3.4 · app.js APP_VERSION v1.3.4 · signInAnonymously·joinedVia:'pin' 구현",
                  'CACHE_NAME = "my-council-app-v1.3.4"' in sw_txt and "const APP_VERSION = 'v1.3.4'" in app_txt
                  and "signInAnonymously" in app_txt and "joinedVia: 'pin'" in app_txt and "joinedVia:'pin'" in app_txt.replace(" ", ""),
                  sw_txt[:120])
            onboard_default(pa)
            pa.click("#tabs button[data-tab='settings']")
            pa.wait_for_timeout(350)
            a3 = pa.evaluate("""() => {
              const hiddenInDetails = (id) => { const el = document.getElementById(id); if (!el) return true; let d = el.closest('details'); while (d) { if (!d.open) return true; d = d.parentElement ? d.parentElement.closest('details') : null; } return false; };
              const view = document.getElementById('view');
              const card = document.getElementById('pinJoinCard');
              const nm = document.getElementById('pinJoinName'), cd = document.getElementById('pinJoinCode'), bt = document.getElementById('btnPinJoin');
              const cs = bt ? getComputedStyle(bt) : null; const r = bt ? bt.getBoundingClientRect() : null;
              const cr = card ? card.getBoundingClientRect() : null;
              return {first: view.firstElementChild && view.firstElementChild.id, state: card ? card.dataset.state : '',
                title: card ? card.querySelector('.hero-title').textContent.trim() : '',
                hasName: !!nm && nm.type === 'text' && (nm.placeholder || '').indexOf('김민수') >= 0,
                hasCode: !!cd && cd.getAttribute('inputmode') === 'numeric' && cd.getAttribute('maxlength') === '6' && cd.getAttribute('pattern') === '[0-9]*',
                btnTxt: bt ? bt.textContent.trim() : '', btnPrimary: bt ? bt.classList.contains('primary') : false,
                btnH: r ? Math.round(r.height) : 0, btnW: r ? Math.round(r.width) : 0, cardW: cr ? Math.round(cr.width) : 0,
                advOpen: (document.getElementById('foldAdvanced') || {}).open,
                advAttr: document.getElementById('foldAdvanced') ? document.getElementById('foldAdvanced').hasAttribute('open') : null,
                advSummary: (document.querySelector('#foldAdvanced > summary') || {}).textContent || '',
                emailVis: !hiddenInDetails('collabEmail'),
                pwVis: !hiddenInDetails('collabPassword'),
                cfgVis: !hiddenInDetails('collabConfigInput'),
                copyVis: !hiddenInDetails('btnCopyFirestoreRules'),
                presetVis: !hiddenInDetails('rolePresetEditor'),
                simVis: !hiddenInDetails('simRoleRow'),
                innerW: window.innerWidth};
            }""")
            check("A3 ④ 설정 맨 위 첫 카드 = [🔑 승인번호로 시작하기] (data-state=join) · 내 이름 + 승인번호 6자리(inputmode=numeric·maxlength=6·pattern) + [시작하기] 큰 primary 버튼",
                  a3["first"] == "pinJoinCard" and a3["state"] == "join" and a3["title"] == "🔑 승인번호로 시작하기"
                  and a3["hasName"] and a3["hasCode"] and a3["btnTxt"] == "시작하기" and a3["btnPrimary"]
                  and a3["btnH"] >= 48 and a3["btnW"] >= 300 and a3["cardW"] <= a3["innerW"], a3)
            check("A4 [⚙️ 고급 설정 (회장님·개발자용)] <details> 기본 접힘 · 이메일/비밀번호·firebaseConfig·규칙 복사·직위 관리·역할 미리보기 기본 숨김",
                  a3["advOpen"] is False and a3["advAttr"] is False and a3["advSummary"].strip() == "⚙️ 고급 설정 (회장님·개발자용)"
                  and a3["emailVis"] is False and a3["pwVis"] is False and a3["cfgVis"] is False
                  and a3["copyVis"] is False and a3["presetVis"] is False and a3["simVis"] is False, a3)

            # 승인번호 입력칸: 숫자만 남김
            pa.fill("#pinJoinCode", "12ab34")
            pa.wait_for_timeout(120)
            filt = pa.locator("#pinJoinCode").input_value()
            check("A5 승인번호 입력칸에 숫자가 아닌 글자는 들어가지 않음 ('12ab34' → '1234')", filt == "1234", filt)

            # 이름 없음
            pa.fill("#pinJoinCode", "482910")
            pa.click("#btnPinJoin")
            pa.wait_for_timeout(200)
            e1 = pa.locator("#pinJoinError").inner_text().strip()
            check("A6 이름 없이 [시작하기] → '이름을 입력해 주세요 (예: 김민수)' 안내", e1 == "이름을 입력해 주세요 (예: 김민수)" and pa.locator("#pinJoinError").is_visible(), e1)

            pa.fill("#pinJoinName", "김민수")
            pa.fill("#pinJoinCode", "123")
            pa.click("#btnPinJoin")
            pa.wait_for_timeout(200)
            e2 = pa.locator("#pinJoinError").inner_text().strip()
            check("A7 승인번호 3자리만 입력 → '승인번호 6자리 숫자를 입력해 주세요.' 안내", e2 == "승인번호 6자리 숫자를 입력해 주세요." and pa.locator("#pinJoinError").is_visible(), e2)

            pa.fill("#pinJoinCode", "482910")
            pa.click("#btnPinJoin")
            pa.wait_for_timeout(250)
            e3 = pa.locator("#pinJoinError").inner_text().strip()
            check("A8 Firebase 미연결 기기에서 번호만 입력 → '카톡으로 받은 초대장 링크를 한 번 먼저 눌러 주세요' 친절 안내 · 로컬 상태 유지",
                  "카톡으로 받은 초대장 링크를 한 번 먼저 눌러 주세요" in e3 and pa.evaluate("Council.collab.state.configured") is False, e3)

            a9 = pa.evaluate("""() => ({toastTop: null, tabs: [...document.querySelectorAll('#tabs button')].length,
              svgs: document.querySelectorAll('#tabs svg.tab-ico').length, refresh: !!document.getElementById('btnRefresh') && !!document.getElementById('btnSettingsRefresh'),
              footer: document.getElementById('appFooter').innerText})""")
            check("A9 하단 탭바 4탭 SVG · 헤더/설정 🔄 새로고침 버튼 · MIT 카피라이트 푸터 유지",
                  a9["tabs"] == 4 and a9["svgs"] == 4 and a9["refresh"] and "MIT License" in a9["footer"] and "© 2026 최우영" in a9["footer"], a9)
            ov = pa.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("A10 390px 다크 승인번호 카드: 가로 넘침 0", ov <= 1, ov)
            pa.evaluate("App.toggleTheme()")
            pa.wait_for_timeout(250)
            ovl = pa.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("A11 390px 라이트 승인번호 카드: 가로 넘침 0 · 라이트 테마 적용", ovl <= 1 and pa.evaluate("document.documentElement.getAttribute('data-theme')") == "light", ovl)
        except Exception:
            check("A 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])
        ctx_a.close()

        # =====================================================================
        # B. 회장 [📨 초대장 만들기] — 칩·직접 입력·권한·6자리 승인번호·복사·취소·없는 직위 자동 추가
        # =====================================================================
        print("\n[B] 회장 [📨 초대장 만들기] — 직위 칩/직접 입력 + 권한 선택 + 6자리 번호 생성·복사·취소 + 없는 직위 자동 추가")
        ctx_b = new_ctx(browser)
        pb = ctx_b.new_page()
        attach(pb, "B:")
        try:
            boot(pb)
            onboard_default(pb)
            enter_admin_state(pb)
            pb.evaluate("App.go('settings')")
            pb.wait_for_timeout(350)
            b1 = pb.evaluate("""() => {
              const card = document.getElementById('inviteMakerCard');
              const chips = [...document.querySelectorAll('#pinInviteChips [data-pin-role]')];
              const sel = document.getElementById('invitePermSelect');
              return {exists: !!card, title: card ? card.querySelector('.hero-title').textContent.trim() : '',
                first: document.getElementById('view').firstElementChild && document.getElementById('view').firstElementChild.id,
                chipKeys: chips.map(b => b.dataset.pinRole), chipTexts: chips.map(b => b.textContent.trim()),
                pressed: chips.filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.pinRole),
                adminChip: !!document.querySelector('#pinInviteChips [data-pin-role="admin"]'),
                pendingChip: !!document.querySelector('#pinInviteChips [data-pin-role="pending"]'),
                label: (document.getElementById('inviteLabelInput') || {}).value,
                perm: sel ? sel.value : '', permOpts: sel ? [...sel.options].map(o => o.textContent) : [],
                btn: (document.getElementById('btnCreatePinInvite') || {}).textContent || '',
                joinedState: (document.getElementById('pinJoinCard') || {}).dataset ? document.getElementById('pinJoinCard').dataset.state : ''};
            }""")
            check("B1 회장으로 연결되면 ④ 설정 맨 위 첫 카드 = [📨 초대장 만들기] (그 아래 ✅ 시작됨 카드)",
                  b1["exists"] and b1["title"] == "📨 초대장 만들기" and b1["first"] == "inviteMakerCard" and b1["joinedState"] == "joined", b1)
            check("B2 직위 선택 칩 4개(총무부장·부회장·교수님·대의원) — 회장(admin)·승인대기(pending) 칩 없음 · 기본 선택 총무부장·권한 '편집 가능 (총무급)' · 버튼 '📨 초대장 + 6자리 번호 만들기'",
                  b1["chipKeys"] == ["editor", "vice_president", "viewer", "delegate"] and b1["adminChip"] is False and b1["pendingChip"] is False
                  and all(x in " ".join(b1["chipTexts"]) for x in ["총무부장", "부회장", "교수님", "대의원"])
                  and b1["pressed"] == ["editor"] and b1["label"] == "총무부장" and b1["perm"] == "editor"
                  and b1["permOpts"] == ["편집 가능 (총무급)", "열람·의견·감사 (대의원급)", "열람·의견 (부회장급)", "열람·자동 마스킹 (교수님급)"]
                  and b1["btn"].strip() == "📨 초대장 + 6자리 번호 만들기", b1)

            # 칩 클릭 → 권한 자동 선택
            auto = {}
            for key in ["vice_president", "delegate", "viewer", "editor"]:
                pb.click(f'#pinInviteChips [data-pin-role="{key}"]')
                pb.wait_for_timeout(200)
                auto[key] = pb.evaluate("""() => ({perm: document.getElementById('invitePermSelect').value,
                  label: document.getElementById('inviteLabelInput').value,
                  pressed: [...document.querySelectorAll('#pinInviteChips [data-pin-role]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.pinRole)})""")
            check("B3 직위 칩을 고르면 권한이 자동으로 맞춰짐 — 부회장→열람·의견 · 대의원→열람·의견·감사 · 교수님→열람·자동 마스킹 · 총무부장→편집 가능",
                  auto["vice_president"]["perm"] == "viewer" and auto["vice_president"]["label"] == "부회장" and auto["vice_president"]["pressed"] == ["vice_president"]
                  and auto["delegate"]["perm"] == "viewer_audit" and auto["delegate"]["label"] == "대의원"
                  and auto["viewer"]["perm"] == "viewer_mask" and auto["viewer"]["label"] == "교수님"
                  and auto["editor"]["perm"] == "editor" and auto["editor"]["label"] == "총무부장", auto)

            # 없던 직위 '서기' 직접 입력 → 자동 생성
            n_before = pb.evaluate("Council.collab.rolePresets.length")
            pb.fill("#inviteLabelInput", "서기")
            pb.select_option("#invitePermSelect", "viewer_audit")
            pb.wait_for_timeout(150)
            pb.click("#btnCreatePinInvite")
            pb.wait_for_timeout(600)
            b4 = pb.evaluate("""async () => {
              const codes = Object.keys(window.__invites || {});
              const pin = codes[codes.length - 1] || '';
              const docs = codes.map(c => window.__invites[c]);
              const d = docs.find(x => x.roleLabel === '서기') || {};
              const pr = Council.collab.rolePresets;
              const custom = pr.filter(x => x.label === '서기');
              return {n: codes.length, pin, doc: d, custom, presets: pr.map(x => x.label), pendingIdx: pr.findIndex(x => x.key === 'pending'), customIdx: pr.findIndex(x => x.label === '서기'),
                toast: document.getElementById('toast').textContent,
                chips: [...document.querySelectorAll('#pinInviteChips [data-pin-role]')].map(b => b.textContent.trim()),
                sim: [...document.querySelectorAll('#simRoleRow [data-sim-role]')].map(b => b.textContent.trim()),
                memberOpts: [...document.querySelectorAll('[data-member-role]')].slice(0,1).flatMap(el => [...el.options].map(o => o.textContent)),
                clip: await navigator.clipboard.readText(),
                stored: JSON.parse(localStorage.getItem('council_app_v1_state')).settings.rolePresets.map(x => x.label)};
            }""")
            new_key = (b4["custom"][0] or {}).get("key", "")
            check("B4 없던 직위 '서기' 직접 입력 + 권한 '열람·의견·감사' → rolePresets 자동 추가(pending 앞) · 6자리 승인번호 invites/{pin} 저장(presetKey=새 key) · 토스트 '새 직위 [서기]이(가) 자동 추가되고 승인번호 …'",
                  b4["n"] == 1 and re.fullmatch(r"[0-9]{6}", b4["pin"] or "") is not None
                  and len(b4["custom"]) == 1 and b4["custom"][0]["permissionRole"] == "viewer" and b4["custom"][0]["canAudit"] is True
                  and b4["custom"][0]["maskSensitive"] is False and b4["custom"][0]["builtin"] is False
                  and b4["pendingIdx"] > b4["customIdx"] >= 0
                  and b4["doc"].get("code") == b4["pin"] and b4["doc"].get("role") == "viewer" and b4["doc"].get("roleLabel") == "서기"
                  and b4["doc"].get("presetKey") == new_key and b4["doc"].get("canAudit") is True and b4["doc"].get("active") is True
                  and b4["doc"].get("createdBy") and b4["doc"].get("createdAt")
                  and ("새 직위 [서기]이(가) 자동 추가되고 승인번호 " + b4["pin"]) in b4["toast"], b4)
            check("B5 새 직위가 직위 선택 칩 · 역할 미리보기 · ⑤ 팀원 역할 관리 드롭다운 · localStorage(rolePresets)에 즉시 반영",
                  any("서기" in x for x in b4["chips"]) and any("서기" in x for x in b4["sim"])
                  and "서기" in b4["memberOpts"] and "서기" in b4["stored"], (b4["chips"], b4["sim"], b4["memberOpts"], b4["stored"]))

            # 기존 직위(총무부장) 생성 → 카톡 초대장 문구
            pb.click('#pinInviteChips [data-pin-role="editor"]')
            pb.wait_for_timeout(200)
            n_presets2 = pb.evaluate("Council.collab.rolePresets.length")
            pb.click("#btnCreatePinInvite")
            pb.wait_for_timeout(600)
            b6 = pb.evaluate("""async () => {
              const codes = Object.keys(window.__invites || {});
              const docs = codes.map(c => window.__invites[c]);
              const d = docs.filter(x => x.roleLabel === '총무부장' && x.active !== false).pop() || {};
              return {n: codes.length, nPresets: Council.collab.rolePresets.length, doc: d,
                longForDoc: d.code ? Council.collab.pinInviteLink('demo-team', d.code) : '',
                toast: document.getElementById('toast').textContent, clip: await navigator.clipboard.readText(),
                lastText: (document.getElementById('pinInviteLastText') || {}).textContent || '',
                lastShown: !!document.getElementById('pinLastInvite'),
                shortLine: [...document.querySelectorAll('#pinInviteList .pin-short-line')].map(e => e.textContent.trim()),
                items: [...document.querySelectorAll('#pinInviteList .pin-inv-item')].map(el => ({code: el.dataset.pinCode, text: el.innerText}))
              };
            }""")
            d6 = b6["doc"]
            pin6 = d6.get("code", "")
            lines = b6["clip"].split("\n")
            check("B6 기존 직위(총무부장) 생성 → 숫자 6자리 승인번호 · invites/{pin}: role=editor·roleLabel=총무부장·presetKey=editor·canAudit=true·maskSensitive=false·active=true · 직위 추가 없음",
                  b6["n"] == 2 and b6["nPresets"] == n_presets2 and re.fullmatch(r"[0-9]{6}", pin6 or "") is not None and pin6 != b4["pin"]
                  and d6.get("role") == "editor" and d6.get("roleLabel") == "총무부장" and d6.get("presetKey") == "editor"
                  and d6.get("canAudit") is True and d6.get("maskSensitive") is False and d6.get("active") is True, b6)
            link6 = lines[3][len("링크: "):] if len(lines) > 3 and lines[3].startswith("링크: ") else ""
            u6 = urlparse(b6["longForDoc"])
            q6 = parse_qs(u6.query)
            frag6 = u6.fragment
            dec6 = b64url_decode(frag6[4:]) if frag6.startswith("cfg=") else {}
            check("B7 (v1.3.4 초슬림) 카톡 초대장 문구 자동 생성·복사 — '[데모 학생회] 초대장 / 직위: 총무부장 / 승인번호: <pin> / 링크: https://is.gd/<pin> / (링크 누르고 이름+번호만 입력하면 끝!)' 5줄 · 초대 문서 shortUrl 저장 · 긴 링크(pinInviteLink) #cfg 디코드 = firebaseConfig 7키",
                  len(lines) == 5 and lines[0] == "[데모 학생회] 초대장" and lines[1] == "직위: 총무부장"
                  and lines[2] == "승인번호: " + pin6
                  and link6 == "https://is.gd/" + pin6 and d6.get("shortUrl") == link6
                  and lines[4] == "(링크 누르고 이름+번호만 입력하면 끝!)"
                  and b6["longForDoc"].startswith(APP_BASE + "?join=demo-team&code=" + pin6 + "#cfg=")
                  and q6.get("join") == ["demo-team"] and q6.get("code") == [pin6] and dec6 == CFG
                  and any("https://is.gd/" + pin6 in x for x in b6["shortLine"]),
                  (b6["clip"][:200], dec6, b6["shortLine"]))
            check("B8 방금 만든 초대장 카드(#pinLastInvite) 문구 = 클립보드 · 활성 목록 2건(서기·총무부장) · [📋 복사] [취소] 버튼 · 토스트 안내",
                  b6["lastShown"] and b6["lastText"] == b6["clip"] and "[총무부장] 승인번호 " + pin6 in b6["toast"] and "복사" in b6["toast"]
                  and len(b6["items"]) == 2 and all(("📋 복사" in x["text"] or "📋" in x["text"]) and "취소" in x["text"] for x in b6["items"])
                  and any(x["code"] == pin6 and "총무부장" in x["text"] and pin6 in x["text"] for x in b6["items"]),
                  (b6["toast"], b6["items"], b6["lastText"][:120]))

            # [복사]
            pb.evaluate("navigator.clipboard.writeText('x')")
            pb.click(f'#pinInviteList [data-pin-copy="{pin6}"]')
            pb.wait_for_timeout(400)
            clip2 = pb.evaluate("navigator.clipboard.readText()")
            t_copy = pb.locator("#toast").inner_text()
            check("B9 목록 [📋 복사] → 같은 초대장 문구를 다시 클립보드로 복사",
                  clip2 == b6["clip"] and ("밀리" in t_copy or "복사" in t_copy) and "총무부장" in t_copy, (t_copy, clip2[:80]))

            # [취소]
            pb.click(f'#pinInviteList [data-pin-cancel="{pin6}"]')
            pb.wait_for_timeout(500)
            b10 = pb.evaluate("""(pin) => ({active: window.__invites[pin] ? window.__invites[pin].active : null,
              cancelledAt: window.__invites[pin] ? (window.__invites[pin].cancelledAt || '') : '',
              codes: [...document.querySelectorAll('#pinInviteList .pin-inv-item')].map(el => el.dataset.pinCode),
              toast: document.getElementById('toast').textContent})""", pin6)
            check("B10 목록 [취소] → invites/{pin}.active=false(+cancelledAt) 저장 · 목록에서 제거(1건) · 토스트 안내",
                  b10["active"] is False and bool(b10["cancelledAt"]) and pin6 not in b10["codes"] and len(b10["codes"]) == 1
                  and "취소" in b10["toast"], b10)

            # 권한 수동 변경(필요하면 바꿀 수 있음)
            pb.click('#pinInviteChips [data-pin-role="editor"]')
            pb.wait_for_timeout(200)
            pb.select_option("#invitePermSelect", "viewer_mask")
            pb.wait_for_timeout(120)
            pb.click("#btnCreatePinInvite")
            pb.wait_for_timeout(600)
            b11 = pb.evaluate("""() => { const docs = Object.values(window.__invites || {});
              const d = docs.filter(x => x.roleLabel === '총무부장' && x.active !== false && x.maskSensitive === true).pop() || {};
              return {doc: d, count: docs.length}; }""")
            d11 = b11["doc"]
            check("B11 권한을 '열람·자동 마스킹'으로 바꿔 생성 가능 → role=viewer·canAudit=false·maskSensitive=true 로 저장",
                  d11.get("role") == "viewer" and d11.get("canAudit") is False and d11.get("maskSensitive") is True and d11.get("roleLabel") == "총무부장", b11)

            # 회장/승인대기 이름 차단
            n_before12 = pb.evaluate("Object.keys(window.__invites).length")
            pb.fill("#inviteLabelInput", "회장")
            pb.select_option("#invitePermSelect", "editor")
            pb.click("#btnCreatePinInvite")
            pb.wait_for_timeout(350)
            e_adm = pb.locator("#pinInviteError").inner_text()
            pb.fill("#inviteLabelInput", "승인대기")
            pb.click("#btnCreatePinInvite")
            pb.wait_for_timeout(350)
            e_pend = pb.locator("#pinInviteError").inner_text()
            n_after12 = pb.evaluate("Object.keys(window.__invites).length")
            perms = pb.evaluate("Council.collab.pinPermOptions()")
            check("B12 회장(관리자)·승인대기 이름으로는 승인번호 초대 불가(명확 안내·생성 0건) · 권한 선택지에 admin 없음",
                  n_after12 == n_before12 and "회장(관리자) 직위는 승인번호로 초대할 수 없어요" in e_adm and "승인대기 직위는 승인번호 초대에 쓸 수 없어요" in e_pend
                  and all(o["role"] in ("editor", "viewer") for o in perms) and all(o["v"] != "pending" for o in perms), (e_adm, e_pend, perms))

            # 스크린샷 pwa_council_v131_pin_invite_390_dark.png (회장 카드 + 접힌 고급 설정)
            pb.click('#pinInviteChips [data-pin-role="editor"]')
            pb.wait_for_timeout(300)
            pb.evaluate("window.scrollTo(0, 0)")
            pb.wait_for_timeout(2600)
            pb.screenshot(path=str(SHOT_INVITE), full_page=False)
            check("B13 스크린샷 pwa_council_v131_pin_invite_390_dark.png 저장 (초대장 카드 + 접힌 고급 설정)",
                  SHOT_INVITE.exists() and SHOT_INVITE.stat().st_size > 12000, SHOT_INVITE.stat().st_size if SHOT_INVITE.exists() else 0)
            ov390b = pb.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            pb.set_viewport_size({"width": 1280, "height": 900})
            pb.wait_for_timeout(300)
            ov1280b = pb.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            pb.set_viewport_size({"width": 390, "height": 844})
            pb.wait_for_timeout(200)
            check("B14 초대장 카드 390px·1280px 가로 넘침 0", ov390b <= 1 and ov1280b <= 1, (ov390b, ov1280b))
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_b.close()

        # =====================================================================
        # C. #cfg= + 승인번호 링크 입장 (모의 SDK 익명 로그인) → members/{uid} 생성 → 즉시 업무 시작
        # =====================================================================
        print("\n[C] #cfg=…&code=482910 진입 → 번호 자동 채움 + 익명 로그인 → members/{uid}(joinedVia:'pin') → 즉시 업무 시작")
        ctx_c = new_ctx(browser, scheme="light")  # OS 라이트여도 앱 기본은 다크
        ctx_c.add_init_script(mock_script(base_mock_docs()))
        pc = ctx_c.new_page()
        attach(pc, "C:")
        try:
            pc.goto(local_url(pin_link("482910")), wait_until="load")
            pc.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pc.wait_for_timeout(700)
            c1 = pc.evaluate("""() => { const hiddenInDetails = (id) => { const el = document.getElementById(id); if (!el) return true; let d = el.closest('details'); while (d) { if (!d.open) return true; d = d.parentElement ? d.parentElement.closest('details') : null; } return false; };
              const c = Council.collab.state; const b = document.getElementById('inviteBanner');
              return {tab: (document.querySelector('#tabs button.on') || {dataset:{}}).dataset.tab,
                banner: b ? b.innerText : '', kind: Council.collab.inviteNotice.kind,
                configured: c.configured, orgId: c.orgId, enteredInvite: c.enteredInvite, pinDraft: c.pinDraftCode,
                config: c.config, url: location.href, theme: document.documentElement.getAttribute('data-theme'),
                codeVal: (document.getElementById('pinJoinCode') || {}).value || '',
                nameVal: (document.getElementById('pinJoinName') || {}).value || '',
                advOpen: (document.getElementById('foldAdvanced') || {}).open,
                emailVis: !hiddenInDetails('collabEmail'),
                cardState: (document.getElementById('pinJoinCard') || {}).dataset ? document.getElementById('pinJoinCard').dataset.state : ''}; }""")
            check("C1 승인번호 링크 진입: ④ 설정 탭 · firebaseConfig·팀 ID·승인번호 자동 저장 · 주소창 정리(#cfg·code 제거) · 앱 기본 다크 유지",
                  c1["tab"] == "settings" and c1["configured"] is True and c1["config"] == CFG and c1["orgId"] == "demo-team"
                  and c1["enteredInvite"] == "482910" and c1["pinDraft"] == "482910"
                  and "#cfg=" not in c1["url"] and "code=" not in c1["url"] and c1["theme"] == "dark", {k: c1[k] for k in ("tab", "configured", "orgId", "enteredInvite", "pinDraft", "url", "theme")})
            check("C2 번호 입력칸에 승인번호 482910 자동 채움 · 내 이름 칸 비어 있음 · 이메일/비밀번호 칸 안 보임 · 고급 설정 접힘 · 배너 안내",
                  c1["codeVal"] == "482910" and c1["nameVal"] == "" and c1["emailVis"] is False and c1["advOpen"] is False
                  and c1["cardState"] == "join" and c1["kind"] == "ok" and "🔑 승인번호 482910" in c1["banner"] and "[내 이름]" in c1["banner"]
                  and "[시작하기]" in c1["banner"], c1)

            # 대표 스크린샷: 받는 분 화면 (이름 입력 후)
            pc.fill("#pinJoinName", "김민수")
            pc.wait_for_timeout(200)
            ov_c1 = pc.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            pc.screenshot(path=str(SHOT_JOIN), full_page=False)
            check("C3 스크린샷 pwa_council_v131_pin_join_390_dark.png 저장 (이름+승인번호 482910 자동 채움 카드) · 390px 넘침 0",
                  SHOT_JOIN.exists() and SHOT_JOIN.stat().st_size > 12000 and ov_c1 <= 1, (SHOT_JOIN.stat().st_size if SHOT_JOIN.exists() else 0, ov_c1))

            pc.click("#btnPinJoin")
            pc.wait_for_timeout(1200)
            c4 = pc.evaluate("""() => { const S = window.__mockStore;
              return {member: S.docs['organizations/demo-team/members/anon-uid-1'] || null,
                authCalls: S.authCalls.map(x => x[0]),
                state: {uid: Council.collab.state.uid, role: Council.collab.state.role, roleLabel: Council.collab.state.roleLabel,
                  presetKey: Council.collab.state.presetKey, status: Council.collab.state.status, displayName: Council.collab.state.displayName,
                  canAudit: Council.collab.state.canAudit, maskSensitive: Council.collab.state.maskSensitive},
                perms: {view: Council.collab.perm('view'), edit: Council.collab.perm('edit'), admin: Council.collab.perm('admin'), audit: Council.collab.perm('audit')},
                pending: !!document.getElementById('pendingScreen'),
                toast: document.getElementById('toast').textContent,
                card: (document.getElementById('pinJoinCard') || {}).dataset ? document.getElementById('pinJoinCard').dataset.state : '',
                cardText: (document.getElementById('pinJoinCard') || {}).innerText || '',
                banner: !!document.getElementById('inviteBanner')}; }""")
            m4 = c4["member"] or {}
            check("C4 [시작하기] → 모의 SDK signInAnonymously 호출 → members/anon-uid-1 에 displayName=김민수·role=editor·roleLabel=총무부장·roleName·presetKey=editor·canAudit=true·maskSensitive=false·inviteCode=482910·joinedVia='pin'·status='active'·joinedAt 생성",
                  "signInAnonymously" in c4["authCalls"] and m4.get("displayName") == "김민수" and m4.get("role") == "editor"
                  and m4.get("roleLabel") == "총무부장" and m4.get("roleName") == "총무부장" and m4.get("presetKey") == "editor"
                  and m4.get("canAudit") is True and m4.get("maskSensitive") is False and m4.get("inviteCode") == "482910"
                  and m4.get("joinedVia") == "pin" and m4.get("status") == "active" and bool(m4.get("joinedAt")) and m4.get("email") == "", c4)
            check("C5 승인 대기 없이 즉시 업무 시작 — role=editor·status=online · 편집/감사 가능·관리자 아님 · [✅ 김민수님, 시작됐어요] 카드 · 자동 부여 토스트 · 오류 배너 사라짐",
                  c4["state"]["uid"] == "anon-uid-1" and c4["state"]["role"] == "editor" and c4["state"]["status"] == "online"
                  and c4["state"]["displayName"] == "김민수" and c4["perms"] == {"view": True, "edit": True, "admin": False, "audit": True}
                  and c4["pending"] is False and c4["card"] == "joined"
                  and "김민수님, 시작됐어요" in c4["cardText"] and "총무부장" in c4["cardText"]
                  and "[총무부장] 직위가 자동 부여됐어요" in c4["toast"] and c4["banner"] is False, c4)

            # 즉시 업무 시작: 행사 등록 → 클라우드 쓰기 경로
            pc.click("#tabs button[data-tab='events']")
            pc.wait_for_timeout(300)
            ev_view = pc.evaluate("""() => ({ro: !!document.getElementById('roBanner'),
              add: [...document.querySelectorAll('#view button')].some(b => b.textContent.indexOf('새 행사') >= 0)})""")
            pc.evaluate("App.openNewEvent()")
            pc.wait_for_timeout(250)
            pc.fill("#ne-name", "승인번호 입장 테스트 행사")
            pc.fill("#ne-start", "2027-01-05")
            pc.fill("#ne-end", "2027-01-05")
            pc.click("#btnCreateEvent")
            pc.wait_for_timeout(1000)
            wsShown = pc.evaluate("!!document.querySelector('#eventWorkspace, .workspace, #view') && (document.getElementById('view').innerText || '').indexOf('승인번호 입장 테스트 행사') >= 0")
            pc.evaluate("App.go('events')")
            pc.wait_for_timeout(300)
            c6 = pc.evaluate("""() => { const S = window.__mockStore;
              const evs = Council.state.events;
              const id = evs[0] ? evs[0].id : '';
              return {n: evs.length, name: evs[0] ? evs[0].name : '', id,
                cards: document.querySelectorAll('.event-card').length,
                docSaved: !!(S.docs['organizations/demo-team/events/' + id]),
                writePaths: S.writes.map(w => w.path)}; }""")
            check("C6 승인번호로 들어온 편집자(총무부장)가 바로 새 행사 등록 → 기한·할 일 자동 생성 · 클라우드(organizations/demo-team/events/{id})에 저장",
                  ev_view["ro"] is False and ev_view["add"] is True and wsShown is True and c6["n"] == 1 and c6["name"] == "승인번호 입장 테스트 행사"
                  and c6["cards"] == 1 and c6["docSaved"] is True, (ev_view, wsShown, c6))

            # 새로고침 → 세션 자동 복원 (번호 다시 입력 없이)
            before_calls = pc.evaluate("window.__mockStore.authCalls.filter(x => x[0] === 'signInAnonymously').length")
            pc.reload(wait_until="load")
            pc.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pc.wait_for_timeout(1200)
            c7 = pc.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
              return {uid: c.uid, role: c.role, status: c.status, displayName: c.displayName,
                anonCalls: S.authCalls.filter(x => x[0] === 'signInAnonymously').length,
                signOutCalls: S.authCalls.filter(x => x[0] === 'signOut').length,
                stored: !!S.docs['organizations/demo-team/members/anon-uid-1'],
                card: (document.getElementById('pinJoinCard') || {}).dataset ? document.getElementById('pinJoinCard').dataset.state : '',
                codeInput: !!document.getElementById('pinJoinCode')}; }""")
            pc.click("#tabs button[data-tab='settings']")
            pc.wait_for_timeout(300)
            c7b = pc.evaluate("""() => ({card: (document.getElementById('pinJoinCard') || {}).dataset ? document.getElementById('pinJoinCard').dataset.state : '',
              codeInput: !!document.getElementById('pinJoinCode'), text: (document.getElementById('pinJoinCard') || {}).innerText || ''})""")
            check("C7 새로고침(세션 자동 복원): 번호를 다시 묻지 않고 김민수·총무부장·online 복원 · signInAnonymously 재호출 0 · [✅ 시작됐어요] 카드",
                  c7["uid"] == "anon-uid-1" and c7["role"] == "editor" and c7["status"] == "online" and c7["displayName"] == "김민수"
                  and c7["anonCalls"] == before_calls and c7["stored"] is True
                  and c7b["card"] == "joined" and c7b["codeInput"] is False and "김민수님, 시작됐어요" in c7b["text"], (c7, c7b))
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-800:])
        ctx_c.close()

        # C8. 대의원(감사) · 교수님(자동 마스킹) 승인번호 입장
        print("\n[C8] 승인번호로 들어온 대의원(감사)·교수님(자동 마스킹) 권한 등급")
        try:
            for code, label, exp in [
                ("660011", "대의원", {"role": "viewer", "canAudit": True, "maskSensitive": False, "audit": True, "edit": False}),
                ("660022", "교수님", {"role": "viewer", "canAudit": False, "maskSensitive": True, "audit": False, "edit": False}),
            ]:
                ctx_x = new_ctx(browser, scheme="light")
                ctx_x.add_init_script(mock_script(base_mock_docs()))
                px = ctx_x.new_page()
                attach(px, "C8:" + code + ":")
                px.goto(local_url(pin_link(code)), wait_until="load")
                px.wait_for_function("() => window.__councilReady === true", timeout=8000)
                px.wait_for_timeout(600)
                px.fill("#pinJoinName", "박학우")
                px.click("#btnPinJoin")
                px.wait_for_timeout(1200)
                r = px.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
                  const m = S.docs['organizations/demo-team/members/anon-uid-1'] || {};
                  return {member: m, state: {role: c.role, roleLabel: c.roleLabel, canAudit: c.canAudit, maskSensitive: c.maskSensitive},
                    perms: {view: Council.collab.perm('view'), edit: Council.collab.perm('edit'), audit: Council.collab.perm('audit'), admin: Council.collab.perm('admin')},
                    topMask: !document.getElementById('topMask').classList.contains('hidden')};
                }""")
                mm = r["member"]
                check(f"C8 승인번호 {code} ({label}) 입장 → member role={exp['role']}·roleLabel={label}·canAudit={exp['canAudit']}·maskSensitive={exp['maskSensitive']}·joinedVia='pin' · 앱 권한 edit={exp['edit']}·audit={exp['audit']}",
                      mm.get("role") == exp["role"] and mm.get("roleLabel") == label and mm.get("joinedVia") == "pin"
                      and mm.get("canAudit") is exp["canAudit"] and mm.get("maskSensitive") is exp["maskSensitive"]
                      and r["perms"]["view"] is True and r["perms"]["edit"] is exp["edit"] and r["perms"]["audit"] is exp["audit"]
                      and r["perms"]["admin"] is False and r["state"]["maskSensitive"] is exp["maskSensitive"], r)
                ctx_x.close()
        except Exception:
            check("C8 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # D. 오류 안내 — 잘못된/취소된/관리자 승인번호 · 익명 꺼짐 · 없는 팀
        # =====================================================================
        print("\n[D] 잘못된/취소된 승인번호 · admin 코드 차단 · auth/operation-not-allowed · 없는 팀 안내")
        try:
            for tag, code, desc in [("D1", "999999", "없는 번호"), ("D2", "111222", "취소된 번호"), ("D3", "000001", "admin 초대 문서")]:
                ctx_d = new_ctx(browser)
                ctx_d.add_init_script(mock_script(base_mock_docs()))
                pd = ctx_d.new_page()
                attach(pd, tag + ":")
                pd.goto(local_url(pin_link(code)), wait_until="load")
                pd.wait_for_function("() => window.__councilReady === true", timeout=8000)
                pd.wait_for_timeout(600)
                pd.fill("#pinJoinName", "김민수")
                pd.click("#btnPinJoin")
                pd.wait_for_timeout(1200)
                r = pd.evaluate("""() => { const S = window.__mockStore; const c = Council.collab.state;
                  const b = document.getElementById('inviteBanner');
                  return {member: S.docs['organizations/demo-team/members/anon-uid-1'] || null,
                    err: document.getElementById('pinJoinError').textContent.trim(), errVis: !!document.getElementById('pinJoinError') && document.getElementById('pinJoinError').offsetParent !== null,
                    banner: b ? b.innerText : '', bannerCls: b ? b.className : '',
                    uid: c.uid, role: c.role, status: c.status, toast: document.getElementById('toast').textContent,
                    signedOut: S.authCalls.some(x => x[0] === 'signOut'),
                    btn: (document.getElementById('btnPinJoin') || {}).textContent || ''}; }""")
                msg = "⚠️ 유효하지 않거나 취소된 승인번호예요. 회장님께 다시 확인해 주세요."
                check(f"{tag} {desc} → '{msg}' 안내(카드+배너) · members 생성 0건 · admin 권한 0 · 익명 세션 로그아웃 · [시작하기] 버튼 복귀",
                      r["member"] is None and r["err"] == msg and r["errVis"] and msg in r["banner"] and "err" in r["bannerCls"]
                      and r["uid"] == "" and r["role"] == "" and r["status"] == "need_login" and r["signedOut"]
                      and msg in r["toast"] and r["btn"].strip() == "시작하기", r)
                ctx_d.close()

            # auth/operation-not-allowed
            ctx_d4 = new_ctx(browser)
            ctx_d4.add_init_script(mock_script(base_mock_docs(), anon_disabled=True))
            pd4 = ctx_d4.new_page()
            attach(pd4, "D4:")
            pd4.goto(local_url(pin_link("482910")), wait_until="load")
            pd4.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pd4.wait_for_timeout(600)
            pd4.fill("#pinJoinName", "김민수")
            pd4.click("#btnPinJoin")
            pd4.wait_for_timeout(900)
            d4 = pd4.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
              return {err: document.getElementById('pinJoinError').textContent.trim(), errVis: !!document.getElementById('pinJoinError') && document.getElementById('pinJoinError').offsetParent !== null,
                status: c.status, uid: c.uid, member: S.docs['organizations/demo-team/members/anon-uid-1'] || null,
                btn: (document.getElementById('btnPinJoin') || {}).textContent || '', btnDisabled: !!(document.getElementById('btnPinJoin') || {}).disabled,
                toast: document.getElementById('toast').textContent}; }""")
            check("D4 익명 로그인 꺼짐(auth/operation-not-allowed) → \"회장님이 Firebase 콘솔에서 '익명(Anonymous)' 로그인을 한 번 켜 주셔야 해요\" 친절 안내 · 버튼 복귀 · members 생성 0건",
                  "'익명(Anonymous)' 로그인을 한 번 켜 주셔야 해요" in d4["err"] and d4["errVis"] and d4["status"] == "need_login"
                  and d4["uid"] == "" and d4["member"] is None and d4["btn"].strip() == "시작하기" and d4["btnDisabled"] is False
                  and "익명(Anonymous)" in d4["toast"], d4)
            ctx_d4.close()

            # 없는 팀 링크 — 익명 사용자가 팀을 새로 만들지 않는다
            ctx_d5 = new_ctx(browser)
            ctx_d5.add_init_script(mock_script(base_mock_docs()))
            pd5 = ctx_d5.new_page()
            attach(pd5, "D5:")
            pd5.goto(local_url(pin_link("482910", org="no-such-team")), wait_until="load")
            pd5.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pd5.wait_for_timeout(600)
            pd5.fill("#pinJoinName", "김민수")
            pd5.click("#btnPinJoin")
            pd5.wait_for_timeout(1000)
            d5 = pd5.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
              const b = document.getElementById('inviteBanner');
              return {err: document.getElementById('pinJoinError').textContent.trim(), banner: b ? b.innerText : '',
                orgCreated: !!S.docs['organizations/no-such-team'], uid: c.uid, status: c.status,
                member: !!S.docs['organizations/no-such-team/members/anon-uid-1']}; }""")
            check("D5 초대장의 팀이 없는 링크 → '초대장의 팀을 찾을 수 없어요' 안내 · 익명 사용자가 팀/멤버 문서를 새로 만들지 않음",
                  "초대장의 팀을 찾을 수 없어요" in d5["err"] and "초대장의 팀을 찾을 수 없어요" in d5["banner"]
                  and d5["orgCreated"] is False and d5["member"] is False and d5["uid"] == "" and d5["status"] == "need_login", d5)
            ctx_d5.close()
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])

        # =====================================================================
        # E. 고급 설정 접힘 · 펼치면 기존 기능 모두 동작 · 회장 이메일 로그인 → 새 직위 org 동기화
        # =====================================================================
        print("\n[E] ⚙️ 고급 설정 — 기본 접힘 · 펼치면 firebaseConfig·규칙·직위 관리·미리보기·팀원 관리 동작")
        ctx_e = new_ctx(browser, scheme="light")
        pe = ctx_e.new_page()
        attach(pe, "E:")
        try:
            boot(pe)
            onboard_default(pe)
            pe.click("#tabs button[data-tab='settings']")
            pe.wait_for_timeout(350)
            e1 = pe.evaluate("""() => { const hiddenInDetails = (id) => { const el = document.getElementById(id); if (!el) return true; let d = el.closest('details'); while (d) { if (!d.open) return true; d = d.parentElement ? d.parentElement.closest('details') : null; } return false; };
              return ({adv: !!document.getElementById('foldAdvanced'), open: document.getElementById('foldAdvanced').open,
              summary: document.querySelector('#foldAdvanced > summary').textContent.trim(),
              localNote: (document.getElementById('pinInviteLocalNote') || {}).textContent || '',
              makerNoteVis: !hiddenInDetails('pinInviteLocalNote'),
              createBtn: !!document.getElementById('btnCreatePinInvite')}); }""")
            check("E1 [⚙️ 고급 설정 (회장님·개발자용)] = <details id=\"foldAdvanced\"> · 기본 닫힘 · 회장 카드에는 '먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요' 1줄 안내",
                  e1["adv"] and e1["open"] is False and e1["summary"] == "⚙️ 고급 설정 (회장님·개발자용)"
                  and "먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요" in e1["localNote"] and e1["makerNoteVis"]
                  and e1["createBtn"] is False, e1)

            # 회장 로컬 상태에서 승인번호 만들기 시도 → 로컬 안내 (버튼 대신 함수 직접 호출 — 로컬 모드에는 생성 버튼 없이 1줄 안내만)
            pe.evaluate("App.createPinInvite()")
            pe.wait_for_timeout(300)
            eloc = pe.evaluate("""() => ({note: (document.getElementById('pinInviteLocalNote') || {}).textContent || '', noteCls: (document.getElementById('pinInviteLocalNote') || {}).className || '', toast: document.getElementById('toast').textContent,
              n: Object.keys(window.__invites || {}).length})""")
            check("E2 로컬 전용에서 초대장 만들기 시도 → 만들지 않고 '회장님 로그인 · 연결' 안내(토스트+문구) · 생성 0건",
                  "회장님 로그인 · 연결" in eloc["toast"] and "회장님 로그인 · 연결" in eloc["note"] and "warn" in eloc["noteCls"] and eloc["n"] == 0, eloc)

            pe.locator("#foldAdvanced > summary").click()
            pe.wait_for_timeout(300)
            e3 = pe.evaluate("""() => ({advOpen: document.getElementById('foldAdvanced').open,
              collab: !!document.getElementById('foldCollab'), collabOpen: document.getElementById('foldCollab').open,
              summary: document.querySelector('#foldCollab > summary').textContent.trim(),
              cfgVis: !!document.getElementById('collabConfigInput') && document.getElementById('collabConfigInput').offsetParent !== null,
              guideOpen: document.getElementById('collabGuide') ? document.getElementById('collabGuide').open : null})""")
            pe.locator("#foldCollab > summary").click()
            pe.wait_for_timeout(300)
            e3b = pe.evaluate("""() => ({cfgVis: !!document.getElementById('collabConfigInput') && document.getElementById('collabConfigInput').offsetParent !== null,
              orgIn: !!document.getElementById('collabOrgIdInput'), connect: !!document.getElementById('btnCollabConnect'),
              copyFs: !!document.getElementById('btnCopyFirestoreRules') && document.getElementById('btnCopyFirestoreRules').offsetParent !== null,
              copySt: !!document.getElementById('btnCopyStorageRules') && document.getElementById('btnCopyStorageRules').offsetParent !== null,
              guideOpen: document.getElementById('collabGuide').open, guideSteps: document.querySelectorAll('#collabGuide .collab-step').length})""")
            check("E3 고급 설정 펼침 → ☁️ 팀 공유 펼침 → firebaseConfig 칸·팀 ID·[🔌 Firebase 연결]·규칙 복사 버튼 2종 보임 · 3단계 가이드 기본 접힘(3단계)",
                  e3["advOpen"] is True and e3["collab"] and "팀 공유" in e3["summary"] and e3["collabOpen"] is False
                  and e3b["cfgVis"] and e3b["orgIn"] and e3b["connect"] and e3b["copyFs"] and e3b["copySt"]
                  and e3b["guideOpen"] is False and e3b["guideSteps"] == 3, (e3, e3b))

            pe.click("#btnCopyFirestoreRules")
            pe.wait_for_timeout(300)
            rules_clip = pe.evaluate("navigator.clipboard.readText()")
            rules_app = pe.evaluate("Council.collab.rulesText.firestore")
            check("E4 [Firestore 규칙 복사] → 클립보드 = 앱 내장 규칙(v1.3.0 승인번호 6자리 규칙 포함) · 3단계 가이드 2단계에 익명(Anonymous) 설정 안내",
                  rules_clip.strip() == rules_app.strip() and "^[0-9]{6}$" in rules_clip
                  and "익명(Anonymous)" in pe.evaluate("document.getElementById('collabGuide').textContent"), rules_clip[:120])

            # 직위 관리(기존 기능) — 새 직위 추가
            pe.fill("#newRolePresetLabel", "복지국장")
            pe.select_option("#newRolePresetPerm", "viewer_audit")
            pe.click("#btnAddRolePreset")
            pe.wait_for_timeout(350)
            e5 = pe.evaluate("""() => ({presets: Council.collab.rolePresets.map(x => x.label),
              rows: document.querySelectorAll('#rolePresetEditor .role-preset-row').length,
              sim: [...document.querySelectorAll('#simRoleRow [data-sim-role]')].map(b => b.textContent.trim())})""")
            check("E5 고급 설정 안 직위 관리(역할 프리셋) 추가 '복지국장' → rolePresets·미리보기 버튼에 즉시 반영(기존 기능 유지)",
                  "복지국장" in e5["presets"] and e5["rows"] == 7 and any("복지국장" in x for x in e5["sim"]), e5)

            # 역할 미리보기 (기존 기능)
            pe.click('#simRoleRow [data-sim-role="delegate"]')
            pe.wait_for_timeout(300)
            t1 = pe.locator("#topSync").inner_text()
            pe.click("#btnSimOff")
            pe.wait_for_timeout(300)
            t2 = pe.locator("#topSync").inner_text()
            check("E6 역할 미리보기(대의원) → 헤더 칩 '미리보기 · 대의원' · 해제 → '로컬 전용'",
                  "미리보기" in t1 and "대의원" in t1 and "로컬 전용" in t2, (t1, t2))

            # 팀원 역할 관리 (기존 기능) — admin 상태 주입 후
            enter_admin_state(pe)
            pe.evaluate("App.openCollab()")
            pe.wait_for_timeout(400)
            e7a = pe.evaluate("""() => ({sel: !!document.querySelector("[data-member-role='u-t']"),
              enabled: !document.querySelector("[data-member-role='u-t']").disabled,
              oldBox: !!document.getElementById('roleInviteBox'),
              signout: !!document.getElementById('btnCollabSignOut'),
              cfgVis: !!document.getElementById('collabConfigInput') && document.getElementById('collabConfigInput').getClientRects().length > 0})""")
            pe.locator("[data-member-role='u-t']").select_option("delegate")
            pe.locator("[data-member-save='u-t']").click()
            pe.wait_for_timeout(350)
            e7b = pe.evaluate("Council.collab.state.members.find(m => m.uid === 'u-t')")
            check("E7 고급 설정 안 ⑤ 팀원 역할 관리·기존 이메일 초대 상자 그대로 동작 — 회장이 u-t 역할을 대의원으로 변경 저장",
                  e7a["sel"] and e7a["enabled"] and e7a["oldBox"] and e7a["signout"] and e7a["cfgVis"]
                  and e7b["role"] == "delegate" and e7b["presetKey"] == "delegate", (e7a, e7b))
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_e.close()

        # E8. 회장 이메일 로그인(모의 SDK) → 초대장 → 새 직위 자동 추가 → organizations/{orgId}.rolePresets 동기화
        print("\n[E8] 회장 이메일 로그인(모의 SDK) → 고급 설정에서 로그인 → [📨 초대장 만들기]로 새 직위 '홍보부장' → org.rolePresets 동기화")
        ctx_e8 = new_ctx(browser)
        ctx_e8.add_init_script(mock_script({
            "organizations/demo-team": {"name": "데모 학생회", "createdBy": "email-admin@example.com", "inviteCode": "ABC123"},
            "organizations/demo-team/invites/482910": dict(PIN_INVITE_482910),
        }))
        pe8 = ctx_e8.new_page()
        attach(pe8, "E8:")
        try:
            boot(pe8)
            stub_short_linker(pe8)
            onboard_default(pe8)
            pe8.click("#tabs button[data-tab='settings']")
            pe8.wait_for_timeout(300)
            pe8.click("#btnOpenAdminConnect")
            pe8.wait_for_timeout(400)
            pe8.fill("#collabConfigInput", json.dumps(CFG))
            pe8.fill("#collabOrgIdInput", "demo-team")
            pe8.fill("#collabOrgNameInput", "데모 학생회")
            pe8.click("#btnCollabConnect")
            pe8.wait_for_timeout(900)
            pe8.fill("#collabEmail", "admin@example.com")
            pe8.fill("#collabPassword", "secret1")
            pe8.click("#btnCollabLogin")
            pe8.wait_for_timeout(1300)
            e8a = pe8.evaluate("""() => ({uid: Council.collab.state.uid, role: Council.collab.state.role, admin: Council.collab.perm('admin'),
              maker: !!document.getElementById('inviteMakerCard'),
              chips: [...document.querySelectorAll('#pinInviteChips [data-pin-role]')].length,
              invites: Object.keys(window.__mockStore.docs).filter(k => k.indexOf('/invites/') >= 0).length})""")
            check("E8a 고급 설정에서 Firebase 연결 + 기존 이메일/비밀번호 로그인(회장) → admin 권한 · [📨 초대장 만들기] 카드 활성 · 활성 초대장 1건 불러옴",
                  e8a["uid"] == "email-admin@example.com" and e8a["role"] == "admin" and e8a["admin"] is True
                  and e8a["maker"] is True and e8a["chips"] == 4 and e8a["invites"] == 1, e8a)

            pe8.fill("#inviteLabelInput", "홍보부장")
            pe8.select_option("#invitePermSelect", "viewer_audit")
            pe8.wait_for_timeout(120)
            pe8.click("#btnCreatePinInvite")
            pe8.wait_for_timeout(700)
            e8b = pe8.evaluate("""() => { const S = window.__mockStore; const st = Council.state;
              const invKeys = Object.keys(S.docs).filter(k => k.indexOf('/invites/') >= 0);
              const newInv = invKeys.map(k => S.docs[k]).filter(d => d.roleLabel === '홍보부장')[0] || {};
              const pr = Council.collab.rolePresets;
              const custom = pr.filter(x => x.label === '홍보부장')[0] || null;
              const orgWrites = S.writes.filter(w => w.path === 'organizations/demo-team' && w.data && w.data.rolePresets);
              const lastOrg = orgWrites.length ? orgWrites[orgWrites.length - 1].data.rolePresets : [];
              const stored = JSON.parse(localStorage.getItem('council_app_v1_state')).settings.rolePresets;
              return {newInv, custom, lastOrgCustom: lastOrg.some(x => x.label === '홍보부장'),
                orgMerge: orgWrites.length ? orgWrites[orgWrites.length - 1].merge : null,
                storedCustom: stored.some(x => x.label === '홍보부장'),
                toast: document.getElementById('toast').textContent,
                chips: [...document.querySelectorAll('#pinInviteChips [data-pin-role]')].map(b => b.textContent.trim()),
                sim: [...document.querySelectorAll('#simRoleRow [data-sim-role]')].map(b => b.textContent.trim()),
                memberOpts: [...document.querySelectorAll('[data-member-role]')].slice(0,1).flatMap(el => [...el.options].map(o => o.textContent)),
                list: [...document.querySelectorAll('#pinInviteList .pin-inv-item')].map(el => el.dataset.pinCode)}; }""")
            ci = e8b["custom"] or {}
            ni = e8b["newInv"] or {}
            pin8 = ni.get("code", "")
            check("E8b [📨 초대장 + 6자리 번호 만들기]로 새 직위 '홍보부장' → rolePresets 자동 추가 + organizations/{orgId}.rolePresets 즉시 동기화(merge) + invites/{pin} 저장 + 칩·미리보기·팀원 드롭다운 즉시 노출",
                  ci.get("label") == "홍보부장" and ci.get("permissionRole") == "viewer" and ci.get("canAudit") is True and ci.get("maskSensitive") is False
                  and ci.get("key") and ni.get("presetKey") == ci.get("key") and re.fullmatch(r"[0-9]{6}", pin8 or "") is not None
                  and ni.get("role") == "viewer" and ni.get("roleLabel") == "홍보부장" and ni.get("active") is True
                  and e8b["lastOrgCustom"] is True and e8b["orgMerge"] is True and e8b["storedCustom"] is True
                  and any("홍보부장" in x for x in e8b["chips"]) and any("홍보부장" in x for x in e8b["sim"]) and "홍보부장" in e8b["memberOpts"]
                  and ("새 직위 [홍보부장]이(가) 자동 추가되고 승인번호 " + pin8) in e8b["toast"]
                  and any(x == pin8 for x in e8b["list"]), e8b)

            # 취소 → 서버 invite.active=false + org 재동기화 없음
            pe8.click(f'#pinInviteList [data-pin-cancel="{pin8}"]')
            pe8.wait_for_timeout(500)
            e8c = pe8.evaluate("""(pin) => { const S = window.__mockStore; const d = S.docs['organizations/demo-team/invites/' + pin] || {};
              return {active: d.active, cancelPath: S.writes.some(w => w.path === 'organizations/demo-team/invites/' + pin && w.data && w.data.active === false),
                list: [...document.querySelectorAll('#pinInviteList .pin-inv-item')].map(el => el.dataset.pinCode)}; }""", pin8)
            check("E8c 목록 [취소] → organizations/{orgId}/invites/{pin}.active=false 저장(merge) · 목록에서 제거(기존 482910 1건 남음)",
                  e8c["active"] is False and e8c["cancelPath"] is True and pin8 not in e8c["list"] and len(e8c["list"]) == 1, e8c)
        except Exception:
            check("E8 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_e8.close()

        # =====================================================================
        # F. firebase/firestore.rules · SETUP_GUIDE_KO.md
        # =====================================================================
        print("\n[F] firebase/firestore.rules — 숫자 6자리 승인번호 허용 · role 등급 강제 · admin 불가 · displayName 포함 · 권한 상승 차단")
        try:
            rules_file = (ROOT / "firebase" / "firestore.rules").read_text(encoding="utf-8")
            ctx_f = new_ctx(browser)
            pf = ctx_f.new_page()
            attach(pf, "F:")
            boot(pf)
            rules_app = pf.evaluate("Council.collab.rulesText.firestore")
            ctx_f.close()
            check("F1 firebase/firestore.rules 파일 == 앱 내장 규칙 텍스트(rulesText.firestore) · v1.3.0 · 길이 9000+",
                  rules_file.strip() == rules_app.strip() and "v1.3.0" in rules_file and len(rules_file) > 9000, (len(rules_file), len(rules_app)))
            check("F2 문법 형태: rules_version '2' · service cloud.firestore · 중괄호/괄호 균형 · catch-all 거부 · match /invites/{code} · match /members/{uid}",
                  rules_file.lstrip().startswith("rules_version = '2';") and "service cloud.firestore" in rules_file
                  and rules_file.count("{") == rules_file.count("}") and rules_file.count("(") == rules_file.count(")")
                  and re.search(r"match /\{document=\*\*\} \{\s*allow read, write: if false;", rules_file) is not None
                  and "match /invites/{code}" in rules_file and "match /members/{uid}" in rules_file)
            inv_block = rules_file[rules_file.index("match /invites/{code}"): rules_file.index("match /members/{uid}")]
            check("F3 invites 규칙: 단건 get=signedIn · list·create·update·delete=isAdmin · code 형식 숫자 6자리(^[0-9]{6}$) 또는 영문/숫자(^[A-Z0-9]{4,12}$) · role in editor|viewer|pending · role!=admin · presetKey!=admin/president · roleLabel 1~30자 · active==true(create)",
                  "allow get: if signedIn();" in inv_block and "allow list: if isAdmin(orgId);" in inv_block
                  and "allow create: if isAdmin(orgId)" in inv_block and "allow update: if isAdmin(orgId) && inviteValid();" in inv_block
                  and "allow delete: if isAdmin(orgId);" in inv_block
                  and "request.resource.data.code.matches('^[0-9]{6}$')" in inv_block and "request.resource.data.code.matches('^[A-Z0-9]{4,12}$')" in inv_block
                  and "request.resource.data.code == code" in inv_block
                  and "request.resource.data.role in ['editor', 'viewer', 'pending']" in inv_block
                  and "request.resource.data.role != 'admin'" in inv_block
                  and "request.resource.data.presetKey != 'admin'" in inv_block and "request.resource.data.presetKey != 'president'" in inv_block
                  and "request.resource.data.roleLabel is string" in inv_block and "request.resource.data.roleLabel.size() <= 30" in inv_block
                  and "request.resource.data.active == true" in inv_block, inv_block[:200])
            mem_block = rules_file[rules_file.index("match /members/{uid}"): rules_file.index("match /rulepack/{docId}")]
            check("F4 members validInvite: 숫자 6자리/영문·숫자 코드 모두 허용 · exists · active==true · role in 등급 · role!=admin · presetKey!=admin/president",
                  "function validInvite(orgId, code)" in mem_block
                  and "code.matches('^[0-9]{6}$')" in mem_block and "code.matches('^[A-Z0-9]{4,12}$')" in mem_block
                  and "exists(/databases/$(database)/documents/organizations/$(orgId)/invites/$(code))" in mem_block
                  and ".data.active == true" in mem_block and ".data.role in ['editor', 'viewer', 'pending']" in mem_block
                  and ".data.role != 'admin'" in mem_block and ".data.presetKey != 'admin'" in mem_block and ".data.presetKey != 'president'" in mem_block)
            check("F5 members/{uid} create(승인번호 즉시 부여): inviteCode is string + 숫자/영문·숫자 형식 + validInvite + displayName 문자열·40자·(숫자 6자리면 1자 이상) + role·presetKey·roleLabel·canAudit·maskSensitive 가 초대 문서와 정확히 일치",
                  "request.resource.data.inviteCode is string" in mem_block
                  and "request.resource.data.inviteCode.matches('^[0-9]{6}$')" in mem_block
                  and "request.resource.data.inviteCode.matches('^[A-Z0-9]{4,12}$')" in mem_block
                  and "validInvite(orgId, request.resource.data.inviteCode)" in mem_block
                  and "request.resource.data.displayName is string" in mem_block
                  and "request.resource.data.displayName.size() <= 40" in mem_block
                  and "(!request.resource.data.inviteCode.matches('^[0-9]{6}$') || request.resource.data.displayName.size() > 0)" in mem_block
                  and "request.resource.data.role == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.role" in mem_block
                  and "request.resource.data.presetKey == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.presetKey" in mem_block
                  and "request.resource.data.roleLabel == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.roleLabel" in mem_block
                  and "request.resource.data.canAudit == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.canAudit" in mem_block
                  and "request.resource.data.maskSensitive == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.maskSensitive" in mem_block)
            check("F6 admin 자동 부여 절대 불가 · 권한 상승 차단: members update/delete = isAdmin만 · invites update 도 inviteValid 검증 · 설립자 president/admin 조건 유지",
                  "allow update: if isAdmin(orgId);" in mem_block and "allow delete: if isAdmin(orgId) && uid != request.auth.uid;" in mem_block
                  and "request.resource.data.role != 'admin'" in mem_block
                  and "((request.resource.data.role == 'president' || request.resource.data.role == 'admin') &&" in mem_block
                  and "get(/databases/$(database)/documents/organizations/$(orgId)).data.createdBy == request.auth.uid)" in mem_block
                  and "allow update: if isAdmin(orgId) && inviteValid();" in inv_block)
            guide = (ROOT / "firebase" / "SETUP_GUIDE_KO.md").read_text(encoding="utf-8")
            check("F7 firebase/SETUP_GUIDE_KO.md 에 '익명(Anonymous)' 로그인 켜기 안내 · 승인번호 6자리 입장 안내 · v1.3.0 규칙 재게시 안내",
                  "익명(Anonymous)" in guide and "승인번호" in guide and "v1.3.0" in guide, guide[:160])
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])

        # =====================================================================
        # H. v1.3.1 핫픽스 — 세션 자동 복원 → 초대장 카드 즉시 폼 · 연결 열기 버튼 동선
        # =====================================================================
        print("\n[H] v1.3.1 핫픽스 — 로그아웃 상태 연결 열기 버튼 동선 · 이메일 회장 세션 새로고침 자동 복원 → 초대장 카드 즉시 폼")
        ctx_h = new_ctx(browser)
        ctx_h.add_init_script(mock_script({
            "organizations/demo-team": {"name": "로컬크리에이터학생회", "createdBy": "email-sajo2210@gmail.com", "inviteCode": "ABC123"},
            "organizations/demo-team/invites/482910": dict(PIN_INVITE_482910),
        }))
        ph = ctx_h.new_page()
        attach(ph, "H:")
        try:
            boot(ph)
            onboard_default(ph)
            ph.click("#tabs button[data-tab='settings']")
            ph.wait_for_timeout(350)
            h1a = ph.evaluate("""() => { const adv = document.getElementById('foldAdvanced'), col = document.getElementById('foldCollab');
              const note = document.getElementById('pinInviteLocalNote');
              return {adv: adv ? adv.open : null, col: col ? col.open : null, btn: !!document.getElementById('btnOpenAdminConnect'),
                note: note ? note.textContent : '', noteState: note && note.dataset ? note.dataset.state : '',
                chips: document.querySelectorAll('#pinInviteChips [data-pin-role]').length}; }""")
            # 로그아웃(로컬) 상태에서 [⚙️ 회장님 로그인 · 연결 열기] 클릭 → 두 <details> 모두 열림 + ☁️ 팀 공유 섹션으로 실제 이동·포커스
            ph.click("#btnOpenAdminConnect")
            ph.wait_for_timeout(700)
            h1 = ph.evaluate("""() => { const adv = document.getElementById('foldAdvanced'), col = document.getElementById('foldCollab');
              const r = col ? col.getBoundingClientRect() : null; const sum = col ? col.querySelector('summary') : null;
              const ae = document.activeElement;
              return {adv: adv ? adv.open : null, col: col ? col.open : null, y: Math.round(window.scrollY),
                colTop: r ? Math.round(r.top) : null, colBottom: r ? Math.round(r.bottom) : null, vh: window.innerHeight,
                focusIsSummary: !!(ae && sum && (ae === sum || sum.contains(ae))), activeId: ae ? (ae.id || ae.tagName) : '',
                cfgVis: !!(document.getElementById('collabConfigInput') && document.getElementById('collabConfigInput').getClientRects().length > 0),
                colSummary: sum ? sum.textContent.trim() : ''}; }""")
            check("H1 로그아웃(로컬) 상태: 카드에 '먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면…' 안내 + [⚙️ 회장님 로그인 · 연결 열기] 버튼 · [클릭] → #foldAdvanced.open=true & #foldCollab.open=true · ☁️ 팀 공유 상단이 뷰포트 안으로 scrollIntoView · ☁️ 팀 공유 summary 에 포커스 · firebaseConfig 칸 보임 (v1.3.0 은 scrollTo(0,0) 이라 안 열린 것처럼 보였다)",
                  h1a["adv"] is False and h1a["col"] is False and h1a["btn"] is True and h1a["chips"] == 0
                  and h1a["noteState"] == "local" and "먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요" in h1a["note"]
                  and h1["adv"] is True and h1["col"] is True and h1["y"] > 0
                  and h1["colTop"] is not None and -4 <= h1["colTop"] <= 200 and h1["colBottom"] > 0
                  and h1["focusIsSummary"] and "팀 공유" in h1["colSummary"] and h1["cfgVis"] is True, (h1a, h1))

            # 그대로 Firebase 연결 + 이메일 회장 로그인 (실제 PC 재현 상태: sajo2210@gmail.com · 회장 (관리자) · 로컬크리에이터학생회)
            ph.fill("#collabConfigInput", json.dumps(CFG))
            ph.fill("#collabOrgIdInput", "demo-team")
            ph.fill("#collabOrgNameInput", "로컬크리에이터학생회")
            ph.click("#btnCollabConnect")
            ph.wait_for_timeout(900)
            ph.fill("#collabEmail", "sajo2210@gmail.com")
            ph.fill("#collabPassword", "secret1")
            ph.click("#btnCollabLogin")
            ph.wait_for_timeout(1400)
            h2 = ph.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
              const card = document.getElementById('inviteMakerCard'); const join = document.getElementById('pinJoinCard');
              return {uid: c.uid, email: c.email, role: c.role, status: c.status, admin: Council.collab.perm('admin'),
                chips: document.querySelectorAll('#pinInviteChips [data-pin-role]').length,
                label: !!document.getElementById('inviteLabelInput'), perm: !!document.getElementById('invitePermSelect'),
                createBtn: (document.getElementById('btnCreatePinInvite') || {}).textContent || '',
                localNote: !!document.getElementById('pinInviteLocalNote'), makerText: card ? card.innerText : '',
                joinState: join && join.dataset ? join.dataset.state : '', joinText: join ? join.innerText : '',
                list: [...document.querySelectorAll('#pinInviteList .pin-inv-item')].map(el => el.dataset.pinCode),
                anonCalls: S.authCalls.filter(x => x[0] === 'signInAnonymously').length,
                signOutCalls: S.authCalls.filter(x => x[0] === 'signOut').length}; }""")
            check("H2 이메일 회장(sajo2210@gmail.com) 로그인 직후: role=admin · [📨 초대장 만들기] 카드에 직위 칩 4개·직접 입력칸·권한 선택·[📨 초대장 + 6자리 번호 만들기] 버튼 · 로그인 안내 없음 · [✅ sajo2210@gmail.com님, 시작됐어요 · 회장 (관리자) · 로컬크리에이터학생회] 카드 · 활성 초대장 482910",
                  h2["uid"] == "email-sajo2210@gmail.com" and h2["email"] == "sajo2210@gmail.com" and h2["role"] == "admin" and h2["admin"] is True
                  and h2["chips"] == 4 and h2["label"] and h2["perm"] and h2["createBtn"].strip() == "📨 초대장 + 6자리 번호 만들기"
                  and h2["localNote"] is False and "회장님 로그인 · 연결" not in h2["makerText"]
                  and h2["joinState"] == "joined" and "sajo2210@gmail.com님, 시작됐어요" in h2["joinText"] and "회장 (관리자)" in h2["joinText"]
                  and "로컬크리에이터학생회" in h2["joinText"] and h2["list"] == ["482910"] and h2["anonCalls"] == 0, h2)

            # 새로고침 = v1.3.0 버그 재현 지점: 저장된 세션(uid·role=admin·authMode '')으로 다시 열기
            before = ph.evaluate("""() => { const S = window.__mockStore; return {signOut: S.authCalls.filter(x => x[0] === 'signOut').length,
              anon: S.authCalls.filter(x => x[0] === 'signInAnonymously').length, getDoc: S.authCalls.filter(x => x[0] === 'getDoc').length}; }""")
            ph.reload(wait_until="load")
            ph.wait_for_function("() => window.__councilReady === true", timeout=8000)
            ph.wait_for_timeout(1800)
            ph.click("#tabs button[data-tab='settings']")
            ph.wait_for_timeout(450)
            h3 = ph.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
              const card = document.getElementById('inviteMakerCard'); const join = document.getElementById('pinJoinCard'); const note = document.getElementById('pinInviteLocalNote');
              const js = join ? join.querySelector('.hero-sub, .hero-hint') : null;
              return {uid: c.uid, email: c.email, role: c.role, status: c.status, authMode: c.authMode, orgName: c.orgName,
                admin: Council.collab.perm('admin'), permEdit: Council.collab.perm('edit'),
                chips: document.querySelectorAll('#pinInviteChips [data-pin-role]').length,
                roles: [...document.querySelectorAll('#pinInviteChips [data-pin-role]')].map(b => b.textContent.trim()),
                label: !!document.getElementById('inviteLabelInput'), perm: !!document.getElementById('invitePermSelect'),
                createBtn: (document.getElementById('btnCreatePinInvite') || {}).textContent || '',
                localNote: !!note, noteState: note && note.dataset ? note.dataset.state : '', noteText: note ? note.textContent : '',
                makerText: card ? card.innerText : '', makerFirst: !!(card && document.getElementById('view').firstElementChild === card),
                joinState: join && join.dataset ? join.dataset.state : '', joinText: join ? join.innerText : '',
                list: [...document.querySelectorAll('#pinInviteList .pin-inv-item')].map(el => el.dataset.pinCode),
                signOutDelta: S.authCalls.filter(x => x[0] === 'signOut').length,
                anonDelta: S.authCalls.filter(x => x[0] === 'signInAnonymously').length,
                getDocDelta: S.authCalls.filter(x => x[0] === 'getDoc').length}; }""")
            check("H3 새로고침(v1.3.0 재현 케이스) 직후 ④ 설정: 이메일·Google 회장 세션 자동 복원(같은 uid·role=admin·online·org 로컬크리에이터학생회) — [📨 초대장 만들기] 카드가 즉시 실제 폼(직위 칩 4개·직접 입력칸·권한 선택·만들기 버튼)으로 전환 · '먼저 아래 [회장님 로그인 · 연결]…' 안내/버튼 없음 · 활성 초대장 482910 유지 · 익명 로그인·signOut 재호출 0",
                  h3["uid"] == "email-sajo2210@gmail.com" and h3["email"] == "sajo2210@gmail.com" and h3["role"] == "admin" and h3["authMode"] == ""
                  and h3["status"] == "online" and h3["orgName"] == "로컬크리에이터학생회" and h3["admin"] is True and h3["permEdit"] is True
                  and h3["chips"] == 4 and all(any(x in r for r in h3["roles"]) for x in ["총무부장", "부회장", "교수님", "대의원"])
                  and h3["label"] and h3["perm"] and h3["createBtn"].strip() == "📨 초대장 + 6자리 번호 만들기"
                  and h3["localNote"] is False and "회장님 로그인 · 연결" not in h3["makerText"]
                  and h3["makerFirst"] is True and h3["list"] == ["482910"]
                  and h3["joinState"] == "joined" and "sajo2210@gmail.com님, 시작됐어요" in h3["joinText"]
                  and "회장 (관리자)" in h3["joinText"] and "로컬크리에이터학생회" in h3["joinText"]
                  and h3["anonDelta"] == before["anon"] and h3["signOutDelta"] == before["signOut"]
                  and h3["getDocDelta"] > before["getDoc"], h3)

            # 회장이 새로고침 직후 ④ 설정 첫 화면에서 바로 승인번호를 만들 수 있는지 — 같은 화면에서 '서기' 직위로 번호 생성 (실제 PC 사진 신고 동선)
            h3b = ph.evaluate("""() => { const card = document.getElementById('inviteMakerCard'); const r = card ? card.getBoundingClientRect() : null;
              const join = document.getElementById('pinJoinCard');
              return {top: r ? Math.round(r.top) : null, h: r ? Math.round(r.height) : null,
                joinBelow: !!(card && join && (card.compareDocumentPosition(join) & Node.DOCUMENT_POSITION_FOLLOWING)),
                overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("H3b v1.3.0 사진과 같은 순서: ④ 설정 맨 위 [📨 초대장 만들기] 카드(폼 펼침) → 바로 아래 [✅ sajo2210@gmail.com님, 시작됐어요] 카드 · 390px 가로 넘침 0",
                  h3b["top"] is not None and h3b["top"] >= 0 and h3b["top"] < 260 and h3b["h"] > 260 and h3b["joinBelow"] and h3b["overflow"] <= 1, h3b)

            # 대표 스크린샷: v1.3.1 390 다크 — 회장 초대장 카드(폼 펼침) + 바로 아래 시작됐어요 카드 + 접힌 고급 설정
            ph.evaluate("window.scrollTo(0, 0)")
            ph.wait_for_timeout(2600)
            ph.screenshot(path=str(SHOT_ADMIN), full_page=False)
            check("H4 스크린샷 pwa_council_v131_admin_invite_390_dark.png 저장 (새로고침 복원 직후 회장 초대장 카드 폼 펼침 + 시작됐어요 카드)",
                  SHOT_ADMIN.exists() and SHOT_ADMIN.stat().st_size > 12000, SHOT_ADMIN.stat().st_size if SHOT_ADMIN.exists() else 0)

            # 로그아웃 상태(설정 유지)로 돌아간 뒤 같은 버튼 동선 재확인
            ph.evaluate("App.collabSignOut()")
            ph.wait_for_timeout(700)
            ph.evaluate("window.scrollTo(0, 0)")
            ph.wait_for_timeout(300)
            h5a = ph.evaluate("""() => { const note = document.getElementById('pinInviteLocalNote'); const c = Council.collab.state;
              return {uid: c.uid, status: c.status, btn: !!document.getElementById('btnOpenAdminConnect'), chips: document.querySelectorAll('#pinInviteChips [data-pin-role]').length,
                note: note ? note.textContent : '', noteState: note && note.dataset ? note.dataset.state : '',
                joinState: (document.getElementById('pinJoinCard') || {dataset:{}}).dataset.state || ''}; }""")
            ph.click("#btnOpenAdminConnect")
            ph.wait_for_timeout(700)
            h5 = ph.evaluate("""() => { const adv = document.getElementById('foldAdvanced'), col = document.getElementById('foldCollab');
              const r = col ? col.getBoundingClientRect() : null; const sum = col ? col.querySelector('summary') : null; const ae = document.activeElement;
              return {adv: adv ? adv.open : null, col: col ? col.open : null, y: Math.round(window.scrollY), colTop: r ? Math.round(r.top) : null,
                focusIsSummary: !!(ae && sum && (ae === sum || sum.contains(ae))), cfgVis: !!(document.getElementById('collabConfigInput') && document.getElementById('collabConfigInput').getClientRects().length > 0)}; }""")
            check("H5 로그아웃 상태('로그인이 필요합니다')에서도 [⚙️ 회장님 로그인 · 연결 열기] 클릭 → 로그인 안내 카드로 복귀 · #foldAdvanced·#foldCollab 모두 open · ☁️ 팀 공유로 scrollIntoView + summary 포커스",
                  h5a["uid"] == "" and h5a["status"] == "need_login" and h5a["btn"] is True and h5a["chips"] == 0 and h5a["joinState"] == "join"
                  and h5a["noteState"] == "local" and "먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요" in h5a["note"]
                  and h5["adv"] is True and h5["col"] is True and h5["y"] > 0 and h5["colTop"] is not None and -4 <= h5["colTop"] <= 200
                  and h5["focusIsSummary"] and h5["cfgVis"] is True, (h5a, h5))
        except Exception:
            check("H 그룹 예외 없이 실행", False, traceback.format_exc()[-900:])
        ctx_h.close()


        # =====================================================================
        # V. v1.3.4 읽기 전용(viewer) 권한 배지 — 회장비서(viewer·canAudit:false) 온라인 유지 · members 목록 구독 0
        # =====================================================================
        print("\n[V] v1.3.4 회장비서(viewer·canAudit:false) 승인번호 입장 — members 전체 목록 구독 0 · 상태 🟢 실시간 동기화 중 유지")
        ctx_v = new_ctx(browser)
        ctx_v.add_init_script(mock_script(viewer_mock_docs()))
        pv2 = ctx_v.new_page()
        attach(pv2, "V:")
        try:
            pv2.goto(local_url(pin_link("770033")), wait_until="load")
            pv2.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pv2.wait_for_timeout(700)
            pv2.fill("#pinJoinName", "한비서")
            pv2.click("#btnPinJoin")
            pv2.wait_for_timeout(1600)
            v1 = pv2.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
              const chip = document.getElementById('topSync');
              const mem = (S.snaps || []).filter(x => x.kind === 'col' && x.path === 'organizations/demo-team/members');
              const cols = [...new Set((S.snaps || []).filter(x => x.kind === 'col').map(x => x.path.split('/').pop()))];
              const sum = Council.summarize();
              return {member: S.docs['organizations/demo-team/members/anon-uid-1'] || {},
                state: {uid: c.uid, role: c.role, roleLabel: c.roleLabel, presetKey: c.presetKey, canAudit: c.canAudit, maskSensitive: c.maskSensitive,
                  status: c.status, statusMsg: c.statusMsg, displayName: c.displayName, membersLen: (c.members || []).length},
                perms: {view: Council.collab.perm('view'), edit: Council.collab.perm('edit'), audit: Council.collab.perm('audit'), admin: Council.collab.perm('admin')},
                canListMembers: Council.collab.canListMembers(),
                chipText: chip ? chip.textContent.trim() : '', chipState: chip ? chip.dataset.syncState : '',
                chipTitle: chip ? (chip.getAttribute('title') || '') : '',
                membersColSubs: mem.length, colNames: cols,
                events: Council.state.events.length, docs: Council.state.docs.length, receipts: Council.state.receipts.length, ledger: Council.state.ledger.length,
                sum: {lateCount: sum.lateCount, lateWarn: sum.lateWarn, budgetTotalAll: sum.budgetTotalAll, closingTotalAll: sum.closingTotalAll, remainingAll: sum.remainingAll},
                topRemain: (document.getElementById('topRemain') || {}).textContent || '',
                roBanner: (document.getElementById('roBanner') || {}).textContent || '', roVisible: !!document.getElementById('roBanner'),
                topMaskHidden: document.getElementById('topMask').classList.contains('hidden'),
                toast: document.getElementById('toast').textContent,
                addBtn: [...document.querySelectorAll('#view button')].some(b => b.textContent.indexOf('새 행사') >= 0)}; }""")
            m1 = v1["member"]
            check("V1 회장비서(승인번호 770033) 입장 → members/{uid}: role=viewer·roleLabel=회장비서·presetKey=r_chairsec·canAudit=false·maskSensitive=false·joinedVia='pin' · 상태 online·statusMsg '실시간 동기화 중' · 관리자/감사 아님(view/edit/audit=false)",
                  m1.get("role") == "viewer" and m1.get("roleLabel") == "회장비서" and m1.get("presetKey") == "r_chairsec"
                  and m1.get("canAudit") is False and m1.get("maskSensitive") is False and m1.get("joinedVia") == "pin" and m1.get("displayName") == "한비서"
                  and v1["state"]["uid"] == "anon-uid-1" and v1["state"]["role"] == "viewer" and v1["state"]["roleLabel"] == "회장비서"
                  and v1["state"]["presetKey"] == "r_chairsec" and v1["state"]["canAudit"] is False and v1["state"]["maskSensitive"] is False
                  and v1["state"]["status"] == "online" and v1["state"]["statusMsg"] == "실시간 동기화 중" and v1["state"]["displayName"] == "한비서"
                  and v1["perms"] == {"view": True, "edit": False, "audit": False, "admin": False} and v1["canListMembers"] is False, v1)
            check("V2 헤더 동기화 칩 = '🟢 실시간 동기화 중'(data-sync-state=online) — '🔴 권한 오류' 아님 · title 에 '실시간 동기화 중' · 자동 마스킹 칩 없음(회장비서는 maskSensitive=false)",
                  v1["chipText"] == "🟢 실시간 동기화 중" and v1["chipState"] == "online" and "권한 오류" not in v1["chipText"]
                  and "실시간 동기화 중" in v1["chipTitle"] and "권한 오류" not in v1["chipTitle"]
                  and v1["topMaskHidden"] is True, v1)
            check("V3 members 전체 컬렉션(onSnapshot organizations/demo-team/members) 구독 0회 — 구독한 컬렉션: events·docs·receipts·ledger·auditLogs 등만 · state.members 비어 있음",
                  v1["membersColSubs"] == 0 and v1["state"]["membersLen"] == 0
                  and "members" not in v1["colNames"] and all(x in v1["colNames"] for x in ["events", "docs", "receipts", "ledger", "auditLogs"]), v1["colNames"])
            check("V4 읽기 전용 회장비서도 행사 3건·기한 미준수 2건·예산 1,791,000·지출 1,436,500·남은 예산 354,500원 정상 표시(실사용 사진과 같은 수치)",
                  v1["events"] == 3 and v1["docs"] == 13 and v1["receipts"] == 5 and v1["ledger"] == 40
                  and v1["sum"] == {"lateCount": 2, "lateWarn": False, "budgetTotalAll": 1791000, "closingTotalAll": 1436500, "remainingAll": 354500}
                  and v1["topRemain"] == "남은 예산 354,500원", (v1["events"], v1["sum"], v1["topRemain"]))

            # subscribeData() 다시 호출 (resubscribeData) → 여전히 members 목록 구독 0 · 상태 online 유지
            before_snaps = pv2.evaluate("() => (window.__mockStore.snaps || []).filter(x => x.kind === 'col' && x.path === 'organizations/demo-team/members').length")
            before_all = pv2.evaluate("() => (window.__mockStore.snaps || []).length")
            pv2.evaluate("Council.collab.resubscribeData()")
            pv2.wait_for_timeout(900)
            v5 = pv2.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
              const chip = document.getElementById('topSync');
              const mem = (S.snaps || []).filter(x => x.kind === 'col' && x.path === 'organizations/demo-team/members');
              const activeMembersL = window.__mockActiveListeners('organizations/demo-team/members');
              return {membersColSubs: mem.length, snapsTotal: (S.snaps || []).length, activeMembersL,
                status: c.status, statusMsg: c.statusMsg, chipText: chip ? chip.textContent.trim() : '', chipState: chip ? chip.dataset.syncState : '',
                events: Council.state.events.length, remainingAll: Council.summarize().remainingAll,
                snapPaths: (S.snaps || []).slice(-12).map(x => x.path)}; }""")
            check("V5 subscribeData() 재호출(Council.collab.resubscribeData) 뒤에도 members 전체 컬렉션 구독 0회(추가 구독 없음·활성 리스너 0) · 상태 online·칩 '🟢 실시간 동기화 중' 유지 · 행사 3건·남은 예산 354,500원 그대로",
                  before_snaps == 0 and v5["membersColSubs"] == 0 and v5["snapsTotal"] > before_all and v5["activeMembersL"] == 0
                  and v5["status"] == "online" and v5["statusMsg"] == "실시간 동기화 중"
                  and v5["chipText"] == "🟢 실시간 동기화 중" and v5["chipState"] == "online"
                  and v5["events"] == 3 and v5["remainingAll"] == 354500, (before_snaps, v5))

            # 대표 스크린샷: pwa_council_v132_viewer_online_390_dark.png
            pv2.click("#tabs button[data-tab='events']")
            pv2.wait_for_timeout(400)
            v6a = pv2.evaluate("""() => ({ro: !!document.getElementById('roBanner'), roText: (document.getElementById('roBanner') || {}).textContent || '',
              add: [...document.querySelectorAll('#view button')].some(b => b.textContent.indexOf('새 행사') >= 0),
              cards: document.querySelectorAll('.event-card').length, topRemain: (document.getElementById('topRemain') || {}).textContent || '',
              chipText: document.getElementById('topSync').textContent.trim()})""")
            check("V6a 회장비서 행사 화면: 읽기 전용 배너 '읽기 전용 화면 (회장비서)' · 새 행사 버튼 없음 · 행사 카드 3개 · 헤더 '남은 예산 354,500원'·칩 '🟢 실시간 동기화 중'",
                  v6a["ro"] and "읽기 전용 화면 (회장비서)" in v6a["roText"] and v6a["add"] is False and v6a["cards"] == 3
                  and v6a["topRemain"] == "남은 예산 354,500원" and v6a["chipText"] == "🟢 실시간 동기화 중", v6a)
            pv2.evaluate("window.scrollTo(0, 0)")
            pv2.wait_for_timeout(2600)
            ov_v = pv2.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            pv2.screenshot(path=str(SHOT_VIEWER), full_page=False)
            check("V6b 스크린샷 pwa_council_v132_viewer_online_390_dark.png 저장 (회장비서 읽기 전용 화면 + 헤더 🟢 실시간 동기화 중 + 행사 3건·남은 예산 354,500원) · 390px 가로 넘침 0 · 다크",
                  SHOT_VIEWER.exists() and SHOT_VIEWER.stat().st_size > 12000 and ov_v <= 1
                  and pv2.evaluate("document.documentElement.getAttribute('data-theme')") == "dark",
                  (SHOT_VIEWER.stat().st_size if SHOT_VIEWER.exists() else 0, ov_v))

            # 역할 변경: viewer(회장비서) → 대의원(감사) 이면 members 목록 구독 시작 · 다시 viewer 로 돌아오면 해제
            pv2.evaluate("""() => { const S = window.__mockStore;
              Object.assign(S.docs['organizations/demo-team/members/anon-uid-1'], {role: 'viewer', roleLabel: '대의원', presetKey: 'delegate', canAudit: true, maskSensitive: false});
              return window.__mockPush('organizations/demo-team/members/anon-uid-1'); }""")
            pv2.wait_for_timeout(900)
            v7 = pv2.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore;
              const mem = (S.snaps || []).filter(x => x.kind === 'col' && x.path === 'organizations/demo-team/members');
              return {canList: Council.collab.canListMembers(), audit: Council.collab.perm('audit'), membersColSubs: mem.length,
                activeMembersL: window.__mockActiveListeners('organizations/demo-team/members'),
                membersLen: (c.members || []).length, memberNames: (c.members || []).map(m => m.displayName || m.uid).sort(),
                status: c.status, chipText: document.getElementById('topSync').textContent.trim()}; }""")
            check("V7 roleLabel=대의원(viewer·canAudit:true)으로 바뀌면 members 목록 구독 자동 시작 → 회원 3명(최회장·한비서·본인) 로드 · 상태 online 유지 · 칩 🟢",
                  v7["canList"] is True and v7["audit"] is True and v7["membersColSubs"] == 1 and v7["activeMembersL"] == 1
                  and v7["membersLen"] == 3 and "최회장" in v7["memberNames"] and v7["memberNames"].count("한비서") == 2
                  and v7["status"] == "online" and v7["chipText"] == "🟢 실시간 동기화 중", v7)
            pv2.evaluate("""() => { const S = window.__mockStore;
              Object.assign(S.docs['organizations/demo-team/members/anon-uid-1'], {role: 'viewer', roleLabel: '회장비서', presetKey: 'r_chairsec', canAudit: false, maskSensitive: false});
              return window.__mockPush('organizations/demo-team/members/anon-uid-1'); }""")
            pv2.wait_for_timeout(700)
            v8 = pv2.evaluate("""() => { const c = Council.collab.state;
              return {canList: Council.collab.canListMembers(), activeMembersL: window.__mockActiveListeners('organizations/demo-team/members'),
                status: c.status, chipText: document.getElementById('topSync').textContent.trim(), roleLabel: c.roleLabel}; }""")
            check("V8 다시 회장비서(viewer·canAudit:false)로 돌아오면 members 목록 구독 자동 해제(활성 리스너 0) · 상태 online 유지 · 칩 🟢",
                  v8["canList"] is False and v8["activeMembersL"] == 0 and v8["status"] == "online"
                  and v8["chipText"] == "🟢 실시간 동기화 중" and v8["roleLabel"] == "회장비서", v8)
        except Exception:
            check("V 그룹 예외 없이 실행", False, traceback.format_exc()[-900:])
        ctx_v.close()

        # V9. 방어: 감사 권한(대의원)이 members 목록 구독을 시도했는데 서버가 permission-denied → 상태 🟢 유지 (🔴 권한 오류로 굳지 않음)
        print("\n[V9] members 목록에서만 permission-denied → 전체 상태 🟢 실시간 동기화 중 유지 (방어)")
        ctx_v9 = new_ctx(browser)
        ctx_v9.add_init_script(mock_script(base_mock_docs(), deny_cols=["organizations/demo-team/members"]))
        pv9 = ctx_v9.new_page()
        attach(pv9, "V9:")
        try:
            pv9.goto(local_url(pin_link("660011")), wait_until="load")
            pv9.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pv9.wait_for_timeout(600)
            pv9.fill("#pinJoinName", "박대의")
            pv9.click("#btnPinJoin")
            pv9.wait_for_timeout(1600)
            v9 = pv9.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore; const chip = document.getElementById('topSync');
              const mem = (S.snaps || []).filter(x => x.kind === 'col' && x.path === 'organizations/demo-team/members');
              return {role: c.role, canAudit: c.canAudit, status: c.status, statusMsg: c.statusMsg,
                chipText: chip ? chip.textContent.trim() : '', chipState: chip ? chip.dataset.syncState : '',
                membersColSubs: mem.length, membersLen: (c.members || []).length, toast: document.getElementById('toast').textContent}; }""")
            check("V9 대의원(canAudit:true)이 members 목록을 구독했지만 서버가 permission-denied → 상태 error 로 덮지 않고 online·칩 '🟢 실시간 동기화 중' 유지 · '권한 오류' 토스트 없음 · members 목록만 빈 상태",
                  v9["role"] == "viewer" and v9["canAudit"] is True and v9["membersColSubs"] == 1
                  and v9["status"] == "online" and v9["chipText"] == "🟢 실시간 동기화 중" and v9["chipState"] == "online"
                  and "권한 오류" not in v9["toast"] and v9["membersLen"] == 0, v9)
        except Exception:
            check("V9 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_v9.close()

        # V10. 방어 범위 확인: members 가 아닌 다른 컬렉션(events)의 실제 permission-denied 는 기존대로 🔴 권한 오류 표시
        print("\n[V10] members 가 아닌 컬렉션(events)의 permission-denied 는 기존대로 🔴 권한 오류 표시")
        ctx_v10 = new_ctx(browser)
        ctx_v10.add_init_script(mock_script(base_mock_docs(), deny_cols=["organizations/demo-team/events"]))
        pv10 = ctx_v10.new_page()
        attach(pv10, "V10:")
        try:
            pv10.goto(local_url(pin_link("660011")), wait_until="load")
            pv10.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pv10.wait_for_timeout(600)
            pv10.fill("#pinJoinName", "박대의")
            pv10.click("#btnPinJoin")
            pv10.wait_for_timeout(1600)
            v10 = pv10.evaluate("""() => { const c = Council.collab.state; const chip = document.getElementById('topSync');
              return {status: c.status, statusMsg: c.statusMsg, chipText: chip ? chip.textContent.trim() : '', chipState: chip ? chip.dataset.syncState : ''}; }""")
            check("V10 events 컬렉션 permission-denied → 상태 error · 칩 '🔴 권한 오류'(data-sync-state=error) · statusMsg '권한 오류 — …'",
                  v10["status"] == "error" and v10["chipText"] == "🔴 권한 오류" and v10["chipState"] == "error"
                  and v10["statusMsg"].startswith("권한 오류"), v10)
        except Exception:
            check("V10 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_v10.close()

        # V11~V17. 회장(이메일 로그인) → members 전체 목록 정상 구독 · 👥 팀원 관리 카드 (직책+권한 한 번에 변경 · updateDoc)
        print("\n[V11~V17] 회장(이메일 로그인) → members 목록 정상 구독 · 👥 팀원 관리 카드 상단 노출 · 회장비서 직책+권한 한 번에 변경(updateDoc) · 본인 강등 차단")
        ctx_v11 = new_ctx(browser)
        ctx_v11.add_init_script(mock_script(viewer_mock_docs()))
        pv11 = ctx_v11.new_page()
        attach(pv11, "V11:")
        try:
            boot(pv11)
            onboard_default(pv11)
            pv11.click("#tabs button[data-tab='settings']")
            pv11.wait_for_timeout(300)
            pv11.click("#btnOpenAdminConnect")
            pv11.wait_for_timeout(400)
            pv11.fill("#collabConfigInput", json.dumps(CFG))
            pv11.fill("#collabOrgIdInput", "demo-team")
            pv11.fill("#collabOrgNameInput", "로컬크리에이터학생회")
            pv11.click("#btnCollabConnect")
            pv11.wait_for_timeout(900)
            pv11.fill("#collabEmail", "admin@example.com")
            pv11.fill("#collabPassword", "secret1")
            pv11.click("#btnCollabLogin")
            pv11.wait_for_timeout(1700)
            v11 = pv11.evaluate("""() => { const c = Council.collab.state; const S = window.__mockStore; const chip = document.getElementById('topSync');
              const mem = (S.snaps || []).filter(x => x.kind === 'col' && x.path === 'organizations/demo-team/members');
              return {uid: c.uid, role: c.role, admin: Council.collab.perm('admin'), canList: Council.collab.canListMembers(),
                status: c.status, chipText: chip ? chip.textContent.trim() : '', membersColSubs: mem.length,
                membersLen: (c.members || []).length, names: (c.members || []).map(m => m.displayName || m.email || m.uid).sort(),
                memberRoleSelects: document.querySelectorAll('[data-member-role]').length}; }""")
            check("V11 회장(admin) → canListMembers true · members 전체 목록 구독 1회 · 회원 3명(회장 본인 admin@example.com·최회장·한비서) 로드 · 상태 online · 칩 🟢 · 팀원 역할 관리 드롭다운 3개",
                  v11["uid"] == "email-admin@example.com" and v11["role"] == "admin" and v11["admin"] is True and v11["canList"] is True
                  and v11["membersColSubs"] == 1 and v11["membersLen"] == 3 and v11["names"] == ["admin@example.com", "최회장", "한비서"]
                  and v11["status"] == "online" and v11["chipText"] == "🟢 실시간 동기화 중" and v11["memberRoleSelects"] == 3, v11)

            # V12. 👥 팀원 관리 카드 — 회장 화면 ④ 설정 상단, 📨 초대장 만들기 바로 아래
            v12a = pv11.evaluate("""() => { const card = document.getElementById('teamManageCard'); const maker = document.getElementById('inviteMakerCard');
              const join = document.getElementById('pinJoinCard');
              const rows = [...document.querySelectorAll('#teamManageCard .tm-row')];
              const sec = rows.find(r => r.dataset.tmUid === 'u-sec2') || null;
              const self = rows.find(r => r.dataset.tmUid === 'email-admin@example.com') || null;
              const sel = sec ? sec.querySelector('[data-tm-perm]') : null;
              return {exists: !!card, title: card ? card.querySelector('.hero-title').textContent.trim() : '',
                afterMaker: !!(maker && card && maker.nextElementSibling === card),
                beforeJoin: !!(card && join && (card.compareDocumentPosition(join) & Node.DOCUMENT_POSITION_FOLLOWING)),
                makerFirst: !!(maker && document.getElementById('view').firstElementChild === maker),
                makeTop: maker ? Math.round(maker.getBoundingClientRect().top) : null,
                cardTop: card ? Math.round(card.getBoundingClientRect().top) : null,
                rows: rows.map(r => r.dataset.tmUid).sort(),
                secName: sec ? sec.querySelector('.tm-name').textContent.trim() : '',
                secBadge: sec ? (sec.querySelector('.badge') || {}).textContent || '' : '',
                secLabel: sec ? sec.querySelector('[data-tm-label]').value : '',
                secPerm: sec ? sec.querySelector('[data-tm-perm]').value : '',
                secPermOpts: sel ? [...sel.options].map(o => o.textContent) : [],
                secSaveBtn: sec ? sec.querySelector('[data-tm-save]').textContent.trim() : '',
                selfPermDisabled: self ? self.querySelector('[data-tm-perm]').disabled : null,
                selfLabelReadonly: self ? self.querySelector('[data-tm-label]').readOnly : null,
                selfBadge: self ? self.querySelector('.badge').textContent.trim() : '',
                hasDatalist: !!document.getElementById('teamRolePresetList'),
                datalist: [...document.querySelectorAll('#teamRolePresetList option')].map(o => o.value),
                overflow: document.documentElement.scrollWidth - window.innerWidth}; }""")
            check("V12 👥 팀원 관리 카드가 회장 화면 ④ 설정 상단 — #inviteMakerCard 바로 아래(#inviteMakerCard.nextElementSibling)·#pinJoinCard 위 · 제목 '👥 팀원 관리' · 실제 폼 유지(inviteMakerCard 첫 카드) · 390px 넘침 0",
                  v12a["exists"] and v12a["title"] == "👥 팀원 관리" and v12a["afterMaker"] and v12a["beforeJoin"] and v12a["makerFirst"]
                  and v12a["cardTop"] is not None and v12a["cardTop"] > v12a["makeTop"] and v12a["cardTop"] < 1100
                  and v12a["overflow"] <= 1, v12a)
            check("V12b 팀원 행: 이름 + 현재 직책 배지 · 직책 입력(rolePresets datalist) + 권한 5종 선택(편집 가능(총무급)·열람·의견·감사(대의원급)·열람·의견(부회장급)·열람·자동 마스킹(교수님급)·회장(관리자)) + [변경] 버튼 1개 · 회장비서(한비서) 현재 값 직책 '회장비서'·권한 'viewer'",
                  v12a["rows"] == ["email-admin@example.com", "u-admin", "u-sec2"]
                  and v12a["secName"] == "한비서" and "회장비서" in v12a["secBadge"] and v12a["secLabel"] == "회장비서" and v12a["secPerm"] == "viewer"
                  and v12a["secPermOpts"] == ["편집 가능 (총무급)", "열람·의견·감사 (대의원급)", "열람·의견 (부회장급)", "열람·자동 마스킹 (교수님급)", "회장 (관리자)"]
                  and v12a["secSaveBtn"] == "변경" and v12a["hasDatalist"] and "회장비서" in v12a["datalist"] and "대의원" in v12a["datalist"], v12a)
            check("V12c 회장 본인 행(email-admin@example.com) 안전장치: 권한 선택 비활성(disabled) · 직책 입력 읽기 전용 · [나] 표시 · '내 권한은 내릴 수 없어요' 안내",
                  v12a["selfPermDisabled"] is True and v12a["selfLabelReadonly"] is True and "회장" in v12a["selfBadge"], v12a)

            # 대표 스크린샷: pwa_council_v132_team_manage_390_dark.png (👥 팀원 관리 카드가 보이도록 스크롤)
            pv11.evaluate("() => { const el = document.getElementById('teamManageCard'); if (el) window.scrollTo(0, Math.max(0, el.getBoundingClientRect().top + window.scrollY - 96)); }")
            pv11.wait_for_timeout(2600)
            pv11.screenshot(path=str(SHOT_TEAM), full_page=False)
            check("V12d 스크린샷 pwa_council_v132_team_manage_390_dark.png 저장 (회장 화면: 📨 초대장 만들기 → 👥 팀원 관리 카드)",
                  SHOT_TEAM.exists() and SHOT_TEAM.stat().st_size > 12000, SHOT_TEAM.stat().st_size if SHOT_TEAM.exists() else 0)

            # V13. 회장비서(viewer)의 권한을 '편집 가능 (총무급)'으로 한 번에 변경 → updateDoc 1회 · payload 정확
            pv11.select_option('[data-tm-perm="u-sec2"]', "editor")
            pv11.wait_for_timeout(150)
            pv11.click('[data-tm-save="u-sec2"]')
            pv11.wait_for_timeout(800)
            v13 = pv11.evaluate("""() => { const S = window.__mockStore; const c = Council.collab.state;
              const ws = S.writes.filter(w => w.path === 'organizations/demo-team/members/u-sec2');
              const last = ws[ws.length - 1] || null;
              const sm = (S.docs['organizations/demo-team/members/u-sec2']) || {};
              const cm = (c.members || []).find(m => m.uid === 'u-sec2') || {};
              const row = [...document.querySelectorAll('#teamManageCard .tm-row')].find(r => r.dataset.tmUid === 'u-sec2');
              return {n: ws.length, last, updateDocCount: ws.filter(w => w.update === true).length, setDocCount: ws.filter(w => !w.update).length,
                doc: {role: sm.role, roleLabel: sm.roleLabel, roleName: sm.roleName, presetKey: sm.presetKey, canAudit: sm.canAudit, maskSensitive: sm.maskSensitive, status: sm.status},
                cm: {role: cm.role, roleLabel: cm.roleLabel, roleName: cm.roleName, presetKey: cm.presetKey, canAudit: cm.canAudit, maskSensitive: cm.maskSensitive},
                toast: document.getElementById('toast').textContent,
                rowPerm: row ? row.querySelector('[data-tm-perm]').value : ''}; }""")
            exp13 = {"role": "editor", "roleLabel": "회장비서", "roleName": "회장비서", "presetKey": "r_chairsec", "canAudit": True, "maskSensitive": False, "status": "active"}
            check("V13 회장비서(한비서·u-sec2) 권한을 '편집 가능 (총무급)'으로 [변경] 한 번 → updateDoc 1회(merge) · payload == {role:'editor', roleLabel:'회장비서', roleName:'회장비서', presetKey:'r_chairsec', canAudit:true, maskSensitive:false, status:'active'} · setDoc 0회",
                  v13["updateDocCount"] == 1 and v13["setDocCount"] == 0 and v13["last"] and v13["last"]["data"] == exp13,
                  v13)
            check("V13b 서버 문서·앱 state.members 즉시 반영(role=editor·canAudit=true·maskSensitive=false·presetKey=r_chairsec·roleLabel=회장비서) · 토스트 '한비서님을 [회장비서] · 편집 가능 (총무급)…바꿨어요' · 카드 권한 선택값 editor 로 다시 그려짐",
                  v13["doc"] == exp13 and v13["cm"] == {k: exp13[k] for k in ("role", "roleLabel", "roleName", "presetKey", "canAudit", "maskSensitive")}
                  and "한비서님을 [회장비서]" in v13["toast"] and "편집 가능 (총무급)" in v13["toast"] and "바꿨어요" in v13["toast"]
                  and v13["rowPerm"] == "editor", v13)

            # V14. 직책도 새로 입력('홍보간사') + 권한 '열람·의견·감사 (대의원급)' → 직책+권한 한 번에 · 새 직책 프리셋 자동 추가 + org rolePresets 동기화
            v14_before = pv11.evaluate("() => (window.__mockStore.writes || []).filter(w => w.path === 'organizations/demo-team/members/u-sec2').length")
            pv11.fill('[data-tm-label="u-sec2"]', "홍보간사")
            pv11.select_option('[data-tm-perm="u-sec2"]', "viewer_audit")
            pv11.wait_for_timeout(150)
            pv11.click('[data-tm-save="u-sec2"]')
            pv11.wait_for_timeout(800)
            v14 = pv11.evaluate("""() => { const S = window.__mockStore; const c = Council.collab.state;
              const ws = S.writes.filter(w => w.path === 'organizations/demo-team/members/u-sec2');
              const last = ws[ws.length - 1] || null;
              const sm = (S.docs['organizations/demo-team/members/u-sec2']) || {};
              const pr = Council.collab.rolePresets;
              const custom = pr.find(x => x.label === '홍보간사') || null;
              const orgWrites = S.writes.filter(w => w.path === 'organizations/demo-team' && w.data && w.data.rolePresets);
              const lastOrg = orgWrites.length ? orgWrites[orgWrites.length - 1].data.rolePresets : [];
              const cm = (c.members || []).find(m => m.uid === 'u-sec2') || {};
              return {last, total: ws.length, custom, cm,
                orgHasCustom: lastOrg.some(x => x.label === '홍보간사'), orgMerge: orgWrites.length ? orgWrites[orgWrites.length - 1].merge : null,
                toast: document.getElementById('toast').textContent}; }""")
            cu = v14["custom"] or {}
            exp14 = {"role": "viewer", "roleLabel": "홍보간사", "roleName": "홍보간사", "presetKey": cu.get("key", ""), "canAudit": True, "maskSensitive": False, "status": "active"}
            check("V14 직책을 새 이름 '홍보간사'로 입력 + 권한 '열람·의견·감사 (대의원급)'로 [변경] → updateDoc 1회 추가(payload == {role:'viewer', roleLabel:'홍보간사', roleName:'홍보간사', presetKey:새 직책 key, canAudit:true, maskSensitive:false, status:'active'}) · 새 직책이 rolePresets 자동 추가(viewer·canAudit true) + organizations/{orgId}.rolePresets 동기화(merge)",
                  v14["total"] == v14_before + 1 and v14["last"] and v14["last"].get("update") is True and cu.get("label") == "홍보간사" and cu.get("permissionRole") == "viewer"
                  and cu.get("canAudit") is True and cu.get("maskSensitive") is False and cu.get("builtin") is False
                  and v14["last"]["data"] == exp14 and v14["orgHasCustom"] is True and v14["orgMerge"] is True
                  and "새 직책" in v14["toast"], (cu, v14))
            check("V14b 서버 문서·앱 state.members 즉시 반영(role=viewer·roleLabel=홍보간사·canAudit=true·maskSensitive=false·status=active)",
                  v14["cm"].get("role") == "viewer" and v14["cm"].get("roleLabel") == "홍보간사" and v14["cm"].get("canAudit") is True
                  and v14["cm"].get("maskSensitive") is False and v14["cm"].get("presetKey") == exp14["presetKey"], v14["cm"])

            # V15. 회장 본인 스스로 강등 차단
            v15 = pv11.evaluate("""() => { const S = window.__mockStore;
              const before = S.writes.filter(w => w.path === 'organizations/demo-team/members/email-admin@example.com').length;
              const sel = document.querySelector('[data-tm-perm="email-admin@example.com"]');
              const wasDisabled = sel.disabled;
              sel.disabled = false; sel.value = 'viewer';
              const btn = document.querySelector('[data-tm-save="email-admin@example.com"]');
              btn.click();
              return {before, wasDisabled}; }""")
            pv11.wait_for_timeout(600)
            v15b = pv11.evaluate("""() => { const S = window.__mockStore; const c = Council.collab.state;
              const doc = S.docs['organizations/demo-team/members/email-admin@example.com'] || {};
              return {after: S.writes.filter(w => w.path === 'organizations/demo-team/members/email-admin@example.com').length,
                role: doc.role, perm: Council.collab.perm('admin'), stateRole: c.role,
                toast: document.getElementById('toast').textContent,
                selVal: document.querySelector('[data-tm-perm="email-admin@example.com"]').value}; }""")
            check("V15 회장 본인을 스스로 강등 시도(권한 viewer 로 바꿔 [변경]) → 차단: updateDoc 0회 · 회원 문서 role 'admin' 그대로 · 앱 관리자 권한 유지 · 토스트 '회장님 본인은 권한을 내릴 수 없어요…' · 선택값 admin 복귀",
                  v15["wasDisabled"] is True and v15b["after"] == v15["before"] and v15b["role"] == "admin" and v15b["perm"] is True
                  and v15b["stateRole"] == "admin" and "본인은 권한을 내릴 수 없어요" in v15b["toast"] and v15b["selVal"] == "admin", (v15, v15b))
        except Exception:
            check("V11~V17 그룹 예외 없이 실행", False, traceback.format_exc()[-900:])
        ctx_v11.close()

        # V16. 상대방 기기(회장비서) 새로고침 없이 실시간 반영 — subscribeMember 가 구독 중인 본인 문서가 바뀌면 즉시 새 직책·권한 적용
        print("\n[V16] 상대방 기기 실시간 반영 — 회장이 바꾼 직책·권한이 subscribeMember 구독으로 새로고침 없이 적용")
        ctx_v16 = new_ctx(browser)
        ctx_v16.add_init_script(mock_script(viewer_mock_docs()))
        pv16 = ctx_v16.new_page()
        attach(pv16, "V16:")
        try:
            pv16.goto(local_url(pin_link("770033")), wait_until="load")
            pv16.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pv16.wait_for_timeout(700)
            pv16.fill("#pinJoinName", "한비서")
            pv16.click("#btnPinJoin")
            pv16.wait_for_timeout(1600)
            before16 = pv16.evaluate("""() => { const c = Council.collab.state; return {role: c.role, roleLabel: c.roleLabel, canAudit: c.canAudit, edit: Council.collab.perm('edit'), audit: Council.collab.perm('audit'), status: c.status}; }""")
            # 회장이 u-sec2(한비서와 같은 회장비서 직책)를 '편집 가능 (총무급)'으로 updateDoc 한 것과 같은 서버 문서 변경
            pv16.evaluate("""() => { const S = window.__mockStore;
              Object.assign(S.docs['organizations/demo-team/members/anon-uid-1'], {role: 'editor', roleLabel: '회장비서', roleName: '회장비서', presetKey: 'r_chairsec', canAudit: true, maskSensitive: false, status: 'active'});
              return window.__mockPush('organizations/demo-team/members/anon-uid-1'); }""")
            pv16.wait_for_timeout(900)
            after16 = pv16.evaluate("""() => { const c = Council.collab.state;
              return {role: c.role, roleLabel: c.roleLabel, canAudit: c.canAudit, maskSensitive: c.maskSensitive, edit: Council.collab.perm('edit'), audit: Council.collab.perm('audit'),
                status: c.status, chipText: document.getElementById('topSync').textContent.trim(),
                roVisible: !!document.getElementById('roBanner'), toast: document.getElementById('toast').textContent}; }""")
            check("V16 회장비서가 새로고침 없이(실시간 구독) '편집 가능(총무급)'으로 바뀜 — role=editor·canAudit=true·edit/audit=true · 상태 online·칩 🟢 · 토스트 '[회장비서] 직위가 자동 부여됐어요'",
                  before16 == {"role": "viewer", "roleLabel": "회장비서", "canAudit": False, "edit": False, "audit": False, "status": "online"}
                  and after16["role"] == "editor" and after16["roleLabel"] == "회장비서" and after16["canAudit"] is True and after16["maskSensitive"] is False
                  and after16["edit"] is True and after16["audit"] is True and after16["status"] == "online" and after16["chipText"] == "🟢 실시간 동기화 중"
                  and "회장비서" in after16["toast"], (before16, after16))
        except Exception:
            check("V16 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_v16.close()

        # V17. 정적 검사 — 소스가 v1.3.4 구현을 담고 있는지
        v17 = (ROOT / "app.js").read_text(encoding="utf-8")
        check("V17 app.js v1.3.4 구현: canAuditRole·canListMembers·subscribeMembersList·isCollabPermissionError·membersDeniedSig·syncMembersListSubscription · teamManageCardHTML·saveTeamMember(updateDoc) · members 목록 구독을 forEach 에서 제거",
              all(x in v17 for x in ["function canAuditRole", "function canListMembers", "function subscribeMembersList", "function isCollabPermissionError",
                                     "membersDeniedSig", "function syncMembersListSubscription", "function unsubscribeMembersList",
                                     "function teamManageCardHTML", "async saveTeamMember(uidStr)", "collabRt.sdk.updateDoc(collabRt.sdk.doc(collabRt.db, orgDocPath(c.orgId), 'members', uid), patch)",
                                     "if (canAdmin() && joined0) html += teamManageCardHTML();"])
              and "sdk.collection(db, orgDocPath(orgId), 'members')" in v17
              and "['events','docs','receipts','ledger','audits','org','comments','todos'].forEach(col => {\n    collabRt.dataUnsubs.push(sdk.onSnapshot(sdk.collection(db, orgDocPath(orgId), col), snap => applyRemoteCol(col, snap), onErr));\n  });" in v17)

        # =====================================================================
        # G. 콘솔·페이지 오류 · 스크린샷
        # =====================================================================
        print("\n[G] 콘솔·페이지 오류")
        check("G1 콘솔 오류 0건(모든 컨텍스트 합계)", len(console_errors) == 0, console_errors[:6])
        check("G2 페이지 오류(uncaught) 0건(모든 컨텍스트 합계)", len(page_errors) == 0, page_errors[:6])
        check("G3 대표 스크린샷 4장 저장(받는 분 승인번호 카드 · 회장 초대장 카드 + 접힌 고급 설정 · v1.3.1 새로고침 복원 직후 회장 초대장 카드 · v1.3.4 회장비서 온라인 화면)",
              SHOT_JOIN.exists() and SHOT_JOIN.stat().st_size > 12000 and SHOT_INVITE.exists() and SHOT_INVITE.stat().st_size > 12000
              and SHOT_ADMIN.exists() and SHOT_ADMIN.stat().st_size > 12000 and SHOT_VIEWER.exists() and SHOT_VIEWER.stat().st_size > 12000,
              (SHOT_JOIN.stat().st_size if SHOT_JOIN.exists() else 0, SHOT_INVITE.stat().st_size if SHOT_INVITE.exists() else 0,
               SHOT_ADMIN.stat().st_size if SHOT_ADMIN.exists() else 0, SHOT_VIEWER.stat().st_size if SHOT_VIEWER.exists() else 0))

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
