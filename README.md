# 학생회 자동화 v1.3.4 — 정적 PWA (학생회 사업·예산·감사 관리 + Firebase 팀 공유)

> 정본 근거: `work/student_council_ocr/student_council_automation_blueprint.md`, `work/student_council_ocr/student_council_rules_and_forms.md`
> 미라클(`@choiuyeong340`)과 의논한 실무 포인트(실수 3가지·아이디어 5가지·2026 사업 3건 역검증)를 규정·K-YOULIFE 필드와 합쳐 넣었다.

**유지비 0원 · 서버 없음 · 로컬 저장(localStorage) 기본 · 규칙팩 JSON 분리 · 오프라인 동작**
**v1.3.4 추가: 오프라인 우선(Cache-First) · 1클릭 전체 백업/복원 · 예비 주소** — 주 서버(GitHub Pages)가 404·5xx·오프라인·정지여도 이미 설치한 사람은 **캐시로 앱을 100% 그대로 열고 조회·작업**한다. `sw.js` 를 **Cache-First(Stale-While-Revalidate)** 로 바꿔 캐시에 정상 응답이 있으면 즉시 반환하고 조용히 최신본을 확인하되, **`res.ok && res.status === 200`(HTML 은 `content-type: text/html`) 일 때만 캐시를 교체**해 404/5xx 오류 페이지로 정상 캐시를 절대 덮어쓰지 않는다. `🔄 최신 버전으로 새로고침` 은 **서버에 200 OK(진짜 HTML)가 확인될 때만** 캐시를 바꾸도록 안전 가드를 넣었다(오프라인·404·500·비HTML 200 이면 캐시를 지우지 않고 친절 토스트만). 주 서버 장애·오프라인 시 헤더 아래 **조용한 배너 `📡 오프라인 모드로 계속 쓸 수 있어요`** (+ 등록한 예비 주소가 있으면 **`예비 주소로 열기 ↗`** 버튼). `④ 설정` 상단 **`🛡️ 전체 백업·복원`** 카드에 **`💾 전체 백업 (JSON)` / `📂 백업 불러오기`** 1클릭 버튼과 **예비 주소(Fallback URL)** 입력칸(기본 빈 칸 · `https://` 검증). `firebaseConfig` 는 체크해야 포함(기본 제외) · Gemini 키는 어느 쪽에도 담기지 않는다.
**v1.3.3 추가: 1줄 짧은 초대 링크** — 우영님 “링크는 최소한으로 줄이고 깔끔하면 좋겠다” · “QR 코드 없이 짧은 단축 링크 (1줄 깔끔!)만”. 카톡 초대장의 긴 링크(`?join=…&code=…#cfg=…` 500자 안팎)를 무료 단축 서비스 **is.gd JSON API**(`https://is.gd/create.php?format=json&url=…`)로 줄여 **`링크: https://is.gd/xxxxxx` 1줄**로 바꿨다(실측: `Access-Control-Allow-Origin: *` → GitHub Pages 정적 앱의 브라우저 `fetch` 그대로 동작 · 301 `Location` 이 원래 링크의 `#cfg=<base64url>` 해시까지 그대로 보존 → 받는 사람 앱의 기존 승인번호 자동 채움 그대로 동작 · `format=simple` 은 CORS 헤더 없음 · tinyurl 은 ACAO=`https://tinyurl.com` 만 허용이라 미사용). 카톡 초대장 문구는 **`[팀] 초대장 / 직위 / 승인번호 / 링크: https://is.gd/… / (링크 누르고 이름+번호만 입력하면 끝!)` 5줄 초슬림**으로. 실패·오프라인(6초 타임아웃) 시 기존 긴 링크(`#cfg=`)로 **자동 폴백** + 카드 아래 작은 안내 1줄 `단축 링크 연결이 잠시 안 돼 기본 링크로 만들었어요.` · 한 번 만든 단축 링크는 `invites/{pin}.shortUrl`(선택 저장 · `firestore.rules` `inviteValid()` 는 추가 필드 허용 → **규칙 수정 없음**) · `c.shortLinks` 캐시 · `ui.lastPinInvite.shortUrl` 에 저장해 방금 만든 카드·활성 초대장 목록 `[📋 복사]` 에서 **다시 호출하지 않고 재사용** · 목록에 `🔗 https://is.gd/…` 1줄 표시 · 만드는 동안 버튼 `⏳ 짧은 링크 만드는 중…` 잠금 · `verify_v133_shortlink.py` **38/38 PASS** · `sw.js CACHE_NAME = my-council-app-v1.3.3`**
**v1.3.2 수정+추가: ① 읽기 전용(viewer) 권한 오류 배지 수정 — `회장비서`(`viewer`, `canAudit:false`)로 승인번호 입장하면 화면·자료는 모두 정상인데 헤더 동기화 칩만 `🔴 권한 오류`로 표시되던 문제. 원인은 `firebase/firestore.rules` 의 `members/{uid}` 읽기 조건(`본인 || isAdmin || canAudit`)인데 `subscribeData()` 가 모든 역할에 `members` 컬렉션 전체 목록을 구독해 `permission-denied` 가 나고 `onErr → handleCollabError` 가 상태를 `error` 로 덮은 것. 이제 `members` 목록 구독은 `canAdmin() || canAuditRole()`(회장·총무부장·대의원 또는 `canAudit:true`)일 때만 시작하고 일반 열람은 본인 문서(`subscribeMember`)만 구독한다(역할이 viewer↔대의원/회장으로 바뀌면 자동 재구독/해제). `members` 목록에서만 `permission-denied` 가 나면 전체 상태(🟢 실시간 동기화 중)를 `🔴 권한 오류` 로 덮지 않도록 방어(다른 컬렉션의 권한 오류는 기존대로 표시) · ② **`👥 팀원 관리` 카드** — 회장(`canAdmin()`) 화면 ④ 설정 상단 `📨 초대장 만들기` 바로 아래에서 팀원별 **직책(입력·`rolePresets` 목록) + 권한(5종: 편집 가능(총무급)·열람·의견·감사(대의원급)·열람·의견(부회장급)·열람·자동 마스킹(교수님급)·회장(관리자)) + [변경] 버튼 1번** → `organizations/{orgId}/members/{uid}` 를 **`updateDoc` 한 번**으로 `role · roleLabel · roleName · presetKey · canAudit · maskSensitive · status:'active'` 즉시 갱신 → 상대방 기기는 `subscribeMember` 실시간 구독으로 **새로고침 없이 바로** 새 직책·권한 적용 · 없는 직책 이름은 `rolePresets` 에 자동 추가+`organizations/{orgId}.rolePresets` 동기화 · 본인(회장) 스스로 강등/삭제 차단 · `verify_v130_pin.py` 88/88 PASS(신규 V그룹 23항목) · `sw.js CACHE_NAME = my-council-app-v1.3.2` · `firebase/firestore.rules` 규칙 내용은 v1.3.0 그대로**
**v1.3.1 핫픽스: 새로고침·재방문 뒤 저장된 로그인 세션 자동 복원 — v1.3.0 은 이메일·Google 로그인 회장(`c.uid` 저장·`authMode` '')이 새로고침하면 `init()` 의 자동 재연결 조건(`authMode==='anon' || !c.uid`)에 걸리지 않아 Firebase 가 열리지 않았고, 그 결과 `[✅ sajo2210@gmail.com님, 시작됐어요 · 회장 (관리자)]` 카드와 동시에 `📨 초대장 만들기` 카드가 실제 폼(직위 칩·입력칸·권한·만들기 버튼) 대신 `먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요` 안내로 되돌아갔다. 이제 `configured && config && !sim` 이면 로그인 방식과 무관하게 `startCollabAutoConnect()` 로 세션을 복원하고 auth 복원(uid 확정)·DB 준비 즉시 다시 렌더한다. 복원 중에는 카드에 `🔄 회장님 로그인 세션을 이어서 여는 중이에요…` 표시, 실패·로그아웃 상태에서만 로그인 안내. `[⚙️ 회장님 로그인 · 연결 열기]` 버튼은 `#foldAdvanced`·`#foldCollab` 두 `<details>` 를 모두 펼치고 `☁️ 팀 공유` 섹션으로 `scrollIntoView` + `summary` 포커스(기존 `window.scrollTo(0,0)` 때문에 화면 맨 위로 돌아가 안 열린 것처럼 보이던 문제 수정 · 세션이 끊긴 상태면 다시 연결 시도) · `verify_v130_pin.py` 에 재현 케이스 H(65/65 PASS) · `verify_v130_pin.py`·실서버 스모크 스크립트 버전 기대값 v1.3.1 · `sw.js CACHE_NAME = my-council-app-v1.3.1` · `firebase/firestore.rules` 규칙 내용은 v1.3.0 그대로
**v1.3.0 추가: 초간단 승인번호 입장 — 받는 분은 `④ 설정` 맨 위 `🔑 승인번호로 시작하기` 카드에서 `[내 이름] + [승인번호 6자리]`만 넣고 `[시작하기]` → Firebase 익명 로그인(`signInAnonymously`) 뒤 `organizations/{orgId}/invites/{pin}` 확인 → `members/{uid}` 즉시 생성(`displayName · role · roleLabel · roleName · presetKey · canAudit · maskSensitive · inviteCode · joinedVia:'pin' · status:'active'`) → **승인 대기 없이 바로 그 직위로 업무 시작**(이메일·비밀번호 없음, 이후 세션 자동 복원) · 회장님은 맨 위 `📨 초대장 만들기` 한 카드(직위 칩/직접 입력 + 권한 4종 자동 선택 + 랜덤 숫자 6자리 승인번호 생성 → `invites/{pin}` 저장 → 카톡 붙여넣기용 초대장 문구 생성·복사 · 활성 목록 `[📋 복사] [취소]` · `admin`/`승인대기` 이름 차단) · **없는 직위 이름을 직접 입력하면 `settings.rolePresets`에 자동 추가 + `organizations/{orgId}.rolePresets` 즉시 동기화 + 초대 칩·⑤ 팀원 역할 관리·역할 미리보기에 바로 노출** · `firebaseConfig`·3단계 가이드·규칙 복사·이메일/Google 로그인·직위 관리·팀원 관리·역할 미리보기는 `⚙️ 고급 설정 (회장님·개발자용)` `<details>` 기본 접힘 안으로 정리 · `firebase/firestore.rules` v1.3.0(숫자 6자리 `^[0-9]{6}$` + 기존 `^[A-Z0-9]{4,12}$` 허용, role 등급·admin 금지·displayName·초대 문서 정확 일치 유지)**
**v1.2.4 추가: 직위 지정 초대 → 자동 부여(`organizations/{orgId}/invites/{code}` + Firestore 규칙 서버 강제 · `admin` 직위 초대 절대 불가) · 범용 커스텀 직위(Role Preset) 추가·이름 수정·삭제(`settings.rolePresets` → `organizations/{orgId}.rolePresets` 동기화 · 회장은 이름만 수정 가능·권한/삭제 보호) · `③ 팀원 초대` 직위 칩(총무부장/부회장/교수님/대의원/승인대기(기본)) + `📋 [직위] 초대 링크 생성·복사`(`?join=&code=&role=<presetKey>#cfg=` · 이름 바꾼 커스텀 직위는 `&rl=<직위명>` UI 힌트) + 활성 초대 목록·취소(비활성화) · 초대 링크 진입 배너 `🎉 [총무부장] 직위로 초대받으셨어요! 이메일·비밀번호만 입력하면 바로 업무를 시작할 수 있어요.` · 3단계 Firebase 가이드 기본 접힘(`<details id="collabGuide">`, `▶ 새 팀을 처음 만드는 회장님만 펼쳐 보세요 (무료 Spark 요금제)`) · 하단 탭바 리디자인(SVG 라인 아이콘 + 라벨 2단 · 반투명 블러 바 · 활성 알약 · 탭바 버전 글씨 제거 — 버전은 푸터·④ 설정에 표시)**
**v1.2.3 추가: 1탭 최신 버전 새로고침(헤더 `🔄` · ④ 설정 상단 `🔄 최신 버전으로 새로고침`) + 새 버전 자동 감지 배너(`visibilitychange`·SW `updatefound` → `🆕 새 버전이 있어요! [업데이트]`) + 하단 탭바 확대(15px·굵기 700·터치 높이 56px 이상·활성 탭 필+하단 바·탭바 66px) + 카피라이트 푸터(`© 2026 최우영 · 경남대학교 로컬크리에이터학과 학생자치회 · MIT License (오픈소스, 누구나 자유롭게 사용)`) · 새로고침은 `my-council-app-*` 캐시만 삭제하고 `localStorage`(행사·장부·`firebaseConfig`·테마)는 절대 건드리지 않음 · 오프라인은 캐시 유지+친절 토스트**
**v1.2.2 수정: 다크모드 자동완성(`-webkit-autofill`) 글자 가독성 — iOS Safari·카톡 인앱에서 이메일·비밀번호 칸이 흰 배경 + 연회색 글자로 보이던 문제 해결 (`input[type=email]`·`input[type=password]` 테마 스타일 포함 · 다크: `var(--bg-input)` inset + `#f8fafc !important` + `color-scheme:dark`, 라이트: `#0f172a !important` + `color-scheme:light` · 플레이스홀더 `--placeholder` WCAG 대비) · `③ 팀원 초대` 링크 칸을 모바일에서도 한 줄 초슬림(48px · 가로 스크롤)으로 정리하고 [📋 초대 링크 복사]를 primary 버튼으로 바로 아래 배치 (복사되는 URL은 `?join=…&code=…#cfg=…` 원본 전체 그대로)**
**v1.2.1 추가: 원클릭 자동 연결 초대 링크 — `?join=<orgId>&code=<inviteCode>#cfg=<base64url(JSON)>` (현재 기기의 firebaseConfig 7개 키를 URL 해시로만 전달 · 서버/Referrer 로그에 남지 않음 · 저장소 키 하드코딩 0 · 링크 한 번 누르면 설정·팀 ID·초대 코드가 자동 입력되고 Firebase 자동 연결 → 로그인 폼 바로 열림 · 잘못된 링크도 크래시 0 친절 안내 · 이미 로그인된 경우 계정 안내)**
**v1.2.0 추가: A4 영수증 부착 양식 6줄 + 보조 증빙 2장 나란히(캡션) · 학번별 회비 규칙(`duesByCohort`)·`fiscalYear` 롤오버·`studyYears`·연간 배분 계산기 · 특별예산 편성(`specialBudgets`) · 주요 행사 6종 프리셋(`presetEvents`)+예산 배분표 · 전자장부/예산 배분표 Excel(CSV UTF-8 BOM) 원본/마스킹 · 통장 CSV 자동 대조 · K-YOULIFE 입력 마감 신호등 · 목적 및 취지 AI 추천글(BYO Gemini·템플릿·프롬프트 복사) · 5개 역할 RBAC 프리셋**
**v1.1.0: 내 Firebase(Spark 무료, Firestore + Auth)만 붙여넣으면 켜지는 100% 범용 BYO 역할별 실시간 팀 공유**

---

## 1. 파일 구조

```
work/my-council-app/
  index.html                 앱 셸 (+ 내장 기본 규칙팩 JSON: id="rulepack-default", 헤더 동기화 칩)
  styles.css                 초슬림 반응형 스타일 (라이트/다크, A4 인쇄 @media print, 팀 공유 카드, 예산 배분표·K-YOULIFE·AI 박스)
  app.js                     전체 로직 (기한 계산·채번·감사 점검·복사 블록·마스킹·백업·사진 분석
                             + v1.1.0 RBAC·Firebase 동적 로드·실시간 동기화·코멘트·역할 미리보기
                             + v1.2.3 최신 버전 새로고침(forceUpdateApp)·새 버전 자동 감지(visibilitychange·updatefound)·탭바 확대·카피라이트 푸터
                             + v1.2.2 자동완성(-webkit-autofill) 다크/라이트 가독성·입력칸 email/password 테마 스타일·모바일 초대 링크 슬림
                             + v1.2.1 원클릭 초대 링크(`#cfg=` base64url 자동 적용·자동 연결·손상 링크 처리)
                             + v1.2.0 A4 6줄·회비/학년도 롤오버·연간 배분·특별예산·주요 행사 6종·CSV·통장 대조·K-YOULIFE·AI 추천글·5개 역할)
  sw.js                      서비스워커 v1.3.4 (Cache-First·Stale-While-Revalidate · 캐시 my-council-app-v1.3.4 · 200 OK+text/html 일 때만 캐시 교체 · install 은 앱 셸 10개 모두 200 OK 필요 · SERVER_STATUS 메시지 · message SKIP_WAITING · activate 는 my-council-app-* 캐시만 정리)
  manifest.webmanifest       PWA 설치 정보 (standalone, 아이콘 192/512/SVG)
  icons/icon-192.png, icon-512.png, icon.svg
  presets/
    rulepack_gyeongnam_localcreator_2026.json   기본 규칙팩(내보내기용 정본과 동일 · duesByCohort/fiscalYear/defaultFreshmanDues/studyYears/specialBudgets/presetEvents 포함)
    sample_2026_masked.json                     2026 실제 사업 3건 비식별 역검증 데이터(옵션 버튼용)
  firebase/                  ★ 그대로 복사/붙여넣기 해서 배포하는 보안 규칙·안내 (v1.2.0 5개 역할 기준)
    firestore.rules                             5개 역할 RBAC Firestore 규칙(canonRole 하위 호환 매핑)
    storage.rules                               Storage 규칙(영수증 사진, 5개 역할 확인)
    SETUP_GUIDE_KO.md                           초보자용 3단계 가이드(정확한 버튼명)
  tools/build_sample.py      예시 데이터·규칙팩 JSON 생성 + 합계 검산 스크립트
  make_icons.py              아이콘 생성 스크립트
  verify_v100.py             v1.0.0 회귀 전수 검증 (115개 항목, v1.2.3 에서도 115/115 PASS)
  verify_v110_collab.py      v1.1.0 팀 공유·RBAC 검증 (101개 항목, v1.2.3 에서도 101/101 PASS)
  verify_v120.py             v1.2.0 검증 (188개 항목: A4 6줄·보조증빙 2장·회비/학년도 롤오버·연간 배분·특별예산·
                             주요 행사 6종·CSV BOM/마스킹·통장 CSV 대조·K-YOULIFE 신호등·목적 및 취지 AI 추천글·5개 역할 RBAC)
  verify_v121_invite.py      v1.2.1 원클릭 초대 링크 검증 (URL 생성·base64url 왕복·자동 적용/자동 연결·
                             손상 링크 크래시 0·이미 로그인 안전 처리·390/1280 넘침 0·콘솔/페이지 오류 0)
  verify_v122_autofill.py    v1.2.2 자동완성 가독성·초대 링크 슬림 검증 (36개 항목: 다크/라이트 입력칸·
                             플레이스홀더·autofill CSS 규칙·WCAG 대비·390px 링크 칸 48px·전체 링크 복사·넘침 0·오류 0)
  verify_v134_offline.py     v1.3.4 오프라인 우선·백업/복원·예비 주소 검증 (67개 항목: Cache-First sw.js 정적 검사·200 OK 가드·
                             install allOk·_health/sw.js 미가로채기·정상 부팅 캐시 10개·④ 설정 백업 카드·예비 주소 https 검증 6종 거부·
                             전체 백업(민감정보 기본 제외·체크 시 포함·Gemini 키 미포함)→전체 비우기→복원 라운드트립·기기 연결 보존·
                             주 서버 404 정지 모사 새로고침 생존·배너+예비 주소 버튼·캐시 10개 보존(404 본문 미덮임)·🔄 안전 가드(404/500/비HTML 200)·
                             404 중 행사 등록·저장·재오픈·서버 복귀·완전 오프라인 생존·배너 자동 해제·콘솔/페이지 오류 0)
  verify_v133_shortlink.py   v1.3.3 1줄 짧은 초대 링크 검증 (38개 항목: is.gd JSON API 실제 호출·CORS 실측·301 Location #cfg= 보존·
                             브라우저 fetch/이동 해시 유지·5줄 초슬림 문구·invites/{pin}.shortUrl 규칙 호환·재복사 재호출 0·
                             실패/잘못된 응답/오프라인 폴백+안내 1줄·캐시·loadInvites 수화·update({shortUrl})·390px 다크 넘침 0·오류 0)
  verify_v130_pin.py         v1.3.0 승인번호 입장·초대장 만들기 + v1.3.1 핫픽스 + v1.3.2 읽기 전용 권한 배지·👥 팀원 관리 회귀 검증 (88개 항목:
                             이름+6자리 승인번호 카드·숫자만 입력·미연결/형식 안내·회장 초대장 카드·6자리 번호 생성·
                             카톡 문구 복사·취소·없는 직위 자동 추가+org.rolePresets 동기화·#cfg 승인번호 링크→익명 로그인→
                             members/{uid}(joinedVia:'pin')→즉시 업무 시작·세션 자동 복원·대의원/교수님 등급·
                             잘못된/취소/ admin 승인번호·auth/operation-not-allowed·고급 설정 접힘·rules 검사·넘침 0·오류 0·
                             v1.3.1 H: 이메일 회장 세션 새로고침 자동 복원 → 초대장 카드 즉시 폼·연결 열기 버튼 scrollIntoView·포커스·
                             v1.3.2 V: 회장비서(viewer·canAudit:false) 입장 → members 전체 목록 구독 0회·상태 🟢 실시간 동기화 중 유지·
                             subscribeData 재호출 뒤에도 구독 0·members 목록 권한 오류 방어(다른 컬렉션 오류는 🔴 표시)·
                             viewer↔대의원 역할 변경 시 재구독/해제 · 👥 팀원 관리 카드 상단 노출·회장비서 직책+권한 한 번에 변경
                             (updateDoc payload 정확)·새 직책 '홍보간사' 자동 추가·회장 본인 강등 차단·상대방 기기 실시간 반영)
  verify_v124_role_invite.py v1.2.4 직위 지정 초대·자동 부여·커스텀 직위·가이드 접힘 검증 (53개 항목: ③ 직위 칩·
                             admin 불가·[직위] 초대 링크 생성·invites 문서·취소·초대 배너·홍보부장 추가·총무부장→재무국장·
                             회장→학생회장·삭제 2단계·validInviteDoc/inviteMemberPayload·firestore.rules·넘침 0·오류 0)
  verify_v123_refresh.py     v1.2.3 새로고침·자동 업데이트·탭바(리디자인 반영)·카피라이트 푸터 검증 (50개 항목: 헤더 🔄·
                             ④ 설정 새로고침 카드·온라인 캐시 정리+localStorage 100% 보존+리로드·오프라인 미삭제 토스트·
                             새 버전 자동 감지 배너·탭 15px/56px/활성 강조·푸터 문구/인쇄 숨김·넘침 0·오류 0)
  LICENSE                    MIT License (© 2026 최우영)
  .nojekyll                  GitHub Pages 그대로 서빙용
```

## 1.00e v1.3.4 — 오프라인 우선(Cache-First) · 1클릭 전체 백업/복원 · 예비 주소

- **배경**: 2026-12-30 22:2x GitHub 계정 `sajo2210-star` 정지로 모든 `github.io` 앱이 404가 되면서, 이미 설치해 둔 사용자도 새로고침·재실행 시 앱을 못 여는 일이 생긴다. 서버가 다시 404가 되어도 **이미 받아 둔 앱(캐시)으로 계속 일할 수 있게** 구조를 바꿨다.
- **① `sw.js` — Cache-First(Stale-While-Revalidate)**
  - `fetch`: 같은 출처 GET → 캐시에 정상 응답이 있으면(`matchShell`, 내비게이션은 `?_v=` 검색어 무시·`./index.html` 폴백) **즉시 반환**하고, 백그라운드에서 `revalidate()` 로 조용히 최신본을 확인한다.
  - **캐시 교체는 `isCacheable()` 통과 시에만**: `res.ok && res.status === 200` · `res.type` basic/default · HTML 요청이면 `content-type` 에 `text/html` 포함. **404/5xx·네트워크 오류·점검/오류 페이지로 기존 정상 캐시를 절대 덮어쓰지 않는다.**
  - `install`: 앱 셸 10개를 하나씩 `cache: "reload"` 로 받아 **모두 200 OK** 일 때만 `skipWaiting` — 서버 장애 중 반쪽 설치로 기존 캐시를 대체하지 않는다(실패 시 이전 워커 유지).
  - 내비게이션으로 캐시를 새로 채우면 `fillShell()` 이 나머지 앱 셸(styles.css·app.js·아이콘·프리셋)도 이어서 채운다.
  - 서버 상태가 바뀌면 열린 페이지에 `{type:'SERVER_STATUS', ok, status}` 메시지. `index.html?_health=…` 프로브와 `sw.js` 자체는 가로채지 않는다(항상 실제 서버 응답 확인).
- **② `🔄` 새로고침 안전 가드 (`forceUpdateApp`)**: `probePrimaryServer()` 로 `./index.html?_health=…` 를 받아 **200 OK + `text/html`** 이 확인될 때만 SW 업데이트 → 캐시 정리 → 리로드. 오프라인은 기존 문구, 404/500/비HTML 200 은 `📡 서버에 연결할 수 없어요 — 지금 앱(캐시)은 그대로 두고 오프라인으로 계속 쓸 수 있어요` 토스트만 띄우고 **캐시·화면·localStorage 를 그대로 둔다**(`{ok:false, reason:'server_down', status}` 반환).
- **③ 조용한 오프라인 배너**: 헤더 안 `#offlineBanner` — `📡 오프라인 모드로 계속 쓸 수 있어요` + 예비 주소가 저장돼 있으면 `예비 주소로 열기 ↗`(`target="_blank"`). `navigator.onLine` offline/online 이벤트 · 페이지 프로브 · SW `SERVER_STATUS` 로 자동 표시/해제. 배너가 뜨면 `.top.has-offline + .view` 여백으로 본문을 가리지 않는다.
- **④ `④ 설정` 상단 `🛡️ 전체 백업·복원` 카드 (`#backupCard`, `#updateCard` 바로 아래)**
  - `💾 전체 백업 (JSON)` → `council_backup_full_YYYY-MM-DD.json` (`schema: council-backup/1.0` · `state` 에 장부·행사·회비·할일·규칙팩·조직도·예산계획·예비 주소 등 **로컬 데이터 100%**).
  - 민감정보: `☐ 🔐 팀 연결 설정(firebaseConfig)도 함께 담기` — **기본 꺼짐**(끄면 `config`·세션 uid/email 제거). Gemini API 키는 localStorage 별도 보관이라 어느 쪽에도 담기지 않는다.
  - `📂 백업 불러오기` → 파일 선택 즉시 복원. 백업에 `firebaseConfig` 가 빠져 있고 지금 기기에 팀 연결 설정이 있으면 **그 연결은 그대로 유지**한다.
  - `🌐 예비 주소 (선택)` 입력칸 + `💾 저장` / `지우기` — 빈 칸 기본 · `https://` + 점 있는 호스트만 허용(잘못된 주소는 저장 거부 토스트).
- **버전**: `APP_VERSION v1.3.4` · `index.html` 푸터 v1.3.4 · `sw.js CACHE_NAME = my-council-app-v1.3.4` · `styles.css` `.offline-banner`·`.top.has-offline + .view`·`.backup-card` 추가 · `firebase/firestore.rules` 변경 없음.
- **검증**: `verify_v134_offline.py` **67/67 PASS** — A 정적 검사 13 · B 정상 부팅 5 · C 백업 카드·예비 주소 10(잘못된 주소 6종 거부) · D 전체 백업→비우기→복원 라운드트립 12 · E **주 서버 404(계정 정지 모사) 생존 18**(캐시로 100% 오픈·배너+예비 주소 버튼·캐시 10개 보존·🔄 404/500/비HTML 200 안전 가드·404 중 행사 등록·저장·재오픈·200 복귀 시 정상) · F 완전 오프라인 생존 7 · G 콘솔/페이지 오류 0(404·오프라인 모사 중 예상된 `Failed to load resource` 5건만 정상 분류).
  회귀: `verify_v130_pin.py` 88/88 · `verify_v124_role_invite.py` 53/53 · `verify_v123_refresh.py` 50/50 · `verify_v120.py` 188/188 · `verify_v110_collab.py` 101/101 · `verify_v121_invite.py` 53/53 · `verify_v122_autofill.py` 36/36 · `verify_v100.py` 114/115(미통과 1건은 기준일 고정 기대값 F3 — v1.3.3 기준선과 동일) · `verify_v133_shortlink.py` 37/38(미통과 1건 B8 은 외부 is.gd 라이브 리다이렉트 — 기준선과 동일) · 실서버 스모크 `work/verify_council_live_smoke.py` **72/72**(`COUNCIL_SMOKE_URL` 로컬 서빙 대체 실행 · GitHub 계정 정지로 라이브 확인은 대기).
- **산출물**: `tool-results/pwa_council_v134_offline_banner_390_dark.png`(404 상태 · 오프라인 배너 + 예비 주소 버튼) · `tool-results/pwa_council_v134_backup_card_390_dark.png`(④ 설정 · 전체 백업·복원 카드 + 예비 주소) · `tool-results/pwa_council_v134_offline_results.json`.

## 1.00d v1.3.3 — 1줄 짧은 초대 링크 (is.gd · CORS 실측 · 실패 시 긴 링크 자동 폴백)

- **요청**(우영님 2026-12-30): “링크는 최소한으로 줄이고 깔끔하면 좋겠다.” · “QR 코드 없이 `짧은 단축 링크 (1줄 깔끔!)`만” — 인쇄할 때는 QR 코드가 좋지만 손가락이 가는 곳이 없어 QR 없이 **1줄 링크만** 쓰기로 정했다.
- **실측으로 고른 무료 단축 서비스 — is.gd JSON API**
  | 후보 | 생성 응답 CORS 헤더 | 301 `Location` 의 `#cfg=` 해시 | 결론 |
  |---|---|---|---|
  | `https://is.gd/create.php?format=json&url=…` | **`Access-Control-Allow-Origin: *`** | 원래 링크 전체(해시 포함) 그대로 | **채택** |
  | `https://is.gd/create.php?format=simple&url=…` | 없음(브라우저 fetch 차단) | 유지 | 미사용 |
  | `https://tinyurl.com/api-create.php?url=…` | `https://tinyurl.com` 만 허용(교차 출처 차단) | 유지 | 미사용 |
  | `https://da.gd/shorten?url=…` · `https://spoo.me/` · `https://clck.ru/--?url=…` | `*`(참고 후보) | 유지 | 예비 후보(미채택) |
  - 브라우저에서 실제 `fetch` 로 확인: GitHub Pages 출처(`https://sajo2210-star.github.io`) → is.gd JSON 응답 `{ "shorturl": "https://is.gd/xxxxxx" }` 정상 수신(`res.type='cors'`) · 단축 링크로 이동하면 최종 주소에 `?join=demo-team&code=482910#cfg=<base64url>` 해시가 그대로 도착 → 앱의 기존 초대 진입(`applyInviteFromLocation`)·승인번호 자동 채움이 100% 그대로 동작한다.
  - `#cfg=` 는 원래도 서버로 전송되지 않는 URL 조각이라 단축 서비스에는 해시가 포함된 **전체 긴 링크**를 넘기고, 단축 서비스의 `Location` 헤더가 해시까지 보존한다(실측 확인).
- **카톡 초대장 문구 초슬림 (성공 시 정확히 5줄)**
  ```
  [로컬크리에이터학생회] 초대장
  직위: 회장비서
  승인번호: 482910
  링크: https://is.gd/xxxxxx
  (링크 누르고 이름+번호만 입력하면 끝!)
  ```
- **실패·오프라인 폴백**: 단축 서비스 오류 · 잘못된 응답 · 오프라인(`navigator.onLine === false`) · 6초 타임아웃(`AbortController`) → 기존 긴 링크(`?join=…&code=…#cfg=…`)로 자동 대체한 같은 5줄 문구 + 초대장 카드 아래 작은 안내 1줄 **`단축 링크 연결이 잠시 안 돼 기본 링크로 만들었어요.`**(`#pinShortNote`). 초대 생성·복사는 그대로 정상 동작.
- **캐시·재사용 (다시 호출하지 않음)**
  - `invites/{pin}.shortUrl` 문서 필드(생성 시 함께 저장 · `firestore.rules` `inviteValid()` 는 `code/role/presetKey/roleLabel/active` 만 검증하고 추가 필드를 막지 않아 **규칙 수정 없음**) · 목록에서 처음 단축할 때만 `inviteStore().update(orgId, pin, { shortUrl })` 1회(실패해도 로컬 캐시로 계속).
  - `c.shortLinks[pin]` (localStorage 저장 · 새로고침 유지 · `loadInvites` 때 문서 `shortUrl` 로 수화) · `ui.lastPinInvite.shortUrl`.
  - 방금 만든 초대장 카드 `[📋 초대장 복사]` · 활성 초대장 목록 `[📋 복사]` 모두 저장된 단축 링크를 그대로 재사용(서비스 재호출 0). 활성 목록에는 `🔗 https://is.gd/…` 1줄 표시.
  - 만드는 동안 버튼은 `⏳ 짧은 링크 만드는 중…`(disabled) 로 잠금.
- **노출(검증용)**: `Council.collab.shortenInviteUrl` · `isValidShortUrl` · `inviteShortLinkOf` · `cacheInviteShortLink` · `ensureInviteShortUrl` · `setShortLinker(fn)`(테스트 훅) · `SHORTLINK_SERVICE`.
- **버전**: `APP_VERSION v1.3.3` · `index.html` 푸터 v1.3.3 · `sw.js CACHE_NAME = my-council-app-v1.3.3` · `styles.css` `.pin-short-line`·`.pin-short-note` 추가 · `firebase/firestore.rules` 변경 없음(v1.3.0 그대로).
- **검증**: `verify_v133_shortlink.py` **38/38 PASS** — A 정적 검사(버전·is.gd JSON·mode:'cors'·6초 타임아웃·5줄 문구 템플릿·폴백 안내·규칙 호환) · B 실제 is.gd 호출(JSON shorturl·ACAO `*`·`format=simple`/tinyurl 미사용 근거·301 Location == 긴 링크 전체·`#cfg=` 디코드 == firebaseConfig 7키) + 브라우저 CORS fetch·단축 링크 이동 후 해시 유지 · C 회장 초대장 만들기(버튼 잠금 → 5줄 문구·호출 1회·`invites/{pin}.shortUrl` 저장·캐시·목록 1줄·재복사 재호출 0·390/1280 넘침 0) · D 실패/잘못된 응답/오프라인 폴백 + 안내 1줄 · E 새로고침 캐시 유지·`loadInvites` 수화·목록 첫 복사만 호출+`update({shortUrl})`·두 번째 복사 재호출 0 · F 긴 링크 진입 그대로 동작 · G 콘솔/페이지 오류 0.
  회귀: `verify_v130_pin.py` 88/88 · `verify_v124_role_invite.py` 53/53 · `verify_v123_refresh.py` 50/50 · `verify_v110_collab.py` 101/101 · `verify_v100.py` 115/115 PASS · 실서버 스모크 `work/verify_council_live_smoke.py` **72/72 PASS**(신규 L65~L69: 초대장 5줄·shortUrl 저장·실제 is.gd 호출·301 Location 일치).
  - ⚠️ **배포 확인 메모(2026-12-30 22:2x)**: 커밋 `b798c4c` 을 `main`·`gh-pages` 로 push 성공 응답(`104ec53..b798c4c`)을 받은 직후 GitHub 계정 **`sajo2210-star` 가 정지(suspended)** 되어 `https://sajo2210-star.github.io/…` 의 모든 앱 페이지가 404(`gh api` 403 "Sorry. Your account was suspended")가 됐다. 그래서 라이브 페이지에서의 최종 확인은 못 했고, 위 스모크 72/72 는 같은 커밋을 로컬 HTTP 서버(`COUNCIL_SMOKE_URL=http://127.0.0.1:8791/`)로 서빙해 대체 실행한 결과다(`pwa_council_v133_live_results.json` 의 `url` 필드 = 로컬 주소). 계정이 복구되면 `gh-pages` 그대로 서빙되는지 `COUNCIL_SMOKE_URL` 없이 한 번 더 스모크를 돌려야 한다.
- **산출물**: `tool-results/pwa_council_v133_short_invite_390_dark.png`(390px 다크: 방금 만든 초대장 5줄 + `🔗 https://is.gd/…` 목록 1줄) · `tool-results/pwa_council_v133_short_results.json` · `tool-results/pwa_council_v133_live_390_dark.png` · `tool-results/pwa_council_v133_live_short_invite_390_dark.png` · `tool-results/pwa_council_v133_live_results.json`.

## 1.00c v1.3.2 — 읽기 전용(viewer) 🔴 권한 오류 배지 수정 · 👥 팀원 관리 (직책+권한 한 번에 변경)

- **증상①**(우은신님 폰 실사용 사진 2026-12-30): `회장비서`(`viewer`, `canAudit:false`)로 이름+6자리 승인번호 입장 성공, 행사·남은 예산 354,500원·기한 미준수 2건·읽기 전용 배너까지 정상인데 **헤더 동기화 칩만 빨간 `🔴 권한 오...`**.
  - **원인**: Firestore 규칙 `match /members/{uid} { allow read: if signedIn() && (request.auth.uid == uid || isAdmin(orgId) || canAudit(orgId)); }` — `members` **컬렉션 전체 목록**은 회장·감사 권한만 읽을 수 있는데 `subscribeData()` 가 모든 역할에서 `members` 컬렉션을 구독 → 일반 `viewer` 는 `PERMISSION_DENIED` → `onErr` → `handleCollabError` 가 `c.status='error'` 로 덮었다.
  - **수정**: `canAuditRole()`(= `perm('audit')`) · `canListMembers()`(= `canAdmin() || canAuditRole()`) 를 추가하고 `subscribeMembersList()` 를 `canAdmin() || canAuditRole()` 일 때만 호출. 일반 열람은 기존처럼 `subscribeMember(memRef, uid)` 로 **본인 문서만** 구독. `subscribeMember`·org `rolePresets` 갱신 때 `syncMembersListSubscription()` 으로 역할 변화(viewer↔대의원·회장)에 따라 자동 재구독/해제. `members` 목록에서만 `permission-denied` 가 나면 `console.warn` 만 하고 전체 상태(🟢 실시간 동기화 중)를 덮지 않으며(`membersDeniedSig` 로 같은 권한에서 재시도 방지), `members` 가 아닌 다른 컬렉션의 권한 오류는 기존대로 `🔴 권한 오류` 표시.
  - 검증용 `Council.collab.resubscribeData()` · `Council.collab.canListMembers()` · `Council.collab.teamPermOptions()` · `Council.collab.saveTeamMember(uid)` 노출.
- **추가②** `👥 팀원 관리` 카드 (우영님: “지정했던 권한도 직책도 관리자가 한번에 변경할수 있도록 하는것도 좋을듯”)
  - 회장(`canAdmin()`)으로 로그인 중일 때 `④ 설정` 상단 **`📨 초대장 만들기` 바로 아래**에 노출(`#teamManageCard`). 일반 열람(회장비서·교수님 등)에게는 보이지 않는다.
  - 팀원 행 = **이름 + 현재 직책 배지** / **직책 입력**(`rolePresets` 목록 `datalist` · 새 이름 직접 입력 가능) / **권한 선택 5종**(편집 가능 (총무급) · 열람·의견·감사 (대의원급) · 열람·의견 (부회장급) · 열람·자동 마스킹 (교수님급) · 회장 (관리자)) / **`변경` 버튼 1번**.
  - `[변경]` → `updateDoc(organizations/{orgId}/members/{uid}, { role, roleLabel, roleName, presetKey, canAudit, maskSensitive, status:'active' })` **한 번에** 갱신 → 상대방 기기의 `subscribeMember` 실시간 구독으로 **새로고침 없이 바로** 새 직책·권한 적용.
  - 직책을 목록에 없는 새 이름으로 적으면 `settings.rolePresets` 에 자동 추가 + `organizations/{orgId}.rolePresets` 동기화(merge). 기존 직책 이름을 고르면 권한 선택이 그 직책 권한으로 자동 맞춰진다(`onTeamLabelInput`).
  - 안전장치: **회장 본인 행**은 권한 선택 비활성(`disabled`)·직책 읽기 전용·`나` 배지, 스스로 강등(`App.saveTeamMember`) 시도 시 차단 토스트(`👑 회장님 본인은 권한을 내릴 수 없어요…`). `회장 (관리자)` 프리셋 이름에 다른 권한을 주는 조합도 차단.
  - 고급 설정 안의 기존 ⑤ 팀원 역할 관리·직위 관리·직위 지정 초대는 그대로 유지.
- **버전**: `APP_VERSION v1.3.2` · `index.html` 푸터 v1.3.2 · `sw.js CACHE_NAME = my-council-app-v1.3.2` · `styles.css` `.team-manage-card` 추가 · `firebase/firestore.rules` 변경 없음(v1.3.0 그대로).
- **검증**: `verify_v130_pin.py` **88/88 PASS** — V그룹 신규 23항목: V1~V6 회장비서(viewer·canAudit:false) 입장 → `members` 전체 컬렉션 구독 **0회** · 상태 `online`·칩 `🟢 실시간 동기화 중` · 행사 3건·남은 예산 354,500원 · `resubscribeData()` 뒤에도 구독 0 · V7/V8 대의원↔회장비서 역할 변경 시 재구독/해제 · V9 `members` 목록만 permission-denied → 상태 유지 · V10 events 권한 오류 → `🔴 권한 오류` · V11 회장은 `members` 목록 정상 구독 · V12 팀원 관리 카드가 `📨 초대장 만들기` 바로 아래·직책/권한 5종/`변경` · V13 회장비서 권한 변경 `updateDoc` 1회 payload `{role:'editor', roleLabel:'회장비서', roleName:'회장비서', presetKey:'r_chairsec', canAudit:true, maskSensitive:false, status:'active'}` · V14 새 직책 `홍보간사`+`viewer_audit` payload·프리셋 자동 추가·org 동기화 · V15 회장 본인 강등 차단 · V16 상대방 기기 새로고침 없이 반영 · V17 정적 검사. 회귀 v124(53)·v123(50)·v110(101)·v100(115)·v121(53)·v122(36)·v120(188) PASS · 실서버 스모크 `work/verify_council_live_smoke.py` PASS.
- **산출물**: `tool-results/pwa_council_v132_viewer_online_390_dark.png`(회장비서 화면: 🟢 실시간 동기화 중) · `tool-results/pwa_council_v132_team_manage_390_dark.png`(회장 화면 👥 팀원 관리) · `pwa_council_v132_pin_join_390_dark.png` · `pwa_council_v132_pin_invite_390_dark.png` · `pwa_council_v132_admin_invite_390_dark.png` · `pwa_council_v132_pin_results.json` · `pwa_council_v132_live_390_dark.png` · `pwa_council_v132_live_team_manage_390_dark.png` · `pwa_council_v132_live_results.json`.

## 1.00b v1.3.1 핫픽스 — 세션 자동 복원 · [📨 초대장 만들기] 즉시 폼 · [⚙️ 회장님 로그인 · 연결 열기] 이동

- **증상**(우영님 PC 사진 2026-12-30): ④ 설정 맨 위 `📨 초대장 만들기` 카드가 입력 폼 없이 `먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요. [⚙️ 회장님 로그인 · 연결 열기]` 만 보이는데, 바로 아래 카드는 `✅ sajo2210@gmail.com님, 시작됐어요` · `회장 (관리자)` · `로컬크리에이터학생회` 로 표시됨. `[⚙️ 회장님 로그인 · 연결 열기]` 를 눌러도 아무 변화가 없음.
- **원인 2가지**
  1. `init()` 자동 재연결 조건이 `c.authMode === 'anon'` 또는 `!c.uid` 인 경우만이라, 이메일·Google 로그인 회장은 `c.uid` 가 저장돼 새로고침 시 조건에 걸리지 않음 → Firebase SDK/DB(`collabRt.db`)가 열리지 않아 `inviteStoreReady()` 가 false → 초대장 카드가 로컬 안내로 폴백. 반면 `[✅ 시작됐어요]` 카드는 저장된 `c.uid·c.role` 로 표시되어 모순.
  2. `App.openCollab()` 이 `<details>` 는 펼치지만 `window.scrollTo(0, 0)` 으로 맨 위로 돌아가서, 화면 아래(`📨 초대장 만들기` 아래 여러 접힘 카드 뒤)에 있는 `⚙️ 고급 설정` 이 뷰포트 밖에 있어 "연결이 안 열리는" 것처럼 보임.
- **수정**
  - `init()`: `configured && config && !sim` 이면 로그인 방식과 무관하게 `startCollabAutoConnect()` — `ensureAuthAndStart()` 뒤 설정 탭을 다시 렌더하고, `handleAuthUser()` 에서 uid 가 확정되면 즉시 `render()` → `inviteStoreReady()` true → 초대장 카드가 직위 칩(admin·승인대기 제외)·직접 입력칸·권한 선택·`📨 초대장 + 6자리 번호 만들기` 버튼·활성 초대장 목록으로 바로 전환. `already-logged-in`(초대 링크를 이미 로그인한 상태에서 연 경우)은 기존처럼 덮어쓰지 않음.
  - `startCollabAutoConnect()`: 세션 복원 중에는 `status='connecting'` → 초대장 카드는 `🔄 회장님 로그인 세션을 이어서 여는 중이에요… 잠시만 기다려 주세요.` + `[⚙️ 회장님 로그인 · 연결 열기]` (`#pinInviteLocalNote[data-state=restoring]`), 실제 로그아웃/로컬 상태에서만 기존 `먼저 아래 [회장님 로그인 · 연결]…` 안내.
  - `App.openCollab()`: 두 `<details>` 를 펼친 뒤 `scrollToCollabFold()` 로 `#foldCollab`(`☁️ 팀 공유` summary)을 `scrollIntoView({block:'start'})` + 포커스. 세션이 끊겨 있으면(`!collabRt.db && status !== 'online'`) 자동 재연결도 시작. `window.scrollTo(0,0)` 제거.
  - 버전 `v1.3.1`(앱·푸터) · `sw.js CACHE_NAME = my-council-app-v1.3.1` · `firebase/firestore.rules` 는 규칙 변경 없음(v1.3.0 그대로).
- **검증**: `verify_v130_pin.py` 65/65 PASS (신규 H그룹: 로컬에서 연결 열기 버튼 → `#foldAdvanced.open`·`#foldCollab.open` true + 뷰포트 안 scrollIntoView + summary 포커스 · 이메일 회장 로그인 → 새로고침 → 초대장 카드 즉시 폼·로그인 안내 없음·익명/signOut 재호출 0 · 로그아웃 후 재확인) · 회귀 v124(53) · v123(50) · v110(101) · v100(115) · v121(53) · v122(36) · v120(188) PASS · 실서버 스모크 `work/verify_council_live_smoke.py` PASS.

## 1.00 v1.3.0 새 기능 — 초간단 승인번호 입장 · 회장 [📨 초대장 만들기] · ⚙️ 고급 설정 접힘

- **왜**(우영님): “머리아파 이해가 안되. 조금더 편하게 만들어야겠다…내가 직위를 만들어서 적고, 초대장을 보내면 받은쪽에서 설치후 승인하면 자동으로 사용할수 있게 만들든지, 아니면 회장이 보내준 승인번호를 입력하면 사용할수 있게 하든지 해야 할것같아.” → “번호+이름 입장 (가장 추천)” 선택 · 추가 요청 “초대장에 없는 직위를 적어면 자동으로 직위가 생성되도록 해줘.”
- **받는 분 — `🔑 승인번호로 시작하기`** (`④ 설정` 맨 위 1장 카드): 입력칸 딱 2개 `내 이름` + `승인번호 6자리`(`inputmode="numeric"` `maxlength="6"` 숫자만) + 큰 primary 버튼 `시작하기`.
  - 카톡 초대장 링크(`?join=<orgId>&code=<pin>#cfg=<base64url>`)를 누르면 `firebaseConfig`·팀 ID·승인번호가 자동 저장되고 번호 입력칸에 미리 채워짐 → 이름만 치고 `[시작하기]`.
  - `firebaseConfig`가 연결된 기기면 **Firebase 익명 로그인(`signInAnonymously`)을 뒤에서 자동 호출**(이메일·비밀번호·회원가입·Google 로그인 없음) → `organizations/{orgId}/invites/{pin}` 조회(`active==true && role!='admin'`) → `members/{uid}`에 `{ displayName, role, roleLabel, roleName, presetKey, canAudit, maskSensitive, inviteCode: pin, joinedVia: 'pin', joinedAt, status: 'active' }` 생성 → **승인 대기 없이 즉시 그 직위로 업무 시작**.
  - 잘못된·취소된·admin 승인번호 → `⚠️ 유효하지 않거나 취소된 승인번호예요. 회장님께 다시 확인해 주세요.` (카드+배너+토스트, 익명 세션 로그아웃, members 생성 0건).
  - `auth/operation-not-allowed` → `회장님이 Firebase 콘솔에서 '익명(Anonymous)' 로그인을 한 번 켜 주셔야 해요.` 친절 안내.
  - 아직 `firebaseConfig`가 없는 기기에서 번호만 입력 → `카톡으로 받은 초대장 링크를 한 번 먼저 눌러 주세요.` 안내.
  - 한 번 입장한 기기는 화면 자동 복원 — 새로고침해도 번호를 다시 묻지 않고 `✅ ○○○님, 시작됐어요`(이름·직위) 카드로 이어짐.
- **회장님 — `📨 초대장 만들기`** (`④ 설정` 맨 위 1장 카드, 회장으로 연결됐을 때):
  1. 직위 선택 칩(기본 + 커스텀, `admin`·`pending` 제외) **또는** `직위 직접 입력`(예: 홍보부장, 서기)
  2. 권한 선택 4종 — `편집 가능 (총무급)` / `열람·의견·감사 (대의원급)` / `열람·의견 (부회장급)` / `열람·자동 마스킹 (교수님급)` (칩을 고르면 자동 선택, 필요하면 변경 가능)
  3. `📨 초대장 + 6자리 번호 만들기` → 랜덤 숫자 6자리(`000000~999999`, 활성 번호 중복 회피) → `organizations/{orgId}/invites/{pin}` 저장 — `{ code, role: 'editor'|'viewer', roleLabel, presetKey, canAudit, maskSensitive, createdBy, createdAt, active: true }`
  4. **카톡에 바로 붙여넣을 초대장 문구 자동 생성·클립보드 복사** (`[팀이름] 학생회 앱 초대장 / 직위: … / 승인번호: 482910 / 링크: …?join=…&code=482910#cfg=… / 1) 링크를 누르고 앱을 여세요 2) [내 이름] + [승인번호 6자리]만 입력하면 바로 시작됩니다!`) + `#pinLastInvite` 카드
  5. 활성 초대장 목록 `482910 · 총무부장 · [📋 복사] [취소]` — 취소 시 `active:false`(+`cancelledAt`).
  - **없는 직위 자동 생성**: 직접 입력한 이름이 `rolePresets`에 없으면(예: `홍보부장`, `서기`, `복지국장`) 선택한 권한 등급으로 `settings.rolePresets`에 자동 추가(pending 앞) + `organizations/{orgId}.rolePresets` 즉시 동기화 → 초대 칩 · ⑤ 팀원 역할 관리 드롭다운 · 역할 미리보기 버튼 · localStorage에 바로 반영. 토스트 `새 직위 [홍보부장]이(가) 자동 추가되고 승인번호 482910이 만들어졌어요!` — `admin` 권한 자동 생성은 절대 불가하며 `회장`(관리자)·`승인대기` 이름은 안내 후 차단.
  - 로컬 전용 모드에서는 생성 버튼 없이 `먼저 아래 [회장님 로그인 · 연결]에서 로그인하시면 승인번호를 만들 수 있어요` 1줄 안내(+`⚙️ 회장님 로그인 · 연결 열기` 버튼).
- **`⚙️ 고급 설정 (회장님·개발자용)`** `<details id="foldAdvanced">` 기본 접힘: `firebaseConfig` 붙여넣기 · 3단계 가이드 · Firestore/Storage 규칙 복사 · 이메일/비밀번호·Google 로그인 · 기존 초대 링크 상자 · 직위 관리(프리셋 수정·추가·삭제) · ⑤ 팀원 역할 관리 · 역할 미리보기 · 자동 마스킹이 모두 이 안으로 이동(기능 100% 유지). 회장 기존 이메일/비밀번호 로그인도 그대로 유지.
- **`firebase/firestore.rules` v1.3.0** (앱 내장 규칙 복사 텍스트와 100% 동일): `invites/{code}` 는 숫자 6자리(`^[0-9]{6}$`)·기존 영문/숫자(`^[A-Z0-9]{4,12}$`) 모두 허용 + `role in ['editor','viewer','pending']` · `role != 'admin'` · `presetKey != 'admin'/'president'` · `active == true` 엄격 유지 · `members/{uid}` create 는 익명 로그인(`request.auth != null`)도 유효한 `inviteCode` 와 `displayName`(숫자 6자리면 1자 이상)·role·presetKey·roleLabel·canAudit·maskSensitive 가 초대 문서와 정확히 같을 때만 허용(admin 자동 부여 불가) · `firebase/SETUP_GUIDE_KO.md` 에 **익명(Anonymous) 로그인 켜기** 안내 추가.

## 1.0 v1.2.4 새 기능 — 직위 지정 초대·자동 부여 · 범용 커스텀 직위 · 3단계 가이드 기본 접힘 · 하단 탭바 리디자인

- **왜**(우영님): “회장이 직위를 지정해서 초청하면 자동으로 직위를 부여받고 업무를 시작하는게 맞는거 같은데?” · “받은 사람이 일일이 설정을 새로 해야 하는거네?” · “직위를 수정할수도 추가할수도 있도록 해줘” · “회장은 관리자, 직위 수정이 가능해야해” · “아래의 버튼을 좀더 세련되게 다듬어줘”.
- **직위 지정 초대(`organizations/{orgId}/invites/{code}`)**: `{ code, role: 'editor'|'viewer'|'pending', roleLabel, presetKey, canAudit, maskSensitive, createdBy, createdAt, active: true }`
  - `③ 팀원 초대`(회장/관리자 전용)의 직위 칩 = `💰 총무부장` · `🤝 부회장` · `🎓 교수님` · `🔍 대의원` · `⏳ 승인대기(기본)` — **회장(`admin`) 직위는 칩 없음·생성 불가**. `📋 [직위] 초대 링크 생성·복사` → 랜덤 6자리 코드로 초대 문서 저장 + 링크 복사. 활성 초대 목록(배지·코드·시각·링크 칸) + `📋 링크 복사` + `취소(비활성화)`(`active:false`).
  - 링크 형식: `?join=<orgId>&code=<code>&role=<presetKey>#cfg=<base64url>` (기본 이름 직위는 그대로, 이름을 바꿨거나 커스텀 직위면 `&rl=<직위명>` UI 힌트 추가 — **안내용일 뿐 권한은 서버 문서 기준**).
  - 초대 링크 진입 배너: `🎉 [총무부장] 직위로 초대받으셨어요! 이메일·비밀번호만 입력하면 바로 업무를 시작할 수 있어요.` (role 없는 기존 v1.2.1 링크는 예전 문구 그대로).
  - 로그인/가입 성공 시 `invites/{code}`를 읽어 `active==true && role!=admin && role∈{editor,viewer,pending}` 이면 `members/{uid}`에 `role·roleLabel·roleName·presetKey·canAudit·maskSensitive·inviteCode·joinedVia:'invite'`로 **즉시 부여 → 승인 대기 없이 업무 시작**. 취소·만료된 초대는 `⚠️ 이 초대 링크는 취소되었거나 만료되어 사용할 수 없어요` 안내 후 중단.
  - 로컬 전용(미연결) 모드에서는 칩·버튼만 보이고 `로컬 전용 모드예요 — firebaseConfig 연결 후 초대 링크를 만들 수 있어요` 안내(+토스트), 초대는 만들어지지 않음.
- **`firebase/firestore.rules` v1.2.4** (앱 내장 규칙 복사 텍스트와 100% 동일):
  - `match /invites/{code}` — `allow get: if signedIn();`(단건만) · `allow list: if isAdmin(orgId);`(무단 스캔 방지) · create/update/delete = `isAdmin` + 문서 검증(`role in ['editor','viewer','pending']`, `role != 'admin'`, `presetKey != 'admin'/'president'`, `roleLabel` 1~30자, `code == 문서 ID`, `active == true`).
  - `match /members/{uid}` `create` — 기존 설립자/pending 조건 + **직위 초대 조건**: `validInvite(orgId, inviteCode)`(문서 존재 · `active == true` · `role != 'admin'`) 이고 `request.resource.data.role == invite.role`, `presetKey·roleLabel·canAudit·maskSensitive`·`inviteCode`가 초대 문서와 정확히 같을 때만 생성 허용 → URL `?role=` 조작으로 권한 상승 불가. `update`는 여전히 `isAdmin`만.
  - `canAudit` — 기존 회장·총무부장·대의원 + 직위 프리셋의 `canAudit` 기록으로 판정.
- **범용 커스텀 직위(`settings.rolePresets`)**: 기본 6개 `admin(회장)·editor(총무부장)·vice_president(부회장)·viewer(교수님)·delegate(대의원)·pending(승인대기)` / 항목 `{ key, label, permissionRole: 'editor'|'viewer'|'pending', canAudit, maskSensitive, builtin }`.
  - `④ 설정 → 팀 공유 → 🪪 직위 관리`: 이름 수정 · 권한 유형(편집 가능/열람·의견) · 감사·자동 마스킹 토글 · `＋ 새 직위 추가`(편집 가능 / 열람·의견 / 열람·의견·감사 / 열람·의견·자동 마스킹) · `삭제`(연결된 팀원·활성 초대가 있으면 안내 후 2단계 `삭제 확인`, 그 직위의 초대는 `active:false`).
  - **회장(`admin`)**: 표시 이름 수정 가능(예: 회장 → 학생회장) · 관리자 권한 고정(강등 불가) · 삭제 버튼 없음(API 호출도 차단).
  - 수정·추가한 직위는 `③ 팀원 초대` 칩·`⑤ 팀원 역할 관리` 드롭다운·`역할 미리보기` 버튼·초대 배너·안내문에 즉시 반영. 팀 연결 시 `organizations/{orgId}.rolePresets`로 동기화되어 팀원 기기에도 내려옴.
- **3단계 Firebase 가이드 기본 접힘**: `<details class="collab-guide" id="collabGuide">` · `<summary>▶ 새 팀을 처음 만드는 회장님만 펼쳐 보세요 (무료 Spark 요금제)</summary>` · 기본 닫힘. `Firestore/Storage 규칙 복사` 버튼은 접힘과 무관하게 항상 보임.
- **하단 탭바 리디자인**: `①②③④` 원숫자 → 인라인 SVG 라인 아이콘(22px · stroke 1.9 · 캘린더/체크리스트/방패 체크/슬라이더) + 라벨(`행사·할 일·감사·설정`) 세로 2단 · 반투명 블러 바(`backdrop-filter: blur(14px) saturate(1.4)`) · 활성 탭만 은은한 둥근 알약(`border-radius:14px`) + 강조색 · 인셋 네모 테두리·하단 막대 제거 · **탭바 오른쪽 위 버전 글씨 제거**(버전은 푸터 `#footerVersion`/`#version`·④ 설정 카드) · 터치 높이 57px(≥56) · 390px 4탭 좌우 대칭·넘침 0.
- **검증**: `verify_v124_role_invite.py` 53/53 PASS · 회귀 115/101/188/53/36/50 PASS · 실서버 스모크 PASS.

## 1.0b v1.2.3 새 기능 — 1탭 새로고침·새 버전 자동 감지·탭바 확대·카피라이트 푸터

- **왜**: 아이폰 홈 화면 PWA가 이전 버전을 붙잡고 있어서 재부팅까지 해야 새 버전으로 바뀌던 문제(우영님: "새로고침 버튼을 넣어야겠어..폰을 재부팅했어.").
- **헤더 `🔄` 버튼**(`.top-sub` 맨 오른쪽 · 테마 버튼 옆 · `aria-label="새로고침 · 최신 버전 확인"`) + **④ 설정 상단 카드 [🔄 최신 버전으로 새로고침]**(`#btnSettingsRefresh` · primary 전체 폭 · 버전 배지).
- **`forceUpdateApp()` 동작 순서**:
  1. 버튼 진행 상태 표시 — 설정 버튼 `⏳ 확인 중…` · 헤더 버튼 `⏳` · `aria-busy=true` · 중복 클릭 잠금.
  2. `navigator.onLine === false` 또는 `./sw.js?_probe=…` 네트워크 확인 실패 → **캐시를 지우지 않고** 토스트 `오프라인 상태라 업데이트할 수 없어요 — 인터넷에 연결된 뒤 다시 눌러 주세요` 만 표시(빈 화면 방지).
  3. `registration.update()` → 대기 중 SW(`reg.waiting || reg.installing`)가 있으면 `postMessage({type:'SKIP_WAITING'})` → `controllerchange` 대기(최대 1.2초).
  4. `caches.keys()` 중 **`my-council-app-*` 접두사 캐시만 삭제**(다른 앱 캐시 보존). **`localStorage`(`council_app_v1_state`)의 행사·장부·영수증·`firebaseConfig`·테마 설정은 읽지도 쓰지도 않는다.**
  5. `location.replace(현재 URL + ?_v=<timestamp>)` 로 최신 리소스 즉시 로드 → `init()` 첫 줄 `cleanRefreshParam()` 이 `history.replaceState` 로 `_v` 를 지워 주소창을 깨끗하게 유지.
- **새 버전 자동 감지**: `visibilitychange`(앱이 포그라운드로 올 때) + 시작 시 `registration.update()` → `updatefound`·새 워커 `statechange(installed/activating/activated)`(기존 controller 가 있을 때만 = 첫 설치 제외) → 헤더 아래 슬림 배너 `🆕 새 버전이 있어요! [업데이트]`(`#btnUpdateChip` · 헤더 `has-update` · 본문 패딩 자동 확보). 배너를 누르면 위 `forceUpdateApp()` 실행.
- **`sw.js`**: `CACHE_NAME = "my-council-app-v1.2.3"` · `message` 이벤트에서 `SKIP_WAITING` 수신 시 `self.skipWaiting()` · `activate` 는 `my-council-app-*` 캐시 중 현재 캐시가 아닌 것만 삭제(같은 출처의 다른 앱 캐시 보호). `register('./sw.js', {updateViaCache:'none'})`.
- **하단 탭바 시인성·터치 영역 확대**: 4탭 `15px` · 굵기 `700`(활성 `800`) · 터치 높이 `57px`(≥56) · 탭바 `66px` · 활성 탭은 `--accent-weak` 필 배경 + 인셋 테두리 + 30×4px 하단 강조 바 · 390px에서 4탭 한 줄(각 92px)·넘침 0.
- **카피라이트 푸터**(`#appFooter`, body 마지막 · 하단 탭바 위 · `@media print` 에서 자동 숨김): `© 2026 최우영 · 경남대학교 로컬크리에이터학과 학생자치회 · MIT License (오픈소스, 누구나 자유롭게 사용)` + `학생회 자동화 v1.2.3 · 오프라인 동작 · 광고·추적 없음`. `body` flex-column + `min-height:100vh` 로 짧은 화면에서도 맨 아래에 붙고, 탭바 높이만큼 아래 여백 확보.
- **검증**: `verify_v123_refresh.py` 50/50 PASS · 회귀 115/101/188/53/36 PASS · 실서버 스모크 PASS.

## 1.1 v1.2.2 수정 — 다크모드 자동완성 가독성 + 모바일 초대 링크 슬림

- **원인**: `input[type=email]`·`input[type=password]`가 공통 입력칸 테마 스타일에 빠져 있어 iOS가 흰 배경으로 그리고, 여기에 `-webkit-autofill`(카톡·Safari 자동완성)이 걸리면 흰 배경에 연회색 글자로 렌더링됐다.
- **입력칸 테마 스타일 확장**: email·password·search·url·tel 타입까지 공통 테마(`background:var(--bg-input)` · `color:var(--text)` · `caret-color:var(--text)`) 적용.
- **자동완성 규칙**: 다크 `[data-theme="dark"]` → `-webkit-box-shadow:0 0 0 1000px var(--bg-input) inset !important` · `-webkit-text-fill-color:#f8fafc !important` · `caret-color:#f8fafc` · `color-scheme:dark` / 라이트 `[data-theme="light"]` → 밝은 배경 유지 + `#0f172a !important` · `color-scheme:light`. `input:hover/focus/active`·`textarea`·`select`까지 포함.
- **플레이스홀더 대비**: `--placeholder` 변수(라이트 `#5B6472` / 다크 `#9FB0C7`)로 다크·라이트 모두 WCAG AA(≥ 4.5:1) 이상 — 실측 이메일 칸 글자 15.51:1 · 플레이스홀더 8.48:1(다크) / 17.74:1 · 5.98:1(라이트).
- **③ 팀원 초대 링크 칸**: `copybox invite-link` — 한 줄 `white-space:nowrap` · 높이 48px · `overflow-x:auto` 가로 스크롤(긴 `#cfg=…` 링크도 화면을 가리지 않음). 텍스트·복사 URL은 원본 전체 그대로(잘라내지 않음).
- **복사 버튼**: `📋 초대 링크 복사`를 primary 버튼으로 링크 칸 바로 아래(6px 간격)에 배치 — 390px에서는 전체 폭.

## 1.2 v1.2.1 새 기능 — 원클릭 자동 연결 초대 링크 + 기본 다크모드

- **초대 링크 형식**: `https://sajo2210-star.github.io/my-council-app/?join=<orgId>&code=<inviteCode>#cfg=<base64url(JSON)>`
  - `#cfg=`(URL 해시)에 현재 기기의 `firebaseConfig` 7개 키(apiKey·authDomain·projectId·storageBucket·messagingSenderId·appId·measurementId)를 UTF-8 base64url JSON으로 담는다.
  - 해시는 브라우저가 서버로 보내지 않고 Referrer에도 남지 않는다. 저장소 소스 코드에는 어떤 키·프로젝트 ID도 하드코딩하지 않는다(100% 범용 BYO).
  - `③ 팀원 초대`에 “팀원은 **링크만 누르면 자동 연결** → 이메일·비밀번호 입력 후 가입 → 회장 승인 후 사용합니다.” 안내.
  - `firebaseConfig`가 없거나 인코딩 결과가 1,500자를 넘으면 기존 `?join=<orgId>` 형태로 안전하게 fallback.
- **초대 링크로 들어오면**: `#cfg=` 디코드·검증(apiKey·projectId 필수) → `localStorage`의 `settings.collab.config`에 자동 저장 → 팀 ID·초대 코드 자동 채움 → Firebase 자동 연결 → `④ 설정 → 팀 공유` 카드 자동 펼침 + 상단 초록 배너 “🎉 팀 초대 링크가 자동 적용됐어요! …” + `② 로그인 · 팀 합류`(이메일·비밀번호·[처음이면 계정 만들기]) 바로 열림. 새 기기는 첫 온보딩을 건너뛰고 바로 로그인 화면으로 간다. 주소창의 `#cfg=`는 적용 후 `history.replaceState`로 정리.
- **손상된 링크**: `#cfg=INVALID` 같은 값이 와도 크래시 없이 “초대 링크의 Firebase 설정(#cfg)이 손상되어…” 친절 안내만 표시(자동 연결하지 않음).
- **이미 로그인된 상태**: 현재 계정을 덮어쓰지 않고 안내 배너만 표시(같은 팀이면 “이미 로그인”, 다른 팀이면 [로그아웃] 후 다시 열기 안내).
- **기본 테마 = 다크모드**: 첫 접속·미설정 기기는 `data-theme="dark"`로 시작한다(사용자가 직접 라이트를 골라 저장한 경우에만 `light` 유지). 헤더 테마 버튼은 현재 모드에 따라 **`☀️ 라이트` / `🌙 다크`** 라벨과 `aria-label`을 표시하고, 한 번 탭하면 즉시 전환·저장된다.

## 2. v1.2.0 새 기능 (2026 실제 `인수장부` 점검 결과 기반)

### 2.1 A4 영수증 부착 양식 — 6줄 + 보조 증빙 2장 나란히 + 캡션
- 상단 6줄 정확 포맷: **행사명 / 내용 / 지출처 / 지출일 / 금액 / 영수증번호** (`@media print` A4 1쪽, 결제 라벨은 별도 `k2`).
- 하단 영수증 이미지 슬롯 **최대 2장 나란히**: `영수증 사진`(슬롯 1·클라우드 업로드) + `보조 증빙`(슬롯 2·배달주문서/카드전표/전자영수증 등) — 각 슬롯 아래 **한 줄 캡션** 입력·인쇄 반영
  (예: `배달시 영수증`, `출력 상태가 흐릿하여 전자영수증 추가 첨부`).
- 390px 미리보기는 폭에 맞게 축소, 인쇄 미디어에서는 `#printRoot`만 표시. 검증 산출물 `tool-results/pwa_council_v120_receipt_a4.pdf`(1쪽).

### 2.2 학번별 회비 규칙 · 학년도 롤오버 · 연간 배분 계산기 (규칙팩 범용)
- `rulepack.duesByCohort`: 기본 프리셋 `{"24학번":75000,"25학번":75000,"26학번":150000,"27학번":150000}` — ④ 설정에서 학번 이름·금액 자유 추가/수정/삭제.
- `rulepack.fiscalYear`(기준 학년도, 기본 2026) · `rulepack.studyYears`(재학년수 기준, 기본 3) · `rulepack.defaultFreshmanDues`(신입생 기본 회비 150,000) 모두 편집 가능.
- **학년 자동 계산**: `grade = fiscalYear − 입학년도 + 1` (26학번 → 2026년 1학년 · 2027년 2학년 · 2028년 3학년).
- **졸업 학번 자동 제외**: `grade > studyYears` → `졸업(배분 제외)` 배지, 연간 배분 합계에서 제외. (예: `studyYears=3`, `fiscalYear=2027` → 24학번 제외 · 25/26/27학번 포함 / `fiscalYear=2028` → 25학번 제외 · 26/27/28학번 포함)
- **신입생 학번 자동 생성**: 기준 학년도를 올렸을 때 `fiscalYear % 100`학번(예: 27학번, 28학번)이 목록에 없으면 자동으로 행 추가(회비=`defaultFreshmanDues`, 인원수 0).
- **연간 배분 계산기 카드**(③ 감사): 학번별 인원수 입력 → `학번별 합계 = 인원 × 회비`, `연간 배분액 = (인원 × 회비) ÷ studyYears`, `총 연간 가용액 = Σ 연간 배분액`.
- 가용 예산 1줄 요약: `이월금 + 올해 수납액(전자장부 수입 합계) − 특별예산 = 일반 행사 배분 가능액`.
- `fiscalYear`·`studyYears`·인원수를 바꾸면 즉시 모든 라벨·졸업 제외·배분액이 재계산된다.

### 2.3 특별예산 편성 (`rulepack.specialBudgets`)
- `목적명 · 인원/수량 · 단가 → 금액 자동(수량 × 단가)` 자유 추가/수정/삭제. 기본 예시: `과티 제작·배부 20명 × 30,000원 = 600,000원`.
- 총 가용 예산에서 특별예산을 먼저 별도 표시하고 **`특별예산 제외 일반 행사 배분 가능액`** 1줄 실시간 계산.

### 2.4 주요 행사 6종 프리셋 (`rulepack.presetEvents`) + 예산 배분표
- `미래라이프대학 체육대회 · 로컬크리에이터학과 종강총회 · 경남대학교 축제 · 로컬브랜딩 현장체험 및 탐구 · 입학식 · 졸업식`
  (④ 설정에서 이름 자유 추가/수정/삭제).
- 행사별 **원클릭 `＋ 행사 추가`**(행사+문서 4종 자동 생성, `presetName` 연결, 배정 예산→`budgetPlanned`) / 이미 만들었으면 `행사 열기 ›`.
- 행사별 **배정 예산** 입력 → `배정 합계 vs 가용 예산 잔여액` 실시간 표시(초과 시 🔴 배지) + **집행(전자장부 지출) 자동 연동** → 잔액 = 배정 − 집행.

### 2.5 전자장부·예산 배분표 Excel(CSV UTF-8 BOM) 1클릭 내보내기
- ③ 감사 전자장부 요약 상단과 ④ 설정 백업에 `📊 엑셀(CSV) 내보내기` · `🔒 마스킹 엑셀(CSV) 내보내기` · `📊 예산 배분표 CSV` 버튼.
- BOM(`\uFEFF`) + CRLF로 한국어 윈도우 Excel 글자 깨짐 0.
- 전자장부 컬럼: `번호, 거래분류, 거래일자, 행사명, 통장내역, 품목상세, 영수증번호, 거래금액, 비고/기한미준수` + 하단 `수입총액 · 지출총액 · 합계` 행.
- 마스킹본: 이름 `○○○` · 연락처 `010-****-3333` · 계좌 `207-****-****-**` (전화 마스킹이 계좌를 잘못 먹지 않도록 lookaround 처리).
- **예산 배분표 CSV**: `[특별예산] · [학번별 회비 · 연간 배분] · [주요 행사 배분] · [가용 예산 요약]` 4개 섹션.
- **연말 인수인계**: `📦 2026~2027 결산+규칙팩 JSON` (`council_yearend_2026-2027_YYYY-MM-DD.json`, schema `council-yearend/1.0` — rulepack·duesByCohort·duesStatus·ledgerTotals·행사 결산·state).

### 2.6 통장 거래내역(CSV) 자동 대조 — 읽기 전용 비교
- `🏦 통장 CSV 불러오기` → 날짜/적요/입금/출금 자동 파싱. 헤더 유연 매칭(`거래일/일자`, `적요/통장내역/내용`, `입금/예금하신금액`, `출금/찾으신금액`, `잔액`, 단일 `거래금액`+`입출금` 폴백), 구분자 자동(쉼표/탭/세미콜론), UTF-8 → 깨짐 시 EUC-KR 재디코딩.
- 전자장부와 자동 매칭: `🟢 일치 / 🟡 금액 차이 / 🔴 통장에만 있음(누락 의심) / ⚪ 장부에만 있음` 1줄 배지 + 상세 목록. **장부는 바뀌지 않음**.

### 2.7 K-YOULIFE 입력 마감 D-day 신호등 배지
- 모든 수입·지출(전자장부 행·영수증 카드)에 거래일 기준 `rulepack.deadlines.ledger_entry`(당일 포함 N번째 영업일 23:29, 주말·공휴일 제외) 마감을 계산.
- 🟢 여유(3영업일+): `K-YOULIFE D-N (마감 MM-DD 23:29 · 영업일)` · 🟡 임박(D-2~D-DAY): `K-YOULIFE 마감 임박 · D-N` / `오늘 23:29 마감!` · 🔴 초과: `기한 미준수 (+N일 경과 · 달력일)` · ☑ `완료`.
- 1탭 `kYoulifeEntered` 체크박스(전자장부 목록·K-YOULIFE 대기 목록·영수증 카드) → 완료 배지 전환·집계 제외. 상단 요약 칩 `입력 대기 N건 · 임박/초과 M건` + 🟢🟡🔴☑ 카운트, 마감 영업일 수를 바꾸면 즉시 재계산.
- 샘플의 기존 영수증(`ledgerEntered=true`)은 완료로 집계된다.

### 2.8 목적 및 취지 ✨ AI 추천글 (BYO Gemini + 오프라인 템플릿 + 프롬프트 복사)
- 행사 워크스페이스 **① 기획안**에 `행사장소 · 대상인원 · 시작일 · 종료일 · 예산(원) · 목적 및 취지` 필드와 K-YOULIFE 사업계획서 복사 블록 연동(`사업 내용(목적 및 취지)`).
- 목적 및 취지 바로 위 버튼 3종:
  1. `✨ Gemini 추천글 생성` — **BYO Gemini 키**(④ 설정 → ✨ AI 추천글, **이 기기 localStorage `council_app_v1_gemini_key`에만 저장**·상태/백업 JSON 미포함·하드코딩 없음). 도입 1~2문장 + `1. 핵심목적: ... 2. ... 3. ... 4. ...` 형식으로 생성 → 미리보기 → `✔ 이 글로 적용` 1탭. 키가 없으면 친절한 안내 + 아래 옵션 버튼을 바로 표시(크래시 없음).
  2. `📝 기본 템플릿 채우기` — 오프라인 즉시: `체육대회 / 종강총회·종강페스타 / 대학교 축제 / 로컬브랜딩 현장체험 / 입학식 / 졸업식 + 일반 행사 fallback`, 장소·대상 자동 치환 후 수정 가능.
  3. `📋 AI 프롬프트 복사` — 행사명·장소·대상·예산·키워드가 치환된 질문 프롬프트를 클립보드로 복사(무료 제미나이/ChatGPT 웹용).

## 3. v1.1.0 — Firebase 팀 공유 · 5개 역할 RBAC 프리셋

### 3.1 100% 범용 BYO (Bring Your Own Firebase)
- 저장소에는 **키·프로젝트 ID가 하나도 없다**. 사용자가 **④ 설정 → ☁️ 팀 공유 (Firebase · 실시간 · BYO)** 에
  자기 Firebase 프로젝트의 `firebaseConfig`를 붙여넣으면 그 자리에서 팀 공유 모드로 전환된다.
- **Firebase를 연결하지 않은 사용자는 로컬 `localStorage` 오프라인 모드로 동작**한다(v1.0.0과 동일).
  Firebase JS SDK(`https://www.gstatic.com/firebasejs/11.6.0/...`)는 **연결 버튼을 누른 뒤에만 동적 import**.
- 요금제는 **Spark(무료)**. 영수증 사진은 브라우저에서 **긴 변 1280px · JPEG q0.75** 로 압축(`Council.collab.compressPhotoDataUrl`).

### 3.2 확정 5개 역할 권한표 (회장이 팀원 역할 관리에서 언제든지 변경)
| 역할 | 표시 | 할 수 있는 일 | 막히는 일 |
|---|---|---|---|
| `president` (기존 `admin`) | 회장 | **모든 권한** — 편집·삭제·규칙팩·팀원 역할 변경·백업·감사·의견 | — |
| `treasurer` (기존 `editor`) | 총무부장 | **수입·지출 입력 / 출력(CSV·A4 인쇄·복사) / 수정** + 영수증 업로드·수정 + 할 일 완료 + 의견 + 감사 판정 | 삭제, 규칙팩 수정, 팀원 권한 변경, 백업 |
| `vice_president` | 부회장 | **열람 + 의견 남기기** | 수정·삭제·감사 판정·규칙팩·역할 변경 |
| `professor` (기존 `viewer`) | 교수님 | **열람 + 의견 + 민감정보 자동 마스킹 기본 켜짐** | 수정·삭제·감사 판정 |
| `delegate` | 대의원 | **열람 + 수입·지출 의견 + 감사**(감사 탭 판정·지적 코멘트) | 장부·행사·영수증 수정·삭제 |
| `pending` | 승인 대기 | 승인 대기 화면만 | 자료 읽기까지 차단(보안 규칙) |

- **하위 호환 매핑**: `admin→president`, `editor→treasurer`, `viewer→professor` (기존 저장본·회원 문서·미리보기 키 그대로 동작).
- **역할 변경 UI**: 회장이 팀원 역할 드롭다운(회장·총무부장·부회장·교수님·대의원·승인 대기)에서 언제든 변경 저장, `auditLogs` 기록.
- **미리보기**: `🧪 역할 미리보기` 버튼 6종(🏛 회장 · 💰 총무부장 · 🤝 부회장 · 🎓 교수님 · 🔍 대의원 · ⏳ 승인대기) + 해제.
- UI(버튼 숨김·입력 잠금) + 동작 가드(`perm`) + **Firestore/Storage 보안 규칙(서버 강제)** 3중 차단.
- 감사 탭에 **💬 감사 의견 · 지적 코멘트** 카드(모든 승인 역할 작성 가능 · 감사 판정 셀렉트는 회장·총무부장·대의원 활성).

### 3.3 보안 규칙 (`firebase/firestore.rules`, `firebase/storage.rules`)
- 로그인 필수 + `organizations/{orgId}/members/{uid}.role` 검증, `canonRole(r)` 로 하위 호환 별칭 매핑:
  - 읽기 `president·treasurer·vice_president·professor·delegate`(+ 기존 admin/editor/viewer) / 쓰기 `president·treasurer` / 삭제·역할 변경·규칙팩 `president` / 감사 판정 `president·treasurer·delegate` / `pending` 은 읽기도 불가
  - 팀 개설: `createdBy == request.auth.uid` 인 사람만 `president`(또는 기존 `admin`) member 생성
  - 팀 합류: 본인 member 문서를 `pending` 으로만 생성, **초대 코드 일치를 규칙에서 검증**
  - 코멘트: 읽기 가능한 역할이면 본인 이름(`authorUid == auth.uid`)으로 작성 가능 · `auditLogs`: 추가만 가능, 수정·삭제 불가
- 앱의 **📋 Firestore 규칙 복사 / 📋 Storage 규칙 복사** 내용과 파일은 100% 동일(검증 C8·RB43).
- 초보자용 **3단계 가이드 카드** + `firebase/SETUP_GUIDE_KO.md`.

### 3.4 동기화·충돌 안전장치
- Firestore 구조(문서 단위 분리): `events/{id}`, `docs/{id}`, `receipts/{id}`, `ledger/{id}`, `audits/{id}`, `org/{id}`, `todos/{id}`, `comments/{id}`, `rulepack/current`, `meta/settings`, `members/{uid}`, `auditLogs/{id}`.
- **로컬 → 클라우드 첫 업로드(마이그레이션)** 버튼(회장 전용). **실시간 연결 상태 칩**(`data-sync-state`) · **원클릭 초대 링크** `?join=<orgId>&code=<inviteCode>#cfg=<base64url>` (v1.2.1 · 구형 `?join=<orgId>` 도 계속 지원) + 6자리 초대 코드 · 0.5초 디바운스 문서 단위 동기화.

## 4. v1.0.0 기능 (그대로 유지)

| # | 기능 | 화면 |
|---|---|---|
| 1 | **영업일 D-4 / D+7 기한 자동 계산기** — "당일 포함 N번째 영업일 23:59", 주말·대한민국 공휴일·대체공휴일 2025~2027 내장 + 수동 추가 | ① 행사·워크스페이스·② 할 일 |
| 2 | **행사 1건 워크스페이스(7단계)** — 기획안·예산안·승인요청·영수증·결산안·결과보고서·공지, 표준 파일명·폴더, 남은 예산 1줄, ±15% 경고 | ① 행사 |
| 3 | **영수증 등록** — `MM-DD-NN` 자동 재채번, 할인/수수료 분리, 감사 금지 규정 1줄 배지, A4 부착 양식 인쇄/PDF | 워크스페이스 ④ |
| 4 | **K-YOULIFE 1클릭 복사** — 전자장부 행·발신문서 4종·사업계획서·승인 요청·공지(3줄+전체) + 작성 가능 시간 칩 | 워크스페이스 각 단계 |
| 5 | **전자장부 요약** — 수입·지출·잔액 실시간 합계 + 통장 잔액 일치 체크, 기한 미준수 누적 경고 | ③ 감사 · ④ 설정 |
| 6 | **백업/복원(JSON)** — 내부 원본 vs 공유용 마스킹본, 규칙팩 JSON, 🔒 마스킹 뷰 | ④ 설정 |
| 7 | **PWA** — manifest, 서비스워커 오프라인 캐시(`my-council-app-v1.2.3`), 아이콘, 하단 버전 `v1.2.3`, 헤더 🔄 새로고침 + 새 버전 자동 감지 배너 | 전역 |
| 8 | **확인·승인 코멘트** — 워크스페이스 하단, 읽기 전용도 의견 작성 가능 (+ v1.2.0 감사 의견 카드) | 워크스페이스 · ③ 감사 |

## 5. 2026 실제 사업 3건 역검증 결과 (자동 검증이 매번 확인)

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

## 6. 로컬 실행 · 검증

```bash
# 로컬 서버 (아무 포트)
cd work/my-council-app && python3 -m http.server 8080
# → http://localhost:8080

# v1.0.0 회귀 전수 검증 (115개 항목)
cd work && ./pw my-council-app/verify_v100.py

# v1.1.0 팀 공유·RBAC 검증 (101개 항목)
cd work && ./pw my-council-app/verify_v110_collab.py

# v1.2.0 검증 (188개 항목: A4 6줄+보조증빙 2장+PDF 1쪽 · 학번별 회비/학년도 롤오버/연간 배분 ·
# 특별예산 · 주요 행사 6종+배분표 · CSV BOM/마스킹/예산 배분표 · 통장 CSV 대조 · K-YOULIFE 신호등 ·
# 목적 및 취지 AI 추천글(템플릿 6종·프롬프트·Gemini 키 미입력 안내) · 5개 역할 RBAC · 390/768/1280 넘침 0 · 오류 0)
# v1.2.1 검증 (원클릭 초대 링크: URL 생성·base64url 왕복·자동 적용/자동 연결·손상 링크·이미 로그인· 넘침 0·오류 0)
cd work && ./pw my-council-app/verify_v121_invite.py

# v1.2.2 검증 (다크/라이트 자동완성 가독성·WCAG 대비·390px 초대 링크 칸 48px·전체 링크 복사·넘침 0·오류 0)
cd work && ./pw my-council-app/verify_v122_autofill.py

# v1.2.3 검증 (헤더 🔄·④ 설정 새로고침 카드·온라인 캐시 정리+localStorage 100% 보존+리로드·오프라인 미삭제 토스트·
# 새 버전 자동 감지 배너(임시 복사본에 새 sw.js 배포)·탭바 15px/56px/활성 강조·카피라이트 푸터·넘침 0·오류 0)
cd work && ./pw my-council-app/verify_v123_refresh.py

# v1.2.4 검증 (직위 지정 초대·자동 부여·커스텀 직위 추가/수정/삭제·3단계 가이드 기본 접힘·새 하단 탭바·
# firestore.rules invites/멤버 생성 규칙·390/1280 넘침 0·콘솔/페이지 오류 0)
cd work && ./pw my-council-app/verify_v124_role_invite.py

# v1.3.4 검증 (오프라인 우선 Cache-First sw.js · 200 OK 가드 · ④ 설정 1클릭 전체 백업/복원 · 예비 주소 ·
# 주 서버 404 정지 모사 생존 · 🔄 안전 가드 · 완전 오프라인 생존 · 백업 라운드트립 · 콘솔/페이지 오류 0)
cd work && ./pw my-council-app/verify_v134_offline.py

# v1.3.3 검증 (1줄 짧은 초대 링크: is.gd JSON API 실제 호출·CORS 실측·301 Location #cfg= 보존·5줄 초슬림 문구·
# invites/{pin}.shortUrl 규칙 호환·재복사 재호출 0·실패/오프라인 폴백+안내 1줄·캐시·loadInvites 수화·390px 다크 넘침 0·오류 0)
cd work && ./pw my-council-app/verify_v133_shortlink.py

# v1.3.0 회귀 검증 (v1.3.0·v1.3.1 전체 + V: 회장비서(viewer) members 목록 구독 0·🟢 실시간 동기화 중 유지·권한 오류 방어·
# 👥 팀원 관리 카드 상단 노출·직책+권한 한 번에 변경(updateDoc) payload·새 직책 자동 추가·회장 본인 강등 차단·실시간 반영·넘침 0·오류 0)
cd work && ./pw my-council-app/verify_v130_pin.py

# v1.3.3 실서버 스모크 (GitHub Pages 배포 후 · v1.3.2 회귀 + L65~L69 1줄 짧은 초대 링크·실제 is.gd 호출까지 확인)
cd work && ./pw verify_council_live_smoke.py
```

검증 산출물 (workspace `tool-results/`):
- `pwa_council_v100_*` (v1.0.0 회귀 스크린샷·PDF·결과 JSON)
- `pwa_council_v110_collab_390_dark.png` · `pwa_council_v110_viewer_390_light.png` · `pwa_council_v110_collab_results.json`
- `pwa_council_v120_a4_dual.png` — A4 6줄 + 보조 증빙 2장 나란히 + 캡션
- `pwa_council_v120_dues_csv_390_dark.png` — 390px 다크, 전자장부 요약·CSV 버튼·통장 대조·K-YOULIFE 신호등
- `pwa_council_v120_receipt_a4.pdf` — A4 1쪽 인쇄 PDF
- `pwa_council_v120_results.json` (188개 항목 PASS/FAIL)
- `pwa_council_v121_invite_390_dark.png` — 초대 링크로 들어온 새 기기(390px 다크): 초록 배너 + 팀 공유 카드 펼침 + ② 로그인 폼
- `pwa_council_v121_invite_results.json` (v1.2.1 항목 PASS/FAIL)
- `pwa_council_v122_login_390_dark.png` — v1.2.2 390px 다크: ② 로그인 입력칸(가독성) + 한 줄 슬림 초대 링크 + primary 복사 버튼
- `pwa_council_v122_autofill_results.json` (v1.2.2 항목 36개 PASS/FAIL)
- `pwa_council_v122_live_390_dark.png` · `pwa_council_v122_live_results.json` (v1.2.2 실서버 스모크)
- `pwa_council_v123_header_390_dark.png` — v1.2.3 390px 다크: 헤더 🔄 버튼 + ④ 설정 상단 새로고침 카드 + 커진 하단 탭 + 카피라이트 푸터
- `pwa_council_v123_footer_390_dark.png` — v1.2.3 카피라이트 푸터 + 하단 탭(스크롤 최하단)
- `pwa_council_v123_update_banner_390_dark.png` — 새 버전 자동 감지 배너 `🆕 새 버전이 있어요! [업데이트]`
- `pwa_council_v123_refresh_results.json` (v1.2.3 항목 50개 PASS/FAIL)
- `pwa_council_v123_live_390_dark.png` · `pwa_council_v123_live_results.json` (v1.2.3 실서버 스모크)
- `pwa_council_v124_role_invite_390_dark.png` — v1.2.4 390px 다크: `[총무부장] 직위로 초대받으셨어요!` 배너 + 로그인 폼 + 새 탭바
- `pwa_council_v124_setup_collapsed_390_dark.png` — v1.2.4 390px 다크: 기본 접힌 3단계 가이드(`▶ 새 팀을 처음 만드는 회장님만 펼쳐 보세요`) + 새 탭바
- `pwa_council_v124_role_invite_results.json` (v1.2.4 항목 53개 PASS/FAIL)
- `pwa_council_v124_live_390_dark.png` · `pwa_council_v124_live_results.json` (v1.2.4 실서버 스모크)
- `pwa_council_v130_pin_join_390_dark.png` · `pwa_council_v130_pin_invite_390_dark.png` · `pwa_council_v130_pin_results.json` (v1.3.0 때 산출물 — 이력 보관)
- `pwa_council_v131_pin_join_390_dark.png` — v1.3.1 390px 다크: 받는 분 `🔑 승인번호로 시작하기` 카드(내 이름 + 482910 자동 채움)
- `pwa_council_v131_pin_invite_390_dark.png` — v1.3.1 390px 다크: 회장 `📨 초대장 만들기` 카드 + 카톡 초대장 문구 + 접힌 ⚙️ 고급 설정
- `pwa_council_v131_admin_invite_390_dark.png` — v1.3.1 390px 다크: 이메일 회장 세션 새로고침 자동 복원 직후 `📨 초대장 만들기` 폼 펼침 + 바로 아래 `✅ sajo2210@gmail.com님, 시작됐어요 · 회장 (관리자) · 로컬크리에이터학생회` 카드 (v1.3.1 핫픽스 대표 화면)
- `pwa_council_v131_pin_results.json` (v1.3.1 항목 65개 PASS/FAIL)
- `pwa_council_v131_live_390_dark.png` · `pwa_council_v131_live_results.json` (v1.3.1 실서버 스모크)
- `pwa_council_v132_viewer_online_390_dark.png` — v1.3.2 390px 다크: **회장비서(viewer·canAudit:false) 읽기 전용 화면 + 헤더 `🟢 실시간 동기화 중`**(권한 오류 아님) + 행사 3건·남은 예산 354,500원 (v1.3.2 대표 화면)
- `pwa_council_v132_team_manage_390_dark.png` — v1.3.2 390px 다크: 회장 화면 ④ 설정 `📨 초대장 만들기` 바로 아래 **`👥 팀원 관리` 카드**(이름·직책 배지·직책 입력·권한 5종·`변경` 버튼)
- `pwa_council_v132_pin_join_390_dark.png` · `pwa_council_v132_pin_invite_390_dark.png` · `pwa_council_v132_admin_invite_390_dark.png` · `pwa_council_v132_pin_results.json` (v1.3.2 항목 88개 PASS/FAIL)
- `pwa_council_v132_live_390_dark.png` · `pwa_council_v132_live_team_manage_390_dark.png` · `pwa_council_v132_live_results.json` (v1.3.2 실서버 스모크)
- `pwa_council_v133_short_invite_390_dark.png` — v1.3.3 390px 다크: 회장 `📨 초대장 만들기` 방금 만든 초대장 **5줄 초슬림 문구(링크: https://is.gd/…)** + 활성 초대장 목록 **`🔗 https://is.gd/…` 1줄** (v1.3.3 대표 화면)
- `pwa_council_v133_short_results.json` (v1.3.3 항목 38개 PASS/FAIL + is.gd 실측 기록)
- `pwa_council_v133_live_390_dark.png` · `pwa_council_v133_live_short_invite_390_dark.png` · `pwa_council_v133_live_results.json` (v1.3.3 실서버 스모크)

## 7. 데이터·개인정보

- 로컬 모드: 모든 자료는 브라우저 `localStorage`(`council_app_v1_state`)에만 저장 — 서버·외부 API 없음.
- 팀 공유 모드: `firebaseConfig`(공개용 웹 설정)는 이 기기 `localStorage` 에만 저장하고 저장소에는 넣지 않는다.
- 초대 링크(v1.2.1): `firebaseConfig`는 URL 조각 `#cfg=`(base64url JSON)로만 전달되어 서버·Referrer 로그에 남지 않는다. 받은 기기는 링크를 적용한 뒤 바로 `history.replaceState`로 주소창에서 제거한다. 링크 공유 범위는 회장이 링크를 보내는 팀원 초대 범위와 같다.
- **초대 링크 단축(v1.3.3)**: 회장이 초대장을 만들 때만 긴 초대 링크(`?join=…&code=…#cfg=…`)가 무료 단축 서비스 **is.gd**(`is.gd/create.php?format=json&url=…`)로 전송되어 `https://is.gd/xxxxxx` 짧은 주소가 만들어지고, is.gd 에 그 대상 주소(공개용 firebaseConfig·팀 ID·승인번호 포함)가 저장된다. 받는 사람이 단축 링크를 열면 is.gd 를 거쳐 앱으로 이동하며 `#cfg=` 해시는 브라우저가 그대로 유지한다. 단축 서비스가 응답하지 않으면 is.gd 를 거치지 않는 **기본 긴 링크**로 자동 대체된다. 받는 사람 기기는 `#cfg=` 를 적용한 직후 `history.replaceState` 로 주소창에서 제거한다(기존과 동일).
- **Gemini API 키(BYO)**: 이 기기 `localStorage`(`council_app_v1_gemini_key`)에만 저장 · 상태/백업 JSON/팀 동기화에 포함되지 않음 · 하드코딩 없음 · Gemini 호출 때만 Google API로 전달.
- 2026 예시 데이터는 비식별 요약(실명·연락처·계좌 없음, 금액·날짜·번호만 실제 값).
- 내보내기: `council_internal_YYYY-MM-DD.json` / `council_masked_YYYY-MM-DD.json` / `council_ledger_YYYY-MM-DD.csv` / `council_ledger_masked_YYYY-MM-DD.csv` / `council_budget_YYYY-MM-DD.csv` / `council_yearend_2026-2027_YYYY-MM-DD.json`.
- 교수님(읽기 전용) 화면은 이름 `○○○` · 연락처 `010-****-5678` · 계좌 `207-****-****-**` 로 기본 마스킹(설정 옵션으로 끌 수 있음).
- 회비 현황 카드에는 입금자 실명 등 개인정보를 표시하지 않는다(집계만).

## 8. 배포 (GitHub Pages)

- 저장소 `sajo2210-star/my-council-app` — **GitHub Pages 소스는 `gh-pages` 브랜치**.
- 커밋 후 반드시 **`git push origin main` 과 `git push origin main:gh-pages` 를 둘 다** 실행해야 라이브에 반영된다.
- 라이브: <https://sajo2210-star.github.io/my-council-app/>
- 아이폰·태블릿: Safari에서 주소 열기 → 공유 → **홈 화면에 추가** (standalone 설치, 오프라인 동작).
- 실서버 스모크: `work/pw work/verify_council_live_smoke.py` (v1.2.3 기준 · `tool-results/pwa_council_v123_live_*.png/json`).

## 9. 실제 Firebase 프로젝트로 팀 공유를 켜는 순서 (우영님용 요약)

1. **프로젝트 만들기** — `console.firebase.google.com` → 프로젝트 추가 → 이름 입력 → 만들기.
2. **Auth·Firestore·Storage 켜기** — 빌드 → Authentication(이메일/비밀번호 사용 설정) → Firestore Database(프로덕션 모드·서울) → (사진 올리면) Storage 시작하기.
3. **firebaseConfig 붙여넣기 + 규칙 게시** — ⚙️ 프로젝트 설정 → 내 앱 → `</>` 웹 앱 → firebaseConfig 복사 → 앱 ④ 설정 → ☁️ 팀 공유에 붙여넣고 [🔌 Firebase 연결] → [📋 Firestore 규칙 복사]를 Firestore 규칙 탭에 붙여넣고 [게시] (Storage 규칙도 같은 방법) → 이메일로 계정 만들기 → [⬆ 로컬 데이터를 클라우드로 첫 업로드].

자세한 버튼명·문제 해결은 `firebase/SETUP_GUIDE_KO.md` 참고.

## 10. 범위 밖(다음 로드맵)

영수증 OCR 자동 입력(BYO 키), 회의 전사 → 회의록·할 일 자동 추출, 감사 제출철 자동 패키징(병합 PDF), 암호 잠금(vaultLock), 실시간 공동 편집(문서 필드 단위 머지).
