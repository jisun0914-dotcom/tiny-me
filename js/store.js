/* TINY ME — state, habit design engine, metrics, rule-based coach */
window.TM = (function () {
  var D = window.TM_DATA;
  var KEY = 'tinyme.v1';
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
      activeId: null,
      evening: { enabled: true, time: '21:00', plans: {}, notified: {} },
      lang: 'ko',
      dismissed: {},
      createdAt: dkey(today())
    };
  }
  function normalize(h) {
    if (!h || typeof h !== 'object') return null;
    var type = D.TYPES[h.type] ? h.type : 'growth';
    h.type = type;
    h.id = h.id || ('h' + Math.random().toString(36).slice(2, 9));
    h.title = h.title || D.TYPES[type].label;
    h.identity = h.identity || D.TYPES[type].identity;
    h.goal = h.goal || h.title;
    h.signal = h.signal || D.TYPES[type].signal;
    h.environment = h.environment || D.TYPES[type].environment;
    h.minSuccess = h.minSuccess || D.TYPES[type].minSuccess;
    h.levels = (Array.isArray(h.levels) && h.levels.length === 5) ? h.levels : designLevels(type, null);
    h.currentLevel = Math.min(5, Math.max(1, parseInt(h.currentLevel, 10) || 1));
    h.logs = (h.logs && typeof h.logs === 'object') ? h.logs : {};
    h.levelHistory = Array.isArray(h.levelHistory) ? h.levelHistory : [];
    h.signalHistory = Array.isArray(h.signalHistory) ? h.signalHistory : [{ date: h.createdAt || dkey(today()), signal: h.signal }];
    h.maintain = !!h.maintain;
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
      s.evening = Object.assign(b.evening, s.evening || {});
      s.evening.plans = (s.evening.plans && typeof s.evening.plans === 'object') ? s.evening.plans : {};
      s.evening.notified = (s.evening.notified && typeof s.evening.notified === 'object') ? s.evening.notified : {};
      s.dismissed = (s.dismissed && typeof s.dismissed === 'object') ? s.dismissed : {};
      s.lang = s.lang === 'en' ? 'en' : 'ko';
      s.activeId = s.activeId || (s.habits[0] ? s.habits[0].id : null);
      if (s.activeId && !s.habits.some(function (h) { return h.id === s.activeId; })) s.activeId = s.habits[0] ? s.habits[0].id : null;
      return s;
    } catch (e) {
      return blank();
    }
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* private mode / quota */ }
  }

  /* ---------------- habit design ---------------- */
  function detectType(text) {
    var t = String(text || '').toLowerCase();
    if (/영어|english|토익|토플|오픽|회화|단어|문장|스피킹/.test(t)) return 'english';
    if (/책|독서|페이지|읽|독파/.test(t)) return 'reading';
    if (/운동|헬스|러닝|조깅|걷|요가|수영|근력|스트레칭|필라테스|자전거/.test(t)) return 'exercise';
    if (/저축|적금|돈|재테크|투자|모으|만원|원/.test(t)) return 'saving';
    if (/명상|호흡|마음|冥想|冥想|사색/.test(t)) return 'meditation';
    return 'growth';
  }
  function niceMinutes(v) {
    v = Math.max(1, Math.round(v));
    if (v < 10) return v;
    if (v < 30) return Math.round(v / 5) * 5;
    return Math.round(v / 10) * 10;
  }
  function targetValue(type, text) {
    var t = String(text || '').replace(/,/g, '');
    var m;
    if (type === 'reading') {
      m = t.match(/(\d+)\s*(페이지|쪽|p\b|page)/i);
      if (m) return { value: Math.max(1, parseInt(m[1], 10)), unit: '페이지' };
      return { value: 30, unit: '페이지' };
    }
    if (type === 'saving') {
      m = t.match(/(\d+(?:\.\d+)?)\s*만\s*원/);
      if (m) return { value: Math.round(parseFloat(m[1]) * 10000), unit: '원' };
      m = t.match(/(\d+)\s*원/);
      if (m) return { value: parseInt(m[1], 10), unit: '원' };
      return { value: 5000, unit: '원' };
    }
    m = t.match(/(\d+(?:\.\d+)?)\s*시간/);
    if (m) return { value: Math.max(1, Math.round(parseFloat(m[1]) * 60)), unit: '분' };
    m = t.match(/(\d+)\s*분/);
    if (m) return { value: Math.max(1, parseInt(m[1], 10)), unit: '분' };
    if (type === 'meditation') return { value: 10, unit: '분' };
    if (type === 'exercise') return { value: 30, unit: '분' };
    if (type === 'growth') return { value: 10, unit: '분' };
    return { value: 30, unit: '분' };
  }
  function buildAmounts(base, target) {
    var top = base[base.length - 1];
    if (target === top) return base.slice();
    if (target > top) return base.slice(0, 4).concat([target]);
    var first = base[0];
    var out = [];
    for (var i = 0; i < 5; i++) {
      var v = first * Math.pow(target / first, i / 4);
      if (i === 4) v = target;
      out.push(niceMinutes(v));
    }
    // dedupe ascending, keep 5
    out = out.filter(function (v, i) { return out.indexOf(v) === i; }).sort(function (a, b) { return a - b; });
    while (out.length < 5) {
      var prev = 0, inserted = false;
      for (var j = 0; j < out.length; j++) {
        if (out[j] - prev >= 2) { out.splice(j, 0, prev + Math.max(1, Math.round((out[j] - prev) / 2))); inserted = true; break; }
        prev = out[j];
      }
      if (!inserted) out.unshift(Math.max(1, out[0] - 1));
      out = out.filter(function (v, i2) { return out.indexOf(v) === i2; }).sort(function (a, b) { return a - b; });
      if (out.length > 5) out = out.slice(0, 5);
    }
    return out.slice(0, 5);
  }
  function actionFor(type, amount, unit) {
    var a = amount;
    var money = type === 'saving' ? a.toLocaleString('ko-KR') + '원' : a + unit;
    switch (type) {
      case 'english':
        return ['영어 문장 1개 소리 내어 읽기', '영어 문장 3개 따라 말하기', a + '분 동안 영어 음성 1개 듣고 따라 말하기', a + '분 동안 교재 1페이지 공부하기', a + '분 집중해서 영어 공부하기'];
      case 'reading':
        return ['한 페이지 소리 내어 읽기', '두 페이지 읽고 한 문장 적기', a + '페이지 읽기', a + '페이지 읽고 한 줄 메모하기', a + '페이지 읽고 생각 한 단락 쓰기'];
      case 'exercise':
        return ['가볍게 스트레칭 ' + a + '분', '빠르게 걷기 ' + a + '분', '운동 ' + a + '분', a + '분 운동하고 마무리 스트레칭', a + '분 운동하기'];
      case 'saving':
        return [money + ' 저축 계좌로 옮기기', money + ' 옮기기', money + ' 옮기고 지출 확인하기', money + ' 옮기고 가계부 정리하기', money + ' 옮기고 다음 달 계획 세우기'];
      case 'meditation':
        return ['눈 감고 호흡 세기 ' + a + '분', '호흡에 집중하기 ' + a + '분', '명상 ' + a + '분', '명상 ' + a + '분 하고 느낀 점 한 줄', '명상 ' + a + '분 하고 마음 기록하기'];
      default:
        return ['1분 동안 오늘 할 일 한 가지 적기', '배운 것 한 줄 정리하기 ' + a + '분', '집중해서 연습하기 ' + a + '분', '배움을 기록하기 ' + a + '분', a + '분 회고하고 내일 계획 세우기'];
    }
  }
  function designLevels(type, target) {
    var cfg = D.TYPES[type] || D.TYPES.growth;
    var unit = cfg.unit;
    var amounts = buildAmounts(cfg.base, target == null ? cfg.base[cfg.base.length - 1] : target);
    if (unit === '원' && target != null) {
      var goalAmt = target == null ? cfg.base[cfg.base.length - 1] : target;
      amounts = [0.2, 0.4, 0.6, 0.8, 1].map(function (f) { return Math.max(100, Math.round((goalAmt * f) / 100) * 100); });
    } else if (target != null && unit === '페이지' && target > cfg.base[cfg.base.length - 1]) {
      amounts = [0.1, 0.25, 0.5, 0.75, 1].map(function (f) { return Math.max(1, Math.round(target * f)); });
    } else if (unit === '페이지') {
      amounts = amounts.map(function (v) { return Math.max(1, Math.round(v)); });
    }
    var acts = actionFor(type, 1, unit);
    return amounts.map(function (v, i) {
      var label = unit === '원' ? v.toLocaleString('ko-KR') + '원' : v + unit;
      var act = acts[i];
      if (type === 'english') act = actionFor(type, v, unit)[i];
      else if (type === 'reading') act = actionFor(type, v, unit)[i];
      else if (type === 'exercise') act = actionFor(type, v, unit)[i];
      else if (type === 'saving') act = actionFor(type, v, unit)[i];
      else if (type === 'meditation') act = actionFor(type, v, unit)[i];
      else act = actionFor(type, v, unit)[i];
      var minutes = unit === '분' ? v : (unit === '페이지' ? Math.max(2, Math.round(v * 1.5)) : 2);
      return { level: i + 1, amount: v, unit: unit, label: label, minutes: minutes, action: act };
    });
  }
  function design(goal) {
    var text = String(goal || '').trim();
    var type = detectType(text);
    var cfg = D.TYPES[type];
    var t = targetValue(type, text);
    var title = text.replace(/^매일\s*/, '').replace(/\s+/g, ' ').trim();
    if (title.length > 18) title = title.slice(0, 18) + '…';
    return {
      id: null,
      type: type,
      title: title || cfg.label,
      identity: cfg.identity,
      goal: text,
      levels: designLevels(type, t.value),
      currentLevel: 1,
      signal: cfg.signal,
      environment: cfg.environment,
      minSuccess: cfg.minSuccess,
      createdAt: dkey(today()),
      logs: {},
      levelHistory: [],
      signalHistory: [{ date: dkey(today()), signal: cfg.signal }],
      maintain: false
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
    h.createdAt = dkey(today());
    h.signalHistory = [{ date: h.createdAt, signal: h.signal }];
    state.habits.push(h);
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
    save();
    return h;
  }
  function removeHabit(id) {
    state.habits = state.habits.filter(function (h) { return h.id !== id; });
    if (state.activeId === id) state.activeId = state.habits[0] ? state.habits[0].id : null;
    save();
  }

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
    h.logs[dateKey] = Object.assign({}, prev, data, { at: Date.now() });
    if (!h.logs[dateKey].level) h.logs[dateKey].level = h.currentLevel;
    save();
    return h.logs[dateKey];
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
    return Math.max(1, daysBetween(start, ref) + 1);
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
        m.restDays++;
      }
      if (l.difficulty && m.difficulties[l.difficulty] != null) m.difficulties[l.difficulty]++;
      prevMissed = l.status === 'missed';
    });
    var denom = Math.min(7, m.elapsed);
    m.weekSuccess = m.last7.filter(function (k) { return isSuccess(logs[k]); }).length;
    m.weekRate = Math.round((m.weekSuccess / denom) * 100);
    var last30 = windowKeys(h, 30, ref);
    var denom30 = Math.min(30, m.elapsed);
    m.monthSuccess = last30.filter(function (k) { return isSuccess(logs[k]); }).length;
    m.monthRate = Math.round((m.monthSuccess / denom30) * 100);
    m.topReason = Object.keys(m.reasons).sort(function (a, b) { return m.reasons[b] - m.reasons[a]; })[0] || null;
    return m;
  }
  function stageIndex(successDays) {
    if (successDays <= 0) return 0;
    if (successDays <= 3) return 1;
    if (successDays <= 9) return 2;
    if (successDays <= 24) return 3;
    return 4;
  }
  function stage(h, ref) {
    var m = metrics(h, ref);
    var idx = stageIndex(m.successDays);
    return { index: idx, name: D.STAGE_NAMES[idx], successDays: m.successDays };
  }

  /* ---------------- difficulty suggestion ---------------- */
  function dismissKey(h, s) { return h.id + ':' + s.kind + ':' + s.from + ':' + dkey(today()); }
  function suggestion(h) {
    if (!h) return null;
    var logs = h.logs || {};
    var m = metrics(h);
    if (m.elapsed < 3) return null;
    if (h.levelHistory && h.levelHistory.length) {
      var last = h.levelHistory[h.levelHistory.length - 1];
      if (last && last.date && daysBetween(parseKey(last.date), today()) < 3) return null;
    }
    var denom = Math.min(7, m.elapsed);
    var succ = m.last7.filter(function (k) { return isSuccess(logs[k]); }).length;
    var diff = m.last7.map(function (k) { return logs[k] && logs[k].difficulty; }).filter(Boolean);
    var hard = diff.filter(function (d) { return d === 'hard'; }).length;
    var s = null;
    if (h.currentLevel === 5 && !h.maintain && succ >= Math.max(4, denom - 1)) {
      var lv5 = h.levels[4];
      s = {
        kind: 'maintain', from: 5, to: 5,
        text: '최종 목표 단계(' + lv5.label + ')에 도달했어요. 최근 ' + denom + '일 중 ' + succ + '일을 해냈어요. 더 늘리지 않고 이 크기를 지키는 「유지 모드」로 이어갈까요?'
      };
    } else if (h.currentLevel < 5 && succ >= Math.min(denom, denom === 7 ? 6 : denom) && hard === 0) {
      var fromLv = h.levels[h.currentLevel - 1], toLv = h.levels[h.currentLevel];
      s = {
        kind: 'up', from: h.currentLevel, to: h.currentLevel + 1,
        text: '최근 ' + denom + '일 동안 ' + succ + '일을 실천했고' + (diff.length ? ' 어렵지 않다고 응답했어요.' : ' 리듬이 안정됐어요.') + ' 이제 ' + fromLv.label + '에서 ' + toLv.label + '으로 늘려볼까요?'
      };
    } else if (h.currentLevel > 1 && (hard >= 2 || (denom >= 3 && succ <= Math.floor(denom * 0.4)))) {
      var fromLv2 = h.levels[h.currentLevel - 1], toLv2 = h.levels[h.currentLevel - 2];
      s = {
        kind: 'down', from: h.currentLevel, to: h.currentLevel - 1,
        text: '최근 ' + denom + '일 동안 ' + succ + '일 실천했고' + (hard ? " '조금 어려웠어요'가 " + hard + '번 있었어요.' : ' 조금 버거워 보여요.') + ' ' + fromLv2.label + '에서 ' + toLv2.label + '으로 줄여 리듬을 되찾아 볼까요?'
      };
    }
    if (!s) return null;
    if (state.dismissed[dismissKey(h, s)]) return null;
    s.key = dismissKey(h, s);
    return s;
  }
  function dismissSuggestion(h, s) {
    if (!h || !s) return;
    state.dismissed[s.key || dismissKey(h, s)] = true;
    save();
  }
  function applyLevel(h, to, kind) {
    if (!h) return null;
    var from = h.currentLevel;
    to = Math.min(5, Math.max(1, to));
    h.currentLevel = to;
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
        else status = 'missed';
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
    var auto = (cfg.prep || []).map(function (text, i) { return { id: 'a' + i, text: text, auto: true }; });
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
      } else if (m.difficulties.easy / diffTotal >= 0.5 && h.currentLevel < 5) {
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
      insights = [
        '아직 기록이 없어요. 오늘 LEVEL 1의 작은 행동을 <b>2분</b>만 해보고 버튼을 눌러 주세요. 기록이 쌓이면 요일과 난이도를 분석해 드릴게요.',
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

  /* ---------------- import / export ---------------- */
  function exportJSON() { return JSON.stringify(state, null, 2); }
  function importJSON(text) {
    var parsed = JSON.parse(text);
    if (!parsed || !Array.isArray(parsed.habits)) throw new Error('not tinyme data');
    var b = blank();
    parsed.habits = parsed.habits.map(normalize).filter(Boolean);
    parsed.evening = Object.assign(b.evening, parsed.evening || {});
    parsed.evening.plans = parsed.evening.plans || {};
    parsed.dismissed = parsed.dismissed || {};
    parsed.lang = parsed.lang === 'en' ? 'en' : 'ko';
    parsed.activeId = parsed.activeId || (parsed.habits[0] ? parsed.habits[0].id : null);
    state = parsed;
    save();
    return state;
  }
  function reset() { state = blank(); save(); }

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
    design: design,
    designLevels: designLevels,
    logOf: logOf,
    setLog: setLog,
    isSuccess: isSuccess,
    metrics: metrics,
    stage: stage,
    stageIndex: stageIndex,
    suggestion: suggestion,
    dismissSuggestion: dismissSuggestion,
    applyLevel: applyLevel,
    calendar: calendar,
    coach: coach,
    signalStats: signalStats,
    prepItems: prepItems,
    togglePrep: togglePrep,
    addPrepItem: addPrepItem,
    setEvening: setEvening,
    exportJSON: exportJSON,
    importJSON: importJSON,
    reset: reset
  };
})();
