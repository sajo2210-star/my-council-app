/* =====================================================================
   학생회 자동화 v1.1.0 — 정적 PWA (유지비 0원 · 로컬 저장 · 규칙팩 JSON 분리)
   v1.1.0: Firebase(Spark 무료 · Firestore + Auth) 기반 범용 BYO 역할별 실시간 팀 공유
           (admin/editor/viewer + 승인 대기, 보안 규칙 내장, 로컬 전용 모드 100% 유지)
   정본 근거: 작업공간 work/student_council_ocr/student_council_automation_blueprint.md
              work/student_council_ocr/student_council_rules_and_forms.md
   ===================================================================== */
(function () {
'use strict';

const APP_VERSION = 'v1.1.0';
const STORAGE_KEY = 'council_app_v1_state';
const APP_BASE_URL = 'https://sajo2210-star.github.io/my-council-app/';
const FIREBASE_SDK_VERSION = '11.6.0';
const PHOTO_MAX_SIDE = 1280;
const PHOTO_QUALITY = 0.75;
const COLLAB_RULES = {
  firestore: `rules_version = '2';

// 학생회 자동화 v1.1.0 — Firestore 보안 규칙 (역할별 RBAC)
// ④ 설정 → 팀 공유(Firebase) → "Firestore 규칙 복사" 버튼으로 복사해
// Firebase 콘솔 → Firestore Database → 규칙 탭에 붙여넣고 [게시]하세요.
//
// 구조
//   organizations/{orgId}                      팀 문서 (createdBy, name, inviteCode)
//   organizations/{orgId}/members/{uid}        { role: admin|editor|viewer|pending, roleName, email }
//   organizations/{orgId}/events/{id}          행사
//   organizations/{orgId}/docs/{id}            기획안·예산안·결산안·결과보고서
//   organizations/{orgId}/receipts/{id}        영수증
//   organizations/{orgId}/ledger/{id}          전자장부 행
//   organizations/{orgId}/audits/{id}          감사 일정
//   organizations/{orgId}/org/{id}             조직도·연락처
//   organizations/{orgId}/todos/{id}           수동 할 일
//   organizations/{orgId}/comments/{id}        확인·승인 코멘트 (viewer 도 작성 가능)
//   organizations/{orgId}/rulepack/current     규칙팩 (관리자만 수정)
//   organizations/{orgId}/meta/settings        통장 잔액·할 일 완료 기록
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

    // 승인된 팀원만 읽기 가능 (pending 은 아무 자료도 읽지 못함)
    function canRead(orgId) {
      return roleOf(orgId) in ['admin', 'editor', 'viewer'];
    }
    // 편집자·관리자만 쓰기 가능
    function canEdit(orgId) {
      return roleOf(orgId) in ['admin', 'editor'];
    }
    // 관리자(회장)만: 삭제·역할 변경·규칙팩·백업
    function isAdmin(orgId) {
      return roleOf(orgId) == 'admin';
    }

    match /organizations/{orgId} {
      // 로그인하면 팀 이름·존재 여부만 읽어 합류 화면에 쓸 수 있음
      allow read: if signedIn();
      // 팀 개설: 처음 만든 사람(createdBy) = 로그인한 본인
      allow create: if signedIn() && request.resource.data.createdBy == request.auth.uid;
      allow update: if isAdmin(orgId) && request.resource.data.createdBy == resource.data.createdBy;
      allow delete: if false;

      // ── 팀원 (uid 별 역할) ──────────────────────────────────────
      match /members/{uid} {
        allow read: if signedIn() && (request.auth.uid == uid || isAdmin(orgId));
        // 본인 문서 생성: 팀을 만든 사람은 admin, 나머지는 초대 코드가 맞을 때만 pending
        allow create: if signedIn() && request.auth.uid == uid && (
          (request.resource.data.role == 'admin' &&
            get(/databases/$(database)/documents/organizations/$(orgId)).data.createdBy == request.auth.uid) ||
          (request.resource.data.role == 'pending' &&
            request.resource.data.inviteCode == get(/databases/$(database)/documents/organizations/$(orgId)).data.inviteCode)
        );
        // 역할 승인·변경·삭제는 관리자만
        allow update: if isAdmin(orgId);
        allow delete: if isAdmin(orgId) && uid != request.auth.uid;
      }

      // ── 규칙팩: 읽기는 팀원, 수정은 관리자만 ─────────────────────
      match /rulepack/{docId} {
        allow read: if canRead(orgId);
        allow write: if isAdmin(orgId);
      }

      // ── 공용 설정 (통장 잔액·할 일 완료 기록) ───────────────────
      match /meta/{docId} {
        allow read: if canRead(orgId);
        allow write: if canEdit(orgId);
      }

      // ── 행사·문서·영수증·장부·감사·조직도·할 일 ──────────────────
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
        allow create, update: if canEdit(orgId);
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

      // ── 확인·승인 코멘트: 읽기 전용(viewer)도 본인 이름으로 남길 수 있음
      match /comments/{id} {
        allow read: if canRead(orgId);
        allow create: if canRead(orgId) && request.resource.data.authorUid == request.auth.uid;
        allow update: if isAdmin(orgId) || (canRead(orgId) && resource.data.authorUid == request.auth.uid);
        allow delete: if isAdmin(orgId);
      }

      // ── 감사 로그: 추가만 가능, 수정·삭제 불가 ───────────────────
      match /auditLogs/{id} {
        allow read: if canRead(orgId);
        allow create: if canEdit(orgId) && request.resource.data.uid == request.auth.uid;
        allow update, delete: if false;
      }
    }

    // 그 밖의 경로는 모두 거부
    match /{document=**} {
      allow read, write: if false;
    }
  }
}`,
  storage: `rules_version = '2';

// 학생회 자동화 v1.1.0 — Storage 보안 규칙 (영수증 사진)
// ④ 설정 → 팀 공유(Firebase) → "Storage 규칙 복사" 버튼으로 복사해
// Firebase 콘솔 → Storage → 규칙 탭에 붙여넣고 [게시]하세요.
//
// 경로: organizations/{orgId}/receipts/{receiptId}.jpg
// 사진은 올리기 전에 브라우저에서 긴 변 1280px · JPEG 품질 0.75 로 압축합니다(무료 한도 절약).
// 역할(role)은 Firestore 의 organizations/{orgId}/members/{uid}.role 을 그대로 확인합니다.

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

    match /organizations/{orgId}/receipts/{fileName} {
      // 팀원(admin·editor·viewer)만 읽기
      allow read: if roleOf(orgId) in ['admin', 'editor', 'viewer'];
      // 편집자·관리자만 쓰기 (2MB 이하 이미지만)
      allow write: if roleOf(orgId) in ['admin', 'editor']
        && request.resource.size < 2 * 1024 * 1024
        && request.resource.contentType.matches('image/.*');
      // 삭제는 관리자만
      allow delete: if roleOf(orgId) == 'admin';
    }

    // 그 밖의 경로는 모두 거부
    match /{allPaths=**} {
      allow read, write: if false;
    }
  }
}`
};
const ROLE_META = {
  local:   { key: 'local',   label: '로컬 전용(내 기기)',        short: '로컬 전용', badge: 'gray',   desc: '이 기기에만 저장 — Firebase 미연결' },
  admin:   { key: 'admin',   label: '관리자 (회장)',            short: '관리자',   badge: 'blue',   desc: '전체 편집 · 규칙팩 · 팀원 관리 · 삭제 · 백업/복원' },
  editor:  { key: 'editor',  label: '편집자 (부회장·총무)',      short: '편집자',   badge: 'green',  desc: '행사·예산·영수증·결산·공지 작성/수정 · 할 일 완료' },
  viewer:  { key: 'viewer',  label: '읽기 전용 (교수님·대의원)', short: '읽기 전용', badge: 'yellow', desc: '보기 전용 · 민감정보 마스킹 · 확인 코멘트' },
  pending: { key: 'pending', label: '승인 대기',                short: '승인 대기', badge: 'red',    desc: '관리자 승인 전에는 자료가 보이지 않습니다' }
};
const DEFAULT_RULEPACK = JSON.parse(document.getElementById('rulepack-default').textContent);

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
    role: '', roleName: '', sim: '', enteredInvite: '',
    autoMask: true,
    status: 'local', statusMsg: '',
    uid: '', email: '', displayName: '',
    members: [], auditLogs: [],
    cloudEmpty: false, migratedAt: '', lastSyncAt: '', joinFromLink: ''
  };
}
function freshState(rulepack){
  return {
    version: 1, onboarded: false, seq: 1,
    rulepack: deepClone(rulepack || DEFAULT_RULEPACK),
    settings: { deviceName: guessDevice(), dark: false, maskView: false, bankBalance: null, lastSavedAt: '', collab: freshCollab() },
    org: [], events: [], docs: [], receipts: [], ledger: [], tasks: [], taskDone: {}, audits: [], notices: [], comments: []
  };
}
function normalizeState(s){
  const base = freshState();
  const out = Object.assign(base, s || {});
  out.rulepack = deepMerge(deepClone(DEFAULT_RULEPACK), (s && s.rulepack) || {});
  out.settings = Object.assign(base.settings, (s && s.settings) || {});
  out.settings.collab = Object.assign(freshCollab(), (s && s.settings && s.settings.collab) || {});
  ['org','events','docs','receipts','ledger','tasks','audits','notices','comments'].forEach(k => { if (!Array.isArray(out[k])) out[k] = []; });
  if (!out.taskDone || typeof out.taskDone !== 'object') out.taskDone = {};
  if (!out.seq) out.seq = 100;
  return out;
}
let st = null;
const ui = { tab: 'events', eventId: null, openSteps: new Set(), openFolds: new Set(), editingReceipt: null, modal: null, printReceipt: null, importMode: 'restore', pendingPhoto: null };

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
  if (el('topSaved')) el('topSaved').textContent = st.settings.lastSavedAt ? ('마지막 저장 ' + st.settings.lastSavedAt.slice(5) + ' · ' + st.settings.deviceName) : '아직 저장 전';
  if (el('topMask')) el('topMask').classList.toggle('hidden', !effectiveMask());
  const sc = el('topSync');
  if (sc) { const chip = syncChip(); sc.textContent = chip.text; sc.className = 'chip sync sync-' + chip.state; sc.setAttribute('data-sync-state', chip.state); sc.title = '팀 공유 상태 — 눌러서 설정 열기 (' + (collabState().statusMsg || chip.text) + ')'; }
  if (el('btnTheme')) el('btnTheme').textContent = st.settings.dark ? '☀️' : '🌙';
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
function lateItems(){
  const items = [];
  st.events.forEach(ev => {
    const eff = effectiveDocs(ev.id);
    Object.keys(eff).forEach(k => { const evl = evalDoc(ev, eff[k]); if (evl && evl.late) items.push({type: '문서', name: ev.name + ' ' + k, date: eff[k].submittedAt, deadline: evl.deadline}); });
    st.receipts.filter(r => r.eventId === ev.id).forEach(r => {
      if (r.lateFlag) items.push({type: '영수증', name: r.receiptNo + ' ' + (r.merchant || ''), date: r.paidDate, deadline: ''});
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
  L.push('사업 내용: ' + (ev.purpose || ''));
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
const PHONE_RE = /0\d{1,2}[-.\s]?\d{3,4}[-.\s]?\d{4}/g;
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
function roleMeta(r){ return ROLE_META[r || currentRole()] || ROLE_META.local; }
/* local·admin = 전부 허용 / editor = 보기·편집·코멘트 / viewer = 보기·코멘트 / pending = 없음 */
function perm(what){
  const r = currentRole();
  if (r === 'local' || r === 'admin') return true;
  if (r === 'editor') return what === 'view' || what === 'edit' || what === 'comment';
  if (r === 'viewer') return what === 'view' || what === 'comment';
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
function viewerMaskOn(){ return currentRole() === 'viewer' && collabState().autoMask !== false; }
function effectiveMask(){ return !!(st && st.settings && (st.settings.maskView || viewerMaskOn())); }
function mv(s){ return effectiveMask() ? maskText(s) : s; }
function readOnlyBanner(){
  return '<div class="card tight read-only-banner" id="roBanner">👁 읽기 전용 화면 (' + esc(roleMeta().label) + ') — 편집·추가·삭제 버튼이 숨겨지고 입력칸이 잠깁니다. 의견은 아래 💬 확인·승인 코멘트에 남길 수 있습니다.</div>';
}
function foldAttr(key){ return (ui.openFolds && ui.openFolds.has(key) ? ' open' : '') + ' ontoggle="App.onFoldToggle(this)"'; }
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
  return '<div class="row" style="margin-bottom:6px">' + badge(e.tone, e.label) + badge(ddayTone(e.deadline, hm), '기한 ' + fmtFull(e.deadline) + ' 23:59 · ' + ddayLabel(e.deadline, hm)) + '</div>' +
    '<span class="fname">' + esc(stdPath(ev, kind)) + '</span>' +
    '<div class="row" style="margin:6px 0">' +
      '<label class="f" style="max-width:170px"><span>발신일</span><input type="date" data-ent="doc" data-id="' + doc.id + '" data-field="submittedAt" value="' + (doc.submittedAt || '') + '"' + ro + ' onchange="App.onFieldChange(this)"></label>' +
      (canEdit() ? '<div class="row" style="align-items:flex-end;padding-bottom:2px">' + statusButtons(doc) + '</div>' : '') +
    '</div>' +
    '<div class="tiny muted">기한 미준수는 발신일이 기한(영업일 23:59)을 넘으면 자동으로 🔴 표시됩니다 [R-01·R-02].</div>';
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
    '<div class="sub">영수증 사진(기기 안에서만 확인)</div>' +
    '<div class="row"><button class="btn sm" onclick="App.pickPhoto(\'' + r.id + '\')">📷 사진 고르기</button>' + (r.photoThumb ? '<img src="' + r.photoThumb + '" style="height:46px;border-radius:6px" alt="영수증 사진">' : '<span class="muted small">사진을 넣으면 잘림·흐림을 배지로 알려 드립니다</span>') + '</div>' +
    '<div class="sub">감사 사전 점검</div>' +
    '<div data-live="rcBadges:' + r.id + '">' + badgeLines(checkReceipt(r, ev)) + '</div>' +
  '</div>';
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

  // 헤더 카드
  const evBadges = [];
  if (s.varianceWarn) evBadges.push({tone: 'yellow', text: '예산 대비 결산 차이 ' + s.variancePct + '% (' + rp.budget.varianceWarnPct + '% 기준 초과) [R-10] — 경고만, 차단 아님'});
  if (s.planMismatch) evBadges.push({tone: 'yellow', text: '사업계획서 예산 ' + fmtNum(ev.budgetPlanned) + '원 ≠ 예산안 합계 ' + fmtNum(s.budgetTotal) + '원 [R-42]'});
  if (budget && evalDoc(ev, budget).status !== '승인' && receipts.length) evBadges.push({tone: 'red', text: '예산안 미승인 — 학생 회비 사용 불가 [R-11]'});
  html += '<div class="card">' +
    '<div class="row nowrap"><button class="btn sm" onclick="App.go(\'events\')">‹ 행사</button><b class="grow" id="wsName" style="font-size:16px">' + esc(ev.name) + '</b>' + (canEdit() ? '<button class="btn sm" id="btnEditEvent" onclick="App.openEditEvent()">✎</button>' : '') + '</div>' +
    '<div class="row" style="margin-top:6px">' +
      badge(ddayTone(s.planDeadline, hm), '기획안·예산안 ' + fmtFull(s.planDeadline) + ' 23:59 · ' + ddayLabel(s.planDeadline, hm)) +
      badge(ddayTone(s.settlementDeadline, hm), '결산안·결과보고서 ' + fmtFull(s.settlementDeadline) + ' 23:59 · ' + ddayLabel(s.settlementDeadline, hm)) +
    '</div>' +
    '<div class="total-line" id="wsRemain"><span>예산 ' + fmtNum(s.budgetTotal) + ' − 지출 ' + fmtNum(s.receiptsSum) + ' =</span><b>남은 예산 ' + fmtNum(s.remaining) + '원</b></div>' +
    '<div class="row" style="margin-top:6px">' +
      '<button class="btn primary sm" data-copy="next:' + ev.id + '" id="btnCopyNext">📋 K-YOULIFE 복사</button>' +
      (canEdit() ? '<button class="btn sm" onclick="App.newReceipt(\'' + ev.id + '\')" id="btnAddReceipt">＋ 지출</button>' : '') +
      '<button class="btn sm" data-copy="plan:' + ev.id + '">📋 사업계획서</button>' +
      '<span class="chip tiny">작성 가능 ' + esc(String(rp.deadlines.kYoulifeWriteWindow).replace('-', '~')) + '</span>' +
    '</div>' +
    (evBadges.length ? badgeLines(evBadges) : '') +
  '</div>';

  // ① 기획안
  html += '<details class="step" ' + stepAttr('plan') + '><summary><span class="num">1</span><span class="name">기획안</span>' +
    (plan ? badge(evalDoc(ev, plan).tone, evalDoc(ev, plan).label) : badge('gray', '미작성')) +
    '<span class="sumline">' + (plan && plan.submittedAt ? fmtMD(plan.submittedAt) + ' 발신' : '발신 전') + ' · 기한 ' + fmtMD(s.planDeadline) + '</span><span class="chev">▾</span></summary><div class="body">' +
    docHead(ev, '기획안', plan) +
    '<div class="grid2" style="margin-top:6px">' +
      '<label class="f"><span>행사 장소</span><input type="text" data-ent="ev" data-id="' + ev.id + '" data-field="place" value="' + esc(mv(ev.place || '')) + '"' + ro + ' oninput="App.onFieldInput(this)"></label>' +
      '<label class="f"><span>대상 인원</span><input type="text" data-ent="ev" data-id="' + ev.id + '" data-field="audience" value="' + esc(mv(ev.audience || '')) + '"' + ro + ' oninput="App.onFieldInput(this)"></label>' +
    '</div>' +
    '<label class="f" style="margin-top:6px"><span>목적 및 취지</span><textarea data-ent="ev" data-id="' + ev.id + '" data-field="purpose"' + ro + ' oninput="App.onFieldInput(this)" rows="2">' + esc(mv(ev.purpose || '')) + '</textarea></label>' +
    (plan ? '<div class="row" style="margin-top:6px"><button class="btn sm" data-copy="doc:' + plan.id + '">📋 기획안 복사</button></div>' : '') +
    '</div></details>';

  // ② 예산안
  html += '<details class="step" ' + stepAttr('budget') + '><summary><span class="num">2</span><span class="name">예산안</span>' +
    (budget ? badge(evalDoc(ev, budget).tone, evalDoc(ev, budget).label) : badge('gray', '미작성')) +
    '<span class="sumline">' + (budget ? fmtNum(docAmount(budget)) + '원' : '') + ' · 기한 ' + fmtMD(s.planDeadline) + '</span><span class="chev">▾</span></summary><div class="body">' +
    docHead(ev, '예산안', budget) +
    (budget ? docGroupsEditor(budget, '예산안') +
      '<div class="row" style="margin-top:6px"><button class="btn sm" data-copy="doc:' + budget.id + '">📋 예산안 복사</button><button class="btn sm" data-copy="approval:' + budget.id + '">📋 승인 요청 문구</button></div>' : '') +
    '</div></details>';

  // ③ 승인요청
  const apprDoc = budget || plan;
  html += '<details class="step" ' + stepAttr('approval') + '><summary><span class="num">3</span><span class="name">승인요청</span>' +
    '<span class="sumline">' + (apprDoc ? '기한 ' + fmtMD(docDeadline(ev, apprDoc.kind)) + ' · ' + esc(rp.approvers.defaultApproverRole) : '문서를 먼저 만드세요') + '</span><span class="chev">▾</span></summary><div class="body">' +
    (apprDoc ? '<span class="fname">' + esc(stdPath(ev, '승인요청')) + '</span>' +
      '<div class="copybox" id="approvalBox">' + esc(buildApprovalText(ev, apprDoc)) + '</div>' +
      '<div class="row" style="margin-top:6px">' + (budget ? '<button class="btn sm primary" data-copy="approval:' + budget.id + '">📋 예산안 승인 요청 복사</button>' : '') + (plan ? '<button class="btn sm" data-copy="approval:' + plan.id + '">📋 기획안 승인 요청 복사</button>' : '') + '</div>' : '<div class="muted small">기획안·예산안을 만들면 승인 요청 문구가 자동으로 만들어집니다.</div>') +
    '</div></details>';

  // ④ 영수증
  let rBadges = [];
  if (!receipts.length) rBadges.push({tone: 'gray', text: '아직 등록한 영수증이 없습니다.'});
  else {
    const unsigned = receipts.filter(r => !r.signedAt).length;
    if (unsigned) rBadges.push({tone: 'yellow', text: '서명 남은 영수증 ' + unsigned + '건 · 결제일 포함 7영업일 안에 서명 [R-05]'});
    else rBadges.push({tone: 'green', text: '영수증 ' + receipts.length + '건 · 합계 ' + fmtNum(receipts.reduce((a, r) => a + (Number(r.amount) || 0), 0)) + '원'});
  }
  html += '<details class="step" ' + stepAttr('receipt') + '><summary><span class="num">4</span><span class="name">영수증 (' + receipts.length + ')</span>' +
    badge(rBadges[0].tone === 'gray' ? 'gray' : rBadges[0].tone, receipts.length ? fmtNum(receipts.reduce((a, r) => a + (Number(r.amount) || 0), 0)) + '원' : '없음') +
    '<span class="sumline">' + esc(rBadges[0].text) + '</span><span class="chev">▾</span></summary><div class="body">' +
    '<div class="row" style="margin-bottom:6px">' + (canEdit() ? '<button class="btn sm primary" id="btnAddReceipt2" onclick="App.newReceipt(\'' + ev.id + '\')">＋ 지출 등록</button>' : '') +
      '<span class="fname">' + esc(stdPath(ev, '영수증')) + '</span><span class="fname">' + esc(stdPath(ev, '영수증관리대장')) + '</span></div>' +
    (canEdit() && ui.editingReceipt && receiptById(ui.editingReceipt) ? receiptFormHTML(receiptById(ui.editingReceipt), ev) : '') +
    rBadges.slice(1).map(b => '<div class="' + (b.tone === 'yellow' ? 'warn-line' : 'ok-line') + '">' + tri(b.tone) + ' ' + esc(b.text) + '</div>').join('');
  receipts.forEach(r => {
    const row = st.ledger.find(l => l.receiptId === r.id);
    const signDue = receiptSignDeadline(r);
    const cb = checkReceipt(r, ev);
    html += '<div class="group" data-receipt-id="' + r.id + '">' +
      '<div class="row nowrap"><span class="badge blue mono">' + esc(r.receiptNo || '번호 없음') + '</span>' +
        '<b class="grow" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + esc(mv(r.merchant || '(구매처 없음)')) + '</b>' +
        '<b class="mono">' + fmtNum(r.amount) + '원</b>' +
        (canEdit() ? '<button class="btn sm" onclick="App.editReceipt(\'' + r.id + '\')">✎</button>' : '') + '</div>' +
      '<div class="meta">' + (r.paidDate || '') + ' · ' + esc(r.payType || '') + ' · ' + esc(r.receiptKind || '') + ' · 서명 ' + (r.signedAt ? '완료 ' + r.signedAt : '남음(기한 ' + fmtMD(signDue) + ')') + ' · 장부 ' + (r.ledgerEntered ? '입력됨' : '미입력') + (r.specialNote ? ' · 특이사항 *' : '') + '</div>' +
      badgeLines(cb) +
      '<div class="row" style="margin-top:4px">' +
        (row ? '<button class="btn sm" data-copy="ledger:' + row.id + '">📋 전자장부 복사</button>' : '') +
        '<button class="btn sm" onclick="App.openPrint(\'' + r.id + '\')">🖨 A4 인쇄/PDF</button>' +
        (canEdit() ? '<button class="btn sm" onclick="App.editReceipt(\'' + r.id + '\')">✎ 편집</button>' : '') +
        (canDelete() ? '<button class="btn sm danger" onclick="App.deleteReceipt(\'' + r.id + '\')">삭제</button>' : '') +
      '</div></div>';
  });
  if (!receipts.length && !ui.editingReceipt) html += canEdit() ? '<div class="muted small">＋ 지출 등록을 누르면 오늘 날짜로 영수증 번호가 자동 채번되고 전자장부 행이 함께 생깁니다.</div>' : '<div class="muted small">등록된 영수증이 없습니다.</div>';
  html += '</div></details>';

  // ⑤ 결산안
  const varTone = s.varianceWarn ? 'yellow' : (s.budgetTotal ? 'green' : 'gray');
  html += '<details class="step" ' + stepAttr('closing') + '><summary><span class="num">5</span><span class="name">결산안</span>' +
    (closing ? badge(evalDoc(ev, closing).tone, evalDoc(ev, closing).label) : badge('gray', '미작성')) +
    '<span class="sumline">' + (s.budgetTotal ? '예산 대비 ' + (s.variancePct > 0 ? '+' : '') + s.variancePct + '%' + (s.varianceWarn ? ' 🟡' : ' 🟢') : '') + ' · 기한 ' + fmtMD(s.settlementDeadline) + '</span><span class="chev">▾</span></summary><div class="body">' +
    docHead(ev, '결산안', closing) +
    (s.budgetTotal ? '<div class="badge-list">' + (s.varianceWarn ? badgeLines([{tone: 'yellow', text: '예산 대비 결산 차이 ' + s.variancePct + '% (' + rp.budget.varianceWarnPct + '% 기준 초과) [R-10]'}]) : badgeLines([{tone: 'green', text: '예산 대비 결산 차이 ' + s.variancePct + '% — ' + rp.budget.varianceWarnPct + '% 이내 [R-10]'}])) + '</div>' : '') +
    (closing ? '<div class="row" style="margin:6px 0">' + (canEdit() ? '<button class="btn sm" onclick="App.buildClosingFromReceipts(\'' + closing.id + '\')">영수증 순서로 결산안 채우기</button>' : '') + '<span class="muted tiny">통장·영수증 순서 그대로</span></div>' + docGroupsEditor(closing, '결산안') +
      '<div class="row" style="margin-top:6px"><button class="btn sm" data-copy="doc:' + closing.id + '">📋 결산안 복사</button></div>' : '') +
    '</div></details>';

  // ⑥ 결과보고서
  const maxE = Number(rp.documents.resultPhotos.event) || 4, maxI = Number(rp.documents.resultPhotos.items) || 20;
  const pe = report ? Number(report.photosEvent) || 0 : 0, pi = report ? Number(report.photosItems) || 0 : 0;
  const photoBadges = [];
  if (report) {
    if (pe > maxE) photoBadges.push({tone: 'red', text: '행사 사진 ' + pe + '/' + maxE + ' — 초과, 결과보고서 추가 작성 [R-31]'});
    if (pi > maxI) photoBadges.push({tone: 'red', text: '물품 사진 ' + pi + '/' + maxI + ' — 결과보고서 추가 작성 [R-31]'});
    if (!photoBadges.length) photoBadges.push({tone: 'green', text: '사진 ' + pe + '/' + maxE + ' · ' + pi + '/' + maxI + ' — 제한 이내 [R-31]'});
  }
  html += '<details class="step" ' + stepAttr('report') + '><summary><span class="num">6</span><span class="name">결과보고서</span>' +
    (report ? badge(evalDoc(ev, report).tone, evalDoc(ev, report).label) : badge('gray', '미작성')) +
    '<span class="sumline">' + (report ? '사진 ' + pe + '/' + maxE + ' · ' + pi + '/' + maxI : '') + ' · 기한 ' + fmtMD(s.settlementDeadline) + '</span><span class="chev">▾</span></summary><div class="body">' +
    docHead(ev, '결과보고서', report) +
    (report ? '<div class="grid2" style="margin-top:6px">' +
      '<label class="f"><span>행사 사진 (' + pe + '/' + maxE + ')</span><input type="number" min="0" data-ent="doc" data-id="' + report.id + '" data-field="photosEvent" value="' + pe + '"' + ro + ' oninput="App.onFieldInput(this)" onchange="App.rerender()"></label>' +
      '<label class="f"><span>물품 사진 (' + pi + '/' + maxI + ')</span><input type="number" min="0" data-ent="doc" data-id="' + report.id + '" data-field="photosItems" value="' + pi + '"' + ro + ' oninput="App.onFieldInput(this)" onchange="App.rerender()"></label></div>' +
      badgeLines(photoBadges) +
      '<div class="row" style="margin-top:6px"><button class="btn sm" data-copy="doc:' + report.id + '">📋 결과보고서 복사</button></div>' : '') +
    '</div></details>';

  // ⑦ 공지
  const nt = buildNotice(ev);
  html += '<details class="step" ' + stepAttr('notice') + '><summary><span class="num">7</span><span class="name">공지</span>' +
    '<span class="sumline">단톡방 공지문 · 3줄 요약</span><span class="chev">▾</span></summary><div class="body">' +
    '<span class="fname">' + esc(stdPath(ev, '공지')) + '</span>' +
    '<div class="grid2" style="margin-top:4px">' +
      '<label class="f"><span>신청 방법·마감일</span><input type="text" placeholder="예: 단톡방 댓글로 12/20까지" data-ent="ev" data-id="' + ev.id + '" data-field="noticeDeadline" value="' + esc(mv(ev.noticeDeadline || '')) + '"' + ro + ' oninput="App.onFieldInput(this)"></label>' +
      '<label class="f"><span>문의처</span><input type="text" placeholder="예: 담당 대의원" data-ent="ev" data-id="' + ev.id + '" data-field="noticeContact" value="' + esc(mv(ev.noticeContact || '')) + '"' + ro + ' oninput="App.onFieldInput(this)"></label>' +
    '</div>' +
    '<div class="sub">3줄 요약(카드뉴스)</div><div class="copybox" id="noticeSummary">' + esc(mv(nt.summary)) + '</div>' +
    '<div class="sub">전체 공지문</div><div class="copybox" id="noticeFull">' + esc(mv(nt.full)) + '</div>' +
    '<div class="row" style="margin-top:6px"><button class="btn sm primary" data-copy="notice-summary:' + ev.id + '">📋 3줄 요약 복사</button><button class="btn sm" data-copy="notice-full:' + ev.id + '">📋 전체 공지문 복사</button></div>' +
    '</div></details>';

  html += commentCardHTML(ev);
  return html;
}

/* ---------- 할 일 ---------- */
function allTasks(){
  const list = [];
  const rp = st.rulepack, hm = holidayMap(rp);
  st.events.forEach(ev => {
    const eff = effectiveDocs(ev.id);
    const preDue = calcDeadlineDate(ev.startDate, rp.deadlines.plan_budget, hm);
    const postDue = calcDeadlineDate(ev.endDate, rp.deadlines.settlement_report, hm);
    const preDone = !!(eff['기획안'] && eff['기획안'].submittedAt && eff['예산안'] && eff['예산안'].submittedAt);
    const postDone = !!(eff['결산안'] && eff['결산안'].submittedAt && eff['결과보고서'] && eff['결과보고서'].submittedAt);
    list.push({key: ev.id + ':pre', eventId: ev.id, step: 'budget', title: ev.name + ' — 기획안·예산안 제출', dueDate: preDue, ruleId: 'R-01', done: preDone || !!st.taskDone[ev.id + ':pre'], src: preDone});
    list.push({key: ev.id + ':post', eventId: ev.id, step: 'closing', title: ev.name + ' — 결산안·결과보고서 제출', dueDate: postDue, ruleId: 'R-02', done: postDone || !!st.taskDone[ev.id + ':post'], src: postDone});
    list.push({key: ev.id + ':update', eventId: ev.id, step: 'plan', title: ev.name + ' — 사업 계획서 최신화', dueDate: calcDeadlineDate(ev.endDate, rp.deadlines.plan_update, hm), ruleId: 'R-03', done: !!st.taskDone[ev.id + ':update'], src: false});
    st.receipts.filter(r => r.eventId === ev.id).forEach(r => {
      list.push({key: r.id + ':sign', eventId: ev.id, step: 'receipt', title: '영수증 서명 받기 · ' + r.receiptNo + ' ' + (r.merchant || ''), dueDate: calcDeadlineDate(r.paidDate, rp.deadlines.receipt_sign, hm), ruleId: 'R-05', done: !!r.signedAt || !!st.taskDone[r.id + ':sign'], src: !!r.signedAt});
      list.push({key: r.id + ':ledger', eventId: ev.id, step: 'receipt', title: '전자장부 입력 · ' + r.receiptNo + ' ' + (r.merchant || ''), dueDate: calcDeadlineDate(r.paidDate, rp.deadlines.ledger_entry, hm), ruleId: 'R-05', done: !!r.ledgerEntered || !!st.taskDone[r.id + ':ledger'], src: !!r.ledgerEntered});
      if (r.specialNote) list.push({key: r.id + ':special', eventId: ev.id, step: 'receipt', title: '특이사항 상세 페이지 인쇄 필요 · ' + r.receiptNo, dueDate: postDue, ruleId: 'R-21', done: !!st.taskDone[r.id + ':special'], src: false});
    });
  });
  st.tasks.forEach(t => list.push({key: t.id, eventId: t.eventId || null, step: null, title: t.title, dueDate: t.dueDate, ruleId: '수동', done: !!t.done, src: false, manual: true}));
  return list;
}
function taskRowHTML(t, hm){
  const tone = t.done ? 'gray' : (t.dueDate < todayStr() ? 'red' : (ddayLabel(t.dueDate, hm) !== '' && businessDaysUntil(t.dueDate, hm) <= 2 ? 'yellow' : 'blue'));
  const chk = canEdit() ? '<button class="chk" onclick="App.toggleTask(\'' + t.key + '\')">' + (t.done ? '✓' : '') + '</button>' : '<span class="chk" aria-disabled="true">' + (t.done ? '✓' : '') + '</span>';
  return '<div class="task' + (t.done ? ' done' : '') + '" data-task-key="' + esc(t.key) + '">' +
    chk +
    '<button class="tt" onclick="App.openTask(\'' + t.key + '\')">' + esc(t.title) + '</button>' +
    '<span class="due">' + fmtMD(t.dueDate) + '(' + DOW_KR[dow(t.dueDate)] + ') ' + badge(tone, t.done ? '완료' : ddayLabel(t.dueDate, hm), 'style="font-size:11px"') + '</span></div>';
}
function viewTasks(){
  const hm = holidayMap(st.rulepack), today = todayStr(), weekEnd = addDays(today, 7);
  const tasks = allTasks();
  const open = tasks.filter(t => !t.done);
  const overdue = open.filter(t => t.dueDate < today).sort((a, b) => a.dueDate.localeCompare(b.dueDate));
  const week = open.filter(t => t.dueDate >= today && t.dueDate <= weekEnd).sort((a, b) => a.dueDate.localeCompare(b.dueDate));
  const later = open.filter(t => t.dueDate > weekEnd).sort((a, b) => a.dueDate.localeCompare(b.dueDate));
  const done = tasks.filter(t => t.done).sort((a, b) => b.dueDate.localeCompare(a.dueDate));
  let html = canEdit() ? '' : readOnlyBanner();
  html += '<div class="card tight"><div class="row">' + badge('blue', '오늘 ' + today) + badge(overdue.length ? 'red' : 'gray', '기한 지남 ' + overdue.length) + badge(week.length ? 'yellow' : 'gray', '이번 주 ' + week.length) + badge('green', '완료 ' + done.length) + '</div></div>';
  if (canEdit()) html += '<div class="card tight"><div class="row"><input type="text" id="newTaskTitle" placeholder="할 일 직접 추가 (예: 영수증 사본 복사)" class="grow"><input type="date" id="newTaskDue" value="' + today + '" style="width:140px;flex:0 0 140px"><button class="btn sm primary" onclick="App.addTask()">＋</button></div></div>';
  else html += '<div class="card tight tiny muted">👁 읽기 전용 — 새 할 일 추가와 완료 처리는 편집자·관리자만 할 수 있습니다.</div>';
  const sec = (title, arr) => arr.length ? '<h2 class="sec">' + title + ' (' + arr.length + ')</h2><div class="card">' + arr.map(t => taskRowHTML(t, hm)).join('') + '</div>' : '';
  html += sec('기한 지남', overdue) + sec('오늘 · 이번 주', week) + sec('다음', later);
  if (!overdue.length && !week.length && !later.length) html += '<div class="card"><div class="empty">오늘·이번 주에 할 일이 없습니다. 행사를 등록하면 기한 할 일이 자동으로 생깁니다.</div></div>';
  if (done.length) html += '<details class="fold"><summary>완료 (' + done.length + ')</summary><div class="body">' + done.slice(0, 60).map(t => taskRowHTML(t, hm)).join('') + '</div></details>';
  return html;
}

/* ---------- 감사 ---------- */
function nextAudit(){ const today = todayStr(); const arr = st.audits.slice().sort((a, b) => a.submitDate.localeCompare(b.submitDate)); return arr.find(a => a.resultDate >= today) || null; }
function viewAudit(){
  const sum = summarize();
  const rp = st.rulepack;
  let html = canEdit() ? '' : readOnlyBanner();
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
    const aro = canEdit() ? '' : ' disabled';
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
  return html;
}

/* ---------- 설정 ---------- */
function ruleInput(label, path, value, type){
  const ro = canAdmin() ? '' : ' disabled';
  return '<label class="f"><span>' + esc(label) + '</span><input type="' + (type || 'text') + '" data-ent="rule" data-path="' + path + '" value="' + esc(value) + '"' + ro + ' oninput="App.onRuleInput(this)"></label>';
}
function viewSettings(){
  const rp = st.rulepack, hm = holidayMap(rp);
  const lt = ledgerTotals();
  const orgMasked = effectiveMask() ? maskState(st).org : st.org;
  const editRo = canEdit() ? '' : ' disabled';
  let html = '';
  html += collabFoldHTML();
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

  html += '<details class="fold" id="foldBackup"><summary>💾 백업·복원 (JSON · 민감정보 분리)</summary><div class="body">' +
    (canAdmin() ?
    '<div class="kv"><span>통장 잔액 (대조용)</span><span style="display:flex;gap:6px;align-items:center"><input type="number" style="width:130px" placeholder="예: 2088646" data-ent="settings" data-f="bankBalance" value="' + (st.settings.bankBalance === null ? '' : st.settings.bankBalance) + '" oninput="App.onBankBalance(this)">' + '<span id="bankBadge" class="badge ' + (lt.bankMatch === null ? 'gray' : lt.bankMatch ? 'green' : 'red') + '">' + (lt.bankMatch === null ? '미입력' : lt.bankMatch ? '전자장부 합계와 일치' : '불일치') + '</span></span></div>' +
    '<div class="row" style="margin-top:8px">' +
      '<button class="btn sm primary" id="btnExportInternal" onclick="App.exportJSON(\'internal\')">⬇ 내부 원본 JSON</button>' +
      '<button class="btn sm" id="btnExportMasked" onclick="App.exportJSON(\'masked\')">⬇ 공유용 마스킹본 JSON</button>' +
      '<button class="btn sm" onclick="App.importJSON()">⬆ JSON 가져오기(복원)</button></div>' +
    '<div class="tiny muted" style="margin-top:4px">내부 원본 = 기기 보관용(계좌·연락처·실명 그대로) · 공유용 마스킹본 = 계좌 000-****-****-**, 연락처 010-****-5678, 이름 ○○○ 로 바꾼 사본.</div>' +
    '<div class="row" style="margin-top:10px"><button class="btn sm" onclick="App.loadSample()">2026 예시 데이터 불러오기</button><button class="btn sm danger" onclick="App.resetAll()">전체 비우기</button></div>' :
    '<div class="tiny muted" id="backupReadOnlyNote">🔒 통장 잔액 대조·백업/복원·전체 비우기는 관리자(회장)만 할 수 있습니다. (현재: ' + esc(roleMeta().label) + ')</div>' + (canEdit() ? '' : '')) +
    '</div></details>';

  html += '<details class="fold" id="foldView"><summary>🎨 표시</summary><div class="body">' +
    '<div class="row" style="margin-bottom:8px"><span style="flex:1">다크 모드</span><button class="btn sm" onclick="App.toggleTheme()">' + (st.settings.dark ? '켜짐 🌙' : '꺼짐 ☀️') + '</button></div>' +
    '<div class="row"><span style="flex:1">🔒 마스킹 뷰 (조직도 이름·연락처·계좌를 ○○○·**** 로 표시)</span><button class="btn sm" onclick="App.toggleMaskView()">' + (st.settings.maskView ? '켜짐' : '꺼짐') + '</button></div>' +
    '</div></details>';

  html += '<div class="card tiny muted" style="text-align:center">학생회 자동화 ' + APP_VERSION + ' · 로컬 저장(localStorage) · 팀 공유는 내 Firebase(Spark 무료)로 직접 연결 · 광고·추적 없음 · 오프라인 동작</div>';
  return html;
}

/* ---------- 온보딩·모달·인쇄 ---------- */
function onboardingHTML(){
  return '<div class="sheet" id="onboarding">' +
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
  const photo = r.photoThumb ? '<img src="' + r.photoThumb + '" alt="영수증 사진">' : '영수증 사진 (앞면) — 붙이는 곳';
  return '<div class="a4-sheet" id="a4Sheet">' +
    '<div class="a4-head">' +
      '<div class="a4-row"><span class="k">행사명</span><span>' + esc(ev.name) + '</span></div>' +
      '<div class="a4-row"><span class="k">내용</span><span>' + esc(r.content || '') + ' <span class="a4-label">컬러 인쇄</span><span class="a4-label">배경 그래픽</span></span></div>' +
      '<div class="a4-row"><span class="k">지출처</span><span>' + esc(r.merchant || '') + '</span><span class="k" style="margin-left:auto">영수증 번호</span><span><b>' + esc(r.receiptNo || '') + '</b></span></div>' +
    '</div>' +
    '<div class="boxes"><div class="box">' + photo + '</div><div class="box">긴 영수증은 글자 부분이 훼손되지 않게 접어 부착 · 사본은 접힌 부분이 보이도록 2면 분할</div></div>' +
    '<div class="a4-foot">' +
      '<div class="a4-row"><span class="k">지출처</span><span>' + esc(r.merchant || '') + '</span><span class="k" style="margin-left:auto">금액</span><span><b>' + fmtNum(r.amount) + '원</b></span></div>' +
      '<div class="a4-row"><span class="k">지출일</span><span>' + (r.paidDate || '') + '</span><span class="k" style="margin-left:auto">결제</span><span>' + esc(r.payType || '') + '</span></div>' +
      '<div class="sign"><div>담당 대의원 서명</div><div>날짜</div></div>' +
      '<div class="chk">체크: [ ] 필수항목 ' + req.length + '  [ ] 날짜=결제일  [ ] 훼손없음  [ ] 영수증 번호·행사명 기입</div>' +
    '</div></div>';
}

/* ============================ v1.1.0 팀 공유(Firebase · BYO) ============================ */
/* Firebase JS SDK 는 사용자가 Firebase 를 연결했을 때만 공식 CDN ESM 으로 동적 로드한다.
   로컬 전용 사용자는 로딩·오프라인 캐시·무오류가 v1.0.0 과 100% 동일하다. */
const collabRt = {
  sdk: null, app: null, auth: null, db: null,
  orgId: '', pushTimer: null, applying: false,
  lastPushed: {}, lastRuleRev: 0,
  memberUnsub: null, orgUnsub: null, dataUnsubs: []
};

function nowStamp(){ return todayStr() + ' ' + nowHM(); }
function sanitizeOrgId(s){ return String(s || '').trim().toLowerCase().replace(/[^a-z0-9\-_]/g, '-').replace(/^-+|-+$/g, '').slice(0, 40); }
function genInviteCode(){ const ch = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; let s = ''; for (let i = 0; i < 6; i++) s += ch[Math.floor(Math.random() * ch.length)]; return s; }
function inviteLink(orgId){ return APP_BASE_URL + '?join=' + encodeURIComponent(orgId || ''); }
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
function loadFirebaseSdk(){
  if (collabRt.sdk) return Promise.resolve(collabRt.sdk);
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
      signOut: authM.signOut,
      getFirestore: fsM.getFirestore, doc: fsM.doc, collection: fsM.collection,
      getDoc: fsM.getDoc, setDoc: fsM.setDoc, deleteDoc: fsM.deleteDoc, onSnapshot: fsM.onSnapshot
    };
    return collabRt.sdk;
  }).catch(e => { fbSdkPromise = null; throw e; });
  return fbSdkPromise;
}

function collabUnsubscribeData(){
  (collabRt.dataUnsubs || []).forEach(u => { try { u(); } catch (e) {} });
  collabRt.dataUnsubs = [];
}
function collabUnsubscribeAll(){
  collabUnsubscribeData();
  if (collabRt.memberUnsub) { try { collabRt.memberUnsub(); } catch (e) {} collabRt.memberUnsub = null; }
  if (collabRt.orgUnsub) { try { collabRt.orgUnsub(); } catch (e) {} collabRt.orgUnsub = null; }
}
function orgDocPath(orgId){ return 'organizations/' + orgId; }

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
  return { bankBalance: st.settings.bankBalance === undefined ? null : st.settings.bankBalance, taskDone: st.taskDone || {}, updatedAt: nowStamp() };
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
  collabRt.dataUnsubs.push(sdk.onSnapshot(sdk.collection(db, orgDocPath(orgId), 'members'), snap => {
    collabState().members = snap.docs.map(d => Object.assign({uid: d.id}, d.data()));
    save({remote: true}); if (ui.tab === 'settings') render();
  }, onErr));
  collabRt.dataUnsubs.push(sdk.onSnapshot(sdk.collection(db, orgDocPath(orgId), 'auditLogs'), snap => {
    collabState().auditLogs = snap.docs.map(d => Object.assign({id: d.id}, d.data())).slice(-100);
    save({remote: true});
  }, onErr));
  const c = collabState();
  if (c.status !== 'online') { c.status = 'online'; c.statusMsg = '실시간 동기화 중'; save({remote: true}); updateHeader(); if (ui.tab === 'settings') render(); }
}

function subscribeMember(memRef, uid){
  const sdk = collabRt.sdk, db = collabRt.db, orgId = collabState().orgId;
  if (collabRt.memberUnsub) { try { collabRt.memberUnsub(); } catch (e) {} }
  collabRt.memberUnsub = sdk.onSnapshot(memRef, snap => {
    const c = collabState();
    const d = snap.data() || {};
    c.role = d.role || 'pending';
    c.roleName = d.roleName || '';
    if (c.role === 'pending') { c.status = 'pending'; c.statusMsg = '관리자 승인 대기 중'; collabUnsubscribeData(); }
    else { subscribeData(); }
    save({remote: true}); render();
  }, err => handleCollabError(err, '팀원 정보 오류'));
  if (collabRt.orgUnsub) { try { collabRt.orgUnsub(); } catch (e) {} }
  collabRt.orgUnsub = sdk.onSnapshot(sdk.doc(db, orgDocPath(orgId)), s => {
    if (s.exists()) {
      const d = s.data() || {}; const c = collabState();
      if (d.name) c.orgName = d.name;
      if (d.inviteCode) c.inviteCode = d.inviteCode;
      save({remote: true}); if (ui.tab === 'settings') render();
    }
  }, () => {});
}

async function handleAuthUser(user){
  const c = collabState(), sdk = collabRt.sdk, db = collabRt.db;
  if (!user) {
    collabUnsubscribeData();
    c.uid = ''; c.email = ''; c.role = ''; c.status = 'need_login'; c.statusMsg = '로그인이 필요합니다';
    save({remote: true}); render(); return;
  }
  c.uid = user.uid; c.email = user.email || ''; c.displayName = user.displayName || '';
  const orgRef = sdk.doc(db, 'organizations', c.orgId);
  let orgSnap;
  try { orgSnap = await sdk.getDoc(orgRef); } catch (e) { handleCollabError(e, '팀 정보를 읽지 못했습니다'); return; }
  let isFounder = false;
  if (!orgSnap.exists()) {
    isFounder = true;
    if (!c.inviteCode) c.inviteCode = genInviteCode();
    try {
      await sdk.setDoc(orgRef, { name: c.orgName || c.orgId, createdBy: user.uid, inviteCode: c.inviteCode, createdAt: nowStamp() });
    } catch (e) { handleCollabError(e, '팀을 만들지 못했습니다'); return; }
  } else {
    const od = orgSnap.data() || {};
    if (od.name) c.orgName = od.name;
    if (od.inviteCode) c.inviteCode = od.inviteCode;
    if (od.createdBy === user.uid) isFounder = true;
  }
  const memRef = sdk.doc(db, orgDocPath(c.orgId), 'members', user.uid);
  let memSnap;
  try { memSnap = await sdk.getDoc(memRef); } catch (e) { handleCollabError(e, '팀원 정보를 읽지 못했습니다'); return; }
  if (!memSnap.exists()) {
    const entered = String(c.enteredInvite || '').trim().toUpperCase();
    const code = String(c.inviteCode || '').toUpperCase();
    if (!isFounder && code && entered !== code) {
      toast('초대 코드가 맞지 않습니다 — 회장에게 받은 6자리 초대 코드를 입력하세요');
      c.status = 'need_login'; c.statusMsg = '초대 코드 확인 필요'; save({remote: true}); render(); return;
    }
    const role = isFounder ? 'admin' : 'pending';
    try {
      await sdk.setDoc(memRef, { role, roleName: isFounder ? '회장' : '', email: user.email || '', displayName: user.displayName || '', joinedAt: nowStamp(), status: role === 'admin' ? 'active' : 'pending', inviteCode: entered });
      memSnap = await sdk.getDoc(memRef);
    } catch (e) { handleCollabError(e, '팀원 등록 실패'); return; }
  }
  subscribeMember(memRef, user.uid);
}

async function ensureAuthAndStart(){
  const c = collabState();
  const sdk = await loadFirebaseSdk();
  if (collabRt.auth) { try { await sdk.signOut(collabRt.auth); } catch (e) {} }
  collabUnsubscribeAll();
  if (collabRt.app) { try { await sdk.deleteApp(collabRt.app); } catch (e) {} collabRt.app = null; }
  collabRt.sdk = sdk;
  collabRt.app = sdk.initializeApp(c.config);
  collabRt.auth = sdk.getAuth(collabRt.app);
  collabRt.db = sdk.getFirestore(collabRt.app);
  collabRt.orgId = c.orgId;
  collabRt.lastPushed = {}; collabRt.lastRuleRev = 0;
  sdk.onAuthStateChanged(collabRt.auth, (user) => { handleAuthUser(user).catch(e => handleCollabError(e, '로그인 처리 실패')); });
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
  const role = currentRole();
  const cols = ['events','docs','receipts','ledger','audits','org','comments','todos'];
  for (const col of cols) {
    if (role === 'viewer' && col !== 'comments') continue;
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
  if (role === 'admin' || role === 'editor') {
    const meta = metaPayload(); const mj = JSON.stringify(meta);
    if (collabRt.lastPushed.meta !== mj) { collabRt.lastPushed.meta = mj; await sdk.setDoc(sdk.doc(db, orgDocPath(orgId), 'meta', 'settings'), meta); }
  }
  if (role === 'admin') {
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
  if (collabActive() && collabRt.db && c.status === 'online' && (currentRole() === 'admin' || currentRole() === 'editor')) {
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
  if (c.joinFromLink) {
    h += '<div class="collab-note" id="collabJoinBanner">🔗 초대 링크로 들어오셨습니다 — 팀 ID <b>' + esc(c.joinFromLink) + '</b>. 아래 3단계로 Firebase를 연결하고 로그인하면 합류됩니다.</div>';
  }
  h += '<div class="collab-guide" id="collabGuide">' +
    '<div class="collab-guide-title">🚀 처음이세요? 딱 3단계면 팀 공유가 켜집니다 (무료 Spark 요금제 · 카드 등록 없음)</div>' +
    '<ol class="collab-steps">' +
    '<li class="collab-step" data-step="1"><b>1단계 · Firebase 프로젝트 만들기</b><div>① <code>console.firebase.google.com</code> 접속 → <b>프로젝트 추가</b> → 프로젝트 이름 입력(예: 우리학과-학생회) → 계속 → Google 애널리틱스는 <b>사용 안 함</b> → <b>프로젝트 만들기</b>.</div></li>' +
    '<li class="collab-step" data-step="2"><b>2단계 · Authentication · Firestore · Storage 켜기</b><div>왼쪽 메뉴 <b>빌드</b> → <b>Authentication</b> → <b>시작하기</b> → <b>이메일/비밀번호</b> 사용 설정(Google 로그인도 켜면 편합니다). 다음 <b>빌드</b> → <b>Firestore Database</b> → <b>데이터베이스 만들기</b> → <b>프로덕션 모드</b> → 위치 <b>asia-northeast3(서울)</b> → 사용 설정. 영수증 사진을 올리려면 <b>빌드</b> → <b>Storage</b> → <b>시작하기</b>.</div></li>' +
    '<li class="collab-step" data-step="3"><b>3단계 · firebaseConfig 붙여넣기 + 보안 규칙 게시</b><div>왼쪽 ⚙️ <b>프로젝트 설정</b> → <b>일반</b> → <b>내 앱</b> → <b>&lt;/&gt;(웹)</b> 추가 → 보이는 <code>firebaseConfig</code>를 통째로 복사해 아래 칸에 붙여넣기 → <b>🔌 Firebase 연결</b>. 이어서 Firestore → <b>규칙</b> 탭에 <b>Firestore 규칙 복사</b>한 내용을 붙여넣고 <b>게시</b>, Storage → <b>규칙</b> 탭에는 <b>Storage 규칙 복사</b> 내용을 게시합니다.</div></li>' +
    '</ol>' +
    '<div class="row" style="margin-top:6px">' +
      '<button class="btn sm" id="btnCopyFirestoreRules" data-copy-rule="firestore">📋 Firestore 규칙 복사</button>' +
      '<button class="btn sm" id="btnCopyStorageRules" data-copy-rule="storage">📋 Storage 규칙 복사</button>' +
      '<span class="tiny muted">규칙 파일: firebase/firestore.rules · firebase/storage.rules</span>' +
    '</div></div>';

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
    h += '<div class="sub">③ 팀원 초대</div>' +
      '<div class="kv"><span>팀 ID</span><b id="collabOrgIdText">' + esc(c.orgId) + '</b></div>' +
      '<div class="kv"><span>초대 코드</span><b id="collabInviteCode">' + esc(c.inviteCode || '연결 후 자동 생성') + '</b></div>' +
      '<div class="copybox" id="collabInviteLink">' + esc(inviteLink(c.orgId)) + '</div>' +
      '<div class="row" style="margin-top:4px"><button class="btn sm" id="btnCopyInvite" onclick="App.collabCopyInvite()">📋 초대 링크 복사</button>' +
      '<span class="tiny muted">팀원은 이 링크로 들어와 로그인 → 초대 코드 입력 → 회장 승인 후 사용합니다.</span></div>';
    h += '<div class="sub">④ 첫 업로드 (로컬 → 클라우드 마이그레이션)</div>' +
      '<div class="row">' +
      (canAdmin() ? '<button class="btn sm primary" id="btnCollabMigrate" onclick="App.collabMigrate()">⬆ 로컬 데이터를 클라우드로 첫 업로드</button>' : '<span class="tiny muted" id="collabMigrateNote">첫 업로드는 관리자(회장)만 실행할 수 있습니다.</span>') +
      '<span class="tiny muted">' + (c.migratedAt ? '마지막 업로드 ' + esc(c.migratedAt) : '아직 업로드 전') + '</span></div>' +
      (c.cloudEmpty ? '<div class="collab-note" id="collabCloudEmpty" style="margin-top:6px">☁️ 클라우드가 비어 있습니다 — 로컬 자료는 그대로 두었습니다. 관리자가 [첫 업로드]를 누르면 팀과 공유됩니다.</div>' : '');
    h += '<div class="sub">⑤ 팀원 역할 관리 (관리자 전용)</div>';
    if (!canAdmin()) h += '<div class="tiny muted" id="collabMembersNote">팀원 역할 변경은 관리자(회장)만 할 수 있습니다.</div>';
    const ms = c.members || [];
    if (!ms.length) h += '<div class="muted small">아직 팀원이 없습니다. 팀원이 초대 링크로 로그인하면 여기에 나타납니다.</div>';
    ms.forEach(m => {
      const mm = ROLE_META[m.role] || ROLE_META.pending;
      h += '<div class="member-row" data-member-uid="' + esc(m.uid) + '"><div class="row nowrap"><b class="grow" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + esc(m.email || m.uid) + '</b>' + badge(mm.badge, mm.label) + '</div>' +
        '<div class="row" style="margin-top:4px">' +
        '<select data-member-role="' + esc(m.uid) + '"' + (canAdmin() ? '' : ' disabled') + '>' + ['admin','editor','viewer'].map(x => '<option value="' + x + '"' + ((m.role === x) ? ' selected' : '') + '>' + ROLE_META[x].label + '</option>').join('') + '</select>' +
        '<input type="text" placeholder="표시 역할명 (예: 총무)" value="' + esc(m.roleName || '') + '" data-member-name="' + esc(m.uid) + '"' + (canAdmin() ? '' : ' disabled') + ' style="flex:1;min-width:100px">' +
        (canAdmin() ? '<button class="btn sm primary" data-member-save="' + esc(m.uid) + '" onclick="App.collabSaveMember(this.dataset.memberSave)">저장</button>' : '') +
        '</div></div>';
    });
  }

  h += '<div class="sub">읽기 전용 화면 보호</div>' +
    '<div class="row" style="margin-bottom:6px"><span style="flex:1;font-size:13px">읽기 전용(교수님·대의원)에게 민감정보(이름·연락처·계좌) 자동 마스킹</span><button class="btn sm' + (c.autoMask !== false ? ' primary' : '') + '" id="btnToggleAutoMask" onclick="App.collabToggleAutoMask()">' + (c.autoMask !== false ? '켜짐' : '꺼짐') + '</button></div>';

  h += '<div class="sub">🧪 역할 미리보기 (연결 없이 권한 연습)</div>' +
    '<div class="row">' +
    ['admin','editor','viewer'].map(x => '<button class="btn sm' + (r === x && c.sim ? ' primary' : '') + '" data-sim-role="' + x + '" onclick="App.collabSimulate(this.dataset.simRole)">' + ROLE_META[x].label + '</button>').join('') +
    '<button class="btn sm' + (!c.sim ? ' primary' : '') + '" id="btnSimOff" data-sim-role="" onclick="App.collabSimulate(this.dataset.simRole)">미리보기 해제</button></div>' +
    '<div class="tiny muted" style="margin-top:4px">미리보기는 이 기기 화면에서 권한을 흉내 내는 연습용입니다. 실제 팀 공유에서는 Firebase 보안 규칙이 서버에서 강제합니다.</div>';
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
    '<div class="muted small">팀 <b>' + esc(c.orgName || c.orgId) + '</b>의 관리자(회장)가 역할을 승인하면 바로 들어옵니다.</div>' +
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
function renderModal(){
  const m = $('modal');
  if (!st.onboarded) { m.classList.remove('hidden'); m.innerHTML = onboardingHTML(); return; }
  if (ui.modal === 'newEvent') { m.classList.remove('hidden'); m.innerHTML = newEventModalHTML(); return; }
  if (ui.modal === 'editEvent') { m.classList.remove('hidden'); m.innerHTML = editEventModalHTML(); return; }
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

function refreshLive(){
  document.querySelectorAll('[data-live^="grpTotal:"]').forEach(el => { const p = el.dataset.live.split(':'); const d = docById(p[1]); if (d) el.textContent = '소계 ' + fmtNum(groupTotal(d.payload.expenseItems[+p[2]])); });
  document.querySelectorAll('[data-live^="docTotal:"]').forEach(el => { const d = docById(el.dataset.live.split(':')[1]); if (d) el.textContent = fmtNum(docAmount(d)) + '원'; });
  document.querySelectorAll('[data-live^="rcTotal:"]').forEach(el => { const r = receiptById(el.dataset.live.split(':')[1]); if (r) el.textContent = fmtNum(receiptAmountFromLines(r)) + '원'; });
  document.querySelectorAll('[data-live^="rcBadges:"]').forEach(el => { const r = receiptById(el.dataset.live.split(':')[1]); if (r) el.innerHTML = badgeLines(checkReceipt(r, eventById(r.eventId))); });
  const ws = $('wsRemain');
  if (ws && ui.eventId) { const s = summarizeEvent(eventById(ui.eventId)); ws.innerHTML = '<span>예산 ' + fmtNum(s.budgetTotal) + ' − 지출 ' + fmtNum(s.receiptsSum) + ' =</span><b>남은 예산 ' + fmtNum(s.remaining) + '원</b>'; }
  const bb = $('bankBadge');
  if (bb) { const lt = ledgerTotals(); bb.className = 'badge ' + (lt.bankMatch === null ? 'gray' : lt.bankMatch ? 'green' : 'red'); bb.textContent = lt.bankMatch === null ? '미입력' : lt.bankMatch ? '전자장부 합계와 일치' : '불일치'; }
  updateHeader();
}

function download(filename, text){
  const blob = new Blob([text], {type: 'application/json;charset=utf-8'});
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
  ui.tab = 'events'; ui.eventId = null; ui.openSteps = new Set(); ui.editingReceipt = null;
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
  openCollab(){ ui.tab = 'settings'; ui.openFolds.add('collab'); render(); window.scrollTo(0, 0); },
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
    if (ent === 'ev') { const ev = eventById(el.dataset.id); if (ev) ev[el.dataset.field] = val; }
    else if (ent === 'doc') { const d = docById(el.dataset.id); if (d) { const f = el.dataset.field; d[f] = (f === 'photosEvent' || f === 'photosItems') ? num(val) : val; } }
    else if (ent === 'docgrp') { const d = docById(el.dataset.doc); if (d) d.payload.expenseItems[+el.dataset.g][el.dataset.f] = val; }
    else if (ent === 'org') { const o = st.org.find(x => x.id === el.dataset.id); if (o) o[el.dataset.f] = val; }
    save(); refreshLive();
  },
  onFieldChange(el){
    if (!guard('edit')) return;
    const ent = el.dataset.ent;
    if (ent === 'audit') { const a = st.audits.find(x => x.id === el.dataset.id); if (a) a.result = el.value; save(); render(); return; }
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
  toggleRcFlag(id, flag){ if (!guard('edit')) return; const r = receiptById(id); if (!r) return; r[flag] = !r[flag]; syncReceiptToLedger(r); save(); render(); },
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
  openTask(key){
    const t = allTasks().find(x => x.key === key); if (!t || !t.eventId) return;
    ui.tab = 'events'; ui.eventId = t.eventId; if (t.step) ui.openSteps.add(t.step);
    render(); window.scrollTo(0, 0);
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
  toggleBinder(id, i){ if (!guard('edit')) return; const a = st.audits.find(x => x.id === id); if (!a) return; a.binder = a.binder || []; a.binder[i] = !a.binder[i]; save(); },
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
  exportJSON(kind){
    if (!guard('admin')) return;
    const payload = kind === 'internal' ? Object.assign({}, st, {_kind: 'internal', _exportedAt: todayStr()}) : Object.assign(maskState(st), {_kind: 'share-masked', _exportedAt: todayStr()});
    download('council_' + kind + '_' + todayStr() + '.json', JSON.stringify(payload, null, 2));
    toast(kind === 'internal' ? '내부 원본 JSON을 내보냈습니다' : '공유용 마스킹본 JSON을 내보냈습니다');
  },
  exportRulepack(){
    const rp = st.rulepack;
    download((todayStr().slice(0, 4)) + '_' + (rp.org.department || '학과') + '_규칙팩.json', JSON.stringify(rp, null, 2));
    toast('규칙팩 JSON을 내보냈습니다');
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
  resetAll(){ if (!guard('admin')) return; st = freshState(); ui.tab = 'events'; ui.eventId = null; ui.editingReceipt = null; try { localStorage.removeItem(STORAGE_KEY); } catch (e) {} save(); render(); },
  pickPhoto(rcId){ if (!guard('edit')) return; ui.photoTarget = rcId; $('photoInput').value = ''; $('photoInput').click(); },
  handlePhotoFile(file){
    if (!guard('edit')) return;
    const rcId = ui.photoTarget; const r = receiptById(rcId); if (!r) return;
    const fr = new FileReader();
    fr.onload = () => { const img = new Image(); img.onload = () => { const res = analyzePhoto(img); r.photoThumb = res.thumb; r.photoCheck = {blur: res.blur, edge: res.edge, variance: res.variance}; save(); render(); toast(res.edge ? '🔴 잘림 — 다시 촬영' : res.blur ? '🟡 흐림 — 글자 판독 불가 위험' : '🟢 사진 상태 양호'); if (collabActive()) { try { uploadReceiptPhoto(rcId, compressPhotoDataUrl(img)); } catch (e) {} } }; img.src = fr.result; };
    fr.readAsDataURL(file);
  },
  openPrint(rcId){ ui.printReceipt = rcId; renderPrint(); },
  closePrint(){ ui.printReceipt = null; renderPrint(); },
  doPrint(){ window.print(); },

  /* ---------- v1.1.0 팀 공유 동작 ---------- */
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
    if (r && !ROLE_META[r]) return;
    if (collabActive() && c.uid) { toast('실제 팀에 연결된 동안에는 역할 미리보기를 바꿀 수 없습니다'); return; }
    c.sim = r;
    logAudit(r ? '역할 미리보기' : '미리보기 해제', r ? ROLE_META[r].label : '');
    save({remote: true});
    render();
    toast(r ? '역할 미리보기: ' + ROLE_META[r].label : '역할 미리보기 해제 — 로컬 전용');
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
    c.config = cfg; c.orgId = orgId; c.orgName = orgName || c.orgName || orgId; c.configured = true; c.status = 'connecting'; c.statusMsg = 'Firebase 연결 중…'; c.sim = ''; c.cloudEmpty = false; c.joinFromLink = '';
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
    c.configured = false; c.config = null; c.uid = ''; c.email = ''; c.role = ''; c.roleName = ''; c.status = 'local'; c.statusMsg = ''; c.members = []; c.sim = ''; c.cloudEmpty = false;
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
    const c = collabState(); c.uid = ''; c.email = ''; c.role = ''; c.roleName = ''; c.status = c.configured ? 'need_login' : 'local'; c.statusMsg = '';
    save({remote: true}); render(); toast('로그아웃했습니다');
  },
  async collabCopyInvite(){
    const c = collabState(); if (!c.orgId) { toast('먼저 Firebase에 연결해 팀 ID를 만드세요'); return; }
    const text = inviteLink(c.orgId) + '\n팀 ID: ' + c.orgId + (c.inviteCode ? '\n초대 코드: ' + c.inviteCode : '');
    const ok = await copyToClipboard(text);
    toast(ok ? '초대 링크·초대 코드를 복사했습니다 — 팀원에게 보내세요' : '복사 실패 — 길게 눌러 복사하세요');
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
    const role = sel ? sel.value : '';
    const roleName = nm ? nm.value.trim() : '';
    if (!['admin','editor','viewer'].includes(role)) { toast('역할을 고르세요'); return; }
    const m = (c.members || []).find(x => x.uid === uidStr);
    if (m) { m.role = role; m.roleName = roleName; c.members = c.members.map(x => x.uid === uidStr ? Object.assign({}, x, {role, roleName}) : x); }
    logAudit('역할 변경', (m && m.email ? m.email : uidStr) + ' → ' + (ROLE_META[role] ? ROLE_META[role].label : role) + (roleName ? ' (' + roleName + ')' : ''));
    if (collabActive() && collabRt.db && collabRt.sdk && c.status === 'online') {
      try { await collabRt.sdk.setDoc(collabRt.sdk.doc(collabRt.db, orgDocPath(c.orgId), 'members', uidStr), { role, roleName, status: 'active' }, { merge: true }); }
      catch (e) { handleCollabError(e, '역할 저장 실패'); return; }
    }
    save(); render(); toast('역할을 저장했습니다');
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
  loadSample, applySample, exportJSON(kind){ return App.exportJSON(kind); }, setPhotoTarget(id){ ui.photoTarget = id; }, setImportMode(mode){ ui.importMode = mode; },
  collab: {
    META: ROLE_META,
    rulesText: COLLAB_RULES,
    PHOTO_MAX_SIDE, PHOTO_QUALITY, APP_BASE_URL, FIREBASE_SDK_VERSION,
    parseConfig: parseFirebaseConfig, validateConfig: validateFirebaseConfig,
    inviteLink, sanitizeOrgId,
    get role(){ return currentRole(); },
    get chip(){ return syncChip(); },
    get state(){ return collabState(); },
    perm: function(what){ return perm(what); },
    simulate: function(role){ return App.collabSimulate(role); },
    setStatus: function(status, msg){ const c = collabState(); c.status = status; c.statusMsg = msg || ''; save({remote: true}); render(); },
    compressPhotoDataUrl: function(img){ return compressPhotoDataUrl(img); }
  }
};

function init(){
  loadState();
  try {
    const q = new URLSearchParams(location.search);
    const join = q.get('join');
    if (join) {
      const j = sanitizeOrgId(join);
      if (j) { const c = collabState(); c.joinFromLink = j; c.orgId = j; ui.openFolds.add('collab'); save({remote: true}); if (st.onboarded) ui.tab = 'settings'; }
    }
  } catch (e) {}
  window.addEventListener('resize', () => { if (ui.printReceipt) fitPrintPreview(); });
  if (st.settings.dark) document.documentElement.setAttribute('data-theme', 'dark');
  render();
  bindEvents();
  window.addEventListener('offline', () => { if (collabActive()) { const c = collabState(); c.status = 'offline'; c.statusMsg = '오프라인 대기 — 연결되면 자동 재동기화'; save({remote: true}); if (ui.tab === 'settings') render(); } });
  window.addEventListener('online', () => { if (collabActive()) { const c = collabState(); c.status = 'online'; c.statusMsg = '실시간 동기화 중'; save({remote: true}); pushLocalChanges().catch(() => {}); if (ui.tab === 'settings') render(); } });
  if ('serviceWorker' in navigator && /^https?:/.test(location.protocol)) {
    window.addEventListener('load', () => { navigator.serviceWorker.register('./sw.js').catch(() => {}); });
  }
  window.__councilReady = true;
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();

})();
