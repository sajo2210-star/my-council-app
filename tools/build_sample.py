#!/usr/bin/env python3
"""2026 실제 사업 3건 비식별 역검증 샘플(two presets/sample_2026_masked.json)과
내장 규칙팩(presets/rulepack_gyeongnam_localcreator_2026.json)을 생성하고 합계를 검산한다."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
PRESETS = ROOT / "presets"
PRESETS.mkdir(exist_ok=True)


def extract_default_rulepack():
    html = INDEX.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="rulepack-default">\s*(\{.*?\})\s*</script>', html, re.S)
    if not m:
        raise SystemExit("index.html 에서 rulepack-default 를 찾지 못했습니다")
    return json.loads(m.group(1))


def line(item, unit, qty, reason="일반"):
    return {"reason": reason, "item": item, "unit": unit, "qty": qty}


def total(lines):
    return sum(((-1 if l["reason"] == "할인" else 1) * l["unit"] * l["qty"]) for l in lines)


def group(vendor, content, lines):
    return {"vendor": vendor, "content": content, "lines": lines}


CARD_FIELDS = ["품목", "수량", "단가", "총액", "상호명", "사업자등록번호", "대표자명", "주소", "날짜", "전화번호"]


def receipt(rid, eid, no, paid, merchant, amount, content, lines, signed, special="", banknote="", **kw):
    assert total(lines) == amount, (no, total(lines), amount)
    r = {
        "id": rid, "eventId": eid, "receiptNo": no, "paidDate": paid, "merchant": merchant, "amount": amount,
        "payType": "카드결제", "receiptKind": "카드", "content": content, "lines": lines,
        "specialNote": special, "bankNote": banknote, "receiptDate": "", "signedAt": signed, "signedByRole": "담당 대의원",
        "ledgerEntered": True, "isSimple": False, "hasSimpleSpecSheet": False, "damageFlag": False,
        "hasTransferProof": False, "lateFlag": False, "requiredFields": {f: True for f in CARD_FIELDS},
        "photoThumb": "", "photoCheck": None, "autoNo": False,
    }
    r.update(kw)
    return r


def main():
    rp = extract_default_rulepack()
    (PRESETS / "rulepack_gyeongnam_localcreator_2026.json").write_text(json.dumps(rp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---------- 행사 3건 ----------
    events = [
        {"id": "e1", "name": "로컬 브랜딩 현장 체험 및 탐구", "startDate": "2026-10-24", "endDate": "2026-10-24",
         "place": "창원 율티마을", "audience": "로컬크리에이터학과 학우", "kind": "단발", "budgetPlanned": 300000, "progressPct": 100,
         "purpose": "로컬 브랜딩 현장 탐방을 통해 성공 요인을 분석하고 우수 사례를 벤치마킹하며, 현장 소통과 지역 활성화 아이디어를 발굴한다.",
         "noticeDeadline": "", "noticeContact": "", "periodText": "9월~10월", "status": "종료"},
        {"id": "e2", "name": "미래 라이프 대학 체육 대회", "startDate": "2026-10-31", "endDate": "2026-10-31",
         "place": "경남대 체육관", "audience": "로컬크리에이터학과 학우", "kind": "단발", "budgetPlanned": 700000, "progressPct": 100,
         "purpose": "친목 도모와 학업 스트레스 해소, 협동심 함양, 건전한 경쟁을 목표로 미래라이프대학 체육대회를 개최한다.",
         "noticeDeadline": "", "noticeContact": "", "periodText": "10월~11월", "status": "종료"},
        {"id": "e3", "name": "로컬 크리에이터 학과 종강 페스타", "startDate": "2026-12-14", "endDate": "2026-12-14",
         "place": "고운관 206호 강의실 및 불낙명가", "audience": "로컬크리에이터학과 학우", "kind": "단발", "budgetPlanned": 800000, "progressPct": 100,
         "purpose": "학업 스트레스 해소와 학우 간 유대감 형성, 건전한 놀이 문화 조성을 위해 종강 페스타를 진행한다.",
         "noticeDeadline": "", "noticeContact": "", "periodText": "11월~12월", "status": "종료"},
    ]

    # ---------- 영수증 5매 ----------
    r1_lines = [line("소 석쇠 불고기", 18000, 6), line("갈비탕", 13000, 4), line("회 냉면", 15000, 3), line("육계장", 12000, 2)]
    r2_lines = [line("현수막(사방편칭)", 11000, 4), line("미러천", 2750, 30)]
    r3_lines = [line("노랑 3종 세트(순살)", 24000, 5)]
    r4_lines = [line("연탄 불고기", 10900, 20), line("공기밥", 1000, 1), line("훈제 막창", 11000, 18), line("냉 김치말이국수", 6000, 1), line("음료수", 2000, 6)]
    r5_lines = [line("낙지 청국장", 13000, 4), line("라면 사리", 2000, 6), line("불낙전골 중", 55000, 5), line("불낙전골 소", 40000, 2), line("공기밥", 1000, 22), line("친환경 쌈", 3000, 1), line("칼국수", 2000, 1), line("쌈밥정식", 15000, 5), line("청국장추가", 5000, 1)]
    receipts = [
        receipt("r_1024_01", "e1", "10-24-01", "2026-10-24", "아라가야 냉면 창포점", 229000, "식사", r1_lines, "2026-10-26"),
        receipt("r_1030_01", "e2", "10-30-01", "2026-10-30", "세움 디자인", 126500, "현수막 및 응원 용품 인쇄", r2_lines, "2026-11-02"),
        receipt("r_1031_01", "e2", "10-31-01", "2026-10-31", "노랑 통닭", 120000, "간식", r3_lines, "2026-11-02", special="체육 대회 간식"),
        receipt("r_1031_02", "e2", "10-31-02", "2026-10-31", "경남대점 새마을식당", 435000, "단체 식사", r4_lines, "2026-11-02", special="체육 대회 후 식사"),
        receipt("r_1214_01", "e3", "12-14-01", "2026-12-14", "불낙 명가 해운동 본점", 526000, "식사", r5_lines, "2026-12-16"),
    ]

    # ---------- 예산안·결산안 품목 ----------
    b1_lines = [line("갈비탕", 13000, 10), line("육계장", 12000, 5), line("석쇠 불고기", 18000, 5), line("만두", 5000, 4)]
    b2_seum = [line("현수막(90*90)", 11000, 4), line("미러천", 3000, 30)]
    b2_sae = [line("연탄 불고기", 10900, 20), line("훈제 막창", 11000, 18), line("냉 김치말이국수", 6000, 1), line("음료수", 2000, 6), line("공기밥", 1000, 3)]
    b2_norang = [line("노랑 3종 세트(순살)", 24000, 5)]
    b3_lines = [line("산낙지 불낙전골 대", 65000, 8), line("산낙지 육회", 30000, 8), line("음료", 2000, 4), line("식사", 1000, 32)]
    c2_seum = [line("현수막(사방편칭)", 11000, 4), line("미러천", 2750, 30)]

    assert total(b1_lines) == 300000 and total(b2_seum) + total(b2_sae) + total(b2_norang) == 691000 and total(b3_lines) == 800000
    assert total(c2_seum) == 126500

    docs = [
        # ① 로컬 브랜딩
        {"id": "d_e1_plan", "eventId": "e1", "kind": "기획안", "status": "승인", "submittedAt": "2026-10-19", "approvedAt": "2026-10-19", "payload": {}},
        {"id": "d_e1_budget", "eventId": "e1", "kind": "예산안", "status": "기한미준수", "submittedAt": "2026-10-23", "approvedAt": "", "payload": {"incomeItems": [], "expenseItems": [group("아라가야 냉면 창포점", "식사", b1_lines)]}},
        {"id": "d_e1_closing", "eventId": "e1", "kind": "결산안", "status": "승인", "submittedAt": "2026-10-28", "approvedAt": "2026-10-28", "payload": {"incomeItems": [], "expenseItems": [group("아라가야 냉면 창포점", "식사", r1_lines)]}},
        {"id": "d_e1_report", "eventId": "e1", "kind": "결과보고서", "status": "승인", "submittedAt": "2026-10-28", "approvedAt": "2026-10-28", "photosEvent": 4, "photosItems": 6, "payload": {"photosEvent": 4, "photosItems": 6}},
        # ② 체육 대회
        {"id": "d_e2_plan", "eventId": "e2", "kind": "기획안", "status": "승인", "submittedAt": "2026-10-23", "approvedAt": "2026-10-23", "payload": {}},
        {"id": "d_e2_budget", "eventId": "e2", "kind": "예산안", "status": "기한미준수", "submittedAt": "2026-10-28", "approvedAt": "", "payload": {"incomeItems": [], "expenseItems": [
            group("세움 디자인", "현수막 및 응원 도구", b2_seum), group("새마을식당", "단체 식사", b2_sae), group("노랑 통닭", "간식", b2_norang)]}},
        {"id": "d_e2_closing", "eventId": "e2", "kind": "결산안", "status": "승인", "submittedAt": "2026-11-01", "approvedAt": "2026-11-01", "payload": {"incomeItems": [], "expenseItems": [
            group("세움 디자인", "현수막 및 응원 용품 인쇄", c2_seum), group("노랑 통닭", "간식", r3_lines), group("새마을식당(마산경남대점)", "단체 식사", r4_lines)]}},
        {"id": "d_e2_report", "eventId": "e2", "kind": "결과보고서", "status": "승인", "submittedAt": "2026-11-01", "approvedAt": "2026-11-01", "photosEvent": 4, "photosItems": 12, "payload": {"photosEvent": 4, "photosItems": 12}},
        # ③ 종강 페스타 (기획안 취소 1건 + 승인 1건)
        {"id": "d_e3_plan_cancel", "eventId": "e3", "kind": "기획안", "status": "취소", "submittedAt": "2026-12-03", "approvedAt": "", "payload": {}},
        {"id": "d_e3_plan", "eventId": "e3", "kind": "기획안", "status": "승인", "submittedAt": "2026-12-05", "approvedAt": "2026-12-05", "payload": {}},
        {"id": "d_e3_budget", "eventId": "e3", "kind": "예산안", "status": "승인", "submittedAt": "2026-12-05", "approvedAt": "2026-12-05", "payload": {"incomeItems": [], "expenseItems": [group("불낙명가", "식사", b3_lines)]}},
        {"id": "d_e3_closing", "eventId": "e3", "kind": "결산안", "status": "승인", "submittedAt": "2026-12-17", "approvedAt": "2026-12-17", "payload": {"incomeItems": [], "expenseItems": [group("불낙명가 해운동 본점", "식사", r5_lines)]}},
        {"id": "d_e3_report", "eventId": "e3", "kind": "결과보고서", "status": "승인", "submittedAt": "2026-12-17", "approvedAt": "2026-12-17", "photosEvent": 4, "photosItems": 10, "payload": {"photosEvent": 4, "photosItems": 10}},
    ]
    for d in docs:
        d.setdefault("writerRole", "자치기구장")
        d.setdefault("approverRole", "담당 대의원")
        d.setdefault("photosEvent", 0)
        d.setdefault("photosItems", 0)

    # ---------- 전자장부 40행 (수입 35 + 지출 5) ----------
    ledger = []
    seq = 0
    june_dates = ["2026-06-08"] * 6 + ["2026-06-09"] * 5 + ["2026-06-10"] * 5 + ["2026-06-11"] * 5 + ["2026-06-12"] * 5 + ["2026-06-15"] * 5
    assert len(june_dates) == 31
    amounts_june = [75000] * 17 + [150000] * 13 + [150000]  # 마지막 1건 = 부부 2인 합산(75,000×2)
    for i, (dt, amt) in enumerate(zip(june_dates, amounts_june)):
        seq += 1
        note = ""
        if i == 30:
            note = "26학번 ○○·○○ 부부 관계로 한꺼번에 학생 회비 입금"
        elif i % 3 == 0:
            note = ("24학번" if i % 2 == 0 else "25학번") + " ○○○ 학생 회비 납부"
        ledger.append({"id": f"li_{seq:02d}", "seq": seq, "type": "수입", "category": "학생회비", "date": dt, "eventId": None,
                       "bankNote": f"학생회비 납부자 {i + 1:02d}", "amount": amt, "receiptNo": "", "payType": "", "specialNote": note, "lateFlag": False, "lines": []})

    def ledger_expense(rid, eid, dt, amount, receipt_no, note, lines_, special):
        nonlocal seq
        seq += 1
        return {"id": "L_" + rid, "receiptId": rid, "seq": seq, "type": "지출", "category": "지출", "date": dt, "eventId": eid,
                "bankNote": f"{note} ({receipt_no})", "amount": amount, "receiptNo": receipt_no, "payType": "카드결제",
                "specialNote": special, "lateFlag": False, "lines": [dict(x) for x in lines_]}

    ledger.append(ledger_expense("r_1024_01", "e1", "2026-10-24", 229000, "10-24-01", "아라가야 냉면 창포점", r1_lines, ""))  # 32
    ledger.append(ledger_expense("r_1030_01", "e2", "2026-10-30", 126500, "10-30-01", "세움 디자인", r2_lines, ""))  # 33
    ledger.append(ledger_expense("r_1031_01", "e2", "2026-10-31", 120000, "10-31-01", "노랑 통닭", r3_lines, "체육 대회 간식"))  # 34
    ledger.append(ledger_expense("r_1031_02", "e2", "2026-10-31", 435000, "10-31-02", "경남대점 새마을식당", r4_lines, "체육 대회 후 식사"))  # 35
    seq += 1
    ledger.append({"id": f"li_{seq:02d}", "seq": seq, "type": "수입", "category": "이자", "date": "2026-11-23", "eventId": None,
                   "bankNote": "결산이자", "amount": 127, "receiptNo": "", "payType": "", "specialNote": "예금 이자", "lateFlag": False, "lines": []})  # 36
    seq += 1
    ledger.append({"id": f"li_{seq:02d}", "seq": seq, "type": "수입", "category": "학생회비", "date": "2026-12-02", "eventId": None,
                   "bankNote": "학생회비 납부자 32", "amount": 75000, "receiptNo": "", "payType": "", "specialNote": "학생 회비 납부_25학번", "lateFlag": False, "lines": []})  # 37
    seq += 1
    ledger.append({"id": f"li_{seq:02d}", "seq": seq, "type": "수입", "category": "학생회비", "date": "2026-12-07", "eventId": None,
                   "bankNote": "학생회비 납부자 33", "amount": 75000, "receiptNo": "", "payType": "", "specialNote": "학생 회비 납부_26학번", "lateFlag": False, "lines": []})  # 38
    ledger.append(ledger_expense("r_1214_01", "e3", "2026-12-14", 526000, "12-14-01", "불낙 명가 해운동 본점", r5_lines, ""))  # 39
    seq += 1
    ledger.append({"id": f"li_{seq:02d}", "seq": seq, "type": "수입", "category": "이자", "date": "2026-12-22", "eventId": None,
                   "bankNote": "예금이자", "amount": 19, "receiptNo": "", "payType": "", "specialNote": "학생 회장 임기 만료로 인한 통장 해지 시 수입 이자", "lateFlag": False, "lines": []})  # 40
    ledger.sort(key=lambda x: x["seq"])
    assert len(ledger) == 40, len(ledger)

    income = sum(l["amount"] for l in ledger if l["type"] == "수입")
    expense = sum(l["amount"] for l in ledger if l["type"] == "지출")
    assert income == 3525146, income
    assert expense == 1436500, expense
    assert income - expense == 2088646
    dues = sum(l["amount"] for l in ledger if l["category"] == "학생회비")
    interest = sum(l["amount"] for l in ledger if l["category"] == "이자")
    assert dues == 3525000 and interest == 146, (dues, interest)
    assert sum(l["amount"] for l in ledger if l["type"] == "수입") - sum(l["amount"] for l in ledger if l["type"] == "수입" and l["category"] == "이자") == 3525000

    task_done = {
        "e1:update": "2026-10-28", "e2:update": "2026-11-01", "e3:update": "2026-12-17",
        "r_1031_01:special": "2026-11-01", "r_1031_02:special": "2026-11-01",
    }

    sample = {
        "schema": "council-sample/1.0",
        "title": "2026 실제 사업 3건 비식별 역검증 데이터 (마스킹)",
        "note": "2026년 9~12월 실제 승인 사업 3건의 비식별 요약. 실명·연락처·계좌는 포함하지 않음. 금액·날짜·번호는 실제 값 그대로.",
        "state": {
            "settings": {"bankBalance": 2088646},
            "org": [],
            "events": events, "docs": docs, "receipts": receipts, "ledger": ledger,
            "tasks": [], "taskDone": task_done, "audits": [], "notices": [],
        },
    }
    out = PRESETS / "sample_2026_masked.json"
    out.write_text(json.dumps(sample, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("rulepack ->", PRESETS / "rulepack_gyeongnam_localcreator_2026.json")
    print("sample   ->", out)
    print(f"ledger rows={len(ledger)} income={income:,} expense={expense:,} balance={income - expense:,} dues={dues:,} interest={interest}")
    print("receipts:", [(r["receiptNo"], r["amount"]) for r in receipts], "sum=", sum(r["amount"] for r in receipts))
    for ev in events:
        b = next((sum(total(g["lines"]) for g in d["payload"]["expenseItems"]) for d in docs if d["eventId"] == ev["id"] and d["kind"] == "예산안" and d["status"] != "취소"), None)
        c = next((sum(total(g["lines"]) for g in d["payload"]["expenseItems"]) for d in docs if d["eventId"] == ev["id"] and d["kind"] == "결산안" and d["status"] != "취소"), None)
        print(ev["id"], ev["name"], "budget", b, "closing", c, "variance %.1f%%" % ((c - b) / b * 100))


if __name__ == "__main__":
    main()
