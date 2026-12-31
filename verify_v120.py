#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.2.0 — Playwright 헤드리스 전수 검증 (verify_v120.py)

검증 범위
  A. 부팅·버전(v1.2.0)·서비스워커 캐시·기본 규칙팩 duesByCohort
  B. ④ 설정 학번별 회비 규칙 추가/수정/삭제(범용 규칙팩)
  C. 학번별 회비 자동 계산(75,000 / 150,000 / 부부 2인 300,000) + 불일치 🟡 경고 + 회비 현황 카드
  D. A4 영수증 부착 양식 6줄(행사명·내용·지출처·지출일·금액·영수증번호) + 보조 증빙 2장 나란히 + 캡션 + PDF 1쪽
  E. 전자장부 CSV(UTF-8 BOM) 원본/마스킹 + 합계 행 + 연말 인수인계 결산+규칙팩 JSON
  F. 통장 거래내역 CSV 자동 대조(일치/금액 차이/장부에만 있음/통장에만 있음) + 헤더 유연 매칭 + EUC-KR
  G. 반응형 390/768/1280 가로 넘침 0 · 다크/라이트 스크린샷
  H. 콘솔·페이지 오류 0

실행:  work/pw work/my-council-app/verify_v120.py
산출:  tool-results/pwa_council_v120_results.json
       tool-results/pwa_council_v120_a4_dual.png
       tool-results/pwa_council_v120_dues_csv_390_dark.png
       tool-results/pwa_council_v120_receipt_a4.pdf
"""
import csv
import functools
import http.server
import io
import json
import socketserver
import tempfile
import threading
import traceback
from pathlib import Path

from PIL import Image, ImageDraw
from pypdf import PdfReader
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)

RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "ok": ok, "detail": "" if ok else str(detail)[:400]})
    print(("  PASS " if ok else "  FAIL ") + name + (("  | " + str(detail)[:260]) if (detail and not ok) else ""))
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


def make_photos(tmp: Path):
    tmp.mkdir(parents=True, exist_ok=True)
    # 선명한 영수증 모양 1 (흰 바탕 + 검은 글줄)
    img = Image.new("RGB", (480, 720), "white")
    d = ImageDraw.Draw(img)
    for y in range(90, 660, 26):
        d.rectangle([60, y, 60 + (300 if (y // 26) % 3 else 200), y + 8], fill="black")
    d.rectangle([80, 40, 400, 60], fill="black")
    sharp1 = tmp / "receipt_slot1.png"
    img.save(sharp1)
    # 선명한 보조 증빙 2 (연한 파란 카드전표 모양)
    img2 = Image.new("RGB", (640, 400), "white")
    d2 = ImageDraw.Draw(img2)
    d2.rectangle([0, 0, 640, 70], fill=(37, 99, 235))
    for y in range(110, 360, 30):
        d2.rectangle([50, y, 50 + (380 if (y // 30) % 2 else 260), y + 10], fill="black")
    sharp2 = tmp / "receipt_slot2.png"
    img2.save(sharp2)
    # 흐린 사진(균일 회색)
    blur = tmp / "receipt_blur.png"
    Image.new("RGB", (480, 720), (128, 128, 128)).save(blur)
    return sharp1, sharp2, blur


def make_bank_csvs(sample_ledger, tmp: Path):
    """2026 예시 장부 40행에서 통장 CSV 2종을 만든다.
    bank1(표준 헤더): 12-14-01 지출 누락(장부에만), li_02 금액 75,000→70,000(금액 차이), 후원금 50,000 추가(통장에만)
    bank2(EUC-KR·다른 헤더): li_01 일치 1건 + 후원금 1건
    """
    led = sorted(sample_ledger, key=lambda x: x["seq"])
    tmp.mkdir(parents=True, exist_ok=True)
    lines = ["거래일,적요,입금,출금,잔액"]
    for l in led:
        if l.get("receiptNo") == "12-14-01":
            continue
        amt = l["amount"] - 5000 if l["id"] == "li_02" else l["amount"]
        if l["type"] == "수입":
            lines.append(f'{l["date"]},{l["bankNote"]},"{amt:,}",,')
        else:
            lines.append(f'{l["date"]},{l["bankNote"]},,"{amt:,}",')
    lines.append('2026-12-20,후원금 입금,"50,000",,')
    bank1 = tmp / "bank_standard.csv"
    bank1.write_text("\n".join(lines), encoding="utf-8-sig")

    t2 = ("일자,내용,예금하신금액,찾으신금액,잔액\r\n"
          '2026-06-08,학생회비 납부자 01,"75,000",,1000000\r\n'
          '2026-12-20,후원금 입금,"50,000",,2000000\r\n')
    bank2 = tmp / "bank_euckr_alt.csv"
    bank2.write_bytes(t2.encode("cp949"))
    return bank1, bank2


def main():
    srv, port = start_server()
    base = f"http://127.0.0.1:{port}/index.html"
    tmpdir = Path(tempfile.mkdtemp(prefix="council_v120_"))
    sharp1, sharp2, blur = make_photos(tmpdir / "photos")
    sample = json.loads((ROOT / "presets" / "sample_2026_masked.json").read_text(encoding="utf-8"))
    bank1, bank2 = make_bank_csvs(sample["state"]["ledger"], tmpdir / "bank")
    console_errors = []
    page_errors = []

    def attach(page):
        page.on("console", lambda m: console_errors.append("console:" + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append("pageerror:" + str(e)))

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="Asia/Seoul", locale="ko-KR",
                                  color_scheme="light", accept_downloads=True)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        attach(page)
        page.goto(base, wait_until="load")
        page.wait_for_function("() => window.__councilReady === true", timeout=8000)

        def overflow(p=page):
            return p.evaluate("document.documentElement.scrollWidth - window.innerWidth")

        def load_sample(p=page):
            p.evaluate("App.resetAll()")
            p.wait_for_timeout(220)
            p.click("#btnOnboardSample")
            p.wait_for_selector(".event-card[data-event-id='e1']", timeout=5000)
            p.wait_for_timeout(220)

        def open_audit(p=page):
            p.click("#tabs button[data-tab='audit']")
            p.wait_for_timeout(220)

        def open_settings(p=page):
            p.click("#tabs button[data-tab='settings']")
            p.wait_for_timeout(220)

        def open_fold(fid, p=page):
            # v1.3.4: 팀 공유 카드(#foldCollab)는 #foldAdvanced 안으로 이동 — 먼저 상위 접힘을 연다
            if fid == "foldCollab" and p.locator("#foldAdvanced").count() and not p.locator("#foldAdvanced").evaluate("el => el.open"):
                p.locator("#foldAdvanced > summary").click()
                p.wait_for_timeout(150)
            loc = p.locator(f"#{fid}")
            if not loc.evaluate("el => el.open"):
                p.locator(f"#{fid} > summary").click()
                p.wait_for_timeout(150)

        # ================= A. 부팅 · 버전 · 규칙팩 duesByCohort =================
        print("\n[A] 부팅 · 버전(v1.2.0) · 서비스워커 캐시 · 기본 규칙팩 duesByCohort")
        try:
            check("A1 타이틀 '학생회 자동화'·하단 버전 v1.3.4·Council.version v1.3.4",
                  "학생회 자동화" in page.title() and page.locator("#version").inner_text().strip() == "v1.3.4" and page.evaluate("Council.version") == "v1.3.4",
                  (page.title(), page.locator("#version").inner_text(), page.evaluate("Council.version")))
            sw_txt = page.evaluate("fetch('./sw.js', {cache:'no-store'}).then(r=>r.text())")
            check("A2 sw.js CACHE_NAME = \"my-council-app-v1.3.4\"", 'CACHE_NAME = "my-council-app-v1.3.4"' in sw_txt, sw_txt[:120])
            dues = page.evaluate("Council.DEFAULT_RULEPACK.duesByCohort")
            check("A3 기본 규칙팩 duesByCohort = {24학번:75000, 25학번:75000, 26학번:150000, 27학번:150000}",
                  dues == {"24학번": 75000, "25학번": 75000, "26학번": 150000, "27학번": 150000}, dues)
            eq = page.evaluate("fetch('./presets/rulepack_gyeongnam_localcreator_2026.json', {cache:'no-store'}).then(r=>r.json()).then(j => JSON.stringify(j) === JSON.stringify(Council.DEFAULT_RULEPACK))")
            check("A4 presets 규칙팩 JSON = 내장 기본 규칙팩(duesByCohort 포함 100% 일치)", eq is True)
            check("A5 첫 시작 = 온보딩(빈 상태)", page.locator("#onboarding").is_visible() and page.evaluate("Council.state.events.length") == 0)
            page.click("#btnOnboardDefault")
            page.wait_for_timeout(250)
            check("A6 기본 프리셋 시작·헤더 규칙팩 표시", page.evaluate("Council.state.rulepack.org.department") == "로컬크리에이터학과" and "로컬크리에이터학과" in page.locator("#topRuleName").inner_text())
        except Exception:
            check("A 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # ================= B. ④ 설정 학번별 회비 규칙 편집 =================
        print("\n[B] ④ 설정 → 학번별 회비(duesByCohort) 추가·수정·삭제")
        try:
            open_settings()
            open_fold("foldRule")
            rows = page.locator("#foldRule .cohort-row")
            check("B1 학번별 회비 편집 행 4개(24·25·26·27학번) 표시", rows.count() == 4 and page.locator("#foldRule .cohort-row[data-cohort-key='26학번'] .cohort-amount").input_value() == "150000" and page.locator("#foldRule .cohort-row[data-cohort-key='27학번'] .cohort-amount").input_value() == "150000", rows.count())
            check("B2 안내 문구: 학번 이름·1인당 금액 자유 추가/수정/삭제(범용)", "자유롭게 추가·수정·삭제" in page.locator("#foldRule").inner_text() and "다른 학과에서도" in page.locator("#foldRule").inner_text())
            page.fill("#newCohortLabel", "23학번")
            page.fill("#newCohortAmount", "50000")
            page.click("#btnAddCohort")
            page.wait_for_timeout(250)
            check("B3 학번 추가(23학번 50,000원) → 규칙팩 duesByCohort 반영·행 5개",
                  page.evaluate("Council.state.rulepack.duesByCohort['23학번']") == 50000 and page.locator("#foldRule .cohort-row").count() == 5,
                  page.evaluate("Council.state.rulepack.duesByCohort"))
            open_fold("foldRule")
            amt = page.locator("#foldRule .cohort-row[data-cohort-key='26학번'] .cohort-amount")
            amt.fill("160000")
            page.wait_for_timeout(200)
            check("B4 26학번 금액 150,000→160,000 수정 → 즉시 반영", page.evaluate("Council.state.rulepack.duesByCohort['26학번']") == 160000, page.evaluate("Council.state.rulepack.duesByCohort"))
            lbl = page.locator("#foldRule .cohort-row[data-cohort-key='23학번'] .cohort-label")
            lbl.fill("22학번")
            lbl.dispatch_event("change")
            page.wait_for_timeout(250)
            d2 = page.evaluate("Council.state.rulepack.duesByCohort")
            check("B5 학번 이름 변경(23학번→22학번) → 금액 50,000 유지·키 이동", "22학번" in d2 and "23학번" not in d2 and d2.get("22학번") == 50000, d2)
            open_fold("foldRule")
            page.locator("#foldRule .cohort-row[data-cohort-key='22학번'] [data-cohort-del]").click()
            page.wait_for_timeout(250)
            check("B6 학번 삭제(22학번) → 규칙팩에서 제거·행 4개", "22학번" not in page.evaluate("Council.state.rulepack.duesByCohort") and page.locator("#foldRule .cohort-row").count() == 4)
            page.evaluate("App.resetRulepack()")
            page.wait_for_timeout(250)
            check("B7 규칙팩 기본값 복원 → duesByCohort 원복 {24·25:75000, 26·27:150000}",
                  page.evaluate("Council.state.rulepack.duesByCohort") == {"24학번": 75000, "25학번": 75000, "26학번": 150000, "27학번": 150000},
                  page.evaluate("Council.state.rulepack.duesByCohort"))
        except Exception:
            check("B 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # ================= C. 학번별 회비 자동 계산 · 불일치 경고 · 회비 현황 =================
        print("\n[C] 학번별 회비 자동 계산(75,000 / 150,000 / 부부 합산 300,000) · 불일치 🟡 · 회비 현황")
        try:
            page.evaluate("App.resetAll()")
            page.wait_for_timeout(220)
            page.click("#btnOnboardDefault")
            page.wait_for_timeout(220)
            open_audit()
            check("C1 전자장부 요약 카드·수입 입력 폼 표시(빈 장부)",
                  page.locator("#ledgerCard").is_visible() and page.locator("#incomeForm").is_visible() and "수입 0" in page.locator("#ledgerCard").inner_text())
            opts = page.locator("#inCohort option").all_inner_texts()
            check("C2 학번 선택지: (선택 없음) + 24·25·26·27학번(금액 표시)",
                  len(opts) == 5 and any("24학번" in o and "75,000" in o for o in opts) and any("26학번" in o and "150,000" in o for o in opts) and any("27학번" in o and "150,000" in o for o in opts), opts)
            # 회비 납부 입력 간소화: 입학년도 + 성명 → 학년 + 회비 + 통장내역 자동
            page.fill("#inEntryYear", "26")
            page.wait_for_timeout(150)
            grade26 = page.locator("#inGrade").get_attribute("data-grade")
            note26 = page.input_value("#inBankNote")
            check("C2b 입학년도 26 입력 → 1학년·150,000원·26학번 선택·통장내역 '26학번 ○○○ 학생회비 납부' 자동",
                  grade26 == "1학년" and "1학년" in page.locator("#inGrade").inner_text() and page.input_value("#inAmount") == "150000"
                  and page.input_value("#inCohort") == "26학번" and page.locator("#inExpected").inner_text() == "예상 회비 150,000원 (26학번)"
                  and note26 == "26학번 ○○○ 학생회비 납부", (grade26, page.input_value("#inAmount"), note26))
            page.fill("#inDepositor", "홍길동")
            page.wait_for_timeout(150)
            check("C2c 성명 홍길동 입력 → 통장내역 '26학번 홍길동 학생회비 납부' 자동 제안·금액 유지",
                  page.input_value("#inBankNote") == "26학번 홍길동 학생회비 납부" and page.input_value("#inAmount") == "150000", page.input_value("#inBankNote"))
            page.fill("#inEntryYear", "25")
            page.wait_for_timeout(150)
            check("C2d 입학년도 25 입력 → 2학년·75,000원·25학번 자동",
                  page.locator("#inGrade").get_attribute("data-grade") == "2학년" and page.input_value("#inAmount") == "75000"
                  and page.input_value("#inCohort") == "25학번" and page.locator("#inExpected").inner_text() == "예상 회비 75,000원 (25학번)",
                  (page.locator("#inGrade").get_attribute("data-grade"), page.input_value("#inAmount")))
            page.fill("#inEntryYear", "2026")
            page.wait_for_timeout(150)
            check("C2e 입학년도 2026(4자리)도 허용 → 1학년·150,000원",
                  page.locator("#inGrade").get_attribute("data-grade") == "1학년" and page.input_value("#inAmount") == "150000" and page.input_value("#inCohort") == "26학번")
            page.fill("#inHeadcount", "2")
            page.wait_for_timeout(150)
            check("C2f 인원 2명 → 300,000원 자동·예상 '26학번 × 2명'",
                  page.input_value("#inAmount") == "300000" and "(26학번 × 2명)" in page.locator("#inExpected").inner_text() and page.locator("#inWarn").is_hidden())
            page.fill("#inEntryYear", "24")
            page.wait_for_timeout(150)
            check("C2g 입학년도 24 → 3학년·75,000원(×2명=150,000원)",
                  page.locator("#inGrade").get_attribute("data-grade") == "3학년" and page.input_value("#inAmount") == "150000" and page.input_value("#inCohort") == "24학번")
            # C3 이하 시나리오용 준비: 인원 1·성명 비우기·24학번 선택
            page.fill("#inHeadcount", "1")
            page.fill("#inDepositor", "")
            page.select_option("#inCohort", "24학번")
            page.wait_for_timeout(150)
            check("C3 24학번 선택 → 금액 자동 75,000·'예상 회비 75,000원 (24학번)'",
                  page.input_value("#inAmount") == "75000" and page.locator("#inExpected").inner_text() == "예상 회비 75,000원 (24학번)",
                  (page.input_value("#inAmount"), page.locator("#inExpected").inner_text()))
            page.select_option("#inCohort", "26학번")
            page.wait_for_timeout(150)
            check("C4 26학번 선택 → 금액 자동 150,000·'예상 회비 150,000원 (26학번)'",
                  page.input_value("#inAmount") == "150000" and page.locator("#inExpected").inner_text() == "예상 회비 150,000원 (26학번)",
                  (page.input_value("#inAmount"), page.locator("#inExpected").inner_text()))
            page.fill("#inHeadcount", "2")
            page.wait_for_timeout(150)
            check("C5 26학번 인원수 2(부부 합산) → 금액 300,000 자동·경고 없음",
                  page.input_value("#inAmount") == "300000" and page.locator("#inExpected").inner_text() == "예상 회비 300,000원 (26학번 × 2명)" and page.locator("#inWarn").is_hidden(),
                  (page.input_value("#inAmount"), page.locator("#inExpected").inner_text()))
            page.fill("#inAmount", "150000")
            page.wait_for_timeout(150)
            wtxt = page.locator("#inWarn").inner_text()
            check("C6 금액을 150,000으로 바꾸면 🟡 불일치 경고('예상 300,000원 / 입력 150,000원')",
                  page.locator("#inWarn").is_visible() and "불일치" in wtxt and "예상 300,000원 / 입력 150,000원" in wtxt and "-150,000" in wtxt, wtxt)
            page.fill("#inAmount", "300000")
            page.wait_for_timeout(150)
            check("C7 금액을 300,000으로 되돌리면 경고 사라짐", page.locator("#inWarn").is_hidden())
            # 1) 26학번 2명 300,000 정상
            page.fill("#inDate", "2026-12-01")
            page.fill("#inBankNote", "김철수 학생회비")
            page.fill("#inDepositor", "김철수")
            page.fill("#inMemo", "부부 합산 입금")
            page.click("#btnAddIncome")
            page.wait_for_timeout(250)
            r1 = page.evaluate("Council.state.ledger[Council.state.ledger.length-1]")
            check("C8 수입 등록 #1: 26학번×2명 300,000원 (cohort·headcount 저장·불일치 없음)",
                  r1["type"] == "수입" and r1["category"] == "학생회비" and r1["date"] == "2026-12-01" and r1["amount"] == 300000 and r1.get("cohort") == "26학번" and r1.get("headcount") == 2 and r1.get("depositor") == "김철수" and page.evaluate("(r)=>Council.duesMismatch(r)", r1) is None,
                  r1)
            # 2) 24학번 1명 75,000 지각(기한미준수)
            page.select_option("#inCohort", "24학번")
            page.wait_for_timeout(120)
            page.fill("#inHeadcount", "1")
            page.fill("#inDate", "2026-12-10")
            page.fill("#inBankNote", "이영희 학생회비")
            page.fill("#inDepositor", "이영희")
            page.check("#inLate")
            page.wait_for_timeout(120)
            page.click("#btnAddIncome")
            page.wait_for_timeout(250)
            r2 = page.evaluate("Council.state.ledger[Council.state.ledger.length-1]")
            check("C9 수입 등록 #2: 24학번 75,000원·기한미준수(lateFlag) 저장",
                  r2["amount"] == 75000 and r2.get("cohort") == "24학번" and r2.get("headcount") == 1 and r2.get("lateFlag") is True and page.evaluate("(r)=>Council.duesMismatch(r)", r2) is None, r2)
            # 3) 26학번 1명인데 100,000 입금 → 불일치
            page.select_option("#inCohort", "26학번")
            page.wait_for_timeout(120)
            page.fill("#inHeadcount", "1")
            page.fill("#inAmount", "100000")
            page.wait_for_timeout(150)
            warn_before = page.locator("#inWarn").inner_text()
            page.fill("#inDate", "2026-12-12")
            page.fill("#inBankNote", "박민수 학생회비")
            page.fill("#inDepositor", "박민수")
            page.click("#btnAddIncome")
            page.wait_for_timeout(250)
            r3 = page.evaluate("Council.state.ledger[Council.state.ledger.length-1]")
            mm3 = page.evaluate("(r)=>Council.duesMismatch(r)", r3)
            toast_txt = page.locator("#toast").inner_text()
            check("C10 수입 등록 #3: 26학번 1명 100,000원 → 예상 150,000 대비 -50,000 🟡 불일치 검출·토스트 경고",
                  warn_before and "예상 150,000원 / 입력 100,000원" in warn_before and mm3 and mm3["expected"] == 150000 and mm3["actual"] == 100000 and mm3["diff"] == -50000 and "차이" in toast_txt,
                  (mm3, toast_txt))
            check("C11 장부 3행·수입 합계 475,000·지출 0·잔액 475,000",
                  page.evaluate("Council.state.ledger.length") == 3 and page.evaluate("Council.ledgerTotals().income") == 475000 and page.evaluate("Council.ledgerTotals().balance") == 475000,
                  page.evaluate("Council.ledgerTotals()"))
            # 회비 현황 카드
            ds = page.evaluate("Council.duesStatus()")
            check("C12 회비 현황 집계: 3건 475,000원·기한미준수 1건·불일치 1건",
                  ds["totalCount"] == 3 and ds["totalSum"] == 475000 and ds["lateCount"] == 1 and ds["mismatchCount"] == 1, ds)
            total_badge = page.locator("#duesTotalBadge").inner_text()
            late_badge = page.locator("#duesLateBadge").inner_text()
            mis_badge = page.locator("#duesMismatchBadge").inner_text() if page.locator("#duesMismatchBadge").count() else ""
            check("C13 회비 현황 카드 배지: '학생회비 3건 · 475,000원'·'기한미준수 1건'·'🟡 예상 회비 불일치 1건'",
                  "학생회비 3건 · 475,000원" in total_badge and "기한미준수 1건" in late_badge and "불일치 1건" in mis_badge,
                  (total_badge, late_badge, mis_badge))
            g26 = page.locator("#duesCard .dues-row[data-cohort='26학번']").inner_text().replace("\n", " ")
            g24 = page.locator("#duesCard .dues-row[data-cohort='24학번']").inner_text().replace("\n", " ")
            check("C14 학번별 건수/합계·기한미준수 분리: 26학번 2건 400,000원(기한미준수 0건·🟡1건) / 24학번 1건 75,000원(기한미준수 1건)",
                  "2건 · 400,000원" in g26 and "기한미준수 0건" in g26 and "🟡 1건" in g26 and "1건 · 75,000원" in g24 and "기한미준수 1건" in g24, (g26, g24))
            card_txt = page.locator("#duesCard").inner_text()
            check("C15 회비 현황 카드에 개인정보(입금자 이름) 없음 — 김철수·이영희·박민수 미표시",
                  all(n not in card_txt for n in ["김철수", "이영희", "박민수"]))
            # 전자장부 전체 보기: 불일치 배지
            open_fold("foldLedger")
            wcnt = page.locator("#foldLedger [data-dues-warn]").count()
            wt = page.locator("#foldLedger [data-dues-warn]").first.inner_text() if wcnt else ""
            row1_txt = page.locator(f"#foldLedger [data-ledger-id='{r1['id']}']").inner_text().replace("\n", " ")
            check("C16 전자장부 목록: 불일치 행 1개에 🟡 '예상 150,000원 불일치' 배지·정상 행 26학번 ×2 배지",
                  wcnt == 1 and "예상 150,000원 불일치" in wt and "26학번 ×2" in row1_txt, (wcnt, wt, row1_txt))
            helper = page.evaluate("[Council.duesExpected('24학번',1), Council.duesExpected('26학번',2), Council.duesExpected('99학번',1)]")
            check("C17 duesExpected: 24학번×1=75,000 / 26학번×2=300,000 / 없는 학번=null", helper == [75000, 300000, None], helper)
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # ================= CB. 특별예산 · 연간 배분 계산기(fiscalYear 롤오버) · 주요 행사 6종 · 예산 배분표 CSV =================
        print("\n[CB] 특별예산 편성 · 학번별 회비 연간 배분 계산기(fiscalYear 롤오버) · 주요 행사 6종 프리셋 · 예산 배분표 CSV")
        try:
            page.evaluate("App.resetAll()")
            page.wait_for_timeout(220)
            page.click("#btnOnboardDefault")
            page.wait_for_timeout(220)
            open_audit()
            rp = page.evaluate("({fy: Council.state.rulepack.fiscalYear, sy: Council.state.rulepack.studyYears, df: Council.state.rulepack.defaultFreshmanDues, sb: Council.state.rulepack.specialBudgets, pe: Council.state.rulepack.presetEvents, dc: Council.state.rulepack.duesByCohort})")
            check("CB1 기본 규칙팩: fiscalYear 2026·studyYears 3·defaultFreshmanDues 150000·specialBudgets 1건(과티 제작·배부 20×30,000)·presetEvents 6종·duesByCohort 4학번",
                  rp["fy"] == 2026 and rp["sy"] == 3 and rp["df"] == 150000
                  and len(rp["sb"]) == 1 and rp["sb"][0]["name"] == "과티 제작·배부" and rp["sb"][0]["count"] == 20 and rp["sb"][0]["unit"] == 30000
                  and rp["pe"] == ["미래라이프대학 체육대회", "로컬크리에이터학과 종강총회", "경남대학교 축제", "로컬브랜딩 현장체험 및 탐구", "입학식", "졸업식"]
                  and rp["dc"] == {"24학번": 75000, "25학번": 75000, "26학번": 150000, "27학번": 150000}, rp)
            check("CB2 감사 탭에 특별예산·연간 배분 계산기·주요 행사 배분표 카드 표시",
                  page.locator("#specialBudgetCard").is_visible() and page.locator("#allocationCard").is_visible() and page.locator("#presetEventsCard").is_visible())
            gline = page.locator("#generalAvailLine").inner_text().replace("\n", " ")
            check("CB3 특별예산 20 × 30,000 = 600,000원 자동 계산·합계 배지·일반 행사 배분 가능액 1줄",
                  page.locator("[data-sb-amt='0']").inner_text() == "600,000원"
                  and "특별예산 합계 600,000원" in page.locator("#specialBudgetTotalBadge").inner_text()
                  and "총 가용 예산 0 − 특별예산 600,000 =" in gline and "특별예산 제외 일반 행사 배분 가능액 -600,000원" in gline,
                  (page.locator("[data-sb-amt='0']").inner_text(), gline))
            page.fill("#specialBudgetCard [data-sb='count']", "10")
            page.wait_for_timeout(120)
            a1 = page.locator("[data-sb-amt='0']").inner_text()
            b1 = page.locator("#specialBudgetTotalBadge").inner_text()
            page.fill("#specialBudgetCard [data-sb='unit']", "35000")
            page.wait_for_timeout(120)
            a2 = page.locator("[data-sb-amt='0']").inner_text()
            page.fill("#specialBudgetCard [data-sb='count']", "20")
            page.fill("#specialBudgetCard [data-sb='unit']", "30000")
            page.wait_for_timeout(120)
            a3 = page.locator("[data-sb-amt='0']").inner_text()
            check("CB4 특별예산 수정: 10×30,000=300,000 → 10×35,000=350,000 → 원복 20×30,000=600,000 (즉시)",
                  a1 == "300,000원" and "300,000원" in b1 and a2 == "350,000원" and a3 == "600,000원" and page.evaluate("Council.specialBudgetTotal()") == 600000, (a1, b1, a2, a3))
            page.click("#btnAddSpecialBudget")
            page.wait_for_timeout(200)
            page.fill("#specialBudgetCard .special-row[data-sb-index='1'] [data-sb='name']", "간식")
            page.fill("#specialBudgetCard .special-row[data-sb-index='1'] [data-sb='count']", "30")
            page.fill("#specialBudgetCard .special-row[data-sb-index='1'] [data-sb='unit']", "5000")
            page.wait_for_timeout(150)
            add_amt = page.locator("[data-sb-amt='1']").inner_text()
            add_total = page.locator("#specialBudgetTotalBadge").inner_text()
            page.locator("#specialBudgetCard .special-row[data-sb-index='1'] button").click()
            page.wait_for_timeout(200)
            check("CB5 특별예산 자유 추가/삭제: 간식 30×5,000=150,000 합계 750,000 → 삭제 후 600,000",
                  add_amt == "150,000원" and "750,000원" in add_total and page.locator("#specialBudgetCard .special-row").count() == 1 and page.evaluate("Council.specialBudgetTotal()") == 600000, (add_amt, add_total))
            check("CB6 연간 배분 계산기 기본: 기준 학년도 2026 · 재학년수 3 · 4개 학번",
                  page.input_value("#fiscalYearSelect") == "2026" and page.input_value("#studyYearsInput") == "3" and page.locator("#allocationCard .alloc-row[data-alloc-cohort]").count() == 4)
            gl = page.locator("#allocationCard [data-alloc-grade]").all_inner_texts()
            fees = page.evaluate("Council.duesAllocation().rows.map(r => r.fee)")
            check("CB7 학년 라벨: 24학번 (3학년)·25학번 (2학년)·26학번 (1학년)·27학번 (신입생) · 회비 75,000/75,000/150,000/150,000",
                  gl == ["(3학년)", "(2학년)", "(1학년)", "(신입생)"] and fees == [75000, 75000, 150000, 150000], (gl, fees))
            for k, v in {"24학번": "12", "25학번": "10", "26학번": "8", "27학번": "6"}.items():
                page.fill(f"#allocationCard [data-alloc-hc='{k}']", v)
                page.wait_for_timeout(80)
            al = page.evaluate("Council.duesAllocation()")
            by = {r["cohort"]: r for r in al["rows"]}
            check("CB8 인원 입력 → 학번별 합계(12×75,000=900,000 / 10×75,000=750,000 / 8×150,000=1,200,000 / 6×150,000=900,000)",
                  by["24학번"]["cohortTotal"] == 900000 and by["25학번"]["cohortTotal"] == 750000 and by["26학번"]["cohortTotal"] == 1200000 and by["27학번"]["cohortTotal"] == 900000, al["rows"])
            check("CB9 ÷ 재학년수 3: 연간 배분액 300,000/250,000/400,000/300,000 · 총 연간 가용액 1,250,000원",
                  by["24학번"]["annual"] == 300000 and by["25학번"]["annual"] == 250000 and by["26학번"]["annual"] == 400000 and by["27학번"]["annual"] == 300000
                  and al["annualTotal"] == 1250000 and page.locator("#annualTotalBadge").inner_text() == "총 연간 가용액 1,250,000원"
                  and page.locator("[data-alloc-annual='24학번']").inner_text() == "300,000원",
                  (al["annualTotal"], page.locator("#annualTotalBadge").inner_text()))
            page.fill("#studyYearsInput", "4")
            page.wait_for_timeout(200)
            al4 = page.evaluate("Council.duesAllocation()")
            check("CB10 studyYears 4 변경 → 즉시 재계산: 225,000/187,500/300,000/225,000 · 총 937,500원",
                  [r["annual"] for r in al4["rows"]] == [225000, 187500, 300000, 225000] and al4["annualTotal"] == 937500
                  and page.locator("#annualTotalBadge").inner_text() == "총 연간 가용액 937,500원", al4)
            page.fill("#studyYearsInput", "3")
            page.wait_for_timeout(200)
            check("CB11 studyYears 3 원복 → 총 연간 가용액 1,250,000원", page.evaluate("Council.duesAllocation().annualTotal") == 1250000 and page.locator("#annualTotalBadge").inner_text() == "총 연간 가용액 1,250,000원")
            # fiscalYear 롤오버: 2026 → 2027 → 2028
            page.select_option("#fiscalYearSelect", "2027")
            page.wait_for_timeout(300)
            al27 = page.evaluate("Council.duesAllocation()")
            b27 = {r["cohort"]: r for r in al27["rows"]}
            g27 = page.locator("#allocationCard [data-alloc-grade]").all_inner_texts()
            check("CB12 fiscalYear 2027: 24학번 졸업(배분 제외)·25학번 3학년·26학번 2학년·27학번 1학년 · 총 연간 950,000원",
                  b27["24학번"]["excluded"] is True and "졸업(배분 제외)" in g27[0] and page.locator("[data-alloc-cohort='24학번']").get_attribute("data-excluded") == "1"
                  and page.locator("[data-alloc-annual='24학번']").inner_text() == "제외"
                  and b27["25학번"]["grade"] == 3 and b27["26학번"]["grade"] == 2 and b27["27학번"]["grade"] == 1
                  and al27["annualTotal"] == 950000 and page.locator("#annualTotalBadge").inner_text() == "총 연간 가용액 950,000원",
                  (g27, [r["annual"] for r in al27["rows"]]))
            page.select_option("#fiscalYearSelect", "2028")
            page.wait_for_timeout(300)
            al28 = page.evaluate("Council.duesAllocation()")
            b28 = {r["cohort"]: r for r in al28["rows"]}
            g28 = page.locator("#allocationCard [data-alloc-grade]").all_inner_texts()
            check("CB13 fiscalYear 2028: 24·25학번 졸업(배분 제외)·26(3학년)·27(2학년)·28학번 자동 추가(1학년·150,000원·인원 0) · 총 연간 700,000원",
                  b28["24학번"]["excluded"] is True and b28["25학번"]["excluded"] is True and b28["26학번"]["grade"] == 3 and b28["27학번"]["grade"] == 2
                  and "28학번" in b28 and b28["28학번"]["fee"] == 150000 and b28["28학번"]["headcount"] == 0 and b28["28학번"]["grade"] == 1
                  and "(1학년)" in g28[-1] and page.evaluate("Council.state.rulepack.duesByCohort['28학번']") == 150000
                  and al28["annualTotal"] == 700000 and page.locator("#annualTotalBadge").inner_text() == "총 연간 가용액 700,000원",
                  (g28, al28["annualTotal"], b28.get("28학번")))
            page.fill("#allocationCard [data-alloc-hc='28학번']", "3")
            page.wait_for_timeout(200)
            check("CB14 28학번 인원 3 → 450,000 ÷3 = 150,000 · 총 연간 가용액 850,000원 즉시 반영",
                  page.locator("[data-alloc-total='28학번']").inner_text() == "450,000원" and page.locator("[data-alloc-annual='28학번']").inner_text() == "150,000원"
                  and page.evaluate("Council.duesAllocation().annualTotal") == 850000 and page.locator("#annualTotalBadge").inner_text() == "총 연간 가용액 850,000원")
            page.fill("#studyYearsInput", "4")
            page.wait_for_timeout(200)
            al28_4 = page.evaluate("Council.duesAllocation()")
            check("CB15 fiscalYear 2028·studyYears 4 → 25학번(4학년) 재포함 재계산 825,000원",
                  al28_4["annualTotal"] == 825000 and page.locator("#annualTotalBadge").inner_text() == "총 연간 가용액 825,000원", al28_4["annualTotal"])
            page.locator("#studyYearsInput").evaluate("el => el.blur()")
            page.wait_for_timeout(120)
            # 후속 예산 요약·배분표·CSV 검증을 위해 깨끗한 상태로
            page.evaluate("App.resetAll()")
            page.wait_for_timeout(220)
            page.click("#btnOnboardDefault")
            page.wait_for_timeout(220)
            open_audit()
            for k, v in {"24학번": "12", "25학번": "10", "26학번": "8", "27학번": "6"}.items():
                page.fill(f"#allocationCard [data-alloc-hc='{k}']", v)
                page.wait_for_timeout(60)
            page.fill("#carryoverInput", "1000000")
            page.wait_for_timeout(150)
            s1 = page.locator("#budgetSummaryLine").inner_text().replace("\n", " ")
            check("CB16 가용 예산 요약 1줄: 이월금 1,000,000 + 올해 수납액 0 − 특별예산 600,000 = 400,000원",
                  "이월금 1,000,000 + 올해 수납액 0 − 특별예산 600,000 = 400,000원" in s1, s1)
            page.select_option("#inCohort", "24학번")
            page.wait_for_timeout(120)
            page.fill("#inHeadcount", "12")
            page.wait_for_timeout(120)
            page.fill("#inDate", "2026-12-01")
            page.fill("#inBankNote", "24학번 일괄 학생회비")
            page.fill("#inDepositor", "홍길동")
            check("CB17 수입 입력: 입학년도 24·인원 12 → 3학년·900,000원 자동",
                  page.input_value("#inAmount") == "900000" and page.locator("#inGrade").get_attribute("data-grade") == "3학년")
            page.click("#btnAddIncome")
            page.wait_for_timeout(250)
            s2 = page.locator("#budgetSummaryLine").inner_text().replace("\n", " ")
            ga2 = page.locator("#generalAvailLine").inner_text().replace("\n", " ")
            check("CB18 올해 수납액 900,000 반영: 이월금 1,000,000 + 900,000 − 600,000 = 1,300,000원 (일반 행사 배분 가능액)",
                  "이월금 1,000,000 + 올해 수납액 900,000 − 특별예산 600,000 = 1,300,000원" in s2
                  and "특별예산 제외 일반 행사 배분 가능액 1,300,000원" in ga2, (s2, ga2))
            check("CB19 수입 등록 후에도 인원수(12/10/8/6) 유지·총 연간 가용액 1,250,000원",
                  page.input_value("#allocationCard [data-alloc-hc='24학번']") == "12" and page.evaluate("Council.duesAllocation().annualTotal") == 1250000)
            pnames = page.locator("#presetEventsCard .preset-row .preset-name").all_inner_texts()
            check("CB20 주요 행사 6종 프리셋 이름 정확",
                  pnames == ["미래라이프대학 체육대회", "로컬크리에이터학과 종강총회", "경남대학교 축제", "로컬브랜딩 현장체험 및 탐구", "입학식", "졸업식"], pnames)
            for name, val in [("미래라이프대학 체육대회", "300000"), ("로컬크리에이터학과 종강총회", "250000"), ("경남대학교 축제", "400000"), ("로컬브랜딩 현장체험 및 탐구", "150000"), ("입학식", "100000"), ("졸업식", "100000")]:
                page.fill(f"#presetEventsCard [data-preset-alloc='{name}']", val)
                page.wait_for_timeout(60)
            check("CB21 배정 예산 합계 1,300,000원 = 가용 예산 1,300,000원 → 잔여 0원 (배정 합계 vs 가용 잔여 실시간)",
                  page.evaluate("Council.presetBudgetRows().allocatedTotal") == 1300000
                  and "배정 합계 1,300,000원" in page.locator("#presetAllocBadge").inner_text()
                  and page.locator("#presetRemainBadge").inner_text() == "가용 예산 잔여 0원"
                  and "가용 예산 잔여 0원" in page.locator("#presetSummaryLine").inner_text().replace("\n", " "),
                  (page.locator("#presetAllocBadge").inner_text(), page.locator("#presetRemainBadge").inner_text()))
            page.fill("#presetEventsCard [data-preset-alloc='졸업식']", "200000")
            page.wait_for_timeout(150)
            over_txt = page.locator("#presetRemainBadge").inner_text()
            over_cls = page.locator("#presetRemainBadge").get_attribute("class")
            page.fill("#presetEventsCard [data-preset-alloc='졸업식']", "100000")
            page.wait_for_timeout(150)
            check("CB22 배정 초과(졸업식 200,000) → 잔여 -100,000원 🔴 경고 → 원복 0원",
                  "가용 예산 잔여 -100,000원" in over_txt and "red" in over_cls
                  and page.locator("#presetRemainBadge").inner_text() == "가용 예산 잔여 0원", (over_txt, over_cls))
            page.locator("#presetEventsCard [data-preset-add='미래라이프대학 체육대회']").click()
            page.wait_for_timeout(250)
            ev_new = page.evaluate("(()=>{const e=Council.state.events.find(x=>x.presetName==='미래라이프대학 체육대회'); return e ? {id:e.id, name:e.name, budget:e.budgetPlanned, docs:Council.state.docs.filter(d=>d.eventId===e.id).map(d=>d.kind)} : null;})()")
            check("CB23 원클릭 행사 추가: 미래라이프대학 체육대회 → 행사 생성·문서 4종·배정 예산 300,000 연동",
                  ev_new is not None and ev_new["name"] == "미래라이프대학 체육대회" and ev_new["budget"] == 300000 and ev_new["docs"] == ["기획안", "예산안", "결산안", "결과보고서"], ev_new)
            check("CB24 행사 추가 후 버튼이 '행사 열기'로 바뀜", page.locator("#presetEventsCard [data-preset-open='미래라이프대학 체육대회']").count() == 1)
            page.locator("#presetEventsCard [data-preset-add='입학식']").click()
            page.wait_for_timeout(250)
            check("CB25 입학식도 원클릭 추가 → 행사 2건·문서 8건", page.evaluate("Council.state.events.length") == 2 and page.evaluate("Council.state.docs.length") == 8)
            ev_id = ev_new["id"]
            page.evaluate(f"App.openEvent('{ev_id}')")
            page.wait_for_timeout(250)
            page.click("#btnAddReceipt")
            page.wait_for_timeout(300)
            page.fill("#receiptForm input[data-field='merchant']", "학원문구")
            page.fill("#receiptForm input[data-field='content']", "과티·현수막 제작")
            page.locator("#receiptForm .line-item input[data-f='item']").fill("과티")
            page.locator("#receiptForm .line-item input[data-f='unit']").fill("50000")
            page.locator("#receiptForm .line-item input[data-f='qty']").fill("1")
            page.wait_for_timeout(200)
            page.locator("#receiptForm button:has-text('닫기')").click()
            page.wait_for_timeout(150)
            open_audit()
            check("CB26 전자장부 지출 자동 연동: 미래라이프대학 체육대회 집행 50,000원·잔액 250,000원 (배정 300,000−50,000)",
                  page.locator("[data-preset-spent='미래라이프대학 체육대회']").inner_text() == "50,000원"
                  and page.locator("[data-preset-remain='미래라이프대학 체육대회']").inner_text() == "250,000원"
                  and page.evaluate("Council.ledgerTotals().expense") == 50000,
                  (page.locator("[data-preset-spent='미래라이프대학 체육대회']").inner_text(), page.locator("[data-preset-remain='미래라이프대학 체육대회']").inner_text()))
            with page.expect_download() as dl_b:
                page.click("#btnExportBudgetCsv")
            b_name = dl_b.value.suggested_filename
            b_bytes = Path(dl_b.value.path()).read_bytes()
            b_txt = b_bytes.decode("utf-8-sig")
            b_rows = list(csv.reader(io.StringIO(b_txt)))
            check("CB27 예산 배분표 CSV: 파일명 council_budget_YYYY-MM-DD.csv·UTF-8 BOM",
                  b_name.startswith("council_budget_") and b_name.endswith(".csv") and b_bytes[:3] == b"\xef\xbb\xbf", (b_name, b_bytes[:3]))
            flat = ["|".join(r) for r in b_rows]
            ok_sb = "과티 제작·배부|20|30000|600000" in flat and "특별예산 합계|||600000" in flat
            ok_alloc = ("24학번 (3학년)|2026|3|75000|12|900000|300000|N" in flat) and "총 연간 가용액||||||1250000|" in flat and ("28학번" not in b_txt)
            ok_preset = all(any(n in f for f in flat) for n in ["미래라이프대학 체육대회", "로컬크리에이터학과 종강총회", "경남대학교 축제", "로컬브랜딩 현장체험 및 탐구", "입학식", "졸업식"]) \
                        and "미래라이프대학 체육대회|300000|50000|250000|O" in flat and "배정 합계|1300000|50000|1250000|" in flat and "입학식|100000|0|100000|O" in flat
            ok_sum = "이월금|1000000" in flat and "올해 수납액|900000" in flat and "특별예산|600000" in flat and "특별예산 제외 일반 행사 배분 가능액|1300000" in flat and "배정 합계|1300000" in flat and "가용 예산 잔여액|0" in flat
            check("CB28 예산 배분표 CSV 내용: [특별예산]·[학번별 회비·연간 배분]·[주요 행사 배분]·[가용 예산 요약] (집행 50,000·잔여 0)",
                  ok_sb and ok_alloc and ok_preset and ok_sum, (ok_sb, ok_alloc, ok_preset, ok_sum))
            open_settings()
            open_fold("foldBackup")
            with page.expect_download() as dl_b2:
                page.click("#btnExportBudgetCsvSettings")
            check("CB29 ④ 설정 예산 배분표 CSV 버튼 = 동일 바이트", Path(dl_b2.value.path()).read_bytes() == b_bytes)
            open_fold("foldRule")
            sy_val = page.locator("#foldRule input[data-path='studyYears']").input_value()
            df_val = page.locator("#foldRule input[data-path='defaultFreshmanDues']").input_value()
            check("CB30 ④ 설정 규칙팩에 studyYears(3)·defaultFreshmanDues(150000)·presetEvents 편집(6행)·특별예산 편집 노출",
                  sy_val == "3" and df_val == "150000" and page.locator("#foldRule .preset-edit-row").count() == 6 and page.locator("#foldRule #specialBudgetCard .special-row").count() == 1,
                  (sy_val, df_val, page.locator("#foldRule .preset-edit-row").count()))
            page.fill("#newPresetName", "개강총회")
            page.click("#btnAddPresetEvent")
            page.wait_for_timeout(200)
            check("CB31 주요 행사 프리셋 이름 추가 → 7종·'개강총회'", page.evaluate("Council.state.rulepack.presetEvents.length") == 7 and page.evaluate("Council.state.rulepack.presetEvents[6]") == "개강총회")
            page.evaluate("App.delPresetEvent(6)")
            page.wait_for_timeout(200)
            check("CB32 프리셋 행사 이름 삭제 후 6종 복귀", page.evaluate("Council.state.rulepack.presetEvents.length") == 6)
        except Exception:
            check("CB 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # ================= KY. K-YOULIFE 입력 마감 신호등 배지 =================
        print("\n[KY] K-YOULIFE 입력 마감 D-day 신호등 배지(여유/임박/초과/완료 · 요약 칩 · 영업일 변경 재계산)")
        try:
            page.evaluate("App.resetAll()")
            page.wait_for_timeout(220)
            page.click("#btnOnboardDefault")
            page.wait_for_timeout(220)
            open_audit()
            anchors = page.evaluate("""() => {
              const rp = Council.state.rulepack, hm = Council.holidayMap(rp);
              const d = new Date();
              const today = d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
              const add = (s, n) => { const p = s.split('-').map(Number); const dt = new Date(Date.UTC(p[0], p[1]-1, p[2]+n)); return dt.getUTCFullYear() + '-' + String(dt.getUTCMonth()+1).padStart(2,'0') + '-' + String(dt.getUTCDate()).padStart(2,'0'); };
              const dlOf = s => Council.calcDeadlineDate(s, rp.deadlines.ledger_entry, hm);
              const cls = dl => { const lb = Council.ddayLabel(dl, hm); return lb === '기한 지남' ? 'red' : (lb === 'D-DAY' || lb === 'D-1' || lb === 'D-2') ? 'yellow' : 'green'; };
              const out = { today };
              out.green = { date: today, deadline: dlOf(today), label: Council.ddayLabel(dlOf(today), hm) };
              let redBest = null;
              for (let i = -80; i <= 30; i++) {
                const ds = add(today, i); const dl = dlOf(ds); const c = cls(dl);
                if (c === 'yellow' && !out.yellow) out.yellow = { date: ds, deadline: dl, label: Council.ddayLabel(dl, hm) };
                if (c === 'red') redBest = { date: ds, deadline: dl, label: Council.ddayLabel(dl, hm) };
              }
              out.red = redBest;
              const mk = (id, a, amt) => ({ id, seq: 900 + Council.state.ledger.length, type: '수입', category: '기타', date: a.date, eventId: null, bankNote: 'K-YOULIFE 테스트 ' + id, amount: amt, receiptNo: '', payType: '', specialNote: '', lateFlag: false, lines: [] });
              Council.state.ledger.push(mk('ky_green', out.green, 10000), mk('ky_yellow', out.yellow, 20000), mk('ky_red', out.red, 30000));
              App.rerender();
              return out;
            }""")
            print("    (오늘 " + anchors["today"] + " · green dl " + anchors["green"]["deadline"] + " · yellow dl " + anchors["yellow"]["deadline"] + " · red dl " + anchors["red"]["deadline"] + ")")
            check("KY1 신호등 요약 칩: '입력 대기 3건 · 임박/초과 2건' · 🟢1 🟡1 🔴1 ☑0",
                  page.locator("#kyCard").is_visible()
                  and page.locator("#kySummaryChip").inner_text() == "입력 대기 3건 · 임박/초과 2건"
                  and page.locator("#kyGreenChip").inner_text() == "🟢 여유 1" and page.locator("#kyYellowChip").inner_text() == "🟡 임박 1"
                  and page.locator("#kyRedChip").inner_text() == "🔴 초과 1" and page.locator("#kyDoneChip").inner_text() == "☑ 완료 0",
                  [page.locator(x).inner_text() for x in ["#kySummaryChip", "#kyGreenChip", "#kyYellowChip", "#kyRedChip", "#kyDoneChip"]])
            open_fold("kyFold")
            g_b = page.locator("[data-ky-item='ky_green'] .badge")
            y_b = page.locator("[data-ky-item='ky_yellow'] .badge")
            r_b = page.locator("[data-ky-item='ky_red'] .badge")
            g_txt, y_txt, r_txt = g_b.inner_text(), y_b.inner_text(), r_b.inner_text()
            check("KY2 🟢 여유 배지: 'K-YOULIFE D-N (마감 MM-DD 23:29 · 영업일)' + green",
                  g_txt.startswith("K-YOULIFE D-") and "마감 " in g_txt and "23:29" in g_txt and "영업일" in g_txt and "green" in (g_b.get_attribute("class") or ""), g_txt)
            check("KY3 🟡 임박 배지: 'K-YOULIFE 마감 임박 · D-N' 또는 '오늘 23:29 마감!' + yellow",
                  ("K-YOULIFE 마감 임박" in y_txt or "오늘 23:29 마감!" in y_txt) and "yellow" in (y_b.get_attribute("class") or ""), y_txt)
            check("KY4 🔴 초과 배지: '기한 미준수 (+N일 경과 · 달력일)' + red",
                  r_txt.startswith("기한 미준수 (+") and "일 경과" in r_txt and "red" in (r_b.get_attribute("class") or ""), r_txt)
            open_fold("foldLedger")
            lg = page.locator("[data-ky-badge='ky_green']").inner_text()
            ly = page.locator("[data-ky-badge='ky_yellow']").inner_text()
            lr = page.locator("[data-ky-badge='ky_red']").inner_text()
            check("KY5 전자장부 목록·K-YOULIFE 목록 배지 동일 표시", lg == g_txt and ly == y_txt and lr == r_txt, (lg, ly, lr))
            page.locator("[data-ky-item='ky_red'] [data-ky-toggle]").click()
            page.wait_for_timeout(250)
            check("KY6 🔴 항목 '입력 완료' 1탭 → 완료 배지 전환·입력 대기 2건·임박/초과 1건·🔴 0·☑ 1",
                  page.locator("[data-ky-item='ky_red']").count() == 0
                  and page.locator("[data-ky-badge='ky_red']").inner_text() == "완료"
                  and "green" in (page.locator("[data-ky-badge='ky_red']").get_attribute("class") or "")
                  and page.locator("#kySummaryChip").inner_text() == "입력 대기 2건 · 임박/초과 1건"
                  and page.locator("#kyRedChip").inner_text() == "🔴 초과 0" and page.locator("#kyDoneChip").inner_text() == "☑ 완료 1",
                  (page.locator("#kySummaryChip").inner_text(), page.locator("#kyRedChip").inner_text(), page.locator("#kyDoneChip").inner_text()))
            page.fill("#kyBizDaysInput", "3")
            page.wait_for_timeout(250)
            g_after = page.locator("[data-ky-item='ky_green'] .badge").inner_text()
            check("KY7 마감 영업일 7→3 변경 즉시 재계산: 오늘 거래 배지 🟢 D-N → 🟡 D-2(마감 임박)·rulepack 반영",
                  page.evaluate("Council.state.rulepack.deadlines.ledger_entry.count") == 3
                  and "K-YOULIFE 마감 임박 · D-2" in g_after and "yellow" in (page.locator("[data-ky-item='ky_green'] .badge").get_attribute("class") or ""),
                  g_after)
            page.fill("#kyBizDaysInput", "7")
            page.wait_for_timeout(250)
            check("KY8 영업일 7 원복 → 🟢 여유 배지 복귀", page.locator("[data-ky-item='ky_green'] .badge").inner_text().startswith("K-YOULIFE D-") and "green" in (page.locator("[data-ky-item='ky_green'] .badge").get_attribute("class") or ""))
            open_settings()
            open_fold("foldRule")
            page.fill("#foldRule input[data-path='deadlines.ledger_entry.count']", "3")
            page.wait_for_timeout(200)
            open_audit()
            g_set = page.locator("[data-ky-item='ky_green'] .badge").inner_text()
            check("KY9 ④ 설정 규칙팩 영업일 3 변경 → 감사 재진입 시 배지 즉시 재계산(🟡 D-2)",
                  page.evaluate("Council.state.rulepack.deadlines.ledger_entry.count") == 3 and "K-YOULIFE 마감 임박 · D-2" in g_set, g_set)
            load_sample()
            page.click("#tabs button[data-tab='events']")
            page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e3']")
            page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click()
            page.wait_for_timeout(200)
            rc_badge = page.locator("[data-ky-receipt-badge='r_1214_01']").inner_text()
            check("KY10 영수증 카드에도 K-YOULIFE 신호등 배지 표시(샘플 ledgerEntered=true → 완료)",
                  page.locator("[data-ky-receipt-badge='r_1214_01']").count() == 1 and rc_badge == "완료", rc_badge)
        except Exception:
            check("KY 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # ================= D. A4 6줄 + 보조 증빙 2장 + 캡션 + PDF 1쪽 =================
        print("\n[D] A4 영수증 부착 양식 6줄 + 보조 증빙 2장 나란히 + 캡션 + PDF 1쪽")
        try:
            load_sample()
            page.click(".event-card[data-event-id='e3']")
            page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click()
            page.wait_for_timeout(200)
            page.locator("[data-receipt-id='r_1214_01'] button:has-text('편집')").click()
            page.wait_for_timeout(250)
            check("D1 영수증 폼: 사진 슬롯 2개(영수증 사진·보조 증빙) + 캡션 입력 2개",
                  page.locator("#receiptForm .photo-slot[data-photo-slot='1']").count() == 1 and page.locator("#receiptForm .photo-slot[data-photo-slot='2']").count() == 1
                  and page.locator("#receiptForm input[data-field='caption1']").count() == 1 and page.locator("#receiptForm input[data-field='caption2']").count() == 1)
            page.fill("#receiptForm input[data-field='caption1']", "배달시 영수증")
            page.fill("#receiptForm input[data-field='caption2']", "출력 상태가 흐릿하여 전자영수증 추가 첨부")
            page.wait_for_timeout(200)
            cap_ok = page.evaluate("(()=>{const r=Council.state.receipts.find(x=>x.id==='r_1214_01'); return [r.caption1, r.caption2];})()")
            check("D2 캡션 2개 저장: '배달시 영수증' / '출력 상태가 흐릿하여 전자영수증 추가 첨부'",
                  cap_ok == ["배달시 영수증", "출력 상태가 흐릿하여 전자영수증 추가 첨부"], cap_ok)
            # 슬롯 1 사진(선명)
            page.evaluate("Council.setPhotoTarget('r_1214_01', 1)")
            page.set_input_files("#photoInput", str(sharp1))
            page.wait_for_timeout(800)
            p1 = page.evaluate("(()=>{const r=Council.state.receipts.find(x=>x.id==='r_1214_01'); return {t:!!r.photoThumb, c:r.photoCheck, t2:!!r.photo2Thumb};})()")
            check("D3 슬롯 1 사진 넣기 → photoThumb 저장·사진 상태 양호(잘림·흐림 없음)",
                  p1["t"] is True and p1["c"] and p1["c"]["blur"] is False and p1["c"]["edge"] is False and p1["t2"] is False, p1)
            # 슬롯 2 사진(보조 증빙)
            page.evaluate("Council.setPhotoTarget('r_1214_01', 2)")
            page.set_input_files("#photoInput", str(sharp2))
            page.wait_for_timeout(800)
            p2 = page.evaluate("(()=>{const r=Council.state.receipts.find(x=>x.id==='r_1214_01'); return {t:!!r.photoThumb, t2:!!r.photo2Thumb, c:r.photoCheck, c2:r.photo2Check};})()")
            check("D4 슬롯 2 보조 증빙 사진 → photo2Thumb 저장(슬롯 1 사진은 유지)",
                  p2["t"] is True and p2["t2"] is True and p2["c2"] is not None and p2["c"] == p1["c"], p2)
            # A4 미리보기
            page.locator("[data-receipt-id='r_1214_01'] button:has-text('A4')").click()
            page.wait_for_timeout(300)
            page.wait_for_selector("#printPreview .a4-sheet", timeout=3000)
            labels = page.locator("#printPreview .a4-row .k").all_inner_texts()
            check("D5 A4 상단 6줄 정확 순서: 행사명 / 내용 / 지출처 / 지출일 / 금액 / 영수증번호",
                  labels == ["행사명", "내용", "지출처", "지출일", "금액", "영수증번호"], labels)
            a4txt = page.locator("#printPreview .a4-sheet").inner_text()
            check("D6 6줄 값: 행사명·식사·구매처·2026-12-14·526,000원·12-14-01·컬러 인쇄·서명란",
                  "로컬 크리에이터 학과 종강 페스타" in a4txt and "식사" in a4txt and "불낙 명가 해운동 본점" in a4txt and "2026-12-14" in a4txt
                  and "526,000원" in a4txt and "12-14-01" in a4txt and "컬러 인쇄" in a4txt and "담당 대의원 서명" in a4txt, a4txt[:260])
            check("D7 A4 슬롯 2개 나란히·이미지 2장·캡션 2줄 반영",
                  page.locator("#printPreview .a4-slot").count() == 2 and page.locator("#printPreview .slot-box img").count() == 2
                  and page.locator("#printPreview .slot-caption").all_inner_texts() == ["배달시 영수증", "출력 상태가 흐릿하여 전자영수증 추가 첨부"],
                  page.locator("#printPreview .slot-caption").all_inner_texts())
            geom = page.evaluate("""() => {
              const boxes = [...document.querySelectorAll('#printPreview .a4-slot .slot-box')].map(el => { const r = el.getBoundingClientRect(); return {l:r.left, t:r.top, w:r.width, h:r.height}; });
              const sheet = document.querySelector('#printPreview .a4-sheet').getBoundingClientRect();
              return {boxes, sheet: {x: sheet.x, w: sheet.width, h: sheet.height}};
            }""")
            b1, b2 = geom["boxes"][0], geom["boxes"][1]
            check("D8 두 슬롯이 같은 높이에서 나란히(좌→우) 배치",
                  len(geom["boxes"]) == 2 and abs(b1["t"] - b2["t"]) < 2 and b2["l"] > b1["l"] + 80 and abs(b1["w"] - b2["w"]) < 2, geom["boxes"])
            check("D9 390px 미리보기: A4 1쪽 전체가 화면 폭 안에 축소·가로 넘침 0",
                  geom["sheet"]["x"] < 40 and geom["sheet"]["w"] < 380 and overflow() <= 1, geom["sheet"])
            # 스크린샷 (넓은 화면에서 A4 양식 원본 크기로)
            page.set_viewport_size({"width": 1100, "height": 1300})
            page.wait_for_timeout(350)
            shot_a4 = OUT / "pwa_council_v120_a4_dual.png"
            page.locator("#printPreview .a4-sheet").screenshot(path=str(shot_a4))
            check("D10 스크린샷 pwa_council_v120_a4_dual.png 저장", shot_a4.exists() and shot_a4.stat().st_size > 10000, shot_a4.stat().st_size if shot_a4.exists() else 0)
            # 인쇄 미디어 → PDF 1쪽
            page.emulate_media(media="print")
            page.wait_for_timeout(200)
            pr_info = page.evaluate("""() => {
              const pr = document.getElementById('printRoot');
              const rootSheet = pr.querySelector('.a4-sheet');
              const r = rootSheet ? rootSheet.getBoundingClientRect() : null;
              return {prDisp: getComputedStyle(pr).display, viewDisp: getComputedStyle(document.getElementById('view')).display,
                      h: r ? r.height : 0, slots: pr.querySelectorAll('.a4-slot').length, imgs: pr.querySelectorAll('.slot-box img').length,
                      caps: [...pr.querySelectorAll('.slot-caption')].map(e => e.textContent)};
            }""")
            check("D11 인쇄 미디어: #printRoot 만 표시·A4 높이(≤297mm≈1123px) 안에 1쪽·슬롯 2·이미지 2·캡션 2",
                  pr_info["prDisp"] == "block" and pr_info["viewDisp"] == "none" and 1000 <= pr_info["h"] <= 1123 and pr_info["slots"] == 2 and pr_info["imgs"] == 2
                  and pr_info["caps"] == ["배달시 영수증", "출력 상태가 흐릿하여 전자영수증 추가 첨부"], pr_info)
            pdf_path = OUT / "pwa_council_v120_receipt_a4.pdf"
            page.pdf(path=str(pdf_path), format="A4", print_background=True)
            pdf_bytes = pdf_path.read_bytes()
            reader = PdfReader(str(pdf_path))
            pdf_text = (reader.pages[0].extract_text() or "").replace(" ", "").replace("\n", "") if reader.pages else ""
            check("D12 PDF 생성: 정확히 1쪽·%PDF·용량 > 2000·캡션/금액/영수증번호 텍스트 포함",
                  pdf_bytes[:5] == b"%PDF-" and len(pdf_bytes) > 2000 and len(reader.pages) == 1
                  and "배달시영수증" in pdf_text and "흐릿" in pdf_text and "526,000" in pdf_text and "12-14-01" in pdf_text,
                  (len(reader.pages), len(pdf_bytes), pdf_text[:120]))
            page.emulate_media(media="screen")
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(200)
            page.locator("#printPreview button:has-text('닫기')").click()
            page.wait_for_timeout(200)
            check("D13 미리보기 닫기 → #printPreview 숨김", page.locator("#printPreview").is_hidden())
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # ================= AI. 목적 및 취지 추천글 (BYO Gemini · 템플릿 6종 · 프롬프트 복사) =================
        print("\n[AI] ① 기획안 '목적 및 취지' 추천글 — 기본 템플릿 6종·프롬프트 복사·Gemini 키 미입력 안내·사업계획서 복사 연동")
        try:
            load_sample()
            page.click(".event-card[data-event-id='e2']")
            page.wait_for_timeout(250)
            page.locator("details.step[data-step='plan'] summary").click()
            page.wait_for_timeout(250)
            plan_sel = "details.step[data-step='plan']"
            check("AI1 ① 기획안 섹션 필드: 행사장소·대상인원·시작일·종료일·예산·목적 및 취지",
                  page.locator(f"{plan_sel} input[data-field='place']").count() == 1 and page.locator(f"{plan_sel} input[data-field='audience']").count() == 1
                  and page.locator(f"{plan_sel} input[data-field='startDate']").count() == 1 and page.locator(f"{plan_sel} input[data-field='endDate']").count() == 1
                  and page.locator(f"{plan_sel} input[data-field='budgetPlanned']").count() == 1 and page.locator(f"{plan_sel} textarea[data-field='purpose']").count() == 1)
            check("AI1b 필드 값: 장소 경남대 체육관 · 시작/종료 2026-10-31 · 예산 700,000 · 대상 로컬크리에이터학과 학우",
                  page.input_value(f"{plan_sel} input[data-field='place']") == "경남대 체육관" and page.input_value(f"{plan_sel} input[data-field='startDate']") == "2026-10-31"
                  and page.input_value(f"{plan_sel} input[data-field='endDate']") == "2026-10-31" and page.input_value(f"{plan_sel} input[data-field='budgetPlanned']") == "700000"
                  and "로컬크리에이터학과 학우" in page.input_value(f"{plan_sel} input[data-field='audience']"))
            check("AI2 목적 및 취지 위에 버튼 3종(✨ Gemini 추천글 생성·📝 기본 템플릿 채우기·📋 AI 프롬프트 복사) + 키워드 입력",
                  page.locator("#btnAiPlanGemini").count() == 1 and page.locator("#btnAiPlanTemplate").count() == 1 and page.locator("#btnAiPlanPrompt").count() == 1
                  and page.locator("#aiPlanKeywords").count() == 1
                  and "✨ Gemini 추천글 생성" in page.locator("#btnAiPlanGemini").inner_text()
                  and "📝 기본 템플릿 채우기" in page.locator("#btnAiPlanTemplate").inner_text()
                  and "📋 AI 프롬프트 복사" in page.locator("#btnAiPlanPrompt").inner_text())
            tpls = page.evaluate("""() => {
              const names = ['미래라이프대학 체육대회', '로컬크리에이터학과 종강총회', '경남대학교 축제', '로컬브랜딩 현장체험 및 탐구', '입학식', '졸업식', '신년 학과 간담회'];
              return names.map(n => { const ev = { name: n, place: '테스트 장소', audience: '테스트 학우', budgetPlanned: 100000, startDate: '2026-10-31', endDate: '2026-10-31' }; const t = Council.buildPurposeTemplate(ev); return { n, kind: Council.purposeTemplateKind(ev), t }; });
            }""")
            kinds = [t["kind"] for t in tpls]
            check("AI3 기본 템플릿 종류: 체육대회·종강총회/종강페스타·대학교 축제·로컬브랜딩 현장체험·입학식·졸업식 + 일반 행사 fallback",
                  kinds == ["체육대회", "종강총회/종강페스타", "대학교 축제", "로컬브랜딩 현장체험", "입학식", "졸업식", "일반 행사"], kinds)
            ok_txt = all(("1. " in t["t"] and "2. " in t["t"] and "3. " in t["t"] and "4. " in t["t"] and "테스트 장소" in t["t"] and "테스트 학우" in t["t"]) for t in tpls)
            check("AI4 템플릿 7종 모두 도입+1~4번 구조·장소/대상 자동 치환", ok_txt, [t["t"][:60] for t in tpls])
            page.click("#btnAiPlanTemplate")
            page.wait_for_timeout(250)
            purp = page.input_value(f"{plan_sel} textarea[data-field='purpose']")
            check("AI5 '📝 기본 템플릿 채우기' 1탭 → 체육대회 템플릿으로 목적 및 취지 채움(경남대 체육관·학우 반영·수정 가능)",
                  "1. 핵심목적: 친목 도모와 소속감 증대" in purp and "경남대 체육관" in purp and "로컬크리에이터학과 학우" in purp
                  and page.locator(f"{plan_sel} textarea[data-field='purpose']").is_enabled() and page.evaluate("Council.state.events.find(e=>e.id==='e2').purpose") == purp,
                  purp[:120])
            page.locator("[data-copy='plan:e2']").click()
            page.wait_for_timeout(200)
            clip_plan = page.evaluate("navigator.clipboard.readText()")
            check("AI6 K-YOULIFE 사업계획서 복사 블록에 목적 및 취지 반영(사업 명·장소·예산·문구 포함)",
                  "사업 명: 미래 라이프 대학 체육 대회" in clip_plan and "장소: 경남대 체육관" in clip_plan and "예산: 700,000" in clip_plan
                  and "목적 및 취지" in clip_plan and "1. 핵심목적: 친목 도모와 소속감 증대" in clip_plan, clip_plan[:220])
            page.fill("#aiPlanKeywords", "친목, 지역상권")
            page.wait_for_timeout(120)
            page.click("#btnAiPlanPrompt")
            page.wait_for_timeout(250)
            clip_prompt = page.evaluate("navigator.clipboard.readText()")
            check("AI7 '📋 AI 프롬프트 복사' → 행사명·장소·대상·예산·키워드 치환 + 1~4번 형식 요청 포함",
                  "행사명: 미래 라이프 대학 체육 대회" in clip_prompt and "장소: 경남대 체육관" in clip_prompt and "대상 인원: 로컬크리에이터학과 학우" in clip_prompt
                  and "예산: 700,000원" in clip_prompt and "키워드: 친목, 지역상권" in clip_prompt and "1. 핵심목적: ... 2. ... 3. ... 4. ..." in clip_prompt,
                  clip_prompt[:220])
            check("AI8 프롬프트 복사 토스트 안내", "AI 프롬프트를 복사했습니다" in page.locator("#toast").inner_text(), page.locator("#toast").inner_text())
            page.click("#btnAiPlanGemini")
            page.wait_for_timeout(300)
            ai_box = page.locator("#aiPlanBox").inner_text().replace("\n", " ")
            check("AI9 Gemini 키 없음 → 안내 문구·④ 설정 위치·기본 템플릿/프롬프트 옵션 즉시 표시(크래시 0)",
                  page.locator("#aiPlanBox").is_visible() and "Gemini API 키가 아직 없습니다" in ai_box and "④ 설정" in ai_box
                  and "기본 템플릿 채우기" in ai_box and "AI 프롬프트 복사" in ai_box, ai_box[:200])
            check("AI10 키 없음 토스트 안내", "Gemini API 키가 없습니다" in page.locator("#toast").inner_text(), page.locator("#toast").inner_text())
            open_settings()
            open_fold("foldAi")
            check("AI11 ④ 설정에 '✨ AI 추천글 (BYO Gemini)' 카드·키 입력칸·저장 버튼 표시(현재 '키 없음')",
                  page.locator("#foldAi").count() == 1 and page.locator("#geminiKeyInput").count() == 1 and page.locator("#btnSaveGeminiKey").count() == 1
                  and "키 없음" in page.locator("#geminiKeyStatus").inner_text())
            page.fill("#geminiKeyInput", "test-key-not-real-123")
            page.click("#btnSaveGeminiKey")
            page.wait_for_timeout(250)
            key_stored = page.evaluate("localStorage.getItem('council_app_v1_gemini_key')")
            in_state = page.evaluate("JSON.stringify(Council.state).includes('test-key-not-real-123')")
            in_local = page.evaluate("JSON.stringify(localStorage).includes('test-key-not-real-123')")
            check("AI12 키 저장 → localStorage(council_app_v1_gemini_key)에만 저장·상태/백업 JSON 에는 미포함",
                  key_stored == "test-key-not-real-123" and in_state is False and in_local is True, (key_stored, in_state))
            open_fold("foldAi")
            check("AI13 키 저장 후 상태 배지 '키 저장됨 (이 기기)'", "키 저장됨" in page.locator("#geminiKeyStatus").inner_text(), page.locator("#geminiKeyStatus").inner_text())
            open_fold("foldAi")
            page.click("#btnClearGeminiKey")
            page.wait_for_timeout(250)
            check("AI14 키 삭제 → localStorage 제거·'키 없음' 복귀", page.evaluate("localStorage.getItem('council_app_v1_gemini_key')") is None)
            check("AI15 app.js·index.html 에 Gemini API 키 하드코딩 없음", "AIza" not in (ROOT / "app.js").read_text(encoding="utf-8") and "AIza" not in (ROOT / "index.html").read_text(encoding="utf-8"))
        except Exception:
            check("AI 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # ================= E. CSV 원본/마스킹 · 연말 인수인계 JSON =================
        print("\n[E] 전자장부 엑셀(CSV) 원본/마스킹 · UTF-8 BOM · 합계 행 · 연말 인수인계 JSON")
        try:
            load_sample()
            open_settings()
            open_fold("foldOrg")
            page.click("button:has-text('＋ 조직도 항목 추가')")
            page.wait_for_timeout(220)
            open_fold("foldOrg")
            page.fill("#foldOrg input[data-f='role']", "회장")
            page.fill("#foldOrg input[data-f='name']", "홍길동")
            page.fill("#foldOrg input[data-f='contact']", "010-1234-5678")
            page.fill("#foldOrg input[data-f='account']", "207-123-456789")
            page.wait_for_timeout(150)
            check("E1 마스킹 검증용 조직도(회장 홍길동·010-1234-5678·207-123-456789) 입력",
                  page.evaluate("Council.state.org[0] && Council.state.org[0].name") == "홍길동")
            # 수입 1건 추가(개인정보 포함: 입금자 김철수·전화·계좌·기한미준수)
            open_audit()
            page.select_option("#inCohort", "26학번")
            page.wait_for_timeout(120)
            page.fill("#inDate", "2026-12-15")
            page.fill("#inBankNote", "김철수 학생회비 010-2222-3333")
            page.fill("#inDepositor", "김철수")
            page.fill("#inMemo", "홍길동 회장 확인 / 계좌 207-123-456789")
            page.check("#inLate")
            page.wait_for_timeout(120)
            page.click("#btnAddIncome")
            page.wait_for_timeout(250)
            lt = page.evaluate("Council.ledgerTotals()")
            check("E2 수입 1건 추가 후 장부 41행·수입 3,675,146 / 지출 1,436,500 / 잔액 2,238,646",
                  lt["rows"] == 41 and lt["income"] == 3675146 and lt["expense"] == 1436500 and lt["balance"] == 2238646, lt)
            check("E3 전자장부 요약 상단에 CSV 버튼 2종 존재(#btnExportCsv·#btnExportCsvMasked)",
                  page.locator("#btnExportCsv").is_visible() and page.locator("#btnExportCsvMasked").is_visible()
                  and "📊 엑셀(CSV) 내보내기" in page.locator("#btnExportCsv").inner_text() and "🔒 마스킹 엑셀(CSV) 내보내기" in page.locator("#btnExportCsvMasked").inner_text())
            # 원본 CSV (전자장부 요약 상단 버튼)
            with page.expect_download() as dl1:
                page.click("#btnExportCsv")
            raw_path = Path(dl1.value.path())
            raw_bytes = raw_path.read_bytes()
            raw_name = dl1.value.suggested_filename
            raw_txt = raw_bytes.decode("utf-8-sig")
            raw_rows = list(csv.reader(io.StringIO(raw_txt)))
            header = ["번호", "거래분류", "거래일자", "행사명", "통장내역", "품목상세", "영수증번호", "거래금액", "비고/기한미준수"]
            check("E4 원본 CSV: 파일명 council_ledger_YYYY-MM-DD.csv·UTF-8 BOM(EF BB BF)·헤더 9컬럼 정확",
                  raw_name.startswith("council_ledger_") and raw_name.endswith(".csv") and raw_bytes[:3] == b"\xef\xbb\xbf" and raw_rows[0] == header,
                  (raw_name, raw_bytes[:3], raw_rows[0]))
            check("E5 원본 CSV 행 수 = 헤더 1 + 장부 41 + 합계 3 = 45행",
                  len(raw_rows) == 45, len(raw_rows))
            totals = [r for r in raw_rows if r and r[0] in ("수입총액", "지출총액", "합계")]
            check("E6 하단 합계 행: 수입총액 3675146 / 지출총액 1436500 / 합계 2238646",
                  [[r[0], r[7]] for r in totals] == [["수입총액", "3675146"], ["지출총액", "1436500"], ["합계", "2238646"]],
                  [[r[0], r[7]] for r in totals])
            exp_row = next((r for r in raw_rows if len(r) == 9 and r[6] == "12-14-01"), None)
            check("E7 지출 행: 12-14-01 · 2026-12-14 · 행사명 · 품목상세(낙지 청국장 13,000 × 4 = 52,000) · 526000",
                  exp_row is not None and exp_row[1] == "지출" and exp_row[2] == "2026-12-14" and exp_row[3] == "로컬 크리에이터 학과 종강 페스타"
                  and exp_row[4] == "불낙 명가 해운동 본점 (12-14-01)" and "[일반] 낙지 청국장 13,000 × 4 = 52,000" in exp_row[5] and exp_row[7] == "526000",
                  exp_row)
            new_row = next((r for r in raw_rows if len(r) == 9 and "김철수" in ",".join(r)), None)
            check("E8 신규 수입 행: 수입·2026-12-15·행사명=학생회비·150000·통장내역 전화·비고에 입금자 김철수/26학번/계좌/기한미준수",
                  new_row is not None and new_row[1] == "수입" and new_row[2] == "2026-12-15" and new_row[3] == "학생회비" and new_row[7] == "150000"
                  and "010-2222-3333" in new_row[4] and "입금자 김철수" in new_row[8] and "26학번" in new_row[8] and "207-123-456789" in new_row[8] and "기한미준수" in new_row[8],
                  new_row)
            # 마스킹 CSV (전자장부 요약 상단 버튼)
            with page.expect_download() as dl2:
                page.click("#btnExportCsvMasked")
            m_bytes = Path(dl2.value.path()).read_bytes()
            m_name = dl2.value.suggested_filename
            m_txt = m_bytes.decode("utf-8-sig")
            m_rows = list(csv.reader(io.StringIO(m_txt)))
            check("E9 마스킹 CSV: 파일명 council_ledger_masked_YYYY-MM-DD.csv·UTF-8 BOM·45행·합계 동일",
                  m_name.startswith("council_ledger_masked_") and m_name.endswith(".csv") and m_bytes[:3] == b"\xef\xbb\xbf" and len(m_rows) == 45
                  and [[r[0], r[7]] for r in m_rows if r and r[0] in ("수입총액", "지출총액", "합계")] == [["수입총액", "3675146"], ["지출총액", "1436500"], ["합계", "2238646"]],
                  (m_name, len(m_rows)))
            check("E10 마스킹본에 실명·전화·계좌 원문 없음(김철수·홍길동·010-2222-3333·207-123-456789)",
                  all(x not in m_txt for x in ["김철수", "홍길동", "010-2222-3333", "207-123-456789"]))
            m_new = next((r for r in m_rows if len(r) == 9 and r[2] == "2026-12-15" and r[7] == "150000"), None)
            check("E11 마스킹본 비식별: 입금자 ○○○ · 연락처 010-****-3333 · 계좌 207-****-****-** · 행사명/통장내역 유지",
                  m_new is not None and "입금자 ○○○" in m_new[8] and "010-****-3333" in m_new[4] and "207-****-****-**" in m_new[8] and "26학번" in m_new[8] and "기한미준수" in m_new[8],
                  m_new)
            m_exp = next((r for r in m_rows if len(r) == 9 and r[6] == "12-14-01"), None)
            check("E12 마스킹본도 지출 상세(품목상세·구매처·금액)는 그대로 유지",
                  m_exp is not None and "낙지 청국장" in m_exp[5] and m_exp[4] == "불낙 명가 해운동 본점 (12-14-01)" and m_exp[7] == "526000", m_exp)
            # ④ 설정에 CSV 버튼 2종 + 연말 인수인계 버튼
            open_settings()
            open_fold("foldBackup")
            check("E13 ④ 설정(백업·복원)에 CSV 원본/마스킹 버튼 2종 + 연말 인수인계 버튼 존재",
                  page.locator("#btnExportCsvSettings").count() == 1 and page.locator("#btnExportCsvMaskedSettings").count() == 1 and page.locator("#btnExportYearend").count() == 1
                  and "2026~2027 결산+규칙팩 JSON" in page.locator("#btnExportYearend").inner_text())
            with page.expect_download() as dl3:
                page.click("#btnExportCsvSettings")
            with page.expect_download() as dl4:
                page.click("#btnExportCsvMaskedSettings")
            check("E14 ④ 설정 CSV 버튼 결과 = 전자장부 요약 버튼 결과와 동일(바이트 일치)",
                  Path(dl3.value.path()).read_bytes() == raw_bytes and Path(dl4.value.path()).read_bytes() == m_bytes)
            with page.expect_download() as dl5:
                page.click("#btnExportYearend")
            y_name = dl5.value.suggested_filename
            y_json = json.loads(Path(dl5.value.path()).read_text(encoding="utf-8"))
            check("E15 연말 인수인계 JSON: 파일명 council_yearend_2026-2027_YYYY-MM-DD.json·schema·규칙팩 duesByCohort",
                  y_name.startswith("council_yearend_2026-2027_") and y_name.endswith(".json") and y_json.get("schema") == "council-yearend/1.0"
                  and y_json["rulepack"]["duesByCohort"] == {"24학번": 75000, "25학번": 75000, "26학번": 150000, "27학번": 150000} and y_json["duesByCohort"] == y_json["rulepack"]["duesByCohort"],
                  (y_name, y_json.get("schema")))
            check("E16 연말 JSON 내용: ledgerTotals(수입 3675146·지출 1436500·잔액 2238646)·행사 결산 3건·state.ledger 41행",
                  y_json["ledgerTotals"]["income"] == 3675146 and y_json["ledgerTotals"]["expense"] == 1436500 and y_json["ledgerTotals"]["balance"] == 2238646
                  and len(y_json["events"]) == 3 and len(y_json["state"]["ledger"]) == 41 and y_json["events"][2]["closingTotal"] == 526000,
                  (y_json.get("ledgerTotals"), len(y_json.get("events", []))))
            check("E17 기존 백업 버튼(#btnExportInternal·#btnExportMasked)과 나란히 배치 유지",
                  page.locator("#btnExportInternal").count() == 1 and page.locator("#btnExportMasked").count() == 1)
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # ================= F. 통장 CSV 자동 대조 =================
        print("\n[F] 통장 거래내역 CSV 자동 대조(읽기 전용) — 일치/금액 차이/장부에만 있음/통장에만 있음")
        try:
            load_sample()
            open_audit()
            parsed = page.evaluate("""() => {
              const a = Council.parseBankCsvText('일자,내용,예금하신금액,찾으신금액,잔액\\n2026.06.08,학생회비,"75,000",,\\n2026-10-24,식사,,229000,\\n');
              const b = Council.parseBankCsvText('거래일자,적요,거래금액,입출금,잔액\\n2026-06-08,학생회비,75000,입금,\\n2026-10-24,식사,-229000,출금,\\n');
              return {
                a: a.txs.map(t => [t.date, t.type, t.amount, t.note]),
                b: b.txs.map(t => [t.date, t.type, t.amount, t.note])
              };
            }""")
            check("F1 파서 유연 매칭: (일자·내용·예금하신금액·찾으신금액·잔액) 및 (거래일자·적요·거래금액·입출금) 모두 해석",
                  parsed["a"] == [["2026-06-08", "수입", 75000, "학생회비"], ["2026-10-24", "지출", 229000, "식사"]]
                  and parsed["b"] == [["2026-06-08", "수입", 75000, "학생회비"], ["2026-10-24", "지출", 229000, "식사"]], parsed)
            page.set_input_files("#bankCsvInput", str(bank1))
            page.wait_for_timeout(500)
            check("F2 통장 CSV 불러오기 → 대조 결과 박스 표시", page.locator("#bankReconBox").is_visible())
            badges = page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('[data-recon-count]')].map(e => [e.dataset.reconCount, e.textContent.trim()]))""")
            check("F3 1줄 배지 요약: 일치 38 · 금액 차이 1 · 통장에만 있음(누락 의심) 1 · 장부에만 있음 1",
                  "일치 38" in badges.get("match", "") and "금액 차이 1" in badges.get("amount_diff", "")
                  and "통장에만 있음(누락 의심) 1" in badges.get("bank_only", "") and "장부에만 있음 1" in badges.get("ledger_only", ""), badges)
            rc = page.evaluate("Council.bankRecon.counts")
            check("F4 대조 카운트 객체: match 38 / amount_diff 1 / ledger_only 1 / bank_only 1 (장부 40·통장 40)",
                  rc == {"match": 38, "amount_diff": 1, "ledger_only": 1, "bank_only": 1}
                  and page.evaluate("[Council.bankRecon.ledgerCount, Council.bankRecon.bankCount]") == [40, 40], rc)
            box_txt = page.locator("#bankReconBox").inner_text().replace("\n", " | ")
            check("F5 금액 차이 상세: '학생회비 납부자 02' 장부 75,000원 / 통장 70,000원",
                  "학생회비 납부자 02" in box_txt and "장부 75,000원 / 통장 70,000원" in box_txt, box_txt[:300])
            check("F6 통장에만 있음(누락 의심) 상세: 2026-12-20 수입 50,000원 · 후원금 입금 — 장부에 없음",
                  "2026-12-20 수입 50,000원 · 후원금 입금 — 장부에 없음" in box_txt, box_txt[:300])
            check("F7 장부에만 있음 상세: 2026-12-14 지출 526,000원 · 불낙 명가 해운동 본점 (12-14-01) — 통장에서 찾지 못함",
                  "2026-12-14 지출 526,000원 · 불낙 명가 해운동 본점 (12-14-01) — 통장에서 찾지 못함" in box_txt, box_txt[:300])
            check("F8 읽기 전용 비교: 장부 40행·li_02 75,000원·통장 잔액 2,088,646 그대로(장부 미변경)",
                  page.evaluate("Council.state.ledger.length") == 40 and page.evaluate("Council.state.ledger.find(l=>l.id==='li_02').amount") == 75000
                  and page.evaluate("Council.state.settings.bankBalance") == 2088646)
            # 다른 헤더 + EUC-KR CSV
            page.set_input_files("#bankCsvInput", str(bank2))
            page.wait_for_timeout(500)
            rc2 = page.evaluate("Council.bankRecon.counts")
            box2 = page.locator("#bankReconBox").inner_text()
            check("F9 EUC-KR·다른 헤더 CSV 해석: 일치 1·통장에만 있음 1·장부에만 있음 39·한글 깨짐 없음",
                  rc2 == {"match": 1, "amount_diff": 0, "ledger_only": 39, "bank_only": 1} and "후원금 입금" in box2 and "학생회비 납부자" in box2 and "\ufffd" not in box2,
                  (rc2, box2[:200]))
            check("F10 대조 후에도 장부 40행 유지(읽기 전용)",
                  page.evaluate("Council.state.ledger.length") == 40 and page.evaluate("Council.ledgerTotals().balance") == 2088646)
            # 다시 표준 CSV로 돌려 스크린샷용 상태로
            page.set_input_files("#bankCsvInput", str(bank1))
            page.wait_for_timeout(500)
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # ================= G. 반응형 390/768/1280 · 다크 스크린샷 =================
        print("\n[G] 반응형(390/768/1280) 가로 넘침 0 · 다크 스크린샷")
        try:
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(250)
            if page.evaluate("document.documentElement.getAttribute('data-theme')") != "dark":
                page.evaluate("App.toggleTheme()")
                page.wait_for_timeout(250)
            open_audit()
            check("G1 390px 다크 · ③ 감사(전자장부 요약·회비 현황·통장 대조): 가로 넘침 없음", overflow() <= 1, overflow())
            page.evaluate("document.getElementById('ledgerCard').scrollIntoView({block:'start'}); window.scrollBy(0, -96);")
            page.wait_for_timeout(2700)  # 토스트 사라진 뒤
            shot_dues = OUT / "pwa_council_v120_dues_csv_390_dark.png"
            page.screenshot(path=str(shot_dues), full_page=False)
            check("G2 스크린샷 pwa_council_v120_dues_csv_390_dark.png 저장", shot_dues.exists() and shot_dues.stat().st_size > 10000, shot_dues.stat().st_size if shot_dues.exists() else 0)
            # 390 설정(규칙팩·백업 열기)
            open_settings()
            open_fold("foldRule")
            open_fold("foldBackup")
            check("G3 390px 설정(규칙팩 duesByCohort 편집·백업 CSV/연말 버튼 열림): 가로 넘침 없음", overflow() <= 1, overflow())
            # 390 워크스페이스 + 영수증 폼(사진 슬롯 2개)
            page.click("#tabs button[data-tab='events']")
            page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e3']")
            page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click()
            page.wait_for_timeout(200)
            page.locator("[data-receipt-id='r_1214_01'] button:has-text('편집')").click()
            page.wait_for_timeout(250)
            check("G4 390px 워크스페이스·영수증 폼(보조 증빙 2슬롯·캡션 입력): 가로 넘침 없음",
                  page.locator("#receiptForm .photo-slots").is_visible() and overflow() <= 1, overflow())
            # 390 A4 미리보기
            page.locator("[data-receipt-id='r_1214_01'] button:has-text('A4')").click()
            page.wait_for_timeout(300)
            check("G5 390px A4 미리보기(6줄+2슬롯): 가로 넘침 없음", overflow() <= 1, overflow())
            page.locator("#printPreview button:has-text('닫기')").click()
            page.wait_for_timeout(200)
            # 라이트 복귀
            page.evaluate("App.toggleTheme()")
            page.wait_for_timeout(200)
            # 768
            page.set_viewport_size({"width": 768, "height": 1024})
            page.wait_for_timeout(250)
            open_audit()
            check("G6 768px ③ 감사(전자장부 요약·대조): 가로 넘침 없음", overflow() <= 1, overflow())
            open_settings()
            open_fold("foldRule")
            check("G7 768px ④ 설정(규칙팩 duesByCohort): 가로 넘침 없음", overflow() <= 1, overflow())
            # 1280
            page.set_viewport_size({"width": 1280, "height": 900})
            page.wait_for_timeout(250)
            open_audit()
            check("G8 1280px ③ 감사(전자장부 요약·대조): 가로 넘침 없음", overflow() <= 1, overflow())
            open_settings()
            open_fold("foldRule")
            open_fold("foldBackup")
            check("G9 1280px ④ 설정(규칙팩·백업): 가로 넘침 없음", overflow() <= 1, overflow())
        except Exception:
            check("G 그룹 예외 없이 실행", False, traceback.format_exc()[-400:])

        # ================= RB. 5개 역할 권한 체계 (회장·총무부장·부회장·교수님·대의원 + 승인대기) =================
        print("\n[RB] 5개 역할 RBAC — 허용/차단 · 역할 드롭다운 · 미리보기 · 보안 규칙 5개 역할")
        try:
            load_sample()
            page.evaluate("App.collabSimulate('')")
            page.wait_for_timeout(150)
            open_audit()
            page.click("#btnCreateAudit")
            page.wait_for_timeout(300)
            aid = page.evaluate("Council.state.audits[Council.state.audits.length-1].id")
            base_ledger = page.evaluate("Council.state.ledger.length")
            base_receipts = page.evaluate("Council.state.receipts.length")
            perms = page.evaluate("""() => {
              const out = {};
              for (const r of ['president','treasurer','vice_president','professor','delegate','pending','admin','editor','viewer']) {
                App.collabSimulate(r);
                out[r] = { view: Council.collab.perm('view'), edit: Council.collab.perm('edit'), del: Council.collab.perm('delete'), admin: Council.collab.perm('admin'), comment: Council.collab.perm('comment'), audit: Council.collab.perm('audit'), role: Council.collab.role };
              }
              App.collabSimulate('');
              return out;
            }""")
            check("RB1 회장(president): 모든 권한(view·edit·delete·admin·comment·audit) 허용",
                  all(perms["president"][k] for k in ["view", "edit", "del", "admin", "comment", "audit"]) and perms["president"]["role"] == "president", perms["president"])
            check("RB2 총무부장(treasurer): view·edit·comment·audit 허용 / delete·admin 차단",
                  perms["treasurer"]["view"] and perms["treasurer"]["edit"] and perms["treasurer"]["comment"] and perms["treasurer"]["audit"]
                  and not perms["treasurer"]["del"] and not perms["treasurer"]["admin"], perms["treasurer"])
            check("RB3 부회장(vice_president): view·comment 만 허용 / edit·delete·admin·audit 차단",
                  perms["vice_president"]["view"] and perms["vice_president"]["comment"] and not perms["vice_president"]["edit"]
                  and not perms["vice_president"]["del"] and not perms["vice_president"]["admin"] and not perms["vice_president"]["audit"], perms["vice_president"])
            check("RB4 교수님(professor): view·comment 만 허용 / edit·delete·admin·audit 차단",
                  perms["professor"]["view"] and perms["professor"]["comment"] and not perms["professor"]["edit"]
                  and not perms["professor"]["del"] and not perms["professor"]["admin"] and not perms["professor"]["audit"], perms["professor"])
            check("RB5 대의원(delegate): view·comment·audit 허용 / edit·delete·admin 차단",
                  perms["delegate"]["view"] and perms["delegate"]["comment"] and perms["delegate"]["audit"]
                  and not perms["delegate"]["edit"] and not perms["delegate"]["del"] and not perms["delegate"]["admin"], perms["delegate"])
            check("RB6 승인대기(pending): 모든 권한 false",
                  not any(perms["pending"][k] for k in ["view", "edit", "del", "admin", "comment", "audit"]), perms["pending"])
            check("RB7 하위 호환 매핑: admin≙president · editor≙treasurer · viewer≙professor (권한 동일)",
                  all(perms["admin"][k] == perms["president"][k] for k in ["view", "edit", "del", "admin", "comment", "audit"])
                  and all(perms["editor"][k] == perms["treasurer"][k] for k in ["view", "edit", "del", "admin", "comment", "audit"])
                  and all(perms["viewer"][k] == perms["professor"][k] for k in ["view", "edit", "del", "admin", "comment", "audit"]))

            def sim(r):
                page.evaluate(f"App.collabSimulate('{r}')")
                page.wait_for_timeout(200)

            # ---- 회장 president ----
            sim("president")
            check("RB8 회장 미리보기 칩 = '🧪 미리보기 · 회장'", "미리보기" in page.locator("#topSync").inner_text() and "회장" in page.locator("#topSync").inner_text(), page.locator("#topSync").inner_text())
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(150)
            page.locator("details.step[data-step='plan'] summary").click(); page.wait_for_timeout(150)
            check("RB9 회장 UI: 지출 추가·행사 편집·영수증 편집/삭제·기획안 편집 가능·읽기 전용 배너 없음",
                  page.locator("#btnAddReceipt").count() == 1 and page.locator("#btnEditEvent").count() == 1
                  and page.locator("[data-receipt-id] button:has-text('✎ 편집')").count() >= 1
                  and page.locator("[data-receipt-id] button:has-text('삭제')").count() >= 1
                  and page.locator("details.step[data-step='plan'] input[data-field='place']").is_enabled()
                  and page.locator("#roBanner").count() == 0)
            open_audit(); page.wait_for_timeout(200)
            check("RB10 회장 UI(감사): 일정 생성·감사 판정 활성·감사 의견 작성·감사 삭제 가능",
                  page.locator("#btnCreateAudit").count() == 1 and page.locator(f"[data-audit-id='{aid}'] select[data-ent='audit']").is_enabled()
                  and page.locator("#btnAddAuditComment").count() == 1 and page.locator(f"[data-audit-id='{aid}'] button:has-text('삭제')").count() == 1)

            # ---- 총무부장 treasurer ----
            sim("treasurer")
            check("RB11 총무부장 미리보기 칩 = '🧪 미리보기 · 총무부장'", "총무부장" in page.locator("#topSync").inner_text(), page.locator("#topSync").inner_text())
            open_audit(); page.wait_for_timeout(200)
            check("RB12 총무부장 UI(③ 감사): 수입 입력 폼·CSV 원본/마스킹·통장 CSV·수입 등록 버튼 표시(입력·출력 허용)",
                  page.locator("#incomeForm").is_visible() and page.locator("#btnExportCsv").count() == 1 and page.locator("#btnExportCsvMasked").count() == 1
                  and page.locator("#btnBankCsv").count() == 1 and page.locator("#btnAddIncome").count() == 1)
            page.fill("#inEntryYear", "25"); page.wait_for_timeout(150)
            page.fill("#inDepositor", "총무테스트")
            page.click("#btnAddIncome"); page.wait_for_timeout(250)
            rb_row = page.evaluate("Council.state.ledger[Council.state.ledger.length-1]")
            check("RB13 총무부장: 수입 입력 허용 → 장부 1행 증가·25학번 75,000원",
                  page.evaluate("Council.state.ledger.length") == base_ledger + 1 and rb_row["amount"] == 75000 and rb_row.get("cohort") == "25학번" and rb_row.get("depositor") == "총무테스트", rb_row)
            with page.expect_download() as dl_rb:
                page.click("#btnExportCsv")
            check("RB14 총무부장: CSV 원본 내보내기(출력) 허용", dl_rb.value.suggested_filename.startswith("council_ledger_"))
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(150)
            check("RB15 총무부장 UI: 지출 추가·영수증 편집·행사 편집 가능 / 영수증 삭제 버튼 숨김",
                  page.locator("#btnAddReceipt").count() == 1 and page.locator("#btnEditEvent").count() == 1
                  and page.locator("[data-receipt-id] button:has-text('✎ 편집')").count() >= 1
                  and page.locator("[data-receipt-id] button:has-text('삭제')").count() == 0)
            page.evaluate("App.deleteReceipt(Council.state.receipts[0].id)"); page.wait_for_timeout(200)
            check("RB16 총무부장: 영수증 삭제 API 차단(개수 불변·토스트 권한 없음)",
                  page.evaluate("Council.state.receipts.length") == base_receipts and "권한이 없습니다" in page.locator("#toast").inner_text(), page.locator("#toast").inner_text())
            open_settings(); open_fold("foldRule")
            rb_rule_ro = page.locator("#foldRule input[data-path='budget.varianceWarnPct']").is_disabled() and page.locator("#ruleReadOnlyNote").count() == 1
            open_fold("foldBackup")
            rb_backup_no = page.locator("#btnExportInternal").count() == 0 and page.locator("#btnExportMasked").count() == 0
            page.evaluate("App.collabSaveMember('nobody')"); page.wait_for_timeout(150)
            check("RB17 총무부장: 규칙팩 수정·백업·팀원 역할 변경 차단",
                  rb_rule_ro and rb_backup_no and "권한이 없습니다" in page.locator("#toast").inner_text(), (rb_rule_ro, rb_backup_no))

            # ---- 부회장 vice_president ----
            sim("vice_president")
            check("RB18 부회장 미리보기 칩 = '🧪 미리보기 · 부회장'", "부회장" in page.locator("#topSync").inner_text(), page.locator("#topSync").inner_text())
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(150)
            page.locator("details.step[data-step='plan'] summary").click(); page.wait_for_timeout(150)
            vp_ro = (page.locator("#roBanner").count() == 1 and page.locator("#btnAddReceipt").count() == 0 and page.locator("#btnEditEvent").count() == 0
                     and page.locator("[data-receipt-id] button:has-text('삭제')").count() == 0 and page.locator("[data-receipt-id] button:has-text('✎ 편집')").count() == 0
                     and page.locator("details.step[data-step='plan'] input[data-field='place']").is_disabled())
            check("RB19 부회장 UI: 열람만·수정·삭제 컨트롤 숨김/잠금(읽기 전용 배너) · 자동 마스킹 아님", vp_ro and page.locator("#topMask").is_hidden(), (vp_ro, page.locator("#topMask").is_visible()))
            page.evaluate("App.newReceipt('e1')"); page.wait_for_timeout(150)
            no_receipt = page.evaluate("Council.state.receipts.length") == base_receipts
            page.evaluate("App.deleteReceipt(Council.state.receipts[0].id)"); page.wait_for_timeout(150)
            check("RB20 부회장: 지출 추가·영수증 삭제 API 모두 차단", no_receipt and page.evaluate("Council.state.receipts.length") == base_receipts)
            page.fill("#newCommentText", "부회장 확인 의견"); page.click("#btnAddComment"); page.wait_for_timeout(250)
            vp_cmt = page.evaluate("Council.state.comments[Council.state.comments.length-1]")
            check("RB21 부회장: 의견(코멘트) 작성 허용 — role=vice_president·역할명 부회장", vp_cmt["text"] == "부회장 확인 의견" and vp_cmt["role"] == "vice_president" and "부회장" in vp_cmt["roleLabel"], vp_cmt)
            open_audit(); page.wait_for_timeout(200)
            check("RB22 부회장 UI(감사): 일정 생성·감사 판정 잠금 / 감사 의견 작성 가능",
                  page.locator("#btnCreateAudit").count() == 0 and page.locator(f"[data-audit-id='{aid}'] select[data-ent='audit']").is_disabled()
                  and page.locator("#auditCommentText").count() == 1)

            # ---- 교수님 professor ----
            sim("professor")
            check("RB23 교수님 미리보기 칩 = '🧪 미리보기 · 교수님'", "교수님" in page.locator("#topSync").inner_text(), page.locator("#topSync").inner_text())
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(150)
            pr_ro = (page.locator("#roBanner").count() == 1 and page.locator("#btnAddReceipt").count() == 0 and page.locator("#btnEditEvent").count() == 0
                     and page.locator("[data-receipt-id] button:has-text('삭제')").count() == 0 and page.locator("[data-receipt-id] button:has-text('✎ 편집')").count() == 0)
            pr_mask = page.locator("#topMask").is_visible()
            check("RB24 교수님 UI: 열람만(수정·삭제 컨트롤 없음)·민감정보 자동 마스킹 켜짐", pr_ro and pr_mask, (pr_ro, pr_mask))
            pr_same = page.evaluate("(()=>{ const before = Council.state.ledger.length; App.newReceipt('e1'); App.deleteReceipt(Council.state.receipts[0].id); return Council.state.ledger.length === before; })()")
            page.wait_for_timeout(150)
            check("RB25 교수님: 지출 추가·삭제 차단(장부 불변)", pr_same)
            page.fill("#newCommentText", "교수님 의견"); page.click("#btnAddComment"); page.wait_for_timeout(250)
            pr_cmt = page.evaluate("Council.state.comments[Council.state.comments.length-1]")
            check("RB26 교수님: 의견 작성 허용 — role=professor·역할명 교수님", pr_cmt["text"] == "교수님 의견" and pr_cmt["role"] == "professor" and "교수님" in pr_cmt["roleLabel"], pr_cmt)
            open_audit(); page.wait_for_timeout(200)
            check("RB27 교수님 UI(감사): 판정 잠금·의견 가능", page.locator(f"[data-audit-id='{aid}'] select[data-ent='audit']").is_disabled() and page.locator("#auditCommentText").count() == 1)

            # ---- 대의원 delegate ----
            sim("delegate")
            check("RB28 대의원 미리보기 칩 = '🧪 미리보기 · 대의원'", "대의원" in page.locator("#topSync").inner_text(), page.locator("#topSync").inner_text())
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e1']"); page.wait_for_timeout(250)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(150)
            check("RB29 대의원 UI: 장부·영수증 수정·삭제 불가(읽기 전용 배너·지출 추가/편집/삭제 없음)",
                  page.locator("#roBanner").count() == 1 and page.locator("#btnAddReceipt").count() == 0 and page.locator("#btnEditEvent").count() == 0
                  and page.locator("[data-receipt-id] button:has-text('✎ 편집')").count() == 0 and page.locator("[data-receipt-id] button:has-text('삭제')").count() == 0)
            dlg_same = page.evaluate("(()=>{ const before = Council.state.ledger.length; App.newReceipt('e1'); App.deleteReceipt(Council.state.receipts[0].id); return Council.state.ledger.length === before; })()")
            page.wait_for_timeout(150)
            check("RB30 대의원: 지출 추가·삭제 API 차단(장부 불변)", dlg_same)
            page.fill("#newCommentText", "대의원 수입·지출 의견"); page.click("#btnAddComment"); page.wait_for_timeout(250)
            dlg_cmt = page.evaluate("Council.state.comments[Council.state.comments.length-1]")
            check("RB31 대의원: 수입·지출 의견(코멘트) 작성 허용 — role=delegate", dlg_cmt["text"] == "대의원 수입·지출 의견" and dlg_cmt["role"] == "delegate" and "대의원" in dlg_cmt["roleLabel"], dlg_cmt)
            open_audit(); page.wait_for_timeout(200)
            sel1 = page.locator(f"[data-audit-id='{aid}'] select[data-ent='audit']")
            check("RB32 대의원 UI(감사): 감사 판정 입력 활성·감사 의견 작성 가능·일정 생성/삭제 불가",
                  sel1.is_enabled() and page.locator("#auditCommentText").count() == 1 and page.locator("#btnCreateAudit").count() == 0
                  and page.locator(f"[data-audit-id='{aid}'] button:has-text('삭제')").count() == 0)
            sel1.select_option("주의"); page.wait_for_timeout(250)
            check("RB33 대의원: 감사 판정 '주의' 입력 허용 → 감사 결과 저장·auditLogs 기록",
                  page.evaluate("Council.state.audits.find(a => a.id === '" + aid + "').result") == "주의"
                  and any("감사 판정" in a.get("action", "") for a in page.evaluate("Council.collab.state.auditLogs")))
            bc_c = page.evaluate("Council.state.comments.length")
            page.fill("#auditCommentText", "대의원 지적: 영수증 12-14-01 재촬영 필요")
            page.click("#btnAddAuditComment"); page.wait_for_timeout(250)
            dcmt = page.evaluate("Council.state.comments[Council.state.comments.length-1]")
            check("RB34 대의원: 감사 의견·지적 코멘트 작성 허용(감사 탭에 표시·role=delegate)",
                  page.evaluate("Council.state.comments.length") == bc_c + 1 and dcmt["eventId"] == "__audit__" and dcmt["role"] == "delegate"
                  and "재촬영" in dcmt["text"] and "재촬영" in page.locator("#auditCommentsCard").inner_text(), dcmt)

            # ---- 승인대기 pending ----
            sim("pending")
            check("RB35 승인대기: 승인 대기 화면 표시·자료 비공개", page.locator("#pendingScreen").count() == 1 and "승인 대기" in page.locator("#pendingScreen").inner_text())
            sim("")

            # ---- 팀원 역할 드롭다운(5개 역할 + pending) · 미리보기 버튼(6종) ----
            page.evaluate("""() => {
              Object.assign(Council.collab.state, {
                configured: true, status: 'online', uid: 'u-pres', email: 'pres@example.com', role: 'president', roleName: '회장',
                orgId: 'demo-team', orgName: '데모 학생회', inviteCode: 'ABC123',
                config: {apiKey: 'dummy-key-for-ui-test', authDomain: 'demo.firebaseapp.com', projectId: 'demo', appId: '1:1:web:1', storageBucket: 'demo.appspot.com'},
                members: [
                  {uid: 'u-a', email: 'a@example.com', role: 'vice_president', roleName: '부회장'},
                  {uid: 'u-b', email: 'b@example.com', role: 'professor', roleName: '교수님'},
                  {uid: 'u-c', email: 'c@example.com', role: 'delegate', roleName: '대의원'}
                ], sim: ''
              });
            }""")
            page.evaluate("App.go('settings')"); page.wait_for_timeout(200)
            open_fold("foldCollab")
            pr_btns = page.locator("#simRoleRow [data-sim-role]")
            pr_txt = " ".join(pr_btns.evaluate_all("els => els.map(e => e.textContent)"))
            check("RB36 미리보기 버튼: 회장·총무부장·부회장·교수님·대의원·승인대기 6개 + 해제 버튼",
                  pr_btns.count() == 7 and page.locator("#btnSimOff").count() == 1
                  and all(x in pr_txt for x in ["회장", "총무부장", "부회장", "교수님", "대의원", "승인대기"]), pr_txt)
            sel_el = page.locator("[data-member-role='u-a']")
            opt_vals = sel_el.evaluate("el => [...el.options].map(o => o.value)")
            opt_txt = sel_el.evaluate("el => [...el.options].map(o => o.textContent)")
            check("RB37 팀원 역할 드롭다운: 5개 역할 + 승인 대기(회장·총무부장·부회장·교수님·대의원·승인 대기) — 회장이 언제든 변경",
                  opt_vals == ["admin", "editor", "vice_president", "viewer", "delegate", "pending"]
                  and all(x in " ".join(opt_txt) for x in ["회장", "총무부장", "부회장", "교수님", "대의원", "승인 대기"])
                  and sel_el.is_enabled(), (opt_vals, opt_txt))
            sel_el.select_option("delegate"); page.locator("[data-member-save='u-a']").click(); page.wait_for_timeout(250)
            m1 = page.evaluate("Council.collab.state.members.find(m => m.uid === 'u-a')")
            check("RB38 회장: 팀원 역할 변경 저장(부회장→대의원) 반영·드롭다운 라벨 '대의원' 표시",
                  m1["role"] == "delegate" and "대의원" in page.locator("[data-member-uid='u-a']").inner_text(), m1)
            page.locator("[data-member-role='u-a']").select_option("pending"); page.locator("[data-member-save='u-a']").click(); page.wait_for_timeout(250)
            m2 = page.evaluate("Council.collab.state.members.find(m => m.uid === 'u-a')")
            check("RB39 회장: 팀원 역할 변경 저장(대의원→승인 대기) — 언제든 변경 가능", m2["role"] == "pending", m2)
            page.locator("[data-member-role='u-b']").select_option("editor"); page.locator("[data-member-save='u-b']").click(); page.wait_for_timeout(250)
            m3 = page.evaluate("Council.collab.state.members.find(m => m.uid === 'u-b')")
            check("RB40 회장: 팀원 역할 변경 저장(교수님→총무부장/editor) 반영", m3["role"] == "editor", m3)
            rules = page.evaluate("Council.collab.rulesText")
            fs_rp, st_rp = rules["firestore"], rules["storage"]
            check("RB41 Firestore 규칙: 5개 역할 프리셋·canonRole 매핑·canAudit·canEdit(회장·총무부장)·isAdmin(회장)",
                  "canonRole" in fs_rp and "['president', 'treasurer', 'vice_president', 'professor', 'delegate']" in fs_rp
                  and "function canAudit(orgId)" in fs_rp and "canonRole(roleOf(orgId)) in ['president', 'treasurer']" in fs_rp
                  and "canonRole(roleOf(orgId)) == 'president'" in fs_rp and "canAudit(orgId)" in fs_rp)
            check("RB42 Storage 규칙: 5개 역할 canRead·canEdit(회장·총무부장)·삭제 회장만·canonRole 매핑",
                  "canonRole(roleOf(orgId)) in ['president', 'treasurer', 'vice_president', 'professor', 'delegate']" in st_rp
                  and "canonRole(roleOf(orgId)) in ['president', 'treasurer']" in st_rp
                  and "canonRole(roleOf(orgId)) == 'president'" in st_rp
                  and "allow delete: if roleOf(orgId) == 'admin';" in st_rp)
            check("RB43 앱 내 규칙 복사 내용 = firebase/firestore.rules · firebase/storage.rules 파일과 일치",
                  fs_rp.strip() == (ROOT / "firebase" / "firestore.rules").read_text(encoding="utf-8").strip()
                  and st_rp.strip() == (ROOT / "firebase" / "storage.rules").read_text(encoding="utf-8").strip())
            page.evaluate("App.collabSimulate('')")
            page.evaluate("App.resetAll()")
            page.wait_for_timeout(250)
        except Exception:
            print(traceback.format_exc())
            check("RB 그룹 예외 없이 실행", False, traceback.format_exc()[-500:])

        # ================= H. 콘솔·페이지 오류 =================
        print("\n[H] 콘솔·페이지 오류")
        check("H1 콘솔 오류 0건", len(console_errors) == 0, console_errors[:5])
        check("H2 페이지 오류(uncaught) 0건", len(page_errors) == 0, page_errors[:5])

        browser.close()
    srv.shutdown()

    passed = sum(1 for r in RESULTS if r["ok"])
    total = len(RESULTS)
    print(f"\n=== 결과: {passed}/{total} PASS ===")
    for r in RESULTS:
        if not r["ok"]:
            print("  FAIL:", r["name"], "|", r["detail"])
    out_json = OUT / "pwa_council_v120_results.json"
    out_json.write_text(json.dumps({"passed": passed, "total": total, "results": RESULTS}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("results ->", out_json)
    raise SystemExit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
