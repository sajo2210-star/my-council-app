# 학생회 자동화 v1.1.0 — 정적 PWA (학생회 사업·예산·감사 관리 + Firebase 팀 공유)

> 정본 근거: `work/student_council_ocr/student_council_automation_blueprint.md`, `work/student_council_ocr/student_council_rules_and_forms.md`
> 미라클(`@choiuyeong340`)과 의논한 실무 포인트(실수 3가지·아이디어 5가지·2026 사업 3건 역검증)를 규정·K-YOULIFE 필드와 합쳐 넣었다.

**유지비 0원 · 서버 없음 · 로컬 저장(localStorage) 기본 · 규칙팩 JSON 분리 · 오프라인 동작**
**v1.1.0 추가: 내 Firebase(Spark 무료, Firestore + Auth)만 붙여넣으면 켜지는 100% 범용 BYO 역할별 실시간 팀 공유**

---

## 1. 파일 구조

```
work/my-council-app/
  index.html                 앱 셸 (+ 내장 기본 규칙팩 JSON: id="rulepack-default", 헤더 동기화 칩)
  styles.css                 초슬림 반응형 스타일 (라이트/다크, A4 인쇄 @media print, 팀 공유 카드)
  app.js                     전체 로직 (기한 계산·채번·감사 점검·복사 블록·마스킹·백업·사진 분석
                             + v1.1.0 RBAC·Firebase 동적 로드·실시간 동기화·코멘트·역할 미리보기)
  sw.js                      서비스워커 (앱 셸 오프라인 캐시: my-council-app-v1.1.0)
  manifest.webmanifest       PWA 설치 정보 (standalone, 아이콘 192/512/SVG)
  icons/icon-192.png, icon-512.png, icon.svg
  presets/
    rulepack_gyeongnam_localcreator_2026.json   기본 규칙팩(내보내기용 정본과 동일)
    sample_2026_masked.json                     2026 실제 사업 3건 비식별 역검증 데이터(옵션 버튼용)
  firebase/                  ★ v1.1.0 — 그대로 복사/붙여넣기 해서 배포하는 보안 규칙·안내
    firestore.rules                             RBAC Firestore 규칙(로그인 + members/{uid}.role)
    storage.rules                               Storage 규칙(영수증 사진, 역할 확인)
    SETUP_GUIDE_KO.md                           초보자용 3단계 가이드(정확한 버튼명)
  tools/build_sample.py      예시 데이터·규칙팩 JSON 생성 + 합계 검산 스크립트
  make_icons.py              아이콘 생성 스크립트
  verify_v100.py             v1.0.0 회귀 전수 검증 (115개 항목, v1.1.0 에서도 115/115 PASS)
  verify_v110_collab.py      v1.1.0 팀 공유·RBAC 검증 (101개 항목, Playwright 헤드리스)
  .nojekyll                  GitHub Pages 그대로 서빙용
```

## 2. v1.1.0 — Firebase 팀 공유 (핵심 설계)

### 2.1 100% 범용 BYO (Bring Your Own Firebase)
- 저장소에는 **키·프로젝트 ID가 하나도 없다**. 사용자가 **④ 설정 → ☁️ 팀 공유 (Firebase · 실시간 · BYO)** 에
  자기 Firebase 프로젝트의 `firebaseConfig`를 붙여넣으면 그 자리에서 팀 공유 모드로 전환된다.
- **Firebase를 연결하지 않은 사용자는 v1.0.0과 100% 동일**하게 `localStorage` 오프라인 모드로 동작한다.
  Firebase JS SDK(`https://www.gstatic.com/firebasejs/11.6.0/...`)는 **연결 버튼을 누른 뒤에만 동적 import** 하므로
  초기 로딩 속도·오프라인 캐시·콘솔 무오류가 그대로다.
- 요금제는 **Spark(무료)** 만 쓴다. 영수증 사진은 올리기 전에 브라우저에서 **긴 변 1280px · JPEG q0.75** 로 압축한다
  (`Council.collab.compressPhotoDataUrl`). 기존 로컬 base64 썸네일(`photoThumb`)과 호환 유지.

### 2.2 역할별 권한 (RBAC) — 3단계 + 승인 대기 + 역할명 표시
| 역할 | 할 수 있는 일 | 막히는 일 |
|---|---|---|
| `admin` (회장) | 전체 편집, 규칙팩 수정, 팀원 역할 변경·승인, 삭제, 백업/복원, 첫 업로드 | — |
| `editor` (부회장·총무) | 행사·예산·영수증·결산·공지 작성/수정, 할 일 완료, 코멘트 | 팀원 역할 변경, 규칙팩 수정, 삭제, 백업/복원 |
| `viewer` (교수님·대의원) | 읽기 전용 보기, **민감정보 마스킹(기본 켜짐)**, **확인·승인 코멘트** | 모든 편집·추가·삭제 |
| `pending` | 승인 대기 화면만 보임(자료 접근 불가) | 자료 읽기까지 차단(보안 규칙) |

- 역할 옆 **표시 역할명**(예: `editor` + "총무", `viewer` + "교수님")을 저장해 카드·코멘트에 함께 보여 준다.
- UI(버튼 숨김·입력 잠금)와 **동작 가드**, 그리고 **Firestore/Storage 보안 규칙(서버 강제)** 3중으로 막는다.
- `④ 설정 → 팀 공유` 의 **🧪 역할 미리보기** 로 Firebase 없이도 admin/editor/viewer/pending 화면을 연습할 수 있다
  (실제 팀 연결 중에는 잠기고, 서버 규칙은 이 미리보기와 무관하게 항상 강제된다).

### 2.3 보안 규칙 (`firebase/firestore.rules`, `firebase/storage.rules`)
- 로그인 필수 + `organizations/{orgId}/members/{uid}.role` 검증:
  - 읽기 `admin·editor·viewer` / 쓰기 `admin·editor` / 삭제·역할 변경·규칙팩 `admin` / `pending` 은 읽기도 불가
  - 팀 개설: `createdBy == request.auth.uid` 인 사람만 `admin` member 생성
  - 팀 합류: 본인 member 문서를 `pending` 으로만 생성, **초대 코드 일치를 규칙에서 검증**
  - 코멘트: 읽기 가능한 역할이면 본인 이름(`authorUid == auth.uid`)으로 작성 가능
  - `auditLogs`: 추가만 가능, 수정·삭제 불가
- 앱의 **📋 Firestore 규칙 복사 / 📋 Storage 규칙 복사** 버튼(클립보드)과 파일 내용은 100% 동일(검증 C8).
- 초보자용 **3단계 가이드 카드**(프로젝트 생성 → Auth/Firestore/Storage 켜기 → Config 붙여넣기 + 규칙 게시)가
  설정 화면 안에 있고, 같은 내용이 `firebase/SETUP_GUIDE_KO.md` 에도 있다.

### 2.4 동기화·충돌 안전장치
- Firestore 구조(문서 단위 분리로 동시 편집 충돌 최소화):
  `organizations/{orgId}/events/{id}`, `docs/{id}`, `receipts/{id}`, `ledger/{id}`, `audits/{id}`, `org/{id}`,
  `todos/{id}`, `comments/{id}`, `rulepack/current`, `meta/settings`, `members/{uid}`, `auditLogs/{id}`
- **로컬 → 클라우드 첫 업로드(마이그레이션)** 버튼(관리자 전용). 클라우드가 비어 있을 때는 로컬 자료를 지우지 않는다.
- **실시간 연결 상태 칩**(헤더): `💾 로컬 전용` / `⏳ 연결 중` / `🔑 로그인 필요` / `🟢 실시간 동기화 중` /
  `🟡 오프라인 대기` / `🔴 권한 오류` / `⏳ 승인 대기` / `🧪 미리보기 · …` (`data-sync-state` 속성).
- **초대/공유 링크**: `https://sajo2210-star.github.io/my-council-app/?join=<orgId>` (+ 6자리 초대 코드).
  링크로 들어오면 설정 탭의 팀 공유 카드가 열리고 팀 ID가 채워진다.
- 변경은 `save()` 마다 0.5초 디바운스로 **바뀐 문서만** `setDoc`/`deleteDoc`, 원격 스냅샷은 컬렉션 단위로 병합.

## 3. v1.0.0 기능 (그대로 유지)

| # | 기능 | 화면 |
|---|---|---|
| 1 | **영업일 D-4 / D+7 기한 자동 계산기** — "당일 포함 N번째 영업일 23:59", 주말·대한민국 공휴일·대체공휴일 2025~2027 내장 + 수동 추가 | ① 행사·워크스페이스·② 할 일 |
| 2 | **행사 1건 워크스페이스(7단계)** — 기획안·예산안·승인요청·영수증·결산안·결과보고서·공지, 표준 파일명·폴더, 남은 예산 1줄, ±15% 경고 | ① 행사 |
| 3 | **영수증 등록** — `MM-DD-NN` 자동 재채번, 할인/수수료 분리, 감사 금지 규정 1줄 배지, A4 부착 양식 인쇄/PDF | 워크스페이스 ④ |
| 4 | **K-YOULIFE 1클릭 복사** — 전자장부 행·발신문서 4종·사업계획서·승인 요청·공지(3줄+전체) + 작성 가능 시간 칩 | 워크스페이스 각 단계 |
| 5 | **전자장부 요약** — 수입·지출·잔액 실시간 합계 + 통장 잔액 일치 체크, 기한 미준수 누적 경고 | ③ 감사 · ④ 설정 |
| 6 | **백업/복원(JSON)** — 내부 원본 vs 공유용 마스킹본, 규칙팩 JSON, 🔒 마스킹 뷰 | ④ 설정 |
| 7 | **PWA** — manifest, 서비스워커 오프라인 캐시(`my-council-app-v1.1.0`), 아이콘, 하단 버전 `v1.1.0` | 전역 |
| 8 | **확인·승인 코멘트** (v1.1.0) — 워크스페이스 하단, 읽기 전용도 의견 작성 가능 | 워크스페이스 |

## 4. 2026 실제 사업 3건 역검증 결과 (자동 검증이 매번 확인)

| 항목 | 기대값 | 앱 결과 |
|---|---|---|
| ① 행사 2026-10-24(토) | 기한 10-20 / 11-03, 기획안 10-19 🟢, 예산안 10-23 🔴 기한 미준수 | 일치 |
| ② 행사 2026-10-31(토) | 기한 10-27 / 11-10, 기획안 10-23 🟢, 예산안 10-28 🔴 기한 미준수 | 일치 |
| ③ 행사 2026-12-14(월) | 기한 12-09 / 12-22, 12-05 승인(12-03 취소 1건 인쇄 제외) | 일치 |
| 차이율 | ① −23.7% 🟡 · ② −1.4% 🟢 · ③ −34.3% 🟡 (경고만, 차단 안 함) | 일치 |
| 사업계획서 700,000 ≠ 예산안 691,000 | 🟡 불일치 검출 | 일치 |
| 영수증 번호 | 10-24-01, 10-30-01, 10-31-01, 10-31-02, 12-14-01 | 일치 |
| 남은 예산 | 1,791,000 − 1,436,500 = 354,500원 (71,000 / 9,500 / 274,000) | 일치 |
| 전자장부 | 수입 3,525,146 / 지출 1,436,500 / 합계 2,088,646 = 통장 해지 2,088,646 | 일치 |
| 기한 미준수 누적 | 2건 → 경고 아님, 4건부터 🔴 | 일치 |

## 5. 로컬 실행 · 검증

```bash
# 로컬 서버 (아무 포트)
cd work/my-council-app && python3 -m http.server 8080
# → http://localhost:8080

# v1.0.0 회귀 전수 검증 (115개 항목)
cd work && ./pw my-council-app/verify_v100.py

# v1.1.0 팀 공유·RBAC 검증 (101개 항목: 3단계 가이드·규칙 복사·잘못된 config·초대 링크·
# 상태 칩·admin/editor/viewer/pending 시뮬레이션·마스킹·코멘트·390/768/1280 넘침·콘솔 오류 0)
cd work && ./pw my-council-app/verify_v110_collab.py
```

검증 산출물 (workspace `tool-results/`):
- `pwa_council_v100_*` (v1.0.0 회귀 스크린샷·PDF·결과 JSON)
- `pwa_council_v110_collab_390_dark.png` — 390px 다크, ④ 설정 팀 공유 카드(3단계 가이드·규칙 복사 버튼)
- `pwa_council_v110_viewer_390_light.png` — 390px 라이트, 읽기 전용(viewer) 워크스페이스(마스킹·읽기 전용 배너)
- `pwa_council_v110_collab_results.json` (항목별 PASS/FAIL)

## 6. 데이터·개인정보

- 로컬 모드: 모든 자료는 브라우저 `localStorage`(`council_app_v1_state`)에만 저장 — 서버·외부 API 없음.
- 팀 공유 모드: `firebaseConfig`(공개용 웹 설정)는 이 기기 `localStorage` 에만 저장하고 저장소에는 넣지 않는다.
  자료는 **사용자 자신의** Firestore/Storage(서울 리전 권장)로만 전송된다.
- 2026 예시 데이터는 비식별 요약(실명·연락처·계좌 없음, 금액·날짜·번호만 실제 값).
- 내보내기 2종: `council_internal_YYYY-MM-DD.json`(내부 원본) / `council_masked_YYYY-MM-DD.json`(공유용 마스킹본).
- 읽기 전용(viewer) 화면은 이름 `○○○` · 연락처 `010-****-5678` · 계좌 `207-****-****-**` 로 기본 마스킹된다
  (설정의 "읽기 전용 자동 마스킹" 옵션으로 끌 수 있음).

## 7. 배포 (GitHub Pages)

- 저장소 `sajo2210-star/my-council-app` — **GitHub Pages 소스는 `gh-pages` 브랜치**.
- 커밋 후 반드시 **`git push origin main` 과 `git push origin main:gh-pages` 를 둘 다** 실행해야 라이브에 반영된다.
- 라이브: <https://sajo2210-star.github.io/my-council-app/>
- 아이폰·태블릿: Safari에서 주소 열기 → 공유 → **홈 화면에 추가** (standalone 설치, 오프라인 동작).
- 실서버 스모크: `work/pw work/verify_council_live_smoke.py` (v1.1.0 기준 29개 항목).

## 8. 실제 Firebase 프로젝트로 팀 공유를 켜는 순서 (우영님용 요약)

1. **프로젝트 만들기** — `console.firebase.google.com` → 프로젝트 추가 → 이름 입력 → 만들기.
2. **Auth·Firestore·Storage 켜기** — 빌드 → Authentication(이메일/비밀번호 사용 설정) → Firestore Database(프로덕션 모드·서울)
   → (사진 올리면) Storage 시작하기.
3. **firebaseConfig 붙여넣기 + 규칙 게시** — ⚙️ 프로젝트 설정 → 내 앱 → `</>` 웹 앱 → firebaseConfig 복사 →
   앱 ④ 설정 → ☁️ 팀 공유에 붙여넣고 [🔌 Firebase 연결] → [📋 Firestore 규칙 복사]를 Firestore 규칙 탭에 붙여넣고 [게시]
   (Storage 규칙도 같은 방법) → 이메일로 계정 만들기 → [⬆ 로컬 데이터를 클라우드로 첫 업로드].

자세한 버튼명·문제 해결은 `firebase/SETUP_GUIDE_KO.md` 참고.

## 9. 범위 밖(다음 로드맵)

학생회비 입금내역 CSV 대조, 영수증 OCR 자동 입력(BYO 키), 회의 전사 → 회의록·할 일 자동 추출, 감사 제출철 자동 패키징(병합 PDF),
연말 인수인계 스냅샷, 암호 잠금(vaultLock), 실시간 공동 편집(문서 필드 단위 머지).
