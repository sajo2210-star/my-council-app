#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.3.3 — 1줄 짧은 초대 링크 검증 (Playwright 헤드리스 + 실제 is.gd 실측)

검증 범위
  A. 정적 검사 — APP_VERSION v1.3.3 · sw.js CACHE_NAME my-council-app-v1.3.3 · index.html 푸터 v1.3.3
     · is.gd JSON API(create.php?format=json&url= · mode:'cors' · AbortController 6초 타임아웃)
     · 초슬림 문구 5줄 템플릿 · 폴백 안내 문구 · firestore.rules inviteValid() 추가 필드 허용(hasOnly 없음)
  B. 실제 단축 서비스 실측 — is.gd 에 실제 HTTP 호출 → JSON {shorturl} · 301 Location 이 원래 링크 전체를 보존
     (#cfg=<base64url> 해시 포함 · 디코드 = firebaseConfig 7키) · 브라우저 fetch(CORS) 성공 · 브라우저 이동 후 hash 유지
     · 실측 비교: is.gd format=simple(CORS 없음) · tinyurl(ACAO=https://tinyurl.com 만) → 미사용 근거 기록
  C. 회장 [📨 초대장 만들기] — 짧은 링크 1줄(https://is.gd/…) 성공 시
     · 만들기 중 버튼 '⏳ 짧은 링크 만드는 중…' 잠금 · 링크 인자 = 긴 초대 링크(?join=&code=#cfg=) 1회 호출
     · 클립보드·카드 = 5줄 초슬림 문구 · invites/{pin}.shortUrl 저장(규칙 호환) · c.shortLinks 캐시 · 목록 1줄 표시
     · [📋 초대장 복사]·목록 [📋 복사] 재복사 시 서비스 재호출 0 · 390px 다크 넘침 0 · 대표 스크린샷
  D. 실패·오프라인 폴백 — 링크 서비스 예외 · 잘못된 응답 · 오프라인(context offline) 모두
     기존 긴 링크(#cfg= 포함)로 자동 대체 + 카드 아래 '단축 링크 연결이 잠시 안 돼 기본 링크로 만들었어요.' 1줄 · shortUrl 미저장
  E. 캐시·재사용 — localStorage c.shortLinks 유지(새로고침 후) · loadInvites 문서 shortUrl 보존·캐시 수화
     · 목록 [복사] 첫 호출 시에만 서비스 1회 호출 후 inviteStore().update({shortUrl}) 선택 저장 · 다음 복사는 0회
  F. 받는 사람 — #cfg= 링크 진입 그대로 동작(승인번호 자동 채움·config 복원) · 긴 링크 폴백 문구의 링크로도 진입 가능
  G. 콘솔/페이지 오류 0

실행:  work/pw work/my-council-app/verify_v133_shortlink.py
산출:  tool-results/pwa_council_v133_short_results.json
       tool-results/pwa_council_v133_short_invite_390_dark.png
"""
import json
import re
import sys
import traceback
import urllib.parse
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT))
from verify_v130_pin import (  # noqa: E402
    APP_BASE, CFG, FAKE_STORE_JS, b64url_encode, b64url_decode, start_server, mock_script, base_mock_docs,
    PIN_INVITE_482910,
)

SHOT_INVITE = OUT / "pwa_council_v133_short_invite_390_dark.png"
RESULT_JSON = OUT / "pwa_council_v133_short_results.json"
RESULTS = []
REAL_PROBE = {}


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "ok": ok, "detail": "" if ok else str(detail)[:600]})
    print(("  PASS " if ok else "  FAIL ") + name + (("  | " + str(detail)[:320]) if (detail and not ok) else ""))
    return ok


def http_probe(url, method="GET", data=None, headers=None, follow=False, timeout=25):
    hdrs = {"User-Agent": "my-council-app-verify/1.3.3 (invite link check)"}
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    if follow:
        return urllib.request.urlopen(req, timeout=timeout)
    opener = urllib.request.build_opener(type("NoRedirect", (urllib.request.HTTPRedirectHandler,), {
        "redirect_request": lambda *a, **k: None
    }))


    class _NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    opener = urllib.request.build_opener(_NoRedir())
    try:
        r = opener.open(req, timeout=timeout)
        return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read().decode("utf-8", "replace")


def invite_rules_valid(doc):
    """firebase/firestore.rules inviteValid() 를 파이썬으로 재현 — 추가 필드(shortUrl) 허용 확인용"""
    code = str(doc.get("code") or "")
    ok_code = re.fullmatch(r"[0-9]{6}", code) is not None or re.fullmatch(r"[A-Z0-9]{4,12}", code) is not None
    label = doc.get("roleLabel") or ""
    return (ok_code and doc.get("role") in ("editor", "viewer", "pending") and doc.get("role") != "admin"
            and doc.get("presetKey") not in ("admin", "president")
            and isinstance(label, str) and 0 < len(label) <= 30
            and isinstance(doc.get("active"), bool))


STORE_JS = """(init) => {
  window.__invites = init || {}; window.__inviteCalls = []; window.__inviteUpdates = [];
  Council.collab.setInviteStore({
    async save(orgId, code, data) { window.__inviteCalls.push(['save', orgId, code]); window.__invites[code] = Object.assign({}, data); return true; },
    async update(orgId, code, patch) { window.__inviteCalls.push(['update', orgId, code]); window.__inviteUpdates.push({code: code, patch: Object.assign({}, patch)}); window.__invites[code] = Object.assign({}, window.__invites[code] || {}, patch); return true; },
    async load(orgId) { window.__inviteCalls.push(['load', orgId]); return Object.values(window.__invites || {}); }
  });
  return true;
}"""


def main():
    console_errors = []
    page_errors = []

    def attach(p, tag=""):
        p.on("console", lambda m: console_errors.append(tag + "console:" + m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: page_errors.append(tag + "pageerror:" + str(e)))

    # ======================================================================
    # A. 정적 검사
    # ======================================================================
    print("\n[A] 정적 검사 — 버전 · 구현 식별자 · 초슬림 문구 · 규칙 호환")
    app_txt = (ROOT / "app.js").read_text(encoding="utf-8")
    sw_txt = (ROOT / "sw.js").read_text(encoding="utf-8")
    idx_txt = (ROOT / "index.html").read_text(encoding="utf-8")
    css_txt = (ROOT / "styles.css").read_text(encoding="utf-8")
    rules_txt = (ROOT / "firebase" / "firestore.rules").read_text(encoding="utf-8")
    check("A1 버전 v1.3.3 — app.js APP_VERSION · index.html #version · sw.js CACHE_NAME",
          "const APP_VERSION = 'v1.3.3';" in app_txt and '<span id="version">v1.3.3</span>' in idx_txt
          and 'const CACHE_NAME = "my-council-app-v1.3.3";' in sw_txt,
          ("const APP_VERSION = 'v1.3.3';" in app_txt, '<span id="version">v1.3.3</span>' in idx_txt, 'my-council-app-v1.3.3' in sw_txt))
    check("A2 app.js v1.3.3 구현 — SHORTLINK_SERVICE is.gd/create.php · format=json · mode:'cors' · AbortController 타임아웃 · credentials omit · no-store",
          all(x in app_txt for x in [
              "const SHORTLINK_SERVICE = 'https://is.gd/create.php';", "const SHORTLINK_TIMEOUT_MS = 6000;",
              "'?format=json&url=' + encodeURIComponent(target)", "mode: 'cors'", "credentials: 'omit'", "cache: 'no-store'",
              "new AbortController()", "function shortenInviteUrl(longUrl)", "function isValidShortUrl(u)", "function inviteShortLinkOf(inv)",
              "function cacheInviteShortLink(code, shortUrl)", "async function ensureInviteShortUrl(inv)", "setShortLinker: function(fn)",
              "navigator.onLine === false",
          ]))
    check("A3 초슬림 카톡 문구 — '[팀] 초대장' · '직위: ' · '승인번호: ' · '링크: ' · '(링크 누르고 이름+번호만 입력하면 끝!)' · 기존 '1) 링크를 누르고 앱을 여세요' 제거",
          "'[' + team + '] 초대장'" in app_txt and "'직위: ' + label" in app_txt and "'승인번호: ' + inv.code" in app_txt
          and "'(링크 누르고 이름+번호만 입력하면 끝!)'" in app_txt and "1) 링크를 누르고 앱을 여세요" not in app_txt
          and "2) [내 이름] + [승인번호 6자리]만 입력하면 바로 시작됩니다!" not in app_txt)
    check("A4 실패 폴백 안내 1줄 · pinShortNote · 긴 링크(#cfg=) 폴백(pinInviteLink) — app.js + styles.css(.pin-short-line·.pin-short-note)",
          "단축 링크 연결이 잠시 안 돼 기본 링크로 만들었어요." in app_txt and 'id="pinShortNote"' in app_txt
          and "short || pinInviteLink(c.orgId, inv.code)" in app_txt
          and ".pin-short-line" in css_txt and ".pin-short-note" in css_txt)
    check("A5 firestore.rules inviteValid() 는 추가 필드 허용(keys().hasOnly 없음) → shortUrl 필드 규칙 수정 없이 통과 · 앱은 invites/{pin} 저장(shortUrl) + update({shortUrl}) 선택 저장",
          "keys().hasOnly" not in rules_txt and "hasOnly(" not in rules_txt
          and "doc.shortUrl = shortUrl" in app_txt and "inviteStore().update(c.orgId, code, { shortUrl: shortUrl })" in app_txt
          and invite_rules_valid({**PIN_INVITE_482910, "shortUrl": "https://is.gd/abc123"}) is True
          and invite_rules_valid(PIN_INVITE_482910) is True)
    check("A6 원자료(긴 링크 #cfg=) 생성 로직은 그대로 — pinInviteLink 유지(#cfg= + INVITE_CFG_MAX) · applyInviteFromLocation/cleanInviteUrlAll 변경 없음",
          "if (enc && enc.length <= INVITE_CFG_MAX) url += '#cfg=' + enc;" in app_txt and "function pinInviteLink(orgId, pin)" in app_txt
          and "function applyInviteFromLocation()" in app_txt and "cleanInviteUrlAll();" in app_txt)

    # ======================================================================
    # B. 실제 단축 서비스 실측 (Python HTTP + 브라우저 CORS)
    # ======================================================================
    print("\n[B] 실제 단축 서비스 실측 — is.gd JSON API(CORS) · 301 Location 의 #cfg= 해시 보존")
    long_url = APP_BASE + "?join=demo-team&code=482910#cfg=" + b64url_encode(CFG)
    short_url = ""
    try:
        q = urllib.parse.urlencode({"format": "json", "url": long_url})
        st, hd, body = http_probe("https://is.gd/create.php?" + q, headers={"Origin": "https://sajo2210-star.github.io"})
        REAL_PROBE["is_gd_json"] = {"status": st, "acao": hd.get("access-control-allow-origin", ""), "body": body[:200]}
        data = json.loads(body)
        short_url = data.get("shorturl", "")
        check("B1 is.gd format=json 실제 호출 — HTTP 200 · Access-Control-Allow-Origin: * · JSON shorturl = https://is.gd/xxxxxx",
              st == 200 and hd.get("access-control-allow-origin") == "*" and re.fullmatch(r"https://is\.gd/[A-Za-z0-9]+", short_url or "") is not None,
              REAL_PROBE["is_gd_json"])
        check("B2 is.gd format=json 응답 content-type 은 text/javascript 지만 body 는 JSON 객체 { shorturl } — res.json() 파싱 가능",
              "json" in (hd.get("content-type", "")) or body.strip().startswith("{"), hd.get("content-type"))
        st2, hd2, body2 = http_probe("https://is.gd/create.php?" + urllib.parse.urlencode({"format": "simple", "url": long_url}),
                                      headers={"Origin": "https://sajo2210-star.github.io"})
        REAL_PROBE["is_gd_simple"] = {"status": st2, "acao": hd2.get("access-control-allow-origin", "")}
        check("B3 실측 비교: is.gd format=simple 는 Access-Control-Allow-Origin 없음 → 브라우저 fetch 차단(미사용 근거)",
              st2 == 200 and hd2.get("access-control-allow-origin") is None, REAL_PROBE["is_gd_simple"])
        st3, hd3, body3 = http_probe("https://tinyurl.com/api-create.php?" + urllib.parse.urlencode({"url": long_url}),
                                      headers={"Origin": "https://sajo2210-star.github.io"})
        REAL_PROBE["tinyurl"] = {"status": st3, "acao": hd3.get("access-control-allow-origin", "")}
        check("B4 실측 비교: tinyurl api-create.php 는 ACAO=https://tinyurl.com 만 허용 → 교차 출처 fetch 불가(미사용 근거)",
              st3 == 200 and hd3.get("access-control-allow-origin", "") != "*" and hd3.get("access-control-allow-origin", "") != "https://sajo2210-star.github.io",
              REAL_PROBE["tinyurl"])
        if short_url:
            st4, hd4, _ = http_probe(short_url)
            loc = hd4.get("location", "")
            REAL_PROBE["redirect"] = {"status": st4, "location_len": len(loc), "keeps_cfg": "#cfg=" in loc}
            check("B5 단축 링크 이동(301) Location 이 원래 긴 링크 전체를 그대로 보존 — #cfg=<base64url> 해시까지 일치",
                  st4 in (301, 302) and loc == long_url, (st4, loc[:160]))
            frag = urllib.parse.urlparse(loc).fragment
            dec = b64url_decode(frag[4:]) if frag.startswith("cfg=") else {}
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(loc).query)
            check("B6 Location 의 ?join=demo-team&code=482910 유지 + #cfg= 디코드 == firebaseConfig 7키",
                  qs.get("join") == ["demo-team"] and qs.get("code") == ["482910"] and dec == CFG,
                  (qs, dec))
        else:
            check("B5 단축 링크 이동(301) Location 이 원래 긴 링크 전체를 그대로 보존 — #cfg=<base64url> 해시까지 일치", False, "is.gd 생성 실패")
            check("B6 Location 의 ?join=demo-team&code=482910 유지 + #cfg= 디코드 == firebaseConfig 7키", False, "is.gd 생성 실패")
    except Exception:
        check("B is.gd 실측 예외 없이 실행", False, traceback.format_exc()[-600:])

    srv, port = start_server()
    base = f"http://127.0.0.1:{port}/index.html"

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

    def admin_state(p, store=None):
        p.evaluate(store or STORE_JS)
        p.evaluate("""(cfg) => {
          const c = Council.collab.state;
          Object.assign(c, {configured: true, config: cfg, orgId: 'demo-team', orgName: '데모 학생회', inviteCode: 'ABC123',
            status: 'online', statusMsg: '실시간 동기화 중', uid: 'u-pres', email: 'pres@example.com', displayName: '회장',
            role: 'president', roleName: '회장', roleLabel: '회장', presetKey: 'admin', sim: '', invites: [], shortLinks: {}, members: []});
        }""", CFG)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ------------------------------------------------------------------
        # B(c). 브라우저 관점 — 실제 is.gd CORS fetch · 실제 단축 링크 이동 시 해시 유지
        # ------------------------------------------------------------------
        print("\n[B·browser] 브라우저에서 is.gd CORS fetch 성공 · 단축 링크로 이동해도 #cfg= 해시 유지")
        ctx_bb = new_ctx(browser)
        pbb = ctx_bb.new_page()
        attach(pbb, "BB:")
        try:
            boot(pbb)
            real = pbb.evaluate("""async (u) => {
              const s = await Council.collab.shortenInviteUrl(u);
              return {short: s, type: typeof s, valid: Council.collab.isValidShortUrl(s), src: Council.collab.SHORTLINK_SERVICE};
            }""", long_url)
            check("B7 브라우저 fetch(로컬 http 출처 → is.gd) CORS 성공 — Council.collab.shortenInviteUrl(긴 링크) → https://is.gd/… 반환",
                  bool(real["short"]) and re.fullmatch(r"https://is\.gd/[A-Za-z0-9]+", real["short"] or "") is not None and real["valid"] is True,
                  real)
            if real["short"]:
                p2 = ctx_bb.new_page()
                # 브라우저 수준 해시 보존 확인 — 같은 방식으로 만든 단축 링크(대상 https://example.com/…?join=…&code=…#cfg=…)로 이동
                ex_long = "https://example.com/my-council-app/?join=demo-team&code=482910#cfg=" + b64url_encode(CFG)
                ex_short = pbb.evaluate("async (u) => await Council.collab.shortenInviteUrl(u)", ex_long)
                p2.goto(ex_short, wait_until="load", timeout=30000)
                final_url = p2.url
                fu = urllib.parse.urlparse(final_url)
                fq = urllib.parse.parse_qs(fu.query)
                ffrag = fu.fragment
                fdec = b64url_decode(ffrag[4:]) if ffrag.startswith("cfg=") else {}
                REAL_PROBE["browser_redirect"] = {"short": ex_short, "final": final_url[:200]}
                check("B8 브라우저로 단축 링크(is.gd) 이동 → 최종 주소에 ?join=demo-team&code=482910 + #cfg= 해시 유지(디코드 == CFG)",
                      bool(ex_short) and fq.get("join") == ["demo-team"] and fq.get("code") == ["482910"] and fdec == CFG,
                      (ex_short, final_url[:200], fdec))
                p2.close()
        except Exception:
            check("B(browser) 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])
        ctx_bb.close()

        # ------------------------------------------------------------------
        # C. 회장 초대장 만들기 → 1줄 단축 링크 (스텁 주입으로 결정적 검증)
        # ------------------------------------------------------------------
        print("\n[C] 회장 [📨 초대장 만들기] — 1줄 짧은 링크 성공 · 초슬림 5줄 문구 · 재복사 시 재호출 0")
        ctx_c = new_ctx(browser)
        pc = ctx_c.new_page()
        attach(pc, "C:")
        try:
            boot(pc)
            onboard_default(pc)
            admin_state(pc)
            pc.evaluate("""() => {
              window.__calls = [];
              Council.collab.setShortLinker(async (u) => {
                window.__calls.push(u);
                await new Promise(r => setTimeout(r, 350)); // busy 표시를 관찰하기 위한 지연
                const m = /[?&]code=([0-9]{6})/.exec(u);
                return 'https://is.gd/s' + (m ? m[1].slice(1) : '12345');
              });
            }""")
            pc.evaluate("App.go('settings')")
            pc.wait_for_timeout(350)
            c0 = pc.evaluate("""() => ({ver: Council.version, chip: (document.querySelector('#pinInviteChips [data-pin-role="editor"]') || {}).textContent || '',
              btn: (document.getElementById('btnCreatePinInvite') || {}).textContent || ''})""")
            check("C0 ④ 설정 [📨 초대장 만들기] 카드 v1.3.3 · 기본 직위 총무부장 · [📨 초대장 + 6자리 번호 만들기]",
                  c0["ver"] == "v1.3.3" and "총무부장" in c0["chip"] and c0["btn"].strip() == "📨 초대장 + 6자리 번호 만들기", c0)

            pc.click("#btnCreatePinInvite")
            pc.wait_for_timeout(120)  # 스텁 350ms 지연 중 — 버튼 잠금 확인
            cbusy = pc.evaluate("""() => { const b = document.getElementById('btnCreatePinInvite');
              return {txt: b ? b.textContent.trim() : '', disabled: b ? b.disabled : null}; }""")
            check("C1 짧은 링크를 만드는 동안 버튼 잠금 — '⏳ 짧은 링크 만드는 중…' · disabled",
                  cbusy["txt"] == "⏳ 짧은 링크 만드는 중…" and cbusy["disabled"] is True, cbusy)
            pc.wait_for_timeout(700)

            c2 = pc.evaluate("""async () => {
              const codes = Object.keys(window.__invites || {});
              const pin = codes[codes.length - 1] || '';
              const doc = window.__invites[pin] || {};
              const c = Council.collab.state;
              return {pin, doc, calls: window.__calls.slice(), nInvites: codes.length,
                clip: await navigator.clipboard.readText(),
                lastText: (document.getElementById('pinInviteLastText') || {}).textContent || '',
                lastShown: !!document.getElementById('pinLastInvite'),
                note: !!document.getElementById('pinShortNote'),
                toast: document.getElementById('toast').textContent,
                cache: c.shortLinks || {},
                listShort: [...document.querySelectorAll('#pinInviteList .pin-short-line')].map(e => e.textContent.trim()),
                listItems: [...document.querySelectorAll('#pinInviteList .pin-inv-item')].map(e => e.dataset.pinCode),
                stored: JSON.parse(localStorage.getItem('council_app_v1_state')).settings.collab.shortLinks || {},
                btn: (document.getElementById('btnCreatePinInvite') || {}).textContent || ''};
            }""")
            pin_c = c2["pin"]
            lines = c2["clip"].split("\n")
            short_c = "https://is.gd/s" + pin_c[1:]
            check("C2 단축 링크 성공 — 클립보드·카드 = 정확히 5줄: '[데모 학생회] 초대장 / 직위: 총무부장 / 승인번호: <pin> / 링크: https://is.gd/… / (링크 누르고 이름+번호만 입력하면 끝!)' · #cfg= 긴 링크 없음",
                  len(lines) == 5 and lines[0] == "[데모 학생회] 초대장" and lines[1] == "직위: 총무부장"
                  and lines[2] == "승인번호: " + pin_c and lines[3] == "링크: " + short_c
                  and lines[4] == "(링크 누르고 이름+번호만 입력하면 끝!)"
                  and "#cfg=" not in c2["clip"] and c2["lastText"] == c2["clip"] and c2["lastShown"] is True,
                  (c2["clip"], pin_c, short_c))
            check("C3 문구가 깔끔·짧음 — 모든 줄 32자 이하 · 링크 1줄(https://is.gd/… 21자) · 카드 높이 여유(폴백 안내 없음 #pinShortNote 부재)",
                  all(len(x) <= 32 for x in lines) and len(lines[3]) <= 30 and c2["note"] is False,
                  ([len(x) for x in lines], c2["note"]))
            check("C4 단축 서비스 호출 1회 — 인자는 긴 초대 링크(?join=demo-team&code=<pin>#cfg=<enc>) · #cfg 디코드 == CFG",
                  len(c2["calls"]) == 1 and c2["calls"][0].startswith(APP_BASE + "?join=demo-team&code=" + pin_c + "#cfg=")
                  and b64url_decode(urllib.parse.urlparse(c2["calls"][0]).fragment[4:]) == CFG,
                  c2["calls"])
            d = c2["doc"]
            check("C5 invites/{pin} 문서: 기존 필드 그대로(code·role=editor·roleLabel=총무부장·presetKey=editor·canAudit=true·maskSensitive=false·createdBy·createdAt·active=true) + shortUrl 저장 · inviteValid() 통과(규칙 수정 없음)",
                  d.get("code") == pin_c and d.get("role") == "editor" and d.get("roleLabel") == "총무부장" and d.get("presetKey") == "editor"
                  and d.get("canAudit") is True and d.get("maskSensitive") is False and d.get("active") is True
                  and d.get("createdBy") and d.get("createdAt") and d.get("shortUrl") == short_c and invite_rules_valid(d),
                  d)
            check("C6 캐시 저장 — c.shortLinks[pin] · localStorage shortLinks[pin] · 활성 초대장 목록에 1줄 단축 링크 표시(🔗 https://is.gd/…) · 버튼 원복",
                  c2["cache"].get(pin_c) == short_c and c2["stored"].get(pin_c) == short_c
                  and any(short_c in x for x in c2["listShort"]) and pin_c in c2["listItems"]
                  and c2["btn"].strip() == "📨 초대장 + 6자리 번호 만들기", (c2["cache"], c2["stored"], c2["listShort"]))
            check("C7 토스트는 기존 그대로 — '[총무부장] 승인번호 <pin> 초대장을 만들고 복사했어요'",
                  ("[총무부장] 승인번호 " + pin_c) in c2["toast"] and "복사" in c2["toast"], c2["toast"])

            # 대표 스크린샷 (방금 만든 초대장 카드 + 1줄 단축 링크)
            pc.evaluate("() => { const el = document.getElementById('inviteMakerCard'); if (el) window.scrollTo(0, Math.max(0, el.getBoundingClientRect().top + window.scrollY - 12)); }")
            pc.wait_for_timeout(2600)
            pc.screenshot(path=str(SHOT_INVITE), full_page=False)
            check("C8 대표 스크린샷 pwa_council_v133_short_invite_390_dark.png 저장(390px 다크)",
                  SHOT_INVITE.exists() and SHOT_INVITE.stat().st_size > 12000, SHOT_INVITE.stat().st_size if SHOT_INVITE.exists() else 0)

            # 재복사 ① 방금 만든 카드 [📋 초대장 복사]
            pc.evaluate("navigator.clipboard.writeText('x')")
            pc.click("#btnCopyLastPinInvite")
            pc.wait_for_timeout(350)
            c9 = pc.evaluate("""async () => ({clip: await navigator.clipboard.readText(), n: window.__calls.length,
              toast: document.getElementById('toast').textContent})""")
            check("C9 [📋 초대장 복사] 재복사 → 같은 5줄 단축 링크 문구 · 단축 서비스 재호출 0",
                  c9["clip"] == c2["clip"] and c9["n"] == 1 and "복사" in c9["toast"], c9)

            # 재복사 ② 활성 초대장 목록 [📋 복사]
            pc.evaluate("navigator.clipboard.writeText('x')")
            pc.click(f'#pinInviteList [data-pin-copy="{pin_c}"]')
            pc.wait_for_timeout(350)
            c10 = pc.evaluate("""async () => ({clip: await navigator.clipboard.readText(), n: window.__calls.length,
              toast: document.getElementById('toast').textContent,
              updates: (window.__inviteUpdates || []).length})""")
            check("C10 활성 초대장 목록 [📋 복사] → 캐시된 단축 링크 재사용(재호출 0) · 같은 문구 복사 · updateDoc 불필요",
                  c10["clip"] == c2["clip"] and c10["n"] == 1 and "총무부장" in c10["toast"] and c10["updates"] == 0, c10)

            ov390 = pc.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            pc.set_viewport_size({"width": 1280, "height": 900})
            pc.wait_for_timeout(300)
            ov1280 = pc.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            pc.set_viewport_size({"width": 390, "height": 844})
            pc.wait_for_timeout(200)
            check("C11 390px·1280px 가로 넘침 0", ov390 <= 1 and ov1280 <= 1, (ov390, ov1280))
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_c.close()

        # ------------------------------------------------------------------
        # D. 실패·오프라인 폴백
        # ------------------------------------------------------------------
        print("\n[D] 실패·오프라인 폴백 — 기존 긴 링크(#cfg=) 자동 대체 + 카드 아래 안내 1줄")
        ctx_d = new_ctx(browser)
        pd = ctx_d.new_page()
        attach(pd, "D:")
        try:
            boot(pd)
            onboard_default(pd)
            admin_state(pd)
            pd.evaluate("App.go('settings')")
            pd.wait_for_timeout(300)

            # D1 서비스 예외 → 폴백
            pd.evaluate("() => { window.__calls = []; Council.collab.setShortLinker(async (u) => { window.__calls.push(u); throw new Error('network down'); }); }")
            pd.click("#btnCreatePinInvite")
            pd.wait_for_timeout(700)
            d1 = pd.evaluate("""async () => {
              const clip = await navigator.clipboard.readText();
              const pin = ((clip.split(String.fromCharCode(10))[2] || '').replace('승인번호: ', '')).trim();
              return {pin, doc: window.__invites[pin] || {}, clip,
                lastText: (document.getElementById('pinInviteLastText') || {}).textContent || '',
                note: (document.getElementById('pinShortNote') || {}).textContent || '',
                noteShown: !!document.getElementById('pinShortNote'),
                calls: window.__calls.length,
                cache: Council.collab.state.shortLinks || {},
                toast: document.getElementById('toast').textContent};
            }""")
            pin_d = d1["pin"]
            dl = d1["clip"].split("\n")
            check("D1 단축 서비스 예외 → 기존 긴 링크(#cfg=) 포함 5줄 문구로 자동 폴백 · 클립보드=카드 · 카드 아래 안내 '단축 링크 연결이 잠시 안 돼 기본 링크로 만들었어요.'",
                  len(dl) == 5 and dl[0] == "[데모 학생회] 초대장" and dl[1] == "직위: 총무부장" and dl[2] == "승인번호: " + pin_d
                  and dl[3].startswith("링크: " + APP_BASE + "?join=demo-team&code=" + pin_d + "#cfg=")
                  and dl[4] == "(링크 누르고 이름+번호만 입력하면 끝!)" and d1["lastText"] == d1["clip"]
                  and d1["noteShown"] is True and d1["note"] == "단축 링크 연결이 잠시 안 돼 기본 링크로 만들었어요."
                  and d1["calls"] == 1, (d1["clip"][:220], d1["note"], d1["calls"]))
            du = urllib.parse.urlparse(dl[3][len("링크: "):] if len(dl) > 3 and dl[3].startswith("링크: ") else "")
            ddec = b64url_decode(du.fragment[4:]) if du.fragment.startswith("cfg=") else {}
            check("D2 폴백 문구의 긴 링크 해시 #cfg= 디코드 == CFG · ?join=demo-team&code=<pin> · 초대 문서에 shortUrl 없음 · 캐시 비어 있음 · 생성은 정상 저장",
                  ddec == CFG and urllib.parse.parse_qs(du.query).get("join") == ["demo-team"] and urllib.parse.parse_qs(du.query).get("code") == [pin_d]
                  and "shortUrl" not in d1["doc"] and invite_rules_valid(d1["doc"]) and pin_d not in d1["cache"]
                  and ("[총무부장] 승인번호 " + pin_d) in d1["toast"], (d1["doc"], ddec))

            # D3 잘못된 응답(허용되지 않는 도메인·형식) → null → 폴백
            bad = pd.evaluate("""async () => {
              const out = {};
              Council.collab.setShortLinker(async () => 'https://evil.example/abc');
              out.evil = await Council.collab.shortenInviteUrl('https://sajo2210-star.github.io/my-council-app/?join=x&code=111111');
              Council.collab.setShortLinker(async () => 'http://is.gd/abc');
              out.http = await Council.collab.shortenInviteUrl('https://sajo2210-star.github.io/my-council-app/?join=x&code=111111');
              Council.collab.setShortLinker(async () => ({errorcode: 1}));
              out.err = await Council.collab.shortenInviteUrl('https://sajo2210-star.github.io/my-council-app/?join=x&code=111111');
              out.valid = [Council.collab.isValidShortUrl('https://is.gd/abc123'), Council.collab.isValidShortUrl('https://eg.com/x'),
                Council.collab.isValidShortUrl('javascript:alert(1)'), Council.collab.isValidShortUrl('')];
              return out;
            }""")
            check("D3 잘못된 단축 응답(다른 도메인 · http · 객체)은 null → 폴백 · isValidShortUrl 은 is.gd/v.gd https 만 허용",
                  bad["evil"] is None and bad["http"] is None and bad["err"] is None
                  and bad["valid"] == [True, False, False, False], bad)

            # D4 오프라인(context.set_offline) → 즉시 폴백
            pd.evaluate("() => { Council.collab.setShortLinker(null); }")
            ctx_d.set_offline(True)
            pd.wait_for_timeout(200)
            pd.evaluate("App.go('settings')")
            pd.wait_for_timeout(200)
            pd.click("#btnCreatePinInvite")
            pd.wait_for_timeout(700)
            d4 = pd.evaluate("""async () => {
              const clip = await navigator.clipboard.readText();
              const pin = ((clip.split(String.fromCharCode(10))[2] || '').replace('승인번호: ', '')).trim();
              return {pin, online: navigator.onLine, clip,
                note: (document.getElementById('pinShortNote') || {}).textContent || '',
                doc: window.__invites[pin] || {}};
            }""")
            d4l = d4["clip"].split("\n")
            ctx_d.set_offline(False)
            pd.wait_for_timeout(200)
            check("D4 오프라인 → 단축 호출 건너뛰고 즉시 긴 링크(#cfg=) 폴백 + 안내 1줄 · 생성·복사 정상",
                  d4["online"] is False and len(d4l) == 5 and d4l[3].startswith("링크: " + APP_BASE + "?join=demo-team&code=" + d4["pin"] + "#cfg=")
                  and d4["doc"].get("shortUrl") is None and d4["doc"].get("code") == d4["pin"]
                  and d4["note"] == "단축 링크 연결이 잠시 안 돼 기본 링크로 만들었어요.", d4)
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_d.close()

        # ------------------------------------------------------------------
        # E. 캐시·재사용 — 새로고침 유지 · loadInvites shortUrl 수화 · 목록 첫 복사만 1회 호출
        # ------------------------------------------------------------------
        print("\n[E] 캐시·재사용 — localStorage 유지 · 초대 문서 shortUrl 수화 · 첫 복사만 1회 호출 + update({shortUrl})")
        ctx_e = new_ctx(browser)
        pe = ctx_e.new_page()
        attach(pe, "E:")
        try:
            boot(pe)
            onboard_default(pe)
            admin_state(pe)
            pe.evaluate("""() => {
              window.__calls = [];
              Council.collab.setShortLinker(async (u) => { window.__calls.push(u); return 'https://is.gd/k482910'; });
            }""")
            pe.evaluate("App.go('settings')")
            pe.wait_for_timeout(300)
            pe.click("#btnCreatePinInvite")
            pe.wait_for_timeout(700)
            e1 = pe.evaluate("""() => { const codes = Object.keys(window.__invites || {}); const pin = codes[codes.length - 1];
              return {pin, stored: JSON.parse(localStorage.getItem('council_app_v1_state')).settings.collab.shortLinks || {}}; }""")
            pin_e = e1["pin"]

            # 새로고침(같은 컨텍스트 localStorage 유지) → c.shortLinks 복원 · 링크 재호출 없이 문구 재사용
            pe.reload(wait_until="load")
            pe.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pe.wait_for_timeout(400)
            pe.evaluate(STORE_JS)
            pe.evaluate("""() => { window.__calls = []; Council.collab.setShortLinker(async (u) => { window.__calls.push(u); return 'https://is.gd/SHOULD_NOT_CALL'; }); }""")
            e2 = pe.evaluate("""(pin) => {
              const c = Council.collab.state;
              const inv = (c.invites || []).find(x => x.code === pin) || {code: pin, roleLabel: '총무부장', presetKey: 'editor'};
              const msg = Council.collab.pinInviteMessage(inv);
              return {cache: c.shortLinks || {}, msg, have: Council.collab.inviteShortLinkOf(inv)};
            }""", pin_e)
            check("E1 새로고침 후에도 c.shortLinks[pin] 유지(localStorage) · pinInviteMessage 가 캐시의 https://is.gd/… 를 재사용(재호출 0)",
                  e2["cache"].get(pin_e) == "https://is.gd/k482910" and e2["have"] == "https://is.gd/k482910"
                  and "링크: https://is.gd/k482910" in e2["msg"] and "#cfg=" not in e2["msg"]
                  and pe.evaluate("window.__calls.length") == 0, (e1["stored"], e2))

            # loadInvites — 서버 초대 문서의 shortUrl 보존 + c.shortLinks 수화
            e3 = pe.evaluate("""async () => {
              window.__invites['482910'] = Object.assign({}, {code: '482910', role: 'editor', roleLabel: '회장비서', presetKey: 'r_chairsec',
                canAudit: false, maskSensitive: false, createdBy: 'u-pres', createdAt: '2026-12-30 21:40', active: true, shortUrl: 'https://is.gd/doc4829'});
              await Council.collab.loadInvites();
              const c = Council.collab.state;
              const inv = (c.invites || []).find(x => x.code === '482910');
              return {shortUrl: inv ? inv.shortUrl : '', cache: c.shortLinks || {}, have: Council.collab.inviteShortLinkOf(inv),
                msg: Council.collab.pinInviteMessage(inv), calls: window.__calls.length};
            }""")
            check("E2 loadInvites → 초대 문서의 shortUrl 보존 · c.shortLinks['482910'] 수화 · 그 초대 문구에 단축 링크 사용(서비스 재호출 0)",
                  e3["shortUrl"] == "https://is.gd/doc4829" and e3["cache"].get("482910") == "https://is.gd/doc4829"
                  and "링크: https://is.gd/doc4829" in e3["msg"] and e3["calls"] == 0, e3)

            # 문서에 shortUrl 이 없던 초대 → 목록 [복사] 첫 클릭에서만 1회 호출 + inviteStore().update({shortUrl}) 선택 저장
            pe.evaluate("""() => { window.__calls = []; Council.collab.setShortLinker(async (u) => { window.__calls.push(u); return 'https://is.gd/k482910'; }); }""")
            e4 = pe.evaluate("""async () => {
              window.__invites['660011'] = {code: '660011', role: 'viewer', roleLabel: '대의원', presetKey: 'delegate',
                canAudit: true, maskSensitive: false, createdBy: 'u-pres', createdAt: '2026-12-30 21:50', active: true};
              window.__inviteUpdates = [];
              await Council.collab.loadInvites();
              return {calls: window.__calls.length, has660011: (Council.collab.state.invites || []).some(x => x.code === '660011')};
            }""")
            pe.evaluate("App.go('settings')")
            pe.wait_for_timeout(350)
            pe.evaluate("navigator.clipboard.writeText('x')")
            pe.click('#pinInviteList [data-pin-copy="660011"]')
            pe.wait_for_timeout(500)
            e5 = pe.evaluate("""async () => ({clip: await navigator.clipboard.readText(), calls: window.__calls.slice(),
              updates: window.__inviteUpdates.slice(), doc: window.__invites['660011'] || {},
              cache: Council.collab.state.shortLinks || {},
              listShort: [...document.querySelectorAll('#pinInviteList .pin-short-line')].map(e => e.textContent.trim()),
              calls2: window.__calls.length})""")
            check("E3 목록 [📋 복사] 첫 클릭: 단축 서비스 1회 호출(k482910 캐시) → 문구 5줄에 https://is.gd/k482910 · inviteStore().update(660011, {shortUrl}) 1회 · 문서·캐시 반영 · 목록에 1줄 표시",
                  e5["clip"].split("\n")[3] == "링크: https://is.gd/k482910" and e5["clip"].split("\n")[2] == "승인번호: 660011"
                  and len(e5["calls"]) == 1 and "code=660011" in e5["calls"][0]
                  and len(e5["updates"]) == 1 and e5["updates"][0]["code"] == "660011" and e5["updates"][0]["patch"] == {"shortUrl": "https://is.gd/k482910"}
                  and e5["doc"].get("shortUrl") == "https://is.gd/k482910" and e5["cache"].get("660011") == "https://is.gd/k482910"
                  and any("https://is.gd/k482910" in x for x in e5["listShort"]), e5)
            pe.evaluate("navigator.clipboard.writeText('x')")
            pe.click('#pinInviteList [data-pin-copy="660011"]')
            pe.wait_for_timeout(400)
            e6 = pe.evaluate("""async () => ({clip: await navigator.clipboard.readText(), n: window.__calls.length, u: window.__inviteUpdates.length})""")
            check("E4 같은 초대 두 번째 [📋 복사] → 서비스 재호출 0 · update 0 · 같은 문구 복사(캐시 재사용)",
                  e6["clip"] == e5["clip"] and e6["n"] == 1 and e6["u"] == 1, e6)
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-700:])
        ctx_e.close()

        # ------------------------------------------------------------------
        # F. 받는 사람 — #cfg= 링크 진입 그대로 동작(모의 SDK)
        # ------------------------------------------------------------------
        print("\n[F] 받는 사람 — #cfg= 링크 진입(승인번호 자동 채움·config 복원) 그대로 동작")
        ctx_f = new_ctx(browser)
        ctx_f.add_init_script(mock_script(dict(base_mock_docs())))
        pf = ctx_f.new_page()
        attach(pf, "F:")
        try:
            link = APP_BASE + "?join=demo-team&code=482910#cfg=" + b64url_encode(CFG)
            pf.goto(base + link[len(APP_BASE):], wait_until="load")
            pf.wait_for_function("() => window.__councilReady === true", timeout=8000)
            pf.wait_for_timeout(600)
            f1 = pf.evaluate("""() => ({configured: Council.collab.state.configured, orgId: Council.collab.state.orgId,
              entered: Council.collab.state.enteredInvite, codeVal: (document.getElementById('pinJoinCode') || {}).value || '',
              kind: Council.collab.inviteNotice.kind, url: location.href})""")
            check("F1 긴 링크(#cfg= 포함)로 진입 → config·팀·승인번호 482910 자동 채움 · 주소창 정리 · 배너 ok · 폴백 문구 링크도 그대로 유효",
                  f1["configured"] is True and f1["orgId"] == "demo-team" and f1["entered"] == "482910"
                  and f1["codeVal"] == "482910" and f1["kind"] == "ok" and "#cfg=" not in f1["url"], f1)
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-600:])
        ctx_f.close()

        # ------------------------------------------------------------------
        # G. 콘솔·페이지 오류
        # ------------------------------------------------------------------
        print("\n[G] 콘솔·페이지 오류")
        check("G1 콘솔 오류 0건(모든 컨텍스트 합계)", len(console_errors) == 0, console_errors[:6])
        check("G2 페이지 오류(uncaught) 0건(모든 컨텍스트 합계)", len(page_errors) == 0, page_errors[:6])
        check("G3 대표 스크린샷 pwa_council_v133_short_invite_390_dark.png 저장",
              SHOT_INVITE.exists() and SHOT_INVITE.stat().st_size > 12000, SHOT_INVITE.stat().st_size if SHOT_INVITE.exists() else 0)

        browser.close()
    srv.shutdown()

    passed = sum(1 for r in RESULTS if r["ok"])
    total = len(RESULTS)
    print(f"\n=== 결과: {passed}/{total} PASS ===")
    for r in RESULTS:
        if not r["ok"]:
            print("  FAIL:", r["name"], "|", r["detail"])
    RESULT_JSON.write_text(json.dumps({"passed": passed, "total": total, "probe": REAL_PROBE, "results": RESULTS},
                                      ensure_ascii=False, indent=2), encoding="utf-8")
    print("results ->", RESULT_JSON)
    raise SystemExit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
