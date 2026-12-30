#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""학생회 자동화 v1.0.0 — Playwright 헤드리스 전수 검증 (verify_v100.py)

실행:  work/pw work/my-council-app/verify_v100.py
결과:  콘솔에 N/N PASS, 스크린샷 tool-results/pwa_council_v100_*.png
       결과 요약 tool-results/pwa_council_v100_results.json
"""
import functools
import http.server
import json
import socketserver
import threading
import tempfile
import traceback
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]
OUT = WS / "tool-results"
OUT.mkdir(exist_ok=True)

RESULTS = []


def check(name, cond, detail=""):
    ok = bool(cond)
    RESULTS.append({"name": name, "ok": ok, "detail": "" if ok else str(detail)[:300]})
    print(("  PASS " if ok else "  FAIL ") + name + (("  | " + str(detail)[:200]) if (detail and not ok) else ""))
    return ok


def approx(a, b, tol=1e-6):
    return abs(float(a) - float(b)) <= tol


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
    # 선명한 영수증 모양(흰 바탕 + 검은 글줄)
    img = Image.new("RGB", (480, 720), "white")
    d = ImageDraw.Draw(img)
    for y in range(90, 660, 26):
        d.rectangle([60, y, 60 + (300 if (y // 26) % 3 else 200), y + 8], fill="black")
    d.rectangle([80, 40, 400, 60], fill="black")
    sharp = tmp / "receipt_sharp.png"
    img.save(sharp)
    # 흐린 사진(균일 회색)
    blur = tmp / "receipt_blur.png"
    Image.new("RGB", (480, 720), (128, 128, 128)).save(blur)
    # 잘림(가장자리에 검은 글자)
    img2 = Image.new("RGB", (480, 720), "white")
    d2 = ImageDraw.Draw(img2)
    d2.rectangle([0, 0, 24, 720], fill="black")
    for y in range(90, 660, 26):
        d2.rectangle([120, y, 380, y + 8], fill="black")
    edge = tmp / "receipt_edge.png"
    img2.save(edge)
    return sharp, blur, edge


def main():
    srv, port = start_server()
    base = f"http://127.0.0.1:{port}/index.html"
    tmpdir = Path(tempfile.mkdtemp(prefix="council_verify_"))
    sharp_png, blur_png, edge_png = make_photos(tmpdir / "photos")
    console_errors = []

    def attach(page):
        page.on("console", lambda m: console_errors.append("console:" + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append("pageerror:" + str(e)))

    def new_ctx(browser, width=390, height=844, dark=False, scheme="light"):
        ctx = browser.new_context(viewport={"width": width, "height": height}, timezone_id="Asia/Seoul", locale="ko-KR", color_scheme=scheme)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        return ctx

    def clip(page):
        return page.evaluate("navigator.clipboard.readText()")

    def copy_click(page, selector):
        page.locator(selector).first.click()
        page.wait_for_timeout(150)
        return clip(page)

    def load_sample(page):
        page.evaluate("App.loadSample()")
        page.wait_for_selector(".event-card[data-event-id='e1']", timeout=5000)
        page.wait_for_timeout(200)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = new_ctx(browser)
        page = ctx.new_page()
        attach(page)
        page.goto(base, wait_until="load")
        page.wait_for_function("() => window.__councilReady === true", timeout=8000)

        # ================= A. 부팅·온보딩·PWA =================
        print("\n[A] 부팅·온보딩·PWA")
        try:
            check("A1 타이틀 '학생회 자동화'", "학생회 자동화" in page.title(), page.title())
            check("A2 하단 버전 v1.2.2 표시", page.locator("#version").inner_text().strip() == "v1.2.2", page.locator("#version").inner_text())
            check("A3 첫 시작 = 온보딩(깨끗한 빈 상태, 개인정보 0)", page.locator("#onboarding").is_visible() and page.evaluate("Council.state.events.length") == 0)
            check("A4 온보딩 선택지 3개(기본 프리셋·빈 규칙팩·2026 예시)", page.locator("#btnOnboardDefault").count() == 1 and page.locator("#btnOnboardBlank").count() == 1 and page.locator("#btnOnboardSample").count() == 1)
            man = page.evaluate("fetch('./manifest.webmanifest').then(r=>r.json())")
            check("A5 manifest: 이름·standalone·아이콘 192/512", "학생회 자동화" in man["name"] and man["display"] == "standalone" and len(man["icons"]) >= 2)
            sw_ok = page.evaluate("navigator.serviceWorker.ready.then(r => !!(r && r.active)).catch(()=>false)")
            check("A6 서비스워커 등록·활성", sw_ok)
            eq = page.evaluate("fetch('./presets/rulepack_gyeongnam_localcreator_2026.json').then(r=>r.json()).then(j => JSON.stringify(j) === JSON.stringify(Council.DEFAULT_RULEPACK))")
            check("A7 presets 규칙팩 JSON = 내장 기본 규칙팩", eq)

            # 빈 규칙팩 온보딩
            page.click("#btnOnboardBlank")
            page.wait_for_timeout(200)
            check("A8 빈 규칙팩 시작: 학과명 '우리 학과'·행사 0", page.evaluate("Council.state.rulepack.org.department") == "우리 학과" and page.evaluate("Council.state.events.length") == 0)
            page.evaluate("App.resetAll()")
            page.wait_for_timeout(200)
            page.click("#btnOnboardDefault")
            page.wait_for_timeout(200)
            check("A9 기본 프리셋 시작: 로컬크리에이터학과·행사 0·헤더 규칙팩 표시",
                  page.evaluate("Council.state.rulepack.org.department") == "로컬크리에이터학과" and page.evaluate("Council.state.events.length") == 0 and "로컬크리에이터학과" in page.locator("#topRuleName").inner_text())
        except Exception as e:
            check("A 그룹 예외 없이 실행", False, traceback.format_exc()[-200:])

        # ================= C. 2026 예시 데이터 역검증 16 기대값 =================
        print("\n[C] 2026 실제 사업 3건 역검증")
        try:
            page.evaluate("App.resetAll()")
            page.wait_for_timeout(200)
            page.click("#btnOnboardSample")
            page.wait_for_selector(".event-card[data-event-id='e1']", timeout=5000)
            page.wait_for_timeout(200)
            check("C0 예시 데이터 3건 로드", page.locator(".event-card").count() == 3)

            ev = page.evaluate("Council.summarize().events")
            by = {e["id"]: e for e in ev}
            # 1~3 기한
            check("C1 ① 행사(10-24 토) 기한 = 10-20 / 11-03", by["e1"]["planDeadline"] == "2026-10-20" and by["e1"]["settlementDeadline"] == "2026-11-03", by["e1"])
            check("C2 ① 기획안(10-19) 승인 / 예산안(10-23) 기한 미준수",
                  by["e1"]["docs"]["기획안"]["status"] == "승인" and by["e1"]["docs"]["기획안"]["late"] is False and by["e1"]["docs"]["예산안"]["status"] == "기한미준수" and by["e1"]["docs"]["예산안"]["late"] is True)
            check("C3 ② 행사(10-31 토) 기한 = 10-27 / 11-10", by["e2"]["planDeadline"] == "2026-10-27" and by["e2"]["settlementDeadline"] == "2026-11-10")
            check("C4 ② 기획안(10-23) 승인 / 예산안(10-28) 기한 미준수",
                  by["e2"]["docs"]["기획안"]["status"] == "승인" and by["e2"]["docs"]["예산안"]["late"] is True and by["e2"]["docs"]["예산안"]["status"] == "기한미준수")
            check("C5 ③ 행사(12-14 월) 기한 = 12-09 / 12-22", by["e3"]["planDeadline"] == "2026-12-09" and by["e3"]["settlementDeadline"] == "2026-12-22")
            check("C6 ③ 기획안·예산안(12-05) 모두 승인(취소 12-03 무시)",
                  by["e3"]["docs"]["기획안"]["status"] == "승인" and by["e3"]["docs"]["예산안"]["status"] == "승인" and by["e3"]["docs"]["기획안"]["submittedAt"] == "2026-12-05")
            ok_post = all(by[i]["docs"]["결산안"]["late"] is False and by[i]["docs"]["결과보고서"]["late"] is False and by[i]["docs"]["결산안"]["status"] == "승인" for i in ("e1", "e2", "e3"))
            check("C7 결산안·결과보고서 3건 모두 기한 이내 승인", ok_post)
            # 5~7 차이율
            check("C8 ① 차이율 −23.7% → 🟡 경고(차단 아님)", approx(by["e1"]["variancePct"], -23.7) and by["e1"]["varianceWarn"] is True, by["e1"]["variancePct"])
            check("C9 ② 차이율 −1.4% → 🟢", approx(by["e2"]["variancePct"], -1.4) and by["e2"]["varianceWarn"] is False, by["e2"]["variancePct"])
            check("C10 ③ 차이율 −34.3% → 🟡 경고", approx(by["e3"]["variancePct"], -34.3) and by["e3"]["varianceWarn"] is True, by["e3"]["variancePct"])
            # 8 사업계획서 vs 예산안
            mm = page.evaluate("Council.summarize().budgetMismatches")
            check("C11 ② 사업계획서 700,000 ≠ 예산안 691,000 🟡 검출", len(mm) == 1 and mm[0]["eventId"] == "e2" and mm[0]["planBudget"] == 700000 and mm[0]["budgetTotal"] == 691000, mm)
            # 9 지출 합계
            led = page.evaluate("Council.ledgerTotals()")
            rec_sum = page.evaluate("Council.state.receipts.reduce((s,r)=>s+r.amount,0)")
            check("C12 지출 5건 합계 1,436,500 = 전자장부 지출 총액", rec_sum == 1436500 and led["expense"] == 1436500 == int(round(sum(by[i]["receiptsSum"] for i in by))))
            # 10 영수증 번호
            nos = page.evaluate("Council.state.receipts.slice().sort((a,b)=>(a.paidDate+a.receiptNo).localeCompare(b.paidDate+b.receiptNo)).map(r=>r.receiptNo)")
            check("C13 영수증 번호 = 10-24-01, 10-30-01, 10-31-01, 10-31-02, 12-14-01", nos == ["10-24-01", "10-30-01", "10-31-01", "10-31-02", "12-14-01"], nos)
            # 11 결산안 9품목 순서 = 영수증(전자장부) 순서
            order_ok = page.evaluate("""() => {
              const d = Council.state.docs.find(x=>x.id==='d_e3_closing');
              const docItems = d.payload.expenseItems[0].lines.map(l=>l.item);
              const row = Council.state.ledger.find(l=>l.receiptId==='r_1214_01');
              const rec = Council.state.receipts.find(r=>r.id==='r_1214_01');
              const same = (a,b)=>JSON.stringify(a)===JSON.stringify(b);
              return {n: docItems.length, order: same(docItems, row.lines.map(l=>l.item)) && same(docItems, rec.lines.map(l=>l.item)), items: docItems};
            }""")
            check("C14 ③ 결산안 9품목 순서 = 영수증 = 전자장부", order_ok["n"] == 9 and order_ok["order"], order_ok)
            # 12 남은 예산
            rem_ok = by["e1"]["remaining"] == 71000 and by["e2"]["remaining"] == 9500 and by["e3"]["remaining"] == 274000 and page.evaluate("Council.summarize().remainingAll") == 354500
            check("C15 남은 예산 354,500원 (행사별 71,000 / 9,500 / 274,000)", rem_ok and page.locator("#topRemain").inner_text() == "남은 예산 354,500원", page.locator("#topRemain").inner_text())
            # 13 수입·통장 일치
            check("C16 전자장부 수입 3,525,146 / 지출 1,436,500 / 합계 2,088,646 = 통장 잔액 일치",
                  led["income"] == 3525146 and led["expense"] == 1436500 and led["balance"] == 2088646 and led["bankMatch"] is True,
                  led)
            dues = page.evaluate("({d:Council.summarize().duesIncome, i:Council.summarize().interestIncome})")
            check("C17 학생회비 3,525,000(33건) + 이자 146 = 3,525,146", dues["d"] == 3525000 and dues["i"] == 146, dues)
            # 14 기한 미준수 누적
            s = page.evaluate("({n:Council.summarize().lateCount, warn:Council.summarize().lateWarn, lim:Council.summarize().lateLimit})")
            check("C18 기한 미준수 2건 → 3건 이하, 경고 아님", s["n"] == 2 and s["warn"] is False and s["lim"] == 3, s)
            # 15 취소 문서
            cancel_ok = page.evaluate("""() => {
              const ev = Council.state.events.find(e=>e.id==='e3'); const d = Council.state.docs.find(x=>x.id==='d_e3_plan_cancel');
              const e = Council.evalDoc(ev, d);
              return {c: Council.summarize().cancelledDocs.length, status: e.status, printable: e.printable};
            }""")
            check("C19 ③ 기획안 취소 1건 → 인쇄·제출 제외", cancel_ok["c"] == 1 and cancel_ok["status"] == "취소" and cancel_ok["printable"] is False, cancel_ok)
            # 16 특이사항 *
            sp = page.evaluate("Council.summarize().specialNoteTasks")
            check("C20 특이사항 * 2건(10-31-01·10-31-02) → 상세 페이지 인쇄 필요", len(sp) == 2 and {x["receiptNo"] for x in sp} == {"10-31-01", "10-31-02"}, sp)
            star_block = page.evaluate("(()=>{const l=Council.state.ledger.find(x=>x.receiptNo==='10-31-01'); return Council.buildLedgerBlock(l);})()")
            check("C21 전자장부 복사 블록: 통장 내역 뒤 * 표시·특이사항 기입", "통장 내역: 노랑 통닭 (10-31-01)*" in star_block and "특이 사항: 체육 대회 간식" in star_block, star_block[:200])
            # 달력 예시(규정 원문)
            cal = page.evaluate("""() => ({
              a: Council.deadline('2026-03-18','before',4), b: Council.deadline('2026-03-18','after',7),
              c: Council.deadline('2025-01-07','before',4), d: Council.deadline('2025-01-07','after',7),
              e: Council.deadline('2025-01-08','after',7), f: Council.deadline('2026-10-08','before',4)
            })""")
            check("C22 규정 달력 예시: 3/18→3/13·3/26, 2025-01-07→01-02·01-15, 01-08→01-16", cal["a"] == "2026-03-13" and cal["b"] == "2026-03-26" and cal["c"] == "2025-01-02" and cal["d"] == "2025-01-15" and cal["e"] == "2025-01-16", cal)
            check("C23 대체공휴일 반영: 2026-10-08 역산 4일 = 10-02 (10-05 개천절 대체휴일 제외)", cal["f"] == "2026-10-02", cal["f"])
            # UI 표시
            card_txt = page.locator(".event-card[data-event-id='e2']").inner_text()
            check("C24 행사 카드에 기한 배지·남은 예산 표시", "기획·예산" in card_txt and "9,500" in card_txt, card_txt)
        except Exception:
            check("C 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= E. K-YOULIFE 복사·문구·파일명 =================
        print("\n[E] K-YOULIFE 1클릭 복사·공지·승인 요청·표준 파일명")
        try:
            page.click(".event-card[data-event-id='e2']")
            page.wait_for_timeout(250)
            check("E1 워크스페이스: 7단계 펼침 줄·남은 예산 1줄", page.locator("details.step").count() == 7 and "남은 예산 9,500원" in page.locator("#wsRemain").inner_text().replace("\n", " "))
            page.locator("details.step[data-step='budget'] summary").click()
            page.wait_for_timeout(200)
            b_doc = copy_click(page, "details.step[data-step='budget'] [data-copy^='doc:']")
            check("E2 예산안 복사 블록(문서 분류·구매처·총액·지출 합계 691,000)",
                  "문서 분류: 예산안" in b_doc and "· 구매처: 세움 디자인 / 지출 내용: 현수막 및 응원 도구 / 총액 134,000" in b_doc and "지출 합계: 691,000" in b_doc and "시작 일시: 2026-10-31 / 종료 일시: 2026-10-31" in b_doc, b_doc[:300])
            ap = copy_click(page, "details.step[data-step='budget'] [data-copy^='approval:']")
            check("E3 승인 요청 문구(기한 10/27 23:59·금액 691,000원·담당 대의원)",
                  "승인 요청드립니다" in ap and "기한: 10월 27일(화) 23:59" in ap and "금액 691,000원" in ap and "담당 대의원" in ap, ap)
            # 승인요청 단계
            page.locator("details.step[data-step='approval'] summary").click()
            page.wait_for_timeout(150)
            check("E4 승인요청 단계 문구 표시·파일명", "승인 요청드립니다" in page.locator("#approvalBox").inner_text() and "2610_미래라이프대학체육대회_승인요청.txt" in page.locator("details.step[data-step='approval']").inner_text())

            # 지출 영수증 e3로 이동해 전자장부 복사
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            page.click(".event-card[data-event-id='e3']"); page.wait_for_timeout(250)
            smart = copy_click(page, "#btnCopyNext")
            check("E5 K-YOULIFE 복사(가장 임박한 하나): 12-14-01 전자장부 블록",
                  "거래 일자: 2026-12-14" in smart and "영수증 번호: 12-14-01" in smart and "통장 내역: 불낙 명가 해운동 본점 (12-14-01)" in smart and "특이 사항: (없음)" in smart, smart[:300])
            check("E6 전자장부 블록 상세 9줄 = 영수증 순서", smart.count("[일반]") == 9 and "[일반] 낙지 청국장 13,000 × 4 = 52,000" in smart and smart.split("\n")[-1] == "특이 사항: (없음)", smart)
            check("E7 작성 가능 시간 칩(00:00~23:29) 표시", "작성 가능 00:00~23:29" in page.locator("#view").inner_text())
            toast_txt = page.locator("#toast").inner_text()
            check("E8 복사 토스트 표시", "복사됨" in toast_txt, toast_txt)
            page.locator("details.step[data-step='plan'] summary").click(); page.wait_for_timeout(200)
            plan_block = copy_click(page, "details.step[data-step='plan'] [data-copy^='doc:']")
            check("E9 기획안 복사 블록(장소·대상·목적 및 취지)", "문서 분류: 기획안" in plan_block and "행사 장소: 고운관 206호 강의실 및 불낙명가" in plan_block and "목적 및 취지:" in plan_block, plan_block[:200])
            page.locator("details.step[data-step='report'] summary").click(); page.wait_for_timeout(200)
            rep = copy_click(page, "details.step[data-step='report'] [data-copy^='doc:']")
            check("E10 결과보고서 복사 블록(사진 4장 / 10장)", "행사 사진: 4장 / 물품 사진: 10장" in rep, rep[:200])
            page.locator("details.step[data-step='notice'] summary").click(); page.wait_for_timeout(200)
            s3 = copy_click(page, "details.step[data-step='notice'] [data-copy^='notice-summary']")
            full = copy_click(page, "details.step[data-step='notice'] [data-copy^='notice-full']")
            check("E11 단톡 공지 3줄 요약·전체 공지문 복사", s3.startswith("📢 ") and "· 일시:" in s3 and "· 장소:" in s3 and "학생회 공지" in full and "2612_로컬크리에이터학과종강페스타_공지.md" in page.locator("details.step[data-step='notice']").inner_text(), s3)
            fn = page.evaluate("""() => {
              const e1 = Council.state.events.find(e=>e.id==='e1'), e3 = Council.state.events.find(e=>e.id==='e3');
              return [Council.stdFileName(e1,'예산안'), Council.stdPath(e1,'예산안'), Council.stdPath(e3,'공지'), Council.stdPath(e1,'기획안'), Council.stdFileName(e3,'영수증'), Council.stdFileName(e3,'결산안'), Council.stdFileName(e3,'결과보고서'), Council.stdPath(e3,'영수증관리대장')];
            }""")
            check("E12 표준 파일명·폴더(2610_…_예산안.md / 02_행사_기획_운영, 03_공지_홍보, 04_예산_정산)",
                  fn[0] == "2610_로컬브랜딩현장체험및탐구_예산안.md" and fn[1] == "02_행사_기획_운영/2610_로컬브랜딩현장체험및탐구_예산안.md" and fn[2] == "03_공지_홍보/2612_로컬크리에이터학과종강페스타_공지.md" and fn[3].startswith("02_행사_기획_운영/") and fn[4].endswith("_영수증_부착지.pdf") and fn[5].endswith("_결산안.md") and fn[6].endswith("_결과보고서.md") and fn[7].startswith("04_예산_정산/"), fn)
            # 수입 행 블록
            inc_block = page.evaluate("(()=>{const l=Council.state.ledger.find(x=>x.id==='li_01'); return Council.buildLedgerBlock(l);})()")
            check("E13 수입 행 블록에는 영수증 번호 없음", "거래 분류: 수입" in inc_block and "영수증 번호" not in inc_block and "거래 금액: 75,000" in inc_block, inc_block[:200])
        except Exception:
            check("E 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= D. 영수증 등록·채번·감사 점검·A4 =================
        print("\n[D] 영수증 등록·채번·감사 점검·A4 인쇄")
        try:
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(150)
            page.click(".event-card[data-event-id='e3']"); page.wait_for_timeout(200)
            page.click("#btnAddReceipt"); page.wait_for_timeout(300)
            today_prefix = page.evaluate("(()=>{const d=new Date();const p=n=>String(n).padStart(2,'0');return p(d.getMonth()+1)+'-'+p(d.getDate());})()")
            new_id = page.evaluate("Council.state.receipts[Council.state.receipts.length-1].id")
            check("D1 ＋ 지출 1탭 → 오늘 날짜로 자동 채번(MM-DD-01)·전자장부 행 동시 생성",
                  page.locator("#receiptForm").is_visible() and page.evaluate("Council.state.receipts[Council.state.receipts.length-1].receiptNo") == today_prefix + "-01" and page.evaluate(f"Council.state.ledger.some(l=>l.receiptId==='{new_id}')") is True)
            check("D2 전자장부 행 수 40 → 41", page.evaluate("Council.state.ledger.length") == 41, page.evaluate("Council.state.ledger.length"))
            page.fill("#receiptForm input[data-field='paidDate']", "2026-12-14")
            page.wait_for_timeout(250)
            check("D3 결제일 12-14로 바꾸면 번호 재채번 12-14-02(같은 날 12-14-01 다음, 밀림 없음)",
                  page.evaluate(f"Council.state.receipts.find(r=>r.id==='{new_id}').receiptNo") == "12-14-02", page.evaluate(f"Council.state.receipts.find(r=>r.id==='{new_id}').receiptNo"))
            page.fill("#receiptForm input[data-field='merchant']", "다이소 창원점")
            page.wait_for_timeout(150)
            badges = page.locator("#receiptForm [data-live^='rcBadges']").inner_text()
            check("D4 금지 매장 키워드 '다이소' → 🟡 롯데마트 내 다이소 금지 [R-23]", "롯데마트 내 다이소" in badges, badges)
            page.select_option("#receiptForm select[data-field='payType']", "현금결제")
            page.wait_for_timeout(250)
            badges = page.locator("#receiptForm [data-live^='rcBadges']").inner_text()
            check("D5 현금결제 → 🔴 현금 사용 불가 [R-22]", "현금 사용 불가" in badges, badges)
            badges0 = badges
            check("D6 품목 불명(빈 품목) → 🔴 [R-25]", "품목 불명" in badges0, badges0)
            page.fill("#receiptForm .line-item input[data-f='item']", "학용품")
            page.locator("#receiptForm .line-item input[data-f='unit']").fill("10000")
            page.locator("#receiptForm .line-item input[data-f='qty']").fill("2")
            page.wait_for_timeout(200)
            check("D7 품목·단가·수량 → 상세 합계·거래 금액 자동 20,000원",
                  page.locator("#receiptForm [data-live^='rcTotal']").inner_text() == "20,000원" and page.evaluate(f"Council.state.receipts.find(r=>r.id==='{new_id}').amount") == 20000)
            # 할인 줄
            page.locator("#receiptForm button:has-text('＋ 품목')").click(); page.wait_for_timeout(200)
            page.locator("#receiptForm .line-item select").nth(1).select_option("할인"); page.wait_for_timeout(200)
            page.locator("#receiptForm .line-item").nth(1).locator("input[data-f='item']").fill("단체할인")
            page.locator("#receiptForm .line-item").nth(1).locator("input[data-f='unit']").fill("3000")
            page.locator("#receiptForm .line-item").nth(1).locator("input[data-f='qty']").fill("2")
            page.wait_for_timeout(200)
            check("D8 할인 줄은 차감(−6,000) → 합계 14,000원", page.locator("#receiptForm [data-live^='rcTotal']").inner_text() == "14,000원", page.locator("#receiptForm [data-live^='rcTotal']").inner_text())
            # 배송비 줄: 일반으로 넣으면 🟡
            page.locator("#receiptForm button:has-text('＋ 품목')").click(); page.wait_for_timeout(200)
            page.locator("#receiptForm .line-item").nth(2).locator("input[data-f='item']").fill("배송비")
            page.locator("#receiptForm .line-item").nth(2).locator("input[data-f='unit']").fill("2500")
            page.locator("#receiptForm .line-item").nth(2).locator("input[data-f='qty']").fill("1")
            page.wait_for_timeout(150)
            b2 = page.locator("#receiptForm [data-live^='rcBadges']").inner_text()
            check("D9 배송비를 일반으로 입력 → 🟡 수수료로 분리 [R-18]", "배송비는 \"수수료\"로 분리" in b2, b2)
            page.locator("#receiptForm .line-item select").nth(2).select_option("수수료"); page.wait_for_timeout(200)
            b3 = page.locator("#receiptForm [data-live^='rcBadges']").inner_text()
            check("D10 수수료로 바꾸면 배송비 경고 사라짐·합계 16,500원", "배송비는 \"수수료\"로" not in b3 and page.locator("#receiptForm [data-live^='rcTotal']").inner_text() == "16,500원", b3)
            check("D11 필수 항목 결여 → 🔴 미제출 간주 [R-25]", "필수 항목 결여" in b3, b3)
            page.locator("#receiptForm button:has-text('전체 체크')").click(); page.wait_for_timeout(250)
            b4 = page.locator("#receiptForm [data-live^='rcBadges']").inner_text()
            check("D12 필수 항목 전체 체크 후 결여 배지 사라짐(현금·다이소 경고만 남음)", "필수 항목 결여" not in b4 and "현금 사용 불가" in b4 and "다이소" in b4, b4)
            row = page.evaluate(f"(()=>{{const l=Council.state.ledger.find(x=>x.receiptId==='{new_id}'); return {{amount:l.amount, bankNote:l.bankNote, receiptNo:l.receiptNo, lines:l.lines.length}};}})()")
            check("D13 전자장부 행 자동 동기화(금액 16,500·통장 내역 '다이소 창원점 (12-14-02)')", row["amount"] == 16500 and row["bankNote"] == "다이소 창원점 (12-14-02)" and row["receiptNo"] == "12-14-02" and row["lines"] == 3, row)
            nb = copy_click(page, f"[data-receipt-id='{new_id}'] [data-copy^='ledger:']")
            check("D14 새 영수증 전자장부 블록(할인·수수료 줄, 거래 금액 16,500)", "영수증 번호: 12-14-02" in nb and "[할인] 단체할인 3,000 × 2 = 6,000" in nb and "[수수료] 배송비 2,500 × 1 = 2,500" in nb and "거래 금액: 16,500" in nb, nb)
            # 두 번째 영수증: 같은 날 순번 이어짐 + 중복 번호
            page.locator("#receiptForm button:has-text('닫기')").click(); page.wait_for_timeout(150)
            page.locator("details.step[data-step='receipt'] button:has-text('＋ 지출 등록')").click(); page.wait_for_timeout(250)
            page.fill("#receiptForm input[data-field='paidDate']", "2026-12-14"); page.wait_for_timeout(200)
            new2 = page.evaluate("Council.state.receipts[Council.state.receipts.length-1].id")
            no2 = page.evaluate(f"Council.state.receipts.find(r=>r.id==='{new2}').receiptNo")
            check("D15 같은 날 3번째 결제 → 12-14-03 (01·02와 충돌 없음)", no2 == "12-14-03", no2)
            page.fill("#receiptForm input[data-field='receiptNo']", "12-14-01"); page.wait_for_timeout(200)
            b5 = page.locator("#receiptForm [data-live^='rcBadges']").inner_text()
            check("D16 번호 중복 입력 → 🔴 '12-14-01 번호가 이미 있습니다' [R-15]", "12-14-01 번호가 이미 있습니다" in b5, b5)
            page.fill("#receiptForm input[data-field='receiptNo']", "12-13-01"); page.wait_for_timeout(200)
            b6 = page.locator("#receiptForm [data-live^='rcBadges']").inner_text()
            check("D17 번호-결제일 불일치 → 🔴 [R-15]", "번호-결제일 불일치" in b6, b6)
            # 새 영수증 2건 삭제해 원상복구
            page.evaluate(f"(()=>{{ App.deleteReceipt('{new2}'); App.deleteReceipt('{new_id}'); }})()")
            page.wait_for_timeout(250)
            check("D18 삭제 후 전자장부 40행 복귀", page.evaluate("Council.state.ledger.length") == 40 and page.evaluate("Council.state.receipts.length") == 5)
            # A4 인쇄/PDF
            page.locator("details.step[data-step='receipt'] summary").click()
            page.locator("details.step[data-step='receipt'] summary").click()
            page.wait_for_timeout(200)
            page.locator("[data-receipt-id='r_1214_01'] button:has-text('A4')").click()
            page.wait_for_timeout(300)
            try:
                page.wait_for_function("() => { const s=document.querySelector('#printPreview .a4-sheet'); if(!s) return false; const r=s.getBoundingClientRect(); return r.x < 40 && r.width < 380; }", timeout=3000)
                fit_ok = True
            except Exception:
                fit_ok = False
            fit_geom = page.evaluate("(()=>{const s=document.querySelector('#printPreview .a4-sheet'); const r=s.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.width)];})()")
            check("D19a A4 미리보기 화면 맞춤(390px에서 1쪽 전체가 보이게 축소)", fit_ok and fit_geom[0] < 40 and fit_geom[1] < 380, fit_geom)
            a4txt = page.locator("#printPreview .a4-sheet").inner_text()
            check("D19 A4 부착 양식: 행사명·영수증 번호·지출처·금액·서명란",
                  "행사명" in a4txt and "로컬 크리에이터 학과 종강 페스타" in a4txt and "12-14-01" in a4txt and "526,000원" in a4txt and "담당 대의원 서명" in a4txt and "컬러 인쇄" in a4txt, a4txt[:200])
            page.screenshot(path=str(OUT / "pwa_council_v100_print_preview.png"))
            page.emulate_media(media="print")
            page.wait_for_timeout(150)
            pr_disp = page.evaluate("getComputedStyle(document.getElementById('printRoot')).display")
            view_disp = page.evaluate("getComputedStyle(document.getElementById('view')).display")
            check("D20 인쇄 미디어: A4 양식만 보이고 앱 화면은 숨김", pr_disp == "block" and view_disp == "none", (pr_disp, view_disp))
            pdf_path = OUT / "pwa_council_v100_receipt_a4.pdf"
            page.pdf(path=str(pdf_path), format="A4", print_background=True)
            pdf_bytes = pdf_path.read_bytes()
            check("D21 PDF 저장(1쪽, 배경 그래픽 포함) 생성", len(pdf_bytes) > 2000 and pdf_bytes.count(b"/Type /Page") >= 1 and pdf_bytes[:5] == b"%PDF-", len(pdf_bytes))
            page.emulate_media(media="screen")
            page.click("#printPreview button:has-text('닫기')"); page.wait_for_timeout(150)

            # 영수증 사진 로컬 분석(잘림·흐림)
            page.evaluate("Council.setPhotoTarget('r_1214_01')")
            page.set_input_files("#photoInput", str(blur_png)); page.wait_for_timeout(600)
            pc = page.evaluate("Council.state.receipts.find(r=>r.id==='r_1214_01').photoCheck")
            check("D22 흐린 사진 → 🟡 흐림 배지 [R-33]", pc and pc["blur"] is True and pc["edge"] is False, pc)
            page.set_input_files("#photoInput", str(edge_png)); page.wait_for_timeout(600)
            pc = page.evaluate("Council.state.receipts.find(r=>r.id==='r_1214_01').photoCheck")
            check("D23 가장자리 글자 잘림 → 🔴 잘림 배지 [R-32]", pc and pc["edge"] is True, pc)
            page.set_input_files("#photoInput", str(sharp_png)); page.wait_for_timeout(600)
            pc = page.evaluate("Council.state.receipts.find(r=>r.id==='r_1214_01').photoCheck")
            check("D24 선명한 사진 → 잘림·흐림 없음", pc and pc["blur"] is False and pc["edge"] is False, pc)
        except Exception:
            check("D 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= F. 새 행사 등록·기한·할 일 =================
        print("\n[F] 새 행사 등록·기한 자동·할 일 카드")
        try:
            load_sample(page)
            page.click("button:has-text('＋ 새 행사')"); page.wait_for_timeout(200)
            page.fill("#ne-name", "신년 학과 간담회")
            page.fill("#ne-start", "2027-01-08"); page.fill("#ne-end", "2027-01-08")
            page.fill("#ne-place", "고운관 101호"); page.fill("#ne-audience", "로컬크리에이터학과 학우")
            page.fill("#ne-budget", "200000"); page.fill("#ne-purpose", "새 학기 준비 공유")
            page.click("#btnCreateEvent"); page.wait_for_timeout(300)
            ev_id = page.evaluate("Council.state.events[Council.state.events.length-1].id")
            s_new = page.evaluate(f"Council.summarizeEvent(Council.state.events.find(e=>e.id==='{ev_id}'))")
            check("F1 새 행사(2027-01-08 금) → 기획·예산 기한 2027-01-05(화), 결산 기한 2027-01-18(월)",
                  s_new["planDeadline"] == "2027-01-05" and s_new["settlementDeadline"] == "2027-01-18", (s_new["planDeadline"], s_new["settlementDeadline"]))
            docs_new = page.evaluate(f"Council.state.docs.filter(d=>d.eventId==='{ev_id}').map(d=>d.kind+':'+d.status)")
            check("F2 행사 등록 즉시 문서 4종(기획안·예산안·결산안·결과보고서) 승인전 생성", len(docs_new) == 4 and all(x.endswith(":승인전") for x in docs_new), docs_new)
            # 할 일: 오늘·이번 주에 새 행사 기한 할 일
            page.click("#tabs button[data-tab='tasks']"); page.wait_for_timeout(200)
            tasks_txt = page.locator("#view").inner_text()
            check("F3 할 일 탭: 오늘·이번 주에 '기획안·예산안 제출 (D-3)' 카드 자동 생성", "신년 학과 간담회 — 기획안·예산안 제출" in tasks_txt and "1/5(화)" in tasks_txt and "D-3" in tasks_txt, tasks_txt[:300])
            # 완료 1탭
            key = ev_id + ":pre"
            page.locator(f"[data-task-key='{key}'] .chk").click(); page.wait_for_timeout(200)
            check("F4 할 일 완료 1탭 → 완료 처리", page.evaluate(f"!!Council.state.taskDone['{key}']") is True)
            # 수동 할 일
            page.fill("#newTaskTitle", "영수증 사본 복사하기"); page.fill("#newTaskDue", "2026-12-31")
            page.locator("button:has-text('＋')").last.click(); page.wait_for_timeout(200)
            check("F5 수동 할 일 추가", "영수증 사본 복사하기" in page.locator("#view").inner_text() and page.evaluate("Council.state.tasks.length") == 1)
            # 승인 1탭 (발신일 자동 오늘)
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(200)
            page.click(f".event-card[data-event-id='{ev_id}']"); page.wait_for_timeout(250)
            page.locator("details.step[data-step='budget'] summary").click(); page.wait_for_timeout(150)
            page.locator("details.step[data-step='budget'] button:has-text('승인됨 1탭')").click(); page.wait_for_timeout(250)
            bud = page.evaluate(f"Council.state.docs.find(d=>d.eventId==='{ev_id}'&&d.kind==='예산안')")
            check("F6 '승인됨 1탭' → 상태 승인·발신일 오늘로 자동 기록", bud["status"] == "승인" and bud["submittedAt"] == page.evaluate("(()=>{const d=new Date();const p=n=>String(n).padStart(2,'0');return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate());})()"), bud["submittedAt"])
            # 예산 줄 편집 → 합계·남은 예산 실시간
            page.locator("details.step[data-step='budget'] button:has-text('＋ 구매처')").click(); page.wait_for_timeout(250)
            page.fill("details.step[data-step='budget'] .group input[data-f='vendor']", "학생회복지관")
            page.fill("details.step[data-step='budget'] .group input[data-f='item']", "다과")
            page.locator("details.step[data-step='budget'] .group input[data-f='unit']").fill("5000")
            page.locator("details.step[data-step='budget'] .group input[data-f='qty']").fill("10")
            page.wait_for_timeout(200)
            budget_doc_id = page.evaluate(f"Council.state.docs.find(d=>d.eventId==='{ev_id}'&&d.kind==='예산안').id")
            check("F7 예산 줄 입력 → 합계 50,000원 즉시 반영·변동 경고 🟡 (−75%)",
                  page.locator(f"[data-live='docTotal:{budget_doc_id}']").inner_text() == "50,000원" and page.evaluate(f"Council.summarizeEvent(Council.state.events.find(e=>e.id==='{ev_id}')).varianceWarn") is True)
        except Exception:
            check("F 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= G. 규칙팩 커스터마이즈·내보내기/가져오기 =================
        print("\n[G] 규칙팩 JSON 커스터마이즈")
        try:
            load_sample(page)
            page.click("#tabs button[data-tab='settings']"); page.wait_for_timeout(200)
            page.locator("#foldRule summary").click(); page.wait_for_timeout(150)
            page.fill("#foldRule input[data-path='org.department']", "평생교육상담보육학과"); page.wait_for_timeout(150)
            check("G1 학과명 변경 → 즉시 반영·헤더 규칙팩 갱신", page.evaluate("Council.state.rulepack.org.department") == "평생교육상담보육학과" and "평생교육상담보육학과" in page.locator("#topRuleName").inner_text())
            page.fill("#foldRule input[data-path='budget.varianceWarnPct']", "40"); page.wait_for_timeout(150)
            check("G2 변동 경고 기준 15→40% → 경고 0건으로 즉시 재계산", page.evaluate("Council.summarize().varianceWarns.length") == 0, page.evaluate("Council.summarize().varianceWarns"))
            page.fill("#foldRule input[data-path='budget.varianceWarnPct']", "30"); page.wait_for_timeout(150)
            vw = page.evaluate("Council.summarize().varianceWarns.map(x=>x.eventId)")
            check("G3 변동 경고 기준 30% → ③(−34.3%)만 경고", vw == ["e3"], vw)
            page.fill("#foldRule input[data-path='deadlines.plan_budget.count']", "2"); page.wait_for_timeout(150)
            dl = page.evaluate("Council.summarize().events.map(e=>e.planDeadline)")
            check("G4 D-4 → D-2 변경 → ①10-22, ②10-29, ③12-11 로 재계산", dl == ["2026-10-22", "2026-10-29", "2026-12-11"], dl)
            page.fill("#foldRule input[data-path='deadlines.plan_budget.count']", "4"); page.wait_for_timeout(150)
            with page.expect_download() as dl_info:
                page.click("button:has-text('규칙팩 JSON 내보내기')")
            d = dl_info.value
            rp_json = json.loads(Path(d.path()).read_text(encoding="utf-8"))
            check("G5 규칙팩 JSON 내보내기: 파일명 '2026_평생교육상담보육학과_규칙팩.json'·값 포함",
                  d.suggested_filename == "2026_평생교육상담보육학과_규칙팩.json" and rp_json["org"]["department"] == "평생교육상담보육학과" and rp_json["budget"]["varianceWarnPct"] == 30, d.suggested_filename)
            page.click("button:has-text('기본값 복원')"); page.wait_for_timeout(250)
            check("G6 기본값 복원 → 로컬크리에이터학과·경고 2건", page.evaluate("Council.state.rulepack.org.department") == "로컬크리에이터학과" and page.evaluate("Council.summarize().varianceWarns.length") == 2)
            # 사용자 규칙팩 JSON 가져오기
            custom = json.loads(json.dumps(rp_json))
            custom["org"]["department"] = "테스트학과"; custom["deadlines"]["plan_budget"]["count"] = 2; custom["budget"]["varianceWarnPct"] = 15
            cpath = tmpdir / "custom_rulepack.json"
            cpath.write_text(json.dumps(custom, ensure_ascii=False), encoding="utf-8")
            page.evaluate("App.importRulepack()"); page.wait_for_timeout(100)
            page.set_input_files("#fileImport", str(cpath)); page.wait_for_timeout(300)
            got = page.evaluate("({dept:Council.state.rulepack.org.department, d1:Council.summarize().events[0].planDeadline})")
            check("G7 규칙팩 JSON 가져오기 → 테스트학과·D-2(10-22) 적용", got["dept"] == "테스트학과" and got["d1"] == "2026-10-22", got)
            page.evaluate("App.resetRulepack()"); page.wait_for_timeout(150)
        except Exception:
            check("G 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= H. 감사 캘린더·파일철·기한 미준수 경고 =================
        print("\n[H] 감사 일정 자동 생성·파일철·기한 미준수 경고")
        try:
            load_sample(page)
            page.click("#tabs button[data-tab='audit']"); page.wait_for_timeout(200)
            audit_txt = page.locator("#view").inner_text()
            check("H1 감사 탭: 기한 미준수 2건 / 기준 3건 초과 → 경고 기준 아님(🟢)", "기한 미준수 2건" in audit_txt and "경고 기준 아님" in audit_txt, audit_txt[:200])
            check("H2 문서 제출 상태: 취소(③ 기획안 12-03)는 인쇄 제외, 승인 문서는 인쇄 대상", "인쇄 제외" in audit_txt and "인쇄 대상" in audit_txt)
            page.fill("#auditSubmit", "2027-01-13"); page.fill("#auditStart", "13:00")
            page.locator("#btnCreateAudit").click(); page.wait_for_timeout(300)
            a = page.evaluate("Council.state.audits[0]")
            check("H3 감사 일정 자동: 공고 01-06 → 제출 01-13 13:00~15:30 → 검토 01-14 → 청문회 01-15 18:30 → 결과 01-16 → 이의 01-17",
                  a["noticeDate"] == "2027-01-06" and a["submitDate"] == "2027-01-13" and a["submitStart"] == "13:00" and a["submitEnd"] == "15:30" and a["reviewEnd"] == "2027-01-14" and a["hearingDate"] == "2027-01-15" and a["hearingTime"] == "18:30" and a["resultDate"] == "2027-01-16" and a["objectionDate"] == "2027-01-17", a)
            check("H4 이체 확인서 서명 마감 = 자료 제출 1영업일 전(01-12)", a["transferDue"] == "2027-01-12", a["transferDue"])
            tl_txt = page.locator(f"[data-audit-id='{a['id']}']").inner_text()
            check("H5 감사 타임라인·파일철 6종 UI 표시", "감사 공고" in tl_txt and "감사 청문회" in tl_txt and "이체 확인서 서명 마감" in tl_txt and tl_txt.count("통장사본") >= 1 and "이체 내역서" in tl_txt, tl_txt[:200])
            page.locator(f"[data-audit-id='{a['id']}'] input[type=checkbox]").first.check(); page.wait_for_timeout(150)
            page.select_option(f"[data-audit-id='{a['id']}'] select", "경고"); page.wait_for_timeout(250)
            a2 = page.evaluate("Council.state.audits[0]")
            check("H6 파일철 체크·감사 판정(경고) 기록", a2["binder"][0] is True and a2["result"] == "경고", (a2["binder"], a2["result"]))
            # 기한 미준수 4건 → 경고 위험
            page.click("#tabs button[data-tab='events']"); page.wait_for_timeout(150)
            page.click(".event-card[data-event-id='e2']"); page.wait_for_timeout(200)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(150)
            page.locator("[data-receipt-id='r_1031_01'] button:has-text('편집')").click(); page.wait_for_timeout(250)
            page.locator("#receiptForm input[type=checkbox]").nth(5).check(); page.wait_for_timeout(200)
            page.locator("#receiptForm button:has-text('닫기')").click(); page.wait_for_timeout(150)
            check("H7 지각 영수증 1건 추가 → 기한 미준수 3건(아직 경고 아님)", page.evaluate("Council.summarize().lateCount") == 3 and page.evaluate("Council.summarize().lateWarn") is False)
            page.locator("[data-receipt-id='r_1031_02'] button:has-text('편집')").click(); page.wait_for_timeout(250)
            page.locator("#receiptForm input[type=checkbox]").nth(5).check(); page.wait_for_timeout(200)
            page.locator("#receiptForm button:has-text('닫기')").click(); page.wait_for_timeout(150)
            page.click("#tabs button[data-tab='audit']"); page.wait_for_timeout(200)
            at = page.locator("#view").inner_text()
            check("H8 기한 미준수 4건 → 🔴 '감사 판정 경고 위험' [R-29]", page.evaluate("Council.summarize().lateCount") == 4 and page.evaluate("Council.summarize().lateWarn") is True and "감사 판정 경고 위험" in at, at[:200])
        except Exception:
            check("H 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= I. 백업/복원·민감정보 분리 마스킹 =================
        print("\n[I] 민감정보 분리 내보내기·복원·마스킹 뷰")
        try:
            load_sample(page)
            page.click("#tabs button[data-tab='settings']"); page.wait_for_timeout(200)
            page.locator("#foldOrg summary").click(); page.wait_for_timeout(150)
            page.click("button:has-text('＋ 조직도 항목 추가')"); page.wait_for_timeout(250)
            page.locator("#foldOrg summary").click(); page.wait_for_timeout(150)
            page.fill("#foldOrg input[data-f='role']", "회장")
            page.fill("#foldOrg input[data-f='name']", "홍길동")
            page.fill("#foldOrg input[data-f='contact']", "010-1234-5678")
            page.fill("#foldOrg input[data-f='account']", "207-123-456789")
            page.wait_for_timeout(150)
            check("I1 조직도 항목 입력(이름·연락처·계좌)", page.evaluate("Council.state.org[0].name") == "홍길동" and page.evaluate("Council.state.org[0].account") == "207-123-456789")
            page.locator("#foldBackup summary").click(); page.wait_for_timeout(150)
            with page.expect_download() as d1:
                page.click("#btnExportInternal")
            internal = json.loads(Path(d1.value.path()).read_text(encoding="utf-8"))
            check("I2 내부 원본 JSON: 실명·연락처·계좌 그대로 포함·행사 3건",
                  internal["org"][0]["name"] == "홍길동" and internal["org"][0]["contact"] == "010-1234-5678" and internal["org"][0]["account"] == "207-123-456789" and len(internal["events"]) == 3 and d1.value.suggested_filename.startswith("council_internal_"), d1.value.suggested_filename)
            with page.expect_download() as d2:
                page.click("#btnExportMasked")
            masked_raw = Path(d2.value.path()).read_text(encoding="utf-8")
            masked = json.loads(masked_raw)
            check("I3 공유용 마스킹본 JSON: 이름 ○○○ · 연락처 010-****-5678 · 계좌 207-****-****-**",
                  masked["org"][0]["name"] == "○○○" and masked["org"][0]["contact"] == "010-****-5678" and masked["org"][0]["account"] == "207-****-****-**" and masked.get("_masked") is True and d2.value.suggested_filename.startswith("council_masked_"), masked["org"][0])
            check("I4 마스킹본에 원본 실명·전화·계좌 문자열 없음",
                  "홍길동" not in masked_raw and "010-1234-5678" not in masked_raw and "207-123-456789" not in masked_raw)
            # 복원: 전체 비우기 → 마스킹본 가져오기 → 내부 원본 가져오기
            page.evaluate("App.resetAll()"); page.wait_for_timeout(250)
            check("I5 전체 비우기 → 온보딩(빈 상태)", page.locator("#onboarding").is_visible() and page.evaluate("Council.state.events.length") == 0)
            page.evaluate("Council.setImportMode('restore')")
            page.set_input_files("#fileImport", d2.value.path()); page.wait_for_timeout(350)
            r1 = page.evaluate("({n:Council.state.events.length, name:Council.state.org[0]&&Council.state.org[0].name, bank:Council.state.settings.bankBalance})")
            check("I6 마스킹본 JSON 복원 → 행사 3건·통장 잔액·이름 ○○○", r1["n"] == 3 and r1["name"] == "○○○" and r1["bank"] == 2088646, r1)
            page.evaluate("Council.setImportMode('restore')")
            page.set_input_files("#fileImport", d1.value.path()); page.wait_for_timeout(350)
            r2 = page.evaluate("({n:Council.state.events.length, name:Council.state.org[0].name, rec:Council.state.receipts.length, led:Council.state.ledger.length, rem:Council.summarize().remainingAll})")
            check("I7 내부 원본 JSON 복원 → 동일 상태(행사 3·영수증 5·장부 40·남은 예산 354,500)", r2["n"] == 3 and r2["name"] == "홍길동" and r2["rec"] == 5 and r2["led"] == 40 and r2["rem"] == 354500, r2)
            # 마스킹 뷰
            page.click("#tabs button[data-tab='settings']"); page.wait_for_timeout(200)
            page.locator("#foldView summary").click(); page.wait_for_timeout(150)
            page.locator("#foldView button:has-text('꺼짐')").last.click(); page.wait_for_timeout(200)
            page.locator("#foldOrg summary").click(); page.wait_for_timeout(150)
            nv = page.locator("#foldOrg input[data-f='name']").input_value()
            cv = page.locator("#foldOrg input[data-f='contact']").input_value()
            av = page.locator("#foldOrg input[data-f='account']").input_value()
            check("I8 🔒 마스킹 뷰: 헤더 표시·조직도 ○○○·010-****-5678·207-****-****-**",
                  page.locator("#topMask").is_visible() and nv == "○○○" and cv == "010-****-5678" and av == "207-****-****-**", (nv, cv, av))
            page.locator("#foldView summary").click(); page.wait_for_timeout(100)
            page.locator("#foldView button:has-text('켜짐')").last.click(); page.wait_for_timeout(200)
            check("I9 마스킹 뷰 끄기 → 원본 표시 복귀", page.locator("#topMask").is_hidden())
        except Exception:
            check("I 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= J. 새로고침·오프라인 유지 =================
        print("\n[J] 새로고침·오프라인 유지")
        try:
            page.reload(wait_until="load"); page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(250)
            check("J1 새로고침 후 상태 유지(행사 3건·조직도 홍길동)",
                  page.locator(".event-card").count() == 3 and page.evaluate("Council.state.org[0].name") == "홍길동")
            page.evaluate("navigator.serviceWorker.ready.then(()=>true)")
            page.wait_for_timeout(300)
            ctx.set_offline(True)
            page.reload(wait_until="load"); page.wait_for_function("() => window.__councilReady === true", timeout=8000)
            page.wait_for_timeout(250)
            check("J2 오프라인 새로고침 → 앱 셸·로컬 데이터 유지(행사 3건·남은 예산 354,500원)",
                  page.locator(".event-card").count() == 3 and "354,500" in page.locator("#topRemain").inner_text(), page.locator("#topRemain").inner_text())
            ctx.set_offline(False)
        except Exception:
            check("J 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= K. 반응형·다크모드·스크린샷 =================
        print("\n[K] 반응형(390/768/1280)·다크/라이트·스크린샷")
        try:
            def overflow(p):
                return p.evaluate("document.documentElement.scrollWidth - window.innerWidth")

            page.set_viewport_size({"width": 390, "height": 844}); page.wait_for_timeout(200)
            page.evaluate("App.go('events')"); page.wait_for_timeout(200)
            # v1.2.1: 기본 테마 = 다크 → 라이트 스크린샷을 먼저 찍고 다크로 전환해 검증한다
            if page.evaluate("document.documentElement.getAttribute('data-theme')") != "light":
                page.evaluate("App.toggleTheme()"); page.wait_for_timeout(200)
            check("K1 390px 라이트: 가로 넘침 없음", overflow(page) <= 1, overflow(page))
            page.screenshot(path=str(OUT / "pwa_council_v100_390_light.png"), full_page=False)
            page.evaluate("App.toggleTheme()"); page.wait_for_timeout(250)
            page.screenshot(path=str(OUT / "pwa_council_v100_390_dark.png"), full_page=False)
            check("K2 다크 모드 적용(data-theme=dark)", page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark")
            page.click(".event-card[data-event-id='e2']"); page.wait_for_timeout(250)
            check("K3 390px 다크 워크스페이스: 가로 넘침 없음", overflow(page) <= 1, overflow(page))
            page.screenshot(path=str(OUT / "pwa_council_v100_390_dark_workspace.png"), full_page=False)
            page.locator("details.step[data-step='receipt'] summary").click(); page.wait_for_timeout(250)
            page.screenshot(path=str(OUT / "pwa_council_v100_390_dark_receipts.png"), full_page=False)
            page.evaluate("App.toggleTheme()"); page.wait_for_timeout(200)
            page.click("#tabs button[data-tab='tasks']"); page.wait_for_timeout(200)
            check("K4 390px 할 일 탭 가로 넘침 없음", overflow(page) <= 1, overflow(page))
            page.click("#tabs button[data-tab='audit']"); page.wait_for_timeout(200)
            check("K5 390px 감사 탭 가로 넘침 없음", overflow(page) <= 1, overflow(page))
            page.screenshot(path=str(OUT / "pwa_council_v100_390_audit.png"), full_page=False)
            page.click("#tabs button[data-tab='settings']"); page.wait_for_timeout(200)
            check("K6 390px 설정 탭 가로 넘침 없음", overflow(page) <= 1, overflow(page))

            page.set_viewport_size({"width": 768, "height": 1024}); page.wait_for_timeout(250)
            page.evaluate("App.go('events')"); page.wait_for_timeout(250)
            check("K7 768px(태블릿) 라이트: 가로 넘침 없음", overflow(page) <= 1, overflow(page))
            page.screenshot(path=str(OUT / "pwa_council_v100_768_light.png"), full_page=False)
            page.click(".event-card[data-event-id='e2']"); page.wait_for_timeout(250)
            page.locator("details.step[data-step='budget'] summary").click(); page.wait_for_timeout(200)
            check("K8 768px 워크스페이스: 가로 넘침 없음", overflow(page) <= 1, overflow(page))
            page.screenshot(path=str(OUT / "pwa_council_v100_768_workspace.png"), full_page=False)

            page.set_viewport_size({"width": 1280, "height": 900}); page.wait_for_timeout(250)
            page.evaluate("App.go('events')"); page.wait_for_timeout(250)
            check("K9 1280px(PC) 라이트: 가로 넘침 없음", overflow(page) <= 1, overflow(page))
            page.screenshot(path=str(OUT / "pwa_council_v100_1280_light.png"), full_page=False)
        except Exception:
            check("K 그룹 예외 없이 실행", False, traceback.format_exc()[-300:])

        # ================= L. 콘솔·페이지 오류 0 =================
        print("\n[L] 콘솔·페이지 오류")
        check("L1 콘솔·페이지 오류 0건", len(console_errors) == 0, console_errors[:5])

        browser.close()
    srv.shutdown()

    passed = sum(1 for r in RESULTS if r["ok"])
    total = len(RESULTS)
    print(f"\n=== 결과: {passed}/{total} PASS ===")
    for r in RESULTS:
        if not r["ok"]:
            print("  FAIL:", r["name"], "|", r["detail"])
    (OUT / "pwa_council_v100_results.json").write_text(
        json.dumps({"passed": passed, "total": total, "results": RESULTS}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("results ->", OUT / "pwa_council_v100_results.json")
    raise SystemExit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
