/* 아침나무 — 안드로이드 앱(아침나무 위젯 v1.6.0 · 알람 앱 v1.11.0) 브리지 (v20270101-87)
   WebView 가 window.HabitTreeNative 를 주입했을 때만 동작합니다.
   일반 브라우저 방문자에게는 아무 일도 하지 않습니다.
   v20261228-66: 기상송 설정을 syncAlarmConfig(JSON)로 알리고, 사진 촬영이 끝나면
   앱(app.js)이 window.HabitTreeNative.stopAlarm()을 직접 호출합니다.
   v20270101-86 → 87: '공휴일 쉬기' 스위치(state.skipHolidays)가 켜져 있으면 내장 법정공휴일(2026~2028)과
   직접 저장한 restDays(다가오는 날짜)를 모두 syncAlarmConfig 의 restDays 배열에 담아 넘기고,
   syncState 의 restToday 로 오늘 상태를 보냅니다. 알람 앱 v1.11.0 은 이 restDays 를 읽어 그날 알람을 건너뜁니다. */
(function () {
  'use strict';

  var MISS_REASON_MAX = 24;
  var ALARM_KEY = 'tinyme.alarm.v1';
  /* v20261229-81 → 83: lookmal_english · morning_news — 매일 바뀌는 룩말영어·아침뉴스 오늘의 MP3를 알람 앱이 today.json으로 받아 재생 */
  var ALARM_IDS = ['acoustic', 'energetic', 'instrumental', 'comic', 'hiphop', 'classic', 'lookmal_english', 'morning_news'];
  var ALARM_DEFAULT_ID = 'acoustic';
  var WAKE_WINDOW_MIN = 10;

  function nativeObj() {
    var N = window.HabitTreeNative;
    return (N && typeof N.syncState === 'function') ? N : null;
  }
  function strip(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }
  /* 정체성 문장 — 공백을 정리하고 앞뒤에 붙은 따옴표(“ ” " ' ‘ ’)를 벗긴다.
     앱 카드에서 “나는 …”처럼 감싸 보여 주므로 위젯 상단에서는 따옴표 없이 깔끔하게 보낸다(v20261224-47). */
  function cleanIdentity(s) {
    return strip(s).replace(/^["'\u201C\u201D\u2018\u2019]+\s*/, '').replace(/\s*["'\u201C\u201D\u2018\u2019]+$/, '').trim();
  }
  function validDate(s) { return /^\d{4}-\d{2}-\d{2}$/.test(String(s || '')); }

  /* 오늘 기록(log)을 위젯이 쓰는 세 가지 상태로 바꾼다 (v20261224-46).
     done   — 성공(완료 · 최소 습관 달성) → 위젯 '완료 ✓'
     missed — 앱에서 '오늘은 못 했어요'로 남긴 날 → 위젯 '오늘은 못 했어요'(탭하면 앱 열기)
     none   — 기록 없음 · 조금 함 · 휴식 → 위젯 '오늘 완료'(기존과 같음) */
  function todayStatusOf(S, log) {
    if (S.isSuccess(log)) return 'done';
    if (log && log.status === 'missed') return 'missed';
    return 'none';
  }
  function shortReason(log) {
    var r = strip(log && log.reason);
    return r.length > MISS_REASON_MAX ? r.slice(0, MISS_REASON_MAX) + '…' : r;
  }

  /* 위젯에서 먼저 누른 완료(pendingCheckinDate, 여러 날이면 쉼표로 이어짐)를 실제 기록으로 반영한다.
     앱의 '오늘 완료'(recordDone)와 같은 store 기록을 남기므로 성공 N일째·나무 단계가
     앱을 열자마자 그대로 맞춰진다.
     이미 '오늘은 못 했어요'(missed)로 남긴 날은 위젯의 늦은 완료 탭이 덮어쓰지 않는다(v20261224-46). */
  function applyPending() {
    var N = window.HabitTreeNative;
    if (!N || typeof N.consumePendingCheckin !== 'function') return false;
    var S = window.TM;
    if (!S) return false;
    var h = S.active();
    /* 습관이 아직 없으면 아직 소비하지 않고 남겨 두었다가, 습관이 생긴 뒤 다음 실행에서 반영한다. */
    if (!h) return false;
    var raw = '';
    try { raw = String(N.consumePendingCheckin() || ''); } catch (e) { raw = ''; }
    var dates = raw.split(',');
    var todayKey = S.dkey(S.today());
    var created = String(h.createdAt || '').slice(0, 10);
    var lv = (h.levels && h.levels[(h.currentLevel || 1) - 1]) || {};
    var applied = false;
    for (var i = 0; i < dates.length; i++) {
      var date = dates[i].trim().slice(0, 10);
      if (!validDate(date)) continue;
      if (date > todayKey) continue;
      if (created && date < created) continue;
      var log = S.logOf(h.id, date);
      if (S.isSuccess(log)) continue;
      if (log && log.status === 'missed') continue;
      S.setLog(h.id, date, { status: 'done', met: true, minutes: lv.minutes, level: h.currentLevel });
      applied = true;
    }
    return applied;
  }

  /* 현재 활성 습관의 요약을 홈 화면 위젯으로 보낸다.
     v20261222-44: '66일 한 그루 완성형' 성장 코스(꽃 1~24 · 열매 1~36)와 다음 안내를 함께 보내
     위젯과 앱 화면이 100% 같은 나무를 그리게 합니다.
     v20261224-46: 오늘 상태(todayStatus · missedToday · missReason)를 함께 보내
     앱에서 '오늘은 못 했어요'로 기록한 날은 위젯 버튼도 '오늘은 못 했어요'가 됩니다.
     v20261224-47: 위젯 상단에 짧은 습관 제목 대신 정체성 문구(h.identity)를 보여 줍니다.
     identity 필드를 따로 보내고, title 에도 identity || h.title 을 보내 v1.3 앱에서도 바로 정체성이 보이며
     v1.4 앱은 identity 를 2줄 + autoSize 로 깔끔하게 그립니다.
     v20261227-60(위젯 v1.6.0): 현재 단계 기상 목표 시각을 wakeTimeMin(자정부터 분, 예 6:50 → 410) ·
     targetTime('6:50')으로 보내 위젯이 목표 ±10분(예 6:40~7:00) 창 안팎 버튼을 스스로 바꿉니다.
     기상 습관이 아니거나 시각을 읽을 수 없으면 wakeTimeMin=-1 · targetTime='' 입니다.
     payload: day · goalDays(66) · flowerTotal · fruitTotal(+ 기존 flowerCount/fruitCount)
              · identity · todayStatus('done' | 'missed' | 'none') · missedToday · missReason · completedToday(기존 호환)
              · wakeTimeMin · targetTime */
  function sync() {
    var N = nativeObj();
    var S = window.TM;
    if (!N || !S) return;
    var todayKey = S.dkey(S.today());
    var payload = {
      title: '', identity: '', successDays: 0, day: 0, goalDays: 66, stage: 0, stageName: S.D.STAGE_NAMES[0],
      flowerCount: 0, fruitCount: 0, flowerTotal: 0, fruitTotal: 0, nextMilestone: S.nextMilestone(0),
      completedToday: false, todayStatus: 'none', missedToday: false, missReason: '',
      accentHex: '#3E6B45', date: todayKey,
      habitType: 'growth', maintain: false,
      wakeTimeMin: -1, targetTime: '',
      restToday: !!S.isRestDay(todayKey)
    };
    var h = S.active();
    if (h) {
      var m = S.metrics(h);
      var g = S.growthOf(m.successDays);
      var th = S.themeOf(h.theme);
      var log = S.logOf(h.id, todayKey);
      var status = todayStatusOf(S, log);
      var identity = cleanIdentity(h.identity);
      payload.identity = identity;
      payload.title = identity || strip(h.title);
      payload.successDays = g.successDays;
      payload.day = g.successDays;
      payload.stage = g.stage;
      payload.stageName = g.stageName || S.D.STAGE_NAMES[0];
      payload.flowerCount = g.flowerCount;
      payload.fruitCount = g.fruitCount;
      payload.flowerTotal = g.flowerCount;
      payload.fruitTotal = g.fruitCount;
      payload.nextMilestone = g.nextMilestone;
      payload.completedToday = status === 'done';
      payload.todayStatus = status;
      payload.missedToday = status === 'missed';
      payload.missReason = status === 'missed' ? shortReason(log) : '';
      payload.accentHex = (th && th.vars && th.vars['--sage']) || '#3E6B45';
      payload.habitType = h.type || 'growth';
      payload.maintain = !!h.maintain;
      /* v20270101-86 → 87: 오늘이 쉬는 날(restDays 또는 공휴일 쉬기 스위치의 법정공휴일)인지 */
      payload.restToday = !!S.isRestDay(todayKey);
      /* v20261227-60: 현재 단계 기상 목표 시각(예 '6:50' → 410분) — 위젯 기상 인증 창(±10분) 계산용 */
      if (h.type === 'wake') {
        var wt = '';
        try { wt = String(S.wakeLevelTime(h) || ''); } catch (e) { wt = ''; }
        var wm = wt.match(/^(\d{1,2}):(\d{2})$/);
        if (wm) {
          var wh = parseInt(wm[1], 10) % 24, wmin = parseInt(wm[2], 10);
          if (wmin >= 0 && wmin < 60) {
            payload.targetTime = wh + ':' + wm[2];
            payload.wakeTimeMin = wh * 60 + wmin;
          }
        }
      }
    }
    try { N.syncState(JSON.stringify(payload)); } catch (e) { /* 브리지 오류는 앱 동작에 영향 없음 */ }
  }

  window.TM_NATIVE = { applyPending: applyPending, sync: sync, syncAlarmConfig: syncAlarmConfig, alarmConfig: readAlarmConfig };

  /* v20261228-66 → 81 → 83: 기상송 설정을 Android 알람 앱(v1.9.0)에 넘깁니다.
     payload(JSON): { enabled: boolean, soundId: 'acoustic'|'energetic'|'instrumental'|'comic'|'hiphop'|'classic'|'lookmal_english'|'morning_news',
                      targetTime: '6:50'(현재 단계 목표 시각, 없으면 ''), wakeWindowMin: 10,
                      days: [1,2,3,4,5] (v20270101-87: 알람 요일 0=일~6=토, state.alarmDays),
                      skipHolidays: boolean,
                      restDays: ['YYYY-MM-DD', ...] (v20270101-87: 오늘 이후 쉬는 날 — 직접 저장한 restDays + 스위치가 켜진 법정공휴일. 알람 앱 v1.11.0 이 이 날짜·요일엔 울리지 않음) }
     웹의 설정 → 기상송에서 바꿀 때마다(app.js saveAlarmConfig → TM_NATIVE.syncAlarmConfig),
     앱 로드·화면 전환(render)·백그라운드 이동 때마다 호출됩니다.
     window.HabitTreeNative.syncAlarmConfig 이 없으면(구버전 앱) 조용히 지나갑니다. */
  function readAlarmConfig() {
    var raw = null;
    try { raw = JSON.parse(localStorage.getItem(ALARM_KEY) || 'null'); } catch (e) { raw = null; }
    var enabled = !(raw && raw.enabled === false);
    var soundId = (raw && ALARM_IDS.indexOf(raw.soundId) >= 0) ? raw.soundId : ALARM_DEFAULT_ID;
    var targetTime = '';
    var S = window.TM;
    var h = S ? S.active() : null;
    if (h && h.type === 'wake') {
      try {
        var wt = String(S.wakeLevelTime(h) || '');
        if (/^\d{1,2}:\d{2}$/.test(wt)) targetTime = wt;
      } catch (e2) { targetTime = ''; }
    }
    /* v20270101-86 → 87: 쉬는 날 중 오늘 이후 날짜만 오름차순으로 — 알람 앱(v1.11.0)이 그날 울림을 건너뜁니다.
       직접 저장한 restDays + '공휴일 쉬기' 스위치가 켜져 있으면 내장 법정공휴일(2026~2028) 전체. */
    var restDays = [];
    var skipHolidays = false;
    var days = [1, 2, 3, 4, 5];
    try {
      if (S) {
        var todayKey = S.dkey(S.today());
        var st = S.get();
        var rm = (st && st.restDays) || {};
        var seen = {};
        Object.keys(rm).forEach(function (k) { if (rm[k] && /^\d{4}-\d{2}-\d{2}$/.test(k) && k >= todayKey && !seen[k]) { seen[k] = true; restDays.push(k); } });
        skipHolidays = !!S.skipHolidays();
        if (skipHolidays) {
          var hol = (S.D && S.D.HOLIDAYS) || {};
          Object.keys(hol).forEach(function (k) { if (/^\d{4}-\d{2}-\d{2}$/.test(k) && k >= todayKey && !seen[k]) { seen[k] = true; restDays.push(k); } });
        }
        restDays.sort();
        if (typeof S.alarmDays === 'function') days = S.alarmDays();
      }
    } catch (e3) { restDays = []; }
    if (!Array.isArray(days)) days = [1, 2, 3, 4, 5];
    return { enabled: enabled, soundId: soundId, targetTime: targetTime, wakeWindowMin: WAKE_WINDOW_MIN, days: days, skipHolidays: skipHolidays, restDays: restDays };
  }
  function syncAlarmConfig() {
    var cfg = readAlarmConfig();
    var N = window.HabitTreeNative;
    try {
      if (N && typeof N.syncAlarmConfig === 'function') N.syncAlarmConfig(JSON.stringify(cfg));
    } catch (e) { /* 브리지 오류는 앱 동작에 영향 없음 */ }
    return cfg;
  }

  /* v20261227-60: 앱이 백그라운드로 내려가 화면이 숨겨질 때도 위젯에 상태를 한 번 보낸다.
     (보상 사진 인증 직후 홈 화면으로 돌아가면 위젯이 곧바로 '오늘 인증 완료 ✓'로 바뀌게)
     v20261228-66: 기상송 설정(syncAlarmConfig)도 함께 보낸다.
     일반 브라우저에서는 nativeObj()가 null 이라 아무 일도 하지 않는다. */
  if (typeof document !== 'undefined' && document.addEventListener) {
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'hidden') {
        if (nativeObj()) { try { sync(); } catch (e) {} }
        try { syncAlarmConfig(); } catch (e2) {}
      }
    });
  }
})();
