/* 아침나무 — state, habit design engine, metrics, rule-based coach */
window.TM = (function () {
  var D = window.TM_DATA;
  var KEY = 'tinyme.v1';
  /* v20261227-56: 동적 기상 단계 · 66일 공식 상수 — load() 가 모듈 첫 줄에서 normalize 를 부르므로
     다른 var 초기화보다 먼저 여기에 둠(안 그러면 load 시점에 undefined → NaN). */
  var WAKE_STEP_MIN = 10;
  var WAKE_ADAPT_DAYS = 6;
  var WAKE_TOTAL_DAYS = 66;
  var WAKE_MAX_STEPS = 10;
  var state = load();

  /* ---------------- dates ---------------- */
  function dkey(d) {
    var m = ('0' + (d.getMonth() + 1)).slice(-2);
    var day = ('0' + d.getDate()).slice(-2);
    return d.getFullYear() + '-' + m + '-' + day;
  }
  function parseKey(k) {
    var p = String(k).split('-');
    return new Date(+p[0], +p[1] - 1, +p[2]);
  }
  function addDays(d, n) {
    var x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    x.setDate(x.getDate() + n);
    return x;
  }
  function today() { return new Date(); }
  /* 정체성 문장 — 카드에서 한 줄로 보이도록 중복 공백과 끝 마침표만 정리합니다. */
  function cleanIdentity(value) {
    return String(value || '').replace(/\s+/g, ' ').trim().replace(/[.。]\s*$/, '').trim();
  }
  function daysBetween(a, b) {
    var x = new Date(a.getFullYear(), a.getMonth(), a.getDate()).getTime();
    var y = new Date(b.getFullYear(), b.getMonth(), b.getDate()).getTime();
    return Math.round((y - x) / 86400000);
  }

  /* ---------------- persistence ---------------- */
  function blank() {
    return {
      version: 1,
      habits: [],
      archive: [],
      activeId: null,
      evening: { enabled: true, time: '21:00', plans: {}, notified: {} },
      donations: { items: [] },
      coachMemo: { text: '', date: '' },
      lang: 'ko',
      dismissed: {},
      /* v20270101-86: 쉬는 날(공휴일 쉬기) — 'YYYY-MM-DD': true. 연속일·66일 도장판·5일 연속 계산에서 건너뜁니다. */
      restDays: {},
      /* v20270101-87: 공휴일 쉬기 스위치 — 기본 켜짐. 켜면 내장 법정공휴일(2026~2028) 모두를 쉬는 날로 자동 처리합니다. */
      skipHolidays: true,
      /* v20270101-87: 알람 요일(0=일 … 6=토) — 기본 월~금. 선택하지 않은 요일은 쉬는 날(알람 없음)로 처리합니다. */
      alarmDays: [1, 2, 3, 4, 5],
      createdAt: dkey(today())
    };
  }
  /* ---------------- 공휴일 · 쉬는 날 (v20270101-86) ----------------
     대한민국 법정공휴일(2026~2028 · 대체공휴일 포함)은 data.js 의 D.HOLIDAYS 에 있습니다.
     사용자가 '공휴일 쉬기'를 누르면 오늘 날짜가 state.restDays 에 true 로 저장되고,
     그 날은 실패·누락이 아니라 휴식으로 건너뜁니다(연속일 · 5일 연속 · 66칸 도장판 보호). */
  function normalizeRestDays(raw) {
    var out = {};
    if (Array.isArray(raw)) {
      raw.forEach(function (k) { k = String(k || '').slice(0, 10); if (/^\d{4}-\d{2}-\d{2}$/.test(k)) out[k] = true; });
    } else if (raw && typeof raw === 'object') {
      Object.keys(raw).forEach(function (k) { if (raw[k] && /^\d{4}-\d{2}-\d{2}$/.test(k)) out[k] = true; });
    }
    return out;
  }
  /* v20270101-87: 알람 요일 정리 — 0(일)~6(토) 정수만 중복 없이 오름차순. 잘못된 값이면 기본 월~금. */
  var ALARM_DAYS_DEFAULT = [1, 2, 3, 4, 5];
  function normalizeAlarmDays(raw) {
    if (!Array.isArray(raw)) return ALARM_DAYS_DEFAULT.slice();
    var seen = {}, out = [];
    raw.forEach(function (n) {
      n = parseInt(n, 10);
      if (n >= 0 && n <= 6 && !seen[n]) { seen[n] = true; out.push(n); }
    });
    out.sort(function (a, b) { return a - b; });
    return out;
  }
  function alarmDays() { return normalizeAlarmDays(state.alarmDays); }
  function setAlarmDays(days) { state.alarmDays = normalizeAlarmDays(days); save(); return state.alarmDays; }
  function weekdayOf(dateKey) {
    var p = String(dateKey || '').split('-');
    if (p.length !== 3) return -1;
    return new Date(+p[0], +p[1] - 1, +p[2]).getDay();
  }
  function holidayOf(dateKey) {
    return (D.HOLIDAYS && D.HOLIDAYS[String(dateKey || '').slice(0, 10)]) || '';
  }
  function skipHolidays() { return state.skipHolidays !== false; }
  /* v20270101-87: 쉬는 날인가 — ① 직접 저장한 restDays ② 공휴일에는 끄기 스위치의 법정공휴일
     ③ 알람 요일(alarmDays)에 없는 요일 — 세 가지 중 하나면 그날은 알람이 없고, 연속일·5일 연속·
     66칸 도장판·실행률 분모에서 건너뜁니다(실패가 아님). */
  function isRestDay(dateKey) {
    dateKey = String(dateKey || '').slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) return false;
    if (state.restDays && state.restDays[dateKey]) return true;
    if (skipHolidays() && holidayOf(dateKey)) return true;
    if (Array.isArray(state.alarmDays)) {
      var dow = weekdayOf(dateKey);
      if (dow >= 0 && state.alarmDays.indexOf(dow) < 0) return true;
    }
    return false;
  }
  /* v20270101-87: '공휴일에는 끄기' 스위치 켜기/끄기 — 3/4 '이름과 기상송을 정해요'의 알람 사용 바로 아래 토글. */
  function setSkipHolidays(on) {
    state.skipHolidays = !!on;
    save();
    return state.skipHolidays;
  }
  function isRestLog(l) { return !!(l && l.status === 'rest'); }
  /* 이 습관에서 그 날이 쉬는 날인가 — 날짜별 restDays 또는 그날의 휴식 기록(log.status='rest'). */
  function isRestAt(h, dateKey) {
    dateKey = String(dateKey || '').slice(0, 10);
    if (isRestDay(dateKey)) return true;
    return !!(h && h.logs && isRestLog(h.logs[dateKey]));
  }
  function restDaysList() {
    return Object.keys(state.restDays || {}).filter(function (k) { return state.restDays[k]; }).sort();
  }
  /* 쉬는 날 켜기/끄기 — 켜면 그날의 휴식 기록(log.status='rest')을 함께 남기고,
     끄면 오늘의 휴식 기록을 지워 원래 상태(기상 인증하기)로 되돌립니다. */
  function setRestDay(dateKey, on) {
    dateKey = String(dateKey || '').slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) return false;
    if (!state.restDays || typeof state.restDays !== 'object') state.restDays = {};
    if (on) {
      state.restDays[dateKey] = true;
      state.habits.forEach(function (h) {
        var logs = h.logs || (h.logs = {});
        var cur = logs[dateKey];
        if (isSuccess(cur)) return;
        var next = Object.assign({}, cur || {}, { status: 'rest', restDay: true, at: Date.now() });
        if (!next.level) next.level = h.currentLevel;
        delete next.reason; delete next.reasonKey;
        logs[dateKey] = next;
      });
    } else {
      delete state.restDays[dateKey];
      state.habits.forEach(function (h) {
        var cur = h.logs && h.logs[dateKey];
        if (isRestLog(cur)) delete h.logs[dateKey];
      });
    }
    save();
    return !!on;
  }
  /* ---------------- themes ---------------- */
  function themeOf(key) {
    for (var i = 0; i < D.THEMES.length; i++) if (D.THEMES[i].key === key) return D.THEMES[i];
    return D.THEMES[0];
  }
  function themeCounts(list, exceptId) {
    var counts = {};
    D.THEMES.forEach(function (t) { counts[t.key] = 0; });
    (list || []).forEach(function (h) {
      if (exceptId && h.id === exceptId) return;
      if (h.theme && Object.prototype.hasOwnProperty.call(counts, h.theme)) counts[h.theme]++;
    });
    return counts;
  }
  /* 새 습관에는 아직 안 쓴 색을 순서대로 준다.
     v20261226-51: 아침나무는 색을 세이지 그린 하나로 고정합니다(1/3 색 선택 칩 제거).
     저장된 습관의 theme 값은 데이터 호환을 위해 그대로 두고, 화면은 항상 세이지 그린으로 그립니다. */
  function nextTheme(list, exceptId) {
    return 'sage';
  }
  /* 저장된 예전 데이터에 색이 없거나 잘못된 경우에만 빈 색을 채운다.
     사용자가 직접 고른 유효한 색은 그대로 둔다. */
  function ensureThemes(list) {
    (list || []).forEach(function (h) {
      if (!h.theme || themeOf(h.theme).key !== h.theme) h.theme = nextTheme(list);
    });
    return list;
  }
  /* 행동 문구에 적힌 숫자를 읽습니다 — 크기 입력칸을 없앤 뒤(v20261218-35) 단계 크기(amount)와
     표시(label)는 행동 문구가 기준입니다. 예: '하루 2,000원 저축하기' → 2000, '5분 걷기' → 5.
     숫자가 없으면 fallback(기존 크기)을 그대로 씁니다. */
  function actionAmount(action, unit, fallback) {
    var s = String(action || '').replace(/,/g, '');
    var m, num = null;
    if (unit === '원') {
      m = s.match(/(\d+(?:\.\d+)?)\s*만\s*원/); if (m) num = Math.round(parseFloat(m[1]) * 10000);
      if (num == null) { m = s.match(/(\d+(?:\.\d+)?)\s*천\s*원/); if (m) num = Math.round(parseFloat(m[1]) * 1000); }
      if (num == null) { m = s.match(/(\d+)\s*원/); if (m) num = parseInt(m[1], 10); }
    } else if (unit === '분') {
      m = s.match(/(\d+)\s*시간\s*(?:(\d+)\s*분)?/); if (m) num = parseInt(m[1], 10) * 60 + (m[2] ? parseInt(m[2], 10) : 0);
      if (num == null) { m = s.match(/(\d+)\s*분/); if (m) num = parseInt(m[1], 10); }
    } else if (unit === '페이지') {
      m = s.match(/(\d+)\s*(?:페이지|쪽|p\b|page)/i); if (m) num = parseInt(m[1], 10);
    } else if (unit === '잔') {
      m = s.match(/(\d+)\s*잔/); if (m) num = parseInt(m[1], 10);
    } else if (unit === '개') {
      m = s.match(/(\d+)\s*개/); if (m) num = parseInt(m[1], 10);
    }
    if (!(num > 0)) return fallback;
    return num;
  }
  function levelLabel(amount, unit) {
    return unit === '원' ? amount.toLocaleString('ko-KR') + '원' : amount + unit;
  }
  /* LV.1~5(기상은 6단계) 모든 단계에 [언제 · 어디서 · 어떤 행동]이 빠지지 않게 맞춥니다.
     when/where 가 없는 기존 저장값·백업은 유형별 가이드라인으로 안전하게 채웁니다. */
  function normalizeLevelPlans(levels, type, goalText) {
    var cfg = D.TYPES[type] || D.TYPES.growth;
    var whens = type === 'wake' ? wakeWhens(goalText || '') : (cfg.whens || []), wheres = cfg.wheres || [];
    (levels || []).forEach(function (lv, i) {
      if (!lv || typeof lv !== 'object') return;
      lv.level = parseInt(lv.level, 10) || (i + 1);
      lv.action = String(lv.action || '').replace(/\s+/g, ' ').trim();
      lv.when = String(lv.when || '').replace(/\s+/g, ' ').trim() || whens[i] || '';
      lv.where = String(lv.where || '').replace(/\s+/g, ' ').trim() || wheres[i] || '';
      lv.reward = String(lv.reward || '').replace(/\s+/g, ' ').trim().slice(0, 40);
      /* 구버전·손상된 저장값에 숫자 필드가 없거나 NaN이어도 화면에 NaN이 나오지 않게 맞춥니다. */
      var lvMinutes = parseInt(lv.minutes, 10);
      if (!(lvMinutes > 0)) {
        var mins = cfg.mins || [];
        var lvAmount = parseInt(lv.amount, 10);
        lvMinutes = (typeof mins[i] === 'number' && mins[i] > 0) ? mins[i] : (cfg.unit === '분' && lvAmount > 0 ? lvAmount : 2);
      }
      lv.minutes = Math.min(600, lvMinutes);
      var lvUnit = lv.unit || cfg.unit || '분';
      var curAmount = parseInt(lv.amount, 10);
      if (!(curAmount > 0)) curAmount = 0;
      /* 행동 문구에 숫자가 있으면 그 숫자가 단계 크기입니다. (v20261218-35 · 기상은 제외)
         저장된 구데이터·백업의 amount·label도 행동 문구와 어긋나지 않게 맞춥니다. */
      if (type !== 'wake' && lv.action) {
        var parsed = actionAmount(lv.action, lvUnit, 0);
        if (parsed > 0) { curAmount = parsed; lv.label = levelLabel(parsed, lvUnit); }
      }
      lv.unit = lvUnit;
      lv.amount = curAmount;
      if (lv.label == null || String(lv.label).trim() === '') lv.label = curAmount ? levelLabel(curAmount, lvUnit) : '';
      else lv.label = String(lv.label);
    });
    return levels;
  }
  function normalize(h) {
    if (!h || typeof h !== 'object') return null;
    var type = D.TYPES[h.type] ? h.type : 'growth';
    h.type = type;
    h.id = h.id || ('h' + Math.random().toString(36).slice(2, 9));
    h.theme = (h.theme && themeOf(h.theme).key === h.theme) ? h.theme : null;
    h.title = h.title || D.TYPES[type].label;
    h.identity = h.identity || D.TYPES[type].identity;
    h.goal = h.goal || h.title;
    h.signal = h.signal || D.TYPES[type].signal;
    h.environment = h.environment || D.TYPES[type].environment;
    /* 환경 세팅 — 저장된 개수 그대로(1개~여러 개) 보관합니다.
       v20261227-58: 사용자가 3/3에서 환경 항목을 모두 해제해 저장한 빈 배열([])을
       '저장값 없음'으로 보지 않고 그대로 빈 목록으로 둡니다. (예시 fallback 금지)
       또 v57 이하에서 '모두 해제 후 저장 → 예시로 채워짐' 버그로 기상 유형에 옛 예시 3개가
       그대로 저장된 값은 선택한 적 없는 기본값이므로 비웁니다. */
    var envTpl = D.TYPES[type].envs || [];
    var envSrc = Array.isArray(h.envs) ? h.envs.slice() : null;
    var envCk = Array.isArray(h.envChecked) ? h.envChecked : [];
    if (type === 'wake' && envSrc && envTpl.length && envSrc.length === envTpl.length) {
      var envIsTpl = envSrc.every(function (x, xi) {
        return String(x || '').replace(/\s+/g, ' ').trim() === String(envTpl[xi] || '').replace(/\s+/g, ' ').trim();
      });
      if (envIsTpl) { envSrc = []; envCk = []; }
    }
    var envUse = envSrc || (type === 'wake' ? [] : envTpl);
    h.envs = [];
    h.envChecked = [];
    for (var ei = 0; ei < envUse.length; ei++) {
      var envText = String(envUse[ei] || '').replace(/\s+/g, ' ').trim().slice(0, 60);
      if (!envText) continue;
      h.envs.push(envText);
      h.envChecked.push(envCk[ei] === undefined ? true : !!envCk[ei]);
    }
    /* '습관을 위한 환경 만들기' 카드의 날짜별 체크 상태 — 최근 14일만 보관합니다. 항목 수만큼 그대로 둡니다. */
    var envDoneSrc = (h.envDone && typeof h.envDone === 'object' && !Array.isArray(h.envDone)) ? h.envDone : {};
    var envDone = {};
    Object.keys(envDoneSrc).sort().slice(-14).forEach(function (k) {
      var v = envDoneSrc[k];
      if (Array.isArray(v)) envDone[k] = v.map(function (b) { return !!b; });
    });
    h.envDone = envDone;
    var needLevels = levelCount(type);
    if (type === 'wake') {
      /* v20261227-56: 기상 단계 수는 '지금 → 목표' 차이에 따라 2~11단계로 달라집니다. */
      var wPlan = wakePlanOf(h);
      h.wakeStart = clockTextOf(wPlan.start);
      if (Array.isArray(h.levels) && h.levels.length === wPlan.n) {
        /* 단계 수가 계획과 같으면 저장값 그대로 */
      } else if (Array.isArray(h.levels) && h.levels.length === 5) {
        /* v20261226-50: 예전 5단계 기상 습관(6:50·6:30·6:20·6:10·6:00)을 새 사다리로 옮깁니다. */
        h.levels = migrateWakeLevels(h, h.levels);
      } else {
        h.levels = rebuildWakeLevels(h, wPlan);
      }
      needLevels = h.levels.length;
    } else if (Array.isArray(h.levels) && h.levels.length === needLevels) {
      /* 단계 수가 현재 유형과 같으면 저장값 그대로 */
    } else {
      h.levels = designLevels(type, null);
    }
    normalizeLevelPlans(h.levels, type, h.goal);
    /* v20261227-58: 기상 단계 행동에 남은 옛 긴 문구('6시 50분 알람에 거실 나와 물 한 잔 마시고 기상')를
       단계 시각 기준의 짧은 문구('6시 50분 기상' ~ '6시 기상')로 정리합니다. */
    if (type === 'wake') {
      var wShortActs = wakeActions(h.goal || '', h.wakeStart || '');
      for (var wai = 0; wai < h.levels.length && wai < wShortActs.length; wai++) {
        h.levels[wai].action = wShortActs[wai];
      }
    }
    /* 최소 성공 기준은 항상 1단계(LV.1) 행동으로 자동 설정합니다. (v20261218-31) */
    h.minSuccess = String((h.levels[0] && h.levels[0].action) || h.minSuccess || D.TYPES[type].minSuccess || '').trim();
    h.currentLevel = Math.min(needLevels, Math.max(1, parseInt(h.currentLevel, 10) || 1));
    /* 잠금 표시가 없는 예전 저장값·백업은 열린 단계로 보고, 현재 단계는 항상 열려 있습니다. */
    h.levels.forEach(function (lv, i) { lv.locked = !!lv.locked && i + 1 > h.currentLevel; });
    h.logs = (h.logs && typeof h.logs === 'object') ? h.logs : {};
    h.levelHistory = Array.isArray(h.levelHistory) ? h.levelHistory : [];
    h.signalHistory = Array.isArray(h.signalHistory) ? h.signalHistory : [{ date: h.createdAt || dkey(today()), signal: h.signal }];
    /* AI가 만든 전날 밤 준비 목록. 없으면 유형 기본 목록을 씁니다. */
    h.prep = (Array.isArray(h.prep) && h.prep.length) ? h.prep.map(function (x) { return String(x).slice(0, 40); }).slice(0, 4) : null;
    h.designBy = h.designBy === 'ai' ? 'ai' : 'local';
    h.maintain = !!h.maintain;
    /* v20261226-51: 기상 특화 3요소 — 일어나서 하고 싶은 일 · 목표 취침(비어 있으면 기상 시각 - 7시간 자동) · 주말에도 비슷하게 일어나기 */
    h.wakePurpose = String(h.wakePurpose || '').replace(/\s+/g, ' ').trim().slice(0, 40);
    /* v20261227-58: 기상 보상(wakePurpose)이 비어 있는 기존 저장값은 옛 단계별 보상(levels[].reward ·
       '자신을 위한 즉시적인 보상')이나 비슷한 이름의 필드에서 보상 문구를 찾아 옮깁니다. */
    if (type === 'wake' && !h.wakePurpose) {
      var rwCands = [h.wakeReward, h.wakePurposeText, h.purpose, h.morningReward, h.afterWake, h.immediateReward, h.reward, h.rewardText];
      if (Array.isArray(h.levels)) {
        var rwCur = h.levels[(parseInt(h.currentLevel, 10) || 1) - 1] || h.levels[0];
        if (rwCur) rwCands.push(rwCur.reward);
        h.levels.forEach(function (lv) { if (lv) rwCands.push(lv.reward); });
      }
      for (var rwI = 0; rwI < rwCands.length; rwI++) {
        var rwV = String(rwCands[rwI] || '').replace(/\s+/g, ' ').trim().slice(0, 40);
        if (rwV) { h.wakePurpose = rwV; break; }
      }
    }
    h.wakeBedtime = /^\d{2}:\d{2}$/.test(String(h.wakeBedtime || '')) ? String(h.wakeBedtime) : '';
    h.wakeWeekend = h.wakeWeekend === undefined ? true : !!h.wakeWeekend;
    h.wakeKept = (h.wakeKept && typeof h.wakeKept === 'object') ? { level: parseInt(h.wakeKept.level, 10) || 0, successDays: parseInt(h.wakeKept.successDays, 10) || 0 } : null;
    h.createdAt = h.createdAt || dkey(today());
    return h;
  }
  function load() {
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) return blank();
      var s = JSON.parse(raw);
      var b = blank();
      s.habits = Array.isArray(s.habits) ? s.habits.map(normalize).filter(Boolean) : [];
      s.archive = Array.isArray(s.archive) ? s.archive : [];
      ensureThemes(s.habits);
      s.evening = Object.assign(b.evening, s.evening || {});
      s.evening.plans = (s.evening.plans && typeof s.evening.plans === 'object') ? s.evening.plans : {};
      s.evening.notified = (s.evening.notified && typeof s.evening.notified === 'object') ? s.evening.notified : {};
      s.dismissed = (s.dismissed && typeof s.dismissed === 'object') ? s.dismissed : {};
      s.donations = (s.donations && Array.isArray(s.donations.items)) ? s.donations : { items: [] };
      s.coachMemo = (s.coachMemo && typeof s.coachMemo === 'object') ? { text: String(s.coachMemo.text || '').slice(0, 300), date: String(s.coachMemo.date || '') } : { text: '', date: '' };
      s.lang = s.lang === 'en' ? 'en' : 'ko';
      s.restDays = normalizeRestDays(s.restDays);
      s.skipHolidays = s.skipHolidays === undefined ? true : !!s.skipHolidays;
      s.alarmDays = normalizeAlarmDays(s.alarmDays);
      s.activeId = s.activeId || (s.habits[0] ? s.habits[0].id : null);
      if (s.activeId && !s.habits.some(function (h) { return h.id === s.activeId; })) s.activeId = s.habits[0] ? s.habits[0].id : null;
      return s;
    } catch (e) {
      return blank();
    }
  }
  function save() {
    /* v20261228-66: 시간 외 기상 기록 사진(log.photo)은 최근 3일만 보관합니다(용량 보호). */
    pruneLogPhotos();
    try { localStorage.setItem(KEY, JSON.stringify(state)); }
    catch (e) {
      /* 용량이 꽉 차면 사진을 먼저 비우고 한 번 더 시도합니다. */
      try {
        state.habits.forEach(function (h) { var lg = h.logs || {}; Object.keys(lg).forEach(function (k) { if (lg[k] && lg[k].photo) delete lg[k].photo; }); });
        localStorage.setItem(KEY, JSON.stringify(state));
      } catch (e2) { /* private mode / quota */ }
    }
  }
  function pruneLogPhotos() {
    try {
      var cut = dkey(addDays(today(), -3));
      (state.habits || []).forEach(function (h) {
        var lg = h.logs || {};
        Object.keys(lg).forEach(function (k) {
          if (k < cut && lg[k] && lg[k].photo) delete lg[k].photo;
        });
      });
    } catch (e) {}
  }

  /* ---------------- habit design ---------------- */
  function detectType(text) {
    var t = String(text || '').toLowerCase();
    /* '책상·책장'의 책이 독서로 읽히지 않게 지운다 */
    var noFurniture = t.replace(/책상|책장|책임|책갈피/g, ' ');
    if (/영어|english|토익|토플|오픽|회화|단어|문장|스피킹/.test(t)) return 'english';
    if (/독서|페이지|읽|독파|글\.\.\.|^\s*책|책\s*(읽|한|두|세|보|을|를|한\s*권)/.test(noFurniture)) return 'reading';
    if (/다이어트|체중|체지방|몸무게|감량|뱃살|군살|허리살|살\s*빼|빼기|빼고|뺄|식단|야식|간식|칼로리|단식|공복|kg|킬로그램/.test(t)) return 'diet';
    if (/운동|헬스|러닝|조깅|걷|산책|요가|수영|근력|스트레칭|필라테스|자전거|홈트|계단|플랭크/.test(t)) return 'exercise';
    /* v20261226-53: 온보딩 1/3 목표 칩이 '아침 6시'처럼 짧은 시각 문구를 쓰므로
       '(매일) 아침/오전 N시 [M분]'만 적어도 기상(wake)으로 읽습니다. */
    if (/기상|미라클모닝|일어나|수면|숙면|잠들|잠자|일찍\s*자|모닝\s*루틴|아침\s*루틴|알람|^(매일\s*)?(아침|오전)\s*\d{1,2}\s*시(\s*\d{1,2}\s*분)?\s*$/.test(t)) return 'wake';
    if (/물\s*(을|를)?\s*(마시|마실|한\s*잔|두\s*잔|\d+\s*(잔|리터|ml))|수분\s*(섭취|보충)|물병/.test(t)) return 'water';
    if (/저축|적금|재테크|투자|모으|가계부|지출|용돈|예산|소비|만원|만\s*원|\d\s*원/.test(t)) return 'saving';
    if (/일기|글쓰|글\s*쓰|필사|메모|기록|노트|저널|회고/.test(t)) return 'writing';
    if (/정리|청소|정돈|치우|버리|미니멀|설거지|빨래/.test(t)) return 'tidy';
    if (/명상|호흡|마음\s*챙|사색|冥想/.test(t)) return 'meditation';
    return 'growth';
  }
  function niceMinutes(v) {
    v = Math.max(1, Math.round(v));
    if (v < 10) return v;
    if (v < 30) return Math.round(v / 5) * 5;
    return Math.round(v / 10) * 10;
  }
  function timeTarget(t) {
    var m = t.match(/(\d+(?:\.\d+)?)\s*시간/);
    if (m) return { value: Math.max(1, Math.round(parseFloat(m[1]) * 60)), unit: '분' };
    m = t.match(/(\d+)\s*분/);
    if (m) return { value: Math.max(1, parseInt(m[1], 10)), unit: '분' };
    return null;
  }
  function parseKg(text) {
    var m = String(text || '').replace(/,/g, '').match(/(\d+(?:\.\d+)?)\s*(kg|킬로그램|키로)/i);
    return m ? parseFloat(m[1]) : null;
  }
  /* 저축은 언제나 '오늘 하루' 기준 금액으로 설계한다. 월간 목표는 30일로 나눔. */
  function savingDaily(text) {
    var t = String(text || '').replace(/,/g, '');
    var m, amt = null;
    m = t.match(/(\d+(?:\.\d+)?)\s*만\s*원/);
    if (m) amt = Math.round(parseFloat(m[1]) * 10000);
    if (amt == null) { m = t.match(/(\d+(?:\.\d+)?)\s*천\s*원/); if (m) amt = Math.round(parseFloat(m[1]) * 1000); }
    if (amt == null) { m = t.match(/(\d+)\s*원/); if (m) amt = parseInt(m[1], 10); }
    if (amt == null || !(amt > 0)) amt = 5000;
    var dailyHint = /매일|하루|하루에|일일|1일/.test(t);
    var monthlyHint = /한\s*달|한달|매달|매월|이번\s*달|월간|달마다|1\s*개월|30일/.test(t);
    var monthly = monthlyHint || (!dailyHint && amt >= 200000);
    if (monthly) return Math.max(1000, Math.round(amt / 30 / 1000) * 1000);
    return Math.max(100, Math.round(amt / 100) * 100);
  }
  function targetValue(type, text) {
    var t = String(text || '').replace(/,/g, '');
    var m, tt;
    if (type === 'reading') {
      m = t.match(/(\d+)\s*(페이지|쪽|p\b|page)/i);
      if (m) return { value: Math.max(1, parseInt(m[1], 10)), unit: '페이지' };
      return { value: 30, unit: '페이지' };
    }
    if (type === 'saving') return { value: savingDaily(t), unit: '원' };
    if (type === 'diet') {
      tt = timeTarget(t);
      if (tt) return tt;
      var kg = parseKg(t);
      if (kg != null) return { value: kg >= 8 ? 60 : 45, unit: '분' };
      return { value: 45, unit: '분' };
    }
    if (type === 'water') {
      m = t.match(/(\d+(?:\.\d+)?)\s*잔/);
      if (m) return { value: Math.min(20, Math.max(1, Math.round(parseFloat(m[1])))), unit: '잔' };
      m = t.match(/(\d+(?:\.\d+)?)\s*(리터|ℓ|liter|l\b)/i);
      if (m) return { value: Math.min(20, Math.max(1, Math.round(parseFloat(m[1]) * 4))), unit: '잔' };
      m = t.match(/(\d+)\s*ml/i);
      if (m) return { value: Math.min(20, Math.max(1, Math.round(parseInt(m[1], 10) / 250))), unit: '잔' };
      return { value: 8, unit: '잔' };
    }
    if (type === 'tidy') {
      m = t.match(/(\d+)\s*개/);
      if (m) return { value: Math.min(100, Math.max(1, parseInt(m[1], 10))), unit: '개' };
      return { value: 15, unit: '개' };
    }
    tt = timeTarget(t);
    if (tt) return tt;
    if (type === 'meditation') return { value: 10, unit: '분' };
    if (type === 'wake' || type === 'writing') return { value: 30, unit: '분' };
    if (type === 'exercise') return { value: 30, unit: '분' };
    if (type === 'growth') return { value: 10, unit: '분' };
    return { value: 30, unit: '분' };
  }
  function buildAmounts(base, target) {
    /* 단계 수는 base 길이를 따릅니다 — 기상은 6단계(v20261226-50), 나머지 유형은 5단계. */
    var n = base.length || 5;
    var top = base[base.length - 1];
    if (target === top) return base.slice();
    if (target > top) return base.slice(0, n - 1).concat([target]);
    var first = base[0];
    var out = [];
    for (var i = 0; i < n; i++) {
      var v = first * Math.pow(target / first, i / (n - 1));
      if (i === n - 1) v = target;
      out.push(niceMinutes(v));
    }
    // dedupe ascending, keep n
    out = out.filter(function (v, i) { return out.indexOf(v) === i; }).sort(function (a, b) { return a - b; });
    while (out.length < n) {
      var prev = 0, inserted = false;
      for (var j = 0; j < out.length; j++) {
        if (out[j] - prev >= 2) { out.splice(j, 0, prev + Math.max(1, Math.round((out[j] - prev) / 2))); inserted = true; break; }
        prev = out[j];
      }
      if (!inserted) out.unshift(Math.max(1, out[0] - 1));
      out = out.filter(function (v, i2) { return out.indexOf(v) === i2; }).sort(function (a, b) { return a - b; });
      if (out.length > n) out = out.slice(0, n);
    }
    return out.slice(0, n);
  }
  /* 유형별 단계 수 — 기상(wake)은 10분 간격 6단계, 나머지는 5단계입니다. (v20261226-50) */
  function levelCount(type) {
    var cfg = D.TYPES[type] || D.TYPES.growth;
    return (cfg.base && cfg.base.length) || 5;
  }
  /* 기본 베이스 문장 하나를 두고 숫자(시간·양)만 단계마다 바꿉니다. (v20261218-34) */
  function same5(s) { return [s, s, s, s, s]; }
  function actionFor(type, amount, unit) {
    var a = amount;
    var money = a.toLocaleString('ko-KR') + '원';
    switch (type) {
      case 'english':
        return same5('영어 음원 틀고 ' + a + '분 따라 말하기');
      case 'reading':
        return same5('책 펼쳐 ' + a + '쪽 읽기');
      case 'exercise':
        return same5(a + '분 걷기');
      case 'saving':
        return same5('하루 ' + money + ' 저축하기');
      case 'diet':
        return same5('식후 ' + a + '분 걷기');
      case 'wake':
        return (D.TYPES.wake.actions || []).slice();
      case 'water':
        return same5('물 ' + a + '잔 마시기');
      case 'writing':
        return same5('노트 펼쳐 ' + a + '분 일기 쓰기');
      case 'tidy':
        return same5('보이는 물건 ' + a + '개 제자리에 두기');
      case 'meditation':
        return same5('호흡 세며 ' + a + '분 명상하기');
      default:
        return same5('노트 펼쳐 ' + a + '분 배움 기록하기');
    }
  }
  /* v20261219-40: '어디서'(where) 칸이 따로 있으므로 행동(action) 문구 앞에 붙은 장소 표현을 떼어 냅니다.
     예: '집 근처 2분 걷기' → '2분 걷기', '책상 위 책 펼쳐 1쪽 읽기' → '책 펼쳐 1쪽 읽기'.
     장소가 행동의 핵심인 기상·수면(wake)은 부르는 쪽에서 제외합니다. */
  var LEAD_PLACES = [
    '거실 매트 위', '거실 매트 앞', '거실 식탁에서', '거실 식탁', '거실 소파에서', '거실 소파', '거실에서', '거실',
    '내 방 책상 위', '내 방 책상 앞', '내 방 책상에서', '내 방 책상에 앉아', '내 방에서', '내 방',
    '방 책상 위', '방 책상 앞', '방 책상에서', '방 책상에 앉아', '방에서',
    '집 근처에서', '집 근처', '집 앞', '집 안', '집에서', '집 책상 위', '집 책상 앞', '집 책상에서', '집 책상에 앉아',
    '책상 위', '책상 앞', '책상에서', '책상에 앉아',
    '침실 침대 위', '침실 침대 앞', '침실에서', '침대 옆', '침대 위', '침대에서',
    '매트 위에 앉아', '매트 위', '매트에서',
    '주방 식탁에서', '주방 식탁', '주방에서', '주방', '식탁에서', '식탁 앞', '식탁 위',
    '욕실 체중계 앞', '욕실에서', '화장실에서', '욕실',
    '현관에서', '현관 앞', '현관', '소파에 앉아', '소파에서', '소파',
    '카페에서', '도서관에서', '도서관', '공원에서', '공원', '사무실에서', '회사에서', '창가에서', '베란다에서'
  ];
  function stripLeadPlace(action) {
    var s = String(action || '').replace(/\s+/g, ' ').trim();
    for (var guard = 0; guard < 4; guard++) {
      var hit = '';
      for (var i = 0; i < LEAD_PLACES.length; i++) {
        var p = LEAD_PLACES[i];
        if (s.length > p.length && s.slice(0, p.length) === p && s.charAt(p.length) === ' ' && p.length > hit.length) hit = p;
      }
      if (!hit) break;
      s = s.slice(hit.length).trim();
    }
    return s;
  }
  /* 저축 단계는 '오늘 하루' 금액의 사다리. 1,000원 → 3,000원 → 1만원 → 3만원 → 하루 목표액 */
  function savingAmounts(daily) {
    var top = Math.max(100, Math.round(daily / 100) * 100);
    if (top <= 1000) return [100, 300, 500, 700, top];
    var pool = [3000, 5000, 10000, 20000, 30000].filter(function (v) { return v < top; });
    if (pool.length > 3) pool = [pool[0], pool[Math.floor((pool.length - 1) / 2)], pool[pool.length - 1]];
    var list = [1000].concat(pool);
    list.push(top);
    while (list.length < 5) {
      var best = -1, gap = 0;
      for (var i = 0; i < list.length - 1; i++) {
        if (list[i + 1] - list[i] > gap) { gap = list[i + 1] - list[i]; best = i; }
      }
      if (best < 0) break;
      var raw = (list[best] + list[best + 1]) / 2;
      var mid = raw >= 5000 ? Math.round(raw / 500) * 500 : Math.round(raw / 100) * 100;
      if (mid <= list[best] || mid >= list[best + 1]) break;
      list.splice(best + 1, 0, mid);
    }
    return list.slice(-5);
  }
  /* 처음 설계된 단계는 LV.1만 열어 두고 LV.2~5는 추천값만 담은 잠김 상태입니다. */
  function lockFutureLevels(levels) {
    (levels || []).forEach(function (lv, i) { lv.locked = i > 0; });
    return levels;
  }
  /* 기상 목표에서 아침 기상 시각을 읽습니다. 시각이 없으면 오전 6시로 봅니다. */
  function parseWakeClock(text) {
    var t = String(text || '');
    var m = t.match(/(오전|아침)\s*(\d{1,2})\s*시(?:\s*(\d{1,2})\s*분)?/);
    if (!m) {
      var re = /(\d{1,2})\s*시(?:\s*(\d{1,2})\s*분)?/g, x;
      while ((x = re.exec(t))) {
        var hh = parseInt(x[1], 10);
        if (hh >= 4 && hh <= 10) { m = [x[0], '', x[1], x[2]]; break; }
      }
    }
    var hour = m ? parseInt(m[2], 10) : 6;
    var minute = m && m[3] ? parseInt(m[3], 10) : 0;
    if (!(hour >= 0 && hour <= 23)) hour = 6;
    if (!(minute >= 0 && minute <= 59)) minute = 0;
    return { hour: hour, minute: minute };
  }
  function koreanClock(hour, minute) {
    var h = ((hour % 24) + 24) % 24;
    var ap = (h >= 18 || h < 5) ? '밤' : (h < 12 ? '오전' : '오후');
    var h12 = h % 12;
    if (h12 === 0) h12 = 12;
    return ap + ' ' + h12 + '시' + (minute ? ' ' + minute + '분' : '');
  }
  /* '일찍 일어난다' 단계 (v20261226-50 · v20261227-55 · v20261227-56)
     v20261227-56: 단계를 '지금' 기상 시각 → '목표' 기상 시각까지 10분 간격으로 동적으로 만듭니다.
     예) 지금 6:50 → 목표 6:00 = 6단계 (6시 50분 · 6시 40분 · 6시 30분 · 6시 20분 · 6시 10분 · 6시)
         지금 6:30 → 목표 6:00 = 4단계 (6시 30분 · 6시 20분 · 6시 10분 · 6시)
     기본값(지금 시각을 모를 때)은 목표 + 50분 → 6단계 (6시 50분 → 6시)입니다. */
  function wakeLadder() { return [50, 40, 30, 20, 10, 0]; }
  /* v20261226-51: 기상 시각 표기 헬퍼 — '6시 50분' → '6:50', 취침 목표는 '23:50' 형식입니다. */
  function pad2(n) { n = parseInt(n, 10) || 0; return (n < 10 ? '0' : '') + n; }
  function wakeMinutes(text) {
    var m = String(text || '').match(/(\d{1,2})\s*시(?:\s*(\d{1,2})\s*분)?/);
    if (!m) return -1;
    var hh = parseInt(m[1], 10) % 24, mm = m[2] ? parseInt(m[2], 10) : 0;
    if (!(mm >= 0 && mm < 60)) mm = 0;
    return hh * 60 + mm;
  }
  function clockShort(min) { min = ((min % 1440) + 1440) % 1440; var hh = Math.floor(min / 60); return (hh % 12 || 12) + ':' + pad2(min % 60); }
  function wakeTimeText(text) { var m = wakeMinutes(text); return m < 0 ? '' : clockShort(m); }
  /* 습관의 level번 단계 기상 시각(짧은 표기 '6:50' · 없으면 '')
     v20261226-51: 기상은 행동 문구(action)의 알람 시각을 기준으로 읽습니다.
     (初回 입력에서 '언제' 칸이 모든 단계에 복사돼도 단계별 시간이 흔들리지 않도록) */
  function wakeLevelTime(h, level) {
    if (!h || !Array.isArray(h.levels)) return '';
    var lv = h.levels[(parseInt(level, 10) || h.currentLevel || 1) - 1] || {};
    var m = wakeMinutes(lv.action);
    if (m < 0) m = wakeMinutes(lv.when);
    return m < 0 ? '' : clockShort(m);
  }
  /* 충분한 수면: 현재 기상 단계 시각에서 7시간 역산한 취침 목표 시각('HH:MM') */
  function wakeBedAuto(h) {
    if (!h || !Array.isArray(h.levels)) return '';
    var lv = h.levels[(parseInt(h.currentLevel, 10) || 1) - 1] || {};
    var m = wakeMinutes(lv.action);
    if (m < 0) m = wakeMinutes(lv.when);
    if (m < 0) return '';
    var bed = ((m - 7 * 60) % 1440 + 1440) % 1440;
    return pad2(Math.floor(bed / 60)) + ':' + pad2(bed % 60);
  }
  function wakeBedOf(h) { return (h && /^\d{2}:\d{2}$/.test(String(h.wakeBedtime || '')) ? h.wakeBedtime : wakeBedAuto(h)); }
  /* 팀 키 — 'wake-650' ~ 'wake-600' (6:50 팀 ~ 6:00 팀) */
  function wakeTeamKey(h) {
    var t = wakeLevelTime(h);
    return 'wake-' + (t ? t.replace(':', '') : '650');
  }
  function wakeClockText(hour, minute, after) {
    var total = (hour * 60 + minute + after) % 1440;
    var hh = Math.floor(total / 60), mm = total % 60;
    return { hour: hh, minute: mm, short: (hh % 12 || 12) + '시' + (mm ? ' ' + mm + '분' : '') };
  }
  /* v20261227-56: 동적 기상 단계 · 66일 공식 자동 배분
     - 단계 수 n = (지금 - 목표) / 10분 + 1 (2~11단계, 최대 100분 차이)
     - 66일 = 적응기 6일(1단계 시각) + 당기기 n×5일(5일마다 10분씩) + 정착기 나머지(목표 시각)
       예) 6단계(6:50→6:00) 6 + 30 + 30 = 66 / 4단계(6:30→6:00) 6 + 20 + 40 = 66 / 7단계 6 + 35 + 25 = 66
     - 단계가 아주 많아 적응기+당기기가 66일에 가까우면 정착기 최소 5일을 남기고 당기기를 줄입니다. */
  /* '아침 6시 50분' 형식 텍스트 (목표·지금 시각 저장용) */
  function clockTextOf(min) {
    min = ((min % 1440) + 1440) % 1440;
    var hh = Math.floor(min / 60), mm = min % 60;
    var ap = (hh >= 18 || hh < 5) ? '밤' : (hh < 12 ? '아침' : '오후');
    return ap + ' ' + (hh % 12 || 12) + '시' + (mm ? ' ' + mm + '분' : '');
  }
  function wakePlan(startMin, goalMin) {
    var diff = ((startMin - goalMin) % 1440 + 1440) % 1440;
    var steps = Math.round(diff / WAKE_STEP_MIN);
    if (steps < 1) steps = 1;
    if (steps > WAKE_MAX_STEPS) steps = WAKE_MAX_STEPS;
    var n = steps + 1, times = [];
    for (var i = 0; i < n; i++) times.push(((startMin - i * WAKE_STEP_MIN) % 1440 + 1440) % 1440);
    var adapt = WAKE_ADAPT_DAYS;
    var climb = n * 5;
    var settle = WAKE_TOTAL_DAYS - adapt - climb;
    if (settle < 5) {
      climb = Math.max(5, WAKE_TOTAL_DAYS - adapt - 5);
      settle = WAKE_TOTAL_DAYS - adapt - climb;
    }
    return { start: times[0], goal: times[n - 1], times: times, n: n, steps: steps, diff: steps * WAKE_STEP_MIN, adapt: adapt, climb: climb, settle: settle, total: WAKE_TOTAL_DAYS };
  }
  /* 습관(또는 설계 초안)에서 기상 계획을 읽습니다. wakeStart 가 없으면 1단계 시각 → 없으면 목표 + 50분(6단계). */
  function wakePlanOf(h) {
    if (!h || h.type !== 'wake') return wakePlan(360 + 50, 360);
    var g = parseWakeClock(h.goal || '');
    var goalMin = g.hour * 60 + g.minute;
    var startMin = wakeMinutes(h.wakeStart);
    if (startMin < 0 && Array.isArray(h.levels) && h.levels.length) {
      startMin = wakeMinutes(h.levels[0] && h.levels[0].action);
    }
    if (startMin < 0) startMin = goalMin + 50;
    var d = ((startMin - goalMin) % 1440 + 1440) % 1440;
    if (d < WAKE_STEP_MIN || d > WAKE_MAX_STEPS * WAKE_STEP_MIN) startMin = goalMin + 50;
    return wakePlan(startMin, goalMin);
  }
  function wakeTimesOf(goalText, startText) {
    var g = parseWakeClock(goalText);
    var goalMin = g.hour * 60 + g.minute;
    var sm = wakeMinutes(startText);
    var startMin = sm >= 0 ? sm : goalMin + 50;
    return wakePlan(startMin, goalMin).times;
  }
  /* v20261227-55: 기상 행동은 간결하게 '6시 50분 기상' ~ '6시 기상' (옛 '알람에 거실 나와 물 한 잔 마시고 기상' 문구 교체).
     v20261227-56: 지금 시각(startText)에서 목표까지 10분 간격 단계 수만큼 만듭니다.
     'N시 [M분]' 형식은 wakeMinutes()가 그대로 읽어 단계별 시각 계산이 유지됩니다. */
  function wakeActions(text, startText) {
    return wakeTimesOf(text, startText).map(function (m) {
      return wakeClockText(Math.floor(m / 60), m % 60, 0).short + ' 기상';
    });
  }
  /* 기상 단계 표에 쓰는 짧은 시각 라벨 — '6시 50분' ~ '6시'. (2/3 사다리 표 · 66일 흐름 카드) */
  function wakeTimeLabels(text, startText) {
    return wakeTimesOf(text, startText).map(function (m) {
      return wakeClockText(Math.floor(m / 60), m % 60, 0).short;
    });
  }
  /* 기상 '언제' 예시 — 단계별 알람 시각입니다. */
  function wakeWhens(text, startText) {
    return wakeTimesOf(text, startText).map(function (m) {
      var c = wakeClockText(Math.floor(m / 60), m % 60, 0);
      var ap = (c.hour >= 18 || c.hour < 5) ? '밤' : (c.hour < 12 ? '아침' : '오후');
      return ap + ' ' + c.short + ' 알람이 울리면';
    });
  }
  /* v20261226-50: 기상 6단계 전환 — 예전 5단계 기상 습관(6:50·6:30·6:20·6:10·6:00)을
     새 6단계 사다리(6:50·6:40·6:30·6:20·6:10·6:00)로 옮깁니다. 알람 시각이 같은 단계의
     적어 둔 내용(언제·어디서·행동·보상)은 그대로 옮기고, 새로 생긴 6:40 단계는 템플릿 추천값으로 채웁니다.
     지금 진행 중이던 단계의 알람 시각도 그대로 유지합니다(예: 6:30이 2단계였으면 3단계). */
  function wakeClockKey(s) {
    var m = String(s || '').match(/(\d{1,2})\s*시(?:\s*(\d{1,2})\s*분)?/);
    if (!m) return '';
    return (parseInt(m[1], 10) % 24) + ':' + (m[2] ? parseInt(m[2], 10) : 0);
  }
  function migrateWakeLevels(h, oldLevels) {
    var tpl = designLevels('wake', null, h.goal || h.title || '');
    var oldCur = Math.min(oldLevels.length, Math.max(1, parseInt(h.currentLevel, 10) || 1));
    var newCur = oldCur === 1 ? 1 : oldCur + 1;
    var used = {};
    var out = tpl.map(function (lv, i) {
      var match = -1, k = wakeClockKey(lv.action);
      for (var j = 0; j < oldLevels.length; j++) {
        if (used[j]) continue;
        if (k && wakeClockKey(oldLevels[j] && oldLevels[j].action) === k) { match = j; break; }
      }
      if (match < 0 && i === 0) match = 0;       /* 1단계(6:50)는 그대로 */
      if (match < 0 && i >= 2) match = i - 1;    /* 새 6:40 단계 뒤로 한 칸씩 밀린 예전 단계 */
      var next = {
        level: i + 1, amount: lv.amount, unit: lv.unit, label: lv.label, minutes: lv.minutes,
        action: lv.action, reward: '', when: '', where: '', locked: (i + 1) > newCur
      };
      if (match >= 0) {
        used[match] = true;
        var o = oldLevels[match] || {};
        var oa = String(o.action || '').replace(/\s+/g, ' ').trim();
        if (oa) next.action = oa;
        next.when = String(o.when || '').replace(/\s+/g, ' ').trim();
        next.where = String(o.where || '').replace(/\s+/g, ' ').trim();
        next.reward = String(o.reward || '').replace(/\s+/g, ' ').trim().slice(0, 40);
      }
      return next;
    });
    h.currentLevel = newCur;
    h.levelHistory = (Array.isArray(h.levelHistory) ? h.levelHistory : []).map(function (x) {
      var from = parseInt(x.from, 10) || 0, to = parseInt(x.to, 10) || 0;
      return Object.assign({}, x, { from: from >= 2 ? from + 1 : from, to: to >= 2 ? to + 1 : to });
    });
    return out;
  }
  /* v20261227-56: 기상 계획이 바뀌어 단계 수가 달라졌을 때, 알람 시각이 같은 단계의 적어 둔
     내용(언제·어디서·행동·보상)은 그대로 옮기고 새 단계는 템플릿 추천값으로 채웁니다. */
  function rebuildWakeLevels(h, plan) {
    var tpl = designLevels('wake', null, (h && h.goal) || '', clockTextOf(plan.start));
    var oldLevels = Array.isArray(h && h.levels) ? h.levels : [];
    var used = {};
    return tpl.map(function (lv, i) {
      var match = -1, k = wakeClockKey(lv.action);
      for (var j = 0; j < oldLevels.length; j++) {
        if (used[j]) continue;
        if (k && wakeClockKey(oldLevels[j] && oldLevels[j].action) === k) { match = j; break; }
      }
      var next = Object.assign({}, lv);
      if (match >= 0) {
        used[match] = true;
        var o = oldLevels[match] || {};
        var oa = String(o.action || '').replace(/\s+/g, ' ').trim();
        if (oa) next.action = oa;
        next.when = String(o.when || '').replace(/\s+/g, ' ').trim();
        next.where = String(o.where || '').replace(/\s+/g, ' ').trim();
        next.reward = String(o.reward || '').replace(/\s+/g, ' ').trim().slice(0, 40);
      }
      return next;
    });
  }
  function designLevels(type, target, goalText, startText) {
    var cfg = D.TYPES[type] || D.TYPES.growth;
    var unit = cfg.unit;
    /* v20261227-56: 기상은 '지금 → 목표' 10분 간격 단계 수(2~11단계)만큼 만듭니다. */
    if (type === 'wake') {
      var wActs = wakeActions(goalText, startText);
      var wBase = cfg.base || [2];
      return wActs.map(function (act, i) {
        var v = wBase[Math.min(i, wBase.length - 1)] || 2;
        return { level: i + 1, amount: v, unit: unit, label: v + unit, minutes: v, action: act, reward: '', when: '', where: '' };
      });
    }
    var goalAmt = (target == null ? cfg.base[cfg.base.length - 1] : target);
    var amounts;
    if (type === 'saving') {
      amounts = savingAmounts(goalAmt);
    } else {
      amounts = buildAmounts(cfg.base, goalAmt);
      if (unit === '페이지') {
        /* 목표 쪽수가 기본 베이스(1·3·10·15·20쪽) 상한을 넘어도 1단계는 1쪽(2분 이하) 그대로 두고 마지막 단계만 목표 쪽수로 늘립니다. (v20261218-34) */
        amounts = amounts.map(function (v) { return Math.max(1, Math.round(v)); });
      }
    }
    var mins = cfg.mins || [];
    var wakeActs = type === 'wake' ? wakeActions(goalText) : null;
    return amounts.map(function (v, i) {
      var label = unit === '원' ? v.toLocaleString('ko-KR') + '원' : v + unit;
      var act = wakeActs ? wakeActs[i] : actionFor(type, v, unit)[i];
      var minutes = (typeof mins[i] === 'number') ? mins[i] : (unit === '분' ? v : (unit === '페이지' ? Math.max(2, Math.round(v * 1.5)) : 2));
      /* 언제·어디서는 미리 다른 문장으로 채우지 않고 비워 둔다. 사용자가 LV.1에 적으면
         LV.2~5가 같은 값으로 따라온다. (v20261218-35: 입력칸 placeholder 예시는 없앴다) */
      return { level: i + 1, amount: v, unit: unit, label: label, minutes: minutes, action: act, reward: '', when: '', where: '' };
    });
  }
  function goalTitle(text, type) {
    var ty = type || detectType(text);
    var body = String(text || '').replace(/^매일\s*/, '').replace(/\s+/g, ' ').trim();
    if (ty === 'diet') {
      var kg = parseKg(text);
      if (kg != null) return (Math.round(kg * 10) / 10) + 'kg 감량';
    } else if (ty === 'saving') {
      return '하루 ' + savingDaily(text).toLocaleString('ko-KR') + '원 저축';
    }
    return body || (D.TYPES[ty] || D.TYPES.growth).label;
  }
  function design(goal, wakeStart) {
    var text = String(goal || '').trim();
    var type = detectType(text);
    var cfg = D.TYPES[type];
    var t = targetValue(type, text);
    var title = goalTitle(text, type);
    var goalText = text;
    if (type === 'diet') {
      var kg = parseKg(text);
      if (kg != null) goalText = '건강한 식습관과 움직임으로 ' + (Math.round(kg * 10) / 10) + 'kg 감량하기';
    }
    if (title.length > 18) title = title.slice(0, 18) + '…';
    var levels = lockFutureLevels(designLevels(type, t.value, text, wakeStart));
    /* v20261227-56: 기상 '지금' 시각(1단계)을 wakeStart 에 보관합니다. 없으면 목표 + 50분(6단계). */
    var wPlan = type === 'wake' ? wakePlanOf({ type: 'wake', goal: text, wakeStart: wakeStart, levels: levels }) : null;
    return {
      id: null,
      type: type,
      theme: nextTheme(state.habits || []),
      title: title || cfg.label,
      identity: cfg.identity,
      goal: goalText,
      levels: levels,
      currentLevel: 1,
      signal: cfg.signal,
      environment: cfg.environment,
      envs: (cfg.envs || []).slice(0, 3),
      envChecked: [true, true, true],
      /* 최소 성공 기준은 항상 1단계(LV.1) 행동으로 자동 설정합니다. (v20261218-31) */
      minSuccess: String((levels[0] && levels[0].action) || cfg.minSuccess || '').trim(),
      createdAt: dkey(today()),
      logs: {},
      levelHistory: [],
      signalHistory: [{ date: dkey(today()), signal: cfg.signal }],
      designBy: 'local',
      maintain: false,
      wakePurpose: '',
      wakeBedtime: '',
      wakeWeekend: true,
      wakeStart: wPlan ? clockTextOf(wPlan.start) : ''
    };
  }

  /* Gemini(habit-ai Edge Function)가 돌려준 설계를 앱 형식으로 바꿉니다.
     형식이 어긋나면 null 을 돌려주고, 부르는 쪽이 기기 안 설계로 대체합니다. */
  function designFromAI(goalText, ai) {
    if (!ai || !Array.isArray(ai.levels)) return null;
    var text = String(goalText || ai.goal || '').trim();
    var type = D.TYPES[ai.type] ? ai.type : detectType(text);
    /* v20261226-50: 기상은 6단계 사다리 — 아직 5단계(예전 밤 흐름) 설계를 돌려주는 habit-ai 응답은 받지 않고
       기기 안 6단계 기상 설계로 대체합니다. */
    if (ai.levels.length !== levelCount(type)) return null;
    var cfg = D.TYPES[type];
    var whens = cfg.whens || [], wheres = cfg.wheres || [];
    var levels = ai.levels.map(function (lv, i) {
      var unit = String((lv && lv.unit) || cfg.unit || '분');
      var amount = Math.max(1, parseInt(lv && lv.amount, 10) || (i + 1));
      var minutes = Math.max(1, parseInt(lv && lv.minutes, 10) || (unit === '분' ? amount : 2));
      /* 기상 4·5단계처럼 긴 행동 문구도 잘리지 않도록 40자까지 보관합니다. (v20261218-31)
         v20261219-40: AI가 행동에 장소('집 근처', '책상 위' 등)를 다시 넣어도 where와 겹치지 않게 떼어 냅니다(기상 제외). */
      var action = String(lv && lv.action || '').replace(/\s+/g, ' ').trim();
      if (type !== 'wake') {
        var actionNoPlace = stripLeadPlace(action);
        if (actionNoPlace.length >= 4) action = actionNoPlace;
      }
      action = action.slice(0, 40);
      /* 새 습관 보상은 자동으로 채우지 않고 빈 칸으로 둡니다. 사용자가 '자신을 위한 즉시적인 보상'을 직접 적어요. (v20261218-31) */
      var reward = '';
      /* 호환 필드(time/place/location)도 받아들이고, 비어 있으면 유형 가이드라인으로 채웁니다. */
      var when = String((lv && (lv.when || lv.time)) || '').replace(/\s+/g, ' ').trim().slice(0, 24) || whens[i] || '';
      var where = String((lv && (lv.where || lv.place || lv.location)) || '').replace(/\s+/g, ' ').trim().slice(0, 24) || wheres[i] || '';
      return {
        level: i + 1, amount: amount, unit: unit,
        label: unit === '원' ? amount.toLocaleString('ko-KR') + '원' : amount + unit,
        minutes: minutes, action: action, reward: reward, when: when, where: where
      };
    });
    if (levels.some(function (l) { return !l.action; })) return null;
    /* 단계별 수치(amount)는 1→5단계로 반드시 커져야 합니다.
       habit-ai 서버도 검증하지만, 응답이 어긋났을 때를 대비해 앱에서도 한 번 더 맞춥니다. (v20261218-32) */
    for (var am = 1; am < levels.length; am++) {
      if (levels[am].amount <= levels[am - 1].amount) {
        levels[am].amount = levels[am - 1].amount + 1;
        levels[am].label = levels[am].unit === '원' ? levels[am].amount.toLocaleString('ko-KR') + '원' : levels[am].amount + levels[am].unit;
      }
    }
    /* LV.1~4는 같은 '언제·어디서'로 자동 통일합니다. LV.5는 최종 단계라 AI가 준 값을 살립니다.
       기상·수면 목표는 LV.1(밤·거실 충전기 앞) / LV.2(밤·침실 침대 위) / LV.3~5(아침·거실)로
       시간대와 장소가 달라 AI가 준 다섯 단계의 when·where를 그대로 둡니다. */
    var syncUpTo = type === 'wake' ? 1 : 4;
    for (var li = 1; li < syncUpTo; li++) {
      if (levels[0].when) levels[li].when = levels[0].when;
      if (levels[0].where) levels[li].where = levels[0].where;
    }
    var goalText2 = String(ai.goal || text).trim() || text;
    var title = goalTitle(goalText2, type);
    var identity = cleanIdentity(ai.identity || cfg.identity);
    var signal = String(ai.signal || cfg.signal).trim();
    var environment = String(ai.environment || cfg.environment).trim();
    /* 최소 성공 기준은 AI가 따로 준 값이 있어도 항상 1단계(LV.1) 행동으로 자동 설정합니다. (v20261218-31) */
    var minSuccess = String((levels[0] && levels[0].action) || ai.minSuccess || cfg.minSuccess || '').trim();
    var prep = (Array.isArray(ai.prep) ? ai.prep : [])
      .map(function (x) { return String(x || '').replace(/\s+/g, ' ').trim().slice(0, 40); })
      .filter(function (x) { return x.length >= 2; })
      .slice(0, 4);
    /* 환경 세팅 예시 3개: AI가 주면 쓰고, 비거나 모자라면 유형별 예시로 채웁니다. */
    var envTpl = cfg.envs || [];
    var aiEnvs = (Array.isArray(ai.envs) ? ai.envs : [])
      .map(function (x) { return String(x || '').replace(/\s+/g, ' ').trim().slice(0, 60); })
      .filter(function (x) { return x.length >= 2; })
      .slice(0, 3);
    var envs = [];
    for (var ei = 0; ei < 3; ei++) envs.push(aiEnvs[ei] || envTpl[ei] || '');
    return {
      id: null,
      type: type,
      theme: nextTheme(state.habits || []),
      title: title || cfg.label,
      identity: identity,
      goal: goalText2,
      levels: lockFutureLevels(levels),
      currentLevel: 1,
      signal: signal,
      environment: environment,
      envs: envs,
      envChecked: [true, true, true],
      minSuccess: minSuccess,
      prep: prep.length >= 3 ? prep : null,
      createdAt: dkey(today()),
      logs: {},
      levelHistory: [],
      signalHistory: [{ date: dkey(today()), signal: signal }],
      designBy: 'ai',
      maintain: false,
      wakePurpose: '',
      wakeBedtime: '',
      wakeWeekend: true
    };
  }

  /* ---------------- habits ---------------- */
  function habits() { return state.habits; }
  function habit(id) {
    for (var i = 0; i < state.habits.length; i++) if (state.habits[i].id === id) return state.habits[i];
    return null;
  }
  function active() {
    var h = habit(state.activeId);
    if (!h && state.habits.length) { h = state.habits[0]; state.activeId = h.id; }
    return h || null;
  }
  function setActive(id) { if (habit(id)) { state.activeId = id; save(); } }
  function addHabit(draft) {
    var h = normalize(JSON.parse(JSON.stringify(draft)));
    h.id = 'h' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5);
    if (!h.theme) h.theme = nextTheme(state.habits);
    h.createdAt = dkey(today());
    h.signalHistory = [{ date: h.createdAt, signal: h.signal }];
    state.habits.push(h);
    ensureThemes(state.habits);
    state.activeId = h.id;
    save();
    return h;
  }
  function updateHabit(id, patch) {
    var h = habit(id);
    if (!h) return null;
    if (patch.signal && patch.signal !== h.signal) {
      h.signalHistory = h.signalHistory || [];
      h.signalHistory.push({ date: dkey(today()), signal: patch.signal });
    }
    Object.keys(patch).forEach(function (k) { h[k] = patch[k]; });
    if (patch.signal) h.signal = patch.signal;
    /* 최소 성공 기준은 언제나 1단계(LV.1) 행동과 같게 자동 동기화합니다. (v20261218-31) */
    if (Array.isArray(h.levels) && h.levels[0] && String(h.levels[0].action || '').trim()) {
      h.minSuccess = String(h.levels[0].action).trim();
    }
    save();
    return h;
  }
  function removeHabit(id) {
    state.habits = state.habits.filter(function (h) { return h.id !== id; });
    if (state.activeId === id) state.activeId = state.habits[0] ? state.habits[0].id : null;
    save();
  }
  /* 한 습관을 마치고 새 습관을 시작할 때: 현재 습관 기록을 보관함에 넣고 비웁니다. */
  function archiveHabit(id) {
    var h = habit(id);
    if (!h) return null;
    state.archive = Array.isArray(state.archive) ? state.archive : [];
    var snap = JSON.parse(JSON.stringify(h));
    state.archive.push({ habit: snap, archivedAt: dkey(today()) });
    state.habits = state.habits.filter(function (x) { return x.id !== id; });
    state.activeId = state.habits[0] ? state.habits[0].id : null;
    save();
    return snap;
  }
  function archivedHabits() { return state.archive || []; }

  /* ---------------- logs ---------------- */
  function logOf(id, dateKey) {
    var h = habit(id);
    if (!h) return null;
    return h.logs[dateKey] || null;
  }
  function isSuccess(l) { return !!l && (l.status === 'done' || (l.status === 'partial' && l.met === true)); }
  function setLog(id, dateKey, data) {
    var h = habit(id);
    if (!h) return null;
    var prev = h.logs[dateKey] || {};
    var next = Object.assign({}, prev, data, { at: Date.now() });
    /* 보너스 도전은 v20261218-21에서 없앴습니다. 예전 기록에 남은 bonus 표시는
       상태를 다시 기록할 때 함께 지웁니다. */
    if (data && data.status) {
      delete next.bonus;
      /* 상태를 다시 기록하면 이전 상태의 미실천 이유가 따라오지 않게 비웁니다(v20261218-28).
         미실천(missed)은 이번에 새로 넘긴 이유만 남기고, 완료·부분·휴식은 이유를 지웁니다. */
      if (data.status === 'missed') {
        next.reason = data.reason || '';
        next.reasonKey = data.reasonKey || '';
      } else {
        next.reason = '';
        next.reasonKey = '';
      }
      /* 이전 체감 난이도도 비웁니다. 같은 호출에서 새로 고른 경우에만 남깁니다.
         난이도만 고르는 pickDifficulty(status 없음)는 그대로 유지됩니다. */
      if (data.difficulty === undefined) next.difficulty = '';
    }
    h.logs[dateKey] = next;
    if (!h.logs[dateKey].level) h.logs[dateKey].level = h.currentLevel;
    /* v20270101-86: 쉬는 날로 표시해 둔 날에 기상 인증 등 성공 기록을 남기면 쉬기를 풀고 성공으로 바꿉니다. */
    if (isSuccess(h.logs[dateKey]) && state.restDays && state.restDays[dateKey]) delete state.restDays[dateKey];
    save();
    return h.logs[dateKey];
  }

  /* ---------------- XP · 콤보 (오늘 카드) ----------------
     새로 저장하는 값은 없습니다. 기록(logs)에서 그때그때 계산하므로
     기존 localStorage 데이터와 100% 호환됩니다. */
  var XP_GAIN = { done: 20, partialMet: 12, partial: 6, rest: 4 };
  var XP_STEP = 100;
  function xpForLog(l) {
    if (!l) return 0;
    if (l.status === 'done') return XP_GAIN.done;
    if (l.status === 'partial') return l.met ? XP_GAIN.partialMet : XP_GAIN.partial;
    if (l.status === 'rest') return XP_GAIN.rest;
    return 0;
  }
  function xpOf(h) {
    if (!h) return 0;
    var logs = h.logs || {}, total = 0;
    Object.keys(logs).forEach(function (k) { total += xpForLog(logs[k]); });
    return total;
  }
  function xpLevel(xp) {
    xp = Math.max(0, parseInt(xp, 10) || 0);
    return { xp: xp, level: 1 + Math.floor(xp / XP_STEP), into: xp % XP_STEP, need: XP_STEP };
  }
  /* 오늘(또는 어제)부터 거꾸로 이어진 성공일 수 */
  function comboOf(h, ref) {
    if (!h) return 0;
    ref = ref || today();
    var logs = h.logs || {};
    var d = new Date(ref.getFullYear(), ref.getMonth(), ref.getDate());
    /* v20270101-86: 쉬는 날(restDays · 휴식 기록)은 건너뜁니다 — 오늘 성공도 쉬는 날도 아니면 어제부터 셉니다. */
    if (!isSuccess(logs[dkey(d)]) && !isRestAt(h, dkey(d))) d = addDays(d, -1);
    var n = 0, guard = 0;
    while (guard++ < 400) {
      var k = dkey(d);
      if (isSuccess(logs[k])) n++;
      else if (!isRestAt(h, k)) break;
      d = addDays(d, -1);
    }
    return n;
  }
  /* 모든 습관의 오늘 현황 */
  function todayQuests(ref) {
    var k = dkey(ref || today());
    var total = state.habits.length, cleared = 0, rest = 0;
    state.habits.forEach(function (h) {
      var l = (h.logs || {})[k];
      if (isSuccess(l)) cleared++;
      else if (l && l.status === 'rest') rest++;
    });
    return { total: total, cleared: cleared, rest: rest, remaining: Math.max(0, total - cleared) };
  }

  /* ---------------- metrics ---------------- */
  function windowKeys(h, days, ref) {
    ref = ref || today();
    var out = [];
    for (var i = days - 1; i >= 0; i--) out.push(dkey(addDays(ref, -i)));
    return out;
  }
  function elapsedDays(h, ref) {
    ref = ref || today();
    var start = parseKey(h.createdAt || dkey(ref));
    /* 날짜가 비어 있거나 망가진 옛 저장값이면 NaN 대신 오늘부터 1일째로 계산합니다. */
    if (!isFinite(start.getTime())) start = new Date(ref.getFullYear(), ref.getMonth(), ref.getDate());
    var diff = daysBetween(start, ref);
    if (!isFinite(diff)) return 1;
    return Math.max(1, diff + 1);
  }
  function metrics(h, ref) {
    ref = ref || today();
    var logs = h.logs || {};
    var keys = Object.keys(logs).sort();
    var m = {
      successDays: 0, doneDays: 0, minDays: 0, missedDays: 0, restDays: 0,
      totalMinutes: 0, totalAttempts: keys.length,
      reasons: {}, difficulties: { easy: 0, ok: 0, hard: 0 },
      restarts: 0, level: h.currentLevel,
      weekRate: 0, monthRate: 0, weekSuccess: 0, monthSuccess: 0,
      elapsed: elapsedDays(h, ref),
      last7: windowKeys(h, 7, ref)
    };
    var prevMissed = false;
    keys.forEach(function (k) {
      var l = logs[k] || {};
      if (isSuccess(l)) {
        m.successDays++;
        if (l.status === 'done') m.doneDays++; else m.minDays++;
        m.totalMinutes += (parseInt(l.minutes, 10) || 0);
        if (prevMissed) m.restarts++;
      } else if (l.status === 'missed') {
        m.missedDays++;
        if (l.reason) m.reasons[l.reason] = (m.reasons[l.reason] || 0) + 1;
      } else if (l.status === 'rest') {
        /* v20270101-86: 휴식일 수는 아래에서 restDays 와 합쳐 셉니다. */
      }
      if (l.difficulty && m.difficulties[l.difficulty] != null) m.difficulties[l.difficulty]++;
      prevMissed = l.status === 'missed';
    });
    /* v20270101-86: 쉬는 날(휴식 기록 + 날짜별 restDays)은 실패가 아니라 건너뛴 날 — 실행률 분모에서도 뺍니다. */
    var createdKey = String(h.createdAt || '').slice(0, 10);
    var todayKeyR = dkey(ref);
    var restSet = {};
    /* v20270101-87: 성공 기록이 있는 날은 휴식으로 세지 않습니다(공휴일에 기상 인증한 날 등). */
    function markRest(k) {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(k)) return;
      if (createdKey && k < createdKey) return;
      if (k > todayKeyR) return;
      if (isSuccess(logs[k])) return;
      restSet[k] = true;
    }
    keys.forEach(function (k) { if (logs[k] && isRestLog(logs[k])) markRest(k); });
    Object.keys(state.restDays || {}).forEach(function (k) { if (state.restDays[k]) markRest(k); });
    if (state.skipHolidays !== false && D.HOLIDAYS) Object.keys(D.HOLIDAYS).forEach(function (k) { markRest(k); });
    /* v20270101-87: 알람 요일(alarmDays)에 없는 요일도 쉬는 날 — 실행률 분모·휴식일 수에서 건너뜁니다. */
    if (Array.isArray(state.alarmDays) && state.alarmDays.length < 7) {
      var restStart = parseKey(createdKey || todayKeyR);
      var restEnd = parseKey(todayKeyR);
      var restGuard = 0;
      for (var rd = restStart; rd.getTime() <= restEnd.getTime() && restGuard++ < 800; rd.setDate(rd.getDate() + 1)) {
        if (state.alarmDays.indexOf(rd.getDay()) < 0) markRest(dkey(rd));
      }
    }
    m.restDays = Object.keys(restSet).length;
    var restInLast7 = m.last7.filter(function (k) { return restSet[k]; }).length;
    var denom = Math.max(0, Math.min(7, m.elapsed) - restInLast7);
    m.weekSuccess = m.last7.filter(function (k) { return isSuccess(logs[k]); }).length;
    m.weekRate = denom > 0 ? Math.round((m.weekSuccess / denom) * 100) : 0;
    var last30 = windowKeys(h, 30, ref);
    var restInLast30 = last30.filter(function (k) { return restSet[k]; }).length;
    var denom30 = Math.max(0, Math.min(30, m.elapsed) - restInLast30);
    m.monthSuccess = last30.filter(function (k) { return isSuccess(logs[k]); }).length;
    m.monthRate = denom30 > 0 ? Math.round((m.monthSuccess / denom30) * 100) : 0;
    m.topReason = Object.keys(m.reasons).sort(function (a, b) { return m.reasons[b] - m.reasons[a]; })[0] || null;
    return m;
  }
  /* ---------------- 성장 코스 (v20261222-44 '66일간 아침나무 키우기' · 6 + 30 + 30 = 66) ----------------
     모토: 66일간 아침나무 키우기 — 씨에서 나무까지 6일 · 꽃나무 30일 · 아침나무 30일.
     0일 씨앗 → 1일 새싹 → 2~3일 어린나무 → 4~6일 큰 나무(6일째 나무 완성)
     → 7~36일(30일) 꽃나무: 매일 꽃 1송이씩 피어 36일째 꽃 30송이 · 꽃나무 완성(flowerCount = d - 6)
     → 37~66일(30일) 아침나무: 핀 꽃이 매일 1송이씩 열매로 바뀌어 66일째 열매 30알 · 아침나무 완성
        (fruitCount = d - 36, 1→30알). 이후 66일 완성 상태(꽃 0 · 열매 30)를 유지합니다. */
  var FLOWER_FROM = 7, FLOWER_MAX = 30, FRUIT_FROM = 37, FRUIT_MAX = 30, COMPLETE_DAY = 66;
  function clamp(n, lo, hi) { n = parseInt(n, 10) || 0; return Math.max(lo, Math.min(hi, n)); }
  function stageIndex(successDays) {
    var d = Math.max(0, parseInt(successDays, 10) || 0);
    if (d <= 0) return 0;            /* 씨앗 */
    if (d === 1) return 1;           /* 새싹 */
    if (d <= 3) return 2;            /* 어린나무 (2~3일) */
    if (d <= 6) return 3;            /* 큰 나무 (4~6일 · 6일째 나무 완성) */
    if (d <= 36) return 4;           /* 꽃나무 (7~36일 · 꽃나무 완성) */
    return 5;                        /* 아침나무 (37~66일 · 아침나무 완성) */
  }
  function flowerCount(successDays) {
    var d = Math.max(0, parseInt(successDays, 10) || 0);
    if (d < FLOWER_FROM) return 0;
    if (d <= 36) return d - 6;        /* 7일 1송이 … 36일 30송이 */
    if (d <= 66) return 66 - d;       /* 37일 29송이 … 66일 0송이 (매일 1송이씩 열매로) */
    return 0;
  }
  function fruitCount(successDays) {
    var d = Math.max(0, parseInt(successDays, 10) || 0);
    return clamp(d - 36, 0, FRUIT_MAX); /* 37일 1알 … 66일 30알 만개, 이후 30알 유지 */
  }
  function nextMilestone(successDays) {
    var d = Math.max(0, parseInt(successDays, 10) || 0);
    if (d <= 0) return '내일은 새싹!';
    if (d === 1) return '내일은 어린나무!';
    if (d === 2) return '내일은 어린나무가 더 자라요!';
    if (d === 3) return '내일은 큰 나무!';
    if (d === 4 || d === 5) return '내일은 큰 나무가 더 자라요!';
    if (d === 6) return '내일은 꽃 1송이째!';
    if (d < 36) return '내일은 꽃 ' + (d - 5) + '송이째!';
    if (d === 36) return '꽃나무 완성!';
    if (d < COMPLETE_DAY) return '내일은 열매 ' + (d - 35) + '알째!';
    return '아침나무 완성!';
  }
  function growthOf(successDays) {
    var d = Math.max(0, parseInt(successDays, 10) || 0);
    var idx = stageIndex(d);
    return {
      successDays: d, stage: idx, stageName: D.STAGE_NAMES[idx],
      flowerCount: flowerCount(d), fruitCount: fruitCount(d),
      nextMilestone: nextMilestone(d), complete: d >= COMPLETE_DAY
    };
  }
  function stage(h, ref) {
    var m = metrics(h, ref);
    var idx = stageIndex(m.successDays);
    return { index: idx, name: D.STAGE_NAMES[idx], successDays: m.successDays };
  }

  /* ---------------- difficulty suggestion ---------------- */
  function dismissKey(h, s) { return h.id + ':' + s.kind + ':' + s.from + ':' + dkey(today()); }
  /* 현재 단계를 시작한 날(마지막 단계 변경일, 없으면 습관 생성일) 이후 성공한 날 수.
     제안 카드의 '[현재 단계 행동]을 N일 동안 실천했어요.'에 쓰입니다. */
  function successDaysAtLevel(h) {
    if (!h) return 0;
    var logs = h.logs || {};
    var since = String(h.createdAt || dkey(today())).slice(0, 10);
    if (h.levelHistory && h.levelHistory.length) {
      var last = h.levelHistory[h.levelHistory.length - 1];
      if (last && last.date) since = String(last.date).slice(0, 10);
    }
    var n = 0;
    Object.keys(logs).forEach(function (k) { if (k >= since && isSuccess(logs[k])) n++; });
    return n;
  }
  /* 받침 여부에 따라 '을/를' 조사를 고릅니다. (영어 음원 틀고 5분 따라 말하기 + 를) */
  function koreanParticle(word, withBatchim, withoutBatchim) {
    var s = String(word || '').trim();
    if (!s) return withoutBatchim;
    var code = s.charCodeAt(s.length - 1);
    if (code < 0xAC00 || code > 0xD7A3) return withoutBatchim;
    return ((code - 0xAC00) % 28) ? withBatchim : withoutBatchim;
  }
  /* 상향 제안에서 '현재 단계 더 유지하기'를 고른 습관·단계는 다시 띄우지 않습니다.
     사용자가 원할 때 메인 화면의 '단계 조정'에서 언제든 직접 넘어갈 수 있습니다. (v20261218-35) */
  /* ---------------- 기상 5일 연속 제안 (v20261226-51) ----------------
     기상(wake) 습관은 현재 단계에서 '5일 연속 성공'하면 10분 빠른 다음 시간대로 당기자고 제안합니다.
     - 연속 일수는 마지막 단계 변경일 다음 날부터 오늘(오늘 아직 기록 전이면 어제)까지 거꾸로 세는 성공일 수입니다.
     - '조금 더 유지'를 고르면 같은 단계에서 성공일수 5일이 더 쌓일 때까지 다시 띄우지 않습니다(h.wakeKept).
     - 최종 단계(6:00)에 도달하면 5일 연속 성공 시 유지 모드를 제안합니다. */
  var WAKE_STREAK_DAYS = 5;
  function wakeStreakAtLevel(h) {
    if (!h) return 0;
    var logs = h.logs || {};
    var changed = !!(h.levelHistory && h.levelHistory.length);
    var sinceKey = changed ? String(h.levelHistory[h.levelHistory.length - 1].date || '').slice(0, 10) : String(h.createdAt || dkey(today())).slice(0, 10);
    var d = new Date(today().getFullYear(), today().getMonth(), today().getDate());
    /* v20270101-86: 쉬는 날은 연속 성공 일수에서 건너뜁니다 — 쉬는 날 다음에도 5일 연속 성공을 이어서 셉니다. */
    if (!isSuccess(logs[dkey(d)]) && !isRestAt(h, dkey(d))) d = addDays(d, -1);
    var n = 0, guard = 0;
    while (guard++ < 400) {
      var k = dkey(d);
      if (changed ? k <= sinceKey : k < sinceKey) break;
      if (isSuccess(logs[k])) n++;
      else if (!isRestAt(h, k)) break;
      d = addDays(d, -1);
    }
    return n;
  }
  function wakeSuggestion(h) {
    if (!h) return null;
    var lastLevel = (h.levels && h.levels.length) || 6;
    var streak = wakeStreakAtLevel(h);
    if (streak < WAKE_STREAK_DAYS) return null;
    var s = null;
    if (h.currentLevel < lastLevel) {
      var kept = h.wakeKept;
      if (kept && kept.level === h.currentLevel && (metrics(h).successDays || 0) < (kept.successDays || 0) + WAKE_STREAK_DAYS) return null;
      var fromLv = h.levels[h.currentLevel - 1] || {}, toLv = h.levels[h.currentLevel] || {};
      var fromT = wakeTimeText(fromLv.action) || wakeTimeText(fromLv.when);
      var toT = wakeTimeText(toLv.action) || wakeTimeText(toLv.when);
      s = {
        kind: 'up', from: h.currentLevel, to: h.currentLevel + 1, days: streak, wake: true,
        title: '⏰ 5일 연속 성공!',
        line1: (fromT ? fromT + ' 알람에 ' : '') + streak + '일 연속 성공했어요.',
        line2: (toT ? toT + ' 알람으로 10분 당겨 볼까요?' : '다음 시간대로 당겨 볼까요?'),
        text: (fromT ? fromT + ' 알람에 ' : '') + streak + '일 연속 성공했어요. ' + (toT ? toT + ' 알람으로 10분 당겨 볼까요?' : '다음 시간대로 당겨 볼까요?'),
        okLabel: '다음 시간대로 당기기', keepLabel: '조금 더 유지',
        foot: '성장하는 속도는 내가 결정해요.'
      };
    } else if (!h.maintain) {
      var lvLast = h.levels[lastLevel - 1] || {};
      var tLast = wakeTimeText(lvLast.action) || wakeTimeText(lvLast.when);
      s = {
        kind: 'maintain', from: lastLevel, to: lastLevel, wake: true,
        text: (tLast ? tLast + ' 기상을 ' : '') + streak + '일 연속 해냈어요. 이제 이 시간을 지키는 「유지 모드」로 이어갈까요?'
      };
    }
    if (!s) return null;
    s.key = dismissKey(h, s);
    if (state.dismissed[s.key]) return null;
    return s;
  }
  function keepKey(h, s) { return h.id + ':up:' + s.from + ':kept'; }
  function suggestion(h) {
    if (!h) return null;
    if (h.type === 'wake') return wakeSuggestion(h);
    var logs = h.logs || {};
    var m = metrics(h);
    if (m.elapsed < 3) return null;
    if (h.levelHistory && h.levelHistory.length) {
      var last = h.levelHistory[h.levelHistory.length - 1];
      if (last && last.date && daysBetween(parseKey(last.date), today()) < 3) return null;
    }
    /* 체감 난이도 선택 없이(v20261218-29) 최근 3~5일의 성공 일수(완료 + 최소 달성)만으로 제안합니다.
       · 3일 눈: 3일 모두 성공 · 4일 눈: 3일 이상 · 5일 눈: 4일 이상이면
         다음 단계로 올려볼지(또는 LV.5면 유지 모드) 제안합니다.
       · 3일 눈 이상에서 성공이 40% 이하(3·4일 눈 1일 이하, 5일 눈 2일 이하)면
         한 단계 낮춰 리듬을 되찾도록 제안합니다. */
    var win = Math.min(5, m.elapsed);
    var winKeys = windowKeys(h, win, today());
    /* v20270101-86: 쉬는 날은 최근 성공률 창에서 건너뜁니다(실패로 세지 않음). */
    var restInWin = winKeys.filter(function (k) { return isRestAt(h, k); }).length;
    var effWin = Math.max(1, win - restInWin);
    var succ = winKeys.filter(function (k) { return isSuccess(logs[k]); }).length;
    var steady = succ >= Math.max(3, effWin - 1);
    var shaky = effWin >= 3 && succ <= Math.floor(effWin * 0.4);
    var s = null;
    var lastLevel = h.levels.length || 5;
    if (h.currentLevel === lastLevel && !h.maintain && steady) {
      var lvLast = h.levels[lastLevel - 1];
      s = {
        kind: 'maintain', from: lastLevel, to: lastLevel,
        text: '최종 목표 단계(' + lvLast.label + ')에 도달했어요. 최근 ' + win + '일 중 ' + succ + '일을 해냈어요. 더 늘리지 않고 이 크기를 지키는 「유지 모드」로 이어갈까요?'
      };
    } else if (h.currentLevel < lastLevel && steady) {
      var fromLv = h.levels[h.currentLevel - 1], toLv = h.levels[h.currentLevel] || {};
      var curAct = String(fromLv.action || '').trim() || (fromLv.label || '현재 단계');
      var nextAct = String(toLv.action || '').trim();
      var days = successDaysAtLevel(h);
      if (!(days > 0)) days = succ;
      var line1 = curAct + koreanParticle(curAct, '을', '를') + ' ' + days + '일 동안 실천했어요.';
      var line2 = nextAct ? ('이제 ' + nextAct + '에 도전해 볼까요?') : '이제 다음 단계에 도전해 볼까요?';
      s = {
        kind: 'up', from: h.currentLevel, to: h.currentLevel + 1, days: days,
        curAction: curAct, nextAction: nextAct,
        title: '🌱 새로운 잎이 자랐어요!', line1: line1, line2: line2, text: line1 + ' ' + line2,
        okLabel: '다음 단계 도전하기', keepLabel: '현재 단계 더 유지하기',
        foot: '성장하는 속도는 내가 결정해요.'
      };
    } else if (h.currentLevel > 1 && shaky) {
      var fromLv2 = h.levels[h.currentLevel - 1], toLv2 = h.levels[h.currentLevel - 2];
      s = {
        kind: 'down', from: h.currentLevel, to: h.currentLevel - 1,
        text: '최근 ' + win + '일 중 ' + succ + '일만 해냈어요. ' + fromLv2.label + '에서 ' + toLv2.label + '으로 줄여 리듬을 되찾아 볼까요?'
      };
    }
    if (!s) return null;
    if (s.kind === 'up' && state.dismissed[keepKey(h, s)]) return null;
    if (state.dismissed[dismissKey(h, s)]) return null;
    s.key = dismissKey(h, s);
    return s;
  }
  function dismissSuggestion(h, s) {
    if (!h || !s) return;
    /* 기상 '조금 더 유지'는 같은 단계에서 성공일수 5일이 더 쌓일 때까지 다시 띄우지 않습니다. */
    if (s.kind === 'up' && s.wake) {
      h.wakeKept = { level: s.from, successDays: metrics(h).successDays || 0 };
      save();
      return;
    }
    /* '현재 단계 더 유지하기'는 그 단계에서 다시 제안하지 않도록 영구히 기억합니다. (v20261218-35) */
    if (s.kind === 'up') state.dismissed[keepKey(h, s)] = true;
    else state.dismissed[s.key || dismissKey(h, s)] = true;
    save();
  }
  function applyLevel(h, to, kind) {
    if (!h) return null;
    var from = h.currentLevel;
    to = Math.min((h.levels && h.levels.length) || 5, Math.max(1, to));
    h.currentLevel = to;
    if (h.levels && h.levels[to - 1]) h.levels[to - 1].locked = false;
    if (kind === 'maintain') h.maintain = true;
    h.levelHistory.push({ date: dkey(today()), from: from, to: to, by: kind === 'ai' ? 'ai' : 'user' });
    save();
    return h;
  }

  /* ---------------- calendar ---------------- */
  function calendar(h, year, month) {
    var first = new Date(year, month, 1);
    var startDow = first.getDay();
    var daysInMonth = new Date(year, month + 1, 0).getDate();
    var cells = [];
    for (var i = 0; i < startDow; i++) cells.push({ out: true, key: null, day: null });
    for (var d = 1; d <= daysInMonth; d++) {
      var key = dkey(new Date(year, month, d));
      var l = h.logs[key];
      var status = 'none';
      if (key > dkey(new Date())) {
        status = 'future';
      } else if (l) {
        if (l.status === 'done') status = 'done';
        else if (l.status === 'partial' && l.met) status = 'partial';
        else if (l.status === 'partial') status = 'none';
        else if (l.status === 'rest') status = 'rest';
        /* v20261228-66: 시간 외 기상 기록(offtime)은 실패가 아니라 기록 없음으로 표시 */
        else if (l.status === 'offtime') status = 'none';
        else status = 'missed';
      } else if (isRestDay(key)) {
        /* v20270101-86: 날짜별 쉬는 날(restDays)은 기록이 없어도 휴식으로 표시 */
        status = 'rest';
      }
      cells.push({ out: false, key: key, day: d, status: status, log: l || null });
    }
    while (cells.length % 7 !== 0) cells.push({ out: true, key: null, day: null });
    return cells;
  }

  /* ---------------- evening prep ---------------- */
  function planKey(h, dateKey) { return h.id + '|' + dateKey; }
  function prepPlan(h, dateKey) {
    var key = planKey(h, dateKey);
    var plan = state.evening.plans[key];
    if (!plan) plan = { checked: {}, extra: [] };
    plan.checked = plan.checked || {};
    plan.extra = plan.extra || [];
    return plan;
  }
  function prepItems(h, dateKey) {
    var cfg = D.TYPES[h.type] || D.TYPES.growth;
    var base = (Array.isArray(h.prep) && h.prep.length) ? h.prep : (cfg.prep || []);
    var auto = base.map(function (text, i) { return { id: 'a' + i, text: text, auto: true }; });
    var plan = prepPlan(h, dateKey);
    var extra = plan.extra.map(function (it) { return { id: it.id, text: it.text, auto: false }; });
    return { items: auto.concat(extra), plan: plan, dateKey: dateKey };
  }
  function togglePrep(h, dateKey, itemId) {
    var key = planKey(h, dateKey);
    if (!state.evening.plans[key]) state.evening.plans[key] = { checked: {}, extra: [] };
    var plan = state.evening.plans[key];
    plan.checked = plan.checked || {};
    if (plan.checked[itemId]) delete plan.checked[itemId]; else plan.checked[itemId] = true;
    save();
  }
  function addPrepItem(h, dateKey, text) {
    var t = String(text || '').trim();
    if (!t) return;
    var key = planKey(h, dateKey);
    if (!state.evening.plans[key]) state.evening.plans[key] = { checked: {}, extra: [] };
    state.evening.plans[key].extra.push({ id: 'x' + Date.now().toString(36), text: t.slice(0, 60) });
    save();
  }
  function setEvening(patch) {
    Object.keys(patch).forEach(function (k) { state.evening[k] = patch[k]; });
    save();
  }

  /* ---------------- coach report ---------------- */
  var DOW = ['일', '월', '화', '수', '목', '금', '토'];
  function coach(h, ref) {
    ref = ref || today();
    var logs = h.logs || {};
    var m = metrics(h, ref);
    var window28 = windowKeys(h, 28, ref);
    var weekdays = DOW.map(function (name, idx) {
      return { name: name, idx: idx, seen: 0, ok: 0, rate: 0 };
    });
    window28.forEach(function (k) {
      var d = parseKey(k);
      var wd = weekdays[d.getDay()];
      if (d < parseKey(h.createdAt)) return;
      if (d > ref) return;
      wd.seen++;
      if (isSuccess(logs[k])) wd.ok++;
    });
    weekdays.forEach(function (wd) { wd.rate = wd.seen ? Math.round((wd.ok / wd.seen) * 100) : 0; });

    var recent = windowKeys(h, 7, ref);
    var weekBars = recent.map(function (k) {
      var d = parseKey(k);
      var l = logs[k];
      return { label: DOW[d.getDay()], key: k, rate: isSuccess(l) ? 100 : (l && l.status === 'rest' ? 35 : (l && l.status === 'missed' ? 12 : 0)), success: isSuccess(l) };
    });

    var insights = [];
    var seenW = weekdays.filter(function (w) { return w.seen >= 2 && w.idx !== 0; });
    if (seenW.length >= 2) {
      var best = seenW.slice().sort(function (a, b) { return b.rate - a.rate; })[0];
      var worst = seenW.slice().sort(function (a, b) { return a.rate - b.rate; })[0];
      if (best.rate - worst.rate >= 25) {
        insights.push('<b>' + worst.name + '요일</b> 실행률이 ' + worst.rate + '%로 가장 낮아요. ' + worst.name + '요일만 한 단계 낮은 크기로 정해 두면 주간 리듬이 무너지지 않아요.');
      } else if (best.rate >= 60) {
        insights.push('<b>' + best.name + '요일</b>에 가장 잘 이어지고 있어요(' + best.rate + '%). 그 요일의 시간대와 장소를 다른 요일에 그대로 옮겨 보세요.');
      }
    }
    var diffTotal = m.difficulties.easy + m.difficulties.ok + m.difficulties.hard;
    if (diffTotal > 0) {
      var hardShare = m.difficulties.hard / diffTotal;
      if (hardShare >= 0.34 && h.currentLevel > 1) {
        insights.push("체감 난이도에서 <b>'조금 어려웠어요'</b>가 " + Math.round(hardShare * 100) + '%였어요. 지금 크기는 3일 중 1일이 버거운 상태예요. 한 단계 낮추는 편이 오래갑니다.');
      } else if (m.difficulties.easy / diffTotal >= 0.5 && h.currentLevel < (h.levels.length || 5)) {
        insights.push("절반 이상을 <b>'아주 쉬웠어요'</b>로 답했어요. 지금은 다음 단계로 올릴 준비가 된 구간이에요.");
      }
    }
    if (m.topReason) {
      var reasonCfg = D.REASONS.filter(function (r) { return r.key === m.topReason; })[0];
      if (reasonCfg) {
        insights.push('가장 자주 막힌 이유는 <b>' + reasonCfg.label + '</b>예요. ' + reasonCfg.solution);
      }
    }
    if (m.restarts >= 2) {
      insights.push('미실천 뒤에 다시 시작한 횟수가 <b>' + m.restarts + '번</b>이에요. 끊기지 않는 것보다 다시 시작하는 힘이 더 오래갑니다. 이번 주는 미실천 다음 날을 「최소 기준만」으로 정해 보세요.');
    }
    if (m.restDays >= 2) {
      insights.push('휴식 기록이 <b>' + m.restDays + '일</b> 있어요. 계획된 휴식은 리듬을 끊지 않아요. 다만 휴식이 사흘을 넘기면 최소 기준 한 줄로 다시 신호를 만들어 주세요.');
    }
    var sig = signalStats(h);
    if (sig.length >= 2) {
      var bestSig = sig.slice().sort(function (a, b) { return b.rate - a.rate; })[0];
      insights.push('시작 신호별 실행률을 보면 <b>' + escapePlain(bestSig.signal) + '</b>일 때 ' + bestSig.rate + '%로 가장 잘 이어졌어요. 그 신호로 돌아가는 것을 검토해 보세요.');
    } else if (sig.length === 1 && sig[0].seen >= 3) {
      insights.push('현재 시작 신호 <b>' + escapePlain(sig[0].signal) + '</b>에서 실행률 ' + sig[0].rate + '%를 기록하고 있어요.');
    }
    if (m.totalAttempts === 0) {
      var firstLine = (h.type === 'wake' && wakeLevelTime(h, 1))
        ? '아직 기록이 없어요. 오늘 1단계의 작은 행동 <b>' + wakeLevelTime(h, 1) + ' 기상</b>만 해보고 버튼을 눌러 주세요. 기록이 쌓이면 요일과 난이도를 분석해 드릴게요.'
        : '아직 기록이 없어요. 오늘 1단계의 작은 행동을 <b>2분</b>만 해보고 버튼을 눌러 주세요. 기록이 쌓이면 요일과 난이도를 분석해 드릴게요.';
      insights = [
        firstLine,
        '첫 주는 실행률보다 <b>버튼을 누르는 습관</b>이 목표예요. 못 한 날도 이유를 남기면 다음 설계에 쓰입니다.'
      ];
    } else if (m.successDays > 0 && m.weekRate >= 80) {
      insights.push('이번 주 실행률 <b>' + m.weekRate + '%</b>. 지금 리듬을 유지하면서, 주 1회는 「휴식」을 미리 정해 두면 오래 갈 수 있어요.');
    }

    var lead = m.totalAttempts === 0
      ? '『' + h.title + '』 습관의 기록이 아직 없어요. 오늘 한 번의 기록으로 분석이 시작됩니다.'
      : '『' + h.title + '』 습관을 시작한 지 ' + m.elapsed + '일, 그중 ' + m.successDays + '일 실천했어요. 누적 ' + (m.totalMinutes >= 60 ? Math.floor(m.totalMinutes / 60) + '시간 ' + (m.totalMinutes % 60 ? (m.totalMinutes % 60) + '분' : '') : m.totalMinutes + '분') + ', 이번 주 실행률은 ' + m.weekRate + '%예요.';

    return {
      lead: lead,
      weekBars: weekBars,
      weekdays: weekdays,
      insights: insights.slice(0, 4),
      difficulty: m.difficulties,
      reasons: m.reasons,
      metrics: m,
      hasData: m.totalAttempts > 0
    };
  }
  function escapePlain(s) { return String(s || '').replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }
  function signalStats(h) {
    var hist = (h.signalHistory && h.signalHistory.length ? h.signalHistory : [{ date: h.createdAt, signal: h.signal }]).slice().sort(function (a, b) { return a.date < b.date ? -1 : 1; });
    var logs = h.logs || {};
    var out = [];
    hist.forEach(function (entry, i) {
      var start = entry.date;
      var end = hist[i + 1] ? hist[i + 1].date : null;
      var seen = 0, ok = 0;
      Object.keys(logs).forEach(function (k) {
        if (k < start) return;
        if (end && k >= end) return;
        seen++;
        if (isSuccess(logs[k])) ok++;
      });
      out.push({ signal: entry.signal, start: start, seen: seen, ok: ok, rate: seen ? Math.round((ok / seen) * 100) : 0 });
    });
    return out;
  }

  /* ---------------- 열매 수확 (성장 정원 저장 구조) ----------------
     v20261222-44 '66일간 아침나무 키우기'부터는 37일째부터 매일 1알씩 열매가 맺혀
     66일째 30알로 완성됩니다. 열매 기부 UI는 계속 숨김 상태지만 기존 저장 데이터는 그대로 보존합니다. */
  var FRUIT_BASE = FRUIT_FROM;   /* 37일째 첫 열매 */
  var FRUIT_STEP = 1;            /* 이후 매일 1알 */
  function donationThemes() { return D.DONATION_THEMES; }
  function donationItems() { return state.donations.items; }
  function totalDonated() { return state.donations.items.length; }
  function donatedOf(habitId) {
    return state.donations.items.filter(function (d) { return d.habitId === habitId; }).length;
  }
  function fruitInfo(h, ref) {
    var m = metrics(h, ref);
    var days = m.successDays;
    var earned = fruitCount(days);
    var donated = donatedOf(h.id);
    var available = Math.max(0, earned - donated);
    var nextIn = 0;
    if (days < FRUIT_BASE) nextIn = FRUIT_BASE - days;
    else nextIn = FRUIT_STEP - ((days - FRUIT_BASE) % FRUIT_STEP);
    return {
      earned: earned, donated: donated, available: available, nextIn: nextIn,
      stage: stageIndex(days), successDays: days,
      flowerCount: flowerCount(days), fruitCount: fruitCount(days)
    };
  }
  function donate(habitId, themeKey) {
    var h = habit(habitId);
    if (!h) return null;
    var info = fruitInfo(h);
    if (info.available < 1) return null;
    var theme = donationThemes().filter(function (t) { return t.key === themeKey; })[0] || donationThemes()[0];
    var rec = {
      id: 'd' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5),
      habitId: h.id,
      habitTitle: h.title,
      type: h.type,
      theme: theme.key,
      themeLabel: theme.label,
      date: dkey(today()),
      at: Date.now()
    };
    state.donations.items.push(rec);
    save();
    return { record: rec, total: totalDonated(), info: fruitInfo(h) };
  }

  /* ---------------- import / export ---------------- */
  function exportJSON() { return JSON.stringify(state, null, 2); }
  function importJSON(text) {
    var parsed = JSON.parse(text);
    if (!parsed || !Array.isArray(parsed.habits)) throw new Error('not tinyme data');
    var b = blank();
    parsed.habits = parsed.habits.map(normalize).filter(Boolean);
    parsed.archive = Array.isArray(parsed.archive) ? parsed.archive : [];
    ensureThemes(parsed.habits);
    parsed.evening = Object.assign(b.evening, parsed.evening || {});
    parsed.evening.plans = parsed.evening.plans || {};
    parsed.dismissed = parsed.dismissed || {};
    parsed.donations = (parsed.donations && Array.isArray(parsed.donations.items)) ? parsed.donations : { items: [] };
    parsed.coachMemo = (parsed.coachMemo && typeof parsed.coachMemo === 'object') ? { text: String(parsed.coachMemo.text || '').slice(0, 300), date: String(parsed.coachMemo.date || '') } : { text: '', date: '' };
    parsed.lang = parsed.lang === 'en' ? 'en' : 'ko';
    parsed.restDays = normalizeRestDays(parsed.restDays);
    parsed.skipHolidays = parsed.skipHolidays === undefined ? true : !!parsed.skipHolidays;
    parsed.alarmDays = normalizeAlarmDays(parsed.alarmDays);
    parsed.activeId = parsed.activeId || (parsed.habits[0] ? parsed.habits[0].id : null);
    state = parsed;
    save();
    return state;
  }
  function reset() { state = blank(); save(); }
  /* AI 코치 한마디 저장함 */
  function coachMemo() { return state.coachMemo || { text: '', date: '' }; }
  function saveCoachMemo(text) {
    state.coachMemo = { text: String(text || '').replace(/\s+/g, ' ').trim().slice(0, 300), date: dkey(today()) };
    save();
    return state.coachMemo;
  }

  /* ---------------- i18n ---------------- */
  function t(key) {
    var lang = state.lang === 'en' ? 'en' : 'ko';
    return (D.I18N[lang] && D.I18N[lang][key]) || (D.I18N.ko[key] || key);
  }
  function setLang(lang) { state.lang = lang === 'en' ? 'en' : 'ko'; save(); }

  return {
    D: D,
    get: function () { return state; },
    save: save,
    today: today,
    dkey: dkey,
    parseKey: parseKey,
    addDays: addDays,
    daysBetween: daysBetween,
    t: t,
    setLang: setLang,
    habits: habits,
    habit: habit,
    active: active,
    setActive: setActive,
    addHabit: addHabit,
    updateHabit: updateHabit,
    removeHabit: removeHabit,
    archiveHabit: archiveHabit,
    archivedHabits: archivedHabits,
    design: design,
    designFromAI: designFromAI,
    designLevels: designLevels,
    goalTitle: goalTitle,
    actionAmount: actionAmount,
    stripLeadPlace: stripLeadPlace,
    levelLabel: levelLabel,
    themeOf: themeOf,
    nextTheme: nextTheme,
    ensureThemes: ensureThemes,
    logOf: logOf,
    setLog: setLog,
    isSuccess: isSuccess,
    metrics: metrics,
    xpForLog: xpForLog,
    xpOf: xpOf,
    xpLevel: xpLevel,
    comboOf: comboOf,
    todayQuests: todayQuests,
    holidayOf: holidayOf,
    skipHolidays: skipHolidays,
    setSkipHolidays: setSkipHolidays,
    alarmDays: alarmDays,
    setAlarmDays: setAlarmDays,
    isRestDay: isRestDay,
    isRestLog: isRestLog,
    isRestAt: isRestAt,
    restDaysList: restDaysList,
    setRestDay: setRestDay,
    stage: stage,
    stageIndex: stageIndex,
    flowerCount: flowerCount,
    fruitCount: fruitCount,
    nextMilestone: nextMilestone,
    growthOf: growthOf,
    suggestion: suggestion,
    dismissSuggestion: dismissSuggestion,
    wakeTimeText: wakeTimeText,
    wakeLevelTime: wakeLevelTime,
    wakeBedAuto: wakeBedAuto,
    wakeBedOf: wakeBedOf,
    wakeTeamKey: wakeTeamKey,
    wakeStreakAtLevel: wakeStreakAtLevel,
    wakeWhens: wakeWhens,
    wakeTimeLabels: wakeTimeLabels,
    wakeActions: wakeActions,
    wakePlan: wakePlan,
    wakePlanOf: wakePlanOf,
    wakeClockShort: clockShort,
    wakeClockTextOf: clockTextOf,
    WAKE_STREAK_DAYS: WAKE_STREAK_DAYS,
    applyLevel: applyLevel,
    calendar: calendar,
    coach: coach,
    signalStats: signalStats,
    fruitInfo: fruitInfo,
    donationThemes: donationThemes,
    donationItems: donationItems,
    totalDonated: totalDonated,
    donate: donate,
    prepItems: prepItems,
    togglePrep: togglePrep,
    addPrepItem: addPrepItem,
    setEvening: setEvening,
    exportJSON: exportJSON,
    importJSON: importJSON,
    reset: reset,
    coachMemo: coachMemo,
    saveCoachMemo: saveCoachMemo
  };
})();
