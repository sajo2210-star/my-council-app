/* =====================================================================
   학생회 자동화 v1.4.0 — 정적 PWA (유지비 0원 · 로컬 저장 · 규칙팩 JSON 분리)
   v1.4.0 (4탭 화면 다이어트 — 초등학생도 한눈에):
           · 행사: 7단계 → 딱 3단계 ① 계획·예산(기획안+예산안) ② 영수증 ③ 결산(자동 합계·결산안·결과보고서·엑셀/A4 인쇄).
             승인요청·공지 단계는 화면에서 빼고 기존 저장 데이터는 그대로 보존.
           · 할 일: ① 다가오는 마감 ② 내 할 일 추가 두 칸만. 규칙 코드(R-01 등) 숨김 · K-YOULIFE 입력 대기는 쉬운 한글 요약.
           · 감사: ① 입출금·잔액 한눈에(총수입·총지출·남은 잔액) ② 영수증 빠진 것만 체크 ③ 엑셀/인쇄 3버튼 + 전자장부는 접힌 한 줄.
           · 설정: 기본 카드 4장(📨 초대장 만들기 · 👥 팀원 관리 · 🛡️ 백업·복원(+예비 주소) · 🔄 최신 버전 새로고침)
             + ⚙️ 고급 설정(숨김) 접힘 안에 팀 공유·규칙팩·공휴일·조직도·AI 키·구 백업·표시·회비/예산·감사 일정 도구.
           · 데이터 스키마·localStorage 100% 호환 · 오프라인 우선 sw.js(v1.4.0) · Firebase 팀 공유/6자리 승인번호/팀원 관리 그대로.
   v1.3.4 (오프라인 우선 · 1클릭 전체 백업/복원 · 예비 주소):
           · sw.js 를 Cache-First(Stale-While-Revalidate) 로 — 주 서버가 404·5xx·오프라인·정지여도 이미 설치한 사용자는
             캐시로 앱을 100% 그대로 열고 조회·작업한다. 캐시 교체는 res.ok && res.status===200 (HTML 은 text/html) 일 때만.
           · 🔄 새로고침(forceUpdateApp) 안전 가드: 서버에 200 OK(진짜 HTML)가 확인될 때만 캐시 교체 · 오프라인·404·5xx 면
             캐시를 지우지 않고 그대로 둔 채 친절 토스트만 → 앱이 빈 화면이 되지 않는다.
           · 주 서버 장애·오프라인 시 헤더 아래 조용한 배너 '📡 오프라인 모드로 계속 쓸 수 있어요' (+ 등록한 예비 주소가 있으면
             [예비 주소로 열기 ↗] 버튼). 서버 상태는 페이지 프로브(index.html?_health=) + SW 의 SERVER_STATUS 메시지로 확인.
           · ④ 설정 상단 [🛡️ 전체 백업·복원] 카드 — [💾 전체 백업 (JSON)] / [📂 백업 불러오기] 1클릭
             (장부·행사·회비·할일·규칙팩·예비 주소 등 로컬 데이터 100% · firebaseConfig 는 체크해야 포함 · Gemini 키는 어느 쪽에도 미포함).
           · 예비 주소(Fallback URL) 선택 입력·저장 칸(https:// 검증 · 기본 빈 칸).
   v1.3.3 (1줄 짧은 초대 링크): 카톡 초대장의 긴 링크(?join=&code=#cfg=…)를 1줄 단축 링크(https://is.gd/xxxxxx)로
           · 무료 단축 서비스 실측(2026-12-30): is.gd JSON API(create.php?format=json&url=…) = Access-Control-Allow-Origin: * + JSON shorturl
             → GitHub Pages 정적 앱의 브라우저 fetch 로 동작 확인 · 301 Location 이 원래 링크의 #cfg= 해시까지 그대로 보존
             (format=simple 은 CORS 헤더 없음 · tinyurl 은 ACAO=https://tinyurl.com 만 허용 → 미사용)
           · 카톡 초대장 문구 초슬림: '[팀] 초대장 / 직위 / 승인번호 / 링크: https://is.gd/… / (링크 누르고 이름+번호만 입력하면 끝!)'
           · 실패·오프라인(6초 타임아웃) 시 기존 긴 링크(#cfg=)로 자동 폴백 + 카드 아래 작은 안내 1줄
           · 한 번 만든 단축 링크는 invites/{pin}.shortUrl · c.shortLinks 캐시 · ui.lastPinInvite 에 저장해 다시 호출하지 않고 재사용
             (firestore.rules inviteValid() 는 추가 필드 허용 — 규칙 변경 없음)
   v1.3.2 (버그 수정): 읽기 전용(viewer)으로 승인번호 입장한 팀원(예: 회장비서)의 헤더 동기화 칩이
           🟢 실시간 동기화 중 대신 🔴 권한 오류로 표시되던 문제.
           원인: Firestore 규칙상 members/{uid} 는 본인·회장(isAdmin)·감사(canAudit)만 읽을 수 있는데
           subscribeData() 가 모든 역할에 members 전체 목록을 구독해 permission-denied 가 났고,
           onErr → handleCollabError 가 전체 상태를 error 로 덮었다.
           · 이제 members 목록 구독은 canAdmin() || canAuditRole() 일 때만 시작 (일반 열람은 본인 문서만 구독)
           · members 목록에서만 permission-denied 가 나면 전체 상태(🟢)를 🔴 권한 오류로 덮지 않는다
             (다른 컬렉션의 실제 권한 오류는 기존대로 표시) · 역할이 바뀌면(viewer↔admin/delegate) 자동 재구독/해제
   v1.3.1 (핫픽스): 새로고침·재방문 뒤에도 저장된 로그인 세션(이메일·Google·승인번호)을 자동 복원 —
           v1.3.0 은 이메일로 로그인한 회장(c.uid 저장됨·authMode '')이 다시 열면 자동 재연결을 건너뛰어
           Firebase 가 열리지 않았고, [📨 초대장 만들기] 카드가 폼 대신 '먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면…'
           안내로 되돌아갔다 (✅ 회장 (관리자) 카드와 동시에 뜨는 모순). 이제 init 에서 configured·config·!sim 이면
           로그인 방식과 무관하게 startCollabAutoConnect 로 세션을 복원하고, auth 복원 즉시 다시 렌더한다.
           · [⚙️ 회장님 로그인 · 연결 열기] 버튼은 #foldAdvanced·#foldCollab 을 모두 펼치고
             ☁️ 팀 공유 로그인·연결 섹션으로 scrollIntoView + 포커스 (v1.3.0 은 맨 위로 scrollTo(0,0) 해서 안 열린 것처럼 보였다)
           · 세션 복원 중에는 초대장 카드에 '🔄 회장님 로그인 세션을 이어서 여는 중' 안내, 실패·로그아웃 상태에서만 로그인 안내
   v1.3.0: 초간단 승인번호 입장 — 받는 분은 [내 이름 + 승인번호 6자리]만 입력 → Firebase 익명 로그인(signInAnonymously)
           뒤 invites/{pin} 확인 → members/{uid} 즉시 생성(joinedVia:'pin') → 승인 대기 없이 바로 그 직위로 업무 시작
           · 회장님은 ④ 설정 맨 위 [📨 초대장 만들기] 한 카드(직위 칩/직접 입력 + 권한 선택 + 6자리 번호 생성·카톡 초대장 복사·취소)
             — 없는 직위 이름을 입력하면 settings.rolePresets 에 자동 추가 + organizations/{orgId}.rolePresets 동기화
           · firebaseConfig·이메일/비밀번호/Google 로그인·규칙 복사·팀원 관리·직위 관리·역할 미리보기는
             [⚙️ 고급 설정 (회장님·개발자용)] <details> 기본 접힘 안으로 정리 (기존 기능 100% 유지)
   v1.2.4: 직위 지정 초대 → 자동 부여 (invites/{code} + Firestore 규칙 서버 강제 · admin 초대 불가)
           + 범용 커스텀 직위(역할 프리셋) 수정·추가·삭제 (settings.rolePresets · organizations/{orgId} 동기화)
           + 3단계 Firebase 가이드 기본 접힘(<details>) · 회장 직위 표시 이름 수정 가능(권한·삭제 보호)
   v1.2.3: 1탭 최신 버전 새로고침(🔄 헤더·④ 설정) + 새 버전 자동 감지 배너(visibilitychange · SW updatefound)
           + 하단 탭바 시인성·터치 영역 확대(15px · 56px 이상 · 활성 탭 필+하단 바) + 카피라이트 푸터
           ※ 새로고침은 my-council-app-* 캐시만 삭제 · localStorage(행사·장부·firebaseConfig·테마)는 절대 건드리지 않음 · 오프라인은 캐시 유지
   v1.2.2: 다크모드 자동완성(-webkit-autofill) 글자 가독성 수정 + 이메일·비밀번호 입력칸 테마 스타일 + 모바일 초대 링크 슬림 정리
   v1.2.1: 원클릭 자동 연결 초대 링크 — ?join=<orgId>&code=<inviteCode>#cfg=<base64url(JSON)>
           (현재 기기의 firebaseConfig 를 URL 해시 #cfg= 로만 전달 · 서버/Referrer 로그에 남지 않음
            · 저장소 소스에는 어떤 키·프로젝트 ID 도 하드코딩하지 않음 · 100% 범용 BYO)
   v1.2.0: A4 영수증 부착 양식 6줄 + 보조 증빙 2장 나란히(캡션) · 학번별 회비 규칙
           (duesByCohort) · 전자장부 Excel(CSV) 원본/마스킹 · 통장 CSV 자동 대조
   v1.1.0: Firebase(Spark 무료 · Firestore + Auth) 기반 범용 BYO 역할별 실시간 팀 공유
           (admin/editor/viewer + 승인 대기, 보안 규칙 내장, 로컬 전용 모드 100% 유지)
   정본 근거: 작업공간 work/student_council_ocr/student_council_automation_blueprint.md
              work/student_council_ocr/student_council_rules_and_forms.md
   ===================================================================== */
(function () {
'use strict';

const APP_VERSION = 'v1.4.0';
const APP_CACHE_PREFIX = 'my-council-app-';
const STORAGE_KEY = 'council_app_v1_state';
const APP_BASE_URL = 'https://sajo2210-star.github.io/my-council-app/';
const FIREBASE_SDK_VERSION = '11.6.0';
const PHOTO_MAX_SIDE = 1280;
const PHOTO_QUALITY = 0.75;
const COLLAB_RULES = {
  firestore: `rules_version = '2';

// 학생회 자동화 v1.3.0 — Firestore 보안 규칙 (5개 역할 RBAC 프리셋 + 승인번호 6자리 초대 invites)
// ④ 설정 → ⚙️ 고급 설정 (회장님·개발자용) → ☁️ 팀 공유 (Firebase · 실시간 · BYO) → "Firestore 규칙 복사" 버튼으로 복사해
// Firebase 콘솔 → Firestore Database → 규칙 탭에 붙여넣고 [게시]하세요.
//
// 확정 5개 역할 (회장이 팀원 역할 관리에서 언제든지 변경 · v1.2.4 부터 이름·권한을 커스텀 직위로 수정·추가·삭제):
//   president        회장      — 모든 권한 (편집·삭제·규칙팩·팀원 역할 변경·백업·감사·의견)
//   treasurer        총무부장  — 수입·지출 입력·출력·수정, 영수증 업로드, 할 일 완료, 의견 (삭제·규칙팩·역할 변경 불가)
//   vice_president   부회장    — 열람 + 의견 (수정·삭제 불가)
//   professor        교수님    — 열람 + 의견 (수정·삭제 불가, 앱에서 민감정보 자동 마스킹)
//   delegate         대의원    — 열람 + 의견 + 감사 판정 (장부·행사·영수증 수정·삭제 불가)
//   pending          승인 대기 — 아무 자료도 읽지 못함
// 하위 호환 별칭: admin→president, editor→treasurer, viewer→professor
//
// v1.3.0 승인번호 6자리 초대 (organizations/{orgId}/invites/{code}):
//   { code, role: 'editor'|'viewer'|'pending', roleLabel, presetKey, canAudit, maskSensitive, createdBy, createdAt, active }
//   · code 형식: 숫자 6자리(^[0-9]{6}$) 또는 기존 영문/숫자 코드(^[A-Z0-9]{4,12}$) 모두 허용
//   · role 은 '권한 등급'만 저장한다 — admin(회장) 직위는 초대 문서로 절대 만들 수 없다.
//   · 회장(admin)만 생성·수정·삭제·목록(list) 가능, 로그인 사용자는 단건 get 만 허용(무단 스캔 방지).
//   · 받는 사람은 익명 로그인(signInAnonymously · request.auth != null) 뒤 승인번호로 들어온다. (숫자 6자리 승인번호는 displayName 필수)
//   · members/{uid} create 는 유효한 초대(active == true · role != 'admin')와 displayName · role · presetKey · roleLabel · canAudit · maskSensitive
//     가 정확히 같을 때만 해당 권한 등급으로 즉시 생성 허용 — URL 조작으로 권한 상승 불가 · admin 자동 부여 절대 불가.
//
// 구조
//   organizations/{orgId}                      팀 문서 (createdBy, name, inviteCode, rolePresets)
//   organizations/{orgId}/members/{uid}        { role, roleName, roleLabel, presetKey, canAudit, maskSensitive, email, displayName, joinedVia }
//   organizations/{orgId}/invites/{code}       승인번호·직위 지정 초대 (v1.3.0)
//   organizations/{orgId}/events/{id}          행사
//   organizations/{orgId}/docs/{id}            기획안·예산안·결산안·결과보고서
//   organizations/{orgId}/receipts/{id}        영수증
//   organizations/{orgId}/ledger/{id}          전자장부 행
//   organizations/{orgId}/audits/{id}          감사 일정
//   organizations/{orgId}/org/{id}             조직도·연락처
//   organizations/{orgId}/todos/{id}           수동 할 일
//   organizations/{orgId}/comments/{id}        확인·승인·감사 코멘트 (모든 승인 팀원 작성 가능)
//   organizations/{orgId}/rulepack/current     규칙팩 (회장만 수정)
//   organizations/{orgId}/meta/settings        통장 잔액·할 일 완료 기록·예산 배분
//   organizations/{orgId}/auditLogs/{id}       감사 로그 (수정·삭제 불가)

service cloud.firestore {
  match /databases/{database}/documents {

    function signedIn() {
      return request.auth != null;
    }

    // 내 역할: members/{uid} 문서가 없으면 'none'
    function roleOf(orgId) {
      return !signedIn() ? 'none'
        : !exists(/databases/$(database)/documents/organizations/$(orgId)/members/$(request.auth.uid)) ? 'none'
        : get(/databases/$(database)/documents/organizations/$(orgId)/members/$(request.auth.uid)).data.role;
    }

    // v1.1.0 하위 호환 별칭 매핑 (admin→president, editor→treasurer, viewer→professor)
    function canonRole(r) {
      return r == 'admin' ? 'president' : r == 'editor' ? 'treasurer' : r == 'viewer' ? 'professor' : r;
    }

    // 승인된 5개 역할만 읽기 가능 (pending 은 아무 자료도 읽지 못함)
    function canRead(orgId) {
      return canonRole(roleOf(orgId)) in ['president', 'treasurer', 'vice_president', 'professor', 'delegate']
        || roleOf(orgId) in ['admin', 'editor', 'viewer'];
    }
    // 쓰기(입력·수정): 회장·총무부장만
    function canEdit(orgId) {
      return canonRole(roleOf(orgId)) in ['president', 'treasurer'];
    }
    // 회장만: 삭제·팀원 역할 변경·규칙팩·백업
    function isAdmin(orgId) {
      return canonRole(roleOf(orgId)) == 'president';
    }
    // 감사 판정·지적: 회장·총무부장·대의원 (+ v1.2.4 직위 프리셋의 canAudit 기록)
    function canAudit(orgId) {
      return canonRole(roleOf(orgId)) == 'president' || canonRole(roleOf(orgId)) == 'delegate'
        || roleOf(orgId) == 'treasurer'
        || (roleOf(orgId) in ['editor', 'viewer']
            && exists(/databases/$(database)/documents/organizations/$(orgId)/members/$(request.auth.uid))
            && get(/databases/$(database)/documents/organizations/$(orgId)/members/$(request.auth.uid)).data.get('canAudit', false) == true);
    }

    match /organizations/{orgId} {
      // 로그인하면 팀 이름·존재 여부만 읽어 합류 화면에 쓸 수 있음
      allow read: if signedIn();
      // 팀 개설: 처음 만든 사람(createdBy) = 로그인한 본인
      allow create: if signedIn() && request.resource.data.createdBy == request.auth.uid;
      allow update: if isAdmin(orgId) && request.resource.data.createdBy == resource.data.createdBy;
      allow delete: if false;

      // ── v1.3.0 승인번호·직위 지정 초대 (organizations/{orgId}/invites/{code}) ──
      //   · 단건 get: 로그인 사용자(초대받은 사람이 승인번호로 자기 초대를 확인)
      //   · 목록 list · 생성 · 수정 · 삭제: 회장(admin)만 (무단 스캔 방지)
      //   · code: 숫자 6자리(^[0-9]{6}$) 또는 기존 영문/숫자 코드(^[A-Z0-9]{4,12}$)
      //   · role 은 권한 등급 editor|viewer|pending 만 — admin(회장) 직위는 초대 불가
      match /invites/{code} {
        function inviteValid() {
          return (request.resource.data.code.matches('^[0-9]{6}$')
              || request.resource.data.code.matches('^[A-Z0-9]{4,12}$'))
            && request.resource.data.code == code
            && request.resource.data.role in ['editor', 'viewer', 'pending']
            && request.resource.data.role != 'admin'
            && request.resource.data.presetKey != 'admin'
            && request.resource.data.presetKey != 'president'
            && request.resource.data.roleLabel is string
            && request.resource.data.roleLabel.size() > 0
            && request.resource.data.roleLabel.size() <= 30
            && request.resource.data.active is bool;
        }
        allow get: if signedIn();
        allow list: if isAdmin(orgId);
        allow create: if isAdmin(orgId)
          && request.resource.data.code == code
          && request.resource.data.active == true
          && inviteValid();
        allow update: if isAdmin(orgId) && inviteValid();
        allow delete: if isAdmin(orgId);
      }

      // ── 팀원 (uid 별 역할: 5개 역할 + pending, 회장이 언제든지 변경) ──
      match /members/{uid} {
        // v1.3.0: 직위·승인번호 초대(invites/{code})가 유효한지 검사 — 숫자 6자리 또는 영문/숫자 코드 · 존재 · active == true · role != 'admin'
        function validInvite(orgId, code) {
          return (code.matches('^[0-9]{6}$') || code.matches('^[A-Z0-9]{4,12}$'))
            && exists(/databases/$(database)/documents/organizations/$(orgId)/invites/$(code))
            && get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(code)).data.active == true
            && get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(code)).data.role in ['editor', 'viewer', 'pending']
            && get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(code)).data.role != 'admin'
            && get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(code)).data.presetKey != 'admin'
            && get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(code)).data.presetKey != 'president';
        }
        allow read: if signedIn() && (request.auth.uid == uid || isAdmin(orgId) || canAudit(orgId));
        // 본인 문서 생성: ① 팀을 만든 사람은 president(또는 기존 admin)
        //                ② 초대 코드가 맞으면 pending
        //                ③ v1.3.0 유효한 invites/{code}(숫자 6자리 승인번호 포함)의 role·presetKey·roleLabel·canAudit·maskSensitive 와 정확히 같고 displayName 이 있을 때만 즉시 부여
        allow create: if signedIn() && request.auth.uid == uid && (
          ((request.resource.data.role == 'president' || request.resource.data.role == 'admin') &&
            get(/databases/$(database)/documents/organizations/$(orgId)).data.createdBy == request.auth.uid) ||
          (request.resource.data.role == 'pending' &&
            request.resource.data.inviteCode == get(/databases/$(database)/documents/organizations/$(orgId)).data.inviteCode) ||
          (request.resource.data.role in ['editor', 'viewer', 'pending']
            && request.resource.data.role != 'admin'
            && request.resource.data.inviteCode is string
            && (request.resource.data.inviteCode.matches('^[0-9]{6}$')
              || request.resource.data.inviteCode.matches('^[A-Z0-9]{4,12}$'))
            && validInvite(orgId, request.resource.data.inviteCode)
            && request.resource.data.displayName is string
            && request.resource.data.displayName.size() <= 40
            && (!request.resource.data.inviteCode.matches('^[0-9]{6}$') || request.resource.data.displayName.size() > 0)
            && request.resource.data.role == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.role
            && request.resource.data.presetKey == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.presetKey
            && request.resource.data.roleLabel == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.roleLabel
            && request.resource.data.canAudit == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.canAudit
            && request.resource.data.maskSensitive == get(/databases/$(database)/documents/organizations/$(orgId)/invites/$(request.resource.data.inviteCode)).data.maskSensitive)
        );
        // 역할 승인·변경·삭제는 회장만 (president/treasurer/vice_president/professor/delegate/pending)
        allow update: if isAdmin(orgId);
        allow delete: if isAdmin(orgId) && uid != request.auth.uid;
      }

      // ── 규칙팩: 읽기는 팀원, 수정은 회장만 ─────────────────────
      match /rulepack/{docId} {
        allow read: if canRead(orgId);
        allow write: if isAdmin(orgId);
      }

      // ── 공용 설정 (통장 잔액·할 일 완료 기록·예산 배분) ─────────
      match /meta/{docId} {
        allow read: if canRead(orgId);
        allow write: if canEdit(orgId);
      }

      // ── 행사·문서·영수증·장부·조직도·할 일 ──────────────────────
      match /events/{id} {
        allow read: if canRead(orgId);
        allow create, update: if canEdit(orgId);
        allow delete: if isAdmin(orgId);
      }
      match /docs/{id} {
        allow read: if canRead(orgId);
        allow create, update: if canEdit(orgId);
        allow delete: if isAdmin(orgId);
      }
      match /receipts/{id} {
        allow read: if canRead(orgId);
        allow create, update: if canEdit(orgId);
        allow delete: if isAdmin(orgId);
      }
      match /ledger/{id} {
        allow read: if canRead(orgId);
        allow create, update: if canEdit(orgId);
        allow delete: if isAdmin(orgId);
      }
      match /audits/{id} {
        allow read: if canRead(orgId);
        allow create: if canEdit(orgId);
        // 감사 판정 입력은 회장·총무부장·대의원
        allow update: if canEdit(orgId) || canAudit(orgId);
        allow delete: if isAdmin(orgId);
      }
      match /org/{id} {
        allow read: if canRead(orgId);
        allow create, update: if canEdit(orgId);
        allow delete: if isAdmin(orgId);
      }
      match /todos/{id} {
        allow read: if canRead(orgId);
        allow create, update: if canEdit(orgId);
        allow delete: if isAdmin(orgId);
      }

      // ── 확인·승인·감사 코멘트: 승인된 팀원(교수님·부회장·대의원 포함) 누구나 본인 이름으로 작성
      match /comments/{id} {
        allow read: if canRead(orgId);
        allow create: if canRead(orgId) && request.resource.data.authorUid == request.auth.uid;
        allow update: if isAdmin(orgId) || (canRead(orgId) && resource.data.authorUid == request.auth.uid);
        allow delete: if isAdmin(orgId);
      }

      // ── 감사 로그: 추가만 가능, 수정·삭제 불가 ───────────────────
      match /auditLogs/{id} {
        allow read: if canRead(orgId);
        allow create: if (canEdit(orgId) || canAudit(orgId)) && request.resource.data.uid == request.auth.uid;
        allow update, delete: if false;
      }
    }

    // 그 밖의 경로는 모두 거부
    match /{document=**} {
      allow read, write: if false;
    }
  }
}
`,
  storage: `rules_version = '2';

// 학생회 자동화 v1.2.0 — Storage 보안 규칙 (영수증 사진 · 5개 역할 RBAC)
// ④ 설정 → 팀 공유(Firebase) → "Storage 규칙 복사" 버튼으로 복사해
// Firebase 콘솔 → Storage → 규칙 탭에 붙여넣고 [게시]하세요.
//
// 경로: organizations/{orgId}/receipts/{receiptId}.jpg
// 사진은 올리기 전에 브라우저에서 긴 변 1280px · JPEG 품질 0.75 로 압축합니다(무료 한도 절약).
// 역할(role)은 Firestore 의 organizations/{orgId}/members/{uid}.role 을 그대로 확인합니다.
// 확정 5개 역할: president(회장) · treasurer(총무부장) · vice_president(부회장) · professor(교수님) · delegate(대의원)
// 하위 호환 별칭: admin→president, editor→treasurer, viewer→professor

service firebase.storage {
  match /b/{bucket}/o {

    function signedIn() {
      return request.auth != null;
    }

    function roleOf(orgId) {
      return !signedIn() ? 'none'
        : !firestore.exists(/databases/(default)/documents/organizations/$(orgId)/members/$(request.auth.uid)) ? 'none'
        : firestore.get(/databases/(default)/documents/organizations/$(orgId)/members/$(request.auth.uid)).data.role;
    }

    // 하위 호환 별칭 매핑 (admin→president, editor→treasurer, viewer→professor)
    function canonRole(r) {
      return r == 'admin' ? 'president' : r == 'editor' ? 'treasurer' : r == 'viewer' ? 'professor' : r;
    }
    // 승인된 5개 역할만 읽기 (교수님은 앱에서 자동 마스킹, 대의원·부회장은 열람)
    function canRead(orgId) {
      return canonRole(roleOf(orgId)) in ['president', 'treasurer', 'vice_president', 'professor', 'delegate'];
    }
    // 회장·총무부장만 영수증 업로드·수정
    function canEdit(orgId) {
      return canonRole(roleOf(orgId)) in ['president', 'treasurer'];
    }

    match /organizations/{orgId}/receipts/{fileName} {
      // 승인된 팀원만 읽기
      allow read: if canRead(orgId);
      // 회장·총무부장만 쓰기 (2MB 이하 이미지만)
      allow write: if canEdit(orgId)
        && request.resource.size < 2 * 1024 * 1024
        && request.resource.contentType.matches('image/.*');
      // 삭제는 회장만 — 하위 호환: allow delete: if roleOf(orgId) == 'admin';
      allow delete: if canonRole(roleOf(orgId)) == 'president';
    }

    // 그 밖의 경로는 모두 거부
    match /{allPaths=**} {
      allow read, write: if false;
    }
  }
}`
};
const ROLE_META = {
  local:          { key: 'local',          label: '로컬 전용(내 기기)',            short: '로컬 전용', badge: 'gray',   desc: '이 기기에만 저장 — Firebase 미연결' },
  /* v1.2.0 확정 5개 역할 프리셋 (회장이 언제든지 변경) — 기존 admin→president, editor→treasurer, viewer→professor 하위 호환 */
  president:      { key: 'president',      canon: 'president',      label: '회장 (관리자)',          short: '회장',       badge: 'blue',   desc: '모든 권한 — 편집·삭제·규칙팩·팀원 역할 변경·백업·감사·의견' },
  admin:          { key: 'admin',          canon: 'president',      label: '회장 (관리자)',          short: '관리자',     badge: 'blue',   desc: '모든 권한 — 편집·삭제·규칙팩·팀원 역할 변경·백업·감사·의견 (기존 admin)' },
  treasurer:      { key: 'treasurer',      canon: 'treasurer',      label: '총무부장 (편집자)',      short: '총무부장',   badge: 'green',  desc: '수입·지출 입력/출력(CSV·A4·복사)/수정 · 영수증 업로드/수정 · 할 일 완료 · 의견 (삭제·규칙팩·권한 변경 불가)' },
  editor:         { key: 'editor',         canon: 'treasurer',      label: '총무부장 (편집자)',      short: '편집자',     badge: 'green',  desc: '수입·지출 입력/출력(CSV·A4·복사)/수정 · 영수증 업로드/수정 · 할 일 완료 · 의견 (기존 editor)' },
  vice_president: { key: 'vice_president', canon: 'vice_president', label: '부회장',                short: '부회장',     badge: 'yellow', desc: '열람 + 의견 남기기 (수정·삭제 불가)' },
  professor:      { key: 'professor',      canon: 'professor',      label: '교수님 (읽기 전용)',    short: '교수님',     badge: 'yellow', desc: '열람 + 의견 · 민감정보 자동 마스킹 기본 켜짐 (수정·삭제 불가)' },
  viewer:         { key: 'viewer',         canon: 'professor',      label: '교수님 (읽기 전용)',    short: '읽기 전용', badge: 'yellow', desc: '열람 + 의견 · 민감정보 자동 마스킹 기본 켜짐 (기존 viewer)' },
  delegate:       { key: 'delegate',       canon: 'delegate',       label: '대의원',                short: '대의원',     badge: 'yellow', desc: '열람 + 수입·지출 의견 + 감사(감사 탭 판정·지적 코멘트) — 장부·행사·영수증 수정·삭제 불가' },
  pending:        { key: 'pending',        canon: 'pending',        label: '승인 대기',            short: '승인 대기', badge: 'red',    desc: '관리자 승인 전에는 자료가 보이지 않습니다' }
};
const DEFAULT_RULEPACK = JSON.parse(document.getElementById('rulepack-default').textContent);

/* ============================ v1.2.4 직위(역할) 프리셋 — 범용 커스텀 직위 ============================
   settings.rolePresets: [{ key, label, permissionRole: 'editor'|'viewer'|'pending', canAudit, maskSensitive, builtin }]
   - 기본 6개(회장·총무부장·부회장·교수님·대의원·승인대기) + 사용자가 이름 수정 · 새 직위 추가 · 삭제
   - 회장(key 'admin')은 관리자 권한 고정 · 삭제 불가 (표시 이름만 수정 가능)
   - 팀 연결 시 organizations/{orgId}.rolePresets 로 동기화, 초대 문서 invites/{code} 는 권한 등급(editor|viewer|pending)만 저장 */
const DEFAULT_ROLE_PRESETS = [
  { key: 'admin',          label: '회장',     permissionRole: 'editor',  canAudit: true,  maskSensitive: false, builtin: true },
  { key: 'editor',         label: '총무부장', permissionRole: 'editor',  canAudit: true,  maskSensitive: false, builtin: true },
  { key: 'vice_president', label: '부회장',   permissionRole: 'viewer',  canAudit: false, maskSensitive: false, builtin: true },
  { key: 'viewer',         label: '교수님',   permissionRole: 'viewer',  canAudit: false, maskSensitive: true,  builtin: true },
  { key: 'delegate',       label: '대의원',   permissionRole: 'viewer',  canAudit: true,  maskSensitive: false, builtin: true },
  { key: 'pending',        label: '승인대기', permissionRole: 'pending', canAudit: false, maskSensitive: false, builtin: true }
];
const INVITE_ROLE_GRADES = ['editor', 'viewer', 'pending'];
const PRESET_ICONS = { admin: '🏛', editor: '💰', vice_president: '🤝', viewer: '🎓', delegate: '🔍', pending: '⏳' };
function defaultPresetByKey(key){ for (let i = 0; i < DEFAULT_ROLE_PRESETS.length; i++) { if (DEFAULT_ROLE_PRESETS[i].key === key) return DEFAULT_ROLE_PRESETS[i]; } return null; }
function normalizeRolePresetItem(p){
  if (!p || typeof p !== 'object') return null;
  const key = String(p.key || '').trim().slice(0, 40);
  const label = String(p.label || '').trim().slice(0, 20);
  if (!key || !label) return null;
  let pr = String(p.permissionRole || p.role || 'viewer');
  if (pr === 'treasurer' || pr === 'editor') pr = 'editor';
  else if (pr === 'pending') pr = 'pending';
  else pr = 'viewer';
  if (key === 'pending') pr = 'pending';
  if (key === 'admin') pr = 'editor';
  const isAdminP = key === 'admin';
  return { key: key, label: label, permissionRole: pr,
    canAudit: isAdminP ? true : (pr === 'pending' ? false : !!p.canAudit),
    maskSensitive: (isAdminP || pr === 'pending') ? false : !!p.maskSensitive,
    builtin: !!p.builtin || !!defaultPresetByKey(key) };
}
function normalizeRolePresets(src){
  const arr = Array.isArray(src) ? src.map(normalizeRolePresetItem).filter(Boolean) : [];
  if (!arr.length) return DEFAULT_ROLE_PRESETS.map(p => Object.assign({}, p));
  const out = arr.slice();
  const ai = out.findIndex(p => p.key === 'admin');
  if (ai < 0) out.unshift(Object.assign({}, DEFAULT_ROLE_PRESETS[0]));
  // 회장(admin) 프리셋은 항상 관리자 권한 고정
  const ax = out.findIndex(p => p.key === 'admin');
  out[ax] = Object.assign(out[ax], { permissionRole: 'editor', canAudit: true, maskSensitive: false, builtin: true });
  return out;
}
function rolePresets(){
  if (!st || !st.settings) return DEFAULT_ROLE_PRESETS.map(p => Object.assign({}, p));
  if (!Array.isArray(st.settings.rolePresets) || !st.settings.rolePresets.length) st.settings.rolePresets = normalizeRolePresets(null);
  return st.settings.rolePresets;
}
function presetByKey(key){ if (!key) return null; const list = rolePresets(); for (let i = 0; i < list.length; i++) { if (list[i].key === key) return list[i]; } return null; }
function presetKeyForRole(r){
  const k = String(r || '');
  if (!k || k === 'local') return '';
  if (presetByKey(k)) return k;
  if (k === 'president') return 'admin';
  if (k === 'treasurer') return 'editor';
  if (k === 'professor') return 'viewer';
  return k;
}
function resolvePreset(role, presetKey){
  const list = rolePresets();
  if (presetKey) { for (let i = 0; i < list.length; i++) { if (list[i].key === presetKey) return list[i]; } }
  const k = presetKeyForRole(role);
  for (let i = 0; i < list.length; i++) { if (list[i].key === k) return list[i]; }
  // 삭제된 직위로 남아 있는 팀원/초대: 같은 키의 기본 프리셋(권한 등급)으로 안전하게 유지
  const d = defaultPresetByKey(k) || defaultPresetByKey(presetKeyForRole(role));
  return d ? Object.assign({}, d, { deletedPreset: true }) : null;
}
function presetIcon(p){ return (p && PRESET_ICONS[p.key]) || '🪪'; }
function presetDesc(p){
  if (!p) return '';
  if (p.key === 'admin') return '모든 권한 — 편집·삭제·규칙팩·직위 관리·팀원 역할 변경·백업·감사·의견';
  if (p.permissionRole === 'pending') return '승인 전에는 자료가 보이지 않습니다';
  let d = p.permissionRole === 'editor' ? '수입·지출 입력/수정·영수증 업로드·할 일 완료 · 의견' : '열람 + 의견';
  if (p.canAudit) d += ' · 감사 판정';
  if (p.maskSensitive) d += ' · 민감정보 자동 마스킹';
  return d;
}
function presetBadge(p){
  if (!p) return 'gray';
  if (p.key === 'admin') return 'blue';
  if (p.permissionRole === 'pending') return 'red';
  if (p.permissionRole === 'editor') return 'green';
  return 'yellow';
}
function adminPreset(){ return presetByKey('admin') || DEFAULT_ROLE_PRESETS[0]; }
function adminLabel(){ const p = adminPreset(); return (p && p.label) || '회장'; }

/* ---------- 대한민국 공휴일(관공서 공휴일 + 대체공휴일) 2025~2027 내장 ---------- */
const KR_HOLIDAYS = [
  // 2025
  {date:'2025-01-01',name:'신정'},
  {date:'2025-01-27',name:'임시공휴일'},{date:'2025-01-28',name:'설날 연휴'},{date:'2025-01-29',name:'설날'},{date:'2025-01-30',name:'설날 연휴'},
  {date:'2025-03-01',name:'삼일절'},{date:'2025-03-03',name:'대체공휴일(삼일절)'},
  {date:'2025-05-05',name:'어린이날·부처님오신날'},{date:'2025-05-06',name:'대체공휴일'},
  {date:'2025-06-03',name:'대통령선거'},{date:'2025-06-06',name:'현충일'},
  {date:'2025-08-15',name:'광복절'},
  {date:'2025-10-03',name:'개천절'},{date:'2025-10-05',name:'추석 연휴'},{date:'2025-10-06',name:'추석'},{date:'2025-10-07',name:'추석 연휴'},{date:'2025-10-08',name:'대체공휴일(추석)'},{date:'2025-10-09',name:'한글날'},
  {date:'2025-12-25',name:'성탄절'},
  // 2026
  {date:'2026-01-01',name:'신정'},
  {date:'2026-02-16',name:'설날 연휴'},{date:'2026-02-17',name:'설날'},{date:'2026-02-18',name:'설날 연휴'},
  {date:'2026-03-01',name:'삼일절'},{date:'2026-03-02',name:'대체공휴일(삼일절)'},
  {date:'2026-05-01',name:'노동절'},{date:'2026-05-05',name:'어린이날'},
  {date:'2026-05-24',name:'부처님오신날'},{date:'2026-05-25',name:'대체공휴일(부처님오신날)'},
  {date:'2026-06-03',name:'전국동시지방선거'},{date:'2026-06-06',name:'현충일'},
  {date:'2026-07-17',name:'제헌절'},
  {date:'2026-08-15',name:'광복절'},{date:'2026-08-17',name:'대체공휴일(광복절)'},
  {date:'2026-09-24',name:'추석 연휴'},{date:'2026-09-25',name:'추석'},{date:'2026-09-26',name:'추석 연휴'},
  {date:'2026-10-03',name:'개천절'},{date:'2026-10-05',name:'대체공휴일(개천절)'},{date:'2026-10-09',name:'한글날'},
  {date:'2026-12-25',name:'성탄절'},
  // 2027
  {date:'2027-01-01',name:'신정'},
  {date:'2027-02-06',name:'설날 연휴'},{date:'2027-02-07',name:'설날'},{date:'2027-02-08',name:'설날 연휴'},{date:'2027-02-09',name:'대체공휴일(설날)'},
  {date:'2027-03-01',name:'삼일절'},{date:'2027-05-01',name:'노동절'},{date:'2027-05-03',name:'대체공휴일(노동절)'},{date:'2027-05-05',name:'어린이날'},{date:'2027-05-13',name:'부처님오신날'},
  {date:'2027-06-06',name:'현충일'},{date:'2027-07-17',name:'제헌절'},{date:'2027-07-19',name:'대체공휴일(제헌절)'},
  {date:'2027-08-15',name:'광복절'},{date:'2027-08-16',name:'대체공휴일(광복절)'},
  {date:'2027-09-14',name:'추석 연휴'},{date:'2027-09-15',name:'추석'},{date:'2027-09-16',name:'추석 연휴'},
  {date:'2027-10-03',name:'개천절'},{date:'2027-10-04',name:'대체공휴일(개천절)'},{date:'2027-10-09',name:'한글날'},{date:'2027-10-11',name:'대체공휴일(한글날)'},
  {date:'2027-12-25',name:'성탄절'},{date:'2027-12-27',name:'대체공휴일(성탄절)'}
];

/* ============================ 공통 유틸 ============================ */
function pad2(n){ return String(n).padStart(2,'0'); }
function deepClone(o){ return o === undefined ? o : JSON.parse(JSON.stringify(o)); }
function deepMerge(base, over){
  if (Array.isArray(over)) return deepClone(over);
  if (over && typeof over === 'object') {
    const out = (base && typeof base === 'object' && !Array.isArray(base)) ? deepClone(base) : {};
    Object.keys(over).forEach(k => { out[k] = deepMerge(out[k], over[k]); });
    return out;
  }
  return over === undefined ? base : over;
}
function esc(s){
  return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function uid(st, p){ return p + '_' + (st.seq++).toString(36) + Math.random().toString(36).slice(2, 6); }
function fmtNum(n){ const v = Math.round(Number(n) || 0); return v.toLocaleString('ko-KR'); }
function num(v){ const n = Number(String(v == null ? '' : v).replace(/[^0-9.\-]/g, '')); return isNaN(n) ? 0 : n; }
function round1(n){ return (n < 0 ? -1 : 1) * Math.round(Math.abs(n) * 10) / 10; }

/* 날짜: 'YYYY-MM-DD' 문자열, UTC 자정 기준 순수 날짜 연산 */
function parseDate(s){ const p = String(s || '').split('-').map(Number); return Date.UTC(p[0], (p[1] || 1) - 1, p[2] || 1); }
function toStr(ms){ const d = new Date(ms); return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()); }
function addDays(s, n){ return toStr(parseDate(s) + n * 86400000); }
function dow(s){ return new Date(parseDate(s)).getUTCDay(); }
const DOW_KR = ['일','월','화','수','목','금','토'];
function fmtFull(s){ if (!s) return ''; const p = s.split('-'); return Number(p[1]) + '월 ' + Number(p[2]) + '일(' + DOW_KR[dow(s)] + ')'; }
function fmtMD(s){ if (!s) return ''; return Number(s.slice(5, 7)) + '/' + Number(s.slice(8, 10)); }
function fmtDot(s){ if (!s) return ''; return s.slice(0, 4) + '.' + Number(s.slice(5, 7)) + '.' + Number(s.slice(8, 10)); }
function todayStr(){ const d = new Date(); return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()); }
function nowHM(){ const d = new Date(); return pad2(d.getHours()) + ':' + pad2(d.getMinutes()); }

/* ============================ 규칙·기한 계산 ============================ */
function holidayMap(rp){
  const m = new Map();
  KR_HOLIDAYS.forEach(h => m.set(h.date, h.name));
  (((rp || {}).holidays || {}).manual || []).forEach(h => { if (h && h.date) m.set(h.date, h.name || '수동 휴일'); });
  return m;
}
function isBiz(dateStr, hm){ const w = dow(dateStr); return w !== 0 && w !== 6 && !hm.has(dateStr); }

/* "당일 포함 N번째 영업일" — before(역산): 기산일이 주말·공휴일이면 그 직전 영업일이 1일째
                              after(순산): 기산일이 주말·공휴일이면 그 다음 영업일이 1일째 */
function calcDeadlineDate(anchor, rule, hm){
  if (!anchor) return '';
  const dir = rule.direction === 'before' ? -1 : 1;
  let cur = anchor;
  if (!isBiz(cur, hm)) { do { cur = addDays(cur, dir); } while (!isBiz(cur, hm)); }
  let left = Math.max(1, Number(rule.count) || 1) - 1;
  while (left > 0) { cur = addDays(cur, dir); if (isBiz(cur, hm)) left--; }
  return cur;
}
function businessDaysUntil(deadline, hm){
  const today = todayStr();
  if (!deadline) return null;
  if (today > deadline) return -1;
  if (today === deadline) return 0;
  let cur = today, n = 0;
  while (cur < deadline) { cur = addDays(cur, 1); if (isBiz(cur, hm)) n++; }
  return n;
}
function ddayLabel(deadline, hm){
  const n = businessDaysUntil(deadline, hm);
  if (n === null) return '';
  if (n < 0) return '기한 지남';
  if (n === 0) return 'D-DAY';
  return 'D-' + n;
}

/* ============================ 상태 ============================ */
function guessDevice(){
  const ua = navigator.userAgent || '';
  if (/iPhone/i.test(ua)) return '아이폰';
  if (/iPad/i.test(ua)) return '아이패드';
  if (/Android/i.test(ua)) return '안드로이드';
  return 'PC';
}
function freshCollab(){
  return {
    configured: false, config: null, orgId: '', orgName: '', inviteCode: '',
    role: '', roleName: '', roleLabel: '', presetKey: '', canAudit: false, maskSensitive: false, sim: '', enteredInvite: '',
    invitePresetKey: '', inviteRoleLabel: '', invites: [], autoAssignedRole: '',
    autoMask: true,
    status: 'local', statusMsg: '',
    uid: '', email: '', displayName: '',
    authMode: '', pinJoinError: '', pinDraftName: '', pinDraftCode: '',
    members: [], auditLogs: [],
    cloudEmpty: false, migratedAt: '', lastSyncAt: '', joinFromLink: '',
    shortLinks: {} // v1.3.3: 승인번호(pin)별 1줄 단축 링크 캐시 (https://is.gd/… · 다시 호출하지 않고 재사용)
  };
}
function freshState(rulepack){
  return {
    version: 1, onboarded: false, seq: 1,
    rulepack: deepClone(rulepack || DEFAULT_RULEPACK),
    settings: { deviceName: guessDevice(), dark: true, maskView: false, bankBalance: null, lastSavedAt: '', fallbackUrl: '', rolePresets: normalizeRolePresets(null), budgetPlan: { carryover: 0, headcounts: {}, allocations: {} }, collab: freshCollab() },
    org: [], events: [], docs: [], receipts: [], ledger: [], tasks: [], taskDone: {}, audits: [], notices: [], comments: []
  };
}
function normalizeState(s){
  const base = freshState();
  const out = Object.assign(base, s || {});
  out.rulepack = deepMerge(deepClone(DEFAULT_RULEPACK), (s && s.rulepack) || {});
  out.settings = Object.assign(base.settings, (s && s.settings) || {});
  out.settings.rolePresets = normalizeRolePresets(out.settings.rolePresets);
  if (typeof out.settings.fallbackUrl !== 'string') out.settings.fallbackUrl = '';
  if (typeof out.settings.dark !== 'boolean') out.settings.dark = true; // v1.2.1: 기본 테마 = 다크 (직접 라이트를 고른 경우만 light 유지)
  out.settings.collab = Object.assign(freshCollab(), (s && s.settings && s.settings.collab) || {});
  if (!Array.isArray(out.settings.collab.invites)) out.settings.collab.invites = [];
  if (!out.settings.collab.shortLinks || typeof out.settings.collab.shortLinks !== 'object' || Array.isArray(out.settings.collab.shortLinks)) out.settings.collab.shortLinks = {};
  const bp = (out.settings.budgetPlan && typeof out.settings.budgetPlan === 'object') ? out.settings.budgetPlan : {};
  out.settings.budgetPlan = { carryover: (bp.carryover === undefined || bp.carryover === null ? 0 : bp.carryover), headcounts: (bp.headcounts && typeof bp.headcounts === 'object' ? bp.headcounts : {}), allocations: (bp.allocations && typeof bp.allocations === 'object' ? bp.allocations : {}) };
  ['org','events','docs','receipts','ledger','tasks','audits','notices','comments'].forEach(k => { if (!Array.isArray(out[k])) out[k] = []; });
  if (!out.taskDone || typeof out.taskDone !== 'object') out.taskDone = {};
  if (!out.seq) out.seq = 100;
  return out;
}
let st = null;
const ui = { tab: 'events', eventId: null, openSteps: new Set(), openFolds: new Set(), editingReceipt: null, modal: null, printReceipt: null, importMode: 'restore', pendingPhoto: null, photoSlot: 1, bankRecon: null, bankReconFile: '', aiKeywords: {}, aiPlanPending: '' };

function loadState(){
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) { st = normalizeState(JSON.parse(raw)); return; }
  } catch (e) { console.warn('저장본 읽기 실패', e); }
  st = freshState();
}
function save(opts){
  st.settings.lastSavedAt = todayStr() + ' ' + nowHM();
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(st)); }
  catch (e) { toast('저장 공간 부족 — 사진을 줄이거나 백업 후 정리하세요'); }
  updateHeader();
  if (!(opts && opts.remote)) collabOnSave();
}
function updateHeader(){
  if (!st) return;
  const sum = summarize();
  const el = id => document.getElementById(id);
  if (el('topRuleName')) el('topRuleName').textContent = st.rulepack.org.department + ' · ' + st.rulepack.org.council;
  if (el('topRemain')) el('topRemain').textContent = '남은 예산 ' + fmtNum(sum.remainingAll) + '원';
  if (el('topSaved')) el('topSaved').textContent = st.settings.lastSavedAt ? ('저장 ' + st.settings.lastSavedAt.slice(5)) : '아직 저장 전';
  if (el('topMask')) el('topMask').classList.toggle('hidden', !effectiveMask());
  const sc = el('topSync');
  if (sc) { const chip = syncChip(); sc.textContent = chip.text; sc.className = 'chip sync sync-' + chip.state; sc.setAttribute('data-sync-state', chip.state); sc.title = '팀 공유 상태 — 눌러서 설정 열기 (' + (collabState().statusMsg || chip.text) + ')'; }
  if (el('btnTheme')) {
    const dk = !!st.settings.dark;
    const tb = el('btnTheme');
    tb.textContent = dk ? '☀️ 라이트' : '🌙 다크';
    const lbl = dk ? '라이트 모드로 전환 (현재: 다크)' : '다크 모드로 전환 (현재: 라이트)';
    tb.setAttribute('aria-label', lbl); tb.title = lbl;
    tb.setAttribute('aria-pressed', dk ? 'true' : 'false');
  }
  document.documentElement.setAttribute('data-theme', st.settings.dark ? 'dark' : 'light');
}

/* ============================ 계산 엔진 ============================ */
function linesTotal(lines){
  return (lines || []).reduce((s, l) => {
    const amt = (Number(l.unit) || 0) * (Number(l.qty) || 0);
    return s + (l.reason === '할인' ? -amt : amt);
  }, 0);
}
function groupTotal(g){ return linesTotal(g.lines); }
function groupsTotal(groups){ return (groups || []).reduce((s, g) => s + groupTotal(g), 0); }

function eventById(id){ return st.events.find(e => e.id === id); }
function docById(id){ return st.docs.find(d => d.id === id); }
function receiptById(id){ return st.receipts.find(r => r.id === id); }

function docGroup(kind){ return (kind === '기획안' || kind === '예산안') ? 'pre' : 'post'; }

/* 행사별 유효 문서(취소 제외, 같은 종류 중 가장 늦게 제출된 것) */
function effectiveDocs(eventId){
  const map = {};
  st.docs.filter(d => d.eventId === eventId && d.status !== '취소').forEach(d => {
    const cur = map[d.kind];
    if (!cur || String(d.submittedAt || '') > String(cur.submittedAt || '')) map[d.kind] = d;
  });
  return map;
}
function docDeadline(ev, kind){
  const rp = st.rulepack, hm = holidayMap(rp);
  if (docGroup(kind) === 'pre') return calcDeadlineDate(ev.startDate, rp.deadlines.plan_budget, hm);
  return calcDeadlineDate(ev.endDate, rp.deadlines.settlement_report, hm);
}
/* 문서 판정 — 규정(R-01·R-02·R-36) 기준 */
function evalDoc(ev, doc){
  const rp = st.rulepack, hm = holidayMap(rp);
  if (!doc) return null;
  if (doc.status === '취소') return { deadline: null, status: '취소', tone: 'gray', late: false, printable: false, label: '취소 · 인쇄·제출 제외 [R-36]' };
  const deadline = docDeadline(ev, doc.kind);
  const submitted = doc.submittedAt || '';
  const late = !!submitted && submitted > deadline;
  let status, tone, label;
  if (!submitted && doc.status !== '미제출') { status = '승인전'; tone = 'blue'; label = '승인전'; }
  else if (late) { status = '기한미준수'; tone = 'red'; label = '기한 미준수 · 기한 ' + fmtMD(deadline); }
  else if (doc.status === '승인') { status = '승인'; tone = 'green'; label = '승인'; }
  else { status = '미제출'; tone = 'yellow'; label = '미제출'; }
  const printable = rp.documents.statuses.printable.indexOf(status) >= 0;
  return { deadline, submittedAt: submitted, late, status, tone, printable, label };
}
function docAmount(doc){
  if (!doc || !doc.payload) return 0;
  if (doc.kind === '예산안' || doc.kind === '결산안') return groupsTotal(doc.payload.expenseItems || []);
  return 0;
}
function incomeAmount(doc){ return doc && doc.payload ? groupsTotal(doc.payload.incomeItems || []) : 0; }

/* 행사별 요약 */
function summarizeEvent(ev){
  const rp = st.rulepack, hm = holidayMap(rp);
  const eff = effectiveDocs(ev.id);
  const docsEval = {};
  ['기획안', '예산안', '결산안', '결과보고서'].forEach(k => { if (eff[k]) docsEval[k] = evalDoc(ev, eff[k]); });
  const receipts = st.receipts.filter(r => r.eventId === ev.id);
  const receiptsSum = receipts.reduce((s, r) => s + (Number(r.amount) || 0), 0);
  const budgetDocTotal = eff['예산안'] ? docAmount(eff['예산안']) : null;
  const budgetTotal = budgetDocTotal !== null ? budgetDocTotal : (Number(ev.budgetPlanned) || 0);
  const closingDocTotal = eff['결산안'] ? docAmount(eff['결산안']) : null;
  const closingTotal = closingDocTotal !== null ? closingDocTotal : receiptsSum;
  const variancePct = budgetTotal > 0 ? round1((closingTotal - budgetTotal) / budgetTotal * 100) : 0;
  const varianceWarn = budgetTotal > 0 && Math.abs(variancePct) > Number(rp.budget.varianceWarnPct);
  const remaining = budgetTotal - receiptsSum;
  const planMismatch = (ev.budgetPlanned !== null && ev.budgetPlanned !== undefined && ev.budgetPlanned !== '' && budgetDocTotal !== null && Number(ev.budgetPlanned) !== budgetDocTotal);
  return {
    id: ev.id, name: ev.name,
    planDeadline: calcDeadlineDate(ev.startDate, rp.deadlines.plan_budget, hm),
    settlementDeadline: calcDeadlineDate(ev.endDate, rp.deadlines.settlement_report, hm),
    planUpdateDeadline: calcDeadlineDate(ev.endDate, rp.deadlines.plan_update, hm),
    docs: docsEval,
    budgetTotal, closingTotal, variancePct, varianceWarn,
    receiptsSum, remaining, planMismatch,
    receiptNos: receipts.map(r => r.receiptNo),
    receiptIds: receipts.map(r => r.id),
    specialNotes: receipts.filter(r => r.specialNote).map(r => ({receiptNo: r.receiptNo, note: r.specialNote, id: r.id}))
  };
}
function ledgerTotals(){
  const income = st.ledger.filter(l => l.type === '수입').reduce((s, l) => s + (Number(l.amount) || 0), 0);
  const expense = st.ledger.filter(l => l.type === '지출').reduce((s, l) => s + (Number(l.amount) || 0), 0);
  const balance = income - expense;
  const bank = (st.settings.bankBalance === null || st.settings.bankBalance === undefined || st.settings.bankBalance === '') ? null : Number(st.settings.bankBalance);
  return { income, expense, balance, bankBalance: bank, bankMatch: bank === null ? null : bank === balance, rows: st.ledger.length };
}

/* ============================ v1.2.0 학번별 회비 ============================ */
function duesMap(){
  const m = st && st.rulepack ? st.rulepack.duesByCohort : null;
  return (m && typeof m === 'object' && !Array.isArray(m)) ? m : {};
}
function duesCohortOf(row){
  if (!row) return '';
  if (row.cohort) return String(row.cohort);
  const txt = String(row.specialNote || '') + ' ' + String(row.bankNote || '');
  const m = txt.match(/(\d{2})\s*학번/);
  return m ? m[1] + '학번' : '';
}
function duesExpected(cohort, headcount){
  const amt = Number(duesMap()[cohort]);
  if (!cohort || !isFinite(amt) || amt <= 0) return null;
  const hc = Math.max(1, Number(headcount) || 1);
  return amt * hc;
}
function isDuesRow(l){ return !!(l && l.type === '수입' && (l.category === '학생회비' || /회비/.test(l.category || '') || l.cohort)); }
function duesMismatch(row){
  if (!row || row.type !== '수입') return null;
  const cohort = duesCohortOf(row);
  if (!cohort) return null;
  const hc = Math.max(1, Number(row.headcount) || 1);
  const exp = duesExpected(cohort, hc);
  if (exp === null) return null;
  const actual = Number(row.amount) || 0;
  if (actual === exp) return null;
  return { cohort, headcount: hc, expected: exp, actual, diff: actual - exp };
}
function duesStatus(){
  const map = duesMap();
  const groups = {};
  const addGroup = k => { if (!groups[k]) groups[k] = { cohort: k, amount: (map[k] !== undefined && map[k] !== null) ? Number(map[k]) : null, count: 0, sum: 0, late: 0, mismatch: 0 }; return groups[k]; };
  Object.keys(map).forEach(addGroup);
  let totalCount = 0, totalSum = 0, lateCount = 0, mismatchCount = 0;
  st.ledger.filter(isDuesRow).forEach(l => {
    const c = duesCohortOf(l) || '학번 미지정';
    const g = addGroup(c);
    const amt = Number(l.amount) || 0;
    g.count++; g.sum += amt; totalCount++; totalSum += amt;
    if (l.lateFlag) { g.late++; lateCount++; }
    if (duesMismatch(l)) { g.mismatch++; mismatchCount++; }
  });
  const order = Object.keys(map).concat(Object.keys(groups).filter(k => !(k in map)));
  return { groups: order.map(k => groups[k]), totalCount, totalSum, lateCount, mismatchCount, duesByCohort: map };
}
function ledgerSorted(){
  return st.ledger.slice().sort((a, b) => ((Number(a.seq) || 0) - (Number(b.seq) || 0)) || String(a.date || '').localeCompare(String(b.date || '')));
}

/* ============================ v1.2.0 K-YOULIFE 입력 마감 신호등 ============================ */
function kYoulifeDeadline(dateStr){
  if (!dateStr) return '';
  const rp = st.rulepack, hm = holidayMap(rp);
  return calcDeadlineDate(dateStr, rp.deadlines.ledger_entry, hm);
}
function isKYoulifeDoneReceipt(r){ return !!(r && (r.kYoulifeEntered === true || (r.kYoulifeEntered === undefined && r.ledgerEntered))); }
function isKYoulifeDoneRow(row){
  if (!row) return false;
  if (row.kYoulifeEntered === true) return true;
  if (row.kYoulifeEntered === false) return false;
  if (row.receiptId) return isKYoulifeDoneReceipt(receiptById(row.receiptId));
  return false;
}
function kYoulifeState(anchorDate, done){
  if (done) return { state: 'done', tone: 'green', text: '완료', left: null, deadline: kYoulifeDeadline(anchorDate) };
  const dl = kYoulifeDeadline(anchorDate);
  if (!dl) return { state: 'none', tone: 'gray', text: '거래일 없음', left: null, deadline: '' };
  const hm = holidayMap(st.rulepack);
  const today = todayStr();
  if (today > dl) {
    const over = Math.round((parseDate(today) - parseDate(dl)) / 86400000);
    return { state: 'over', tone: 'red', text: '기한 미준수 (+' + over + '일 경과 · 달력일)', left: -1, overdueDays: over, deadline: dl };
  }
  const n = businessDaysUntil(dl, hm);
  if (n === 0) return { state: 'today', tone: 'yellow', text: '오늘 23:29 마감!', left: 0, deadline: dl };
  if (n <= 2) return { state: 'soon', tone: 'yellow', text: 'K-YOULIFE 마감 임박 · D-' + n + ' (마감 ' + fmtMD(dl) + ' 23:29 · 영업일)', left: n, deadline: dl };
  return { state: 'ok', tone: 'green', text: 'K-YOULIFE D-' + n + ' (마감 ' + fmtMD(dl) + ' 23:29 · 영업일)', left: n, deadline: dl };
}
function kYoulifeItems(){
  return ledgerSorted().map(r => {
    const done = isKYoulifeDoneRow(r);
    const stt = kYoulifeState(r.date, done);
    return { row: r, deadline: stt.deadline, done, state: stt.state, tone: stt.tone, text: stt.text, left: stt.left };
  });
}
function kYoulifeSummary(){
  const items = kYoulifeItems();
  const pending = items.filter(x => !x.done);
  const green = pending.filter(x => x.tone === 'green').length;
  const yellow = pending.filter(x => x.tone === 'yellow').length;
  const red = pending.filter(x => x.tone === 'red').length;
  const done = items.filter(x => x.done).length;
  return { items, pendingCount: pending.length, urgentCount: yellow + red, green, yellow, red, done, total: items.length };
}
function ledgerItemDetail(row){
  if (!row || row.type !== '지출' || !(row.lines || []).length) return '';
  return row.lines.map(fmtLine).join(' | ');
}
function ledgerRowEventName(row){
  if (row.type === '수입') return row.category || '수입';
  const ev = eventById(row.eventId);
  return ev ? ev.name : '';
}
function ledgerRemark(row){
  const parts = [];
  if (row.depositor) parts.push('입금자 ' + row.depositor);
  if (row.cohort) parts.push(String(row.cohort) + (Number(row.headcount) > 1 ? ' ' + Number(row.headcount) + '명' : ''));
  if (row.specialNote) parts.push(row.specialNote);
  if (row.lateFlag) parts.push('기한미준수');
  return parts.join(' / ');
}

/* ============================ v1.2.0 학년도 롤오버 · 특별예산 · 연간 배분 · 주요 행사 프리셋 ============================ */
function fiscalYear(){
  const y = Number(st && st.rulepack ? st.rulepack.fiscalYear : 0);
  return (isFinite(y) && y >= 2000 && y <= 2100) ? Math.round(y) : new Date().getFullYear();
}
function studyYears(){
  const n = Number(st.rulepack.studyYears);
  return (isFinite(n) && n > 0) ? Math.max(1, Math.round(n)) : 3;
}
function budgetPlan(){
  if (!st.settings.budgetPlan || typeof st.settings.budgetPlan !== 'object') st.settings.budgetPlan = { carryover: 0, headcounts: {}, allocations: {} };
  const bp = st.settings.budgetPlan;
  if (bp.carryover === undefined || bp.carryover === null || bp.carryover === '') bp.carryover = 0;
  if (!bp.headcounts || typeof bp.headcounts !== 'object') bp.headcounts = {};
  if (!bp.allocations || typeof bp.allocations !== 'object') bp.allocations = {};
  return bp;
}
function cohortEntryYear(cohort){
  const m = String(cohort || '').match(/^(\d{2})\s*학번/);
  return m ? 2000 + Number(m[1]) : null;
}
function cohortGrade(cohort){
  const ey = cohortEntryYear(cohort);
  return ey === null ? null : (fiscalYear() - ey + 1);
}
function gradeLabelFor(cohort){
  const g = cohortGrade(cohort);
  if (g === null) return '';
  if (g > studyYears()) return '졸업';
  if (g <= 0) return g === 0 ? '신입생' : '입학 예정';
  return g + '학년';
}
function cohortGradeLabel(cohort){
  const g = cohortGrade(cohort);
  if (g === null) return '';
  if (g > studyYears()) return '졸업(배분 제외)';
  if (g <= 0) return g === 0 ? '신입생' : '입학 예정';
  return g + '학년';
}
function cohortDisplayName(cohort){ const gl = cohortGradeLabel(cohort); return gl ? cohort + ' (' + gl + ')' : cohort; }
function normEntryYear(v){
  const digits = String(v == null ? '' : v).replace(/\D/g, '');
  if (!digits) return '';
  if (digits.length >= 4) { const y4 = Number(digits.slice(-4)); return (y4 >= 2000 && y4 <= 2100) ? pad2(y4 % 100) : ''; }
  if (digits.length <= 2) { const y = Number(digits); return (y >= 0 && y <= 99) ? pad2(y) : ''; }
  return '';
}
function ensureFreshmanCohort(fy){
  const y = Number(fy) || fiscalYear();
  const key = pad2(y % 100) + '학번';
  const rp = st.rulepack;
  if (!rp.duesByCohort || typeof rp.duesByCohort !== 'object' || Array.isArray(rp.duesByCohort)) rp.duesByCohort = {};
  const added = [];
  if (rp.duesByCohort[key] === undefined) {
    const def = Number(rp.defaultFreshmanDues);
    rp.duesByCohort[key] = (isFinite(def) && def > 0) ? def : 150000;
    added.push(key);
  }
  const bp = budgetPlan();
  if (bp.headcounts[key] === undefined) bp.headcounts[key] = 0;
  return added;
}
function specialBudgets(){ const a = st.rulepack.specialBudgets; return Array.isArray(a) ? a : []; }
function specialBudgetAmount(b){ return (Number(b && b.count) || 0) * (Number(b && b.unit) || 0); }
function specialBudgetTotal(){ return specialBudgets().reduce((s, b) => s + specialBudgetAmount(b), 0); }
function duesAllocation(){
  ensureFreshmanCohort(fiscalYear());
  const map = duesMap(), bp = budgetPlan(), sy = studyYears();
  const rows = Object.keys(map).map(k => {
    const fee = Number(map[k]) || 0;
    const hc = Math.max(0, Number(bp.headcounts[k]) || 0);
    const cohortTotal = hc * fee;
    const g = cohortGrade(k);
    const excluded = g !== null && g > sy;
    const annual = excluded ? 0 : Math.round(cohortTotal / sy);
    return { cohort: k, label: cohortDisplayName(k), grade: g, gradeLabel: cohortGradeLabel(k), excluded, fee, headcount: hc, cohortTotal, studyYears: sy, annual };
  });
  return {
    rows, studyYears: sy, fiscalYear: fiscalYear(),
    annualTotal: rows.reduce((s, r) => s + r.annual, 0),
    cohortSumTotal: rows.reduce((s, r) => s + r.cohortTotal, 0)
  };
}
function budgetSummary(){
  const lt = ledgerTotals();
  const bp = budgetPlan();
  const carryover = Number(bp.carryover) || 0;
  const income = lt.income;
  const special = specialBudgetTotal();
  const totalAvailable = carryover + income;
  const generalAvailable = totalAvailable - special;
  const alloc = duesAllocation();
  return { carryover, income, special, totalAvailable, generalAvailable, annualAllocationTotal: alloc.annualTotal };
}
function presetEvents(){ const a = st.rulepack.presetEvents; return Array.isArray(a) ? a.map(x => String(x == null ? '' : x)).filter(x => x.trim()) : []; }
function normEventName(s){ return String(s == null ? '' : s).replace(/\s+/g, ''); }
function eventForPreset(name){ return st.events.find(e => e && (e.presetName === name || normEventName(e.name) === normEventName(name))); }
function presetBudgetRows(){
  const bp = budgetPlan();
  const rows = presetEvents().map(name => {
    const ev = eventForPreset(name);
    const allocated = Number(bp.allocations[name]) || 0;
    const spent = ev ? st.ledger.filter(l => l.type === '지출' && l.eventId === ev.id).reduce((s, l) => s + (Number(l.amount) || 0), 0) : 0;
    return { name, allocated, spent, remaining: allocated - spent, eventId: ev ? ev.id : null, hasEvent: !!ev };
  });
  return { rows, allocatedTotal: rows.reduce((s, r) => s + r.allocated, 0), spentTotal: rows.reduce((s, r) => s + r.spent, 0) };
}
function buildBudgetCsv(){
  const lines = [];
  const push = arr => lines.push(csvLine(arr));
  const sb = specialBudgets(), sbt = specialBudgetTotal();
  push(['[특별예산]']);
  push(['목적명', '인원/수량', '단가', '금액']);
  sb.forEach(b => push([b.name || '', Number(b.count) || 0, Number(b.unit) || 0, specialBudgetAmount(b)]));
  push(['특별예산 합계', '', '', sbt]);
  push([]);
  const al = duesAllocation();
  push(['[학번별 회비 · 연간 배분]']);
  push(['학번', '기준 학년도', '재학년수 기준', '회비(1인)', '인원수', '학번별 합계', '연간 배분액', '졸업 제외']);
  al.rows.forEach(r => push([r.label, al.fiscalYear, r.studyYears, r.fee, r.headcount, r.cohortTotal, r.annual, r.excluded ? 'Y' : 'N']));
  push(['총 연간 가용액', '', '', '', '', '', al.annualTotal, '']);
  push([]);
  const pb = presetBudgetRows();
  push(['[주요 행사 배분]']);
  push(['행사명', '배정 예산', '집행(전자장부 지출)', '잔액', '행사 생성']);
  pb.rows.forEach(r => push([r.name, r.allocated, r.spent, r.remaining, r.hasEvent ? 'O' : 'X']));
  push(['배정 합계', pb.allocatedTotal, pb.spentTotal, pb.allocatedTotal - pb.spentTotal, '']);
  push([]);
  const bs = budgetSummary();
  push(['[가용 예산 요약]']);
  push(['이월금', bs.carryover]);
  push(['올해 수납액', bs.income]);
  push(['특별예산', bs.special]);
  push(['특별예산 제외 일반 행사 배분 가능액', bs.generalAvailable]);
  push(['배정 합계', pb.allocatedTotal]);
  push(['가용 예산 잔여액', bs.generalAvailable - pb.allocatedTotal]);
  return '\uFEFF' + lines.join('\r\n') + '\r\n';
}

/* ============================ v1.2.0 목적 및 취지 추천글 (BYO Gemini · 템플릿 · 프롬프트) ============================ */
const GEMINI_KEY_STORAGE = 'council_app_v1_gemini_key';
function getGeminiKey(){ try { return (localStorage.getItem(GEMINI_KEY_STORAGE) || '').trim(); } catch (e) { return ''; } }
function setGeminiKey(v){ try { if (v) localStorage.setItem(GEMINI_KEY_STORAGE, String(v).trim()); else localStorage.removeItem(GEMINI_KEY_STORAGE); } catch (e) {} }
function purposeTemplateKind(ev){
  const n = String((ev && ev.name) || '');
  if (/체육/.test(n)) return '체육대회';
  if (/종강/.test(n)) return '종강총회/종강페스타';
  if (/축제/.test(n)) return '대학교 축제';
  if (/로컬|브랜딩|현장/.test(n)) return '로컬브랜딩 현장체험';
  if (/입학/.test(n)) return '입학식';
  if (/졸업/.test(n)) return '졸업식';
  return '일반 행사';
}
const PURPOSE_TEMPLATES = {
  '체육대회': [
    '학업과 일상에 지친 {audience}의 스트레스를 해소하고 활력을 충전하며, 학과 구성원 간 친목과 소속감을 다지는 화합의 장으로 {place}에서 {name}을(를) 개최하고자 함. 다양한 체육 활동과 응원을 통해 협동심과 공동체 의식을 키우는 데 목적이 있음.',
    '1. 핵심목적: 친목 도모와 소속감 증대 — 단체 경기와 응원에 함께 참여하며 유대감을 형성함.',
    '2. 스트레스 해소 및 활력 충전: 학점·취업·창업 준비로 쌓인 피로를 풀고 캠퍼스 생활의 활력을 높임.',
    '3. 협동심과 공동체 의식 함양: 학우 간 호흡을 맞추고 목표를 향해 협력하는 과정을 학습함.',
    '4. 건전한 경쟁과 소통: 선후배·동기 간의 벽을 허물고 공정한 경쟁 속에서 건강한 소통의 장을 마련함.'
  ].join('\n'),
  '종강총회/종강페스타': [
    '한 학기 동안 학업과 시험에 지친 {audience}을(를) 위로하고 방학의 시작을 즐겁게 맞이할 수 있도록 {place}에서 {name}을(를) 진행함. 학우 간 유대감을 다지고 건전한 놀이 문화를 조성하는 데 목적이 있음.',
    '1. 핵심목적: 학기 말 스트레스 해소 및 재충전 — 기말고사 이후 쌓인 피로와 심리적 부담을 풀고 쉼의 시간을 제공함.',
    '2. 유대감 형성: 동기·선후배 간 친목을 도모하고 학과 공동체 의식을 강화함.',
    '3. 건전한 놀이 문화 조성: 음주 위주의 뒤풀이에서 벗어나 문화 공연·게임·경품 추첨 등 누구나 참여할 수 있는 건전한 종강 문화를 형성함.',
    '4. 소통과 화합: 학기 중의 이야기를 나누며 서로를 이해하고 화합하는 장을 마련함.'
  ].join('\n'),
  '대학교 축제': [
    '{audience}과 지역 주민이 함께 어울리는 축제의 장으로 {place}에서 {name}을(를) 개최함. 학과의 특색을 알리고 구성원 간 화합과 지역 사회와의 소통을 넓히는 데 목적이 있음.',
    '1. 핵심목적: 학과 고유의 특색을 살린 참여형 부스와 공연을 통해 축제 분위기를 활성화함.',
    '2. 소통과 화합: 재학생·졸업생·지역 주민이 함께 참여하며 세대와 전공의 경계를 넘어 소통함.',
    '3. 지역 상생: 지역 상권과 연계한 프로그램으로 지역 사회에 기여하고 상생의 가치를 실천함.',
    '4. 역량 강화: 기획·운영 전반에 학우가 직접 참여하여 실무 역량과 협업 능력을 키움.'
  ].join('\n'),
  '로컬브랜딩 현장체험': [
    '로컬 브랜딩 현장 탐방은 지역 고유의 자원과 생활 방식을 발굴하여 ‘살고 싶고 찾아오고 싶은 매력적인 공간’으로 만드는 우수 사례를 {audience}이(가) 직접 체험하고 분석하기 위해 {place}에서 진행됨. 이를 통해 실무 역량을 강화하고 지역 활성화의 해법을 모색하는 데 목적이 있음.',
    '1. 핵심목적: 성공 요인 분석 — 지역의 역사·문화·특산품 등 고유 자원이 차별화된 브랜드로 재탄생한 핵심 전략을 파악함.',
    '2. 우수 사례 벤치마킹: 공간 기획·지역 상권 활성화·창업 지원 등 실질적인 로컬 비즈니스 운영 모델을 학습함.',
    '3. 현장 소통 및 네트워크 형성: 현장 관계자·마을 주민과의 간담회를 통해 실제 애로사항과 해결 방안을 공유함.',
    '4. 지역 활성화 아이디어 발굴: 성공 사례를 접목해 지역 고유의 매력을 살리는 새로운 프로젝트와 정책 아이디어를 도출함.'
  ].join('\n'),
  '입학식': [
    '{audience}의 새로운 시작을 축하하고 대학 생활의 첫걸음을 함께하는 자리로 {place}에서 {name}을(를) 진행함. 소속감을 부여하고 학과 생활 전반에 대한 안내를 제공하는 데 목적이 있음.',
    '1. 핵심목적: 신입생 환영과 소속감 부여 — 학과 구성원으로서의 자긍심과 유대감을 형성함.',
    '2. 학과 소개: 교육 과정·교수진·학과 시설과 주요 행사 일정을 안내함.',
    '3. 교류의 장 마련: 선후배·동기 간 첫 만남을 통해 친목을 도모하고 정보를 교환함.',
    '4. 대학생활 적응 지원: 학업·생활·복지 정보를 제공하여 안정적인 대학 생활을 돕고 기대감을 높임.'
  ].join('\n'),
  '졸업식': [
    '{audience}의 졸업을 축하하고 그동안의 성장과 노고를 함께 나누는 자리로 {place}에서 {name}을(를) 진행함. 졸업생에게는 자긍심을, 재학생에게는 선배의 길을 이어받는 의미를 전하는 데 목적이 있음.',
    '1. 핵심목적: 졸업 축하와 격려 — 학위 취득의 결실을 구성원과 함께 축하하고 노고를 격려함.',
    '2. 추억 나눔: 학과 생활을 되돌아보는 사진·영상과 이야기를 공유하며 마무리의 시간을 가짐.',
    '3. 선후배 화합: 재학생과 졸업생의 네트워크를 이어 학과 공동체를 지속함.',
    '4. 새 출발 응원: 졸업 후 진로와 앞날을 응원하며 학과와의 인연을 이어감.'
  ].join('\n'),
  '일반 행사': [
    '{name}은(는) {audience}을(를) 대상으로 {place}에서 진행하는 학과 행사로, 구성원 간 소통과 화합을 도모하고 의미 있는 경험을 제공하기 위해 기획됨.',
    '1. 핵심목적: 행사의 취지에 맞는 참여형 프로그램으로 구성원의 참여를 이끌어 냄.',
    '2. 소통과 화합: 학우 간 친목을 도모하고 학과 공동체 의식을 강화함.',
    '3. 역량 강화: 기획·운영 과정에서 학우의 실무 역량과 협업 능력을 키움.',
    '4. 만족도 제고: 참여자 의견을 반영해 내실 있는 행사로 발전시킴.'
  ].join('\n')
};
function fillPurposeTemplate(tpl, ev){
  const place = (ev.place && String(ev.place).trim()) || '행사 장소';
  const audience = (ev.audience && String(ev.audience).trim()) || '학과 학우';
  return String(tpl).split('{name}').join(ev.name || '행사').split('{place}').join(place).split('{audience}').join(audience);
}
function buildPurposeTemplate(ev){ const kind = purposeTemplateKind(ev); return fillPurposeTemplate(PURPOSE_TEMPLATES[kind] || PURPOSE_TEMPLATES['일반 행사'], ev); }
function buildAiPrompt(ev, kw){
  const kwTxt = String(kw || '').trim();
  return [
    '다음 학생회 행사의 사업계획서 "목적 및 취지"를 작성해 주세요.',
    '- 행사명: ' + (ev.name || ''),
    '- 장소: ' + (ev.place || '(미정)'),
    '- 대상 인원: ' + (ev.audience || '(미정)'),
    '- 기간: ' + (ev.startDate || '') + ' ~ ' + (ev.endDate || ev.startDate || ''),
    '- 예산: ' + fmtNum(ev.budgetPlanned || 0) + '원',
    (kwTxt ? '- 키워드: ' + kwTxt : '- 키워드: (자유)'),
    '',
    '작성 형식: 도입 1~2문장으로 행사 취지를 설명한 뒤, "1. 핵심목적: ... 2. ... 3. ... 4. ..." 형식으로 4가지 항목을 구체적으로 서술해 주세요. 학생회 공식 문서체(~함, ~음)로 400~600자 분량으로 작성해 주세요.'
  ].join('\n');
}

/* ============================ v1.2.0 전자장부 CSV 내보내기 ============================ */
const LEDGER_CSV_HEADERS = ['번호','거래분류','거래일자','행사명','통장내역','품목상세','영수증번호','거래금액','비고/기한미준수'];
function csvCell(v){
  const s = v == null ? '' : String(v);
  return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}
function csvLine(arr){ return arr.map(csvCell).join(','); }
function buildLedgerCsv(masked){
  const names = masked ? (st.org || []).map(o => o.name).concat(st.ledger.map(l => l.depositor)).filter(n => n && String(n).trim().length >= 2) : [];
  const maskStr = (s) => {
    let t = masked ? maskText(String(s == null ? '' : s)) : String(s == null ? '' : s);
    if (masked) names.forEach(n => { t = t.split(String(n)).join('○○○'); });
    return t;
  };
  const lines = [csvLine(LEDGER_CSV_HEADERS)];
  let income = 0, expense = 0;
  ledgerSorted().forEach((r, i) => {
    const amt = Number(r.amount) || 0;
    if (r.type === '수입') income += amt; else expense += amt;
    const detail = r.type === '지출' ? maskStr(ledgerItemDetail(r)) : '';
    const remarkParts = [];
    if (r.depositor) remarkParts.push('입금자 ' + (masked ? '○○○' : r.depositor));
    if (r.cohort) remarkParts.push(String(r.cohort) + (Number(r.headcount) > 1 ? ' ' + Number(r.headcount) + '명' : ''));
    if (r.specialNote) remarkParts.push(maskStr(r.specialNote));
    if (r.lateFlag) remarkParts.push('기한미준수');
    let remark = remarkParts.join(' / ');
    if (masked && r.depositor) remark = remark.split(String(r.depositor)).join('○○○');
    lines.push(csvLine([i + 1, r.type || '', r.date || '', maskStr(ledgerRowEventName(r)), maskStr(r.bankNote || ''), detail, r.receiptNo || '', amt, remark]));
  });
  lines.push(csvLine(['수입총액', '', '', '', '', '', '', income, '']));
  lines.push(csvLine(['지출총액', '', '', '', '', '', '', expense, '']));
  lines.push(csvLine(['합계', '', '', '', '', '', '', income - expense, '']));
  return '\uFEFF' + lines.join('\r\n') + '\r\n';
}
function buildYearendPayload(){
  const lt = ledgerTotals();
  const sum = summarize();
  return {
    schema: 'council-yearend/1.0',
    title: '2026~2027 결산+규칙팩 (연말 인수인계)',
    exportedAt: todayStr(),
    appVersion: APP_VERSION,
    rulepack: st.rulepack,
    duesByCohort: duesMap(),
    duesStatus: duesStatus(),
    ledgerTotals: lt,
    events: sum.events.map(e => ({ id: e.id, name: e.name, planDeadline: e.planDeadline, settlementDeadline: e.settlementDeadline, budgetTotal: e.budgetTotal, closingTotal: e.closingTotal, variancePct: e.variancePct, receiptsSum: e.receiptsSum, remaining: e.remaining })),
    state: st
  };
}

/* ============================ v1.2.0 통장 거래내역(CSV) 자동 대조 (읽기 전용) ============================ */
function csvSplitDelimiter(text){
  const first = String(text || '').split(/\r?\n/).find(l => l.trim()) || '';
  const cComma = (first.match(/,/g) || []).length, cTab = (first.match(/\t/g) || []).length, cSemi = (first.match(/;/g) || []).length;
  if (cTab > cComma && cTab >= cSemi) return '\t';
  if (cSemi > cComma && cSemi > cTab) return ';';
  return ',';
}
function csvSplit(text){
  const delim = csvSplitDelimiter(text);
  const rows = []; let row = [], cur = '', inQ = false;
  const s = String(text || '');
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (inQ) {
      if (ch === '"') { if (s[i + 1] === '"') { cur += '"'; i++; } else inQ = false; }
      else cur += ch;
    } else if (ch === '"') {
      inQ = true;
    } else if (ch === delim) {
      row.push(cur); cur = '';
    } else if (ch === '\n') {
      row.push(cur); cur = ''; rows.push(row); row = [];
    } else if (ch !== '\r') {
      cur += ch;
    }
  }
  if (cur !== '' || row.length) { row.push(cur); rows.push(row); }
  return rows.filter(r => r.some(c => String(c).trim() !== ''));
}
function normBankHeader(s){ return String(s == null ? '' : s).replace(/^\uFEFF/, '').replace(/\s+/g, '').replace(/["']/g, ''); }
function parseBankAmount(v){
  let s = String(v == null ? '' : v).replace(/[₩원\s]/g, '');
  if (!s || s === '-') return 0;
  let neg = false;
  if (/^\(.*\)$/.test(s)) { neg = true; s = s.slice(1, -1); }
  if (/-/.test(s)) neg = true;
  s = s.replace(/[^0-9.]/g, '');
  const n = Number(s) || 0;
  return neg ? -n : n;
}
function normBankDate(v){
  const s = String(v == null ? '' : v).trim();
  let m = s.match(/(\d{4})[.\-\/]?(\d{2})[.\-\/]?(\d{2})/);
  if (m) return m[1] + '-' + m[2] + '-' + m[3];
  m = s.match(/^(\d{2})[.\-\/](\d{2})[.\-\/](\d{2})/);
  if (m) return '20' + m[1] + '-' + m[2] + '-' + m[3];
  return s.slice(0, 10);
}
function pickBankCol(hs, exact, partial){
  for (const e of exact) { const i = hs.indexOf(e); if (i >= 0) return i; }
  for (const p of partial) { const i = hs.findIndex(h => h.indexOf(p) >= 0); if (i >= 0) return i; }
  return -1;
}
function bankColMap(headers){
  const hs = (headers || []).map(normBankHeader);
  const map = { headers: hs };
  map.date = pickBankCol(hs, ['거래일자','거래일시','거래일','일자','날짜','거래날짜'], ['거래일','일자','날짜']);
  map.note = pickBankCol(hs, ['적요','통장내역','내용','거래내용','기재내용','메모'], ['적요','통장내역','내용','기재내용']);
  map.in = pickBankCol(hs, ['입금','입금액','예금하신금액','맡기신금액','입금금액'], ['예금하신','맡기신','입금액']);
  map.out = pickBankCol(hs, ['출금','출금액','찾으신금액','지급금액','출금금액'], ['찾으신','출금액']);
  map.balance = pickBankCol(hs, ['잔액','거래후잔액','잔고'], ['잔액','잔고']);
  map.amount = pickBankCol(hs, ['거래금액','금액','거래액'], ['거래금액']);
  map.kind = pickBankCol(hs, ['입출금','구분','거래구분'], ['입출금']);
  return map;
}
function scoreBankHeaderRow(row){
  const m = bankColMap(row);
  let hits = 0;
  if (m.date >= 0) hits++;
  if (m.note >= 0) hits++;
  if (m.in >= 0 || m.out >= 0 || m.amount >= 0) hits++;
  if (m.balance >= 0) hits++;
  return hits;
}
function parseBankCsvText(text){
  const rows = csvSplit(text);
  if (rows.length < 2) throw new Error('CSV에 거래 내역이 없습니다');
  let hi = -1, best = 0;
  for (let i = 0; i < Math.min(rows.length, 15); i++) {
    const sc = scoreBankHeaderRow(rows[i]);
    if (sc > best) { best = sc; hi = i; }
  }
  if (hi < 0 || best < 2) throw new Error('헤더(거래일·적요·입금·출금)를 찾지 못했습니다');
  const map = bankColMap(rows[hi]);
  if (map.date < 0) throw new Error('날짜(거래일/일자) 컬럼을 찾지 못했습니다');
  const txs = [];
  for (let i = hi + 1; i < rows.length; i++) {
    const r = rows[i];
    const date = normBankDate(r[map.date]);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) continue;
    const note = map.note >= 0 ? String(r[map.note] || '').trim() : '';
    let dep = map.in >= 0 ? Math.abs(parseBankAmount(r[map.in])) : 0;
    let wd = map.out >= 0 ? Math.abs(parseBankAmount(r[map.out])) : 0;
    if (map.in < 0 && map.out < 0 && map.amount >= 0) {
      const v = parseBankAmount(r[map.amount]);
      const kind = map.kind >= 0 ? String(r[map.kind] || '') : '';
      if (/출금|지급/.test(kind) || v < 0) wd = Math.abs(v); else dep = Math.abs(v);
    }
    if (!dep && !wd) continue;
    const bal = map.balance >= 0 ? parseBankAmount(r[map.balance]) : null;
    txs.push({ idx: txs.length, date, note, deposit: dep, withdrawal: wd, amount: dep > 0 ? dep : wd, type: dep > 0 ? '수입' : '지출', balance: bal });
  }
  return { headers: rows[hi].map(normBankHeader), map, txs };
}
function normNote(s){ return String(s == null ? '' : s).replace(/[\s()\[\]{}\-_.·*:,]/g, '').toLowerCase(); }
function noteSim(a, b){
  const x = normNote(a), y = normNote(b);
  if (!x || !y) return 0;
  if (x === y) return 3;
  if (x.indexOf(y) >= 0 || y.indexOf(x) >= 0) return 2;
  let c = 0;
  for (let i = 0; i < x.length - 1; i++) { if (y.indexOf(x.slice(i, i + 2)) >= 0) c++; }
  return c >= 2 ? 1 : 0;
}
function reconcileBank(txs){
  const ledger = ledgerSorted().map(row => ({ row, used: false, status: '', match: null }));
  const bank = (txs || []).map(tx => ({ tx, used: false }));
  const rowType = l => (l.row.type === '지출' ? '지출' : '수입');
  ledger.forEach(l => {
    const cands = bank.filter(b => !b.used && b.tx.date === l.row.date && b.tx.amount === (Number(l.row.amount) || 0) && b.tx.type === rowType(l));
    if (cands.length) {
      cands.sort((a, b) => noteSim(b.tx.note, l.row.bankNote) - noteSim(a.tx.note, l.row.bankNote));
      const pick = cands[0]; pick.used = true; l.used = true; l.status = 'match'; l.match = pick.tx;
    }
  });
  ledger.filter(l => !l.used).forEach(l => {
    const cands = bank.filter(b => !b.used && b.tx.date === l.row.date && b.tx.type === rowType(l));
    if (cands.length) {
      cands.sort((a, b) => noteSim(b.tx.note, l.row.bankNote) - noteSim(a.tx.note, l.row.bankNote));
      const pick = cands[0]; pick.used = true; l.used = true; l.status = 'amount_diff'; l.match = pick.tx;
    }
  });
  ledger.filter(l => !l.used).forEach(l => { l.status = 'ledger_only'; });
  const bankOnly = bank.filter(b => !b.used);
  const matched = ledger.filter(l => l.status === 'match'), diffs = ledger.filter(l => l.status === 'amount_diff'), ledgerOnly = ledger.filter(l => l.status === 'ledger_only');
  return {
    fileName: ui.bankReconFile || '',
    ledgerCount: ledger.length, bankCount: bank.length,
    counts: { match: matched.length, amount_diff: diffs.length, ledger_only: ledgerOnly.length, bank_only: bankOnly.length },
    matched: matched.map(l => ({ rowId: l.row.id, date: l.row.date, type: l.row.type, amount: Number(l.row.amount) || 0, note: l.match.note })),
    diffs: diffs.map(l => ({ rowId: l.row.id, date: l.row.date, type: l.row.type, ledgerAmount: Number(l.row.amount) || 0, bankAmount: l.match.amount, ledgerNote: l.row.bankNote, bankNote: l.match.note })),
    ledgerOnly: ledgerOnly.map(l => ({ rowId: l.row.id, date: l.row.date, type: l.row.type, amount: Number(l.row.amount) || 0, note: l.row.bankNote, receiptNo: l.row.receiptNo || '' })),
    bankOnly: bankOnly.map(b => ({ date: b.tx.date, type: b.tx.type, amount: b.tx.amount, note: b.tx.note }))
  };
}
function lateItems(){
  const items = [];
  st.events.forEach(ev => {
    const eff = effectiveDocs(ev.id);
    Object.keys(eff).forEach(k => { const evl = evalDoc(ev, eff[k]); if (evl && evl.late) items.push({type: '문서', name: ev.name + ' ' + k, date: eff[k].submittedAt, deadline: evl.deadline, eventId: ev.id, kind: k, step: (docGroup(k) === 'pre' ? 'plan' : 'closing')}); });
    st.receipts.filter(r => r.eventId === ev.id).forEach(r => {
      if (r.lateFlag) items.push({type: '영수증', name: r.receiptNo + ' ' + (r.merchant || ''), date: r.paidDate, deadline: '', eventId: ev.id, kind: '영수증', step: 'receipt'});
    });
  });
  st.ledger.forEach(l => { if (l.type === '지출' && l.lateFlag && !l.receiptId) items.push({type: '장부', name: l.bankNote || l.id, date: l.date, deadline: ''}); });
  return items;
}
function summarize(){
  const events = st.events.map(summarizeEvent);
  const lt = ledgerTotals();
  const late = lateItems();
  const lateLimit = Number(st.rulepack.penalty.lateLimit) || 3;
  const budgetTotalAll = events.reduce((s, e) => s + e.budgetTotal, 0);
  const closingTotalAll = events.reduce((s, e) => s + e.closingTotal, 0);
  const remainingAll = events.reduce((s, e) => s + e.remaining, 0);
  const cancelledDocs = st.docs.filter(d => d.status === '취소').map(d => ({id: d.id, eventId: d.eventId, kind: d.kind, submittedAt: d.submittedAt}));
  const duesIncome = st.ledger.filter(l => l.type === '수입' && /학생회비|회비/.test((l.bankNote || '') + (l.category || '')) && !/이자/.test(l.category || '')).reduce((s, l) => s + (Number(l.amount) || 0), 0);
  const interestIncome = st.ledger.filter(l => l.type === '수입' && /이자/.test((l.category || '') + (l.bankNote || ''))).reduce((s, l) => s + (Number(l.amount) || 0), 0);
  return {
    events, ledger: lt,
    lateCount: late.length, lateLimit, lateWarn: late.length > lateLimit, lateItems: late,
    budgetTotalAll, closingTotalAll, remainingAll,
    cancelledDocs,
    specialNoteTasks: events.flatMap(e => e.specialNotes.map(n => ({eventId: e.id, receiptNo: n.receiptNo, note: n.note}))),
    duesIncome, interestIncome,
    budgetMismatches: events.filter(e => e.planMismatch).map(e => ({eventId: e.id, name: e.name, planBudget: (eventById(e.id) || {}).budgetPlanned, budgetTotal: e.budgetTotal})),
    varianceWarns: events.filter(e => e.varianceWarn).map(e => ({eventId: e.id, name: e.name, pct: e.variancePct}))
  };
}

/* ---------- 영수증 채번·감사 사전 점검 ---------- */
function receiptDatePrefix(paidDate){ return paidDate ? paidDate.slice(5, 7) + '-' + paidDate.slice(8, 10) : ''; }
function nextReceiptNo(paidDate, excludeId){
  const prefix = receiptDatePrefix(paidDate);
  let max = 0;
  st.receipts.forEach(r => {
    if (excludeId && r.id === excludeId) return;
    if (r.receiptNo && r.receiptNo.indexOf(prefix + '-') === 0) {
      const n = parseInt(r.receiptNo.slice(prefix.length + 1), 10);
      if (!isNaN(n) && n > max) max = n;
    }
  });
  return prefix + '-' + pad2(max + 1);
}
function receiptAmountFromLines(r){ return linesTotal(r.lines); }

function checkReceipt(r, ev){
  const rp = st.rulepack, hm = holidayMap(rp);
  const out = [];
  const add = (tone, text, ruleId) => out.push({tone, text, ruleId});
  if (r.payType === '현금결제' && !rp.ledger.cashAllowed) add('red', '현금 사용 불가 — 카드·계좌이체만 [R-22]', 'R-22');
  const merchant = String(r.merchant || '');
  const forb = (rp.receipts.forbiddenMerchantKeywords || []);
  if (forb.some(k => k && merchant.indexOf(k) >= 0)) add('yellow', (rp.receipts.forbiddenWithMartKeyword || []).join('/') + ' 내 ' + forb.join('/') + '는 사용 금지 — 품목명 확인 불가 [R-23]', 'R-23');
  if (!r.receiptNo) add('red', '영수증 번호 없음 — 지출은 영수증 번호 필수(수입은 미기입) [R-17]', 'R-17');
  else if (receiptDatePrefix(r.paidDate) && r.receiptNo.indexOf(receiptDatePrefix(r.paidDate) + '-') !== 0) add('red', '번호-결제일 불일치: 결제일 ' + r.paidDate + ' 인데 번호가 ' + r.receiptNo + ' [R-15]', 'R-15');
  const dup = st.receipts.filter(x => x.id !== r.id && x.receiptNo === r.receiptNo);
  if (r.receiptNo && dup.length) add('red', r.receiptNo + ' 번호가 이미 있습니다 [R-15]', 'R-15');
  if (r.receiptDate && r.paidDate && r.receiptDate !== r.paidDate) add('red', '영수증 날짜 ≠ 결제일 [R-27]', 'R-27');
  if (!merchant.trim()) add('red', '상호명 누락 [R-25]', 'R-25');
  const lines = r.lines || [];
  if (!lines.length) add('red', '품목 없음 — 품목 불명 [R-25]', 'R-25');
  lines.forEach(l => {
    const item = String(l.item || '').trim();
    if (!item || /^(불명|기타|잡화|미상|\?+)$/.test(item)) add('red', '품목 불명: "' + (item || '(빈칸)') + '" [R-25]', 'R-25');
    if (l.reason !== '할인' && /할인/.test(item)) add('yellow', '할인은 "할인" 구분으로 차감 입력 [R-19]', 'R-19');
    if (l.reason !== rp.ledger.shippingAs && /배송비|택배비?|배송/.test(item)) add('yellow', '배송비는 "' + rp.ledger.shippingAs + '"로 분리 입력 [R-18]', 'R-18');
  });
  if (lines.length && Math.abs(receiptAmountFromLines(r) - (Number(r.amount) || 0)) > 0.001) add('red', '품목 합계 ' + fmtNum(receiptAmountFromLines(r)) + '원 ≠ 거래 금액 ' + fmtNum(r.amount) + '원 [R-16]', 'R-16');
  const reqFields = r.isSimple ? (rp.receipts.requiredSimpleFields || []) : (rp.receipts.requiredCardFields || []);
  const missing = reqFields.filter(f => !(r.requiredFields && r.requiredFields[f]));
  if (missing.length) add('red', '필수 항목 결여(' + missing.length + '/' + reqFields.length + ': ' + missing.slice(0, 4).join(', ') + (missing.length > 4 ? ' 외' : '') + ') = 미제출 간주 [R-25]', 'R-25');
  if (r.isSimple && !r.hasSimpleSpecSheet) add('yellow', '간이영수증은 명세표 함께 제출 · 대장에 set 표시 [R-24]', 'R-24');
  if (r.damageFlag) add('yellow', '영수증 훼손 — 감사 결과 반영 · 사본 즉시 복사 [R-26]', 'R-26');
  if ((r.payType === '계좌이체' || r.receiptKind === '이체확인서') && !r.hasTransferProof) add('yellow', '계좌이체는 명세표 대신 이체 확인서 필요(공란에 영수증 번호 기입) [R-28]', 'R-28');
  if (r.photoCheck && r.photoCheck.edge) add('red', '사진 잘림 — 품목·금액이 잘렸을 수 있음. 다시 촬영 [R-32]', 'R-32');
  if (r.photoCheck && r.photoCheck.blur && !r.photoCheck.edge) add('yellow', '사진 흐림 — 글자 판독 불가 위험 [R-33]', 'R-33');
  if (r.signedAt && r.paidDate) { /* 서명 기한 점검은 별도 */ }
  if (!out.length) add('green', '감사 금지 규정 점검 통과', 'OK');
  return out;
}
function receiptSignDeadline(r){ const rp = st.rulepack, hm = holidayMap(rp); if (!r.paidDate) return ''; return calcDeadlineDate(r.paidDate, rp.deadlines.receipt_sign, hm); }
function receiptLedgerDeadline(r){ const rp = st.rulepack, hm = holidayMap(rp); if (!r.paidDate) return ''; return calcDeadlineDate(r.paidDate, rp.deadlines.ledger_entry, hm); }

/* ---------- 영수증 ↔ 전자장부 행 동기화 ---------- */
function syncReceiptToLedger(r){
  let row = st.ledger.find(l => l.receiptId === r.id);
  if (!row) {
    row = { id: 'L_' + r.id, receiptId: r.id, type: '지출', seq: 0 };
    st.ledger.push(row);
  }
  row.type = '지출';
  row.date = r.paidDate;
  row.eventId = r.eventId;
  row.receiptNo = r.receiptNo;
  row.bankNote = r.bankNote || ((r.merchant || '') + ' (' + (r.receiptNo || '') + ')');
  row.amount = Number(r.amount) || 0;
  row.payType = r.payType;
  row.specialNote = r.specialNote || '';
  row.lateFlag = !!r.lateFlag;
  row.lines = deepClone(r.lines || []);
  return row;
}
function removeReceipt(id){
  const r = receiptById(id); if (!r) return;
  st.receipts = st.receipts.filter(x => x.id !== id);
  st.ledger = st.ledger.filter(l => l.receiptId !== id);
  delete st.taskDone[id + ':sign']; delete st.taskDone[id + ':ledger']; delete st.taskDone[id + ':special'];
}

/* ============================ 표준 파일명 ============================ */
function slugify(name){ return String(name || '').replace(/\s+/g, '').replace(/[\\/:*?"<>|]/g, ''); }
function eventYYMM(ev){ return ev.startDate ? ev.startDate.slice(2, 4) + ev.startDate.slice(5, 7) : '0000'; }
function stdFileName(ev, key){
  const base = eventYYMM(ev) + '_' + slugify(ev.name);
  const map = {
    '기획안': '_기획안.md', '예산안': '_예산안.md', '승인요청': '_승인요청.txt', '영수증': '_영수증_부착지.pdf',
    '영수증관리대장': '_영수증_관리대장.md', '결산안': '_결산안.md', '결과보고서': '_결과보고서.md', '공지': '_공지.md'
  };
  return base + (map[key] || '_' + key + '.md');
}
function stdFolder(key){
  const f = st.rulepack.folders || {};
  if (key === '회의록' || key === '할일') return f.minutes || '01_회의록';
  if (key === '기획안' || key === '예산안' || key === '타임테이블' || key === '체크리스트') return f.events || '02_행사_기획_운영';
  if (key === '공지') return f.notice || '03_공지_홍보';
  return f.budget || '04_예산_정산';
}
function stdPath(ev, key){ return stdFolder(key) + '/' + stdFileName(ev, key); }

/* ============================ K-YOULIFE 1클릭 복사 블록 ============================ */
function fmtLine(l){
  const amt = (Number(l.unit) || 0) * (Number(l.qty) || 0);
  return '[' + (l.reason || '일반') + '] ' + (l.item || '') + ' ' + fmtNum(l.unit) + ' × ' + (l.qty || 0) + ' = ' + fmtNum(amt);
}
function buildLedgerBlock(entry){
  const ev = eventById(entry.eventId);
  const L = [];
  L.push('거래 일자: ' + entry.date);
  L.push('행사명: ' + (ev ? ev.name : ''));
  L.push('거래 분류: ' + (entry.type === '수입' ? '수입' : '지출'));
  if (entry.type !== '수입') L.push('영수증 번호: ' + (entry.receiptNo || ''));
  const star = entry.specialNote ? (st.rulepack.ledger.specialNoteMarker || '*') : '';
  L.push('통장 내역: ' + (entry.bankNote || '') + star);
  L.push('거래 금액: ' + fmtNum(entry.amount));
  if (entry.type !== '수입') L.push('영수 종류: ' + (entry.payType || ''));
  if ((entry.lines || []).length) {
    L.push('상세');
    entry.lines.forEach(l => L.push(fmtLine(l)));
  }
  L.push('특이 사항: ' + (entry.specialNote || '(없음)'));
  return L.join('\n');
}
function buildDocBlock(ev, doc){
  const L = [];
  L.push('문서 분류: ' + doc.kind);
  L.push('행사명: ' + ev.name);
  L.push('시작 일시: ' + ev.startDate + ' / 종료 일시: ' + ev.endDate);
  if (doc.kind === '기획안') {
    L.push('행사 장소: ' + (ev.place || ''));
    L.push('대상 인원: ' + (ev.audience || ''));
    L.push('목적 및 취지: ' + (ev.purpose || ''));
  } else if (doc.kind === '결과보고서') {
    L.push('행사 장소: ' + (ev.place || ''));
    L.push('대상 인원: ' + (ev.audience || ''));
    L.push('행사 사진: ' + (Number(doc.photosEvent) || 0) + '장 / 물품 사진: ' + (Number(doc.photosItems) || 0) + '장');
  } else {
    const inc = (doc.payload && doc.payload.incomeItems) || [];
    const exp = (doc.payload && doc.payload.expenseItems) || [];
    if (!inc.length) L.push('수입 내역: (없음)');
    else {
      L.push('수입 내역');
      inc.forEach(g => {
        L.push('· 수입 내용: ' + (g.content || '') + ' / 총액 ' + fmtNum(groupTotal(g)));
        if ((g.lines || []).length) L.push('  ' + g.lines.map(l => '[' + (l.reason || '일반') + '] ' + (l.item || '') + ' ' + fmtNum(l.unit) + ' × ' + l.qty + ' = ' + fmtNum((Number(l.unit) || 0) * (Number(l.qty) || 0))).join(' / '));
      });
      L.push('수입 합계: ' + fmtNum(groupsTotal(inc)));
    }
    L.push('지출 내역');
    if (!exp.length) L.push('(없음)');
    exp.forEach(g => {
      L.push('· 구매처: ' + (g.vendor || '') + ' / 지출 내용: ' + (g.content || '') + ' / 총액 ' + fmtNum(groupTotal(g)));
      if ((g.lines || []).length) L.push('  ' + g.lines.map(l => '[' + (l.reason || '일반') + '] ' + (l.item || '') + ' ' + fmtNum(l.unit) + ' × ' + l.qty + ' = ' + fmtNum((Number(l.unit) || 0) * (Number(l.qty) || 0))).join(' / '));
    });
    L.push('지출 합계: ' + fmtNum(groupsTotal(exp)));
  }
  return L.join('\n');
}
function buildPlanBlock(ev){
  const L = [];
  L.push('사업 명: ' + ev.name);
  L.push('사업 기간: ' + (ev.periodText || (ev.startDate + ' ~ ' + ev.endDate)));
  L.push('인원: ' + (ev.audience || ''));
  L.push('장소: ' + (ev.place || ''));
  L.push('예산: ' + fmtNum(ev.budgetPlanned || 0));
  L.push('진행률(%): ' + (Number(ev.progressPct) || 0));
  L.push('사업 내용(목적 및 취지): ' + (ev.purpose || ''));
  return L.join('\n');
}
function buildApprovalText(ev, doc){
  const rp = st.rulepack;
  const e = evalDoc(ev, doc);
  const amt = (doc.kind === '예산안' || doc.kind === '결산안') ? ' · 금액 ' + fmtNum(docAmount(doc)) + '원' : '';
  return '[' + rp.org.department + ' 학생회] "' + ev.name + '" ' + doc.kind + ' 승인 요청드립니다.\n' +
    '기한: ' + fmtFull(e.deadline) + ' ' + rp.deadlines.plan_budget.time + amt + '\n' +
    '작성자: ' + (rp.approvers.writerRoles[0] || '자치기구장') + ' · 승인: ' + rp.approvers.defaultApproverRole;
}
function buildNotice(ev){
  const title = ev.name;
  const when = fmtFull(ev.startDate) + (ev.endDate && ev.endDate !== ev.startDate ? ' ~ ' + fmtFull(ev.endDate) : '');
  const summary = '📢 ' + title + '\n· 일시: ' + when + '\n· 장소: ' + (ev.place || '');
  const full = [
    '[' + st.rulepack.org.department + ' 학생회 공지]',
    '안녕하세요! 아래와 같이 "' + title + '"를 진행합니다.',
    '• 일시: ' + when,
    '• 장소: ' + (ev.place || ''),
    '• 대상: ' + (ev.audience || ''),
    '• 내용: ' + (ev.purpose || ''),
    '• 신청 방법·마감: ' + (ev.noticeDeadline || '별도 안내'),
    '• 문의: ' + (ev.noticeContact || st.rulepack.approvers.defaultApproverRole)
  ].join('\n');
  return { summary, full };
}

/* ============================ 마스킹(공유용) ============================ */
const PHONE_RE = /(?<!\d)0\d{1,2}[-.\s]?\d{3,4}[-.\s]?\d{4}(?!\d)/g;
function maskPhoneStr(s){
  return String(s == null ? '' : s).replace(PHONE_RE, m => { const d = m.replace(/\D/g, ''); return d.slice(0, 3) + '-****-' + d.slice(-4); });
}
function maskAccountStr(s){
  return String(s == null ? '' : s).replace(/\d{2,4}[-\s]\d{2,6}[-\s]\d{2,8}(?:[-\s]\d{1,4})?/g, m => {
    const digits = m.replace(/\D/g, '');
    if (digits.length < 9 || /^\d{4}-\d{2}-\d{2}$/.test(m)) return m;
    return m.split(/[-\s]/)[0] + '-****-****-**';
  });
}
function maskText(s){ return maskAccountStr(maskPhoneStr(s)); }
function maskState(state){
  const c = deepClone(state);
  c._masked = true;
  c._maskedNote = '공유용 마스킹본 — 계좌·연락처·실명 익명화';
  c.org = (c.org || []).map(o => Object.assign({}, o, {
    name: o.name ? '○○○' : '',
    contact: o.contact ? maskPhoneStr(o.contact) : '',
    account: o.account ? maskAccountStr(o.account) : ''
  }));
  (c.events || []).forEach(e => { e.purpose = maskText(e.purpose); e.noticeContact = maskText(e.noticeContact); e.place = maskText(e.place); });
  (c.ledger || []).forEach(l => { l.bankNote = maskText(l.bankNote); l.specialNote = maskText(l.specialNote); (l.lines || []).forEach(x => { x.item = maskText(x.item); }); });
  (c.receipts || []).forEach(r => { r.merchant = maskText(r.merchant); r.content = maskText(r.content); r.specialNote = maskText(r.specialNote); (r.lines || []).forEach(x => { x.item = maskText(x.item); }); });
  (c.notices || []).forEach(n => { n.text = maskText(n.text); });
  (c.tasks || []).forEach(t => { t.title = maskText(t.title); });
  return c;
}

/* ============================ v1.1.0 역할별 권한(RBAC) ============================ */
function collabState(){ return (st && st.settings && st.settings.collab) || freshCollab(); }
function collabActive(){ const c = collabState(); return !!(c.configured && c.uid && !c.sim && c.role && c.role !== 'local'); }
function currentRole(){
  const c = collabState();
  if (c.sim) return c.sim;
  if (c.configured && c.role) return c.role;
  return 'local';
}
function roleSelKey(r){
  if (r === 'president' || r === 'admin') return 'admin';
  if (r === 'treasurer' || r === 'editor') return 'editor';
  if (r === 'professor' || r === 'viewer') return 'viewer';
  if (r === 'vice_president') return 'vice_president';
  if (r === 'delegate') return 'delegate';
  return 'pending';
}
const MEMBER_ROLE_OPTS = [
  { v: 'admin', label: '회장 (관리자)' },
  { v: 'editor', label: '총무부장 (편집자)' },
  { v: 'vice_president', label: '부회장' },
  { v: 'viewer', label: '교수님 (읽기 전용)' },
  { v: 'delegate', label: '대의원' },
  { v: 'pending', label: '승인 대기' }
];
const VALID_ROLES = ['president','treasurer','vice_president','professor','delegate','pending','admin','editor','viewer'];
const SIM_ROLE_BTNS = [
  { k: 'admin', label: '🏛 회장' },
  { k: 'editor', label: '💰 총무부장' },
  { k: 'vice_president', label: '🤝 부회장' },
  { k: 'viewer', label: '🎓 교수님' },
  { k: 'delegate', label: '🔍 대의원' },
  { k: 'pending', label: '⏳ 승인대기' }
];
function roleMeta(r){
  const raw = (r === undefined || r === null || r === '') ? currentRole() : String(r);
  if (!raw || raw === 'local') return ROLE_META.local;
  if (!st || !st.settings) return ROLE_META[raw] || ROLE_META.local;
  const c = collabState();
  const fromCurrent = (r === undefined || r === null || r === '' || raw === currentRole()) && !c.sim;
  const preset = resolvePreset(raw, fromCurrent ? (c.presetKey || '') : '');
  if (!preset) return ROLE_META[raw] || ROLE_META.local;
  const dflt = defaultPresetByKey(preset.key);
  const unchanged = dflt && preset.label === dflt.label;
  if (unchanged) {
    // 기본 이름 그대로면 기존 라벨 문자열을 100% 그대로 유지 (시뮬레이션·회귀 호환)
    if (ROLE_META[raw] && presetKeyForRole(raw) === preset.key) return Object.assign({}, ROLE_META[raw], { preset: preset });
    if (ROLE_META[preset.key]) return Object.assign({}, ROLE_META[preset.key], { preset: preset });
  }
  return { key: preset.key, label: preset.label, short: preset.label, badge: presetBadge(preset), desc: presetDesc(preset), preset: preset };
}
/* v1.2.0 5개 역할 프리셋: president(회장) · treasurer(총무부장) · vice_president(부회장) · professor(교수님) · delegate(대의원) (+pending)
   하위 호환: admin→president, editor→treasurer, viewer→professor */
function canonRole(r){
  if (r === 'admin') return 'president';
  if (r === 'editor') return 'treasurer';
  if (r === 'viewer') return 'professor';
  return r;
}
function roleMetaCanon(r){ const cr = canonRole(r); return ROLE_META[cr] || ROLE_META.local; }
/* v1.2.4 직위 프리셋으로 권한 계산 — 현재 역할(또는 미리보기)의 프리셋을 찾는다 */
function currentPreset(){
  const r = currentRole();
  if (!r || r === 'local') return null;
  const c = collabState();
  const isSim = !!c.sim && r === c.sim;
  const p = resolvePreset(r, isSim ? '' : (c.presetKey || ''));
  if (!p || isSim) return p;
  // v1.3.0: 팀에 연결된 경우 members 문서의 권한 등급(role) · canAudit · maskSensitive 가 서버 규칙과 같은 기준
  if (r === 'admin' || r === 'president' || p.key === 'admin') return p;
  if (!c.presetKey) return p; // v1.1.0 하위 호환: presetKey 없는 예전 문서는 기존 프리셋 기준
  const cr = canonRole(r);
  const grade = cr === 'treasurer' ? 'editor' : (cr === 'pending' ? 'pending' : 'viewer');
  const out = Object.assign({}, p, { permissionRole: grade });
  if (grade === 'editor') { out.canAudit = true; out.maskSensitive = false; }
  else if (grade === 'viewer') { out.canAudit = c.canAudit === true; out.maskSensitive = c.maskSensitive === true; }
  return out;
}
/* local·회장(admin) = 전부 / 편집 등급(editor) = 보기·편집·의견 (+ canAudit 시 감사) / 열람 등급(viewer) = 보기·의견 (+ canAudit 시 감사) / pending = 없음 */
function perm(what){
  const r = currentRole();
  if (r === 'local') return true;
  const p = currentPreset();
  if (!p) return false;
  if (p.key === 'admin' || r === 'admin' || r === 'president') return true;
  if (p.permissionRole === 'pending') return false;
  if (what === 'view' || what === 'comment') return true;
  if (what === 'edit') return p.permissionRole === 'editor';
  if (what === 'audit') return !!p.canAudit;
  return false;
}
function canEdit(){ return perm('edit'); }
function canDelete(){ return perm('delete'); }
function canAdmin(){ return perm('admin'); }
function guard(what, msg){
  if (perm(what)) return true;
  toast(msg || ('권한이 없습니다 — ' + roleMeta().label + ' 권한으로는 할 수 없습니다'));
  return false;
}
function viewerMaskOn(){ const p = currentPreset(); return !!(p && p.maskSensitive) && collabState().autoMask !== false; }
/* v1.2.4 직위 프리셋 UI 헬퍼 — 초대 드롭다운 · 팀원 역할 관리 · 미리보기 버튼이 같은 목록을 쓴다 */
function presetOptionsByList(list){ return (list || rolePresets()).map(p => ({ v: p.key, label: memberRoleOptionLabel(p) })); }
function memberRoleOptionLabel(p){
  if (p.key === 'pending' && p.label === '승인대기') return '승인 대기';
  if (p.key === 'admin' && p.label === '회장') return '회장 (관리자)';
  if (p.key === 'editor' && p.label === '총무부장') return '총무부장 (편집자)';
  if (p.key === 'viewer' && p.label === '교수님') return '교수님 (읽기 전용)';
  return p.label;
}
function memberRoleValueForPreset(p){
  if (!p) return 'pending';
  // 기본 직위는 기존 저장 키 그대로(하위 호환) · 커스텀 직위는 권한 등급(editor|viewer|pending)으로 저장
  if (defaultPresetByKey(p.key)) return p.key;
  return p.permissionRole;
}
function memberRoleKey(m){
  if (m && m.presetKey && presetByKey(m.presetKey)) return m.presetKey;
  return roleSelKey(m ? m.role : '');
}
function memberRoleMeta(m){
  if (!m) return ROLE_META.local;
  if (m.presetKey) {
    const p = presetByKey(m.presetKey);
    if (p) {
      const dflt = defaultPresetByKey(p.key);
      if (dflt && p.label === dflt.label && ROLE_META[p.key]) return ROLE_META[p.key];
      return { key: p.key, label: p.label, short: p.label, badge: presetBadge(p), desc: presetDesc(p), preset: p };
    }
  }
  return ROLE_META[m.role] || roleMetaCanon(m.role);
}
function simRoleButtons(){ return rolePresets().map(p => ({ k: p.key, label: presetIcon(p) + ' ' + p.label })); }
function effectiveMask(){ return !!(st && st.settings && (st.settings.maskView || viewerMaskOn())); }
function mv(s){ return effectiveMask() ? maskText(s) : s; }
function readOnlyBanner(){
  return '<div class="card tight read-only-banner" id="roBanner">👁 읽기 전용 화면 (' + esc(roleMeta().label) + ') — 편집·추가·삭제 버튼이 숨겨지고 입력칸이 잠깁니다. 의견은 아래 💬 확인·승인 코멘트에 남길 수 있습니다.</div>';
}
function foldAttr(key){ return (ui.openFolds && ui.openFolds.has(key) ? ' open' : '') + ' ontoggle="App.onFoldToggle(this)"'; }
/* v1.3.1: 펼친 [☁️ 팀 공유] 섹션을 화면으로 끌어오고 summary 에 포커스 (키보드·스크린리더도 바로 그 자리에서 시작) */
function scrollToCollabFold(){
  const run = () => {
    const el = $('foldCollab') || $('foldAdvanced');
    if (!el) return;
    try { el.scrollIntoView({ block: 'start' }); } catch (e) { try { el.scrollIntoView(); } catch (e2) {} }
    const sum = el.querySelector('summary');
    if (sum) {
      if (!sum.hasAttribute('tabindex')) sum.setAttribute('tabindex', '-1');
      try { sum.focus({ preventScroll: true }); } catch (e) { try { sum.focus(); } catch (e2) {} }
    }
  };
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(() => requestAnimationFrame(run));
  else run();
}
function syncChip(){
  const c = collabState();
  if (c.sim) return { state: 'demo', text: '🧪 미리보기 · ' + roleMeta(c.sim).short };
  if (c.configured && c.role === 'pending') return { state: 'pending', text: '⏳ 승인 대기' };
  if (!c.configured) return { state: 'local', text: '💾 로컬 전용' };
  if (c.status === 'online') return { state: 'online', text: '🟢 실시간 동기화 중' };
  if (c.status === 'offline') return { state: 'offline', text: '🟡 오프라인 대기' };
  if (c.status === 'need_login') return { state: 'need_login', text: '🔑 로그인 필요' };
  if (c.status === 'error') return { state: 'error', text: '🔴 권한 오류' };
  if (c.status === 'connecting') return { state: 'connecting', text: '⏳ 연결 중' };
  return { state: 'local', text: '💾 로컬 전용' };
}

/* ============================ 화면(뷰) ============================ */
function $(id){ return document.getElementById(id); }
function badge(tone, text, extra){ return '<span class="badge ' + (tone || '') + '"' + (extra ? ' ' + extra : '') + '>' + esc(text) + '</span>'; }
function tri(tone){ return tone === 'red' ? '🔴' : tone === 'yellow' ? '🟡' : tone === 'green' ? '🟢' : '•'; }
function ddayTone(deadline, hm){ const n = businessDaysUntil(deadline, hm); if (n === null) return 'gray'; if (n < 0) return 'red'; if (n <= 2) return 'yellow'; return 'blue'; }
function badgeLines(list){ return '<div class="badge-list">' + list.map(b => '<span class="badge-line ' + (b.tone === 'red' ? 'bad-line' : b.tone === 'yellow' ? 'warn-line' : 'ok-line') + '">' + tri(b.tone) + ' ' + esc(b.text) + '</span>').join('') + '</div>'; }

/* ---------- ① 행사 목록 ---------- */
function viewEvents(){
  const sum = summarize();
  const hm = holidayMap(st.rulepack);
  let html = '';
  if (!canEdit()) html += readOnlyBanner();
  if (!st.events.length) {
    html += '<div class="card"><div class="empty">아직 등록한 행사가 없습니다.<br>' +
      (canEdit() ? '<button class="btn primary block" style="margin-top:10px" onclick="App.openNewEvent()">＋ 새 행사 등록</button>' : '<div class="tiny muted" style="margin-top:8px">👁 읽기 전용 화면 — 새 행사 등록은 편집자·관리자만 할 수 있습니다.</div>') +
      (canEdit() ? '<button class="btn block" style="margin-top:8px" id="btnLoadSample" onclick="App.loadSample()">2026 예시 데이터 불러오기</button>' : '') +
      '<div class="tiny muted" style="margin-top:8px">예시는 2026 실제 사업 3건의 비식별 요약입니다. 모든 자료는 이 기기에만 저장됩니다.</div></div></div>';
    return html;
  }
  html += '<div class="card tight"><div class="row">' +
    badge('blue', '행사 ' + st.events.length) +
    badge(sum.lateWarn ? 'red' : 'gray', '기한 미준수 ' + sum.lateCount + '건') +
    badge('gray', '예산 ' + fmtNum(sum.budgetTotalAll) + ' · 지출 ' + fmtNum(sum.closingTotalAll)) +
    '<span class="spacer"></span>' + (canEdit() ? '<button class="btn sm primary" onclick="App.openNewEvent()">＋ 새 행사</button>' : '') + '</div></div>';
  st.events.forEach(ev => {
    const e = summarizeEvent(ev);
    const stTone = ev.status === '종료' ? 'gray' : 'blue';
    html += '<div class="card event-card" data-event-id="' + ev.id + '" onclick="App.openEvent(\'' + ev.id + '\')">' +
      '<div class="row nowrap"><span class="badge ' + stTone + '">' + esc(ev.status || '진행') + '</span><span class="grow t">' + esc(ev.name) + '</span><span class="chev muted">›</span></div>' +
      '<div class="meta">' + fmtDot(ev.startDate) + (ev.endDate && ev.endDate !== ev.startDate ? ' ~ ' + fmtDot(ev.endDate) : '') + ' · ' + esc(mv(ev.place || '')) + '</div>' +
      '<div class="meta">예산 ' + fmtNum(e.budgetTotal) + ' · 집행 ' + fmtNum(e.receiptsSum) + ' · 남음 <b>' + fmtNum(e.remaining) + '원</b></div>' +
      '<div class="deadline-strip">' +
        badge(ddayTone(e.planDeadline, hm), '기획·예산 ' + ddayLabel(e.planDeadline, hm) + ' · ' + fmtMD(e.planDeadline)) +
        badge(ddayTone(e.settlementDeadline, hm), '결산·결과 ' + ddayLabel(e.settlementDeadline, hm) + ' · ' + fmtMD(e.settlementDeadline)) +
        (e.varianceWarn ? badge('yellow', '결산 차이 ' + e.variancePct + '%') : '') +
      '</div></div>';
  });
  return html;
}

/* ---------- 행사 워크스페이스 ---------- */
function stepAttr(key){ return 'data-step="' + key + '"' + (ui.openSteps.has(key) ? ' open' : '') + ' ontoggle="App.onToggle(this)"'; }
function statusButtons(doc){
  if (!doc) return '';
  let h = '<button class="btn sm primary" onclick="App.setDocStatus(\'' + doc.id + '\',\'승인\')">승인됨 1탭</button>';
  h += '<button class="btn sm" onclick="App.setDocStatus(\'' + doc.id + '\',\'미제출\')">미제출</button>';
  h += '<button class="btn sm danger" onclick="App.setDocStatus(\'' + doc.id + '\',\'취소\')">취소</button>';
  return h;
}
function docHead(ev, kind, doc){
  if (!doc) return canEdit() ? '<div class="row"><span class="muted small">아직 없습니다.</span><button class="btn sm primary" onclick="App.ensureDoc(\'' + ev.id + '\',\'' + kind + '\')">＋ ' + kind + ' 만들기</button></div>' : '<div class="row"><span class="muted small">아직 없습니다.</span></div>';
  const e = evalDoc(ev, doc);
  const hm = holidayMap(st.rulepack);
  const ro = canEdit() ? '' : ' disabled';
  return '<div class="row" style="margin-bottom:6px">' + badge(e.tone, e.status === '기한미준수' ? '기한 미준수' : e.label) + badge(ddayTone(e.deadline, hm), '기한 ' + fmtFull(e.deadline) + ' 23:59 · ' + ddayLabel(e.deadline, hm)) + '</div>' +
    '<span class="fname">' + esc(stdPath(ev, kind)) + '</span>' +
    '<div class="row" style="margin:6px 0">' +
      '<label class="f" style="max-width:170px"><span>발신일</span><input type="date" data-ent="doc" data-id="' + doc.id + '" data-field="submittedAt" value="' + (doc.submittedAt || '') + '"' + ro + ' onchange="App.onFieldChange(this)"></label>' +
      (canEdit() ? '<div class="row" style="align-items:flex-end;padding-bottom:2px">' + statusButtons(doc) + '</div>' : '') +
    '</div>' +
    '<div class="tiny muted">발신일이 기한을 넘으면 자동으로 🔴 표시돼요.</div>';
}
function docGroupsEditor(doc, kindLabel){
  const groups = (doc.payload && doc.payload.expenseItems) || [];
  const ro = canEdit() ? '' : ' disabled';
  let h = '';
  groups.forEach((g, gi) => {
    h += '<div class="group">' +
      '<div class="row nowrap" style="margin-bottom:4px">' +
        '<input type="text" placeholder="구매처" value="' + esc(mv(g.vendor || '')) + '" data-ent="docgrp" data-doc="' + doc.id + '" data-g="' + gi + '" data-f="vendor"' + ro + ' oninput="App.onFieldInput(this)">' +
        '<input type="text" placeholder="지출 내용" value="' + esc(mv(g.content || '')) + '" data-ent="docgrp" data-doc="' + doc.id + '" data-g="' + gi + '" data-f="content"' + ro + ' oninput="App.onFieldInput(this)">' +
        (canEdit() ? '<button class="btn sm ghost" onclick="App.delGroup(\'' + doc.id + '\',' + gi + ')">✕</button>' : '') +
      '</div>' +
      (g.lines || []).map((l, li) => lineRowHTML('docline', doc.id, gi, li, l)).join('') +
      (canEdit() ? '<div class="row" style="margin-top:4px"><button class="btn sm" onclick="App.addLine(\'' + doc.id + '\',' + gi + ')">＋ 품목</button>' : '<div class="row" style="margin-top:4px">') +
        '<span class="muted small" data-live="grpTotal:' + doc.id + ':' + gi + '">소계 ' + fmtNum(groupTotal(g)) + '</span></div>' +
    '</div>';
  });
  h += '<div class="row">' + (canEdit() ? '<button class="btn sm" onclick="App.addGroup(\'' + doc.id + '\')">＋ 구매처</button>' : '') +
    '<span class="spacer"></span><span class="muted small">' + kindLabel + ' 지출 합계</span><b data-live="docTotal:' + doc.id + '">' + fmtNum(docAmount(doc)) + '원</b></div>';
  return h;
}
function lineRowHTML(ent, ownerId, gi, li, l){
  const reasons = st.rulepack.ledger.expenseReasons || ['일반', '할인', '수수료'];
  const amt = (Number(l.unit) || 0) * (Number(l.qty) || 0);
  const ro = canEdit() ? '' : ' disabled';
  const attrs = 'data-ent="' + ent + '" ' + (ent === 'docline' ? 'data-doc' : 'data-rc') + '="' + ownerId + '" data-g="' + gi + '" data-i="' + li + '"';
  return '<div class="line-item">' +
    '<select ' + attrs + ' data-f="reason"' + ro + ' onchange="App.onLineChange(this)">' + reasons.map(r => '<option' + (r === (l.reason || '일반') ? ' selected' : '') + '>' + r + '</option>').join('') + '</select>' +
    '<input class="item" type="text" placeholder="품목" value="' + esc(mv(l.item || '')) + '" ' + attrs + ' data-f="item"' + ro + ' oninput="App.onLineInput(this)">' +
    '<input class="unit" type="number" inputmode="numeric" placeholder="단가" value="' + (l.unit === undefined ? '' : l.unit) + '" ' + attrs + ' data-f="unit"' + ro + ' oninput="App.onLineInput(this)">' +
    '<input class="qty" type="number" inputmode="numeric" placeholder="수량" value="' + (l.qty === undefined ? '' : l.qty) + '" ' + attrs + ' data-f="qty"' + ro + ' oninput="App.onLineInput(this)">' +
    '<span class="amt">' + fmtNum(amt) + '</span>' +
    (canEdit() ? '<button class="x" onclick="App.delLine(\'' + ownerId + '\',' + gi + ',' + li + ',\'' + ent + '\')">✕</button>' : '') + '</div>';
}

function receiptFormHTML(r, ev){
  const rp = st.rulepack;
  const reqFields = r.isSimple ? rp.receipts.requiredSimpleFields : rp.receipts.requiredCardFields;
  const payTypes = rp.ledger.paymentTypes || ['계좌이체', '카드결제', '현금결제'];
  const kinds = ['카드', '간이', '이체확인서'];
  return '<div class="group" id="receiptForm" style="border-color:var(--accent)">' +
    '<div class="row" style="margin-bottom:6px"><b>영수증 ' + (ui.isNewReceipt === r.id ? '등록' : '수정') + '</b><span class="badge blue">' + esc(r.receiptNo) + '</span><span class="spacer"></span><button class="btn sm" onclick="App.closeReceiptForm()">닫기</button></div>' +
    '<div class="grid2">' +
      '<label class="f"><span>결제일</span><input type="date" data-ent="rc" data-id="' + r.id + '" data-field="paidDate" value="' + (r.paidDate || '') + '" onchange="App.onReceiptDate(this)"></label>' +
      '<label class="f"><span>영수증 번호 (자동 채번 MM-DD-NN)</span><input type="text" data-ent="rc" data-id="' + r.id + '" data-field="receiptNo" value="' + esc(r.receiptNo || '') + '" oninput="App.onRcInput(this)"></label>' +
      '<label class="f"><span>구매처(상호명)</span><input type="text" placeholder="예: 불낙 명가 해운동 본점" data-ent="rc" data-id="' + r.id + '" data-field="merchant" value="' + esc(r.merchant || '') + '" oninput="App.onRcInput(this)"></label>' +
      '<label class="f"><span>내용</span><input type="text" placeholder="예: 식사" data-ent="rc" data-id="' + r.id + '" data-field="content" value="' + esc(r.content || '') + '" oninput="App.onRcInput(this)"></label>' +
      '<label class="f"><span>거래 금액</span><input type="number" inputmode="numeric" data-ent="rc" data-id="' + r.id + '" data-field="amount" value="' + (r.amount || 0) + '" oninput="App.onRcInput(this)"></label>' +
      '<label class="f"><span>결제 수단</span><select data-ent="rc" data-id="' + r.id + '" data-field="payType" onchange="App.onRcSelect(this)">' + payTypes.map(p => '<option' + (p === r.payType ? ' selected' : '') + '>' + p + '</option>').join('') + '</select></label>' +
      '<label class="f"><span>영수 종류</span><select data-ent="rc" data-id="' + r.id + '" data-field="receiptKind" onchange="App.onRcSelect(this)">' + kinds.map(p => '<option' + (p === r.receiptKind ? ' selected' : '') + '>' + p + '</option>').join('') + '</select></label>' +
      '<label class="f"><span>영수증 날짜(다르면 입력)</span><input type="date" data-ent="rc" data-id="' + r.id + '" data-field="receiptDate" value="' + (r.receiptDate || '') + '" onchange="App.onRcSelect(this)"></label>' +
      '<label class="f"><span>통장 내역(비우면 구매처+번호 자동)</span><input type="text" placeholder="통장과 띄어쓰기·기호까지 동일" data-ent="rc" data-id="' + r.id + '" data-field="bankNote" value="' + esc(r.bankNote || '') + '" oninput="App.onRcInput(this)"></label>' +
      '<label class="f"><span>특이사항 (있으면 통장 내역 뒤 * 자동)</span><input type="text" data-ent="rc" data-id="' + r.id + '" data-field="specialNote" value="' + esc(r.specialNote || '') + '" oninput="App.onRcInput(this)"></label>' +
      '<label class="f"><span>담당 대의원 서명일</span><input type="date" data-ent="rc" data-id="' + r.id + '" data-field="signedAt" value="' + (r.signedAt || '') + '" onchange="App.onRcSelect(this)"></label>' +
    '</div>' +
    '<div class="sub">상세 (구분·품목·단가·수량 — 할인은 차감, 배송비는 수수료)</div>' +
    (r.lines || []).map((l, li) => lineRowHTML('rcline', r.id, 0, li, l)).join('') +
    '<div class="row" style="margin-top:4px"><button class="btn sm" onclick="App.addReceiptLine(\'' + r.id + '\')">＋ 품목</button>' +
      '<span class="spacer"></span><span class="muted small">상세 합계</span><b data-live="rcTotal:' + r.id + '">' + fmtNum(receiptAmountFromLines(r)) + '원</b></div>' +
    '<div class="sub">체크</div>' +
    '<div class="row">' +
      '<label class="checkline"><input type="checkbox" ' + (r.ledgerEntered ? 'checked' : '') + ' onchange="App.toggleRcFlag(\'' + r.id + '\',\'ledgerEntered\')"><span>K-YOULIFE 전자장부 입력 완료</span></label>' +
      '<label class="checkline"><input type="checkbox" ' + (r.isSimple ? 'checked' : '') + ' onchange="App.toggleRcFlag(\'' + r.id + '\',\'isSimple\')"><span>간이영수증</span></label>' +
      '<label class="checkline"><input type="checkbox" ' + (r.hasSimpleSpecSheet ? 'checked' : '') + ' onchange="App.toggleRcFlag(\'' + r.id + '\',\'hasSimpleSpecSheet\')"><span>명세표 첨부(set)</span></label>' +
      '<label class="checkline"><input type="checkbox" ' + (r.damageFlag ? 'checked' : '') + ' onchange="App.toggleRcFlag(\'' + r.id + '\',\'damageFlag\')"><span>영수증 훼손</span></label>' +
      '<label class="checkline"><input type="checkbox" ' + (r.hasTransferProof ? 'checked' : '') + ' onchange="App.toggleRcFlag(\'' + r.id + '\',\'hasTransferProof\')"><span>이체 확인서 첨부</span></label>' +
      '<label class="checkline"><input type="checkbox" ' + (r.lateFlag ? 'checked' : '') + ' onchange="App.toggleRcFlag(\'' + r.id + '\',\'lateFlag\')"><span>기한 미준수(지각 제출)</span></label>' +
    '</div>' +
    '<div class="sub">영수증 필수 항목 (' + reqFields.length + ') <button class="btn sm" onclick="App.checkAllReq(\'' + r.id + '\')">전체 체크</button></div>' +
    '<div class="row">' + reqFields.map(f => '<label class="checkline" style="width:auto"><input type="checkbox" ' + (r.requiredFields && r.requiredFields[f] ? 'checked' : '') + ' onchange="App.toggleReqField(\'' + r.id + '\',\'' + f + '\')"><span>' + esc(f) + '</span></label>').join('') + '</div>' +
    '<div class="sub">영수증 사진 · 보조 증빙 (최대 2장 나란히 · 기기 안에서만 확인)</div>' +
    '<div class="photo-slots">' +
      '<div class="photo-slot" data-photo-slot="1">' +
        '<div class="photo-slot-head"><b>1 · 영수증 사진</b><button class="btn sm" onclick="App.pickPhotoSlot(\'' + r.id + '\',1)">📷 고르기</button></div>' +
        (r.photoThumb ? '<img src="' + r.photoThumb + '" class="photo-thumb" alt="영수증 사진 1">' : '<div class="photo-empty">사진 없음</div>') +
        '<input type="text" placeholder="캡션 1 (예: 배달시 영수증)" data-ent="rc" data-id="' + r.id + '" data-field="caption1" value="' + esc(r.caption1 || '') + '" oninput="App.onRcInput(this)" aria-label="사진 1 캡션">' +
      '</div>' +
      '<div class="photo-slot" data-photo-slot="2">' +
        '<div class="photo-slot-head"><b>2 · 보조 증빙</b><button class="btn sm" onclick="App.pickPhotoSlot(\'' + r.id + '\',2)">📷 고르기</button></div>' +
        (r.photo2Thumb ? '<img src="' + r.photo2Thumb + '" class="photo-thumb" alt="보조 증빙 사진 2">' : '<div class="photo-empty">카드전표·배달주문서·전자영수증</div>') +
        '<input type="text" placeholder="캡션 2 (예: 모바일 영수증)" data-ent="rc" data-id="' + r.id + '" data-field="caption2" value="' + esc(r.caption2 || '') + '" oninput="App.onRcInput(this)" aria-label="사진 2 캡션">' +
      '</div>' +
    '</div>' +
    '<div class="tiny muted" id="photoCheckNote">' + (r.photoCheck ? (r.photoCheck.edge ? '🔴 사진 잘림 — 다시 촬영' : r.photoCheck.blur ? '🟡 사진 흐림 — 전자영수증 추가 첨부 권장' : '🟢 사진 상태 양호') : '사진을 넣으면 잘림·흐림을 배지로 알려 드립니다') + '</div>' +
    '<div class="sub">감사 사전 점검</div>' +
    '<div data-live="rcBadges:' + r.id + '">' + badgeLines(checkReceipt(r, ev)) + '</div>' +
  '</div>';
}

/* ---------- 행사 워크스페이스 (v1.4.0 3단계 다이어트: ① 계획·예산 ② 영수증 ③ 결산) ---------- */
function cleanRuleText(s){ return String(s == null ? '' : s).replace(/\s*\[R-\d+[^\]]*\]/g, ''); }
function cleanBadges(list){ return (list || []).map(b => ({tone: b.tone, text: cleanRuleText(b.text)})); }
function docPairBadge(ev, a, b){
  const docs = [a, b].filter(Boolean);
  if (!docs.length) return badge('gray', '미작성');
  const evals = docs.map(d => evalDoc(ev, d));
  if (evals.some(e => e && (e.late || e.status === '기한미준수' || e.status === '미제출'))) return badge('red', '기한 미준수');
  if (evals.every(e => e && e.status === '승인')) return badge('green', '승인');
  return badge('blue', '작성 중');
}
function viewWorkspace(){
  const ev = eventById(ui.eventId);
  if (!ev) { ui.eventId = null; return viewEvents(); }
  const rp = st.rulepack, hm = holidayMap(rp);
  const s = summarizeEvent(ev);
  const eff = effectiveDocs(ev.id);
  const receipts = st.receipts.filter(r => r.eventId === ev.id).sort((a, b) => (a.paidDate + a.receiptNo).localeCompare(b.paidDate + b.receiptNo));
  const plan = eff['기획안'], budget = eff['예산안'], closing = eff['결산안'], report = eff['결과보고서'];
  const ro = canEdit() ? '' : ' disabled';
  let html = canEdit() ? '' : readOnlyBanner();
  // v1.4.0: 결산안을 아직 안 채웠으면 실제 지출(receiptsSum) 기준으로 차이를 보여 준다(빈 결산안 0원 때문에 -100%로 보이던 것 수정)
  const closingAmt = closing ? docAmount(closing) : 0;
  const hasClosingAmt = !!(closing && closingAmt > 0);
  const cmpTotal = hasClosingAmt ? s.closingTotal : s.receiptsSum;
  const cmpPct = s.budgetTotal > 0 ? round1((cmpTotal - s.budgetTotal) / s.budgetTotal * 100) : 0;
  const cmpWarn = s.budgetTotal > 0 && Math.abs(cmpPct) > Number(rp.budget.varianceWarnPct);

  // 헤더 카드
  const evBadges = [];
  if (cmpWarn) evBadges.push({tone: 'yellow', text: (hasClosingAmt ? '예산 대비 결산 차이 ' : '예산 대비 지출 차이 ') + cmpPct + '% (' + rp.budget.varianceWarnPct + '% 기준 초과)'});
  if (s.planMismatch) evBadges.push({tone: 'yellow', text: '사업계획서 예산 ' + fmtNum(ev.budgetPlanned) + '원 ≠ 예산안 합계 ' + fmtNum(s.budgetTotal) + '원'});
  if (budget && evalDoc(ev, budget).status !== '승인' && receipts.length) evBadges.push({tone: 'red', text: '예산안이 아직 승인되지 않았어요 — 승인 뒤에 학생 회비를 쓰세요'});
  html += '<div class="card ws-head">' +
    '<div class="row nowrap"><button class="btn sm" onclick="App.go(\'events\')">‹ 행사</button><b class="grow ws-name" id="wsName">' + esc(ev.name) + '</b>' + (canEdit() ? '<button class="btn sm" id="btnEditEvent" onclick="App.openEditEvent()" aria-label="행사 정보 수정">✎</button>' : '') + '</div>' +
    '<div class="row" style="margin-top:6px">' +
      badge(ddayTone(s.planDeadline, hm), '계획·예산 ' + fmtFull(s.planDeadline) + ' · ' + ddayLabel(s.planDeadline, hm)) +
      badge(ddayTone(s.settlementDeadline, hm), '결산 ' + fmtFull(s.settlementDeadline) + ' · ' + ddayLabel(s.settlementDeadline, hm)) +
    '</div>' +
    '<div class="total-line" id="wsRemain"><span>예산 ' + fmtNum(s.budgetTotal) + ' − 지출 ' + fmtNum(s.receiptsSum) + ' =</span><b>남은 예산 ' + fmtNum(s.remaining) + '원</b></div>' +
    '<div class="row" style="margin-top:6px">' +
      '<button class="btn primary sm" data-copy="next:' + ev.id + '" id="btnCopyNext">📋 K-YOULIFE 복사</button>' +
      (canEdit() ? '<button class="btn sm" onclick="App.newReceipt(\'' + ev.id + '\')" id="btnAddReceipt">＋ 지출</button>' : '') +
      '<button class="btn sm" data-copy="plan:' + ev.id + '">📋 사업계획서</button>' +
    '</div>' +
    (evBadges.length ? badgeLines(evBadges) : '') +
  '</div>';

  const aiKwVal = (ui.aiKeywords && ui.aiKeywords[ev.id]) || '';

  // ① 계획·예산 (기획안 + 예산안 통합)
  html += '<details class="step" ' + stepAttr('plan') + '><summary><span class="num">1</span><span class="name">계획·예산</span>' +
    docPairBadge(ev, plan, budget) +
    '<span class="sumline" data-live-step="plan">' + (budget ? fmtNum(docAmount(budget)) + '원' : (Number(ev.budgetPlanned) ? fmtNum(ev.budgetPlanned) + '원(계획)' : '')) + ' · 기한 ' + fmtMD(s.planDeadline) + '</span><span class="chev">▾</span></summary><div class="body">' +
    '<div class="sub">① 기획안 · 사업 내용</div>' +
    docHead(ev, '기획안', plan) +
    '<div class="grid2" style="margin-top:6px">' +
      '<label class="f"><span>행사 장소</span><input type="text" data-ent="ev" data-id="' + ev.id + '" data-field="place" value="' + esc(mv(ev.place || '')) + '"' + ro + ' oninput="App.onFieldInput(this)"></label>' +
      '<label class="f"><span>대상 인원</span><input type="text" data-ent="ev" data-id="' + ev.id + '" data-field="audience" value="' + esc(mv(ev.audience || '')) + '"' + ro + ' oninput="App.onFieldInput(this)"></label>' +
    '</div>' +
    '<div class="grid3" style="margin-top:6px">' +
      '<label class="f"><span>시작일</span><input type="date" data-ent="ev" data-id="' + ev.id + '" data-field="startDate" value="' + (ev.startDate || '') + '"' + ro + ' onchange="App.onFieldChange(this)"></label>' +
      '<label class="f"><span>종료일</span><input type="date" data-ent="ev" data-id="' + ev.id + '" data-field="endDate" value="' + (ev.endDate || '') + '"' + ro + ' onchange="App.onFieldChange(this)"></label>' +
      '<label class="f"><span>예산 (원)</span><input type="number" inputmode="numeric" data-ent="ev" data-id="' + ev.id + '" data-field="budgetPlanned" value="' + (Number(ev.budgetPlanned) || 0) + '"' + ro + ' oninput="App.onFieldInput(this)"></label>' +
    '</div>' +
    '<label class="f" style="margin-top:6px"><span>목적 및 취지 (K-YOULIFE 사업 내용)</span><textarea id="wsPurpose" data-ent="ev" data-id="' + ev.id + '" data-field="purpose"' + ro + ' oninput="App.onFieldInput(this)" rows="4" placeholder="이 행사는 무엇을 위해, 누구와, 어떻게 하나요?">' + esc(mv(ev.purpose || '')) + '</textarea></label>' +
    '<details class="fold mini-fold" id="aiPlanFold"><summary>✨ 추천글 도우미 (템플릿 · AI)</summary><div class="body">' +
      '<div class="row ai-plan-bar">' +
        '<button class="btn sm" id="btnAiPlanTemplate" onclick="App.aiPlanTemplate()"' + ro + '>📝 기본 템플릿 채우기</button>' +
        '<button class="btn sm" id="btnAiPlanPrompt" onclick="App.aiPlanPromptCopy()">📋 AI 프롬프트 복사</button>' +
      '</div>' +
      '<div class="row" style="margin-top:6px">' +
        '<button class="btn sm" id="btnAiPlanGemini" onclick="App.aiPlanGemini()"' + ro + '>✨ Gemini 추천글</button>' +
        '<input type="text" id="aiPlanKeywords" class="grow" placeholder="키워드 (선택 · 예: 친목, 지역상권)" value="' + esc(aiKwVal) + '"' + ro + ' oninput="App.onAiKeywords(this)">' +
      '</div>' +
      '<div id="aiPlanBox" class="ai-plan-box hidden"></div>' +
    '</div></details>' +
    (plan || budget ? '<div class="row copy-row" style="margin-top:8px">' +
      (plan ? '<button class="btn sm" data-copy="doc:' + plan.id + '">📋 기획안 복사</button>' : '') +
      (budget ? '<button class="btn sm" data-copy="doc:' + budget.id + '">📋 예산안 복사</button>' : '') +
      '<button class="btn sm" data-copy="approval:' + (budget || plan).id + '">📋 승인 요청 문구</button>' +
      '</div>' : '') +
    '<div class="sub" style="margin-top:10px">② 예산안 — 항목별 예산</div>' +
    docHead(ev, '예산안', budget) +
    (budget ? docGroupsEditor(budget, '예산안') : '<div class="muted small">예산안을 만들면 여기에 구매처·품목별 예산을 적습니다.</div>') +
    '</div></details>';

  // ② 영수증
  const receiptsSum = receipts.reduce((a, r) => a + (Number(r.amount) || 0), 0);
  const unsigned = receipts.filter(r => !r.signedAt).length;
  const noLedger = receipts.filter(r => !r.ledgerEntered).length;
  html += '<details class="step" ' + stepAttr('receipt') + '><summary><span class="num">2</span><span class="name">영수증</span>' +
    badge(receipts.length ? 'blue' : 'gray', receipts.length ? receipts.length + '건 · ' + fmtNum(receiptsSum) + '원' : '없음') +
    '<span class="sumline" data-live-step="receipt">' + (receipts.length ? '서명 남음 ' + unsigned + ' · 장부 미입력 ' + noLedger : '아직 등록한 영수증이 없어요') + '</span><span class="chev">▾</span></summary><div class="body">' +
    '<div class="row" style="margin-bottom:6px">' + (canEdit() ? '<button class="btn sm primary" id="btnAddReceipt2" onclick="App.newReceipt(\'' + ev.id + '\')">＋ 지출 등록</button>' : '') +
      '<span class="fname">' + esc(stdPath(ev, '영수증')) + '</span></div>' +
    (canEdit() && ui.editingReceipt && receiptById(ui.editingReceipt) ? receiptFormHTML(receiptById(ui.editingReceipt), ev) : '');
  if (!receipts.length && !ui.editingReceipt) html += (canEdit() ? '<div class="muted small">＋ 지출 등록을 누르면 오늘 날짜로 영수증 번호가 자동으로 붙고 전자장부에 함께 기록돼요.</div>' : '<div class="muted small">등록된 영수증이 없습니다.</div>');
  receipts.forEach(r => {
    const row = st.ledger.find(l => l.receiptId === r.id);
    const signDue = receiptSignDeadline(r);
    const cb = checkReceipt(r, ev);
    const bad = cb.filter(b => b.tone !== 'green');
    const kyDoneR = isKYoulifeDoneReceipt(r);
    const kyR = kYoulifeState(r.paidDate, kyDoneR);
    html += '<div class="group receipt-card" data-receipt-id="' + r.id + '">' +
      '<div class="row nowrap"><span class="badge blue mono">' + esc(r.receiptNo || '번호 없음') + '</span>' +
        '<b class="grow rc-merchant">' + esc(mv(r.merchant || '(구매처 없음)')) + '</b>' +
        '<b class="mono">' + fmtNum(r.amount) + '원</b>' +
        (canEdit() ? '<button class="btn sm" onclick="App.editReceipt(\'' + r.id + '\')" aria-label="영수증 편집">✎</button>' : '') + '</div>' +
      '<div class="meta">' + (r.paidDate || '') + ' · ' + esc(r.payType || '') + ' · 서명 ' + (r.signedAt ? '✓ ' + r.signedAt : '아직 (기한 ' + fmtMD(signDue) + ')') + ' · 장부 ' + (r.ledgerEntered ? '✓ 입력됨' : '아직') + (r.specialNote ? ' · 특이사항 *' : '') + '</div>' +
      (bad.length ? '<div class="badge-list" data-live="rcBadges:' + r.id + '">' + badgeLines(cleanBadges(bad)) + '</div>' : '<div class="ok-line" data-live="rcBadges:' + r.id + '">🟢 확인할 것이 없어요</div>') +
      '<div class="row ky-receipt-row" data-ky-receipt="' + r.id + '" style="margin-top:4px">' +
        (canEdit() ? '<button class="ky-chk' + (kyDoneR ? ' on' : '') + '" data-ky-receipt-toggle="' + r.id + '" onclick="App.toggleKYoulifeReceipt(\'' + r.id + '\')" title="K-YOULIFE 입력 완료 1탭">' + (kyDoneR ? '☑' : '☐') + '</button><span class="tiny muted">K-YOULIFE 입력 완료</span>' : '') +
        '<span class="badge ' + kyR.tone + '" data-ky-receipt-badge="' + r.id + '">' + esc(cleanRuleText(kyR.text)) + '</span>' +
      '</div>' +
      '<div class="row" style="margin-top:4px">' +
        (row ? '<button class="btn sm" data-copy="ledger:' + row.id + '">📋 전자장부 복사</button>' : '') +
        (canEdit() ? '<button class="btn sm" onclick="App.editReceipt(\'' + r.id + '\')">✎ 편집</button>' : '') +
        (canDelete() ? '<button class="btn sm danger" onclick="App.deleteReceipt(\'' + r.id + '\')">삭제</button>' : '') +
      '</div></div>';
  });
  html += '</div></details>';

  // ③ 결산 (자동 합계 + 결산안 + 결과보고서 + 엑셀/A4 인쇄)
  const varTone = cmpWarn ? 'yellow' : (s.budgetTotal ? 'green' : 'gray');
  const maxE = Number(rp.documents.resultPhotos.event) || 4, maxI = Number(rp.documents.resultPhotos.items) || 20;
  const pe = report ? Number(report.photosEvent) || 0 : 0, pi = report ? Number(report.photosItems) || 0 : 0;
  let photoNote = '';
  if (report) {
    if (pe > maxE || pi > maxI) photoNote = '<div class="warn-line">사진이 너무 많아요 — 결과보고서를 더 적어 주세요 (행사 ' + pe + '/' + maxE + ' · 물품 ' + pi + '/' + maxI + ')</div>';
    else photoNote = '<div class="ok-line">🟢 사진 ' + pe + '/' + maxE + ' · ' + pi + '/' + maxI + ' — 알맞아요</div>';
  }
  html += '<details class="step" ' + stepAttr('closing') + '><summary><span class="num">3</span><span class="name">결산</span>' +
    docPairBadge(ev, closing, report) +
    '<span class="sumline" data-live-step="closing">' + (s.budgetTotal ? '지출 ' + fmtNum(s.receiptsSum) + '원 · 차이 ' + (cmpPct > 0 ? '+' : '') + cmpPct + '%' : '') + '</span><span class="chev">▾</span></summary><div class="body">' +
    '<div class="ws-summary">' +
      '<div class="ws-sum-box"><span>예산</span><b>' + fmtNum(s.budgetTotal) + '</b></div>' +
      '<div class="ws-sum-box"><span>지출</span><b>' + fmtNum(s.receiptsSum) + '</b></div>' +
      '<div class="ws-sum-box remain"><span>남은 금액</span><b>' + fmtNum(s.remaining) + '</b></div>' +
    '</div>' +
    '<div class="row" style="margin:2px 0 6px">' + badge(varTone, s.budgetTotal ? ('예산 대비 ' + (cmpPct > 0 ? '+' : '') + cmpPct + '%' + (cmpWarn ? ' · 차이 큼' : ' · 괜찮음')) : '예산안 없음') +
      badge('gray', '영수증 ' + receipts.length + '건 · ' + fmtNum(receiptsSum) + '원') + '</div>' +
    '<div class="sub">① 결산안</div>' +
    docHead(ev, '결산안', closing) +
    (closing ? '<div class="row" style="margin:6px 0">' + (canEdit() ? '<button class="btn sm" onclick="App.buildClosingFromReceipts(\'' + closing.id + '\')">영수증 순서로 결산안 채우기</button>' : '') + '<span class="muted tiny">통장·영수증 순서 그대로</span></div>' + docGroupsEditor(closing, '결산안') : '<div class="muted small">결산안을 만들면 영수증 순서대로 자동으로 채울 수 있어요.</div>') +
    (closing ? '<div class="row" style="margin-top:6px"><button class="btn sm" data-copy="doc:' + closing.id + '">📋 결산안 복사</button></div>' : '') +
    '<div class="sub" style="margin-top:10px">② 결과보고서</div>' +
    docHead(ev, '결과보고서', report) +
    (report ? '<div class="grid2" style="margin-top:6px">' +
      '<label class="f"><span>행사 사진 (' + pe + '/' + maxE + ')</span><input type="number" min="0" data-ent="doc" data-id="' + report.id + '" data-field="photosEvent" value="' + pe + '"' + ro + ' oninput="App.onFieldInput(this)" onchange="App.rerender()"></label>' +
      '<label class="f"><span>물품 사진 (' + pi + '/' + maxI + ')</span><input type="number" min="0" data-ent="doc" data-id="' + report.id + '" data-field="photosItems" value="' + pi + '"' + ro + ' oninput="App.onFieldInput(this)" onchange="App.rerender()"></label></div>' +
      photoNote +
      '<div class="row" style="margin-top:6px"><button class="btn sm" data-copy="doc:' + report.id + '">📋 결과보고서 복사</button></div>' : '') +
    '<div class="sub" style="margin-top:10px">③ 내보내기 · 인쇄</div>' +
    '<div class="row ws-export-row">' +
      '<button class="btn sm primary" id="btnWsExportCsv" onclick="App.exportCsv(false)"' + (canEdit() ? '' : ' disabled') + '>📊 엑셀(CSV)</button>' +
      '<button class="btn sm" id="btnWsExportCsvMasked" onclick="App.exportCsv(true)">🔒 마스킹 엑셀(CSV)</button>' +
      '<button class="btn sm" id="btnWsPrintReceipts" onclick="App.openPrintChooser()">🖨 영수증 A4 인쇄</button>' +
    '</div>' +
    '</div></details>';

  // 확인·승인 코멘트는 접힌 한 줄로
  const cCount = (st.comments || []).filter(c => c.eventId === ev.id).length;
  html += '<details class="fold" id="foldComments"' + foldAttr('comments') + '><summary>💬 확인·승인 코멘트 (' + cCount + ')</summary><div class="body">' +
    commentCardHTML(ev) + '</div></details>';
  return html;
}

/* ---------- 할 일 (v1.4.0 다이어트: ① 다가오는 마감 ② 내 할 일 추가 — 규칙 코드 숨김) ---------- */
function allTasks(){
  const list = [];
  const rp = st.rulepack, hm = holidayMap(rp);
  st.events.forEach(ev => {
    const eff = effectiveDocs(ev.id);
    const preDue = calcDeadlineDate(ev.startDate, rp.deadlines.plan_budget, hm);
    const postDue = calcDeadlineDate(ev.endDate, rp.deadlines.settlement_report, hm);
    const preDone = !!(eff['기획안'] && eff['기획안'].submittedAt && eff['예산안'] && eff['예산안'].submittedAt);
    const postDone = !!(eff['결산안'] && eff['결산안'].submittedAt && eff['결과보고서'] && eff['결과보고서'].submittedAt);
    list.push({key: ev.id + ':pre', eventId: ev.id, step: 'plan', what: '기획안·예산안 제출', title: ev.name + ' — 기획안·예산안 제출', dueDate: preDue, ruleId: 'R-01', done: preDone || !!st.taskDone[ev.id + ':pre'], src: preDone});
    list.push({key: ev.id + ':post', eventId: ev.id, step: 'closing', what: '결산안·결과보고서 제출', title: ev.name + ' — 결산안·결과보고서 제출', dueDate: postDue, ruleId: 'R-02', done: postDone || !!st.taskDone[ev.id + ':post'], src: postDone});
    list.push({key: ev.id + ':update', eventId: ev.id, step: 'plan', what: '사업 계획서 최신화', title: ev.name + ' — 사업 계획서 최신화', dueDate: calcDeadlineDate(ev.endDate, rp.deadlines.plan_update, hm), ruleId: 'R-03', done: !!st.taskDone[ev.id + ':update'], src: false});
    st.receipts.filter(r => r.eventId === ev.id).forEach(r => {
      list.push({key: r.id + ':sign', eventId: ev.id, step: 'receipt', what: '영수증 서명 받기 · ' + (r.receiptNo || '') + ' ' + (r.merchant || ''), title: '영수증 서명 받기 · ' + r.receiptNo + ' ' + (r.merchant || ''), dueDate: calcDeadlineDate(r.paidDate, rp.deadlines.receipt_sign, hm), ruleId: 'R-05', done: !!r.signedAt || !!st.taskDone[r.id + ':sign'], src: !!r.signedAt});
      list.push({key: r.id + ':ledger', eventId: ev.id, step: 'receipt', what: 'K-YOULIFE 전자장부 입력 · ' + (r.receiptNo || '') + ' ' + (r.merchant || ''), title: '전자장부 입력 · ' + r.receiptNo + ' ' + (r.merchant || ''), dueDate: calcDeadlineDate(r.paidDate, rp.deadlines.ledger_entry, hm), ruleId: 'R-05', done: !!r.ledgerEntered || !!st.taskDone[r.id + ':ledger'], src: !!r.ledgerEntered});
      if (r.specialNote) list.push({key: r.id + ':special', eventId: ev.id, step: 'receipt', what: '특이사항 상세 페이지 인쇄 · ' + (r.receiptNo || ''), title: '특이사항 상세 페이지 인쇄 필요 · ' + r.receiptNo, dueDate: postDue, ruleId: 'R-21', done: !!st.taskDone[r.id + ':special'], src: false});
    });
  });
  st.tasks.forEach(t => list.push({key: t.id, eventId: t.eventId || null, step: null, what: t.title, title: t.title, dueDate: t.dueDate, ruleId: '수동', done: !!t.done, src: false, manual: true}));
  list.forEach(t => { const e = t.eventId ? eventById(t.eventId) : null; t.eventName = e ? e.name : ''; });
  return list;
}
function kyShortBadge(it){
  const label = it.state === 'over' ? '기한 지남' : (it.state === 'today' ? '오늘 마감' : (it.state === 'soon' ? '마감 임박' : (it.state === 'ok' ? '여유' : '확인')));
  return badge(it.tone, label);
}
function taskRowHTML(t, hm){
  const tone = t.done ? 'gray' : (t.dueDate < todayStr() ? 'red' : ((businessDaysUntil(t.dueDate, hm) !== null && businessDaysUntil(t.dueDate, hm) <= 2) ? 'yellow' : 'blue'));
  const label = t.done ? '완료' : ddayLabel(t.dueDate, hm);
  const locked = t.done && t.src;
  const chk = (canEdit() && !locked)
    ? '<button class="chk" data-task-chk="' + esc(t.key) + '" onclick="App.toggleTask(\'' + esc(t.key) + '\')" aria-label="' + (t.done ? '완료 취소' : '완료로 표시') + '">' + (t.done ? '✓' : '') + '</button>'
    : '<span class="chk" data-task-chk="' + esc(t.key) + '" aria-disabled="true">' + (t.done ? '✓' : '') + '</span>';
  const what = t.what || t.title;
  const inner = '<span class="task-what">' + esc(what) + '</span>' + (t.eventName ? '<span class="task-where">' + esc(t.eventName) + '</span>' : '');
  const title = t.eventId ? '<button class="tt" onclick="App.openTask(\'' + esc(t.key) + '\')">' + inner + '</button>' : '<div class="tt">' + inner + '</div>';
  const del = (t.manual && canEdit()) ? '<button class="task-del" data-task-del="' + esc(t.key) + '" onclick="App.deleteTask(\'' + esc(t.key) + '\')" aria-label="할 일 삭제" title="할 일 삭제">✕</button>' : '';
  return '<div class="task' + (t.done ? ' done' : '') + '" data-task-key="' + esc(t.key) + '">' + chk + title +
    '<span class="due">' + fmtMD(t.dueDate) + '(' + DOW_KR[dow(t.dueDate)] + ') ' + badge(tone, label) + '</span>' + del + '</div>';
}
function viewTasks(){
  const hm = holidayMap(st.rulepack), today = todayStr();
  const tasks = allTasks();
  const open = tasks.filter(t => !t.manual && !t.done).sort((a, b) => String(a.dueDate).localeCompare(String(b.dueDate)));
  const done = tasks.filter(t => !t.manual && t.done).sort((a, b) => String(b.dueDate).localeCompare(String(a.dueDate)));
  const mine = tasks.filter(t => t.manual);
  const kys = kYoulifeSummary();
  const kyOrder = { over: 0, today: 1, soon: 2, ok: 3, none: 4 };
  const kyPending = kys.items.filter(x => !x.done).slice().sort((a, b) => (kyOrder[a.state] - kyOrder[b.state]) || String(a.deadline || '').localeCompare(String(b.deadline || '')) || ((Number(a.row.seq) || 0) - (Number(b.row.seq) || 0)));
  let html = canEdit() ? '' : readOnlyBanner();

  // ① 다가오는 마감
  html += '<h2 class="sec" id="secUpcoming">다가오는 마감</h2><div class="card task-card" id="upcomingCard">';
  if (open.length) html += open.map(t => taskRowHTML(t, hm)).join('');
  else html += '<div class="empty task-empty">🎉 지금 챙길 마감이 없어요.</div>';
  if (kyPending.length) {
    html += '<div class="ky-summary-row" id="kyPendingSummary">' +
      '<span class="ky-ico">📒</span>' +
      '<div class="grow"><div class="task-what">K-YOULIFE 전자장부에 아직 입력하지 않은 항목 ' + kyPending.length + '건</div>' +
      '<div class="task-where">기한 지남 ' + kys.red + '건' + (kys.yellow ? ' · 오늘/임박 ' + kys.yellow + '건' : '') + ' — 아래에서 펼쳐 ☐를 누르면 완료돼요</div></div>' +
      badge(kys.red ? 'red' : (kys.yellow ? 'yellow' : 'green'), '대기 ' + kyPending.length + '건') +
      '</div>';
    html += '<details class="fold mini-fold" id="foldKyPending"><summary>K-YOULIFE 입력 대기 목록 (' + kyPending.length + '건)</summary><div class="body">' +
      kyPending.map(it => { const r = it.row;
        return '<div class="ky-item" data-ky-item="' + esc(r.id) + '">' +
          (canEdit() ? '<button class="ky-chk" data-ky-toggle="' + esc(r.id) + '" onclick="App.toggleKYoulife(\'' + esc(r.id) + '\')" title="K-YOULIFE 입력 완료 1탭">☐</button>' : '') +
          '<span class="grow tiny muted ky-item-note">' + esc(r.date || '') + ' · ' + esc(mv(r.bankNote || r.category || '')) + '</span>' +
          '<b class="mono tiny">' + fmtNum(r.amount) + '</b>' + kyShortBadge(it) + '</div>'; }).join('') +
      '</div></details>';
  }
  html += '</div>';
  if (done.length) html += '<details class="fold" id="foldDoneTasks"' + foldAttr('donetasks') + '><summary>완료한 마감 (' + done.length + ')</summary><div class="body">' + done.slice(0, 60).map(t => taskRowHTML(t, hm)).join('') + '</div></details>';

  // ② 내 할 일 추가
  html += '<h2 class="sec" id="secMyTasks">내 할 일 추가</h2><div class="card" id="myTaskCard">';
  if (canEdit()) html += '<div class="row task-add-row"><input type="text" id="newTaskTitle" class="grow" placeholder="할 일을 적어 주세요" onkeydown="if(event.key===\'Enter\'){App.addTask();}"><input type="date" id="newTaskDue" value="' + today + '" aria-label="마감일"><button class="btn sm primary" id="btnAddTask" onclick="App.addTask()">＋ 추가</button></div>';
  if (mine.length) html += '<div class="my-task-list">' + mine.slice().sort((a, b) => (Number(a.done) - Number(b.done)) || String(a.dueDate).localeCompare(String(b.dueDate))).map(t => taskRowHTML(t, hm)).join('') + '</div>';
  else html += '<div class="muted small" style="margin-top:6px">' + (canEdit() ? '아직 내가 적은 할 일이 없어요. 위에 적고 [＋ 추가]를 누르면 돼요.' : '적어 둔 할 일이 없어요.') + '</div>';
  if (!canEdit()) html += '<div class="tiny muted" style="margin-top:4px">👁 읽기 전용 — 할 일 추가·완료는 편집자·관리자만 할 수 있어요.</div>';
  html += '</div>';
  return html;
}

/* ---------- 감사 ---------- */
function nextAudit(){ const today = todayStr(); const arr = st.audits.slice().sort((a, b) => a.submitDate.localeCompare(b.submitDate)); return arr.find(a => a.resultDate >= today) || null; }

/* ---------- v1.2.0 전자장부 요약 · 회비 현황 · 수입 입력 · 통장 CSV 대조 ---------- */
function bankReconHTML(){
  const rc = ui.bankRecon;
  if (!rc) return '';
  const c = rc.counts;
  let h = '<div class="bank-recon" id="bankReconBox">' +
    '<div class="row recon-badges">' +
      '<span class="badge green" data-recon-count="match">🟢 일치 ' + c.match + '</span>' +
      '<span class="badge yellow" data-recon-count="amount_diff">🟡 금액 차이 ' + c.amount_diff + '</span>' +
      '<span class="badge red" data-recon-count="bank_only">🔴 통장에만 있음(누락 의심) ' + c.bank_only + '</span>' +
      '<span class="badge gray" data-recon-count="ledger_only">⚪ 장부에만 있음 ' + c.ledger_only + '</span>' +
    '</div>' +
    '<div class="tiny muted">📄 ' + esc(rc.fileName || '통장 CSV') + ' · 장부 ' + rc.ledgerCount + '행 / 통장 ' + rc.bankCount + '건 · 읽기 전용 비교(장부는 바뀌지 않음)</div>';
  if (rc.diffs.length) {
    h += '<div class="sub">🟡 금액 차이</div>' + rc.diffs.map(d => '<div class="tiny warn-line">' + esc(d.date) + ' ' + esc(d.type) + ' · 통장 \'' + esc(mv(d.bankNote) || '(적요 없음)') + '\' — 장부 ' + fmtNum(d.ledgerAmount) + '원 / 통장 ' + fmtNum(d.bankAmount) + '원</div>').join('');
  }
  if (rc.bankOnly.length) {
    h += '<div class="sub">🔴 통장에만 있음 (누락 의심)</div>' + rc.bankOnly.map(b => '<div class="tiny bad-line">' + esc(b.date) + ' ' + esc(b.type) + ' ' + fmtNum(b.amount) + '원 · ' + esc(mv(b.note) || '(적요 없음)') + ' — 장부에 없음</div>').join('');
  }
  if (rc.ledgerOnly.length) {
    h += '<div class="sub">⚪ 장부에만 있음</div>' + rc.ledgerOnly.map(l => '<div class="tiny muted">' + esc(l.date) + ' ' + esc(l.type) + ' ' + fmtNum(l.amount) + '원 · ' + esc(mv(l.note)) + (l.receiptNo && String(l.note || '').indexOf(l.receiptNo) < 0 ? ' (' + esc(l.receiptNo) + ')' : '') + ' — 통장에서 찾지 못함</div>').join('');
  }
  h += '</div>';
  return h;
}
function ledgerSummaryHTML(){
  const lt = ledgerTotals();
  const ltTone = lt.bankMatch === null ? 'gray' : lt.bankMatch ? 'green' : 'red';
  const ltText = lt.bankMatch === null ? '통장 잔액 미입력' : lt.bankMatch ? '통장 잔액과 일치' : '통장 잔액과 불일치';
  let h = '<div class="card" id="ledgerCard">' +
    '<div class="row" style="margin-bottom:4px"><b>📒 전자장부 요약</b>' +
      badge('blue', '수입 ' + fmtNum(lt.income)) + badge('red', '지출 ' + fmtNum(lt.expense)) + badge('green', '잔액 ' + fmtNum(lt.balance)) + badge(ltTone, ltText) + badge('gray', lt.rows + '행') +
    '</div>' +
    '<div class="row csv-btn-row" style="margin:6px 0">' +
      (canEdit() ? '<button class="btn sm primary" id="btnExportCsv" onclick="App.exportCsv(false)">📊 엑셀(CSV) 내보내기</button>' : '') +
      '<button class="btn sm" id="btnExportCsvMasked" onclick="App.exportCsv(true)">🔒 마스킹 엑셀(CSV) 내보내기</button>' +
      '<button class="btn sm" id="btnExportBudgetCsv" onclick="App.exportBudgetCsv()">📊 예산 배분표 CSV</button>' +
    '</div>' +
    '<div class="row">' +
      '<button class="btn sm" id="btnBankCsv" onclick="App.pickBankCsv()">🏦 통장 CSV 불러오기</button>' +
      '<span class="tiny muted">은행 CSV(거래일·적요·입금·출금·잔액)를 장부와 1:1 대조합니다.</span>' +
    '</div>' +
    bankReconHTML() +
    '</div>';
  h += kYoulifeCardHTML();
  h += duesCardHTML();
  h += specialBudgetCardHTML();
  h += allocationCardHTML();
  h += presetEventsCardHTML();
  h += incomeFormHTML();
  h += ledgerListHTML();
  return h;
}
function kYoulifeCardHTML(){
  const s = kYoulifeSummary();
  const chipTone = s.urgentCount ? (s.red ? 'red' : 'yellow') : 'green';
  const n = Number(st.rulepack.deadlines.ledger_entry.count) || 7;
  let h = '<div class="card tight" id="kyCard">' +
    '<div class="row"><b>⏰ K-YOULIFE 입력 마감 신호등</b>' +
      '<span class="badge ' + chipTone + '" id="kySummaryChip">입력 대기 ' + s.pendingCount + '건 · 임박/초과 ' + s.urgentCount + '건</span>' +
      '<span class="badge green" id="kyGreenChip">🟢 여유 ' + s.green + '</span>' +
      '<span class="badge yellow" id="kyYellowChip">🟡 임박 ' + s.yellow + '</span>' +
      '<span class="badge red" id="kyRedChip">🔴 초과 ' + s.red + '</span>' +
      '<span class="badge gray" id="kyDoneChip">☑ 완료 ' + s.done + '</span>' +
      (canAdmin() ? '<label class="tiny muted" style="display:inline-flex;align-items:center;gap:3px">마감 <input type="number" id="kyBizDaysInput" min="1" max="30" value="' + n + '" style="width:52px;padding:2px 4px;font-size:12px" oninput="App.setKyDeadlineDays(this)"> 영업일 23:29</label>' : '') +
    '</div>' +
    '<div class="tiny muted" style="margin-top:2px" id="kyRuleNote">거래일 포함 ' + n + '영업일 23:29 마감 (주말·공휴일 제외 · 규칙팩에서 변경 시 즉시 재계산) · 모든 수입·지출(전자장부 행·영수증) 적용</div>';
  const pending = s.items.filter(x => !x.done);
  if (!s.items.length) h += '<div class="muted small" style="margin-top:4px">장부 항목이 없습니다.</div>';
  else if (!pending.length) h += '<div class="ok-line" style="margin-top:4px">✓ 입력 대기 항목이 없습니다 — 모두 완료</div>';
  else {
    h += '<details class="fold" id="kyFold"' + foldAttr('kyfold') + '><summary>입력 대기 목록 (' + pending.length + '건 · 급한 순)</summary><div class="body">';
    const order = { over: 0, today: 1, soon: 2, ok: 3, none: 4 };
    pending.slice().sort((a, b) => (order[a.state] - order[b.state]) || String(a.deadline || '').localeCompare(String(b.deadline || '')) || ((Number(a.row.seq) || 0) - (Number(b.row.seq) || 0))).forEach(it => {
      const r = it.row;
      h += '<div class="ky-item" data-ky-item="' + esc(r.id) + '">' +
        (canEdit() ? '<button class="ky-chk" data-ky-toggle="' + esc(r.id) + '" onclick="App.toggleKYoulife(\'' + esc(r.id) + '\')" title="K-YOULIFE 입력 완료 1탭">☐</button>' : '') +
        '<span class="badge ' + it.tone + '" data-ky-item-badge="' + esc(r.id) + '">' + esc(it.text) + '</span>' +
        '<span class="grow tiny muted ky-item-note">' + esc(r.date || '') + ' · ' + esc(r.type || '') + ' · ' + esc(mv(r.bankNote || '')) + '</span>' +
        '<b class="mono tiny">' + fmtNum(r.amount) + '</b>' +
        '</div>';
    });
    h += '</div></details>';
  }
  h += '</div>';
  return h;
}
function duesCardHTML(){
  const ds = duesStatus();
  let h = '<div class="card tight" id="duesCard">' +
    '<div class="row"><b>💰 회비 현황</b>' +
      '<span class="badge blue" id="duesTotalBadge">학생회비 ' + ds.totalCount + '건 · ' + fmtNum(ds.totalSum) + '원</span>' +
      '<span class="badge ' + (ds.lateCount ? 'red' : 'gray') + '" id="duesLateBadge">기한미준수 ' + ds.lateCount + '건</span>' +
      (ds.mismatchCount ? '<span class="badge yellow" id="duesMismatchBadge">🟡 예상 회비 불일치 ' + ds.mismatchCount + '건</span>' : '') +
    '</div>' +
    '<div class="tiny muted" style="margin-top:2px">학번별 건수·합계 · 기한미준수 건수 분리 표시 (개인정보 없음 · 학번 회비는 ④ 설정 → 규칙팩에서 수정)</div>';
  if (!ds.groups.length) h += '<div class="muted small" style="margin-top:4px">아직 등록된 학생회비 수입이 없습니다.</div>';
  ds.groups.forEach(g => {
    h += '<div class="kv dues-row" data-cohort="' + esc(g.cohort) + '"><span>' + esc(g.cohort) + (g.amount !== null ? ' <span class="muted tiny">(' + fmtNum(g.amount) + '원/명)</span>' : '') + '</span>' +
      '<b class="dues-val">' + g.count + '건 · ' + fmtNum(g.sum) + '원 · <span class="badge ' + (g.late ? 'red' : 'gray') + '">기한미준수 ' + g.late + '건</span>' + (g.mismatch ? ' <span class="badge yellow">🟡 ' + g.mismatch + '건</span>' : '') + '</b></div>';
  });
  h += '</div>';
  return h;
}
function incomeFormHTML(){
  if (!canEdit()) return '';
  const cohorts = Object.keys(duesMap());
  const cats = ['학생회비', '이자', '기타'];
  return '<div class="group" id="incomeForm">' +
    '<div class="row" style="margin-bottom:4px"><b>＋ 수입(회비) 입력</b><span class="tiny muted">입학년도 + 성명 → 학년·납부 회비·통장내역 자동 (인원수로 부부·다인 합산)</span></div>' +
    '<div class="grid3">' +
      '<label class="f"><span>거래일자</span><input type="date" id="inDate" value="' + todayStr() + '"></label>' +
      '<label class="f"><span>구분</span><select id="inCategory" onchange="App.onIncomeDraft(\'category\')">' + cats.map(c => '<option>' + c + '</option>').join('') + '</select></label>' +
      '<label class="f"><span>입학년도 (예: 2026 또는 26)</span><input type="text" id="inEntryYear" inputmode="numeric" placeholder="예: 2026 또는 26" oninput="App.onIncomeDraft(\'entry\')"></label>' +
    '</div>' +
    '<div class="grid3" style="margin-top:6px">' +
      '<label class="f"><span>학번 (입학년도로 자동 선택)</span><select id="inCohort" onchange="App.onIncomeDraft(\'cohort\')"><option value="">(선택 없음)</option>' + cohorts.map(c => '<option value="' + esc(c) + '">' + esc(c) + ' · ' + fmtNum(duesMap()[c]) + '원</option>').join('') + '</select></label>' +
      '<label class="f"><span>성명 (입금자명 · 선택 · 마스킹)</span><input type="text" id="inDepositor" placeholder="예: 홍길동" oninput="App.onIncomeDraft(\'name\')"></label>' +
      '<label class="f"><span>인원수 (부부·다인 합산)</span><input type="number" id="inHeadcount" min="1" value="1" inputmode="numeric" oninput="App.onIncomeDraft(\'headcount\')"></label>' +
    '</div>' +
    '<div class="grid3" style="margin-top:6px">' +
      '<label class="f"><span>납부 회비 (거래 금액 · 자동)</span><input type="number" id="inAmount" min="0" inputmode="numeric" placeholder="입학년도 입력 시 자동" oninput="App.onIncomeDraft(\'amount\')"></label>' +
      '<label class="f"><span>통장 내역 (적요 · 자동 제안)</span><input type="text" id="inBankNote" placeholder="예: 26학번 홍길동 학생회비 납부" oninput="App.onIncomeDraft(\'bank\')"></label>' +
      '<label class="f"><span>특이사항 (선택)</span><input type="text" id="inMemo" placeholder="예: 부부 합산 입금"></label>' +
    '</div>' +
    '<div class="row" style="margin-top:6px">' +
      '<span id="inGrade" class="badge gray" data-grade="">학년 —</span>' +
      '<span id="inExpected" class="badge gray" data-expected="">예상 회비 — (입학년도 입력)</span>' +
      '<span id="inWarn" class="badge yellow hidden" data-warn="none">🟡 불일치</span>' +
      '<span class="spacer"></span>' +
      '<label class="checkline" style="border:0;padding:0"><input type="checkbox" id="inLate"><span>기한미준수</span></label>' +
      '<button class="btn sm primary" id="btnAddIncome" onclick="App.addIncome()">＋ 수입 등록</button>' +
    '</div>' +
    '<div class="tiny muted" style="margin-top:4px">예: 입학년도 26 · 성명 홍길동 → 1학년 · 150,000원 · 통장내역 "26학번 홍길동 학생회비 납부" 자동. 인원 2명이면 300,000원. 금액은 수동으로 덮어쓸 수 있고 예상과 다르면 🟡 경고 배지가 뜹니다.</div>' +
    '</div>';
}
function specialBudgetCardHTML(){
  const sb = specialBudgets(), total = specialBudgetTotal(), bs = budgetSummary();
  const ro = canAdmin() ? '' : ' disabled';
  let h = '<div class="card" id="specialBudgetCard">' +
    '<div class="row"><b>🎁 특별예산 편성</b>' +
      '<span class="badge blue" id="specialBudgetTotalBadge">특별예산 합계 ' + fmtNum(total) + '원</span>' +
      '<span class="spacer"></span><span class="tiny muted">목적명 · 인원/수량 · 단가 → 금액 자동</span></div>';
  if (!sb.length) h += '<div class="muted small" style="margin-top:4px">등록된 특별예산이 없습니다.</div>';
  sb.forEach((b, i) => {
    h += '<div class="row special-row" data-sb-index="' + i + '" style="margin-top:4px">' +
      '<input type="text" data-sb="name" data-i="' + i + '" value="' + esc(b.name || '') + '" placeholder="목적명 (예: 과티 제작·배부)"' + ro + ' oninput="App.onSpecialBudget(this)">' +
      '<input type="number" class="sb-count" data-sb="count" data-i="' + i + '" value="' + (Number(b.count) || 0) + '" min="0" inputmode="numeric" placeholder="수량"' + ro + ' oninput="App.onSpecialBudget(this)" aria-label="인원/수량">' +
      '<span class="muted small">×</span>' +
      '<input type="number" class="sb-unit" data-sb="unit" data-i="' + i + '" value="' + (Number(b.unit) || 0) + '" min="0" inputmode="numeric" placeholder="단가"' + ro + ' oninput="App.onSpecialBudget(this)" aria-label="단가">' +
      '<span class="muted small">원</span>' +
      '<b class="sb-amt mono" data-sb-amt="' + i + '">' + fmtNum(specialBudgetAmount(b)) + '원</b>' +
      (canAdmin() ? '<button class="btn sm ghost" onclick="App.delSpecialBudget(' + i + ')">✕</button>' : '') +
      '</div>';
  });
  if (canAdmin()) h += '<div class="row" style="margin-top:4px"><button class="btn sm" id="btnAddSpecialBudget" onclick="App.addSpecialBudget()">＋ 특별예산 추가</button></div>';
  h += '<div class="total-line" id="generalAvailLine" style="margin-top:6px"><span>총 가용 예산 ' + fmtNum(bs.totalAvailable) + ' − 특별예산 ' + fmtNum(bs.special) + ' =</span><b>특별예산 제외 일반 행사 배분 가능액 ' + fmtNum(bs.generalAvailable) + '원</b></div>' +
    '<div class="tiny muted">총 가용 예산 = 이월금 + 올해 수납액(전자장부 수입 합계). 특별예산을 먼저 떼어 낸 뒤 주요 행사에 배분합니다.</div>' +
    '</div>';
  return h;
}
function allocationCardHTML(){
  ensureFreshmanCohort(fiscalYear());
  const al = duesAllocation(), bs = budgetSummary(), bp = budgetPlan();
  const fy = fiscalYear(), sy = studyYears();
  const editRo = canEdit() ? '' : ' disabled';
  const adminRo = canAdmin() ? '' : ' disabled';
  const years = [];
  const y0 = Math.min(2024, fy - 1), y1 = Math.max(2030, fy + 4);
  for (let y = y0; y <= y1; y++) years.push(y);
  let h = '<div class="card" id="allocationCard">' +
    '<div class="row"><b>🎓 학번별 회비 · 연간 배분 계산기</b>' +
      '<span class="badge blue" id="annualTotalBadge">총 연간 가용액 ' + fmtNum(al.annualTotal) + '원</span>' +
    '</div>' +
    '<div class="row" style="margin-top:6px">' +
      '<label class="f" style="max-width:150px;min-width:120px"><span>기준 학년도 (fiscalYear)</span><select id="fiscalYearSelect"' + adminRo + ' onchange="App.onFiscalYear(this)">' + years.map(y => '<option value="' + y + '"' + (y === fy ? ' selected' : '') + '>' + y + '학년도</option>').join('') + '</select></label>' +
      '<label class="f" style="max-width:130px;min-width:100px"><span>재학년수 기준 (÷)</span><input type="number" id="studyYearsInput" min="1" max="10" value="' + sy + '"' + adminRo + ' oninput="App.onStudyYears(this)" onchange="App.onStudyYears(this)"></label>' +
      '<div class="tiny muted grow" style="min-width:180px">학년 = 기준 학년도 − 입학년도 + 1 · <b>졸업(재학년수 ' + sy + ' 초과) 학번은 자동 배분 제외</b> · 신입생 학번(' + pad2(fy % 100) + '학번) 자동 추가(기본 회비 ' + fmtNum(Number(st.rulepack.defaultFreshmanDues) || 150000) + '원)</div>' +
    '</div>' +
    '<div class="alloc-row alloc-head"><span>학번 (학년)</span><span>1인 회비</span><span>인원 수</span><span>학번별 합계</span><span>연간 배분액</span></div>';
  al.rows.forEach(r => {
    h += '<div class="alloc-row' + (r.excluded ? ' alloc-excluded' : '') + '" data-alloc-cohort="' + esc(r.cohort) + '" data-excluded="' + (r.excluded ? '1' : '0') + '">' +
      '<span class="alloc-name">' + esc(r.cohort) + ' <span class="' + (r.excluded ? 'badge red' : 'muted tiny') + ' alloc-grade" data-alloc-grade="' + esc(r.cohort) + '">' + (r.excluded ? esc(r.gradeLabel) : '(' + esc(r.gradeLabel) + ')') + '</span></span>' +
      '<span class="tiny muted">' + fmtNum(r.fee) + '원</span>' +
      '<input type="number" min="0" inputmode="numeric" data-alloc-hc="' + esc(r.cohort) + '" value="' + r.headcount + '"' + editRo + ' oninput="App.onHeadcount(this)" aria-label="' + esc(r.cohort) + ' 인원 수">' +
      '<span data-alloc-total="' + esc(r.cohort) + '" class="mono">' + fmtNum(r.cohortTotal) + '원</span>' +
      '<b data-alloc-annual="' + esc(r.cohort) + '" class="mono">' + (r.excluded ? '제외' : fmtNum(r.annual) + '원') + '</b>' +
      '</div>';
  });
  h += '<div class="row" style="margin-top:6px">' +
    '<label class="f" style="max-width:170px"><span>이월금 (원)</span><input type="number" id="carryoverInput" min="0" inputmode="numeric" value="' + (Number(bp.carryover) || 0) + '"' + editRo + ' oninput="App.onCarryover(this)"></label>' +
    '<div class="grow" id="budgetSummaryLine" style="font-size:13px">이월금 ' + fmtNum(bs.carryover) + ' + 올해 수납액 ' + fmtNum(bs.income) + ' − 특별예산 ' + fmtNum(bs.special) + ' = <b>' + fmtNum(bs.generalAvailable) + '원</b></div>' +
    '</div>' +
    '<div class="tiny muted" style="margin-top:3px">올해 수납액 = 전자장부 수입 합계(' + fmtNum(bs.income) + '원, 자동) · 특별예산 = 특별예산 편성 합계 · 이 값이 주요 행사 배분에 쓸 수 있는 가용 예산입니다.</div>' +
    '</div>';
  return h;
}
function presetEventsCardHTML(){
  const pb = presetBudgetRows(), bs = budgetSummary();
  const remaining = bs.generalAvailable - pb.allocatedTotal;
  const editRo = canEdit() ? '' : ' disabled';
  let h = '<div class="card" id="presetEventsCard">' +
    '<div class="row"><b>🎯 주요 행사 ' + pb.rows.length + '종 예산 배분표</b>' +
      '<span class="badge blue" id="presetAllocBadge">배정 합계 ' + fmtNum(pb.allocatedTotal) + '원</span>' +
      '<span class="badge ' + (remaining < 0 ? 'red' : 'green') + '" id="presetRemainBadge">가용 예산 잔여 ' + fmtNum(remaining) + '원</span>' +
    '</div>' +
    '<div class="tiny muted" style="margin-top:2px">행사별 배정 예산을 입력하면 배정 합계 vs 가용 예산 잔여액이 실시간 반영됩니다. 집행은 전자장부 지출과 자동 연동됩니다.</div>';
  pb.rows.forEach(r => {
    h += '<div class="preset-row" data-preset-name="' + esc(r.name) + '">' +
      '<div class="row nowrap"><b class="grow preset-name">' + esc(r.name) + '</b>' +
        (canEdit() ? (r.hasEvent
          ? '<button class="btn sm" data-preset-open="' + esc(r.name) + '" onclick="App.openPresetEvent(this.dataset.presetOpen)">행사 열기 ›</button>'
          : '<button class="btn sm primary" data-preset-add="' + esc(r.name) + '" onclick="App.addPresetEvent(this.dataset.presetAdd)">＋ 행사 추가</button>') : '') +
      '</div>' +
      '<div class="preset-fields">' +
        '<label class="f"><span>배정 예산 (원)</span><input type="number" min="0" inputmode="numeric" data-preset-alloc="' + esc(r.name) + '" value="' + (r.allocated || 0) + '"' + editRo + ' oninput="App.onPresetAlloc(this)" aria-label="' + esc(r.name) + ' 배정 예산"></label>' +
        '<div class="preset-stat"><span class="muted tiny">집행(전자장부 지출)</span><b class="mono" data-preset-spent="' + esc(r.name) + '">' + fmtNum(r.spent) + '원</b></div>' +
        '<div class="preset-stat"><span class="muted tiny">잔액</span><b class="mono" data-preset-remain="' + esc(r.name) + '">' + fmtNum(r.remaining) + '원</b></div>' +
      '</div>' +
      '</div>';
  });
  h += '<div class="total-line" id="presetSummaryLine" style="margin-top:6px"><span>배정 합계 ' + fmtNum(pb.allocatedTotal) + '원 · 집행 ' + fmtNum(pb.spentTotal) + '원</span><b>가용 예산 잔여 ' + fmtNum(remaining) + '원</b></div>' +
    '</div>';
  return h;
}
function presetEventsEditorHTML(){
  const list = presetEvents();
  const ro = canAdmin() ? '' : ' disabled';
  let h = '<div class="tiny muted" style="margin-bottom:4px">원클릭 행사 추가 버튼에 나오는 주요 행사 이름입니다. 자유롭게 고치고 추가·삭제하세요.</div>';
  list.forEach((name, i) => {
    h += '<div class="row preset-edit-row" data-preset-index="' + i + '" style="margin-bottom:4px">' +
      '<input type="text" data-preset-name-input="' + i + '" value="' + esc(name) + '"' + ro + ' onchange="App.renamePresetEvent(this)" data-old-name="' + esc(name) + '">' +
      (canAdmin() ? '<button class="btn sm ghost" onclick="App.delPresetEvent(' + i + ')">✕</button>' : '') +
      '</div>';
  });
  if (canAdmin()) h += '<div class="row" style="margin-top:4px"><input type="text" id="newPresetName" placeholder="새 행사 이름 (예: 체육대회)"><button class="btn sm primary" id="btnAddPresetEvent" onclick="App.addPresetEventName()">＋ 행사 이름 추가</button></div>';
  return h;
}
function ledgerListHTML(){
  const rows = ledgerSorted();
  if (!rows.length) return '';
  let h = '<details class="fold" id="foldLedger"' + foldAttr('ledger') + '><summary>📒 전자장부 전체 보기 (' + rows.length + '행)</summary><div class="body">';
  rows.forEach((r, i) => {
    const mm = duesMismatch(r);
    const kyDone = isKYoulifeDoneRow(r);
    const ky = kYoulifeState(r.date, kyDone);
    h += '<div class="ledger-row" data-ledger-id="' + esc(r.id) + '">' +
      '<span class="muted tiny mono">' + (i + 1) + '</span>' +
      '<span class="badge ' + (r.type === '수입' ? 'blue' : 'gray') + '">' + esc(r.type || '') + '</span>' +
      '<span class="tiny muted mono">' + esc(r.date || '') + '</span>' +
      (canEdit() ? '<button class="ky-chk' + (kyDone ? ' on' : '') + '" data-ky-ledger-toggle="' + esc(r.id) + '" onclick="App.toggleKYoulife(\'' + esc(r.id) + '\')" title="K-YOULIFE 입력 완료 1탭">' + (kyDone ? '☑' : '☐') + '</button>' : '') +
      '<span class="grow small ledger-note">' + esc(mv(r.bankNote || '')) +
        (r.cohort ? ' <span class="badge blue">' + esc(r.cohort) + (Number(r.headcount) > 1 ? ' ×' + Number(r.headcount) : '') + '</span>' : '') +
        (r.lateFlag ? ' <span class="badge red">기한미준수</span>' : '') +
        (mm ? ' <span class="badge yellow" data-dues-warn="' + esc(r.id) + '">🟡 예상 ' + fmtNum(mm.expected) + '원 불일치</span>' : '') +
      '</span>' +
      '<span class="badge ' + ky.tone + '" data-ky-badge="' + esc(r.id) + '">' + esc(ky.state === 'over' ? '기한 지남' : (ky.state === 'today' ? '오늘 마감' : (ky.state === 'soon' ? '마감 임박' : (ky.state === 'ok' ? '여유' : ky.text)))) + '</span>' +
      '<b class="mono small">' + fmtNum(r.amount) + '</b>' +
      '</div>';
  });
  h += '</div></details>';
  return h;
}


function auditMissingList(){
  const out = [];
  lateItems().forEach(x => {
    const step = x.step || (x.type === '영수증' ? 'receipt' : 'plan');
    out.push({ tone: 'red', kind: x.type === '문서' ? '문서' : x.type, text: x.name, note: (x.date ? '보낸 날 ' + fmtMD(x.date) : '') + (x.deadline ? ' · 기한 ' + fmtMD(x.deadline) + ' 초과' : ''), eventId: x.eventId || null, step: step });
  });
  st.events.forEach(ev => {
    st.receipts.filter(r => r.eventId === ev.id).sort((a, b) => (String(a.paidDate || '') + String(a.receiptNo || '')).localeCompare(String(b.paidDate || '') + String(b.receiptNo || ''))).forEach(r => {
      const notes = checkReceipt(r, ev).filter(n => n.tone !== 'green');
      if (notes.length) out.push({ tone: notes[0].tone === 'red' ? 'red' : 'yellow', kind: '영수증', text: (r.receiptNo || '번호 없음') + ' ' + (r.merchant || ''), note: cleanRuleText(notes[0].text), eventId: ev.id, step: 'receipt' });
      if (!r.signedAt) out.push({ tone: 'yellow', kind: '서명', text: (r.receiptNo || '') + ' ' + (r.merchant || ''), note: '담당 대의원 서명이 아직 없어요', eventId: ev.id, step: 'receipt' });
      if (!r.ledgerEntered) out.push({ tone: 'yellow', kind: '장부', text: (r.receiptNo || '') + ' ' + (r.merchant || ''), note: 'K-YOULIFE 전자장부에 아직 넣지 않았어요', eventId: ev.id, step: 'receipt' });
      if (r.lateFlag) out.push({ tone: 'red', kind: '영수증', text: (r.receiptNo || '') + ' ' + (r.merchant || ''), note: '기한이 지나 제출한 영수증이에요', eventId: ev.id, step: 'receipt' });
    });
  });
  return out;
}
function viewAudit(){
  const sum = summarize();
  const lt = ledgerTotals();
  const miss = auditMissingList();
  let html = canEdit() ? '' : readOnlyBanner();

  // ① 입출금·잔액 한눈에
  html += '<section class="diet-sec" id="secMoney"><h2 class="sec">입출금·잔액 한눈에</h2>' +
    '<div class="card audit-money-card" id="auditMoneyCard"><div class="audit-nums">' +
      '<div class="audit-num income" data-audit-num="income"><span>총수입</span><b>' + fmtNum(lt.income) + '</b><small>원</small></div>' +
      '<div class="audit-num expense" data-audit-num="expense"><span>총지출</span><b>' + fmtNum(lt.expense) + '</b><small>원</small></div>' +
      '<div class="audit-num balance" data-audit-num="balance"><span>남은 잔액</span><b>' + fmtNum(lt.balance) + '</b><small>원</small></div>' +
    '</div>' +
    '<div class="tiny muted audit-foot">' + (lt.bankMatch === null ? '전자장부 ' + lt.rows + '행 · 통장 잔액은 아직 입력하지 않았어요' : (lt.bankMatch ? '🟢 전자장부 ' + lt.rows + '행 · 통장 잔액 ' + fmtNum(lt.bankBalance) + '원과 일치해요' : '🔴 전자장부 ' + lt.rows + '행 · 통장 잔액 ' + fmtNum(lt.bankBalance) + '원과 달라요')) + '</div></div></section>';

  // ② 영수증 빠진 것만 체크
  html += '<section class="diet-sec" id="secMissing"><h2 class="sec">영수증 빠진 것만 체크</h2>' +
    '<div class="card audit-missing-card" id="auditMissingCard">' +
    '<div class="row audit-miss-head">' + (miss.length ? badge('red', '챙길 것 ' + miss.length + '건') : badge('green', '빠진 것 없음')) +
      badge(sum.lateCount ? 'red' : 'gray', '기한 미준수 ' + sum.lateCount + '건') + '</div>';
  if (!miss.length) html += '<div class="ok-line audit-ok">✓ 빠진 영수증·기한 미준수·서명/장부 누락이 없어요.</div>';
  else miss.forEach(x => {
    html += '<div class="missing-row" data-missing-kind="' + esc(x.kind) + '">' + badge(x.tone, x.kind) +
      '<div class="grow"><div class="missing-text">' + esc(x.text) + '</div>' + (x.note ? '<div class="tiny muted">' + esc(x.note) + '</div>' : '') + '</div>' +
      (x.eventId ? '<button class="btn sm missing-open" onclick="App.openEventStep(\'' + x.eventId + '\',\'' + (x.step || 'plan') + '\')">열기 ›</button>' : '') + '</div>';
  });
  html += '</div></section>';

  // ③ 엑셀/인쇄 내려받기 (딱 3개)
  html += '<section class="diet-sec" id="secExport"><h2 class="sec">엑셀/인쇄 내려받기</h2>' +
    '<div class="card audit-export-card" id="auditExportCard"><div class="row audit-export-row">' +
      '<button class="btn sm primary" id="btnAuditExportCsv" onclick="App.exportCsv(false)"' + (canEdit() ? '' : ' disabled') + '>📊 엑셀(CSV)</button>' +
      '<button class="btn sm" id="btnAuditExportCsvMasked" onclick="App.exportCsv(true)">🔒 마스킹 엑셀(CSV)</button>' +
      '<button class="btn sm" id="btnAuditPrintReceipts" onclick="App.openPrintChooser()">🖨 영수증 A4 인쇄</button>' +
    '</div><div class="tiny muted" style="margin-top:4px">엑셀 파일은 윈도우 Excel에서 한글이 깨지지 않는 형식이에요.</div></div></section>';

  // 전자장부 전체 보기 — 접힌 한 줄
  html += ledgerListHTML();
  return html;
}

function auditComments(){ return (st.comments || []).filter(c => c.eventId === '__audit__'); }
function auditCommentCardHTML(){
  const cs = auditComments();
  let h = '<div class="card" id="auditCommentsCard"><div class="row"><b>💬 감사 의견 · 지적 코멘트</b>' + badge('gray', '의견: 전 역할 · 감사 판정: 회장·총무부장·대의원') + '</div>';
  if (!cs.length) h += '<div class="muted small" style="margin-top:4px">아직 감사 의견이 없습니다. 예: “영수증 12-14-01 재촬영 필요 · 예산안 변경 승인 확인”</div>';
  cs.forEach(c => {
    h += '<div class="comment-item" data-audit-comment="' + esc(c.id) + '"><div class="row nowrap"><b class="small">' + esc(c.author || '익명') + '</b>' + badge('gray', c.roleLabel || c.role || '') + '<span class="spacer"></span><span class="tiny muted mono">' + esc(c.createdAt || '') + '</span></div><div class="small" style="margin-top:2px">' + esc(c.text || '') + '</div></div>';
  });
  if (perm('comment')) {
    h += '<div class="row" style="margin-top:6px;align-items:flex-start"><textarea id="auditCommentText" rows="2" placeholder="감사 의견·지적 (예: 영수증 1건 누락 의심 · 예산안 변경 승인 확인 필요)" style="flex:1;min-width:140px"></textarea><button class="btn sm primary" id="btnAddAuditComment" onclick="App.addAuditComment()">💬 감사 의견 남기기</button></div>';
  }
  h += '</div>';
  return h;
}

/* ---------- 설정 ---------- */
function ruleInput(label, path, value, type){
  const ro = canAdmin() ? '' : ' disabled';
  return '<label class="f"><span>' + esc(label) + '</span><input type="' + (type || 'text') + '" data-ent="rule" data-path="' + path + '" value="' + esc(value) + '"' + ro + ' oninput="App.onRuleInput(this)"></label>';
}
function duesCohortEditorHTML(){
  const map = duesMap();
  const keys = Object.keys(map);
  const ro = canAdmin() ? '' : ' disabled';
  let h = '<div class="tiny muted" style="margin-bottom:4px">학번 이름과 1인당 금액을 자유롭게 추가·수정·삭제할 수 있습니다. 다른 학과에서도 그대로 씁니다 (예: 26학번 150,000원 → 부부 2인 합산 300,000원).</div>';
  if (!keys.length) h += '<div class="muted small">등록된 학번이 없습니다. 아래 ＋ 학번 추가로 만드세요.</div>';
  keys.forEach(k => {
    h += '<div class="row cohort-row" data-cohort-key="' + esc(k) + '" style="margin-bottom:4px">' +
      '<input type="text" class="cohort-label" value="' + esc(k) + '" placeholder="예: 27학번"' + ro + ' onchange="App.renameCohort(this)" data-old-key="' + esc(k) + '">' +
      '<input type="number" class="cohort-amount" value="' + (Number(map[k]) || 0) + '" min="0" inputmode="numeric"' + ro + ' oninput="App.setCohortAmount(this)" data-key="' + esc(k) + '" aria-label="' + esc(k) + ' 1인당 회비">' +
      '<span class="muted small">원 / 1인</span>' +
      (canAdmin() ? '<button class="btn sm ghost" data-cohort-del="' + esc(k) + '" onclick="App.delCohort(this.dataset.cohortDel)">✕</button>' : '') +
      '</div>';
  });
  if (canAdmin()) h += '<div class="row" style="margin-top:4px"><input type="text" id="newCohortLabel" placeholder="새 학번 (예: 27학번)"><input type="number" id="newCohortAmount" placeholder="1인당 금액" min="0" inputmode="numeric" style="max-width:140px"><button class="btn sm primary" id="btnAddCohort" onclick="App.addCohort()">＋ 학번 추가</button></div>';
  h += '<div class="tiny muted" id="duesCohortNote" style="margin-top:4px">현재 ' + keys.length + '개 학번 · ' + keys.map(k => esc(k) + ' ' + fmtNum(map[k]) + '원').join(' · ') + '</div>';
  return h;
}

function myRoleCardHTML(){
  const c = collabState(); const rm = roleMeta();
  return '<div class="card tight role-card" id="myRoleCard">' +
    '<div class="row"><b>👤 내 직책</b>' + badge(rm.badge, c.roleLabel || rm.label) + '<span class="spacer"></span><span class="small muted">' + esc(c.displayName || c.email || '') + '</span></div>' +
    '<div class="tiny muted" style="margin-top:4px">' + esc(c.orgName || c.orgId || '') + (c.orgName || c.orgId ? ' · ' : '') + '팀과 함께 쓰고 있어요. 직책·권한 변경은 ' + esc(adminLabel()) + '에게 부탁하세요.</div>' +
    '</div>';
}
function financeToolsFoldHTML(){
  let h = '<details class="fold" id="foldFinanceTools"><summary>💰 회비·예산 입력 (고급)</summary><div class="body">' +
    '<div class="tiny muted" style="margin-bottom:6px">학생회비 수입 입력 · 학번별 회비 현황 · K-YOULIFE 입력 현황 · 특별예산 · 연간 배분 · 주요 행사 배분표 · 통장 CSV 대조입니다.</div>';
  h += incomeFormHTML();
  h += duesCardHTML();
  h += kYoulifeCardHTML();
  h += specialBudgetCardHTML();
  h += allocationCardHTML();
  h += presetEventsCardHTML();
  h += '<div class="card tight" id="bankCsvCard"><div class="row"><button class="btn sm" id="btnBankCsv" onclick="App.pickBankCsv()">🏦 통장 CSV 불러오기</button><span class="tiny muted">은행 CSV(거래일·적요·입금·출금·잔액)를 장부와 1:1 대조합니다.</span></div>' + bankReconHTML() + '</div>';
  h += '</div></details>';
  return h;
}

function auditToolsFoldHTML(){
  const sum = summarize();
  const rp = st.rulepack;
  let html = '<div class="tiny muted" style="margin-bottom:6px">감사 일정 만들기 · 제출 파일철 체크 · 판정 기록 · 감사 의견 · 문서 제출 상태입니다.</div>';
  html += '<div class="card"><div class="row">' + badge(sum.lateWarn ? 'red' : 'green', '기한 미준수 ' + sum.lateCount + '건 / 기준 ' + sum.lateLimit + '건 초과') + (sum.lateWarn ? badge('red', '감사 판정 경고 위험 [R-29]') : badge('green', '경고 기준 아님 [R-29]')) + '</div>' +
    (sum.lateItems.length ? '<div class="sub">기한 미준수 내역</div>' + sum.lateItems.map(x => '<div class="kv"><span>' + esc(x.type) + ' · ' + esc(x.name) + '</span><b>' + esc(x.date) + ' <span class="muted">기한 ' + esc(x.deadline) + '</span></b></div>').join('') : '') +
    '<div class="tiny muted" style="margin-top:4px">발신 문서·영수증·장부 기한 미준수 ' + sum.lateLimit + '건 초과 시 감사 판정 ‘경고’ [사무 p.15]</div></div>';

  const na = nextAudit();
  if (na) html += '<div class="card tight"><div class="row">' + badge('blue', '다음 감사') + '<b>' + esc(na.name) + '</b><span class="spacer"></span><b>' + ddayLabel(na.submitDate, holidayMap(rp)) + '</b><span class="muted small">자료 제출 ' + fmtFull(na.submitDate) + ' ' + na.submitStart + '</span></div></div>';

  if (canEdit()) {
    html += '<div class="card"><div class="sub">감사 일정 만들기 (공고 D-7 → 제출 → 검토 2일 → 청문회 18:30 → 결과 공고 → 이의 신청)</div><div class="row">' +
      '<select id="auditKind" style="flex:1;min-width:120px">' + (rp.audit.kinds || []).map(k => '<option value="' + k.id + '">' + esc(k.name) + '</option>').join('') + '</select>' +
      '<input type="date" id="auditSubmit" value="' + addDays(todayStr(), 14) + '" style="width:150px">' +
      '<input type="time" id="auditStart" value="13:00" style="width:100px">' +
      '<button class="btn sm primary" id="btnCreateAudit" onclick="App.createAudit()">＋ 일정 생성</button></div></div>';
  } else {
    html += '<div class="card tight tiny muted">👁 읽기 전용 — 감사 일정 생성·판정 입력은 편집자·관리자만 할 수 있습니다.</div>';
  }

  st.audits.slice().sort((a, b) => b.submitDate.localeCompare(a.submitDate)).forEach(a => {
    const rt = a.result === '우수' ? 'green' : a.result === '양호' ? 'blue' : a.result === '주의' ? 'yellow' : a.result === '경고' ? 'red' : 'gray';
    const aro = perm('audit') ? '' : ' disabled';
    html += '<div class="card" data-audit-id="' + a.id + '"><div class="row"><b>' + esc(a.name) + '</b>' + badge(rt, a.result || '예정') + '<span class="spacer"></span>' + (canDelete() ? '<button class="btn sm danger" onclick="App.deleteAudit(\'' + a.id + '\')">삭제</button>' : '') + '</div>' +
      '<ul class="timeline">' +
        '<li>감사 공고 <b>' + fmtFull(a.noticeDate) + '</b> <span class="muted">(자료 제출 7일 전 · 주말 포함)</span></li>' +
        '<li>자료 제출 <b>' + fmtFull(a.submitDate) + ' ' + a.submitStart + '~' + a.submitEnd + '</b> <span class="muted">(' + (rp.deadlines.submission_window_minutes / 60) + '시간, 총대의원실)</span></li>' +
        '<li>자료 검토 ' + fmtFull(a.submitDate) + ' ~ ' + fmtFull(a.reviewEnd) + ' <span class="muted">(이틀)</span></li>' +
        '<li>감사 청문회 <b>' + fmtFull(a.hearingDate) + ' ' + a.hearingTime + '</b></li>' +
        '<li>결과 공고 ' + fmtFull(a.resultDate) + ' · 이의 신청 ' + fmtFull(a.objectionDate) + ' ' + a.objectionWindow + '</li>' +
        '<li>이체 확인서 서명 마감 <b>' + fmtFull(a.transferDue) + '</b> <span class="muted">(자료 제출 1일 전)</span></li>' +
      '</ul>' +
      '<div class="sub">감사 판정 기록</div><select data-ent="audit" data-id="' + a.id + '" data-f="result"' + aro + ' onchange="App.onFieldChange(this)">' + ['', '우수', '양호', '주의', '경고'].map(x => '<option value="' + x + '"' + ((a.result || '') === x ? ' selected' : '') + '>' + (x || '예정') + '</option>').join('') + '</select>' +
      '<div class="sub">감사 제출 파일철 6종</div>' +
      (rp.audit.binderOrder || []).map((b, i) => '<label class="checkline"><input type="checkbox" ' + (a.binder && a.binder[i] ? 'checked' : '') + aro + ' onchange="App.toggleBinder(\'' + a.id + '\',' + i + ')"><span>' + (i + 1) + '. ' + esc(b) + '</span></label>').join('') +
      '</div>';
  });

  // 💬 감사 의견 · 지적 코멘트 (대의원·교수님·부회장·총무부장·회장 모두 의견 가능 — 판정은 회장·총무부장·대의원)
  html += auditCommentCardHTML();

  // 문서 제출 상태
  html += '<div class="card"><div class="sub">문서 제출 상태 — 인쇄 대상은 승인·미제출·기한미준수만 [R-36]</div>';
  if (!st.docs.length) html += '<div class="muted small">문서가 없습니다.</div>';
  st.events.forEach(ev => {
    st.docs.filter(d => d.eventId === ev.id).sort((a, b) => String(a.submittedAt).localeCompare(String(b.submittedAt))).forEach(d => {
      const e = evalDoc(ev, d);
      html += '<div class="kv"><span>' + badge(e.tone, e.status) + ' ' + esc(ev.name) + ' · ' + esc(d.kind) + ' <span class="muted">' + (d.submittedAt || '') + '</span></span><b class="' + (e.printable ? 'ok-line' : 'muted small') + '">' + (e.printable ? '인쇄 대상' : '인쇄 제외') + '</b></div>';
    });
  });
  html += '<div class="sub">제출 철 공통 체크</div><div class="tiny muted">컬러 인쇄 + 배경 그래픽 필수(전자장부·발신문서) [R-37] · 글자색 검은/푸른색 · 스테이플러 금지, 클립 사용 [R-35] · 통장 사본은 첫 페이지(서약서)부터 [R-39] · 항시 제출: ' + esc((rp.audit.alwaysSubmit || []).join(', ')) + '</div></div>';
  html += '<div class="card"><div class="sub">감사 판정 승계</div><div class="tiny muted">영점 = 양호 · 주의 ' + rp.penalty.cautionToWarning + '회 = 경고 1회 · 경고 ' + rp.penalty.warningsToResign + '회 = 권고 사퇴(원칙) · 경고 ' + rp.penalty.warningsToImpeach + '회 = 탄핵(원칙) · 우수 1회 = 1회 조치 차감</div></div>';
  return '<details class="fold" id="foldAuditTools"><summary>🕵️ 감사 일정·판정 (고급)</summary><div class="body">' + html + '</div></details>';
}

function viewSettings(){
  const rp = st.rulepack;
  const lt = ledgerTotals();
  const orgMasked = effectiveMask() ? maskState(st).org : st.org;
  const editRo = canEdit() ? '' : ' disabled';
  let html = '';
  html += inviteNoticeHTML();
  const c0 = collabState();
  const joined0 = !!(c0.configured && c0.uid && c0.role && c0.role !== 'pending' && !c0.sim);
  const adm = canAdmin();
  /* v1.4.0 4탭 다이어트 — 기본으로 보이는 카드는 딱 4장 (관리자 기준) */
  if (adm) {
    html += inviteMakerCardHTML();   // 1 📨 초대장 만들기
    html += teamManageCardHTML();    // 2 👥 팀원 관리
    html += backupCardHTML();        // 3 🛡️ 백업·복원 (+ 예비 주소)
    html += updateCardHTML();        // 4 🔄 최신 버전 새로고침
  } else if (joined0) {
    html += myRoleCardHTML();
    html += updateCardHTML();
  } else {
    html += pinJoinCardHTML();
    html += updateCardHTML();
  }

  /* ⚙️ 고급 설정 (숨김) — 기본 접힘. 복잡한 도구는 전부 여기 안에 */
  html += '<details class="fold advanced-fold" id="foldAdvanced"' + foldAttr('advanced') + '><summary>⚙️ 고급 설정 (숨김)</summary><div class="body">' +
    '<div class="tiny muted" style="margin-bottom:6px">평소에는 열 필요 없어요. 팀 공유(Firebase) 연결 · 규칙팩 · 공휴일 · 조직도 · AI 키 · 구 백업 · 표시 · 회비·예산 입력 · 감사 일정 도구가 모두 여기 있어요.</div>' +
    collabFoldHTML();
  html += '<details class="fold" id="foldRule"><summary>🧩 규칙팩 (범용 · JSON)</summary><div class="body">' +
    (canAdmin() ? '' : '<div class="tiny muted" id="ruleReadOnlyNote" style="margin-bottom:6px">🔒 규칙팩 수정·가져오기·기본값 복원은 관리자(회장)만 할 수 있습니다. (현재: ' + esc(roleMeta().label) + ')</div>') +
    '<div class="tiny muted" style="margin-bottom:6px">학과명·기한·회비·금지 품목·감사 시기만 바꾸면 다른 학과 학생회에도 그대로 씁니다. 바꾸면 즉시 반영·자동 저장됩니다.</div>' +
    '<div class="formrow">' + ruleInput('규칙팩 이름', 'name', rp.name) + '</div>' +
    '<div class="formrow">' + ruleInput('대학교', 'org.university', rp.org.university) + ruleInput('단과대학', 'org.college', rp.org.college) + '</div>' +
    '<div class="formrow">' + ruleInput('학과', 'org.department', rp.org.department) + ruleInput('총대의원회 명칭', 'org.council', rp.org.council) + '</div>' +
    '<div class="sub">기한 (영업일 수)</div><div class="grid3">' +
      ruleInput('기획안·예산안 D-N (전)', 'deadlines.plan_budget.count', rp.deadlines.plan_budget.count, 'number') +
      ruleInput('결산안·결과보고서 D+N (후)', 'deadlines.settlement_report.count', rp.deadlines.settlement_report.count, 'number') +
      ruleInput('영수증 서명 D+N', 'deadlines.receipt_sign.count', rp.deadlines.receipt_sign.count, 'number') +
      ruleInput('전자장부 D+N', 'deadlines.ledger_entry.count', rp.deadlines.ledger_entry.count, 'number') +
      ruleInput('사업계획서 최신화 D+N', 'deadlines.plan_update.count', rp.deadlines.plan_update.count, 'number') +
      ruleInput('작성 가능 시간', 'deadlines.kYoulifeWriteWindow', rp.deadlines.kYoulifeWriteWindow) +
    '</div>' +
    '<div class="sub">금액·감사 기준</div><div class="grid3">' +
      ruleInput('결산 변동 경고 %', 'budget.varianceWarnPct', rp.budget.varianceWarnPct, 'number') +
      ruleInput('기한 미준수 경고 기준(건)', 'penalty.lateLimit', rp.penalty.lateLimit, 'number') +
      ruleInput('학생회비 (원)', 'dues.amount', rp.dues.amount, 'number') +
      ruleInput('기본 승인자 역할', 'approvers.defaultApproverRole', rp.approvers.defaultApproverRole) +
      ruleInput('행사 사진 최대', 'documents.resultPhotos.event', rp.documents.resultPhotos.event, 'number') +
      ruleInput('물품 사진 최대', 'documents.resultPhotos.items', rp.documents.resultPhotos.items, 'number') +
    '</div>' +
    '<div class="sub">💰 학번별 회비 (duesByCohort · 규칙팩 JSON과 함께 저장)</div>' +
    duesCohortEditorHTML() +
    '<div class="formrow" style="margin-top:6px">' + ruleInput('신입생 기본 회비 (defaultFreshmanDues)', 'defaultFreshmanDues', rp.defaultFreshmanDues, 'number') + ruleInput('재학년수 기준 (studyYears · 연간 배분 ÷)', 'studyYears', rp.studyYears, 'number') + '</div>' +
    '<div class="sub">🎯 주요 행사 프리셋 (presetEvents · 원클릭 행사 추가)</div>' +
    presetEventsEditorHTML() +
    '<div class="formrow">' + ruleInput('금지 매장 키워드 (쉼표)', 'receipts.forbiddenMerchantKeywords', (rp.receipts.forbiddenMerchantKeywords || []).join(', ')) + ruleInput('함께 확인할 마트 키워드', 'receipts.forbiddenWithMartKeyword', (rp.receipts.forbiddenWithMartKeyword || []).join(', ')) + '</div>' +
    '<div class="sub">감사 종류·시기</div>' + (rp.audit.kinds || []).map((k, i) => '<div class="formrow"><label class="f"><span>' + esc(k.name) + ' 시기</span><input type="text" data-ent="rule" data-path="audit.kinds.' + i + '.windows" value="' + esc((k.windows || []).join(', ')) + '" oninput="App.onRuleInput(this)"></label></div>').join('') +
    '<div class="row" style="margin-top:8px"><button class="btn sm" onclick="App.exportRulepack()">⬇ 규칙팩 JSON 내보내기</button>' + (canAdmin() ? '<button class="btn sm" onclick="App.importRulepack()">⬆ 규칙팩 JSON 가져오기</button><button class="btn sm" onclick="App.resetRulepack()">기본값 복원</button>' : '') + '</div>' +
    '</div></details>';

  html += '<details class="fold" id="foldHoliday"><summary>📅 공휴일 (수동 추가·편집)</summary><div class="body">' +
    '<div class="tiny muted">기본 내장: 대한민국 공휴일·대체공휴일 2025~2027 (' + KR_HOLIDAYS.length + '일). 시험기간·임시휴무를 한 줄로 더하면 기한 계산에 즉시 반영됩니다 [R-09].</div>' +
    (canAdmin() ?
    '<div class="row" style="margin:6px 0"><input type="date" id="holDate" style="width:150px"><input type="text" id="holName" placeholder="예: 삼일절 대체휴일" class="grow"><button class="btn sm primary" onclick="App.addHoliday()">＋ 추가</button></div>' +
    '<div class="row" style="margin-bottom:4px"><span class="muted small">예: </span><input type="text" id="holLine" placeholder="2026-03-02 삼일절 대체휴일 (한 줄 입력)" class="grow"><button class="btn sm" onclick="App.addHolidayLine()">한 줄로 추가</button></div>' : '<div class="tiny muted" style="margin-top:4px">🔒 공휴일 추가·수정은 관리자(회장)만 할 수 있습니다.</div>') +
    ((rp.holidays.manual || []).length ? (rp.holidays.manual || []).map((h, i) => '<div class="kv"><span>' + esc(h.date) + ' ' + esc(h.name) + '</span>' + (canAdmin() ? '<button class="btn sm ghost" onclick="App.delHoliday(' + i + ')">✕</button>' : '') + '</div>').join('') : '<div class="muted small">수동 추가한 공휴일이 없습니다.</div>') +
    '</div></details>';

  html += '<details class="fold" id="foldOrg"><summary>👥 조직도·연락처 (마스킹 저장 권장)</summary><div class="body">' +
    '<div class="tiny muted">계좌·연락처·실명은 공유용 내보내기에서 자동 마스킹됩니다.</div>' +
    (effectiveMask() ? '<div class="tiny muted" style="margin-top:4px">🔒 마스킹 뷰 — 이름·연락처·계좌가 가려져 보입니다.</div>' : '') +
    (orgMasked || []).map((o, i) => '<div class="group"><div class="row">' +
      '<input type="text" placeholder="역할(예: 회장)" value="' + esc(o.role || '') + '" data-ent="org" data-id="' + o.id + '" data-f="role"' + editRo + ' oninput="App.onFieldInput(this)">' +
      '<input type="text" placeholder="이름" value="' + esc(o.name || '') + '" data-ent="org" data-id="' + o.id + '" data-f="name"' + editRo + ' oninput="App.onFieldInput(this)" ' + (effectiveMask() ? 'readonly' : '') + '>' +
      (canDelete() ? '<button class="btn sm ghost" onclick="App.delOrg(\'' + o.id + '\')">✕</button>' : '') + '</div>' +
      '<div class="row" style="margin-top:4px"><input type="text" placeholder="연락처 010-0000-0000" value="' + esc(o.contact || '') + '" data-ent="org" data-id="' + o.id + '" data-f="contact"' + editRo + ' oninput="App.onFieldInput(this)" ' + (effectiveMask() ? 'readonly' : '') + '>' +
      '<input type="text" placeholder="계좌 000-000-000000" value="' + esc(o.account || '') + '" data-ent="org" data-id="' + o.id + '" data-f="account"' + editRo + ' oninput="App.onFieldInput(this)" ' + (effectiveMask() ? 'readonly' : '') + '></div></div>').join('') +
    (canEdit() ? '<button class="btn sm" onclick="App.addOrg()">＋ 조직도 항목 추가</button>' : '') +
    '</div></details>';

  html += '<details class="fold" id="foldAi"><summary>✨ AI 추천글 (BYO Gemini · 내 키는 이 기기에만)</summary><div class="body">' +
    '<div class="tiny muted">목적 및 취지 추천글의 <b>✨ Gemini 추천글 생성</b> 버튼에 쓰이는 개인 Gemini API 키입니다. 키는 <b>이 기기 localStorage에만</b> 저장되며 백업 JSON·저장소·팀 동기화에는 포함되지 않습니다(하드코딩 없음). 키가 없어도 오프라인 기본 템플릿·AI 프롬프트 복사로 사용할 수 있습니다.</div>' +
    '<div class="row" style="margin-top:6px"><span class="badge ' + (getGeminiKey() ? 'green' : 'gray') + '" id="geminiKeyStatus">' + (getGeminiKey() ? '키 저장됨 (이 기기)' : '키 없음') + '</span></div>' +
    (canEdit() ?
      '<div class="row" style="margin-top:6px"><input type="password" id="geminiKeyInput" placeholder="' + (getGeminiKey() ? '저장됨 — 바꾸려면 새 키 입력' : 'Gemini API 키 입력 (Google AI Studio에서 발급)') + '" autocomplete="off" style="flex:1;min-width:160px"><button class="btn sm primary" id="btnSaveGeminiKey" onclick="App.saveGeminiKey()">💾 키 저장</button><button class="btn sm" id="btnClearGeminiKey" onclick="App.clearGeminiKey()">삭제</button></div>' +
      '<div class="tiny muted" style="margin-top:4px">발급: Google AI Studio(aistudio.google.com) → API 키 만들기. 무료 한도 안에서 쓸 수 있으며, 키는 이 기기 밖으로는 Gemini 호출 때만 전달됩니다.</div>' :
      '<div class="tiny muted" id="aiKeyReadOnlyNote">🔒 키 저장·삭제는 편집자·관리자만 할 수 있습니다.</div>') +
    '</div></details>';

  html += '<details class="fold" id="foldBackup"><summary>💾 구 백업·복원 (JSON · 민감정보 분리)</summary><div class="body">' +
    (canAdmin() ?
    '<div class="kv"><span>통장 잔액 (대조용)</span><span style="display:flex;gap:6px;align-items:center"><input type="number" style="width:130px" placeholder="예: 2088646" data-ent="settings" data-f="bankBalance" value="' + (st.settings.bankBalance === null ? '' : st.settings.bankBalance) + '" oninput="App.onBankBalance(this)">' + '<span id="bankBadge" class="badge ' + (lt.bankMatch === null ? 'gray' : lt.bankMatch ? 'green' : 'red') + '">' + (lt.bankMatch === null ? '미입력' : lt.bankMatch ? '전자장부 합계와 일치' : '불일치') + '</span></span></div>' +
    '<div class="row" style="margin-top:8px">' +
      '<button class="btn sm primary" id="btnExportInternal" onclick="App.exportJSON(\'internal\')">⬇ 내부 원본 JSON</button>' +
      '<button class="btn sm" id="btnExportMasked" onclick="App.exportJSON(\'masked\')">⬇ 공유용 마스킹본 JSON</button>' +
      '<button class="btn sm" onclick="App.importJSON()">⬆ JSON 가져오기(복원)</button></div>' +
    '<div class="tiny muted" style="margin-top:4px">내부 원본 = 기기 보관용(계좌·연락처·실명 그대로) · 공유용 마스킹본 = 계좌 000-****-****-**, 연락처 010-****-5678, 이름 ○○○ 로 바꾼 사본.</div>' +
    '<div class="sub">📊 전자장부 엑셀(CSV) · 연말 인수인계</div>' +
    '<div class="row">' +
      '<button class="btn sm" id="btnExportCsvSettings" onclick="App.exportCsv(false)">📊 엑셀(CSV) 내보내기</button>' +
      '<button class="btn sm" id="btnExportCsvMaskedSettings" onclick="App.exportCsv(true)">🔒 마스킹 엑셀(CSV) 내보내기</button>' +
      '<button class="btn sm" id="btnExportBudgetCsvSettings" onclick="App.exportBudgetCsv()">📊 예산 배분표 CSV</button>' +
      '<button class="btn sm" id="btnExportYearend" onclick="App.exportYearend()">📦 2026~2027 결산+규칙팩 JSON (연말 인수인계)</button>' +
    '</div>' +
    '<div class="tiny muted" style="margin-top:4px">CSV는 UTF-8 BOM이라 윈도우 Excel에서 한글이 깨지지 않습니다. 열: 번호·거래분류·거래일자·행사명·통장내역·품목상세·영수증번호·거래금액·비고/기한미준수 + 하단 수입총액/지출총액/합계.</div>' +
    '<div class="row" style="margin-top:10px"><button class="btn sm" onclick="App.loadSample()">2026 예시 데이터 불러오기</button><button class="btn sm danger" onclick="App.resetAll()">전체 비우기</button></div>' :
    '<div class="tiny muted" id="backupReadOnlyNote">🔒 통장 잔액 대조·백업/복원·전체 비우기는 관리자(회장)만 할 수 있습니다. (현재: ' + esc(roleMeta().label) + ')</div>' + (canEdit() ? '' : '')) +
    '</div></details>';

  html += '<details class="fold" id="foldView"><summary>🎨 표시</summary><div class="body">' +
    '<div class="row" style="margin-bottom:8px"><span style="flex:1">다크 모드</span><button class="btn sm" onclick="App.toggleTheme()">' + (st.settings.dark ? '켜짐 🌙' : '꺼짐 ☀️') + '</button></div>' +
    '<div class="row"><span style="flex:1">🔒 마스킹 뷰 (조직도 이름·연락처·계좌를 ○○○·**** 로 표시)</span><button class="btn sm" onclick="App.toggleMaskView()">' + (st.settings.maskView ? '켜짐' : '꺼짐') + '</button></div>' +
    '</div></details>';
  html += financeToolsFoldHTML() + auditToolsFoldHTML() + '</div></details>';
  html += '<div class="card tiny muted" style="text-align:center">학생회 자동화 ' + APP_VERSION + ' · 로컬 저장(localStorage) · 팀 공유는 내 Firebase(Spark 무료)로 직접 연결 · 광고·추적 없음 · 오프라인 동작</div>';
  return html;
}


/* ---------- 온보딩·모달·인쇄 ---------- */
/* v1.2.3 ④ 설정 상단 — 최신 버전으로 새로고침 카드 */
function updateCardHTML(){
  return '<div class="card tight update-card" id="updateCard">' +
    '<div class="row" style="justify-content:space-between;margin-bottom:6px">' +
      '<span class="small"><b>🔄 최신 버전 새로고침</b> <span class="badge blue" id="updateVersionBadge">' + APP_VERSION + '</span></span>' +
      '<span class="tiny muted" id="updateHint">' + (swState.updateAvailable ? '🆕 새 버전이 있어요 — 아래 버튼을 눌러 주세요' : '새 버전이 나오면 자동으로 알려 드려요') + '</span>' +
    '</div>' +
    '<button class="btn primary block" id="btnSettingsRefresh" onclick="App.forceUpdateApp()" aria-label="최신 버전으로 새로고침 · 최신 버전 확인" title="최신 버전으로 새로고침" aria-busy="false">🔄 새로고침</button>' +
    '<div class="tiny muted" style="margin-top:5px">자료는 그대로, <b>앱 파일만</b> 새로 받아요 (서버 200 OK일 때만).</div>' +
    '</div>';
}
/* v1.3.4 ④ 설정 — 찾기 쉬운 1클릭 전체 백업·복원 + 예비 주소 (관리자·로컬 모드) */
function backupCardHTML(){
  if (!canAdmin()) return '';
  const fbUrl = getFallbackUrl();
  const fbOk = !!fbUrl && validateFallbackUrl(fbUrl).ok;
  return '<div class="card backup-card" id="backupCard">' +
    '<div class="row" style="justify-content:space-between;margin-bottom:6px">' +
      '<span class="small"><b>🛡️ 백업·복원 (+ 예비 주소)</b> <span class="badge blue" id="backupVersionBadge">' + APP_VERSION + '</span></span>' +
      '<span class="tiny muted" id="backupHint">JSON 1개로 전부 저장</span>' +
    '</div>' +
    '<div class="row backup-actions">' +
      '<button class="btn primary grow" id="btnFullBackup" onclick="App.exportFullBackup()" title="장부·행사·회비·할일·설정을 JSON 파일 1개로 저장">💾 전체 백업 (JSON)</button>' +
      '<button class="btn grow" id="btnFullRestore" onclick="App.importFullBackup()" title="백업 JSON 파일을 골라 그대로 되돌리기">📂 백업 불러오기</button>' +
    '</div>' +
    '<label class="row backup-opt" for="chkBackupCollab"><input type="checkbox" id="chkBackupCollab"><span class="tiny muted">🔐 팀 연결 설정도 함께 담기 (기본 꺼짐 · Gemini 키는 빼요)</span></label>' +
    '<div class="sub">🌐 예비 주소 (서버가 막힐 때 대신 열 주소 · 선택)</div>' +
    '<div class="row">' +
      '<input type="url" id="fallbackUrlInput" class="grow" inputmode="url" placeholder="https://... (비워 두면 안 씀)" value="' + esc(fbUrl) + '" autocomplete="off" spellcheck="false" onkeydown="if(event.key===\'Enter\'){App.saveFallbackUrl();}">' +
      '<button class="btn sm primary" id="btnSaveFallback" onclick="App.saveFallbackUrl()">💾 저장</button>' +
      (fbUrl ? '<button class="btn sm" id="btnClearFallback" onclick="App.clearFallbackUrl()">지우기</button>' : '') +
    '</div>' +
    '<div class="tiny muted" id="fallbackNote" style="margin-top:4px">' + (fbOk ? '✅ 예비 주소 저장됨 — 오프라인 배너의 [예비 주소로 열기]로 열 수 있어요.' : '') + '</div>' +
    '</div>';
}
function onboardingHTML(){
  return '<div class="sheet" id="onboarding">' +
    inviteNoticeHTML() +
    '<h3>🏛️ 학생회 자동화 ' + badge('blue', APP_VERSION) + '</h3>' +
    '<div class="muted small">어느 학생회인가요? 규칙팩만 바꾸면 다른 학과·대학 학생회에도 그대로 씁니다. 모든 자료는 이 기기에만 저장됩니다.</div>' +
    '<div class="onboard-list">' +
      '<button class="btn primary block" id="btnOnboardDefault" onclick="App.onboard(\'default\')">경남대 로컬크리에이터학과 (기본 프리셋)</button>' +
      '<button class="btn block" id="btnOnboardBlank" onclick="App.onboard(\'blank\')">빈 규칙팩으로 시작 (학과 이름만 바꿔 쓰기)</button>' +
      '<button class="btn ghost block" id="btnOnboardSample" onclick="App.loadSample()">2026 예시 데이터 불러오기 (비식별 3건)</button>' +
    '</div></div>';
}
function newEventModalHTML(){
  return '<div class="sheet" id="newEventSheet"><h3>＋ 새 행사</h3>' +
    '<label class="f"><span>행사명</span><input type="text" id="ne-name" placeholder="예: 로컬 크리에이터 학과 종강 페스타"></label>' +
    '<div class="grid2" style="margin-top:6px"><label class="f"><span>첫날</span><input type="date" id="ne-start"></label><label class="f"><span>마지막 날</span><input type="date" id="ne-end"></label></div>' +
    '<div class="grid3" style="margin-top:6px"><label class="f"><span>장소</span><input type="text" id="ne-place"></label><label class="f"><span>대상 인원</span><input type="text" id="ne-audience" placeholder="예: 로컬크리에이터학과 학우"></label><label class="f"><span>사업구분</span><select id="ne-kind"><option>단발</option><option>월별</option><option>연간</option></select></label></div>' +
    '<div class="grid2" style="margin-top:6px"><label class="f"><span>사업계획서 예산 (원)</span><input type="number" id="ne-budget" placeholder="예: 300000"></label><label class="f"><span>진행률 (%)</span><input type="number" id="ne-progress" value="0"></label></div>' +
    '<label class="f" style="margin-top:6px"><span>목적 및 취지</span><textarea id="ne-purpose" rows="2" placeholder="육하원칙으로 간단히"></textarea></label>' +
    '<div class="row" style="margin-top:10px"><button class="btn primary grow" id="btnCreateEvent" onclick="App.createEvent()">＋ 등록 (기한·할 일 자동 생성)</button><button class="btn" onclick="App.closeModal()">닫기</button></div></div>';
}
function editEventModalHTML(){
  const ev = eventById(ui.modalEventId); if (!ev) return '';
  return '<div class="sheet" id="editEventSheet"><h3>✎ 행사 정보</h3>' +
    '<label class="f"><span>행사명</span><input type="text" id="ne-name" value="' + esc(ev.name) + '"></label>' +
    '<div class="grid2" style="margin-top:6px"><label class="f"><span>첫날</span><input type="date" id="ne-start" value="' + ev.startDate + '"></label><label class="f"><span>마지막 날</span><input type="date" id="ne-end" value="' + ev.endDate + '"></label></div>' +
    '<div class="grid3" style="margin-top:6px"><label class="f"><span>장소</span><input type="text" id="ne-place" value="' + esc(ev.place || '') + '"></label><label class="f"><span>대상 인원</span><input type="text" id="ne-audience" value="' + esc(ev.audience || '') + '"></label><label class="f"><span>사업구분</span><select id="ne-kind">' + ['단발', '월별', '연간'].map(k => '<option' + (k === ev.kind ? ' selected' : '') + '>' + k + '</option>').join('') + '</select></label></div>' +
    '<div class="grid2" style="margin-top:6px"><label class="f"><span>사업계획서 예산 (원)</span><input type="number" id="ne-budget" value="' + (ev.budgetPlanned || 0) + '"></label><label class="f"><span>진행률 (%)</span><input type="number" id="ne-progress" value="' + (ev.progressPct || 0) + '"></label></div>' +
    '<label class="f" style="margin-top:6px"><span>목적 및 취지</span><textarea id="ne-purpose" rows="2">' + esc(ev.purpose || '') + '</textarea></label>' +
    '<div class="row" style="margin-top:10px"><button class="btn primary grow" id="btnCreateEvent" onclick="App.saveEventEdit()">저장 (자동 반영)</button><button class="btn" onclick="App.closeModal()">닫기</button></div></div>';
}
function buildA4Sheet(r, ev){
  const rp = st.rulepack;
  const req = r.isSimple ? rp.receipts.requiredSimpleFields : rp.receipts.requiredCardFields;
  const cap1 = r.caption1 || '';
  const cap2 = r.caption2 || '';
  const slot1 = r.photoThumb ? '<img src="' + r.photoThumb + '" alt="영수증 사진 1">' : '영수증 사진 (앞면) — 붙이는 곳';
  const slot2 = r.photo2Thumb ? '<img src="' + r.photo2Thumb + '" alt="보조 증빙 사진 2">' : '보조 증빙 (카드전표·배달주문서·전자영수증 등) — 붙이는 곳';
  const row = (k, v, extra) => '<div class="a4-row"><span class="k">' + k + '</span><span class="v">' + v + '</span>' + (extra || '') + '</div>';
  return '<div class="a4-sheet" id="a4Sheet">' +
    '<div class="a4-head">' +
      row('행사명', esc(ev ? ev.name : '')) +
      row('내용', esc(r.content || '') + ' <span class="a4-label">컬러 인쇄</span><span class="a4-label">배경 그래픽</span>') +
      row('지출처', esc(r.merchant || '')) +
      row('지출일', esc(r.paidDate || ''), '<span class="k2">결제</span><span>' + esc(r.payType || '') + '</span>') +
      row('금액', '<b>' + fmtNum(r.amount) + '원</b>') +
      row('영수증번호', '<b class="a4-receiptno">' + esc(r.receiptNo || '') + '</b>') +
    '</div>' +
    '<div class="a4-slots">' +
      '<div class="a4-slot" data-slot="1"><div class="slot-box">' + slot1 + '</div><div class="slot-caption" data-slot="1">' + (cap1 ? esc(cap1) : '&nbsp;') + '</div></div>' +
      '<div class="a4-slot" data-slot="2"><div class="slot-box">' + slot2 + '</div><div class="slot-caption" data-slot="2">' + (cap2 ? esc(cap2) : '&nbsp;') + '</div></div>' +
    '</div>' +
    '<div class="a4-foot">' +
      '<div class="sign"><div>담당 대의원 서명</div><div>날짜</div></div>' +
      '<div class="chk">체크: [ ] 필수항목 ' + req.length + '  [ ] 날짜=결제일  [ ] 훼손없음  [ ] 영수증 번호·행사명 기입</div>' +
      '<div class="chk">긴 영수증은 글자 부분이 훼손되지 않게 접어 부착 · 사본은 접힌 부분이 보이도록 2면 분할</div>' +
    '</div></div>';
}

/* ============================ v1.1.0 팀 공유(Firebase · BYO) ============================ */
/* Firebase JS SDK 는 사용자가 Firebase 를 연결했을 때만 공식 CDN ESM 으로 동적 로드한다.
   로컬 전용 사용자는 로딩·오프라인 캐시·무오류가 v1.0.0 과 100% 동일하다. */
const collabRt = {
  sdk: null, app: null, auth: null, db: null,
  orgId: '', pushTimer: null, applying: false,
  lastPushed: {}, lastRuleRev: 0,
  memberUnsub: null, orgUnsub: null, dataUnsubs: [], invitesLoadedKey: '',
  membersUnsub: null, membersDeniedSig: ''
};

function nowStamp(){ return todayStr() + ' ' + nowHM(); }
function sanitizeOrgId(s){ return String(s || '').trim().toLowerCase().replace(/[^a-z0-9\-_]/g, '-').replace(/^-+|-+$/g, '').slice(0, 40); }
function genInviteCode(){ const ch = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; let s = ''; for (let i = 0; i < 6; i++) s += ch[Math.floor(Math.random() * ch.length)]; return s; }
/* ---------- v1.2.1 원클릭 자동 연결 초대 링크 ----------
   형식: https://<앱>/?join=<orgId>&code=<inviteCode>#cfg=<base64url(JSON)>
   - #cfg= (URL 해시) 는 서버로 전송되지 않고 Referrer 에도 남지 않는다 (URL 조각은 HTTP 요청에 포함되지 않음).
   - 담는 값은 이 기기의 firebaseConfig 공개용 웹 설정 7개 키뿐이며, 저장소 소스에는 아무 값도 하드코딩하지 않는다.
   - 설정이 없거나 인코딩 결과가 너무 길면 기존 ?join=<orgId> 형태로 안전하게 fallback. */
const INVITE_CFG_MAX = 1500;
const INVITE_CFG_KEYS = ['apiKey', 'authDomain', 'projectId', 'storageBucket', 'messagingSenderId', 'appId', 'measurementId'];
const inviteNotice = { kind: '', text: '' };

function pickInviteConfig(cfg){
  if (!cfg || typeof cfg !== 'object' || Array.isArray(cfg)) return null;
  const out = {};
  INVITE_CFG_KEYS.forEach(k => { const v = cfg[k]; if (v !== undefined && v !== null && String(v).trim() !== '') out[k] = String(v).trim(); });
  if (!out.apiKey || !out.projectId) return null;
  return out;
}
function b64urlEncodeUtf8(str){
  const bytes = new TextEncoder().encode(String(str));
  let bin = '';
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
function b64urlDecodeUtf8(s){
  const t = String(s || '').replace(/-/g, '+').replace(/_/g, '/');
  const pad = t + '='.repeat((4 - (t.length % 4)) % 4);
  const bin = atob(pad);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder('utf-8').decode(bytes);
}
function encodeInviteConfig(cfg){
  const p = pickInviteConfig(cfg);
  if (!p) return '';
  try { return b64urlEncodeUtf8(JSON.stringify(p)); } catch (e) { return ''; }
}
function decodeInviteConfig(raw){
  const s = String(raw == null ? '' : raw).trim();
  if (!s) throw new Error('초대 링크에 Firebase 설정(#cfg) 값이 비어 있습니다.');
  if (s.length > 4096) throw new Error('초대 링크의 Firebase 설정(#cfg)이 너무 길어 읽을 수 없습니다.');
  if (!/^[A-Za-z0-9_-]+$/.test(s)) throw new Error('초대 링크의 Firebase 설정(#cfg) 형식이 올바르지 않습니다.');
  let obj = null;
  try { obj = JSON.parse(b64urlDecodeUtf8(s)); } catch (e) { obj = null; }
  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) throw new Error('초대 링크의 Firebase 설정(#cfg)이 손상되어 읽을 수 없습니다.');
  const cfg = {};
  INVITE_CFG_KEYS.forEach(k => { const v = obj[k]; if (typeof v === 'string' && v.trim()) cfg[k] = v.trim(); });
  if (!cfg.apiKey || !cfg.projectId) throw new Error('초대 링크의 Firebase 설정(#cfg)에 apiKey 또는 projectId 가 없습니다.');
  return cfg;
}
function inviteLink(orgId, inviteCode, presetKey, roleLabelHint){
  const id = String(orgId || '');
  const c = (st && st.settings && st.settings.collab) || null;
  const codeRaw = inviteCode !== undefined ? inviteCode : (c ? c.inviteCode : '');
  const code = String(codeRaw || '').trim();
  let url = APP_BASE_URL + '?join=' + encodeURIComponent(id);
  if (code) url += '&code=' + encodeURIComponent(code);
  if (presetKey) {
    url += '&role=' + encodeURIComponent(presetKey);
    // 이름이 기본값과 다를 때(이름 변경·커스텀 직위)만 UI 안내용 &rl=<직위 이름> 힌트를 붙인다 (권한은 서버 invite 문서가 강제)
    const p = presetByKey(presetKey);
    const dflt = p ? defaultPresetByKey(p.key) : null;
    const lbl = String(roleLabelHint || (p ? p.label : '') || '').slice(0, 30);
    if (lbl && (!dflt || (p && lbl !== dflt.label))) url += '&rl=' + encodeURIComponent(lbl);
  }
  const enc = c ? encodeInviteConfig(c.config) : '';
  if (enc && enc.length <= INVITE_CFG_MAX) url += '#cfg=' + enc;
  return url;
}
/* v1.2.4 초대 링크 ?role= / &rl= UI 힌트를 사람이 읽는 직위 이름으로 (권한 부여 아님 — 서버 invites/{code} 기준) */
function inviteHintLabel(roleKey, rlLabel){
  const rl = String(rlLabel || '').trim().slice(0, 30);
  if (rl) return rl;
  const k = String(roleKey || '').trim();
  if (!k) return '';
  const p = presetByKey(k);
  if (p && p.key !== 'admin') return p.label;
  if (!p && k !== 'admin' && k !== 'president' && k !== 'treasurer' && k !== 'professor' && !ROLE_META[k]) return k;
  return '';
}
function inviteMemberPayload(inv, code, user){
  const grade = INVITE_ROLE_GRADES.indexOf(inv.role) >= 0 ? inv.role : 'pending';
  const label = String(inv.roleLabel || '').slice(0, 30);
  return {
    role: grade, roleLabel: label, roleName: label, presetKey: String(inv.presetKey || ''),
    canAudit: inv.canAudit === true, maskSensitive: inv.maskSensitive === true,
    email: (user && user.email) || '', displayName: (user && user.displayName) || '',
    joinedAt: nowStamp(), status: grade === 'pending' ? 'pending' : 'active',
    inviteCode: String(code || ''), joinedVia: 'invite'
  };
}
function validInviteDoc(inv){
  if (!inv || typeof inv !== 'object') return false;
  if (inv.active !== true) return false;
  if (INVITE_ROLE_GRADES.indexOf(inv.role) < 0) return false;
  if (inv.role === 'admin' || inv.presetKey === 'admin' || inv.presetKey === 'president') return false;
  return true;
}
function setInviteNotice(kind, text){ inviteNotice.kind = kind || ''; inviteNotice.text = text || ''; }
function inviteNoticeHTML(){
  if (!inviteNotice.text) return '';
  const cls = inviteNotice.kind === 'ok' ? 'ok' : (inviteNotice.kind === 'error' ? 'err' : 'warn');
  return '<div class="invite-banner ' + cls + '" id="inviteBanner" role="status">' + inviteNotice.text + '</div>';
}
function cleanInviteHash(){
  try {
    const h = String(location.hash || '');
    if (!h) return;
    const hp = new URLSearchParams(h.replace(/^#/, ''));
    if (!hp.has('cfg')) return;
    hp.delete('cfg');
    const rest = hp.toString();
    history.replaceState(null, '', location.pathname + location.search + (rest ? '#' + rest : ''));
  } catch (e) { try { history.replaceState(null, '', location.pathname + location.search); } catch (e2) {} }
}
function cleanInviteUrlAll(){
  try { history.replaceState(null, '', location.pathname); } catch (e) {}
}
function mapJson(list){ const m = {}; (list || []).forEach(x => { if (x && x.id) m[x.id] = JSON.stringify(x); }); return m; }

function validateFirebaseConfig(cfg){
  const c = cfg && typeof cfg === 'object' ? cfg : {};
  const missing = [];
  if (!c.apiKey || String(c.apiKey).trim().length < 10 || /\s/.test(String(c.apiKey))) missing.push('apiKey');
  if (!c.projectId || !String(c.projectId).trim()) missing.push('projectId');
  if (!c.appId || !String(c.appId).trim()) missing.push('appId');
  if (!c.authDomain || !String(c.authDomain).trim()) missing.push('authDomain');
  if (missing.length) throw new Error('firebaseConfig에 ' + missing.join('·') + ' 값이 없거나 올바르지 않습니다. Firebase 콘솔 → 프로젝트 설정 → 일반 → 내 앱 → 웹 앱의 firebaseConfig를 통째로 붙여넣으세요.');
  const out = {};
  ['apiKey', 'authDomain', 'projectId', 'storageBucket', 'messagingSenderId', 'appId', 'measurementId'].forEach(k => { if (c[k] !== undefined && c[k] !== null && c[k] !== '') out[k] = String(c[k]).trim(); });
  return out;
}
function parseFirebaseConfig(raw){
  const text = String(raw == null ? '' : raw).trim();
  if (!text) throw new Error('firebaseConfig가 비어 있습니다. Firebase 콘솔 → 프로젝트 설정 → 일반 → 내 앱 → 웹 앱의 firebaseConfig를 붙여넣으세요.');
  let obj = null;
  try { obj = JSON.parse(text); } catch (e) { obj = null; }
  if (!obj) {
    const m = text.match(/\{[\s\S]*\}/);
    if (m) {
      const body = m[0]
        .replace(/\/\/[^\n]*/g, '')
        .replace(/([{,\s])([A-Za-z_][A-Za-z0-9_]*)\s*:/g, '$1"$2":')
        .replace(/'([^']*)'/g, '"$1"')
        .replace(/,\s*([}\]])/g, '$1');
      try { obj = JSON.parse(body); } catch (e) { obj = null; }
    }
  }
  if (obj && obj.default && typeof obj.default === 'object') obj = obj.default;
  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) {
    throw new Error('firebaseConfig 형식이 올바르지 않습니다. Firebase 콘솔에 보이는 const firebaseConfig = {...}; 코드를 그대로 복사해 붙여넣어 주세요.');
  }
  return validateFirebaseConfig(obj);
}

/* 영수증 사진: 무료 한도를 아끼기 위해 긴 변 1280px · JPEG q0.75 로 브라우저에서 압축 */
function compressPhotoDataUrl(img){
  const w0 = img.naturalWidth || img.width || 1, h0 = img.naturalHeight || img.height || 1;
  const k = Math.min(1, PHOTO_MAX_SIDE / Math.max(w0, h0));
  const w = Math.max(1, Math.round(w0 * k)), h = Math.max(1, Math.round(h0 * k));
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  cv.getContext('2d').drawImage(img, 0, 0, w, h);
  return cv.toDataURL('image/jpeg', PHOTO_QUALITY);
}

let fbSdkPromise = null;
let fbSdkOverride = null;
function loadFirebaseSdk(){
  if (collabRt.sdk) return Promise.resolve(collabRt.sdk);
  if (!fbSdkOverride && typeof window !== 'undefined' && window.__COUNCIL_FB_SDK__) fbSdkOverride = window.__COUNCIL_FB_SDK__; // 테스트·검증용 주입 슬롯
  if (fbSdkOverride) { collabRt.sdk = fbSdkOverride; return Promise.resolve(collabRt.sdk); }
  if (fbSdkPromise) return fbSdkPromise;
  const base = 'https://www.gstatic.com/firebasejs/' + FIREBASE_SDK_VERSION + '/';
  fbSdkPromise = Promise.all([
    import(base + 'firebase-app.js'),
    import(base + 'firebase-auth.js'),
    import(base + 'firebase-firestore.js')
  ]).then(mods => {
    const appM = mods[0], authM = mods[1], fsM = mods[2];
    collabRt.sdk = {
      initializeApp: appM.initializeApp, deleteApp: appM.deleteApp,
      getAuth: authM.getAuth, onAuthStateChanged: authM.onAuthStateChanged,
      signInWithEmailAndPassword: authM.signInWithEmailAndPassword,
      createUserWithEmailAndPassword: authM.createUserWithEmailAndPassword,
      signInWithPopup: authM.signInWithPopup, GoogleAuthProvider: authM.GoogleAuthProvider,
      signInAnonymously: authM.signInAnonymously,
      signOut: authM.signOut,
      getFirestore: fsM.getFirestore, doc: fsM.doc, collection: fsM.collection,
      getDoc: fsM.getDoc, setDoc: fsM.setDoc, deleteDoc: fsM.deleteDoc, updateDoc: fsM.updateDoc, getDocs: fsM.getDocs, onSnapshot: fsM.onSnapshot
    };
    return collabRt.sdk;
  }).catch(e => { fbSdkPromise = null; throw e; });
  return fbSdkPromise;
}

function collabUnsubscribeData(){
  (collabRt.dataUnsubs || []).forEach(u => { try { u(); } catch (e) {} });
  collabRt.dataUnsubs = [];
  unsubscribeMembersList();
  collabRt.membersDeniedSig = '';
}
function collabUnsubscribeAll(){
  collabUnsubscribeData();
  if (collabRt.memberUnsub) { try { collabRt.memberUnsub(); } catch (e) {} collabRt.memberUnsub = null; }
  if (collabRt.orgUnsub) { try { collabRt.orgUnsub(); } catch (e) {} collabRt.orgUnsub = null; }
}
function orgDocPath(orgId){ return 'organizations/' + orgId; }

/* ---------- v1.2.4 직위 지정 초대 저장소 (실제 Firestore · 테스트/오프라인에서는 주입 가능) ---------- */
let inviteStoreOverride = null;
function defaultInviteStore(){
  return {
    async save(orgId, code, data){ const sdk = collabRt.sdk, db = collabRt.db; await sdk.setDoc(sdk.doc(db, orgDocPath(orgId), 'invites', code), data); },
    async update(orgId, code, patch){ const sdk = collabRt.sdk, db = collabRt.db; await sdk.updateDoc(sdk.doc(db, orgDocPath(orgId), 'invites', code), patch); },
    async load(orgId){
      const sdk = collabRt.sdk, db = collabRt.db;
      if (!sdk || !db || !sdk.getDocs) return [];
      const snap = await sdk.getDocs(sdk.collection(db, orgDocPath(orgId), 'invites'));
      return (snap.docs || []).map(d => Object.assign({ code: d.id }, d.data()));
    }
  };
}
function inviteStore(){ return inviteStoreOverride || defaultInviteStore(); }
function inviteStoreReady(){
  if (inviteStoreOverride) return true;
  const c = collabState();
  return !!(c.configured && c.config && c.orgId && collabRt.db && collabRt.sdk && c.uid);
}
function normalizeInviteDoc(x){
  if (!x || typeof x !== 'object' || !x.code) return null;
  return { code: String(x.code).toUpperCase(), role: x.role || 'pending', roleLabel: x.roleLabel || '', presetKey: x.presetKey || '', canAudit: x.canAudit === true, maskSensitive: x.maskSensitive === true, createdBy: x.createdBy || '', createdAt: x.createdAt || '', active: x.active !== false, shortUrl: isValidShortUrl(x.shortUrl) ? String(x.shortUrl).trim() : '' };
}
async function loadInvites(){
  const c = collabState();
  if (!inviteStoreReady()) return [];
  try {
    const list = await inviteStore().load(c.orgId);
    const arr = (list || []).map(normalizeInviteDoc).filter(Boolean).filter(x => x.active !== false);
    if (!c.shortLinks || typeof c.shortLinks !== 'object') c.shortLinks = {};
    arr.forEach(x => { if (x.shortUrl) c.shortLinks[x.code] = x.shortUrl; });
    const j = JSON.stringify(arr);
    if (j !== JSON.stringify(c.invites || [])) { c.invites = arr; save({remote: true}); if (ui.tab === 'settings') render(); }
    return c.invites || [];
  } catch (e) { console.warn('초대 목록을 불러오지 못했습니다', e); return (c.invites || []); }
}
async function syncRolePresetsToRemote(){
  const c = collabState();
  if (!(collabActive() && collabRt.db && collabRt.sdk && c.status === 'online')) return;
  if (!canAdmin()) return;
  try {
    await collabRt.sdk.setDoc(collabRt.sdk.doc(collabRt.db, 'organizations', c.orgId), { rolePresets: deepClone(rolePresets()) }, { merge: true });
  } catch (e) { console.warn('직위 프리셋 동기화 실패', e); }
}

function handleCollabError(e, fallback){
  const code = String((e && e.code) || '');
  const msgRaw = String((e && e.message) || code || e || '');
  const c = collabState();
  let msg;
  let status;
  if (/permission-denied|permission_denied|PERMISSION_DENIED/i.test(code + ' ' + msgRaw) || /Missing or insufficient permissions/i.test(msgRaw)) {
    status = 'error'; msg = '권한 오류 — 이 역할로는 서버에 저장할 수 없습니다. 보안 규칙 게시 여부와 팀원 역할을 확인하세요.';
  } else if (/unavailable|offline|network|failed to fetch|networkerror/i.test(code + ' ' + msgRaw)) {
    status = 'offline'; msg = '오프라인 대기 — 연결되면 자동으로 다시 동기화합니다.';
  } else {
    status = 'error'; msg = (fallback || 'Firebase 오류') + ': ' + msgRaw.slice(0, 120);
  }
  c.status = status; c.statusMsg = msg;
  save({remote: true}); updateHeader();
  if (ui.tab === 'settings') render();
  toast(msg);
}

function metaPayload(){
  return { bankBalance: st.settings.bankBalance === undefined ? null : st.settings.bankBalance, taskDone: st.taskDone || {}, budgetPlan: st.settings.budgetPlan || { carryover: 0, headcounts: {}, allocations: {} }, updatedAt: nowStamp() };
}
function applyRemoteCol(col, snap){
  if (collabRt.applying) return;
  const c = collabState();
  const items = snap.docs.map(d => Object.assign({}, d.data(), {id: d.id}));
  // 클라우드가 비어 있고 아직 첫 업로드를 안 했으면 로컬 자료를 지우지 않는다
  if (!items.length && !c.migratedAt) {
    const localList = col === 'todos' ? st.tasks : (st[col] || []);
    if (localList && localList.length) { c.cloudEmpty = true; save({remote: true}); if (ui.tab === 'settings') render(); return; }
  }
  collabRt.applying = true;
  try {
    if (col === 'todos') st.tasks = items.map(x => ({id: x.id, title: x.title || '', dueDate: x.dueDate || todayStr(), done: !!x.done, manual: true, eventId: x.eventId || null}));
    else st[col] = items;
    const list = col === 'todos' ? st.tasks : st[col];
    collabRt.lastPushed[col] = mapJson(list);
    c.cloudEmpty = false; c.lastSyncAt = nowStamp();
    save({remote: true}); render();
  } finally { collabRt.applying = false; }
}
function applyRemoteRulepack(snap){
  if (collabRt.applying) return;
  const c = collabState();
  if (!snap.exists()) return;
  const d = snap.data() || {};
  const rev = Number(d.rev) || 0;
  if (d.rulepack && rev > collabRt.lastRuleRev) {
    collabRt.applying = true;
    try { st.rulepack = deepMerge(deepClone(DEFAULT_RULEPACK), d.rulepack); collabRt.lastRuleRev = rev; collabRt.lastPushed.rulepack = JSON.stringify(st.rulepack); save({remote: true}); render(); }
    finally { collabRt.applying = false; }
  }
}
function applyRemoteMeta(snap){
  if (collabRt.applying) return;
  if (!snap.exists()) return;
  const d = snap.data() || {};
  collabRt.applying = true;
  try {
    if (d.bankBalance !== undefined) st.settings.bankBalance = d.bankBalance;
    if (d.taskDone && typeof d.taskDone === 'object') st.taskDone = d.taskDone;
    if (d.budgetPlan && typeof d.budgetPlan === 'object') {
      const bp = budgetPlan();
      if (d.budgetPlan.carryover !== undefined) bp.carryover = d.budgetPlan.carryover;
      if (d.budgetPlan.headcounts && typeof d.budgetPlan.headcounts === 'object') bp.headcounts = d.budgetPlan.headcounts;
      if (d.budgetPlan.allocations && typeof d.budgetPlan.allocations === 'object') bp.allocations = d.budgetPlan.allocations;
    }
    collabRt.lastPushed.meta = JSON.stringify(metaPayload());
    collabState().lastSyncAt = nowStamp();
    save({remote: true}); render();
  } finally { collabRt.applying = false; }
}

function subscribeData(){
  if (!collabRt.db || !collabRt.sdk) return;
  if (collabRt.dataUnsubs && collabRt.dataUnsubs.length) return;
  const db = collabRt.db, orgId = collabState().orgId, sdk = collabRt.sdk;
  const onErr = (e) => handleCollabError(e, '실시간 동기화 권한 오류');
  ['events','docs','receipts','ledger','audits','org','comments','todos'].forEach(col => {
    collabRt.dataUnsubs.push(sdk.onSnapshot(sdk.collection(db, orgDocPath(orgId), col), snap => applyRemoteCol(col, snap), onErr));
  });
  collabRt.dataUnsubs.push(sdk.onSnapshot(sdk.doc(db, orgDocPath(orgId), 'rulepack', 'current'), snap => applyRemoteRulepack(snap), onErr));
  collabRt.dataUnsubs.push(sdk.onSnapshot(sdk.doc(db, orgDocPath(orgId), 'meta', 'settings'), snap => applyRemoteMeta(snap), onErr));
  // v1.3.2: members 전체 목록은 회장·감사 권한(canAdmin || canAuditRole)만 구독할 수 있다(Firestore 규칙).
  //   일반 열람(viewer)은 본인 문서(subscribeMember)만 구독 — v1.3.1 은 members 목록 permission-denied 로 상태가 🔴 권한 오류가 됐다.
  subscribeMembersList();
  collabRt.dataUnsubs.push(sdk.onSnapshot(sdk.collection(db, orgDocPath(orgId), 'auditLogs'), snap => {
    collabState().auditLogs = snap.docs.map(d => Object.assign({id: d.id}, d.data())).slice(-100);
    save({remote: true});
  }, onErr));
  const c = collabState();
  if (c.status !== 'online') { c.status = 'online'; c.statusMsg = '실시간 동기화 중'; save({remote: true}); updateHeader(); if (ui.tab === 'settings') render(); }
}

/* ---------- v1.3.2 팀원 목록(members 컬렉션) 구독 — 회장·감사 권한 전용 ----------
   firebase/firestore.rules: allow read: if signedIn() && (request.auth.uid == uid || isAdmin(orgId) || canAudit(orgId));
   → members/{uid} 단건(본인)은 누구나, 컬렉션 전체 목록은 회장·총무부장·대의원(canAudit === true)만 읽을 수 있다. */
function canAuditRole(){ return !!perm('audit'); }
function canListMembers(){ return canAdmin() || canAuditRole(); }
function isCollabPermissionError(e){
  const code = String((e && e.code) || '');
  const msg = String((e && e.message) || code || e || '');
  return /permission-denied|permission_denied|PERMISSION_DENIED/i.test(code + ' ' + msg) || /Missing or insufficient permissions/i.test(msg);
}
/* 역할·직위·권한이 바뀌면 서명이 달라져 거부 기록(membersDeniedSig)이 자동 해제된다 */
function membersPermSig(){
  const c = collabState();
  return [c.role || '', c.presetKey || '', c.canAudit === true ? '1' : '0', canAdmin() ? 'a' : '-', canAuditRole() ? 'u' : '-'].join('|');
}
function unsubscribeMembersList(){
  if (collabRt.membersUnsub) { try { collabRt.membersUnsub(); } catch (e) {} collabRt.membersUnsub = null; }
}
function subscribeMembersList(){
  const sdk = collabRt.sdk, db = collabRt.db;
  if (!sdk || !db) return;
  if (collabRt.membersUnsub) return;
  if (!canListMembers()) return;
  const sig = membersPermSig();
  if (collabRt.membersDeniedSig && collabRt.membersDeniedSig === sig) return;
  const orgId = collabState().orgId;
  collabRt.membersDeniedSig = '';
  collabRt.membersUnsub = sdk.onSnapshot(sdk.collection(db, orgDocPath(orgId), 'members'), snap => {
    collabState().members = snap.docs.map(d => Object.assign({uid: d.id}, d.data()));
    save({remote: true}); if (ui.tab === 'settings') render();
  }, e => {
    collabRt.membersUnsub = null;
    if (isCollabPermissionError(e)) {
      // v1.3.2: members 목록에서만 permission-denied — 다른 구독은 정상이므로 전체 상태(🟢 실시간 동기화 중)를 🔴 권한 오류로 덮지 않는다
      collabRt.membersDeniedSig = sig;
      console.warn('팀원 목록을 읽을 권한이 없어 팀원 목록 동기화만 건너뜁니다', e);
      return;
    }
    handleCollabError(e, '실시간 동기화 권한 오류');
  });
}
/* 데이터 구독이 살아 있을 때만 역할 변화에 맞춰 members 목록 구독을 켜고/끈다 */
function syncMembersListSubscription(){
  if (!(collabRt.dataUnsubs && collabRt.dataUnsubs.length)) return;
  if (canListMembers()) subscribeMembersList(); else unsubscribeMembersList();
}

function subscribeMember(memRef, uid){
  const sdk = collabRt.sdk, db = collabRt.db, orgId = collabState().orgId;
  if (collabRt.memberUnsub) { try { collabRt.memberUnsub(); } catch (e) {} }
  collabRt.memberUnsub = sdk.onSnapshot(memRef, snap => {
    const c = collabState();
    const d = snap.data() || {};
    c.role = d.role || 'pending';
    c.roleName = d.roleName || '';
    c.roleLabel = d.roleLabel || '';
    c.presetKey = d.presetKey || '';
    c.canAudit = d.canAudit === true;
    c.maskSensitive = d.maskSensitive === true;
    if (d.displayName) c.displayName = d.displayName;
    if (d.email && !c.email) c.email = d.email;
    if (c.role === 'pending') { c.status = 'pending'; c.statusMsg = '관리자 승인 대기 중'; collabUnsubscribeData(); }
    else { subscribeData(); syncMembersListSubscription(); } // v1.3.2: viewer→admin/delegate 등 역할이 바뀌면 members 목록 구독 재판정
    if (c.autoAssignedRole) {
      const lbl = c.autoAssignedRole; c.autoAssignedRole = '';
      toast('🎉 [' + lbl + '] 직위가 자동 부여됐어요 — 바로 업무를 시작할 수 있어요');
    }
    // v1.3.0: 회장(admin)으로 로그인하면 활성 초대장 목록을 한 번 불러온다 (승인번호·초대장 카드에 표시)
    if (inviteStoreReady() && canAdmin()) {
      const ikey = c.orgId + '|' + (c.uid || '');
      if (collabRt.invitesLoadedKey !== ikey) { collabRt.invitesLoadedKey = ikey; loadInvites().catch(() => {}); }
    }
    save({remote: true}); render();
  }, err => handleCollabError(err, '팀원 정보 오류'));
  if (collabRt.orgUnsub) { try { collabRt.orgUnsub(); } catch (e) {} }
  collabRt.orgUnsub = sdk.onSnapshot(sdk.doc(db, orgDocPath(orgId)), s => {
    if (s.exists()) {
      const d = s.data() || {}; const c = collabState();
      if (d.name) c.orgName = d.name;
      if (d.inviteCode) c.inviteCode = d.inviteCode;
      if (Array.isArray(d.rolePresets) && d.rolePresets.length) {
        const incoming = JSON.stringify(normalizeRolePresets(d.rolePresets));
        if (incoming !== JSON.stringify(rolePresets())) {
          st.settings.rolePresets = JSON.parse(incoming);
          // v1.3.2: 커스텀 직위(예: 회장비서·감사 직위)의 권한이 도착하면 members 목록 구독 필요 여부를 다시 판정
          syncMembersListSubscription();
          save({remote: true}); if (ui.tab === 'settings') render();
        }
      }
      save({remote: true}); if (ui.tab === 'settings') render();
    }
  }, () => {});
}

async function handleAuthUser(user){
  const c = collabState(), sdk = collabRt.sdk, db = collabRt.db;
  if (!user) {
    collabUnsubscribeData();
    c.uid = ''; c.email = ''; c.role = ''; c.roleLabel = ''; c.presetKey = ''; c.status = 'need_login'; c.statusMsg = '로그인이 필요합니다';
    save({remote: true}); render(); return;
  }
  const viaPin = user.isAnonymous === true || (c.authMode === 'anon' && !user.email);
  if (!user.isAnonymous && user.email) c.authMode = ''; // 이메일·Google 계정으로 로그인되면 승인번호 입장 모드 해제
  c.uid = user.uid; c.email = user.email || '';
  if (user.displayName) c.displayName = user.displayName;
  // v1.3.1: Firebase 세션이 복원되면(uid 확정) 즉시 다시 그린다 — [📨 초대장 만들기] 카드가 로그인 안내에 머물지 않고 바로 실제 폼으로 전환
  save({remote: true}); if (ui.tab === 'settings') render();
  if (inviteNotice.kind === 'ok') { inviteNotice.kind = ''; inviteNotice.text = ''; }
  const orgRef = sdk.doc(db, 'organizations', c.orgId);
  let orgSnap;
  try { orgSnap = await sdk.getDoc(orgRef); } catch (e) { pinJoining = false; handleCollabError(e, '팀 정보를 읽지 못했습니다'); return; }
  let isFounder = false;
  if (!orgSnap.exists()) {
    if (viaPin) {
      // v1.3.0: 승인번호로 들어온 사람은 팀을 새로 만들지 않는다 — 잘못된 초대장 링크 안내
      const msg = '⚠️ 초대장의 팀을 찾을 수 없어요. ' + adminLabel() + '님께 초대장 링크를 다시 받아 주세요.';
      setInviteNotice('error', msg); c.pinJoinError = msg; c.status = 'need_login'; c.statusMsg = '팀을 찾을 수 없음';
      try { await sdk.signOut(collabRt.auth); } catch (e) {}
      c.uid = ''; pinJoining = false; save({remote: true}); render(); toast(msg); return;
    }
    isFounder = true;
    if (!c.inviteCode) c.inviteCode = genInviteCode();
    try {
      await sdk.setDoc(orgRef, { name: c.orgName || c.orgId, createdBy: user.uid, inviteCode: c.inviteCode, createdAt: nowStamp(), rolePresets: deepClone(rolePresets()) });
    } catch (e) { pinJoining = false; handleCollabError(e, '팀을 만들지 못했습니다'); return; }
  } else {
    const od = orgSnap.data() || {};
    if (od.name) c.orgName = od.name;
    if (od.inviteCode) c.inviteCode = od.inviteCode;
    if (Array.isArray(od.rolePresets) && od.rolePresets.length) {
      const incoming = JSON.stringify(normalizeRolePresets(od.rolePresets));
      if (incoming !== JSON.stringify(rolePresets())) st.settings.rolePresets = JSON.parse(incoming);
    }
    if (od.createdBy === user.uid) isFounder = true;
  }
  const memRef = sdk.doc(db, orgDocPath(c.orgId), 'members', user.uid);
  let memSnap;
  try { memSnap = await sdk.getDoc(memRef); } catch (e) { pinJoining = false; handleCollabError(e, '팀원 정보를 읽지 못했습니다'); return; }
  if (!memSnap.exists()) {
    const entered = String(c.enteredInvite || '').trim().toUpperCase();
    const code = String(c.inviteCode || '').toUpperCase();
    // v1.3.0: 승인번호 6자리 입장 — 익명 로그인 뒤 invites/{pin} 확인 → 승인 대기 없이 즉시 해당 직위로 업무 시작
    if (viaPin && !isFounder) {
      let inv = null;
      if (isPinCode(entered)) {
        try {
          const invSnap = await sdk.getDoc(sdk.doc(db, orgDocPath(c.orgId), 'invites', entered));
          if (invSnap.exists()) inv = invSnap.data() || {};
        } catch (e) { inv = null; }
      }
      if (!inv || !validInviteDoc(inv)) {
        const msg = '⚠️ 유효하지 않거나 취소된 승인번호예요. ' + adminLabel() + '님께 다시 확인해 주세요.';
        setInviteNotice('error', esc(msg)); c.pinJoinError = msg; c.status = 'need_login'; c.statusMsg = '승인번호 확인 필요';
        try { await sdk.signOut(collabRt.auth); } catch (e) {}
        c.uid = ''; c.role = ''; c.roleLabel = ''; c.presetKey = ''; c.canAudit = false; c.maskSensitive = false;
        pinJoining = false; save({remote: true}); render(); toast(msg); return;
      }
      const displayName = c.displayName || c.pinDraftName || user.displayName || '';
      const payload = pinMemberPayload(inv, entered, displayName, user);
      try {
        await sdk.setDoc(memRef, payload);
        memSnap = await sdk.getDoc(memRef);
      } catch (e) {
        const msg = '⚠️ 승인번호로 팀에 들어가지 못했어요. ' + adminLabel() + '님께 규칙 게시 여부를 확인해 주세요. (' + String((e && e.code) || (e && e.message) || e).slice(0, 60) + ')';
        setInviteNotice('error', esc(msg)); c.pinJoinError = msg; c.status = 'need_login'; c.statusMsg = '입장 실패';
        try { await sdk.signOut(collabRt.auth); } catch (e2) {}
        c.uid = ''; pinJoining = false; save({remote: true}); render(); toast(msg); return;
      }
      setInviteNotice('', ''); c.pinJoinError = ''; c.pinDraftCode = ''; c.pinDraftName = '';
      c.autoAssignedRole = payload.roleLabel || payload.presetKey || payload.role;
      pinJoining = false; save({remote: true});
      subscribeMember(memRef, user.uid);
      return;
    }
    // v1.2.4: 직위 지정 초대(invites/{code}) 조회 — 실제 부여 권한은 서버(보안 규칙)가 invite.role 로 강제
    let inv = null;
    if (!isFounder && entered && /^[A-Z0-9]{4,12}$/.test(entered)) {
      try {
        const invSnap = await sdk.getDoc(sdk.doc(db, orgDocPath(c.orgId), 'invites', entered));
        if (invSnap.exists()) inv = invSnap.data() || {};
      } catch (e) { inv = null; }
    }
    if (!isFounder && inv) {
      if (!validInviteDoc(inv)) {
        setInviteNotice('warn', '⚠️ 이 초대 링크는 <b>취소되었거나 만료</b>되어 사용할 수 없어요. ' + esc(adminLabel()) + '에게 새 초대 링크를 받아 주세요.');
        c.status = 'need_login'; c.statusMsg = '초대 취소·만료'; save({remote: true}); render(); return;
      }
      const payload = inviteMemberPayload(inv, entered, user);
      try {
        await sdk.setDoc(memRef, payload);
        memSnap = await sdk.getDoc(memRef);
      } catch (e) { handleCollabError(e, '초대 직위 자동 부여 실패'); return; }
      c.autoAssignedRole = payload.roleLabel || payload.presetKey || payload.role;
    } else if (!isFounder && code && entered !== code) {
      toast('초대 코드가 맞지 않습니다 — ' + adminLabel() + '에게 받은 6자리 초대 코드를 입력하세요');
      c.status = 'need_login'; c.statusMsg = '초대 코드 확인 필요'; save({remote: true}); render(); return;
    } else {
      const role = isFounder ? 'admin' : 'pending';
      try {
        await sdk.setDoc(memRef, { role, roleName: isFounder ? adminLabel() : '', email: user.email || '', displayName: user.displayName || '', joinedAt: nowStamp(), status: role === 'admin' || role === 'president' ? 'active' : 'pending', inviteCode: entered });
        memSnap = await sdk.getDoc(memRef);
      } catch (e) { handleCollabError(e, '팀원 등록 실패'); return; }
    }
  }
  subscribeMember(memRef, user.uid);
}

/* v1.3.0: 익명 로그인으로 승인번호 입장 시작 */
async function startAnonPinJoin(){
  const c = collabState();
  if (!collabRt.sdk || !collabRt.auth || !collabRt.db) await ensureAuthAndStart();
  const sdk = collabRt.sdk;
  if (!collabRt.auth) throw new Error('Firebase 인증을 시작하지 못했습니다');
  const cur = collabRt.auth.currentUser || null;
  if (cur && cur.isAnonymous && cur.uid) {
    await handleAuthUser(cur);
  } else if (!cur) {
    await sdk.signInAnonymously(collabRt.auth);
  } else if (!cur.isAnonymous) {
    pinJoining = false;
    const msg = '이미 다른 계정으로 로그인되어 있어요. 아래 ⚙️ 고급 설정 (회장님·개발자용)에서 로그아웃한 뒤 다시 [시작하기]를 눌러 주세요.';
    c.pinJoinError = msg; save({remote: true}); render(); toast(msg);
  }
}
function handlePinAuthError(e){
  const code = String((e && e.code) || '');
  const raw = String((e && e.message) || e || '');
  let msg;
  if (/operation-not-allowed/i.test(code + ' ' + raw)) {
    msg = "회장님이 Firebase 콘솔에서 '익명(Anonymous)' 로그인을 한 번 켜 주셔야 해요. (Authentication → Sign-in method → 익명 → 사용 설정)";
  } else if (/network|offline|failed to fetch|unavailable/i.test(code + ' ' + raw)) {
    msg = '인터넷 연결을 확인한 뒤 다시 [시작하기]를 눌러 주세요.';
  } else {
    msg = '시작하지 못했어요: ' + (raw || code || '알 수 없는 오류').slice(0, 140);
  }
  const c = collabState();
  c.pinJoinError = msg; c.status = 'need_login'; c.statusMsg = msg;
  pinJoining = false; save({remote: true});
  if (ui.tab === 'settings') render();
  toast(msg);
}

async function ensureAuthAndStart(){
  const c = collabState();
  const sdk = await loadFirebaseSdk();
  // v1.3.0: 승인번호(익명) 세션은 자동 복원 — 로그아웃하지 않고 저장된 세션을 그대로 이어 쓴다
  if (collabRt.auth && c.authMode !== 'anon') { try { await sdk.signOut(collabRt.auth); } catch (e) {} }
  collabUnsubscribeAll();
  if (collabRt.app) { try { await sdk.deleteApp(collabRt.app); } catch (e) {} collabRt.app = null; }
  collabRt.sdk = sdk;
  collabRt.app = sdk.initializeApp(c.config);
  collabRt.auth = sdk.getAuth(collabRt.app);
  collabRt.db = sdk.getFirestore(collabRt.app);
  collabRt.orgId = c.orgId;
  collabRt.lastPushed = {}; collabRt.lastRuleRev = 0;
  sdk.onAuthStateChanged(collabRt.auth, (user) => { handleAuthUser(user).catch(e => { pinJoining = false; handleCollabError(e, '로그인 처리 실패'); }); });
}

function collabOnSave(){
  if (!collabActive() || collabRt.applying || !collabRt.db) return;
  if (collabState().status !== 'online') return;
  clearTimeout(collabRt.pushTimer);
  collabRt.pushTimer = setTimeout(() => { pushLocalChanges().catch(e => handleCollabError(e, '동기화 실패')); }, 500);
}

async function pushLocalChanges(){
  if (collabRt.applying || !collabRt.db || !collabActive()) return;
  const c = collabState(), sdk = collabRt.sdk, db = collabRt.db, orgId = c.orgId;
  if (c.status !== 'online') return;
  const role = canonRole(currentRole());
  const cols = ['events','docs','receipts','ledger','audits','org','comments','todos'];
  for (const col of cols) {
    if (role !== 'president' && role !== 'treasurer' && col !== 'comments') continue;
    const list = col === 'todos' ? st.tasks.filter(t => t.manual !== false).map(t => ({id: t.id, title: t.title, dueDate: t.dueDate, done: !!t.done, manual: true, eventId: t.eventId || null})) : (st[col] || []);
    const map = mapJson(list);
    const prev = collabRt.lastPushed[col] || {};
    for (const id in map) {
      if (prev[id] !== map[id]) { await sdk.setDoc(sdk.doc(db, orgDocPath(orgId), col, id), JSON.parse(map[id])); }
    }
    for (const id in prev) {
      if (!(id in map)) { await sdk.deleteDoc(sdk.doc(db, orgDocPath(orgId), col, id)); }
    }
    collabRt.lastPushed[col] = map;
  }
  if (role === 'president' || role === 'treasurer') {
    const meta = metaPayload(); const mj = JSON.stringify(meta);
    if (collabRt.lastPushed.meta !== mj) { collabRt.lastPushed.meta = mj; await sdk.setDoc(sdk.doc(db, orgDocPath(orgId), 'meta', 'settings'), meta); }
  }
  if (role === 'president') {
    const rj = JSON.stringify(st.rulepack);
    if (collabRt.lastPushed.rulepack !== rj) {
      collabRt.lastRuleRev = Date.now();
      collabRt.lastPushed.rulepack = rj;
      await sdk.setDoc(sdk.doc(db, orgDocPath(orgId), 'rulepack', 'current'), { rulepack: st.rulepack, rev: collabRt.lastRuleRev, by: c.email, at: nowStamp() });
    }
  }
  c.lastSyncAt = nowStamp();
}

function logAudit(action, detail){
  const c = collabState();
  const entry = { id: uid(st, 'al'), at: nowStamp(), uid: c.uid || '', email: c.email || (st.settings.deviceName || '로컬'), role: currentRole(), action, detail: detail || '' };
  if (!Array.isArray(c.auditLogs)) c.auditLogs = [];
  c.auditLogs.push(entry);
  if (c.auditLogs.length > 100) c.auditLogs = c.auditLogs.slice(-100);
  if (collabActive() && collabRt.db && c.status === 'online' && ['president','treasurer'].includes(canonRole(currentRole()))) {
    try { collabRt.sdk.setDoc(collabRt.sdk.doc(collabRt.db, orgDocPath(c.orgId), 'auditLogs', entry.id), entry).catch(() => {}); } catch (e) {}
  }
}

async function uploadReceiptPhoto(rcId, dataUrl){
  try {
    const base = 'https://www.gstatic.com/firebasejs/' + FIREBASE_SDK_VERSION + '/';
    const stMod = await import(base + 'firebase-storage.js');
    if (!collabRt.app) return;
    const storage = stMod.getStorage(collabRt.app);
    const ref = stMod.ref(storage, orgDocPath(collabState().orgId) + '/receipts/' + rcId + '.jpg');
    await stMod.uploadString(ref, dataUrl, 'data_url');
    const url = await stMod.getDownloadURL(ref);
    const r = receiptById(rcId); if (r) { r.photoUrl = url; save(); render(); }
  } catch (e) { toast('사진 클라우드 업로드 실패 — 사진은 이 기기에 저장되었습니다'); }
}

/* ---------- 확인·승인 코멘트 ---------- */
function commentCardHTML(ev){
  const cs = (st.comments || []).filter(c => c.eventId === ev.id).sort((a, b) => String(a.createdAt || '').localeCompare(String(b.createdAt || '')));
  const rm = roleMeta();
  const who = collabState().email || st.settings.deviceName || '이 기기';
  let h = '<div class="card" id="wsComments" data-ev="' + esc(ev.id) + '">' +
    '<div class="row" style="margin-bottom:4px"><b>💬 확인·승인 코멘트</b>' + badge('gray', '읽기 전용도 의견 남기기 가능') + '</div>';
  if (!cs.length) h += '<div class="muted small">아직 코멘트가 없습니다. 예: “예산안 확인했습니다.”</div>';
  cs.forEach(c => {
    const cm = ROLE_META[c.role] || ROLE_META.local;
    h += '<div class="comment-item" data-comment-id="' + esc(c.id) + '"><div class="row"><span class="badge ' + cm.badge + '">' + esc(c.roleLabel || cm.label) + '</span><b class="small">' + esc(c.author || '') + '</b><span class="spacer"></span><span class="tiny muted">' + esc(c.createdAt || '') + '</span></div><div class="comment-text">' + esc(c.text || '') + '</div></div>';
  });
  h += '<div class="row" style="margin-top:6px;align-items:flex-start">' +
    '<textarea id="newCommentText" rows="2" placeholder="확인·승인 의견 (예: 예산안 확인했습니다 · 영수증 10-31-02 재촬영 필요)" style="flex:1;min-width:120px"></textarea>' +
    '<button class="btn sm primary" id="btnAddComment" onclick="App.addComment(\'' + ev.id + '\')">💬 남기기</button></div>' +
    '<div class="tiny muted" style="margin-top:3px">작성자: ' + esc(who) + ' · ' + esc(rm.label) + ' · 코멘트는 팀 공유 시 실시간으로 함께 보입니다.</div>' +
    '</div>';
  return h;
}

/* ---------- v1.2.4 직위 지정 초대 · 직위 프리셋 관리 UI ---------- */
function inviteRoleSelectedKey(){
  const list = rolePresets();
  let hit = null;
  for (let i = 0; i < list.length; i++) { if (list[i].key === ui.inviteRoleKey && list[i].key !== 'admin') hit = list[i]; }
  if (!hit) hit = presetByKey('pending') || list.filter(p => p.key !== 'admin')[0] || null;
  if (hit) ui.inviteRoleKey = hit.key;
  return hit ? hit.key : '';
}
function roleInviteLinkFor(inv){
  const c = collabState();
  return inviteLink(c.orgId, inv.code, inv.presetKey || '', inv.roleLabel || '');
}
function roleInvitePermText(p){
  if (p.permissionRole === 'pending') return '승인 대기(권한 없음)';
  let t = p.permissionRole === 'editor' ? '편집 가능' : '열람·의견';
  if (p.canAudit) t += '·감사';
  if (p.maskSensitive) t += '·자동 마스킹';
  return t;
}
function roleInviteBoxHTML(c){
  if (!canAdmin()) {
    return '<div class="tiny muted" id="roleInviteAdminNote">🔒 직위를 지정한 초대 링크는 관리자(' + esc(adminLabel()) + ')만 만들 수 있습니다.</div>';
  }
  const list = rolePresets().filter(p => p.key !== 'admin');
  const selKey = inviteRoleSelectedKey();
  const sel = presetByKey(selKey) || { key: 'pending', label: '승인대기', permissionRole: 'pending', canAudit: false, maskSensitive: false };
  let h = '<div class="role-invite-box" id="roleInviteBox">' +
    '<div class="sub" style="margin-top:8px">🎯 직위 지정 초대 <span class="tiny muted">— 고른 직위를 바로 부여받아 업무 시작 · ' + esc(adminLabel()) + ' 직위는 초대 불가</span></div>' +
    '<div class="role-chips" id="inviteRoleChips" role="radiogroup" aria-label="초대할 직위 선택">';
  list.forEach(p => {
    const on = p.key === selKey;
    const lbl = (p.key === 'pending' && p.label === '승인대기') ? '승인대기(기본)' : p.label;
    h += '<button type="button" class="btn sm role-chip' + (on ? ' primary' : '') + '" data-invite-role="' + esc(p.key) + '" aria-pressed="' + (on ? 'true' : 'false') + '" onclick="App.selectInviteRole(this.dataset.inviteRole)">' + presetIcon(p) + ' ' + esc(lbl) + '</button>';
  });
  h += '</div>' +
    '<div class="row" style="margin-top:6px"><button type="button" class="btn sm primary" id="btnCreateRoleInvite" onclick="App.createRoleInvite()">📋 [' + esc(sel.label) + '] 초대 링크 생성·복사</button>' +
    '<span class="tiny muted" id="roleInviteSelHint">권한: ' + esc(roleInvitePermText(sel)) + '</span></div>' +
    '<div class="tiny muted" id="roleInviteNote">' + (c.configured ? '버튼을 누르면 초대 문서(invites/{code})가 저장되고 링크가 복사돼요. 링크를 받은 팀원은 이메일·비밀번호만 입력하면 바로 그 직위로 업무를 시작합니다.' : '로컬 전용 모드예요 — ① firebaseConfig 를 붙여넣고 [🔌 Firebase 연결] 후 초대 링크를 만들 수 있어요.') + '</div>';
  const invs = (c.invites || []).filter(i => i && i.code && i.active !== false);
  h += '<div class="invite-list" id="roleInviteList">';
  if (!invs.length) h += '<div class="tiny muted" id="roleInviteEmpty">아직 만든 직위 초대가 없습니다.</div>';
  else {
    h += '<div class="tiny muted" style="margin-top:6px">활성 초대 ' + invs.length + '건</div>';
    invs.slice().reverse().forEach(inv => {
      const lbl = inv.roleLabel || (presetByKey(inv.presetKey) || {}).label || inv.role || '';
      h += '<div class="invite-item" data-invite-code="' + esc(inv.code) + '">' +
        '<div class="row nowrap"><span class="badge ' + (inv.role === 'editor' ? 'green' : inv.role === 'pending' ? 'red' : 'yellow') + '">' + esc(lbl) + '</span>' +
        '<b class="mono grow" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + esc(inv.code) + '</b>' +
        '<span class="tiny muted">' + esc(inv.createdAt || '') + '</span></div>' +
        '<div class="copybox invite-link" tabindex="0" data-invite-link="' + esc(inv.code) + '" title="옆으로 밀어 전체 링크 보기 — 복사하면 링크 전체가 복사됩니다">' + esc(roleInviteLinkFor(inv)) + '</div>' +
        '<div class="row invite-actions"><button type="button" class="btn sm" data-invite-copy="' + esc(inv.code) + '" onclick="App.copyRoleInvite(this.dataset.inviteCopy)">📋 링크 복사</button>' +
        '<button type="button" class="btn sm danger" data-invite-cancel="' + esc(inv.code) + '" onclick="App.cancelRoleInvite(this.dataset.inviteCancel)">취소(비활성화)</button></div>' +
      '</div>';
    });
  }
  h += '</div></div>';
  return h;
}

/* ============================ v1.3.0 승인번호 6자리 초간단 입장 · 초대장 만들기 ============================ */
const PIN_RE = /^[0-9]{6}$/;
let pinJoining = false;
function isPinCode(s){ return PIN_RE.test(String(s || '').trim()); }
function genPinCode(existing){
  const used = {};
  (existing || []).forEach(x => { used[String(x || '').toUpperCase()] = 1; });
  for (let i = 0; i < 80; i++) {
    const code = String(Math.floor(Math.random() * 1000000)).padStart(6, '0');
    if (!used[code]) return code;
  }
  return String(Math.floor(Math.random() * 1000000)).padStart(6, '0');
}
function pinInviteLink(orgId, pin){
  const c = collabState();
  let url = APP_BASE_URL + '?join=' + encodeURIComponent(String(orgId || '')) + '&code=' + encodeURIComponent(String(pin || ''));
  const enc = c && c.config ? encodeInviteConfig(c.config) : '';
  if (enc && enc.length <= INVITE_CFG_MAX) url += '#cfg=' + enc;
  return url;
}
/* ============================ v1.3.3 1줄 짧은 초대 링크 ============================
   - 무료 단축 서비스 실측(2026-12-30): https://is.gd/create.php?format=json&url=<encodeURIComponent(긴 초대 링크)>
       응답 헤더 Access-Control-Allow-Origin: * · JSON { "shorturl": "https://is.gd/xxxxxx" } → 브라우저 fetch 그대로 사용
       301 Location 헤더가 원래 링크의 #cfg=<base64url> 해시까지 그대로 보존(브라우저 이동 후 해시 유지) → 받는 사람 앱은 기존 #cfg= 진입 그대로 동작
       (format=simple 은 CORS 헤더 없음 · tinyurl 은 ACAO=https://tinyurl.com 만 허용 → 사용하지 않음)
   - 실패(오프라인 · 6초 타임아웃 · 차단 · 응답 이상) 시 null → 호출부에서 기존 긴 링크(#cfg= 포함)로 자동 폴백
   - 한 번 만든 단축 링크는 invites/{pin}.shortUrl 문서 필드 · c.shortLinks[pin] 캐시 · ui.lastPinInvite.shortUrl 에 저장해 다시 호출하지 않고 재사용 */
const SHORTLINK_SERVICE = 'https://is.gd/create.php';
const SHORTLINK_TIMEOUT_MS = 6000;
const SHORTLINK_RE = /^https:\/\/(?:is\.gd|v\.gd)\/[A-Za-z0-9_-]{2,32}$/;
let shortLinkOverride = null; // 검증·테스트용 주입 훅: async (longUrl) => shortUrl | null
let pinInviteBusy = false;    // v1.3.3: 짧은 링크를 만드는 동안 버튼 잠금 표시
function isValidShortUrl(u){ return typeof u === 'string' && SHORTLINK_RE.test(u.trim()); }
async function shortenInviteUrl(longUrl){
  const target = String(longUrl || '').trim();
  if (!/^https?:\/\//i.test(target)) return null;
  if (typeof shortLinkOverride === 'function') {
    try { const r = await shortLinkOverride(target); return isValidShortUrl(r) ? String(r).trim() : null; } catch (e) { return null; }
  }
  if (typeof navigator !== 'undefined' && navigator.onLine === false) return null; // 오프라인 → 즉시 폴백
  let timer = null;
  try {
    const ctrl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
    if (ctrl) timer = setTimeout(() => { try { ctrl.abort(); } catch (e) {} }, SHORTLINK_TIMEOUT_MS);
    let res = null;
    try {
      res = await fetch(SHORTLINK_SERVICE + '?format=json&url=' + encodeURIComponent(target), {
        method: 'GET', mode: 'cors', credentials: 'omit', cache: 'no-store', signal: ctrl ? ctrl.signal : undefined
      });
    } finally { if (timer) { clearTimeout(timer); timer = null; } }
    if (!res || !res.ok) return null;
    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    const s = data && (data.shorturl || data.shortUrl || data.short_url);
    return isValidShortUrl(s) ? String(s).trim() : null;
  } catch (e) { return null; }
}
function inviteShortLinkOf(inv){
  const c = collabState();
  const code = String((inv && inv.code) || '');
  if (inv && isValidShortUrl(inv.shortUrl)) return String(inv.shortUrl).trim();
  const cached = (c && c.shortLinks && code) ? c.shortLinks[code] : '';
  return isValidShortUrl(cached) ? String(cached).trim() : '';
}
function cacheInviteShortLink(code, shortUrl){
  const c = collabState();
  const key = String(code || '').trim();
  if (!key || !isValidShortUrl(shortUrl)) return '';
  if (!c.shortLinks || typeof c.shortLinks !== 'object') c.shortLinks = {};
  c.shortLinks[key] = String(shortUrl).trim();
  return c.shortLinks[key];
}
/* 활성 초대장 [복사] 등 — 이미 만든 단축 링크가 있으면 그대로 재사용(서비스 재호출 0), 없을 때만 1번 호출 후 캐시·선택 저장 */
async function ensureInviteShortUrl(inv){
  const c = collabState();
  const code = String((inv && inv.code) || '');
  const have = inviteShortLinkOf(inv);
  if (have) return { shortUrl: have, cached: true };
  const shortUrl = (await shortenInviteUrl(pinInviteLink(c.orgId, code))) || '';
  if (!shortUrl) return { shortUrl: '', cached: false };
  cacheInviteShortLink(code, shortUrl);
  if (inv) inv.shortUrl = shortUrl;
  // 초대 문서에 shortUrl 선택 저장 — firestore.rules inviteValid() 는 추가 필드를 허용한다(규칙 변경 없음). 실패해도 로컬 캐시로 계속 사용
  try { if (inviteStoreReady()) await inviteStore().update(c.orgId, code, { shortUrl: shortUrl }); } catch (e) { console.warn('초대 문서 shortUrl 저장 실패(로컬 캐시는 유지)', e); }
  save({ remote: true });
  return { shortUrl: shortUrl, cached: false };
}
function pinInviteMessage(inv, shortUrlOpt){
  const c = collabState();
  const team = c.orgName || c.orgId || '학생회';
  const label = (inv && (inv.roleLabel || (presetByKey(inv.presetKey) || {}).label || inv.role)) || '';
  const raw = shortUrlOpt !== undefined ? shortUrlOpt : inviteShortLinkOf(inv);
  const short = isValidShortUrl(raw) ? String(raw).trim() : '';
  return [
    '[' + team + '] 초대장',
    '직위: ' + label,
    '승인번호: ' + inv.code,
    '링크: ' + (short || pinInviteLink(c.orgId, inv.code)),
    '(링크 누르고 이름+번호만 입력하면 끝!)'
  ].join('\n');
}
function pinMemberPayload(inv, code, displayName, user){
  const grade = INVITE_ROLE_GRADES.indexOf(inv.role) >= 0 ? inv.role : 'pending';
  const label = String(inv.roleLabel || '').slice(0, 30);
  const name = String(displayName || '').trim().slice(0, 20) || '이름없음';
  return {
    displayName: name, role: grade, roleLabel: label, roleName: label, presetKey: String(inv.presetKey || ''),
    canAudit: inv.canAudit === true, maskSensitive: inv.maskSensitive === true,
    email: '', joinedAt: nowStamp(), status: grade === 'pending' ? 'pending' : 'active',
    inviteCode: String(code || ''), joinedVia: 'pin'
  };
}
function pinPermOptions(){
  return [
    { v: 'editor', label: '편집 가능 (총무급)', role: 'editor', canAudit: true, maskSensitive: false },
    { v: 'viewer_audit', label: '열람·의견·감사 (대의원급)', role: 'viewer', canAudit: true, maskSensitive: false },
    { v: 'viewer', label: '열람·의견 (부회장급)', role: 'viewer', canAudit: false, maskSensitive: false },
    { v: 'viewer_mask', label: '열람·자동 마스킹 (교수님급)', role: 'viewer', canAudit: false, maskSensitive: true }
  ];
}
function pinPermValueForPreset(p){
  if (!p) return 'viewer';
  if (p.permissionRole === 'editor') return 'editor';
  if (p.permissionRole === 'viewer' && p.canAudit) return 'viewer_audit';
  if (p.permissionRole === 'viewer' && p.maskSensitive) return 'viewer_mask';
  return 'viewer';
}
function pinPermFields(v){
  const list = pinPermOptions();
  const o = list.find(x => x.v === v) || list[2];
  return { role: o.role, canAudit: o.canAudit, maskSensitive: o.maskSensitive };
}
function pinInviteChips(){ return rolePresets().filter(p => p.key !== 'admin' && p.permissionRole !== 'pending'); }
function pinInviteState(){
  if (!ui.pinInvite) ui.pinInvite = { presetKey: '', label: '', perm: 'viewer' };
  const chips = pinInviteChips();
  let cur = null;
  for (let i = 0; i < chips.length; i++) { if (chips[i].key === ui.pinInvite.presetKey) cur = chips[i]; }
  if (!cur) {
    cur = chips[0] || null;
    ui.pinInvite.presetKey = cur ? cur.key : '';
    ui.pinInvite.label = cur ? cur.label : '';
    ui.pinInvite.perm = cur ? pinPermValueForPreset(cur) : 'viewer';
  }
  return ui.pinInvite;
}
function showPinJoinError(msg){
  const c = collabState();
  c.pinJoinError = msg || '';
  const el = $('pinJoinError');
  if (el) { el.textContent = msg || ''; el.classList.toggle('hidden', !msg); }
}
function pinJoinCardHTML(){
  const c = collabState();
  const joined = !!(c.configured && c.uid && c.role && c.role !== 'pending');
  if (joined) {
    const rm = roleMeta();
    const who = c.displayName || c.email || '팀원';
    return '<div class="card hero-card pin-join-card joined" id="pinJoinCard" data-state="joined">' +
      '<div class="hero-title">✅ <span id="pinJoinedName">' + esc(who) + '</span>님, 시작됐어요</div>' +
      '<div class="row" style="margin-top:6px"><span class="badge ' + rm.badge + '" id="pinJoinedRole">' + esc(c.roleLabel || rm.label) + '</span>' +
      '<span class="small muted" id="pinJoinedOrg">' + esc(c.orgName || c.orgId) + '</span></div>' +
      '<div class="tiny muted" style="margin-top:6px">이 기기에서는 다음부터 승인번호를 다시 입력하지 않아도 자동으로 이어집니다.</div>' +
      '</div>';
  }
  const prefName = c.pinDraftName || c.displayName || '';
  const prefCode = isPinCode(c.pinDraftCode) ? c.pinDraftCode : (isPinCode(c.enteredInvite) ? String(c.enteredInvite) : '');
  const busy = pinJoining;
  const err = c.pinJoinError || '';
  return '<div class="card hero-card pin-join-card" id="pinJoinCard" data-state="join">' +
    '<div class="hero-title">🔑 승인번호로 시작하기</div>' +
    '<div class="hero-sub">회장님이 카톡으로 보내 준 <b>승인번호 6자리</b>와 <b>내 이름</b>만 넣으면 바로 시작돼요. 이메일·비밀번호는 필요 없어요.</div>' +
    '<label class="hero-field"><span>내 이름</span><input type="text" id="pinJoinName" maxlength="20" placeholder="예: 김민수" autocomplete="name" value="' + esc(prefName) + '" oninput="App.onPinJoinNameInput(this)"></label>' +
    '<label class="hero-field"><span>승인번호 6자리</span><input type="text" id="pinJoinCode" inputmode="numeric" maxlength="6" pattern="[0-9]*" placeholder="숫자 6자리" autocomplete="one-time-code" value="' + esc(prefCode) + '" oninput="App.onPinJoinCodeInput(this)"></label>' +
    '<button type="button" class="btn primary hero-btn" id="btnPinJoin" onclick="App.pinJoin()"' + (busy ? ' disabled' : '') + '>' + (busy ? '⏳ 확인 중…' : '시작하기') + '</button>' +
    '<div class="pin-join-error' + (err ? '' : ' hidden') + '" id="pinJoinError" role="alert">' + esc(err) + '</div>' +
    '<div class="hero-hint tiny muted">카톡 초대장의 링크를 누르면 승인번호가 자동으로 채워져요.</div>' +
    '</div>';
}
function isRestoringSession(){
  const c = collabState();
  return !!(c.configured && c.config && c.uid && !c.sim && c.status !== 'need_login' && c.status !== 'error');
}
function inviteMakerCardHTML(){
  if (!canAdmin()) return '';
  const c = collabState();
  const s = pinInviteState();
  const ready = inviteStoreReady();
  let h = '<div class="card hero-card invite-maker-card" id="inviteMakerCard">' +
    '<div class="hero-title">📨 초대장 만들기</div>' +
    '<div class="hero-sub">직위를 고르고 버튼 한 번 — <b>6자리 승인번호</b>와 카톡에 붙여넣을 초대장을 만들어 드려요.</div>';
  if (!ready) {
    // v1.3.1: 로그인 세션은 저장돼 있는데 Firebase 가 아직 안 열렸으면 '로그인하세요' 대신 '세션 이어서 여는 중' 안내
    const restoring = isRestoringSession();
    h += '<div class="invite-maker-local" id="pinInviteLocalNote" data-state="' + (restoring ? 'restoring' : 'local') + '">' +
      (restoring
        ? '🔄 회장님 로그인 세션을 이어서 여는 중이에요… 잠시만 기다려 주세요. '
        : '승인번호를 만들려면 회장님 로그인이 필요해요. ') +
      '<button type="button" class="btn sm" id="btnOpenAdminConnect" onclick="App.openCollab()">⚙️ 회장님 로그인 · 연결 열기</button></div>' +
      '</div>';
    return h;
  }
  const chips = pinInviteChips();
  const permOpts = pinPermOptions();
  h += '<div class="sub">1) 직위 고르기</div>' +
    '<div class="role-chips pin-chips" id="pinInviteChips" role="radiogroup" aria-label="초대할 직위 선택">';
  chips.forEach(p => {
    const on = p.key === s.presetKey && p.label === s.label;
    h += '<button type="button" class="btn sm role-chip' + (on ? ' primary' : '') + '" data-pin-role="' + esc(p.key) + '" aria-pressed="' + (on ? 'true' : 'false') + '" onclick="App.selectPinInviteChip(this.dataset.pinRole)">' + presetIcon(p) + ' ' + esc(p.label) + '</button>';
  });
  h += '</div>' +
    '<input type="text" id="inviteLabelInput" class="pin-label-input" maxlength="20" placeholder="또는 직위 직접 입력 (예: 홍보부장, 서기)" value="' + esc(s.label) + '" oninput="App.onPinInviteLabelInput(this)" aria-label="직위 이름">' +
    '<div class="sub">2) 권한 고르기 <span class="tiny muted" style="font-weight:400">— 직위를 고르면 자동으로 맞춰져요</span></div>' +
    '<select id="invitePermSelect" aria-label="권한 선택" onchange="App.onPinInvitePermChange(this)">' +
    permOpts.map(o => '<option value="' + o.v + '"' + (s.perm === o.v ? ' selected' : '') + '>' + esc(o.label) + '</option>').join('') +
    '</select>' +
    '<button type="button" class="btn primary hero-btn" id="btnCreatePinInvite" onclick="App.createPinInvite()"' + (pinInviteBusy ? ' disabled' : '') + '>' + (pinInviteBusy ? '⏳ 짧은 링크 만드는 중…' : '📨 초대장 + 6자리 번호 만들기') + '</button>' +
    '<div class="pin-invite-error tiny" id="pinInviteError" role="alert"></div>';
  if (ui.lastPinInvite && ui.lastPinInvite.text) {
    const lastShort = isValidShortUrl(ui.lastPinInvite.shortUrl) ? String(ui.lastPinInvite.shortUrl).trim() : '';
    h += '<div class="pin-last-invite" id="pinLastInvite">' +
      '<div class="row" style="margin-top:8px"><b class="small">✅ 방금 만든 초대장</b><span class="badge green">' + esc(ui.lastPinInvite.label) + '</span><b class="mono pin-code-big">' + esc(ui.lastPinInvite.code) + '</b></div>' +
      '<div class="copybox pin-invite-msg" id="pinInviteLastText">' + esc(ui.lastPinInvite.text) + '</div>' +
      (lastShort ? '' : '<div class="tiny muted pin-short-note" id="pinShortNote" role="status">단축 링크 연결이 잠시 안 돼 기본 링크로 만들었어요.</div>') +
      '<div class="row invite-actions"><button type="button" class="btn sm primary" id="btnCopyLastPinInvite" onclick="App.copyPinInvite(\'' + esc(ui.lastPinInvite.code) + '\')">📋 초대장 복사</button></div></div>';
  }
  const invs = (c.invites || []).filter(i => i && i.code && i.active !== false);
  h += '<div class="sub">3) 활성 초대장</div><div class="invite-list" id="pinInviteList">';
  if (!invs.length) h += '<div class="tiny muted" id="pinInviteEmpty">아직 만든 초대장이 없습니다.</div>';
  else {
    invs.slice().reverse().forEach(inv => {
      const lbl = inv.roleLabel || (presetByKey(inv.presetKey) || {}).label || inv.role || '';
      const invShort = inviteShortLinkOf(inv); // v1.3.3: 이미 만든 1줄 단축 링크가 있으면 표시(다시 호출하지 않음)
      h += '<div class="invite-item pin-inv-item" data-pin-code="' + esc(inv.code) + '">' +
        '<div class="row nowrap"><b class="mono pin-code-big">' + esc(inv.code) + '</b>' +
        '<span class="badge ' + (inv.role === 'editor' ? 'green' : inv.role === 'pending' ? 'red' : 'yellow') + '">' + esc(lbl) + '</span>' +
        '<span class="tiny muted grow">' + esc(inv.createdAt || '') + '</span></div>' +
        (invShort ? '<div class="tiny muted pin-short-line" data-pin-short="' + esc(inv.code) + '">🔗 <span class="mono pin-short-url">' + esc(invShort) + '</span></div>' : '') +
        '<div class="row invite-actions"><button type="button" class="btn sm" data-pin-copy="' + esc(inv.code) + '" onclick="App.copyPinInvite(this.dataset.pinCopy)">📋 복사</button>' +
        '<button type="button" class="btn sm danger" data-pin-cancel="' + esc(inv.code) + '" onclick="App.cancelPinInvite(this.dataset.pinCancel)">취소</button></div>' +
        '</div>';
    });
  }
  h += '</div></div>';
  return h;
}
/* ============================ v1.3.2 👥 팀원 관리 (회장 화면 상단 · 직책+권한 한 번에 변경) ============================
   회장(canAdmin())이 ④ 설정 맨 위 [📨 초대장 만들기] 바로 아래에서 팀원별 직책·권한을 한 카드에서 바꾼다.
   [변경] 한 번 → organizations/{orgId}/members/{uid} 를 updateDoc 으로 한 번에 갱신
   (role · roleLabel · roleName · presetKey · canAudit · maskSensitive · status:'active').
   상대방 기기는 subscribeMember 로 본인 문서를 실시간 구독 중이므로 새로고침 없이 바로 적용된다.
   · 본인(회장) 강등 차단 · 없는 직책 이름은 rolePresets 에 자동 추가 + organizations/{orgId}.rolePresets 동기화 */
function teamPermOptions(){
  return [
    { v: 'editor', label: '편집 가능 (총무급)', role: 'editor', canAudit: true, maskSensitive: false },
    { v: 'viewer_audit', label: '열람·의견·감사 (대의원급)', role: 'viewer', canAudit: true, maskSensitive: false },
    { v: 'viewer', label: '열람·의견 (부회장급)', role: 'viewer', canAudit: false, maskSensitive: false },
    { v: 'viewer_mask', label: '열람·자동 마스킹 (교수님급)', role: 'viewer', canAudit: false, maskSensitive: true },
    { v: 'admin', label: '회장 (관리자)', role: 'admin', canAudit: true, maskSensitive: false, admin: true }
  ];
}
function teamPermFields(v){
  const list = teamPermOptions();
  const o = list.find(x => x.v === v) || list[2];
  return { role: o.role, canAudit: o.canAudit, maskSensitive: o.maskSensitive, admin: !!o.admin, label: o.label };
}
function teamPermValueForMember(m){
  if (!m) return 'viewer';
  const k = memberRoleKey(m);
  if (k === 'admin' || m.role === 'admin' || m.role === 'president') return 'admin';
  if (m.role === 'editor' || m.role === 'treasurer') return 'editor';
  if (m.role === 'pending') return 'viewer';
  if (m.canAudit === true) return 'viewer_audit';
  if (m.maskSensitive === true) return 'viewer_mask';
  return 'viewer';
}
function teamManageCardHTML(){
  if (!canAdmin()) return '';
  const c = collabState();
  const ms = (c.members || []).slice();
  const perms = teamPermOptions();
  const selfUid = String(c.uid || '');
  let h = '<div class="card hero-card team-manage-card" id="teamManageCard">' +
    '<div class="hero-title">👥 팀원 관리</div>' +
    '<div class="hero-sub">직책·권한을 <b>한 번에</b> 바꿔요. <b>변경</b>을 누르면 상대방 화면에 바로 적용됩니다.</div>';
  if (!ms.length) {
    h += '<div class="tiny muted" id="teamManageEmpty">아직 팀원이 없습니다. 위 [📨 초대장 만들기]로 승인번호를 보내면 여기에 나타납니다.</div></div>';
    return h;
  }
  h += '<datalist id="teamRolePresetList">' + rolePresets().map(p => '<option value="' + esc(p.label) + '"></option>').join('') + '</datalist>';
  ms.forEach(m => {
    const uid = String(m.uid || '');
    const mm = memberRoleMeta(m);
    const curPerm = teamPermValueForMember(m);
    const selfAdmin = !!(selfUid && uid === selfUid) && curPerm === 'admin';
    const labelVal = m.roleLabel || mm.label || '';
    h += '<div class="member-row tm-row" data-tm-uid="' + esc(uid) + '">' +
      '<div class="row nowrap"><b class="grow tm-name" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + esc(m.displayName || m.email || uid) + '</b>' + badge(mm.badge, mm.label) + (selfAdmin ? ' <span class="badge blue">나</span>' : '') + '</div>' +
      '<div class="tm-line tm-label-line" style="margin-top:5px">' +
        '<label class="tm-lab tiny muted">직책<input type="text" data-tm-label="' + esc(uid) + '" list="teamRolePresetList" value="' + esc(labelVal) + '" maxlength="20" placeholder="직책 (예: 회장비서)" aria-label="직책"' + (selfAdmin ? ' readonly' : '') + ' oninput="App.onTeamLabelInput(this)"></label>' +
      '</div>' +
      '<div class="row nowrap tm-fields" style="margin-top:5px">' +
        '<label class="tm-lab tm-perm-lab tiny muted">권한<select data-tm-perm="' + esc(uid) + '" aria-label="권한 선택"' + (selfAdmin ? ' disabled' : '') + ' onchange="App.onTeamPermChange(this)">' +
          perms.map(o => '<option value="' + o.v + '"' + (curPerm === o.v ? ' selected' : '') + '>' + esc(o.label) + '</option>').join('') +
        '</select></label>' +
        '<button type="button" class="btn sm primary tm-save" data-tm-save="' + esc(uid) + '" onclick="App.saveTeamMember(this.dataset.tmSave)">변경</button>' +
      '</div>' +
      (selfAdmin ? '<div class="tiny muted tm-self-note">내 계정(회장)은 권한을 내릴 수 없어요 — 다른 팀원을 회장으로 바꾼 뒤에 변경하세요.</div>' : '') +
      '</div>';
  });
  h += '<div class="tiny muted" id="teamManageNote" style="margin-top:4px">목록에 없는 새 직책을 직접 적어도 직위 프리셋에 자동으로 추가돼요. 권한은 상대방 화면에 새로고침 없이 바로 적용됩니다.</div>';
  h += '</div>';
  return h;
}
function rolePresetsEditorHTML(){
  const list = rolePresets();
  const ed = canAdmin();
  const ro = ed ? '' : ' disabled';
  let h = '<div class="role-preset-editor" id="rolePresetEditor">';
  if (!ed) h += '<div class="tiny muted" id="rolePresetsNote">직위 이름·권한 수정, 새 직위 추가, 삭제는 관리자(' + esc(adminLabel()) + ')만 할 수 있습니다.</div>';
  list.forEach(p => {
    const isAdminP = p.key === 'admin';
    const isPending = p.key === 'pending' || p.permissionRole === 'pending';
    const lockPerm = isAdminP || isPending;
    const permSel = '<select data-preset-perm="' + esc(p.key) + '"' + (ed && !lockPerm ? '' : ' disabled') + ' aria-label="' + esc(p.label) + ' 권한 유형">' +
      (isAdminP ? '<option value="editor" selected>모든 권한(고정)</option>' : '') +
      (isPending && p.key === 'pending' ? '<option value="pending" selected>승인 대기(권한 없음)</option>' : '') +
      (lockPerm ? '' : '<option value="editor"' + (p.permissionRole === 'editor' ? ' selected' : '') + '>편집 가능</option><option value="viewer"' + (p.permissionRole === 'viewer' ? ' selected' : '') + '>열람·의견</option>') +
      (isPending && p.key !== 'pending' ? '<option value="pending"' + (p.permissionRole === 'pending' ? ' selected' : '') + '>승인 대기</option>' : '') +
      '</select>';
    h += '<div class="role-preset-row" data-preset-row="' + esc(p.key) + '">' +
      '<div class="row nowrap" style="margin-top:4px">' +
        '<span class="tiny" aria-hidden="true">' + presetIcon(p) + '</span>' +
        '<input type="text" data-preset-label="' + esc(p.key) + '" value="' + esc(p.label) + '" maxlength="20" placeholder="직위 이름" aria-label="직위 이름"' + ro + ' style="flex:1;min-width:80px">' +
        (ed ? '<button type="button" class="btn sm primary" data-preset-save="' + esc(p.key) + '" onclick="App.saveRolePreset(this.dataset.presetSave)">저장</button>' : '') +
        (ed && !isAdminP ? '<button type="button" class="btn sm danger" data-preset-del="' + esc(p.key) + '" onclick="App.askDeleteRolePreset(this.dataset.presetDel)">삭제</button>' : '') +
      '</div>' +
      '<div class="row preset-perm-row">' + permSel +
        '<label class="tiny muted preset-toggle"><input type="checkbox" data-preset-audit="' + esc(p.key) + '"' + (p.canAudit ? ' checked' : '') + (ed && !lockPerm ? '' : ' disabled') + '> 감사</label>' +
        '<label class="tiny muted preset-toggle"><input type="checkbox" data-preset-mask="' + esc(p.key) + '"' + (p.maskSensitive ? ' checked' : '') + (ed && !lockPerm ? '' : ' disabled') + '> 자동 마스킹</label>' +
        (isAdminP ? '<span class="tiny muted">관리자 권한 고정 · 삭제 불가 · 이름만 수정</span>' : '') +
      '</div>' +
      '<div class="preset-del-msg tiny" data-preset-msg="' + esc(p.key) + '"></div>' +
    '</div>';
  });
  if (ed) {
    h += '<div class="preset-add" id="rolePresetAdd">' +
      '<div class="row nowrap" style="margin-top:6px"><input type="text" id="newRolePresetLabel" placeholder="새 직위 이름 (예: 홍보부장)" maxlength="20" style="flex:1;min-width:90px">' +
      '<select id="newRolePresetPerm" aria-label="새 직위 권한 유형">' +
        '<option value="editor">편집 가능</option>' +
        '<option value="viewer" selected>열람·의견</option>' +
        '<option value="viewer_audit">열람·의견·감사</option>' +
        '<option value="viewer_mask">열람·의견·자동 마스킹</option>' +
      '</select>' +
      '<button type="button" class="btn sm primary" id="btnAddRolePreset" onclick="App.addRolePreset()">＋ 새 직위 추가</button></div>' +
      '<div class="tiny muted" id="rolePresetAddMsg"></div></div>';
  }
  h += '</div>';
  return h;
}
function setRoleNote(id, text, warn){
  const el = $(id); if (!el) return;
  el.textContent = text || '';
  el.className = (el.className.replace(/\s*warn/g, '')) + (warn ? ' warn' : '');
}

/* ---------- 팀 공유 설정 카드 (④ 설정 → 팀 공유) ---------- */
function collabFoldHTML(){
  const c = collabState();
  const r = currentRole(), meta = roleMeta(r);
  const chip = syncChip();
  const chipTone = chip.state === 'online' ? 'green' : (chip.state === 'error' || chip.state === 'pending') ? 'red' : (chip.state === 'offline' || chip.state === 'demo' || chip.state === 'connecting') ? 'yellow' : 'gray';
  let h = '<details class="fold" id="foldCollab"' + foldAttr('collab') + '><summary>☁️ 팀 공유 (Firebase · 실시간 · BYO)</summary><div class="body">';
  h += '<div class="row" id="collabStatusRow" style="margin-bottom:6px">' +
    '<span class="badge ' + chipTone + '" id="collabStatusBadge" data-sync-state="' + chip.state + '">' + esc(chip.text) + '</span>' +
    '<span class="badge ' + meta.badge + '" id="collabRoleBadge" data-role="' + r + '">내 역할: ' + esc(meta.label) + '</span>' +
    '<span class="spacer"></span><span class="tiny muted">' + esc(meta.desc) + '</span></div>';
  if (c.joinFromLink && !c.configured) {
    h += '<div class="collab-note" id="collabJoinBanner">🔗 초대 링크로 들어오셨습니다 — 팀 ID <b>' + esc(c.joinFromLink) + '</b>. 아래 3단계로 Firebase를 연결하고 로그인하면 합류됩니다.</div>';
  }
  if (!c.configured) h += '<details class="collab-guide" id="collabGuide">' +
    '<summary class="collab-guide-title" id="collabGuideSummary">▶ 새 팀을 처음 만드는 ' + esc(adminLabel()) + '님만 펼쳐 보세요 (무료 Spark 요금제)</summary>' +
    '<ol class="collab-steps">' +
    '<li class="collab-step" data-step="1"><b>1단계 · Firebase 프로젝트 만들기</b><div>① <code>console.firebase.google.com</code> 접속 → <b>프로젝트 추가</b> → 프로젝트 이름 입력(예: 우리학과-학생회) → 계속 → Google 애널리틱스는 <b>사용 안 함</b> → <b>프로젝트 만들기</b>.</div></li>' +
    '<li class="collab-step" data-step="2"><b>2단계 · Authentication · Firestore · Storage 켜기</b><div>왼쪽 메뉴 <b>빌드</b> → <b>Authentication</b> → <b>시작하기</b> → <b>이메일/비밀번호</b> 사용 설정(Google 로그인도 켜면 편합니다). 승인번호 입장을 쓰려면 같은 화면에서 <b>익명(Anonymous)</b>도 사용 설정해 주세요. 다음 <b>빌드</b> → <b>Firestore Database</b> → <b>데이터베이스 만들기</b> → <b>프로덕션 모드</b> → 위치 <b>asia-northeast3(서울)</b> → 사용 설정. 영수증 사진을 올리려면 <b>빌드</b> → <b>Storage</b> → <b>시작하기</b>.</div></li>' +
    '<li class="collab-step" data-step="3"><b>3단계 · firebaseConfig 붙여넣기 + 보안 규칙 게시</b><div>왼쪽 ⚙️ <b>프로젝트 설정</b> → <b>일반</b> → <b>내 앱</b> → <b>&lt;/&gt;(웹)</b> 추가 → 보이는 <code>firebaseConfig</code>를 통째로 복사해 아래 칸에 붙여넣기 → <b>🔌 Firebase 연결</b>. 이어서 Firestore → <b>규칙</b> 탭에 <b>Firestore 규칙 복사</b>한 내용을 붙여넣고 <b>게시</b>, Storage → <b>규칙</b> 탭에는 <b>Storage 규칙 복사</b> 내용을 게시합니다.</div></li>' +
    '</ol>' +
    '</details>' +
    '<div class="row collab-guide-rules" style="margin:0 0 8px">' +
      '<button class="btn sm" id="btnCopyFirestoreRules" data-copy-rule="firestore">📋 Firestore 규칙 복사</button>' +
      '<button class="btn sm" id="btnCopyStorageRules" data-copy-rule="storage">📋 Storage 규칙 복사</button>' +
      '<span class="tiny muted">규칙 파일: firebase/firestore.rules · firebase/storage.rules</span>' +
    '</div>';

  h += '<div class="sub">① firebaseConfig 붙여넣기 (이 기기에만 저장 · 저장소에는 키 없음)</div>' +
    '<textarea id="collabConfigInput" rows="4" placeholder=\'const firebaseConfig = { apiKey: "...", authDomain: "...", projectId: "...", storageBucket: "...", appId: "..." };\' spellcheck="false">' + esc(c.config ? JSON.stringify(c.config, null, 2) : '') + '</textarea>' +
    '<div class="grid2" style="margin-top:6px">' +
      '<label class="f"><span>팀 ID (organizations/{팀ID})</span><input type="text" id="collabOrgIdInput" placeholder="예: localcreator-council" value="' + esc(c.orgId || c.joinFromLink || '') + '"></label>' +
      '<label class="f"><span>팀 이름 (표시용)</span><input type="text" id="collabOrgNameInput" placeholder="예: 로컬크리에이터학과 학생회" value="' + esc(c.orgName || '') + '"></label>' +
    '</div>' +
    '<div class="row" style="margin-top:6px">' +
      '<button class="btn sm primary" id="btnCollabConnect" onclick="App.collabConnect()">🔌 Firebase 연결</button>' +
      (c.configured ? '<button class="btn sm danger" id="btnCollabDisconnect" onclick="App.collabDisconnect()">연결 해제(로컬 전용으로)</button>' : '') +
      '<span class="tiny muted">연결 전에는 이 기기 로컬 저장만 사용합니다.</span>' +
    '</div>' +
    '<div class="collab-error hidden" id="collabError" role="alert"></div>';

  if (c.configured) {
    h += '<div class="sub">② 로그인 · 팀 합류</div>';
    if (c.uid) {
      h += '<div class="kv"><span>로그인: <b>' + esc(c.email || c.uid) + '</b></span><span>' + badge(meta.badge, meta.label) + '</span></div>' +
        '<div class="row" style="margin-top:4px"><button class="btn sm" id="btnCollabSignOut" onclick="App.collabSignOut()">로그아웃</button>' +
        '<button class="btn sm" onclick="App.collabRefresh()">상태 새로고침</button></div>';
    } else {
      h += '<div class="row"><input type="email" id="collabEmail" placeholder="이메일" autocomplete="username" style="flex:1;min-width:140px"><input type="password" id="collabPassword" placeholder="비밀번호(6자 이상)" autocomplete="current-password" style="flex:1;min-width:120px"></div>' +
        '<div class="row" style="margin-top:6px"><input type="text" id="collabInviteInput" placeholder="초대 코드 (팀원만 · 관리자는 비움)" value="' + esc(c.enteredInvite || '') + '" style="flex:1;min-width:140px"></div>' +
        '<div class="row" style="margin-top:6px"><button class="btn sm primary" id="btnCollabLogin" onclick="App.collabSignInEmail()">이메일로 로그인</button>' +
        '<button class="btn sm" id="btnCollabSignUp" onclick="App.collabSignUpEmail()">처음이면 계정 만들기</button>' +
        '<button class="btn sm" id="btnCollabGoogle" onclick="App.collabSignInGoogle()">Google로 로그인</button></div>';
    }
    if (!c.uid && c.inviteRoleLabel) h += '<div class="collab-note" id="collabInviteRoleNote">🎉 <b>[' + esc(c.inviteRoleLabel) + ']</b> 직위로 초대받으셨어요 — 이메일·비밀번호만 입력하면 바로 그 직위로 시작해요.</div>';
    h += '<div class="sub">③ 팀원 초대</div>' +
      '<div class="kv"><span>팀 ID</span><b id="collabOrgIdText">' + esc(c.orgId) + '</b></div>' +
      '<div class="kv"><span>초대 코드</span><b id="collabInviteCode">' + esc(c.inviteCode || '연결 후 자동 생성') + '</b></div>' +
      '<div class="copybox invite-link" id="collabInviteLink" tabindex="0" title="옆으로 밀어 전체 링크 보기 — 복사하면 링크 전체가 복사됩니다">' + esc(inviteLink(c.orgId)) + '</div>' +
      '<div class="row invite-actions"><button class="btn sm primary" id="btnCopyInvite" onclick="App.collabCopyInvite()">📋 초대 링크 복사</button>' +
      '<span class="tiny muted" id="collabInviteGuide">팀원은 <b>링크만 누르면 자동 연결</b> → 이메일·비밀번호 입력 후 가입 → ' + esc(adminLabel()) + ' 승인 후 사용합니다.</span></div>';
    h += roleInviteBoxHTML(c);
    h += '<div class="sub">④ 첫 업로드 (로컬 → 클라우드 마이그레이션)</div>' +
      '<div class="row">' +
      (canAdmin() ? '<button class="btn sm primary" id="btnCollabMigrate" onclick="App.collabMigrate()">⬆ 로컬 데이터를 클라우드로 첫 업로드</button>' : '<span class="tiny muted" id="collabMigrateNote">첫 업로드는 관리자(' + esc(adminLabel()) + ')만 실행할 수 있습니다.</span>') +
      '<span class="tiny muted">' + (c.migratedAt ? '마지막 업로드 ' + esc(c.migratedAt) : '아직 업로드 전') + '</span></div>' +
      (c.cloudEmpty ? '<div class="collab-note" id="collabCloudEmpty" style="margin-top:6px">☁️ 클라우드가 비어 있습니다 — 로컬 자료는 그대로 두었습니다. 관리자가 [첫 업로드]를 누르면 팀과 공유됩니다.</div>' : '');
    h += '<div class="sub">⑤ 팀원 역할 관리 (관리자 전용)</div>';
    if (!canAdmin()) h += '<div class="tiny muted" id="collabMembersNote">팀원 역할 변경은 관리자(' + esc(adminLabel()) + ')만 할 수 있습니다.</div>';
    const ms = c.members || [];
    const roleOpts = presetOptionsByList();
    if (!ms.length) h += '<div class="muted small">아직 팀원이 없습니다. 팀원이 초대 링크로 로그인하면 여기에 나타납니다.</div>';
    ms.forEach(m => {
      const mm = memberRoleMeta(m);
      const selKey = memberRoleKey(m);
      h += '<div class="member-row" data-member-uid="' + esc(m.uid) + '"><div class="row nowrap"><b class="grow" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + esc(m.email || m.uid) + '</b>' + badge(mm.badge, mm.label) + '</div>' +
        '<div class="row" style="margin-top:4px">' +
        '<select data-member-role="' + esc(m.uid) + '"' + (canAdmin() ? '' : ' disabled') + '>' + roleOpts.map(o => '<option value="' + esc(o.v) + '"' + (selKey === o.v ? ' selected' : '') + '>' + esc(o.label) + '</option>').join('') + '</select>' +
        '<input type="text" placeholder="표시 역할명 (예: 총무)" value="' + esc(m.roleName || '') + '" data-member-name="' + esc(m.uid) + '"' + (canAdmin() ? '' : ' disabled') + ' style="flex:1;min-width:100px">' +
        (canAdmin() ? '<button class="btn sm primary" data-member-save="' + esc(m.uid) + '" onclick="App.collabSaveMember(this.dataset.memberSave)">저장</button>' : '') +
        '</div></div>';
    });
  } else {
    // v1.2.4: 로컬 전용 모드에서도 직위 지정 초대 자리를 보여주고 — 만들려면 Firebase 연결이 필요하다고 안내한다
    h += '<div class="sub">③ 팀원 초대</div>' + roleInviteBoxHTML(c);
  }

  h += '<div class="sub">🪪 직위 관리 (역할 프리셋 · ' + esc(adminLabel()) + '만 수정)</div>' + rolePresetsEditorHTML();

  h += '<div class="sub">읽기 전용 화면 보호</div>' +
    '<div class="row" style="margin-bottom:6px"><span style="flex:1;font-size:13px">읽기 전용(교수님·대의원)에게 민감정보(이름·연락처·계좌) 자동 마스킹</span><button class="btn sm' + (c.autoMask !== false ? ' primary' : '') + '" id="btnToggleAutoMask" onclick="App.collabToggleAutoMask()">' + (c.autoMask !== false ? '켜짐' : '꺼짐') + '</button></div>';

  h += '<div class="sub">🧪 역할 미리보기 (직위 프리셋 언제든지 전환 · 연결 없이 권한 연습)</div>' +
    '<div class="row" id="simRoleRow">' +
    simRoleButtons().map(x => '<button class="btn sm' + (c.sim && presetKeyForRole(c.sim) === x.k ? ' primary' : '') + '" data-sim-role="' + esc(x.k) + '" onclick="App.collabSimulate(this.dataset.simRole)">' + esc(x.label) + '</button>').join('') +
    '<button class="btn sm' + (!c.sim ? ' primary' : '') + '" id="btnSimOff" data-sim-role="" onclick="App.collabSimulate(this.dataset.simRole)">미리보기 해제</button></div>' +
    '<div class="tiny muted" style="margin-top:4px">미리보기는 이 기기 화면에서 권한을 흉내 내는 연습용입니다. 직위 관리에서 이름·권한을 바꾸거나 새 직위를 추가하면 이 버튼과 ③ 팀원 초대·⑤ 팀원 역할 관리에 바로 반영됩니다. 실제 팀 공유에서는 Firebase 보안 규칙이 서버에서 강제합니다.</div>';
  if ((c.auditLogs || []).length) {
    h += '<div class="sub">최근 기록 (auditLogs)</div><div class="audit-list" id="collabAuditLogs">' + c.auditLogs.slice(-8).reverse().map(a => '<div class="tiny muted">' + esc(a.at || '') + ' · ' + esc(a.email || a.role || '') + ' · ' + esc(a.action || '') + (a.detail ? ' — ' + esc(a.detail) : '') + '</div>').join('') + '</div>';
  }
  h += '</div></details>';
  return h;
}

function pendingView(){
  const c = collabState();
  return '<div class="card pending-card" id="pendingScreen">' +
    '<div class="pending-emoji">⏳</div>' +
    '<h3>승인 대기 중입니다</h3>' +
    '<div class="muted small">팀 <b>' + esc(c.orgName || c.orgId) + '</b>의 관리자(' + esc(adminLabel()) + ')가 역할을 승인하면 바로 들어옵니다.</div>' +
    '<div class="kv"><span>로그인 계정</span><b>' + esc(c.email || c.uid || '') + '</b></div>' +
    '<div class="kv"><span>현재 상태</span><b>' + badge('red', '승인 대기 (pending)') + '</b></div>' +
    '<div class="tiny muted">승인 전에는 행사·예산·영수증 등 팀 자료가 이 화면에 표시되지 않습니다(보안 규칙으로 차단).</div>' +
    '<div class="row" style="margin-top:10px;justify-content:center">' +
      (c.sim ? '<button class="btn sm" id="btnSimOffFromPending" onclick="App.collabSimulate(\'\')">미리보기 해제</button>' : '') +
      '<button class="btn sm" onclick="App.collabRefresh()">🔄 상태 새로고침</button>' +
      '<button class="btn sm" onclick="App.go(\'settings\')">④ 설정(팀 공유)</button>' +
      '<button class="btn sm danger" onclick="App.collabSignOut()">로그아웃</button>' +
    '</div></div>';
}

/* ---------- 모달/렌더 ---------- */
function printChooserHTML(){
  const rows = [];
  st.events.forEach(ev => {
    st.receipts.filter(r => r.eventId === ev.id).sort((a, b) => (String(a.paidDate || '') + String(a.receiptNo || '')).localeCompare(String(b.paidDate || '') + String(b.receiptNo || ''))).forEach(r => rows.push({r: r, ev: ev}));
  });
  let h = '<div class="sheet" id="printChooserSheet"><h3>🖨 인쇄할 영수증 고르기</h3>';
  if (!rows.length) h += '<div class="muted small">아직 등록한 영수증이 없어요.</div>';
  rows.forEach(x => {
    h += '<button type="button" class="btn print-pick-row" data-print-pick="' + esc(x.r.id) + '" onclick="App.pickPrintReceipt(\'' + esc(x.r.id) + '\')">' +
      '<span class="badge blue mono">' + esc(x.r.receiptNo || '번호 없음') + '</span>' +
      '<span class="grow print-pick-name">' + esc(mv(x.r.merchant || '')) + '</span>' +
      '<b class="mono">' + fmtNum(x.r.amount) + '원</b><span class="muted">🖨</span></button>';
  });
  h += '<div class="row" style="margin-top:10px;justify-content:flex-end"><button class="btn" id="btnClosePrintChooser" onclick="App.closeModal()">닫기</button></div></div>';
  return h;
}
function renderModal(){
  const m = $('modal');
  if (!st.onboarded) { m.classList.remove('hidden'); m.innerHTML = onboardingHTML(); return; }
  if (ui.modal === 'newEvent') { m.classList.remove('hidden'); m.innerHTML = newEventModalHTML(); return; }
  if (ui.modal === 'editEvent') { m.classList.remove('hidden'); m.innerHTML = editEventModalHTML(); return; }
  if (ui.modal === 'printChooser') { m.classList.remove('hidden'); m.innerHTML = printChooserHTML(); return; }
  m.classList.add('hidden'); m.innerHTML = '';
}
function renderPrint(){
  const pv = $('printPreview'), pr = $('printRoot');
  if (!ui.printReceipt) { pv.classList.add('hidden'); pv.innerHTML = ''; pr.innerHTML = ''; return; }
  const r = receiptById(ui.printReceipt); if (!r) { ui.printReceipt = null; return renderPrint(); }
  const ev = eventById(r.eventId);
  const sheet = buildA4Sheet(r, ev);
  pv.classList.remove('hidden');
  pv.innerHTML = '<div class="preview-bar"><button class="btn primary" onclick="App.doPrint()">🖨 인쇄 / PDF 저장</button><button class="btn" onclick="App.closePrint()">닫기</button></div><div class="a4-stage">' + sheet + '</div>';
  pr.innerHTML = sheet;
  requestAnimationFrame(fitPrintPreview);
}
function fitPrintPreview(){
  const pv = $('printPreview'); if (!pv) return;
  const stage = pv.querySelector('.a4-stage'), sheet = pv.querySelector('.a4-sheet');
  if (!stage || !sheet) return;
  sheet.style.transform = ''; sheet.style.transformOrigin = 'top left'; stage.style.width = ''; stage.style.height = '';
  const avail = window.innerWidth - 32;
  const w = sheet.offsetWidth || 794;
  const k = Math.min(1, avail / w);
  if (k < 1) { sheet.style.transform = 'scale(' + k.toFixed(4) + ')'; stage.style.width = Math.round(w * k) + 'px'; stage.style.height = Math.round(sheet.offsetHeight * k) + 'px'; }
}
function render(){
  if (!st) return;
  updateHeader();
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === ui.tab));
  const v = $('view');
  if (currentRole() === 'pending') v.innerHTML = pendingView();
  else if (ui.tab === 'events' && ui.eventId) v.innerHTML = viewWorkspace();
  else if (ui.tab === 'events') v.innerHTML = viewEvents();
  else if (ui.tab === 'tasks') v.innerHTML = viewTasks();
  else if (ui.tab === 'audit') v.innerHTML = viewAudit();
  else v.innerHTML = viewSettings();
  renderModal();
  renderPrint();
}

/* ============================ 동작(액션) ============================ */
let toastTimer = null;
function toast(msg){
  const t = $('toast'); if (!t) return;
  t.textContent = msg; t.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), 2400);
}

/* ============================ v1.3.4 오프라인 우선 · 1클릭 전체 백업/복원 · 예비 주소 ============================ */
const BACKUP_SCHEMA = 'council-backup/1.0';
const SERVER_DOWN_UPDATE_MSG = '📡 서버에 연결할 수 없어요 — 지금 앱(캐시)은 그대로 두고 오프라인으로 계속 쓸 수 있어요';
const netState = { offline: false, serverOk: true, serverStatus: 200, lastProbe: 0, probing: false };

function getFallbackUrl(){
  try { return (st && st.settings && st.settings.fallbackUrl) ? String(st.settings.fallbackUrl) : ''; } catch (e) { return ''; }
}
function validateFallbackUrl(raw){
  const s = String(raw == null ? '' : raw).trim();
  if (!s) return { ok: true, url: '', empty: true };
  if (s.length > 500) return { ok: false, error: '주소가 너무 길어요 (500자까지)' };
  if (!/^https:\/\//i.test(s)) return { ok: false, error: 'https:// 로 시작하는 주소만 저장할 수 있어요' };
  try {
    const u = new URL(s);
    if (u.protocol !== 'https:' || !u.hostname || u.hostname.indexOf('.') < 0) return { ok: false, error: '주소 형식을 확인해 주세요 (예: https://내주소.github.io/my-council-app/)' };
  } catch (e) { return { ok: false, error: '주소 형식을 확인해 주세요' }; }
  return { ok: true, url: s };
}
/* 조용한 오프라인 배너 — 주 서버가 404·오프라인이어도 앱은 그대로 쓸 수 있다는 안내 (+ 예비 주소가 있으면 열기 버튼) */
function setOfflineBanner(show){
  const el = document.getElementById('offlineBanner');
  const top = document.getElementById('top');
  if (el) el.classList.toggle('hidden', !show);
  if (top) top.classList.toggle('has-offline', !!show);
  const fb = document.getElementById('btnFallbackOpen');
  const url = getFallbackUrl();
  const fbOk = !!url && validateFallbackUrl(url).ok;
  if (fb) {
    fb.classList.toggle('hidden', !(show && fbOk));
    fb.setAttribute('href', fbOk ? url : '#');
  }  const txt = document.getElementById('offlineBannerText');
  if (txt) txt.textContent = '📡 오프라인 모드로 계속 쓸 수 있어요';
}
function updateNetState(patch){
  if (patch) Object.assign(netState, patch);
  if (isAppOffline()) netState.offline = true;
  setOfflineBanner(!!(netState.offline || netState.serverOk === false));
  return Object.assign({}, netState);
}
/* 주 서버 상태 확인 — SW 를 거치지 않고(index.html?_health= 는 서비스워커가 가로채지 않음) 실제 서버 응답을 본다 */
async function probePrimaryServer(){
  if (isAppOffline()) return { ok: false, reason: 'offline', status: 0 };
  try {
    const res = await fetch('./index.html?_health=' + Date.now(), { cache: 'no-store' });
    const ct = String(res.headers.get('content-type') || '').toLowerCase();
    const ok = !!(res && res.ok && res.status === 200 && ct.indexOf('text/html') !== -1);
    return { ok: ok, reason: ok ? '' : 'server', status: res ? res.status : 0 };
  } catch (e) {
    return { ok: false, reason: isAppOffline() ? 'offline' : 'network', status: 0 };
  }
}
async function refreshServerStatus(){
  if (netState.probing) return null;
  netState.probing = true;
  try {
    const p = await probePrimaryServer();
    netState.lastProbe = Date.now();
    if (p.reason === 'offline') updateNetState({ offline: true, serverOk: false, serverStatus: 0 });
    else updateNetState({ offline: false, serverOk: !!p.ok, serverStatus: p.status });
    return p;
  } finally { netState.probing = false; }
}
/* 전체 백업 JSON — 로컬 데이터 100% (firebaseConfig 는 체크했을 때만 · Gemini 키는 localStorage 별도라 어느 쪽에도 담기지 않음) */
function buildFullBackup(includeCollab){
  const copy = deepClone(st);
  if (!includeCollab && copy.settings && copy.settings.collab) {
    const c = copy.settings.collab;
    c.config = null; c.configured = false; c.status = 'local'; c.statusMsg = '';
    c.uid = ''; c.email = ''; c.displayName = ''; c.authMode = ''; c.sim = '';
  }
  return {
    schema: BACKUP_SCHEMA,
    kind: 'full-backup',
    title: '학생회 자동화 전체 백업 (장부·행사·회비·할일·규칙팩·예비 주소)',
    exportedAt: todayStr(),
    appVersion: APP_VERSION,
    includesCollab: !!includeCollab,
    sensitiveExcluded: !includeCollab,
    state: copy
  };
}
function restoreFullBackup(j){
  const src = (j && typeof j === 'object' && j.state && typeof j.state === 'object') ? j.state : null;
  if (!src) throw new Error('백업 파일에 state 가 없습니다');
  const prevCollab = (st && st.settings && st.settings.collab) ? deepClone(st.settings.collab) : null;
  const next = normalizeState(deepClone(src));
  next.onboarded = true;
  const nc = next.settings.collab;
  // 백업에 firebaseConfig(민감정보)가 빠져 있고 지금 기기에 팀 연결 설정이 있으면 그 연결은 그대로 유지한다
  if (prevCollab && prevCollab.config && !(nc && nc.config)) {
    nc.config = prevCollab.config; nc.configured = prevCollab.configured; nc.orgId = prevCollab.orgId; nc.orgName = prevCollab.orgName;
    nc.uid = prevCollab.uid; nc.email = prevCollab.email; nc.displayName = prevCollab.displayName; nc.authMode = prevCollab.authMode;
    nc.role = prevCollab.role; nc.roleLabel = prevCollab.roleLabel; nc.presetKey = prevCollab.presetKey;
    nc.status = prevCollab.status; nc.statusMsg = prevCollab.statusMsg;
  }
  st = next;
  ui.tab = 'events'; ui.eventId = null; ui.openSteps = new Set(); ui.editingReceipt = null; ui.bankRecon = null; ui.bankReconFile = '';
  save(); render();
  return true;
}

/* ============================ v1.2.3 최신 버전 새로고침 · 새 버전 자동 감지 ============================ */
const swState = { reg: null, updating: false, updateAvailable: false };
const OFFLINE_UPDATE_MSG = '오프라인 상태라 업데이트할 수 없어요 — 인터넷에 연결된 뒤 다시 눌러 주세요';

function sleep(ms){ return new Promise(r => setTimeout(r, ms)); }
function isAppOffline(){ return typeof navigator !== 'undefined' && navigator.onLine === false; }

function setUpdateBusy(busy){
  const hb = document.getElementById('btnRefresh');
  if (hb) {
    hb.disabled = !!busy; hb.setAttribute('aria-busy', busy ? 'true' : 'false');
    hb.textContent = busy ? '⏳' : '🔄';
    hb.title = busy ? '확인 중…' : '새로고침 · 최신 버전 확인';
  }
  const sb = document.getElementById('btnSettingsRefresh');
  if (sb) {
    sb.disabled = !!busy; sb.setAttribute('aria-busy', busy ? 'true' : 'false');
    sb.textContent = busy ? '⏳ 확인 중…' : '🔄 새로고침';
  }
}

/* 새 버전이 감지되면 헤더에 슬림 업데이트 배너 표시 */
function setUpdateAvailable(flag){
  swState.updateAvailable = !!flag;
  const chip = document.getElementById('btnUpdateChip');
  const top = document.getElementById('top');
  if (chip) chip.classList.toggle('hidden', !flag);
  if (top) top.classList.toggle('has-update', !!flag);
  const hint = document.getElementById('updateHint');
  if (hint) hint.textContent = flag ? '🆕 새 버전이 있어요 — 아래 버튼을 눌러 주세요' : '새 버전이 나오면 자동으로 알려 드려요';
  const badge = document.getElementById('updateVersionBadge');
  if (badge) { badge.textContent = flag ? APP_VERSION + ' → 새 버전' : APP_VERSION; badge.className = 'badge ' + (flag ? 'green' : 'blue'); }
}

/* my-council-app-* 캐시만 삭제 (다른 앱 캐시·localStorage 는 건드리지 않는다) */
async function clearAppCaches(){
  if (typeof caches === 'undefined' || !caches || !caches.keys) return [];
  const keys = await caches.keys();
  const mine = keys.filter(k => k.indexOf(APP_CACHE_PREFIX) === 0);
  await Promise.all(mine.map(k => caches.delete(k)));
  return mine;
}

/* 캐시버스터 쿼리(_v)를 붙인 새로고침 URL — init 에서 history.replaceState 로 즉시 정리 */
function buildRefreshUrl(){
  try {
    const u = new URL(location.href);
    u.searchParams.set('_v', String(Date.now()));
    return u.toString();
  } catch (e) { return location.href; }
}
function cleanRefreshParam(){
  try {
    const u = new URL(location.href);
    if (!u.searchParams.has('_v')) return;
    u.searchParams.delete('_v');
    history.replaceState(null, '', u.pathname + (u.search || '') + (u.hash || ''));
  } catch (e) {}
}

/* 1탭 새로고침: 서버 200 OK 확인(안전 가드) → SW 업데이트 → 대기 중 SW SKIP_WAITING → my-council-app-* 캐시 삭제 → 즉시 리로드 */
async function forceUpdateApp(){
  if (swState.updating) return { ok: false, reason: 'busy' };
  if (isAppOffline()) {
    toast(OFFLINE_UPDATE_MSG);
    return { ok: false, reason: 'offline' };
  }
  swState.updating = true;
  setUpdateBusy(true);
  let navigated = false;
  try {
    await sleep(320); // '확인 중…' 진행 상태를 화면에 보여 준다
    // 1) 안전 가드 — 서버에 200 OK(진짜 HTML)가 확인될 때만 캐시를 바꾼다.
    //    오프라인·404·5xx·정지 상태면 캐시를 먼저 지우지 않고 그대로 두어, 지금 쓰는 앱이 빈 화면이 되지 않게 한다.
    const probe = await probePrimaryServer();
    if (!probe.ok) {
      swState.updating = false; setUpdateBusy(false);
      if (probe.reason === 'offline') {
        updateNetState({ offline: true, serverOk: false, serverStatus: 0 });
        toast(OFFLINE_UPDATE_MSG);
        return { ok: false, reason: 'offline' };
      }
      updateNetState({ offline: false, serverOk: false, serverStatus: probe.status || 0 });
      toast(SERVER_DOWN_UPDATE_MSG);
      return { ok: false, reason: 'server_down', status: probe.status || 0, detail: probe.reason || '' };
    }
    updateNetState({ offline: false, serverOk: true, serverStatus: 200 });
    // 2) Service Worker 업데이트 + 대기 중인 SW 가 있으면 SKIP_WAITING
    if ('serviceWorker' in navigator) {
      try {
        let reg = swState.reg || await navigator.serviceWorker.getRegistration();
        if (!reg) reg = await navigator.serviceWorker.register('./sw.js', { updateViaCache: 'none' });
        swState.reg = reg;
        try { await reg.update(); } catch (e) {}
        const pending = reg.waiting || reg.installing;
        if (pending) {
          await new Promise(resolve => {
            let done = false;
            const finish = () => { if (!done) { done = true; resolve(); } };
            try { navigator.serviceWorker.addEventListener('controllerchange', finish, { once: true }); } catch (e) {}
            try { pending.postMessage({ type: 'SKIP_WAITING' }); } catch (e) {}
            setTimeout(finish, 1200);
          });
        }
      } catch (e) { console.warn('Service Worker 업데이트 확인 실패', e); }
    }
    // 3) 서버 200 OK 가 확인된 뒤에만 my-council-app-* 캐시 삭제 — localStorage 의 행사·장부·firebaseConfig·테마는 절대 건드리지 않는다
    try { await clearAppCaches(); } catch (e) { console.warn('앱 캐시 정리 실패', e); }
    // 4) 최신 리소스로 즉시 새로고침 (_v 는 init 에서 정리)
    const url = buildRefreshUrl();
    navigated = true;
    location.replace(url);
    return { ok: true, reason: 'reloading' };
  } catch (e) {
    console.warn('새로고침 실패', e);
    swState.updating = false; setUpdateBusy(false);
    toast('업데이트 확인에 실패했어요 — 잠시 뒤 다시 눌러 주세요');
    return { ok: false, reason: 'error' };
  } finally {
    if (!navigated) { swState.updating = false; setUpdateBusy(false); }
  }
}

/* 새 버전 자동 감지 — 앱이 다시 포그라운드로 올 때 + 시작 시 SW 업데이트 확인 */
function wireSwRegistration(reg){
  swState.reg = reg;
  try {
    reg.addEventListener('updatefound', () => {
      // 첫 설치(controller 없음)는 새 버전이 아니다
      const hadController = !!navigator.serviceWorker.controller;
      const nw = reg.installing;
      if (!nw || !hadController) return;
      nw.addEventListener('statechange', () => {
        if (nw.state === 'installed' || nw.state === 'activating' || nw.state === 'activated') setUpdateAvailable(true);
      });
    });
  } catch (e) {}
  if (reg.waiting && navigator.serviceWorker.controller) setUpdateAvailable(true);
  else if (reg.installing && navigator.serviceWorker.controller) {
    const nw = reg.installing;
    nw.addEventListener('statechange', () => {
      if (nw.state === 'installed' || nw.state === 'activating' || nw.state === 'activated') setUpdateAvailable(true);
    });
  }
}

async function checkForNewVersion(){
  if (typeof navigator === 'undefined' || !('serviceWorker' in navigator)) return false;
  if (!/^https?:/.test(location.protocol) || isAppOffline()) return false;
  try {
    let reg = swState.reg || await navigator.serviceWorker.getRegistration();
    if (!reg) return false;
    swState.reg = reg;
    await reg.update();
    if (reg.waiting && navigator.serviceWorker.controller) { setUpdateAvailable(true); return true; }
    if (reg.installing && navigator.serviceWorker.controller) {
      const nw = reg.installing;
      nw.addEventListener('statechange', () => {
        if (nw.state === 'installed' || nw.state === 'activating' || nw.state === 'activated') setUpdateAvailable(true);
      });
    } else if (reg.waiting) {
      setUpdateAvailable(true); return true;
    }
    return swState.updateAvailable;
  } catch (e) {
    return false;
  }
}
async function copyToClipboard(text){
  try { await navigator.clipboard.writeText(text); return true; }
  catch (e) {
    try {
      const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); const ok = document.execCommand('copy'); document.body.removeChild(ta); return ok;
    } catch (e2) { return false; }
  }
}
function nextCopyBlock(evId){
  const ev = eventById(evId); if (!ev) return {kind: '', text: ''};
  const eff = effectiveDocs(evId);
  for (const k of ['기획안', '예산안', '결산안', '결과보고서']) {
    const d = eff[k];
    if (d && (!d.submittedAt || d.status === '승인전')) return {kind: k, text: buildDocBlock(ev, d)};
  }
  const receipts = st.receipts.filter(r => r.eventId === evId).sort((a, b) => (a.paidDate + a.receiptNo).localeCompare(b.paidDate + b.receiptNo));
  const r = receipts.find(x => !x.ledgerEntered) || receipts[receipts.length - 1];
  if (r) { const row = st.ledger.find(l => l.receiptId === r.id); if (row) return {kind: '전자장부 ' + r.receiptNo, text: buildLedgerBlock(row)}; }
  const anyDoc = eff['결산안'] || eff['예산안'] || eff['기획안'];
  if (anyDoc) return {kind: anyDoc.kind, text: buildDocBlock(ev, anyDoc)};
  return {kind: '', text: ''};
}
function copyTextFor(key){
  const i = key.indexOf(':'); const type = key.slice(0, i), id = key.slice(i + 1);
  let res = {kind: '', text: ''};
  if (type === 'doc') { const d = docById(id); const ev = eventById(d.eventId); res = {kind: d.kind, text: buildDocBlock(ev, d)}; }
  else if (type === 'approval') { const d = docById(id); const ev = eventById(d.eventId); res = {kind: '승인 요청', text: buildApprovalText(ev, d)}; }
  else if (type === 'ledger') { const l = st.ledger.find(x => x.id === id); res = {kind: '전자장부', text: l ? buildLedgerBlock(l) : ''}; }
  else if (type === 'plan') { res = {kind: '사업계획서', text: buildPlanBlock(eventById(id))}; }
  else if (type === 'notice-summary') res = {kind: '공지 3줄 요약', text: buildNotice(eventById(id)).summary};
  else if (type === 'notice-full') res = {kind: '전체 공지문', text: buildNotice(eventById(id)).full};
  else if (type === 'next') res = nextCopyBlock(id);
  if (res.text && viewerMaskOn()) res.text = maskText(res.text);
  return res;
}

function refreshStepSummary(){
  if (!st || ui.tab !== 'events' || !ui.eventId) return;
  const ev = eventById(ui.eventId); if (!ev) return;
  const s = summarizeEvent(ev); const eff = effectiveDocs(ev.id);
  const budget = eff['예산안'], closing = eff['결산안'];
  const qp = document.querySelector('[data-live-step="plan"]');
  if (qp) qp.textContent = (budget ? fmtNum(docAmount(budget)) + '원' : (Number(ev.budgetPlanned) ? fmtNum(ev.budgetPlanned) + '원(계획)' : '')) + ' · 기한 ' + fmtMD(s.planDeadline);
  const qr = document.querySelector('[data-live-step="receipt"]');
  if (qr) { const rs = st.receipts.filter(r => r.eventId === ev.id); const un = rs.filter(r => !r.signedAt).length; const nl = rs.filter(r => !r.ledgerEntered).length;
    qr.textContent = rs.length ? '서명 남음 ' + un + ' · 장부 미입력 ' + nl : '아직 등록한 영수증이 없어요'; }
  const qc = document.querySelector('[data-live-step="closing"]');
  if (qc) { const closingAmt = closing ? docAmount(closing) : 0; const hasC = !!(closing && closingAmt > 0); const cmpTotal = hasC ? s.closingTotal : s.receiptsSum;
    const cmpPct = s.budgetTotal > 0 ? round1((cmpTotal - s.budgetTotal) / s.budgetTotal * 100) : 0;
    qc.textContent = s.budgetTotal ? '지출 ' + fmtNum(s.receiptsSum) + '원 · 차이 ' + (cmpPct > 0 ? '+' : '') + cmpPct + '%' : ''; }
}
function refreshLive(){
  document.querySelectorAll('[data-live^="grpTotal:"]').forEach(el => { const p = el.dataset.live.split(':'); const d = docById(p[1]); if (d) el.textContent = '소계 ' + fmtNum(groupTotal(d.payload.expenseItems[+p[2]])); });
  document.querySelectorAll('[data-live^="docTotal:"]').forEach(el => { const d = docById(el.dataset.live.split(':')[1]); if (d) el.textContent = fmtNum(docAmount(d)) + '원'; });
  document.querySelectorAll('[data-live^="rcTotal:"]').forEach(el => { const r = receiptById(el.dataset.live.split(':')[1]); if (r) el.textContent = fmtNum(receiptAmountFromLines(r)) + '원'; });
  document.querySelectorAll('input[data-ent="rc"][data-field="amount"]').forEach(el => { const r = receiptById(el.dataset.id); if (!r) return; if (document.activeElement !== el) el.value = r.amount || 0; });
  document.querySelectorAll('[data-live^="rcBadges:"]').forEach(el => { const r = receiptById(el.dataset.live.split(':')[1]); if (!r) return; const list = checkReceipt(r, eventById(r.eventId)); const bad = list.filter(b => b.tone !== 'green'); if (bad.length) { el.className = 'badge-list'; el.innerHTML = badgeLines(cleanBadges(bad)); } else { el.className = 'ok-line'; el.textContent = '🟢 확인할 것이 없어요'; } });
  const ws = $('wsRemain');
  if (ws && ui.eventId) { const s = summarizeEvent(eventById(ui.eventId)); ws.innerHTML = '<span>예산 ' + fmtNum(s.budgetTotal) + ' − 지출 ' + fmtNum(s.receiptsSum) + ' =</span><b>남은 예산 ' + fmtNum(s.remaining) + '원</b>'; }
  const bb = $('bankBadge');
  if (bb) { const lt = ledgerTotals(); bb.className = 'badge ' + (lt.bankMatch === null ? 'gray' : lt.bankMatch ? 'green' : 'red'); bb.textContent = lt.bankMatch === null ? '미입력' : lt.bankMatch ? '전자장부 합계와 일치' : '불일치'; }
  refreshBudgetLive();
  refreshKYoulifeLive();
  refreshStepSummary();
  updateHeader();
}
function refreshKYoulifeLive(){
  if (!document.getElementById('kyCard')) return;
  const s = kYoulifeSummary();
  const q = id => document.getElementById(id);
  const chipTone = s.urgentCount ? (s.red ? 'red' : 'yellow') : 'green';
  const n = Number(st.rulepack.deadlines.ledger_entry.count) || 7;
  if (q('kySummaryChip')) { q('kySummaryChip').textContent = '입력 대기 ' + s.pendingCount + '건 · 임박/초과 ' + s.urgentCount + '건'; q('kySummaryChip').className = 'badge ' + chipTone; }
  if (q('kyGreenChip')) q('kyGreenChip').textContent = '🟢 여유 ' + s.green;
  if (q('kyYellowChip')) q('kyYellowChip').textContent = '🟡 임박 ' + s.yellow;
  if (q('kyRedChip')) q('kyRedChip').textContent = '🔴 초과 ' + s.red;
  if (q('kyDoneChip')) q('kyDoneChip').textContent = '☑ 완료 ' + s.done;
  if (q('kyRuleNote')) q('kyRuleNote').textContent = '거래일 포함 ' + n + '영업일 23:29 마감 (주말·공휴일 제외 · 규칙팩에서 변경 시 즉시 재계산) · 모든 수입·지출(전자장부 행·영수증) 적용';
  s.items.forEach(it => {
    document.querySelectorAll('[data-ky-item-badge="' + it.row.id + '"]').forEach(el => { el.textContent = it.text; el.className = 'badge ' + it.tone; });
    document.querySelectorAll('[data-ky-badge="' + it.row.id + '"]').forEach(el => { el.textContent = it.text; el.className = 'badge ' + it.tone; });
    document.querySelectorAll('[data-ky-receipt-badge="' + it.row.id + '"]').forEach(el => { el.textContent = it.text; el.className = 'badge ' + it.tone; });
    const chk = document.querySelector('[data-ky-ledger-toggle="' + it.row.id + '"]');
    if (chk) { chk.textContent = it.done ? '☑' : '☐'; chk.classList.toggle('on', it.done); }
  });
}
function refreshBudgetLive(){
  if (!document.getElementById('specialBudgetCard') && !document.getElementById('allocationCard') && !document.getElementById('presetEventsCard')) return;
  specialBudgets().forEach((b, i) => { const el = document.querySelector('[data-sb-amt="' + i + '"]'); if (el) el.textContent = fmtNum(specialBudgetAmount(b)) + '원'; });
  ensureFreshmanCohort(fiscalYear());
  const bs = budgetSummary();
  const q = id => document.getElementById(id);
  if (q('specialBudgetTotalBadge')) q('specialBudgetTotalBadge').textContent = '특별예산 합계 ' + fmtNum(bs.special) + '원';
  if (q('generalAvailLine')) q('generalAvailLine').innerHTML = '<span>총 가용 예산 ' + fmtNum(bs.totalAvailable) + ' − 특별예산 ' + fmtNum(bs.special) + ' =</span><b>특별예산 제외 일반 행사 배분 가능액 ' + fmtNum(bs.generalAvailable) + '원</b>';
  const al = duesAllocation();
  if (q('annualTotalBadge')) q('annualTotalBadge').textContent = '총 연간 가용액 ' + fmtNum(al.annualTotal) + '원';
  al.rows.forEach(r => {
    const rowEl = document.querySelector('[data-alloc-cohort="' + r.cohort + '"]');
    if (!rowEl) return;
    rowEl.classList.toggle('alloc-excluded', r.excluded);
    rowEl.setAttribute('data-excluded', r.excluded ? '1' : '0');
    const gEl = rowEl.querySelector('[data-alloc-grade]');
    if (gEl) { gEl.textContent = r.excluded ? r.gradeLabel : '(' + r.gradeLabel + ')'; gEl.className = (r.excluded ? 'badge red' : 'muted tiny') + ' alloc-grade'; }
    const t = rowEl.querySelector('[data-alloc-total]'); if (t) t.textContent = fmtNum(r.cohortTotal) + '원';
    const a = rowEl.querySelector('[data-alloc-annual]'); if (a) a.textContent = r.excluded ? '제외' : fmtNum(r.annual) + '원';
  });
  if (q('budgetSummaryLine')) q('budgetSummaryLine').innerHTML = '이월금 ' + fmtNum(bs.carryover) + ' + 올해 수납액 ' + fmtNum(bs.income) + ' − 특별예산 ' + fmtNum(bs.special) + ' = <b>' + fmtNum(bs.generalAvailable) + '원</b>';
  const pb = presetBudgetRows();
  if (q('presetEventsCard')) {
    pb.rows.forEach(r => {
      const sp = document.querySelector('[data-preset-spent="' + r.name + '"]'); if (sp) sp.textContent = fmtNum(r.spent) + '원';
      const rm = document.querySelector('[data-preset-remain="' + r.name + '"]'); if (rm) rm.textContent = fmtNum(r.remaining) + '원';
    });
    const rem = bs.generalAvailable - pb.allocatedTotal;
    if (q('presetAllocBadge')) q('presetAllocBadge').textContent = '배정 합계 ' + fmtNum(pb.allocatedTotal) + '원';
    if (q('presetRemainBadge')) { q('presetRemainBadge').textContent = '가용 예산 잔여 ' + fmtNum(rem) + '원'; q('presetRemainBadge').className = 'badge ' + (rem < 0 ? 'red' : 'green'); }
    if (q('presetSummaryLine')) q('presetSummaryLine').innerHTML = '<span>배정 합계 ' + fmtNum(pb.allocatedTotal) + '원 · 집행 ' + fmtNum(pb.spentTotal) + '원</span><b>가용 예산 잔여 ' + fmtNum(rem) + '원</b>';
  }
}

function download(filename, text, mime){
  const blob = new Blob([text], {type: (mime || 'application/json') + ';charset=utf-8'});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a'); a.href = url; a.download = filename; document.body.appendChild(a); a.click();
  setTimeout(() => { document.body.removeChild(a); URL.revokeObjectURL(url); }, 800);
}
function applySample(j){
  const s = j.state || j;
  const prevCollab = st ? deepClone(collabState()) : null;
  st = freshState();
  st.onboarded = true;
  if (prevCollab) st.settings.collab = prevCollab;
  st.settings.bankBalance = s.settings && s.settings.bankBalance !== undefined ? s.settings.bankBalance : null;
  ['events', 'docs', 'receipts', 'ledger', 'tasks', 'audits', 'notices', 'org'].forEach(k => { st[k] = deepClone(s[k] || []); });
  st.taskDone = deepClone(s.taskDone || {});
  st.seq = 200;
  ui.tab = 'events'; ui.eventId = null; ui.openSteps = new Set(); ui.editingReceipt = null; ui.bankRecon = null; ui.bankReconFile = '';
  save(); render();
}
function loadSample(){
  fetch('./presets/sample_2026_masked.json', {cache: 'no-store'}).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(j => { applySample(j); toast('2026 예시 데이터 3건을 불러왔습니다'); })
    .catch(() => toast('예시 데이터를 불러오지 못했습니다'));
}

/* ---------- 사진 로컬 분석(R-32·R-33): 기기 밖으로 나가지 않음 ---------- */
function analyzePhoto(img){
  const maxW = 480; const scale = Math.min(1, maxW / img.width); const w = Math.max(8, Math.round(img.width * scale)), h = Math.max(8, Math.round(img.height * scale));
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const ctx = cv.getContext('2d'); ctx.drawImage(img, 0, 0, w, h);
  const d = ctx.getImageData(0, 0, w, h).data; const gray = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) gray[i] = 0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2];
  let sum = 0, sum2 = 0, n = 0;
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const i = y * w + x; const lap = 4 * gray[i] - gray[i - 1] - gray[i + 1] - gray[i - w] - gray[i + w]; sum += lap; sum2 += lap * lap; n++; }
  const mean = n ? sum / n : 0; const variance = n ? sum2 / n - mean * mean : 0;
  const m = 6; let edgeDark = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { if (x < m || x >= w - m || y < m || y >= h - m) { if (gray[y * w + x] < 70) edgeDark++; } }
  const border = w * h - Math.max(1, w - 2 * m) * Math.max(1, h - 2 * m);
  const edge = edgeDark > Math.max(10, border * 0.02);
  const tw = Math.min(360, img.width); const th = Math.round(img.height * tw / img.width);
  const tc = document.createElement('canvas'); tc.width = tw; tc.height = th; tc.getContext('2d').drawImage(img, 0, 0, tw, th);
  return {blur: variance < 60, variance: Math.round(variance), edge, thumb: tc.toDataURL('image/jpeg', 0.5)};
}

const App = {
  go(tab){
    ui.tab = tab; if (tab === 'events') ui.eventId = null;
    render(); window.scrollTo(0, 0);
  },
  openEvent(id){ ui.tab = 'events'; ui.eventId = id; render(); window.scrollTo(0, 0); },
  rerender(){ render(); },
  onToggle(el){ const k = el.dataset.step; if (!k) return; if (el.open) ui.openSteps.add(k); else ui.openSteps.delete(k); },
  onFoldToggle(el){ const k = el.id === 'foldCollab' ? 'collab' : (el.id || '').replace(/^fold/, '').toLowerCase(); if (!k) return; if (el.open) ui.openFolds.add(k); else ui.openFolds.delete(k); },
  openCollab(){
    ui.tab = 'settings'; ui.openFolds.add('advanced'); ui.openFolds.add('collab'); render();
    const c = collabState();
    // v1.3.1: 세션 자동 복원이 중단돼 있으면(로그인 필요·오류·오프라인) 버튼 한 번으로 다시 연결한다
    if (c.configured && c.config && !c.sim && !collabRt.db && c.status !== 'online') startCollabAutoConnect().catch(() => {});
    if (canAdmin() && inviteStoreReady()) loadInvites().catch(() => {});
    // v1.3.1: v1.3.0 은 window.scrollTo(0, 0) 이라 펼쳐진 [⚙️ 고급 설정] 이 화면 밖(아래)에 있어 '안 열리는' 것처럼 보였다 → 실제로 그 자리로 이동 + 포커스
    scrollToCollabFold();
  },
  openNewEvent(){ if (!guard('edit')) return; ui.modal = 'newEvent'; renderModal(); },
  closeModal(){ ui.modal = null; ui.modalEventId = null; renderModal(); },
  openEditEvent(){ if (!guard('edit')) return; ui.modal = 'editEvent'; ui.modalEventId = ui.eventId; renderModal(); },
  createEvent(){
    if (!guard('edit')) return;
    const v = id => ($(id) ? $(id).value.trim() : '');
    const name = v('ne-name'), start = v('ne-start');
    if (!name || !start) { toast('행사명과 첫날을 입력하세요'); return; }
    const end = v('ne-end') || start;
    const ev = { id: uid(st, 'e'), name, startDate: start, endDate: end, place: v('ne-place'), audience: v('ne-audience'), kind: v('ne-kind') || '단발',
      budgetPlanned: num(v('ne-budget')), progressPct: num(v('ne-progress')), purpose: v('ne-purpose'), noticeDeadline: '', noticeContact: '',
      periodText: start.slice(0, 7).replace('-', '.') + ' ~ ' + end.slice(0, 7).replace('-', '.'), status: end < todayStr() ? '종료' : '진행', createdAt: todayStr(), updatedAt: todayStr() };
    st.events.push(ev);
    ['기획안', '예산안', '결산안', '결과보고서'].forEach(kind => {
      st.docs.push({ id: uid(st, 'd'), eventId: ev.id, kind, status: '승인전', submittedAt: '', approvedAt: '', writerRole: st.rulepack.approvers.writerRoles[0], approverRole: st.rulepack.approvers.defaultApproverRole,
        payload: (kind === '예산안' || kind === '결산안') ? { incomeItems: [], expenseItems: [] } : (kind === '결과보고서' ? { photosEvent: 0, photosItems: 0 } : {}), photosEvent: 0, photosItems: 0 });
    });
    ui.modal = null; ui.eventId = ev.id; ui.openSteps = new Set(['plan']);
    save(); render(); toast('행사를 등록했습니다 — 기한·할 일이 자동으로 생겼습니다');
  },
  saveEventEdit(){
    if (!guard('edit')) return;
    const ev = eventById(ui.modalEventId); if (!ev) return;
    const v = id => ($(id) ? $(id).value.trim() : '');
    if (v('ne-name')) ev.name = v('ne-name');
    if (v('ne-start')) ev.startDate = v('ne-start');
    ev.endDate = v('ne-end') || ev.startDate;
    ev.place = v('ne-place'); ev.audience = v('ne-audience'); ev.kind = v('ne-kind') || ev.kind; ev.budgetPlanned = num(v('ne-budget')); ev.progressPct = num(v('ne-progress')); ev.purpose = v('ne-purpose');
    ev.status = ev.endDate < todayStr() ? '종료' : '진행'; ev.updatedAt = todayStr();
    ui.modal = null; ui.modalEventId = null; save(); render();
  },
  onboard(kind){
    if (kind === 'blank') {
      const rp = deepClone(DEFAULT_RULEPACK);
      rp.id = 'blank-rulepack'; rp.name = '우리 학과 학생회 규칙팩';
      rp.org = {university: '', college: '', department: '우리 학과', council: '총대의원회', logoText: '우리 학과 학생회'};
      st.rulepack = rp;
    }
    st.onboarded = true; save(); render(); toast('시작했습니다 — 설정에서 학과 이름을 바꿔 보세요');
  },
  loadSample,
  setDocStatus(id, status){
    if (!guard('edit')) return;
    const doc = docById(id); if (!doc) return;
    if (status === '승인') { if (!doc.submittedAt) doc.submittedAt = todayStr(); doc.approvedAt = todayStr(); doc.status = '승인'; }
    else if (status === '미제출') { doc.status = '미제출'; }
    else if (status === '취소') { doc.status = '취소'; }
    save(); render(); toast('상태를 반영했습니다');
  },
  ensureDoc(evId, kind){
    if (!guard('edit')) return;
    const doc = { id: uid(st, 'd'), eventId: evId, kind, status: '승인전', submittedAt: '', approvedAt: '', writerRole: st.rulepack.approvers.writerRoles[0], approverRole: st.rulepack.approvers.defaultApproverRole,
      payload: (kind === '예산안' || kind === '결산안') ? { incomeItems: [], expenseItems: [] } : (kind === '결과보고서' ? { photosEvent: 0, photosItems: 0 } : {}), photosEvent: 0, photosItems: 0 };
    st.docs.push(doc); save(); render();
  },
  onFieldInput(el){
    if (!guard('edit')) return;
    const ent = el.dataset.ent; const val = el.value;
    if (ent === 'ev') { const ev = eventById(el.dataset.id); if (ev) ev[el.dataset.field] = (el.dataset.field === 'budgetPlanned') ? num(val) : val; }
    else if (ent === 'doc') { const d = docById(el.dataset.id); if (d) { const f = el.dataset.field; d[f] = (f === 'photosEvent' || f === 'photosItems') ? num(val) : val; } }
    else if (ent === 'docgrp') { const d = docById(el.dataset.doc); if (d) d.payload.expenseItems[+el.dataset.g][el.dataset.f] = val; }
    else if (ent === 'org') { const o = st.org.find(x => x.id === el.dataset.id); if (o) o[el.dataset.f] = val; }
    save(); refreshLive();
  },
  onFieldChange(el){
    const ent = el.dataset.ent;
    if (ent === 'audit') {
      if (!guard('audit')) return;
      const a = st.audits.find(x => x.id === el.dataset.id);
      if (a) a.result = el.value;
      logAudit('감사 판정', (a ? a.name + ' → ' : '') + el.value);
      save(); render(); return;
    }
    if (!guard('edit')) return;
    if (ent === 'ev') { const ev = eventById(el.dataset.id); if (ev) ev[el.dataset.field] = el.value; }
    if (ent === 'doc') { const d = docById(el.dataset.id); if (d) d[el.dataset.field] = el.value; }
    save(); render();
  },
  onRuleInput(el){
    if (!guard('admin')) return;
    const path = el.dataset.path.split('.'); let obj = st.rulepack;
    for (let i = 0; i < path.length - 1; i++) { obj = obj[path[i]]; if (obj === undefined) return; }
    const last = path[path.length - 1]; let val = el.value;
    if (el.type === 'number') val = num(val);
    if (last === 'forbiddenMerchantKeywords' || last === 'forbiddenWithMartKeyword' || last === 'windows') val = String(val).split(',').map(x => x.trim()).filter(Boolean);
    obj[last] = val; save(); refreshLive();
  },
  onLineInput(el){
    if (!guard('edit')) return;
    const ent = el.dataset.ent, f = el.dataset.f; let val = el.value;
    if (f === 'unit' || f === 'qty') val = val === '' ? 0 : num(val);
    let line;
    if (ent === 'docline') { const d = docById(el.dataset.doc); line = d.payload.expenseItems[+el.dataset.g].lines[+el.dataset.i]; line[f] = val; }
    else if (ent === 'rcline') { const r = receiptById(el.dataset.rc); line = r.lines[+el.dataset.i]; line[f] = val; r.amount = receiptAmountFromLines(r); syncReceiptToLedger(r); }
    const row = el.closest('.line-item'); if (row && line) { const a = row.querySelector('.amt'); if (a) a.textContent = fmtNum((Number(line.unit) || 0) * (Number(line.qty) || 0)); }
    save(); refreshLive();
  },
  onLineChange(el){
    if (!guard('edit')) return;
    const ent = el.dataset.ent, f = el.dataset.f, val = el.value;
    if (ent === 'docline') { const d = docById(el.dataset.doc); d.payload.expenseItems[+el.dataset.g].lines[+el.dataset.i][f] = val; }
    else if (ent === 'rcline') { const r = receiptById(el.dataset.rc); r.lines[+el.dataset.i][f] = val; r.amount = receiptAmountFromLines(r); syncReceiptToLedger(r); }
    save(); render();
  },
  onReceiptDate(el){
    if (!guard('edit')) return;
    const r = receiptById(el.dataset.id); if (!r) return;
    r.paidDate = el.value;
    if (r.autoNo !== false) r.receiptNo = nextReceiptNo(r.paidDate, r.id);
    syncReceiptToLedger(r); save(); render();
  },
  onRcInput(el){
    if (!guard('edit')) return;
    const r = receiptById(el.dataset.id); if (!r) return; const f = el.dataset.field;
    r[f] = f === 'amount' ? num(el.value) : el.value;
    if (f === 'receiptNo') r.autoNo = false;
    syncReceiptToLedger(r); save(); refreshLive();
  },
  onRcSelect(el){
    if (!guard('edit')) return;
    const r = receiptById(el.dataset.id); if (!r) return; r[el.dataset.field] = el.value; syncReceiptToLedger(r); save(); render();
  },
  toggleRcFlag(id, flag){
    if (!guard('edit')) return;
    const r = receiptById(id); if (!r) return;
    r[flag] = !r[flag];
    if (flag === 'ledgerEntered') {
      r.kYoulifeEntered = !!r.ledgerEntered;
      const row = st.ledger.find(l => l.receiptId === r.id);
      if (row) row.kYoulifeEntered = !!r.ledgerEntered;
    }
    syncReceiptToLedger(r); save(); render();
  },
  toggleKYoulife(rowId){
    if (!guard('edit')) return;
    const row = st.ledger.find(l => l.id === rowId); if (!row) return;
    const next = !isKYoulifeDoneRow(row);
    row.kYoulifeEntered = next;
    if (row.receiptId) { const r = receiptById(row.receiptId); if (r) { r.kYoulifeEntered = next; r.ledgerEntered = next; } }
    save(); render();
    toast(next ? 'K-YOULIFE 입력 완료 — 집계에서 제외했습니다' : 'K-YOULIFE 입력 대기를 되살렸습니다');
  },
  toggleKYoulifeReceipt(rcId){
    if (!guard('edit')) return;
    const r = receiptById(rcId); if (!r) return;
    const next = !isKYoulifeDoneReceipt(r);
    r.kYoulifeEntered = next; r.ledgerEntered = next;
    const row = st.ledger.find(l => l.receiptId === rcId); if (row) row.kYoulifeEntered = next;
    save(); render();
    toast(next ? 'K-YOULIFE 입력 완료 — 집계에서 제외했습니다' : 'K-YOULIFE 입력 대기를 되살렸습니다');
  },
  setKyDeadlineDays(el){
    if (!guard('admin')) return;
    const v = Math.max(1, Math.round(num(el.value) || 1));
    st.rulepack.deadlines.ledger_entry.count = v;
    save(); refreshLive();
  },
  /* ---------- v1.2.0 목적 및 취지 추천글 (BYO Gemini · 템플릿 · 프롬프트) ---------- */
  onAiKeywords(el){ if (ui.eventId) { if (!ui.aiKeywords) ui.aiKeywords = {}; ui.aiKeywords[ui.eventId] = el.value; } },
  aiPlanTemplate(){
    if (!guard('edit')) return;
    const ev = eventById(ui.eventId); if (!ev) return;
    ev.purpose = buildPurposeTemplate(ev);
    ui.aiPlanPending = '';
    save(); render();
    toast('기본 템플릿으로 목적 및 취지를 채웠습니다 — 자유롭게 수정하세요');
  },
  async aiPlanPromptCopy(){
    const ev = eventById(ui.eventId); if (!ev) return;
    const kwEl = $('aiPlanKeywords');
    const kw = kwEl ? kwEl.value : ((ui.aiKeywords && ui.aiKeywords[ev.id]) || '');
    const ok = await copyToClipboard(buildAiPrompt(ev, kw));
    toast(ok ? 'AI 프롬프트를 복사했습니다 — 무료 제미나이/ChatGPT 웹에 붙여넣으세요' : '복사 실패 — 길게 눌러 선택해 복사하세요');
  },
  async aiPlanGemini(){
    if (!guard('edit')) return;
    const ev = eventById(ui.eventId); if (!ev) return;
    const box = $('aiPlanBox'); if (!box) return;
    const key = getGeminiKey();
    if (!key) {
      box.classList.remove('hidden');
      box.innerHTML = '<div class="ai-note">🔑 Gemini API 키가 아직 없습니다. <b>④ 설정 → ✨ AI 추천글 (BYO Gemini)</b>에서 개인 API 키를 저장하면 이 버튼으로 추천글을 바로 만들 수 있습니다. (키는 이 기기에만 저장 · 하드코딩 없음)<br>키 없이도 지금 바로: <button class="btn sm" onclick="App.aiPlanTemplate()">📝 기본 템플릿 채우기</button> <button class="btn sm" onclick="App.aiPlanPromptCopy()">📋 AI 프롬프트 복사</button> 로 무료 제미나이·ChatGPT 웹에서 사용할 수 있습니다.</div>';
      toast('Gemini API 키가 없습니다 — ④ 설정에서 저장하거나 템플릿·프롬프트 복사를 쓰세요');
      return;
    }
    box.classList.remove('hidden');
    box.innerHTML = '<div class="ai-note">✨ Gemini가 목적 및 취지를 생성하는 중…</div>';
    const kwEl = $('aiPlanKeywords');
    const prompt = buildAiPrompt(ev, kwEl ? kwEl.value : '');
    try {
      const url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=' + encodeURIComponent(key);
      const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: { temperature: 0.8, maxOutputTokens: 1024 } }) });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error((data && data.error && data.error.message) || ('HTTP ' + res.status));
      const cand = (data.candidates || [])[0];
      const text = cand && cand.content && Array.isArray(cand.content.parts) ? cand.content.parts.map(p => p.text || '').join('').trim() : '';
      if (!text) throw new Error('빈 응답');
      ui.aiPlanPending = text;
      box.innerHTML = '<div class="ai-note">✨ Gemini 추천글 미리보기</div><div class="copybox" id="aiPlanPreview" style="max-height:220px">' + esc(text) + '</div>' +
        '<div class="row" style="margin-top:6px"><button class="btn sm primary" id="btnAiPlanApply" onclick="App.aiPlanApply()">✔ 이 글로 적용</button><button class="btn sm" onclick="App.aiPlanClose()">닫기</button></div>';
    } catch (e) {
      box.innerHTML = '<div class="ai-note bad-line">⚠️ Gemini 호출에 실패했습니다: ' + esc(String((e && e.message) || e).slice(0, 140)) + '<br>키가 올바른지·인터넷 연결을 확인하시거나 아래 기본 템플릿·프롬프트 복사를 이용하세요. <button class="btn sm" onclick="App.aiPlanTemplate()">📝 기본 템플릿 채우기</button> <button class="btn sm" onclick="App.aiPlanPromptCopy()">📋 AI 프롬프트 복사</button></div>';
    }
  },
  aiPlanApply(){
    if (!guard('edit')) return;
    const ev = eventById(ui.eventId);
    if (!ev || !ui.aiPlanPending) { toast('적용할 추천글이 없습니다'); return; }
    ev.purpose = ui.aiPlanPending;
    ui.aiPlanPending = '';
    save(); render();
    toast('추천글을 목적 및 취지에 적용했습니다 — 자유롭게 수정하세요');
  },
  aiPlanClose(){
    ui.aiPlanPending = '';
    const b = $('aiPlanBox'); if (b) { b.classList.add('hidden'); b.innerHTML = ''; }
  },
  saveGeminiKey(){
    if (!guard('edit')) return;
    const el = $('geminiKeyInput');
    const v = el ? el.value.trim() : '';
    if (!v) { toast('Gemini API 키를 입력하세요'); return; }
    setGeminiKey(v);
    render();
    toast('Gemini API 키를 이 기기에만 저장했습니다');
  },
  clearGeminiKey(){
    if (!guard('edit')) return;
    setGeminiKey('');
    render();
    toast('저장된 Gemini API 키를 삭제했습니다');
  },
  toggleReqField(id, field){ if (!guard('edit')) return; const r = receiptById(id); if (!r) return; r.requiredFields = r.requiredFields || {}; r.requiredFields[field] = !r.requiredFields[field]; save(); refreshLive(); },
  checkAllReq(id){ if (!guard('edit')) return; const r = receiptById(id); if (!r) return; const req = r.isSimple ? st.rulepack.receipts.requiredSimpleFields : st.rulepack.receipts.requiredCardFields; r.requiredFields = r.requiredFields || {}; req.forEach(f => { r.requiredFields[f] = true; }); save(); render(); },
  addReceiptLine(id){ if (!guard('edit')) return; const r = receiptById(id); if (!r) return; r.lines.push({reason: '일반', item: '', unit: 0, qty: 1}); r.amount = receiptAmountFromLines(r); syncReceiptToLedger(r); save(); render(); },
  delReceiptLine(id, i){ if (!guard('edit')) return; const r = receiptById(id); if (!r) return; r.lines.splice(i, 1); r.amount = receiptAmountFromLines(r); syncReceiptToLedger(r); save(); render(); },
  newReceipt(evId){
    if (!guard('edit')) return;
    const paid = todayStr();
    const r = { id: uid(st, 'r'), eventId: evId, receiptNo: nextReceiptNo(paid), paidDate: paid, merchant: '', amount: 0, payType: '카드결제', receiptKind: '카드', content: '', lines: [{reason: '일반', item: '', unit: 0, qty: 1}], specialNote: '', bankNote: '', receiptDate: '', signedAt: '', signedByRole: '', ledgerEntered: false, isSimple: false, hasSimpleSpecSheet: false, damageFlag: false, hasTransferProof: false, lateFlag: false, requiredFields: {}, photoThumb: '', photoCheck: null, autoNo: true };
    st.receipts.push(r); syncReceiptToLedger(r);
    ui.editingReceipt = r.id; ui.isNewReceipt = r.id; ui.openSteps.add('receipt');
    save(); render();
    if ($('receiptForm')) $('receiptForm').scrollIntoView({block: 'center'});
  },
  editReceipt(id){ if (!guard('edit')) return; ui.editingReceipt = id; ui.isNewReceipt = null; ui.openSteps.add('receipt'); render(); },
  closeReceiptForm(){ ui.editingReceipt = null; ui.isNewReceipt = null; render(); },
  deleteReceipt(id){ if (!guard('delete')) return; removeReceipt(id); if (ui.editingReceipt === id) ui.editingReceipt = null; save(); render(); toast('영수증을 삭제했습니다'); },
  addGroup(docId){ if (!guard('edit')) return; const d = docById(docId); if (!d) return; d.payload.expenseItems.push({vendor: '', content: '', lines: [{reason: '일반', item: '', unit: 0, qty: 1}]}); save(); render(); },
  delGroup(docId, gi){ if (!guard('edit')) return; const d = docById(docId); if (!d) return; d.payload.expenseItems.splice(gi, 1); save(); render(); },
  addLine(docId, gi){ if (!guard('edit')) return; const d = docById(docId); if (!d) return; d.payload.expenseItems[gi].lines.push({reason: '일반', item: '', unit: 0, qty: 1}); save(); render(); },
  delLine(ownerId, gi, li, ent){
    if (!guard('edit')) return;
    if (ent === 'docline') { const d = docById(ownerId); if (d) d.payload.expenseItems[gi].lines.splice(li, 1); }
    else { const r = receiptById(ownerId); if (r) { r.lines.splice(li, 1); r.amount = receiptAmountFromLines(r); syncReceiptToLedger(r); } }
    save(); render();
  },
  buildClosingFromReceipts(docId){
    if (!guard('edit')) return;
    const d = docById(docId); if (!d) return;
    const ev = eventById(d.eventId);
    const rs = st.receipts.filter(r => r.eventId === ev.id).sort((a, b) => (a.paidDate + a.receiptNo).localeCompare(b.paidDate + b.receiptNo));
    d.payload.expenseItems = rs.map(r => ({vendor: r.merchant, content: r.content, lines: deepClone(r.lines || [])}));
    save(); render(); toast('영수증 순서로 결산안을 채웠습니다');
  },
  toggleTask(key){
    if (!guard('edit')) return;
    const t = allTasks().find(x => x.key === key); if (!t) return;
    if (t.manual) { const m = st.tasks.find(x => x.id === key); if (m) m.done = !m.done; }
    else if (t.src) { toast('이미 완료된 할 일입니다'); return; }
    else { if (st.taskDone[key]) delete st.taskDone[key]; else st.taskDone[key] = todayStr(); }
    save(); render();
  },
  addTask(){
    if (!guard('edit')) return;
    const title = $('newTaskTitle') ? $('newTaskTitle').value.trim() : ''; const due = $('newTaskDue') ? $('newTaskDue').value : todayStr();
    if (!title) { toast('할 일 내용을 입력하세요'); return; }
    st.tasks.push({id: uid(st, 't'), title, dueDate: due || todayStr(), done: false, manual: true, eventId: null}); save(); render();
  },
  deleteTask(key){
    if (!guard('edit')) return;
    const before = st.tasks.length;
    st.tasks = st.tasks.filter(t => t.id !== key);
    if (st.tasks.length === before) return;
    delete st.taskDone[key];
    save(); render(); toast('할 일을 삭제했어요');
  },
  openTask(key){
    const t = allTasks().find(x => x.key === key); if (!t || !t.eventId) return;
    ui.tab = 'events'; ui.eventId = t.eventId; if (t.step) ui.openSteps.add(t.step);
    render(); window.scrollTo(0, 0);
  },
  openEventStep(id, step){
    if (!eventById(id)) return;
    ui.tab = 'events'; ui.eventId = id; if (step) ui.openSteps.add(step);
    render();
    const el = document.querySelector('details.step[data-step="' + step + '"]');
    if (el) {
      const y = el.getBoundingClientRect().top + window.pageYOffset - 92;
      try { window.scrollTo({top: y < 0 ? 0 : y, behavior: 'auto'}); } catch (e) { try { window.scrollTo(0, y < 0 ? 0 : y); } catch (e2) {} }
    } else window.scrollTo(0, 0);
  },
  createAudit(){
    if (!guard('edit')) return;
    const rp = st.rulepack, tl = rp.deadlines.audit_timeline, hm = holidayMap(rp);
    const kindId = $('auditKind') ? $('auditKind').value : 'regular';
    const kind = (rp.audit.kinds || []).find(k => k.id === kindId) || {name: '감사'};
    const submitDate = $('auditSubmit') ? $('auditSubmit').value : ''; const start = $('auditStart') ? $('auditStart').value : '13:00';
    if (!submitDate) { toast('자료 제출일을 고르세요'); return; }
    const [sh, sm] = start.split(':').map(Number);
    const endMin = sh * 60 + sm + (Number(rp.deadlines.submission_window_minutes) || 150);
    const submitEnd = pad2(Math.floor(endMin / 60) % 24) + ':' + pad2(endMin % 60);
    const noticeDate = addDays(submitDate, -(Number(tl.noticeBeforeDays) || 7));
    const reviewEnd = addDays(submitDate, (Number(tl.reviewDays) || 2) - 1);
    const hearingDate = addDays(submitDate, Number(tl.hearingOffsetDays) || 2);
    const resultDate = addDays(hearingDate, Number(tl.resultOffsetDays) || 1);
    const objectionDate = addDays(resultDate, 1);
    const transferDue = calcDeadlineDate(addDays(submitDate, -1), {direction: 'before', count: 1}, hm);
    const a = { id: uid(st, 'a'), kind: kindId, name: kind.name, noticeDate, submitDate, submitStart: start, submitEnd, reviewStart: submitDate, reviewEnd, hearingDate, hearingTime: tl.hearingTime || '18:30', resultDate, objectionDate, objectionWindow: tl.objectionWindow || '09:00-20:30', transferDue, result: '', binder: [false, false, false, false, false, false] };
    st.audits.push(a); save(); render(); toast('감사 일정을 만들었습니다');
  },
  deleteAudit(id){ if (!guard('delete')) return; st.audits = st.audits.filter(a => a.id !== id); save(); render(); },
  toggleBinder(id, i){ if (!perm('edit') && !perm('audit')) { guard('edit'); return; } const a = st.audits.find(x => x.id === id); if (!a) return; a.binder = a.binder || []; a.binder[i] = !a.binder[i]; save(); },
  addHoliday(){
    if (!guard('admin')) return;
    const date = $('holDate') ? $('holDate').value : ''; const name = $('holName') ? $('holName').value.trim() : '';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) { toast('날짜를 고르세요'); return; }
    st.rulepack.holidays.manual.push({date, name: name || '수동 휴일'}); save(); render();
  },
  addHolidayLine(){
    if (!guard('admin')) return;
    const line = $('holLine') ? $('holLine').value.trim() : ''; const m = line.match(/^(\d{4}-\d{2}-\d{2})\s*(.*)$/);
    if (!m) { toast('예: 2026-03-02 삼일절 대체휴일'); return; }
    st.rulepack.holidays.manual.push({date: m[1], name: m[2] || '수동 휴일'}); save(); render();
  },
  delHoliday(i){ if (!guard('admin')) return; st.rulepack.holidays.manual.splice(i, 1); save(); render(); },
  addOrg(){ if (!guard('edit')) return; st.org.push({id: uid(st, 'o'), role: '', name: '', contact: '', account: ''}); save(); render(); },
  delOrg(id){ if (!guard('delete')) return; st.org = st.org.filter(o => o.id !== id); save(); render(); },
  onBankBalance(el){ if (!guard('admin')) return; st.settings.bankBalance = el.value === '' ? null : num(el.value); save(); refreshLive(); },
  toggleTheme(){ st.settings.dark = !st.settings.dark; save(); render(); },
  toggleMaskView(){ st.settings.maskView = !st.settings.maskView; save(); render(); },
  forceUpdateApp(){ return forceUpdateApp(); },
  exportJSON(kind){
    if (!guard('admin')) return;
    const payload = kind === 'internal' ? Object.assign({}, st, {_kind: 'internal', _exportedAt: todayStr()}) : Object.assign(maskState(st), {_kind: 'share-masked', _exportedAt: todayStr()});
    download('council_' + kind + '_' + todayStr() + '.json', JSON.stringify(payload, null, 2));
    toast(kind === 'internal' ? '내부 원본 JSON을 내보냈습니다' : '공유용 마스킹본 JSON을 내보냈습니다');
  },
  /* ---------- v1.3.4 1클릭 전체 백업/복원 · 예비 주소 ---------- */
  exportFullBackup(){
    if (!guard('admin')) return null;
    const chk = $('chkBackupCollab');
    const includeCollab = !!(chk && chk.checked);
    const payload = buildFullBackup(includeCollab);
    download('council_backup_full_' + todayStr() + '.json', JSON.stringify(payload, null, 2));
    toast(includeCollab ? '전체 백업을 저장했어요 — 팀 연결 설정 포함' : '전체 백업을 저장했어요 — firebaseConfig·키는 빼고');
    return payload;
  },
  importFullBackup(){ if (!guard('admin')) return; ui.importMode = 'full'; $('fileImport').value = ''; $('fileImport').click(); },
  saveFallbackUrl(){
    if (!guard('admin')) return false;
    const el = $('fallbackUrlInput');
    const v = validateFallbackUrl(el ? el.value : '');
    if (!v.ok) { toast('⚠️ ' + v.error); return false; }
    st.settings.fallbackUrl = v.url;
    save(); render(); updateNetState();
    toast(v.url ? '🌐 예비 주소를 저장했어요' : '예비 주소를 비웠어요');
    return true;
  },
  clearFallbackUrl(){
    if (!guard('admin')) return false;
    st.settings.fallbackUrl = '';
    save(); render(); updateNetState();
    toast('예비 주소를 비웠어요');
    return true;
  },
  probeServer(){ return probePrimaryServer(); },
  refreshServerStatus(){ return refreshServerStatus(); },
  exportRulepack(){
    const rp = st.rulepack;
    download((todayStr().slice(0, 4)) + '_' + (rp.org.department || '학과') + '_규칙팩.json', JSON.stringify(rp, null, 2));
    toast('규칙팩 JSON을 내보냈습니다');
  },
  /* ---------- v1.2.0 전자장부 CSV · 연말 인수인계 · 통장 CSV 대조 ---------- */
  exportCsv(masked){
    if (!guard(masked ? 'view' : 'edit')) return;
    const csv = buildLedgerCsv(!!masked);
    download('council_ledger' + (masked ? '_masked' : '') + '_' + todayStr() + '.csv', csv, 'text/csv');
    toast(masked ? '마스킹 엑셀(CSV)을 내보냈습니다 — 이름·연락처·계좌 비식별' : '전자장부 엑셀(CSV)을 내보냈습니다 (UTF-8 BOM)');
  },
  exportYearend(){
    if (!guard('admin')) return;
    download('council_yearend_2026-2027_' + todayStr() + '.json', JSON.stringify(buildYearendPayload(), null, 2));
    toast('2026~2027 결산+규칙팩 JSON을 내보냈습니다');
  },
  pickBankCsv(){ if (!guard('view')) return; const el = $('bankCsvInput'); if (el) { el.value = ''; el.click(); } },
  handleBankCsvFile(file){
    if (!guard('view')) return;
    const fr = new FileReader();
    fr.onload = () => {
      try {
        let text = new TextDecoder('utf-8').decode(fr.result);
        if (/\uFFFD/.test(text)) { try { text = new TextDecoder('euc-kr').decode(fr.result); } catch (e) {} }
        const parsed = parseBankCsvText(text);
        ui.bankReconFile = file && file.name ? file.name : '';
        ui.bankRecon = reconcileBank(parsed.txs);
        render();
        const c = ui.bankRecon.counts;
        toast('통장 CSV 대조 완료 — 일치 ' + c.match + ' · 금액 차이 ' + c.amount_diff + ' · 통장에만 있음 ' + c.bank_only + ' · 장부에만 있음 ' + c.ledger_only);
      } catch (e) {
        toast('통장 CSV를 읽을 수 없습니다 — ' + String((e && e.message) || e));
      }
    };
    fr.readAsArrayBuffer(file);
  },
  onIncomeDraft(source){
    const elE = $('inExpected'), elW = $('inWarn'), elA = $('inAmount'), elH = $('inHeadcount');
    const elC = $('inCohort'), elY = $('inEntryYear'), elN = $('inDepositor'), elB = $('inBankNote'), elG = $('inGrade');
    if (!elE) return;
    let yy = normEntryYear(elY ? elY.value : '');
    if (source === 'cohort') {
      const cv = elC ? elC.value : '';
      yy = cv ? normEntryYear(cv.replace(/[^0-9]/g, '')) : '';
      if (elY && yy) elY.value = '20' + yy;
    } else if (source === 'entry') {
      if (yy) {
        const ck = yy + '학번';
        if (elC && [...elC.options].some(o => o.value === ck)) elC.value = ck;
        else if (elC) elC.value = '';
      } else if (elC) elC.value = '';
    }
    const cohort = yy ? yy + '학번' : '';
    const hc = Math.max(1, num(elH ? elH.value : 1) || 1);
    const exp = duesExpected(cohort, hc);
    const name = elN ? elN.value.trim() : '';
    if (elG) {
      const g = cohortGrade(cohort);
      const gl = cohort ? gradeLabelFor(cohort) : '';
      elG.textContent = gl ? ('학년 ' + gl) : '학년 —';
      elG.className = 'badge ' + (!gl ? 'gray' : (g > studyYears() ? 'red' : 'blue'));
      elG.setAttribute('data-grade', gl || '');
    }
    if (elB && source !== 'bank') {
      const autoNote = cohort ? (cohort + ' ' + (name || '○○○') + ' 학생회비 납부') : '';
      const prevAuto = elB.dataset.auto || '';
      if (autoNote && (!elB.value.trim() || elB.value === prevAuto)) { elB.value = autoNote; elB.dataset.auto = autoNote; }
      else if (!autoNote && elB.value && elB.value === prevAuto) { elB.value = ''; elB.dataset.auto = ''; }
    } else if (elB && source === 'bank') {
      if (elB.value !== (elB.dataset.auto || '')) elB.dataset.auto = '';
    }
    const structural = (source === 'entry' || source === 'cohort' || source === 'headcount' || source === 'category');
    if (elA) {
      if (structural) { elA.value = exp !== null ? exp : ''; delete elA.dataset.manual; }
      else if (source === 'amount') { elA.dataset.manual = '1'; }
      else if (source !== 'amount' && exp !== null && !elA.dataset.manual && elA.value === '') { elA.value = exp; }
    }
    const amtRaw = elA ? elA.value : '';
    const amt = amtRaw !== '' ? num(amtRaw) : exp;
    if (exp === null) {
      elE.textContent = cohort ? '예상 회비 없음 (규칙팩에 금액 없음)' : '예상 회비 — (입학년도 입력)';
      elE.className = 'badge gray';
      if (elW) elW.classList.add('hidden');
      return;
    }
    elE.textContent = '예상 회비 ' + fmtNum(exp) + '원' + (hc > 1 ? ' (' + cohort + ' × ' + hc + '명)' : ' (' + cohort + ')');
    elE.className = 'badge blue';
    const mismatch = amt !== null && amt !== exp;
    if (elW) {
      elW.classList.toggle('hidden', !mismatch);
      if (mismatch) elW.textContent = '🟡 불일치 — 예상 ' + fmtNum(exp) + '원 / 입력 ' + fmtNum(amt) + '원 (' + (amt > exp ? '+' : '') + fmtNum(amt - exp) + '원)';
    }
  },
  addIncome(){
    if (!guard('edit')) return;
    const date = $('inDate') ? $('inDate').value : todayStr();
    const category = $('inCategory') ? $('inCategory').value : '학생회비';
    let cohort = $('inCohort') ? $('inCohort').value : '';
    if (!cohort && $('inEntryYear')) { const yy = normEntryYear($('inEntryYear').value); if (yy) cohort = yy + '학번'; }
    const hc = Math.max(1, num($('inHeadcount') ? $('inHeadcount').value : 1) || 1);
    const exp = duesExpected(cohort, hc);
    const amtRaw = $('inAmount') ? $('inAmount').value : '';
    const amount = (amtRaw === '' && exp !== null) ? exp : num(amtRaw);
    if (!date) { toast('거래일자를 고르세요'); return; }
    if (!amount || amount <= 0) { toast('거래 금액을 입력하세요'); return; }
    const depositor = $('inDepositor') ? $('inDepositor').value.trim() : '';
    const memo = $('inMemo') ? $('inMemo').value.trim() : '';
    let bankNote = $('inBankNote') ? $('inBankNote').value.trim() : '';
    if (!bankNote) bankNote = cohort ? (cohort + ' ' + (depositor || '○○○') + ' 학생회비 납부') : (category === '학생회비' ? '학생회비' : category);
    const lateFlag = $('inLate') ? $('inLate').checked : false;
    const seq = st.ledger.reduce((m, l) => Math.max(m, Number(l.seq) || 0), 0) + 1;
    const row = { id: uid(st, 'L'), seq, type: '수입', category: category || '수입', date, eventId: null,
      bankNote, amount, receiptNo: '', payType: '', specialNote: memo, lateFlag, lines: [] };
    if (category === '학생회비' || cohort) { row.cohort = cohort; row.headcount = hc; }
    if (depositor) row.depositor = depositor;
    st.ledger.push(row);
    save(); render();
    const mm = duesMismatch(row);
    toast(mm ? ('⚠️ 수입 등록 — 예상 회비 ' + fmtNum(mm.expected) + '원과 ' + (mm.diff > 0 ? '+' : '') + fmtNum(mm.diff) + '원 차이 (🟡)') : '수입을 등록했습니다');
  },
  addCohort(){
    if (!guard('admin')) return;
    const label = $('newCohortLabel') ? $('newCohortLabel').value.trim() : '';
    const amount = $('newCohortAmount') ? num($('newCohortAmount').value) : 0;
    if (!label) { toast('학번 이름을 입력하세요 (예: 27학번)'); return; }
    if (duesMap()[label] !== undefined) { toast('이미 있는 학번입니다'); return; }
    if (!st.rulepack.duesByCohort || typeof st.rulepack.duesByCohort !== 'object') st.rulepack.duesByCohort = {};
    st.rulepack.duesByCohort[label] = amount || 0;
    save(); render(); toast(label + ' 회비를 추가했습니다');
  },
  setCohortAmount(el){
    if (!guard('admin')) return;
    const key = el.dataset.key;
    if (!st.rulepack.duesByCohort || !(key in st.rulepack.duesByCohort)) return;
    st.rulepack.duesByCohort[key] = num(el.value);
    save();
  },
  renameCohort(el){
    if (!guard('admin')) return;
    const oldKey = el.dataset.oldKey;
    const newKey = el.value.trim();
    const map = duesMap();
    if (!newKey) { toast('학번 이름은 비울 수 없습니다'); render(); return; }
    if (newKey === oldKey) return;
    if (map[newKey] !== undefined) { toast('이미 있는 학번 이름입니다'); render(); return; }
    const val = map[oldKey];
    const out = {};
    Object.keys(map).forEach(k => { if (k === oldKey) out[newKey] = val; else out[k] = map[k]; });
    st.rulepack.duesByCohort = out;
    st.ledger.forEach(l => { if (l.cohort === oldKey) l.cohort = newKey; });
    save(); render(); toast(oldKey + ' → ' + newKey);
  },
  delCohort(key){
    if (!guard('admin')) return;
    if (!st.rulepack.duesByCohort || !(key in st.rulepack.duesByCohort)) return;
    delete st.rulepack.duesByCohort[key];
    save(); render(); toast(key + ' 회비 규칙을 삭제했습니다');
  },
  /* ---------- v1.2.0 예산 배분 · 학년도 롤오버 · 특별예산 · 주요 행사 프리셋 ---------- */
  exportBudgetCsv(){
    if (!guard('view')) return;
    download('council_budget_' + todayStr() + '.csv', buildBudgetCsv(), 'text/csv');
    toast('예산 배분표 CSV를 내보냈습니다 (UTF-8 BOM)');
  },
  onSpecialBudget(el){
    if (!guard('admin')) return;
    const i = Number(el.dataset.i), f = el.dataset.sb;
    const arr = st.rulepack.specialBudgets;
    if (!Array.isArray(arr) || !arr[i]) return;
    arr[i][f] = (f === 'count' || f === 'unit') ? num(el.value) : el.value;
    save(); refreshBudgetLive();
  },
  addSpecialBudget(){
    if (!guard('admin')) return;
    if (!Array.isArray(st.rulepack.specialBudgets)) st.rulepack.specialBudgets = [];
    st.rulepack.specialBudgets.push({ id: uid(st, 'sb'), name: '', count: 1, unit: 0 });
    save(); render();
  },
  delSpecialBudget(i){
    if (!guard('admin')) return;
    if (!Array.isArray(st.rulepack.specialBudgets)) return;
    st.rulepack.specialBudgets.splice(i, 1);
    save(); render();
  },
  onStudyYears(el){
    if (!guard('admin')) return;
    const v = Math.max(1, num(el.value) || 1);
    st.rulepack.studyYears = v;
    save(); refreshBudgetLive();
  },
  onFiscalYear(el){
    if (!guard('admin')) return;
    const fy = num(el.value);
    if (!fy || fy < 2000 || fy > 2100) return;
    st.rulepack.fiscalYear = fy;
    ensureFreshmanCohort(fy);
    save(); render();
    toast('기준 학년도 ' + fy + ' — 학년·졸업 제외·신입생 학번이 자동 반영됐습니다');
  },
  onHeadcount(el){
    if (!guard('edit')) return;
    const k = el.dataset.allocHc;
    budgetPlan().headcounts[k] = Math.max(0, num(el.value) || 0);
    save(); refreshBudgetLive();
  },
  onCarryover(el){
    if (!guard('edit')) return;
    budgetPlan().carryover = Math.max(0, num(el.value) || 0);
    save(); refreshBudgetLive();
  },
  onPresetAlloc(el){
    if (!guard('edit')) return;
    const name = el.dataset.presetAlloc;
    const bp = budgetPlan();
    bp.allocations[name] = Math.max(0, num(el.value) || 0);
    const ev = eventForPreset(name);
    if (ev && ev.presetName === name) ev.budgetPlanned = bp.allocations[name];
    save(); refreshBudgetLive();
  },
  addPresetEvent(name){
    if (!guard('edit')) return;
    const pname = String(name || '').trim();
    if (!pname) return;
    if (eventForPreset(pname)) { toast('이미 행사가 있습니다'); render(); return; }
    const today = todayStr();
    const ev = { id: uid(st, 'e'), name: pname, presetName: pname, startDate: today, endDate: today, place: '', audience: '', kind: '단발',
      budgetPlanned: Number(budgetPlan().allocations[pname]) || 0, progressPct: 0, purpose: '', noticeDeadline: '', noticeContact: '',
      periodText: today.slice(0, 7).replace('-', '.'), status: '진행', createdAt: today, updatedAt: today };
    st.events.push(ev);
    ['기획안', '예산안', '결산안', '결과보고서'].forEach(kind => {
      st.docs.push({ id: uid(st, 'd'), eventId: ev.id, kind, status: '승인전', submittedAt: '', approvedAt: '', writerRole: st.rulepack.approvers.writerRoles[0], approverRole: st.rulepack.approvers.defaultApproverRole,
        payload: (kind === '예산안' || kind === '결산안') ? { incomeItems: [], expenseItems: [] } : (kind === '결과보고서' ? { photosEvent: 0, photosItems: 0 } : {}), photosEvent: 0, photosItems: 0 });
    });
    save(); render(); toast('"' + pname + '" 행사를 추가했습니다 — 기한·할 일이 자동으로 생겼습니다');
  },
  openPresetEvent(name){
    const ev = eventForPreset(String(name || ''));
    if (!ev) { toast('행사를 찾지 못했습니다'); return; }
    this.openEvent(ev.id);
  },
  addPresetEventName(){
    if (!guard('admin')) return;
    const el = $('newPresetName');
    const v = el ? el.value.trim() : '';
    if (!v) { toast('행사 이름을 입력하세요'); return; }
    if (!Array.isArray(st.rulepack.presetEvents)) st.rulepack.presetEvents = [];
    if (st.rulepack.presetEvents.indexOf(v) >= 0) { toast('이미 있는 행사입니다'); return; }
    st.rulepack.presetEvents.push(v);
    save(); render();
  },
  renamePresetEvent(el){
    if (!guard('admin')) return;
    const oldN = el.dataset.oldName;
    const newN = el.value.trim();
    if (!newN || newN === oldN) return;
    const arr = Array.isArray(st.rulepack.presetEvents) ? st.rulepack.presetEvents : [];
    if (arr.indexOf(newN) >= 0) { toast('이미 있는 행사 이름입니다'); render(); return; }
    const idx = arr.indexOf(oldN);
    if (idx < 0) return;
    arr[idx] = newN;
    const bp = budgetPlan();
    if (oldN in bp.allocations) { bp.allocations[newN] = bp.allocations[oldN]; delete bp.allocations[oldN]; }
    st.events.forEach(e => { if (e.presetName === oldN) e.presetName = newN; });
    save(); render();
  },
  delPresetEvent(i){
    if (!guard('admin')) return;
    const arr = Array.isArray(st.rulepack.presetEvents) ? st.rulepack.presetEvents : [];
    arr.splice(i, 1);
    save(); render();
  },
  importRulepack(){ if (!guard('admin')) return; ui.importMode = 'rulepack'; $('fileImport').value = ''; $('fileImport').click(); },
  importJSON(){ if (!guard('admin')) return; ui.importMode = 'restore'; $('fileImport').value = ''; $('fileImport').click(); },
  handleImportFile(file){
    if (!guard('admin')) return;
    const fr = new FileReader();
    fr.onload = () => {
      try {
        const j = JSON.parse(fr.result);
        if (ui.importMode === 'rulepack') {
          st.rulepack = deepMerge(deepClone(DEFAULT_RULEPACK), j);
          save(); render(); toast('규칙팩을 가져왔습니다');
        } else if (ui.importMode === 'full' || (j && j.schema === BACKUP_SCHEMA && j.kind === 'full-backup')) {
          restoreFullBackup(j);
          toast('백업을 복원했어요 — 행사·장부·회비·할일 그대로');
        } else {
          if (j && j.state) applySample(j);
          else { st = normalizeState(j); save(); render(); }
          toast('JSON을 복원했습니다');
        }
      } catch (e) { toast('JSON을 읽을 수 없습니다'); }
    };
    fr.readAsText(file);
  },
  resetRulepack(){ if (!guard('admin')) return; st.rulepack = deepClone(DEFAULT_RULEPACK); save(); render(); toast('기본 규칙팩으로 되돌렸습니다'); },
  resetAll(){ if (!guard('admin')) return; st = freshState(); ui.tab = 'events'; ui.eventId = null; ui.editingReceipt = null; ui.bankRecon = null; ui.bankReconFile = ''; try { localStorage.removeItem(STORAGE_KEY); } catch (e) {} save(); render(); },
  pickPhoto(rcId){ return this.pickPhotoSlot(rcId, 1); },
  pickPhotoSlot(rcId, slot){ if (!guard('edit')) return; ui.photoTarget = rcId; ui.photoSlot = slot === 2 ? 2 : 1; $('photoInput').value = ''; $('photoInput').click(); },
  handlePhotoFile(file){
    if (!guard('edit')) return;
    const rcId = ui.photoTarget; const r = receiptById(rcId); if (!r) return;
    const slot = ui.photoSlot === 2 ? 2 : 1;
    const fr = new FileReader();
    fr.onload = () => { const img = new Image(); img.onload = () => {
      const res = analyzePhoto(img);
      if (slot === 2) { r.photo2Thumb = res.thumb; r.photo2Check = {blur: res.blur, edge: res.edge, variance: res.variance}; }
      else { r.photoThumb = res.thumb; r.photoCheck = {blur: res.blur, edge: res.edge, variance: res.variance}; }
      save(); render();
      toast((slot === 2 ? '보조 증빙 사진 — ' : '') + (res.edge ? '🔴 잘림 — 다시 촬영' : res.blur ? '🟡 흐림 — 전자영수증 추가 첨부 권장' : '🟢 사진 상태 양호'));
      if (slot === 1 && collabActive()) { try { uploadReceiptPhoto(rcId, compressPhotoDataUrl(img)); } catch (e) {} }
    }; img.src = fr.result; };
    fr.readAsDataURL(file);
  },
  openPrint(rcId){ ui.printReceipt = rcId; renderPrint(); },
  openPrintChooser(){ if (!st.receipts.length) { toast('인쇄할 영수증이 없어요'); return; } ui.modal = 'printChooser'; renderModal(); },
  pickPrintReceipt(rcId){ ui.modal = null; renderModal(); this.openPrint(rcId); },
  closePrint(){ ui.printReceipt = null; renderPrint(); },
  doPrint(){ window.print(); },

  /* ---------- v1.1.0 팀 공유 동작 ---------- */
  addAuditComment(){
    if (!guard('comment')) return;
    const ta = $('auditCommentText'); const text = ta ? ta.value.trim() : '';
    if (!text) { toast('감사 의견을 입력하세요'); return; }
    if (!Array.isArray(st.comments)) st.comments = [];
    const c = collabState(); const rm = roleMeta();
    st.comments.push({ id: uid(st, 'cm'), eventId: '__audit__', text, author: c.email || st.settings.deviceName || '이 기기', authorUid: c.uid || '', role: currentRole(), roleLabel: rm.label, createdAt: nowStamp() });
    logAudit('감사 의견', text.slice(0, 40));
    save(); render(); toast('감사 의견을 남겼습니다');
  },
  addComment(evId){
    if (!guard('comment')) return;
    const ta = $('newCommentText'); const text = ta ? ta.value.trim() : '';
    if (!text) { toast('코멘트 내용을 입력하세요'); return; }
    if (!Array.isArray(st.comments)) st.comments = [];
    const c = collabState(); const rm = roleMeta();
    st.comments.push({ id: uid(st, 'cm'), eventId: evId, text, author: c.email || st.settings.deviceName || '이 기기', authorUid: c.uid || '', role: currentRole(), roleLabel: rm.label, createdAt: nowStamp() });
    logAudit('코멘트', text.slice(0, 40));
    save(); render(); toast('코멘트를 남겼습니다');
  },
  collabSimulate(role){
    const c = collabState();
    const r = String(role || '');
    if (r && !ROLE_META[r] && !presetByKey(r)) return;
    if (collabActive() && c.uid) { toast('실제 팀에 연결된 동안에는 역할 미리보기를 바꿀 수 없습니다'); return; }
    c.sim = r;
    logAudit(r ? '역할 미리보기' : '미리보기 해제', r ? roleMeta(r).label : '');
    save({remote: true});
    render();
    toast(r ? '역할 미리보기: ' + roleMeta(r).label : '역할 미리보기 해제 — 로컬 전용');
  },
  collabToggleAutoMask(){ const c = collabState(); c.autoMask = c.autoMask === false; save({remote: true}); render(); toast(c.autoMask ? '읽기 전용 민감정보 자동 마스킹을 켰습니다' : '읽기 전용 자동 마스킹을 껐습니다'); },
  async collabConnect(){
    const c = collabState();
    const showErr = (msg) => { const el = $('collabError'); if (el) { el.textContent = '⚠️ ' + msg; el.classList.remove('hidden'); } toast(msg); };
    const el0 = $('collabError'); if (el0) { el0.classList.add('hidden'); el0.textContent = ''; }
    const raw = $('collabConfigInput') ? $('collabConfigInput').value : '';
    const orgInput = $('collabOrgIdInput') ? $('collabOrgIdInput').value.trim() : '';
    const orgName = $('collabOrgNameInput') ? $('collabOrgNameInput').value.trim() : '';
    let cfg;
    try { cfg = parseFirebaseConfig(raw); } catch (e) { showErr(e.message); return; }
    const orgId = sanitizeOrgId(orgInput || cfg.projectId);
    if (!/^[a-z0-9][a-z0-9\-_]{2,39}$/.test(orgId)) { showErr('팀 ID는 영문 소문자·숫자·하이픈(-)으로 3~40자로 입력하세요 (예: localcreator-council).'); return; }
    c.config = cfg; c.orgId = orgId; c.orgName = orgName || c.orgName || orgId; c.configured = true; c.status = 'connecting'; c.statusMsg = 'Firebase 연결 중…'; c.sim = ''; c.cloudEmpty = false; c.joinFromLink = ''; c.invites = []; c.invitePresetKey = ''; c.inviteRoleLabel = '';
    if (!c.inviteCode) c.inviteCode = genInviteCode();
    ui.openFolds.add('collab');
    save({remote: true}); render();
    try {
      await ensureAuthAndStart();
    } catch (e) {
      c.configured = false; c.status = 'local'; c.statusMsg = '';
      save({remote: true}); render();
      showErr('Firebase에 연결하지 못했습니다 — 인터넷 연결과 firebaseConfig를 확인하세요 (' + String((e && e.message) || e).slice(0, 100) + ')');
    }
  },
  async collabDisconnect(){
    const c = collabState();
    try { if (collabRt.sdk && collabRt.auth) await collabRt.sdk.signOut(collabRt.auth); } catch (e) {}
    collabUnsubscribeAll();
    try { if (collabRt.app && collabRt.sdk && collabRt.sdk.deleteApp) await collabRt.sdk.deleteApp(collabRt.app); } catch (e) {}
    collabRt.app = null; collabRt.auth = null; collabRt.db = null; collabRt.orgId = ''; collabRt.lastPushed = {};
    c.configured = false; c.config = null; c.uid = ''; c.email = ''; c.role = ''; c.roleName = ''; c.roleLabel = ''; c.presetKey = ''; c.canAudit = false; c.maskSensitive = false; c.invitePresetKey = ''; c.inviteRoleLabel = ''; c.invites = []; c.status = 'local'; c.statusMsg = ''; c.members = []; c.sim = ''; c.cloudEmpty = false;
    save({remote: true}); render(); toast('연결 해제 — 로컬 전용으로 돌아갔습니다');
  },
  collabRefresh(){ const c = collabState(); toast(collabActive() ? ('연결 상태: ' + (c.statusMsg || syncChip().text)) : 'Firebase에 연결되어 있지 않습니다 (로컬 전용)'); render(); },
  async collabSignInEmail(){ await this._collabEmailAuth(false); },
  async collabSignUpEmail(){ await this._collabEmailAuth(true); },
  async _collabEmailAuth(signUp){
    if (!collabRt.auth || !collabRt.sdk) { toast('먼저 [🔌 Firebase 연결]을 누르세요'); return; }
    const email = $('collabEmail') ? $('collabEmail').value.trim() : '';
    const pw = $('collabPassword') ? $('collabPassword').value : '';
    const c = collabState(); c.enteredInvite = $('collabInviteInput') ? $('collabInviteInput').value.trim() : '';
    if (!email || !pw) { toast('이메일과 비밀번호를 입력하세요'); return; }
    try {
      if (signUp) await collabRt.sdk.createUserWithEmailAndPassword(collabRt.auth, email, pw);
      else await collabRt.sdk.signInWithEmailAndPassword(collabRt.auth, email, pw);
    } catch (e) { toast((signUp ? '계정 만들기 실패: ' : '로그인 실패: ') + String((e && e.code) || (e && e.message) || e)); }
  },
  async collabSignInGoogle(){
    if (!collabRt.auth || !collabRt.sdk) { toast('먼저 [🔌 Firebase 연결]을 누르세요'); return; }
    const c = collabState(); c.enteredInvite = $('collabInviteInput') ? $('collabInviteInput').value.trim() : '';
    try { await collabRt.sdk.signInWithPopup(collabRt.auth, new collabRt.sdk.GoogleAuthProvider()); }
    catch (e) { toast('Google 로그인 실패: ' + String((e && e.code) || (e && e.message) || e)); }
  },
  async collabSignOut(){
    try { if (collabRt.sdk && collabRt.auth) await collabRt.sdk.signOut(collabRt.auth); } catch (e) {}
    collabUnsubscribeAll();
    const c = collabState(); c.uid = ''; c.email = ''; c.role = ''; c.roleName = ''; c.roleLabel = ''; c.presetKey = ''; c.canAudit = false; c.maskSensitive = false; c.invites = []; c.status = c.configured ? 'need_login' : 'local'; c.statusMsg = '';
    save({remote: true}); render(); toast('로그아웃했습니다');
  },
  async collabCopyInvite(){
    const c = collabState(); if (!c.orgId) { toast('먼저 Firebase에 연결해 팀 ID를 만드세요'); return; }
    const text = inviteLink(c.orgId, c.inviteCode);
    const ok = await copyToClipboard(text);
    toast(ok ? '원클릭 초대 링크를 복사했습니다 — 팀원은 링크만 누르면 자동 연결됩니다' : '복사 실패 — 길게 눌러 복사하세요');
  },
  async collabMigrate(){
    if (!guard('admin')) return;
    const c = collabState();
    if (!collabActive() || !collabRt.db || !collabRt.sdk) { toast('Firebase 연결·로그인 후 첫 업로드를 할 수 있습니다'); return; }
    try {
      const sdk = collabRt.sdk, db = collabRt.db, orgId = c.orgId;
      const cols = ['events','docs','receipts','ledger','audits','org','comments','todos'];
      for (const col of cols) {
        const list = col === 'todos' ? st.tasks.filter(t => t.manual !== false).map(t => ({id: t.id, title: t.title, dueDate: t.dueDate, done: !!t.done, manual: true, eventId: t.eventId || null})) : (st[col] || []);
        for (const item of list) await sdk.setDoc(sdk.doc(db, orgDocPath(orgId), col, item.id), JSON.parse(JSON.stringify(item)), {merge: true});
        collabRt.lastPushed[col] = mapJson(list);
      }
      await sdk.setDoc(sdk.doc(db, orgDocPath(orgId), 'rulepack', 'current'), { rulepack: st.rulepack, rev: Date.now(), by: c.email, at: nowStamp() });
      collabRt.lastPushed.rulepack = JSON.stringify(st.rulepack);
      const meta = metaPayload(); await sdk.setDoc(sdk.doc(db, orgDocPath(orgId), 'meta', 'settings'), meta); collabRt.lastPushed.meta = JSON.stringify(meta);
      c.migratedAt = nowStamp(); c.cloudEmpty = false;
      logAudit('첫 업로드', '로컬 데이터 → 클라우드 (' + st.events.length + '개 행사)');
      save(); render(); toast('로컬 데이터를 클라우드로 올렸습니다');
    } catch (e) { handleCollabError(e, '첫 업로드 실패'); }
  },
  async collabSaveMember(uidStr){
    if (!guard('admin')) return;
    const c = collabState();
    const sel = document.querySelector('[data-member-role="' + uidStr + '"]');
    const nm = document.querySelector('[data-member-name="' + uidStr + '"]');
    const selKey = sel ? sel.value : '';
    const roleName = nm ? nm.value.trim() : '';
    // v1.2.4: 선택값 = 직위 프리셋 key (커스텀 직위 포함)
    const p = presetByKey(selKey) || (ROLE_META[selKey] ? resolvePreset(selKey, selKey) : null);
    if (!p) { toast('역할을 고르세요'); return; }
    const role = memberRoleValueForPreset(p);
    const patch = { role: role, roleLabel: p.label, presetKey: p.key, canAudit: !!p.canAudit, maskSensitive: !!p.maskSensitive, roleName: roleName };
    const m = (c.members || []).find(x => x.uid === uidStr);
    if (m) { m.role = role; m.roleName = roleName; m.roleLabel = p.label; m.presetKey = p.key; m.canAudit = !!p.canAudit; m.maskSensitive = !!p.maskSensitive; c.members = c.members.map(x => x.uid === uidStr ? Object.assign({}, x, patch) : x); }
    logAudit('역할 변경', (m && m.email ? m.email : uidStr) + ' → ' + p.label + ' (' + roleInvitePermText(p) + ')' + (roleName ? ' · ' + roleName : ''));
    if (collabActive() && collabRt.db && collabRt.sdk && c.status === 'online') {
      try { await collabRt.sdk.setDoc(collabRt.sdk.doc(collabRt.db, orgDocPath(c.orgId), 'members', uidStr), Object.assign({ status: 'active' }, patch), { merge: true }); }
      catch (e) { handleCollabError(e, '역할 저장 실패'); return; }
    }
    save(); render(); toast('역할을 저장했습니다');
  },
  /* ---------- v1.2.4 직위 지정 초대 ---------- */
  selectInviteRole(key){
    if (!guard('admin')) return;
    const k = String(key || '');
    if (k === 'admin' || k === 'president') { toast('회장 직위는 초대 링크로 자동 부여할 수 없습니다'); return; }
    const p = presetByKey(k);
    if (!p) return;
    ui.inviteRoleKey = k;
    render();
  },
  async createRoleInvite(){
    if (!guard('admin')) return;
    const c = collabState();
    const selKey = inviteRoleSelectedKey();
    const p = presetByKey(selKey);
    if (!p || p.key === 'admin') { toast('회장 직위는 초대 링크로 자동 부여할 수 없습니다'); return; }
    if (!c.configured || !c.config || !c.orgId || !inviteStoreReady()) {
      setRoleNote('roleInviteNote', '로컬 전용 모드 또는 Firebase 미연결 상태예요 — ① firebaseConfig 를 붙여넣고 [🔌 Firebase 연결] 후 로그인하면 직위 초대 링크를 만들 수 있어요.', true);
      toast('로컬 전용 모드 — Firebase 팀 연결 후 직위 초대 링크를 만들 수 있어요');
      return;
    }
    if (INVITE_ROLE_GRADES.indexOf(p.permissionRole) < 0) { toast('이 직위는 초대 링크로 만들 수 없습니다'); return; }
    let code = '';
    const existing = (c.invites || []).map(x => x.code);
    for (let i = 0; i < 6; i++) { const t = genInviteCode(); if (existing.indexOf(t) < 0 && t !== String(c.inviteCode || '').toUpperCase()) { code = t; break; } }
    if (!code) code = genInviteCode();
    // 권한은 '권한 등급(editor|viewer|pending)'으로만 저장 — admin(회장)은 절대 초대 불가
    const doc = { code: code, role: p.permissionRole, roleLabel: p.label, presetKey: p.key, canAudit: !!p.canAudit, maskSensitive: !!p.maskSensitive, createdBy: c.uid || c.email || adminLabel(), createdAt: nowStamp(), active: true };
    try { await inviteStore().save(c.orgId, code, doc); }
    catch (e) { handleCollabError(e, '직위 초대를 만들지 못했습니다'); return; }
    const inv = normalizeInviteDoc(doc);
    c.invites = (c.invites || []).filter(x => x.code !== code);
    c.invites.push(inv);
    logAudit('직위 초대 생성', '[' + p.label + '] ' + code);
    const link = roleInviteLinkFor(inv);
    const okCopy = await copyToClipboard(link);
    save({remote: true}); render();
    toast(okCopy ? ('🎉 [' + p.label + '] 직위 초대 링크를 만들고 복사했어요 — 링크만 누르면 바로 그 직위로 시작합니다') : ('🎉 [' + p.label + '] 초대를 만들었어요 — 아래 [📋 링크 복사]를 눌러 주세요'));
  },
  async copyRoleInvite(code){
    const inv = (collabState().invites || []).find(x => x.code === code);
    if (!inv) return;
    const ok = await copyToClipboard(roleInviteLinkFor(inv));
    toast(ok ? ('[' + (inv.roleLabel || inv.code) + '] 초대 링크를 복사했습니다') : '복사 실패 — 길게 눌러 복사하세요');
  },
  async cancelRoleInvite(code){
    if (!guard('admin')) return;
    const c = collabState();
    const inv = (c.invites || []).find(x => x.code === code);
    if (!inv) return;
    try { await inviteStore().update(c.orgId, code, { active: false, cancelledAt: nowStamp(), cancelledBy: c.uid || c.email || '' }); }
    catch (e) { handleCollabError(e, '초대 취소 실패'); return; }
    c.invites = (c.invites || []).filter(x => x.code !== code);
    logAudit('초대 취소', '[' + (inv.roleLabel || inv.role) + '] ' + code);
    save({remote: true}); render();
    toast('초대를 취소(비활성화)했습니다 — 이 링크로는 더 이상 가입되지 않아요');
  },
  loadInvites(){ return loadInvites(); },
  /* ---------- v1.3.0 승인번호 6자리 초간단 입장 · 초대장 만들기 ---------- */
  onPinJoinNameInput(el){ collabState().pinDraftName = String((el && el.value) || '').slice(0, 20); },
  onPinJoinCodeInput(el){
    const digits = String((el && el.value) || '').replace(/[^0-9]/g, '').slice(0, 6);
    if (el && el.value !== digits) el.value = digits;
    collabState().pinDraftCode = digits;
  },
  async pinJoin(){
    const c = collabState();
    const nameEl = $('pinJoinName'), codeEl = $('pinJoinCode');
    const name = String(nameEl ? nameEl.value : '').trim().slice(0, 20);
    const pin = String(codeEl ? codeEl.value : '').replace(/[^0-9]/g, '').slice(0, 6);
    c.pinDraftName = name; c.pinDraftCode = pin;
    if (!name) { showPinJoinError('이름을 입력해 주세요 (예: 김민수)'); if (nameEl) nameEl.focus(); return; }
    if (!isPinCode(pin)) { showPinJoinError('승인번호 6자리 숫자를 입력해 주세요.'); if (codeEl) codeEl.focus(); return; }
    if (!c.configured || !c.config || !c.orgId) {
      showPinJoinError('카톡으로 받은 초대장 링크를 한 번 먼저 눌러 주세요. 링크를 누르면 승인번호가 자동으로 채워져요.' + (canAdmin() ? ' (회장님이시면 아래 ⚙️ 고급 설정 (회장님·개발자용)에서 Firebase를 먼저 연결해 주세요.)' : ''));
      return;
    }
    c.displayName = name; c.enteredInvite = pin; c.authMode = 'anon'; c.pinJoinError = '';
    pinJoining = true;
    save({remote: true}); render();
    try {
      await startAnonPinJoin();
    } catch (e) {
      handlePinAuthError(e);
    }
  },
  selectPinInviteChip(key){
    if (!guard('admin')) return;
    const k = String(key || '');
    const p = presetByKey(k);
    if (!p || p.key === 'admin' || p.permissionRole === 'pending') { toast('회장 직위는 승인번호로 초대할 수 없어요'); return; }
    const s = pinInviteState();
    s.presetKey = k; s.label = p.label; s.perm = pinPermValueForPreset(p);
    render();
  },
  onPinInviteLabelInput(el){
    const s = pinInviteState();
    const v = String((el && el.value) || '').slice(0, 20);
    s.label = v;
    const p = pinInviteChips().find(x => x.label === v.trim());
    if (p) {
      s.presetKey = p.key; s.perm = pinPermValueForPreset(p);
      const sel = $('invitePermSelect'); if (sel) sel.value = s.perm;
      document.querySelectorAll('#pinInviteChips [data-pin-role]').forEach(b => {
        const on = b.dataset.pinRole === p.key;
        b.classList.toggle('primary', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
  },
  onPinInvitePermChange(el){ pinInviteState().perm = String((el && el.value) || 'viewer'); },
  async createPinInvite(){
    if (!guard('admin')) return;
    const c = collabState();
    const s = pinInviteState();
    const labelEl = $('inviteLabelInput');
    const label = String((labelEl ? labelEl.value : s.label) || '').trim().slice(0, 20);
    const permEl = $('invitePermSelect');
    const permVal = permEl ? permEl.value : s.perm;
    s.label = label; s.perm = permVal;
    if (!inviteStoreReady()) {
      setRoleNote('pinInviteLocalNote', '먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요.', true);
      toast('먼저 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요');
      return;
    }
    if (!label) { setRoleNote('pinInviteError', '직위 이름을 고르거나 입력해 주세요 (예: 총무부장, 홍보부장, 서기).', true); toast('직위를 고르거나 입력하세요'); return; }
    const all = rolePresets();
    const adminP = adminPreset();
    const adminName = (adminP && adminP.label) || '회장';
    if (label === adminName) { setRoleNote('pinInviteError', '⚠️ ' + adminName + '(관리자) 직위는 승인번호로 초대할 수 없어요. 다른 직위 이름을 입력해 주세요.', true); toast('회장(관리자) 직위는 승인번호로 초대할 수 없어요 — 다른 직위 이름을 입력해 주세요'); return; }
    const pendingP = all.find(p => p.key === 'pending');
    if (pendingP && label === pendingP.label) { setRoleNote('pinInviteError', '⚠️ 승인대기 직위는 승인번호 초대에 쓸 수 없어요. 다른 직위 이름을 입력해 주세요.', true); toast('승인대기 직위는 승인번호 초대에 쓸 수 없어요'); return; }
    // 1) 기존 직위(프리셋) 이름과 같으면 그 직위 사용 · 없으면 새 직위로 자동 추가
    const f = pinPermFields(permVal);
    let preset = null;
    for (let i = 0; i < all.length; i++) { if (all[i].key !== 'admin' && all[i].permissionRole !== 'pending' && all[i].label === label) { preset = all[i]; break; } }
    let autoAdded = false;
    if (!preset) {
      let seq = 0, key = '';
      do { seq++; key = 'r_' + (Date.now().toString(36) + seq + Math.random().toString(36).slice(2, 4)).slice(-12); } while (presetByKey(key));
      preset = { key: key, label: label, permissionRole: f.role, canAudit: f.canAudit, maskSensitive: f.maskSensitive, builtin: false };
      const idx = all.findIndex(x => x.key === 'pending');
      if (idx >= 0) all.splice(idx, 0, preset); else all.push(preset);
      autoAdded = true;
      syncRolePresetsToRemote();
    }
    const pin = genPinCode((c.invites || []).filter(i => i && i.active !== false).map(i => i.code).concat([c.inviteCode || '']));
    // v1.3.3: 1줄 짧은 링크 — is.gd JSON API(CORS 실측). 실패·오프라인·6초 시간 초과 시 null → 기존 긴 링크(#cfg=)로 자동 폴백
    if (pinInviteBusy) return;
    pinInviteBusy = true; render();
    let shortUrl = '';
    try { shortUrl = (await shortenInviteUrl(pinInviteLink(c.orgId, pin))) || ''; } catch (e) { shortUrl = ''; }
    const doc = { code: pin, role: f.role, roleLabel: label, presetKey: preset.key, canAudit: f.canAudit, maskSensitive: f.maskSensitive, createdBy: c.uid || c.email || adminLabel(), createdAt: nowStamp(), active: true };
    if (shortUrl) doc.shortUrl = shortUrl; // invites/{pin}.shortUrl 선택 저장(firestore.rules inviteValid 는 추가 필드 허용)
    try { await inviteStore().save(c.orgId, pin, doc); }
    catch (e) { pinInviteBusy = false; render(); handleCollabError(e, '초대장을 만들지 못했습니다'); return; }
    if (shortUrl) cacheInviteShortLink(pin, shortUrl);
    const inv = normalizeInviteDoc(doc);
    c.invites = (c.invites || []).filter(x => x.code !== pin);
    c.invites.push(inv);
    logAudit(autoAdded ? '직위 추가' : '승인번호 초대 생성', (autoAdded ? label + ' (' + roleInvitePermText(preset) + ') · ' : '') + '[' + label + '] ' + pin);
    const text = pinInviteMessage(inv, shortUrl);
    ui.lastPinInvite = { code: pin, label: label, text: text, shortUrl: shortUrl };
    pinInviteBusy = false;
    const okCopy = await copyToClipboard(text);
    save({remote: true}); render();
    const newMsg = autoAdded ? ('새 직위 [' + label + ']이(가) 자동 추가되고 승인번호 ' + pin + '이 만들어졌어요!' + (okCopy ? ' (초대장 복사됨)' : '')) : ('🎉 [' + label + '] 승인번호 ' + pin + ' 초대장을 만들고 복사했어요 — 카톡에 붙여넣으세요');
    toast(okCopy || autoAdded ? newMsg : ('🎉 [' + label + '] 승인번호 ' + pin + ' 초대장을 만들었어요 — [📋 복사]를 눌러 주세요'));
  },
  async copyPinInvite(code){
    const c = collabState();
    const inv = (c.invites || []).find(x => x.code === code);
    if (!inv) { toast('초대장을 찾을 수 없습니다'); return; }
    // v1.3.3: 이미 만든 단축 링크(inv.shortUrl · c.shortLinks 캐시)는 서비스 다시 호출 없이 그대로 재사용
    let shortUrl = inviteShortLinkOf(inv);
    let gained = false;
    if (!shortUrl) {
      const r = await ensureInviteShortUrl(inv);
      shortUrl = r.shortUrl || '';
      gained = !!shortUrl && !r.cached;
    }
    const text = pinInviteMessage(inv, shortUrl);
    if (ui.lastPinInvite && ui.lastPinInvite.code === code) {
      ui.lastPinInvite.text = text; ui.lastPinInvite.shortUrl = shortUrl;
    }
    const ok = await copyToClipboard(text);
    if (gained) { save({remote: true}); render(); } // 목록의 1줄 단축 링크 표시·폴백 안내 갱신
    toast(ok ? ('[' + (inv.roleLabel || inv.code) + '] 승인번호 ' + inv.code + ' 초대장을 복사했습니다') : '복사 실패 — 길게 눌러 복사하세요');
  },
  async cancelPinInvite(code){
    if (!guard('admin')) return;
    const c = collabState();
    const inv = (c.invites || []).find(x => x.code === code);
    if (!inv) return;
    try { await inviteStore().update(c.orgId, code, { active: false, cancelledAt: nowStamp(), cancelledBy: c.uid || c.email || '' }); }
    catch (e) { handleCollabError(e, '승인번호 취소 실패'); return; }
    c.invites = (c.invites || []).filter(x => x.code !== code);
    if (ui.lastPinInvite && ui.lastPinInvite.code === code) ui.lastPinInvite = null;
    logAudit('승인번호 취소', '[' + (inv.roleLabel || inv.role) + '] ' + code);
    save({remote: true}); render();
    toast('승인번호 ' + code + '를 취소했습니다 — 이 번호로는 더 이상 시작할 수 없어요');
  },
  /* ---------- v1.3.2 👥 팀원 관리 — 직책+권한 한 번에 변경 (updateDoc) ---------- */
  onTeamLabelInput(el){
    const uid = el && el.dataset ? el.dataset.tmLabel : '';
    if (!uid) return;
    const v = String(el.value || '').trim();
    const p = rolePresets().find(x => x.label === v);
    if (!p) return;
    const sel = document.querySelector('[data-tm-perm="' + uid + '"]');
    if (!sel || sel.disabled) return;
    sel.value = (p.key === 'admin') ? 'admin' : pinPermValueForPreset(p);
  },
  onTeamPermChange(el){
    const uid = el && el.dataset ? el.dataset.tmPerm : '';
    if (!uid) return;
    const labelEl = document.querySelector('[data-tm-label="' + uid + '"]');
    if (labelEl && labelEl.readOnly) return;
    const row = el.closest ? el.closest('.tm-row') : null;
    if (row) row.classList.remove('tm-dirty');
  },
  async saveTeamMember(uidStr){
    if (!guard('admin')) return;
    const c = collabState();
    const uid = String(uidStr || '');
    const m = (c.members || []).find(x => x.uid === uid);
    if (!m) { toast('팀원 정보를 찾을 수 없습니다 — 잠시 후 다시 시도해 주세요'); return; }
    const labelEl = document.querySelector('[data-tm-label="' + uid + '"]');
    const permEl = document.querySelector('[data-tm-perm="' + uid + '"]');
    const permVal = permEl ? String(permEl.value || 'viewer') : 'viewer';
    let label = String(labelEl ? labelEl.value : '').trim().slice(0, 20);
    const isSelf = !!(c.uid && uid === c.uid);
    const wasAdmin = memberRoleKey(m) === 'admin' || m.role === 'admin' || m.role === 'president';
    // 안전장치: 회장 본인을 스스로 강등·삭제하는 실수 차단
    if (isSelf && wasAdmin && permVal !== 'admin') {
      toast('👑 회장님 본인은 권한을 내릴 수 없어요 — 다른 팀원을 먼저 회장 (관리자)으로 바꾼 뒤에 변경해 주세요');
      if (permEl) permEl.value = 'admin';
      return;
    }
    if (permVal === 'admin') {
      // 회장 (관리자) 권한 = 직책도 회장(관리자) 프리셋으로 (회장 프리셋 이름은 직위 관리에서 바꾼 그대로)
      label = adminLabel();
    }
    if (!label) { toast('직책 이름을 입력해 주세요'); if (labelEl) labelEl.focus(); return; }
    const f = teamPermFields(permVal);
    const list = rolePresets();
    let preset = null;
    for (let i = 0; i < list.length; i++) { if (list[i].label === label) { preset = list[i]; break; } }
    if (permVal !== 'admin' && preset && preset.key === 'admin') {
      toast('회장 (관리자) 직책은 회장 (관리자) 권한으로만 둘 수 있어요 — 다른 직책을 입력하거나 권한을 [회장 (관리자)]로 골라 주세요');
      if (permEl) permEl.value = 'admin';
      return;
    }
    if (permVal === 'admin') preset = adminPreset();
    let autoAdded = false;
    if (!preset) {
      let seq = 0, key = '';
      do { seq++; key = 'r_' + (Date.now().toString(36) + seq + Math.random().toString(36).slice(2, 4)).slice(-12); } while (presetByKey(key));
      preset = { key: key, label: label, permissionRole: f.role === 'editor' ? 'editor' : 'viewer', canAudit: f.canAudit, maskSensitive: f.maskSensitive, builtin: false };
      const idx = list.findIndex(x => x.key === 'pending');
      if (idx >= 0) list.splice(idx, 0, preset); else list.push(preset);
      autoAdded = true;
    }
    const patch = { role: f.role, roleLabel: label, roleName: label, presetKey: preset.key, canAudit: f.canAudit, maskSensitive: f.maskSensitive, status: 'active' };
    const who = m.displayName || m.email || uid;
    if (collabRt.db && collabRt.sdk) {
      try {
        // 한 번의 updateDoc 으로 직책·권한 6필드(+status)를 즉시 갱신 — 상대방 기기의 subscribeMember 실시간 구독으로 바로 반영
        await collabRt.sdk.updateDoc(collabRt.sdk.doc(collabRt.db, orgDocPath(c.orgId), 'members', uid), patch);
      } catch (e) { handleCollabError(e, '팀원 직책·권한을 저장하지 못했습니다'); return; }
    }
    c.members = (c.members || []).map(x => x.uid === uid ? Object.assign({}, x, patch) : x);
    if (autoAdded) syncRolePresetsToRemote();
    logAudit(autoAdded ? '직위 추가·팀원 변경' : '팀원 변경', who + ' → [' + label + '] (' + f.label + ')');
    save({remote: true}); render();
    toast('✅ ' + who + '님을 [' + label + '] · ' + f.label + (autoAdded ? ' (새 직책이 직위 프리셋에 추가됨)' : '') + '(으)로 바꿨어요 — 상대방 화면에 바로 적용됩니다');
  },
  /* ---------- v1.2.4 직위(역할) 프리셋 수정·추가·삭제 ---------- */
  saveRolePreset(key){
    if (!guard('admin')) return;
    const k = String(key || '');
    const list = rolePresets();
    const p = presetByKey(k);
    if (!p) return;
    const labelEl = document.querySelector('[data-preset-label="' + k + '"]');
    const label = labelEl ? String(labelEl.value || '').trim().slice(0, 20) : p.label;
    if (!label) { toast('직위 이름을 입력하세요'); return; }
    if (list.some(x => x.key !== k && x.label === label)) { toast('같은 이름의 직위가 이미 있습니다'); return; }
    const oldLabel = p.label, oldDef = defaultPresetByKey(p.key) ? defaultPresetByKey(p.key).label : '';
    p.label = label;
    if (k !== 'admin' && p.permissionRole !== 'pending') {
      const permEl = document.querySelector('[data-preset-perm="' + k + '"]');
      const auditEl = document.querySelector('[data-preset-audit="' + k + '"]');
      const maskEl = document.querySelector('[data-preset-mask="' + k + '"]');
      if (permEl && (permEl.value === 'editor' || permEl.value === 'viewer')) p.permissionRole = permEl.value;
      if (auditEl) p.canAudit = !!auditEl.checked;
      if (maskEl) p.maskSensitive = !!maskEl.checked;
    }
    // 회장(admin)은 표시 이름만 바꿀 수 있고 관리자 권한·초대 불가 보호는 그대로
    if (k === 'admin') { p.permissionRole = 'editor'; p.canAudit = true; p.maskSensitive = false; p.builtin = true; }
    const c = collabState();
    (c.members || []).forEach(m => { if (memberRoleKey(m) === k) { m.roleLabel = label; if (!m.roleName || m.roleName === oldLabel || m.roleName === oldDef) m.roleName = label; } });
    logAudit('직위 수정', oldLabel + ' → ' + label + ' (' + roleInvitePermText(p) + ')');
    save();
    syncRolePresetsToRemote();
    if (collabActive() && collabRt.db && collabRt.sdk && c.status === 'online') {
      (c.members || []).forEach(m => { if (memberRoleKey(m) === k) { try { collabRt.sdk.setDoc(collabRt.sdk.doc(collabRt.db, orgDocPath(c.orgId), 'members', m.uid), { roleLabel: m.roleLabel, roleName: m.roleName }, { merge: true }).catch(() => {}); } catch (e) {} } });
    }
    render();
    toast('직위 [' + label + ']를 저장했습니다 — 초대·역할 관리·미리보기에 바로 반영됩니다');
  },
  addRolePreset(){
    if (!guard('admin')) return;
    const el = $('newRolePresetLabel');
    const label = el ? String(el.value || '').trim().slice(0, 20) : '';
    if (!label) { setRoleNote('rolePresetAddMsg', '직위 이름을 입력하세요 (예: 홍보부장)', true); toast('직위 이름을 입력하세요'); return; }
    const list = rolePresets();
    if (list.some(x => x.label === label)) { setRoleNote('rolePresetAddMsg', '같은 이름의 직위가 이미 있습니다', true); toast('같은 이름의 직위가 이미 있습니다'); return; }
    const kind = $('newRolePresetPerm') ? $('newRolePresetPerm').value : 'viewer';
    let seq = 0, key = '';
    do { seq++; key = 'r_' + (Date.now().toString(36) + seq + Math.random().toString(36).slice(2, 4)).slice(-12); } while (presetByKey(key));
    const preset = { key: key, label: label, permissionRole: kind === 'editor' ? 'editor' : 'viewer', canAudit: kind === 'viewer_audit', maskSensitive: kind === 'viewer_mask', builtin: false };
    const idx = list.findIndex(x => x.key === 'pending');
    if (idx >= 0) list.splice(idx, 0, preset); else list.push(preset);
    logAudit('직위 추가', label + ' (' + roleInvitePermText(preset) + ')');
    save(); syncRolePresetsToRemote(); render();
    toast('새 직위 [' + label + ']를 추가했습니다 — 초대·역할 관리·미리보기에 바로 반영됩니다');
  },
  askDeleteRolePreset(key){
    if (!guard('admin')) return;
    const k = String(key || '');
    if (k === 'admin') { toast('회장(관리자) 직위는 삭제할 수 없습니다'); return; }
    const p = presetByKey(k);
    if (!p) return;
    const c = collabState();
    const members = (c.members || []).filter(m => memberRoleKey(m) === k);
    const invites = (c.invites || []).filter(i => i && i.active !== false && i.presetKey === k);
    const btn = document.querySelector('[data-preset-del="' + k + '"]');
    const msgEl = document.querySelector('[data-preset-msg="' + k + '"]');
    if ((members.length || invites.length) && btn && btn.dataset.confirm !== '1') {
      btn.dataset.confirm = '1'; btn.textContent = '삭제 확인';
      if (msgEl) { msgEl.textContent = '⚠ 이 직위로 연결된 팀원 ' + members.length + '명 · 활성 초대 ' + invites.length + '건이 있어요. 삭제하면 해당 팀원은 권한 등급 기본값으로 유지되고 초대 링크는 사용할 수 없게 됩니다. 한 번 더 [삭제 확인]을 누르세요.'; msgEl.classList.add('warn'); }
      return;
    }
    this.deleteRolePreset(k);
  },
  deleteRolePreset(key){
    if (!guard('admin')) return;
    const k = String(key || '');
    if (k === 'admin') { toast('회장(관리자) 직위는 삭제할 수 없습니다'); return; }
    const list = rolePresets();
    const p = presetByKey(k);
    if (!p) return;
    const c = collabState();
    // 이 직위로 만든 활성 초대는 서버에서도 비활성화
    const dead = (c.invites || []).filter(i => i.presetKey === k);
    if (dead.length && inviteStoreReady()) { dead.forEach(i => { try { inviteStore().update(c.orgId, i.code, { active: false, cancelledAt: nowStamp(), cancelledBy: c.uid || '' }).catch(() => {}); } catch (e) {} }); }
    st.settings.rolePresets = list.filter(x => x.key !== k);
    if (c.sim && presetKeyForRole(c.sim) === k) c.sim = '';
    if (ui.inviteRoleKey === k) ui.inviteRoleKey = 'pending';
    if (Array.isArray(c.invites)) c.invites = c.invites.filter(i => i.presetKey !== k);
    logAudit('직위 삭제', p.label + ' (' + k + ')');
    save(); syncRolePresetsToRemote(); render();
    toast('직위 [' + p.label + ']를 삭제했습니다');
  }
};

/* 복사 버튼은 문서 전체에서 위임 처리 */
document.addEventListener('click', async (e) => {
  const ruleBtn = e.target.closest('[data-copy-rule]');
  if (ruleBtn) {
    e.stopPropagation();
    const kind = ruleBtn.getAttribute('data-copy-rule');
    const text = COLLAB_RULES[kind] || '';
    if (!text) { toast('규칙 내용이 없습니다'); return; }
    const ok = await copyToClipboard(text);
    toast(ok ? (kind === 'firestore' ? 'Firestore 규칙을 복사했습니다 — Firebase 콘솔 → Firestore Database → 규칙 탭에 붙여넣고 게시하세요' : 'Storage 규칙을 복사했습니다 — Firebase 콘솔 → Storage → 규칙 탭에 붙여넣고 게시하세요') : '복사 실패 — 길게 눌러 선택해 복사하세요');
    return;
  }
  const btn = e.target.closest('[data-copy]');
  if (!btn) return;
  e.stopPropagation();
  const key = btn.getAttribute('data-copy');
  const {kind, text} = copyTextFor(key);
  if (!text) { toast('복사할 내용이 없습니다'); return; }
  const ok = await copyToClipboard(text);
  if (!ok) { toast('복사 실패 — 길게 눌러 선택해 복사하세요'); return; }
  const hm = nowHM(), rp = st.rulepack;
  const win = String(rp.deadlines.kYoulifeWriteWindow || '00:00-23:29').split('-');
  const late = win[1] && hm > win[1];
  if (late) toast('🟡 K-YOULIFE 작성 가능 시간 종료(' + String(rp.deadlines.kYoulifeWriteWindow).replace('-', '~') + ') — 익일 00:00에 입력하세요 [R-08]');
  else toast('복사됨 · ' + (kind || 'K-YOULIFE') + ' · 붙여넣으세요 (작성 가능 ' + String(rp.deadlines.kYoulifeWriteWindow).replace('-', '~') + ')');
});

function bindEvents(){
  const fi = $('fileImport'); if (fi) fi.addEventListener('change', () => { if (fi.files && fi.files[0]) App.handleImportFile(fi.files[0]); });
  const pi = $('photoInput'); if (pi) pi.addEventListener('change', () => { if (pi.files && pi.files[0]) App.handlePhotoFile(pi.files[0]); });
  const bi = $('bankCsvInput'); if (bi) bi.addEventListener('change', () => { if (bi.files && bi.files[0]) App.handleBankCsvFile(bi.files[0]); });
}

/* 테스트·확장용 API */
window.App = App;
window.Council = {
  version: APP_VERSION,
  DEFAULT_RULEPACK, KR_HOLIDAYS,
  get state(){ return st; },
  summarize, summarizeEvent, ledgerTotals, lateItems, allTasks, effectiveDocs, evalDoc, docDeadline, docAmount, groupsTotal, groupTotal, linesTotal,
  calcDeadlineDate, holidayMap, isBiz, ddayLabel, nextReceiptNo, checkReceipt, receiptSignDeadline,
  deadline(anchor, dir, count){ return calcDeadlineDate(anchor, {direction: dir, count: count}, holidayMap(st.rulepack)); },
  buildLedgerBlock, buildDocBlock, buildApprovalText, buildNotice, buildPlanBlock, stdFileName, stdPath, maskState, maskText,
  loadSample, applySample, exportJSON(kind){ return App.exportJSON(kind); }, setPhotoTarget(id, slot){ ui.photoTarget = id; ui.photoSlot = slot === 2 ? 2 : 1; }, setImportMode(mode){ ui.importMode = mode; },
  buildA4Sheet,
  duesByCohort(){ return duesMap(); }, duesExpected, duesStatus, duesMismatch, duesCohortOf,
  fiscalYear, studyYears, cohortGrade, cohortGradeLabel, cohortDisplayName, normEntryYear, gradeLabelFor,
  budgetPlan, specialBudgets, specialBudgetAmount, specialBudgetTotal, duesAllocation, budgetSummary,
  presetEvents, presetBudgetRows, buildBudgetCsv,
  kYoulifeDeadline, kYoulifeState, kYoulifeItems, kYoulifeSummary, isKYoulifeDoneRow, isKYoulifeDoneReceipt,
  purposeTemplateKind, PURPOSE_TEMPLATES, buildPurposeTemplate, buildAiPrompt,
  LEDGER_CSV_HEADERS, buildLedgerCsv, buildYearendPayload,
  parseBankCsvText, reconcileBank, csvSplit,
  get bankRecon(){ return ui.bankRecon; },
  collab: {
    META: ROLE_META,
    rulesText: COLLAB_RULES,
    PHOTO_MAX_SIDE, PHOTO_QUALITY, APP_BASE_URL, FIREBASE_SDK_VERSION,
    parseConfig: parseFirebaseConfig, validateConfig: validateFirebaseConfig,
    inviteLink, sanitizeOrgId,
    INVITE_CFG_MAX, encodeInviteConfig, decodeInviteConfig, b64urlEncode: b64urlEncodeUtf8, b64urlDecode: b64urlDecodeUtf8,
    get inviteNotice(){ return { kind: inviteNotice.kind, text: inviteNotice.text }; },
    setInviteNotice: function(kind, text){ setInviteNotice(kind, text); render(); },
    applyInviteFromLocation: function(){ return applyInviteFromLocation(); },
    get role(){ return currentRole(); },
    get chip(){ return syncChip(); },
    get state(){ return collabState(); },
    perm: function(what){ return perm(what); },
    simulate: function(role){ return App.collabSimulate(role); },
    setStatus: function(status, msg){ const c = collabState(); c.status = status; c.statusMsg = msg || ''; save({remote: true}); render(); },
    compressPhotoDataUrl: function(img){ return compressPhotoDataUrl(img); },
    /* v1.2.4 직위 프리셋 · 직위 지정 초대 */
    get rolePresets(){ return deepClone(rolePresets()); },
    presetByKey: function(key){ return presetByKey(key); },
    resolvePreset: function(role, presetKey){ return resolvePreset(role, presetKey); },
    roleMeta: function(r){ return roleMeta(r); },
    presetKeyForRole: presetKeyForRole,
    adminLabel: function(){ return adminLabel(); },
    inviteHintLabel: inviteHintLabel,
    inviteMemberPayload: inviteMemberPayload,
    validInviteDoc: validInviteDoc,
    roleInviteLinkFor: roleInviteLinkFor,
    setInviteStore: function(store){ inviteStoreOverride = store || null; },
    loadInvites: function(){ return loadInvites(); },
    /* v1.3.0 승인번호 6자리 입장 · 초대장 만들기 */
    isPinCode: isPinCode,
    genPinCode: genPinCode,
    pinInviteLink: pinInviteLink,
    pinInviteMessage: pinInviteMessage,
    pinMemberPayload: pinMemberPayload,
    pinPermOptions: pinPermOptions,
    pinPermFields: pinPermFields,
    /* v1.3.3 1줄 짧은 초대 링크 (is.gd JSON API · CORS 실측) */
    SHORTLINK_SERVICE: SHORTLINK_SERVICE,
    SHORTLINK_TIMEOUT_MS: SHORTLINK_TIMEOUT_MS,
    shortenInviteUrl: shortenInviteUrl,
    isValidShortUrl: isValidShortUrl,
    inviteShortLinkOf: inviteShortLinkOf,
    cacheInviteShortLink: cacheInviteShortLink,
    ensureInviteShortUrl: ensureInviteShortUrl,
    setShortLinker: function(fn){ shortLinkOverride = typeof fn === 'function' ? fn : null; },
    setSdkOverride: function(sdk){ fbSdkOverride = sdk || null; collabRt.sdk = null; },
    /* v1.3.2: 검증·복구용 — 실시간 데이터 구독을 해제했다가 subscribeData() 로 다시 건다 */
    resubscribeData: function(){ collabUnsubscribeData(); subscribeData(); },
    canListMembers: function(){ return canListMembers(); },
    teamPermOptions: teamPermOptions,
    saveTeamMember: function(uid){ return App.saveTeamMember(uid); },
    resetCollabRuntime: function(){ collabUnsubscribeAll(); fbSdkOverride = null; collabRt.sdk = null; collabRt.auth = null; collabRt.db = null; collabRt.app = null; collabRt.orgId = ''; collabRt.invitesLoadedKey = ''; }
  },
  /* v1.3.4 오프라인 우선 · 전체 백업/복원 · 예비 주소 */
  backup: {
    SCHEMA: BACKUP_SCHEMA,
    build: function(includeCollab){ return buildFullBackup(!!includeCollab); },
    restore: function(j){ return restoreFullBackup(j); },
    validateFallbackUrl: validateFallbackUrl,
    getFallbackUrl: getFallbackUrl,
    probeServer: probePrimaryServer,
    refreshServerStatus: refreshServerStatus,
    get netState(){ return Object.assign({}, netState); },
    updateNetState: updateNetState,
    bannerVisible: function(){ const b = document.getElementById('offlineBanner'); return !!(b && !b.classList.contains('hidden')); },
    setOfflineBanner: setOfflineBanner
  },
  /* v1.2.3 최신 버전 새로고침 · 새 버전 감지 */
  refresh: {
    APP_CACHE_PREFIX,
    forceUpdateApp: function(){ return forceUpdateApp(); },
    checkForNewVersion: function(){ return checkForNewVersion(); },
    clearAppCaches: function(){ return clearAppCaches(); },
    buildRefreshUrl: function(){ return buildRefreshUrl(); },
    setUpdateAvailable: function(flag){ setUpdateAvailable(flag); },
    get state(){ return { updating: swState.updating, updateAvailable: swState.updateAvailable, hasReg: !!swState.reg }; }
  }
};

/* v1.2.1 초대 링크 진입 처리 (구버전 ?join= / 신버전 ?join=&code=#cfg=)
   반환: {mode:'auto'|'join'|'invalid'|'already-logged-in'|'already-configured'|null} */
function applyInviteFromLocation(){
  let q;
  try { q = new URLSearchParams(location.search); } catch (e) { return null; }
  const joinRaw = q.get('join');
  const code = String(q.get('code') || '').trim();
  const roleParam = String(q.get('role') || '').trim().slice(0, 40);
  const rlParam = String(q.get('rl') || '').trim().slice(0, 30);
  const hintLabel = inviteHintLabel(roleParam, rlParam);
  const hashStr = String(location.hash || '');
  const hasCfg = /(?:^#|&)cfg=/.test(hashStr);
  if (!joinRaw && !hasCfg) return null;
  const c = collabState();
  const join = joinRaw ? sanitizeOrgId(joinRaw) : '';
  if (!hasCfg) {
    // 구버전 ?join=<orgId> 링크 (cfg 없음) — 기존 동작 그대로
    if (!join) return null;
    if (c.configured && c.orgId === join) {
      ui.openFolds.add('advanced'); ui.openFolds.add('collab'); if (st.onboarded) ui.tab = 'settings';
      return {mode: 'already-configured', orgId: join};
    }
    c.joinFromLink = join; c.orgId = join;
    if (code) c.enteredInvite = code;
    if (isPinCode(code)) c.pinDraftCode = code;
    c.invitePresetKey = roleParam; c.inviteRoleLabel = hintLabel;
    if (!isPinCode(code)) { ui.openFolds.add('advanced'); ui.openFolds.add('collab'); }
    save({remote: true}); if (st.onboarded) ui.tab = 'settings';
    return {mode: 'join', orgId: join};
  }
  // 신버전: #cfg= 포함 — 숫자 6자리 승인번호면 [🔑 승인번호로 시작하기] 카드로, 영문/숫자 코드면 기존 이메일 로그인 흐름으로
  const pinCode = isPinCode(code);
  let cfgRaw = '';
  try { cfgRaw = new URLSearchParams(hashStr.replace(/^#/, '')).get('cfg') || ''; } catch (e) { cfgRaw = ''; }
  if (!join) {
    setInviteNotice('error', '⚠️ 초대 링크에 팀 ID(?join=)가 없어 자동 연결하지 못했어요. 회장에게 받은 초대 링크를 다시 눌러 주세요.');
    ui.tab = 'settings'; ui.openFolds.add('advanced'); ui.openFolds.add('collab');
    cleanInviteHash();
    return {mode: 'invalid', error: 'no-join'};
  }
  if (c.uid) {
    // 이미 로그인된 상태 — 덮어쓰지 않고 안전하게 안내만 한다
    const who = esc(c.displayName || c.email || '로그인한 계정');
    if (c.orgId === join) {
      setInviteNotice('ok', '✅ 이미 <b>' + who + '</b>님으로 이 팀에 로그인되어 있어요. 아래에서 상태를 새로고침하거나 바로 사용하세요.');
      cleanInviteUrlAll();
    } else {
      setInviteNotice('warn', '⚠️ 이미 <b>' + who + '</b> 계정으로 <b>' + esc(c.orgName || c.orgId) + '</b>에 로그인되어 있어요. <b>' + esc(join) + '</b> 팀으로 옮기려면 먼저 아래 [로그아웃]을 누른 뒤 이 초대 링크를 다시 열어 주세요.');
    }
    ui.tab = 'settings'; if (!pinCode) { ui.openFolds.add('advanced'); ui.openFolds.add('collab'); }
    return {mode: 'already-logged-in', orgId: join, sameOrg: c.orgId === join};
  }
  let cfg;
  try {
    cfg = decodeInviteConfig(cfgRaw);
  } catch (e) {
    const msg = String((e && e.message) || e);
    setInviteNotice('error', '⚠️ ' + esc(msg) + ' 링크가 잘못되었거나 일부가 빠졌을 수 있어요. 회장에게 받은 초대 링크를 다시 눌러 주세요.');
    c.joinFromLink = join; c.orgId = join; if (code) c.enteredInvite = code;
    ui.tab = 'settings'; if (!pinCode) { ui.openFolds.add('advanced'); ui.openFolds.add('collab'); }
    cleanInviteHash();
    save({remote: true});
    return {mode: 'invalid', error: msg, orgId: join};
  }
  // 정상 초대 링크: firebaseConfig·팀 ID·초대 코드 자동 저장 + Firebase 자동 연결 대기
  c.config = cfg; c.orgId = join; c.orgName = ''; c.enteredInvite = code || '';
  if (pinCode) c.pinDraftCode = code;
  c.invitePresetKey = roleParam; c.inviteRoleLabel = hintLabel;
  c.configured = true; c.status = 'connecting'; c.statusMsg = 'Firebase 연결 중…';
  c.sim = ''; c.cloudEmpty = false; c.joinFromLink = join; c.inviteCode = '';
  if (!st.onboarded) st.onboarded = true; // 새 기기도 링크만 누르면 바로 시작 화면으로
  ui.tab = 'settings';
  if (pinCode) {
    // v1.3.0: 승인번호 6자리 — 번호는 자동으로 채워 두고, 받는 사람은 [내 이름]만 입력하면 된다 (이메일·비밀번호 없음)
    setInviteNotice('ok', '🔑 승인번호 <b>' + esc(code) + '</b> 가 준비됐어요! 아래 <b>[내 이름]</b>만 입력하고 [시작하기]를 누르면 바로 시작돼요.');
  } else {
    ui.openFolds.add('advanced'); ui.openFolds.add('collab');
    if (roleParam && hintLabel) {
      setInviteNotice('ok', '🎉 [' + esc(hintLabel) + '] 직위로 초대받으셨어요! 이메일·비밀번호만 입력하면 바로 업무를 시작할 수 있어요.');
    } else {
      setInviteNotice('ok', '🎉 팀 초대 링크가 자동 적용됐어요! 이메일·비밀번호만 입력하고 [처음이면 계정 만들기]를 눌러 주세요.');
    }
  }
  save({remote: true});
  cleanInviteUrlAll();
  return {mode: 'auto', orgId: join, code: code, config: cfg, pin: pinCode};
}

async function startCollabAutoConnect(){
  const c = collabState();
  if (!c.configured || !c.config) return;
  // v1.3.1: 세션을 다시 여는 동안은 '연결 중'으로 표시 — 초대장 카드가 '로그인하세요'로 보이지 않게 한다
  if (!collabRt.db) { c.status = 'connecting'; c.statusMsg = 'Firebase 연결 중…'; save({remote: true}); if (ui.tab === 'settings') render(); }
  try {
    await ensureAuthAndStart();
    if (ui.tab === 'settings') render();
  } catch (e) {
    c.status = 'need_login'; c.statusMsg = '인터넷 연결 후 [🔌 Firebase 연결]을 다시 눌러 주세요';
    save({remote: true});
    if (inviteNotice.kind === 'ok') setInviteNotice('warn', '🔌 Firebase 연결을 마무리하지 못했어요. 인터넷 연결을 확인한 뒤 아래 [🔌 Firebase 연결] 버튼을 한 번 눌러 주세요.');
    if (ui.tab === 'settings') render();
  }
}

function init(){
  cleanRefreshParam();
  loadState();
  let inviteEntry = null;
  try { inviteEntry = applyInviteFromLocation(); } catch (e) { console.warn('초대 링크 처리 실패', e); }
  window.addEventListener('resize', () => { if (ui.printReceipt) fitPrintPreview(); });
  if (st.settings.dark) document.documentElement.setAttribute('data-theme', 'dark'); else document.documentElement.setAttribute('data-theme', 'light');
  render();
  bindEvents();
  if (inviteEntry && inviteEntry.mode === 'auto') { startCollabAutoConnect().catch(() => {}); }
  else if (inviteEntry && inviteEntry.mode === 'already-logged-in') { /* 기존 세션 유지 — 초대 링크가 지금 로그인된 팀·계정을 덮어쓰지 않는다 */ }
  else {
    // v1.3.1: 저장된 firebaseConfig 가 있으면 다시 열어도 자동 재연결 (로그인 세션 복원)
    //   이메일·Google·승인번호(익명) 로그인 모두 대상 — v1.3.0 은 c.uid 가 남아 있는 이메일 로그인을 건너뛰어
    //   collabRt.db 가 없어진 채 '[📨 초대장 만들기]'가 '로그인 전' 안내로 남았다
    const c0 = collabState();
    if (c0.configured && c0.config && !c0.sim) startCollabAutoConnect().catch(() => {});
  }
  window.addEventListener('offline', () => { updateNetState({ offline: true, serverOk: false, serverStatus: 0 }); if (collabActive()) { const c = collabState(); c.status = 'offline'; c.statusMsg = '오프라인 대기 — 연결되면 자동 재동기화'; save({remote: true}); if (ui.tab === 'settings') render(); } });
  window.addEventListener('online', () => { updateNetState({ offline: false }); refreshServerStatus().catch(() => {}); if (collabActive()) { const c = collabState(); c.status = 'online'; c.statusMsg = '실시간 동기화 중'; save({remote: true}); pushLocalChanges().catch(() => {}); if (ui.tab === 'settings') render(); } });
  if ('serviceWorker' in navigator && /^https?:/.test(location.protocol)) {
    // v1.3.4: 서비스워커가 보내는 서버 상태(200 OK / 404·5xx·무응답) → 조용한 오프라인 배너
    try {
      navigator.serviceWorker.addEventListener('message', (ev) => {
        const d = ev.data;
        if (!d || d.type !== 'SERVER_STATUS') return;
        if (d.ok) updateNetState({ offline: isAppOffline(), serverOk: true, serverStatus: 200 });
        else if (!isAppOffline()) updateNetState({ offline: false, serverOk: false, serverStatus: d.status || 0 });
      });
    } catch (e) {}
    const doReg = () => {
      navigator.serviceWorker.register('./sw.js', { updateViaCache: 'none' })
        .then(reg => { wireSwRegistration(reg); return checkForNewVersion(); })
        .catch(() => {});
    };
    if (document.readyState === 'complete') doReg(); else window.addEventListener('load', doReg);
  }
  // v1.3.4: 첫 화면에서 주 서버 상태를 조용히 확인 — 404·오프라인이면 조용한 배너 (앱은 캐시로 그대로 동작)
  if (isAppOffline()) updateNetState({ offline: true, serverOk: false, serverStatus: 0 });
  else refreshServerStatus().catch(() => {});
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      checkForNewVersion();
      if (Date.now() - (netState.lastProbe || 0) > 15000) refreshServerStatus().catch(() => {});
    }
  });
  window.__councilReady = true;
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();

})();
