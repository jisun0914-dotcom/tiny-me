r"""아침나무 v20261228-68 QA (360×780 · 390×844) —
⓪ 모임 탭 상단: '아침나무' 로고 숨김(오늘 탭은 그대로) · '6:50 테이블' 제목을 해(설정) 아이콘과 같은 줄로 ·
   '서로 다른 공간, 같은 아침.'(왼쪽, 항상 한 줄 nowrap) + 'N명 함께'(오른쪽) 한 줄 · 상단 여백 축소
① 아침 전광판을 우드 테이블 밖 바로 위로 — 테이프 장식 없음 · 크림색 반투명 띠 · 탭해서 한마디 · 가로 마퀴 유지
② 2열 사진 카드 — 폴라로이드 흰 테두리·하단 여백·기울기·테이프 제거 · 둥근 모서리(15px) 사진 카드 크게(156/158px)
   · 사진 바로 아래 한 줄 캡션(크림색 글씨 + 그림자 · 시간 외 빈 링 점 그대로) · 우상단 '아침나무' 로고 · 좌상단 ♥ N
   · 우하단 빈 커피잔 1개(96px)와 겹침 0 (0·1·2·4명 + 내 사진)
③ '아침나무' 워터마크 리뉴얼 — 미니 새싹 라인 아이콘 + '아침나무' + 'MORNING TREE' (Canvas 합성본 + 화면 오버레이 같은 비율,
   이미 박힌 사진 data-stamped=1은 오버레이 숨김 = 이중 겹침 0)
④ 3/4 온보딩 '모임 이름' → '닉네임' · 설정/시트 문구 · 기상 인증(성공/시간 외)·좋아요·전광판·스와이프·방문자 통계(3712)·
   버전 문자열(20261228-68)·JS 오류 0 회귀
   · 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v68.py [--base URL] [--local]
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
VERSION = "20261228-68"
SHOTS = ROOT / "qa" / "shots" / "wake68"
OUT = ROOT / "qa" / "wake_v68.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = "2026-12-28"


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


def feed_rows(n, today=TODAY):
    """QA 모의 피드 — 실제 Supabase에는 쓰지 않고 route 로만 응답합니다."""
    names = ["룩말♡", "성실한 산들바람 21", "아침햇살", "느긋한 소나무", "커피콩"]
    rows = []
    for i in range(n):
        rows.append({
            "id": 501 + i, "group_key": "wake-650", "nickname": names[i % len(names)],
            "message": "기상 인증 · 06:4%d · 커피 한 잔" % max(0, 7 - i), "cheers": 2 if i == 0 else 0,
            "days": 3, "streak": 3, "created_at": today + "T06:4%d:12+09:00" % max(0, 7 - i),
            "habit_group_comments": []
        })
    return rows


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


OB_JS = r"""() => {
  const ov = document.querySelector('#overlayRoot .page-overlay'); if (!ov) return null;
  const segs = Array.from(ov.querySelectorAll('.ob-step-seg')).map(s => s.className);
  const nk = ov.querySelector('.ob-nick');
  const inp = document.getElementById('obNick');
  return {
    meta: ov.querySelector('.ob-step-meta b') ? ov.querySelector('.ob-step-meta b').textContent.trim() : null,
    segs: segs.length, segCls: segs,
    h1: ov.querySelector('h1') ? ov.querySelector('h1').textContent.replace(/\s+/g,' ').trim() : null,
    prevHidden: (() => { const b = ov.querySelector('.ob-step-btn[data-action="obPrev"]'); return b ? b.hidden : null; })(),
    nextBtn: (() => { const b = ov.querySelector('.ob-actions [data-action="obNext"]'); return b ? { txt: b.textContent.trim(), n: ov.querySelectorAll('.ob-actions [data-action="obNext"]').length } : null; })(),
    saveBtn: (() => { const b = ov.querySelector('.ob-actions [data-action="obSave"]'); return b ? b.textContent.trim() : null; })(),
    hasNick: !!inp,
    nickLabel: nk ? (nk.querySelector('h2') ? nk.querySelector('h2').textContent.trim() : null) : null,
    nickAria: inp ? inp.getAttribute('aria-label') : null,
    nickVal: inp ? inp.value : null, nickPh: inp ? inp.placeholder : null, nickMax: inp ? inp.maxLength : null,
    alarmRows: ov.querySelectorAll('.alarm-row').length,
    alarmNotice: ov.querySelector('.alarm-notice') ? ov.querySelector('.alarm-notice').textContent.replace(/\s+/g,' ').trim() : null,
    toggle: (() => { const t = document.getElementById('setAlarmEnabled'); return t ? t.checked : null; })(),
    hasPurpose: !!document.getElementById('fWakePurpose'),
    txt: ov.textContent.replace(/\s+/g,' ').trim(),
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight
  };
}"""

TODAY_JS = r"""() => {
  const q = document.getElementById('questCard');
  const brand = document.querySelector('.brand');
  const head = document.getElementById('teamHead');
  const tb = document.querySelector('.topbar');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
  return {
    hasCard: !!q,
    cardTxt: q ? q.textContent.replace(/\s+/g, ' ').trim() : null,
    cells: q ? q.querySelectorAll('.wc-cell').length : 0,
    done: q ? q.querySelectorAll('.wc-cell.is-done').length : 0,
    groups: q ? Array.from(q.querySelectorAll('.wc-grp')).map(g => g.children.length) : [],
    rp: q && q.querySelector('.record-panel') ? q.querySelector('.record-panel').textContent.replace(/\s+/g, ' ').trim() : null,
    rpOff: !!(q && q.querySelector('.record-panel.is-offtime')),
    rpDone: !!(q && q.querySelector('.record-panel.is-cleared')),
    actions: q ? Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()) : [],
    brandVisible: brand ? brand.getClientRects().length > 0 : false,
    brandDisplay: brand ? getComputedStyle(brand).display : null,
    brandRect: rec(brand), headHidden: head ? head.hidden : null, topbar: rec(tb),
    shellCls: document.getElementById('appShell').className,
    groupTitle: !!(head && !head.hidden && head.querySelector('.tbl-title')),
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top),
    toast: document.getElementById('toast') ? document.getElementById('toast').textContent.trim() : ''
  };
}"""

TEAM_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
  const q = s => document.querySelector(s);
  const g = document.getElementById('view-group');
  const brand = q('.brand'), head = q('#teamHead'), tb = q('.topbar');
  const title = q('.tbl-title'), sub = q('.tbl-sub'), count = q('.tbl-count'), sun = q('.top-actions .icon-btn');
  const table = q('.tbl-table'), board = q('.tbl-board'), grid = q('.tbl-grid'), cupZone = q('.tbl-cup-zone');
  const seats = Array.from(g.querySelectorAll('.tbl-seat'));
  const seated = seats.filter(s => s.classList.contains('is-seated'));
  const bd = board;
  const bTrack = bd ? bd.querySelector('.tbl-board-track') : null;
  const bSeqs = bd ? Array.from(bd.querySelectorAll('.tbl-board-seq')) : [];
  const bWin = bd ? bd.querySelector('.tbl-board-win') : null;
  const cards = seated.map(s => {
    const shot = s.querySelector('.tbl-shot'), card = s.querySelector('.tbl-card'), cap = s.querySelector('.tbl-cap');
    const wm = s.querySelector('.wake-wm'), fit = s.querySelector('.ph-fit'), like = s.querySelector('.tbl-like');
    const img = s.querySelector('.cafe-photo');
    return {
      cls: s.className, rect: rec(s), card: rec(card), shot: rec(shot), cap: rec(cap),
      capTxt: cap ? cap.textContent.replace(/\s+/g, ' ').trim() : null,
      capColor: s.querySelector('.tbl-nick') ? getComputedStyle(s.querySelector('.tbl-nick')).color : null,
      capShadow: cap ? getComputedStyle(cap).textShadow : null,
      capWS: cap ? getComputedStyle(cap).whiteSpace : null,
      capScrollW: cap ? cap.scrollWidth : null, capClientW: cap ? cap.clientWidth : null,
      nickSize: s.querySelector('.tbl-nick') ? getComputedStyle(s.querySelector('.tbl-nick')).fontSize : null,
      timeSize: s.querySelector('.tbl-time') ? getComputedStyle(s.querySelector('.tbl-time')).fontSize : null,
      nickColor: s.querySelector('.tbl-nick') ? getComputedStyle(s.querySelector('.tbl-nick')).color : null,
      timeColor: s.querySelector('.tbl-time') ? getComputedStyle(s.querySelector('.tbl-time')).color : null,
      dot: s.querySelector('.tbl-dot') ? {cls: s.querySelector('.tbl-dot').className, bg: getComputedStyle(s.querySelector('.tbl-dot')).backgroundColor, sh: getComputedStyle(s.querySelector('.tbl-dot')).boxShadow} : null,
      me: s.querySelector('.tbl-me') ? s.querySelector('.tbl-me').textContent.trim() : null,
      meBg: s.querySelector('.tbl-me') ? getComputedStyle(s.querySelector('.tbl-me')).backgroundColor : null,
      like: like ? like.textContent.trim() : null, likeOn: !!(like && like.classList.contains('is-on')),
      likeRect: rec(like), likeAria: like ? like.getAttribute('aria-label') : null,
      aria: s.getAttribute('aria-label'), pressed: s.getAttribute('aria-pressed'),
      isMine: s.classList.contains('is-mine'), isOfftime: s.classList.contains('is-offtime'), isLiked: s.classList.contains('is-liked'),
      stamped: fit ? fit.getAttribute('data-stamped') : null,
      hasPhoto: !!img, img: rec(img), imgSrcHead: img ? String(img.src).slice(0, 23) : null,
      hasIllus: !!(s.querySelector('.ph-fit.is-illus') && s.querySelector('.ph-fit.is-illus svg')),
      wm: wm ? {
        display: getComputedStyle(wm).display, rect: rec(wm), text: wm.textContent,
        svg: !!wm.querySelector('svg'), ic: !!wm.querySelector('.wake-wm-ic'),
        name: wm.querySelector('.wake-wm-name') ? wm.querySelector('.wake-wm-name').textContent : null,
        sub: wm.querySelector('.wake-wm-sub') ? wm.querySelector('.wake-wm-sub').textContent : null,
        filter: getComputedStyle(wm).filter, bg: getComputedStyle(wm).backgroundColor, border: getComputedStyle(wm).borderStyle
      } : null,
      fit: rec(fit),
      radius: shot ? getComputedStyle(shot).borderRadius : null,
      shotBg: shot ? getComputedStyle(shot).backgroundColor : null,
      cardTransform: card ? getComputedStyle(card).transform : null,
      shotTransform: shot ? getComputedStyle(shot).transform : null,
      cardBg: card ? getComputedStyle(card).backgroundColor : null,
      hasTape: !!s.querySelector('.tbl-tape'), hasPola: !!s.querySelector('.tbl-pola'),
      hasBigBottomPad: card ? (card.getBoundingClientRect().height - shot.getBoundingClientRect().height) : null,
      inCupZone: !!(cupZone && cupZone.contains(s))
    };
  });
  return {
    view: g.hidden ? 'today' : 'group',
    shellCls: document.getElementById('appShell').className,
    brandDisplay: brand ? getComputedStyle(brand).display : null,
    brandVisible: brand ? brand.getClientRects().length > 0 : false,
    headHidden: head ? head.hidden : null,
    headInTopbar: !!(head && tb && tb.contains(head)),
    titleInTopbar: !!(title && tb && tb.contains(title)),
    title: title ? title.textContent.replace(/\s+/g, ' ').trim() : null, titleRect: rec(title),
    sub: sub ? sub.textContent.replace(/\s+/g, ' ').trim() : null, subRect: rec(sub),
    subWS: sub ? getComputedStyle(sub).whiteSpace : null,
    subLH: sub ? parseFloat(getComputedStyle(sub).lineHeight) : null,
    count: count ? count.textContent.replace(/\s+/g, ' ').trim() : null, countRect: rec(count), countAria: count ? count.getAttribute('aria-label') : null,
    sunRect: rec(sun), sunVisible: sun ? sun.getClientRects().length > 0 : false, topbar: rec(tb),
    board: rec(board), boardCls: board ? board.className : null, boardTxt: bd ? bd.textContent.replace(/\s+/g, ' ').trim() : null,
    boardAction: board ? board.getAttribute('data-action') : null,
    boardInTable: !!(board && table && table.contains(board)),
    boardBeforeTable: !!(board && table && (board.compareDocumentPosition(table) & Node.DOCUMENT_POSITION_FOLLOWING)),
    boardAfterHead: !!(board && head && (head.compareDocumentPosition(board) & Node.DOCUMENT_POSITION_FOLLOWING)),
    boardTape: board ? (getComputedStyle(board, '::before').content + '|' + getComputedStyle(board, '::after').content) : null,
    boardBg: board ? getComputedStyle(board).backgroundImage : null,
    boardRadius: board ? getComputedStyle(board).borderRadius : null,
    boardAnim: bTrack ? getComputedStyle(bTrack).animationName : null,
    boardDur: bTrack ? getComputedStyle(bTrack).animationDuration : null,
    boardIter: bTrack ? getComputedStyle(bTrack).animationIterationCount : null,
    boardTiming: bTrack ? getComputedStyle(bTrack).animationTimingFunction : null,
    boardSeqs: bSeqs.length, boardSeq0: bSeqs[0] ? bSeqs[0].textContent.trim() : null,
    boardSeqW: bSeqs[0] ? Math.round(bSeqs[0].scrollWidth) : 0, boardWinW: bWin ? Math.round(bWin.clientWidth) : 0,
    boardSecondAria: bSeqs.length > 1 ? bSeqs[1].getAttribute('aria-hidden') : null,
    table: rec(table), grid: rec(grid), gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null,
    gridRowGap: grid ? getComputedStyle(grid).rowGap : null,
    cupZone: rec(cupZone), cupSpot: rec(q('.tbl-spot')), cupSvg: !!q('.tbl-cup-svg'),
    seats: seats.map(s => ({
      cls: s.className, rect: rec(s), inCupZone: !!(cupZone && cupZone.contains(s)), isEmpty: s.classList.contains('is-empty'),
      spot: rec(s.querySelector('.tbl-spot')), cup: !!s.querySelector('.tbl-cup-svg'), aria: s.getAttribute('aria-label')
    })),
    seated: seated.length, empties: seats.filter(s => s.classList.contains('is-empty')).length,
    cards,
    polaCount: document.querySelectorAll('.tbl-pola').length, tapeCount: document.querySelectorAll('.tbl-tape').length,
    tabbar: rec(q('.tabbar')), docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    sheet: !!document.querySelector('.sheet'), sheetTxt: document.querySelector('.sheet') ? document.querySelector('.sheet').textContent.replace(/\s+/g, ' ').trim() : null,
    offline: !!g.querySelector('.tbl-offline')
  };
}"""

BOARD_SHEET_JS = r"""() => {
  const s = document.querySelector('.sheet'); if (!s) return null;
  const inp = document.getElementById('boardInput');
  return { txt: s.textContent.replace(/\s+/g, ' ').trim(), h3: s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null,
    kicker: s.querySelector('.sheet-kicker') ? s.querySelector('.sheet-kicker').textContent.trim() : null,
    maxlength: inp ? inp.maxLength : null, hasInput: !!inp, save: s.querySelector('[data-action="saveBoardSay"]') ? s.querySelector('[data-action="saveBoardSay"]').textContent.trim() : null };
}"""

WM_PIX_JS = r"""async (sel) => {
  const img = document.querySelector(sel || '.wake-prev img');
  if (!img) return null;
  const im = new Image(); im.src = img.src; await im.decode();
  const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight;
  const x = c.getContext('2d'); x.drawImage(im, 0, 0);
  const lum = (d, i) => 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
  const region = (fx, fy, fw, fh) => {
    const px = Math.round(im.naturalWidth * fx), py = Math.round(im.naturalHeight * fy);
    const pw = Math.min(im.naturalWidth - px, Math.round(im.naturalWidth * fw)), ph = Math.min(im.naturalHeight - py, Math.round(im.naturalHeight * fh));
    const d = x.getImageData(px, py, pw, ph).data;
    let s = 0, n = 0, bright = 0, vb = 0;
    for (let i = 0; i < d.length; i += 4) { const l = lum(d, i); s += l; n++; if (l > 140) bright++; if (l > 200) vb++; }
    return { mean: +(s / n).toFixed(1), bright: bright, vb: vb, n: n };
  };
  const W = im.naturalWidth, H = im.naturalHeight;
  const src = img.src, b64 = src.split(',')[1] || '';
  return {
    w: W, h: H, jpeg: src.startsWith('data:image/jpeg'), bytes: Math.floor(b64.length * 3 / 4),
    /* 새 워터마크 자리: 오른쪽 5% 여백 · 폭 44% · 위 5% (대략 W 0.50~0.96 · H 0.04~0.24) */
    wmBand: region(0.50, 0.03, 0.47, 0.21),
    wmInner: region(0.56, 0.06, 0.32, 0.15),
    topMidLeft: region(0.30, 0.03, 0.18, 0.21),
    botLeft: region(0.0, 0.84, 0.60, 0.16),
    botRight: region(0.66, 0.84, 0.34, 0.16),
    subBand: region(0.50, 0.15, 0.42, 0.09)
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
        t.stop = function () { window.__qaCam.stops++; return os(); };
      });
      window.__qaCam.streams.push(s); window.__qaCam.last = s;
      return s;
    });
  };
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
    results = []
    js_errors = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:500]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:260]) if detail != "" and not ok else ""))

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

    def new_ctx(browser, clock, vw=360, vh=780, api=None, tag="", abacus=None, init_script=None, goto=True, url=None):
        kw = dict(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True,
                  locale="ko-KR", timezone_id="Asia/Seoul")
        ctx = browser.new_context(**kw)
        ctx.add_init_script(init_script or NATIVE_INIT)
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if m.type == "error" else None))
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        if api is None:
            api = MockAPI([], fail=False)
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        if abacus is None:
            abacus = MockAbacus()
        page.route("**/abacus.jasoncameron.dev/**", abacus.handle)
        if clock is not None:
            page.clock.install(time=clock)
        if goto:
            page.goto(url or base, wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob", timeout=9000)
            page.wait_for_timeout(220)
        return ctx, page, api, abacus

    def onboard(page, purpose="커피한잔", nick="룩말♡"):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(220)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(220)
        if nick is not None:
            page.fill("#obNick", nick)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(260)
        page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def open_group(page):
        page.locator(".tab[data-view='group']").click()
        page.wait_for_timeout(1100)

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
            key: k, status: l && l.status,
            checkins: cs.length, ids: cs.map(c => String(c.id)),
            c0: cs[0] ? { id: String(cs[0].id), offtime: cs[0].offtime || 0, stamped: cs[0].stamped, msg: cs[0].message, pl: (cs[0].photo || '').length, photoHead: (cs[0].photo || '').slice(0, 23), taken: cs[0].taken_at, cheers: cs[0].cheers, gk: cs[0].group_key, date: cs[0].date } : null,
            likes: t.likes || {}, nick: localStorage.getItem('tinyme.nick.v1'),
            board: JSON.parse(localStorage.getItem('tinyme.board.v1') || 'null')
          };
        }""")

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 360×780 모임 상단바 · 전광판 밖 이동 · 2열 카드 (피드 3명) =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(3)), tag="A:", init_script=NATIVE_INIT)
            onboard(page)
            td0 = page.evaluate(TODAY_JS)
            check("A1 오늘 탭 — 상단 '아침나무' 로고 그대로 보임(display flex) · 모임용 제목/부제 없음(#teamHead 숨김) · topbar 60px 그대로 · 66칸 카드 한 화면 · 가로 넘침 0",
                  td0["brandVisible"] and td0["brandDisplay"] == "flex" and td0["headHidden"] is True and not td0["groupTitle"]
                  and td0["topbar"]["h"] == 60 and td0["cells"] == 66 and td0["groups"] == [6, 30, 30]
                  and td0["docH"] <= 780 and td0["sw"] <= 360 and td0["actions"] == ["기상 인증하기"],
                  [td0["brandDisplay"], td0["headHidden"], td0["topbar"], td0["cells"], td0["docH"], td0["actions"]])
            shot(page, "01-today-brand-360.png")
            open_group(page)
            m = page.evaluate(TEAM_JS)
            sun_c = (m["sunRect"]["top"] + m["sunRect"]["bottom"]) / 2 if m["sunRect"] else None
            tit_c = (m["titleRect"]["top"] + m["titleRect"]["bottom"]) / 2 if m["titleRect"] else None
            check("A2 모임 탭 — 상단 '아침나무' 로고 숨김(display none · brandVisible false) · 해(설정) 아이콘은 그대로 보임 · 상단바 축소(topbar 72px 이하)",
                  m["view"] == "group" and m["brandDisplay"] == "none" and (not m["brandVisible"]) and "is-group" in m["shellCls"]
                  and m["sunVisible"] and m["topbar"]["h"] <= 76,
                  [m["brandDisplay"], m["brandVisible"], m["shellCls"], m["topbar"]])
            check("A3 '6:50 테이블' 제목이 해 아이콘과 같은 줄(세로 중심 차 ≤ 3px) · 제목은 상단바 안(#teamHead in .topbar) · view-group 안에 헤더 없음",
                  m["title"] == "6:50 테이블" and m["titleInTopbar"] and m["headInTopbar"] and m["headHidden"] is False
                  and sun_c is not None and tit_c is not None and abs(sun_c - tit_c) <= 3
                  and m["titleRect"]["top"] >= 8 and m["titleRect"]["bottom"] <= m["sunRect"]["bottom"] + 1,
                  [m["title"], m["titleInTopbar"], sun_c, tit_c, m["titleRect"], m["sunRect"]])
            same_row = m["subRect"] and m["countRect"] and abs(m["subRect"]["bottom"] - m["countRect"]["bottom"]) <= 2
            check("A4 부제 '서로 다른 공간, 같은 아침.'(왼쪽) + '3명 함께'(오른쪽)가 제목 바로 아래 한 줄 — sub nowrap · 한 줄 높이(lineHeight×1) · 겹침 0 · 둘 다 상단바 안 · 가로 넘침 0",
                  m["sub"] == "서로 다른 공간, 같은 아침." and m["count"] == "3명 함께"
                  and m["subWS"] == "nowrap" and abs(m["subRect"]["h"] - m["subLH"]) <= 1.5 and same_row
                  and m["subRect"]["right"] < m["countRect"]["left"] and m["countRect"]["right"] <= m["topbar"]["right"]
                  and m["subRect"]["left"] >= m["topbar"]["left"] and m["countAria"] == "3명 함께" and m["sw"] <= 360,
                  [m["subWS"], m["subRect"], m["countRect"], m["subLH"]])
            check("A5 상단 여백 축소 — 전광판이 상단바 바로 아래(topbar.bottom + 4px) · 우드 테이블은 전광판 바로 아래 · 테이블 상단이 전광판 아래로 내려오지 않고 자연스럽게 이어짐",
                  m["board"] and m["board"]["top"] - m["topbar"]["bottom"] <= 6 and m["board"]["bottom"] <= m["table"]["top"] - 4
                  and m["table"]["top"] - m["board"]["bottom"] <= 12,
                  [m["topbar"], m["board"], m["table"]])
            check("A6 아침 전광판은 우드 테이블 밖 바로 위 — table.contains(board) false · board가 table 앞 · teamHead 다음 · 테이프(::before/::after) 없음 · 크림색 반투명 띠 · 둥근 모서리 · 테이블과 같은 폭",
                  m["boardInTable"] is False and m["boardBeforeTable"] and m["boardAfterHead"]
                  and m["boardTape"] == "none|none" and "255, 250, 236" in (m["boardBg"] or "") and m["boardRadius"] == "10px"
                  and abs(m["board"]["w"] - m["table"]["w"]) <= 1 and m["board"]["h"] == 34,
                  [m["boardInTable"], m["boardBeforeTable"], m["boardTape"], m["boardBg"], m["boardRadius"], m["board"]])
            gcols = (m["gridCols"] or "").split()
            c0 = m["cards"][0] if m["cards"] else None
            check("A7 사진 카드 2열 — grid 2트랙(164px 164px) · 폴라로이드/테이프 0 · 사진 156px(3열 86px의 1.8배) · 둥근 모서리 15px · 흰 프레임/기울기/하단 여백 없음",
                  len(gcols) == 2 and gcols[0] == gcols[1] and m["polaCount"] == 0 and m["tapeCount"] == 0
                  and c0 and c0["shot"]["w"] == 156 and c0["shot"]["h"] == 156 and c0["radius"] == "15px"
                  and c0["cardTransform"] == "none" and c0["shotTransform"] == "none" and not c0["hasTape"] and not c0["hasPola"]
                  and c0["card"]["h"] <= c0["shot"]["h"] + 2,
                  [gcols, m["polaCount"], m["tapeCount"], c0 and c0["shot"], c0 and c0["radius"], c0 and c0["card"], c0 and c0["cardTransform"]])
            check("A8 캡션은 사진 바로 아래 얇은 한 줄 — 사진 bottom + 3~8px · 크림색(#FFF9EE) 글씨 + 약한 text-shadow · 옅은 회색 시간 · 넘침 없음('룩말♡ · 06:47') · 12px/10.5px",
                  c0 and c0["capTxt"] == "룩말♡ · 06:47" and 2 <= c0["cap"]["top"] - c0["shot"]["bottom"] <= 8
                  and c0["nickColor"] == "rgb(255, 249, 238)" and c0["capShadow"] not in ("none", "") and c0["capWS"] == "nowrap"
                  and c0["capScrollW"] <= c0["capClientW"] and c0["nickSize"] == "12px" and c0["timeSize"] == "10.5px"
                  and c0["capColor"] == "rgb(255, 249, 238)",
                  [c0 and c0["cap"], c0 and c0["shot"], c0 and c0["capTxt"], c0 and c0["nickColor"], c0 and c0["capShadow"], c0 and c0["capScrollW"], c0 and c0["capClientW"]])
            wm0 = c0["wm"] if c0 else None
            wm_w = wm0["rect"]["w"] / c0["shot"]["w"] if wm0 else 0
            wm_mr = (c0["shot"]["right"] - wm0["rect"]["right"]) / c0["shot"]["w"] if wm0 else 0
            wm_mt = (wm0["rect"]["top"] - c0["shot"]["top"]) / c0["shot"]["h"] if wm0 else 0
            check("A9 사진 우상단 '아침나무' 워터마크 — 새싹 라인 아이콘(.wake-wm-ic) + '아침나무' + 'MORNING TREE' · 폭 44% · 오른쪽/위 여백 약 5% · 사진 안 우상단 · 박스/테두리 없음 · 그림자 필터 · ♥ 2 배지와 겹침 0",
                  wm0 and wm0["display"] == "block" and wm0["svg"] and wm0["ic"] and wm0["name"] == "아침나무" and wm0["sub"] == "MORNING TREE"
                  and abs(wm_w - 0.44) <= 0.02 and 0.04 <= wm_mr <= 0.07 and 0.04 <= wm_mt <= 0.07
                  and wm0["rect"]["left"] >= c0["shot"]["left"] and wm0["rect"]["right"] <= c0["shot"]["right"] + 1
                  and wm0["rect"]["top"] >= c0["shot"]["top"] and wm0["rect"]["bottom"] <= c0["shot"]["bottom"]
                  and (wm0["rect"]["left"] + wm0["rect"]["right"]) / 2 > (c0["shot"]["left"] + c0["shot"]["right"]) / 2
                  and (wm0["rect"]["top"] + wm0["rect"]["bottom"]) / 2 < (c0["shot"]["top"] + c0["shot"]["bottom"]) / 2
                  and "drop-shadow" in (wm0["filter"] or "") and wm0["bg"] == "rgba(0, 0, 0, 0)" and wm0["border"] == "none"
                  and c0["like"] == "♥ 2" and not intersects(c0["likeRect"], wm0["rect"]),
                  [wm0, round(wm_w, 3), round(wm_mr, 3), round(wm_mt, 3), c0 and c0["likeRect"]])
            cup = m["seats"][-1] if m["seats"] else None
            overlap_cup = any(intersects(c["rect"], m["cupSpot"]) for c in m["cards"])
            check("A10 우하단 빈 커피잔 1개(96px) — cup-zone 안 · 테이블 오른쪽 절반·아래쪽 · 어떤 사진 카드와도 겹침 0 · 0이면 '빈 자리' 안내",
                  cup and cup["isEmpty"] and cup["cup"] and cup["inCupZone"] and m["empties"] == 1
                  and m["cupSpot"]["w"] == 96 and (m["cupSpot"]["left"] + m["cupSpot"]["right"]) / 2 > m["table"]["left"] + m["table"]["w"] * 0.6
                  and (m["cupSpot"]["top"] + m["cupSpot"]["bottom"]) / 2 > m["table"]["top"] + m["table"]["h"] * 0.75
                  and not overlap_cup and cup["aria"] == "빈 자리",
                  [cup, m["cupSpot"], overlap_cup])
            gap = m["tabbar"]["top"] - m["table"]["bottom"]
            check("A11 롱테이블 유지 — 3명 모두 2열(2+1) · 테이블 높이 520px 이상 · 탭바 위 여백 16~40px · 한 화면(docH ≤ 780) · 가로 넘침 0",
                  m["seated"] == 3 and len(m["cards"]) == 3 and m["table"]["h"] >= 520 and 16 <= gap <= 40
                  and m["docH"] <= 780 and m["sw"] <= 360,
                  [m["seated"], m["table"], gap, m["docH"]])
            shot(page, "02-group-header-360.png")
            ctx.close()

            # ================= B. 인원수 시나리오 0 / 1 / 2 / 4명 (360×780) =================
            scen = {}
            for n in (0, 1, 2, 4):
                ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(n)), tag="B%d:" % n, init_script=NATIVE_INIT)
                onboard(page)
                open_group(page)
                scen[n] = page.evaluate(TEAM_JS)
                if n in (0, 4):
                    shot(page, "03-group-%dpeople-360.png" % n, full=True)
                ctx.close()

            m0 = scen[0]
            check("B1 0명 — '빈 테이블'(count) · 빈 전광판 안내 한 줄 · 사진 카드 0 · 커피잔 1개 우하단 · 테이블·전광판 정상 · 한 화면 · 가로 넘침 0",
                  m0["count"] == "빈 테이블" and m0["seated"] == 0 and m0["empties"] == 1 and m0["cupSvg"]
                  and "tbl-board is-empty" in (m0["boardCls"] or "") and "여기를 눌러" in (m0["boardTxt"] or "")
                  and m0["boardInTable"] is False and m0["docH"] <= 780 and m0["sw"] <= 360,
                  [m0["count"], m0["seated"], m0["empties"], m0["boardCls"], m0["boardTxt"], m0["docH"]])
            m1 = scen[1]
            check("B2 1명 — '1명 함께' · 카드 1장(156px) 2열 첫 칸 · 캡션 한 줄 · 커피잔 1개와 겹침 0 · 한 화면",
                  m1["count"] == "1명 함께" and m1["seated"] == 1 and m1["empties"] == 1
                  and len((m1["gridCols"] or "").split()) == 2 and m1["cards"][0]["shot"]["w"] == 156
                  and m1["cards"][0]["capScrollW"] <= m1["cards"][0]["capClientW"]
                  and not any(intersects(c["rect"], m1["cupSpot"]) for c in m1["cards"])
                  and m1["docH"] <= 780 and m1["sw"] <= 360,
                  [m1["count"], m1["seated"], m1["gridCols"], m1["cards"][0]["shot"] if m1["cards"] else None])
            m2 = scen[2]
            same_row2 = m2["cards"][0]["shot"]["top"] == m2["cards"][1]["shot"]["top"]
            check("B3 2명 — '2명 함께' · 두 카드가 한 줄(같은 top · 왼쪽 16~ · 오른쪽 열) · 2열 폭 동일 · 커피잔 1개와 겹침 0 · 테이블 탭바 바로 위 · 한 화면",
                  m2["count"] == "2명 함께" and m2["seated"] == 2 and m2["empties"] == 1 and same_row2
                  and m2["cards"][0]["shot"]["w"] == m2["cards"][1]["shot"]["w"] == 156
                  and not any(intersects(c["rect"], m2["cupSpot"]) for c in m2["cards"])
                  and m2["table"]["h"] >= 520 and 16 <= m2["tabbar"]["top"] - m2["table"]["bottom"] <= 40
                  and m2["docH"] <= 780 and m2["sw"] <= 360,
                  [m2["count"], m2["seated"], [c["shot"]["top"] for c in m2["cards"]], m2["table"], m2["docH"]])
            m4 = scen[4]
            rows4 = sorted(set(c["shot"]["top"] for c in m4["cards"]))
            check("B4 4명 — '4명 함께' · 2열×2행(행 2개) · 그리드가 커피잔 영역 위에서 끝남(grid.bottom ≤ cupZone.top - 8) · 겹침 0 · 가로 넘침 0",
                  m4["count"] == "4명 함께" and m4["seated"] == 4 and len(rows4) == 2
                  and m4["grid"]["bottom"] <= m4["cupZone"]["top"] - 8
                  and not any(intersects(c["rect"], m4["cupSpot"]) for c in m4["cards"])
                  and m4["sw"] <= 360,
                  [m4["count"], m4["seated"], rows4, m4["grid"], m4["cupZone"]])

            # ================= C. 내 사진(성공 06:48) — 새 워터마크 합성 · 중복 없음 (§3) =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(3)), tag="C:", init_script=CAM_INIT + NATIVE_INIT)
            onboard(page, nick="룩말♡")
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(320)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(520)
            ws = page.evaluate("""() => { const s = document.querySelector('.sheet'); const im = s.querySelector('.wake-prev img'); return { done: s.querySelector('[data-action="wakeMissionDone"]') ? s.querySelector('[data-action="wakeMissionDone"]').textContent.trim() : null, imgSrc: im ? im.src.slice(0, 23) : null, prevCap: s.querySelector('.wake-prev-cap') ? s.querySelector('.wake-prev-cap').textContent.trim() : null }; }""")
            pix = page.evaluate(WM_PIX_JS, ".wake-prev img")
            shot(page, "04-wake-preview-new-wm-360.png")
            wb, wi = (pix or {}).get("wmBand", {}), (pix or {}).get("wmInner", {})
            check("C1 성공 인증(06:48) 미리보기 — '기상 인증 완료' · Canvas 합성 사진(JPEG 640×480) 우상단 새 '아침나무' 워터마크(오른쪽 위 47%×21% 영역 밝은 픽셀 다수 · 'MORNING TREE' 띠에도 흰 픽셀) · 좌하단 날짜·시간 크게 · 오른쪽 위가 아닌 왼쪽 중앙(0.30~0.48W)은 워터마크 없음",
                  ws["done"] == "기상 인증 완료" and ws["imgSrc"].startswith("data:image/jpeg") and ws["prevCap"] == "2026.12.28 06:48"
                  and pix and wb.get("bright", 0) >= 1800 and wi.get("vb", 0) >= 600
                  and pix.get("topMidLeft", {}).get("vb", 999) < wi.get("vb", 0) * 0.6
                  and pix.get("botLeft", {}).get("bright", 0) >= 400,
                  [ws, pix and {k: pix[k] for k in ("wmBand", "wmInner", "topMidLeft", "botLeft")}])
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_selector(".gift-card", timeout=6000)
            page.wait_for_timeout(1000)
            page.locator(".gift-ok").click()
            page.wait_for_timeout(650)
            open_group(page)
            mc = page.evaluate(TEAM_JS)
            my = mc["cards"][0] if mc["cards"] else None
            check("C2 모임 내 카드 — 내 사진(.cafe-photo JPEG) · data-stamped=1 · 화면 오버레이 워터마크 display none(합성본과 이중 겹침 0) · '나' 라벨 · 점(채운 크림) · 4명 함께 · 커피잔과 겹침 0",
                  my and my["isMine"] and my["hasPhoto"] and my["imgSrcHead"].startswith("data:image/jpeg") and my["stamped"] == "1"
                  and my["wm"] and my["wm"]["display"] == "none" and my["me"] == "나" and my["dot"] and "is-off" not in my["dot"]["cls"]
                  and my["dot"]["bg"] == "rgb(255, 243, 218)" and (my["capTxt"] or "").startswith("룩말♡ · 06:48")
                  and mc["count"] == "4명 함께" and mc["seated"] == 4
                  and not any(intersects(c["rect"], mc["cupSpot"]) for c in mc["cards"]),
                  [my and {k: my[k] for k in ("isMine", "hasPhoto", "stamped", "wm", "me", "dot", "capTxt")}, mc["count"]])
            shot(page, "05-group-my-photo-360.png")
            ctx.close()

            # ================= D. 시간 외(10:24) + 오버레이 워터마크 + 좋아요/전광판/스와이프 =================
            ctx, page, api, ab = new_ctx(browser, dt(10, 24, 20), api=MockAPI(feed_rows(2)), tag="D:", init_script=CAM_INIT + NATIVE_INIT)
            onboard(page, nick="룩말♡")
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(320)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(500)
            ws2 = page.evaluate("""() => { const s = document.querySelector('.sheet'); return { offNote: s.querySelector('.wake-offtime-note') ? s.querySelector('.wake-offtime-note').textContent.trim() : null, done: s.querySelector('[data-action="wakeMissionDone"]') ? s.querySelector('[data-action="wakeMissionDone"]').textContent.trim() : null }; }""")
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(850)
            st_off = state(page)
            open_group(page)
            mo = page.evaluate(TEAM_JS)
            of = mo["cards"][0] if mo["cards"] else None
            check("D1 시간 외(10:24) 저장 → 모임 카드 — is-offtime · 점 빈 링(bg 투명 · inset ring) · 시간 한 톤 옅게 · '· 10:24' · '나' · 사진 있음 · data-stamped=1이라 오버레이 워터마크 숨김 · '3명 함께'",
                  ws2["offNote"] == "기상 시각(6:40~7:00) 밖이에요 · 저장하면 도장 없이 모임 테이블에 올라가요." and ws2["done"] == "기록 저장하기"
                  and st_off["status"] == "offtime" and st_off["c0"]["offtime"] == 1
                  and of and of["isOfftime"] and of["isMine"] and of["dot"] and "is-off" in of["dot"]["cls"]
                  and of["dot"]["bg"] == "rgba(0, 0, 0, 0)" and "inset" in (of["dot"]["sh"] or "")
                  and "10:24" in (of["capTxt"] or "") and of["me"] == "나" and of["hasPhoto"] and of["stamped"] == "1"
                  and of["wm"]["display"] == "none" and mo["count"] == "3명 함께" and mo["seated"] == 3,
                  [ws2, of and {k: of[k] for k in ("isOfftime", "dot", "capTxt", "me", "stamped", "wm")}, mo["count"]])
            shot(page, "06-group-offtime-360.png")
            # D2 오버레이 워터마크(사진 없는 일러스트 카드)
            il = [c for c in mo["cards"] if c["hasIllus"]]
            il0 = il[0] if il else None
            check("D2 일러스트 카드(사진 없는 기록) — data-stamped 없음 → 화면 오버레이 워터마크 표시(display block) · 새싹 아이콘 + '아침나무' + 'MORNING TREE' · 사진 영역 우상단 · 폭 44%",
                  il0 and il0["stamped"] is None and il0["wm"] and il0["wm"]["display"] == "block"
                  and il0["wm"]["ic"] and il0["wm"]["name"] == "아침나무" and il0["wm"]["sub"] == "MORNING TREE"
                  and abs(il0["wm"]["rect"]["w"] / il0["shot"]["w"] - 0.44) <= 0.02
                  and il0["wm"]["rect"]["right"] <= il0["shot"]["right"] + 1 and il0["wm"]["rect"]["top"] >= il0["shot"]["top"],
                  [il0 and il0["wm"], il0 and il0["shot"]])
            # D3 좋아요 토글(서버 행)
            page.evaluate("""() => { const b = Array.from(document.querySelectorAll('.tbl-seat.is-seated')).find(s => s.querySelector('.tbl-like') && s.querySelector('.tbl-like').textContent.indexOf('2') >= 0); if (b) b.click(); }""")
            page.wait_for_timeout(700)
            mlike = page.evaluate(TEAM_JS)
            l1c = next((c for c in mlike["cards"] if c["hasIllus"] and c["like"] and c["like"].endswith("3")), None)
            check("D3 사진 카드 원터치 좋아요 — 탭하면 ♥ 2 → ♥ 3(is-on · aria-pressed=true) · habit_group_cheers PATCH cheers=3 · 시트 안 열림",
                  l1c is not None and l1c["likeOn"] and l1c["pressed"] == "true" and mlike["sheet"] is False
                  and api.patches and api.patches[-1]["body"].get("cheers") == 3,
                  [l1c and (l1c["like"], l1c["likeOn"], l1c["pressed"]), api.patches[-1:]])
            page2 = None
            # 같은 카드 다시 탭 → 취소
            page.evaluate("""() => { const b = Array.from(document.querySelectorAll('.tbl-seat.is-seated')).find(s => s.querySelector('.tbl-like') && s.querySelector('.tbl-like').textContent.indexOf('3') >= 0); if (b) b.click(); }""")
            page.wait_for_timeout(700)
            mlike2 = page.evaluate(TEAM_JS)
            l2c = next((c for c in mlike2["cards"] if c["hasIllus"] and c["like"] == "♥ 2"), None)
            check("D4 같은 카드 다시 탭 → 좋아요 취소 — ♥ 2로 돌아오고 is-on 해제 · PATCH cheers=2",
                  l2c is not None and (not l2c["likeOn"]) and l2c["pressed"] == "false" and api.patches[-1]["body"].get("cheers") == 2,
                  [l2c and (l2c["like"], l2c["likeOn"]), api.patches[-1:]])
            # D5 빈 전광판 탭 → 한마디 입력 시트 → 등록 → 마퀴
            page.locator(".tbl-board").click()
            page.wait_for_timeout(520)
            bs = page.evaluate(BOARD_SHEET_JS)
            page.fill("#boardInput", "오늘도 힘내요!")
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(700)
            mb = page.evaluate(TEAM_JS)
            check("D5 아침 전광판(테이블 밖) 탭 → '아침 전광판' 시트(maxlength 30 · '올리기') → '오늘도 힘내요!' 등록 → 띠에 반영 · 왼쪽으로 천천히 무한 흐름(tblBoardScroll · linear · infinite) · 두 벌 복제 · 한 벌이 창 폭보다 김 · 여전히 테이블 밖 · localStorage 저장",
                  bs and bs["h3"] == "오늘 아침 한마디" and bs["kicker"] == "아침 전광판" and bs["maxlength"] == 30 and bs["save"] == "올리기"
                  and mb["boardTxt"] and "오늘도 힘내요!" in mb["boardTxt"] and "is-empty" not in (mb["boardCls"] or "")
                  and mb["boardAnim"] == "tblBoardScroll" and mb["boardIter"] == "infinite" and mb["boardTiming"] == "linear"
                  and mb["boardSeqs"] == 2 and mb["boardSecondAria"] == "true" and mb["boardSeqW"] > mb["boardWinW"]
                  and mb["boardInTable"] is False and "오늘도 힘내요!" in (state(page)["board"] and json.dumps(state(page)["board"], ensure_ascii=False) or ""),
                  [bs, mb["boardTxt"], mb["boardAnim"], mb["boardSeqs"], mb["boardSeqW"], mb["boardWinW"]])
            shot(page, "07-group-board-say-360.png")
            # D6 스와이프: 오늘 ↔ 모임 (상단 로고/제목 전환) — 카드 버튼이 아닌 빈 우드 영역에서 스와이프
            swipe(page, 60, 620, 240, 626)
            t_back = page.evaluate(TODAY_JS)
            swipe(page, 300, 430, 120, 434)
            g_back = page.evaluate(TEAM_JS)
            check("D6 오늘↔모임 좌우 스와이프 — 오른쪽 스와이프: 모임→오늘(로고 다시 보임 · #teamHead 숨김) · 왼쪽 스와이프: 오늘→모임(로고 숨김 · '6:50 테이블' 상단바 제목) · 가로 넘침 0",
                  t_back["brandVisible"] and t_back["headHidden"] is True and not t_back["groupTitle"] and t_back["hasCard"]
                  and g_back["brandDisplay"] == "none" and g_back["titleInTopbar"] and g_back["title"] == "6:50 테이블" and g_back["sw"] <= 360,
                  [t_back["brandVisible"], t_back["headHidden"], g_back["brandDisplay"], g_back["titleInTopbar"]])
            ctx.close()

            # ================= E. 3/4 '닉네임' 라벨 + 저장 + 설정/방문자 통계 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(2)), tag="E:", init_script=NATIVE_INIT)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            page.wait_for_timeout(220)
            o2 = page.evaluate(OB_JS)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#obNick", timeout=5000)
            page.wait_for_timeout(260)
            o3 = page.evaluate(OB_JS)
            check("E1 3/4 '이름과 기상송을 정해요' — 입력칸 위 라벨 h2 '닉네임'(#obNick aria-label '닉네임') · 화면 어디에도 '모임 이름' 없음 · placeholder '예: 룩말♡' · maxlength 16 · 기상송 6곡·안내 띠 그대로 · 막대 4칸 '3 / 4' · '다음'",
                  o3 and o3["meta"] == "3 / 4" and o3["segs"] == 4 and o3["h1"] == "이름과 기상송을 정해요"
                  and o3["nickLabel"] == "닉네임" and o3["nickAria"] == "닉네임" and "모임 이름" not in (o3["txt"] or "")
                  and o3["nickPh"] == "예: 룩말♡" and o3["nickMax"] == 16 and o3["alarmRows"] == 6
                  and o3["alarmNotice"] and "알람이 꺼지지 않아요" in o3["alarmNotice"] and o3["toggle"] is True
                  and o3["nextBtn"] and o3["nextBtn"]["txt"] == "다음" and o3["sw"] <= 360,
                  [o3 and o3["nickLabel"], o3 and o3["nickAria"], o3 and "모임 이름" in (o3["txt"] or ""), o3 and o3["meta"]])
            shot(page, "08-onboarding-3-nickname-360.png", full=True)
            page.fill("#obNick", "아침산책")
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(260)
            o4 = page.evaluate(OB_JS)
            check("E2 4/4 '환경과 보상을 정해요' — '일어나서 하고 싶은 일 (인증사진 찍기)' · '세팅 예시' 없음 · 저장 버튼 · 가로 넘침 0",
                  o4 and o4["meta"] == "4 / 4" and o4["h1"] == "환경과 보상을 정해요" and o4["hasPurpose"] and o4["saveBtn"] and "습관 시작!" in o4["saveBtn"]
                  and "세팅 예시" not in (o4["txt"] or "") and o4["sw"] <= 360,
                  [o4 and o4["meta"], o4 and o4["h1"], o4 and o4["saveBtn"]])
            page.fill("#fWakePurpose", "커피한잔")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            st_e = state(page)
            open_group(page)
            me = page.evaluate(TEAM_JS)
            check("E3 3/4에서 정한 닉네임 '아침산책' 저장 → tinyme.nick.v1 '아침산책' · 모임 탭은 2열 카드(156px) 그대로 · '2명 함께' · 상단바 제목 정상",
                  st_e["nick"] == "아침산책" and len((me["gridCols"] or "").split()) == 2 and me["cards"][0]["shot"]["w"] == 156
                  and me["count"] == "2명 함께" and me["titleInTopbar"],
                  [st_e["nick"], me["gridCols"], me["count"]])
            # 설정 → 닉네임 행 문구 · 방문자 통계(모의)
            open_group_ok = True
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(420)
            stset = page.evaluate("""() => {
              const ov = document.querySelector('#overlayRoot .page-overlay'); if (!ov) return null;
              const row = ov.querySelector('[data-action="openNickEdit"]');
              const stats = ov.querySelector('[data-action="openVisitorStats"]');
              const secs = Array.from(ov.querySelectorAll('.set-section'));
              const tick = ov.querySelector('#setAlarmEnabled');
              return { nickSmall: row && row.querySelector('small') ? row.querySelector('small').textContent.trim() : null,
                nickVal: row && row.querySelector('.set-nick-val') ? row.querySelector('.set-nick-val').textContent.trim() : null,
                statsInLast: !!(stats && secs.length && secs[secs.length - 1].contains(stats)),
                alarmSec: secs.map(s => s.querySelector('.set-title') ? s.querySelector('.set-title').textContent.trim() : ''),
                txt: ov.textContent.replace(/\\s+/g, ' ').trim(), sw: document.documentElement.scrollWidth };
            }""")
            check("E4 설정 화면 — '닉네임 변경'(현재 '아침산책') 설명 '모임 테이블 사진과 한마디에 보이는 내 이름'(폴라로이드 표현 제거) · 방문자 통계 맨 아래 · 일반 화면에 '방문자 통계' 없음",
                  stset and stset["nickSmall"] == "모임 테이블 사진과 한마디에 보이는 내 이름" and stset["nickVal"] == "아침산책"
                  and stset["statsInLast"] and "방문자" not in page.evaluate("() => document.getElementById('view-group').textContent")
                  and "방문자" not in page.evaluate("() => document.getElementById('view-today').textContent") and stset["sw"] <= 360,
                  [stset and stset["nickSmall"], stset and stset["nickVal"], stset and stset["statsInLast"]])
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(460)
            ps = page.evaluate("""() => { const sh = document.querySelector('.sheet'); const p = document.getElementById('statsPassInput'); return { h3: sh && sh.querySelector('h3') ? sh.querySelector('h3').textContent.trim() : null, pass: p ? { type: p.type, maxlength: p.maxLength } : null }; }""")
            page.fill("#statsPassInput", "3712")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(700)
            ss = page.evaluate("""() => ({ h3: document.querySelector('.sheet h3') ? document.querySelector('.sheet h3').textContent.trim() : null, today: document.getElementById('stToday') ? document.getElementById('stToday').textContent : null, total: document.getElementById('stTotal') ? document.getElementById('stTotal').textContent : null, install: document.getElementById('stInstall') ? document.getElementById('stInstall').textContent : null })""")
            check("E5 비공개 방문자 통계 — 비밀번호 시트 → 3712 → 오늘 56명 · 누적 1,234명 · 앱 실행 7명 · abacus 요청 전부 모의(실제 카운터 요청 0) · hit visitors-total/visitors-20261228/app-installs-total",
                  ps["h3"] == "비밀번호" and ps["pass"] and ps["pass"]["type"] == "password" and ps["pass"]["maxlength"] == 4
                  and ss["h3"] == "방문자 통계" and ss["today"] == "56명" and ss["total"] == "1,234명" and ss["install"] == "7명"
                  and ab.hit_keys() == ["visitors-total", "visitors-20261228", "app-installs-total"] and not ab.other
                  and all(h["ns"] == "habittree-github-io" for h in ab.hits),
                  [ps, ss, ab.hit_keys(), ab.other[:3]])
            ctx.close()

            # ================= F. 390×844 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows(3)), tag="F390:", init_script=NATIVE_INIT)
            onboard(page)
            t390 = page.evaluate(TODAY_JS)
            open_group(page)
            m390 = page.evaluate(TEAM_JS)
            c390 = m390["cards"][0] if m390["cards"] else None
            sun_c3 = (m390["sunRect"]["top"] + m390["sunRect"]["bottom"]) / 2
            tit_c3 = (m390["titleRect"]["top"] + m390["titleRect"]["bottom"]) / 2
            gap390 = m390["tabbar"]["top"] - m390["table"]["bottom"]
            cols390 = (m390["gridCols"] or "").split()
            check("F1 390×844 오늘 — 로고 그대로 · 66칸 한 화면 · 가로 넘침 0",
                  t390["brandVisible"] and t390["headHidden"] is True and t390["cells"] == 66 and t390["docH"] <= 844 and t390["sw"] <= 390,
                  [t390["brandVisible"], t390["cells"], t390["docH"]])
            check("F2 390×844 모임 상단바 — 로고 숨김 · '6:50 테이블' 해 아이콘과 같은 줄(중심 차 ≤ 3px) · 부제 한 줄(nowrap) + '3명 함께' 같은 줄 · 겹침 0 · 전광판 테이블 밖 · 상단바 76px 이하",
                  m390["brandDisplay"] == "none" and abs(sun_c3 - tit_c3) <= 3 and m390["subWS"] == "nowrap"
                  and abs(m390["subRect"]["h"] - m390["subLH"]) <= 1.5
                  and abs(m390["subRect"]["bottom"] - m390["countRect"]["bottom"]) <= 2
                  and m390["subRect"]["right"] < m390["countRect"]["left"]
                  and m390["boardInTable"] is False and m390["boardTape"] == "none|none"
                  and m390["topbar"]["h"] <= 76 and m390["sw"] <= 390,
                  [m390["brandDisplay"], sun_c3, tit_c3, m390["subRect"], m390["countRect"], m390["topbar"]])
            check("F3 390×844 모임 2열 — 2트랙(179px 179px) · 사진 158px 둥근 모서리 15px · 캡션 한 줄(넘침 0) · 새 워터마크 우상단(폭 44% · 여백 5%) · 커피잔 1개 겹침 0 · 테이블 탭바 바로 위(여백 16~40 · 높이 ≥600) · 한 화면",
                  len(cols390) == 2 and cols390[0] == cols390[1] == "179px" and c390 and c390["shot"]["w"] == 158 and c390["radius"] == "15px"
                  and c390["capScrollW"] <= c390["capClientW"] and c390["wm"] and c390["wm"]["display"] == "block"
                  and abs(c390["wm"]["rect"]["w"] / c390["shot"]["w"] - 0.44) <= 0.02
                  and not any(intersects(c["rect"], m390["cupSpot"]) for c in m390["cards"])
                  and m390["seated"] == 3 and m390["empties"] == 1 and m390["table"]["h"] >= 600 and 16 <= gap390 <= 40
                  and m390["docH"] <= 844 and m390["sw"] <= 390,
                  [cols390, c390 and c390["shot"], c390 and c390["capScrollW"], c390 and c390["wm"], m390["table"], gap390, m390["docH"]])
            shot(page, "09-group-390.png")
            ctx.close()

            # ================= G. 버전 문자열·캐시 =================
            def fetch(path):
                with urllib.request.urlopen(base_root.rstrip("/") + path, timeout=15) as r:
                    return r.read().decode("utf-8", "replace")
            try:
                idx = fetch("/index.html?qa=1")
                swj = fetch("/sw.js?qa=1")
                man = fetch("/manifest.json?qa=1")
                dat = fetch("/js/data.js?qa=1")
                check("G1 버전 20261228-68 — index.html ?v=20261228-68 · manifest.json ?v=20261228-68 · data.js version '20261228-68' · sw.js CACHE 'habitgarden-20261228-68'(이전 67 캐시 아님)",
                      "styles.css?v=20261228-68" in idx and "js/app.js?v=20261228-68" in idx and "?v=20261228-68" in man
                      and "version: '20261228-68'" in dat and "var CACHE = 'habitgarden-20261228-68'" in swj
                      and "habitgarden-20261228-67" not in swj,
                      [("20261228-68" in idx), ("20261228-68" in man), ("version: '20261228-68'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
            except Exception as ex:
                check("G1 버전 20261228-68 — 파일 확인", False, str(ex))

            check("Z1 JS 오류·콘솔 에러 0건 (abacus·API 모두 로컬 모의 응답)", len(js_errors) == 0, js_errors[:6])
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
