#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.2.4 — Playwright 헤드리스 전수 검증 (verify_v122_autofill.py)

검증 범위
  A. 부팅·버전(v1.2.4)·서비스워커 캐시(my-council-app-v1.2.4)·기본 다크·color-scheme
  B. 다크모드 입력칸 가독성: 이메일·비밀번호·팀 ID·초대 코드·firebaseConfig 칸의
     계산된 글자색/배경색/캐럿/플레이스홀더 색과 WCAG 대비(≥ 4.5) · 흰 배경 아님
     + -webkit-autofill CSS 규칙 존재(다크: var(--bg-input) inset + #f8fafc !important + color-scheme dark)
  C. 라이트모드 입력칸 가독성: 밝은 배경 유지 + 어두운 글자 + 플레이스홀더 대비
     + -webkit-autofill CSS 규칙 존재(라이트: #0f172a !important + color-scheme light)
  D. 390px 모바일 다크에서 긴 초대 링크(#cfg=...) 생성:
     링크 칸 한 줄 초슬림(높이 44~56, <= 80px · nowrap · overflow-x auto) · 📋 복사 버튼이 바로 아래 또렷
     · 복사 클립보드 = 원본 전체 URL(자르지 않음, #cfg= 디코드 일치) · 스크린샷
  E. 390 / 1280 가로 넘침 0
  F. 콘솔·페이지 오류 0

실행:  work/pw work/my-council-app/verify_v122_autofill.py
산출:  tool-results/pwa_council_v122_autofill_results.json
       tool-results/pwa_council_v122_login_390_dark.png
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

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)

APP_BASE = "https://sajo2210-star.github.io/my-council-app/"
SHOT = OUT / "pwa_council_v122_login_390_dark.png"
RESULT_JSON = OUT / "pwa_council_v122_autofill_results.json"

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


def b64url_decode(s: str):
    pad = "=" * ((4 - len(s) % 4) % 4)
    raw = base64.urlsafe_b64decode(s + pad)
    return json.loads(raw.decode("utf-8"))


# ---------- WCAG 대비 계산 ----------
def _parse_color(c: str):
    m = re.match(r"rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+))?\s*\)", c or "")
    if m:
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4) or 1.0))
    h = (c or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) >= 6:
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0)
        except ValueError:
            pass
    return None


def _lum(rgb):
    def ch(v):
        x = v / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str):
    ca, cb = _parse_color(a), _parse_color(b)
    if not ca or not cb:
        return 0.0
    la, lb = _lum(ca), _lum(cb)
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


# 가짜 테스트 설정 (실제 프로젝트 아님 — 7개 키 전부)
CFG_LONG = {
    "apiKey": "AIzaSyTEST-fake-key-1234567890abcdefghij",
    "authDomain": "demo-council.firebaseapp.com",
    "projectId": "demo-council",
    "storageBucket": "demo-council.appspot.com",
    "messagingSenderId": "123456789012",
    "appId": "1:123456789012:web:abcdef1234567890abcdef",
    "measurementId": "G-446CJSXH2P" + "-LONGCONFIG" * 14,
}

INPUT_IDS = ["collabEmail", "collabPassword", "collabInviteInput", "collabOrgIdInput", "collabConfigInput"]


def main():
    srv, port = start_server()
    base = f"http://127.0.0.1:{port}/index.html"
    console_errors = []
    page_errors = []

    def attach(p, tag=""):
        p.on("console", lambda m: console_errors.append(tag + "console:" + m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: page_errors.append(tag + "pageerror:" + str(e)))

    def read_state(p):
        return p.evaluate("""() => {
          const c = Council.collab.state;
          return {configured: c.configured, status: c.status, orgId: c.orgId, inviteCode: c.inviteCode,
            dark: Council.state.settings.dark, theme: document.documentElement.getAttribute('data-theme'),
            colorScheme: getComputedStyle(document.documentElement).colorScheme};
        }""")

    def inject_collab(p, cfg, org="knu-localcreator-2027", code="RU4AND"):
        p.evaluate("""([cfg, org, code]) => {
          const c = Council.collab.state;
          Object.assign(c, {configured: true, config: cfg, orgId: org, orgName: '로컬크리에이터학과 학생회',
            inviteCode: code, status: 'need_login', uid: '', email: '', role: '', sim: '', joined: ''});
          Council.collab.setStatus('need_login', '로그인이 필요합니다');
        }""", [cfg, org, code])

    def read_input_styles(p):
        return p.evaluate("""(ids) => {
          const out = {};
          for (const id of ids) {
            const el = document.getElementById(id);
            if (!el) { out[id] = null; continue; }
            const cs = getComputedStyle(el);
            const ps = getComputedStyle(el, '::placeholder');
            out[id] = {tag: el.tagName.toLowerCase(), type: el.type || '', color: cs.color,
              bg: cs.backgroundColor, caret: cs.caretColor, fontSize: cs.fontSize,
              placeholder: ps.color, placeholderOpacity: ps.opacity};
          }
          return out;
        }""", INPUT_IDS)

    def read_autofill_rules(p):
        return p.evaluate("""() => {
          const out = [];
          for (const sh of document.styleSheets) {
            let rules; try { rules = sh.cssRules; } catch (e) { continue; }
            for (const r of rules) {
              if (!r.selectorText || r.selectorText.indexOf('-webkit-autofill') < 0) continue;
              const decl = {};
              for (let i = 0; i < r.style.length; i++) {
                const prop = r.style[i];
                decl[prop] = {v: r.style.getPropertyValue(prop), p: r.style.getPropertyPriority(prop)};
              }
              out.push({selector: r.selectorText, decl});
            }
          }
          return out;
        }""")

    def autofill_check(rules, theme):
        """theme: 'dark' | 'light' — 테마 스코프 안의 자동완성 규칙 존재·선언 확인"""
        want_fill = "#f8fafc" if theme == "dark" else "#0f172a"
        scoped = [r for r in rules if f'[data-theme="{theme}"]' in r["selector"]]
        joined_sel = " || ".join(r["selector"] for r in scoped)

        def has_sel(part):
            return any(part in r["selector"] for r in scoped)

        def decl_all():
            merged = {}
            for r in scoped:
                for k, v in r["decl"].items():
                    merged.setdefault(k, []).append(v)
            return merged

        def same_color(v, hexv):
            c1, c2 = _parse_color(v), _parse_color(hexv)
            return c1 is not None and c2 is not None and all(abs(a - b) < 0.6 for a, b in zip(c1[:3], c2[:3]))

        decl = decl_all()
        fill = decl.get("-webkit-text-fill-color", []) + decl.get("color", [])
        shadow = decl.get("-webkit-box-shadow", []) + decl.get("box-shadow", [])
        caret = decl.get("caret-color", [])
        scheme = decl.get("color-scheme", [])
        res = {
            "has_input": has_sel("input:-webkit-autofill"),
            "has_hover": has_sel("input:-webkit-autofill:hover"),
            "has_focus": has_sel("input:-webkit-autofill:focus"),
            "has_textarea": has_sel("textarea:-webkit-autofill"),
            "has_select": has_sel("select:-webkit-autofill"),
            "fill_ok": any(same_color(v["v"], want_fill) and v["p"] == "important" for v in fill),
            "shadow_ok": any("1000px" in v["v"] and "var(--bg-input)" in v["v"] and "inset" in v["v"] for v in shadow),
            "caret_ok": any(same_color(v["v"], want_fill) for v in caret),
            "scheme_ok": any(v["v"].strip().lower() == theme for v in scheme),
            "n_rules": len(scoped),
            "selectors": joined_sel[:500],
        }
        return res

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # =====================================================================
        # A. 부팅 · 버전(v1.2.4) · 캐시 · 기본 다크
        # =====================================================================
        print("\n[A] 부팅 · 버전(v1.2.4) · 서비스워커 캐시 · 기본 다크/color-scheme")
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul",
                                  locale="ko-KR", color_scheme="light")
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        attach(page, "A:")
        try:
            page.goto(base, wait_until="load")
            page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(300)
            check("A1 타이틀·하단 버전 v1.2.4·Council.version v1.2.4",
                  "학생회 자동화" in page.title() and page.locator("#version").inner_text().strip() == "v1.2.4"
                  and page.evaluate("Council.version") == "v1.2.4",
                  (page.title(), page.locator("#version").inner_text(), page.evaluate("Council.version")))
            sw_txt = (ROOT / "sw.js").read_text(encoding="utf-8")
            check("A2 sw.js CACHE_NAME = \"my-council-app-v1.2.4\"",
                  'CACHE_NAME = "my-council-app-v1.2.4"' in sw_txt, sw_txt[:120])
            ensure = page.evaluate("""async () => {
              if (!('serviceWorker' in navigator)) return 'no-sw';
              try { const reg = await navigator.serviceWorker.getRegistration(); return reg ? 'registered' : 'none'; } catch (e) { return String(e); }
            }""")
            a3 = read_state(page)
            check("A3 새 컨텍스트(OS 라이트)에서도 앱 기본 = 다크(data-theme=dark · color-scheme dark)",
                  a3["theme"] == "dark" and a3["dark"] is True and a3["colorScheme"] == "dark", a3)
            css_txt = (ROOT / "styles.css").read_text(encoding="utf-8")
            check("A4 styles.css 에 -webkit-autofill 테마 규칙·color-scheme·--bg-input·--placeholder 정의 존재",
                  css_txt.count(":-webkit-autofill") >= 12 and "color-scheme:dark" in css_txt and "color-scheme:light" in css_txt
                  and "--bg-input" in css_txt and "--placeholder" in css_txt)
            check("A5 styles.css 입력칸 선택자에 email·password 타입 포함(iOS 흰 배경 원인 제거)",
                  "input[type=email]" in css_txt and "input[type=password]" in css_txt)
            page.click("#btnOnboardDefault")
            page.wait_for_timeout(300)
        except Exception:
            check("A 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # B. 다크모드 입력칸 가독성 + autofill 규칙
        # =====================================================================
        print("\n[B] 다크모드 — ② 로그인 입력칸 글자·플레이스홀더 대비 · -webkit-autofill 규칙")
        try:
            inject_collab(page, CFG_LONG)
            page.wait_for_timeout(200)
            page.evaluate("App.openCollab()")
            page.wait_for_timeout(400)
            b1 = page.evaluate("""() => ({
              email: !!document.getElementById('collabEmail'), pw: !!document.getElementById('collabPassword'),
              invite: !!document.getElementById('collabInviteLink'), theme: document.documentElement.getAttribute('data-theme')})""")
            check("B1 다크 · ④ 설정 → 팀 공유 카드에 이메일·비밀번호·초대 링크 렌더", b1["email"] and b1["pw"] and b1["invite"] and b1["theme"] == "dark", b1)
            styles = read_input_styles(page)
            check("B2 입력칸 5종 모두 존재(email·password·text·textarea)", all(styles[i] for i in INPUT_IDS), list(styles.keys()))

            bad = []
            ratios = {}
            for i in INPUT_IDS:
                s = styles[i]
                if not s:
                    continue
                r_text = contrast(s["color"], s["bg"])
                r_ph = contrast(s["placeholder"], s["bg"])
                ratios[i] = {"text": r_text, "placeholder": r_ph, "bg": s["bg"], "color": s["color"], "ph": s["placeholder"]}
                if r_text < 4.5 or r_ph < 4.5:
                    bad.append((i, r_text, r_ph))
                if _lum(_parse_color(s["bg"])) > 0.2:  # 다크에서 밝은(흰) 배경 금지
                    bad.append((i, "light-bg", s["bg"]))
                if _parse_color(s["caret"]) is None or _lum(_parse_color(s["caret"])) < 0.5:
                    bad.append((i, "caret", s["caret"]))
            check("B3 다크: 입력칸 5종 글자 대비 ≥ 4.5 · 플레이스홀더 대비 ≥ 4.5 · 어두운 배경 유지", not bad, {"bad": bad, "ratios": ratios})
            check("B4 다크: 이메일·비밀번호 칸이 흰 배경이 아니라 어두운 --bg-input(#0B1220) 사용",
                  all(styles[i]["bg"] == "rgb(11, 18, 32)" for i in ["collabEmail", "collabPassword"]),
                  {i: styles[i]["bg"] for i in ["collabEmail", "collabPassword"]})
            email_ratio = ratios.get("collabEmail", {}).get("text", 0)
            ph_ratio = ratios.get("collabEmail", {}).get("placeholder", 0)
            check("B5 다크 이메일 칸: 글자 대비 ≥ 12:1 · 플레이스홀더 대비 ≥ 7:1 (실측 %.2f / %.2f)" % (email_ratio, ph_ratio),
                  email_ratio >= 12 and ph_ratio >= 7, ratios.get("collabEmail"))

            rules = read_autofill_rules(page)
            af_dark = autofill_check(rules, "dark")
            check("B6 CSSOM 에 다크 -webkit-autofill 규칙 존재(input·hover·focus·textarea·select)",
                  af_dark["has_input"] and af_dark["has_hover"] and af_dark["has_focus"] and af_dark["has_textarea"] and af_dark["has_select"], af_dark)
            check("B7 다크 autofill: box-shadow 0 0 0 1000px var(--bg-input) inset + -webkit-text-fill-color #f8fafc !important",
                  af_dark["shadow_ok"] and af_dark["fill_ok"], af_dark)
            check("B8 다크 autofill: caret-color #f8fafc · color-scheme dark",
                  af_dark["caret_ok"] and af_dark["scheme_ok"], af_dark)
            var_bg = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bg-input').trim()")
            af_contrast = contrast("#f8fafc", var_bg)
            check("B9 다크 autofill 계산 대비: 자동완성 글자 #f8fafc vs 입력칸 배경 %s → %.2f:1 (≥ 12)" % (var_bg, af_contrast),
                  af_contrast >= 12, {"var_bg": var_bg, "ratio": af_contrast})
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # C. 라이트모드 입력칸 가독성 + autofill 규칙
        # =====================================================================
        print("\n[C] 라이트모드 — 입력칸 글자·플레이스홀더 대비 · -webkit-autofill 규칙")
        try:
            page.click("#btnTheme")
            page.wait_for_timeout(350)
            if page.locator("#collabEmail").count() == 0:
                page.evaluate("App.openCollab()")
                page.wait_for_timeout(300)
            c1 = read_state(page)
            check("C1 테마 1탭 → 라이트 전환(data-theme=light · color-scheme light)",
                  c1["theme"] == "light" and c1["dark"] is False and c1["colorScheme"] == "light", c1)
            styles = read_input_styles(page)
            bad = []
            ratios = {}
            for i in INPUT_IDS:
                s = styles[i]
                if not s:
                    bad.append((i, "missing"))
                    continue
                r_text = contrast(s["color"], s["bg"])
                r_ph = contrast(s["placeholder"], s["bg"])
                ratios[i] = {"text": r_text, "placeholder": r_ph, "bg": s["bg"], "color": s["color"], "ph": s["placeholder"]}
                if r_text < 4.5 or r_ph < 4.5:
                    bad.append((i, r_text, r_ph))
                if _lum(_parse_color(s["bg"])) < 0.8:  # 라이트에서는 밝은 배경 유지
                    bad.append((i, "dark-bg", s["bg"]))
                if _lum(_parse_color(s["color"])) > 0.2:  # 어두운 글자
                    bad.append((i, "light-text", s["color"]))
            check("C2 라이트: 입력칸 5종 밝은 배경 유지 + 어두운 글자 + 글자/플레이스홀더 대비 ≥ 4.5", not bad, {"bad": bad, "ratios": ratios})
            er = ratios.get("collabEmail", {})
            check("C3 라이트 이메일 칸: 글자 대비 ≥ 12:1 · 플레이스홀더 대비 ≥ 4.5:1 (실측 %.2f / %.2f)" % (er.get("text", 0), er.get("placeholder", 0)),
                  er.get("text", 0) >= 12 and er.get("placeholder", 0) >= 4.5, er)

            rules = read_autofill_rules(page)
            af_light = autofill_check(rules, "light")
            check("C4 CSSOM 에 라이트 -webkit-autofill 규칙 존재(input·hover·focus·textarea·select)",
                  af_light["has_input"] and af_light["has_hover"] and af_light["has_focus"] and af_light["has_textarea"] and af_light["has_select"], af_light)
            check("C5 라이트 autofill: box-shadow var(--bg-input) inset + -webkit-text-fill-color #0f172a !important + caret #0f172a",
                  af_light["shadow_ok"] and af_light["fill_ok"] and af_light["caret_ok"], af_light)
            check("C6 라이트 autofill: color-scheme light", af_light["scheme_ok"], af_light)
            var_bg_l = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bg-input').trim()")
            af_contrast_l = contrast("#0f172a", var_bg_l)
            check("C7 라이트 autofill 계산 대비: 자동완성 글자 #0f172a vs 입력칸 배경 %s → %.2f:1 (≥ 12)" % (var_bg_l, af_contrast_l),
                  af_contrast_l >= 12, {"var_bg": var_bg_l, "ratio": af_contrast_l})
            # 다시 다크로 복귀
            page.click("#btnTheme")
            page.wait_for_timeout(350)
            check("C8 다시 다크 복귀(data-theme=dark)", page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark")
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # D. 390px 긴 초대 링크 — 슬림 한 줄 + 전체 복사 + 스크린샷
        # =====================================================================
        print("\n[D] 390px 모바일 · 긴 초대 링크(#cfg=...) 슬림 한 줄 · 복사 원본 전체 · 스크린샷")
        link = ""
        try:
            if page.locator("#collabEmail").count() == 0:
                page.evaluate("App.openCollab()")
                page.wait_for_timeout(300)
            link = page.evaluate("Council.collab.inviteLink('knu-localcreator-2027')")
            check("D1 긴 초대 링크 생성: ?join=…&code=…#cfg= 포함 · 전체 길이 ≥ 400자",
                  link.startswith(APP_BASE + "?join=knu-localcreator-2027&code=RU4AND#cfg=") and len(link) >= 400 and "#cfg=" in link,
                  {"len": len(link), "head": link[:120]})
            box_txt = page.locator("#collabInviteLink").text_content().strip()
            check("D2 링크 칸 텍스트 = 원본 전체 링크(잘린 문자열 아님)", box_txt == link, {"box_len": len(box_txt), "link_len": len(link)})

            geom = page.evaluate("""() => {
              const b = document.getElementById('collabInviteLink');
              const cs = getComputedStyle(b);
              const r = b.getBoundingClientRect();
              const btn = document.getElementById('btnCopyInvite');
              const br = btn.getBoundingClientRect();
              return {h: Math.round(r.height), w: Math.round(r.width), scrollW: b.scrollWidth, clientW: b.clientWidth,
                ws: cs.whiteSpace, ox: cs.overflowX, oy: cs.overflowY, lh: cs.lineHeight, fs: cs.fontSize,
                btnClass: btn.className, btnText: btn.textContent.trim(), btnH: Math.round(br.height), btnW: Math.round(br.width),
                btnPrimaryBg: getComputedStyle(btn).backgroundColor, btnColor: getComputedStyle(btn).color};
            }""")
            check("D3 390px 링크 칸 높이 슬림(44~80px, 실측 %dpx) · 한 줄 nowrap · 가로 스크롤(overflow-x auto)" % geom["h"],
                  geom["h"] <= 80 and geom["h"] >= 40 and geom["ws"] == "nowrap" and geom["ox"] == "auto" and geom["oy"] == "hidden"
                  and geom["scrollW"] > geom["clientW"], geom)
            check("D4 390px 📋 초대 링크 복사 버튼: primary 강조 · 높이 ≥ 30px · 바로 아래(링크 칸과 간격 ≤ 16px)",
                  "primary" in geom["btnClass"] and geom["btnH"] >= 30 and geom["btnText"].startswith("📋") and "초대 링크 복사" in geom["btnText"], geom)
            gap = page.evaluate("""() => {
              const a = document.getElementById('collabInviteLink').getBoundingClientRect();
              const b = document.getElementById('btnCopyInvite').getBoundingClientRect();
              return Math.round(b.top - a.bottom);
            }""")
            check("D5 복사 버튼이 링크 칸 바로 아래(gap %dpx ≤ 16)" % gap, 0 <= gap <= 16, gap)

            # 이메일·비밀번호 칸에 값 입력(사용자 제보 화면과 같은 상태)
            page.fill("#collabEmail", "council@example.com")
            page.fill("#collabPassword", "council-pass-1234")
            page.wait_for_timeout(150)
            filled = read_input_styles(page)
            check("D6 값 입력 후 다크 이메일·비밀번호 칸 글자 대비 ≥ 12:1(흰 배경 아님)",
                  contrast(filled["collabEmail"]["color"], filled["collabEmail"]["bg"]) >= 12
                  and contrast(filled["collabPassword"]["color"], filled["collabPassword"]["bg"]) >= 12
                  and filled["collabEmail"]["bg"] == "rgb(11, 18, 32)", filled)

            # 복사 버튼 클릭 → 클립보드 = 원본 전체 링크
            page.locator("#btnCopyInvite").scroll_into_view_if_needed()
            page.wait_for_timeout(150)
            page.click("#btnCopyInvite")
            page.wait_for_timeout(350)
            clip = page.evaluate("navigator.clipboard.readText()")
            check("D7 [📋 초대 링크 복사] 클립보드 = 원본 전체 URL(한 글자도 자르지 않음, 길이 %d)" % len(link),
                  clip == link, {"clip_len": len(clip), "link_len": len(link), "head": clip[:100]})
            try:
                payload = clip.split("#cfg=", 1)[1] if "#cfg=" in clip else ""
                dec = b64url_decode(payload)
            except Exception as e:
                dec = {"_error": str(e)}
            check("D8 복사된 링크의 #cfg= base64url 디코드 = 원본 firebaseConfig 7개 키와 정확히 일치(축약·손실 0)",
                  dec == CFG_LONG, dec if isinstance(dec, dict) and "_error" in dec else list(dec.keys()) if isinstance(dec, dict) else dec)
            toast = page.locator("#toast").inner_text()
            check("D9 복사 토스트: '원클릭 초대 링크를 복사했습니다'", "원클릭 초대 링크를 복사했습니다" in toast, toast)

            # 스크린샷용 스크롤: ② 로그인 · 팀 합류 섹션이 보이도록
            page.evaluate("""() => {
              const sub = [...document.querySelectorAll('#foldCollab .sub')].find(e => e.textContent.includes('② 로그인'));
              if (sub) window.scrollTo(0, sub.getBoundingClientRect().top + window.scrollY - 118);
            }""")
            page.wait_for_timeout(2700)  # 토스트 사라진 뒤
            page.screenshot(path=str(SHOT), full_page=False)
            check("D10 스크린샷 pwa_council_v122_login_390_dark.png 저장(다크 · 로그인 입력칸 · 슬림 초대 링크 · 복사 버튼)",
                  SHOT.exists() and SHOT.stat().st_size > 12000, SHOT.stat().st_size if SHOT.exists() else 0)
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # E. 가로 넘침 0 (390 / 1280)
        # =====================================================================
        print("\n[E] 가로 넘침 0 — 390px / 1280px")
        try:
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(250)
            ov390 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("E1 390px: 가로 넘침 0 (긴 초대 링크는 칸 안에서만 가로 스크롤)", ov390 <= 1, ov390)
            page.set_viewport_size({"width": 1280, "height": 900})
            page.wait_for_timeout(300)
            ov1280 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            g1280 = page.evaluate("""() => { const b = document.getElementById('collabInviteLink'); const r = b.getBoundingClientRect(); return {h: Math.round(r.height), toolbar: r.width}; }""")
            check("E2 1280px: 가로 넘침 0 · 링크 칸 여전히 한 줄 슬림(높이 %dpx ≤ 80)" % g1280["h"], ov1280 <= 1 and g1280["h"] <= 80, {"ov": ov1280, **g1280})
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(200)
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # =====================================================================
        # F. 콘솔 · 페이지 오류
        # =====================================================================
        print("\n[F] 콘솔·페이지 오류")
        check("F1 콘솔 오류 0건", len(console_errors) == 0, console_errors[:6])
        check("F2 페이지 오류(uncaught) 0건", len(page_errors) == 0, page_errors[:6])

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
