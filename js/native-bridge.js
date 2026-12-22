/* 습관나무 — 안드로이드 홈 화면 위젯 앱(습관나무 위젯) 브리지 (v20261222-44)
   WebView 가 window.HabitTreeNative 를 주입했을 때만 동작합니다.
   일반 브라우저 방문자에게는 아무 일도 하지 않습니다. */
(function () {
  'use strict';

  function nativeObj() {
    var N = window.HabitTreeNative;
    return (N && typeof N.syncState === 'function') ? N : null;
  }
  function strip(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }
  function validDate(s) { return /^\d{4}-\d{2}-\d{2}$/.test(String(s || '')); }

  /* 위젯에서 먼저 누른 완료(pendingCheckinDate, 여러 날이면 쉼표로 이어짐)를 실제 기록으로 반영한다.
     앱의 '오늘 완료'(recordDone)와 같은 store 기록을 남기므로 성공 N일째·나무 단계가
     앱을 열자마자 그대로 맞춰진다. */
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
      if (S.isSuccess(S.logOf(h.id, date))) continue;
      S.setLog(h.id, date, { status: 'done', met: true, minutes: lv.minutes, level: h.currentLevel });
      applied = true;
    }
    return applied;
  }

  /* 현재 활성 습관의 요약을 홈 화면 위젯으로 보낸다.
     v20261222-44: '66일 한 그루 완성형' 성장 코스(꽃 1~24 · 열매 1~36)와 다음 안내를 함께 보내
     위젯과 앱 화면이 100% 같은 나무를 그리게 합니다.
     payload: day · goalDays(66) · flowerTotal · fruitTotal(+ 기존 flowerCount/fruitCount) */
  function sync() {
    var N = nativeObj();
    var S = window.TM;
    if (!N || !S) return;
    var todayKey = S.dkey(S.today());
    var payload = {
      title: '', successDays: 0, day: 0, goalDays: 66, stage: 0, stageName: S.D.STAGE_NAMES[0],
      flowerCount: 0, fruitCount: 0, flowerTotal: 0, fruitTotal: 0, nextMilestone: S.nextMilestone(0),
      completedToday: false, accentHex: '#3E6B45', date: todayKey,
      habitType: 'growth', maintain: false
    };
    var h = S.active();
    if (h) {
      var m = S.metrics(h);
      var g = S.growthOf(m.successDays);
      var th = S.themeOf(h.theme);
      payload.title = strip(h.title);
      payload.successDays = g.successDays;
      payload.day = g.successDays;
      payload.stage = g.stage;
      payload.stageName = g.stageName || S.D.STAGE_NAMES[0];
      payload.flowerCount = g.flowerCount;
      payload.fruitCount = g.fruitCount;
      payload.flowerTotal = g.flowerCount;
      payload.fruitTotal = g.fruitCount;
      payload.nextMilestone = g.nextMilestone;
      payload.completedToday = S.isSuccess(S.logOf(h.id, todayKey));
      payload.accentHex = (th && th.vars && th.vars['--sage']) || '#3E6B45';
      payload.habitType = h.type || 'growth';
      payload.maintain = !!h.maintain;
    }
    try { N.syncState(JSON.stringify(payload)); } catch (e) { /* 브리지 오류는 앱 동작에 영향 없음 */ }
  }

  window.TM_NATIVE = { applyPending: applyPending, sync: sync };
})();
