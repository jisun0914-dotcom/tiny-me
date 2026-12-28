r"""아침나무 v20261228-66 QA (360×780 · 390×844) —
① 설정 → 기상송 5곡 — '모임' 아래 '기상송' 섹션 · 알람 사용 토글(기본 ON) · 5곡(acoustic·energetic·instrumental·comic·hiphop)
   곡명·한 줄 설명·미리듣기 ▶/■ · 한 번에 한 곡만 재생(다른 곡·시트 열기·설정 닫기 시 정지) · 선택 저장(tinyme.alarm.v1) · 새로고침 유지
   · audio/*.mp3 5곡 HTTP 200 · sw.js 프리캐시에서 오디오 제외 · 캐시 habitgarden-20261228-66
② 상시 카메라 기상 인증 — 목표 시각(±10분) 밖(08:05)에서도 '기상 인증하기'가 잠금·연습 없이 실제 카메라로 열림 ·
   찰칵 → 미리보기('기록 저장하기', '연습' 배지 0, Canvas 우상단 '아침나무' 로고 + 좌하단 날짜·시간만) →
   저장하면 '시간 외 기상 기록'(본인 기록에만 · 66칸 도장 0 · 연속일 증가 0 · 모임 테이블 미등록 · habit_group_cheers POST 0) ·
   목표 시간 안(06:48)에 찍으면 '기상 인증 완료' → 성공 도장 1칸 · 모임 등록 · 선물상자 ·
   시간 밖 기록 뒤 시간 안에 다시 찍으면 성공 / 이미 성공한 뒤 시간 밖 사진은 성공 기록 유지
③ Android 알람 브리지 — 앱 로드·설정 변경 시 HabitTreeNative.syncAlarmConfig(JSON {enabled,soundId,targetTime,wakeWindowMin:10})
   · #verify / #verify?alarm=1 / ?action=verify&alarm=1 / window.TM_ALARM_RINGING → 시트 즉시 열림 + 주소 정리
   · 찰칵 완료 순간 stopAlarm 1회(저장 때 중복 0) · 구버전 앱(브리지 없음)에서도 JS 오류 0
④ v65 회귀 — 66칸 도장판 · 모임 롱테이블(3열·우하단 커피잔·569px) · 폴라로이드 '아침나무' 로고 · 좌우 스와이프 ·
   비공개 방문자 통계(3712) · 390×844
   · 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v66.py [--base URL] [--local]
"""
import argparse
import copy
import datetime
import functools
import json
import pathlib
import struct
import sys
import threading
import urllib.request
import zlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-66"
SHOTS = ROOT / "qa" / "shots" / "wake66"
OUT = ROOT / "qa" / "wake_v66.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = "2026-12-28"
AUDIO_FILES = [
    "morning-tree-alarm-v1-acoustic.mp3",
    "morning-tree-alarm-v2-energetic.mp3",
    "morning-tree-alarm-v3-instrumental.mp3",
    "morning-tree-alarm-v4-comic.mp3",
    "morning-tree-alarm-v5-hiphop.mp3",
    "morning-tree-alarm-v7-classic-v2.mp3",
]
SOUND_IDS = ["acoustic", "energetic", "instrumental", "comic", "hiphop", "classic"]


def dt(h, m, s=0):
    return datetime.datetime(2026, 12, 28, h, m, s, tzinfo=KST)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def guess_type(self, path):
        if str(path).lower().endswith(".mp3"):
            return "audio/mpeg"
        return super().guess_type(path)


def start_local():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


def feed_rows(today=TODAY):
    """QA 모의 피드 — 실제 Supabase에는 쓰지 않고 route 로만 응답합니다."""
    return [
        {"id": 501, "group_key": "wake-650", "nickname": "룩말", "message": "기상 인증 · 06:47 · 커피 한 잔", "cheers": 2, "days": 3, "streak": 3,
         "created_at": today + "T06:47:12+09:00",
         "habit_group_comments": [{"id": 9101, "nickname": "성실한 산들바람 21", "message": "좋은 아침이에요!", "created_at": today + "T06:49:00+09:00"}]},
        {"id": 502, "group_key": "wake-650", "nickname": "성실한 산들바람 21", "message": "기상 인증 · 06:44 · 따뜻한 유자차", "cheers": 0, "days": 1, "streak": 1,
         "created_at": today + "T06:44:30+09:00", "habit_group_comments": []},
    ]


class MockAPI:
    """habit_group_cheers · habit_group_comments 모의 서버 (GET/PATCH/POST 만 응답, 실제 DB 쓰기 없음)."""

    def __init__(self, rows=None, fail=False):
        self.rows = copy.deepcopy(rows or [])
        self.fail = fail
        self.patches = []
        self.comments_posts = []
        self.cheer_posts = []
        self.next_id = 700
        self.next_cid = 9000

    def handle_cheers(self, route):
        req = route.request
        if self.fail:
            route.abort()
            return
        if req.method == "GET":
            route.fulfill(status=200, content_type="application/json", body=json.dumps(self.rows, ensure_ascii=False))
        elif req.method == "PATCH":
            body = json.loads(req.post_data or "{}")
            self.patches.append({"url": req.url, "body": body})
            route.fulfill(status=200, content_type="application/json", body="")
        elif req.method == "POST":
            body = json.loads(req.post_data or "{}")
            self.cheer_posts.append(body)
            self.next_id += 1
            rec = dict(body)
            rec["id"] = self.next_id
            rec["created_at"] = TODAY + "T06:48:40+09:00"
            rec["habit_group_comments"] = []
            self.rows.insert(0, rec)
            route.fulfill(status=201, content_type="application/json", body=json.dumps([rec], ensure_ascii=False))
        else:
            route.abort()

    def handle_comments(self, route):
        req = route.request
        if self.fail:
            route.abort()
            return
        if req.method == "POST":
            body = json.loads(req.post_data or "{}")
            self.comments_posts.append(body)
            self.next_cid += 1
            rec = {"id": self.next_cid, "post_id": body.get("post_id"), "nickname": body.get("nickname"),
                   "message": body.get("message"), "created_at": TODAY + "T06:50:00+09:00"}
            for r in self.rows:
                if str(r.get("id")) == str(body.get("post_id")):
                    r.setdefault("habit_group_comments", []).append(
                        {"id": rec["id"], "nickname": rec["nickname"], "message": rec["message"], "created_at": rec["created_at"]})
            route.fulfill(status=201, content_type="application/json", body=json.dumps([rec], ensure_ascii=False))
        else:
            route.fulfill(status=200, content_type="application/json", body="[]")


class MockAbacus:
    """abacus.jasoncameron.dev 모의 응답 — 실제 카운터로 절대 나가지 않게 route 로 가로채 로컬에서만 응답한다."""

    def __init__(self, values=None):
        self.values = {"visitors-total": 1234, "visitors-20261228": 56, "app-installs-total": 7}
        if values:
            self.values.update(values)
        self.hits = []
        self.gets = []
        self.creates = []
        self.other = []

    def handle(self, route):
        p = urlparse(route.request.url)
        parts = [unquote(x) for x in p.path.strip("/").split("/")]
        ns = parts[1] if len(parts) > 1 else ""
        key = parts[2] if len(parts) > 2 else ""
        if parts and parts[0] == "hit":
            self.hits.append({"ns": ns, "key": key})
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values.get(key, 1)}))
        elif parts and parts[0] == "get":
            self.gets.append({"ns": ns, "key": key})
            if key in self.values:
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values[key]}))
            else:
                route.fulfill(status=404, content_type="application/json", body='{"error":"not found"}')
        elif parts and parts[0] == "create":
            self.creates.append({"ns": ns, "key": key})
            route.fulfill(status=200, content_type="application/json", body='{"value":0}')
        else:
            self.other.append(route.request.url)
            route.abort()

    def hit_keys(self):
        return [h["key"] for h in self.hits]


TODAY_JS = r"""() => {
  const q = document.getElementById('questCard');
  if (!q) return null;
  const cells = Array.from(q.querySelectorAll('.wc-cell'));
  return {
    cardTxt: q.textContent.replace(/\s+/g, ' ').trim(),
    cells: cells.length, done: cells.filter(c => c.classList.contains('is-done')).length,
    groups: Array.from(q.querySelectorAll('.wc-grp')).map(g => g.children.length),
    rp: q.querySelector('.record-panel') ? q.querySelector('.record-panel').textContent.replace(/\s+/g, ' ').trim() : null,
    rpOff: !!q.querySelector('.record-panel.is-offtime'),
    rpDone: !!q.querySelector('.record-panel.is-cleared'),
    actions: Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    capItems: Array.from(q.querySelectorAll('.today-env-cap .tec-item')).map(b => b.textContent.trim()),
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top),
    cardBottom: Math.round(q.getBoundingClientRect().bottom),
    toast: document.getElementById('toast') ? document.getElementById('toast').textContent.trim() : '',
    toastOn: !!(document.getElementById('toast') && document.getElementById('toast').classList.contains('is-on'))
  };
}"""

ALARM_JS = r"""() => {
  const ov = document.querySelector('#overlayRoot .page-overlay');
  if (!ov) return null;
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  const secs = Array.from(ov.querySelectorAll('.set-section'));
  const sec = secs.find(s => { const t = s.querySelector('.set-title'); return t && t.textContent.trim() === '기상송'; });
  const rows = sec ? Array.from(sec.querySelectorAll('.alarm-row')).map(r => {
    const small = r.querySelector('.alarm-meta small');
    const lineH = small ? parseFloat(getComputedStyle(small).lineHeight) : 0;
    return {
      id: r.getAttribute('data-sound'), on: r.classList.contains('is-on'),
      name: r.querySelector('.alarm-meta b') ? r.querySelector('.alarm-meta b').textContent.trim() : '',
      desc: small ? small.textContent.trim() : '',
      checked: r.querySelector('.alarm-pick') ? r.querySelector('.alarm-pick').getAttribute('aria-checked') : null,
      role: r.querySelector('.alarm-pick') ? r.querySelector('.alarm-pick').getAttribute('role') : null,
      play: r.querySelector('.alarm-play') ? r.querySelector('.alarm-play').textContent.trim() : null,
      playing: !!(r.querySelector('.alarm-play') && r.querySelector('.alarm-play').classList.contains('is-playing')),
      pressed: r.querySelector('.alarm-play') ? r.querySelector('.alarm-play').getAttribute('aria-pressed') : null,
      playAria: r.querySelector('.alarm-play') ? r.querySelector('.alarm-play').getAttribute('aria-label') : null,
      rect: rec(r), playRect: rec(r.querySelector('.alarm-play')),
      descLines: small && lineH ? Math.round(small.getBoundingClientRect().height / lineH) : 0
    };
  }) : [];
  const tog = document.getElementById('setAlarmEnabled');
  const nk = ov.querySelector('[data-action="openNickEdit"]');
  const stats = ov.querySelector('[data-action="openVisitorStats"]');
  const notice = sec ? sec.querySelector('.alarm-notice') : null;
  const listEl = sec ? sec.querySelector('.alarm-list') : null;
  const togRow = tog ? tog.closest('.set-row') : null;
  return {
    hasSec: !!sec, secIndex: secs.indexOf(sec), titleOrder: secs.map(s => { const t = s.querySelector('.set-title'); return t ? t.textContent.trim() : ''; }),
    rows, toggle: tog ? { checked: tog.checked, aria: tog.getAttribute('aria-label'), rect: rec(tog.closest('.switch')), rowRect: rec(togRow) } : null,
    notice: notice ? { txt: notice.textContent.replace(/\s+/g, ' ').trim(), rect: rec(notice), bg: getComputedStyle(notice).backgroundColor, color: getComputedStyle(notice).color, weight: getComputedStyle(notice).fontWeight, size: getComputedStyle(notice).fontSize, afterToggle: !!(togRow && (togRow.compareDocumentPosition(notice) & Node.DOCUMENT_POSITION_FOLLOWING)), beforeList: !!(listEl && (notice.compareDocumentPosition(listEl) & Node.DOCUMENT_POSITION_FOLLOWING)), inCard: !!(sec && sec.querySelector('.alarm-card') && sec.querySelector('.alarm-card').contains(notice)), icon: !!notice.querySelector('.alarm-notice-ic') } : null,
    note: sec && sec.querySelector('.set-note') ? sec.querySelector('.set-note').textContent.trim() : null,
    nickBeforeSec: !!(nk && sec && (nk.compareDocumentPosition(sec) & Node.DOCUMENT_POSITION_FOLLOWING)),
    statsInLast: !!(stats && secs.length && secs[secs.length - 1].contains(stats)),
    txt: ov.textContent.replace(/\s+/g, ' ').trim(),
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight
  };
}"""

WAKESHEET_JS = r"""() => {
  const s = document.querySelector('.sheet'); if (!s) return null;
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  const txt = s.textContent.replace(/\s+/g, ' ').trim();
  const shot = s.querySelector('.wake-shot');
  const done = s.querySelector('[data-action="wakeMissionDone"]');
  const snap = s.querySelector('.wake-cam-snap');
  return {
    txt, h3: s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null,
    kicker: s.querySelector('.sheet-kicker') ? s.querySelector('.sheet-kicker').textContent.trim() : null,
    reward: s.querySelector('.wake-reward') ? s.querySelector('.wake-reward').textContent.trim() : null,
    shotBtn: shot ? { tag: shot.tagName, txt: shot.textContent.replace(/\s+/g, ' ').trim(), action: shot.getAttribute('data-action') } : null,
    lockedBtn: s.querySelector('.wake-shot-locked') ? s.querySelector('.wake-shot-locked').textContent.trim() : null,
    practiceLink: s.querySelector('.wake-practice-link') ? s.querySelector('.wake-practice-link').textContent.trim() : null,
    practiceTxt: txt.indexOf('연습') >= 0,
    fileInputs: Array.from(s.querySelectorAll('input[type=file]')).map(i => ({ id: i.id, capture: i.getAttribute('capture'), accept: i.getAttribute('accept'), inLabel: !!i.closest('label') })),
    prevImg: !!s.querySelector('.wake-prev img'),
    prevBadge: !!s.querySelector('.wake-prev-badge'),
    prevCap: s.querySelector('.wake-prev-cap') ? s.querySelector('.wake-prev-cap').textContent.trim() : null,
    offNote: s.querySelector('.wake-offtime-note') ? s.querySelector('.wake-offtime-note').textContent.trim() : null,
    cam: !!s.querySelector('#wakeCamVideo'),
    camSnap: snap ? snap.textContent.replace(/\s+/g, ' ').trim() : null, snapRect: rec(snap),
    camNote: s.querySelector('.wake-shot-note') ? s.querySelector('.wake-shot-note').textContent.trim() : null,
    doneBtn: done ? done.textContent.trim() : null, doneRect: rec(done),
    retake: s.querySelector('.wake-retake') ? s.querySelector('.wake-retake').textContent.trim() : null,
    closeBtns: s.querySelectorAll('.sheet-close').length,
    sheetH: Math.round(s.getBoundingClientRect().height), sw: document.documentElement.scrollWidth
  };
}"""

WM_PIX_JS = r"""async () => {
  const img = document.querySelector('.wake-prev img');
  if (!img) return null;
  const im = new Image(); im.src = img.src; await im.decode();
  const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight;
  const x = c.getContext('2d'); x.drawImage(im, 0, 0);
  const lum = (d, i) => 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
  const region = (px, py, pw, ph) => {
    const d = x.getImageData(Math.round(px), Math.round(py), Math.round(pw), Math.round(ph)).data;
    let s = 0, n = 0, bright = 0, vb = 0;
    for (let i = 0; i < d.length; i += 4) { const l = lum(d, i); s += l; n++; if (l > 140) bright++; if (l > 200) vb++; }
    return { mean: +(s / n).toFixed(1), bright: bright, vb: vb, n: n };
  };
  const W = c.width, H = c.height;
  const src = img.src, b64 = src.split(',')[1] || '';
  return {
    w: W, h: H, jpeg: src.startsWith('data:image/jpeg'), bytes: Math.floor(b64.length * 3 / 4),
    topRight: region(W * 0.68, H * 0.02, W * 0.30, H * 0.12),
    topLeft: region(W * 0.02, H * 0.02, W * 0.30, H * 0.12),
    botLeft: region(0, H * 0.84, W * 0.60, H * 0.16),
    botRight: region(W * 0.66, H * 0.84, W * 0.34, H * 0.16),
    subBand: region(W * 0.03, H * 0.73, W * 0.58, H * 0.09)
  };
}"""

CAM_INIT = r"""
(() => {
  window.__qaCam = { calls: 0, stops: 0, streams: [] };
  const md = navigator.mediaDevices;
  if (!md || typeof md.getUserMedia !== 'function') return;
  const orig = md.getUserMedia.bind(md);
  md.getUserMedia = function (c) {
    window.__qaCam.calls++;
    return orig(c).then(function (s) {
      s.getTracks().forEach(function (t) {
        const os = t.stop.bind(t);
        t.stop = function () { window.__qaCam.stops++; try { s.__qaStopped = true; } catch (e) {} return os(); };
      });
      window.__qaCam.streams.push(s);
      window.__qaCam.last = s;
      return s;
    });
  };
})();
"""

CAM_JS = r"""() => {
  const s = document.querySelector('.sheet');
  const q = window.__qaCam || {};
  const last = q.last || null;
  const tracks = last ? last.getTracks().map(t => t.readyState) : [];
  const v = document.getElementById('wakeCamVideo');
  return {
    sheet: !!s, cam: !!v, videoW: v ? v.videoWidth : 0, videoH: v ? v.videoHeight : 0,
    txt: s ? s.textContent.replace(/\s+/g, ' ').trim() : null,
    calls: q.calls || 0, stops: q.stops || 0, tracks: tracks,
    prevImg: !!(s && s.querySelector('.wake-prev img')),
    sw: document.documentElement.scrollWidth, sheetH: s ? Math.round(s.getBoundingClientRect().height) : 0
  };
}"""

NO_CAM_INIT = r"""
(() => {
  try { navigator.mediaDevices.getUserMedia = function () { return Promise.reject(new Error('qa denied')); }; } catch (e) {}
  window.__qaCam = { calls: 0, stops: 0 };
})();
"""

NATIVE_INIT = r"""
(() => {
  window.__native = [];
  window.HabitTreeNative = {
    syncState: function (j) { window.__native.push({ fn: 'syncState', arg: String(j) }); },
    consumePendingCheckin: function () { return ''; },
    syncAlarmConfig: function (j) { window.__native.push({ fn: 'syncAlarmConfig', arg: String(j) }); },
    stopAlarm: function () { window.__native.push({ fn: 'stopAlarm' }); }
  };
})();
"""

OLD_APP_INIT = r"""
(() => {
  window.__native = [];
  window.HabitTreeNative = {
    syncState: function (j) { window.__native.push({ fn: 'syncState', arg: String(j) }); },
    consumePendingCheckin: function () { return ''; }
  };
})();
"""

VIEW_JS = r"""() => ({
  view: document.getElementById('view-group').hidden ? 'today' : 'group',
  activeTab: (() => { const t = document.querySelector('.tab.is-active'); return t ? t.getAttribute('data-view') : null; })(),
  sheet: !!document.querySelector('.sheet'),
  hasTable: !!document.querySelector('#view-group .tbl-table'),
  scrollY: Math.round(window.scrollY),
  sw: document.documentElement.scrollWidth
})"""

TEAM_JS = r"""() => {
  const g = document.getElementById('view-group');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  const table = g.querySelector('.tbl-table'), grid = g.querySelector('.tbl-grid'), cupZone = g.querySelector('.tbl-cup-zone');
  const seats = Array.from(g.querySelectorAll('.tbl-seat'));
  const wmOf = s => {
    const w = s.querySelector('.wake-wm'); const fit = s.querySelector('.ph-fit');
    if (!w || !fit) return null;
    const wr = rec(w), fr = rec(fit);
    return {
      rect: wr, fit: fr, text: w.textContent.trim(), svg: !!w.querySelector('svg'),
      stamped: fit.getAttribute('data-stamped'),
      inside: wr.left >= fr.left - 1 && wr.right <= fr.right + 1 && wr.top >= fr.top - 1 && wr.bottom <= fr.bottom + 1,
      inTopRight: wr.left >= fr.left - 1 && wr.right <= fr.right + 1 && wr.top >= fr.top - 1 && wr.bottom <= fr.bottom + 1
        && (wr.left + wr.right) / 2 > (fr.left + fr.right) / 2 && (wr.top + wr.bottom) / 2 < (fr.top + fr.bottom) / 2
    };
  };
  const boardEl = g.querySelector('.tbl-board');
  let boardInfo = null;
  if (boardEl) {
    const tr = boardEl.querySelector('.tbl-board-track');
    const seqs = Array.from(boardEl.querySelectorAll('.tbl-board-seq'));
    const cs = tr ? getComputedStyle(tr) : null;
    const win = boardEl.querySelector('.tbl-board-win');
    const seq0 = seqs[0];
    boardInfo = {
      rect: rec(boardEl), cls: boardEl.className, empty: boardEl.classList.contains('is-empty'),
      action: boardEl.getAttribute('data-action'), aria: boardEl.getAttribute('aria-label'),
      txt: seq0 ? seq0.textContent.trim() : '', seqs: seqs.length,
      secondAria: seqs.length > 1 ? seqs[1].getAttribute('aria-hidden') : null,
      anim: cs ? cs.animationName : null, dur: cs ? cs.animationDuration : null,
      iter: cs ? cs.animationIterationCount : null, timing: cs ? cs.animationTimingFunction : null,
      durVar: tr ? tr.style.getPropertyValue('--dur') : '',
      seqW: seq0 ? Math.round(seq0.scrollWidth) : 0, winW: win ? Math.round(win.clientWidth) : 0,
      bg: getComputedStyle(boardEl).backgroundImage, color: getComputedStyle(boardEl).backgroundColor,
      opacity: getComputedStyle(boardEl).opacity,
      inTable: !!(table && table.contains(boardEl)),
      beforeGrid: !!(grid && (boardEl.compareDocumentPosition(grid) & Node.DOCUMENT_POSITION_FOLLOWING)),
      tableTop: table ? Math.round(table.getBoundingClientRect().top) : null,
      gridTop: grid ? Math.round(grid.getBoundingClientRect().top) : null
    };
  }
  return {
    title: g.querySelector('.tbl-title') ? g.querySelector('.tbl-title').textContent.replace(/\s+/g, ' ').trim() : null,
    sub: g.querySelector('.tbl-sub') ? g.querySelector('.tbl-sub').textContent.replace(/\s+/g, ' ').trim() : null,
    count: g.querySelector('.tbl-count') ? g.querySelector('.tbl-count').textContent.replace(/\s+/g, ' ').trim() : null,
    tableRect: rec(table), gridRect: rec(grid), cupZone: rec(cupZone),
    gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null,
    tableMinH: table ? getComputedStyle(table).minHeight : null,
    board: boardInfo,
    seats: seats.map(s => ({
      cls: s.className, rect: rec(s), pola: rec(s.querySelector('.tbl-pola')), spot: rec(s.querySelector('.tbl-spot')),
      dataId: s.getAttribute('data-id'), action: s.getAttribute('data-action'), pressed: s.getAttribute('aria-pressed'), aria: s.getAttribute('aria-label'),
      like: s.querySelector('.tbl-like') ? s.querySelector('.tbl-like').textContent.trim() : null,
      likeOn: !!(s.querySelector('.tbl-like') && s.querySelector('.tbl-like').classList.contains('is-on')),
      likeAria: s.querySelector('.tbl-like') ? s.querySelector('.tbl-like').getAttribute('aria-label') : null,
      likeRect: rec(s.querySelector('.tbl-like')),
      pop: !!s.querySelector('.tbl-like-pop'),
      liked: s.classList.contains('is-liked'),
      isSeated: s.classList.contains('is-seated'), isEmpty: s.classList.contains('is-empty'), isMine: s.classList.contains('is-mine'),
      inCupZone: !!(cupZone && cupZone.contains(s)), cup: !!s.querySelector('.tbl-cup-svg'),
      hasPhoto: !!s.querySelector('.tbl-shot .cafe-photo'), wm: wmOf(s),
      cap: s.querySelector('.tbl-cap') ? s.querySelector('.tbl-cap').textContent.replace(/\s+/g, ' ').trim() : null,
      me: s.querySelector('.tbl-me') ? s.querySelector('.tbl-me').textContent.trim() : null
    })),
    seated: seats.filter(s => s.classList.contains('is-seated')).length,
    empties: seats.filter(s => s.classList.contains('is-empty')).length,
    docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth,
    tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top), viewH: innerHeight,
    sheet: !!document.querySelector('.sheet'), modal: !!document.querySelector('.cafe-modal')
  };
}"""

STATS_JS = r"""() => {
  const sh = document.querySelector('.sheet');
  const passInput = document.getElementById('statsPassInput');
  return {
    sheet: !!sh, txt: sh ? sh.textContent.replace(/\s+/g, ' ').trim() : '',
    h3: sh && sh.querySelector('h3') ? sh.querySelector('h3').textContent.trim() : null,
    passInput: passInput ? { type: passInput.type, inputmode: passInput.getAttribute('inputmode'), maxlength: passInput.maxLength } : null,
    confirmBtn: sh && sh.querySelector('[data-action="submitStatsPass"]') ? sh.querySelector('[data-action="submitStatsPass"]').textContent.trim() : null,
    today: document.getElementById('stToday') ? document.getElementById('stToday').textContent : null,
    total: document.getElementById('stTotal') ? document.getElementById('stTotal').textContent : null,
    install: document.getElementById('stInstall') ? document.getElementById('stInstall').textContent : null,
    excludeToggle: document.getElementById('stExclude') ? document.getElementById('stExclude').checked : null,
    sw: document.documentElement.scrollWidth
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://jisun0914-dotcom.github.io/tiny-me/")
    ap.add_argument("--local", action="store_true", help="로컬 tinyme 폴더를 HTTP로 띄워 검증")
    args = ap.parse_args()
    srv = None
    base_root = args.base
    if args.local:
        srv, base_root = start_local()
    base = base_root.rstrip("/") + "/?v=" + VERSION
    SHOTS.mkdir(parents=True, exist_ok=True)

    def make_png(w, h, rgb):
        raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
        def chunk(t, d):
            return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

    IMG_DARK = SHOTS / "test-dark-640x480.png"
    for _pth, _rgb in ((IMG_DARK, (14, 20, 30)),):
        _pth.write_bytes(make_png(640, 480, _rgb))
    results = []
    js_errors = []
    audio_resps = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:220]) if detail != "" and not ok else ""))

    def shot(page, name, full=False):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(320)
        page.screenshot(path=str(SHOTS / name), full_page=full)

    def swipe(page, x1, y1, x2, y2, steps=6):
        cdp = page.context.new_cdp_session(page)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x1, "y": y1, "id": 1}]})
        for i in range(1, steps + 1):
            t = i / steps
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x1 + (x2 - x1) * t, "y": y1 + (y2 - y1) * t, "id": 1}]})
            page.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_timeout(520)
        cdp.detach()

    def intersects(a, b):
        return bool(a and b and not (a["right"] <= b["left"] or a["left"] >= b["right"] or a["bottom"] <= b["top"] or a["top"] >= b["bottom"]))

    def new_ctx(browser, clock, vw=360, vh=780, api=None, tag="", abacus=None, ua=None, init_script=None, goto=True, url=None):
        kw = dict(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True,
                  locale="ko-KR", timezone_id="Asia/Seoul")
        if ua:
            kw["user_agent"] = ua
        ctx = browser.new_context(**kw)
        if init_script:
            ctx.add_init_script(init_script)
        else:
            ctx.add_init_script(NATIVE_INIT)
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if m.type == "error" else None))
        page.on("response", lambda r: audio_resps.append({"tag": tag, "url": r.url.split("/")[-1], "status": r.status, "ct": r.headers.get("content-type", "")}) if "/audio/" in r.url else None)
        page.on("requestfailed", lambda r: audio_resps.append({"tag": tag, "url": r.url.split("/")[-1], "status": "FAILED", "ct": ""}) if "/audio/" in r.url else None)
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        if api is None:
            api = MockAPI([], fail=False)
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        if abacus is None:
            abacus = MockAbacus()
        # 모든 abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 — 실제 카운터로 절대 나가지 않음
        page.route("**/abacus.jasoncameron.dev/**", abacus.handle)
        if clock is not None:
            page.clock.install(time=clock)
        if goto:
            page.goto(url or base, wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob", timeout=9000)
            page.wait_for_timeout(220)
        return ctx, page, api, abacus

    def onboard(page, purpose="커피한잔"):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(200)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(260)
        page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def open_settings(page):
        page.locator('[data-action="openSettings"]').click()
        page.wait_for_timeout(360)

    def open_wake(page):
        page.locator('[data-action="openWakeMission"]').click()
        page.wait_for_selector(".sheet .wake-reward", timeout=4000)
        page.wait_for_timeout(340)

    def cam_snap(page):
        page.locator('.sheet [data-action="wakeCameraOpen"]').click()
        page.wait_for_selector("#wakeCamVideo", timeout=6000)
        page.wait_for_timeout(700)
        page.locator(".wake-cam-snap").click()
        page.wait_for_selector(".wake-prev img", timeout=9000)
        page.wait_for_timeout(420)

    def state(page):
        return page.evaluate("""() => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1') || '{}');
          const h = (s.habits || [])[0] || {};
          const keys = Object.keys(h.logs || {}).sort();
          const k = keys[keys.length - 1] || null;
          const l = k ? h.logs[k] : null;
          const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}');
          const cs = t.checkins || [];
          return {
            key: k, status: l && l.status, photo: l && typeof l.photo === 'string' ? l.photo.slice(0, 23) : '', photoLen: l && l.photo ? l.photo.length : 0,
            mission: l && l.mission, level: l && l.level,
            checkins: cs.length, c0: cs[0] ? { stamped: cs[0].stamped, msg: cs[0].message, pl: (cs[0].photo || '').length, photoHead: (cs[0].photo || '').slice(0, 23) } : null,
            alarm: localStorage.getItem('tinyme.alarm.v1')
          };
        }""")

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 설정 → 기상송 5곡 (360×780) =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="A:")
            onboard(page)
            open_settings(page)
            al = page.evaluate(ALARM_JS)
            check("A1 설정 '기상송' 섹션 — '모임'(닉네임 변경) 바로 아래 · 6곡(acoustic·energetic·instrumental·comic·hiphop·classic) 각각 곡명·한 줄 설명·미리듣기 버튼 · 기본 선택 acoustic 1개 · 알람 사용 기본 ON · 가로 넘침 0",
                  al and al["hasSec"] and al["nickBeforeSec"] and [r["id"] for r in al["rows"]] == SOUND_IDS
                  and all(r["name"] and r["desc"] and r["play"] == "▶ 미리듣기" and r["role"] == "radio" for r in al["rows"])
                  and [r["on"] for r in al["rows"]] == [True, False, False, False, False, False]
                  and [r["checked"] for r in al["rows"]] == ["true", "false", "false", "false", "false", "false"]
                  and al["rows"][5]["name"] == "은은한 모닝 클래식" and "피아노" in al["rows"][5]["desc"] and "48초" in al["rows"][5]["desc"]
                  and al["toggle"] is not None and al["toggle"]["checked"] is True and al["toggle"]["aria"] == "알람 사용"
                  and al["statsInLast"] and al["sw"] <= 360,
                  [al and [r["id"] for r in al["rows"]], al and [r["on"] for r in al["rows"]], al and al["toggle"], al and al["titleOrder"]])
            nt = al["notice"] if al else None
            check("A1b 알람 스위치 바로 아래 안내 캡션 — '💡 사진을 찍어 인증하기 전까지 알람이 꺼지지 않아요.' · 알람 카드 안·토글 행 다음·곡 목록 위 · 따뜻한 크림 배경(#FFF7E6)·굵은 갈색 글씨로 눈에 띔",
                  nt and nt["txt"].startswith("💡") and nt["txt"].replace("💡", "").strip() == "사진을 찍어 인증하기 전까지 알람이 꺼지지 않아요." and nt["icon"]
                  and nt["inCard"] and nt["afterToggle"] and nt["beforeList"]
                  and nt["rect"]["top"] >= al["toggle"]["rowRect"]["bottom"] - 1 and nt["rect"]["bottom"] <= al["rows"][0]["rect"]["top"] + 1
                  and nt["bg"] == "rgb(255, 247, 230)" and nt["color"] == "rgb(124, 90, 23)" and nt["weight"] == "700"
                  and nt["rect"]["h"] >= 30 and al["rows"][0]["descLines"] == 1,
                  [nt, al and al["toggle"]])
            check("A2 6곡 모두 한 줄 설명이 한 줄로 들어감 — 각 descLines 1 · 미리듣기 버튼 곡 줄 안(겹침 0) · 섹션 안내 한 줄",
                  al and all(r["descLines"] == 1 for r in al["rows"])
                  and all(r["playRect"] and r["playRect"]["right"] <= r["rect"]["right"] and r["playRect"]["left"] >= r["rect"]["left"] for r in al["rows"])
                  and al["note"] and "v1.7.0" in al["note"],
                  al and [(r["descLines"], r["playRect"]) for r in al["rows"]])
            shot(page, "01-settings-alarm-6songs-360.png", full=True)
            # A3 미리듣기 ▶
            audio_resps.clear()
            page.locator('.alarm-play[data-sound="acoustic"]').click()
            page.wait_for_timeout(900)
            al2 = page.evaluate(ALARM_JS)
            a_ac = [x for x in audio_resps if "v1-acoustic" in x["url"]]
            check("A3 미리듣기 ▶ 탭 → acoustic 곡(audio/morning-tree-alarm-v1-acoustic.mp3) 요청 200(audio) · 그 버튼만 '■ 정지'·is-playing·aria-pressed=true · 나머지 4곡은 '▶ 미리듣기'",
                  al2 and [r["playing"] for r in al2["rows"]] == [True, False, False, False, False, False]
                  and al2["rows"][0]["play"] == "■ 정지" and al2["rows"][0]["pressed"] == "true"
                  and all(r["play"] == "▶ 미리듣기" and r["pressed"] == "false" for r in al2["rows"][1:])
                  and any(x["status"] in (200, 206) and "audio" in (x["ct"] or "") for x in a_ac),
                  [al2 and [(r["play"], r["playing"]) for r in al2["rows"]], audio_resps[-3:]])
            shot(page, "02-alarm-preview-playing-360.png", full=True)
            # A4 다른 곡 탭 → 이전 정지
            audio_resps.clear()
            page.locator('.alarm-play[data-sound="comic"]').click()
            page.wait_for_timeout(900)
            al3 = page.evaluate(ALARM_JS)
            a_co = [x for x in audio_resps if "v4-comic" in x["url"]]
            check("A4 재생 중 다른 곡(comic) ▶ 탭 → acoustic 정지('▶ 미리듣기'·is-playing 0) · comic만 '■ 정지' · comic 요청 200 · 한 번에 한 곡만 재생",
                  al3 and [r["playing"] for r in al3["rows"]] == [False, False, False, True, False, False]
                  and al3["rows"][0]["play"] == "▶ 미리듣기" and al3["rows"][3]["play"] == "■ 정지"
                  and any(x["status"] in (200, 206) and "audio" in (x["ct"] or "") for x in a_co),
                  [al3 and [(r["play"], r["playing"]) for r in al3["rows"]], audio_resps[-3:]])
            # A5 재생 중인 곡 다시 탭 → 정지
            page.locator('.alarm-play[data-sound="comic"]').click()
            page.wait_for_timeout(420)
            al4 = page.evaluate(ALARM_JS)
            check("A5 재생 중인 곡(comic)을 다시 탭 → 정지 — 6곡 모두 '▶ 미리듣기' · is-playing 0 · aria-pressed=false",
                  al4 and all(r["play"] == "▶ 미리듣기" and (not r["playing"]) and r["pressed"] == "false" for r in al4["rows"]),
                  al4 and [(r["play"], r["playing"]) for r in al4["rows"]])
            # A6 재생 중 설정 닫기 → 다시 열면 정지 상태
            page.locator('.alarm-play[data-sound="energetic"]').click()
            page.wait_for_timeout(700)
            al5a = page.evaluate(ALARM_JS)
            page.locator('[data-action="closeSettings"]').click()
            page.wait_for_timeout(420)
            open_settings(page)
            al5b = page.evaluate(ALARM_JS)
            check("A6 재생 중 설정 ✕ 닫기 → 다시 열면 모두 '▶ 미리듣기'(정지) — 닫을 때 재생이 멈춤",
                  al5a and al5a["rows"][1]["playing"] and al5b and all(r["play"] == "▶ 미리듣기" and not r["playing"] for r in al5b["rows"]),
                  [al5a and al5a["rows"][1]["playing"], al5b and al5b["rows"][1]["play"]])
            # A7 재생 중 다른 시트(닉네임 변경) 열기 → 정지
            page.locator('.alarm-play[data-sound="instrumental"]').click()
            page.wait_for_timeout(700)
            al6a = page.evaluate(ALARM_JS)
            page.locator('[data-action="openNickEdit"]').click()
            page.wait_for_timeout(460)
            play_after_sheet = page.evaluate("() => Array.from(document.querySelectorAll('.alarm-play')).map(b => b.className + '|' + b.textContent.trim())")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(420)
            check("A7 재생 중 '닉네임 변경' 시트를 열면 미리듣기 정지 — 시트 뒤 버튼 모두 '▶ 미리듣기'·is-playing 0",
                  al6a and al6a["rows"][2]["playing"] and all(x == "alarm-play|▶ 미리듣기" for x in play_after_sheet),
                  [al6a and al6a["rows"][2]["playing"], play_after_sheet])
            # A8 곡 선택 → 저장 · 새로고침 유지
            page.locator('.alarm-pick[data-sound="hiphop"]').click()
            page.wait_for_timeout(360)
            al7 = page.evaluate(ALARM_JS)
            st7 = state(page)
            toast_txt = page.evaluate("() => document.getElementById('toast').textContent.trim()")
            check("A8 '힙합 모닝 랩' 선택 → is-on·aria-checked 이동 · tinyme.alarm.v1 {enabled:true, soundId:'hiphop'} · 안내 토스트",
                  al7 and [r["on"] for r in al7["rows"]] == [False, False, False, False, True, False]
                  and [r["checked"] for r in al7["rows"]] == ["false", "false", "false", "false", "true", "false"]
                  and st7["alarm"] == '{"enabled":true,"soundId":"hiphop"}' and "힙합 모닝 랩" in toast_txt,
                  [al7 and [r["on"] for r in al7["rows"]], st7["alarm"], toast_txt])
            shot(page, "03-alarm-picked-hiphop-360.png", full=True)
            # A9 알람 사용 토글 끄기
            page.locator("#setAlarmEnabled").uncheck(force=True)
            page.wait_for_timeout(360)
            al8 = page.evaluate(ALARM_JS)
            st8 = state(page)
            toast8 = page.evaluate("() => document.getElementById('toast').textContent.trim()")
            check("A9 '알람 사용' 토글 끄기 → tinyme.alarm.v1 enabled=false · 곡 선택(hiphop) 유지 · 토스트 '알람을 껐어요.'",
                  al8 and al8["toggle"]["checked"] is False and st8["alarm"] == '{"enabled":false,"soundId":"hiphop"}' and toast8 == "알람을 껐어요.",
                  [al8 and al8["toggle"], st8["alarm"], toast8])
            # 새로고침 후 유지 → 다시 켜기
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(360)
            open_settings(page)
            al9 = page.evaluate(ALARM_JS)
            check("A10 새로고침 후에도 기상송 설정 유지 — 알람 사용 꺼짐 · '힙합 모닝 랩' 선택 그대로",
                  al9 and al9["toggle"]["checked"] is False and [r["on"] for r in al9["rows"]] == [False, False, False, False, True, False],
                  [al9 and al9["toggle"], al9 and [r["on"] for r in al9["rows"]]])
            page.locator("#setAlarmEnabled").check(force=True)
            page.wait_for_timeout(360)
            al10 = page.evaluate(ALARM_JS)
            st10 = state(page)
            check("A11 '알람 사용' 다시 켜기 → enabled=true · 새로고침 없이 즉시 저장",
                  al10 and al10["toggle"]["checked"] is True and st10["alarm"] == '{"enabled":true,"soundId":"hiphop"}',
                  [al10 and al10["toggle"], st10["alarm"]])
            # A11b classic(은은한 모닝 클래식) 미리듣기 · 선택 · 브리지
            audio_resps.clear()
            page.locator('.alarm-play[data-sound="classic"]').click()
            page.wait_for_timeout(900)
            al12 = page.evaluate(ALARM_JS)
            a_cl = [x for x in audio_resps if "v7-classic" in x["url"]]
            check("A11b '은은한 모닝 클래식'(classic) 미리듣기 ▶ → audio/morning-tree-alarm-v7-classic-v2.mp3 요청 200(audio) · classic만 '■ 정지'·is-playing · 나머지 5곡 정지",
                  al12 and [r["playing"] for r in al12["rows"]] == [False, False, False, False, False, True]
                  and al12["rows"][5]["play"] == "■ 정지" and al12["rows"][5]["pressed"] == "true"
                  and any(x["status"] in (200, 206) and "audio" in (x["ct"] or "") for x in a_cl),
                  [al12 and [(r["id"], r["play"], r["playing"]) for r in al12["rows"]], audio_resps[-3:]])
            page.locator('.alarm-pick[data-sound="classic"]').click()
            page.wait_for_timeout(360)
            al13 = page.evaluate(ALARM_JS)
            st13 = state(page)
            nat13 = page.evaluate("() => window.__native.filter(x => x.fn === 'syncAlarmConfig').slice(-1)")
            cfg13 = json.loads(nat13[0]["arg"]) if nat13 else None
            toast13 = page.evaluate("() => document.getElementById('toast').textContent.trim()")
            check("A11c '은은한 모닝 클래식' 선택 → is-on·aria-checked 이동 · tinyme.alarm.v1 soundId 'classic' · syncAlarmConfig {enabled:true, soundId:'classic', targetTime:'6:50', wakeWindowMin:10} · 안내 토스트",
                  al13 and [r["on"] for r in al13["rows"]] == [False, False, False, False, False, True]
                  and [r["checked"] for r in al13["rows"]] == ["false", "false", "false", "false", "false", "true"]
                  and st13["alarm"] == '{"enabled":true,"soundId":"classic"}'
                  and cfg13 == {"enabled": True, "soundId": "classic", "targetTime": "6:50", "wakeWindowMin": 10}
                  and "은은한 모닝 클래식" in toast13,
                  [al13 and [r["on"] for r in al13["rows"]], st13["alarm"], cfg13, toast13])
            shot(page, "05b-alarm-classic-selected-360.png", full=True)
            ctx.close()

            # A12 오디오 5곡 배치 · sw.js · 390×844
            audio_codes = []
            for fn in AUDIO_FILES:
                try:
                    req = urllib.request.Request(base_root.rstrip("/") + "/audio/" + fn, method="GET")
                    with urllib.request.urlopen(req, timeout=25) as r:
                        body = r.read()
                        audio_codes.append((fn, r.status, r.headers.get("content-type", ""), len(body)))
                except Exception as e:
                    audio_codes.append((fn, "ERR:" + str(e)[:60], "", 0))
            try:
                sw_txt = urllib.request.urlopen(base_root.rstrip("/") + "/sw.js", timeout=20).read().decode("utf-8", "replace")
            except Exception as e:
                sw_txt = ""
            assets_block = sw_txt.split("var ASSETS = [")[1].split("];")[0] if "var ASSETS = [" in sw_txt else ""
            check("A12 기상송 6곡 MP3 정적 서빙 — audio/morning-tree-alarm-v{1..5}-*.mp3 · v7-classic 모두 200 · audio/mpeg · 1MB 내외 · sw.js 캐시 habitgarden-20261228-66 · 프리캐시(ASSETS)에 audio 없음",
                  len(audio_codes) == 6 and all(c[1] == 200 and "audio" in (c[2] or "") and c[3] > 900000 for c in audio_codes)
                  and "habitgarden-20261228-66" in sw_txt and assets_block and ".mp3" not in assets_block and "audio" not in assets_block,
                  [audio_codes, "habitgarden-20261228-66" in sw_txt, ".mp3" in assets_block])

            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, tag="A390:")
            onboard(page)
            open_settings(page)
            al390 = page.evaluate(ALARM_JS)
            check("A13 390×844 — 기상송 6곡 모두 표시 · 한 줄 설명 유지 · 가로 넘침 0 · 미리듣기 버튼 곡 줄 안",
                  al390 and al390["hasSec"] and len(al390["rows"]) == 6 and al390["sw"] <= 390
                  and all(r["descLines"] == 1 and r["playRect"]["right"] <= 390 for r in al390["rows"]),
                  [al390 and len(al390["rows"]), al390 and al390["sw"], al390 and [r["descLines"] for r in al390["rows"]]])
            shot(page, "04-settings-alarm-390.png", full=True)
            ctx.close()

            # ================= B. Android 브리지 (HabitTreeNative 모의) =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="B:", init_script=NATIVE_INIT)
            onboard(page)
            page.wait_for_timeout(300)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            nat = page.evaluate("() => window.__native")
            cfg_load = [x for x in nat if x["fn"] == "syncAlarmConfig"]
            st_load = [x for x in nat if x["fn"] == "syncState"]
            last_cfg = json.loads(cfg_load[-1]["arg"]) if cfg_load else None
            check("B1 앱 로드(습관 있는 상태) → HabitTreeNative.syncAlarmConfig(JSON) 호출 — {enabled:true, soundId:'acoustic', targetTime:'6:50', wakeWindowMin:10} · 기존 syncState도 그대로 호출",
                  last_cfg == {"enabled": True, "soundId": "acoustic", "targetTime": "6:50", "wakeWindowMin": 10} and len(st_load) >= 1,
                  [last_cfg, len(cfg_load), len(st_load)])
            open_settings(page)
            page.locator('.alarm-pick[data-sound="comic"]').click()
            page.wait_for_timeout(300)
            nat2 = page.evaluate("() => window.__native")
            c1 = json.loads([x for x in nat2 if x["fn"] == "syncAlarmConfig"][-1]["arg"])
            page.locator("#setAlarmEnabled").uncheck(force=True)
            page.wait_for_timeout(300)
            nat3 = page.evaluate("() => window.__native")
            c2 = json.loads([x for x in nat3 if x["fn"] == "syncAlarmConfig"][-1]["arg"])
            check("B2 설정에서 곡 선택·알람 사용 변경 즉시 syncAlarmConfig 호출 — comic → enabled:false 반영 · targetTime '6:50' · wakeWindowMin 10",
                  c1 == {"enabled": True, "soundId": "comic", "targetTime": "6:50", "wakeWindowMin": 10}
                  and c2 == {"enabled": False, "soundId": "comic", "targetTime": "6:50", "wakeWindowMin": 10},
                  [c1, c2])
            ctx.close()

            # B3 구버전 앱(v1.6.0: syncState·consumePendingCheckin만) — 브리지 없어도 오류 0
            err_before = len(js_errors)
            ctx, page, api, ab = new_ctx(browser, dt(8, 5, 20), tag="Bold:", init_script=OLD_APP_INIT)
            onboard(page)
            open_settings(page)
            page.locator('.alarm-pick[data-sound="energetic"]').click()
            page.wait_for_timeout(260)
            page.locator("#setAlarmEnabled").uncheck(force=True)
            page.wait_for_timeout(260)
            page.locator('[data-action="closeSettings"]').click()
            page.wait_for_timeout(320)
            open_wake(page)
            cam_snap(page)
            page.locator('[data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(600)
            check("B3 구버전 앱(syncAlarmConfig·stopAlarm 없는 v1.6.0 브리지) — 설정 변경·찰칵·저장에도 JS 오류 0 · 시간 외 기록 정상 저장",
                  len(js_errors) == err_before and state(page)["status"] == "offtime",
                  [js_errors[err_before:], state(page)["status"]])
            ctx.close()

            # ================= C. 상시 카메라 기상 인증 =================
            # C1~C7 시간 밖(08:05) — 카메라·찰칵·시간 외 기록
            ctx, page, api, ab = new_ctx(browser, dt(8, 5, 20), api=MockAPI([]), tag="Cout:", init_script=CAM_INIT)
            onboard(page)
            open_wake(page)
            ws0 = page.evaluate(WAKESHEET_JS)
            check("C1 시간 밖(08:05) '기상 인증하기' → 잠금·연습 없이 실제 보상 사진 찍기 시트 — '📷 보상 사진 찍기' 버튼 · '6:40~7:00에 열려요' 잠금 0 · '연습으로 찍어 보기' 0 · 시트에 '연습' 문구 0",
                  ws0 and ws0["h3"] == "보상 사진 찍기" and ws0["shotBtn"] and "보상 사진 찍기" in ws0["shotBtn"]["txt"]
                  and ws0["shotBtn"]["action"] == "wakeCameraOpen" and ws0["lockedBtn"] is None and ws0["practiceLink"] is None
                  and ws0["practiceTxt"] is False and ws0["kicker"] == "기상 인증 · 6:40~7:00" and ws0["reward"] == "커피한잔",
                  [ws0 and ws0["shotBtn"], ws0 and ws0["lockedBtn"], ws0 and ws0["practiceLink"], ws0 and ws0["kicker"]])
            shot(page, "05-wake-sheet-outside-window-360.png")
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            ws1 = page.evaluate(WAKESHEET_JS)
            cj1 = page.evaluate(CAM_JS)
            check("C2 시간 밖 라이브 카메라 뷰 — #wakeCamVideo 영상(live) · 찰칵 버튼 · 안내 '지금은 기상 시각(6:40~7:00) 밖이에요...' · '연습' 0 · ✕ 1개",
                  ws1 and ws1["cam"] and cj1["videoW"] > 0 and cj1["tracks"] == ["live"]
                  and ws1["camSnap"] and "찰칵" in ws1["camSnap"]
                  and ws1["camNote"] == "지금은 기상 시각(6:40~7:00) 밖이에요. 찍은 사진은 본인 기록에만 남아요."
                  and ws1["practiceTxt"] is False and ws1["closeBtns"] == 1 and ws1["lockedBtn"] is None,
                  [cj1, ws1 and ws1["camNote"], ws1 and ws1["practiceTxt"]])
            shot(page, "06-live-cam-outside-window-360.png")
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(460)
            ws2 = page.evaluate(WAKESHEET_JS)
            check("C3 시간 밖 찰칵 → 미리보기 — '기록 저장하기' 버튼 · '기상 시각(6:40~7:00) 밖이에요 · 저장하면 본인 기록에만 남아요.' · '연습' 배지·문구 0 · 캡션 '2026.12.28 08:05' · '기상 인증 완료' 0",
                  ws2 and ws2["prevImg"] and ws2["doneBtn"] == "기록 저장하기" and (not ws2["prevBadge"]) and ws2["practiceTxt"] is False
                  and ws2["offNote"] == "기상 시각(6:40~7:00) 밖이에요 · 저장하면 본인 기록에만 남아요."
                  and ws2["prevCap"] == "2026.12.28 08:05" and "기상 인증 완료" not in ws2["txt"] and ws2["retake"] == "사진 다시 찍기"
                  and ws2["closeBtns"] == 1 and ws2["sw"] <= 360,
                  [ws2 and ws2["doneBtn"], ws2 and ws2["offNote"], ws2 and ws2["prevBadge"], ws2 and ws2["prevCap"], ws2 and ws2["txt"][:120]])
            shot(page, "07-wake-preview-outside-window-360.png")
            # Canvas 스탬프(시간 외 사진도 로고 + 날짜·시간만, '연습' 배지 없음)
            page.set_input_files("#wakeCaptureRetake", str(IMG_DARK))
            page.wait_for_timeout(1500)
            px = page.evaluate(WM_PIX_JS)
            check("C4 Canvas 스탬프(시간 외 사진) — 우상단 '아침나무' 로고 밝은 픽셀(>140) ≥200 · 왼쪽 위 0 · 좌하단 날짜·시간만(≥500) · 보조 라벨 자리 0 · 우하단 '연습' 배지 0",
                  px and px["jpeg"] and px["w"] == 640 and px["h"] == 480
                  and px["topRight"]["bright"] >= 200 and px["topLeft"]["bright"] == 0
                  and px["botLeft"]["bright"] >= 500 and px["subBand"]["bright"] == 0 and px["botRight"]["bright"] == 0,
                  px and [px["topRight"]["bright"], px["topLeft"]["bright"], px["botLeft"]["bright"], px["subBand"]["bright"], px["botRight"]["bright"]])
            # C5 저장 → 시간 외 기록
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(700)
            td1 = page.evaluate(TODAY_JS)
            st1 = state(page)
            check("C5 '기록 저장하기' → 오늘 카드 '시간 외 기상 기록' + '기상 시각(6:40~7:00) 밖이라 본인 기록에만 남겼어요' · 토스트 동일 · 66칸 도장 is-done 0 · 0/66 · '기상 인증하기' 버튼 유지",
                  td1 and td1["rpOff"] and "시간 외 기상 기록" in (td1["rp"] or "")
                  and "기상 시각(6:40~7:00) 밖이라 본인 기록에만 남겼어요" in (td1["rp"] or "")
                  and td1["toastOn"] and td1["toast"] == "기상 시각(6:40~7:00) 밖이라 본인 기록에만 남겼어요"
                  and td1["cells"] == 66 and td1["done"] == 0 and "0 / 66일" in td1["cardTxt"]
                  and td1["actions"] == ["기상 인증하기"] and (not td1["rpDone"]),
                  [td1 and td1["rp"], td1 and td1["toast"], td1 and td1["done"], td1 and td1["actions"]])
            check("C6 시간 외 기록 저장값 — log.status='offtime' · 본인 기록 사진(data:image/jpeg) 저장 · 모임 checkins 0 · habit_group_cheers POST 0 · mission reward_photo",
                  st1["status"] == "offtime" and st1["photo"].startswith("data:image/jpeg") and st1["photoLen"] > 5000
                  and st1["checkins"] == 0 and len(api.cheer_posts) == 0 and st1["mission"] == "reward_photo",
                  [st1, len(api.cheer_posts)])
            shot(page, "08-today-offtime-record-360.png")
            # C7 새로고침 유지 · 모임 빈 테이블
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(380)
            td2 = page.evaluate(TODAY_JS)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(900)
            th0 = page.evaluate(TEAM_JS)
            check("C7 새로고침 후에도 시간 외 기록 유지(도장 0 · 문구 그대로) · 모임 탭은 빈 테이블(폴라로이드 0 · 빈 커피잔 1) — 모임에 올라가지 않음",
                  td2 and td2["rpOff"] and td2["done"] == 0 and "시간 외 기상 기록" in (td2["rp"] or "")
                  and th0["seated"] == 0 and th0["empties"] == 1 and th0["count"] == "빈 테이블",
                  [td2 and td2["rp"], th0 and th0["seated"], th0 and th0["count"]])
            ctx.close()

            # C8~C9 시간 안(06:48) — 성공 인증
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="Cin:", init_script=CAM_INIT)
            onboard(page)
            open_wake(page)
            ws3 = page.evaluate(WAKESHEET_JS)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            ws4 = page.evaluate(WAKESHEET_JS)
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(460)
            ws5 = page.evaluate(WAKESHEET_JS)
            check("C8 시간 안(06:48) — 시트 바로 촬영 가능 · 카메라 안내 '촬영 시각이 사진 아래에 자동으로 찍혀요.' · 찰칵 미리보기는 '기상 인증 완료' 버튼(기록 저장하기 0) · 캡션 '2026.12.28 06:48' · '연습' 0",
                  ws3 and ws3["shotBtn"] and ws3["lockedBtn"] is None
                  and ws4 and ws4["camNote"] == "촬영 시각이 사진 아래에 자동으로 찍혀요."
                  and ws5 and ws5["prevImg"] and ws5["doneBtn"] == "기상 인증 완료" and ws5["prevCap"] == "2026.12.28 06:48"
                  and ws5["practiceTxt"] is False and ws5["offNote"] is None and ws5["retake"] == "사진 다시 찍기",
                  [ws3 and ws3["shotBtn"], ws4 and ws4["camNote"], ws5 and [ws5["doneBtn"], ws5["prevCap"], ws5["offNote"]]])
            shot(page, "09-wake-preview-in-window-360.png")
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_selector(".gift-card", timeout=6000)
            page.wait_for_timeout(1100)
            page.locator(".gift-ok").click()
            page.wait_for_timeout(650)
            td3 = page.evaluate(TODAY_JS)
            st3 = state(page)
            check("C9 '기상 인증 완료' → 선물상자 → 카드 '오늘도 해냈어요!' · 66칸 중 1칸 도장 · 1 / 66일 · log.status='done'",
                  td3 and td3["rpDone"] and "오늘도 해냈어요!" in (td3["rp"] or "") and td3["done"] == 1 and "1 / 66일" in td3["cardTxt"]
                  and st3["status"] == "done" and st3["photoLen"] == 0,
                  [td3 and td3["rp"], td3 and td3["done"], st3])
            check("C10 성공 인증 → 모임 인증에 등록 — checkins 1 · stamped=1 · message '기상 인증 · 06:48 · 커피한잔' · photo data:image/jpeg >5000 · habit_group_cheers POST 1회",
                  st3["checkins"] == 1 and st3["c0"] and st3["c0"]["stamped"] == 1 and st3["c0"]["msg"] == "기상 인증 · 06:48 · 커피한잔"
                  and st3["c0"]["photoHead"].startswith("data:image/jpeg") and st3["c0"]["pl"] > 5000 and len(api.cheer_posts) == 1,
                  [st3["c0"], len(api.cheer_posts)])
            shot(page, "10-today-success-360.png")
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            th1 = page.evaluate(TEAM_JS)
            s0 = th1["seats"][0] if th1["seats"] else None
            check("C11 모임 테이블에 내 폴라로이드 — 사진(.cafe-photo) · '나' 라벨 · 우상단 '아침나무' 로고(data-stamped=1) · 빈 커피잔은 우하단 1개",
                  s0 and s0["isSeated"] and s0["isMine"] and s0["hasPhoto"] and s0["me"] == "나"
                  and s0["wm"] and s0["wm"]["text"] == "아침나무" and s0["wm"]["inTopRight"] and s0["wm"]["stamped"] == "1"
                  and th1["empties"] == 1 and th1["seats"][-1]["inCupZone"],
                  [s0, th1 and th1["empties"]])
            shot(page, "11-group-my-polaroid-360.png")
            ctx.close()

            # C12 시간 밖 기록 후 → 시간 안으로 다시 찍으면 성공 (같은 페이지에서 시계 이동)
            ctx, page, api, ab = new_ctx(browser, dt(8, 5, 20), api=MockAPI([]), tag="Cswitch:", init_script=CAM_INIT)
            onboard(page)
            open_wake(page)
            cam_snap(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(600)
            td_off = page.evaluate(TODAY_JS)
            st_off = state(page)
            page.clock.set_system_time(dt(6, 48, 20))
            open_wake(page)
            cam_snap(page)
            ws_in = page.evaluate(WAKESHEET_JS)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_selector(".gift-card", timeout=6000)
            page.wait_for_timeout(1000)
            page.locator(".gift-ok").click()
            page.wait_for_timeout(600)
            td_on = page.evaluate(TODAY_JS)
            st_on = state(page)
            check("C12 시간 밖 기록(08:05·offtime·도장 0) 뒤 시간 안(06:48)에 다시 찍으면 '기상 인증 완료'로 성공 — 도장 1칸 · log 'done' · checkins 1 · habit_group_cheers POST 1회",
                  td_off["rpOff"] and st_off["status"] == "offtime" and st_off["checkins"] == 0
                  and ws_in and ws_in["doneBtn"] == "기상 인증 완료"
                  and td_on["rpDone"] and td_on["done"] == 1 and st_on["status"] == "done" and st_on["photoLen"] == 0
                  and st_on["checkins"] == 1 and len(api.cheer_posts) == 1,
                  [st_off["status"], ws_in and ws_in["doneBtn"], td_on and td_on["rp"], st_on, len(api.cheer_posts)])
            ctx.close()

            # C13 이미 성공한 뒤 시간 밖에서 다시 찍어 저장해도 성공 유지
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="Ckeep:", init_script=CAM_INIT)
            onboard(page)
            open_wake(page)
            cam_snap(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_selector(".gift-card", timeout=6000)
            page.wait_for_timeout(1000)
            page.locator(".gift-ok").click()
            page.wait_for_timeout(600)
            page.clock.set_system_time(dt(8, 5, 20))
            # 성공 후에는 오늘 카드에 '기상 인증하기' 버튼이 없어서 알람·위젯 딥링크(#verify)로 시트를 엽니다.
            page.evaluate("() => { location.hash = 'verify'; }")
            page.wait_for_selector(".sheet .wake-reward", timeout=5000)
            page.wait_for_timeout(420)
            cam_snap(page)
            ws_after = page.evaluate(WAKESHEET_JS)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(650)
            td_keep = page.evaluate(TODAY_JS)
            st_keep = state(page)
            check("C13 이미 성공한 날(06:48 성공) 시간 밖(08:05)에서 다시 찍으면 미리보기는 '기록 저장하기' · 저장해도 '오늘은 이미 기상 인증을 마쳤어요.' — 성공 기록·도장 1칸·checkins 1 그대로",
                  ws_after and ws_after["doneBtn"] == "기록 저장하기"
                  and td_keep and td_keep["rpDone"] and "오늘도 해냈어요!" in (td_keep["rp"] or "") and td_keep["done"] == 1
                  and td_keep["toast"] == "오늘은 이미 기상 인증을 마쳤어요."
                  and st_keep["status"] == "done" and st_keep["checkins"] == 1 and len(api.cheer_posts) == 1,
                  [ws_after and ws_after["doneBtn"], td_keep and td_keep["toast"], td_keep and td_keep["rp"], st_keep["status"]])
            ctx.close()

            # C14 카메라 거부 + 시간 밖 → 파일 입력(capture=environment) 폴백 → 저장 → 시간 외 기록
            ctx, page, api, ab = new_ctx(browser, dt(8, 5, 20), api=MockAPI([]), tag="Cfall:", init_script=NO_CAM_INIT)
            onboard(page)
            open_wake(page)
            ws_f0 = page.evaluate(WAKESHEET_JS)
            page.evaluate("() => { try { navigator.mediaDevices.getUserMedia = function () { return Promise.reject(new Error('denied')); }; } catch (e) {} }")
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_timeout(700)
            ws_f1 = page.evaluate(WAKESHEET_JS)
            page.set_input_files("#wakeCapture", str(IMG_DARK))
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(420)
            ws_f2 = page.evaluate(WAKESHEET_JS)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(650)
            td_f = page.evaluate(TODAY_JS)
            st_f = state(page)
            check("C14 카메라를 열 수 없는 기기 + 시간 밖(08:05) — 파일 입력(label · capture='environment') 폴백도 잠금 없이 열림 → 저장은 시간 외 기록(도장 0 · '본인 기록에만 남겼어요')",
                  ws_f0 and ws_f0["shotBtn"] and ws_f0["lockedBtn"] is None
                  and ws_f1 and ws_f1["shotBtn"] and ws_f1["shotBtn"]["tag"] == "LABEL"
                  and any(f["id"] == "wakeCapture" and f["capture"] == "environment" and f["inLabel"] for f in ws_f1["fileInputs"])
                  and ws_f2 and ws_f2["prevImg"] and ws_f2["doneBtn"] == "기록 저장하기"
                  and td_f and td_f["rpOff"] and td_f["done"] == 0 and st_f["status"] == "offtime" and st_f["checkins"] == 0,
                  [ws_f1 and ws_f1["shotBtn"], ws_f1 and ws_f1["fileInputs"], ws_f2 and ws_f2["doneBtn"], st_f["status"]])
            ctx.close()

            # C15 390×844 시간 밖 — 라이브 카메라·미리보기 레이아웃
            ctx, page, api, ab = new_ctx(browser, dt(8, 5, 20), vw=390, vh=844, api=MockAPI([]), tag="C390:", init_script=CAM_INIT)
            onboard(page)
            open_wake(page)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            ws_g1 = page.evaluate(WAKESHEET_JS)
            shot(page, "12-live-cam-outside-390.png")
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(460)
            ws_g2 = page.evaluate(WAKESHEET_JS)
            shot(page, "13-wake-preview-outside-390.png")
            check("C15 390×844 시간 밖 — 라이브 카메라 찰칵 버튼 폭(좌≥12·우≤378) · 미리보기 '기록 저장하기' 폭(좌≥12·우≤378) · 가로 넘침 0 · 시트 높이 ≤844",
                  ws_g1 and ws_g1["cam"] and ws_g1["snapRect"] and ws_g1["snapRect"]["left"] >= 12 and ws_g1["snapRect"]["right"] <= 378
                  and ws_g2 and ws_g2["doneBtn"] == "기록 저장하기" and ws_g2["doneRect"] and ws_g2["doneRect"]["left"] >= 12 and ws_g2["doneRect"]["right"] <= 378
                  and ws_g2["sw"] <= 390 and ws_g2["sheetH"] <= 844,
                  [ws_g1 and ws_g1["snapRect"], ws_g2 and ws_g2["doneRect"], ws_g2 and ws_g2["sw"], ws_g2 and ws_g2["sheetH"]])
            ctx.close()

            # ================= D. 알람 진입·정지 브리지 =================
            # D1 #verify (시간 밖에서도 잠금 없이 열림)
            ctx, page, api, ab = new_ctx(browser, dt(8, 5, 20), api=MockAPI([]), tag="D1:", init_script=NATIVE_INIT)
            onboard(page)
            page.goto(base + "#verify", wait_until="networkidle")
            page.wait_for_selector(".sheet .wake-reward", timeout=5000)
            page.wait_for_timeout(500)
            d1 = page.evaluate(WAKESHEET_JS)
            u1 = page.evaluate("() => ({ hash: location.hash, search: location.search })")
            check("D1 #verify 딥링크(시간 밖 08:05) → 시트 즉시 열림 · 잠금 없이 📷 보상 사진 찍기 · 해시 정리 · ?v= 유지",
                  d1 and d1["h3"] == "보상 사진 찍기" and d1["shotBtn"] and d1["lockedBtn"] is None
                  and u1["hash"] == "" and ("v=" + VERSION) in u1["search"],
                  [d1 and d1["shotBtn"], d1 and d1["lockedBtn"], u1])
            ctx.close()
            # D2 #verify?alarm=1
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="D2:", init_script=NATIVE_INIT)
            onboard(page)
            page.goto(base + "#verify?alarm=1", wait_until="networkidle")
            page.wait_for_selector(".sheet .wake-reward", timeout=5000)
            page.wait_for_timeout(500)
            d2 = page.evaluate(WAKESHEET_JS)
            u2 = page.evaluate("() => ({ hash: location.hash, search: location.search })")
            check("D2 #verify?alarm=1 → 보상 사진 찍기 시트 즉시 열림 · 해시 정리 · ?v= 유지",
                  d2 and d2["h3"] == "보상 사진 찍기" and d2["shotBtn"] and u2["hash"] == "" and ("v=" + VERSION) in u2["search"] and "alarm" not in u2["search"],
                  [d2 and d2["h3"], u2])
            ctx.close()
            # D3 ?action=verify&alarm=1
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="D3:", init_script=NATIVE_INIT)
            onboard(page)
            page.goto(base + "&action=verify&alarm=1", wait_until="networkidle")
            page.wait_for_selector(".sheet .wake-reward", timeout=5000)
            page.wait_for_timeout(500)
            d3 = page.evaluate(WAKESHEET_JS)
            u3 = page.evaluate("() => ({ hash: location.hash, search: location.search })")
            check("D3 ?action=verify&alarm=1 → 시트 즉시 열림 · action·alarm 파라미터 정리(?v=만 남음) · 해시 없음",
                  d3 and d3["h3"] == "보상 사진 찍기" and u3["hash"] == "" and u3["search"] == "?v=" + VERSION,
                  [d3 and d3["h3"], u3])
            ctx.close()
            # D4 window.TM_ALARM_RINGING = true 로 로드
            ring_init = NATIVE_INIT + "\nwindow.TM_ALARM_RINGING = true;\n"
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="D4:", init_script=ring_init)
            onboard(page)
            state_d4 = page.evaluate("() => localStorage.getItem('tinyme.v1')")
            ctx.close()
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="D4b:", init_script=ring_init, goto=False)
            page.goto(base, wait_until="domcontentloaded")
            page.evaluate("(s) => localStorage.setItem('tinyme.v1', s)", state_d4)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(1100)
            d4 = page.evaluate("() => ({ sheet: !!document.querySelector('.sheet'), h3: document.querySelector('.sheet h3') ? document.querySelector('.sheet h3').textContent.trim() : null, ring: window.TM_ALARM_RINGING, search: location.search, hash: location.hash })")
            check("D4 window.TM_ALARM_RINGING=true로 앱 로드 → 보상 사진 찍기 시트 즉시 열림 · 플래그 false로 정리 · 주소 ?v= 유지",
                  d4["sheet"] and d4["h3"] == "보상 사진 찍기" and d4["ring"] is False and ("v=" + VERSION) in d4["search"] and d4["hash"] == "",
                  d4)
            ctx.close()
            # D5 stopAlarm — 찰칵 전 0 → 찰칵 직후 1 → 저장 후에도 1
            ctx, page, api, ab = new_ctx(browser, dt(8, 5, 20), api=MockAPI([]), tag="D5:", init_script=NATIVE_INIT + CAM_INIT)
            onboard(page)
            open_wake(page)
            n0 = page.evaluate("() => window.__native.filter(x => x.fn === 'stopAlarm').length")
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(700)
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(460)
            n1 = page.evaluate("() => window.__native.filter(x => x.fn === 'stopAlarm').length")
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(650)
            n2 = page.evaluate("() => window.__native.filter(x => x.fn === 'stopAlarm').length")
            check("D5 HabitTreeNative.stopAlarm() — 찰칵 전 0회 · 찰칵 완료 직후 1회 · '기록 저장하기' 후에도 1회(중복 호출 0)",
                  n0 == 0 and n1 == 1 and n2 == 1,
                  [n0, n1, n2])
            ctx.close()

            # ================= F. 아침 전광판 · 폴라로이드 원터치 좋아요(♥) (v66 추가) =================
            # F1 빈 테이블 — 전광판 크림색 띠
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="F1:")
            onboard(page)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            te = page.evaluate(TEAM_JS)
            bd0 = te["board"]
            check("F1 빈 테이블(0명) — 우드 테이블 맨 위 안쪽에 아침 전광판 크림색 반투명 종이 띠(.tbl-board.is-empty) · 그리드(폴라로이드)보다 위 · 안내 문구 띠 안에 들어감 · 가로 넘침 0",
                  bd0 and bd0["empty"] and bd0["action"] == "openBoardSay"
                  and bd0["txt"] == "여기를 눌러 오늘 아침 한마디 남기기 · 서로 다른 공간, 같은 아침"
                  and bd0["inTable"] and bd0["beforeGrid"] and bd0["gridTop"] >= bd0["rect"]["bottom"]
                  and 0 <= bd0["rect"]["top"] - bd0["tableTop"] <= 26 and 26 <= bd0["rect"]["h"] <= 40
                  and "linear-gradient" in (bd0["bg"] or "") and "rgba(255, 250, 236" in (bd0["bg"] or "")
                  and bd0["seqW"] <= bd0["winW"] and bd0["anim"] == "tblBoardPulse" and te["sw"] <= 360,
                  [bd0, te["sw"]])
            shot(page, "18-board-empty-360.png")
            ctx.close()

            # F2~F7 전광판 입력 · 좋아요 토글 (2명 피드)
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="F2:")
            onboard(page)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            page.locator(".tbl-board").click()
            page.wait_for_timeout(480)
            bsheet = page.evaluate("""() => { const s = document.querySelector('.sheet'); if (!s) return null; const i = document.getElementById('boardInput'); return { h3: s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null, kicker: s.querySelector('.sheet-kicker') ? s.querySelector('.sheet-kicker').textContent.trim() : null, input: i ? { maxlength: i.maxLength, placeholder: i.placeholder, type: i.type } : null, btn: s.querySelector('[data-action=\"saveBoardSay\"]') ? s.querySelector('[data-action=\"saveBoardSay\"]').textContent.trim() : null, closeBtns: s.querySelectorAll('.sheet-close').length }; }""")
            shot(page, "19-board-input-sheet-360.png")
            page.fill("#boardInput", "오늘도 힘내요!")
            page.wait_for_timeout(220)
            bc = page.evaluate("() => document.getElementById('boardCount').textContent.trim()")
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(780)
            tb1 = page.evaluate(TEAM_JS)
            bd1 = tb1["board"]
            toast_b = page.evaluate("() => document.getElementById('toast').textContent.trim()")
            saved_b = page.evaluate("() => JSON.parse(localStorage.getItem('tinyme.board.v1') || '{}')")
            dur1 = 0.0
            try:
                dur1 = float((bd1["dur"] or "0s").rstrip("s"))
            except Exception:
                dur1 = 0.0
            check("F2 전광판 탭 → 한마디 입력 시트(아침 전광판 · 오늘 아침 한마디 · maxlength 30 · '올리기') → 등록 즉시 전광판에 반영 · localStorage 저장 · '전광판에 올렸어요.'",
                  bsheet and bsheet["h3"] == "오늘 아침 한마디" and bsheet["kicker"] == "아침 전광판" and bsheet["input"]
                  and str(bsheet["input"]["maxlength"]) == "30" and bsheet["input"]["type"] == "text" and bsheet["btn"] == "올리기" and bsheet["closeBtns"] == 1
                  and bc == "8 / 30" and tb1["sheet"] is False
                  and bd1 and (not bd1["empty"]) and "오늘도 힘내요!" in bd1["txt"]
                  and bd1["seqs"] == 2 and bd1["secondAria"] == "true"
                  and saved_b.get("says") and saved_b["says"][0]["message"] == "오늘도 힘내요!" and saved_b["says"][0].get("nickname")
                  and toast_b == "전광판에 올렸어요.",
                  [bsheet, bc, bd1, toast_b, saved_b])
            check("F3 전광판이 왼쪽으로 천천히 무한 흐름 — CSS animation tblBoardScroll · linear · infinite · 16~48초 · 한 벌이 창 폭보다 길어 빈칸 없이 이어짐(2벌 복제) · 크림색 반투명 띠 · 가로 넘침 0",
                  bd1 and bd1["anim"] == "tblBoardScroll" and bd1["iter"] == "infinite" and bd1["timing"] == "linear"
                  and 16 <= dur1 <= 48 and bd1["seqW"] > bd1["winW"] and bd1["durVar"].endswith("s")
                  and "linear-gradient" in (bd1["bg"] or "") and "rgba(255, 250, 236" in (bd1["bg"] or "")
                  and bd1["inTable"] and bd1["beforeGrid"] and bd1["gridTop"] >= bd1["rect"]["bottom"] and tb1["sw"] <= 360,
                  [bd1 and bd1["anim"], bd1 and bd1["dur"], bd1 and [bd1["seqW"], bd1["winW"]], bd1 and bd1["bg"]])
            shot(page, "20-board-flowing-360.png")
            # 두 번째 한마디 — 최신이 앞에 · '·' 구분 · 새로고침 유지
            page.locator(".tbl-board").click()
            page.wait_for_timeout(460)
            page.fill("#boardInput", "따뜻한 라떼 한 잔")
            page.wait_for_timeout(160)
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(780)
            tb2 = page.evaluate(TEAM_JS)
            bd2 = tb2["board"]
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            tb3 = page.evaluate(TEAM_JS)
            bd3 = tb3["board"]
            check("F4 두 번째 한마디 등록 — 최신이 앞에 오고 '·'로 이어 흐름 · 새로고침 후에도 두 한마디 그대로·로컬 유지",
                  bd2 and "따뜻한 라떼 한 잔" in bd2["txt"] and "오늘도 힘내요!" in bd2["txt"]
                  and bd2["txt"].find("따뜻한 라떼 한 잔") < bd2["txt"].find("오늘도 힘내요!") and "·" in bd2["txt"]
                  and bd3 and "따뜻한 라떼 한 잔" in bd3["txt"] and "오늘도 힘내요!" in bd3["txt"]
                  and bd3["anim"] == "tblBoardScroll",
                  [bd2 and bd2["txt"], bd3 and bd3["txt"]])
            # F5~F6 폴라로이드 탭 = 원터치 좋아요(♥)
            tb4a = page.evaluate(TEAM_JS)
            s_a = tb4a["seats"][0]
            page.locator('.tbl-seat.is-seated[data-id="501"]').click()
            page.wait_for_timeout(330)
            tb4 = page.evaluate(TEAM_JS)
            s_b = tb4["seats"][0]
            likes = page.evaluate("() => (JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}').likes) || {}")
            p4 = api.patches[-1] if api.patches else None
            check("F5 폴라로이드 사진 탭 → 댓글창·확대 시트가 열리지 않고 좋아요(♥) 숫자만 올라감 — ♥ 2 → ♥ 3 · is-on · ❤️ 팝 애니메이션 · aria-pressed=true · 로컬 likes[501] · habit_group_cheers PATCH cheers=3",
                  s_a["like"] == "♥ 2" and s_a["action"] == "likeTeamPost"
                  and s_b["like"] == "♥ 3" and s_b["likeOn"] and s_b["pop"] and s_b["liked"] and s_b["pressed"] == "true"
                  and "좋아요 취소" in (s_b["aria"] or "")
                  and tb4["sheet"] is False and tb4["modal"] is False
                  and likes.get("501") is True
                  and p4 and p4["body"] == {"cheers": 3} and "id=eq.501" in p4["url"],
                  [s_a, s_b, tb4["sheet"], tb4["modal"], likes, p4])
            shot(page, "21-polaroid-like-360.png")
            page.wait_for_timeout(700)
            page.locator('.tbl-seat.is-seated[data-id="501"]').click()
            page.wait_for_timeout(330)
            tb5 = page.evaluate(TEAM_JS)
            s_c = tb5["seats"][0]
            likes5 = page.evaluate("() => (JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}').likes) || {}")
            p5 = api.patches[-1] if api.patches else None
            check("F6 같은 폴라로이드를 다시 탭 → 좋아요 취소 — ♥ 2로 돌아오고 is-on·팝 없음 · 시트 0 · 로컬 likes[501] 삭제 · PATCH cheers=2",
                  s_c["like"] == "♥ 2" and (not s_c["likeOn"]) and (not s_c["pop"]) and (not s_c["liked"]) and s_c["pressed"] == "false"
                  and tb5["sheet"] is False and ("501" not in likes5)
                  and p5 and p5["body"] == {"cheers": 2} and "id=eq.501" in p5["url"],
                  [s_c, likes5, p5])
            # F7 ♥0 자리(502) — 탭하면 배지가 나타나고 새로고침 후에도 유지
            page.locator('.tbl-seat.is-seated[data-id="502"]').click()
            page.wait_for_timeout(330)
            tb6 = page.evaluate(TEAM_JS)
            s_d = tb6["seats"][1]
            p6 = api.patches[-1] if api.patches else None
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            tb7 = page.evaluate(TEAM_JS)
            s_e = tb7["seats"][1]
            check("F7 좋아요 0(배지 숨김)인 폴라로이드 탭 → ♥ 1 배지가 나타남 · 팝 · PATCH cheers=1 · 새로고침 후에도 ♥1·is-on 유지",
                  s_d["like"] == "♥ 1" and s_d["likeOn"] and s_d["pop"] and s_d["pressed"] == "true"
                  and tb6["sheet"] is False and p6 and p6["body"] == {"cheers": 1} and "id=eq.502" in p6["url"]
                  and s_e["like"] == "♥ 1" and s_e["likeOn"],
                  [s_d, p6, s_e])
            shot(page, "22-polaroid-like-reload-360.png")
            ctx.close()

            # F8 내 폴라로이드(로컬 인증 id lw…) 탭 → 로컬 즉시 좋아요 (서버 PATCH 없음)
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="F8:")
            onboard(page)
            page.evaluate("""() => {
              const t = { checkins: [{ id: 'lwmine1', group_key: 'wake-650', nickname: '차분한 새싹 12', message: '기상 인증 · 06:48 · 커피한잔', cheers: 0, days: 1, streak: 1, created_at: '2026-12-28T06:48:00+09:00', date: '2026-12-28', mine: true, method: 'photo', reward: '커피한잔', taken_at: '2026-12-28T06:48:00+09:00', target: '6:50', level: 1 }], likes: {}, reacts: {} };
              localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(t));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            t8a = page.evaluate(TEAM_JS)
            mine = t8a["seats"][0]
            page.locator(".tbl-seat.is-seated").first.click()
            page.wait_for_timeout(330)
            t8b = page.evaluate(TEAM_JS)
            mine2 = t8b["seats"][0]
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            t8c = page.evaluate(TEAM_JS)
            mine3 = t8c["seats"][0]
            check("F8 내 폴라로이드(로컬 인증 lw…) 탭 → 댓글창 없이 ♥1 로컬 즉시 좋아요 · 숫자 id가 아니라 서버 PATCH 0 · 새로고침 후에도 ♥1·is-on 유지",
                  mine["isMine"] and mine["like"] is None and mine["action"] == "likeTeamPost"
                  and mine2["like"] == "♥ 1" and mine2["likeOn"] and mine2["pop"] and t8b["sheet"] is False and t8b["modal"] is False
                  and len(api.patches) == 0 and len(api.cheer_posts) == 0
                  and mine3["like"] == "♥ 1" and mine3["likeOn"],
                  [mine, mine2, len(api.patches), mine3])
            ctx.close()

            # F9 390×844 전광판·좋아요 레이아웃
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows()), tag="F9:")
            onboard(page)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            page.locator(".tbl-board").click()
            page.wait_for_timeout(460)
            page.fill("#boardInput", "좋은 아침!")
            page.wait_for_timeout(160)
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(780)
            page.locator('.tbl-seat.is-seated').first.click()
            page.wait_for_timeout(330)
            t9 = page.evaluate(TEAM_JS)
            bd9 = t9["board"]
            s9 = t9["seats"][0]
            gap9 = t9["tabsTop"] - t9["tableRect"]["bottom"]
            check("F9 390×844 — 아침 전광판 크림 띠가 테이블 안 맨 위 · 흐름 애니메이션 · 좋아요 ♥ 3(사진 로고와 겹침 0) · 테이블 탭바 바로 위 · 가로 넘침 0",
                  bd9 and (not bd9["empty"]) and bd9["anim"] == "tblBoardScroll" and bd9["rect"]["right"] <= t9["tableRect"]["right"] and bd9["rect"]["left"] >= t9["tableRect"]["left"]
                  and bd9["gridTop"] >= bd9["rect"]["bottom"]
                  and s9["like"] == "♥ 3" and s9["likeOn"] and s9["wm"] and (not intersects(s9["likeRect"], s9["wm"]["rect"]))
                  and t9["tableRect"]["h"] >= 600 and 16 <= gap9 <= 40 and t9["docH"] <= 844 and t9["sw"] <= 390,
                  [bd9 and [bd9["rect"], bd9["anim"]], s9 and [s9["like"], s9["likeRect"]], t9["tableRect"], gap9, t9["docH"], t9["sw"]])
            shot(page, "23-group-board-like-390.png")
            ctx.close()

            # ================= E. v65 회귀 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="E:")
            onboard(page)
            e_today = page.evaluate(TODAY_JS)
            check("E1 오늘 카드 — 66칸(6·30·30) · 환경 캡션 3개 · 한 화면(스크롤 0) · 가로 넘침 0 · '기상 인증하기' 버튼",
                  e_today and e_today["cells"] == 66 and e_today["groups"] == [6, 30, 30] and len(e_today["capItems"]) == 3
                  and e_today["docH"] <= 780 and e_today["sw"] <= 360 and e_today["actions"] == ["기상 인증하기"],
                  [e_today and e_today["cells"], e_today and e_today["groups"], e_today and e_today["docH"], e_today and e_today["actions"]])
            shot(page, "14-today-360.png")
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            th = page.evaluate(TEAM_JS)
            gcols = (th["gridCols"] or "").split()
            gap = th["tabsTop"] - th["tableRect"]["bottom"]
            first, cup = th["seats"][0], th["seats"][-1]
            check("E2 모임 롱테이블(2명) — 3열 · 폴라로이드 2 + 빈 커피잔 1 우하단 · '6:50 테이블'/'서로 다른 공간, 같은 아침.'/'2명 함께' · 테이블 569px로 탭바 바로 위(여백 16~40) · 한 화면",
                  len(gcols) == 3 and th["seated"] == 2 and th["empties"] == 1 and cup["isEmpty"] and cup["cup"] and cup["inCupZone"]
                  and th["title"] == "6:50 테이블" and th["sub"] == "서로 다른 공간, 같은 아침." and th["count"] == "2명 함께"
                  and th["tableRect"]["h"] >= 520 and 16 <= gap <= 40 and th["docH"] <= 780 and th["sw"] <= 360,
                  [th["gridCols"], th["seated"], th["empties"], th["tableRect"], gap, th["docH"]])
            wm0 = first["wm"]
            check("E3 폴라로이드 우상단 '아침나무' 로고 워터마크 · 좋아요(♥ N) 배지 왼쪽 위 · 겹침 0 · 0인 자리는 숨김 · 커피잔 우하단(테이블 오른쪽 1/3·아래쪽 1/3)",
                  wm0 and wm0["text"] == "아침나무" and wm0["svg"] and wm0["inTopRight"] and wm0["inside"]
                  and first["like"] == "♥ 2" and first["likeRect"] and (not intersects(first["likeRect"], wm0["rect"]))
                  and first["likeRect"]["left"] <= first["rect"]["left"] + 4
                  and th["seats"][1]["like"] is None
                  and cup["spot"] and (cup["spot"]["left"] + cup["spot"]["right"]) / 2 > th["tableRect"]["left"] + th["tableRect"]["w"] * 2 / 3
                  and (cup["spot"]["top"] + cup["spot"]["bottom"]) / 2 > th["tableRect"]["top"] + th["tableRect"]["h"] * 0.7,
                  [wm0, first["like"], first["likeRect"], th["seats"][1]["like"], cup["spot"]])
            shot(page, "15-group-360.png")
            ctx.close()

            # E4 좌우 스와이프
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="E4:")
            onboard(page)
            page.wait_for_timeout(320)
            swipe(page, 300, 430, 120, 434)
            v1 = page.evaluate(VIEW_JS)
            swipe(page, 60, 430, 240, 436)
            v2 = page.evaluate(VIEW_JS)
            swipe(page, 180, 620, 188, 400)
            v3 = page.evaluate(VIEW_JS)
            check("E4 오늘↔모임 좌우 스와이프 — 왼쪽: 오늘→모임 · 오른쪽: 모임→오늘 · 세로 스와이프는 그대로 오늘",
                  v1["view"] == "group" and v1["activeTab"] == "group" and v1["hasTable"]
                  and v2["view"] == "today" and v2["activeTab"] == "today" and v3["view"] == "today",
                  [v1, v2, v3])
            ctx.close()

            # E5/E6 비공개 방문자 통계 · 닉네임
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="E5:")
            onboard(page)
            page.wait_for_timeout(320)
            check("E5 방문자 hit — visitors-total · visitors-20261228(모의 응답 · 실제 카운터 요청 0) + HabitTreeNative 모의 주입으로 app-installs-total 1회 · 일반 화면에 '방문자 통계' 없음",
                  ab.hit_keys() == ["visitors-total", "visitors-20261228", "app-installs-total"] and all(h["ns"] == "habittree-github-io" for h in ab.hits)
                  and "방문자" not in page.evaluate("() => document.getElementById('view-today').textContent"),
                  [ab.hit_keys(), ab.hits])
            open_settings(page)
            al_e = page.evaluate(ALARM_JS)
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(460)
            ps = page.evaluate(STATS_JS)
            page.fill("#statsPassInput", "3712")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(650)
            ss = page.evaluate(STATS_JS)
            check("E6 설정 맨 아래 '방문자 통계' → 비밀번호 시트 → 3712 → 통계 시트 — 오늘 56명 · 누적 1,234명 · 앱 실행(위젯) 7명 · Get 요청도 모의 응답",
                  al_e and al_e["statsInLast"] and ps and ps["sheet"] and ps["h3"] == "비밀번호" and ps["passInput"] and ps["passInput"]["type"] == "password"
                  and ss and ss["h3"] == "방문자 통계" and ss["today"] == "56명" and ss["total"] == "1,234명" and ss["install"] == "7명"
                  and [g["key"] for g in ab.gets] == ["visitors-20261228", "visitors-total", "app-installs-total"],
                  [al_e and al_e["statsInLast"], ps and ps["h3"], ss and [ss["today"], ss["total"], ss["install"]], ab.gets])
            shot(page, "16-stats-360.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(400)
            page.locator('[data-action="openNickEdit"]').click()
            page.wait_for_timeout(440)
            nk = page.evaluate("() => ({ hasInput: !!document.getElementById('nickInput'), btn: document.querySelector('[data-action=\"saveNick\"]') ? document.querySelector('[data-action=\"saveNick\"]').textContent.trim() : null })")
            check("E7 설정 '닉네임 변경' 행(모임 섹션) → 닉네임 시트(입력칸 · '닉네임 저장') 그대로",
                  al_e and al_e["nickBeforeSec"] and nk["hasInput"] and nk["btn"] == "닉네임 저장", nk)
            ctx.close()

            # E8 390×844 오늘·모임
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows()), tag="E390:")
            onboard(page)
            e390 = page.evaluate(TODAY_JS)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(950)
            th390 = page.evaluate(TEAM_JS)
            gap390 = th390["tabsTop"] - th390["tableRect"]["bottom"]
            check("E8 390×844 — 오늘 한 화면(스크롤 0 · 가로 넘침 0) · 모임 3열 2명+커피잔 1 · 테이블 탭바 바로 위(높이 ≥600 · 여백 16~40 · 한 화면)",
                  e390 and e390["docH"] <= 844 and e390["sw"] <= 390
                  and len((th390["gridCols"] or "").split()) == 3 and th390["seated"] == 2 and th390["empties"] == 1
                  and th390["tableRect"]["h"] >= 600 and 16 <= gap390 <= 40 and th390["docH"] <= 844 and th390["sw"] <= 390,
                  [e390 and e390["docH"], th390 and th390["tableRect"], gap390, th390 and th390["docH"]])
            shot(page, "17-group-390.png")
            ctx.close()

            check("Z1 JS 오류·콘솔 에러 0건 (abacus·API 모두 로컬 모의 응답)",
                  len(js_errors) == 0, js_errors[:6])
        finally:
            browser.close()
            if srv:
                srv.shutdown()

    ok = sum(1 for r in results if r["ok"])
    print("\n%d/%d 통과" % (ok, len(results)))
    OUT.write_text(json.dumps({"version": VERSION, "passed": ok, "total": len(results),
                               "at": datetime.datetime.now(KST).isoformat(timespec="seconds"), "results": results},
                              ensure_ascii=False, indent=1))
    sys.exit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()
