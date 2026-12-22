/* 습관나무 — UI */
(function () {
  'use strict';
  var D = TM.D;
  var S = TM;
  var AI = window.TM_AI || null;
  var DOW = ['일', '월', '화', '수', '목', '금', '토'];
  var CHECK = '<svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8.5l3.2 3L13 5"/></svg>';
  var LEAF = '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M12 20v-6"/><path d="M12 14c0-3 2-5 5-5 0 3-2 5-5 5Z"/><path d="M12 16c0-2.4-1.6-4-4-4 0 2.4 1.6 4 4 4Z"/></svg>';
  var COACH_CHAR = '<svg viewBox="0 0 120 120" role="img" aria-label="습관나무 코치 캐릭터">' +
    '<ellipse cx="60" cy="105" rx="30" ry="6" fill="rgba(36,42,36,.08)"/>' +
    '<path d="M60 40c0-9 6-14 15-14 0 9-6 14-15 14Z" fill="var(--sage)"/>' +
    '<path d="M60 42c0-8-5-13-13-13 0 8 5 13 13 13Z" fill="var(--sage-line)"/>' +
    '<circle cx="60" cy="70" r="31" fill="var(--sage-soft)" stroke="var(--sage)" stroke-width="2"/>' +
    '<circle cx="49" cy="68" r="3.2" fill="#3B443C"/><circle cx="71" cy="68" r="3.2" fill="#3B443C"/>' +
    '<circle cx="43" cy="77" r="4.5" fill="var(--butter)" opacity=".55"/><circle cx="77" cy="77" r="4.5" fill="var(--butter)" opacity=".55"/>' +
    '<path d="M52 80c3 4.6 13 4.6 16 0" stroke="#3B443C" stroke-width="2.2" stroke-linecap="round" fill="none"/>' +
    '</svg>';

  var GROUPS = [
    { key: 'exercise', label: '운동' }, { key: 'wake', label: '아침기상' }, { key: 'reading', label: '독서' },
    { key: 'english', label: '영어' }, { key: 'saving', label: '저축' }, { key: 'diet', label: '식습관' },
    { key: 'meditation', label: '마음챙김' }, { key: 'water', label: '물마시기' }, { key: 'writing', label: '기록' },
    { key: 'tidy', label: '정리' }, { key: 'growth', label: '자기성장' }
  ];
  var GROUP_URL = 'https://ppiidimdbncxfkdbivzc.supabase.co/rest/v1/habit_group_cheers';
  var GROUP_COMMENTS_URL = 'https://ppiidimdbncxfkdbivzc.supabase.co/rest/v1/habit_group_comments';
  var GROUP_KEY = 'sb_publishable_nsPJV5jKD7VDn88GHfkSwA_gKpJ3aBg';
  var GROUP_LOCAL = 'tinyme.groups.v1';
  var GROUP_COMMENTS_LOCAL = 'tinyme.comments.v1';
  function groupLabel(key) {
    for (var i = 0; i < GROUPS.length; i++) if (GROUPS[i].key === key) return GROUPS[i].label;
    return '모임';
  }
  function anonNick() {
    try { var v = localStorage.getItem('tinyme.nick.v1'); if (v) return v; } catch (e) {}
    var A = ['용기있는', '따뜻한', '꾸준한', '반짝이는', '차분한', '씩씩한', '다정한', '성실한'];
    var B = ['새싹', '나무', '산들바람', '햇살', '열매', '물방울', '잎사귀', '별'];
    var n = A[Math.floor(Math.random() * A.length)] + ' ' + B[Math.floor(Math.random() * B.length)] + ' ' + (10 + Math.floor(Math.random() * 90));
    try { localStorage.setItem('tinyme.nick.v1', n); } catch (e) {}
    return n;
  }
  function localCheersAll() {
    try { var a = JSON.parse(localStorage.getItem(GROUP_LOCAL) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; }
  }
  function localCheersSave(list) { try { localStorage.setItem(GROUP_LOCAL, JSON.stringify(list)); } catch (e) {} }
  function localCheers(groupKey) {
    return localCheersAll().filter(function (x) { return x && x.group_key === groupKey; })
      .sort(function (a, b) { return String(b.created_at || '').localeCompare(String(a.created_at || '')); });
  }
  function localCommentsAll() {
    try { var a = JSON.parse(localStorage.getItem(GROUP_COMMENTS_LOCAL) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; }
  }
  function localCommentsSave(list) { try { localStorage.setItem(GROUP_COMMENTS_LOCAL, JSON.stringify(list)); } catch (e) {} }
  function localCommentsFor(postId) {
    return localCommentsAll().filter(function (x) { return x && String(x.post_id) === String(postId); });
  }
  var ui = {
    view: 'today',
    ob: null,
    settings: false,
    coachOpen: false,
    coachDraft: null,
    coachPreferAI: false,
    group: { filter: null, loadedKey: null, loading: false, items: [], offline: false, draft: '', showHabit: true, open: {}, commentDrafts: {} },
    cal: null,
    confirm: null,
    coachAI: { key: null, loading: false, data: null, error: null },
    donate: null,
    closeTimer: null,
    notifTimer: null,
    /* '습관을 위한 환경 만들기'는 접어 두지 않고 늘 펼쳐서 시작합니다(v20261217-19).
       접기/펼치기 버튼은 그대로 남아 있어, 사용자가 직접 접으면 이번 화면에서는 접힌 채로 둡니다. */
    envOpen: true
  };

  var sheetRoot, overlayRoot, scrim, toastEl;

  /* ---------------- helpers ---------------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function todayKey() { return S.dkey(S.today()); }
  function val(id) {
    var el = document.getElementById(id);
    return el ? String(el.value || '').trim() : '';
  }
  function dateLabel(d) { return (d.getMonth() + 1) + '월 ' + d.getDate() + '일 ' + DOW[d.getDay()] + '요일'; }
  function fmtMinutes(min) {
    min = parseInt(min, 10) || 0;
    if (min < 60) return min + '분';
    var h = Math.floor(min / 60), r = min % 60;
    return h + '시간' + (r ? ' ' + r + '분' : '');
  }
  function titleFromGoal(goal) {
    var t = String(goal || '').replace(/^매일\s*/, '').replace(/\s+/g, ' ').trim();
    return t.length > 18 ? t.slice(0, 18) + '…' : (t || '새 습관');
  }
  function reasonLabel(key) {
    var r = D.REASONS.filter(function (x) { return x.key === key; })[0];
    return r ? r.label : key;
  }

  /* ---------------- theme ---------------- */
  var themeVars = ['--sage', '--sage-deep', '--sage-soft', '--sage-line', '--butter', '--butter-soft', '--ivory', '--paper', '--glow', '--halo', '--line', '--line-soft', '--page-bg', '--tabbar'];
  function applyTheme(key) {
    var th = S.themeOf(key);
    var root = document.documentElement.style;
    themeVars.forEach(function (v) {
      if (th.vars[v]) root.setProperty(v, th.vars[v]);
      else root.removeProperty(v);
    });
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', th.vars['--ivory'] || '#FAF8F3');
  }
  function currentThemeKey() {
    if (ui.ob) {
      if (ui.ob.draft && ui.ob.draft.theme) return ui.ob.draft.theme;
      return ui.ob.theme || S.nextTheme(S.habits());
    }
    var h = S.active();
    return h ? (h.theme || S.nextTheme(S.habits())) : 'sage';
  }
  function themeRowHtml(current) {
    return '<div class="theme-row">' + D.THEMES.map(function (t) {
      return '<button type="button" class="theme-chip' + (t.key === current ? ' is-on' : '') + '" data-action="obTheme" data-theme="' + t.key + '" aria-label="' + t.name + '" title="' + t.name + '"><span class="sw" style="background:' + t.vars['--sage'] + '"></span><span class="tn">' + t.name + '</span></button>';
    }).join('') + '</div>';
  }

  /* ---------------- toast ---------------- */
  var toastTimer = null;
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('is-on');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('is-on'); }, 2600);
  }

  /* ---------------- trees ---------------- */
  function treeSvg(h, idx) {
    var cfg = D.TYPES[h.type] || D.TYPES.growth;
    var tone = cfg.tone, leaf = cfg.leafTone, gold = '#F2D27A', trunk = '#9A8266';
    var s = '<svg viewBox="0 0 120 120" role="img" aria-label="' + esc(h.title) + ' 나무">';
    s += '<path d="M16 103h88" stroke="#E6E1D4" stroke-width="1.6" stroke-linecap="round"/>';
    if (idx === 0) {
      s += '<g transform="translate(60 103) scale(1.85) translate(-60 -103)">';
      s += '<path d="M44 103.5h32" stroke="#E2DCCD" stroke-width="1.2" fill="none"/>';
      s += '<ellipse cx="60" cy="97.5" rx="10.5" ry="7.2" fill="' + trunk + '"/>';
      s += '<path d="M55.5 97.5c2.8-2 6.2-2 9 0" stroke="#7B6A55" stroke-width="1.2" fill="none" opacity=".5"/>';
      s += '<circle cx="56" cy="95" r="1.5" fill="#FBF7EC" opacity=".8"/>';
      s += '<path d="M45 87c4.5-10 25.5-10 30 0" stroke="' + leaf + '" stroke-width="1.3" stroke-linecap="round" stroke-dasharray="2.5 4.5" fill="none" opacity=".6"/>';
      s += '</g>';
    } else if (idx === 1) {
      s += '<g transform="translate(60 103) scale(1.4) translate(-60 -103)">';
      s += '<path d="M60 103c0-7 0-11 0-15" stroke="' + trunk + '" stroke-width="2" stroke-linecap="round"/>';
      s += '<path d="M60 92c-7-.6-11-4.4-11-9 6 0 10 3.6 11 9Z" fill="' + leaf + '"/>';
      s += '<path d="M60 88c6.4-.5 10.4-4 10.4-8.6-5.6 0-9.5 3.4-10.4 8.6Z" fill="' + tone + '"/>';
      s += '<path d="M55 99c3-1.4 7-1.4 10 0" stroke="#DED8C8" stroke-width="1" fill="none"/>';
      s += '</g>';
    } else if (idx === 2) {
      s += '<path d="M60 103c-1-10 0-17 1-24" stroke="' + trunk + '" stroke-width="2.4" stroke-linecap="round"/>';
      s += '<ellipse cx="61" cy="65" rx="13" ry="13.5" fill="' + leaf + '"/>';
      s += '<ellipse cx="51" cy="73" rx="11" ry="11.5" fill="' + tone + '"/>';
      s += '<ellipse cx="71" cy="73" rx="11.5" ry="12" fill="' + tone + '"/>';
      s += '<path d="M60 78v-7" stroke="#6E7F62" stroke-width="1" opacity=".28"/>';
      s += '<path d="M54 88c3-1.4 7-1.4 10 0" stroke="#DED8C8" stroke-width="1" fill="none"/>';
    } else if (idx === 3) {
      s += '<path d="M60 103c-1-16 0-26 1-37" stroke="' + trunk + '" stroke-width="3" stroke-linecap="round"/>';
      s += '<path d="M60.5 79c-6-2-10-5.5-12.5-10.5M61 70c5.5-2 9.5-5.5 12-10.5" stroke="' + trunk + '" stroke-width="1.8" stroke-linecap="round" fill="none"/>';
      s += '<ellipse cx="45" cy="63" rx="13" ry="12.5" fill="' + tone + '"/>';
      s += '<ellipse cx="75" cy="63" rx="13" ry="12.5" fill="' + tone + '"/>';
      s += '<ellipse cx="60" cy="50" rx="16" ry="15" fill="' + leaf + '"/>';
      s += '<ellipse cx="52" cy="74" rx="10" ry="9.5" fill="' + leaf + '" opacity=".92"/>';
      s += '<ellipse cx="69" cy="74" rx="10" ry="9.5" fill="' + tone + '" opacity=".95"/>';
      s += '<path d="M54 88c3.5-1.5 8-1.5 11.5 0" stroke="#DED8C8" stroke-width="1" fill="none"/>';
    } else {
      s += '<path d="M60 103c-1-17 0-29 1-41" stroke="' + trunk + '" stroke-width="3.2" stroke-linecap="round"/>';
      s += '<path d="M60.5 78c-7-2-11.5-6-14-12M61 68c6.5-2 11-6 13.5-12" stroke="' + trunk + '" stroke-width="1.8" stroke-linecap="round" fill="none"/>';
      s += '<ellipse cx="43" cy="61" rx="14" ry="13" fill="' + tone + '"/>';
      s += '<ellipse cx="77" cy="61" rx="14" ry="13" fill="' + tone + '"/>';
      s += '<ellipse cx="60" cy="46" rx="17" ry="16" fill="' + leaf + '"/>';
      s += '<ellipse cx="50" cy="73" rx="11" ry="10" fill="' + leaf + '"/>';
      s += '<ellipse cx="71" cy="73" rx="11" ry="10" fill="' + tone + '"/>';
      var flowers = [[45, 57], [58, 41], [73, 57], [60, 66], [68, 68], [50, 67], [63, 54]];
      flowers.forEach(function (p, i) {
        if (i % 3 === 2) {
          s += '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="2.2" fill="#FBF7EC"/><circle cx="' + p[0] + '" cy="' + p[1] + '" r="3.8" fill="' + gold + '" opacity=".55"/>';
        } else {
          s += '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="3.1" fill="' + gold + '"/>';
          s += '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="1.1" fill="#FFFCF2"/>';
        }
      });
      s += '<circle cx="82" cy="86" r="2" fill="' + gold + '" opacity=".55"/><circle cx="38" cy="90" r="1.6" fill="' + gold + '" opacity=".45"/>';
    }
    s += '</svg>';
    return s;
  }

  /* ---------------- today ---------------- */
  function chipsHtml(activeId) {
    var out = S.habits().map(function (h) {
      var th = S.themeOf(h.theme);
      var active = h.id === activeId;
      var dot = active ? 'rgba(255,255,255,.85)' : th.vars['--sage'];
      return '<button type="button" class="chip' + (active ? ' is-active' : '') + '" data-action="pickHabit" data-id="' + h.id + '">' +
        '<span class="dot" style="background:' + dot + '"></span>' + esc(h.title) +
        '<span class="chip-x" data-action="deleteHabit" data-id="' + h.id + '" role="button" aria-label="' + esc(h.title) + ' 삭제">✕</span>' +
        '</button>';
    }).join('');
    out += '<button type="button" class="chip chip-add" data-action="addHabit">+ ' + S.t('addHabit') + '</button>';
    return '<div class="chip-row">' + out + '</div>';
  }
  function ladderHtml(h) {
    var segs = '', labels = '';
    h.levels.forEach(function (l, i) {
      var locked = i >= h.currentLevel && !!l.locked;
      var cls = i < h.currentLevel - 1 ? 'done' : (i === h.currentLevel - 1 ? 'current' : (locked ? 'locked' : ''));
      segs += '<span class="ladder-seg ' + cls + '"></span>';
      labels += '<span class="' + (i === h.currentLevel - 1 ? 'on' : (locked ? 'is-locked' : '')) + '"' + (locked ? ' aria-label="' + l.level + '단계 잠김"' : '') + '>' + (locked ? l.level + '단계' : esc(l.label)) + '</span>';
    });
    /* 단계 헤드 오른쪽의 'N일 실천'은 상단 '성공 N일째'와 중복이라 없앴습니다(v20261218-23). */
    return '<div class="stage-head"><span class="stage-k">습관 성장 단계</span></div>' +
      '<div class="ladder">' + segs + '</div><div class="ladder-labels">' + labels + '</div>';
  }
  function bannerHtml(sg) {
    if (!sg) return '';
    /* 상향 제안(v20261218-35) — 시안의 카드: 새로운 잎이 자랐어요! / 실천·도전 두 줄 /
       '다음 단계 도전하기'·'현재 단계 더 유지하기' 두 선택 / '성장하는 속도는 내가 결정해요.'
       단계는 절대 자동으로 오르지 않고 이 카드에서 사용자가 고른다. */
    if (sg.kind === 'up') {
      return '<div class="banner banner-up">' +
        '<div class="banner-title">' + esc(sg.title || '🌱 새로운 잎이 자랐어요!') + '</div>' +
        '<p class="banner-line">' + esc(sg.line1 || '') + '</p>' +
        '<p class="banner-line">' + esc(sg.line2 || '') + '</p>' +
        '<div class="banner-btns">' +
        '<button type="button" class="btn is-challenge" data-action="acceptSuggestion">' + esc(sg.okLabel || '다음 단계 도전하기') + '</button>' +
        '<button type="button" class="btn btn-ghost" data-action="dismissSuggestion">' + esc(sg.keepLabel || '현재 단계 더 유지하기') + '</button>' +
        '</div>' +
        '<p class="banner-foot">' + esc(sg.foot || '성장하는 속도는 내가 결정해요.') + '</p>' +
        '</div>';
    }
    var okLabel = sg.kind === 'down' ? '한 단계 낮출게요' : '유지 모드로 할게요';
    return '<div class="banner">' +
      '<div class="banner-kicker">' + LEAF + ' 난이도 제안</div>' +
      '<p>' + esc(sg.text) + '</p>' +
      '<div class="banner-btns">' +
      '<button type="button" class="btn btn-primary" data-action="acceptSuggestion">' + okLabel + '</button>' +
      '<button type="button" class="btn btn-ghost" data-action="dismissSuggestion">지금은 그대로</button>' +
      '</div></div>';
  }
  /* ---------------- 일일 습관 카드 ---------------- */
  function questActionsHtml() {
    return '<div class="actions">' +
      '<button type="button" class="btn btn-primary btn-game" data-action="recordDone">' + CHECK + esc(S.t('questClear')) + '</button>' +
      '<div class="btn-row">' +
      '<button type="button" class="btn btn-ghost" data-action="recordPartial">최소만 했어요</button>' +
      '<button type="button" class="btn btn-ghost" data-action="recordRest">오늘은 쉬어가기</button>' +
      '</div>' +
      '<button type="button" class="quest-link" data-action="recordMissed">아쉽게 못 했어요 · 이유 남기기 <span aria-hidden="true">›</span></button>' +
      '</div>';
  }
  /* ---------------- 습관을 위한 환경 만들기 (접기·펼치기) ---------------- */
  /* 오늘 하루 체크 상태는 habit.envDone[todayKey] = [bool, bool, bool] 로 보관합니다.
     설계(3단계)의 환경 세팅 문구·선택 상태(envs / envChecked)와 같은 데이터를 씁니다. */
  function envDoneOf(h, k) {
    var envs = envListOf(h);
    var map = (h && h.envDone && typeof h.envDone === 'object' && !Array.isArray(h.envDone)) ? h.envDone : {};
    var arr = Array.isArray(map[k]) ? map[k] : [];
    return envs.map(function (t, i) { return !!String(t || '').trim() && arr[i] === true; });
  }
  function envCardHtml(h) {
    var envs = envListOf(h), k = todayKey();
    var done = envDoneOf(h, k);
    var total = 0, count = 0, rows = '';
    envs.forEach(function (t, i) {
      var text = String(t || '').trim();
      if (!text) return;
      total++;
      var on = !!done[i];
      if (on) count++;
      rows += '<button type="button" class="env-row' + (on ? ' is-on' : '') + '" data-action="toggleEnvItem" data-idx="' + i + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
        '<span class="env-dot" aria-hidden="true">' + CHECK + '</span>' +
        '<span class="env-t">' + esc(text) + '</span></button>';
    });
    var pct = total ? Math.round(count / total * 100) : 0;
    var open = !!ui.envOpen;
    return '<div class="env-card' + (open ? ' is-open' : '') + '">' +
      '<button type="button" class="env-head" data-action="toggleEnv" aria-expanded="' + (open ? 'true' : 'false') + '">' +
        '<span class="env-ico" aria-hidden="true">🌿</span>' +
        '<span class="env-k">습관을 위한 환경 만들기</span>' +
        '<span class="env-count num">' + count + '/' + total + '</span>' +
        '<svg class="env-caret" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>' +
      '</button>' +
      (open ? '<div class="env-body">' +
        '<div class="env-bar" role="presentation"><span style="width:' + pct + '%"></span></div>' +
        '<div class="env-list">' + rows + '</div>' +
        '<div class="env-foot"><span class="env-note">의지보다 환경이 좋은 습관을 만들어요.</span>' +
        '<button type="button" class="env-edit" data-action="editEnvItems" data-id="' + h.id + '">수정</button></div>' +
      '</div>' : '') +
    '</div>';
  }
  function rewardOf(h, levelNum) {
    if (!h || !h.levels) return '';
    var lv = h.levels[Math.min(5, Math.max(1, parseInt(levelNum, 10) || h.currentLevel || 1)) - 1];
    return String(lv && lv.reward || '').trim();
  }
  function questRecordHtml(h, log) {
    var cleared = S.isSuccess(log);
    var line = '', sub = '', missed = false, mark = '✓';
    if (log.status === 'done') {
      line = '오늘도 해냈어요!';
      /* 완료 카드의 'LEVEL n · m분 실천 완료' 요약 줄은 중복이라 없앴습니다(v20261218-23). */
    } else if (log.status === 'partial' && log.met) {
      line = '최소 습관 달성';
    } else if (log.status === 'partial') {
      line = '조금 했어요';
      sub = fmtMinutes(log.minutes) + ' 실행 · 최소 기준엔 못 미쳤어요';
      missed = true; mark = '·';
    } else if (log.status === 'rest') {
      line = '오늘은 쉬어가요';
      sub = '계획된 휴식이에요. 나무는 그대로예요.';
      missed = true; mark = '–';
    } else {
      line = '오늘은 못 했어요';
      sub = log.reason ? '이유 · ' + esc(log.reason) : '이유를 남겨 주세요.';
      missed = true; mark = '–';
    }
    /* 보상은 완료 순간 선물상자(v20261217-19)와 '오늘 기록 보기' 시트에서만 보여 줍니다.
       카드 완료 영역의 '🎁 나를 위한 보상' 한 줄은 중복이라 없앴습니다(v20261218-20).
       체감 난이도 질문(가뿐해요/딱 좋아요/좀 버거워요)과 난이도별 내일 안내 줄도
       완료 화면에서 빼고(v20261218-29) 결과 배지와 '오늘 기록 보기'만 깔끔하게 남깁니다. */
    return '<div class="record-panel' + (missed ? ' is-missed' : '') + (cleared ? ' is-cleared' : '') + '">' +
        '<div class="rp-head"><span class="mark" aria-hidden="true">' + mark + '</span><span class="rp-line">' + line + '</span></div>' +
        (sub ? '<p class="record-sub">' + sub + '</p>' : '') +
        '<button type="button" class="rp-link" data-action="openHabitRecordSheet">오늘 기록 보기 <span aria-hidden="true">›</span></button>' +
      '</div>';
  }
  function planLineHtml(lv) {
    var parts = [String(lv && lv.when || '').trim(), String(lv && lv.where || '').trim()].filter(function (x) { return !!x; });
    if (!parts.length) return '';
    return '<div class="tm-plan">' + esc(parts.join(' · ')) + '</div>';
  }
  function questTreeHtml(h, st) {
    st = st || S.stage(h);
    var fi = S.fruitInfo(h);
    return '<div class="quest-tree" id="questTree" data-stage="' + st.index + '" data-stage-name="' + esc(st.name) + '">' +
      '<div class="qt-svg">' + treeSvg(h, st.index) + '</div>' +
      (fi.available > 0 ? '<button type="button" class="qt-give" data-action="openDonate" data-id="' + h.id + '">🍎 열매 기부</button>' : '') +
      '</div>' +
      '<p class="tree-note">작은 행동이 나를 키우고 있어요.</p>';
  }
  /* 오늘 카드의 '내가 되고 싶은 사람' 문장을 카드 폭에 맞춰 한 줄로 만든다.
     - 기본 20px 에서 시작해, 한 줄에 들어갈 때까지 글자 크기를 줄인다(하한 12px, 세리프 500 기준).
     - 하한에서도 넘치면(아주 긴 직접 입력) 그때만 두 줄 허용, 세 줄이 넘으면 두 줄로 자른다. */
  var ID_MAX_SIZE = 20, ID_MIN_SIZE = 12, ID_WRAP_SIZE = 13.5;
  function fitIdentityLine(el) {
    if (!el) return;
    el.classList.remove('id-fit-nowrap', 'id-fit-wrap', 'id-fit-clamp');
    el.style.fontSize = '';
    el.style.whiteSpace = 'nowrap';
    var avail = el.clientWidth;
    if (!avail) { el.style.whiteSpace = ''; return; }
    var size = ID_MAX_SIZE;
    el.style.fontSize = size + 'px';
    var w = el.scrollWidth;
    for (var i = 0; i < 16 && w > avail + 0.5 && size > ID_MIN_SIZE; i++) {
      var next = Math.floor((size * avail / w) * 100) / 100 - 0.05;
      if (!(next < size - 0.05)) next = size - 0.5;
      size = Math.max(ID_MIN_SIZE, next);
      el.style.fontSize = size + 'px';
      w = el.scrollWidth;
    }
    if (w <= avail + 0.5) { el.classList.add('id-fit-nowrap'); return; }
    el.classList.add('id-fit-wrap');
    el.style.whiteSpace = '';
    el.style.fontSize = ID_WRAP_SIZE + 'px';
    var lh = parseFloat(getComputedStyle(el).lineHeight) || ID_WRAP_SIZE * 1.42;
    if (el.scrollHeight / lh > 2.2) el.classList.add('id-fit-clamp');
  }
  function fitIdentityLines() {
    var els = document.querySelectorAll('.quest-card .identity h1');
    for (var i = 0; i < els.length; i++) fitIdentityLine(els[i]);
  }
  /* 두 번 거르기 주의 배너(v20261218-29 · 조건 변경 v20261219-41) — 그제·어제 이틀 모두
     습관 시작일 이후이면서 성공 기록이 아니고, 오늘도 아직 성공 기록이 없을 때
     「두 번 거르는 것은 새로운 습관의 시작이에요.」를 보여 줍니다.
     v20261219-41: 실패 원인 분석 시트에서는 이 경고를 빼고, 메인 화면 배너만 2일 연속 미실천 시에 띄웁니다. */
  var SKIP_WARN_TEXT = '두 번 거르는 것은 새로운 습관의 시작이에요.';
  function skipWarnHtml(strong) {
    return '<p class="skip-warn' + (strong ? ' is-strong' : '') + '" role="status">' +
      '<span class="skip-ico" aria-hidden="true">⚠️</span><span class="skip-t">' + SKIP_WARN_TEXT + '</span></p>';
  }
  function yesterdayLogOf(h) {
    var created = String((h && h.createdAt) || '').slice(0, 10);
    if (!created) return { valid: false, log: null };
    var yKey = S.dkey(S.addDays(S.today(), -1));
    /* 습관을 만들기 전 날은 “거른 날”로 치지 않습니다. */
    if (yKey < created) return { valid: false, log: null };
    return { valid: true, log: S.logOf(h.id, yKey) };
  }
  /* 그제·어제 이틀 모두 습관 시작일 이후이고 성공 기록이 없을 때만 “두 번 거름”으로 봅니다. */
  function twoDaySkipped(h) {
    var created = String((h && h.createdAt) || '').slice(0, 10);
    if (!created) return false;
    var k2 = S.dkey(S.addDays(S.today(), -2));
    var k1 = S.dkey(S.addDays(S.today(), -1));
    if (k2 < created) return false;
    return !S.isSuccess(S.logOf(h.id, k2)) && !S.isSuccess(S.logOf(h.id, k1));
  }
  function yesterdayMissed(h) {
    var y = yesterdayLogOf(h);
    return y.valid && !!(y.log && y.log.status === 'missed');
  }
  function questCardHtml(h) {
    var m = S.metrics(h);
    var st = S.stage(h);
    var lv = h.levels[h.currentLevel - 1];
    var log = S.logOf(h.id, todayKey());
    var cleared = !!(log && S.isSuccess(log));
    var showSkipWarn = !cleared && twoDaySkipped(h);
    return '<div class="card today-card quest-card' + (cleared ? ' is-cleared' : '') + '" id="questCard">' +
      /* 상단 왼쪽 '내가 되고 싶은 사람' 라벨은 없앴습니다(v20261218-23). 오른쪽에는 실제 성공(실천) 반복 횟수만 보여 줍니다. */
      '<div class="quest-top">' +
        '<span class="qt-topright"><span class="date-label num">' + (h.maintain ? '유지 모드' : '성공 ' + m.successDays + '일째') + '</span>' +
        '<span class="qt-sep" aria-hidden="true">·</span>' +
        '<button type="button" class="quest-edit" data-action="editHabit" data-id="' + h.id + '">' + S.t('edit') + '</button></span>' +
      '</div>' +
      '<div class="identity"><h1>“' + esc(h.identity) + '”</h1></div>' +
      '<div class="today-mission-box">' +
        '<div class="tm-kicker">' + h.currentLevel + '단계 · ' + esc(S.t('todayLabel')) + '</div>' +
        planLineHtml(lv) +
        '<h2 class="today-action">' + esc(lv.action) + '</h2>' +
      '</div>' +
      (showSkipWarn ? skipWarnHtml(yesterdayMissed(h)) : '') +
      envCardHtml(h) +
      ladderHtml(h) +
      questTreeHtml(h, st) +
      (log ? questRecordHtml(h, log) : questActionsHtml()) +
      '</div>';
  }
  /* 다른 습관의 오늘 모습 (가볍게) */
  function otherQuestsHtml(activeH) {
    var others = S.habits().filter(function (x) { return x.id !== activeH.id; });
    if (!others.length) return '';
    var k = todayKey();
    var qs = S.todayQuests();
    return '<div class="card other-quests">' +
      '<div class="card-head"><h2>오늘의 다른 습관</h2><span class="pill-note">' + qs.cleared + '/' + qs.total + ' 클리어</span></div>' +
      others.map(function (x) {
        var l = S.logOf(x.id, k);
        var done = S.isSuccess(l);
        var rest = !!(l && l.status === 'rest');
        var lv = x.levels[x.currentLevel - 1] || { action: '' };
        return '<button type="button" class="oq-row" data-action="pickHabit" data-id="' + x.id + '">' +
          '<span class="oq-dot" style="background:' + S.themeOf(x.theme).vars['--sage'] + '"></span>' +
          '<span class="oq-body"><span class="oq-name">' + esc(x.title) + '</span>' +
          '<span class="oq-act">' + x.currentLevel + '단계 · ' + esc(lv.action) + '</span></span>' +
          '<span class="oq-state' + (done ? ' is-on' : (rest ? ' is-rest' : '')) + '">' + (done ? 'CLEAR' : (rest ? '휴식' : '진행 중')) + '</span>' +
          '</button>';
      }).join('') + '</div>';
  }
  function selectedEnvs(h) {
    var envs = Array.isArray(h.envs) ? h.envs : [];
    var ck = Array.isArray(h.envChecked) ? h.envChecked : [];
    return envs.filter(function (t, i) { return ck[i] !== false && !!String(t || '').trim(); });
  }
  function designCardHtml(h) {
    var lv = h.levels[h.currentLevel - 1] || {};
    var when = String(lv.when || '').trim();
    var where = String(lv.where || '').trim();
    var envSel = selectedEnvs(h);
    return '<div class="card">\n      <div class="card-head"><h2>이 습관의 설계</h2><span class="head-tools">\n        <button type="button" class="link-btn" data-action="editHabit" data-id="' + h.id + '">' + S.t('edit') + '</button>\n        <button type="button" class="link-btn danger" data-action="deleteHabit" data-id="' + h.id + '">삭제</button>\n      </span></div>' +
      '<div class="detail-list">' +
      '<div class="detail-item"><span class="k">언제</span><span class="v">' + esc(when || '—') + '</span></div>' +
      '<div class="detail-item"><span class="k">어디서</span><span class="v">' + esc(where || '—') + '</span></div>' +
      '<div class="detail-item"><span class="k">오늘 행동</span><span class="v">' + esc(lv.action || '—') + '</span></div>' +
      '<div class="detail-item"><span class="k">최소 성공 기준 (1단계)</span><span class="v">' + esc(h.minSuccess) + '</span></div>' +
      (envSel.length ? '<div class="detail-item"><span class="k">환경 세팅</span><span class="v">' + envSel.map(function (t) { return esc(t); }).join('<br>') + '</span></div>' : '') +
      '</div></div>';
  }
  function prepCardHtml(h) {
    var ev = S.get().evening;
    if (!ev.enabled) {
      return '<div class="card prep-card"><div class="card-head"><h2>' + S.t('evening') + '</h2><span class="pill-note">꺼짐</span></div>' +
        '<div class="card-tools"><button type="button" class="link-btn" data-action="openSettings">설정에서 켜기</button></div></div>';
    }
    var tomorrow = S.addDays(S.today(), 1);
    var tk = S.dkey(tomorrow);
    var pi = S.prepItems(h, tk);
    var checkedCount = pi.items.filter(function (it) { return pi.plan.checked[it.id]; }).length;
    var list = pi.items.map(function (it) {
      var on = !!pi.plan.checked[it.id];
      return '<label class="prep-item ' + (on ? 'checked' : '') + '">' +
        '<input type="checkbox" data-prep="' + it.id + '"' + (on ? ' checked' : '') + '>' +
        '<span class="prep-box">' + CHECK + '</span>' +
        '<span class="label">' + esc(it.text) + '</span></label>';
    }).join('');
    var perm = ('Notification' in window) ? Notification.permission : 'unsupported';
    var notifRow;
    if (perm === 'granted') {
      notifRow = '<p class="prep-note">밤 ' + esc(ev.time) + ' 알림 · 앱이 열려 있을 때만</p>';
    } else if (perm === 'unsupported') {
      notifRow = '';
    } else {
      notifRow = '<p class="prep-note">밤 ' + esc(ev.time) + ' 알림 <button type="button" class="link-btn" data-action="reqNotif">켜기</button></p>';
    }
    return '<div class="card prep-card">' +
      '<div class="card-head"><h2>' + S.t('evening') + '</h2><span class="pill-note">' + checkedCount + '/' + pi.items.length + '</span></div>' +
      '<p class="sub">내일 ' + (tomorrow.getMonth() + 1) + '월 ' + tomorrow.getDate() + '일 준비물</p>' +
      '<div class="prep-list">' + list + '</div>' +
      '<div class="prep-add"><input type="text" id="prepNew" maxlength="40" placeholder="준비물 직접 추가"><button type="button" data-action="addPrepItem">추가</button></div>' +
      notifRow + '</div>';
  }
  function viewTodayHtml() {
    var h = S.active();
    if (!h) return '';
    var sg = S.suggestion(h);
    var st = S.stage(h);
    var fi = S.fruitInfo(h);
    var canRestart = st.index >= 4 || fi.donated > 0;
    var html = '';
    html += bannerHtml(sg);
    html += questCardHtml(h);
    if (canRestart) {
      html += '<button type="button" class="btn btn-butter restart-btn" data-action="resetHabit">🌱 새 습관 시작하기 (리셋)</button>';
    }
    return html;
  }

  /* ---------------- 모임 · 상황 공유 & 피드백 ---------------- */
  function cheerLikedMap() {
    try { return JSON.parse(localStorage.getItem('tinyme.cheerLikes.v1') || '{}') || {}; } catch (e) { return {}; }
  }
  function groupNormText(raw, max) {
    var v = String(raw == null ? '' : raw).replace(/\r\n?/g, '\n');
    v = v.replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
    if (max && v.length > max) v = v.slice(0, max).trim();
    return v;
  }
  function groupTime(iso) {
    if (!iso) return '';
    var t = new Date(iso).getTime();
    if (!t || isNaN(t)) return '';
    var diff = Date.now() - t;
    if (diff < 60000) return '방금 전';
    var mins = Math.floor(diff / 60000);
    if (mins < 60) return mins + '분 전';
    var hrs = Math.floor(mins / 60);
    if (hrs < 24) return hrs + '시간 전';
    var days = Math.floor(hrs / 24);
    if (days < 7) return days + '일 전';
    var d = new Date(t);
    return (d.getMonth() + 1) + '.' + d.getDate();
  }
  function sortComments(list) {
    return (list || []).slice().sort(function (a, b) { return String(a && a.created_at || '').localeCompare(String(b && b.created_at || '')); });
  }
  function hydratePost(it) {
    var postId = String(it.id);
    var cs = (it && (it.habit_group_comments || it.comments)) || [];
    if (!Array.isArray(cs)) cs = [];
    var seen = {};
    cs.forEach(function (c) { if (c && c.id != null) seen[String(c.id)] = true; });
    localCommentsFor(postId).forEach(function (c) { if (!seen[String(c.id)]) cs.push(c); });
    it.comments = sortComments(cs);
    try { delete it.habit_group_comments; } catch (e) {}
    return it;
  }
  function shortText(s, n) {
    var v = String(s || '');
    return v.length > n ? v.slice(0, n - 1) + '…' : v;
  }
  function ensureGroupLoad() {
    var key = ui.group.filter || (S.active() ? S.active().type : 'growth');
    if (ui.group.loadedKey === key && (ui.group.loading || ui.group.loaded)) return;
    ui.group.loadedKey = key; ui.group.loading = true; ui.group.loaded = false; ui.group.offline = false;
    var url = GROUP_URL + '?select=id,group_key,nickname,message,cheers,days,streak,created_at,habit_title,success_days,habit_group_comments(id,nickname,message,created_at)&group_key=eq.' + encodeURIComponent(key) + '&order=created_at.desc&limit=20';
    fetch(url, { headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY } }).then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    }).then(function (rows) {
      if (ui.group.loadedKey !== key) return;
      ui.group.items = (Array.isArray(rows) ? rows : []).map(hydratePost);
      ui.group.loading = false; ui.group.loaded = true; ui.group.offline = false;
      render();
    }).catch(function () {
      if (ui.group.loadedKey !== key) return;
      ui.group.items = localCheers(key).map(hydratePost);
      ui.group.loading = false; ui.group.loaded = true; ui.group.offline = true;
      render();
    });
  }
  function cheerBadge(it) {
    var days = parseInt(it && it.days, 10) || 0;
    var streak = parseInt(it && it.streak, 10) || 0;
    if (streak >= 21) return '🔥 ' + streak + '일 연속';
    if (days >= 30) return '🍎 ' + days + '일 완주';
    if (days > 0) return '🌳 ' + days + '일째 실천 중';
    return '🌱 오늘 시작한 새싹';
  }
  function postBadgeHtml(it) {
    var title = String((it && it.habit_title) || '').trim();
    if (title) {
      var sd = parseInt(it.success_days, 10);
      if (!(sd >= 0)) sd = parseInt(it.days, 10) || 0;
      return '<span class="cheer-badge">🌳 ' + esc(shortText(title, 22)) + ' · 성공 ' + sd + '일째</span>';
    }
    var days = parseInt(it && it.days, 10) || 0;
    var streak = parseInt(it && it.streak, 10) || 0;
    if (!days && !streak) return '';
    return '<span class="cheer-badge">' + cheerBadge(it) + '</span>';
  }
  function viewGroupHtml() {
    if (!ui.group.filter) ui.group.filter = S.active() ? S.active().type : 'growth';
    var key = ui.group.filter;
    var chips = GROUPS.map(function (g) {
      return '<button type="button" class="group-chip' + (g.key === key ? ' is-on' : '') + '" data-action="groupFilter" data-group="' + g.key + '">' + g.label + '</button>';
    }).join('');
    var liked = cheerLikedMap();
    var items = ui.group.items || [];
    var list = ui.group.loading ? '<p class="empty center">이야기를 불러오는 중…</p>' : (items.length ? items.map(function (it) {
      var id = String(it.id);
      var open = !!ui.group.open[id];
      var comments = it.comments || [];
      var badge = postBadgeHtml(it);
      var draft = ui.group.commentDrafts[id] || '';
      var commentsHtml = comments.length ? comments.map(function (c) {
        return '<div class="comment-item"><div class="comment-head"><span class="comment-nick">' + esc(c.nickname || '익명') + '</span><span class="comment-time">' + esc(groupTime(c.created_at)) + '</span></div><p class="comment-msg">' + esc(c.message || '') + '</p></div>';
      }).join('') : '<p class="comment-empty">아직 피드백이 없어요. 첫 마음을 전해 보세요.</p>';
      return '<div class="cheer-card" data-cheer-id="' + esc(id) + '">' +
        '<div class="cheer-head"><span class="cheer-nick">' + esc(it.nickname || '익명') + '</span>' +
        '<span class="cheer-time">' + esc(groupTime(it.created_at)) + '</span></div>' +
        (badge ? '<div class="cheer-tags">' + badge + '</div>' : '') +
        '<p class="cheer-msg">' + esc(it.message || '') + '</p>' +
        '<div class="cheer-actions">' +
          '<button type="button" class="cheer-like' + (liked[id] ? ' is-on' : '') + '" data-action="likeCheer" data-id="' + esc(id) + '">👏 응원해요 <b class="num">' + (parseInt(it.cheers, 10) || 0) + '</b></button>' +
          '<button type="button" class="cheer-feedback' + (open ? ' is-on' : '') + '" data-action="toggleComments" data-id="' + esc(id) + '" aria-expanded="' + (open ? 'true' : 'false') + '">💬 피드백 <b class="num">' + comments.length + '</b><span class="caret" aria-hidden="true">▾</span></button>' +
        '</div>' +
        (open ? '<div class="cheer-comments" data-comments-for="' + esc(id) + '">' +
          '<div class="comment-list">' + commentsHtml + '</div>' +
          '<div class="comment-write"><textarea id="commentInput-' + esc(id) + '" class="field comment-input" rows="1" maxlength="300" placeholder="따뜻한 피드백을 남겨 보세요" autocomplete="off">' + esc(draft) + '</textarea>' +
          '<button type="button" class="btn btn-primary comment-submit" data-action="submitComment" data-id="' + esc(id) + '">남기기</button></div>' +
        '</div>' : '') +
      '</div>';
    }).join('') : '<p class="empty center">아직 나눈 이야기가 없어요. 첫 상황을 편하게 남겨 보세요.</p>');
    var note = ui.group.offline ? '<p class="group-offline">지금은 서버에 연결하지 못해 이 기기에만 저장·표시되고 있어요.</p>' : '';
    var h = S.active();
    var hm = h ? S.metrics(h) : null;
    var myLine = '';
    if (h) {
      myLine = '<p class="group-me">나의 습관 · <b>🌳 ' + esc(shortText(h.title || '', 18)) + ' · 성공 ' + (hm.successDays || 0) + '일째</b></p>';
    }
    var nickNow = anonNick();
    var nickRow = '<div class="group-me-row">' + myLine +
      '<button type="button" class="nick-edit" data-action="openNickEdit" aria-label="닉네임 변경 (현재 ' + esc(nickNow) + ')" title="현재 닉네임: ' + esc(nickNow) + '">닉네임 변경 ✎</button></div>';
    var draft = String(ui.group.draft || '');
    var showHabit = ui.group.showHabit !== false;
    var toggleHtml = h ? '<label class="habit-toggle" for="groupHabitToggle"><input type="checkbox" id="groupHabitToggle"' + (showHabit ? ' checked' : '') + '><span class="habit-toggle-t">내 습관·성공일수 함께 표시<em>🌳 ' + esc(shortText(h.title || '', 20)) + ' · 성공 ' + (hm.successDays || 0) + '일째</em></span></label>' : '';
    var composer = '<div class="group-compose">' +
      '<p class="compose-k">내 상황 나누기</p>' +
      '<textarea id="groupInput" class="field group-input" rows="3" maxlength="500" placeholder="요즘 잘 안 되는 점이나 오늘 시도한 작은 변화를 편하게 적어 보세요." autocomplete="off">' + esc(draft) + '</textarea>' +
      toggleHtml +
      '<div class="group-compose-foot"><span class="compose-count" id="groupCount">' + draft.length + ' / 500</span>' +
      '<button type="button" class="btn btn-primary group-submit" data-action="submitStory">상황 남기기</button></div>' +
    '</div>';
    return '<div class="page-head"><h1>이미 해내고 있는 사람들의 모임</h1><p>내 상황을 나누고, 서로에게 피드백을 남겨요.</p></div>' +
      '<div class="group-chips">' + chips + '</div>' + nickRow + note +
      '<div class="card group-card"><div class="card-head"><h2>' + groupLabel(key) + ' 잘하는 사람들</h2><span class="pill-note">이야기 ' + items.length + '개</span></div>' +
        composer +
        '<div class="group-list">' + list + '</div>' +
      '</div>';
  }

  function nickSheetHtml() {
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">모임 닉네임</p><h3>어떤 닉네임으로 남길까요?</h3>' +
      '<p class="sheet-desc">상황과 피드백에 표시되는 이름이에요. 이 기기에 저장되고 다음 글부터 바로 쓰여요.</p>' +
      '<input type="text" class="field nick-input" id="nickInput" value="' + esc(anonNick()) + '" maxlength="16" placeholder="예: 햇살맘" autocomplete="off">' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="saveNick">닉네임 저장</button></div>' +
      '<button type="button" class="sheet-link" data-action="closeSheet">닫기</button>';
  }

  /* ---------------- 열매 기부 (성장 정원) ---------------- */
  function donationSummaryHtml() {
    var total = S.totalDonated();
    var readyList = [];
    S.habits().forEach(function (x) {
      var fi = S.fruitInfo(x);
      if (fi.available > 0) readyList.push({ h: x, fi: fi });
    });
    var ready = readyList.reduce(function (n, r) { return n + r.fi.available; }, 0);
    var items = S.donationItems().slice().sort(function (a, b) { return (b.at || 0) - (a.at || 0); });
    var list = items.length ? '<div class="donate-records">' + items.slice(0, 4).map(function (d) {
      return '<div class="donate-rec"><span class="dt">' + esc(d.themeLabel) + '</span><span class="dd num">' + esc(d.date) + '</span></div>';
    }).join('') + '</div>' : '';
    var readyHtml = readyList.length ? '<div class="donate-ready">' + readyList.map(function (r) {
      return '<div class="donate-ready-row"><span class="dr-body"><span class="dr-name">' + esc(r.h.title) + '</span><span class="dr-fruit">열매 ' + r.fi.available + '개</span></span>' +
        '<button type="button" class="btn btn-butter" data-action="openDonate" data-id="' + r.h.id + '">수확하고 기부하기</button></div>';
    }).join('') + '</div>' : '';
    return '<div class="card donate-card">' +
      '<div class="card-head"><h2>열매 기부</h2>' + (ready ? '<span class="pill-note">수확 가능 ' + ready + '개</span>' : '') + '</div>' +
      readyHtml +
      '<div class="donate-total"><b class="num">' + total + '</b><span>개 기부했어요</span></div>' +
      list +
      '<p class="donate-note">' + (ready ? '꽃과 열매 단계 나무에서 열매를 수확해 기부할 수 있어요. ' : '열매는 꽃과 열매 단계(누적 30일 실천)부터 맺혀요. ') + '기부해도 나무는 그대로 자라요. 실제 단체 후원 연결은 제휴 뒤에 열려요.</p>' +
      '</div>';
  }
  function donateSheetHtml(h) {
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">열매 기부</p><h3>열매 1개를 어디에 기부할까요?</h3>' +
      '<p class="sheet-desc">「' + esc(h.title) + '」 나무에서 맺은 열매예요. 기부해도 나무는 그대로예요.</p>' +
      '<div class="choice-list">' + S.donationThemes().map(function (t) {
        return '<button type="button" class="choice" data-action="donateTo" data-id="' + h.id + '" data-theme="' + t.key + '"><span>' + esc(t.label) + '<span class="desc">' + esc(t.line) + '</span></span><span class="arrow">›</span></button>';
      }).join('') + '</div>' +
      '<p class="donate-note">지금은 앱 안에 남기는 기부 약속이에요. 실제 단체 후원금 전달은 제휴 뒤에 열려요.</p>' +
      '<button type="button" class="sheet-link" data-action="closeSheet">닫기</button>';
  }
  function donateDoneSheetHtml(res) {
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">기부 완료</p><h3>열매 1개를 기부했어요</h3>' +
      '<p class="sheet-desc">' + esc(res.record.themeLabel) + ' · ' + esc(res.record.habitTitle) + '</p>' +
      '<div class="quote-box">지금까지 기부한 열매 ' + res.total + '개</div>' +
      '<p class="donate-note">나무는 시들지 않고 다음 열매를 향해 계속 자라요.</p>' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="closeSheet">확인</button></div>';
  }

  /* ---------------- growth ---------------- */
  function calBounds(h) {
    var st = S.parseKey(h.createdAt);
    var now = S.today();
    return {
      min: new Date(st.getFullYear(), st.getMonth(), 1),
      max: new Date(now.getFullYear(), now.getMonth(), 1)
    };
  }
  function ensureCal(h) {
    var b = calBounds(h);
    if (!ui.cal) ui.cal = { y: b.max.getFullYear(), m: b.max.getMonth() };
    var cur = new Date(ui.cal.y, ui.cal.m, 1);
    if (cur > b.max) ui.cal = { y: b.max.getFullYear(), m: b.max.getMonth() };
    if (cur < b.min) ui.cal = { y: b.min.getFullYear(), m: b.min.getMonth() };
  }
  function calendarHtml(h) {
    ensureCal(h);
    var b = calBounds(h);
    var cur = new Date(ui.cal.y, ui.cal.m, 1);
    var cells = S.calendar(h, ui.cal.y, ui.cal.m);
    var tkey = todayKey();
    var grid = cells.map(function (c) {
      if (c.out) return '<span class="cal-cell out"></span>';
      var cls = 'cal-day ' + c.status + (c.key === tkey ? ' today' : '');
      return '<span class="cal-cell"><span class="' + cls + '">' + c.day + '</span></span>';
    }).join('');
    var prevDisabled = cur <= b.min ? ' disabled' : '';
    var nextDisabled = cur >= b.max ? ' disabled' : '';
    return '<div class="cal">' +
      '<div class="cal-head"><span class="cal-title num">' + ui.cal.y + '년 ' + (ui.cal.m + 1) + '월</span>' +
      '<span class="cal-nav"><button type="button" data-action="calPrev" aria-label="이전 달"' + prevDisabled + '>‹</button>' +
      '<button type="button" data-action="calNext" aria-label="다음 달"' + nextDisabled + '>›</button></span></div>' +
      '<div class="cal-dow">' + DOW.map(function (d) { return '<span>' + d + '</span>'; }).join('') + '</div>' +
      '<div class="cal-grid">' + grid + '</div>' +
      '<div class="legend"><span><i class="l-done"></i>완료</span><span><i class="l-partial"></i>최소 습관 달성</span><span><i class="l-missed"></i>미실천</span><span><i class="l-rest"></i>휴식</span><span><i class="l-none"></i>기록 없음</span></div>' +
      '</div>';
  }
  function recordTableHtml(h) {
    var m = S.metrics(h);
    var reasons = Object.keys(m.reasons).sort(function (a, b) { return m.reasons[b] - m.reasons[a]; });
    var reasonTxt = reasons.length ? reasons.slice(0, 3).map(function (k) { return reasonLabel(k) + ' ' + m.reasons[k] + '회'; }).join(' · ') : '아직 없어요';
    var hist = (h.levelHistory || []).slice().reverse();
    var histHtml = hist.length ? '<div class="history-list">' + hist.slice(0, 6).map(function (x) {
      return '<div class="history-item"><span class="dotmark"></span><span>' + esc(x.date) + ' · ' + x.from + '단계 → <b>' + x.to + '단계</b> <em style="font-style:normal;color:#9AA096">' + (x.by === 'ai' ? 'AI 제안 수락' : '직접 조정') + '</em></span></div>';
    }).join('') + '</div>' : '<p class="empty">바뀐 적 없어요.</p>';
    return '<div class="record-table">' +
      '<div class="record-row"><span class="rk">이번 주 실행률</span><span class="rv">' + m.weekRate + '% <em>' + m.weekSuccess + '/' + Math.min(7, m.elapsed) + '일</em></span></div>' +
      '<div class="record-row"><span class="rk">이번 달 실행률</span><span class="rv">' + m.monthRate + '% <em>' + m.monthSuccess + '/' + Math.min(30, m.elapsed) + '일</em></span></div>' +
      '<div class="record-row"><span class="rk">완료 / 최소 달성</span><span class="rv">' + m.doneDays + '일 / ' + m.minDays + '일</span></div>' +
      '<div class="record-row"><span class="rk">누적 실행 시간</span><span class="rv">' + fmtMinutes(m.totalMinutes) + '</span></div>' +
      '<div class="record-row"><span class="rk">다시 시작한 횟수</span><span class="rv">' + m.restarts + '번</span></div>' +
      '<div class="record-row"><span class="rk">휴식</span><span class="rv">' + m.restDays + '일</span></div>' +
      '<div class="record-row"><span class="rk">자주 막힌 이유</span><span class="rv">' + esc(reasonTxt) + '</span></div>' +
      '<div class="record-row" style="display:block"><span class="rk">난이도 변화 이력</span>' + histHtml + '</div>' +
      '</div>';
  }
  function viewGrowthHtml() {
    var h = S.active();
    if (!h) return '';
    var html = '<div class="page-head"><h1>' + S.t('growth') + '</h1><p>실패해도 나무는 작아지지 않아요.</p></div>';
    html += S.habits().length > 1 ? '<div class="mini-select">' + S.habits().map(function (x) {
      return '<button type="button" class="mini-chip' + (x.id === h.id ? ' is-active' : '') + '" data-action="pickHabit" data-id="' + x.id + '">' + esc(x.title) + '</button>';
    }).join('') + '</div>' : '';
    html += donationSummaryHtml();
    html += '<div class="card"><div class="card-head"><h2>' + S.t('records') + '</h2><span class="sub" style="margin:0">' + esc(h.title) + '</span></div>' +
      calendarHtml(h) + '</div>';
    return html;
  }

  /* ---------------- coach ---------------- */
  function aiCoachCardHtml() {
    var st = ui.coachAI;
    var head = '<div class="card-head"><h2>AI 코치 한마디</h2>' +
      (st.loading ? '<span class="tag">생성 중</span>' : '<button type="button" class="link-btn" data-action="refreshCoachAI">새로 받기</button>') + '</div>';
    var body;
    if (st.loading) body = '<p class="empty">기록을 읽고 있어요.</p>';
    else if (st.error) body = '<p class="empty">지금은 AI에 연결하지 못했어요. 아래 기기 분석은 그대로 보여요.</p>';
    else if (st.data) body = '<p class="ai-line">' + esc(st.data.line) + '</p>' +
      (st.data.nextAction ? '<div class="ai-next"><span class="k">다음 액션</span><p>' + esc(st.data.nextAction) + '</p></div>' : '');
    else body = '<p class="empty">기록을 읽고 코칭을 준비하고 있어요.</p>';
    return '<div class="card ai-card">' + head + body + '</div>';
  }
  function coachOverlayHtml() {
    var h = S.active();
    if (!h) return '';
    var st = ui.coachAI || {};
    var memo = S.coachMemo ? S.coachMemo() : { text: '', date: '' };
    var aiLine = (st.data && st.data.line) ? String(st.data.line).trim() : '';
    var value = '';
    if (ui.coachDraft != null) value = ui.coachDraft;
    else if (ui.coachPreferAI && aiLine) value = aiLine;
    else if (memo.text) value = memo.text;
    else if (aiLine) value = aiLine;
    var status = '';
    if (st.loading) status = '코치가 한마디를 생각하고 있어요…';
    else if (st.error) status = '지금은 AI 연결이 어려워요. 직접 적어도 좋아요.';
    var placeholder = st.loading && !value ? '잠시만 기다려 주세요…' : '오늘의 한마디를 적어보세요';
    return '<div class="page-overlay coach-overlay" role="dialog" aria-label="AI 코치">' +
      '<div class="ov-head"><span></span><button type="button" class="ov-close" data-action="closeCoach" aria-label="닫기">✕</button></div>' +
      '<div class="coach-simple">' +
        '<div class="coach-char" aria-hidden="true">' + COACH_CHAR + '</div>' +
        '<textarea id="coachText" class="coach-text" rows="3" maxlength="200" placeholder="' + esc(placeholder) + '">' + esc(value) + '</textarea>' +
        '<div class="coach-tools"><button type="button" class="link-btn" data-action="refreshCoachAI">✨ AI 한마디 새로 받기</button>' +
          (status ? '<span class="coach-status">' + esc(status) + '</span>' : '') + '</div>' +
        '<button type="button" class="btn btn-primary btn-game" data-action="saveCoachNote">저장하기</button>' +
        (memo.text ? '<p class="coach-saved">최근 저장' + (memo.date ? ' · ' + esc(memo.date) : '') + ' — ' + esc(memo.text) + '</p>' : '') +
      '</div></div>';
  }
  function viewCoachHtml() {
    var h = S.active();
    if (!h) return '';
    var r = S.coach(h);
    var wd = r.weekdays;
    var ordered = [1, 2, 3, 4, 5, 6, 0].map(function (i) { return wd[i]; });
    var maxBar = 100;
    var bars = ordered.map(function (w) {
      var height = Math.max(2, Math.min(maxBar, w.rate));
      var low = w.rate < 50 ? ' low' : '';
      return '<div class="bar-col"><span class="bar-val">' + (w.seen ? w.rate + '%' : '–') + '</span>' +
        '<div class="bar-track"><div class="bar-fill' + low + '" style="height:' + height + '%"></div></div>' +
        '<span class="bar-lbl">' + w.name + '</span></div>';
    }).join('');
    var d = r.difficulty;
    var reasons = Object.keys(r.reasons).sort(function (a, b) { return r.reasons[b] - r.reasons[a]; });
    var reasonHtml = reasons.length ? reasons.slice(0, 3).map(function (k) {
      return '<div class="record-row"><span class="rk">' + esc(reasonLabel(k)) + '</span><span class="rv">' + r.reasons[k] + '회</span></div>';
    }).join('') : '<p class="empty">아직 실패 이유 기록이 없어요.</p>';
    var insights = r.insights.length ? r.insights.map(function (t, i) {
      return '<div class="insight"><span class="n">' + (i + 1) + '</span><span>' + t + '</span></div>';
    }).join('') : '<p class="empty">기록이 쌓이면 제안이 나와요.</p>';
    var html = '<div class="page-head"><h1>' + S.t('coach') + '</h1><p>Gemini AI가 기록을 읽고 코칭해요.</p></div>';
    html += S.habits().length > 1 ? '<div class="mini-select">' + S.habits().map(function (x) {
      return '<button type="button" class="mini-chip' + (x.id === h.id ? ' is-active' : '') + '" data-action="pickHabit" data-id="' + x.id + '">' + esc(x.title) + '</button>';
    }).join('') + '</div>' : '';
    html += aiCoachCardHtml();
    html += '<div class="card">' +
      '<div class="card-head"><h2>' + S.t('report') + '</h2><span class="tag">기기 분석</span></div>' +
      '<p class="report-lead">' + esc(r.lead) + '</p>' +
      '<p class="sec-title">요일별 실행률</p>' +
      '<div class="bars">' + bars + '</div>' +
      '<p class="sec-title">이번 주 흐름</p>' +
      '<div style="display:flex;gap:5px;margin-top:9px">' + r.weekBars.map(function (b) {
        var color = b.rate === 100 ? 'var(--sage)' : (b.rate > 20 ? '#E7D6A6' : '#F2E9E3');
        return '<div style="flex:1;text-align:center"><div style="height:8px;border-radius:99px;background:' + color + '"></div><div class="bar-lbl" style="margin-top:5px">' + b.label + '</div></div>';
      }).join('') + '</div>' +
      '<p class="sec-title">체감 난이도</p>' +
      '<div class="diff-grid">' +
      [['아주 쉬웠어요', d.easy], ['적당했어요', d.ok], ['조금 어려웠어요', d.hard]].map(function (row) {
        return '<div class="diff-item"><span class="dk">' + row[0] + '</span><span class="dv num">' + row[1] + '</span></div>';
      }).join('') + '</div>' +
      '<p class="sec-title">자주 막힌 지점</p>' +
      '<div class="record-table" style="margin-top:4px">' + reasonHtml + '</div>' +
      '<p class="sec-title">이번 주 제안</p>' +
      '<div class="insight-list">' + insights + '</div>' +
      '</div>';
    html += '<div class="card honesty"><p><b>기록은 이 기기에만</b> 저장되고, AI 코칭은 Gemini(외부 AI)로 받아요. 서버 동기화·백그라운드 푸시는 아직 없어요.</p></div>';
    return html;
  }

  /* ---------------- AI 코치 호출 ---------------- */
  function coachContext(h) {
    var m = S.metrics(h);
    var keys = Object.keys(h.logs || {}).sort().slice(-10);
    var recent = keys.map(function (k) {
      var l = h.logs[k] || {};
      return {
        date: k,
        status: l.status || 'none',
        met: !!l.met,
        minutes: parseInt(l.minutes, 10) || 0,
        difficulty: l.difficulty || '',
        reason: l.reason || ''
      };
    });
    return {
      habit: {
        title: h.title,
        type: h.type,
        identity: h.identity,
        goal: h.goal,
        currentLevel: h.currentLevel,
        maintain: !!h.maintain,
        levels: h.levels.map(function (l) { return { label: l.label, action: l.action, when: l.when || '', where: l.where || '' }; }),
        signal: h.signal,
        minSuccess: h.minSuccess
      },
      metrics: {
        successDays: m.successDays, doneDays: m.doneDays, minDays: m.minDays,
        missedDays: m.missedDays, restDays: m.restDays,
        weekRate: m.weekRate, monthRate: m.monthRate, restarts: m.restarts,
        difficulties: m.difficulties, reasons: m.reasons
      },
      recent: recent
    };
  }
  function coachAIKey(h) {
    return h.id + ':' + Object.keys(h.logs || {}).length + ':' + todayKey();
  }
  function ensureCoachAI(h, force) {
    var st = ui.coachAI;
    var key = coachAIKey(h);
    if (st.loading) return;
    if (!force && st.key === key && (st.data || st.error)) return;
    st.key = key;
    st.loading = true;
    st.data = null;
    st.error = null;
    render();
    if (!AI) { st.loading = false; st.error = 'fail'; render(); return; }
    AI.coach(coachContext(h)).then(function (res) {
      st.loading = false;
      st.data = res;
      st.error = null;
      if (ui.coachOpen) render();
    }).catch(function () {
      st.loading = false;
      st.data = null;
      st.error = 'fail';
      if (ui.coachOpen) render();
    });
  }

  /* ---------------- onboarding / editor (3단계 습관 설계) ---------------- */
  function scrollObTop() {
    var ov = overlayRoot.querySelector('.page-overlay');
    if (ov) ov.scrollTop = 0;
  }
  function obStepsHtml() {
    var o = ui.ob;
    var segs = [1, 2, 3].map(function (n) {
      var cls = n < o.step ? 'done' : (n === o.step ? 'on' : '');
      return '<span class="ob-step-seg ' + cls + '"></span>';
    }).join('');
    return '<div class="ob-steps">' +
      '<button type="button" class="ob-step-btn" data-action="obPrev"' + (o.step === 1 ? ' hidden' : '') + '>이전</button>' +
      '<div class="ob-step-mid"><div class="ob-step-track">' + segs + '</div>' +
      '<div class="ob-step-meta"><b class="num">' + o.step + ' / 3</b></div></div>' +
      '<button type="button" class="ob-step-btn is-next" data-action="obNext"' + (o.step === 3 ? ' hidden' : '') + '>다음</button>' +
      '</div>';
  }
  function obStep1Html() {
    var ob = ui.ob;
    var busy = !!ob.busy;
    var thKey = (ob.draft && ob.draft.theme) || ob.theme || S.nextTheme(S.habits());
    /* v20261218-31: 색 선택을 1단계 맨 윗칸(진행 바 바로 아래·목표 입력칸 위)으로 옮기고,
       '내 캐릭터' 점선 박스와 '내가 되고 싶은 사람' 입력칸은 없앴습니다(정체성 문구는 설계 결과/유형 기본값을 그대로 사용).
       v20261218-32: 색 안내 문구·리드 2번째 줄·design-src 배지 알약을 걷어 내 군더더기 없이 한 줄만 남깁니다. */
    return '<div class="ob">' +
      '<div class="form-block ob-theme-top"><div class="flabel">색</div>' + themeRowHtml(thKey) + '</div>' +
      '<h1>' + (ob.editingId ? '어떤 사람이 되고 싶나요?' : '어떤 습관을<br>시작할까요?') + '</h1>' +
      '<p class="lead">목표를 구체적으로 작게 나눠야 실천하기 쉬워요.</p>' +
      '<textarea id="obGoal" class="ob-input" rows="2" placeholder="예: 매일 아침 6시 영어 공부 1시간"' + (busy ? ' readonly' : '') + '>' + esc(ob.goalText || '') + '</textarea>' +
      '<div class="chip-wrap">' + D.CHIPS.map(function (c) {
        return '<button type="button" class="chip" data-action="obChip" data-text="' + esc(c) + '"' + (busy ? ' disabled' : '') + '>' + esc(c) + '</button>';
      }).join('') + '</div>' +
      '<div class="ob-actions"><button type="button" class="btn btn-primary btn-game' + (busy ? ' is-busy' : '') + '" data-action="obDesign"' + (busy ? ' disabled' : '') + '>' +
      (busy ? 'AI가 설계하는 중…' : (ob.draft ? '✨ 다시 설계' : '✨ Gemini AI 설계')) + '</button></div>' +
      '<p class="fine">' + (busy ? '보통 5초 안에 끝나요. 연결이 안 되면 기기 안 설계로 채워요.' : '설계된 내용은 다음 단계에서 모두 고칠 수 있어요.') + '</p>' +
      '</div>';
  }
  /* v20261219-38: 2단계 입력칸은 빈칸으로 시작하고, 흐린 placeholder 예시를 보여 줍니다.
     - 언제·어디서·보상은 v34까지 쓰던 고정 가이드 문구 그대로(항상 같은 문구)
     - 행동만 AI/템플릿이 추천한 해당 습관의 행동 문구(수정·단계 시트에서는 유형별 예시)
     v20261218-37: 입력칸 빈칸 시작 + 추천 문구 흐린 예시
     v20261218-35: 위쪽 숫자·금액 입력칸(amount)은 없앴고, 단계 크기(amount·label·minutes)는
     행동 칸에 적은 숫자에서 읽습니다(store.js actionAmount). */
  var WHEN_HINT = '매일 하는 습관(일) 뒤';
  var WHERE_HINT = '한 공간 한 가지 일만';
  var REWARD_HINT = '자신을 위한 즉시적인 보상';
  function templatePlan(d, idx) {
    var cfg = D.TYPES[d && d.type] || D.TYPES.growth;
    var baseAct = '';
    try {
      var base = S.designLevels(cfg.key || (d && d.type) || 'growth', null, (d && d.goal) || '');
      if (base && base[idx]) baseAct = String(base[idx].action || '').trim();
    } catch (e) { baseAct = ''; }
    if (!baseAct) baseAct = String((cfg.actions && cfg.actions[idx]) || '').trim();
    return {
      when: WHEN_HINT,
      where: WHERE_HINT,
      action: baseAct.slice(0, 40),
      reward: REWARD_HINT
    };
  }
  /* 언제·어디서·보상 placeholder는 항상 고정 가이드 문구입니다.
     행동 placeholder만 새 습관 설계 중에는 AI/템플릿 추천값(ui.ob.hints), 수정·단계 시트에서는
     유형별 예시 문구를 돌려줍니다. */
  function planHint(d, idx) {
    var tpl = templatePlan(d, idx);
    var o = ui.ob;
    var h = (o && o.draft === d && o.hints && o.hints[idx]) || null;
    if (!h) return tpl;
    return {
      when: WHEN_HINT,
      where: WHERE_HINT,
      action: String(h.action || '').trim().slice(0, 40) || tpl.action,
      reward: REWARD_HINT
    };
  }
  function stageCardHtml(l, currentLevel, ph) {
    ph = ph || {};
    var headHint = l.level === 1 ? '2분 안에 끝나는 크기' : (l.level === 5 ? '최종 크기' : '');
    return '<div class="stage-card' + (l.level === (currentLevel || 1) ? ' is-current' : '') + '">' +
      '<div class="stage-head"><span class="stage-lv">' + l.level + '단계</span>' +
      (headHint ? '<span class="stage-hint">' + headHint + '</span>' : '') + '</div>' +
      '<div class="stage-plan">' +
        '<label class="stage-cell"><span class="sc-k">언제</span><input type="text" class="sc-input" id="fWhen' + l.level + '" value="' + esc(l.when || '') + '" maxlength="24" placeholder="' + esc(ph.when || '') + '" aria-label="' + l.level + '단계 언제" autocomplete="off"' + (l.level === 1 ? ' data-sync-prev="' + esc(l.when || '') + '"' : '') + '></label>' +
        '<label class="stage-cell"><span class="sc-k">어디서</span><input type="text" class="sc-input" id="fWhere' + l.level + '" value="' + esc(l.where || '') + '" maxlength="24" placeholder="' + esc(ph.where || '') + '" aria-label="' + l.level + '단계 어디서" autocomplete="off"' + (l.level === 1 ? ' data-sync-prev="' + esc(l.where || '') + '"' : '') + '></label>' +
      '</div>' +
      '<label class="stage-cell stage-act"><span class="sc-k">행동</span><input type="text" class="sc-input" id="fAct' + l.level + '" value="' + esc(l.action || '') + '" maxlength="40" placeholder="' + esc(ph.action || '') + '" aria-label="' + l.level + '단계 행동" autocomplete="off"></label>' +
      '<label class="stage-cell stage-reward"><span class="sc-k sc-k-reward">🎁 보상</span><input type="text" class="sc-input" id="fReward' + l.level + '" value="' + esc(l.reward || '') + '" maxlength="40" placeholder="' + esc(ph.reward || '') + '" aria-label="' + l.level + '단계 보상" autocomplete="off"></label>' +
      '</div>';
  }
  /* 습관 수정 시에는 이미 열려 있는 레벨(잠기지 않은 레벨)까지 탭으로 오갑니다.
     처음 설계할 때는 LV.1 하나만 정하고, LV.2~5는 레벨 업할 때 하나씩 정합니다. */
  function obEditMaxLevel(d) {
    var n = 1;
    for (var i = 0; i < 5; i++) if (d.levels[i] && !d.levels[i].locked) n = i + 1;
    return n;
  }
  function obMaxStage(o) {
    if (!o || !o.draft) return 1;
    return o.editingId ? obEditMaxLevel(o.draft) : 1;
  }
  function obStep2Html() {
    var o = ui.ob, d = o.draft;
    if (!d) return obStep1Html();
    var editing = !!o.editingId;
    var maxTab = obMaxStage(o);
    var cur = Math.min(maxTab, Math.max(1, parseInt(o.stageLevel, 10) || 1));
    o.stageLevel = cur;
    var tabs = '';
    if (editing && maxTab > 1) {
      for (var i = 1; i <= maxTab; i++) {
        var cls = i === cur ? 'is-current' : (i < cur ? 'is-done' : '');
        tabs += '<button type="button" role="tab" aria-selected="' + (i === cur ? 'true' : 'false') + '" class="stage-tab ' + cls + '" data-action="obStage" data-level="' + i + '">' + i + '단계</button>';
      }
      tabs = '<div class="stage-tabs" role="tablist" aria-label="단계 선택">' + tabs + '</div>';
    }
    var l = d.levels[cur - 1];
    /* v20261218-35: 큰 제목('퀘스트 코스를 수정해요' / '1단계 퀘스트를 정해요')을 빼고 안내 두 줄이 바로 오게 합니다. */
    return '<div class="ob">' +
      '<p class="lead">작은 성공들로 스스로에게 증명해보세요.<br><b>언제 · 어디서 · 어떤 행동</b>을 할지 구체적으로 적어보세요.</p>' +
      tabs +
      '<div class="stage-path">' + stageCardHtml(l, d.currentLevel || 1, planHint(d, cur - 1)) + '</div>' +
      (cur === 1 ? twoMinRuleHtml(d.type) : '') + '</div>';
  }
  /* 《아주 작은 습관의 힘》 '2분 규칙'과 현재 설계 중인 습관 종류(d.type)에 맞는 5단계 예시 — 1단계(LV.1) 설정 화면에만 보여 줍니다.
     v20261218-31: 어떤 습관을 골라도 '일찍 일어난다'만 보이던 고정 예시를 11종 유형별 제목·행동으로 바꿉니다. */
  var TWO_MIN_DEGS = ['무척 쉬움', '쉬움', '중간', '어려움', '무척 어려움'];
  function twoMinExample(type) {
    var key = D.TYPES[type] ? type : 'growth';
    var cfg = D.TYPES[key];
    var acts = (cfg.actions || []).slice(0, 5);
    while (acts.length < 5) acts.push('');
    return {
      title: cfg.ruleTitle || cfg.label,
      steps: acts.map(function (text, i) {
        return { lv: (i + 1) + '단계', deg: TWO_MIN_DEGS[i], text: text };
      })
    };
  }
  function twoMinRuleHtml(type) {
    var ex = twoMinExample(type);
    var steps = ex.steps.map(function (s, i) {
      return '<li class="rule5-step' + (i === 0 ? ' is-now' : '') + '">' +
        '<span class="rule5-lv">' + s.lv + '</span>' +
        '<span class="rule5-text">' + esc(s.text) + '</span>' +
        '<span class="rule5-deg">' + s.deg + '</span></li>';
    }).join('');
    return '<div class="rule2" aria-label="2분 규칙">' +
      '<div class="rule2-head"><span class="rule2-badge">2분 규칙</span>' +
      '<p class="rule2-quote">새로운 습관을 시작할 때, 그 일을 <b>2분 이하</b>로 해라.</p></div>' +
      '<p class="rule2-hint">지금 정하는 1단계가 첫 단계, <b>무척 쉬움</b>이에요.<br>작은 시작이 5단계까지 이어져요.</p>' +
      '<div class="rule5" aria-label="' + esc(ex.title) + ' 5단계 예시">' +
        '<div class="rule5-title"><span class="rule5-kicker">예시</span>' + esc(ex.title) + '</div>' +
        '<ol class="rule5-list">' + steps + '</ol>' +
      '</div></div>';
  }
  var ENV_GUIDE = '어떤 습관을 삶의 큰 부분으로 만들고 싶다면 그와 관련된 신호를 자주 인지할 수 있는 환경을 만드세요.';
  function envListOf(d) {
    var cfg = D.TYPES[d.type] || D.TYPES.growth;
    var tpl = cfg.envs || [];
    var src = (Array.isArray(d.envs) && d.envs.length) ? d.envs : tpl;
    var out = [];
    for (var i = 0; i < 3; i++) out.push(String(src[i] || tpl[i] || '').trim());
    return out;
  }
  function envCheckedOf(d) {
    var envs = envListOf(d);
    var ck = Array.isArray(d.envChecked) ? d.envChecked : [];
    return envs.map(function (_, i) { return ck[i] === undefined ? true : !!ck[i]; });
  }
  function envBlockHtml(d) {
    var envs = envListOf(d), cks = envCheckedOf(d);
    var rows = envs.map(function (t, i) {
      var on = cks[i];
      return '<div class="env-item' + (on ? ' is-on' : '') + '">' +
        '<input type="checkbox" class="env-cb" id="envCb' + i + '" data-env="' + i + '"' + (on ? ' checked' : '') + '>' +
        '<label class="env-box" for="envCb' + i + '">' + CHECK + '</label>' +
        '<input type="text" class="env-input" id="fEnv' + (i + 1) + '" value="' + esc(t) + '" maxlength="60" placeholder="환경 세팅 예시" aria-label="환경 세팅 ' + (i + 1) + '" autocomplete="off">' +
        '</div>';
    }).join('');
    return '<div class="form-block env-block"><div class="flabel">환경 세팅</div>' +
      '<p class="fhint env-guide">' + ENV_GUIDE + '</p>' +
      '<div class="env-list">' + rows + '</div></div>';
  }
  function obStep3Html() {
    var o = ui.ob, d = o.draft;
    if (!d) return obStep1Html();
    return '<div class="ob">' +
      '<h1 class="ob-h1-one">환경과 최종 목표를 정해요</h1>' +
      '<p class="lead">최소 성공 기준 (1단계)은 1단계 행동으로 자동 설정돼요.<br>환경 세팅 3개와 최종 목표만 정하면 돼요.</p>' +
      envBlockHtml(d) +
      '<div class="form-block"><div class="flabel">최종 목표</div>' +
      '<p class="fhint">이 코스의 끝에서 도달할 목표</p>' +
      '<input type="text" class="field" id="fGoal" value="' + esc(d.goal) + '"></div>' +
      '<div class="ob-actions"><button type="button" class="btn btn-primary btn-game" data-action="obSave">' +
      (o.editingId ? '저장하기' : esc(S.t('questStart'))) + '</button></div>' +
      (o.editingId ? '<div class="ob-actions"><button type="button" class="btn btn-quiet danger" data-action="deleteHabit" data-id="' + d.id + '">이 습관 삭제</button></div>' : '') +
      '</div>';
  }

  /* '내가 되고 싶은 사람' 입력칸이 없어도(v20261218-31) 저장·진행이 막히지 않도록
     draft.identity가 비어 있으면 유형 기본 정체성 문장으로 자동 채웁니다. */
  function ensureIdentity(d) {
    if (!d) return '';
    var cur = String(d.identity || '').replace(/\s+/g, ' ').trim().replace(/[.。]\s*$/, '').trim();
    if (cur) { d.identity = cur; return cur; }
    var cfg = D.TYPES[d.type] || D.TYPES.growth;
    d.identity = String(cfg.identity || '나는 매일 조금씩 성장하는 사람이다');
    return d.identity;
  }
  /* 단계별 입력을 draft 로 모읍니다. (다른 단계로 넘어가도 값이 남도록) */
  function collectStep1() {
    var o = ui.ob;
    if (!o) return false;
    var g = val('obGoal');
    if (g) o.goalText = g;
    /* 수정 화면에서는 1단계 목표 입력칸을 고치면 draft.goal도 함께 바뀝니다. (v20261218-31) */
    if (o.editingId && o.draft && g) o.draft.goal = g;
    if (o.draft) ensureIdentity(o.draft);
    return !!o.draft;
  }
  /* 입력칸 값(trim)이 비어 있으면 칸에 보이는 placeholder 문구를 fallback으로 돌려줍니다.
     입력칸이 없는 단계(잠긴 추천 단계·다른 탭)는 이전 저장값을 그대로 씁니다. (v20261222-42) */
  function fieldTextOrPlaceholder(el, prevValue, maxLen) {
    var v = el ? String(el.value || '') : String(prevValue || '');
    v = v.replace(/\s+/g, ' ').trim();
    if (el && !v) v = String(el.getAttribute('placeholder') || '').replace(/\s+/g, ' ').trim();
    return maxLen ? v.slice(0, maxLen) : v;
  }
  function readLevels(d) {
    var unit = d.levels[0].unit;
    var mins = (D.TYPES[d.type] || {}).mins || [];
    var levels = [], bad = 0, badPart = '';
    for (var i = 1; i <= 5; i++) {
      var actEl = document.getElementById('fAct' + i);
      var rewardEl = document.getElementById('fReward' + i);
      var whenEl = document.getElementById('fWhen' + i);
      var whereEl = document.getElementById('fWhere' + i);
      var prev = d.levels[i - 1] || {};
      var locked = i > 1 && !!prev.locked;
      /* v20261218-37: 입력칸이 있는 단계는 칸에 적힌 값 그대로(빈칸이면 빈칸)를 씁니다.
         입력칸이 없는 단계(잠긴 추천 단계·다른 탭)는 이전 저장값/추천값을 그대로 둡니다. */
      /* v20261222-42: 입력칸을 비워 둔 채 다음·저장을 누르면 그 칸에 보이던 흐린 예시(placeholder) 값을 그대로 씁니다. */
      var act = fieldTextOrPlaceholder(actEl, prev.action, 40);
      var reward = fieldTextOrPlaceholder(rewardEl, prev.reward, 40);
      var when = fieldTextOrPlaceholder(whenEl, prev.when, 24);
      var where = fieldTextOrPlaceholder(whereEl, prev.where, 24);
      if (!locked && (!act || !when || !where) && !bad) {
        bad = i;
        badPart = (!when && !where) ? '언제·어디서' : (!when ? '언제' : (!where ? '어디서' : '행동'));
      }
      /* 크기 입력칸이 없어졌으므로(v20261218-35) 행동 칸에 적은 숫자에서 단계 크기를 읽습니다.
         숫자가 없으면 이전 크기를 그대로 두고, 기상은 행동에 적힌 숫자와 무관해 기존 크기를 유지합니다. */
      var prevAmt = (prev.amount > 0 ? parseInt(prev.amount, 10) : 1) || 1;
      var amount = (d.type === 'wake') ? prevAmt : S.actionAmount(act, unit, prevAmt);
      var minutes = (typeof mins[i - 1] === 'number') ? mins[i - 1]
        : (unit === '분' ? amount : (unit === '페이지' ? Math.max(2, Math.round(amount * 1.5)) : (prev.minutes || 2)));
      levels.push({
        level: i, amount: amount, unit: unit,
        label: S.levelLabel(amount, unit),
        minutes: minutes, action: act, reward: reward,
        when: when, where: where, locked: locked
      });
    }
    return { levels: levels, bad: bad, badPart: badPart };
  }
  function collectStep2(strict) {
    var o = ui.ob;
    if (!o || !o.draft) return true;
    var res = readLevels(o.draft);
    o.draft.levels = res.levels;
    /* 최소 성공 기준은 항상 1단계(LV.1) 행동으로 자동 동기화합니다. (v20261218-31) */
    var lv1Act = String((o.draft.levels[0] && o.draft.levels[0].action) || '').trim();
    if (lv1Act) o.draft.minSuccess = lv1Act;
    if (strict && res.bad) {
      toast('흐린 예시를 참고해 ' + res.bad + '단계의 ' + (res.badPart || '내용') + ' 칸에 직접 적어 주세요.');
      return false;
    }
    return true;
  }
  function collectStep3() {
    var o = ui.ob;
    if (!o || !o.draft) return;
    var g = val('fGoal');
    if (g) o.draft.goal = g;
    /* 최소 성공 기준은 1단계(LV.1) 행동으로 자동 설정합니다. (v20261218-31) */
    var lv1Act = String((o.draft.levels[0] && o.draft.levels[0].action) || '').trim();
    if (lv1Act) o.draft.minSuccess = lv1Act;
    var envs = [], envChecked = [];
    for (var i = 1; i <= 3; i++) {
      var el = document.getElementById('fEnv' + i);
      var cb = document.getElementById('envCb' + (i - 1));
      var prevText = (o.draft.envs && o.draft.envs[i - 1]) || '';
      envs.push(el ? String(el.value).replace(/\s+/g, ' ').trim() : prevText);
      envChecked.push(cb ? !!cb.checked : true);
    }
    if (envs.some(function (x) { return !!x; })) {
      o.draft.envs = envs;
      o.draft.envChecked = envChecked;
    }
  }
  function collectCurrentStep(strict) {
    var o = ui.ob;
    if (!o) return false;
    if (o.step === 1) return collectStep1();
    if (o.step === 2) return collectStep2(strict);
    collectStep3();
    return true;
  }
  function obHtml() {
    var o = ui.ob;
    var editing = !!o.editingId;
    var canClose = S.habits().length > 0 && !o.busy;
    return '<div class="page-overlay ob-overlay" role="dialog" aria-label="' + (editing ? '습관 수정' : '습관 설계') + '">' +
      '<div class="ov-head"><span></span>' +
      (canClose ? '<button type="button" class="ov-close" data-action="closeOb" aria-label="닫기">✕</button>' : '') + '</div>' +
      obStepsHtml() +
      (o.step === 1 ? obStep1Html() : (o.step === 2 ? obStep2Html() : obStep3Html())) +
      '</div>';
  }

  /* ---------------- settings ---------------- */
  function aiStatusText() {
    var st = AI ? AI.status() : { ok: null };
    if (st.ok === true) return '마지막 요청 성공 · 목표 설계와 코칭을 Gemini가 맡아요.';
    if (st.ok === false) return '지금은 연결이 안 돼 기기 안 규칙으로 설계·분석해요.';
    return '목표를 설계할 때 Gemini로 연결해요.';
  }
  function settingsHtml() {
    var st = S.get();
    var cur = S.active();
    var habitRows = cur ? [cur].map(function (h) {
      var m = S.metrics(h);
      return '<div class="habit-row">' +
        '<span class="hdot" style="background:' + (S.themeOf(h.theme).vars['--sage'] || (D.TYPES[h.type] || D.TYPES.growth).tone) + '"></span>' +
        '<span class="hname">' + esc(h.title) + '</span>' +
        '<span class="hmeta">' + h.currentLevel + '단계 · ' + m.successDays + '일</span>' +
        '<button type="button" class="hedit" data-action="editHabit" data-id="' + h.id + '">수정</button>' +
        '</div>';
    }).join('') : '';
    var perm = ('Notification' in window) ? Notification.permission : 'unsupported';
    var permText = perm === 'granted' ? '허용됨' : (perm === 'denied' ? '차단됨' : (perm === 'unsupported' ? '지원 안 함' : '아직 요청 안 함'));
    return '<div class="page-overlay" role="dialog" aria-label="설정">' +
      '<div class="ov-head"><h1>' + S.t('settings') + '</h1><button type="button" class="ov-close" data-action="closeSettings" aria-label="닫기">✕</button></div>' +
      '<div class="ov-brand">' + D.APP.name + ' · ' + D.APP.slogan + '</div>' +

      '<div class="set-section"><div class="set-title">습관</div><div class="set-card">' +
      (habitRows || '<div class="set-row"><span class="rk">아직 습관이 없어요</span></div>') +
      '<button type="button" class="set-btn" data-action="resetHabit">🌱 이 습관 초기화하고 새로 만들기 <span class="arrow">›</span></button>' +
      '</div></div>' +

      '<div class="set-section"><div class="set-title">전날 밤 준비</div><div class="set-card">' +
      '<label class="set-row row-toggle" for="evEnabled"><span class="rk">준비 체크리스트</span>' +
      '<span class="rv"><span class="switch"><input type="checkbox" id="evEnabled"' + (st.evening.enabled ? ' checked' : '') + ' aria-label="전날 밤 준비 사용"><span class="track"></span><span class="knob"></span></span></span></label>' +
      '<div class="set-row"><span class="rk">알림 시간<small>앱이 열려 있을 때만</small></span>' +
      '<span class="rv"><input type="time" class="time-input" id="evTime" value="' + esc(st.evening.time || '21:00') + '"></span></div>' +
      '<div class="set-row"><span class="rk">알림 권한</span>' +
      '<span class="rv">' + permText + (perm === 'default' ? ' <button type="button" class="link-btn" data-action="reqNotif">요청</button>' : '') + '</span></div>' +
      '<button type="button" class="set-btn" data-action="openPrepNow">지금 체크리스트 열기 <span class="arrow">›</span></button>' +
      '</div></div>' +

      '<div class="set-section"><div class="set-title">데이터</div><div class="set-card">' +
      '<button type="button" class="set-btn" data-action="exportData">JSON으로 백업하기 <span class="arrow">↓</span></button>' +
      '<button type="button" class="set-btn" data-action="importData">JSON 백업 복원하기 <span class="arrow">↑</span></button>' +
      '<button type="button" class="set-btn danger" data-action="resetData">모든 기록 지우기 <span class="arrow">›</span></button>' +
      '<div class="set-note">이 브라우저에만 저장돼요. 백업 파일을 따로 보관해 주세요.</div>' +
      '</div></div>' +

      '<div class="set-section"><div class="set-title">지원 현황</div><div class="set-card">' +
      '<div class="unsupported"><span class="badge">미지원</span><span class="x"><b>서버 동기화 · 로그인</b><span class="d">JSON 백업으로만 옮길 수 있어요.</span></span></div>' +
      '<div class="supported"><span class="badge">연결</span><span class="x"><b>Gemini AI 목표 설계 · 코칭</b><span class="d">' + esc(aiStatusText()) + '</span></span></div>' +
      '<div class="unsupported"><span class="badge">미지원</span><span class="x"><b>백그라운드 푸시 알림</b><span class="d">알림은 앱이 열려 있을 때만 울려요.</span></span></div>' +
      '</div></div>' +

      '<div class="set-section"><div class="set-title">정보</div><div class="set-card">' +
      '<div class="set-row"><span class="rk">버전</span><span class="rv num">' + D.APP.version + '</span></div>' +
      '<div class="set-row"><span class="rk">설계 원리</span><span class="rv">아주 작은 습관 · 정체성 기반</span></div>' +
      '</div></div>' +
      '<input type="file" id="importFile" accept="application/json,.json" hidden>' +
      '<p class="empty center" style="margin-top:22px">' + D.APP.name + ' · ' + D.APP.slogan + '</p>' +
      '</div>';
  }

  /* ---------------- sheets ---------------- */
  function openSheet(inner) {
    if (ui.closeTimer) { clearTimeout(ui.closeTimer); ui.closeTimer = null; }
    sheetRoot.innerHTML = '<div class="sheet-wrap"><div class="sheet" role="dialog" aria-modal="true">' + inner + '</div></div>';
    var sheet = sheetRoot.querySelector('.sheet');
    scrim.hidden = false;
    sheetRoot.style.pointerEvents = 'auto';
    document.body.style.overflow = 'hidden';
    requestAnimationFrame(function () {
      if (sheet) sheet.classList.add('is-on');
      scrim.classList.add('is-on');
    });
  }
  function closeSheet() {
    var sheet = sheetRoot.querySelector('.sheet');
    if (!sheet) return;
    sheet.classList.remove('is-on');
    scrim.classList.remove('is-on');
    ui.closeTimer = setTimeout(function () {
      sheetRoot.innerHTML = '';
      scrim.hidden = true;
      sheetRoot.style.pointerEvents = 'none';
      document.body.style.overflow = '';
      ui.closeTimer = null;
    }, 260);
  }
  function recordSheetHtml() {
    var h = S.active() || {};
    var levels = Array.isArray(h.levels) ? h.levels : [];
    var lv = levels[(parseInt(h.currentLevel, 10) || 1) - 1] || {};
    /* v20261219-39: '오늘은 어땠어요?' 선택지 아래에는 행동 문구만 보여 줍니다(예: '하루 1,000원 저축하기').
       단계 크기 라벨(lv.label, 예: '1,000원')은 행동이 비어 있을 때만 대신 씁니다. */
    var descText = String(lv.action == null ? '' : lv.action).trim() || String(lv.label == null ? '' : lv.label).trim();
    var desc = descText ? esc(descText) : '';
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">오늘의 기록</p><h3>오늘은 어땠어요?</h3>' +
      '<p class="sheet-desc">그대로 남기면 내일 난이도를 맞춰 드려요.</p>' +
      '<div class="choice-list">' +
      '<button type="button" class="choice" data-action="pickDone"><span>' + S.t('done') + (desc ? '<span class="desc">' + desc + '</span>' : '') + '</span><span class="arrow">›</span></button>' +
      '<button type="button" class="choice" data-action="pickPartial"><span>' + S.t('partial') + '<span class="desc">최소 기준만</span></span><span class="arrow">›</span></button>' +
      '<button type="button" class="choice" data-action="pickMissed"><span>' + S.t('missed') + '<span class="desc">이유 남기기</span></span><span class="arrow">›</span></button>' +
      '</div><button type="button" class="sheet-link" data-action="closeSheet">닫기</button>';
  }
  function difficultySheetHtml() {
    var h = S.active();
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">체감 난이도</p><h3>오늘은 어땠어요?</h3>' +
      '<p class="sheet-desc">어렵다고 느끼면 낮추고, 쉬우면 올리는 제안을 드려요.</p>' +
      '<div class="choice-list">' + D.DIFFICULTY.map(function (d) {
        return '<button type="button" class="choice" data-action="pickDifficulty" data-value="' + d.key + '"><span>' + d.label + '<span class="desc">' + d.desc + '</span></span><span class="arrow">›</span></button>';
      }).join('') + '</div><button type="button" class="sheet-link" data-action="closeSheet">건너뛰기</button>';
  }
  function partialSheetHtml() {
    var h = S.active() || {};
    var levels = Array.isArray(h.levels) ? h.levels : [];
    var lv = levels[(parseInt(h.currentLevel, 10) || 1) - 1] || {};
    var lvMinutes = Math.max(1, parseInt(lv.minutes, 10) || 2);
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">조금 했어요</p><h3>어디까지 했나요?</h3>' +
      '<p class="sheet-desc">최소 기준을 채우면 오늘은 성공이에요.</p>' +
      '<label class="min-check"><input type="checkbox" id="partialMet"><span class="box">' + CHECK + '</span>' +
      '<span class="txt"><b>최소 성공 기준 (1단계)</b>' + esc(h.minSuccess) + '</span></label>' +
      '<div class="minute-row"><label for="partialMin">실제 실행 시간</label><div class="minute-field">' +
      '<input type="number" id="partialMin" min="1" max="600" inputmode="numeric" value="' + lvMinutes + '"><span class="unit">분</span></div></div>' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="savePartial">기록 저장</button></div>';
  }
  function missedSheetHtml() {
    var h = S.active() || {};
    /* 어제도 성공 기록이 없었으면 오늘까지 두 번 거르는 셈이라 경고를 더 강하게 보여 줍니다. */
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">이유</p><h3>오늘은 왜 못 했을까요?</h3>' +
      '<p class="sheet-desc">이유를 고르면 해결책과 조정 버튼이 나와요.</p>' +
      (twoDaySkipped(h) ? skipWarnHtml(yesterdayMissed(h)) : '') +
      '<div class="reason-grid">' + D.REASONS.map(function (r) {
        return '<button type="button" class="reason" data-action="pickReason" data-key="' + r.key + '">' + r.label + '</button>';
      }).join('') + '</div>' +
      '<button type="button" class="sheet-link" data-action="recordRest">오늘은 쉬어가기로 했어요 (휴식 기록)</button>';
  }
  function etcReasonSheetHtml() {
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">이유</p><h3>어떤 이유였나요?</h3>' +
      '<p class="sheet-desc">다음 설계에 반영할게요.</p>' +
      '<textarea id="etcReason" class="field" rows="3" placeholder="예: 아이가 아파서 하루가 정신없이 지나갔어요"></textarea>' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="saveEtcReason">기록하고 해결책 보기</button></div>';
  }
  function solutionSheetHtml(label, solution) {
    var h = S.active();
    var canLower = h.currentLevel > 1;
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">실패 원인 분석</p><h3>' + esc(label) + '</h3>' +
      /* v20261219-41: 실패 원인 분석 시트에서는 두 번 거르기 경고 박스를 보여 주지 않습니다. */
      '<div class="quote-box">“실패한 것이 아니라 나에게 맞는 방법을 찾고 있어요.”</div>' +
      '<div class="solution"><span class="k">이렇게 해보세요</span><p>' + esc(solution) + '</p></div>' +
      '<div class="fix-btns">' +
      '<button type="button" class="btn btn-ghost" data-action="fixLevel"' + (canLower ? '' : ' disabled') + '>' + (canLower ? '습관 크기 한 단계 낮추기' : '이미 가장 작은 단계예요') + '</button>' +
      '<button type="button" class="btn btn-ghost" data-action="fixSignal">언제·어디서 바꾸기</button>' +
      '<button type="button" class="btn btn-ghost" data-action="fixMin">최소 성공 기준 (1단계) 바꾸기</button>' +
      '</div>' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="closeSheet">알겠어요</button></div>';
  }
  function habitSheetHtml(h) {
    var m = S.metrics(h);
    var st = S.stage(h);
    var fi = S.fruitInfo(h);
    var lv = h.levels[h.currentLevel - 1];
    var fruitLine = fi.stage >= 4
      ? '기부 ' + fi.donated + '개 · 수확 가능 ' + fi.available + '개'
      : '실천 ' + fi.nextIn + '일 더 하면 맺혀요';
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">' + (D.TYPES[h.type] || D.TYPES.growth).tree + '</p><h3>' + esc(h.title) + '</h3>' +
      '<p class="sheet-desc">' + esc(h.identity) + '</p>' +
      '<div class="record-table">' +
      '<div class="record-row"><span class="rk">나무 단계</span><span class="rv">' + st.name + '</span></div>' +
      '<div class="record-row"><span class="rk">누적 실천</span><span class="rv">' + m.successDays + '일 · ' + fmtMinutes(m.totalMinutes) + '</span></div>' +
      '<div class="record-row"><span class="rk">이번 주 실행률</span><span class="rv">' + m.weekRate + '%</span></div>' +
      '<div class="record-row"><span class="rk">현재 단계</span><span class="rv">' + h.currentLevel + '단계 · ' + esc(lv.label) + '</span></div>' +
      '<div class="record-row"><span class="rk">최소 달성</span><span class="rv">' + m.minDays + '일</span></div>' +
      '<div class="record-row"><span class="rk">열매</span><span class="rv">' + fruitLine + '</span></div>' +
      '</div>' +
      '<div class="sheet-foot">' +
      (fi.available > 0 ? '<button type="button" class="btn btn-butter" data-action="openDonate" data-id="' + h.id + '">열매 수확하고 기부하기</button>' : '') +
      '<button type="button" class="btn btn-primary" data-action="openHabitRecords" data-id="' + h.id + '">성장 기록 보기</button>' +
      '<button type="button" class="btn btn-ghost" data-action="editHabit" data-id="' + h.id + '">습관 수정</button>' +
      '</div>';
  }
  function todayRecordSheetHtml() {
    var h = S.active();
    var log = S.logOf(h.id, todayKey());
    if (!log) return recordSheetHtml();
    /* 체감 난이도는 더 이상 묻지 않으므로(v20261218-29) 시트에도 `상태 · 레벨 · 실행 시간 · 🎁 보상(성공 시) · 이유(미실천 시)`만 보여 줍니다. */
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">오늘 기록</p><h3>' + dateLabel(S.today()) + '</h3>' +
      '<div class="record-table">' +
      '<div class="record-row"><span class="rk">상태</span><span class="rv">' + (log.status === 'done' ? '완료' : log.status === 'partial' ? (log.met ? '최소 습관 달성' : '조금 함') : log.status === 'rest' ? '휴식' : '미실천') + '</span></div>' +
      '<div class="record-row"><span class="rk">단계</span><span class="rv">' + (log.level || h.currentLevel) + '단계</span></div>' +
      '<div class="record-row"><span class="rk">실행 시간</span><span class="rv">' + (log.minutes || 0) + '분</span></div>' +
      (S.isSuccess(log) && rewardOf(h, log.level || h.currentLevel) ? '<div class="record-row"><span class="rk">🎁 보상</span><span class="rv">' + esc(rewardOf(h, log.level || h.currentLevel)) + '</span></div>' : '') +
      (log.status === 'missed' && log.reason ? '<div class="record-row"><span class="rk">이유</span><span class="rv">' + esc(log.reason) + '</span></div>' : '') +
      '</div><div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="openRecord">다시 기록하기</button></div>';
  }
  /* 레벨 업 시 다음 레벨(LV.2~5)의 행동을 정하는 시트.
     이전 레벨의 언제·어디서와 AI/템플릿 추천 행동·보상을 미리 채워 둡니다. */
  function levelSetupSheetHtml(h, to) {
    var prev = h.levels[h.currentLevel - 1] || {};
    var tgt = h.levels[to - 1] || {};
    var when = String(prev.when || tgt.when || '').trim();
    var where = String(prev.where || tgt.where || '').trim();
    /* v20261218-37: 칸을 비워도 흐린 예시(placeholder)가 보이도록 유지합니다.
       v20261219-38: 언제·어디서는 고정 가이드 문구, 행동은 해당 단계 추천 행동. */
    var ph = planHint(h, to - 1);
    if (tgt.action) ph.action = String(tgt.action).trim().slice(0, 40);
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">단계 올리기 · ' + to + '단계</p><h3>' + to + '단계를 정해요</h3>' +
      '<p class="sheet-desc">' + h.currentLevel + '단계를 해냈어요. 다음 단계는 이렇게 이어가요' + (tgt.label ? ' · 추천 크기 ' + esc(tgt.label) : '') + '</p>' +
      '<div class="stage-plan lv-setup-plan">' +
        '<label class="stage-cell"><span class="sc-k">언제</span><input type="text" class="sc-input" id="lvWhen" value="' + esc(when) + '" maxlength="24" placeholder="' + esc(ph.when) + '" aria-label="' + to + '단계 언제" autocomplete="off"></label>' +
        '<label class="stage-cell"><span class="sc-k">어디서</span><input type="text" class="sc-input" id="lvWhere" value="' + esc(where) + '" maxlength="24" placeholder="' + esc(ph.where) + '" aria-label="' + to + '단계 어디서" autocomplete="off"></label>' +
      '</div>' +
      '<label class="stage-cell stage-act"><span class="sc-k">행동</span><input type="text" class="sc-input" id="lvAction" value="' + esc(tgt.action || '') + '" maxlength="40" placeholder="' + esc(ph.action) + '" aria-label="' + to + '단계 행동" autocomplete="off"></label>' +
      '<label class="stage-cell stage-reward"><span class="sc-k sc-k-reward">🎁 보상</span><input type="text" class="sc-input" id="lvReward" value="' + esc(tgt.reward || '') + '" maxlength="40" placeholder="' + esc(ph.reward) + '" aria-label="' + to + '단계 보상" autocomplete="off"></label>' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="saveLevelSetup" data-level="' + to + '">' + to + '단계 시작하기</button></div>' +
      '<button type="button" class="sheet-link" data-action="closeSheet">나중에 정할게요</button>';
  }
  function confirmSheetHtml(title, desc, okLabel, danger) {
    return '<div class="sheet-grip"></div><h3>' + esc(title) + '</h3><p class="sheet-desc">' + esc(desc) + '</p>' +
      '<div class="sheet-foot"><button type="button" class="btn ' + (danger ? 'btn-butter' : 'btn-primary') + '" data-action="confirmOk">' + esc(okLabel) + '</button>' +
      '<button type="button" class="btn btn-quiet" data-action="confirmCancel">취소</button></div>';
  }
  function askConfirm(title, desc, okLabel, danger, fn) {
    ui.confirm = fn;
    openSheet(confirmShetHtmlCompat(title, desc, okLabel, danger));
  }
  function confirmShetHtmlCompat(t, d, ok, danger) { return confirmSheetHtml(t, d, ok, danger); }

  /* ---------------- 클리어 연출 (도장 · 플로팅 문구 · 반짝임 · 게이지) ---------------- */
  function playClearFx(h, beforeXp, opts) {
    opts = opts || {};
    var afterXp = S.xpOf(h);
    var gain = Math.max(0, afterXp - beforeXp);
    var card = document.getElementById('questCard');
    var msg = opts.toast || '작은 성공!';
    toast(msg);
    if (!card) { render(); return; }
    card.classList.add('is-clearing');
    var layer = document.createElement('div');
    layer.className = 'fx-layer';
    card.appendChild(layer);
    var stamp = document.createElement('span');
    stamp.className = 'quest-stamp is-pop';
    stamp.textContent = 'CLEAR!';
    layer.appendChild(stamp);
    var floatTxt = opts.floatText !== undefined ? opts.floatText : '작은 성공!';
    if (gain > 0 && floatTxt) {
      var f = document.createElement('span');
      f.className = 'fx-float';
      f.textContent = floatTxt;
      layer.appendChild(f);
    }
    var fxReward = rewardOf(h, h.currentLevel);
    /* 선물상자 연출이 뒤따르는 경우에는 보상 알약을 띄우지 않습니다(같은 보상이 두 번 보이지 않도록). */
    if (fxReward && !opts.giftFollow) {
      var rf = document.createElement('span');
      rf.className = 'reward-float';
      rf.textContent = '🎁 보상: ' + fxReward;
      layer.appendChild(rf);
    }
    var glyphs = ['✦', '✧', '★'];
    for (var i = 0; i < 10; i++) {
      var s = document.createElement('i');
      s.className = 'spark';
      s.textContent = glyphs[i % 3];
      var ang = (Math.PI * 2 * i) / 10 + (i % 3) * 0.2;
      var dist = 40 + (i % 4) * 14;
      s.style.setProperty('--dx', Math.round(Math.cos(ang) * dist) + 'px');
      s.style.setProperty('--dy', Math.round(Math.sin(ang) * dist - 34) + 'px');
      s.style.animationDelay = ((i % 5) * 26) + 'ms';
      s.style.color = i % 3 === 0 ? 'var(--butter)' : (i % 3 === 1 ? 'var(--sage)' : 'var(--sage-line)');
      s.style.fontSize = (8 + (i % 3) * 3) + 'px';
      layer.appendChild(s);
    }
    /* 나무 주변 물주기 + 반짝임 — 클리어 순간 나무가 물을 머금고 반짝입니다. */
    var treeBox = card.querySelector('.quest-tree');
    if (treeBox) {
      treeBox.classList.add('is-watering');
      var tfx = document.createElement('div');
      tfx.className = 'tree-fx';
      tfx.setAttribute('aria-hidden', 'true');
      [16, 33, 50, 67, 84].forEach(function (x, i2) {
        var d = document.createElement('span');
        d.className = 'tree-drop';
        d.textContent = '💧';
        d.style.left = x + '%';
        d.style.animationDelay = (i2 * 70) + 'ms';
        tfx.appendChild(d);
      });
      [[22, 24], [78, 22], [12, 60], [88, 56], [50, 12], [64, 30]].forEach(function (p, i3) {
        var sp = document.createElement('span');
        sp.className = 'tree-spark';
        sp.textContent = i3 % 3 === 2 ? '✿' : '✦';
        sp.style.left = p[0] + '%';
        sp.style.top = p[1] + '%';
        sp.style.animationDelay = (120 + i3 * 55) + 'ms';
        tfx.appendChild(sp);
      });
      treeBox.appendChild(tfx);
    }
    /* 상단 HUD가 없어졌어도 연출은 카드 안에서만 동작한다. (게이지 DOM 의존 없음) */
    setTimeout(function () { render(); }, 1050);
  }

  /* ---------------- 보상 선물상자 연출 (v20261217-19) ----------------
     오늘 완료 순간, 선물상자가 톡 튀어나와 뚜껑이 열리고
     설정해 둔 보상 문구가 반짝이며 나타납니다. 보상이 비어 있으면 응원 문구로 대신합니다.
     확인을 누르거나 바깥을 누르면 닫히고, 이미 바뀐 완료 화면이 그대로 이어집니다. */
  var giftEl = null;
  function giftRewardOf(h) {
    if (!h) return '';
    return String(rewardOf(h, h.currentLevel) || '').trim();
  }
  function giftFallbackLine(h) {
    var lv = (h && h.levels && h.levels[Math.min(5, Math.max(1, parseInt(h.currentLevel, 10) || 1)) - 1]) || {};
    var label = String(lv.label || '').trim();
    return label ? '오늘의 ' + label + ', 해냈어요!' : '오늘의 작은 성공, 해냈어요!';
  }
  function closeGift() {
    var el = giftEl;
    giftEl = null;
    document.body.classList.remove('gift-open');
    if (!el) return;
    el.classList.add('is-closing');
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 220);
  }
  function showGift(h) {
    closeGift();
    if (!h) return;
    var reward = giftRewardOf(h);
    var hasReward = !!reward;
    var el = document.createElement('div');
    el.className = 'gift-layer';
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-modal', 'true');
    el.setAttribute('aria-label', hasReward ? '오늘의 보상 선물상자' : '오늘의 작은 성공');
    el.innerHTML =
      '<div class="gift-scrim" data-action="closeGift"></div>' +
      '<div class="gift-wrap">' +
        '<div class="gift-stage">' +
          '<div class="gift-glow" aria-hidden="true"></div>' +
          '<div class="gift-box" aria-hidden="true">' +
            '<div class="gift-beam"></div>' +
            '<div class="gift-lid"><span class="gift-bow"></span></div>' +
            '<div class="gift-body"><span class="gift-ribbon"></span></div>' +
          '</div>' +
          '<div class="gift-sparks" aria-hidden="true"></div>' +
          '<div class="gift-card">' +
            '<p class="gift-k">' + (hasReward ? '오늘의 보상' : '오늘의 작은 성공') + '</p>' +
            '<p class="gift-reward">' + esc(hasReward ? reward : giftFallbackLine(h)) + '</p>' +
            '<p class="gift-sub">' + (hasReward ? '스스로에게 주는 선물이에요.' : '작은 행동이 나를 키우고 있어요.') + '</p>' +
          '</div>' +
        '</div>' +
        '<button type="button" class="gift-ok" data-action="closeGift">확인</button>' +
      '</div>';
    document.body.appendChild(el);
    document.body.classList.add('gift-open');
    giftEl = el;
    var sparks = el.querySelector('.gift-sparks');
    var glyphs = ['✦', '✧', '★', '✿', '❋', '·'];
    for (var i = 0; i < 16; i++) {
      var s = document.createElement('i');
      s.className = 'gift-spark';
      s.textContent = glyphs[i % glyphs.length];
      var ang = (Math.PI * 2 * i) / 16 + (i % 4) * 0.18;
      var dist = 56 + (i % 5) * 18;
      s.style.setProperty('--gx', Math.round(Math.cos(ang) * dist) + 'px');
      s.style.setProperty('--gy', Math.round(Math.sin(ang) * dist - 26) + 'px');
      s.style.animationDelay = (480 + (i % 6) * 45) + 'ms';
      s.style.fontSize = (9 + (i % 4) * 3) + 'px';
      sparks.appendChild(s);
    }
    /* 톡 튀어나온 뒤(약 0.5초) 뚜껑이 열리고, 그다음 보상 카드와 확인 버튼이 나타납니다. */
    setTimeout(function () { if (giftEl === el) el.classList.add('is-open'); }, 520);
    setTimeout(function () { if (giftEl === el) el.classList.add('is-ready'); }, 980);
  }

  /* ---------------- actions ---------------- */
  var actions = {
    setView: function (el) {
      var v = el.dataset.view === 'group' ? 'group' : 'today';
      ui.view = v;
      render();
      window.scrollTo(0, 0);
    },
    goToday: function () { ui.view = 'today'; ui.coachOpen = false; ui.settings = false; render(); window.scrollTo(0, 0); },
    groupFilter: function (el) {
      var key = el.dataset.group || 'growth';
      if (ui.group.filter === key && ui.group.loadedKey === key) return;
      ui.group.filter = key;
      ui.group.loadedKey = null;
      ui.group.loaded = false;
      ui.group.loading = false;
      ui.group.items = [];
      ui.group.draft = '';
      ui.group.open = {};
      ui.group.commentDrafts = {};
      render();
    },
    openNickEdit: function () { openSheet(nickSheetHtml()); },
    saveNick: function () {
      var el = document.getElementById('nickInput');
      var v = String(el ? el.value : '').replace(/\s+/g, ' ').trim().slice(0, 16);
      if (!v) { toast('닉네임을 적어 주세요.'); if (el) el.focus(); return; }
      try { localStorage.setItem('tinyme.nick.v1', v); } catch (e) {}
      closeSheet();
      render();
      toast('닉네임을 "' + v + '"로 바꿨어요.');
    },
    submitStory: function () {
      var key = ui.group.filter || (S.active() ? S.active().type : 'growth');
      var el = document.getElementById('groupInput');
      var msg = groupNormText(el ? el.value : ui.group.draft, 500);
      if (msg.length < 2) { toast('상황을 한두 문장 이상 적어 주세요.'); if (el) el.focus(); return; }
      var curHabit = S.active();
      var curMetrics = curHabit ? S.metrics(curHabit) : { successDays: 0 };
      var attach = ui.group.showHabit !== false;
      var payload = {
        group_key: key,
        nickname: anonNick(),
        message: msg,
        cheers: 0,
        days: attach ? (curMetrics.successDays || 0) : 0,
        streak: attach && curHabit ? S.comboOf(curHabit) : 0,
        habit_title: attach && curHabit ? String(curHabit.title || '').trim().slice(0, 60) : '',
        success_days: attach ? (curMetrics.successDays || 0) : 0
      };
      fetch(GROUP_URL, {
        method: 'POST',
        headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'application/json', Prefer: 'return=representation' },
        body: JSON.stringify(payload)
      }).then(function (r) {
        if (!r.ok) throw new Error('http ' + r.status);
        return r.json();
      }).then(function (rows) {
        var rec = (Array.isArray(rows) && rows[0]) ? rows[0] : Object.assign({ id: 'l' + Date.now(), created_at: new Date().toISOString() }, payload);
        if (ui.group.loadedKey !== key) return;
        ui.group.items.unshift(hydratePost(rec));
        ui.group.draft = ''; ui.group.offline = false;
        render();
        toast('상황을 나눴어요. 피드백도 함께 나눠 봐요.');
      }).catch(function () {
        var all = localCheersAll();
        var rec = Object.assign({ id: 'l' + Date.now(), created_at: new Date().toISOString() }, payload);
        all.push(rec); localCheersSave(all);
        if (ui.group.loadedKey !== key) return;
        ui.group.items = localCheers(key).map(hydratePost);
        ui.group.draft = ''; ui.group.offline = true;
        render();
        toast('지금은 서버에 연결되지 않아 이 기기에만 저장했어요.');
      });
    },
    toggleComments: function (el) {
      var id = el && el.dataset ? el.dataset.id : '';
      if (!id) return;
      ui.group.open[id] = !ui.group.open[id];
      render();
    },
    submitComment: function (el) {
      var id = el && el.dataset ? el.dataset.id : '';
      if (!id) return;
      var item = (ui.group.items || []).filter(function (x) { return String(x.id) === String(id); })[0];
      if (!item) return;
      var input = document.getElementById('commentInput-' + id);
      var msg = groupNormText(input ? input.value : (ui.group.commentDrafts[id] || ''), 300);
      if (!msg) { toast('피드백을 적어 주세요.'); if (input) input.focus(); return; }
      var key = ui.group.filter || (S.active() ? S.active().type : 'growth');
      var isServerPost = /^\d+$/.test(String(id));
      var payload = { post_id: isServerPost ? parseInt(id, 10) : String(id), nickname: anonNick(), message: msg };
      ui.group.open[id] = true;
      var finishLocal = function (notify) {
        var all = localCommentsAll();
        var rec = { id: 'lc' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), post_id: String(id), nickname: payload.nickname, message: msg, created_at: new Date().toISOString() };
        all.push(rec); localCommentsSave(all);
        item.comments = sortComments((item.comments || []).concat([rec]));
        ui.group.commentDrafts[id] = '';
        ui.group.offline = true;
        render();
        toast(notify);
      };
      if (!isServerPost) { finishLocal('피드백을 남겼어요.'); return; }
      fetch(GROUP_COMMENTS_URL, {
        method: 'POST',
        headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'application/json', Prefer: 'return=representation' },
        body: JSON.stringify(payload)
      }).then(function (r) {
        if (!r.ok) throw new Error('http ' + r.status);
        return r.json();
      }).then(function (rows) {
        var rec = (Array.isArray(rows) && rows[0]) ? rows[0] : Object.assign({ id: 'lc' + Date.now(), created_at: new Date().toISOString() }, payload);
        if (ui.group.loadedKey !== key) return;
        item.comments = sortComments((item.comments || []).concat([rec]));
        ui.group.commentDrafts[id] = '';
        ui.group.open[id] = true;
        ui.group.offline = false;
        render();
        toast('피드백을 남겼어요.');
      }).catch(function () {
        finishLocal('지금은 서버에 연결되지 않아 이 기기에만 저장했어요.');
      });
    },
    likeCheer: function (el) {
      var id = el.dataset.id;
      if (!id) return;
      var item = (ui.group.items || []).filter(function (x) { return String(x.id) === String(id); })[0];
      if (!item) return;
      var liked = cheerLikedMap();
      if (liked[id]) { toast('이미 응원했어요 👏'); return; }
      var next = (parseInt(item.cheers, 10) || 0) + 1;
      item.cheers = next; liked[id] = true;
      try { localStorage.setItem('tinyme.cheerLikes.v1', JSON.stringify(liked)); } catch (e) {}
      render();
      if (String(id).indexOf('l') === 0) {
        var all = localCheersAll();
        all.forEach(function (x) { if (String(x.id) === String(id)) x.cheers = next; });
        localCheersSave(all);
        return;
      }
      fetch(GROUP_URL + '?id=eq.' + encodeURIComponent(id), {
        method: 'PATCH',
        headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'application/json', Prefer: 'return=minimal' },
        body: JSON.stringify({ cheers: next })
      }).catch(function () {});
    },
    resetHabit: function () {
      var h = S.active();
      if (!h) return;
      var done = S.stage(h).index >= 4 || S.fruitInfo(h).donated > 0;
      var title = done ? '「' + h.title + '」 습관을 완성했어요' : '이 습관을 초기화할까요?';
      var desc = done ? '완료 기록을 보관하고 새 습관을 시작해요.' : '지금까지의 기록을 보관하고 새 습관을 처음부터 설계해요.';
      askConfirm(title, desc, '새 습관 시작', false, function () {
        S.archiveHabit(h.id);
        closeSheet();
        ui.settings = false; ui.coachOpen = false; ui.view = 'today';
        startOb();
        toast(done ? '새 습관을 시작해요! 🌱' : '습관을 초기화했어요. 새로 설계해요.');
      });
    },
    openSettings: function () { ui.settings = true; ui.coachOpen = false; render(); },
    closeSettings: function () { ui.settings = false; render(); },
    openCoach: function () { ui.coachOpen = true; ui.settings = false; ui.coachDraft = null; ui.coachPreferAI = false; render(); },
    closeCoach: function () { ui.coachOpen = false; ui.coachDraft = null; render(); },
    pickHabit: function (el) {
      S.setActive(el.dataset.id);
      ui.cal = null;
      render();
    },
    addHabit: function () { startOb(); },
    editHabit: function (el) {
      closeSheet();
      ui.settings = false;
      startEdit(el.dataset.id);
    },
    toggleEnv: function () {
      ui.envOpen = !ui.envOpen;
      render();
    },
    toggleEnvItem: function (el) {
      var h = S.active();
      if (!h) return;
      var idx = parseInt(el.dataset.idx, 10);
      var k = todayKey();
      var done = envDoneOf(h, k).slice();
      if (!(idx >= 0 && idx < done.length)) return;
      if (!String(envListOf(h)[idx] || '').trim()) return;
      done[idx] = !done[idx];
      var map = {};
      var src = (h.envDone && typeof h.envDone === 'object' && !Array.isArray(h.envDone)) ? h.envDone : {};
      Object.keys(src).forEach(function (key) { map[key] = src[key]; });
      map[k] = done;
      S.updateHabit(h.id, { envDone: map });
      render();
    },
    editEnvItems: function (el) {
      startEdit(el.dataset.id, 'fEnv1');
    },
    obTheme: function (el) {
      if (!ui.ob) return;
      var key = el.dataset.theme;
      ui.ob.themeTouched = true;
      ui.ob.theme = key;
      if (!ui.ob.draft) return;
      ui.ob.draft.theme = key;
      applyTheme(key);
      var row = el.parentNode;
      if (row && row.querySelectorAll) {
        var chips = row.querySelectorAll('[data-action="obTheme"]');
        for (var i = 0; i < chips.length; i++) chips[i].classList.toggle('is-on', chips[i].dataset.theme === key);
      }
    },
    obChip: function (el) {
      var ta = document.getElementById('obGoal');
      if (ta) { ta.value = el.dataset.text; ta.focus(); }
    },
    obDesign: function () {
      var g = val('obGoal');
      if (!g) { toast('이루고 싶은 습관을 적어 주세요.'); var ta = document.getElementById('obGoal'); if (ta) ta.focus(); return; }
      if (!ui.ob || ui.ob.busy) return;
      ui.ob.goalText = g;
      ui.ob.busy = true;
      render();
      var startedAt = Date.now();
      var keepTheme = (ui.ob.draft && ui.ob.draft.theme) || ui.ob.theme || S.nextTheme(S.habits());
      function settle(draft, source) {
        if (!ui.ob) return;
        if (!draft) { draft = S.design(g); source = 'local'; }
        draft.designBy = source;
        if (keepTheme) draft.theme = keepTheme;
        ui.ob.theme = draft.theme;
        /* v20261218-37: 2단계 4개 입력칸은 빈칸으로 시작합니다. AI/템플릿이 만들어 준
           추천 행동 문구는 ui.ob.hints에 담아 placeholder로 보여 주고(언제·어디서·보상
           placeholder는 v20261219-38부터 고정 가이드 문구), 사용자가 직접 적도록
           1단계(열린 단계)의 입력값만 비웁니다. */
        ui.ob.hints = (draft.levels || []).map(function (lv) {
          return {
            action: String(lv.action || '').trim()
          };
        });
        if (draft.levels && draft.levels[0]) {
          draft.levels[0].when = '';
          draft.levels[0].where = '';
          draft.levels[0].action = '';
          draft.levels[0].reward = '';
        }
        ui.ob.draft = draft;
        ui.ob.themeTouched = false;
        ui.ob.busy = false;
        ui.ob.step = 2;
        ui.ob.stageLevel = 1;
        ui.ob.maxStage = 1;
        render();
        scrollObTop();
      }
      /* 로딩이 너무 빨리 사라지면 깜박이므로 최소 500ms 는 보여 줍니다. */
      function fallback() {
        var wait = Math.max(0, 500 - (Date.now() - startedAt));
        setTimeout(function () { settle(S.design(g), 'local'); }, wait);
      }
      if (!AI) { fallback(); return; }
      AI.design(g).then(function (ai) {
        var draft = null;
        try { draft = S.designFromAI(g, ai); } catch (e) { draft = null; }
        if (draft) settle(draft, 'ai'); else fallback();
      }).catch(function () {
        fallback();
      });
    },
    obBack: function () { actions.obPrev(); },
    obStage: function (el) {
      var o = ui.ob;
      if (!o || o.step !== 2 || o.busy || !o.editingId) return;
      var n = parseInt(el.dataset.level, 10) || 0;
      if (!n || n < 1 || n > obMaxStage(o)) return;
      collectStep2(false);
      o.stageLevel = n;
      render();
      scrollObTop();
    },
    obPrev: function () {
      var o = ui.ob;
      if (!o || o.step <= 1 || o.busy) return;
      if (o.step === 2 && (parseInt(o.stageLevel, 10) || 1) > 1) {
        collectStep2(false);
        o.stageLevel = (parseInt(o.stageLevel, 10) || 1) - 1;
        render();
        scrollObTop();
        return;
      }
      collectCurrentStep(false);
      if (o.step === 3) o.stageLevel = 5;
      o.step -= 1;
      render();
      scrollObTop();
    },
    obNext: function () {
      var o = ui.ob;
      if (!o || o.busy) return;
      if (o.step === 1) {
        if (!collectStep1()) { toast('먼저 ✨ Gemini AI 설계를 눌러 주세요.'); return; }
        o.step = 2;
        o.stageLevel = 1;
        o.maxStage = 1;
        render();
        scrollObTop();
        return;
      }
      if (o.step === 2) {
        if (!collectStep2(true)) return;
        var maxTab = obMaxStage(o);
        var cur = parseInt(o.stageLevel, 10) || 1;
        if (cur < maxTab) {
          o.stageLevel = cur + 1;
          render();
          scrollObTop();
          return;
        }
        o.step = 3;
        render();
        scrollObTop();
      }
    },
    closeOb: function () {
      if (!S.habits().length) { toast('습관을 하나 설계하면 시작할 수 있어요.'); return; }
      ui.ob = null;
      render();
    },
    obSave: function () { saveOb(); },
    deleteHabit: function (el) {
      var id = el.dataset.id;
      var h = S.habit(id);
      if (!h) return;
      closeSheet();
      askConfirm('이 습관을 삭제할까요?', '「' + h.title + '」의 기록도 함께 사라져요. 되돌릴 수 없어요.', '삭제', true, function () {
        S.removeHabit(id);
        closeSheet();
        /* 수정 중이던 습관을 지웠다면 설계 화면도 함께 닫습니다. */
        if (ui.ob && ui.ob.editingId === id) ui.ob = null;
        if (!S.habits().length) { startOb(); } else { render(); }
        toast('습관을 삭제했어요.');
      });
    },
    recordDone: function () {
      var h = S.active();
      if (!h) return;
      var lv = h.levels[h.currentLevel - 1];
      var before = S.xpOf(h);
      closeSheet();
      S.setLog(h.id, todayKey(), { status: 'done', met: true, minutes: lv.minutes, level: h.currentLevel });
      playClearFx(h, before, { giftFollow: true });
      setTimeout(function () { showGift(S.active()); }, 620);
    },
    closeGift: function () { closeGift(); },
    recordPartial: function () { openSheet(partialSheetHtml()); },
    recordMissed: function () { openSheet(missedSheetHtml()); },
    openRecord: function () { openSheet(recordSheetHtml()); },
    openHabitRecordSheet: function () { openSheet(todayRecordSheetHtml()); },
    pickDone: function () { actions.recordDone(); },
    pickPartial: function () { actions.recordPartial(); },
    pickMissed: function () { actions.recordMissed(); },
    savePartial: function () {
      var h = S.active();
      var metEl = document.getElementById('partialMet');
      var minEl = document.getElementById('partialMin');
      var met = !!(metEl && metEl.checked);
      var minutes = Math.max(1, parseInt(minEl && minEl.value, 10) || 1);
      var before = S.xpOf(h);
      S.setLog(h.id, todayKey(), { status: 'partial', met: met, minutes: minutes, level: h.currentLevel });
      closeSheet();
      playClearFx(h, before, { toast: met ? '최소 습관 달성!' : '조금 한 것도 기록으로 남았어요.', floatText: met ? '최소 습관 달성!' : '' });
    },
    pickDifficulty: function (el) {
      var h = S.active();
      var d = el.dataset.value;
      S.setLog(h.id, todayKey(), { difficulty: d });
      var label = ((D.DIFFICULTY.filter(function (x) { return x.key === d; })[0] || {}).label || '');
      closeSheet();
      render();
      toast('난이도 \'' + label + '\' 기록했어요.');
    },
    pickReason: function (el) {
      var h = S.active();
      var key = el.dataset.key;
      if (key === 'etc') { openSheet(etcReasonSheetHtml()); return; }
      var cfg = D.REASONS.filter(function (r) { return r.key === key; })[0];
      S.setLog(h.id, todayKey(), { status: 'missed', reason: cfg.label });
      render();
      openSheet(solutionSheetHtml(cfg.label, cfg.solution));
    },
    saveEtcReason: function () {
      var txt = val('etcReason');
      if (!txt) { toast('이유를 짧게 적어 주세요.'); return; }
      var h = S.active();
      S.setLog(h.id, todayKey(), { status: 'missed', reason: txt, reasonKey: 'etc' });
      render();
      openSheet(solutionSheetHtml(txt, D.REASON_SOLUTION_ETC));
    },
    recordRest: function () {
      var h = S.active();
      /* 휴식 기록에는 이전 미실천 이유를 남기지 않습니다(v20261218-28). */
      S.setLog(h.id, todayKey(), { status: 'rest' });
      closeSheet();
      render();
      toast('휴식으로 기록했어요. 내일 최소 기준만 채우면 돼요.');
    },
    fixLevel: function () {
      var h = S.active();
      if (h.currentLevel <= 1) return;
      S.applyLevel(h, h.currentLevel - 1, 'user');
      closeSheet();
      render();
      toast(h.currentLevel + '단계 (' + h.levels[h.currentLevel - 1].label + ')로 낮췄어요.');
    },
    fixSignal: function () { closeSheet(); startEdit(S.active().id, 'fWhen1'); },
    fixMin: function () { closeSheet(); startEdit(S.active().id, 'fAct1'); },
    acceptSuggestion: function () {
      var h = S.active();
      var sg = S.suggestion(h);
      if (!sg) return;
      if (sg.kind === 'maintain') {
        S.applyLevel(h, 5, 'maintain');
        toast('유지 모드로 이어갈게요.');
      } else if (sg.kind === 'up') {
        var target = h.levels[sg.to - 1];
        if (target && target.locked) {
          openSheet(levelSetupSheetHtml(h, sg.to));
          return;
        }
        S.applyLevel(h, sg.to, 'user');
        toast(sg.to + '단계에 도전해요! 이제 ' + h.levels[sg.to - 1].label + '부터 시작해요.');
      } else {
        S.applyLevel(h, sg.to, 'ai');
        toast(sg.to + '단계 (' + h.levels[sg.to - 1].label + ')로 조정했어요.');
      }
      render();
    },
    saveLevelSetup: function (el) {
      var h = S.active();
      if (!h) return;
      var to = Math.min(5, Math.max(1, parseInt(el.dataset.level, 10) || 0));
      if (!to) return;
      /* v20261222-42: 칸을 비워 둔 채 저장하면 흐린 예시(placeholder) 값을 그대로 씁니다. */
      var getV = function (id, maxLen) {
        var x = document.getElementById(id);
        var v = x ? String(x.value || '').replace(/\s+/g, ' ').trim() : '';
        if (x && !v) v = String(x.getAttribute('placeholder') || '').replace(/\s+/g, ' ').trim();
        return maxLen ? v.slice(0, maxLen) : v;
      };
      var when = getV('lvWhen', 24), where = getV('lvWhere', 24);
      var act = getV('lvAction', 40), reward = getV('lvReward', 40);
      if (!when) { toast('언제 할지 적어 주세요.'); var w = document.getElementById('lvWhen'); if (w) w.focus(); return; }
      if (!where) { toast('어디서 할지 적어 주세요.'); var p = document.getElementById('lvWhere'); if (p) p.focus(); return; }
      if (!act) { toast('어떤 행동을 할지 적어 주세요.'); var a = document.getElementById('lvAction'); if (a) a.focus(); return; }
      var lv = h.levels[to - 1];
      if (!lv) return;
      lv.when = when; lv.where = where; lv.action = act; lv.reward = reward; lv.locked = false;
      /* 행동을 고치면 그 안의 숫자에서 단계 크기·label과 예상 시간을 다시 맞춥니다. (v20261218-35) */
      if (h.type !== 'wake') {
        var lvUnit = lv.unit || '분';
        var amt = S.actionAmount(act, lvUnit, lv.amount > 0 ? parseInt(lv.amount, 10) : 1);
        lv.amount = amt;
        lv.label = S.levelLabel(amt, lvUnit);
        var lvMins = (D.TYPES[h.type] || {}).mins || [];
        if (typeof lvMins[to - 1] !== 'number') {
          if (lvUnit === '분') lv.minutes = amt;
          else if (lvUnit === '페이지') lv.minutes = Math.max(2, Math.round(amt * 1.5));
        }
      }
      S.applyLevel(h, to, 'user');
      closeSheet();
      render();
      toast(to + '단계를 정했어요! 이제 ' + lv.label + '부터 시작해요.');
    },
    dismissSuggestion: function () {
      var h = S.active();
      var sg = S.suggestion(h);
      if (sg) S.dismissSuggestion(h, sg);
      render();
    },
    addPrepItem: function () {
      var h = S.active();
      var txt = val('prepNew');
      if (!txt) { toast('준비물을 적어 주세요.'); return; }
      S.addPrepItem(h, S.dkey(S.addDays(S.today(), 1)), txt);
      render();
    },
    reqNotif: function () { requestNotif(); },
    openPrepNow: function () {
      ui.settings = false;
      ui.view = 'today';
      render();
      setTimeout(function () {
        var card = document.querySelector('.prep-card');
        if (card) card.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }, 120);
    },
    calPrev: function () {
      if (!ui.cal) return;
      ui.cal.m -= 1;
      if (ui.cal.m < 0) { ui.cal.m = 11; ui.cal.y -= 1; }
      render();
    },
    calNext: function () {
      if (!ui.cal) return;
      ui.cal.m += 1;
      if (ui.cal.m > 11) { ui.cal.m = 0; ui.cal.y += 1; }
      render();
    },
    openHabitSheet: function (el) {
      var h = S.habit(el.dataset.id);
      if (h) openSheet(habitSheetHtml(h));
    },
    openHabitRecords: function (el) {
      S.setActive(el.dataset.id);
      ui.view = 'today';
      closeSheet();
      render();
    },
    openDonate: function (el) {
      var h = S.habit(el.dataset.id) || S.active();
      if (!h) return;
      var fi = S.fruitInfo(h);
      if (fi.available < 1) { toast('지금은 기부할 열매가 없어요.'); return; }
      openSheet(donateSheetHtml(h));
    },
    donateTo: function (el) {
      var h = S.habit(el.dataset.id);
      if (!h) return;
      var res = S.donate(h.id, el.dataset.theme);
      if (!res) { toast('지금은 기부할 열매가 없어요.'); closeSheet(); render(); return; }
      render();
      openSheet(donateDoneSheetHtml(res));
    },
    refreshCoachAI: function () {
      ui.coachDraft = null;
      ui.coachPreferAI = true;
      var h = S.active();
      if (h) ensureCoachAI(h, true);
    },
    saveCoachNote: function () {
      var el = document.getElementById('coachText');
      var txt = String(el ? el.value : '').trim();
      if (!txt) { toast('한마디를 적어 주세요.'); if (el) el.focus(); return; }
      S.saveCoachMemo(txt);
      ui.coachDraft = null;
      ui.coachPreferAI = false;
      render();
      toast('코치 한마디를 저장했어요.');
    },
    setLang: function (el) {
      S.setLang(el.dataset.lang);
      document.documentElement.lang = S.get().lang;
      render();
    },
    exportData: function () {
      try {
        var blob = new Blob([S.exportJSON()], { type: 'application/json' });
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = 'habits-garden-backup-' + todayKey() + '.json';
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
        toast('백업 파일을 내려받았어요.');
      } catch (e) {
        toast('백업 파일을 만들지 못했어요.');
      }
    },
    importData: function () {
      var f = document.getElementById('importFile');
      if (f) f.click();
    },
    resetData: function () {
      askConfirm('모든 기록을 지울까요?', '습관과 기록이 이 기기에서 모두 사라져요. 되돌릴 수 없으니 먼저 백업을 권해요.', '모두 지우기', true, function () {
        S.reset();
        closeSheet();
        ui.settings = false;
        startOb();
      });
    },
    confirmOk: function () {
      var fn = ui.confirm;
      ui.confirm = null;
      if (typeof fn === 'function') fn();
    },
    confirmCancel: function () { ui.confirm = null; closeSheet(); },
    closeSheet: function () { closeSheet(); }
  };

  /* ---------------- onboarding start ---------------- */
  function startOb() {
    ui.settings = false;
    ui.ob = { step: 1, goalText: '', draft: null, editingId: null, themeTouched: false, busy: false, theme: S.nextTheme(S.habits()), stageLevel: 1, maxStage: 1, hints: null };
    render();
  }
  function stepForField(focusId) {
    if (!focusId) return 1;
    if (focusId === 'fIdentity') return 1;
    if (/^f(Size|Act|When|Where|Reward)/.test(focusId)) return 2;
    return 3;
  }
  function startEdit(id, focusId) {
    var h = S.habit(id);
    if (!h) return;
    ui.settings = false;
    var fm = focusId && focusId.match(/^f(?:Size|Act|When|Where|Reward)(\d)$/);
    var stLv = fm ? Math.min(5, Math.max(1, parseInt(fm[1], 10))) : 1;
    ui.ob = {
      step: stepForField(focusId), goalText: h.goal, draft: JSON.parse(JSON.stringify(h)),
      editingId: h.id, themeTouched: false, busy: false, theme: h.theme || S.nextTheme(S.habits(), h.id),
      stageLevel: stLv, maxStage: 5, hints: null
    };
    render();
    if (focusId) {
      setTimeout(function () {
        var el = document.getElementById(focusId);
        if (el) { el.scrollIntoView({ block: 'center' }); el.focus(); }
      }, 380);
    }
  }
  function saveOb() {
    var ob = ui.ob;
    if (!ob || !ob.draft) return;
    collectCurrentStep(false);
    var d = ob.draft;
    var levelsOk = d.levels.every(function (l) {
      return l.locked || (l.amount > 0 && String(l.action || '').trim() && String(l.when || '').trim() && String(l.where || '').trim());
    });
    /* '내가 되고 싶은 사람' 입력칸이 없으므로(v20261218-31) 비어 있으면 유형 기본 문장으로 자동 채웁니다. */
    ensureIdentity(d);
    /* 최소 성공 기준 입력칸(#fMin)은 없앴고, 항상 1단계(LV.1) 행동을 그대로 사용합니다. (v20261218-31) */
    var lv1 = d.levels[0] || {};
    var lv1Action = String(lv1.action || '').trim();
    if (lv1Action) d.minSuccess = lv1Action;
    var need = [
      { step: 1, ok: !!String(d.identity || '').trim(), msg: '습관을 다시 설계해 주세요.', focus: 'obGoal' },
      { step: 2, ok: levelsOk, msg: '언제·어디서·행동 칸을 채워 주세요.' },
      { step: 3, ok: !!String(d.goal || '').trim(), msg: '최종 목표를 적어 주세요.', focus: 'fGoal' }
    ];
    var miss = need.filter(function (n) { return !n.ok; })[0];
    if (miss) {
      ob.step = miss.step;
      render();
      scrollObTop();
      toast(miss.msg);
      if (miss.focus) setTimeout(function () { var el = document.getElementById(miss.focus); if (el) el.focus(); }, 200);
      return;
    }
    var theme = ob.editingId ? (d.theme || S.nextTheme(S.habits(), d.id))
      : (ob.themeTouched && d.theme ? d.theme : (ob.theme || d.theme || S.nextTheme(S.habits())));
    /* 시작 신호는 1단계(LV.1)의 [언제]+[어디서]에서 만들어 코치·분석과 호환을 유지합니다. */
    var derivedSignal = [lv1.when, lv1.where].map(function (x) { return String(x || '').trim(); }).filter(Boolean).join(' ');
    var cfg = D.TYPES[d.type] || D.TYPES.growth;
    var envs = envListOf(d);
    var envChecked = envCheckedOf(d);
    var envSelected = envs.filter(function (t, i) { return envChecked[i] && !!String(t || '').trim(); });
    var patch = {
      identity: d.identity, goal: d.goal,
      signal: derivedSignal || d.signal,
      environment: envSelected.join(' · ') || d.environment || cfg.environment,
      envs: envs, envChecked: envChecked,
      minSuccess: d.minSuccess, levels: d.levels, title: S.goalTitle(d.goal, d.type), theme: theme
    };
    /* 기존 습관 수정에서 목표(goal)이나 습관 종류(type)가 바뀌면 새 목표로 보고
       기록·성공 일수·성장 단계를 오늘부터 처음으로 되돌립니다. (v20261218-31) */
    var resetForNewGoal = false;
    if (ob.editingId) {
      var prevH = S.habit(ob.editingId);
      if (prevH) {
        var goalChanged = String(prevH.goal || '').trim() !== String(d.goal || '').trim();
        var typeChanged = prevH.type !== d.type;
        resetForNewGoal = goalChanged || typeChanged;
      }
    }
    if (resetForNewGoal) {
      var resetKey = todayKey();
      d.levels = d.levels.map(function (lv, i) { lv.locked = i > 0; return lv; });
      patch.levels = d.levels;
      patch.createdAt = resetKey;
      patch.logs = {};
      patch.levelHistory = [];
      patch.currentLevel = 1;
      patch.envDone = {};
      patch.maintain = false;
      patch.signalHistory = [{ date: resetKey, signal: patch.signal }];
    }
    if (ob.editingId) {
      S.updateHabit(ob.editingId, patch);
      toast(resetForNewGoal ? '새 목표로 오늘부터 다시 시작해요.' : '습관을 저장했어요.');
    } else {
      var draft = Object.assign({}, d, patch);
      S.addHabit(draft);
      toast('습관을 시작했어요. 오늘 2분부터 해볼까요?');
    }
    ui.ob = null;
    ui.view = 'today';
    render();
    window.scrollTo(0, 0);
  }

  /* ---------------- render ---------------- */
  function render() {
    var st = S.get();
    var has = st.habits.length > 0;
    document.documentElement.lang = st.lang;
    var todaySec = document.getElementById('view-today');
    var groupSec = document.getElementById('view-group');
    var tabbar = document.getElementById('tabbar');
    if (tabbar) tabbar.hidden = !has || !!ui.ob;
    if (!has && !ui.ob) ui.ob = { step: 1, goalText: '', draft: null, editingId: null, themeTouched: false, theme: S.nextTheme(S.habits()), stageLevel: 1, maxStage: 1, hints: null };
    overlayRoot.innerHTML = ui.ob ? obHtml() : (ui.coachOpen && has ? coachOverlayHtml() : (ui.settings && has ? settingsHtml() : ''));
    if (ui.view !== 'group') ui.view = 'today';
    todaySec.hidden = ui.view !== 'today';
    groupSec.hidden = ui.view !== 'group';
    if (ui.view === 'today') todaySec.innerHTML = viewTodayHtml();
    if (ui.view === 'today') fitIdentityLines();
    if (ui.view === 'group') {
      if (!ui.group.filter) ui.group.filter = S.active() ? S.active().type : 'growth';
      ensureGroupLoad();
      groupSec.innerHTML = viewGroupHtml();
    }
    if (ui.coachOpen && has) {
      var ch = S.active();
      if (ch) ensureCoachAI(ch, false);
    }
    var tabs = document.querySelectorAll('.tab');
    for (var i = 0; i < tabs.length; i++) {
      var t = tabs[i];
      t.classList.toggle('is-active', t.getAttribute('data-view') === ui.view);
    }
    applyTheme(currentThemeKey());
    var chipRow = document.querySelector('#view-today .chip-row');
    if (chipRow) {
      var on = chipRow.querySelector('.chip.is-active');
      if (on) chipRow.scrollLeft = Math.max(0, on.offsetLeft - 10);
    }
    scheduleNotify();
    /* 홈 화면 위젯 앱(안드로이드)이 있으면 현재 상태를 위젯에 넘깁니다. 일반 웹에서는 아무 일도 하지 않습니다. */
    if (window.TM_NATIVE && window.TM_NATIVE.sync) { try { window.TM_NATIVE.sync(); } catch (e) {} }
  }
  function setTabbarLabels() {
    var tabs = document.querySelectorAll('.tab');
    for (var i = 0; i < tabs.length; i++) {
      var v = tabs[i].getAttribute('data-view');
      if (v === 'today') tabs[i].querySelector('span').textContent = S.t('today');
      if (v === 'group') tabs[i].querySelector('span').textContent = S.t('group');
      if (v === 'coach') tabs[i].querySelector('span').textContent = S.t('coach');
    }
  }

  /* ---------------- notifications ---------------- */
  function requestNotif() {
    if (!('Notification' in window)) { toast('이 브라우저는 알림을 지원하지 않아요.'); return; }
    try {
      Notification.requestPermission().then(function (p) {
        if (p === 'granted') { toast('알림을 허용했어요. 앱이 열려 있을 때 울려요.'); scheduleNotify(); }
        else toast('알림 권한이 허용되지 않았어요. 설정에서 다시 요청할 수 있어요.');
        render();
      }).catch(function () { toast('알림 권한을 요청하지 못했어요.'); });
    } catch (e) {
      toast('알림 권한을 요청하지 못했어요.');
    }
  }
  function scheduleNotify() {
    if (ui.notifTimer) { clearTimeout(ui.notifTimer); ui.notifTimer = null; }
    var ev = S.get().evening;
    if (!ev.enabled || !('Notification' in window) || Notification.permission !== 'granted') return;
    var h = S.active();
    if (!h) return;
    var parts = String(ev.time || '21:00').split(':');
    var now = new Date();
    var target = new Date(now.getFullYear(), now.getMonth(), now.getDate(), parseInt(parts[0], 10) || 0, parseInt(parts[1], 10) || 0, 0, 0);
    if (target <= now) target.setDate(target.getDate() + 1);
    var key = S.dkey(target);
    var notified = S.get().evening.notified || {};
    if (notified[key]) return;
    var delay = target.getTime() - now.getTime();
    if (delay > 2147483000) return;
    ui.notifTimer = setTimeout(function () {
      try {
        var n = new Notification(D.APP.name + ' · 내일의 작은 성공을 준비해요.', {
          body: h.title + ' 준비물을 체크해 두면 아침이 가벼워져요.',
          icon: './icons/icon-192.png',
          tag: 'habitgarden-evening'
        });
        n.onclick = function () { try { window.focus(); } catch (e) {} };
        notified[key] = true;
        S.setEvening({ notified: notified });
      } catch (e) { /* some browsers require a service worker; in-app note covers it */ }
    }, delay);
  }

  /* ---------------- events ---------------- */
  function bind() {
    document.addEventListener('click', function (e) {
      var el = e.target.closest('[data-action]');
      if (!el) return;
      if (el.disabled) return;
      var fn = actions[el.getAttribute('data-action')];
      if (!fn) return;
      e.preventDefault();
      fn(el, e);
    });
    document.addEventListener('input', function (e) {
      var t = e.target;
      if (!t || !t.id) return;
      if (t.id === 'coachText') { ui.coachDraft = t.value; return; }
      if (t.id === 'groupInput') {
        ui.group.draft = t.value;
        var gc = document.getElementById('groupCount');
        if (gc) gc.textContent = t.value.length + ' / 500';
        return;
      }
      if (t.id.indexOf('commentInput-') === 0) {
        ui.group.commentDrafts[t.id.slice('commentInput-'.length)] = t.value;
        return;
      }
      if (t.id === 'fAct1' && ui.ob && ui.ob.draft && Array.isArray(ui.ob.draft.levels)) {
        /* 1단계 행동을 고치면 최소 성공 기준도 바로 따라갑니다. (v20261218-31)
           크기(amount·label)는 다음/저장 때 행동 문구의 숫자에서 다시 읽습니다. (v20261218-35) */
        if (ui.ob.draft.levels[0]) ui.ob.draft.levels[0].action = t.value;
        ui.ob.draft.minSuccess = t.value;
        return;
      }
      /* 1단계(LV.1)의 언제·어디서를 고치면, 아직 손대지 않은 나머지 레벨(직전 1단계 값과 같거나 빈 칸)도 같이 맞춥니다. */
      if (t.id === 'fWhen1' || t.id === 'fWhere1') {
        var kind = t.id === 'fWhen1' ? 'When' : 'Where';
        var prop = kind.toLowerCase();
        var prev = t.dataset.syncPrev;
        if (prev == null) prev = '';
        var v = t.value;
        /* 단계별 화면이라 2~5단계 입력칸은 DOM에 없으므로 draft를 바로 갱신한다. */
        if (ui.ob && ui.ob.draft && Array.isArray(ui.ob.draft.levels)) {
          if (ui.ob.draft.levels[0]) ui.ob.draft.levels[0][prop] = v;
          for (var li = 1; li <= 4; li++) {
            var lv = ui.ob.draft.levels[li];
            if (!lv) continue;
            var cur = String(lv[prop] || '');
            if (!cur.trim() || cur === prev) lv[prop] = v;
          }
        }
        for (var i = 2; i <= 5; i++) {
          var f = document.getElementById('f' + kind + i);
          if (!f) continue;
          if (!String(f.value).trim() || f.value === prev) f.value = v;
        }
        t.dataset.syncPrev = v;
      }
    });
    document.addEventListener('change', function (e) {
      var t = e.target;
      if (t.id === 'groupHabitToggle') { ui.group.showHabit = !!t.checked; return; }
      if (t.matches && t.matches('[data-env]')) {
        var row = t.closest('.env-item');
        if (row) row.classList.toggle('is-on', t.checked);
        return;
      }
      if (t.matches && t.matches('[data-prep]')) {
        var h = S.active();
        if (h) {
          S.togglePrep(h, S.dkey(S.addDays(S.today(), 1)), t.getAttribute('data-prep'));
          render();
        }
        return;
      }
      if (t.id === 'evEnabled') { S.setEvening({ enabled: t.checked }); scheduleNotify(); return; }
      if (t.id === 'evTime') { S.setEvening({ time: t.value || '21:00' }); scheduleNotify(); return; }
      if (t.id === 'importFile' && t.files && t.files[0]) {
        var file = t.files[0];
        var reader = new FileReader();
        reader.onload = function () {
          try {
            var text = String(reader.result || '');
            JSON.parse(text);
            closeSheet();
            askConfirm('백업을 복원할까요?', '지금 이 기기의 기록을 백업 파일의 내용으로 바꿔요. 먼저 현재 기록을 백업해 두는 것을 권해요.', '복원', false, function () {
              try {
                S.importJSON(text);
                closeSheet();
                ui.settings = false;
                ui.view = 'today';
                render();
                toast('백업을 복원했어요.');
              } catch (err) { toast('복원하지 못했어요. 파일을 확인해 주세요.'); }
            });
          } catch (err) { toast('이 파일은 습관나무 백업이 아니에요.'); }
        };
        reader.readAsText(file);
        t.value = '';
      }
    });
    document.addEventListener('keydown', function (e) {
      var t = e.target;
      if (!t || !t.id || e.key !== 'Enter' || e.shiftKey || e.isComposing) return;
      if (t.id.indexOf('commentInput-') === 0) {
        e.preventDefault();
        actions.submitComment({ dataset: { id: t.id.slice('commentInput-'.length) } });
      }
    });
    scrim.addEventListener('click', closeSheet);
  }

  /* ---------------- init ---------------- */
  function init() {
    sheetRoot = document.getElementById('sheetRoot');
    overlayRoot = document.getElementById('overlayRoot');
    scrim = document.getElementById('scrim');
    toastEl = document.getElementById('toast');
    bind();
    window.addEventListener('resize', fitIdentityLines);
    window.addEventListener('orientationchange', function () { setTimeout(fitIdentityLines, 120); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitIdentityLines);
    /* 위젯에서 먼저 누른 오늘 완료를 앱 기록에 반영한 뒤 첫 화면을 그립니다. (안드로이드 위젯 앱에서만 동작) */
    if (window.TM_NATIVE && window.TM_NATIVE.applyPending) { try { window.TM_NATIVE.applyPending(); } catch (e) {} }
    if (!S.habits().length) {
      startOb();
    } else {
      render();
    }
    if ('serviceWorker' in navigator) {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('./sw.js').catch(function () { /* file:// or unsupported */ });
      });
    }
    scheduleNotify();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
