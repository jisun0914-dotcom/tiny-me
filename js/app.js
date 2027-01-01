/* 아침나무 — UI */
(function () {
  'use strict';
  var D = TM.D;
  var S = TM;
  var AI = window.TM_AI || null;
  var DOW = ['일', '월', '화', '수', '목', '금', '토'];
  var CHECK = '<svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8.5l3.2 3L13 5"/></svg>';
  var LEAF = '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M12 20v-6"/><path d="M12 14c0-3 2-5 5-5 0 3-2 5-5 5Z"/><path d="M12 16c0-2.4-1.6-4-4-4 0 2.4 1.6 4 4 4Z"/></svg>';
  var COACH_CHAR = '<svg viewBox="0 0 120 120" role="img" aria-label="아침나무 코치 캐릭터">' +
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
  /* v20261230-85: 서버 공유(아침 테이블) — 인증 사진 Storage 버킷 morning-photos · 전광판 한마디 morning_board_says · 좋아요 RPC */
  var BOARD_URL = 'https://ppiidimdbncxfkdbivzc.supabase.co/rest/v1/morning_board_says';
  var LIKE_RPC_URL = 'https://ppiidimdbncxfkdbivzc.supabase.co/rest/v1/rpc/bump_morning_like';
  var PHOTO_OBJECT_URL = 'https://ppiidimdbncxfkdbivzc.supabase.co/storage/v1/object';
  var PHOTO_BUCKET = 'morning-photos';
  var DEVICE_LOCAL = 'tinyme.device.v1';
  var GROUP_LOCAL = 'tinyme.groups.v1';
  var GROUP_COMMENTS_LOCAL = 'tinyme.comments.v1';
  /* v20261226-51: 시간대별 기상 모임 — 6:50 팀 ~ 6:00 팀 */
  var WAKE_TEAMS = ['6:50', '6:40', '6:30', '6:20', '6:10', '6:00'];
  var WAKE_TEAMS_LOCAL = 'tinyme.wakeTeams.v1';
  /* v20261227-59: 기상 인증 시간 = 현재 단계 목표 시각 ±10분(총 20분, 예: 6:50 → 6:40~7:00) · 보상 사진(타임스탬프 각인) 인증 */
  var WAKE_WINDOW_MIN = 10;
  var WAKE_PRACTICE_LOCAL = 'tinyme.wakePractice.v1';
  var WAKE_DEFAULT_REWARD = '나만의 아침 보상';
  /* v20261228-66 → 72 → 81: 기상송 6곡 + '📖 오늘의 룩말영어' — 온보딩 3/4 '이름과 기상송을 정해요'에서만 선택 · 미리듣기 · Android 알람 앱(v1.9.0) 연동
     (v66 추가 요청: K-트로트 제외, '은은한 모닝 클래식'(classic) 1곱 추가 — 총 6곱)
     v20261229-81: lookmal_english — 매일 새벽 바뀌는 룩말영어 오늘의 독해 MP3를
     today.json(audioUrl|audio)에서 cache:'no-store'로 찾아 미리듣기·알람으로 재생합니다(file 없음).
     v20261229-82: lookmal_english 행에 '룩말영어 보기 ↗' 링크 버튼 — 글과 단어 뜻을 함께 보는 룩말영어 앱(LOOKMAL_EN_BASE) · 설명 '매일 새벽 업데이트 · 글·단어는 룩말영어에서'.
     v20261229-83: 8번째 기상송 '📰 오늘의 아침뉴스'(morning_news) — 날씨·경제·미국증시·금리 1~2분 브리핑 MP3를
     아침뉴스 today.json(audioUrl|audio)에서 cache:'no-store'로 찾아 미리듣기·알람으로 재생합니다(file 없음) ·
     같은 행 아래 '아침뉴스 보기 ↗' 링크 버튼(MORNING_NEWS_BASE) · Android 알람 앱 v1.9.0 연동.
     v20261230-85: 아침카페 시간대 통합 — 6:50/7:20 테이블로 쪼개지 않고 하나의 '아침 테이블'로 모읍니다.
     서버 조회·오늘 목록에서 group_key 필터를 빼고, 인증 저장/전송의 group_key 기록은 나중에 다시 나눌 수 있게 그대로 둡니다.
     localStorage tinyme.alarm.v1 = { enabled: true, soundId: 'acoustic' } (기본 acoustic 추천 · 알람 사용 ON) */
  var ALARM_LOCAL = 'tinyme.alarm.v1';
  var LOOKMAL_EN_META = 'https://jisun0914-dotcom.github.io/daily-english-reading/today.json';
  var LOOKMAL_EN_BASE = 'https://jisun0914-dotcom.github.io/daily-english-reading/';
  var MORNING_NEWS_META = 'https://jisun0914-dotcom.github.io/morning-news/today.json';
  var MORNING_NEWS_BASE = 'https://jisun0914-dotcom.github.io/morning-news/';
  var ALARM_SOUNDS = [
    { id: 'acoustic', name: '포근한 어쿠스틱', desc: '통기타·피아노에 부드러운 보컬 · 45초', file: 'audio/morning-tree-alarm-v1-acoustic.mp3' },
    { id: 'energetic', name: '상큼·발랄 업템포', desc: '드럼·손뼉 박자로 벌떡 일어나요 · 46초', file: 'audio/morning-tree-alarm-v2-energetic.mp3' },
    { id: 'instrumental', name: '숲속 카페 연주곡', desc: '가사 없이 마림바·종소리 · 50초', file: 'audio/morning-tree-alarm-v3-instrumental.mp3' },
    { id: 'comic', name: '코믹 비상경보', desc: '팡파르 → 레트로 디스코 급발진 · 45초', file: 'audio/morning-tree-alarm-v4-comic.mp3' },
    { id: 'hiphop', name: '힙합 모닝 랩', desc: '쫀득한 비트에 리듬 타며 눈 뜨기 · 45초', file: 'audio/morning-tree-alarm-v5-hiphop.mp3' },
    { id: 'classic', name: '은은한 모닝 클래식', desc: '펠트 피아노 미니멀 연주 · 48초', file: 'audio/morning-tree-alarm-v7-classic-v2.mp3' },
    { id: 'lookmal_english', name: '📖 오늘의 룩말영어', desc: '매일 새벽 업데이트 · 글·단어는 룩말영어에서', file: null, dynamic: true },
    { id: 'morning_news', name: '📰 오늘의 아침뉴스', desc: '매일 새벽 업데이트 · 날씨·경제·미국증시·금리', file: null, dynamic: true }
  ];
  var ALARM_DEFAULT_SOUND = 'acoustic';
  var alarmPreview = { id: null, audio: null, state: 'idle', token: null };
  /* v20261227-63: 비공개 방문자 통계 (지선님 전용 — 일반 화면에는 버튼·숫자를 노출하지 않음)
     abacus.jasoncameron.dev 무료 카운터. 설정 맨 아래 '방문자 통계' → 4자리 비밀번호 → 통계 시트. */
  var CNT_API = 'https://abacus.jasoncameron.dev';
  var CNT_NS = 'habittree-github-io';
  var VISIT_EXCLUDE_KEY = 'tinyme.exclude_visit';
  var STATS_AUTH_KEY = 'tinyme.stats_auth';
  /* 비밀번호는 평문 대신 해시로만 둔다 ("tinyme-stats:" + 4자리 코드) */
  var STATS_PASS_SHA256 = '3993913ee5ea58a7e9c2aa34b0f421c8465ef1b542ce4221ecf3306dd121df00';
  var STATS_PASS_FNV = 0xa95323ca;
  /* v20261227-59: 모닝 카페 테이블 — 원터치 아침 인사 리액션 3종 */
  var TEAM_REACTS = [
    { key: 'good', emoji: '☕', label: '굿모닝' },
    { key: 'wow', emoji: '👏', label: '대단해요' },
    { key: 'cheer', emoji: '🌿', label: '파이팅' }
  ];
  function groupLabel(key) {
    for (var i = 0; i < GROUPS.length; i++) if (GROUPS[i].key === key) return GROUPS[i].label;
    return '아침카페';
  }
  /* v20261228-67 → 72: 모임 닉네임 저장소(tinyme.nick.v1) — 온보딩(수정 포함) 3/4 이름 칸이 읽고 씁니다. */
  function storedNick() {
    try { return String(localStorage.getItem('tinyme.nick.v1') || '').replace(/\s+/g, ' ').trim().slice(0, 16); } catch (e) { return ''; }
  }
  function applyNickname(v) {
    var nv = String(v || '').replace(/\s+/g, ' ').trim().slice(0, 16);
    if (!nv) return '';
    try { localStorage.setItem('tinyme.nick.v1', nv); } catch (e) {}
    /* 이 기기에 남긴 내 인증의 닉네임도 함께 바꿔 내 폴라로이드에 바로 반영합니다. */
    try {
      var nst = wakeTeamsLocal(), nch = false;
      (nst.checkins || []).forEach(function (x) { if (x && x.nickname !== nv) { x.nickname = nv; nch = true; } });
      if (nch) wakeTeamsSave(nst);
    } catch (e1) {}
    return nv;
  }
  function anonNick() {
    var v = storedNick();
    if (v) return v;
    var A = ['용기있는', '따뜻한', '꾸준한', '반짝이는', '차분한', '씩씩한', '다정한', '성실한'];
    var B = ['새싹', '나무', '산들바람', '햇살', '열매', '물방울', '잎사귀', '별'];
    var n = A[Math.floor(Math.random() * A.length)] + ' ' + B[Math.floor(Math.random() * B.length)] + ' ' + (10 + Math.floor(Math.random() * 90));
    try { localStorage.setItem('tinyme.nick.v1', n); } catch (e) {}
    return n;
  }
  /* v20261230-85: 이 기기를 가리키는 익명 device_id — 로그인 없이 내 사진·전광판 글·좋아요를 구분합니다. */
  function myDeviceId() {
    try {
      var v = localStorage.getItem(DEVICE_LOCAL);
      if (v && /^[a-z0-9_-]{6,40}$/i.test(v)) return v;
    } catch (e) {}
    var n = 'd' + Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
    try { localStorage.setItem(DEVICE_LOCAL, n); } catch (e2) {}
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
    team: { filter: null, loadedKey: null, loading: false, loaded: false, offline: false, server: [], says: {}, openId: null, justLiked: null },
    board: { loading: false, loaded: false, offline: false, server: [] },
    wakeMission: null,
    boardDraft: '',
    cal: null,
    confirm: null,
    coachAI: { key: null, loading: false, data: null, error: null },
    donate: null,
    closeTimer: null,
    notifTimer: null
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
  /* v20261227-55: 기상 행동 표시는 간결하게 '6:50 기상'(단계 시각 기준).
     옛 저장값('6시 50분 알람에 거실 나와 물 한 잔 마시고 기상')도 같은 짧은 문구로 보여 줍니다. */
  function wakeActionText(h, level) {
    if (!h || h.type !== 'wake') return '';
    var t = S.wakeLevelTime(h, level);
    return t ? t + ' 기상' : '';
  }
  function actionTextOf(h, lv, level) {
    return wakeActionText(h, level) || String((lv && lv.action) || '').trim();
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
  /* v20261226-51: 색은 세이지 그린 하나로 고정(v20261226-51) — 1/3 색 선택 칩은 없앱니다. */
  function currentThemeKey() {
    return 'sage';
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
  /* 3D 양모 펠트 나무(v20261222-44 '66일간 아침나무 키우기' · 6 + 30 + 30 = 66) — 지선님 확정 시안 그대로.
     단계별 본체 이미지(seed/sprout/sapling/tree) 위에 수관 15슬롯×2겹 = 30자리의
     펠트 꽃(최대 30송이) · 펠트 열매(최대 30알)를 오버레이로 얹습니다. 좌표는 860×860 정사각 캔버스.
     [x, y, 크기배율, tier] — tier 0 = 1차 큰 꽃 15자리, tier 1 = 2차 곁꽃 15자리.
     꽃 1~15송이 → 1차, 16~30송이 → 2차(36일 꽃나무 완성!), 37일부터 같은 순서로 열매로 변신(66일 아침나무 완성!). */
  var TREE_CANVAS = 860;
  var TREE_SLOTS = [[386, 118, 1.0, 0], [474, 118, 1.0, 0], [290, 162, 0.98, 0], [570, 162, 0.98, 0], [180, 235, 0.95, 0], [680, 235, 0.95, 0], [374, 232, 1.0, 0], [486, 232, 1.0, 0], [270, 292, 0.98, 0], [590, 292, 0.98, 0], [150, 338, 0.92, 0], [710, 338, 0.92, 0], [338, 372, 1.0, 0], [522, 372, 1.0, 0], [430, 322, 1.0, 0], [366, 148, 0.86, 1], [494, 148, 0.86, 1], [260, 182, 0.843, 1], [600, 182, 0.843, 1], [214, 259, 0.817, 1], [646, 259, 0.817, 1], [404, 262, 0.86, 1], [456, 262, 0.86, 1], [240, 314, 0.843, 1], [620, 314, 0.843, 1], [184, 360, 0.791, 1], [676, 360, 0.791, 1], [310, 390, 0.86, 1], [550, 390, 0.86, 1], [430, 364, 0.86, 1]];
  var TREE_ART_V = '20261222-44';
  function treeDecoHtml(kind, p, diameter) {
    var w = (diameter / TREE_CANVAS * 100);
    var left = (p[0] / TREE_CANVAS * 100), top = (p[1] / TREE_CANVAS * 100);
    return '<span class="qt-deco qt-' + kind + '" style="left:' + left.toFixed(3) + '%;top:' + top.toFixed(3) + '%;width:' + w.toFixed(3) + '%">' +
      '<img src="./assets/trees/' + kind + '.webp?v=' + TREE_ART_V + '" alt="" draggable="false"></span>';
  }
  function treeArtHtml(st, g) {
    var idx = st.index;
    var base = idx <= 0 ? 'seed' : (idx === 1 ? 'sprout' : (idx === 2 ? 'sapling' : 'tree'));
    var fr = Math.max(0, Math.min(TREE_SLOTS.length, parseInt(g.fruitCount, 10) || 0));
    var fl = Math.max(0, Math.min(TREE_SLOTS.length - fr, parseInt(g.flowerCount, 10) || 0));
    var s = '<img class="qt-base" src="./assets/trees/' + base + '.webp?v=' + TREE_ART_V + '" alt="" draggable="false">';
    var i, p, dd;
    for (i = 0; i < fr; i++) {
      p = TREE_SLOTS[i];
      dd = (p[3] === 0 ? 40 : 34) * p[2];
      s += treeDecoHtml('fruit', p, dd);
    }
    for (i = fr; i < fr + fl; i++) {
      p = TREE_SLOTS[i];
      dd = (p[3] === 0 ? 62 : 46) * p[2];
      s += treeDecoHtml('flower', p, dd);
    }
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
      /* v20261226-51: 기상은 단계마다 알람 시각(6:50 → 6:40 → … → 6:00)을 그대로 보여 줍니다. */
      var wakeT = h.type === 'wake' ? (S.wakeTimeText(l.action) || S.wakeTimeText(l.when)) : '';
      var txt = wakeT ? wakeT : (locked ? l.level + '단계' : esc(l.label));
      segs += '<span class="ladder-seg ' + cls + '"></span>';
      labels += '<span class="' + (i === h.currentLevel - 1 ? 'on' : (locked ? 'is-locked' : '')) + '"' + (locked ? ' aria-label="' + (wakeT ? esc(wakeT) : l.level + '단계') + ' 잠김"' : '') + '>' + txt + '</span>';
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
  function questActionsHtml(h) {
    /* v20261226-52: 오늘 메인 초미니멀 — 큰 기상 완료 버튼 하나만.
       v20261227-59: 사용자 요청('없애자')으로 버튼 아래 '최소만 했어요 · 아쉽게 못 했어요' 링크를 삭제했습니다. */
    var isWake = !!(h && h.type === 'wake');
    var mainBtn = isWake
      ? '<button type="button" class="btn btn-primary btn-game" data-action="openWakeMission">' + CHECK + '기상 인증하기</button>'
      : '<button type="button" class="btn btn-primary btn-game" data-action="recordDone">' + CHECK + esc(S.t('questClear')) + '</button>';
    /* v20270101-87: '공휴일 쉬기'는 3/4 '이름과 기상송을 정해요'의 알람 사용 바로 아래 스위치로 옮겼습니다.
       오늘 화면에는 그 버튼을 두지 않고 기상 인증하기 버튼 하나만 남깁니다. */
    return '<div class="actions">' + mainBtn + '</div>';
  }
  /* v20261226-51: 기상 특화 3요소를 오늘 화면에 한 줄씩만 — 일어나서 하고 싶은 일 · 목표 취침 · 주말 유지 */
  function wakeNotesHtml(h) {
    var purpose = String(h.wakePurpose || '').trim();
    var bed = S.wakeBedOf(h);
    var wakeT = S.wakeLevelTime(h);
    var dow = S.today().getDay();
    var weekend = dow === 0 || dow === 6;
    var lines = '';
    if (purpose) lines += '<p class="wn-purpose"><span aria-hidden="true">🌅</span> ' + esc(purpose) + '</p>';
    if (bed) lines += '<p class="wn-bed">오늘 밤 목표 취침 <b class="num">' + bed + '</b> · 7시간 수면</p>';
    if (weekend && h.wakeWeekend !== false && wakeT) lines += '<p class="wn-week">주말에도 ' + wakeT + ' 기상</p>';
    return lines ? '<div class="wake-notes">' + lines + '</div>' : '';
  }
  /* ---------------- 습관을 위한 환경 만들기 (접기·펼치기) ---------------- */
  /* 오늘 하루 체크 상태는 habit.envDone[todayKey] = [bool, ...] 로 항목 수만큼 보관합니다.
     설계(3단계)의 환경 세팅 문구·선택 상태(envs / envChecked)와 같은 데이터를 씁니다. */
  function envDoneOf(h, k) {
    var envs = envListOf(h);
    var map = (h && h.envDone && typeof h.envDone === 'object' && !Array.isArray(h.envDone)) ? h.envDone : {};
    var arr = Array.isArray(map[k]) ? map[k] : [];
    return envs.map(function (t, i) { return !!String(t || '').trim() && arr[i] === true; });
  }
  /* v20261227-56: 사용자 피드백('이전버전이낫다- 알약빼고 환경셋팅은 그냥 바로 화면에 보이게') —
     나무 위 '🌱 환경 체크 0/N' 알약과 하단 시트를 걷어 내고,
     '6일 · 30일 · 30일' 진행 막대 바로 아래(나무 아래 원래 자리)에
     저장된 환경 체크 항목을 처음부터 펼쳐서 바로 보여 줍니다. (아코디언·접기 없음)
     카드가 길어지지 않도록 콤팩트한 패딩·간격으로 조정합니다. */
  function envCountOf(h) {
    var envs = envListOf(h), k = todayKey();
    var done = envDoneOf(h, k);
    var total = 0, count = 0;
    envs.forEach(function (t, i) { if (!String(t || '').trim()) return; total++; if (done[i]) count++; });
    return { total: total, count: count };
  }
  function envDirectHtml(h) {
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
    if (!total) return '';
    var pct = Math.round(count / total * 100);
    var all = count >= total;
    return '<div class="env-direct' + (all ? ' is-all' : '') + '" aria-label="환경 체크 ' + count + '/' + total + '">' +
      '<div class="env-direct-head">' +
        '<span class="env-ico" aria-hidden="true">' + (all ? '✓' : '🌿') + '</span>' +
        '<span class="env-k">환경 체크</span>' +
        '<b class="env-count num">' + count + '/' + total + '</b>' +
      '</div>' +
      '<div class="env-bar" role="presentation"><span style="width:' + pct + '%"></span></div>' +
      '<div class="env-list env-direct-list">' + rows + '</div>' +
      '<div class="env-foot"><span class="env-note">의지보다 환경이 좋은 습관을 만들어요.</span>' +
      '<button type="button" class="env-edit" data-action="editEnvItems" data-id="' + h.id + '">수정</button></div>' +
    '</div>';
  }
  /* ---------------- v20261227-57 기상 인증: 보상 사진 · ±10분 창(v59) · 타임스탬프 ---------------- */
  function pad2n(n) { n = parseInt(n, 10) || 0; return (n < 10 ? '0' : '') + n; }
  function minClockLabel(min) {
    min = ((min % 1440) + 1440) % 1440;
    return Math.floor(min / 60) + ':' + pad2n(min % 60);
  }
  /* v20261227-57: 오늘 화면 상단의 얇은 환경 캡션 — 아래 '환경 체크' 박스를 대신합니다.
     예전 저장값 `23:50 전에 눕기 (7시간 수면)`은 한글 `11시 50분 전에 자기`로 매핑해 보여 줍니다. */
  function wakeEnvDisplayText(h, text) {
    var s = String(text || '').trim();
    if (s.indexOf(WAKE_BED_OLD_MARK) >= 0) {
      var m = s.match(/(\d{1,2}):(\d{2})/);
      var ko = m ? wakeBedKorean(pad2n(parseInt(m[1], 10) % 24) + ':' + m[2]) : '';
      if (!ko) ko = wakeBedKorean(S.wakeBedOf(h) || '');
      if (ko) return ko + ' 전에 자기';
    }
    return s;
  }
  function todayEnvCaptionHtml(h) {
    var isWake = !!(h && h.type === 'wake');
    var envs = envListOf(h);
    var ck = Array.isArray(h.envChecked) ? h.envChecked : [];
    var done = envDoneOf(h, todayKey());
    var out = '';
    envs.forEach(function (t, i) {
      var s = String(t || '').trim();
      if (!s || ck[i] === false) return;
      if (isWake) s = wakeEnvDisplayText(h, s);
      var on = !!done[i];
      out += (out ? '<span class="tec-sep" aria-hidden="true">·</span>' : '') +
        '<button type="button" class="tec-item' + (on ? ' is-on' : '') + '" data-action="toggleEnvItem" data-idx="' + i + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(s) + '</button>';
    });
    return out ? '<p class="today-env-cap" aria-label="오늘의 환경">' + out + '</p>' : '';
  }
  function wakeRewardOf(h) {
    /* v20261227-58: 3/3 보상은 h.wakePurpose 에 저장합니다. 예전 저장값·백업에서 보상 문구가
       다른 필드(옛 단계별 reward, wakeReward, purpose 등)에 남아 있으면 그 값을 찾아 보여 줍니다. */
    if (!h) return WAKE_DEFAULT_REWARD;
    var cands = [h.wakePurpose, h.wakeReward, h.wakePurposeText, h.purpose, h.morningReward, h.afterWake, h.immediateReward, h.reward, h.rewardText];
    if (Array.isArray(h.levels)) {
      var curLv = h.levels[(parseInt(h.currentLevel, 10) || 1) - 1] || h.levels[0];
      if (curLv) cands.push(curLv.reward);
      for (var li = 0; li < h.levels.length; li++) if (h.levels[li]) cands.push(h.levels[li].reward);
    }
    for (var ci = 0; ci < cands.length; ci++) {
      var v = String(cands[ci] || '').replace(/\s+/g, ' ').trim();
      if (v) return v.slice(0, 40);
    }
    return WAKE_DEFAULT_REWARD;
  }
  function wakeTargetMinOf(h) {
    var m = String(S.wakeLevelTime(h) || '').match(/^(\d{1,2}):(\d{2})$/);
    if (!m) return -1;
    return (parseInt(m[1], 10) % 24) * 60 + parseInt(m[2], 10);
  }
  /* 현재 단계 목표 시각 ±10분 — 예: 1단계 6:50 → 6:40~7:00 (v20261227-59) */
  function wakeWindowOf(h) {
    var t = wakeTargetMinOf(h);
    if (t < 0) return null;
    return {
      target: t, targetText: minClockLabel(t),
      start: t - WAKE_WINDOW_MIN, end: t + WAKE_WINDOW_MIN,
      startText: minClockLabel(t - WAKE_WINDOW_MIN), endText: minClockLabel(t + WAKE_WINDOW_MIN),
      label: minClockLabel(t - WAKE_WINDOW_MIN) + '~' + minClockLabel(t + WAKE_WINDOW_MIN)
    };
  }
  function wakeWindowState(h, at) {
    var w = wakeWindowOf(h);
    if (!w) return { win: null, state: 'none', inWindow: false, label: '', targetText: '', startText: '', endText: '' };
    var now = at ? new Date(at) : S.today();
    var cur = now.getHours() * 60 + now.getMinutes();
    var state = cur < w.start ? 'before' : (cur > w.end ? 'after' : 'in');
    return { win: w, state: state, inWindow: state === 'in', label: w.label, targetText: w.targetText, startText: w.startText, endText: w.endText, nowMin: cur };
  }
  function wakeStampLabel(d) {
    d = d || new Date();
    return d.getFullYear() + '.' + pad2n(d.getMonth() + 1) + '.' + pad2n(d.getDate()) + ' ' + pad2n(d.getHours()) + ':' + pad2n(d.getMinutes());
  }
  /* v20261228-68: '아침나무' 워터마크 — 미니 새싹 라인 아이콘 + '아침나무' + 작은 영문 'MORNING TREE'.
     보상 사진 Canvas 합성과 화면 오버레이(CSS .wake-wm)가 같은 도형·비율(폭 44% · 오른쪽 5% · 위 5%)을 씁니다. */
  var WAKE_WM_W = 0.44, WAKE_WM_R = 0.05, WAKE_WM_T = 0.05;
  var WAKE_WM_ICON = 'M18 44.5V22.5M11 45.5h14M18 28.5c.8-8 6.8-13 15-14-1 8-7 13.5-15 14ZM18 37.5c-.8-6-5-10-12.5-11.2 1 6 5.2 10.5 12.5 11.2Z';
  function wakeWmHtml() {
    return '<span class="wake-wm" aria-hidden="true"><svg viewBox="0 0 140 52" focusable="false">' +
      '<path class="wake-wm-ic" d="' + WAKE_WM_ICON + '"/>' +
      '<text class="wake-wm-name" x="40" y="30.5">아침나무</text>' +
      '<text class="wake-wm-sub" x="41.5" y="44.5">MORNING TREE</text>' +
    '</svg></span>';
  }
  /* 보상 사진을 최대 720px JPEG(quality 0.72)로 줄이고, 아래 딥그린 스크림 위에 촬영 시각을 각인
     v20261228-65: 좌하단 보조 라벨('아침나무 · 1단계 6:50 · 연습')을 빼고 날짜·시간만 남깁니다.
     오른쪽 위에는 '아침나무' 로고 스탬프를 합성합니다. */
  function stampWakePhoto(src, meta, cb) {
    var img = new Image();
    img.onload = function () {
      try {
        /* v20261228-74: 먼저 1:1 정사각형 중앙 크롭 — 세로(3:4·9:16)·가로(16:9) 사진도 결과는 정확히 1:1 정사각.
           폴라로이드(1:1 cover)·확대 시트 어디서도 우상단 '아침나무' 워터마크와 좌하단 날짜·시간이 1px도 잘리지 않습니다. */
        var MAX = 960;
        var sw = img.naturalWidth || img.width || MAX, sh = img.naturalHeight || img.height || MAX;
        var side = Math.max(1, Math.min(sw, sh));
        var sx = Math.max(0, Math.floor((sw - side) / 2)), sy = Math.max(0, Math.floor((sh - side) / 2));
        var outSide = Math.max(1, Math.round(Math.min(side, MAX)));
        var cw = outSide, ch = outSide;
        var cv = document.createElement('canvas');
        cv.width = cw; cv.height = ch;
        var ctx = cv.getContext('2d');
        ctx.drawImage(img, sx, sy, side, side, 0, 0, cw, ch);
        var gh = Math.max(76, Math.round(ch * 0.30));
        var grd = ctx.createLinearGradient(0, ch - gh, 0, ch);
        grd.addColorStop(0, 'rgba(16,36,24,0)');
        grd.addColorStop(0.42, 'rgba(16,36,24,0.40)');
        grd.addColorStop(1, 'rgba(12,28,19,0.84)');
        ctx.fillStyle = grd;
        ctx.fillRect(0, ch - gh, cw, gh);
        var pad = Math.max(12, Math.round(cw * 0.045));
        var big = Math.max(18, Math.round(cw * 0.062));
        var small = Math.max(11, Math.round(cw * 0.032));
        var bigBase = ch - pad;
        ctx.textAlign = 'left';
        ctx.textBaseline = 'alphabetic';
        ctx.shadowColor = 'rgba(0,0,0,0.5)';
        ctx.shadowBlur = Math.round(big * 0.32);
        ctx.shadowOffsetY = Math.max(1, Math.round(big * 0.05));
        ctx.fillStyle = '#FFFFFF';
        ctx.font = '700 ' + big + 'px Pretendard, "Noto Sans KR", system-ui, -apple-system, sans-serif';
        ctx.fillText(meta.stamp || '', pad, bigBase);
        if (meta.badge) {
          ctx.textAlign = 'right';
          ctx.font = '700 ' + small + 'px Pretendard, "Noto Sans KR", system-ui, -apple-system, sans-serif';
          ctx.fillText(meta.badge, cw - pad, bigBase);
        }
        /* v20261228-68: 오른쪽 위 '아침나무' 워터마크 — CSS(.wake-wm)와 같은 비율(폭 44% · 오른쪽 5% · 위 5%).
           새싹 라인 아이콘 + '아침나무' + 작은 'MORNING TREE', 박스 없이 흰색 + 은은한 그림자만. */
        var wmW = Math.max(72, Math.round(cw * WAKE_WM_W));
        var wmS = wmW / 140;
        ctx.save();
        ctx.shadowColor = 'rgba(0,0,0,0.55)';
        ctx.shadowBlur = Math.max(2, Math.round(wmW * 0.04));
        ctx.shadowOffsetY = Math.max(1, Math.round(wmW * 0.012));
        ctx.strokeStyle = 'rgba(255,255,255,0.96)';
        ctx.fillStyle = 'rgba(255,255,255,0.96)';
        ctx.lineWidth = 2.6;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        ctx.translate(cw - Math.round(cw * WAKE_WM_R) - wmW, Math.round(ch * WAKE_WM_T));
        ctx.scale(wmS, wmS);
        ctx.stroke(new Path2D(WAKE_WM_ICON));
        ctx.textAlign = 'left';
        ctx.textBaseline = 'alphabetic';
        ctx.font = '600 22.5px Pretendard, "Noto Sans KR", system-ui, -apple-system, sans-serif';
        try { ctx.letterSpacing = '1.2px'; } catch (eLs) {}
        ctx.fillText('아침나무', 40, 30.5);
        ctx.fillStyle = 'rgba(255,255,255,0.82)';
        ctx.font = '600 7.2px Pretendard, "Noto Sans KR", system-ui, -apple-system, sans-serif';
        try { ctx.letterSpacing = '3.4px'; } catch (eLs2) {}
        ctx.fillText('MORNING TREE', 41.5, 44.5);
        ctx.restore();
        var out = cv.toDataURL('image/jpeg', 0.72);
        var b64 = out.replace(/^data:image\/jpeg;base64,/, '');
        var bytes = Math.round(b64.length * 3 / 4);
        cb({ dataUrl: out, width: cw, height: ch, bytes: bytes });
      } catch (e) { cb(null); }
    };
    img.onerror = function () { cb(null); };
    img.src = src;
  }
  function rewardOf(h, levelNum) {
    if (!h || !h.levels) return '';
    var lv = h.levels[Math.min(h.levels.length || 5, Math.max(1, parseInt(levelNum, 10) || h.currentLevel || 1)) - 1];
    return String(lv && lv.reward || '').trim();
  }
  function questRecordHtml(h, log) {
    var cleared = S.isSuccess(log);
    var line = '', sub = '', missed = false, mark = '✓';
    /* v20261228-66 → 67: 목표 시각(±10분) 밖에 찍은 사진은 '시간 외 기상 기록' —
       성공 도장·연속일·선물상자는 그대로 없고, 사진은 모임 테이블에만 올라갑니다.
       기상 시각 안에 다시 찍으면 성공으로 바뀔 수 있게 '기상 인증하기' 버튼을 함께 둠니다. */
    if (log.status === 'offtime') {
      /* v20261228-70: 오늘 카드 '시간 외 기상 기록' 안내를 한 줄로 정리 —
         두 줄로 접혀 '올렸어요.'만 외톨이로 남던 문구를 짧게 줄이고, 구분선·버튼과의 여백은 CSS에서 정돈합니다. */
      return '<div class="record-panel is-offtime">' +
          '<div class="rp-head"><span class="mark" aria-hidden="true">·</span><span class="rp-line">늦었지만 함께한 아침</span></div>' +
          '<p class="record-sub">도장 없이 아침카페에 올라갔어요</p>' +
        '</div>' + questActionsHtml(h);
    }
    if (log.status === 'done') {
      line = '오늘도 성공했어요!';
      /* 완료 카드의 'LEVEL n · m분 실천 완료' 요약 줄은 중복이라 없앴습니다(v20261218-23). */
    } else if (log.status === 'partial' && log.met) {
      line = '최소 습관 달성';
    } else if (log.status === 'partial') {
      line = '조금 했어요';
      /* v20261227-55: 기상은 '2분 실행' 대신 간결하게 — 실행 시간 입력칸이 없어졌습니다. */
      sub = h.type === 'wake' ? '최소 기준엔 못 미쳤어요' : (fmtMinutes(log.minutes) + ' 실행 · 최소 기준엔 못 미쳤어요');
      missed = true; mark = '·';
    } else if (log.status === 'rest') {
      /* v20270101-86 → 87: 공휴일 쉬기 — 오늘 화면에는 '오늘 쉬어요' 한 줄 안내만 조용히 보여 주고,
         기상 인증하기 버튼은 그대로 둡니다(쉬는 날에도 직접 인증하고 싶으면 할 수 있게). */
      return '<div class="record-panel is-rest">' +
          '<div class="rp-head"><span class="mark" aria-hidden="true">–</span><span class="rp-line">오늘 쉬어요</span></div>' +
        '</div>' + questActionsHtml(h);
    } else {
      line = '오늘은 못 했어요';
      sub = log.reason ? '이유 · ' + esc(log.reason) : '이유를 남겨 주세요.';
      missed = true; mark = '–';
    }
    /* 보상은 완료 순간 선물상자(v20261217-19)에서 보여 줍니다.
       카드 완료 영역의 '🎁 나를 위한 보상' 한 줄은 중복이라 없앴습니다(v20261218-20).
       체감 난이도 질문(가뿐해요/딱 좋아요/좀 버거워요)과 난이도별 내일 안내 줄도
       완료 화면에서 빼고(v20261218-29) 결과 배지만 남겼습니다.
       v20261227-62: 사용자 요청으로 '오늘 기록 보기 ›' 링크를 완전히 삭제했습니다. */
    return '<div class="record-panel' + (missed ? ' is-missed' : '') + (cleared ? ' is-cleared' : '') + '">' +
        '<div class="rp-head"><span class="mark" aria-hidden="true">' + mark + '</span><span class="rp-line">' + line + '</span></div>' +
        (sub ? '<p class="record-sub">' + sub + '</p>' : '') +
      '</div>';
  }
  function planLineHtml(lv) {
    var parts = [String(lv && lv.when || '').trim(), String(lv && lv.where || '').trim()].filter(function (x) { return !!x; });
    if (!parts.length) return '';
    return '<div class="tm-plan">' + esc(parts.join(' · ')) + '</div>';
  }
  /* 성장 코스 미리 공지(v20261222-44) — 나무 아래 미니멀 한 줄들, 박스·배지 없음.
     모토: 66일간 아침나무 키우기 · 과정: 씨에서 나무까지 6일 · 꽃나무 30일(7~36일) · 아침나무 30일(37~66일)
     36일째 '꽃나무 완성!', 66일째 '아침나무 완성!' 축하 한 줄을 굵게 강조합니다. */
  var GROWTH_MOTTO = '66일간 아침나무 키우기';
  var GROWTH_COURSE = ['씨에서 나무까지 6일', '꽃나무 30일(7~36일)', '아침나무 30일(37~66일)'];
  function growthCourseIndex(d) {
    if (d <= 6) return 0;
    if (d <= 36) return 1;
    return 2;
  }
  function growthGuideHtml(g, h) {
    var isWake = !!(h && h.type === 'wake');
    /* v20261226-52: 기상은 66일 진행 바 한 줄(6일 · 30일 · 30일 + 66일 중 N일째)만 남깁니다. */
    if (isWake) return wakeCourseHtml(g, h);
    var now = growthCourseIndex(g.successDays);
    return '<p class="growth-guide" aria-label="성장 코스">' + GROWTH_COURSE.map(function (t, i) {
      return '<span class="gg' + (i === now ? ' is-now' : '') + '">' + t + '</span>';
    }).join(' · ') + '</p>';
  }
  /* v20261227-59: 사용자 지정 '6칸 30칸 30칸' — 66일 진행을 실제 칸으로 보여 줍니다.
     적응기 6칸(2×3) · 당기기 칸(10×3) · 정착기 칸(10×3)을 3행 그리드로 나란히 두고,
     완료한 날만큼 칸을 채웁니다(완료 = 진한 세이지, 오늘 채울 차례 = 연한 세이지 테두리, 나머지 = 크림그레이).
     단계 수가 '지금 → 목표' 차이에 따라 달라지므로(2~11단계) 칸 수도 동적으로 그립니다.
     예) 6단계(6:50→6:00) 6+30+30 / 4단계(6:30→6:00) 6+20+40 */
  /* v20261228-78: 66일 도장판 시간별 6색 그라데이션 — '아침 햇살 → 숲'
     1단계(가장 늦은 시각, 예 6:50) 피치 살구 → 6단계(목표 시각, 예 6:00) 포레스트 그린.
     도장은 찍힌 날의 단계(시간대) 색으로 고정 — 나중에 단계가 올라가도 예전 도장은 그대로입니다.
     저장할 때 그날의 단계 스냅샷(stampTone · stageIdx · stageLevel · stageTotal · stageClock · stageGoal)을
     기록(logs[date])에 함께 남기고, 단계 수가 6이 아니어도(2~11단계) 6색 사이에 자연스럽게 매핑합니다. */
  var WAKE_STAMP_TONES = ['#E7B18F', '#E8CF82', '#BBD38F', '#8BC3A0', '#5B9E75', '#2E6B47'];
  function wakeStampToneFromStage(stageIdx, stageTotal) {
    var n = Math.max(1, parseInt(stageTotal, 10) || 1);
    var i = Math.max(0, Math.min(n - 1, parseInt(stageIdx, 10) || 0));
    if (n <= 1) return 5;
    return Math.round((i / (n - 1)) * (WAKE_STAMP_TONES.length - 1));
  }
  /* 오늘 기상 인증을 저장할 때 기록에 함께 남길 단계 스냅샷 (목표 위치·시각 포함) */
  function wakeStageStampMeta(h) {
    var levels = (h && Array.isArray(h.levels)) ? h.levels : [];
    var total = Math.max(1, levels.length || 6);
    var level = Math.max(1, Math.min(total, parseInt(h && h.currentLevel, 10) || 1));
    var plan = null;
    try { plan = S.wakePlanOf(h); } catch (e) { plan = null; }
    var clock = '';
    try { clock = S.wakeLevelTime(h, level) || ''; } catch (e2) { clock = ''; }
    var start = plan ? S.wakeClockShort(plan.start) : '';
    var goal = plan ? S.wakeClockShort(plan.goal) : '';
    var tone = wakeStampToneFromStage(level - 1, total);
    /* 시간 위치(지금 → 목표)가 읽히면 그 비율로 한 번 더 맞춥니다(귀납적으로 같은 결과). */
    if (plan && plan.times && plan.times.length === total && plan.diff > 0) {
      var tm = plan.times[level - 1];
      var pos = ((plan.start - tm) % 1440 + 1440) % 1440;
      if (pos <= plan.diff) tone = Math.round((pos / plan.diff) * (WAKE_STAMP_TONES.length - 1));
    }
    tone = Math.max(0, Math.min(WAKE_STAMP_TONES.length - 1, tone));
    return {
      stampTone: tone, stageIdx: level - 1, stageLevel: level, stageTotal: total,
      stageClock: clock, stageStart: start, stageGoal: goal,
      targetMin: plan ? plan.goal : -1
    };
  }
  /* 기록 하나의 도장 색 인덱스(0~5) — 저장 당시의 색(stampTone)이 우선,
     예전 기록은 남아 있는 단계 정보(stageIdx/stageLevel/level)로 매핑하고, 아무것도 없으면 1단계 색(피치)으로 폴백. */
  function wakeStampToneOfLog(h, log) {
    if (!log) return 0;
    if (log.stampTone !== undefined && log.stampTone !== null && log.stampTone !== '') {
      var t = parseInt(log.stampTone, 10);
      if (isFinite(t) && t >= 0 && t <= 5) return t;
    }
    var total = (h && Array.isArray(h.levels) && h.levels.length) || 6;
    if (log.stageIdx !== undefined && log.stageIdx !== null && log.stageIdx !== '') {
      return wakeStampToneFromStage(log.stageIdx, log.stageTotal || total);
    }
    if (log.stageLevel !== undefined && log.stageLevel !== null && log.stageLevel !== '') {
      return wakeStampToneFromStage((parseInt(log.stageLevel, 10) || 1) - 1, log.stageTotal || total);
    }
    if (log.level !== undefined && log.level !== null && log.level !== '') {
      return wakeStampToneFromStage((parseInt(log.level, 10) || 1) - 1, total);
    }
    return 0;
  }
  /* 완료한 날(도장판에 채워진 칸)의 날짜순 색 인덱스 목록 */
  function wakeStampTones(h, count) {
    var logs = (h && h.logs) || {};
    var keys = Object.keys(logs).sort();
    var out = [];
    for (var i = 0; i < keys.length && out.length < count; i++) {
      var l = logs[keys[i]];
      if (S.isSuccess(l)) out.push(wakeStampToneOfLog(h, l));
    }
    while (out.length < count) out.push(0);
    return out;
  }
  function wakeCellsGroupHtml(n, offset, doneTotal, tones) {
    n = Math.max(1, parseInt(n, 10) || 1);
    var cols = Math.ceil(n / 3);
    var cells = '';
    for (var i = 0; i < n; i++) {
      var g = offset + i;
      var cls = g < doneTotal ? ' is-done' : (g === doneTotal ? ' is-next' : '');
      var tone = (g < doneTotal && tones && tones[g] != null) ? tones[g] : 0;
      var toneAttr = g < doneTotal ? ' data-tone="' + tone + '"' : '';
      cells += '<i class="wc-cell' + cls + '"' + toneAttr + '></i>';
    }
    return '<div class="wc-grp" data-cells="' + n + '" data-cols="' + cols + '" style="grid-template-columns:repeat(' + cols + ',minmax(0,1fr))">' + cells + '</div>';
  }
  function wakeCourseHtml(g, h) {
    var d = Math.max(0, parseInt(g.successDays, 10) || 0);
    var plan = null;
    try { plan = S.wakePlanOf(h); } catch (e) { plan = null; }
    if (!plan) plan = { adapt: 6, climb: 30, settle: 30, total: 66 };
    var adapt = plan.adapt, climb = plan.climb, settle = plan.settle;
    var total = adapt + climb + settle;
    var dayN = Math.min(total, d);
    var colsA = Math.ceil(adapt / 3), colsC = Math.ceil(climb / 3), colsS = Math.ceil(settle / 3);
    var nowSeg = d < adapt ? 0 : (d < adapt + climb ? 1 : 2);
    var gridCols = 'grid-template-columns:' + colsA + 'fr ' + colsC + 'fr ' + colsS + 'fr';
    var grpGap = 'column-gap:' + (colsA + colsC + colsS > 26 ? 4 : 6) + 'px';
    var tones = wakeStampTones(h, dayN);
    return '<div class="wake-course" data-day="' + dayN + '" data-total="' + total + '" aria-label="기상 성장 코스 ' + adapt + ' + ' + climb + ' + ' + settle + ' = ' + total + '일 중 ' + dayN + '일 완료">' +
      '<div class="wc-count"><b class="num">' + dayN + '</b> / 66일</div>' +
      '<div class="wc-grid" style="' + gridCols + ';' + grpGap + '">' +
        wakeCellsGroupHtml(adapt, 0, dayN, tones) +
        wakeCellsGroupHtml(climb, adapt, dayN, tones) +
        wakeCellsGroupHtml(settle, adapt + climb, dayN, tones) +
      '</div>' +
      '<div class="wc-labels" style="' + gridCols + ';' + grpGap + '">' +
        '<span class="' + (nowSeg === 0 ? 'is-now' : '') + '">' + adapt + '일</span>' +
        '<span class="' + (nowSeg === 1 ? 'is-now' : '') + '">' + climb + '일</span>' +
        '<span class="' + (nowSeg === 2 ? 'is-now' : '') + '">' + settle + '일</span>' +
      '</div></div>';
  }
  function questTreeHtml(h, st) {
    st = st || S.stage(h);
    var g = S.growthOf(st.successDays != null ? st.successDays : S.metrics(h).successDays);
    return '<div class="quest-tree" id="questTree" data-stage="' + st.index + '" data-stage-name="' + esc(st.name) + '" data-flowers="' + g.flowerCount + '" data-fruits="' + g.fruitCount + '" data-day="' + g.successDays + '">' +
      '<div class="qt-svg">' + treeArtHtml(st, g) + '</div>' +
      '</div>';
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
  /* v20261228-74: 오늘 카드가 화면 높이를 꽉 채우면서, 환경 항목이 많아 나무 스테이지가 좁아졌을 때만
     나무를 그 높이에 맞춰 정사각 그대로 살짝 줄입니다(넘쳐 잘리는 일 없게). 보통 2~3개면 --tree-size 그대로. */
  function fitTodayTree() {
    var card = document.getElementById('questCard');
    if (!card) return;
    var tree = card.querySelector('.quest-tree');
    var svg = card.querySelector('.qt-svg');
    if (!tree || !svg) return;
    card.style.removeProperty('--tree-size');
    var avail = tree.clientHeight;
    var want = svg.getBoundingClientRect().height;
    if (avail > 0 && want > avail + 0.5) {
      card.style.setProperty('--tree-size', Math.max(120, Math.floor(avail)) + 'px');
    }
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
    /* v20270101-86: 쉬는 날은 '두 번 거름'에 넣지 않습니다. */
    if (S.isRestAt(h, k1) || S.isRestAt(h, k2)) return false;
    return !S.isSuccess(S.logOf(h.id, k2)) && !S.isSuccess(S.logOf(h.id, k1));
  }
  function yesterdayMissed(h) {
    var y = yesterdayLogOf(h);
    return y.valid && !!(y.log && y.log.status === 'missed');
  }
  function questCardHtml(h) {
    var m = S.metrics(h);
    var st = S.stage(h);
    var lv = h.levels[h.currentLevel - 1] || {};
    var log = S.logOf(h.id, todayKey());
    /* v20270101-86: 오늘이 쉬는 날(restDays)인데 기록이 없어도 오늘 카드는 '오늘 쉬어요' 상태로 보입니다. */
    if (!log && S.isRestDay(todayKey())) log = { status: 'rest' };
    var cleared = !!(log && S.isSuccess(log));
    var wakeT = h.type === 'wake' ? (S.wakeTimeText(lv.action) || S.wakeTimeText(lv.when)) : '';
    var g = S.growthOf(m.successDays);
    /* v20261226-52: 오늘 메인 초미니멀 — 360×780 한 화면에 스크롤 없이 들어오게
       상단 `성공 N일째 · 수정` → 큰 기상 시각 한 줄 → 나무 → 66일 진행 바 한 줄 → 환경 체크 한 줄 → 기상 완료 버튼만 남깁니다.
       긴 정체성 인용구·행동 카드 박스·두 번 거르기 경고·습관 성장 단계 막대·긴 성장 코스 설명은 뺐습니다. */
    var isWake = h.type === 'wake';
    /* v20261226-54: 오늘 상단을 위계 있는 시계 타이포로 — 작은 '1단계' 알약 + 큰 시각 '6:50'(40px 안팜, 딥 그린)
       v20261227-55: 큰 시각 바로 오른쪽(baseline)에 작은 '기상'(15.5px·500·#4E6B55)을 붙입니다.
       v20261227-56: '오늘 밤 취침 23:50' 줄을 큰 시각 바로 아래에 다시 보여 주고(v54 스타일),
       나무 위 '환경 체크' 알약은 없앴습니다 — 환경 체크는 '6일 · 30일 · 30일' 막대 아래에 바로 펼쳐 보입니다. */
    var wakeClock = isWake ? String(wakeT || lv.label || '').trim() : '';
    var hero = isWake ? esc(wakeClock) + '<span class="today-hero-unit">기상</span>' : esc(lv.action || '');
    var envCap = todayEnvCaptionHtml(h);
    var headSubHtml = '', sub = '';
    if (isWake) {
      var bedT = S.wakeBedOf(h);
      if (bedT) sub = '오늘 밤 취침 <b class="num">' + esc(bedT) + '</b>';
      headSubHtml = envCap || (sub ? '<p class="today-hero-sub">' + sub + '</p>' : '');
    } else {
      sub = esc([String(lv.when || '').trim(), String(lv.where || '').trim()].filter(function (x) { return !!x; }).join(' · '));
      headSubHtml = (sub ? '<p class="today-hero-sub">' + sub + '</p>' : '') + envCap;
    }
    var envCnt = envCountOf(h).total;
    return '<div class="card today-card quest-card' + (cleared ? ' is-cleared' : '') + '" id="questCard" data-env-n="' + envCnt + '">' +
      '<div class="quest-top">' +
        '<span class="qt-topright"><button type="button" class="quest-edit" data-action="editHabit" data-id="' + h.id + '">' + S.t('edit') + '</button></span>' +
      '</div>' +
      /* v20261228-73: '1단계' 알약을 큰 시각 왼쪽 같은 줄로 — [1단계]  6:50 기상 (수평 가운데 정렬 · gap 10px) */
      '<div class="today-head">' +
        '<div class="today-head-row">' +
          (isWake ? '<span class="today-level">' + h.currentLevel + '단계</span>' : '') +
          '<h1 class="today-hero' + (isWake ? ' today-hero-clock num' : ' is-act') + '">' + hero + '</h1>' +
        '</div>' +
        headSubHtml +
      '</div>' +
      questTreeHtml(h, st) +
      growthGuideHtml(g, h) +
      (log ? questRecordHtml(h, log) : questActionsHtml(h)) +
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
        var rest = !done && (!!(l && l.status === 'rest') || (!l && S.isRestDay(k)));
        var lv = x.levels[x.currentLevel - 1] || { action: '' };
        return '<button type="button" class="oq-row" data-action="pickHabit" data-id="' + x.id + '">' +
          '<span class="oq-dot" style="background:' + S.themeOf(x.theme).vars['--sage'] + '"></span>' +
          '<span class="oq-body"><span class="oq-name">' + esc(x.title) + '</span>' +
          '<span class="oq-act">' + x.currentLevel + '단계 · ' + esc(actionTextOf(x, lv)) + '</span></span>' +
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
      '<div class="detail-item"><span class="k">오늘 행동</span><span class="v">' + esc(actionTextOf(h, lv) || '—') + '</span></div>' +
      '<div class="detail-item"><span class="k">최소 성공 기준 (1단계)</span><span class="v">' + esc(wakeActionText(h, 1) || h.minSuccess) + '</span></div>' +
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
    var canRestart = st.index >= 4 || S.fruitInfo(h).donated > 0;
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

  /* ---------------- 시간대별 기상 모임 (v20261226-51) ----------------
     모임 탭을 6:50 팀 ~ 6:00 팀으로 전환했습니다. 내 현재 기상 단계 시간대 팀이 기본 선택되고
     다른 팀을 눌러 둘러볼 수 있습니다. 오늘 물 한 잔 미션을 마치면 내 팀의 오늘 기상 인증으로
     바로 반영됩니다(이 기기 localStorage + 기존 Supabase habit_group_cheers 를 그대로 재사용,
     서버에 닿지 않으면 이 기기에만 저장). */
  function wakeTeamsLocal() {
    var o = {};
    try { o = JSON.parse(localStorage.getItem(WAKE_TEAMS_LOCAL) || '{}') || {}; } catch (e) { o = {}; }
    var likes = (o.likes && typeof o.likes === 'object') ? o.likes : {};
    var reacts = (o.reacts && typeof o.reacts === 'object') ? o.reacts : {};
    /* v20261227-59: v58의 단일 '👏 응원'(likes) → 원터치 리액션 3종 중 '👏 대단해요'로 옮깁니다. */
    Object.keys(likes).forEach(function (id) {
      if (likes[id] && !reacts[id]) reacts[id] = { wow: 1 };
    });
    return { checkins: Array.isArray(o.checkins) ? o.checkins : [], likes: likes, reacts: reacts };
  }
  /* v20261227-59: 카드마다 한마디(댓글) — 서버 habit_group_comments + 이 기기 로컬 댓글을 합칩니다. */
  function teamCommentsOf(id, row) {
    var cs = (row && Array.isArray(row.habit_group_comments)) ? row.habit_group_comments.slice() : [];
    var seen = {};
    cs.forEach(function (c) { if (c && c.id != null) seen[String(c.id)] = true; });
    localCommentsFor(id).forEach(function (c) {
      if (c && !seen[String(c.id)]) { cs.push(c); seen[String(c.id)] = true; }
    });
    return cs.sort(function (a, b) { return String(a && a.created_at || '').localeCompare(String(b && b.created_at || '')); });
  }
  /* v20261227-59: 로컬 id('lw…')로 만든 인증이 서버 id(숫자)로 바뀐 뒤에도 한마디·리액션이 이어지게 키를 옮깁니다. */
  function migrateTeamKey(oldId, newId) {
    try {
      var all = localCommentsAll(), ch = false;
      all.forEach(function (c) { if (c && String(c.post_id) === String(oldId)) { c.post_id = String(newId); ch = true; } });
      if (ch) localCommentsSave(all);
      var st = wakeTeamsLocal(), r = false;
      if (st.reacts && st.reacts[oldId]) { if (!st.reacts[newId]) st.reacts[newId] = st.reacts[oldId]; delete st.reacts[oldId]; r = true; }
      if (st.likes && st.likes[oldId]) { st.likes[newId] = true; delete st.likes[oldId]; r = true; }
      if (r) wakeTeamsSave(st);
    } catch (e) {}
  }
  function teamStamp(iso) {
    var d = iso ? new Date(iso) : new Date();
    if (isNaN(d.getTime())) return '';
    return d.getFullYear() + '.' + pad2n(d.getMonth() + 1) + '.' + pad2n(d.getDate()) + ' ' + pad2n(d.getHours()) + ':' + pad2n(d.getMinutes());
  }
  function teamFirstName(nick) {
    var s = String(nick || '').trim() || '손님';
    var first = s.split(/\s+/)[0] || s;
    return first.length > 4 ? first.slice(0, 4) : first;
  }
  function wakeTeamsSave(o) {
    try {
      var cutoff = S.dkey(S.addDays(S.today(), -14));
      var photoCut = S.dkey(S.addDays(S.today(), -3));
      o.checkins = (o.checkins || []).filter(function (x) { return x && String(x.date || '') >= cutoff; });
      /* v20261227-57: 보상 사진은 최근 3일만 이 기기에 보관합니다(용량 보호). */
      o.checkins.forEach(function (x) { if (x && x.photo && String(x.date || '') < photoCut) { try { delete x.photo; } catch (e) {} } });
      try { localStorage.setItem(WAKE_TEAMS_LOCAL, JSON.stringify(o)); }
      catch (e1) {
        o.checkins.forEach(function (x) { if (x && x.photo) { try { delete x.photo; } catch (e) {} } });
        localStorage.setItem(WAKE_TEAMS_LOCAL, JSON.stringify(o));
      }
    } catch (e) {}
  }
  function wakeTeamOfTime(t) { return 'wake-' + String(t || '6:50').replace(':', ''); }
  function teamTimeLabel(key) {
    var k = String(key || '').replace(/^wake-/, '');
    if (k.length === 3) return k.charAt(0) + ':' + k.slice(1);
    if (k.length === 4) return k.slice(0, 2) + ':' + k.slice(2);
    return k;
  }
  function myTeamKey() {
    var h = S.active();
    if (h && h.type === 'wake') return S.wakeTeamKey(h);
    return 'wake-650';
  }
  function teamClock(iso) {
    var t = new Date(iso);
    if (!t || isNaN(t.getTime())) return '';
    return ('0' + t.getHours()).slice(-2) + ':' + ('0' + t.getMinutes()).slice(-2);
  }
  /* v20261227-57: 서버 row 메시지 '기상 인증 · 6:48 · 커피 한 잔'에서 보상 한 줄만 읽습니다. */
  function rewardFromMessage(msg) {
    var parts = String(msg || '').split(' · ');
    if (parts.length >= 3 && parts[0].indexOf('기상 인증') === 0) return parts.slice(2).join(' · ');
    return '';
  }
  /* 오늘 인증 목록 = 서버 오늘 행 + 이 기기 로컬 인증(서버에 없거나 오프라인인 것)
     v20261227-57: 로컬 인증에는 타임스탬프 보상 사진(photo)·보상(reward)·촬영 시각(taken_at)이 붙습니다.
     서버 row와 같은 id라도 로컬 record가 있으면 그 사진 정보를 합쳐서 보여 줍니다.
     v20261230-85: 아침 테이블 통합 — group_key(기상 시간대)와 상관없이 오늘 인증을 모두 한 테이블에 모읍니다.
     저장·전송할 때 group_key 는 그대로 남겨 두어, 나중에 사람이 많아지면 시간대별로 다시 나눌 수 있습니다. */
  function teamTodayItems() {
    var today = todayKey();
    var local = wakeTeamsLocal();
    var localById = {};
    var myDid = myDeviceId();
    local.checkins.forEach(function (x) { if (x && x.id != null) localById[String(x.id)] = x; });
    var out = [], seen = {};
    function push(r, localRec) {
      var id = String(r.id);
      if (seen[id]) return;
      seen[id] = true;
      var L = localRec || localById[id] || null;
      /* v20261230-85: 서버 공유 컬럼 — 사진(photo_url)·표시 이름(display_name)·좋아요(likes_count)·시간 외(is_offtime)·기기(device_id) */
      var likeCnt = (r.likes_count != null) ? (parseInt(r.likes_count, 10) || 0) : (parseInt(r.cheers, 10) || 0);
      /* v20261227-62: 내 인증은 이 기기의 최신 닉네임을 우선 표시(닉네임 변경 직후 내 폴라로이드에도 바로 반영) */
      out.push({
        id: id, nickname: (L && L.nickname) ? L.nickname : (r.display_name || r.nickname || '익명'), cheers: likeCnt,
        created_at: (L && L.created_at) || r.created_at || '',
        streak: parseInt((L && L.streak != null) ? L.streak : r.streak, 10) || 0,
        days: parseInt((L && L.days != null) ? L.days : r.days, 10) || 0,
        mine: !!L || (!!r.device_id && r.device_id === myDid),
        message: String((L && L.message) || r.message || ''),
        photo: (L && L.photo) || r.photo_url || '',
        stamped: !!(L && L.stamped) || (!L && !!r.photo_url), reward: (L && L.reward) || '',
        offtime: L ? !!L.offtime : !!r.is_offtime,
        taken_at: (L && L.taken_at) || r.created_at || '', target: (L && L.target) || '',
        time_label: r.time_label || '', comments: teamCommentsOf(id, r)
      });
    }
    (ui.team.server || []).forEach(function (r) {
      if (!r) return;
      var dt = r.created_at ? new Date(r.created_at) : null;
      if (!dt || isNaN(dt.getTime()) || S.dkey(dt) !== today) return;
      push(r, null);
    });
    local.checkins.forEach(function (r) {
      if (!r || r.date !== today) return;
      push(r, r);
    });
    out.sort(function (a, b) { return String(b.created_at).localeCompare(String(a.created_at)); });
    return out;
  }
  /* v20261230-85: 아침 테이블 통합 — 모든 시간대의 최근 인증 60건을 한 번에 불러옵니다.
     group_key 조건 없이, 단일 키 'all' 로 한 번만 요청합니다. */
  var TEAM_ALL_KEY = 'all';
  function ensureTeamLoad() {
    var key = TEAM_ALL_KEY;
    if (ui.team.loadedKey === key && (ui.team.loading || ui.team.loaded)) return;
    ui.team.loadedKey = key; ui.team.loading = true; ui.team.loaded = false;
    ui.team.offline = false; ui.team.server = [];
    var url = GROUP_URL + '?select=id,group_key,nickname,display_name,message,cheers,likes_count,days,streak,created_at,date,time_label,is_offtime,photo_url,device_id,habit_group_comments(id,nickname,message,created_at)&order=created_at.desc&limit=60';
    fetch(url, { headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY } }).then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    }).then(function (rows) {
      if (ui.team.loadedKey !== key) return;
      ui.team.server = (Array.isArray(rows) ? rows : []);
      ui.team.loading = false; ui.team.loaded = true; ui.team.offline = false;
      if (ui.view === 'group') render();
    }).catch(function () {
      if (ui.team.loadedKey !== key) return;
      ui.team.server = [];
      ui.team.loading = false; ui.team.loaded = true; ui.team.offline = true;
      if (ui.view === 'group') render();
    });
  }
  /* v20261227-57: 보상 사진 인증 완료 → 내 시간대 팀 오늘 기상 인증 (로컬 즉시 + 서버 비동기)
     사진(타임스탬프 각인)은 이 기기 localStorage에 보관하고, 서버 row에는 시각·보상 텍스트만 남깁니다
     (habit_group_cheers에 사진 컬럼/Storage 버킷이 아직 없음).
     v20261228-67: 목표 시각(±10분) 밖 사진(offtime)도 모임 테이블에 올립니다(도장·연속일은 그대로 없음).
     하루 한 자리 업서트 — 이미 오늘 자리가 있으면 새 카드를 만들지 않고 그 자리를 갱신합니다:
       · 시간 외 자리 위에 시간 안 사진이 오면 → 같은 자리를 최신 성공 사진으로 갱신(offtime 해제 · 좋아요 유지)
       · 시간 외 자리 위에 시간 외 사진이 다시 오면 → 사진·시각만 교체
       · 성공 자리 위에 시간 외 사진은 올리지 않음(null) */
  /* v20261230-85: 기상 인증 사진을 Supabase Storage 버킷 morning-photos 에 올리고 공개 URL 을 돌려줍니다.
     data URL → Blob → POST storage/v1/object/morning-photos/YYYY-MM-DD/<device_id>/<ts>.jpg.
     실패하면 빈 문자열을 돌려주고, 이 기기 localStorage 사진은 그대로 보입니다. */
  function wakePhotoBlob(dataUrl) {
    try {
      var m = /^data:([^;,]+)?(;base64)?,([\s\S]*)$/.exec(String(dataUrl || ''));
      if (!m) return null;
      var mime = m[1] || 'image/jpeg';
      var bin = m[2] ? atob(m[3]) : decodeURIComponent(m[3]);
      var arr = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
      return new Blob([arr], { type: mime });
    } catch (e) { return null; }
  }
  function uploadMorningPhoto(dataUrl, dateK) {
    var blob = wakePhotoBlob(dataUrl);
    if (!blob) return Promise.resolve('');
    var path = String(dateK || todayKey()) + '/' + myDeviceId() + '/' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6) + '.jpg';
    return fetch(PHOTO_OBJECT_URL + '/' + PHOTO_BUCKET + '/' + path, {
      method: 'POST',
      headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'image/jpeg', 'cache-control': '3600' },
      body: blob
    }).then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return PHOTO_OBJECT_URL + '/public/' + PHOTO_BUCKET + '/' + path;
    }).catch(function () { return ''; });
  }
  /* v20261230-85: 좋아요(♥) 원자적 증감 — Supabase RPC bump_morning_like(p_id, p_delta) → 최신 좋아요 수(숫자), 실패 시 null */
  function bumpMorningLike(id, delta) {
    return fetch(LIKE_RPC_URL, {
      method: 'POST',
      headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'application/json' },
      body: JSON.stringify({ p_id: parseInt(id, 10), p_delta: delta })
    }).then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    }).catch(function () { return null; });
  }
  function addWakeTeamCheckin(h, method, extra) {
    if (!h || h.type !== 'wake') return null;
    extra = extra || {};
    var time = S.wakeLevelTime(h) || '6:50';
    var key = wakeTeamOfTime(time);
    var store = wakeTeamsLocal();
    var today = todayKey();
    /* v20261230-85: 한 테이블에 하루 한 자리 — 시간대가 바뀌어도 같은 날 자리는 하나만 갱신합니다. */
    var exists = store.checkins.filter(function (x) { return x && x.date === today; })[0] || null;
    var isOff = !!extra.offtime;
    var takenAt = extra.takenAt || new Date().toISOString();
    var photo = extra.photo || '';
    var reward = extra.reward || '';
    var hhmm = extra.hhmm || teamClock(takenAt);
    var did = myDeviceId();
    var msg = method === 'photo'
      ? ('기상 인증 · ' + hhmm + (reward ? ' · ' + reward : ''))
      : '물 한 잔 마시고 기상 인증';
    var m = S.metrics(h);
    if (exists) {
      if (!exists.offtime) return null;
      var prevPhoto = exists.photo || '';
      exists.nickname = anonNick();
      exists.message = msg;
      exists.days = m.successDays || 0; exists.streak = S.comboOf(h);
      exists.created_at = takenAt; exists.taken_at = takenAt;
      exists.reward = reward; exists.target = time; exists.level = h.currentLevel;
      exists.method = method || 'tap'; exists.time_label = hhmm; exists.device_id = did;
      if (photo) { exists.photo = photo; if (extra.stamped) exists.stamped = 1; }
      if (isOff) exists.offtime = 1; else { try { delete exists.offtime; } catch (eDel) {} }
      exists.is_offtime = !!isOff;
      wakeTeamsSave(store);
      if (/^\d+$/.test(String(exists.id))) {
        var patchBody = {
          nickname: exists.nickname, display_name: exists.nickname, message: exists.message,
          days: exists.days, streak: exists.streak, created_at: takenAt, date: today,
          time_label: hhmm, is_offtime: !!isOff, device_id: did
        };
        var doPatch = function (photoUrl) {
          if (photoUrl) patchBody.photo_url = photoUrl;
          fetch(GROUP_URL + '?id=eq.' + encodeURIComponent(exists.id), {
            method: 'PATCH',
            headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'application/json', Prefer: 'return=minimal' },
            body: JSON.stringify(patchBody)
          }).catch(function () {});
        };
        if (photo && photo !== prevPhoto) {
          uploadMorningPhoto(photo, today).then(function (u) {
            if (u) {
              var st1 = wakeTeamsLocal();
              st1.checkins.forEach(function (x) { if (x && String(x.id) === String(exists.id)) x.photo_url = u; });
              wakeTeamsSave(st1);
            }
            doPatch(u || exists.photo_url || '');
          });
        } else {
          doPatch(exists.photo_url || '');
        }
      }
      return exists;
    }
    var rec = {
      id: 'lw' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5),
      group_key: key, nickname: anonNick(), message: msg,
      cheers: 0, days: m.successDays || 0, streak: S.comboOf(h),
      created_at: takenAt, date: today, mine: true, method: method || 'tap',
      reward: reward, taken_at: takenAt, target: time, level: h.currentLevel,
      time_label: hhmm, is_offtime: !!isOff, device_id: did, photo_url: ''
    };
    if (photo) rec.photo = photo;
    /* v20261228-65: 새로 합성한 사진에는 오른쪽 위 '아침나무' 로고가 이미 들어 있음(canvas) — CSS 워터마크는 옅게만 겹칩니다 */
    if (photo && extra.stamped) rec.stamped = 1;
    if (isOff) rec.offtime = 1;
    store.checkins.push(rec);
    wakeTeamsSave(store);
    var pushRow = function (photoUrl) {
      if (photoUrl) rec.photo_url = photoUrl;
      var payload = {
        group_key: rec.group_key, nickname: rec.nickname, display_name: rec.nickname, message: rec.message,
        cheers: 0, likes_count: 0, days: rec.days, streak: rec.streak, habit_title: '', success_days: rec.days,
        date: rec.date, time_label: rec.time_label, is_offtime: !!isOff, device_id: did,
        created_at: rec.created_at, photo_url: photoUrl || ''
      };
      fetch(GROUP_URL, {
        method: 'POST',
        headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'application/json', Prefer: 'return=representation' },
        body: JSON.stringify(payload)
      }).then(function (r) {
        if (!r.ok) throw new Error('http ' + r.status);
        return r.json();
      }).then(function (rows) {
        var srec = (Array.isArray(rows) && rows[0]) ? rows[0] : null;
        if (!srec || srec.id == null) return;
        var st = wakeTeamsLocal();
        st.checkins.forEach(function (x) {
          if (x && String(x.id) === String(rec.id)) {
            x.id = String(srec.id); x.remote = true;
            if (!x.created_at) x.created_at = srec.created_at || '';
            if (photoUrl) x.photo_url = photoUrl;
          }
        });
        wakeTeamsSave(st);
        migrateTeamKey(rec.id, srec.id);
        ui.team.loadedKey = null; ui.team.loaded = false; ui.team.loading = false;
        if (ui.view === 'group') render();
      }).catch(function () { /* 오프라인이어도 이 기기 로컬 인증은 남습니다 */ });
    };
    if (photo) {
      uploadMorningPhoto(photo, today).then(function (u) {
        if (u) {
          var st0 = wakeTeamsLocal();
          st0.checkins.forEach(function (x) { if (x && String(x.id) === String(rec.id)) x.photo_url = u; });
          wakeTeamsSave(st0);
        }
        pushRow(u);
      });
    } else {
      pushRow('');
    }
    return rec;
  }
  /* v20261228-67: v66에서 이미 시간 외(offtime)로 찍어 둔 오늘 사진을 모임 테이블 자리에 올립니다.
     앱을 열거나 모임 탭을 그릴 때 확인하며, 이미 자리가 있으면(성공 포함) 아무 일도 하지 않습니다. */
  function syncOfftimeTeamCheckins() {
    var today = todayKey();
    var list = (S.habits ? S.habits() : []);
    list.forEach(function (h) {
      if (!h || h.type !== 'wake') return;
      var log = S.logOf(h.id, today);
      if (!log || log.status !== 'offtime' || !log.photo) return;
      var store = wakeTeamsLocal();
      var cur = store.checkins.filter(function (x) { return x && x.date === today; })[0] || null;
      if (cur && !cur.offtime) return;
      var rawAt = log.photoAt || (log.at ? new Date(log.at).toISOString() : new Date().toISOString());
      var dAt = new Date(rawAt);
      var takenAt = isNaN(dAt.getTime()) ? new Date().toISOString() : dAt.toISOString();
      if (cur && cur.photo === log.photo && cur.taken_at === takenAt) return;
      addWakeTeamCheckin(h, 'photo', {
        reward: log.reward || wakeRewardOf(h), photo: log.photo, takenAt: takenAt,
        hhmm: teamClock(takenAt), stamped: true, offtime: true
      });
    });
  }
  /* v20261228-66: 아침 전광판 — 모임 테이블 맨 위 반투명 크림색 종이 띠.
     사람들이 남긴 한마디를 왼쪽으로 천천히 흘리고, 띠를 탭하면 한 줄 입력 시트가 열립니다.
     이 기기 localStorage(tinyme.board.v1)에 최근 6일 · 최대 30개를 보관합니다. */
  var BOARD_LOCAL = 'tinyme.board.v1';
  var BOARD_MAX = 30;
  var BOARD_PLACEHOLDER = '여기를 눌러 오늘 아침 한마디 남기기';
  /* v20261228-74: 한 사람(본인)의 글이 여러 개 쌓여 나오지 않도록 —
     · 본인 글(mine:true 또는 지금 닉네임)은 항상 최신 1개만 남기고 덮어씁니다(닉네임이 바뀌어도 mine:true 로 계속 본인 글).
     · 같은 닉네임·같은 문장이 완전히 겹치면 최신 1개만 남깁니다. */
  function boardNickKey(n) { return String(n == null ? '' : n).replace(/\s+/g, ' ').trim().toLowerCase(); }
  function boardMsgKey(m) { return String(m == null ? '' : m).replace(/\s+/g, ' ').trim(); }
  function boardIsMine(it, curKey) {
    return !!it && (it.mine === true || (!!curKey && boardNickKey(it.nickname || '익명') === curKey));
  }
  function boardTime(x) {
    var t = Date.parse((x && (x.created_at || x.date)) || '');
    return isNaN(t) ? 0 : t;
  }
  function boardCleanSays(arr) {
    var curKey = boardNickKey(anonNick());
    var list = (Array.isArray(arr) ? arr : []).filter(function (x) { return x && boardMsgKey(x.message); });
    list = list.slice().sort(function (a, b) { return boardTime(b) - boardTime(a); });
    var out = [], seen = {}, mineKept = false;
    list.forEach(function (it) {
      if (boardIsMine(it, curKey)) {
        if (mineKept) return;
        mineKept = true;
      }
      var dup = boardNickKey(it.nickname || '익명') + '\u0001' + boardMsgKey(it.message);
      if (seen[dup]) return;
      seen[dup] = true;
      out.push(it);
    });
    return out;
  }
  function boardLocalSays() {
    try {
      var o = JSON.parse(localStorage.getItem(BOARD_LOCAL) || '{}') || {};
      var raw = Array.isArray(o.says) ? o.says : [];
      var cleaned = boardCleanSays(raw);
      /* 불러올 때 이미 쌓여 있던 내 글·같은 문장 중복을 자동 정리해 저장소도 깔끔하게 유지 */
      if (cleaned.length !== raw.length) {
        try { localStorage.setItem(BOARD_LOCAL, JSON.stringify({ says: cleaned })); } catch (e0) {}
      }
      var cut = S.dkey(S.addDays(S.today(), -6));
      return cleaned.filter(function (x) { return String(x.message || '').trim() && String(x.date || '') >= cut; }).slice(0, BOARD_MAX);
    } catch (e) { return []; }
  }
  /* v20261230-85: 아침 전광판 서버 공유(morning_board_says) — 다른 사람 글이 함께 흘러요.
     서버 응답이 없으면(오프라인) 이 기기 localStorage 글만 그대로 보입니다. */
  function boardServerRow(r) {
    if (!r) return null;
    var dt = r.created_at ? new Date(r.created_at) : null;
    var dateK = String(r.date || '');
    if (!dateK && dt && !isNaN(dt.getTime())) dateK = S.dkey(dt);
    return {
      id: 'sb' + r.id, server_id: r.id,
      nickname: String(r.display_name || r.nickname || '익명'),
      message: String(r.message || ''),
      created_at: r.created_at || '', date: dateK,
      mine: !!(r.device_id && r.device_id === myDeviceId())
    };
  }
  function ensureBoardLoad() {
    if (ui.board.loading || ui.board.loaded) return;
    ui.board.loading = true;
    var url = BOARD_URL + '?select=id,device_id,display_name,message,date,created_at&order=created_at.desc&limit=60';
    fetch(url, { headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY } }).then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    }).then(function (rows) {
      ui.board.server = Array.isArray(rows) ? rows : [];
      ui.board.loading = false; ui.board.loaded = true; ui.board.offline = false;
      if (ui.view === 'group') render();
    }).catch(function () {
      ui.board.server = [];
      ui.board.loading = false; ui.board.loaded = true; ui.board.offline = true;
      if (ui.view === 'group') render();
    });
  }
  function boardSays() {
    var curKey = boardNickKey(anonNick());
    var local = boardLocalSays();
    var out = [];
    (ui.board.server || []).forEach(function (r) { var x = boardServerRow(r); if (x) out.push(x); });
    var mineServer = null;
    out.forEach(function (x) { if (x.mine && (!mineServer || boardTime(x) > boardTime(mineServer))) mineServer = x; });
    local.forEach(function (l) {
      if (boardIsMine(l, curKey)) {
        /* 내 글은 서버(다른 기기에서 남긴 것 포함)와 합쳐 최신 한 줄만 */
        if (mineServer && boardTime(mineServer) >= boardTime(l)) return;
        out = out.filter(function (x) { return !x.mine; });
        out.push(l);
        mineServer = l;
        return;
      }
      var dup = out.some(function (x) {
        return String(x.id) === String(l.id) || (boardNickKey(x.nickname) === boardNickKey(l.nickname) && boardMsgKey(x.message) === boardMsgKey(l.message));
      });
      if (!dup) out.push(l);
    });
    var cleaned = boardCleanSays(out);
    var cut = S.dkey(S.addDays(S.today(), -6));
    return cleaned.filter(function (x) { return boardMsgKey(x.message) && String(x.date || '') >= cut; }).slice(0, BOARD_MAX);
  }
  function boardPushServer(rec) {
    var payload = { device_id: myDeviceId(), display_name: rec.nickname, message: rec.message, date: rec.date, created_at: rec.created_at };
    /* 기기당 1줄 — device_id 가 같으면 새 줄을 만들지 않고 덮어씁니다 */
    fetch(BOARD_URL + '?on_conflict=device_id', {
      method: 'POST',
      headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'application/json', Prefer: 'resolution=merge-duplicates,return=representation' },
      body: JSON.stringify(payload)
    }).then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    }).then(function (rows) {
      var srec = (Array.isArray(rows) && rows[0]) ? rows[0] : null;
      if (!srec) return;
      var list = (ui.board.server || []).filter(function (x) { return x && x.device_id !== payload.device_id; });
      list.unshift(srec);
      ui.board.server = list; ui.board.loaded = true; ui.board.offline = false;
      if (ui.view === 'group') render();
    }).catch(function () { /* 오프라인이어도 이 기기 전광판에는 올라갑니다 */ });
  }
  function boardSave(message) {
    var cur = anonNick();
    var curKey = boardNickKey(cur);
    /* 본인 글(어떤 닉네임으로 올렸든 mine:true, 지금 닉네임과 같은 글)은 모두 빼고 새 한 줄로 덮어쓰기 */
    var keep = boardLocalSays().filter(function (x) { return !boardIsMine(x, curKey); });
    var rec = { id: 'b' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), nickname: cur, message: message, created_at: new Date().toISOString(), date: todayKey(), mine: true };
    keep.unshift(rec);
    var cleaned = boardCleanSays(keep);
    try { localStorage.setItem(BOARD_LOCAL, JSON.stringify({ says: cleaned.slice(0, BOARD_MAX) })); } catch (e) {}
    boardPushServer(rec);
  }
  function boardItemHtml(it) {
    /* v20261228-80: 닉네임 뒤 콜론(':')을 빼고, 굵은 갈색 닉네임과 문구 사이에
       깔끔한 간격(.tbl-board-seq b 의 margin-right 6px)만 둡니다 — '룩말♡  2027년도 아자!' */
    return '<b>' + esc(teamFirstName(it.nickname || '익명')) + '</b>' +
      '<span class="tbl-board-msg">' + esc(it.message) + '</span>';
  }
  function boardHtml() {
    var says = boardSays();
    if (!says.length) {
      return '<button type="button" class="tbl-board is-empty" data-action="openBoardSay" aria-label="아침 전광판 · 오늘 아침 한마디 남기기">' +
        '<span class="tbl-board-win"><span class="tbl-board-track"><span class="tbl-board-seq">' + esc(BOARD_PLACEHOLDER) + '</span></span></span></button>';
    }
    /* v20261228-74: 두 벌 복제·'·' 이어 붙이기 없이, 처음엔 첫 문장 1개만 담아 두고 JS 회전(startBoardRotator)이
       한 문장씩 오른쪽 끝 → 왼쪽 끝으로 흘려 보냅니다. */
    /* v20261228-80: 접근성 라벨에서도 닉네임 뒤 콜론(':')을 없애 공백으로 이어 붙입니다. */
    var txt = says.map(function (x) { return teamFirstName(x.nickname || '익명') + ' ' + String(x.message || ''); }).join(' · ');
    return '<button type="button" class="tbl-board" data-action="openBoardSay" data-board-n="' + says.length + '" aria-label="아침 전광판 · ' + esc(shortText(txt, 60)) + ' · 눌러서 한마디 남기기">' +
      '<span class="tbl-board-win"><span class="tbl-board-track is-rot" data-board-rot="' + says.length + '">' +
        '<span class="tbl-board-seq">' + boardItemHtml(says[0]) + '</span>' +
      '</span></span></button>';
  }
  /* v20261228-74: 아침 전광판 순차 흐름 — 한 번에 딱 1문장만 전광판 오른쪽 끝 바깥에서 출발해 왼쪽 끝 바깥으로
     천천히(대략 8~16초, 짧은 문장도 8초 이상) 흘러 나가고, 완전히 빠져나가면 다음 문장 1개가 다시 오른쪽에서 나옵니다.
     문장이 1개뿐이면 그 문장이 계속 반복됩니다. */
  var boardRot = { timer: null, run: 0, sig: '', idx: 0, startedAt: 0, dur: 0 };
  function stopBoardRotator() {
    boardRot.run++;
    if (boardRot.timer) { clearTimeout(boardRot.timer); boardRot.timer = null; }
    boardRot.sig = ''; boardRot.idx = 0; boardRot.startedAt = 0; boardRot.dur = 0;
  }
  function startBoardRotator() {
    var prev = { sig: boardRot.sig, idx: boardRot.idx, startedAt: boardRot.startedAt, dur: boardRot.dur };
    if (boardRot.timer) { clearTimeout(boardRot.timer); boardRot.timer = null; }
    var run = boardRot.run + 1;
    boardRot.run = run;
    boardRot.sig = ''; boardRot.idx = 0; boardRot.startedAt = 0; boardRot.dur = 0;
    var track = document.querySelector('#view-group .tbl-board-track[data-board-rot]');
    if (!track) return;
    var win = track.parentElement;
    var says = boardSays();
    if (!says.length) return;
    var sig = says.map(function (x) { return String(x.id || '') + '@' + String(x.created_at || x.date || ''); }).join(',');
    if (prev.sig === sig && prev.dur > 0 && Date.now() - prev.startedAt >= 0 && Date.now() - prev.startedAt < prev.dur + 600) {
      /* 같은 목록으로 다시 그려졌으면(피드 로딩·좋아요 등) 흐르던 문장을 끊지 않고 이어서 */
      var resumeAt = Date.now() - prev.startedAt;
      boardRot.show = function () { step(prev.idx, resumeAt); };
    } else {
      boardRot.show = function () { step(0, 0); };
    }
    boardRot.sig = sig;
    var reduce = false;
    try { reduce = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e) {}
    if (reduce) {
      track.classList.add('is-static');
      track.style.transform = 'none';
      track.innerHTML = '<span class="tbl-board-seq">' + boardItemHtml(says[0]) + '</span>';
      return;
    }
    function step(idx, elapsed) {
      if (boardRot.run !== run || !track.isConnected) return;
      var it = says[idx % says.length];
      track.innerHTML = '<span class="tbl-board-seq">' + boardItemHtml(it) + '</span>';
      var winW = Math.max(1, win.clientWidth || 0);
      var textW = Math.max(1, track.scrollWidth || track.getBoundingClientRect().width || 0);
      var dur = Math.max(8000, Math.min(16000, Math.round((winW + textW) / 48 * 1000)));
      var el = Math.min(Math.max(0, elapsed || 0), dur);
      var x0 = winW + (-textW - winW) * (el / dur);
      track.style.transition = 'none';
      track.style.transform = 'translateX(' + x0.toFixed(2) + 'px)';
      void track.offsetWidth;
      track.style.transition = 'transform ' + Math.max(1, dur - el) + 'ms linear';
      track.style.transform = 'translateX(' + (-textW) + 'px)';
      boardRot.idx = idx % says.length; boardRot.dur = dur; boardRot.startedAt = Date.now() - el;
      boardRot.timer = setTimeout(function () {
        if (boardRot.run !== run) return;
        step((idx + 1) % says.length, 0);
      }, Math.max(1, dur - el) + 600);
    }
    boardRot.show();
  }
  function boardSaySheetHtml() {
    var draft = String(ui.boardDraft || '');
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">아침 전광판</p><h3>오늘 아침 한마디</h3>' +
      /* v20261228-73: 설명 한 줄 정리 — '테이블 위 전광판에 짧게 흘러요' */
      '<p class="sheet-desc board-say-desc">테이블 위 전광판에 짧게 흘러요</p>' +
      '<input type="text" class="field board-input" id="boardInput" maxlength="30" placeholder="예: 오늘도 힘내요!" autocomplete="off" value="' + esc(draft) + '">' +
      '<div class="board-count"><span id="boardCount">' + draft.length + ' / 30</span></div>' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="saveBoardSay">올리기</button></div>';
  }
  /* ---------------- v20261227-60 → v20261227-61 탑뷰 우드 롱테이블 카페 ----------------
     '서로 다른 공간, 같은 아침.' — 위에서 내려다보는(Top-down) 우드 카페 테이블(2열×3행 = 기본 6자리).
     · 빈 자리 = 린넨 코스터 위 탑뷰 커피잔 SVG(크레마 · 손잡이 · 그림자 · 은은한 김)
     · 인증한 자리 = 살짝 기울어진(-3°~+3°) 폴라로이드(사진 또는 아침 창가 커피 일러스트)
       + 하단 흰 여백 '닉네임 · 06:48'(내 자리는 세이지 점 + '나' 라벨) + 한마디 배지('💬 N', 댓글이 있을 때만)
     · 폴라로이드를 누르면 확대 시트: 큰 폴라로이드 + 보상 + '닉네임 · HH:MM · 연속 N일째'
       + 한마디(댓글) 목록 + '한마디 건네기' 입력·전송
     · v20261227-62: 확대 시트의 원터치 인사 3종(☕ 굿모닝 · 👏 대단해요 · 🌿 파이팅) 줄을 삭제하고,
       테이블 폴라로이드 배지를 응원(☕ N) → 한마디 댓글 수('💬 N', 있을 때만)로 바꿉니다.
     · 빈 커피잔 자리를 누르면 조용히 '아직 비어 있는 자리예요' 안내
     · v20261227-61: 6자리 고정·'이전 테이블 더 보기'를 없앤 끝없이 이어지는 롱테이블 —
       인증자 전부를 2열로 끌어 내리고, 맨 끝에 빈 커피잔을 1잔(홀수) 또는 2잔(짝수) 두어
       행을 깔끔하게 채웁니다(0~4명은 최소 6자리까지). 상단 우측은 'N명 함께' / '빈 테이블'.
     기존 habit_group_cheers(cheers 정수) · habit_group_comments(post_id) 스키마를 그대로 씁니다. */
  /* v20261228-69: 2열 큰 폴라로이드 — 미세한 기울기(±1.9° 안팎)로 옆 카드와 겹치지 않게 */
  var TBL_ROTS = [-1.8, 1.6, -1.4, 1.9, -1.6, 1.2, -1.2, 1.7, -1.9, 1.4];
  function tblSeatPlan(n) {
    /* v20261227-63: 사용자 요청('가로세줄 / 끝에 커피잔한개만보이게') — 가로 3열 롱테이블.
       인증자 전원 + 빈 커피잔 딱 1개 (0명이면 커피잔 1개, 1명이면 폴라로이드 1 + 커피잔 1, 8명이면 8 + 1)
       v20261228-65: 그 빈 커피잔은 그리드가 아니라 테이블 우하단 모서리(.tbl-cup-zone)에 놓입니다. */
    return { seated: n, empties: 1, total: n + 1 };
  }
  function cafeIllusHtml() {
    /* 사진이 없는 기록(옛/타인)의 폴라로이드용 — 따뜻한 아침 창가 · 커피 잔 미니 일러스트(정사각) */
    return '<span class="tbl-illus" aria-hidden="true">' +
      '<svg viewBox="0 0 120 120" preserveAspectRatio="xMidYMid slice">' +
        '<rect width="120" height="120" fill="#F6E6CE"/>' +
        '<circle cx="88" cy="32" r="26" fill="#F6D28E" opacity=".35"/>' +
        '<circle cx="88" cy="32" r="14" fill="#F5CE86"/>' +
        '<rect x="56" y="10" width="56" height="56" rx="5" fill="#FFF9EE" stroke="#E1C9A6" stroke-width="3"/>' +
        '<path d="M84 10v56M56 38h56" stroke="#E1C9A6" stroke-width="3"/>' +
        '<path d="M58 62c10-8 20-7 30-2 10 5 18 6 24 3v7H58Z" fill="#E5CFAF"/>' +
        '<rect x="0" y="66" width="120" height="54" fill="#E2C7A2"/>' +
        '<rect x="0" y="66" width="120" height="4" fill="#CFAF86"/>' +
        '<ellipse cx="52" cy="90" rx="34" ry="7" fill="#CBA97F" opacity=".55"/>' +
        '<path d="M68 66c8 0 11 4 11 9s-3 9-11 9" fill="none" stroke="#B8976F" stroke-width="2.4"/>' +
        '<path d="M34 58h40l-4 29a7 7 0 0 1-7 6H45a7 7 0 0 1-7-6Z" fill="#FFFDF8" stroke="#B8976F" stroke-width="2.4"/>' +
        '<ellipse cx="54" cy="60" rx="19" ry="4.6" fill="#8A5E3B"/>' +
        '<ellipse cx="54" cy="59.4" rx="19" ry="4.6" fill="#6E4A2E"/>' +
        '<path d="M45 47c-4-6 4-8 0-14M55 45c-4-6 4-8 0-14M65 47c-4-6 4-8 0-14" fill="none" stroke="#FFFDF8" stroke-width="2.4" stroke-linecap="round" opacity=".9"/>' +
        '<path d="M102 96c0-11 5-18 14-21-2 11-5 18-14 21ZM102 96c-1-8-4-13-9-17 1 8 4 13 9 17Z" fill="#7E9A77"/>' +
        '<rect x="93" y="94" width="18" height="10" rx="3" fill="#E2C7A2"/>' +
      '</svg>' +
    '</span>';
  }
  function tblCupHtml(uid) {
    /* 빈 자리 — 린넨 코스터 위 탑뷰 커피잔(크레마 · 손잡이 · 그림자 · 은은한 김) */
    var idc = 'tblCof' + uid, idl = 'tblLn' + uid;
    return '<svg class="tbl-cup-svg" viewBox="0 0 120 120" aria-hidden="true">' +
      '<defs>' +
        '<radialGradient id="' + idc + '" cx="42%" cy="38%" r="70%">' +
          '<stop offset="0" stop-color="#9A6A3E"/><stop offset=".55" stop-color="#77492A"/><stop offset="1" stop-color="#5A3520"/>' +
        '</radialGradient>' +
        '<linearGradient id="' + idl + '" x1="0" y1="0" x2="1" y2="1">' +
          '<stop offset="0" stop-color="#F1E6D2"/><stop offset="1" stop-color="#DCCAA9"/>' +
        '</linearGradient>' +
      '</defs>' +
      '<ellipse cx="66" cy="69" rx="46" ry="42" fill="#3C2410" opacity=".26"/>' +
      '<circle cx="59" cy="61" r="44" fill="url(#' + idl + ')"/>' +
      '<circle cx="59" cy="61" r="44" fill="none" stroke="#C2A981" stroke-width="1.6" opacity=".85"/>' +
      '<circle cx="59" cy="61" r="37" fill="none" stroke="#FFF8EA" stroke-width="1.2" stroke-dasharray="3 4" opacity=".75"/>' +
      '<circle cx="58" cy="60" r="31" fill="#FFFDF8"/>' +
      '<circle cx="58" cy="60" r="31" fill="none" stroke="#D9C5A4" stroke-width="1.6"/>' +
      '<path d="M84 50c11-2 17 3 17 10s-6 12-17 10" fill="none" stroke="#EFE3CE" stroke-width="7" stroke-linecap="round"/>' +
      '<path d="M84 50c11-2 17 3 17 10s-6 12-17 10" fill="none" stroke="#C9B18C" stroke-width="1.6" stroke-linecap="round"/>' +
      '<circle cx="58" cy="60" r="24" fill="#EADBC2"/>' +
      '<circle cx="58" cy="60" r="22" fill="url(#' + idc + ')"/>' +
      '<path d="M44 54c6-7 17-8 24-3 5 3 9 3 12 1" fill="none" stroke="#D8A66C" stroke-width="2.6" stroke-linecap="round" opacity=".78"/>' +
      '<path d="M47 65c7 6 18 6 25 1" fill="none" stroke="#C08A52" stroke-width="2.2" stroke-linecap="round" opacity=".55"/>' +
      '<path d="M51 41c-5-6 4-8 0-14M61 39c-5-6 4-8 0-14" fill="none" stroke="#FFFDF8" stroke-width="2.6" stroke-linecap="round" opacity=".5"/>' +
    '</svg>';
  }
  function tblSeatHtml(o) {
    if (o.kind === 'empty') {
      return '<button type="button" class="tbl-seat is-empty" data-action="emptySeat" aria-label="빈 자리">' +
        '<span class="tbl-spot" aria-hidden="true">' + tblCupHtml(o.n || 0) + '</span></button>';
    }
    var it = o.item;
    var id = String(it.id);
    var nm = teamFirstName(it.nickname);
    var tLabel = teamClock(it.taken_at || it.created_at);
    var isOff = !!it.offtime;
    var shot = it.photo
      ? '<span class="tbl-shot"><span class="ph-fit"' + (it.stamped ? ' data-stamped="1"' : '') + '><img class="cafe-photo" src="' + esc(it.photo) + '" alt="" loading="lazy">' + wakeWmHtml() + '</span></span>'
      : '<span class="tbl-shot"><span class="ph-fit is-illus">' + cafeIllusHtml() + wakeWmHtml() + '</span></span>';
    /* v20261228-66: 폴라로이드 탭 = 원터치 좋아요(♥) — 댓글창·확대 시트를 열지 않습니다.
       배지는 💬 대신 하트+숫자('♥ 3')를 왼쪽 위 모서리(.tbl-like)에 둡니다(우상단 '아침나무' 로고와 겹침 0 · 0이면 숨김). */
    var liked = !!(wakeTeamsLocal().likes || {})[id];
    var likeCnt = parseInt(it.cheers, 10) || 0;
    if (liked && likeCnt < 1) likeCnt = 1;
    var badge = likeCnt > 0 ? '<span class="tbl-like num' + (liked ? ' is-on' : '') + '" aria-label="좋아요 ' + likeCnt + '"><span class="tbl-like-ic" aria-hidden="true">♥</span> ' + likeCnt + '</span>' : '';
    var pop = ui.team.justLiked === id ? '<span class="tbl-like-pop" aria-hidden="true">❤️</span>' : '';
    /* v20261228-69: 사진 카드를 다시 폴라로이드로 — 흰 테두리 + 상단 마스킹 테이프 + 미세한 기울기 + 그림자,
       하단 흰 여백에 '• 닉네임 나' 캡션. 3열 작은 폴라로이드가 아니라 2열 큰 폭 그대로입니다.
       시간 외(도장 없이 올라온) 사진은 점만 빈 링으로.
       v20261228-79: 사진 안 좌하단에 이미 'YYYY.MM.DD HH:MM' 각인이 선명하게 찍혀 있어,
       하단 캡션의 중복 시간('· HH:MM', .tbl-time)을 없앴습니다(사용자 캡처 1000015160 — 파란 동그라미·X). */
    return '<button type="button" class="tbl-seat is-seated' + (it.mine ? ' is-mine' : '') + (liked ? ' is-liked' : '') + (isOff ? ' is-offtime' : '') + '" data-action="likeTeamPost" data-id="' + esc(id) + '"' + (isOff ? ' data-offtime="1"' : '') +
        ' aria-label="' + esc(nm) + ' · ' + esc(tLabel) + (isOff ? ' · 시간 외' : '') + (liked ? ' 좋아요 취소' : ' 좋아요') + '" aria-pressed="' + (liked ? 'true' : 'false') + '">' +
      '<span class="tbl-pola" style="--rot:' + (o.rot || 0) + 'deg">' +
        '<span class="tbl-tape" aria-hidden="true"></span>' +
        shot + badge + pop +
        '<span class="tbl-cap">' +
          (it.mine ? '<i class="tbl-dot' + (isOff ? ' is-off' : '') + '" aria-hidden="true"></i>' : '') +
          '<span class="tbl-nick">' + esc(nm) + '</span>' +
          (it.mine ? '<em class="tbl-me">나</em>' : '') +
        '</span>' +
      '</span>' +
    '</button>';
  }
  function teamCardModalHtml(it) {
    /* v20261227-60: 폴라로이드 터치 → 확대 시트(큰 폴라로이드 · 보상 · 닉네임·HH:MM·연속 N일째 · 한마디)
       v20261227-62: 원터치 인사 3종(☕ 굿모닝 · 👏 대단해요 · 🌿 파이팅) 줄 삭제 — 한마디만 남깁니다. */
    var id = String(it.id);
    var tLabel = teamClock(it.taken_at || it.created_at);
    var stamp = teamStamp(it.taken_at || it.created_at);
    var rewardTxt = String(it.reward || rewardFromMessage(it.message) || '').trim();
    if (!rewardTxt) rewardTxt = it.mine ? wakeRewardOf(S.active()) : '기상 인증';
    var shot = it.photo
      ? '<span class="cm-shot"><span class="ph-fit"' + (it.stamped ? ' data-stamped="1"' : '') + '><img class="cafe-photo" src="' + esc(it.photo) + '" alt="기상 인증 보상 사진' + (rewardTxt ? ' · ' + esc(rewardTxt) : '') + '">' + wakeWmHtml() + '</span></span>'
      : '<span class="cm-shot"><span class="ph-fit is-illus">' + cafeIllusHtml() + wakeWmHtml() + '</span></span>';
    var says = it.comments || [];
    var saysHtml = says.length ? '<div class="cm-says">' + says.map(function (c) {
      return '<p class="cafe-say-item"><b>' + esc(teamFirstName(c.nickname || '익명')) + '</b>' + esc(c.message || '') + '</p>';
    }).join('') + '</div>' : '';
    var draft = (ui.team.says && ui.team.says[id]) || '';
    var meta = [it.nickname || '익명', tLabel];
    if (it.streak > 0) meta.push('연속 ' + it.streak + '일째');
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<div class="cafe-modal' + (it.mine ? ' is-mine' : '') + '" data-team-id="' + esc(id) + '">' +
        '<div class="cm-pola">' + shot +
          '<div class="cm-cap"><span class="cm-reward">' + esc(rewardTxt) + '</span><span class="cm-stamp num">' + esc(stamp) + '</span></div>' +
        '</div>' +
        '<p class="cm-by num"><b>' + esc(meta[0]) + '</b> · ' + esc(meta[1]) + (it.streak > 0 ? ' · 연속 ' + esc(String(it.streak)) + '일째' : '') + (it.mine ? '<em>나</em>' : '') + '</p>' +
        saysHtml +
        '<div class="cm-say cafe-say">' +
          '<input type="text" class="cafe-say-input" id="teamSay-' + esc(id) + '" maxlength="60" placeholder="한마디 건네기" autocomplete="off" value="' + esc(draft) + '">' +
          '<button type="button" class="cafe-say-btn" data-action="submitTeamSay" data-id="' + esc(id) + '">전송</button>' +
        '</div>' +
      '</div>';
  }
  /* v20261228-69 → v20261228-72 → v20261230-85: 모임 상단바 — 오늘 탭과 같은 왼쪽 위 '아침나무' 로고 옆에 '아침 테이블' 제목,
     그 바로 오른쪽 같은 줄에 작고 은은한 'N명 함께 / 빈 테이블'(해 아이콘 아래에서 이 줄로 옮겼습니다).
     v20261230-85: 기상 시간별 6:50/7:20 테이블 구분을 없애고 시간과 상관없이 '아침 테이블' 하나로 모읍니다.
     부제('서로 다른 공간, 같은 아침.')는 없고, 우드 테이블 안에는 인원을 넣지 않아 전광판 아래 바로 폴라로이드가 시작합니다. */
  function teamHeadHtml() {
    var n = teamTodayItems().length;
    var countHtml = n > 0 ? '<b class="num">' + n + '</b><span>명 함께</span>' : '<span>빈 테이블</span>';
    var countAria = n > 0 ? (n + '명 함께') : '빈 테이블';
    return '<div class="tbl-headline"><h1 class="tbl-title">아침 테이블</h1>' +
      '<span class="tbl-count num" aria-label="' + countAria + '">' + countHtml + '</span></div>';
  }
  function viewTeamHtml() {
    /* v20261227-58 유지: 시간대 선택 칩 없이 아침 테이블 하나에 자동 입장.
       v20261227-60: 위에서 내려다보는 우드 카페 테이블.
       v20261227-61: 끝없이 이어지는 롱테이블 — 인증자 전부 + 우하단 빈 커피잔 1개, 펼침 버튼 없음.
       v20261228-69: 2열 큰 폴라로이드 + 아침 전광판은 우드 테이블 안 맨 위로 복원.
       v20261230-85: 기상 시간대와 무관하게 오늘 인증한 모두가 한 테이블에 앉습니다. */
    var items = teamTodayItems();
    var mineItem = items.filter(function (x) { return x.mine; })[0] || null;
    /* v20261230-85: 통합 테이블에서는 오늘 인증을 하나도 빠뜨리지 않습니다(옛 시간대 키로 남은 내 기록 포함). 내 카드만 맨 앞에 둡니다. */
    var ordered = mineItem ? [mineItem].concat(items.filter(function (x) { return x !== mineItem; })) : items.slice();
    var plan = tblSeatPlan(ordered.length);
    var seatsHtml = '';
    var cupHtml = '';
    ordered.forEach(function (x, i) {
      seatsHtml += tblSeatHtml({ kind: 'seated', item: x, rot: TBL_ROTS[i % TBL_ROTS.length] });
    });
    for (var k = 0; k < plan.empties; k++) cupHtml += tblSeatHtml({ kind: 'empty', n: ordered.length + k });
    var countAria = plan.seated > 0 ? (plan.seated + '명 함께') : '빈 테이블';
    var note = ui.team.offline ? '<p class="group-offline tbl-offline">지금은 서버에 연결하지 못해 이 기기에만 표시되고 있어요.</p>' : '';
    return '<div class="tbl-wrap">' +
      '<div class="tbl-table">' +
        /* v20261228-69: 아침 전광판을 다시 우드 테이블 안 맨 위(상단 패딩 안쪽)로 */
        boardHtml() +
        '<div class="tbl-grid" role="group" aria-label="아침 테이블 · ' + countAria + '">' + seatsHtml + '</div>' +
        /* v20261228-65 → 68: 빈 커피잔 1개는 그리드 흐름이 아니라 테이블 우하단 모서리(.tbl-cup-zone)에 고정 */
        (cupHtml ? '<div class="tbl-cup-zone">' + cupHtml + '</div>' : '') +
      '</div>' +
      note +
    '</div>';
  }
  /* v20261227-60: 확대 시트가 열려 있으면 리액션·한마디 뒤에도 같은 자리를 다시 그립니다(깜빡임 없이). */
  function refreshTeamCardModal() {
    if (!ui.team.openId || !sheetRoot) return;
    var sheet = sheetRoot.querySelector('.sheet');
    if (!sheet || !sheet.querySelector('.cafe-modal')) return;
    var item = teamTodayItems().filter(function (x) { return String(x.id) === String(ui.team.openId); })[0];
    if (!item) return;
    var top = sheet.scrollTop;
    var act = document.activeElement;
    var wasSay = !!(act && act.id === 'teamSay-' + ui.team.openId);
    var caret = wasSay ? act.selectionStart : null;
    openSheet(teamCardModalHtml(item), { instant: true });
    var ns = sheetRoot.querySelector('.sheet');
    if (ns) ns.scrollTop = top;
    if (wasSay) {
      var inp = document.getElementById('teamSay-' + ui.team.openId);
      if (inp) { try { inp.focus(); if (caret != null) inp.setSelectionRange(caret, caret); } catch (e) {} }
    }
  }
  /* ---------------- 기상 인증 시트 (v20261227-57 → v59) ----------------
     오늘의 보상(3/3 '일어나서 하고 싶은 일 · 즉시적 보상') 사진을 카메라로 찍고,
     현재 단계 목표 시각 ±10분(총 20분, 예: 6:50 → 6:40~7:00) 안에 찍은 사진만 정식 '기상 인증'으로 인정합니다.
     v20261227-59: 사용자 요청('심플하게') — 상단 캡션 '기상 인증 · 6:40~7:00' · 제목 '보상 사진 찍기' ·
       보상 한 줄만. 중복되는 '인증 시간:' 줄과 긴 안내 줄을 삭제하고 이모지를 최소화했습니다.
     사진에는 촬영 시각(YYYY.MM.DD HH:MM)과 '아침나무 · N단계 6:50'을 Canvas로 각인해
     최대 720px JPEG(0.72)로 줄입니다. 시간 밖에는 '연습으로 찍어 보기'로 미리보기만 합니다.
     v20261227-58: 인앱 브라우저에서 '📷 보상 사진 찍기'가 안 찍히던 문제 —
       ① 파일 버튼은 1px 숨은 input 대신 `<label>` 버튼 영역 전체에 실제 input 을 투명하게 겹쳐 직접 탭
       ② 메인 버튼은 getUserMedia 로 시트 안 라이브 카메라 + '찰칵' 촬영을 먼저 시도하고,
          지원되지 않거나 거부/실패하면 바로 파일 선택 버튼으로 fallback
       ③ '앨범·파일에서 선택'(capture 없음) 보조 버튼을 항상 함께 제공 */
  var wakeCamStream = null;
  function wakeCameraSupported() {
    return !!(navigator && navigator.mediaDevices && typeof navigator.mediaDevices.getUserMedia === 'function');
  }
  function stopWakeCamera() {
    if (wakeCamStream) {
      try { wakeCamStream.getTracks().forEach(function (tr) { tr.stop(); }); } catch (e) {}
    }
    wakeCamStream = null;
    var v = document.getElementById('wakeCamVideo');
    if (v) { try { v.pause(); } catch (e1) {} try { v.srcObject = null; } catch (e2) {} }
  }
  /* 파일 입력 버튼 — 실제 <input type="file"> 을 버튼 영역 전체에 투명하게 겹쳐 둔 label.
     (hidden input + label for / input.click() 은 일부 안드로이드 인앱 WebView 에서 무반응) */
  function wakeFileButtonHtml(o) {
    var id = o.id || 'wakeCapture';
    var cls = o.cls || 'btn btn-primary btn-game wake-shot';
    var cap = o.capture ? ' capture="' + o.capture + '"' : '';
    return '<label class="' + cls + '" for="' + id + '">' + o.inner +
      '<input type="file" id="' + id + '" class="wake-capture-input" accept="image/*"' + cap + '></label>';
  }
  function wakeShotAreaHtml(wm) {
    var cam = (wm && wm.camera) || 'idle';
    var support = wakeCameraSupported();
    var out = '';
    if (cam === 'fallback') {
      out += '<p class="wake-win is-off"><b>카메라를 바로 열 수 없어요</b></p>' +
        '<p class="wake-win-hint wake-cam-hint">아래 버튼을 눌러 카메라로 보상 사진을 찍어 주세요.</p>';
    }
    if (cam === 'opening') {
      out += '<button type="button" class="btn btn-primary btn-game wake-shot" disabled><span aria-hidden="true">📷</span> 카메라 여는 중…</button>';
    } else if (support && cam !== 'fallback') {
      out += '<button type="button" class="btn btn-primary btn-game wake-shot" data-action="wakeCameraOpen"><span aria-hidden="true">📷</span> 보상 사진 찍기</button>';
    } else {
      out += wakeFileButtonHtml({ id: 'wakeCapture', capture: 'environment', cls: 'btn btn-primary btn-game wake-shot', inner: '<span aria-hidden="true">📷</span> 보상 사진 찍기' });
    }
    /* v20261227-63: '앨범·파일에서 선택' 링크 완전히 삭제 — 기상 인증은 지금 바로 카메라 촬영만 씁니다.
       (파일 입력 폴백도 capture="environment" 로 카메라 호출을 유지) */
    return out;
  }
  function wakeMissionHtml() {
    var wm = ui.wakeMission;
    if (!wm) return '';
    var h = S.active();
    var lvl = (h && h.currentLevel) || 1;
    var reward = wakeRewardOf(h);
    var ws = wakeWindowState(h);
    /* v20261228-66: 상시 카메라 기상 인증 — 시간대와 무관하게 항상 실제 촬영/인증으로 엽니다.
       성공 판정만 목표 시각 ±10분(ws.inWindow) 안에서 찍었는지(wm.official)로 가립니다.
       목표 시각 밖에 찍은 사진은 '시간 외 기상 기록'으로 본인 기록에만 저장합니다(모임 미등록·도장 미증가). */
    var official = !!wm.official;
    var closeBtn = '<button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>';
    /* v20261227-59 초심플: 캡션은 '기상 인증 · 6:40~7:00', 제목은 '보상 사진 찍기', 본문은 보상 이름 한 줄만. */
    var kick = '기상 인증' + (ws.label ? ' · ' + ws.label : '');
    var head = '<div class="sheet-grip"></div>' + closeBtn +
      '<p class="sheet-kicker">' + esc(kick) + '</p>' +
      '<h3>보상 사진 찍기</h3>' +
      '<p class="wake-reward">' + esc(reward) + '</p>';
    if (wm.busy) {
      return head + '<p class="wake-preparing">사진을 준비하는 중…</p>';
    }
    if (wm.camera === 'live') {
      /* v20261228-71: 시간 외 안내를 짧은 한 줄로 정리(카메라 뷰). */
      var camNote = ws.inWindow
        ? '촬영 시각이 사진 아래에 자동으로 찍혀요.'
        : '시간 외라 도장 없이 아침카페에 올라가요';
      /* v20261228-64: 사용자 요청('카메라닫기지워줘') — '찰칵' 아래 중복 '카메라 닫기' 링크를 삭제.
         라이브 카메라는 오른쪽 위 ✕ 닫기·배경 탭(closeSheet → stopWakeCamera)이나 촬영 완료(wakeCamSnap) 때 정상 종료됩니다. */
      return head + '<div class="wake-cam">' +
        '<video id="wakeCamVideo" class="wake-cam-video" autoplay playsinline muted></video>' +
        '<div class="wake-cam-actions">' +
          '<button type="button" class="btn btn-primary btn-game wake-cam-snap" data-action="wakeCamSnap"><span aria-hidden="true">📸</span> 찰칵</button>' +
        '</div>' +
        '<p class="wake-shot-note">' + esc(camNote) + '</p>' +
        '</div>';
    }
    if (wm.photo) {
      /* v20261228-66: 사진에는 우상단 '아침나무' 로고 + 좌하단 날짜·시간만 — '연습' 배지 없음
         v20261228-76: 사용자 캡처(1000015146) — 사진 안에 날짜·시간이 이미 찍혀 있어 중복인
         사진 아래 날짜·시간 캡션과 시간 외 안내 두 줄을 삭제.
         미리보기에는 큰 버튼과 '사진 다시 찍기' 링크만 남깁니다. */
      var photoHtml = '<div class="wake-prev">' +
        '<img src="' + esc(wm.photo) + '" alt="보상 사진 미리보기">' + '</div>';
      /* v20261227-63: '사진 다시 찍기'도 앨범이 아니라 카메라 호출 우선(capture="environment") */
      var retakeBtn = wakeFileButtonHtml({ id: 'wakeCaptureRetake', capture: 'environment', cls: 'sheet-link wake-retake', inner: '사진 다시 찍기' });
      if (official) {
        return head + photoHtml +
          '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="wakeMissionDone">기상 인증 완료</button></div>' +
          retakeBtn;
      }
      /* 목표 시각 밖 — 도장은 없지만 사진은 아침카페에 올라가는 시간 외 기상 기록 */
      return head + photoHtml +
        '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="wakeMissionDone">기록 저장하기</button></div>' +
        retakeBtn;
    }
    return head + wakeShotAreaHtml(wm);
  }

  function nickSheetHtml() {
    /* v20261227-63: 오른쪽 위 ✕ 가 이미 있어 왼쪽 아래 중복 '닫기' 링크를 삭제했습니다. */
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">아침카페 닉네임</p><h3>어떤 닉네임으로 남길까요?</h3>' +
      '<p class="sheet-desc">아침카페 테이블 사진과 한마디에 보이는 이름이에요. 이 기기에 저장되고 다음 글부터 바로 쓰여요.</p>' +
      '<input type="text" class="field nick-input" id="nickInput" value="' + esc(anonNick()) + '" maxlength="16" placeholder="예: 햇살맘" autocomplete="off">' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="saveNick">닉네임 저장</button></div>';
  }

  /* ---------------- v20261227-63 비공개 방문자 통계 ----------------
     abacus.jasoncameron.dev 카운터 (네임스페이스 habittree-github-io)
     · visitors-total        누적 방문 — 기기당 1회 (tinyme.counted.total)
     · visitors-YYYYMMDD     오늘 방문 — KST 기준 하루 1회 (tinyme.counted.day)
     · app-installs-total    Android WebView(앱) 실행 — 기기당 1회 (tinyme.counted.install)
     tinyme.exclude_visit === '1' 이면 모든 hit를 건너뛰고, 통계 시트에서 토글합니다.
     일반 화면에는 통계 버튼·숫자를 노출하지 않고, 설정 맨 아래 '방문자 통계' → 비밀번호(4자리) → 시트로만 엽니다. */
  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function lsDel(k) { try { localStorage.removeItem(k); } catch (e) {} }
  function ssGet(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function ssSet(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }
  /* ---------- v20261228-66: 기상송 설정 · 미리듣기 ----------
     기상송 목록(ALARM_SOUNDS)은 위쪽 상수에 있습니다. 설정은 localStorage(tinyme.alarm.v1)에
     저장하고, 변경할 때마다 native-bridge.js(TM_NATIVE.syncAlarmConfig)로 Android 앱에 알립니다. */
  function alarmSoundOf(id) {
    for (var i = 0; i < ALARM_SOUNDS.length; i++) if (ALARM_SOUNDS[i].id === id) return ALARM_SOUNDS[i];
    return null;
  }
  function alarmConfig() {
    var raw = null;
    try { raw = JSON.parse(lsGet(ALARM_LOCAL) || 'null'); } catch (e) { raw = null; }
    var enabled = !(raw && raw.enabled === false);
    var soundId = (raw && alarmSoundOf(raw.soundId)) ? raw.soundId : ALARM_DEFAULT_SOUND;
    /* v20270101-87: 요일(days) · 공휴일에는 끄기(skipHolidays)는 state 가 원본 — tinyme.alarm.v1 에도 함께 저장해 둡니다. */
    return { enabled: enabled, soundId: soundId, days: S.alarmDays(), skipHolidays: S.skipHolidays() };
  }
  function syncAlarmNative() {
    try { if (window.TM_NATIVE && typeof window.TM_NATIVE.syncAlarmConfig === 'function') window.TM_NATIVE.syncAlarmConfig(); } catch (e) {}
  }
  function saveAlarmConfig(cfg) {
    lsSet(ALARM_LOCAL, JSON.stringify({
      enabled: !!cfg.enabled, soundId: alarmSoundOf(cfg.soundId) ? cfg.soundId : ALARM_DEFAULT_SOUND,
      days: S.alarmDays(), skipHolidays: S.skipHolidays()
    }));
    syncAlarmNative();
  }
  /* v20270101-87: 갤럭시 알람 스타일 요일 선택 — 0=일 … 6=토. 요약 문구와 원형 버튼 7개. */
  var ALARM_DAY_NAMES = ['일', '월', '화', '수', '목', '금', '토'];
  function alarmDaysSummaryText(days) {
    var d = (Array.isArray(days) ? days : []).slice().sort(function (a, b) { return a - b; });
    if (!d.length) return '선택된 요일 없음';
    if (d.length === 7) return '매일';
    return '매주 ' + d.map(function (n) { return ALARM_DAY_NAMES[n]; }).join(', ');
  }
  function alarmDaysPickerHtml() {
    var days = S.alarmDays();
    var chips = ALARM_DAY_NAMES.map(function (nm, i) {
      var on = days.indexOf(i) >= 0;
      return '<button type="button" class="alarm-day' + (on ? ' is-on' : '') + (i === 0 ? ' is-sun' : '') + '" data-action="toggleAlarmDay" data-day="' + i + '" aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + nm + '요일">' + nm + '</button>';
    }).join('');
    return '<div class="alarm-days" role="group" aria-label="알람 요일">' +
      '<p class="alarm-days-sum" id="setAlarmDaysSum">' + esc(alarmDaysSummaryText(days)) + '</p>' +
      '<div class="alarm-days-row">' + chips + '</div>' +
      '</div>';
  }
  function refreshAlarmDaysUI() {
    var days = S.alarmDays();
    var sum = document.getElementById('setAlarmDaysSum');
    if (sum) sum.textContent = alarmDaysSummaryText(days);
    var btns = document.querySelectorAll('.alarm-day[data-action="toggleAlarmDay"]');
    for (var i = 0; i < btns.length; i++) {
      var n = parseInt(btns[i].getAttribute('data-day'), 10);
      var on = days.indexOf(n) >= 0;
      btns[i].classList.toggle('is-on', on);
      btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
  }
  function refreshAlarmPreviewUI() {
    var btns = document.querySelectorAll('[data-action="toggleAlarmPreview"]');
    for (var i = 0; i < btns.length; i++) {
      var id = btns[i].getAttribute('data-sound');
      var on = alarmPreview.id === id && alarmPreview.state !== 'idle';
      btns[i].classList.toggle('is-playing', on);
      btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
      btns[i].textContent = on ? '■ 정지' : '▶ 미리듣기';
    }
  }
  function stopAlarmPreview() {
    var a = alarmPreview.audio;
    alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle'; alarmPreview.token = null;
    if (a) {
      try { a.pause(); a.currentTime = 0; } catch (e) {}
    }
    refreshAlarmPreviewUI();
  }
  /* v20261229-81: 룩말영어 today.json(audioUrl|audio) — 상대경로면 룩말영어 Pages 기준 절대 URL로 풀어 준다. */
  function lookmalEnAudioUrl(json) {
    if (!json) return '';
    var raw = String(json.audioUrl || json.audio || '').trim();
    if (!raw) return '';
    try { return new URL(raw, LOOKMAL_EN_BASE).href; } catch (e) { return raw; }
  }
  function loadLookmalEnLatest() {
    return fetch(LOOKMAL_EN_META, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('today.json ' + r.status);
      return r.json();
    }).then(function (j) {
      var url = lookmalEnAudioUrl(j);
      if (!url) throw new Error('no audio url');
      return { url: url, day: j.day || null, title: j.title || '' };
    });
  }
  /* 룩말영어는 곡 파일이 매일 바뀌므로 미리듣기를 누를 때 today.json을 새로 읽어 최신 MP3를 재생합니다. */
  function startLookmalEnPreview(snd) {
    var token = {};
    alarmPreview.id = snd.id; alarmPreview.audio = null; alarmPreview.state = 'loading'; alarmPreview.token = token;
    refreshAlarmPreviewUI();
    loadLookmalEnLatest().then(function (info) {
      if (alarmPreview.token !== token) return;
      var a = new Audio(info.url);
      a.preload = 'auto';
      function done() {
        if (alarmPreview.audio !== a) return;
        alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle'; alarmPreview.token = null;
        refreshAlarmPreviewUI();
      }
      a.addEventListener('ended', done);
      a.addEventListener('error', function () { done(); toast('룩말영어 음원을 재생하지 못했어요. 연결을 확인해 주세요.'); });
      alarmPreview.audio = a; alarmPreview.state = 'loading';
      refreshAlarmPreviewUI();
      var pr = null;
      try { pr = a.play(); } catch (e1) { pr = null; }
      if (pr && typeof pr.then === 'function') {
        pr.then(function () {
          if (alarmPreview.audio !== a) return;
          alarmPreview.state = 'playing';
          refreshAlarmPreviewUI();
        }).catch(function () {
          if (alarmPreview.audio !== a) return;
          alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle'; alarmPreview.token = null;
          refreshAlarmPreviewUI();
          toast('룩말영어 음원을 재생하지 못했어요. 연결을 확인해 주세요.');
        });
      } else {
        alarmPreview.state = 'playing';
        refreshAlarmPreviewUI();
      }
    }).catch(function () {
      if (alarmPreview.token !== token) return;
      alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle'; alarmPreview.token = null;
      refreshAlarmPreviewUI();
      toast('룩말영어 음원을 불러오지 못했어요. 연결을 확인해 주세요.');
    });
  }
  /* v20261229-83: 오늘의 아침뉴스 today.json(audioUrl|audio) — 상대경로면 아침뉴스 Pages 기준 절대 URL로 풀어 준다. */
  function morningNewsAudioUrl(json) {
    if (!json) return '';
    var raw = String(json.audioUrl || json.audio || '').trim();
    if (!raw) return '';
    try { return new URL(raw, MORNING_NEWS_BASE).href; } catch (e) { return raw; }
  }
  function loadMorningNewsLatest() {
    return fetch(MORNING_NEWS_META, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('today.json ' + r.status);
      return r.json();
    }).then(function (j) {
      var url = morningNewsAudioUrl(j);
      if (!url) throw new Error('no audio url');
      return { url: url, date: j.date || null, title: j.title || '' };
    });
  }
  /* 아침뉴스도 음원이 매일 바뀌므로 미리듣기를 누를 때 today.json을 새로 읽어 최신 MP3를 재생합니다. */
  function startMorningNewsPreview(snd) {
    var token = {};
    alarmPreview.id = snd.id; alarmPreview.audio = null; alarmPreview.state = 'loading'; alarmPreview.token = token;
    refreshAlarmPreviewUI();
    loadMorningNewsLatest().then(function (info) {
      if (alarmPreview.token !== token) return;
      var a = new Audio(info.url);
      a.preload = 'auto';
      function done() {
        if (alarmPreview.audio !== a) return;
        alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle'; alarmPreview.token = null;
        refreshAlarmPreviewUI();
      }
      a.addEventListener('ended', done);
      a.addEventListener('error', function () { done(); toast('아침뉴스 음원을 재생하지 못했어요. 연결을 확인해 주세요.'); });
      alarmPreview.audio = a; alarmPreview.state = 'loading';
      refreshAlarmPreviewUI();
      var pr = null;
      try { pr = a.play(); } catch (e1) { pr = null; }
      if (pr && typeof pr.then === 'function') {
        pr.then(function () {
          if (alarmPreview.audio !== a) return;
          alarmPreview.state = 'playing';
          refreshAlarmPreviewUI();
        }).catch(function () {
          if (alarmPreview.audio !== a) return;
          alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle'; alarmPreview.token = null;
          refreshAlarmPreviewUI();
          toast('아침뉴스 음원을 재생하지 못했어요. 연결을 확인해 주세요.');
        });
      } else {
        alarmPreview.state = 'playing';
        refreshAlarmPreviewUI();
      }
    }).catch(function () {
      if (alarmPreview.token !== token) return;
      alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle'; alarmPreview.token = null;
      refreshAlarmPreviewUI();
      toast('아침뉴스 음원을 불러오지 못했어요. 연결을 확인해 주세요.');
    });
  }
  /* 한 번에 한 곡만 재생 — 다른 곡을 누르거나 설정을 닫으면 이전 곡은 정지합니다. */
  function toggleAlarmPreview(id) {
    var snd = alarmSoundOf(id) || ALARM_SOUNDS[0];
    if (alarmPreview.id === snd.id && alarmPreview.state !== 'idle') { stopAlarmPreview(); return; }
    stopAlarmPreview();
    if (typeof Audio === 'undefined') { toast('이 브라우저에서는 미리듣기를 할 수 없어요.'); return; }
    if (snd.id === 'lookmal_english') { startLookmalEnPreview(snd); return; }
    if (snd.id === 'morning_news') { startMorningNewsPreview(snd); return; }
    var a = new Audio('./' + snd.file);
    a.preload = 'auto';
    function done() {
      if (alarmPreview.audio !== a) return;
      alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle';
      refreshAlarmPreviewUI();
    }
    a.addEventListener('ended', done);
    a.addEventListener('error', function () { done(); toast('기상송을 불러오지 못했어요. 연결을 확인해 주세요.'); });
    alarmPreview.id = snd.id; alarmPreview.audio = a; alarmPreview.state = 'loading';
    refreshAlarmPreviewUI();
    var pr = null;
    try { pr = a.play(); } catch (e1) { pr = null; }
    if (pr && typeof pr.then === 'function') {
      pr.then(function () {
        if (alarmPreview.audio !== a) return;
        alarmPreview.state = 'playing';
        refreshAlarmPreviewUI();
      }).catch(function () {
        if (alarmPreview.audio !== a) return;
        alarmPreview.audio = null; alarmPreview.id = null; alarmPreview.state = 'idle';
        refreshAlarmPreviewUI();
        toast('기상송을 재생하지 못했어요.');
      });
    } else {
      alarmPreview.state = 'playing';
      refreshAlarmPreviewUI();
    }
  }
  function applyAlarmSelectionUI() {
    var cfg = alarmConfig();
    var rows = document.querySelectorAll('.alarm-row');
    for (var i = 0; i < rows.length; i++) {
      var on = rows[i].getAttribute('data-sound') === cfg.soundId;
      rows[i].classList.toggle('is-on', on);
      var pick = rows[i].querySelector('.alarm-pick');
      if (pick) pick.setAttribute('aria-checked', on ? 'true' : 'false');
      var radio = rows[i].querySelector('.alarm-radio');
      if (radio) radio.innerHTML = on ? CHECK : '';
    }
  }
  function statsKstDay() {
    var d = new Date(Date.now() + 9 * 3600 * 1000);
    var mo = d.getUTCMonth() + 1, da = d.getUTCDate();
    return d.getUTCFullYear() + (mo < 10 ? '0' : '') + mo + (da < 10 ? '0' : '') + da;
  }
  function visitExcluded() { return lsGet(VISIT_EXCLUDE_KEY) === '1'; }
  function setVisitExclude(on) { if (on) lsSet(VISIT_EXCLUDE_KEY, '1'); else lsDel(VISIT_EXCLUDE_KEY); }
  function cntHit(key) {
    if (visitExcluded()) return Promise.resolve(null);
    try {
      return fetch(CNT_API + '/hit/' + CNT_NS + '/' + encodeURIComponent(key), { cache: 'no-store', credentials: 'omit' })
        .then(function (r) {
          if (!r.ok) return null;
          return r.json().then(function (j) { return (j && typeof j.value === 'number') ? j.value : null; }).catch(function () { return null; });
        }).catch(function () { return null; });
    } catch (e) { return Promise.resolve(null); }
  }
  function cntGet(key) {
    try {
      return fetch(CNT_API + '/get/' + CNT_NS + '/' + encodeURIComponent(key), { cache: 'no-store', credentials: 'omit' })
        .then(function (r) {
          if (r.status === 404) {
            /* 아직 한 번도 없었던 카운터는 0으로 시작한다 (없을 때만 새로 만들어 둔다) */
            return fetch(CNT_API + '/create/' + CNT_NS + '/' + encodeURIComponent(key) + '?initializer=0', { cache: 'no-store', credentials: 'omit' })
              .catch(function () {}).then(function () { return 0; });
          }
          if (!r.ok) return null;
          return r.json().then(function (j) { return (j && typeof j.value === 'number') ? j.value : null; }).catch(function () { return null; });
        }).catch(function () { return null; });
    } catch (e) { return Promise.resolve(null); }
  }
  /* 기기당 한 번만 세는 카운터 (로컬 표시가 저장된 뒤에만 실제로 올린다) */
  function countOnce(key, flagKey) {
    if (visitExcluded()) return;
    if (lsGet(flagKey) === '1') return;
    cntHit(key).then(function (v) { if (v !== null) lsSet(flagKey, '1'); });
  }
  function countVisit() {
    if (visitExcluded()) return;
    var day = statsKstDay();
    /* 누적 방문: 기기당 1회 */
    countOnce('visitors-total', 'tinyme.counted.total');
    /* 오늘 방문: 기기당 하루 1회 (한국 시간 기준) */
    if (lsGet('tinyme.counted.day') !== day) {
      lsSet('tinyme.counted.day', day);
      cntHit('visitors-' + day).then(function (v) {
        if (v === null && lsGet('tinyme.counted.day') === day) lsDel('tinyme.counted.day');
      });
    }
    /* 앱 실행(위젯): Android WebView(앱)에서 기기당 1회 — 앱 WebView 가 주입하는 HabitTreeNative 또는 wv UA 로 판별
       (window.TM_NATIVE 는 일반 브라우저에서도 native-bridge.js 가 항상 정의하므로 쓰지 않습니다.) */
    var isApp = !!window.HabitTreeNative || /HabitTree|wv/i.test(navigator.userAgent || '');
    if (isApp) countOnce('app-installs-total', 'tinyme.counted.install');
  }
  function statNumText(n) {
    return (n === null || n === undefined) ? '—' : (Number(n).toLocaleString('ko-KR') + '명');
  }
  function loadVisitorStats() {
    var a = document.getElementById('stToday'), b = document.getElementById('stTotal'), c = document.getElementById('stInstall');
    if (!a || !b || !c) return;
    a.textContent = '…'; b.textContent = '…'; c.textContent = '…';
    Promise.all([cntGet('visitors-' + statsKstDay()), cntGet('visitors-total'), cntGet('app-installs-total')]).then(function (vals) {
      var a2 = document.getElementById('stToday'), b2 = document.getElementById('stTotal'), c2 = document.getElementById('stInstall');
      if (a2) a2.textContent = statNumText(vals[0]);
      if (b2) b2.textContent = statNumText(vals[1]);
      if (c2) c2.textContent = statNumText(vals[2]);
    });
  }
  function updateStatsExcludeUI() {
    var on = visitExcluded();
    var st = document.getElementById('stExcludeState');
    var cb = document.getElementById('stExclude');
    if (st) st.hidden = !on;
    if (cb) cb.checked = on;
  }
  function statsPassSheetHtml() {
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">방문자 통계</p><h3>비밀번호</h3>' +
      '<p class="sheet-desc">4자리 비밀번호를 입력해 주세요.</p>' +
      '<input type="password" class="field stats-pass-input" id="statsPassInput" inputmode="numeric" pattern="[0-9]*" maxlength="4" placeholder="••••" aria-label="4자리 비밀번호" autocomplete="off">' +
      '<p class="stats-pass-error" id="statsPassError" hidden>비밀번호가 맞지 않아요</p>' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="submitStatsPass">확인</button></div>';
  }
  function statsSheetHtml() {
    var ex = visitExcluded();
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">나만 보는 통계</p><h3>방문자 통계</h3>' +
      '<ul class="stat-list">' +
        '<li><span>오늘 방문</span><b id="stToday" class="num">…</b></li>' +
        '<li><span>누적 방문</span><b id="stTotal" class="num">…</b></li>' +
        '<li><span>앱 실행(위젯)</span><b id="stInstall" class="num">…</b></li>' +
      '</ul>' +
      '<p class="stat-note">Play 스토어 실제 다운로드 수는 Play Console에서만 정확히 보여요.</p>' +
      '<div class="stat-exclude"><span>이 기기 방문 제외</span><span id="stExcludeState" class="stat-exclude-state"' + (ex ? '' : ' hidden') + '>제외 중</span>' +
        '<label class="switch"><input type="checkbox" id="stExclude"' + (ex ? ' checked' : '') + ' aria-label="이 기기 방문 제외"><span class="track"></span><span class="knob"></span></label></div>' +
      '<div class="stat-actions"><button type="button" class="stat-btn" data-action="refreshVisitorStats">새로고침</button>' +
      '<button type="button" class="stat-btn primary" data-action="closeSheet">닫기</button></div>';
  }
  function openStatsSheet() { openSheet(statsSheetHtml()); loadVisitorStats(); }
  function openStatsPassSheet() {
    if (ssGet(STATS_AUTH_KEY) === '1') { openStatsSheet(); return; }
    openSheet(statsPassSheetHtml());
    setTimeout(function () { var el = document.getElementById('statsPassInput'); if (el) { try { el.focus(); } catch (e) {} } }, 140);
  }
  function fnv1a(str) {
    var h = 0x811c9dc5;
    for (var i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    return h >>> 0;
  }
  function checkStatsPass(code) {
    if (!/^\d{4}$/.test(code)) return Promise.resolve(false);
    var msg = 'tinyme-stats:' + code;
    if (window.crypto && crypto.subtle && crypto.subtle.digest && window.TextEncoder) {
      try {
        return crypto.subtle.digest('SHA-256', new TextEncoder().encode(msg)).then(function (buf) {
          var hex = Array.from(new Uint8Array(buf)).map(function (b) { return b.toString(16).padStart(2, '0'); }).join('');
          return hex === STATS_PASS_SHA256;
        }).catch(function () { return fnv1a(msg) === STATS_PASS_FNV; });
      } catch (e) {}
    }
    return Promise.resolve(fnv1a(msg) === STATS_PASS_FNV);
  }

  /* ---------------- 열매 (저장값 표시만) ----------------
     v20261222-43: 지선님 "기부는 나중에 생각하자 빼줘" — 열매 기부 관련 화면(버튼·카드·시트)은 모두 걷어냈습니다.
     store의 donations 저장 구조는 기존 사용자 데이터 보존을 위해 그대로 둡니다. */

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

  /* ---------------- onboarding / editor (4단계 습관 설계, v20261228-67) ----------------
     1/4 기상 시각 · 2/4 66일 사다리 · 3/4 이름과 기상송 · 4/4 환경과 보상(인증사진) */
  function scrollObTop() {
    var ov = overlayRoot.querySelector('.page-overlay');
    if (ov) ov.scrollTop = 0;
  }
  function obStepsHtml() {
    var o = ui.ob;
    var segs = [1, 2, 3, 4].map(function (n) {
      var cls = n < o.step ? 'done' : (n === o.step ? 'on' : '');
      return '<span class="ob-step-seg ' + cls + '"></span>';
    }).join('');
    /* v20261227-63: 상단 오른쪽 작은 '다음' 버튼을 없애고, 2/3 '다음'은 맨 아래
       큰 초록 버튼(1/3·3/3 주 버튼과 같은 .btn.btn-primary.btn-game)으로 옮겼습니다.
       v20261228-67: 4단계로 늘려 진행 막대 4칸 · 'N / 4'. */
    return '<div class="ob-steps">' +
      '<button type="button" class="ob-step-btn" data-action="obPrev"' + (o.step === 1 ? ' hidden' : '') + '>이전</button>' +
      '<div class="ob-step-mid"><div class="ob-step-track">' + segs + '</div>' +
      '<div class="ob-step-meta"><b class="num">' + o.step + ' / 4</b></div></div>' +
      '</div>';
  }
  /* v20261226-54: 온보딩 1/3 — 메모장 입력칸·삐뚤한 칩을 걷어 내고
     '큰 시계 카드(오전 6:00 · 시작 6:50 → 목표 6:00 · -10분/+10분)' + '반듯한 3×2 시간 그리드'로 전면 교체.
     선택 시각은 내부적으로 예전과 같은 목표 문자열('아침 6시' / '아침 6시 30분')로 넘겨
     2/3·3/3·저장·오늘 화면과 100% 호환됩니다. */
  var OB_TIME_MIN = 4 * 60;    /* 4:00 — -10분 미세 조정 하한 */
  var OB_TIME_MAX = 11 * 60;   /* 11:00 — +10분 미세 조정 상한 */
  var OB_TIME_DEFAULT = 360;   /* 6:00 — 목표 기본값 */
  /* v20261227-56: 1/3 '지금'과 '목표' 두 시각 — 기본값 지금 6:50 → 목표 6:00 (기존과 같은 6단계). */
  var OB_WAKE_START_DEFAULT = 6 * 60 + 50;   /* 6:50 */
  var OB_WAKE_MAX_DIFF = 100;                /* 지금-목표 최대 100분 (10칸 → 11단계, 66일 합 유지) */
  function obPad2(n) { return (n < 10 ? '0' : '') + n; }
  function obClockShort(min) {
    min = ((min % 1440) + 1440) % 1440;
    var hh = Math.floor(min / 60);
    return (hh % 12 || 12) + ':' + obPad2(min % 60);
  }
  function obClockParts(min) {
    min = ((min % 1440) + 1440) % 1440;
    var hh = Math.floor(min / 60);
    return { ampm: hh < 12 ? '오전' : '오후', time: obClockShort(min) };
  }
  /* 목표 문자열 — 기존 칩과 같은 '아침 6시' / '아침 6시 30분' 형식(store.js parseWakeClock 이 읽는 형식) */
  function obWakeGoalText(min) {
    min = ((min % 1440) + 1440) % 1440;
    var hh = Math.floor(min / 60), mm = min % 60;
    var ap = (hh >= 18 || hh < 5) ? '밤' : (hh < 12 ? '아침' : '오후');
    return ap + ' ' + (hh % 12 || 12) + '시' + (mm ? ' ' + mm + '분' : '');
  }
  function obWakeMinOf(ob) {
    var m = parseInt(ob && ob.wakeMin, 10);
    if (!(m >= OB_TIME_MIN && m <= OB_TIME_MAX)) m = OB_TIME_DEFAULT;
    return m;
  }
  function obWakeStartMinOf(ob) {
    var m = parseInt(ob && ob.wakeStartMin, 10);
    if (!(m >= OB_TIME_MIN && m <= OB_TIME_MAX)) m = OB_WAKE_START_DEFAULT;
    return m;
  }
  function obWakeFieldOf(ob) { return ob && ob.wakeField === 'start' ? 'start' : 'goal'; }
  /* 지금/목표 값을 항상 '지금 > 목표', 차이 10~100분 · 4:00~11:00 안으로 맞춥니다.
     changed = 방금 바꾼 칸('start' | 'goal') — 그 칸을 우선하고, 같아지거나 차이가 한계를 넘으면 상대 칸을 함께 옮깁니다. */
  function obWakePairNorm(start, goal, changed) {
    if (start < OB_TIME_MIN) start = OB_TIME_MIN;
    if (start > OB_TIME_MAX) start = OB_TIME_MAX;
    if (goal < OB_TIME_MIN) goal = OB_TIME_MIN;
    if (goal > OB_TIME_MAX) goal = OB_TIME_MAX;
    if (changed === 'start') {
      if (start - goal < 10) goal = start - 10;
      if (goal < OB_TIME_MIN) { goal = OB_TIME_MIN; start = goal + 10; }
      if (start - goal > OB_WAKE_MAX_DIFF) start = goal + OB_WAKE_MAX_DIFF;
    } else {
      if (start - goal < 10) start = goal + 10;
      if (start > OB_TIME_MAX) { start = OB_TIME_MAX; goal = start - 10; }
      if (start - goal > OB_WAKE_MAX_DIFF) goal = start - OB_WAKE_MAX_DIFF;
      if (goal < OB_TIME_MIN) { goal = OB_TIME_MIN; start = goal + OB_WAKE_MAX_DIFF; }
    }
    return { start: start, goal: goal };
  }
  function obWakeStepState(start, goal, field) {
    var m = obWakePairNorm(field === 'start' ? start - 10 : start, field === 'goal' ? goal - 10 : goal, field);
    var pl = obWakePairNorm(field === 'start' ? start + 10 : start, field === 'goal' ? goal + 10 : goal, field);
    return { canMinus: !(m.start === start && m.goal === goal), canPlus: !(pl.start === start && pl.goal === goal) };
  }
  /* 저장된 목표 문자열에서 시계 선택값(분)을 읽습니다. (예: '아침 7시 30분' → 450) */
  function obWakeMinFromGoal(goal) {
    var m = String(goal || '').match(/(오전|아침|오후|밤)?\s*(\d{1,2})\s*시(?:\s*(\d{1,2})\s*분)?/);
    if (!m) return OB_TIME_DEFAULT;
    var hh = parseInt(m[2], 10), mm = m[3] ? parseInt(m[3], 10) : 0;
    if (!(hh >= 0 && hh <= 23)) hh = 6;
    if (!(mm >= 0 && mm < 60)) mm = 0;
    var v = hh * 60 + mm;
    if (v < OB_TIME_MIN || v > OB_TIME_MAX) v = OB_TIME_DEFAULT;
    return v;
  }
  /* 기상 화면이 아닌 예전 습관을 수정할 때만 쓰는 기존 메모장 입력칸 1/3 */
  function obStep1LegacyHtml() {
    var ob = ui.ob;
    return '<div class="ob">' +
      '<h1>몇 시에 일어나고 싶나요?</h1>' +
      '<p class="lead">목표 기상 시각을 정하면 50분 전부터 10분씩 당겨 드려요.</p>' +
      '<textarea id="obGoal" class="ob-input" rows="2" placeholder="예: 아침 6시">' + esc(ob.goalText || '') + '</textarea>' +
      '<div class="chip-wrap">' + D.CHIPS.map(function (c) {
        return '<button type="button" class="chip" data-action="obChip" data-text="' + esc(c) + '">' + esc(c) + '</button>';
      }).join('') + '</div>' +
      '<div class="ob-actions"><button type="button" class="btn btn-primary btn-game" data-action="obDesign">다음</button></div>' +
      '</div>';
  }
  function obStep1Html() {
    var ob = ui.ob;
    /* 예전의 기상 외 습관을 수정할 때만 기존 입력칸을 유지합니다. */
    if (ob.editingId && ob.draft && ob.draft.type !== 'wake') return obStep1LegacyHtml();
    /* v20261227-56: 1/3 — '지금'과 '목표' 두 시각을 받아 단계를 동적으로 만듭니다.
       시계 카드 안 위쪽 '지금 6:50 / 목표 6:00' 두 칸(누르면 바꿀 칸 선택) + 아래 큰 시계(-10분 / 오전 6:00 / +10분).
       지금-목표 차이를 10분 단위로 나눠 단계 수(2~11단계)가 정해집니다. */
    var field = obWakeFieldOf(ob);
    var start = obWakeStartMinOf(ob), goal = obWakeMinOf(ob);
    var sp = obClockParts(start), gp = obClockParts(goal);
    var parts = field === 'start' ? sp : gp;
    var st = obWakeStepState(start, goal, field);
    var steps = Math.round((start - goal) / 10);
    var nStages = Math.max(1, Math.min(10, steps)) + 1;
    return '<div class="ob ob-clock">' +
      '<h1>몇 시에 일어나고 싶나요?</h1>' +
      '<p class="lead">지금 기상 시각과 목표 시각을 정하면 10분씩 당겨 드려요.</p>' +
      '<div class="clock-card">' +
        '<div class="clock-pair" role="group" aria-label="바꿀 시각 고르기">' +
          '<button type="button" class="clock-pick is-start' + (field === 'start' ? ' is-on' : '') + '" data-action="obPickWake" data-field="start" aria-pressed="' + (field === 'start' ? 'true' : 'false') + '">' +
            '<span class="cp-k">지금</span>' +
            '<span class="cp-v"><i class="cp-ap">' + sp.ampm + '</i><b class="cp-t num">' + sp.time + '</b></span>' +
          '</button>' +
          '<button type="button" class="clock-pick is-goal' + (field === 'goal' ? ' is-on' : '') + '" data-action="obPickWake" data-field="goal" aria-pressed="' + (field === 'goal' ? 'true' : 'false') + '">' +
            '<span class="cp-k">목표</span>' +
            '<span class="cp-v"><i class="cp-ap">' + gp.ampm + '</i><b class="cp-t num">' + gp.time + '</b></span>' +
          '</button>' +
        '</div>' +
        '<div class="clock-row">' +
          '<button type="button" class="clock-step" data-action="obTimeStep" data-delta="-10" aria-label="10분 앞당기기"' + (st.canMinus ? '' : ' disabled') + '>-10분</button>' +
          '<div class="clock-face" aria-live="polite"><span class="clock-ampm">' + parts.ampm + '</span><span class="clock-time num" id="obClockTime">' + parts.time + '</span></div>' +
          '<button type="button" class="clock-step" data-action="obTimeStep" data-delta="10" aria-label="10분 늦추기"' + (st.canPlus ? '' : ' disabled') + '>+10분</button>' +
        '</div>' +
        '<p class="clock-flow" aria-live="polite">' + sp.time + '<span class="cf-arrow" aria-hidden="true">→</span>' + gp.time + '<span class="cf-sep" aria-hidden="true">·</span><b>' + nStages + '단계</b></p>' +
      '</div>' +
      '<div class="ob-actions"><button type="button" class="btn btn-primary btn-game" data-action="obDesign">다음</button></div>' +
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
      var base = S.designLevels(cfg.key || (d && d.type) || 'growth', null, (d && d.goal) || '', (d && d.wakeStart) || '');
      if (base && base[idx]) baseAct = String(base[idx].action || '').trim();
    } catch (e) { baseAct = ''; }
    if (!baseAct) baseAct = String((cfg.actions && cfg.actions[idx]) || '').trim();
    return {
      when: wakeWhenHint(d, idx),
      where: wakeWhereHint(d, idx),
      action: baseAct.slice(0, 40),
      reward: REWARD_HINT
    };
  }
  /* v20261226-51: 기상 단계 카드의 흐린 예시 — 단계별 알람 시각·장소를 보여 줍니다.
     (예: 1단계 '아침 6시 50분 알람이 울리면' / '거실 정수기 앞에서') */
  function wakeWhenHint(d, idx) {
    if (!d || d.type !== 'wake') return WHEN_HINT;
    var arr = [];
    try { arr = S.wakeWhens(d.goal || '', d.wakeStart || '') || []; } catch (e) { arr = []; }
    return arr[idx] || WHEN_HINT;
  }
  function wakeWhereHint(d, idx) {
    if (!d || d.type !== 'wake') return WHERE_HINT;
    return (D.TYPES.wake.wheres || [])[idx] || WHERE_HINT;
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
      when: wakeWhenHint(d, idx),
      where: wakeWhereHint(d, idx),
      action: String(h.action || '').trim().slice(0, 40) || tpl.action,
      reward: REWARD_HINT
    };
  }
  function stageCardHtml(l, currentLevel, ph, lastLevel) {
    ph = ph || {};
    var headHint = l.level === 1 ? '2분 안에 끝나는 크기' : (l.level === (lastLevel || 5) ? '최종 크기' : '');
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
    for (var i = 0; i < d.levels.length; i++) if (d.levels[i] && !d.levels[i].locked) n = i + 1;
    return n;
  }
  function obMaxStage(o) {
    if (!o || !o.draft) return 1;
    return o.editingId ? obEditMaxLevel(o.draft) : 1;
  }
  function obStep2Html() {
    var o = ui.ob, d = o.draft;
    if (!d) return obStep1Html();
    /* v20261226-53: 온보딩 2/3와 습관 수정 2/3를 같은 초미니멀 화면으로 통일합니다.
       1단계 입력 카드·'2분 규칙' 줄·'예시 일찍 일어난다' 줄·안내 2줄·난이도 텍스트를 모두 빼고
       리드 한 줄 + 6단계 사다리 표('1단계 6시 50분 기상' ~ '6단계 6시 기상') + 66일 완성 흐름 카드만 보여 줍니다.
       수정에서는 저장된 언제·어디서·행동 값을 그대로 두고 화면에만 안내합니다(입력칸 없음). */
    return '<div class="ob">' +
      '<p class="lead">5일마다 10분씩 앞당겨요.</p>' +
      twoMinRuleHtml(d.type, d, true) +
      (d.type === 'wake' ? wakeRoad66Html(d) : '') +
      '<div class="ob-actions"><button type="button" class="btn btn-primary btn-game" data-action="obNext">다음</button></div>' +
      '</div>';
  }
  /* 《아주 작은 습관의 힘》 '2분 규칙'과 현재 설계 중인 습관 종류(d.type)에 맞는 단계 예시(5단계·기상은 6단계) — 1단계(LV.1) 설정 화면에만 보여 줍니다.
     v20261218-31: 어떤 습관을 골라도 '일찍 일어난다'만 보이던 고정 예시를 11종 유형별 제목·행동으로 바꿉니다. */
  var TWO_MIN_DEGS = {
    5: ['무척 쉬움', '쉬움', '중간', '어려움', '무척 어려움'],
    6: ['무척 쉬움', '쉬움', '중간', '조금 어려움', '어려움', '무척 어려움']
  };
  function twoMinExample(type, draft) {
    var key = D.TYPES[type] ? type : 'growth';
    var cfg = D.TYPES[key];
    var draftLevels = (draft && Array.isArray(draft.levels) && draft.levels.length) ? draft.levels : null;
    var degs = TWO_MIN_DEGS[draftLevels ? draftLevels.length : (cfg.actions || []).length] || TWO_MIN_DEGS[5];
    var n = degs.length;
    var acts = (cfg.actions || []).slice(0, n);
    /* v20261226-52: 온보딩에서는 지금 설계된 목표 시각 기준의 단계 문구(예: 7시 목표 → 7시 50분…)를
       그대로 사다리에 보여 줍니다. (6시 목표면 템플릿과 같은 6시 50분 → 6시) */
    if (draftLevels) {
      for (var di = 0; di < n; di++) {
        var dt = String((draftLevels[di] && draftLevels[di].action) || '').replace(/\s+/g, ' ').trim();
        if (dt) acts[di] = dt.slice(0, 40);
      }
    }
    while (acts.length < n) acts.push('');
    return {
      title: cfg.ruleTitle || cfg.label,
      steps: acts.map(function (text, i) {
        return { lv: (i + 1) + '단계', deg: degs[i] || '', text: text };
      })
    };
  }
  /* v20261226-53: 2/3 기상 사다리(초미니멀) — '1단계 6시 50분 기상' ~ 'N단계 6시 기상'.
     v20261227-56: 단계 수가 '지금 → 목표' 차이에 따라 2~11단계로 달라집니다(설계 초안 levels 그대로).
     v20261227-58: 저장된 옛 긴 문구('6시 50분 알람에 거실 나와 물 한 잔 마시고 기상')가 남아 있어도
     화면에는 단계 시각 기준의 짧은 문구('6시 50분 기상' / 정각이면 '6시 기상')만 보여 줍니다. */
  function wakeShortClockKo(t) {
    var s = String(t || '').trim();
    var m = s.match(/^(\d{1,2}):(\d{2})$/);
    if (!m) return s;
    var hh = parseInt(m[1], 10) % 24, mm = parseInt(m[2], 10);
    return (hh % 12 || 12) + '시' + (mm ? ' ' + mm + '분' : '');
  }
  function wakeShortActionText(h, idx, fallback) {
    var t = '';
    try { t = S.wakeLevelTime(h, idx + 1) || ''; } catch (e) { t = ''; }
    if (!t) t = wakeShortClockKo(String(fallback || '').match(/\d{1,2}\s*시(?:\s*\d{1,2}\s*분)?/) ? String(fallback).match(/\d{1,2}\s*시(?:\s*\d{1,2}\s*분)?/)[0].replace(/\s+/g, ' ') : '');
    var ko = wakeShortClockKo(t);
    if (!ko && fallback) {
      /* 시각을 읽지 못해도 옛 긴 문구를 그대로 보여 주지 않습니다. */
      ko = String(fallback).replace(/\s*알람에\s*거실\s*나와\s*물\s*한\s*잔\s*마시고\s*/g, ' ').replace(/\s+/g, ' ').trim();
    }
    if (!ko) return '';
    return /기상$/.test(ko) ? ko : (ko + ' 기상');
  }
  function wakeLadderMinHtml(d) {
    var acts = [];
    if (d && Array.isArray(d.levels) && d.levels.length) {
      acts = d.levels.map(function (lv, i) { return wakeShortActionText(d, i, lv && lv.action); });
    }
    if (!acts.length) {
      try { acts = (S.wakeTimeLabels((d && d.goal) || '', (d && d.wakeStart) || '') || []).map(function (t) { return t + ' 기상'; }); } catch (e) { acts = []; }
    }
    var steps = acts.map(function (act, i) {
      return '<li class="rule5-step' + (i === 0 ? ' is-now' : '') + '">' +
        '<span class="rule5-lv">' + (i + 1) + '단계</span>' +
        '<span class="rule5-text">' + esc(act || '') + '</span></li>';
    }).join('');
    return '<div class="rule2 rule2-min rule2-wake" aria-label="기상 ' + acts.length + '단계 미리보기">' +
      '<div class="rule5"><ol class="rule5-list">' + steps + '</ol></div></div>';
  }
  function twoMinRuleHtml(type, draft, minimal) {
    /* v20261226-53: 초미니멀(2/3) — 안내 2줄·난이도 텍스트가 없습니다. 기상은 전용 6단계 사다리,
       그 밖의 습관 유형(예전 데이터 수정)은 행동 문구만 담은 사다리로 보여 줍니다. */
    if (minimal) {
      if (type === 'wake') return wakeLadderMinHtml(draft);
      var exm = twoMinExample(type, draft);
      var msteps = exm.steps.map(function (s, i) {
        return '<li class="rule5-step' + (i === 0 ? ' is-now' : '') + '">' +
          '<span class="rule5-lv">' + s.lv + '</span>' +
          '<span class="rule5-text">' + esc(s.text) + '</span></li>';
      }).join('');
      return '<div class="rule2 rule2-min" aria-label="단계 미리보기">' +
        '<div class="rule5"><ol class="rule5-list">' + msteps + '</ol></div></div>';
    }
    var ex = twoMinExample(type, draft);
    var steps = ex.steps.map(function (s, i) {
      return '<li class="rule5-step' + (i === 0 ? ' is-now' : '') + '">' +
        '<span class="rule5-lv">' + s.lv + '</span>' +
        '<span class="rule5-text">' + esc(s.text) + '</span>' +
        '<span class="rule5-deg">' + s.deg + '</span></li>';
    }).join('');
    var hint = '<p class="rule2-hint">지금 정하는 1단계가 첫 단계, <b>무척 쉬움</b>이에요.<br>작은 시작이 ' + ex.steps.length + '단계까지 이어져요.</p>';
    var ladder = '<div class="rule5" aria-label="' + esc(ex.title) + ' ' + ex.steps.length + '단계 예시">' +
        '<div class="rule5-title"><span class="rule5-kicker">예시</span>' + esc(ex.title) + '</div>' +
        '<ol class="rule5-list">' + steps + '</ol>' +
      '</div>';
    return '<div class="rule2" aria-label="2분 규칙">' +
      '<div class="rule2-head"><span class="rule2-badge">2분 규칙</span>' +
      '<p class="rule2-quote">새로운 습관을 시작할 때, 그 일을 <b>2분 이하</b>로 해라.</p></div>' +
      hint + ladder + '</div>';
  }
  /* v20261226-52 → 53: 2/3 — 6 + 30 + 30 = 66일 완성 흐름 카드.
     ① 앞 6일 적응기(1단계 시각) → ② 가운데 30일 5일마다 10분씩 당기기(1~6단계, 7~36일차)
     → ③ 마지막 30일 정착기(목표 시각). 시각은 목표 기상 시각에서 자동 계산(6시 목표 → 6:50 … 6:00).
     v20261226-53: 섹션 오른쪽 중복 날짜 라벨(1~6일차·7~36일차·37~66일차)을 지우고,
     설명은 '6:50 기상 (동작 익히기)' / '6:00 기상 (습관 완성)'으로 짧게 줄였습니다.
     (가운데 30일 칸의 작은 일차 표시 7~11일차 … 32~36일차는 그대로 유지) */
  /* v20261227-55: 66일 완성 흐름 — 세로 타임라인을 걷어 내고 오늘 화면과 같은
     가로 3구간 알약 막대(높이 24px · 둥근 pill)로 바꿉니다.
     막대 안 'N일 | N일 | N일', 막대 아래 3칸: 적응기 · 당기기 · 정착기.
     v20261227-56: 단계 수에 따른 동적 66일 배분 — 적응기 6일 + 당기기(단계 수×5일) + 정착기(나머지).
     예) 6:50→6:00 6단계 = 6 + 30 + 30 / 6:30→6:00 4단계 = 6 + 20 + 40
     막대 아래 3칸도 위 막대와 같은 비율(flex)로 맞추고 가운데 정렬해 당기기·정착기가 자기 막대 정중앙에 놓입니다. */
  function wakeRoad66Html(d) {
    var plan = null;
    try { plan = S.wakePlanOf({ type: 'wake', goal: (d && d.goal) || '', wakeStart: (d && d.wakeStart) || '', levels: (d && d.levels) || [] }); } catch (e) { plan = null; }
    if (!plan) plan = { start: 410, goal: 360, n: 6, adapt: 6, climb: 30, settle: 30 };
    var start = S.wakeClockShort(plan.start);
    var goalT = S.wakeClockShort(plan.goal);
    var adapt = plan.adapt, climb = plan.climb, settle = plan.settle;
    return '<div class="road66" aria-label="66일 완성 흐름">' +
      '<div class="road66-head"><b class="road66-title">66일 완성 흐름</b><span class="road66-sum">' + adapt + ' + ' + climb + ' + ' + settle + ' = 66일</span></div>' +
      '<div class="road66-bar" role="img" aria-label="' + adapt + '일 적응기 · ' + climb + '일 당기기 · ' + settle + '일 정착기">' +
        '<span class="road66-seg is-adapt" style="flex:' + adapt + '">' + adapt + '일</span>' +
        '<span class="road66-seg is-pull" style="flex:' + climb + '">' + climb + '일</span>' +
        '<span class="road66-seg is-settle" style="flex:' + settle + '">' + settle + '일</span>' +
      '</div>' +
      '<div class="road66-legend" style="grid-template-columns:' + adapt + 'fr ' + climb + 'fr ' + settle + 'fr">' +
        '<div class="road66-col is-adapt"><b class="road66-phase">적응기</b><span class="road66-tm">' + esc(start) + '</span><span class="road66-note">동작 익히기</span></div>' +
        '<div class="road66-col is-pull"><b class="road66-phase">당기기</b><span class="road66-tm">' + esc(start) + ' → ' + esc(goalT) + '</span><span class="road66-note">5일마다 -10분</span></div>' +
        '<div class="road66-col is-settle"><b class="road66-phase">정착기</b><span class="road66-tm">' + esc(goalT) + '</span><span class="road66-note">습관 완성</span></div>' +
      '</div>' +
    '</div>';
  }
  /* v20261226-54: 환경 세팅 설명은 짧은 한 줄로 — '의지보다 환경! 전날 밤 신호를 미리 만들어 둬요.' */
  var ENV_GUIDE = '의지보다 환경! 전날 밤 신호를 미리 만들어 둬요.';
  var ENV_PH = '환경 세팅 예시';
  /* 환경 세팅은 저장된 개수 그대로(1개~여러 개) 씁니다. 없던 데이터만 유형별 예시를 씁니다.
     v20261227-58: 사용자가 3/3에서 환경 항목을 모두 해제해 저장한 빈 배열([])을
     '저장값 없음'으로 보고 유형별 예시(envTpl)로 되돌리지 않습니다. envs 필드 자체가 없는
     아주 오래된 저장값만 예시를 씁니다(기상은 예시 폴백 없음 — 3/3 세팅 예시가 따로 있음). */
  function envListOf(d) {
    var cfg = D.TYPES[d.type] || D.TYPES.growth;
    var tpl = cfg.envs || [];
    var src = Array.isArray(d.envs) ? d.envs : (d.type === 'wake' ? [] : tpl);
    return src.map(function (x) { return String(x || '').replace(/\s+/g, ' ').trim().slice(0, 60); });
  }
  function envCheckedOf(d) {
    var envs = envListOf(d);
    var ck = Array.isArray(d.envChecked) ? d.envChecked : [];
    return envs.map(function (_, i) { return ck[i] === undefined ? true : !!ck[i]; });
  }
  /* 3단계 환경 세팅 — 처음에는 추천 1개만 보여 주고, '+ 추가'로 필요할 때만 늘립니다.
     추가한 줄의 placeholder 에는 다음 추천 문구(없으면 '환경 세팅 예시')를 보여 줍니다. */
  function envHintsOf(o, d) {
    /* v20261227-58: 기상 직접 추가 칸 placeholder 에 옛 예시('11시 전에 잠들기' 등)가 새지 않게 합니다. */
    if (d && d.type === 'wake') return [];
    if (o && Array.isArray(o.envHints) && o.envHints.length) return o.envHints;
    return ((D.TYPES[d.type] || D.TYPES.growth).envs || []).slice();
  }
  /* v20261227-55: 3/3 환경 세팅(기상) — 목표 취침 · 주말 토글 · 체크박스 1줄을 걷어 내고
     심플한 '세팅 예시' 체크 리스트 + '+ 추가'(직접 입력)로 바꿉니다. 선택된 항목만 저장돼 '환경 체크'에 들어갑니다.
     v20261227-56: '11시 전에 잠들기'는 첫 줄과 겹쳐 제거(세팅 예시 3개).
     첫 줄 문구를 한글 12시간제 '11시 50분 전에 자기' 형식으로 — 1단계 기상 시각 − 7시간 자동
     (예: 6:50 기상 → 11시 50분 전에 자기 · 6:30 기상 → 11시 30분 전에 자기 · 7:00 기상 → 12시 전에 자기). */
  var WAKE_ENV_EXAMPLES = ['주말에도 비슷하게 일어나기', '핸드폰 멀리 두기'];
  var WAKE_BED_OLD_MARK = '전에 눕기 (7시간 수면)';
  function wakeBedKorean(hhmm) {
    var m = String(hhmm || '').match(/^(\d{2}):(\d{2})$/);
    if (!m) return '';
    var hh = parseInt(m[1], 10), mm = parseInt(m[2], 10);
    return (hh % 12 || 12) + '시' + (mm ? ' ' + mm + '분' : '');
  }
  function isWakeBedEnvText(s) {
    var t = String(s || '').trim();
    if (t.indexOf(WAKE_BED_OLD_MARK) >= 0) return true;
    return /^\d{1,2}시(\s\d{1,2}분)?\s?전에 (?:자기|잠들기)$/.test(t);
  }
  function wakeEnvExamples(d) {
    var bed = '';
    try { bed = S.wakeBedAuto({ levels: (d && d.levels) || [], currentLevel: 1 }) || ''; } catch (e) { bed = ''; }
    var list = [];
    var ko = wakeBedKorean(bed);
    if (ko) list.push(ko + ' 전에 자기');
    return list.concat(WAKE_ENV_EXAMPLES);
  }
  function wakeEnvExState(d) {
    var exs = wakeEnvExamples(d);
    var st = Array.isArray(d.wakeEnvEx) ? d.wakeEnvEx : null;
    if (st) return exs.map(function (_, i) { return st[i] !== false; });
    var envs = Array.isArray(d.envs) ? d.envs : [];
    var ck = Array.isArray(d.envChecked) ? d.envChecked : [];
    return exs.map(function (t, i) {
      var idx = envs.indexOf(t);
      if (idx < 0 && i === 0 && t) {
        for (var j = 0; j < envs.length; j++) if (isWakeBedEnvText(envs[j])) { idx = j; break; }
      }
      return idx >= 0 ? (ck[idx] !== false) : true;
    });
  }
  /* v20261227-60: 세팅 예시 문구도 3/3에서 직접 고칠 수 있습니다 — 줄마다 input 으로 보여 줄 현재 문구.
     수정한 문구는 d.wakeEnvExText[i] 에 남고, 저장 시 envs 에 그 문구 그대로 들어갑니다. */
  function wakeEnvExTexts(d) {
    var exs = wakeEnvExamples(d);
    var tx = Array.isArray(d && d.wakeEnvExText) ? d.wakeEnvExText : [];
    return exs.map(function (t, i) {
      var v = tx[i];
      return (v === undefined || v === null) ? t : String(v);
    });
  }
  /* v20261227-63: 세팅 예시 줄도 직접 추가 줄처럼 ×로 삭제합니다. 삭제한 예시 줄은
     d.wakeEnvExDel[i] = true 로 남겨, 저장 후 수정 화면에 다시 들어와도 되살아나지 않습니다. */
  function wakeEnvExDelState(d) {
    var exs = wakeEnvExamples(d);
    var del = Array.isArray(d && d.wakeEnvExDel) ? d.wakeEnvExDel : [];
    return exs.map(function (_, i) { return del[i] === true; });
  }
  function wakeEnvCustomState(d) {
    if (Array.isArray(d.wakeEnvCustom)) return d.wakeEnvCustom.map(function (c) { c = c || {}; return { text: String(c.text || ''), on: c.on !== false, placeholder: String(c.placeholder || ENV_PH) }; });
    var exs = wakeEnvExamples(d);
    var envs = Array.isArray(d.envs) ? d.envs : [];
    var ck = Array.isArray(d.envChecked) ? d.envChecked : [];
    var out = [];
    envs.forEach(function (t, i) {
      var s = String(t || '').trim();
      if (!s) return;
      if (exs.indexOf(s) >= 0) return;
      if (i === 0 && isWakeBedEnvText(s)) return;
      out.push({ text: s, on: ck[i] !== false, placeholder: ENV_PH });
    });
    return out;
  }
  function wakeEnvFromStored(h) {
    /* 수정 진입: 저장된 envs/envChecked를 예시 3개 체크 상태 + 문구 + 직접 입력 목록으로 나눕니다.
       v20261227-60: 예시 줄 문구를 고쳐 저장한 기록(예: '11시 전에 자기')도 예시 줄로 되돌려
       체크 상태·바뀐 문구 그대로 보여 줍니다. */
    var exs = wakeEnvExamples(h);
    var envs = Array.isArray(h.envs) ? h.envs : [];
    var ck = Array.isArray(h.envChecked) ? h.envChecked : [];
    var exOn = exs.map(function () { return false; });
    var exText = exs.slice();
    var savedTx = Array.isArray(h.wakeEnvExText) ? h.wakeEnvExText : [];
    var savedDel = Array.isArray(h.wakeEnvExDel) ? h.wakeEnvExDel : [];
    var exDel = exs.map(function (_, i) { return savedDel[i] === true; });
    var custom = [];
    envs.forEach(function (t, i) {
      var s = String(t || '').trim();
      if (!s) return;
      var on = ck[i] !== false;
      var exIdx = exs.indexOf(s);
      /* v20261227-60: 예시 줄을 고쳐 저장한 문구는 저장해 둔 예시 문구 목록(wakeEnvExText)으로 찾아
         같은 예시 줄에 그대로 돌려놓습니다. */
      if (exIdx < 0) {
        for (var k = 0; k < exs.length; k++) {
          var sv = String(savedTx[k] == null ? '' : savedTx[k]).trim();
          if (sv && sv === s) { exIdx = k; break; }
        }
      }
      if (exIdx < 0 && isWakeBedEnvText(s)) exIdx = 0;
      /* v20261227-63: ×로 삭제한 예시 줄과 같은 문구의 저장값은 예시 줄을 되살리지 않고 직접 입력 줄로 둡니다. */
      if (exIdx >= 0 && exDel[exIdx]) exIdx = -1;
      if (exIdx >= 0 && !exOn[exIdx]) { exOn[exIdx] = on; exText[exIdx] = s; return; }
      custom.push({ text: s, on: on, placeholder: ENV_PH });
    });
    return { ex: exOn, custom: custom, text: exText, del: exDel };
  }
  function wakeEnvBlockHtml(d) {
    var exs = wakeEnvExamples(d);
    var exOn = wakeEnvExState(d);
    var exDel = wakeEnvExDelState(d);
    var cus = wakeEnvCustomState(d);
    var hints = envHintsOf(ui.ob, d);
    var exTexts = wakeEnvExTexts(d);
    var exHtml = exs.map(function (t, i) {
      if (exDel[i]) return '';
      var on = exOn[i] !== false;
      /* v20261227-60: 왼쪽 체크박스 = 체크/해제, 오른쪽 입력칸 = 문구를 직접 눌러 수정
         v20261227-63: 오른쪽 ✎ 아이콘을 빼고, 직접 추가 줄과 같은 × 삭제 버튼을 답니다. */
      return '<div class="env-item env-ex-item' + (on ? ' is-on' : '') + '">' +
        '<input type="checkbox" class="env-cb" id="envExCb' + i + '" data-env-ex="' + i + '"' + (on ? ' checked' : '') + '>' +
        '<label class="env-box" for="envExCb' + i + '">' + CHECK + '</label>' +
        '<input type="text" class="env-input env-ex-input" id="fEnvEx' + i + '" value="' + esc(exTexts[i]) + '" maxlength="60" placeholder="' + esc(t) + '" aria-label="환경 세팅 예시 ' + (i + 1) + ' 문구 수정" autocomplete="off">' +
        '<button type="button" class="env-del" data-action="removeEnvExRow" data-idx="' + i + '" aria-label="환경 세팅 예시 ' + (i + 1) + ' 삭제">×</button></div>';
    }).join('');
    var exVisible = exs.some(function (_, i) { return !exDel[i]; });
    var cusHtml = cus.map(function (c, i) {
      var on = c.on !== false;
      var ph = c.placeholder || hints[i] || ENV_PH;
      return '<div class="env-item' + (on ? ' is-on' : '') + '">' +
        '<input type="checkbox" class="env-cb" id="envCb' + i + '" data-env="' + i + '"' + (on ? ' checked' : '') + '>' +
        '<label class="env-box" for="envCb' + i + '">' + CHECK + '</label>' +
        '<input type="text" class="env-input" id="fEnv' + (i + 1) + '" value="' + esc(c.text) + '" maxlength="60" placeholder="' + esc(ph) + '" aria-label="환경 세팅 직접 추가 ' + (i + 1) + '" autocomplete="off">' +
        '<button type="button" class="env-del" data-action="removeEnvRow" data-idx="' + i + '" aria-label="환경 세팅 직접 추가 ' + (i + 1) + ' 삭제">×</button></div>';
    }).join('');
    /* v20261228-67: 사용자 요청('세팅예시빼자') — '세팅 예시' 소제목을 빼고 항목 줄과 '+ 추가'만 둡니다. */
    return '<div class="t3-card env-block"><h2 class="t3-title env-head-title">환경 세팅</h2>' +
      '<p class="fhint env-guide">' + ENV_GUIDE + '</p>' +
      (exVisible ? '<div class="env-list env-ex-list">' + exHtml + '</div>' : '') +
      (cusHtml ? '<div class="env-list env-custom-list">' + cusHtml + '</div>' : '') +
      '<button type="button" class="env-add" data-action="addEnvRow">+ 추가</button></div>';
  }
  function envBlockHtml(d, extraTop) {
    if (d && d.type === 'wake') return wakeEnvBlockHtml(d);
    var o = ui.ob;
    var envs = envListOf(d), cks = envCheckedOf(d);
    var hints = envHintsOf(o, d);
    var count = Math.max(1, (o && o.envRows) ? o.envRows : 1);
    var rows = '';
    for (var i = 0; i < count; i++) {
      var t = envs[i] === undefined ? '' : envs[i];
      var on = cks[i] === undefined ? true : cks[i];
      var ph = i === 0 ? (t ? ENV_PH : (hints[0] || ENV_PH)) : (hints[i] || ENV_PH);
      rows += '<div class="env-item' + (on ? ' is-on' : '') + '">' +
        '<input type="checkbox" class="env-cb" id="envCb' + i + '" data-env="' + i + '"' + (on ? ' checked' : '') + '>' +
        '<label class="env-box" for="envCb' + i + '">' + CHECK + '</label>' +
        '<input type="text" class="env-input" id="fEnv' + (i + 1) + '" value="' + esc(t) + '" maxlength="60" placeholder="' + esc(ph) + '" aria-label="환경 세팅 ' + (i + 1) + '" autocomplete="off">' +
        (count >= 2 ? '<button type="button" class="env-del" data-action="removeEnvRow" data-idx="' + i + '" aria-label="환경 세팅 ' + (i + 1) + ' 삭제">×</button>' : '') +
        '</div>';
    }
    return '<div class="t3-card env-block"><h2 class="t3-title env-head-title">환경 세팅</h2>' +
      '<p class="fhint env-guide">' + ENV_GUIDE + '</p>' +
      (extraTop || '') +
      '<div class="env-list">' + rows + '</div>' +
      '<button type="button" class="env-add" data-action="addEnvRow">+ 추가</button></div>';
  }
  /* v20261226-54: ‘일어나서 하고 싶은 일’ — 환경 세팅과 같은 둥근 카드 + 같은 석션 제목.
     v20261228-67: 사용자 문구 수정('일어나서하고싶은일(인증사진찍기)') — 제목을 '(인증사진 찍기)'로 바꿉니다. */
  function wakePurposeBlockHtml(d) {
    return '<div class="t3-card wake-purpose">' +
      '<h2 class="t3-title wake-purpose-title">일어나서 하고 싶은 일 (인증사진 찍기)</h2>' +
      '<input type="text" class="field" id="fWakePurpose" value="' + esc(d.wakePurpose || '') + '" maxlength="40" placeholder="조용히 커피 한 잔" autocomplete="off">' +
      '</div>';
  }
  /* v20261228-67: 3/4 신설 — '이름과 기상송을 정해요'.
     모임 닉네임(tinyme.nick.v1) + 기상송 6곡 · 알람 사용 토글 · 안내 띠 · 미리듣기.
     기상송·알람 토글은 같은 저장소(tinyme.alarm.v1)를 바로 쓰고(v20261228-72 설정 화면에서는 제거),
     닉네임은 다음/저장 때 ui.ob.wakeNick → saveOb에서 tinyme.nick.v1로 확정합니다. */
  function obStep3Html() {
    var o = ui.ob, d = o.draft;
    if (!d) return obStep1Html();
    var nickVal = (o.wakeNick != null) ? o.wakeNick : storedNick();
    return '<div class="ob ob-step3">' +
      '<h1 class="ob-h1-one">이름과 기상송을 정해요</h1>' +
      '<div class="t3-card ob-nick">' +
        '<h2 class="t3-title">닉네임</h2>' +
        '<input type="text" class="field" id="obNick" value="' + esc(nickVal) + '" maxlength="16" placeholder="예: 룩말♡" autocomplete="off" aria-label="닉네임">' +
      '</div>' +
      alarmSettingsSectionHtml() +
      '<div class="ob-actions"><button type="button" class="btn btn-primary btn-game" data-action="obNext">다음</button></div>' +
      '</div>';
  }
  /* v20261228-67: 4/4 — 기존 3/3 '환경과 보상을 정해요'(환경 세팅 · 일어나서 하고 싶은 일 · 저장하기). */
  function obStep4Html() {
    var o = ui.ob, d = o.draft;
    if (!d) return obStep1Html();
    return '<div class="ob ob-step3">' +
      '<h1 class="ob-h1-one">환경과 보상을 정해요</h1>' +
      envBlockHtml(d, '') +
      (d.type === 'wake' ? wakePurposeBlockHtml(d) : '') +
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
    if (!(o.editingId && o.draft && o.draft.type !== 'wake')) {
      var gm = obWakeGoalText(obWakeMinOf(o));
      o.goalText = gm;
      if (o.editingId && o.draft) o.draft.goal = gm;
      if (o.draft) ensureIdentity(o.draft);
      return !!o.draft;
    }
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
    var totalLevels = d.levels.length || 5;
    for (var i = 1; i <= totalLevels; i++) {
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
  /* v20261226-52: 온보딩 2/3에는 입력칸이 없으므로, 다음·저장 때 설계 추천값으로 빈 칸을 채워
     단계 사다리(기상 6단계)가 그대로 저장되게 합니다. */
  function fillDraftLevels(d) {
    if (!d || !Array.isArray(d.levels)) return;
    var cfg = D.TYPES[d.type] || D.TYPES.growth;
    var whens = d.type === 'wake' ? S.wakeWhens(d.goal || '', d.wakeStart || '') : (cfg.whens || []);
    var wheres = cfg.wheres || [];
    var hints = (ui.ob && ui.ob.hints) || [];
    var tpl = null;
    for (var i = 0; i < d.levels.length; i++) {
      var lv = d.levels[i];
      if (!lv) continue;
      var act = String(lv.action || '').replace(/\s+/g, ' ').trim();
      if (!act) {
        act = String((hints[i] && hints[i].action) || '').replace(/\s+/g, ' ').trim();
        if (!act) {
          if (!tpl) { try { tpl = S.designLevels(d.type, null, d.goal || '', d.wakeStart || '') || []; } catch (e) { tpl = []; } }
          act = String((tpl[i] && tpl[i].action) || (cfg.actions && cfg.actions[i]) || '').replace(/\s+/g, ' ').trim();
        }
      }
      lv.action = act.slice(0, 40);
      if (!String(lv.when || '').trim()) lv.when = String(whens[i] || '').trim().slice(0, 24);
      if (!String(lv.where || '').trim()) lv.where = String(wheres[i] || '').trim().slice(0, 24);
    }
    var lv1Act = String((d.levels[0] && d.levels[0].action) || '').trim();
    if (lv1Act) d.minSuccess = lv1Act;
  }
  function collectStep2(strict) {
    var o = ui.ob;
    if (!o || !o.draft) return true;
    /* v20261226-53: 온보딩·수정 2/3 모두 입력칸 없는 사다리 안내 화면입니다.
       빈 칸만 설계 추천값으로 채우고 — 수정에서는 이미 저장된 언제·어디서·행동 값이 있으므로
       그 값은 그대로 둡니다. (기존 저장값을 덮어쓰지 않음) */
    fillDraftLevels(o.draft);
    return true;
  }
  /* v20261228-67: 3/4 이름 입력값을 ob에 보관합니다(저장 때 tinyme.nick.v1로 확정). */
  function collectStep3() {
    var o = ui.ob;
    if (!o) return;
    var el = document.getElementById('obNick');
    if (el) o.wakeNick = String(el.value || '').replace(/\s+/g, ' ').trim().slice(0, 16);
  }
  /* v20261228-67: 기존 3/3(환경 세팅 · 일어나서 하고 싶은 일) 입력을 모읍니다 — 이제 4/4. */
  function collectStep4() {
    var o = ui.ob;
    if (!o || !o.draft) return;
    var g = val('fGoal');
    if (g) o.draft.goal = g;
    /* 최소 성공 기준은 1단계(LV.1) 행동으로 자동 설정합니다. (v20261218-31) */
    var lv1Act = String((o.draft.levels[0] && o.draft.levels[0].action) || '').trim();
    if (lv1Act) o.draft.minSuccess = lv1Act;
    if (o.draft.type === 'wake') {
      /* v20261227-55: 기상 3/3 — '세팅 예시' 4개 체크 상태 + '+ 추가' 직접 입력 목록을 모아
         선택된 항목만 저장 envs(환경 체크)로 넣습니다. */
      var exs = wakeEnvExamples(o.draft);
      var prevExTx = Array.isArray(o.draft.wakeEnvExText) ? o.draft.wakeEnvExText : [];
      var prevDel = Array.isArray(o.draft.wakeEnvExDel) ? o.draft.wakeEnvExDel : [];
      var exOn = [], exTx = [], exDel = [];
      exs.forEach(function (t, i) {
        var isDel = prevDel[i] === true;
        exDel.push(isDel);
        var cb = document.getElementById('envExCb' + i);
        var elx = document.getElementById('fEnvEx' + i);
        var prev = !!(o.draft.wakeEnvEx && o.draft.wakeEnvEx[i] !== false);
        var txt = elx ? String(elx.value).replace(/\s+/g, ' ').trim().slice(0, 60)
          : (prevExTx[i] !== undefined ? String(prevExTx[i]) : t);
        if (!txt) txt = t;
        exOn.push(isDel ? false : (cb ? !!cb.checked : prev));
        exTx.push(txt);
      });
      o.draft.wakeEnvEx = exOn;
      o.draft.wakeEnvExText = exTx;
      o.draft.wakeEnvExDel = exDel;
      var prevCus = Array.isArray(o.draft.wakeEnvCustom) ? o.draft.wakeEnvCustom : [];
      var cusNext = prevCus.map(function (c, i) {
        var el = document.getElementById('fEnv' + (i + 1));
        var cb = document.getElementById('envCb' + i);
        return {
          text: el ? String(el.value).replace(/\s+/g, ' ').trim().slice(0, 60) : String((c && c.text) || ''),
          on: cb ? !!cb.checked : !((c && c.on) === false),
          placeholder: String((c && c.placeholder) || '')
        };
      });
      o.draft.wakeEnvCustom = cusNext;
      o.envRows = Math.max(1, cusNext.length);
      var wEnvs = [], wCks = [];
      exs.forEach(function (t, i) { if (!exDel[i] && exOn[i] !== false) { wEnvs.push(exTx[i] || t); wCks.push(true); } });
      cusNext.forEach(function (c) { if (c.text && c.on !== false) { wEnvs.push(c.text); wCks.push(true); } });
      o.draft.envs = wEnvs;
      o.draft.envChecked = wCks;
      /* 일어나서 하고 싶은 일(즉시적 보상)만 남아 있습니다. 취침 시각·주말 설정은 설정에서 그대로 유지됩니다. */
      var pe = document.getElementById('fWakePurpose');
      if (pe) o.draft.wakePurpose = String(pe.value || '').replace(/\s+/g, ' ').trim().slice(0, 40);
    } else {
      var count = Math.max(1, o.envRows || 1);
      var envs = [], envChecked = [];
      for (var i = 0; i < count; i++) {
        var el = document.getElementById('fEnv' + (i + 1));
        var cb = document.getElementById('envCb' + i);
        var prevText = (o.draft.envs && o.draft.envs[i]) || '';
        envs.push(el ? String(el.value).replace(/\s+/g, ' ').trim().slice(0, 60) : prevText);
        envChecked.push(cb ? !!cb.checked : ((o.draft.envChecked && o.draft.envChecked[i]) !== false));
      }
      o.draft.envs = envs;
      o.draft.envChecked = envChecked;
    }
  }
  function collectCurrentStep(strict) {
    var o = ui.ob;
    if (!o) return false;
    if (o.step === 1) return collectStep1();
    if (o.step === 2) return collectStep2(strict);
    if (o.step === 3) { collectStep3(); return true; }
    collectStep4();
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
      (o.step === 1 ? obStep1Html() : (o.step === 2 ? obStep2Html() : (o.step === 3 ? obStep3Html() : obStep4Html()))) +
      '</div>';
  }

  /* ---------------- settings ---------------- */
  function aiStatusText() {
    var st = AI ? AI.status() : { ok: null };
    if (st.ok === true) return '마지막 요청 성공 · 목표 설계와 코칭을 Gemini가 맡아요.';
    if (st.ok === false) return '지금은 연결이 안 돼 기기 안 규칙으로 설계·분석해요.';
    return '목표를 설계할 때 Gemini로 연결해요.';
  }
  function settingsWakeRowsHtml(h) {
    if (!h || h.type !== 'wake') return '';
    var bed = S.wakeBedOf(h);
    return '<div class="set-row"><span class="rk">목표 취침<small>기상 시각에서 7시간 역산</small></span>' +
      '<span class="rv"><input type="time" class="time-input" id="setWakeBed" value="' + esc(bed) + '" aria-label="목표 취침 시각"></span></div>' +
      '<label class="set-row row-toggle" for="setWakeWeekend"><span class="rk">주말에도 비슷하게 일어나기</span>' +
      '<span class="rv"><span class="switch"><input type="checkbox" id="setWakeWeekend"' + (h.wakeWeekend !== false ? ' checked' : '') + ' aria-label="주말에도 비슷하게 일어나기"><span class="track"></span><span class="knob"></span></span></span></label>';
  }
  /* v20261228-66 → 72 → 81: 기상송 — 닉네임과 함께 온보딩 3/4 '이름과 기상송을 정해요' 안에서만 보여 줍니다.
     (설정 화면에서는 v20261228-72에 닉네임 변경 · 기상송 섹션을 모두 뺐고, 저장소·미리듣기·알람 설정은 그대로예요.)
     v20261229-81: 7번째 '📖 오늘의 룩말영어' — 곡 파일 대신 누를 때마다 today.json에서 최신 MP3를 찾습니다.
     v20261229-83: 8번째 '📰 오늘의 아침뉴스' — 아침뉴스 today.json에서 최신 MP3 · 같은 행 아래 '아침뉴스 보기 ↗' 링크 버튼. */
  function alarmSettingsSectionHtml() {
    var cfg = alarmConfig();
    var rows = ALARM_SOUNDS.map(function (s) {
      var on = s.id === cfg.soundId;
      /* v20261229-82 → 83: '📖 오늘의 룩말영어' · '📰 오늘의 아침뉴스' 행 — 설명 아래에 각 앱 바로 가기 링크 버튼(새 탭 · 이벤트 전파 차단) */
      var looks = (s.id === 'lookmal_english');
      var news = (s.id === 'morning_news');
      var hasLink = looks || news;
      var link = looks
        ? '<a class="alarm-link" href="' + LOOKMAL_EN_BASE + '" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()">룩말영어 보기 ↗</a>'
        : (news
          ? '<a class="alarm-link" href="' + MORNING_NEWS_BASE + '" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()">아침뉴스 보기 ↗</a>'
          : '');
      return '<div class="alarm-row' + (on ? ' is-on' : '') + (hasLink ? ' has-link' : '') + '" data-sound="' + s.id + '">' +
        '<button type="button" class="alarm-pick" data-action="pickAlarmSound" data-sound="' + s.id + '" role="radio" aria-checked="' + (on ? 'true' : 'false') + '">' +
          '<span class="alarm-radio" aria-hidden="true">' + (on ? CHECK : '') + '</span>' +
          '<span class="alarm-meta"><b>' + esc(s.name) + '</b><small>' + esc(s.desc) + '</small></span>' +
        '</button>' +
        '<button type="button" class="alarm-play" data-action="toggleAlarmPreview" data-sound="' + s.id + '" aria-label="' + esc(s.name) + ' 미리듣기" aria-pressed="false">▶ 미리듣기</button>' +
        link +
      '</div>';
    }).join('');
    return '<div class="set-section"><div class="set-title">기상송</div><div class="set-card alarm-card">' +
      '<label class="set-row row-toggle" for="setAlarmEnabled"><span class="rk">알람 사용<small>기상 시각에 고른 기상송을 울려요</small></span>' +
      '<span class="rv"><span class="switch"><input type="checkbox" id="setAlarmEnabled"' + (cfg.enabled ? ' checked' : '') + ' aria-label="알람 사용"><span class="track"></span><span class="knob"></span></span></span></label>' +
      /* v20270101-87: 알람 사용 바로 아래 — 갤럭시 알람 스타일 요일 선택(일~토 원형 7개) + '공휴일에는 끄기' 스위치 */
      alarmDaysPickerHtml() +
      '<label class="set-row row-toggle" for="setSkipHolidays"><span class="rk">공휴일에는 끄기<small>법정공휴일·대체공휴일엔 알람을 쉬어요</small></span>' +
      '<span class="rv"><span class="switch"><input type="checkbox" id="setSkipHolidays"' + (S.skipHolidays() ? ' checked' : '') + ' aria-label="공휴일에는 끄기"><span class="track"></span><span class="knob"></span></span></span></label>' +
      /* v20261228-66: 알람 스위치 바로 아래 — 사진 인증 전까지 알람이 꺼지지 않는다는 안내 */
      '<p class="alarm-notice" role="note"><span class="alarm-notice-ic" aria-hidden="true">💡</span><span>사진을 찍어 인증하기 전까지 알람이 꺼지지 않아요.</span></p>' +
      '<div class="alarm-list" role="radiogroup" aria-label="기상송 선택">' + rows + '</div>' +
      '<div class="set-note">고른 기상송은 안드로이드 앱 알람(v1.9.0)에 적용돼요. 여기서는 미리듣기만 해요.</div>' +
      '</div></div>';
  }
  function settingsHtml() {
    var st = S.get();
    var perm = ('Notification' in window) ? Notification.permission : 'unsupported';
    var permText = perm === 'granted' ? '허용됨' : (perm === 'denied' ? '차단됨' : (perm === 'unsupported' ? '지원 안 함' : '아직 요청 안 함'));
    /* v20261227-56: 사용자 피드백('설정에서이거다빼기') — 설정 화면에서
       '습관' 섹션(습관 목록·목표 취침·주말 토글·기상 미션 미리보기·초기화)과
       '전날 밤 준비' 섹션(준비 체크리스트·알림 시간·알림 권한·지금 체크리스트 열기)을 통째로 뺐습니다.
       v20261228-72: '모임' 섹션의 '닉네임 변경'과 '기상송' 섹션(알람 사용 토글·안내 띠·6곡 리스트)도
       설정에서 모두 뺐습니다(둘 다 온보딩 3/4 '이름과 기상송을 정해요'에 있어요).
       남기는 것은 데이터 · 지원 현황 · 정보(방문자 통계) 섹션뿐입니다. (메인 오른쪽 위 '수정'은 그대로) */
    return '<div class="page-overlay" role="dialog" aria-label="설정">' +
      '<div class="ov-head"><h1>' + S.t('settings') + '</h1><button type="button" class="ov-close" data-action="closeSettings" aria-label="닫기">✕</button></div>' +
      '<div class="ov-brand">' + D.APP.name + ' · ' + D.APP.slogan + '</div>' +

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
      /* v20261227-63: 설정 맨 아래 '방문자 통계' 행 — 누르면 4자리 비밀번호(지선님만) → 통계 시트 */
      '<button type="button" class="set-row set-row-btn" data-action="openVisitorStats" aria-label="방문자 통계">' +
      '<span class="rk">방문자 통계</span><span class="rv"><span class="set-arrow" aria-hidden="true">›</span></span></button>' +
      '</div></div>' +
      '<input type="file" id="importFile" accept="application/json,.json" hidden>' +
      '<p class="empty center" style="margin-top:22px">' + D.APP.name + ' · ' + D.APP.slogan + '</p>' +
      '</div>';
  }

  /* ---------------- sheets ---------------- */
  function openSheet(inner, opts) {
    if (alarmPreview.audio) stopAlarmPreview();
    if (ui.closeTimer) { clearTimeout(ui.closeTimer); ui.closeTimer = null; }
    sheetRoot.innerHTML = '<div class="sheet-wrap"><div class="sheet" role="dialog" aria-modal="true">' + inner + '</div></div>';
    var sheet = sheetRoot.querySelector('.sheet');
    /* v20261228-64: 시트 바깥 배경 탭으로 닫기 — sheetRoot 가 pointer-events:auto 라서 배경(scrim) 클릭이
       sheet-wrap 에 막혀 있었습니다. .sheet 바깥(배경)을 누르면 closeSheet() → stopWakeCamera() 로 카메라를 끕니다. */
    var sheetWrap = sheetRoot.querySelector('.sheet-wrap');
    if (sheetWrap) {
      sheetWrap.addEventListener('click', function (ev) {
        if (ev.target === sheetWrap) closeSheet();
      });
    }
    /* v20261227-60: 이미 열린 확대 시트를 내용만 바꿔 다시 그릴 때는 아래에서 다시 올라오는 애니메이션 없이 바로 보여 줍니다. */
    var instant = !!(opts && opts.instant);
    /* v20261227-58: 라이브 카메라 영상이 다시 그려져도 끊기지 않게 스트림을 바로 연결합니다. */
    var camVideo = sheetRoot.querySelector('#wakeCamVideo');
    if (camVideo && wakeCamStream) {
      try {
        camVideo.srcObject = wakeCamStream;
        var camPlay = camVideo.play();
        if (camPlay && camPlay.catch) camPlay.catch(function () {});
      } catch (e) {}
    }
    scrim.hidden = false;
    sheetRoot.style.pointerEvents = 'auto';
    document.body.style.overflow = 'hidden';
    if (instant) {
      if (sheet) sheet.classList.add('is-on');
      scrim.classList.add('is-on');
      return;
    }
    requestAnimationFrame(function () {
      if (sheet) sheet.classList.add('is-on');
      scrim.classList.add('is-on');
    });
  }
  function closeSheet() {
    var sheet = sheetRoot.querySelector('.sheet');
    if (!sheet) return;
    stopWakeCamera();
    if (ui.wakeMission) ui.wakeMission.camera = 'idle';
    if (ui.team) ui.team.openId = null;
    sheet.classList.remove('is-on');
    scrim.classList.remove('is-on');
    ui.closeTimer = setTimeout(function () {
      sheetRoot.innerHTML = '';
      scrim.hidden = true;
      sheetRoot.style.pointerEvents = 'none';
      document.body.style.overflow = '';
      ui.wakeMission = null;
      ui.closeTimer = null;
    }, 260);
  }
  function recordSheetHtml() {
    var h = S.active() || {};
    var levels = Array.isArray(h.levels) ? h.levels : [];
    var lv = levels[(parseInt(h.currentLevel, 10) || 1) - 1] || {};
    /* v20261219-39: '오늘은 어땠어요?' 선택지 아래에는 행동 문구만 보여 줍니다(예: '하루 1,000원 저축하기').
       단계 크기 라벨(lv.label, 예: '1,000원')은 행동이 비어 있을 때만 대신 씁니다. */
    /* v20261227-55: '완료했어요!' 아래 설명도 기상은 간결하게 '6:50 기상'(현재 단계 시각). */
    var descText = wakeActionText(h) || String(lv.action == null ? '' : lv.action).trim() || String(lv.label == null ? '' : lv.label).trim();
    var desc = descText ? esc(descText) : '';
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">오늘의 기록</p><h3>오늘은 어땠어요?</h3>' +
      '<p class="sheet-desc">그대로 남기면 내일 난이도를 맞춰 드려요.</p>' +
      '<div class="choice-list">' +
      '<button type="button" class="choice" data-action="pickDone"><span>' + S.t('done') + (desc ? '<span class="desc">' + desc + '</span>' : '') + '</span><span class="arrow">›</span></button>' +
      '<button type="button" class="choice" data-action="pickPartial"><span>' + S.t('partial') + '<span class="desc">최소 기준만</span></span><span class="arrow">›</span></button>' +
      '<button type="button" class="choice" data-action="pickMissed"><span>' + S.t('missed') + '<span class="desc">이유 남기기</span></span><span class="arrow">›</span></button>' +
      '</div>';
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
    var curLevel = parseInt(h.currentLevel, 10) || 1;
    /* v20261227-55: 체크 카드 문구를 간결하게 — 기상은 현재 단계의 기상 시각 기준 '6:50 기상'(1단계 6:50 ~ 6단계 6:00),
       기상 외 습관은 저장된 최소 성공 기준(1단계 행동)을 그대로 씁니다.
       '실제 실행 시간' 입력 줄은 삭제(내부 기본값은 현재 단계 minutes로 유지). */
    var minTxt = String(h.minSuccess == null ? '' : h.minSuccess).trim();
    if (h.type === 'wake') {
      var wakeT = S.wakeLevelTime(h);
      if (wakeT) minTxt = wakeT + ' 기상';
    }
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">조금 했어요</p><h3>어디까지 했나요?</h3>' +
      '<p class="sheet-desc">최소 기준을 채우면 오늘은 성공이에요.</p>' +
      '<label class="min-check"><input type="checkbox" id="partialMet"><span class="box">' + CHECK + '</span>' +
      '<span class="txt"><b>최소 성공 기준 (' + curLevel + '단계)</b>' + esc(minTxt) + '</span></label>' +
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
  function solutionSheetHtml(label, solution, reasonKey) {
    var h = S.active();
    var canLower = h.currentLevel > 1;
    /* v20261227-55: 기상은 '한 단계 낮추기'가 곧 10분 늦추기(이전 시간대) — '목표 시간이 너무 빨랐어요.' 해결책 버튼을 연결합니다. */
    var isWake = h.type === 'wake';
    var lowerLabel = isWake
      ? (canLower ? '10분 늦추기 · ' + (h.currentLevel - 1) + '단계로' : '이미 가장 빠른 단계예요')
      : (canLower ? '습관 크기 한 단계 낮추기' : '이미 가장 작은 단계예요');
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">실패 원인 분석</p><h3>' + esc(label) + '</h3>' +
      /* v20261219-41: 실패 원인 분석 시트에서는 두 번 거르기 경고 박스를 보여 주지 않습니다. */
      '<div class="quote-box">“실패한 것이 아니라 나에게 맞는 방법을 찾고 있어요.”</div>' +
      '<div class="solution"><span class="k">이렇게 해보세요</span><p>' + esc(solution) + '</p></div>' +
      '<div class="fix-btns">' +
      '<button type="button" class="btn btn-ghost" data-action="fixLevel"' + (canLower ? '' : ' disabled') + '>' + lowerLabel + '</button>' +
      '<button type="button" class="btn btn-ghost" data-action="fixSignal">언제·어디서 바꾸기</button>' +
      '<button type="button" class="btn btn-ghost" data-action="fixMin">최소 성공 기준 (1단계) 바꾸기</button>' +
      '</div>' +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="closeSheet">알겠어요</button></div>';
  }
  function habitSheetHtml(h) {
    var m = S.metrics(h);
    var st = S.stage(h);
    var lv = h.levels[h.currentLevel - 1];
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">' + (D.TYPES[h.type] || D.TYPES.growth).tree + '</p><h3>' + esc(h.title) + '</h3>' +
      '<p class="sheet-desc">' + esc(h.identity) + '</p>' +
      '<div class="record-table">' +
      '<div class="record-row"><span class="rk">나무 단계</span><span class="rv">' + st.name + '</span></div>' +
      '<div class="record-row"><span class="rk">누적 실천</span><span class="rv">' + m.successDays + '일 · ' + fmtMinutes(m.totalMinutes) + '</span></div>' +
      '<div class="record-row"><span class="rk">이번 주 실행률</span><span class="rv">' + m.weekRate + '%</span></div>' +
      '<div class="record-row"><span class="rk">현재 단계</span><span class="rv">' + h.currentLevel + '단계 · ' + esc(wakeActionText(h) || lv.label) + '</span></div>' +
      '<div class="record-row"><span class="rk">최소 달성</span><span class="rv">' + m.minDays + '일</span></div>' +
      '</div>' +
      '<div class="sheet-foot">' +
      '<button type="button" class="btn btn-primary" data-action="openHabitRecords" data-id="' + h.id + '">성장 기록 보기</button>' +
      '<button type="button" class="btn btn-ghost" data-action="editHabit" data-id="' + h.id + '">습관 수정</button>' +
      '</div>';
  }
  function todayRecordSheetHtml() {
    var h = S.active();
    var log = S.logOf(h.id, todayKey());
    if (!log) return recordSheetHtml();
    /* v20261226-54: 오늘 기록 시트는 '상태 · 단계'만 깔끔하게 — '실행 시간' 줄과 '🎁 보상' 줄은 삭제.
       (미실천일 때 남긴 '이유'는 그대로 보여 줍니다.) */
    return '<div class="sheet-grip"></div><button type="button" class="icon-btn sheet-close" data-action="closeSheet" aria-label="닫기">✕</button>' +
      '<p class="sheet-kicker">오늘 기록</p><h3>' + dateLabel(S.today()) + '</h3>' +
      '<div class="record-table">' +
      '<div class="record-row"><span class="rk">상태</span><span class="rv">' + (log.status === 'done' ? '완료' : log.status === 'partial' ? (log.met ? '최소 습관 달성' : '조금 함') : log.status === 'rest' ? '휴식' : log.status === 'offtime' ? '늦었지만 함께한 아침' : '미실천') + '</span></div>' +
      '<div class="record-row"><span class="rk">단계</span><span class="rv">' + (log.level || h.currentLevel) + '단계</span></div>' +
      (log.status === 'offtime' ? '<div class="record-row"><span class="rk">안내</span><span class="rv">시간 외라 도장 없이 아침카페에 올렸어요</span></div>' : '') +
      (log.status === 'missed' && log.reason ? '<div class="record-row"><span class="rk">이유</span><span class="rv">' + esc(log.reason) + '</span></div>' : '') +
      '</div>' +
      (log.status === 'offtime' && log.photo ? '<div class="wake-prev wake-rec-photo"><img src="' + esc(log.photo) + '" alt="늦었지만 함께한 아침 사진"></div>' : '') +
      '<div class="sheet-foot"><button type="button" class="btn btn-primary" data-action="openRecord">다시 기록하기</button></div>';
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
      '<p class="sheet-desc">' + h.currentLevel + '단계를 해냈어요. 다음 단계는 이렇게 이어가요' + (h.type === 'wake' ? (wakeActionText(h, to) ? ' · 추천 시각 ' + esc(wakeActionText(h, to)) : '') : (tgt.label ? ' · 추천 크기 ' + esc(tgt.label) : '')) + '</p>' +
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
  function wakePurposeOf(h) {
    return (h && h.type === 'wake') ? String(h.wakePurpose || '').trim() : '';
  }
  function giftFallbackLine(h) {
    /* v20261227-55: 기상 축하 상자는 '오늘의 2분, 해냈어요!' 대신 '오늘의 기상, 해냈어요!'. */
    if (h && h.type === 'wake') return '오늘의 기상, 해냈어요!';
    var lv = (h && h.levels && h.levels[Math.min(h.levels.length || 5, Math.max(1, parseInt(h.currentLevel, 10) || 1)) - 1]) || {};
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
            '<p class="gift-sub">' + (wakePurposeOf(h) ? '🌅 ' + esc(wakePurposeOf(h)) : (hasReward ? '스스로에게 주는 선물이에요.' : '작은 행동이 나를 키우고 있어요.')) + '</p>' +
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

  /* ---------------- 기상 인증 보상 사진 처리 (v20261227-57) --------------
     카메라/앨범에서 받은 사진 파일을 Canvas로 720px JPEG(0.72)로 줄이고 촬영 시각을 각인합니다.
     현재 단계 목표 시각 ±10분(v59, 총 20분) 안에 찍었고 연습 모드가 아니면 official=true(정식 기상 인증). */
  /* v20261228-66: 사진 촬영이 끝나는 순간(찰칵·파일 저장) Android 알람 앱에 알람을 멈추라고 알립니다.
     window.HabitTreeNative.stopAlarm() 은 알람 앱 v1.7.0이 서비스하는 브리지입니다(일반 브라우저에서는 아무 일도 없음). */
  function notifyWakeAlarmStop() {
    var called = false;
    try {
      var N = window.HabitTreeNative;
      if (N && typeof N.stopAlarm === 'function') { N.stopAlarm(); called = true; }
    } catch (e) {}
    try { window.TM_ALARM_RINGING = false; } catch (e2) {}
    return called;
  }
  function handleWakeCaptureFile(file) {
    var wm = ui.wakeMission;
    var h = S.active();
    if (!wm || !h || !file) return;
    if (!/^image\//.test(file.type || '')) { toast('사진 파일만 고를 수 있어요.'); return; }
    wm.busy = true; wm.photo = null; wm.official = false;
    openSheet(wakeMissionHtml());
    var fr = new FileReader();
    fr.onload = function () {
      var src = String(fr.result || '');
      var takenAt = new Date();
      var ws = wakeWindowState(h, takenAt);
      /* v20261228-66: 성공 판정만 목표 시각 ±10분 안이면 official — 시간 밖이면 '시간 외 기상 기록' */
      var official = ws.inWindow;
      /* v20261228-65 → v66: 좌하단 각인은 날짜·시간만 — '연습' 배지 없이 같은 스탬프를 찍습니다. */
      var meta = {
        stamp: wakeStampLabel(takenAt),
        badge: ''
      };
      stampWakePhoto(src, meta, function (res) {
        if (!ui.wakeMission) return;
        ui.wakeMission.busy = false;
        if (!res || !res.dataUrl) {
          toast('사진을 불러오지 못했어요. 다시 시도해 주세요.');
          openSheet(wakeMissionHtml());
          return;
        }
        ui.wakeMission.photo = res.dataUrl;
        ui.wakeMission.bytes = res.bytes || 0;
        ui.wakeMission.takenAt = takenAt.toISOString();
        ui.wakeMission.takenLabel = wakeStampLabel(takenAt);
        ui.wakeMission.official = official;
        /* 찰칵 촬영이 완료된 순간 알람 정지(세션당 1회) */
        if (!ui.wakeMission.alarmStopped) { ui.wakeMission.alarmStopped = true; notifyWakeAlarmStop(); }
        openSheet(wakeMissionHtml());
      });
    };
    fr.onerror = function () {
      if (!ui.wakeMission) return;
      ui.wakeMission.busy = false;
      toast('사진을 불러오지 못했어요. 다시 시도해 주세요.');
      openSheet(wakeMissionHtml());
    };
    fr.readAsDataURL(file);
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
    /* v20261227-63: 비공개 방문자 통계 — 설정 맨 아래 행 → 비밀번호 시트 → 통계 시트 */
    openVisitorStats: function () { openStatsPassSheet(); },
    submitStatsPass: function () {
      var el = document.getElementById('statsPassInput');
      var code = String(el ? el.value : '').trim();
      checkStatsPass(code).then(function (ok) {
        if (!ok) {
          var err = document.getElementById('statsPassError');
          if (err) err.hidden = false;
          var el2 = document.getElementById('statsPassInput');
          if (el2) { el2.value = ''; try { el2.focus(); } catch (e) {} }
          return;
        }
        ssSet(STATS_AUTH_KEY, '1');
        openStatsSheet();
      });
    },
    refreshVisitorStats: function () { loadVisitorStats(); },
    saveNick: function () {
      var el = document.getElementById('nickInput');
      var v = String(el ? el.value : '').replace(/\s+/g, ' ').trim().slice(0, 16);
      if (!v) { toast('닉네임을 적어 주세요.'); if (el) el.focus(); return; }
      applyNickname(v);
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
    /* v20261228-66: 폴라로이드 탭 = 원터치 좋아요(♥) 토글 — 댓글창·확대 시트를 열지 않습니다.
       로컬(wakeTeamsLocal.likes)에 즉시 반영하고, 서버 행(숫자 id)이면 habit_group_cheers.cheers 를 PATCH(실패해도 UI 유지). */
    likeTeamPost: function (el) {
      var id = el && el.dataset ? el.dataset.id : '';
      if (!id) return;
      var item = teamTodayItems().filter(function (x) { return String(x.id) === String(id); })[0];
      if (!item) { toast('아직 비어 있는 자리예요'); return; }
      var store = wakeTeamsLocal();
      if (!store.likes) store.likes = {};
      var on = !store.likes[id];
      if (on) store.likes[id] = true; else delete store.likes[id];
      var nextCheers = Math.max(0, (parseInt(item.cheers, 10) || 0) + (on ? 1 : -1));
      store.checkins.forEach(function (x) { if (x && String(x.id) === String(id)) x.cheers = nextCheers; });
      (ui.team.server || []).forEach(function (x) { if (x && String(x.id) === String(id)) { x.cheers = nextCheers; x.likes_count = nextCheers; } });
      wakeTeamsSave(store);
      ui.team.justLiked = on ? String(id) : null;
      render();
      if (on) {
        setTimeout(function () { if (ui.team.justLiked === String(id)) ui.team.justLiked = null; }, 900);
      }
      if (/^\d+$/.test(String(id))) {
        /* v20261230-85: 서버 좋아요 수를 원자적으로 증감(RPC) — 다른 기기에서도 같은 ♥ N 이 보입니다 */
        var likeId = String(id);
        bumpMorningLike(likeId, on ? 1 : -1).then(function (n) {
          if (n == null || typeof n !== 'number') return;
          var st2 = wakeTeamsLocal();
          st2.checkins.forEach(function (x) { if (x && String(x.id) === likeId) x.cheers = n; });
          (ui.team.server || []).forEach(function (x) { if (x && String(x.id) === likeId) { x.cheers = n; x.likes_count = n; } });
          wakeTeamsSave(st2);
          if (ui.view === 'group') render();
        });
      }
    },
    /* v20261228-66: 아침 전광판 · 한 줄 입력 시트 → 올리기 */
    openBoardSay: function () { ui.boardDraft = ''; openSheet(boardSaySheetHtml()); },
    saveBoardSay: function () {
      var el = document.getElementById('boardInput');
      var msg = groupNormText(el ? el.value : ui.boardDraft, 30).replace(/\s*\n+\s*/g, ' ').trim();
      if (msg.length < 2) { toast('한마디를 적어 주세요.'); if (el) el.focus(); return; }
      boardSave(msg);
      ui.boardDraft = '';
      closeSheet();
      render();
      toast('전광판에 올렸어요.');
    },
    /* v20261227-59: 원터치 아침 인사 리액션 3종 토글 — ☕ 굿모닝 · 👏 대단해요 · 🌿 파이팅.
       로컬 즉시 반영(이 기기) + '👏 대단해요'는 서버 row(숫자 id)의 cheers 정수에 동기화(PATCH).
       기존 habit_group_cheers 에는 종류별 컬럼이 없어 굿모닝·파이팅은 이 기기에만 세고,
       실패해도 오류를 띄우지 않습니다. */
    reactTeam: function (el) {
      var id = el && el.dataset ? el.dataset.id : '';
      var kind = el && el.dataset ? el.dataset.kind : '';
      if (!id || !kind) return;
      var item = teamTodayItems().filter(function (x) { return String(x.id) === String(id); })[0];
      if (!item) return;
      var store = wakeTeamsLocal();
      if (!store.reacts) store.reacts = {};
      var r = store.reacts[id] || {};
      var on = !r[kind];
      if (on) r[kind] = 1; else delete r[kind];
      store.reacts[id] = r;
      var nextCheers = parseInt(item.cheers, 10) || 0;
      if (kind === 'wow') {
        nextCheers = Math.max(0, nextCheers + (on ? 1 : -1));
        store.checkins.forEach(function (x) { if (x && String(x.id) === String(id)) x.cheers = nextCheers; });
        (ui.team.server || []).forEach(function (x) { if (x && String(x.id) === String(id)) x.cheers = nextCheers; });
        if (on) store.likes[id] = true; else delete store.likes[id];
      }
      wakeTeamsSave(store);
      render();
      if (kind === 'wow' && /^\d+$/.test(String(id))) {
        bumpMorningLike(String(id), on ? 1 : -1);
      }
    },
    /* v20261227-59: 카드마다 짧은 한마디 — 기존 habit_group_comments(post_id)를 그대로 씁니다.
       서버 row(숫자 id)는 POST, 로컬 id·오프라인은 이 기기에만 저장. */
    submitTeamSay: function (el) {
      var id = el && el.dataset ? el.dataset.id : '';
      if (!id) return;
      var item = teamTodayItems().filter(function (x) { return String(x.id) === String(id); })[0];
      if (!item) return;
      var input = document.getElementById('teamSay-' + id);
      var msg = groupNormText(input ? input.value : ((ui.team.says && ui.team.says[id]) || ''), 60).replace(/\s*\n+\s*/g, ' ');
      if (!msg) { toast('한마디를 적어 주세요.'); if (input) input.focus(); return; }
      var nick = anonNick();
      var isServerPost = /^\d+$/.test(String(id));
      var clearSay = function () { if (ui.team.says) ui.team.says[id] = ''; };
      var finishLocal = function (text) {
        var all = localCommentsAll();
        all.push({ id: 'lc' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), post_id: String(id), nickname: nick, message: msg, created_at: new Date().toISOString() });
        localCommentsSave(all);
        clearSay();
        render();
        toast(text);
      };
      if (!isServerPost) { finishLocal('한마디를 남겼어요.'); return; }
      clearSay();
      fetch(GROUP_COMMENTS_URL, {
        method: 'POST',
        headers: { apikey: GROUP_KEY, Authorization: 'Bearer ' + GROUP_KEY, 'Content-Type': 'application/json', Prefer: 'return=representation' },
        body: JSON.stringify({ post_id: parseInt(id, 10), nickname: nick, message: msg })
      }).then(function (r) {
        if (!r.ok) throw new Error('http ' + r.status);
        return r.json();
      }).then(function (rows) {
        var rec = (Array.isArray(rows) && rows[0]) ? rows[0] : null;
        var all = localCommentsAll();
        all.push(rec && rec.id != null
          ? { id: rec.id, post_id: String(id), nickname: rec.nickname || nick, message: rec.message || msg, created_at: rec.created_at || new Date().toISOString() }
          : { id: 'lc' + Date.now().toString(36), post_id: String(id), nickname: nick, message: msg, created_at: new Date().toISOString() });
        localCommentsSave(all);
        render();
        toast('한마디를 남겼어요.');
      }).catch(function () {
        finishLocal('지금은 서버에 연결되지 않아 이 기기에만 남겼어요.');
      });
    },
    /* v20261227-60: 빈 커피잔 자리 탭 → 조용히 안내 */
    emptySeat: function () {
      toast('아직 비어 있는 자리예요');
    },
    /* v20261227-60: 폴라로이드 탭 → 확대 시트(큰 사진 · 보상 · 인사 3종 · 한마디) */
    openTeamCard: function (el) {
      var id = el && el.dataset ? el.dataset.id : '';
      if (!id) return;
      var item = teamTodayItems().filter(function (x) { return String(x.id) === String(id); })[0];
      if (!item) { toast('아직 비어 있는 자리예요'); return; }
      ui.team.openId = String(id);
      openSheet(teamCardModalHtml(item));
    },
    openWakeMission: function () {
      if (!S.active()) return;
      /* v20261228-66: 상시 카메라 기상 인증 — 시간대와 무관하게 항상 실제 촬영·인증 시트를 엽니다 */
      ui.wakeMission = { photo: null, takenAt: null, takenLabel: '', official: false, busy: false, camera: 'idle', alarmStopped: false };
      openSheet(wakeMissionHtml());
    },
    /* v20261228-66: 연습 모드 삭제 — 옛 '연습/미리보기' 진입도 같은 실제 기상 인증 시트로 엽니다. */
    previewWakeMission: function () {
      ui.settings = false;
      if (ui.view !== 'today') { ui.view = 'today'; }
      render();
      if (S.active()) actions.openWakeMission();
    },
    practiceWakeMission: function () {
      if (!ui.wakeMission) return;
      stopWakeCamera();
      ui.wakeMission.photo = null; ui.wakeMission.takenAt = null; ui.wakeMission.takenLabel = '';
      ui.wakeMission.official = false; ui.wakeMission.busy = false; ui.wakeMission.camera = 'idle';
      ui.wakeMission.alarmStopped = false;
      openSheet(wakeMissionHtml());
    },
    /* v20261228-66: 설정 → 기상송 선택 · 미리듣기 · 알람 사용 토글 */
    /* v20270101-87: 3/4 → 요일 원형 버튼 — 선택/해제하면 state.alarmDays 저장 + 요약 문구 갱신 + Android 알람 앱 동기화 */
    toggleAlarmDay: function (el) {
      var n = parseInt(el && el.getAttribute ? el.getAttribute('data-day') : '', 10);
      if (!(n >= 0 && n <= 6)) return;
      var days = S.alarmDays();
      var i = days.indexOf(n);
      if (i >= 0) days.splice(i, 1); else days.push(n);
      S.setAlarmDays(days);
      saveAlarmConfig(alarmConfig());
      refreshAlarmDaysUI();
    },
    pickAlarmSound: function (el) {
      var id = el && el.getAttribute ? el.getAttribute('data-sound') : '';
      var snd = alarmSoundOf(id);
      if (!snd) return;
      var cfg = alarmConfig();
      cfg.soundId = snd.id;
      saveAlarmConfig(cfg);
      applyAlarmSelectionUI();
      toast(snd.name + ' 기상송을 골랐어요.');
    },
    toggleAlarmPreview: function (el) {
      var id = el && el.getAttribute ? el.getAttribute('data-sound') : '';
      toggleAlarmPreview(id);
    },
    /* v20261227-58: 메인 '📷 보상 사진 찍기' — getUserMedia 라이브 카메라를 먼저 시도하고,
       지원하지 않거나 거부·실패하면 파일 선택 버튼(fallback)으로 넘깁니다. */
    wakeCameraOpen: function () {
      var wm = ui.wakeMission;
      if (!wm) return;
      if (!wakeCameraSupported()) {
        wm.camera = 'fallback';
        openSheet(wakeMissionHtml());
        return;
      }
      wm.camera = 'opening';
      openSheet(wakeMissionHtml());
      var req;
      try {
        req = navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false });
      } catch (err) {
        wm.camera = 'fallback';
        openSheet(wakeMissionHtml());
        return;
      }
      req.then(function (stream) {
        if (!ui.wakeMission) { try { stream.getTracks().forEach(function (tr) { tr.stop(); }); } catch (e) {} return; }
        if (wakeCamStream && wakeCamStream !== stream) { try { wakeCamStream.getTracks().forEach(function (tr) { tr.stop(); }); } catch (e2) {} }
        wakeCamStream = stream;
        ui.wakeMission.camera = 'live';
        openSheet(wakeMissionHtml());
      }).catch(function () {
        if (!ui.wakeMission) return;
        ui.wakeMission.camera = 'fallback';
        openSheet(wakeMissionHtml());
      });
    },
    wakeCamSnap: function () {
      var wm = ui.wakeMission;
      var v = document.getElementById('wakeCamVideo');
      if (!wm || !v) return;
      var vw = v.videoWidth || 0, vh = v.videoHeight || 0;
      if (!vw || !vh) { toast('카메라 화면이 아직 준비 중이에요. 잠깐 뒤 다시 눌러 주세요.'); return; }
      var maxSide = 1600;
      var sc = Math.min(1, maxSide / Math.max(vw, vh));
      var c = document.createElement('canvas');
      c.width = Math.round(vw * sc); c.height = Math.round(vh * sc);
      var cx = c.getContext('2d');
      cx.drawImage(v, 0, 0, c.width, c.height);
      stopWakeCamera();
      wm.camera = 'idle';
      var dataUrl = '';
      try { dataUrl = c.toDataURL('image/jpeg', 0.92); } catch (e) { dataUrl = ''; }
      if (!dataUrl) { toast('촬영에 실패했어요. 다시 시도해 주세요.'); openSheet(wakeMissionHtml()); return; }
      var bin = atob(dataUrl.split(',')[1] || '');
      var arr = new Uint8Array(bin.length);
      for (var bi = 0; bi < bin.length; bi++) arr[bi] = bin.charCodeAt(bi);
      var blob = new Blob([arr], { type: 'image/jpeg' });
      var file;
      try { file = new File([blob], 'wake-capture.jpg', { type: 'image/jpeg' }); } catch (e3) { file = blob; }
      handleWakeCaptureFile(file);
    },
    wakeMissionDone: function () {
      var h = S.active();
      var wm = ui.wakeMission;
      if (!h || !wm || !wm.photo) return;
      var lv = h.levels[h.currentLevel - 1] || {};
      var reward = wakeRewardOf(h);
      var takenAt = wm.takenAt ? new Date(wm.takenAt) : new Date();
      var hhmm = pad2n(takenAt.getHours()) + ':' + pad2n(takenAt.getMinutes());
      var photo = wm.photo;
      var takenIso = wm.takenAt || takenAt.toISOString();
      var todayK = todayKey();
      var stageMeta = wakeStageStampMeta(h);
      if (!wm.alarmStopped) { wm.alarmStopped = true; notifyWakeAlarmStop(); }
      /* 이미 오늘 성공 인증을 마쳤으면 뒤에 찍은 시간 외 사진으로 성공 기록을 덮지 않습니다. */
      if (S.isSuccess(S.logOf(h.id, todayK))) {
        closeSheet();
        toast('오늘은 이미 기상 인증을 마쳤어요.');
        render();
        return;
      }
      if (!wm.official) {
        /* v20261228-66 → 67: 목표 시각(±10분) 밖 — 시간 외 기상 기록.
           도장·연속일·선물상자는 없지만 사진은 모임 테이블에 올라갑니다(offtime=1). */
        closeSheet();
        S.setLog(h.id, todayK, Object.assign({ status: 'offtime', met: false, minutes: 0, level: h.currentLevel, mission: 'reward_photo', reward: reward, photoAt: takenIso, photo: photo }, stageMeta));
        addWakeTeamCheckin(h, 'photo', { reward: reward, photo: photo, takenAt: takenIso, hhmm: hhmm, stamped: true, offtime: true });
        /* v20261228-71: 시간 외 토스트도 카메라/미리보기 안내와 같은 짧은 한 줄로 통일 */
        toast('시간 외라 도장 없이 아침카페에 올렸어요.');
        /* v20261228-77 → 84: 저장이 끝나면 바로 아침카페(아침 테이블) 탭으로 이동 */
        goCafeAfterWakeSave();
        return;
      }
      var before = S.xpOf(h);
      closeSheet();
      /* v20261228-78: 그날 찍힌 도장의 시간대 색을 고정하기 위해 단계 스냅샷을 기록에 함께 남깁니다. */
      S.setLog(h.id, todayK, Object.assign({ status: 'done', met: true, minutes: lv.minutes, level: h.currentLevel, mission: 'reward_photo', reward: reward, photoAt: takenIso, photo: '' }, stageMeta));
      addWakeTeamCheckin(h, 'photo', { reward: reward, photo: photo, takenAt: takenIso, hhmm: hhmm, stamped: true });
      playClearFx(h, before, { giftFollow: true, toast: '오늘 성공! 🌅' });
      /* v20261228-77 → 84: 저장이 끝나면 바로 아침카페(아침 테이블) 탭으로 이동 — 성공 선물상자는 그 위에 620ms 뒤에 떠요 */
      goCafeAfterWakeSave();
      setTimeout(function () { showGift(S.active()); }, 620);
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
    closeSettings: function () { stopAlarmPreview(); ui.settings = false; render(); },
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
    /* v20261227-56: '환경 체크' 알약·하단 시트 제거 — 오늘 카드에 바로 펼쳐진 체크리스트에서
       항목을 누르면 envDone(오늘 하루)을 갱신하고 화면을 다시 그립니다. */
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
      closeSheet();
      ui.settings = false;
      startEdit(el.dataset.id, 'fEnv1');
    },
    addEnvRow: function () {
      var o = ui.ob;
      if (!o || !o.draft) return;
      collectStep4();
      if (o.draft.type === 'wake') {
        if (!Array.isArray(o.draft.wakeEnvCustom)) o.draft.wakeEnvCustom = [];
        var hints = envHintsOf(o, o.draft);
        var ci = o.draft.wakeEnvCustom.length;
        o.draft.wakeEnvCustom.push({ text: '', on: true, placeholder: hints[ci] || ENV_PH });
        o.envRows = o.draft.wakeEnvCustom.length;
        render();
        setTimeout(function () {
          var el2 = document.getElementById('fEnv' + o.envRows);
          if (el2) { try { el2.scrollIntoView({ block: 'nearest' }); } catch (e) {} el2.focus(); }
        }, 30);
        return;
      }
      o.envRows = Math.max(1, o.envRows || 1) + 1;
      while ((o.draft.envs || []).length < o.envRows) o.draft.envs.push('');
      while ((o.draft.envChecked || []).length < o.envRows) o.draft.envChecked.push(true);
      render();
      setTimeout(function () {
        var el = document.getElementById('fEnv' + o.envRows);
        if (el) { try { el.scrollIntoView({ block: 'nearest' }); } catch (e) {} el.focus(); }
      }, 30);
    },
    removeEnvExRow: function (el) {
      var o = ui.ob;
      if (!o || !o.draft) return;
      collectStep4();
      var exs = wakeEnvExamples(o.draft);
      var idx = parseInt(el.dataset.idx, 10);
      if (!(idx >= 0 && idx < exs.length)) return;
      /* v20261227-63: 세팅 예시 줄을 ×로 삭제 — 다시 그리지 않고, 저장·재진입에도 남도록 표시해 둡니다. */
      var del = Array.isArray(o.draft.wakeEnvExDel) ? o.draft.wakeEnvExDel.slice() : exs.map(function () { return false; });
      del[idx] = true;
      o.draft.wakeEnvExDel = del;
      if (Array.isArray(o.draft.wakeEnvEx)) o.draft.wakeEnvEx[idx] = false;
      render();
    },
    removeEnvRow: function (el) {
      var o = ui.ob;
      if (!o || !o.draft) return;
      collectStep4();
      if (o.draft.type === 'wake') {
        var cus = Array.isArray(o.draft.wakeEnvCustom) ? o.draft.wakeEnvCustom : [];
        var wi = parseInt(el.dataset.idx, 10);
        if (!(wi >= 0 && wi < cus.length)) return;
        cus.splice(wi, 1);
        o.draft.wakeEnvCustom = cus;
        o.envRows = Math.max(1, cus.length);
        render();
        return;
      }
      var rows = Math.max(1, o.envRows || 1);
      if (rows <= 1) return;
      var idx = parseInt(el.dataset.idx, 10);
      if (!(idx >= 0 && idx < rows)) return;
      o.draft.envs.splice(idx, 1);
      o.draft.envChecked.splice(idx, 1);
      o.envRows = rows - 1;
      render();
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
    /* v20261227-56: 1/3 '지금 / 목표' 두 시각 — 바꿀 칸을 고르고, -10분/+10분으로 10분씩 조정합니다.
       지금이 목표보다 이르거나 같아지면 상대 시각을 10분씩 같이 옮기고, 차이는 10~100분(2~11단계)으로 유지합니다. */
    obPickWake: function (el) {
      var o = ui.ob;
      if (!o) return;
      o.wakeField = el.dataset.field === 'start' ? 'start' : 'goal';
      render();
    },
    obTimeStep: function (el) {
      var o = ui.ob;
      if (!o) return;
      var d = parseInt(el.dataset.delta, 10) || 0;
      var field = obWakeFieldOf(o);
      var start = obWakeStartMinOf(o), goal = obWakeMinOf(o);
      if (field === 'start') start += d; else goal += d;
      var pair = obWakePairNorm(start, goal, field);
      if (pair.start === obWakeStartMinOf(o) && pair.goal === obWakeMinOf(o)) return;
      o.wakeStartMin = pair.start;
      o.wakeMin = pair.goal;
      o.goalText = obWakeGoalText(pair.goal);
      render();
    },
    obDesign: function () { goStep2FromGoal(); },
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
      /* v20261226-53: 2/3는 단계 탭·입력칸 없는 사다리 안내 화면이므로 단계 이동 없이 바로 앞 단계로 갑니다. */
      collectCurrentStep(false);
      o.step -= 1;
      render();
      scrollObTop();
    },
    obNext: function () {
      var o = ui.ob;
      if (!o || o.busy) return;
      /* v20261226-53: 1/3 '다음'은 AI 호출 없이 바로 2/3로(goStep2FromGoal). */
      if (o.step === 1) { goStep2FromGoal(); return; }
      if (o.step === 2) {
        if (!collectStep2(true)) return;
        o.step = 3;
        render();
        scrollObTop();
        return;
      }
      /* v20261228-67: 3/4 이름·기상송 → 4/4 환경·보상(인증사진) */
      if (o.step === 3) {
        collectStep3();
        o.step = 4;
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
      var met = !!(metEl && metEl.checked);
      /* v20261227-55: '실제 실행 시간' 입력칸이 없어져 현재 단계의 minutes를 내부 기본값으로 저장합니다. */
      var curLv = (Array.isArray(h.levels) && h.levels[(parseInt(h.currentLevel, 10) || 1) - 1]) || {};
      var minutes = Math.max(1, parseInt(curLv.minutes, 10) || 2);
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
      if (!cfg) return;
      S.setLog(h.id, todayKey(), { status: 'missed', reason: cfg.label, reasonKey: cfg.key });
      render();
      openSheet(solutionSheetHtml(cfg.label, cfg.solution, cfg.key));
    },
    saveEtcReason: function () {
      var txt = val('etcReason');
      if (!txt) { toast('이유를 짧게 적어 주세요.'); return; }
      var h = S.active();
      S.setLog(h.id, todayKey(), { status: 'missed', reason: txt, reasonKey: 'etc' });
      render();
      openSheet(solutionSheetHtml(txt, D.REASON_SOLUTION_ETC, 'etc'));
    },
    recordRest: function () {
      var h = S.active();
      /* 휴식 기록에는 이전 미실천 이유를 남기지 않습니다(v20261218-28). */
      S.setLog(h.id, todayKey(), { status: 'rest' });
      closeSheet();
      render();
      toast('휴식으로 기록했어요. 내일 최소 기준만 채우면 돼요.');
    },
    /* v20270101-86: 공휴일 쉬기 토글 — 오늘 하루를 쉬는 날로 저장하거나 취소합니다. */
    toggleRestDay: function () {
      var h = S.active();
      if (!h) return;
      var k = todayKey();
      var cur = S.logOf(h.id, k);
      var wasRest = S.isRestDay(k) || !!(cur && cur.status === 'rest');
      S.setRestDay(k, !wasRest);
      closeSheet();
      render();
      toast(wasRest ? '오늘 쉬기를 취소했어요.' : '오늘은 쉬는 날로 했어요.');
    },
    fixLevel: function () {
      var h = S.active();
      if (h.currentLevel <= 1) return;
      S.applyLevel(h, h.currentLevel - 1, 'user');
      closeSheet();
      render();
      if (h.type === 'wake') {
        /* v20261227-55: 기상은 이전 단계 = 10분 늦은 시간대. 내일부터 다시 5일 연속 도전이에요. */
        ui.team.filter = S.wakeTeamKey(h);
        ui.team.loadedKey = null; ui.team.loaded = false;
        var wT = S.wakeLevelTime(h);
        toast(h.currentLevel + '단계 · ' + (wT ? wT + ' 알람' : '') + '으로 10분 늦췄어요. 내일 다시 5일 연속 도전해요!');
        return;
      }
      toast(h.currentLevel + '단계 (' + h.levels[h.currentLevel - 1].label + ')로 낮췄어요.');
    },
    fixSignal: function () { closeSheet(); startEdit(S.active().id, 'fWhen1'); },
    fixMin: function () { closeSheet(); startEdit(S.active().id, 'fAct1'); },
    acceptSuggestion: function () {
      var h = S.active();
      var sg = S.suggestion(h);
      if (!sg) return;
      if (sg.kind === 'maintain') {
        S.applyLevel(h, h.levels.length || 5, 'maintain');
        toast('유지 모드로 이어갈게요.');
      } else if (sg.kind === 'up') {
        var target = h.levels[sg.to - 1];
        /* v20261226-51: 기상은 다음 시간대가 이미 정해져 있어 바로 승급 — 별도 단계 설정 시트 없이 당깁니다. */
        if (h.type === 'wake') {
          S.applyLevel(h, sg.to, 'user');
          ui.team.filter = S.wakeTeamKey(h);
          ui.team.loadedKey = null; ui.team.loaded = false;
          var wT = S.wakeLevelTime(h, sg.to);
          toast(sg.to + '단계 · ' + (wT ? wT + ' 알람' : target.label) + '으로 당겼어요!');
          render();
          return;
        }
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
      var to = Math.min(h.levels.length || 5, Math.max(1, parseInt(el.dataset.level, 10) || 0));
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
      if (sg && sg.wake && sg.kind === 'up') toast('이번 시간대로 조금 더 유지할게요. 5일 뒤 다시 제안드려요.');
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
  /* v20261226-53: 1/3 '다음' — 기다림 없이 바로 2/3로 넘어갑니다.
     v20261227-56: 1/3 에서 고른 '지금' 시각(wakeStartMin)과 '목표' 시각(wakeMin)을
     10분 간격 단계 수만큼(2~11단계) 채워 2/3로 이동합니다.
     - 새 습관: 기기 안 기본 설계(S.design(goal, start))로 draft 를 만들고 빈 언제·어디서·행동만 추천값으로 채웁니다.
     - 수정: 지금·목표가 그대로면 저장된 언제·어디서·행동 값을 그대로 유지하고,
             바뀌면 새 시각 기준 기본값으로 다시 채웁니다(기록·테마·환경은 유지). */
  function goStep2FromGoal() {
    var o = ui.ob;
    if (!o || o.busy) return;
    /* v20261226-54: 기상 1/3 은 큰 시계에서 고른 시각(ui.ob.wakeMin / wakeStartMin)을 문자열로 만들어 씁니다.
       (기상 외 예전 습관 수정의 메모장 입력칸만 #obGoal 값을 읽습니다.) */
    var g, startText = '';
    if (o.editingId && o.draft && o.draft.type !== 'wake') {
      g = val('obGoal');
      if (g) {
        var taL = document.getElementById('obGoal');
        if (taL) taL.focus();
      }
    } else {
      g = obWakeGoalText(obWakeMinOf(o));
      startText = obWakeGoalText(obWakeStartMinOf(o));
    }
    if (!g) {
      toast('목표 기상 시각을 적어 주세요.');
      return;
    }
    o.goalText = g;
    if (o.editingId && o.draft) {
      var sameGoal = String(o.draft.goal || '').trim() === g;
      var sameStart = o.draft.type !== 'wake' || String(o.draft.wakeStart || '').trim() === startText;
      if (sameGoal && sameStart) {
        /* 수정: 지금·목표가 그대로면 저장된 1단계 값(언제·어디서·행동)을 건드리지 않고 2/3 안내로 넘어갑니다. */
        ensureIdentity(o.draft);
      } else {
        /* 수정: 시각이 바뀌면 새 시각 기준 기본값으로 다시 만듭니다. 기록·테마·환경은 그대로 둡니다. */
        var prev = o.draft;
        var redone = S.design(g, startText);
        redone.id = prev.id;
        redone.theme = prev.theme || redone.theme;
        redone.createdAt = prev.createdAt || redone.createdAt;
        redone.logs = prev.logs || {};
        redone.levelHistory = prev.levelHistory || [];
        redone.signalHistory = prev.signalHistory || redone.signalHistory;
        redone.maintain = !!prev.maintain;
        redone.wakePurpose = prev.wakePurpose || '';
        redone.wakeBedtime = '';
        redone.wakeWeekend = prev.wakeWeekend !== false;
        /* v20261227-58: 예전엔 prev.envs.length 가 있을 때만 옮겨서, 환경을 모두 해제해 둔([]) 습관은
           시각을 바꾸는 순간 유형별 예시로 되살아났습니다. 빈 배열도 그대로 옮깁니다. */
        redone.envs = Array.isArray(prev.envs) ? prev.envs.slice() : [];
        redone.envChecked = (Array.isArray(prev.envChecked) ? prev.envChecked : []).slice();
        /* v20261227-63: ×로 삭제해 둔 세팅 예시 줄은 시각을 바꿔 다시 설계해도 되살리지 않습니다. */
        redone.wakeEnvExDel = Array.isArray(prev.wakeEnvExDel) ? prev.wakeEnvExDel.slice() : [];
        o.envRows = Math.max(1, redone.envs.length);
        if (redone.type === 'wake') {
          var we0 = wakeEnvFromStored(redone);
          redone.wakeEnvEx = we0.ex;
          redone.wakeEnvCustom = we0.custom;
          redone.wakeEnvExText = we0.text;
          redone.wakeEnvExDel = we0.del;
          o.envRows = Math.max(1, we0.custom.length);
        }
        o.draft = redone;
        o.theme = redone.theme;
        o.hints = (redone.levels || []).map(function (lv) { return { action: String(lv.action || '').trim() }; });
        o.envHints = ((D.TYPES[redone.type] || D.TYPES.growth).envs || []).slice();
        fillDraftLevels(redone);
      }
      o.step = 2;
      o.stageLevel = 1;
      o.maxStage = 1;
      render();
      scrollObTop();
      return;
    }
    /* 새 습관: 기기 안 기본 설계(지금·목표 시각 → 10분 간격 단계)로 바로 2/3 */
    var keepTheme = (o.draft && o.draft.theme) || o.theme || S.nextTheme(S.habits());
    var draft = S.design(g, startText);
    draft.designBy = 'local';
    if (keepTheme) draft.theme = keepTheme;
    o.theme = draft.theme;
    o.hints = (draft.levels || []).map(function (lv) { return { action: String(lv.action || '').trim() }; });
    /* 3단계 환경 세팅(v20261223-45): 추천 문구는 envHints에 보관하고, 처음에는 첫 번째 1개만 채워 보여 줍니다. */
    var recEnvs = (Array.isArray(draft.envs) ? draft.envs : [])
      .map(function (x) { return String(x || '').replace(/\s+/g, ' ').trim().slice(0, 60); })
      .filter(function (x) { return !!x; });
    o.envHints = recEnvs.slice();
    draft.envs = recEnvs.length ? [recEnvs[0]] : [''];
    draft.envChecked = [true];
    o.envRows = 1;
    if (draft.type === 'wake') {
      /* v20261227-55: 기상 3/3 — '세팅 예시' 4개는 기본 모두 체크, 직접 추가는 빈 목록으로 시작. */
      draft.wakeEnvEx = wakeEnvExamples(draft).map(function () { return true; });
      draft.wakeEnvExText = wakeEnvExamples(draft).slice();
      draft.wakeEnvExDel = wakeEnvExamples(draft).map(function () { return false; });
      draft.wakeEnvCustom = [];
      draft.envs = [];
      draft.envChecked = [];
    }
    o.draft = draft;
    o.themeTouched = false;
    o.busy = false;
    fillDraftLevels(draft);
    o.step = 2;
    o.stageLevel = 1;
    o.maxStage = 1;
    render();
    scrollObTop();
  }
  function startOb() {
    ui.settings = false;
    ui.ob = { step: 1, goalText: '', wakeMin: OB_TIME_DEFAULT, wakeStartMin: OB_WAKE_START_DEFAULT, wakeField: 'goal', draft: null, editingId: null, themeTouched: false, busy: false, theme: S.nextTheme(S.habits()), stageLevel: 1, maxStage: 1, hints: null, envRows: 1, envHints: null, wakeNick: storedNick() };
    render();
  }
  function stepForField(focusId) {
    if (!focusId) return 1;
    if (focusId === 'fIdentity') return 1;
    if (/^f(Size|Act|When|Where|Reward)/.test(focusId)) return 2;
    return 4;
  }
  function startEdit(id, focusId) {
    var h = S.habit(id);
    if (!h) return;
    ui.settings = false;
    var fm = focusId && focusId.match(/^f(?:Size|Act|When|Where|Reward)(\d)$/);
    var stLv = fm ? Math.min(h.levels.length || 5, Math.max(1, parseInt(fm[1], 10))) : 1;
    /* v20261227-56: 수정 1/3 — 저장된 기상 계획(지금·목표 시각)을 그대로 불러옵니다. */
    var wPlanEdit = null;
    if (h.type === 'wake') { try { wPlanEdit = S.wakePlanOf(h); } catch (e) { wPlanEdit = null; } }
    ui.ob = {
      step: stepForField(focusId), goalText: h.goal, wakeMin: wPlanEdit ? wPlanEdit.goal : obWakeMinFromGoal(h.goal),
      wakeStartMin: wPlanEdit ? wPlanEdit.start : OB_WAKE_START_DEFAULT, wakeField: 'goal',
      draft: JSON.parse(JSON.stringify(h)),
      editingId: h.id, themeTouched: false, busy: false, theme: h.theme || S.nextTheme(S.habits(), h.id),
      stageLevel: stLv, maxStage: h.levels.length || 5, hints: null,
      envRows: Math.max(1, (Array.isArray(h.envs) && h.envs.length) ? h.envs.length : 1),
      envHints: ((D.TYPES[h.type] || D.TYPES.growth).envs || []).slice(),
      wakeNick: storedNick()
    };
    if (h.type === 'wake') {
      /* v20261227-55: 저장된 환경 항목 → '세팅 예시' 체크 상태 + 직접 추가 목록으로 나눔. */
      var weEdit = wakeEnvFromStored(h);
      ui.ob.draft.wakeEnvEx = weEdit.ex;
      ui.ob.draft.wakeEnvExText = weEdit.text;
      ui.ob.draft.wakeEnvExDel = weEdit.del;
      ui.ob.draft.wakeEnvCustom = weEdit.custom;
      ui.ob.envRows = Math.max(1, weEdit.custom.length);
    }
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
    if (!ob.editingId) fillDraftLevels(d);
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
      { step: 4, ok: !!String(d.goal || '').trim(), msg: '최종 목표를 적어 주세요.', focus: 'fGoal' }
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
    var theme = ob.editingId ? (d.theme || 'sage') : 'sage';
    /* 시작 신호는 1단계(LV.1)의 [언제]+[어디서]에서 만들어 코치·분석과 호환을 유지합니다. */
    var derivedSignal = [lv1.when, lv1.where].map(function (x) { return String(x || '').trim(); }).filter(Boolean).join(' ');
    var cfg = D.TYPES[d.type] || D.TYPES.growth;
    var envRaw = envListOf(d);
    var envCkRaw = envCheckedOf(d);
    var envs = [], envChecked = [];
    for (var eidx = 0; eidx < envRaw.length; eidx++) {
      if (!envRaw[eidx]) continue;
      envs.push(envRaw[eidx]);
      envChecked.push(envCkRaw[eidx] !== false);
    }
    /* v20261227-58: 환경 항목을 모두 해제·삭제해 저장하면 예시/기본값으로 채우지 않고
       빈 목록 그대로 저장합니다. (오늘 화면 환경 캡션도 비워짐) */
    var envSelected = envs.filter(function (t, i) { return envChecked[i]; });
    var patch = {
      identity: d.identity, goal: d.goal,
      signal: derivedSignal || d.signal,
      environment: envSelected.join(' · ') || d.environment || cfg.environment,
      envs: envs, envChecked: envChecked,
      minSuccess: d.minSuccess, levels: d.levels, title: S.goalTitle(d.goal, d.type), theme: theme
    };
    if (d.type === 'wake') {
      patch.wakePurpose = String(d.wakePurpose || '').trim().slice(0, 40);
      patch.wakeBedtime = /^\d{2}:\d{2}$/.test(String(d.wakeBedtime || '')) ? d.wakeBedtime : '';
      patch.wakeWeekend = d.wakeWeekend !== false;
      /* v20261227-56: 1/3 에서 고른 '지금' 기상 시각을 함께 저장합니다. */
      patch.wakeStart = String(d.wakeStart || '').trim();
      /* v20261227-60: 3/3에서 고쳐 쓴 세팅 예시 문구를 함께 저장해, 수정 화면에 다시 들어와도
         같은 예시 줄에 바뀐 문구가 그대로 보이게 합니다. */
      patch.wakeEnvExText = Array.isArray(d.wakeEnvExText) ? d.wakeEnvExText.map(function (x) { return String(x || '').replace(/\s+/g, ' ').trim().slice(0, 60); }) : [];
      /* v20261227-63: ×로 삭제한 세팅 예시 줄 표시를 저장해, 수정 화면에 다시 들어와도 되살아나지 않게 합니다. */
      patch.wakeEnvExDel = Array.isArray(d.wakeEnvExDel) ? d.wakeEnvExDel.map(function (b) { return b === true; }) : [];
    }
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
      var started = S.addHabit(draft);
      var wt = wakeActionText(started || draft);
      toast(wt ? ('습관을 시작했어요. 오늘 ' + wt + '부터 해볼까요?') : '습관을 시작했어요. 오늘 2분부터 해볼까요?');
    }
    /* v20261228-67: 3/4에서 정한 모임 이름을 이 기기 닉네임(tinyme.nick.v1)으로 확정합니다. 비워 두면 기존/자동 이름 유지. */
    var nickNew = String(ob.wakeNick != null ? ob.wakeNick : storedNick()).replace(/\s+/g, ' ').trim().slice(0, 16);
    if (nickNew) applyNickname(nickNew);
    ui.ob = null;
    ui.view = 'today';
    ui.team.filter = null; ui.team.loadedKey = null; ui.team.loaded = false;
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
    if (!has && !ui.ob) ui.ob = { step: 1, goalText: '', wakeMin: OB_TIME_DEFAULT, wakeStartMin: OB_WAKE_START_DEFAULT, wakeField: 'goal', draft: null, editingId: null, themeTouched: false, busy: false, theme: S.nextTheme(S.habits()), stageLevel: 1, maxStage: 1, hints: null, envRows: 1, envHints: null, wakeNick: storedNick() };
    overlayRoot.innerHTML = ui.ob ? obHtml() : (ui.coachOpen && has ? coachOverlayHtml() : (ui.settings && has ? settingsHtml() : ''));
    if (ui.view !== 'group') ui.view = 'today';
    todaySec.hidden = ui.view !== 'today';
    groupSec.hidden = ui.view !== 'group';
    /* v20261228-68: 모임 탭에서만 상단 '아침나무' 로고를 숨기고 #teamHead(제목·부제·인원)를 올립니다. 오늘 탭은 그대로. */
    var shellEl = document.getElementById('appShell');
    if (shellEl) shellEl.classList.toggle('is-group', ui.view === 'group');
    var teamHeadEl = document.getElementById('teamHead');
    if (teamHeadEl) teamHeadEl.hidden = ui.view !== 'group';
    if (ui.view === 'today') todaySec.innerHTML = viewTodayHtml();
    if (ui.view === 'today') fitIdentityLines();
    if (ui.view === 'today') fitTodayTree();
    if (ui.view === 'group') {
      ui.team.filter = myTeamKey();
      /* v20261228-67: v66에서 시간 외로만 저장해 둔 오늘 사진도 모임 테이블에 바로 보이게 */
      syncOfftimeTeamCheckins();
      ensureTeamLoad();
      ensureBoardLoad();
      groupSec.innerHTML = viewTeamHtml();
      if (teamHeadEl) teamHeadEl.innerHTML = teamHeadHtml();
      refreshTeamCardModal();
      /* v20261228-74: 아침 전광판은 한 번에 한 문장씩 오른쪽 → 왼쪽 순차 흐름 */
      startBoardRotator();
    } else {
      stopBoardRotator();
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
    /* v20261228-66: 기상송 설정(알람 사용 · 고른 곡 · 목표 시각)도 Android 앱에 함께 넘깁니다. */
    syncAlarmNative();
    /* 설정 화면을 닫으면 미리듣기도 정지 */
    if (!ui.settings && alarmPreview.audio) stopAlarmPreview();
  }
  /* v20261228-77: 기상 인증 사진 저장(wakeMissionDone) 직후 아침카페 탭으로 자동 이동.
     내 폴라로이드는 테이블 그리드 맨 앞(첫 자리)에 놓이므로 테이블 맨 위로 스크롤하면 방금 올린 사진이 바로 보입니다.
     시트 닫기(×) · 이미 오늘 인증을 마친 경우 · 연습(존재하지 않음)에서는 부르지 않습니다. */
  function goCafeAfterWakeSave() {
    ui.view = 'group';
    ui.settings = false;
    ui.coachOpen = false;
    ui.team.openId = null;
    ui.team.filter = myTeamKey();
    render();
    window.scrollTo(0, 0);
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
    /* v20261227-57: 기상 인증 — 3초 꾹 대신 보상 사진(카메라 바로 촬영) + 타임스탬프 각인 */
    document.addEventListener('input', function (e) {
      var t = e.target;
      if (!t || !t.id) return;
      if (t.id === 'statsPassInput') {
        var pe = document.getElementById('statsPassError');
        if (pe) pe.hidden = true;
        return;
      }
      if (t.id === 'coachText') { ui.coachDraft = t.value; return; }
      if (t.id === 'groupInput') {
        ui.group.draft = t.value;
        var gc = document.getElementById('groupCount');
        if (gc) gc.textContent = t.value.length + ' / 500';
        return;
      }
      if (t.id === 'boardInput') {
        /* v20261228-66: 아침 전광판 한마디 입력 글자 수 · 초안 유지 */
        ui.boardDraft = t.value;
        var bc = document.getElementById('boardCount');
        if (bc) bc.textContent = t.value.length + ' / 30';
        return;
      }
      if (t.id.indexOf('commentInput-') === 0) {
        ui.group.commentDrafts[t.id.slice('commentInput-'.length)] = t.value;
        return;
      }
      if (t.id.indexOf('teamSay-') === 0) {
        /* v20261227-59: 모닝 카페 카드의 짧은 한마디 초안 유지(리액션 등으로 다시 그려도 날아가지 않게) */
        if (!ui.team.says) ui.team.says = {};
        ui.team.says[t.id.slice('teamSay-'.length)] = t.value;
        return;
      }
      if (t.id === 'fWakePurpose' && ui.ob && ui.ob.draft) {
        /* v20261227-58: 3/3 보상 입력을 치는 즉시 draft에도 반영해 중간에 다시 그려져도 날아가지 않게 합니다. */
        ui.ob.draft.wakePurpose = String(t.value || '').slice(0, 40);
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
        /* v20261226-51: 기상은 단계마다 알람 시각이 달라서 '언제'를 다른 단계로 복사하지 않습니다. */
        if (ui.ob && ui.ob.draft && ui.ob.draft.type === 'wake' && prop === 'when') {
          if (ui.ob.draft.levels && ui.ob.draft.levels[0]) ui.ob.draft.levels[0].when = v;
          t.dataset.syncPrev = v;
          return;
        }
        /* 단계별 화면이라 2~5단계 입력칸은 DOM에 없으므로 draft를 바로 갱신한다. */
        if (ui.ob && ui.ob.draft && Array.isArray(ui.ob.draft.levels)) {
          if (ui.ob.draft.levels[0]) ui.ob.draft.levels[0][prop] = v;
          for (var li = 1; li < ui.ob.draft.levels.length; li++) {
            var lv = ui.ob.draft.levels[li];
            if (!lv) continue;
            var cur = String(lv[prop] || '');
            if (!cur.trim() || cur === prev) lv[prop] = v;
          }
        }
        var syncMax = (ui.ob && ui.ob.draft && ui.ob.draft.levels ? ui.ob.draft.levels.length : 5);
        for (var i = 2; i <= syncMax; i++) {
          var f = document.getElementById('f' + kind + i);
          if (!f) continue;
          if (!String(f.value).trim() || f.value === prev) f.value = v;
        }
        t.dataset.syncPrev = v;
      }
    });
    document.addEventListener('change', function (e) {
      var t = e.target;
      if (t && t.classList && t.classList.contains('wake-capture-input') && t.files && t.files[0]) {
        var wf = t.files[0];
        t.value = '';
        handleWakeCaptureFile(wf);
        return;
      }
      if (t.id === 'setAlarmEnabled') {
        /* v20261228-66: 설정 → 기상송 '알람 사용' 토글 — tinyme.alarm.v1 저장 + Android 앱에 동기화 */
        var acfg = alarmConfig();
        acfg.enabled = !!t.checked;
        saveAlarmConfig(acfg);
        toast(acfg.enabled ? '알람을 켰어요.' : '알람을 껐어요.');
        return;
      }
      if (t.id === 'setSkipHolidays') {
        /* v20270101-87: 3/4 → '공휴일에는 끄기' 스위치 — state.skipHolidays 저장 + Android 알람 앱에 쉬는 날 목록(restDays) 동기화 */
        S.setSkipHolidays(!!t.checked);
        saveAlarmConfig(alarmConfig());
        toast(t.checked ? '공휴일엔 알람을 쉬어요.' : '공휴일에도 알람이 울려요.');
        return;
      }
      if (t.id === 'setWakeBed') {
        var sbH = S.active();
        if (sbH) {
          var sbv = String(t.value || '').trim();
          var sbAuto = S.wakeBedAuto(sbH);
          S.updateHabit(sbH.id, { wakeBedtime: (/^\d{2}:\d{2}$/.test(sbv) && sbv !== sbAuto) ? sbv : '' });
          render();
        }
        return;
      }
      if (t.id === 'setWakeWeekend') {
        var swH = S.active();
        if (swH) S.updateHabit(swH.id, { wakeWeekend: !!t.checked });
        return;
      }
      if (t.id === 'stExclude') {
        /* v20261227-63: '이 기기 방문 제외' 토글 — 켜면 이 기기에서 visitors hit를 모두 건너뜁니다. */
        setVisitExclude(!!t.checked);
        updateStatsExcludeUI();
        return;
      }
      if (t.id === 'groupHabitToggle') { ui.group.showHabit = !!t.checked; return; }
      if (t.matches && t.matches('[data-env]')) {
        var row = t.closest('.env-item');
        if (row) row.classList.toggle('is-on', t.checked);
        return;
      }
      /* v20261227-60: 3/3 '세팅 예시' 체크박스도 줄 테두리·색을 바로 따라가게 합니다. */
      if (t.matches && t.matches('[data-env-ex]')) {
        var rowEx = t.closest('.env-item');
        if (rowEx) rowEx.classList.toggle('is-on', t.checked);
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
          } catch (err) { toast('이 파일은 아침나무 백업이 아니에요.'); }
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
      if (t.id.indexOf('teamSay-') === 0) {
        e.preventDefault();
        actions.submitTeamSay({ dataset: { id: t.id.slice('teamSay-'.length) } });
      }
      if (t.id === 'boardInput') {
        e.preventDefault();
        actions.saveBoardSay();
      }
      if (t.id === 'statsPassInput') {
        e.preventDefault();
        actions.submitStatsPass();
      }
    });
    scrim.addEventListener('click', closeSheet);

    /* ---------------- v20261228-65: 오늘 ↔ 모임 좌우 스와이프 ----------------
       오늘에서 왼쪽(-) → 모임, 모임에서 오른쪽(+) → 오늘.
       수평 이동 55px 이상 + |dx| > |dy| × 1.4 일 때만 전환해 세로 스크롤을 방해하지 않습니다.
       시트·확인창·설정·온보딩이 열려 있거나, 입력칸·버튼·가로 스크롤 영역·탭바를 만질 때는 동작하지 않습니다. */
    (function initTabSwipe() {
      var sx = 0, sy = 0, st = 0, tracking = false;
      function swipeBlockedByLayer() {
        if (ui.ob || ui.settings || ui.coachOpen) return true;
        if (sheetRoot && sheetRoot.querySelector('.sheet')) return true;
        if (document.body.classList.contains('gift-open')) return true;
        return false;
      }
      function swipeBlockedTarget(t) {
        if (!t || !t.closest) return true;
        if (t.closest('input, textarea, select, [contenteditable], [contenteditable="true"], button, a, label, .tabbar, .sheet-root, .overlay-root')) return true;
        var el = t;
        while (el && el !== document.body && el !== document.documentElement) {
          if (el.scrollWidth > el.clientWidth + 8) {
            var ov = getComputedStyle(el).overflowX;
            if (ov === 'auto' || ov === 'scroll') return true;
          }
          el = el.parentElement;
        }
        return false;
      }
      document.addEventListener('touchstart', function (e) {
        tracking = false;
        if (!e.touches || e.touches.length !== 1) return;
        if (swipeBlockedByLayer() || swipeBlockedTarget(e.target)) return;
        sx = e.touches[0].clientX; sy = e.touches[0].clientY; st = Date.now();
        tracking = true;
      }, { passive: true });
      document.addEventListener('touchend', function (e) {
        if (!tracking) return;
        tracking = false;
        if (swipeBlockedByLayer()) return;
        var t = e.changedTouches && e.changedTouches[0];
        if (!t) return;
        var dx = t.clientX - sx, dy = t.clientY - sy;
        if (Date.now() - st > 900) return;
        if (Math.abs(dx) < 55) return;
        if (Math.abs(dx) <= Math.abs(dy) * 1.4) return;
        if (dx < 0 && ui.view === 'today') { ui.view = 'group'; render(); window.scrollTo(0, 0); }
        else if (dx > 0 && ui.view === 'group') { ui.view = 'today'; render(); window.scrollTo(0, 0); }
      }, { passive: true });
      document.addEventListener('touchcancel', function () { tracking = false; }, { passive: true });
    })();
  }

  /* ---------------- init ---------------- */
  function wakeDeepLinkWanted() {
    try {
      var hs = String(location.hash || '').replace(/^#\/?/, '').toLowerCase();
      if (hs === 'verify' || hs.indexOf('verify') === 0) return true;
      var q = new URLSearchParams(location.search || '');
      return q.get('action') === 'verify';
    } catch (e) { return false; }
  }
  /* v20261228-66: Android 알람 앱(v1.7.0)이 알람을 울릴 때 심어 주는 표식 —
     window.TM_ALARM_RINGING = true 또는 true 를 돌려주는 함수. */
  function wakeAlarmRinging() {
    try {
      var r = window.TM_ALARM_RINGING;
      if (typeof r === 'function') return !!r();
      return r === true || r === 'true' || r === 1;
    } catch (e) { return false; }
  }
  function maybeOpenWakeDeepLink() {
    var byLink = wakeDeepLinkWanted();
    var ringing = wakeAlarmRinging();
    if (!byLink && !ringing) return;
    var h = S.active();
    if (!h || h.type !== 'wake') return;
    if (ui.ob) return;
    if (ui.view !== 'today') { ui.view = 'today'; render(); }
    /* 이미 기상 인증 시트가 열려 있으면 중복으로 다시 열지 않습니다. */
    if (!(ui.wakeMission && document.querySelector('#sheetRoot .sheet'))) actions.openWakeMission();
    try { window.TM_ALARM_RINGING = false; } catch (e0) {}
    try {
      var u = new URL(location.href);
      u.hash = '';
      if (u.searchParams.get('action') === 'verify') u.searchParams.delete('action');
      if (u.searchParams.get('alarm') === '1') u.searchParams.delete('alarm');
      history.replaceState(null, '', u.pathname + (u.search || ''));
    } catch (e) {}
  }
  function statsDeepLinkWanted() {
    try {
      if (String(location.hash || '').replace(/^#\/?/, '').toLowerCase() === 'stats') return true;
      var q = new URLSearchParams(location.search || '');
      return q.get('stats') === '1';
    } catch (e) { return false; }
  }
  /* v20261227-63: ?stats=1 / #stats 딥링크도 비밀번호 시트를 거쳐 열고 주소는 정리합니다. */
  function maybeOpenStatsDeepLink() {
    if (!statsDeepLinkWanted()) return;
    try {
      var u = new URL(location.href);
      if (String(u.hash || '').replace(/^#\/?/, '').toLowerCase() === 'stats') u.hash = '';
      if (u.searchParams.get('stats') === '1') u.searchParams.delete('stats');
      history.replaceState(null, '', u.pathname + (u.search || '') + u.hash);
    } catch (e) {}
    openStatsPassSheet();
  }
  function init() {
    sheetRoot = document.getElementById('sheetRoot');
    overlayRoot = document.getElementById('overlayRoot');
    scrim = document.getElementById('scrim');
    toastEl = document.getElementById('toast');
    bind();
    var refitToday = function () { fitIdentityLines(); fitTodayTree(); };
    window.addEventListener('resize', refitToday);
    window.addEventListener('orientationchange', function () { setTimeout(refitToday, 120); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(refitToday);
    /* 위젯에서 먼저 누른 오늘 완료를 앱 기록에 반영한 뒤 첫 화면을 그립니다. (안드로이드 위젯 앱에서만 동작) */
    if (window.TM_NATIVE && window.TM_NATIVE.applyPending) { try { window.TM_NATIVE.applyPending(); } catch (e) {} }
    if (!S.habits().length) {
      startOb();
    } else {
      /* v20261228-67: 앱을 열면 v66에서 시간 외로 찍어 둔 오늘 사진도 모임 자리에 올려 둡니다. */
      syncOfftimeTeamCheckins();
      render();
    }
    /* v20261227-60: 안드로이드 위젯(v1.6.0) '기상 인증하기' 딥링크 — #verify 또는 ?action=verify 로 오면
       오늘 탭의 보상 사진 촬영 시트를 바로 엽니다.
       v20261228-66: 상시 카메라 인증 — ?action=verify&alarm=1 · #verify?alarm=1 · window.TM_ALARM_RINGING 도 같은 시트를 엽니다. */
    window.addEventListener('hashchange', maybeOpenWakeDeepLink);
    if (S.habits().length) setTimeout(maybeOpenWakeDeepLink, 0);
    /* v20261228-66: 앱 로드 시 기상송 설정(알람 사용 · 곡 · 목표 시각)을 Android 앱에 알립니다. */
    syncAlarmNative();
    window.addEventListener('pagehide', function () { if (alarmPreview.audio) stopAlarmPreview(); });
    if ('serviceWorker' in navigator) {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('./sw.js').catch(function () { /* file:// or unsupported */ });
      });
    }
    scheduleNotify();
    /* v20261227-63: 비공개 방문자 통계 — 페이지가 열릴 때 기기당 1회(오늘·누적)·앱은 기기당 1회 hit.
       tinyme.exclude_visit === '1' 이면 모두 건너뜀. 일반 화면에는 아무것도 표시하지 않습니다. */
    countVisit();
    window.addEventListener('hashchange', maybeOpenStatsDeepLink);
    setTimeout(maybeOpenStatsDeepLink, 160);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
