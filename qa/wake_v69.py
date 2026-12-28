r"""아침나무 v20261228-69 QA (360×780 · 390×844) —
⓪ 모임 탭 상단: 오늘 탭과 같은 왼쪽 위 '🌳 아침나무' 로고 옆에 '6:50 테이블' 제목 나란히 ·
   부제 '서로 다른 공간, 같은 아침.' 완전 삭제 · 해(설정) 아이콘 그대로 · 그 아래 'N명 함께' 작게
① 아침 전광판을 다시 우드 테이블 안 맨 위(상단 패딩 안쪽)로 — 작은 테이프 두 쪽 · 크림색 반투명 띠 ·
   탭 → '오늘 아침 한마디' 시트 · 가로 마퀴(tblBoardScroll) · localStorage tinyme.board.v1
② 2열 큰 폴라로이드 복원 — 흰 테두리 + 상단 마스킹 테이프 + 미세한 기울기 + 그림자 + 하단 캡션
   ('• 룩말♡ · 11:47 나') · 3열 96px가 아닌 2열 큰 폭(360→156 · 390→166 · 사진 148/158px)
③ 사진 꽉 채우기 버그 수정 — 가로·세로·정사각 어떤 사진이든 .tbl-shot(1:1)을 빈 여백 없이 100% 채움
   (img.getBoundingClientRect() == .tbl-shot 경계 · object-fit:cover · display:block)
④ 기존 v68 기능 유지 — 워터마크(새싹+아침나무+MORNING TREE) · 원터치 좋아요(♥ N) · 시간 외 표시 ·
   우하단 빈 커피잔 1개 · 오늘↔모임 스와이프 · 4단계 온보딩(3/4 닉네임) · 방문자 통계(3712) · 버전 20261228-69
   · 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v69.py [--base URL] [--local]
"""
import argparse
import base64
import copy
import datetime
import functools
import io
import json
import pathlib
import sys
import threading
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-69"
SHOTS = ROOT / "qa" / "shots" / "wake69"
OUT = ROOT / "qa" / "wake_v69.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = "2026-12-28"


def dt(h, m, s=0):
    return datetime.datetime(2026, 12, 28, h, m, s, tzinfo=KST)


def make_photo(w, h, color, label):
    """QA용 가로/세로/정사각 사진(data URL JPEG) — 실제 기기 사진 대신 비율만 다르게 만듭니다."""
    im = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 255), width=8)
    d.line([(0, 0), (w, h)], fill=(255, 240, 0), width=12)
    d.rectangle([0, h // 2 - 4, w, h // 2 + 4], fill=(255, 255, 255))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


PHOTOS = {
    "portrait": make_photo(720, 1280, (42, 86, 124), "P"),
    "portrait34": make_photo(720, 960, (124, 64, 42), "Q"),
    "square": make_photo(720, 720, (62, 124, 66), "S"),
    "landscape": make_photo(1280, 720, (124, 104, 34), "L"),
}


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
    segs: segs.length,
    h1: ov.querySelector('h1') ? ov.querySelector('h1').textContent.replace(/\s+/g,' ').trim() : null,
    nextBtn: (() => { const b = ov.querySelector('.ob-actions [data-action="obNext"]'); return b ? { txt: b.textContent.trim() } : null; })(),
    saveBtn: (() => { const b = ov.querySelector('.ob-actions [data-action="obSave"]'); return b ? b.textContent.trim() : null; })(),
    nickLabel: nk ? (nk.querySelector('h2') ? nk.querySelector('h2').textContent.trim() : null) : null,
    nickAria: inp ? inp.getAttribute('aria-label') : null,
    nickPh: inp ? inp.placeholder : null, nickMax: inp ? inp.maxLength : null,
    alarmRows: ov.querySelectorAll('.alarm-row').length,
    alarmNotice: ov.querySelector('.alarm-notice') ? ov.querySelector('.alarm-notice').textContent.replace(/\s+/g,' ').trim() : null,
    toggle: (() => { const t = document.getElementById('setAlarmEnabled'); return t ? t.checked : null; })(),
    hasPurpose: !!document.getElementById('fWakePurpose'),
    txt: ov.textContent.replace(/\s+/g,' ').trim(),
    sw: document.documentElement.scrollWidth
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
    cells: q ? q.querySelectorAll('.wc-cell').length : 0,
    groups: q ? Array.from(q.querySelectorAll('.wc-grp')).map(g => g.children.length) : [],
    actions: q ? Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()) : [],
    brandVisible: brand ? brand.getClientRects().length > 0 : false,
    brandDisplay: brand ? getComputedStyle(brand).display : null,
    brandRect: rec(brand), headHidden: head ? head.hidden : null, topbar: rec(tb),
    shellCls: document.getElementById('appShell').className,
    groupTitle: !!(head && !head.hidden && head.querySelector('.tbl-title')),
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top)
  };
}"""

TEAM_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
  const recf = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t: +b.top.toFixed(2), b: +b.bottom.toFixed(2), l: +b.left.toFixed(2), r: +b.right.toFixed(2), w: +b.width.toFixed(2), h: +b.height.toFixed(2)}; };
  const q = s => document.querySelector(s);
  const g = document.getElementById('view-group');
  const brand = q('.brand'), head = q('#teamHead'), tb = q('.topbar');
  const title = q('.tbl-title'), count = q('.tbl-count'), sun = q('.top-actions .icon-btn');
  const table = q('.tbl-table'), board = q('.tbl-board'), grid = q('.tbl-grid'), cupZone = q('.tbl-cup-zone');
  const seats = Array.from(g.querySelectorAll('.tbl-seat'));
  const seated = seats.filter(s => s.classList.contains('is-seated'));
  const bd = board;
  const bTrack = bd ? bd.querySelector('.tbl-board-track') : null;
  const bSeqs = bd ? Array.from(bd.querySelectorAll('.tbl-board-seq')) : [];
  const bWin = bd ? bd.querySelector('.tbl-board-win') : null;
  const brandImg = brand ? brand.querySelector('.brand-mark img') : null;
  const cards = seated.map(s => {
    const pola = s.querySelector('.tbl-pola'), tape = s.querySelector('.tbl-tape');
    const shot = s.querySelector('.tbl-shot'), cap = s.querySelector('.tbl-cap');
    const wm = s.querySelector('.wake-wm'), fit = s.querySelector('.ph-fit'), like = s.querySelector('.tbl-like');
    const img = s.querySelector('.cafe-photo');
    const pc = pola ? getComputedStyle(pola) : null;
    const ic = img ? getComputedStyle(img) : null;
    const sc = shot ? getComputedStyle(shot) : null;
    return {
      cls: s.className, aria: s.getAttribute('aria-label'), pressed: s.getAttribute('aria-pressed'),
      rect: recf(s),
      isMine: s.classList.contains('is-mine'), isOfftime: s.classList.contains('is-offtime'), isLiked: s.classList.contains('is-liked'),
      stamped: fit ? fit.getAttribute('data-stamped') : null,
      hasPhoto: !!img, hasIllus: !!(s.querySelector('.ph-fit.is-illus') && s.querySelector('.ph-fit.is-illus svg')),
      pola: pola ? {
        rect: recf(pola), offW: pola.offsetWidth, offH: pola.offsetHeight,
        bgImage: pc.backgroundImage, bgColor: pc.backgroundColor, padding: pc.padding, radius: pc.borderRadius,
        shadow: pc.boxShadow, transform: pc.transform, rotVar: pola.style.getPropertyValue('--rot'),
        overflow: pc.overflow
      } : null,
      tape: tape ? {
        rect: recf(tape), offW: tape.offsetWidth, offH: tape.offsetHeight, offT: tape.offsetTop, offL: tape.offsetLeft,
        bg: getComputedStyle(tape).backgroundImage, radius: getComputedStyle(tape).borderRadius
      } : null,
      shot: shot ? { rect: recf(shot), offW: shot.offsetWidth, offH: shot.offsetHeight, offT: shot.offsetTop, offL: shot.offsetLeft, radius: sc.borderRadius, bg: sc.backgroundColor } : null,
      fit: fit ? { rect: recf(fit), display: getComputedStyle(fit).display } : null,
      img: img ? {
        rect: recf(img), natural: [img.naturalWidth, img.naturalHeight],
        css: { display: ic.display, width: ic.width, height: ic.height, objectFit: ic.objectFit, objectPosition: ic.objectPosition, maxW: ic.maxWidth, maxH: ic.maxHeight }
      } : null,
      imgCss: ic ? { objectFit: ic.objectFit, display: ic.display } : null,
      cap: cap ? {
        rect: recf(cap), offH: cap.offsetHeight, txt: cap.textContent.replace(/\s+/g, ' ').trim(),
        ws: getComputedStyle(cap).whiteSpace, scrollW: cap.scrollWidth, clientW: cap.clientWidth,
        nickColor: s.querySelector('.tbl-nick') ? getComputedStyle(s.querySelector('.tbl-nick')).color : null,
        timeColor: s.querySelector('.tbl-time') ? getComputedStyle(s.querySelector('.tbl-time')).color : null,
        nickSize: s.querySelector('.tbl-nick') ? getComputedStyle(s.querySelector('.tbl-nick')).fontSize : null,
        timeSize: s.querySelector('.tbl-time') ? getComputedStyle(s.querySelector('.tbl-time')).fontSize : null,
        dot: s.querySelector('.tbl-dot') ? { cls: s.querySelector('.tbl-dot').className, bg: getComputedStyle(s.querySelector('.tbl-dot')).backgroundColor, sh: getComputedStyle(s.querySelector('.tbl-dot')).boxShadow } : null,
        me: s.querySelector('.tbl-me') ? s.querySelector('.tbl-me').textContent.trim() : null,
        meBg: s.querySelector('.tbl-me') ? getComputedStyle(s.querySelector('.tbl-me')).backgroundColor : null,
        insidePola: !!(pola && pola.contains(cap))
      } : null,
      like: like ? { txt: like.textContent.replace(/\s+/g, ' ').trim(), on: like.classList.contains('is-on'), rect: recf(like), aria: like.getAttribute('aria-label'), insidePola: !!(pola && pola.contains(like)) } : null,
      wm: wm ? {
        display: getComputedStyle(wm).display, rect: recf(wm), text: wm.textContent,
        svg: !!wm.querySelector('svg'), ic: !!wm.querySelector('.wake-wm-ic'),
        name: wm.querySelector('.wake-wm-name') ? wm.querySelector('.wake-wm-name').textContent : null,
        sub: wm.querySelector('.wake-wm-sub') ? wm.querySelector('.wake-wm-sub').textContent : null,
        filter: getComputedStyle(wm).filter, bg: getComputedStyle(wm).backgroundColor, border: getComputedStyle(wm).borderStyle,
        offW: wm.offsetWidth, offH: wm.offsetHeight, offL: wm.offsetLeft, offT: wm.offsetTop,
        fitW: fit ? fit.offsetWidth : null, fitH: fit ? fit.offsetHeight : null
      } : null
    };
  });
  const bodyTxt = document.body.innerText || '';
  const groupTxt = g.innerText || '';
  return {
    view: g.hidden ? 'today' : 'group',
    shellCls: document.getElementById('appShell').className,
    brandDisplay: brand ? getComputedStyle(brand).display : null,
    brandVisible: brand ? brand.getClientRects().length > 0 : false,
    brandRect: recf(brand),
    brandLogo: brandImg ? { src: brandImg.getAttribute('src'), natural: [brandImg.naturalWidth, brandImg.naturalHeight], loaded: brandImg.complete && brandImg.naturalWidth > 0, rect: recf(brandImg) } : null,
    brandText: brand ? brand.querySelector('.brand-text') ? brand.querySelector('.brand-text').textContent.trim() : null : null,
    headHidden: head ? head.hidden : null,
    headInTopbar: !!(head && tb && tb.contains(head)),
    titleInTopbar: !!(title && tb && tb.contains(title)),
    title: title ? title.textContent.replace(/\s+/g, ' ').trim() : null, titleRect: recf(title),
    count: count ? count.textContent.replace(/\s+/g, ' ').trim() : null, countRect: recf(count), countAria: count ? count.getAttribute('aria-label') : null,
    countFontSize: count ? getComputedStyle(count).fontSize : null,
    sunRect: recf(sun), sunVisible: sun ? sun.getClientRects().length > 0 : false, topbar: recf(tb),
    subCount: document.querySelectorAll('.tbl-sub').length,
    subInBody: bodyTxt.indexOf('서로 다른 공간') >= 0,
    subInGroup: groupTxt.indexOf('서로 다른 공간') >= 0,
    subInTopbar: tb ? (tb.innerText || '').indexOf('서로 다른 공간') >= 0 : null,
    topbarText: tb ? (tb.innerText || '').replace(/\s+/g, ' ').trim() : null,
    board: recf(board), boardCls: board ? board.className : null, boardTxt: bd ? bd.textContent.replace(/\s+/g, ' ').trim() : null,
    boardAction: board ? board.getAttribute('data-action') : null,
    boardInTable: !!(board && table && table.contains(board)),
    boardFirstInTable: !!(board && table && table.firstElementChild === board),
    boardBeforeGrid: !!(board && grid && (board.compareDocumentPosition(grid) & Node.DOCUMENT_POSITION_FOLLOWING)),
    boardTape: board ? (getComputedStyle(board, '::before').content + '|' + getComputedStyle(board, '::after').content) : null,
    boardTapeW: board ? getComputedStyle(board, '::before').width : null,
    boardBg: board ? getComputedStyle(board).backgroundImage : null,
    boardRadius: board ? getComputedStyle(board).borderRadius : null,
    boardAnim: bTrack ? getComputedStyle(bTrack).animationName : null,
    boardDur: bTrack ? getComputedStyle(bTrack).animationDuration : null,
    boardIter: bTrack ? getComputedStyle(bTrack).animationIterationCount : null,
    boardTiming: bTrack ? getComputedStyle(bTrack).animationTimingFunction : null,
    boardSeqs: bSeqs.length, boardSeq0: bSeqs[0] ? bSeqs[0].textContent.trim() : null,
    boardSeqW: bSeqs[0] ? Math.round(bSeqs[0].scrollWidth) : 0, boardWinW: bWin ? Math.round(bWin.clientWidth) : 0,
    boardSecondAria: bSeqs.length > 1 ? bSeqs[1].getAttribute('aria-hidden') : null,
    table: recf(table), grid: recf(grid), gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null,
    cupZone: recf(cupZone), cupSpot: recf(q('.tbl-spot')), cupSvg: !!q('.tbl-cup-svg'),
    seats: seats.map(s => ({
      cls: s.className, rect: recf(s), inCupZone: !!(cupZone && cupZone.contains(s)), isEmpty: s.classList.contains('is-empty'),
      spot: recf(s.querySelector('.tbl-spot')), cup: !!s.querySelector('.tbl-cup-svg'), aria: s.getAttribute('aria-label')
    })),
    seated: seated.length, empties: seats.filter(s => s.classList.contains('is-empty')).length,
    cards, polaCount: document.querySelectorAll('.tbl-pola').length, tapeCount: document.querySelectorAll('.tbl-tape').length,
    cardCount: document.querySelectorAll('.tbl-card').length,
    tabbar: recf(q('.tabbar')), docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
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
    wmBand: region(0.50, 0.03, 0.47, 0.21),
    wmInner: region(0.56, 0.06, 0.32, 0.15),
    topMidLeft: region(0.30, 0.03, 0.18, 0.21),
    botLeft: region(0.0, 0.84, 0.60, 0.16)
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
        return bool(a and b and not (a["r"] <= b["l"] or a["l"] >= b["r"] or a["b"] <= b["t"] or a["t"] >= b["b"]))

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

    def seed_mine(page, photo_url, offtime=False, taken="2026-12-28T06:48:00+09:00", hhmm="06:48", id="lwmine1"):
        page.evaluate("""(o) => {
          const t = { checkins: [{ id: o.id, group_key: 'wake-650', nickname: '룩말♡', message: '기상 인증 · ' + o.hhmm + ' · 커피한잔', cheers: 1, days: 1, streak: 1, created_at: o.taken, date: '2026-12-28', mine: true, method: 'photo', reward: '커피한잔', taken_at: o.taken, target: '6:50', level: 1, photo: o.photo, stamped: true, offtime: !!o.offtime }], likes: {}, reacts: {} };
          localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(t));
        }""", {"photo": photo_url, "offtime": offtime, "taken": taken, "hhmm": hhmm, "id": id})
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(500)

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

    def fill_ok(card):
        """사진이 1:1 사진 영역(.tbl-shot)을 빈틈없이 꽉 채웠는지 — img 경계 == shot 경계 · object-fit cover."""
        if not card or not card.get("img") or not card.get("shot"):
            return False, None
        i, s = card["img"]["rect"], card["shot"]["rect"]
        css = card["img"]["css"]
        same = all(abs(i[k] - s[k]) <= 0.6 for k in ("t", "b", "l", "r", "w", "h"))
        fit_same = card.get("fit") and all(abs(card["fit"]["rect"][k] - s[k]) <= 0.6 for k in ("t", "b", "l", "r", "w", "h"))
        ok = (same and fit_same and abs(card["shot"]["offW"] - card["shot"]["offH"]) <= 1
              and css["objectFit"] == "cover" and css["display"] == "block"
              and css["maxW"] == "none" and css["maxH"] == "none")
        return ok, {"img": i, "shot": s, "fit": card["fit"] and card["fit"]["rect"], "css": css}

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 360×780 — 헤더 · 전광판(테이블 안) · 2열 큰 폴라로이드 (피드 3명) =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(3)), tag="A:", init_script=NATIVE_INIT)
            onboard(page)
            td0 = page.evaluate(TODAY_JS)
            check("A1 오늘 탭 — 상단 '아침나무' 로고 그대로 보임(display flex) · 모임용 제목 없음(#teamHead 숨김) · topbar 60px 그대로 · 66칸 카드 한 화면 · 가로 넘침 0",
                  td0["brandVisible"] and td0["brandDisplay"] == "flex" and td0["headHidden"] is True and not td0["groupTitle"]
                  and td0["topbar"]["h"] == 60 and td0["cells"] == 66 and td0["groups"] == [6, 30, 30]
                  and td0["docH"] <= 780 and td0["sw"] <= 360 and td0["actions"] == ["기상 인증하기"],
                  [td0["brandDisplay"], td0["headHidden"], td0["topbar"], td0["cells"], td0["docH"]])
            shot(page, "01-today-brand-360.png")
            open_group(page)
            m = page.evaluate(TEAM_JS)
            bc = (m["brandRect"]["t"] + m["brandRect"]["b"]) / 2
            tc = (m["titleRect"]["t"] + m["titleRect"]["b"]) / 2
            sc = (m["sunRect"]["t"] + m["sunRect"]["b"]) / 2
            check("A2 모임 탭 상단 — 오늘 탭과 같은 왼쪽 위 '🌳 아침나무' 로고 보임(display flex · logo.webp 로드 · '아침나무') · 해(설정) 아이콘 그대로 보임 · '6:50 테이블' 제목이 로고 바로 옆 같은 줄(브랜드와 겹침 0 · 세로 중심 차 ≤ 3px)",
                  m["view"] == "group" and m["brandDisplay"] == "flex" and m["brandVisible"]
                  and m["brandLogo"] and "assets/trees/logo.webp" in (m["brandLogo"]["src"] or "") and m["brandLogo"]["loaded"]
                  and m["brandText"] == "아침나무" and m["sunVisible"]
                  and m["title"] == "6:50 테이블" and m["titleInTopbar"] and m["headInTopbar"] and m["headHidden"] is False
                  and m["titleRect"]["l"] >= m["brandRect"]["r"] + 4 and m["titleRect"]["r"] <= m["sunRect"]["l"] - 4
                  and abs(bc - tc) <= 3 and abs(tc - sc) <= 3 and abs(bc - sc) <= 3,
                  [m["brandDisplay"], m["brandVisible"], m["brandText"], m["brandLogo"], m["title"], m["titleRect"], m["brandRect"], m["sunRect"]])
            check("A3 'N명 함께'는 오른쪽 해 아이콘 아래 작게 — '3명 함께' · 해 아이콘 바로 아래(count.top ≥ sun.bottom - 1) · 오른쪽 정렬(|right 차| ≤ 2) · 겹침 0 · 11.5px · 상단바 높이 76px 이하(두꺼워지지 않음)",
                  m["count"] == "3명 함께" and m["countAria"] == "3명 함께"
                  and m["countRect"]["t"] >= m["sunRect"]["b"] - 1 and m["countRect"]["t"] <= m["sunRect"]["b"] + 5
                  and abs(m["countRect"]["r"] - m["sunRect"]["r"]) <= 2
                  and m["countRect"]["b"] <= m["topbar"]["b"]
                  and not intersects(m["countRect"], m["titleRect"]) and not intersects(m["countRect"], m["sunRect"])
                  and m["countFontSize"] == "11.5px"
                  and m["topbar"]["h"] <= 76 and m["sw"] <= 360,
                  [m["count"], m["countRect"], m["sunRect"], m["topbar"], m["countFontSize"]])
            check("A4 부제 '서로 다른 공간, 같은 아침.' 완전 삭제 — .tbl-sub 0개 · 상단바/모임 화면/문서 어디에도 그 문구 없음 · 빈 전광판 안내도 '여기를 눌러 오늘 아침 한마디 남기기'만",
                  m["subCount"] == 0 and (not m["subInBody"]) and (not m["subInGroup"]) and (not m["subInTopbar"])
                  and m["boardTxt"] == "여기를 눌러 오늘 아침 한마디 남기기",
                  [m["subCount"], m["subInBody"], m["subInGroup"], m["boardTxt"]])
            check("A5 아침 전광판이 다시 우드 테이블 안 맨 위(상단 패딩 안쪽) — table.contains(board) true · 테이블 첫 요소 · 그리드보다 위 · 테이블 좌우 10px 안쪽(폭 320 = 테이블 340 - 20) · 높이 34 · 작은 테이프 두 쪽(::before/::after) · 크림색 반투명 띠 · 둥근 모서리 8px",
                  m["boardInTable"] and m["boardFirstInTable"] and m["boardBeforeGrid"]
                  and 8 <= m["board"]["t"] - m["table"]["t"] <= 12 and m["board"]["b"] < m["grid"]["t"]
                  and abs((m["board"]["l"] - m["table"]["l"]) - 10) <= 1 and abs((m["table"]["r"] - m["board"]["r"]) - 10) <= 1
                  and m["board"]["w"] == 320 and m["board"]["h"] == 34
                  and m["boardTape"] not in ("none|none", "normal|normal") and m["boardTapeW"] == "30px"
                  and "255, 250, 236" in (m["boardBg"] or "") and m["boardRadius"] == "8px",
                  [m["boardInTable"], m["boardFirstInTable"], m["board"], m["table"], m["boardTape"], m["boardBg"], m["boardRadius"]])
            gcols = (m["gridCols"] or "").split()
            c0 = m["cards"][0] if m["cards"] else None
            rot_ok = all(c["pola"] and c["pola"]["transform"] not in ("none", "") and "matrix(" in c["pola"]["transform"] for c in m["cards"])
            non_identity = all(c["pola"] and abs(float(c["pola"]["transform"].split("(")[1].split(",")[1])) > 0.005 for c in m["cards"] if c["pola"] and "matrix(" in c["pola"]["transform"])
            check("A6 2열 큰 폴라로이드 복원 — 그리드 2트랙(164px 164px) · .tbl-pola/.tbl-tape 각 3개(.tbl-card 0) · 폴라로이드 폭 156px(3열 96px의 1.6배 · 사진 148×148 사각) · 흰 테두리(#FFFEFB 그라데이션 · padding 4px) · 미세한 기울기(matrix, 0° 아님) · 그림자 있음 · radius 3px",
                  len(gcols) == 2 and gcols[0] == gcols[1] == "164px" and m["polaCount"] == 3 and m["tapeCount"] == 3 and m["cardCount"] == 0
                  and c0 and c0["pola"] and c0["pola"]["offW"] == 156 and c0["shot"]["offW"] == 148 and c0["shot"]["offH"] == 148
                  and "255, 254, 251" in (c0["pola"]["bgImage"] or "") and c0["pola"]["padding"].startswith("4px") and c0["pola"]["radius"] == "3px"
                  and rot_ok and non_identity and c0["pola"]["shadow"] not in ("none", "")
                  and c0["tape"] and c0["tape"]["offW"] == 36 and c0["tape"]["offH"] == 12
                  and abs(c0["tape"]["offL"] - c0["pola"]["offW"] / 2) <= 1.5
                  and c0["tape"]["offT"] < c0["shot"]["offT"] and c0["tape"]["rect"]["t"] < c0["shot"]["rect"]["b"],
                  [gcols, m["polaCount"], m["tapeCount"], m["cardCount"], c0 and c0["pola"], c0 and c0["tape"]])
            check("A7 캡션은 폴라로이드 하단 흰 여백 안 — '룩말♡ · 06:47' · cap.bottom ≈ pola.bottom · 높이 24px · 먹색(#3B3126) 닉네임 12px + 옅은 회색(#8A7457) 시간 10.5px · nowrap · 넘침 0 · 세이지 점",
                  c0 and c0["cap"] and c0["cap"]["insidePola"] and c0["cap"]["txt"] == "룩말♡ · 06:47"
                  and abs(c0["cap"]["rect"]["b"] - c0["pola"]["rect"]["b"]) <= 1.5 and c0["cap"]["offH"] == 24
                  and c0["cap"]["nickColor"] == "rgb(59, 49, 38)" and c0["cap"]["timeColor"] == "rgb(138, 116, 87)"
                  and c0["cap"]["nickSize"] == "12px" and c0["cap"]["timeSize"] == "10.5px"
                  and c0["cap"]["ws"] == "nowrap" and c0["cap"]["scrollW"] <= c0["cap"]["clientW"],
                  [c0 and c0["cap"], c0 and c0["pola"] and c0["pola"]["rect"]])
            wm0 = c0["wm"] if c0 else None
            wm_w = wm0["offW"] / wm0["fitW"] if wm0 and wm0["fitW"] else 0
            wm_mr = (wm0["fitW"] - wm0["offL"] - wm0["offW"]) / wm0["fitW"] if wm0 and wm0["fitW"] else 0
            wm_mt = wm0["offT"] / wm0["fitH"] if wm0 and wm0["fitH"] else 0
            check("A8 사진 우상단 '아침나무' 워터마크 유지 — 새싹 라인 아이콘 + '아침나무' + 'MORNING TREE' · 폭 44% · 오른쪽/위 여백 약 5% · 사진 안 우상단 · 박스/테두리 없음 · ♥ 2 배지와 겹침 0(배지도 폴라로이드 안)",
                  wm0 and wm0["display"] == "block" and wm0["svg"] and wm0["ic"] and wm0["name"] == "아침나무" and wm0["sub"] == "MORNING TREE"
                  and abs(wm_w - 0.44) <= 0.02 and 0.04 <= wm_mr <= 0.07 and 0.04 <= wm_mt <= 0.07
                  and wm0["rect"]["l"] >= c0["shot"]["rect"]["l"] and wm0["rect"]["r"] <= c0["shot"]["rect"]["r"] + 1
                  and wm0["rect"]["t"] >= c0["shot"]["rect"]["t"] and wm0["rect"]["b"] <= c0["shot"]["rect"]["b"]
                  and "drop-shadow" in (wm0["filter"] or "") and wm0["bg"] == "rgba(0, 0, 0, 0)" and wm0["border"] == "none"
                  and c0["like"] and c0["like"]["txt"] == "♥ 2" and c0["like"]["insidePola"]
                  and not intersects(c0["like"]["rect"], wm0["rect"]),
                  [wm0, round(wm_w, 3), round(wm_mr, 3), round(wm_mt, 3), c0 and c0["like"]])
            cup = m["seats"][-1] if m["seats"] else None
            overlap_cup = any(intersects(c["pola"]["rect"], m["cupSpot"]) for c in m["cards"])
            pair_overlap = any(intersects(m["cards"][i]["pola"]["rect"], m["cards"][j]["pola"]["rect"]) for i in range(len(m["cards"])) for j in range(i + 1, len(m["cards"])))
            check("A9 우하단 빈 커피잔 1개(96px) 고정 · 어떤 폴라로이드와도 겹침 0 · 옆 폴라로이드끼리도 겹침 0 · '빈 자리'",
                  cup and cup["isEmpty"] and cup["cup"] and cup["inCupZone"] and m["empties"] == 1
                  and m["cupSpot"]["w"] == 96 and (m["cupSpot"]["l"] + m["cupSpot"]["r"]) / 2 > m["table"]["l"] + m["table"]["w"] * 0.6
                  and (m["cupSpot"]["t"] + m["cupSpot"]["b"]) / 2 > m["table"]["t"] + m["table"]["h"] * 0.75
                  and not overlap_cup and not pair_overlap and cup["aria"] == "빈 자리",
                  [cup, m["cupSpot"], overlap_cup, pair_overlap])
            gap = m["tabbar"]["t"] - m["table"]["b"]
            check("A10 롱테이블 유지 — 3명 모두 2열(2+1) · 테이블 높이 600px 이상 · 탭바 위 여백 16~40px · 한 화면(docH ≤ 780) · 가로 넘침 0",
                  m["seated"] == 3 and len(m["cards"]) == 3 and m["table"]["h"] >= 600 and 16 <= gap <= 40
                  and m["docH"] <= 780 and m["sw"] <= 360,
                  [m["seated"], m["table"], gap, m["docH"]])
            shot(page, "02-group-header-360.png")

            # A11 좋아요 토글 (서버 행 ♥ 2 → ♥ 3 → ♥ 2)
            page.evaluate("""() => { const b = Array.from(document.querySelectorAll('.tbl-seat.is-seated')).find(s => s.querySelector('.tbl-like') && s.querySelector('.tbl-like').textContent.indexOf('2') >= 0); if (b) b.click(); }""")
            page.wait_for_timeout(700)
            mlike = page.evaluate(TEAM_JS)
            l1c = next((c for c in mlike["cards"] if c["hasIllus"] and c["like"] and c["like"]["txt"].endswith("3")), None)
            page.evaluate("""() => { const b = Array.from(document.querySelectorAll('.tbl-seat.is-seated')).find(s => s.querySelector('.tbl-like') && s.querySelector('.tbl-like').textContent.indexOf('3') >= 0); if (b) b.click(); }""")
            page.wait_for_timeout(700)
            mlike2 = page.evaluate(TEAM_JS)
            l2c = next((c for c in mlike2["cards"] if c["hasIllus"] and c["like"] and c["like"]["txt"] == "♥ 2"), None)
            check("A11 폴라로이드 원터치 좋아요 — 탭하면 ♥ 2 → ♥ 3(is-on · aria-pressed=true · PATCH cheers=3) · 다시 탭하면 ♥ 2(is-on 해제 · PATCH cheers=2) · 시트 안 열림",
                  l1c is not None and l1c["like"]["on"] and l1c["pressed"] == "true" and mlike["sheet"] is False
                  and api.patches and api.patches[-1]["body"].get("cheers") == 2 and len(api.patches) >= 2
                  and any(p["body"].get("cheers") == 3 for p in api.patches)
                  and l2c is not None and (not l2c["like"]["on"]) and l2c["pressed"] == "false",
                  [l1c and l1c["like"], l2c and l2c["like"], api.patches[-2:]])

            # A12 전광판 탭 → 한마디 시트 → 등록 → 마퀴 · 여전히 테이블 안
            page.locator(".tbl-board").click()
            page.wait_for_timeout(520)
            bs = page.evaluate(BOARD_SHEET_JS)
            page.fill("#boardInput", "오늘도 힘내요!")
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(700)
            mb = page.evaluate(TEAM_JS)
            bstate = state(page)
            check("A12 전광판(테이블 안) 탭 → '아침 전광판 · 오늘 아침 한마디' 시트(maxlength 30 · '올리기') → 등록 즉시 띠에 반영 · 왼쪽으로 천천히 무한 흐름(tblBoardScroll · linear · infinite · 두 벌 복제 · 한 벌이 창 폭보다 김) · 여전히 테이블 안 · localStorage tinyme.board.v1 저장",
                  bs and bs["h3"] == "오늘 아침 한마디" and bs["kicker"] == "아침 전광판" and bs["maxlength"] == 30 and bs["save"] == "올리기"
                  and mb["boardTxt"] and "오늘도 힘내요!" in mb["boardTxt"] and "is-empty" not in (mb["boardCls"] or "")
                  and mb["boardInTable"] and mb["boardFirstInTable"]
                  and mb["boardAnim"] == "tblBoardScroll" and mb["boardIter"] == "infinite" and mb["boardTiming"] == "linear"
                  and mb["boardSeqs"] == 2 and mb["boardSecondAria"] == "true" and mb["boardSeqW"] > mb["boardWinW"]
                  and "오늘도 힘내요!" in json.dumps(bstate["board"], ensure_ascii=False),
                  [bs, mb["boardTxt"], mb["boardAnim"], mb["boardSeqs"], mb["boardSeqW"], mb["boardWinW"]])
            shot(page, "03-group-board-say-360.png")

            # A13 스와이프: 모임 ↔ 오늘 (헤더 전환)
            swipe(page, 60, 620, 240, 626)
            t_back = page.evaluate(TODAY_JS)
            swipe(page, 300, 430, 120, 434)
            g_back = page.evaluate(TEAM_JS)
            check("A13 오늘↔모임 좌우 스와이프 — 오른쪽 스와이프: 모임→오늘(로고 그대로 보임 · #teamHead 숨김 · topbar 60) · 왼쪽 스와이프: 오늘→모임(로고 옆 '6:50 테이블' · .tbl-sub 없음) · 가로 넘침 0",
                  t_back["brandVisible"] and t_back["headHidden"] is True and not t_back["groupTitle"] and t_back["hasCard"] and t_back["topbar"]["h"] == 60
                  and g_back["brandVisible"] and g_back["brandDisplay"] == "flex" and g_back["titleInTopbar"] and g_back["title"] == "6:50 테이블"
                  and g_back["subCount"] == 0 and g_back["sw"] <= 360,
                  [t_back["brandVisible"], t_back["headHidden"], t_back["topbar"], g_back["brandDisplay"], g_back["titleInTopbar"]])
            ctx.close()

            # ================= B. 사진 꽉 채우기 — 세로(9:16 · 3:4) · 정사각 · 가로 =================
            ratio_label = {"portrait": ("세로 9:16", 720, 1280), "portrait34": ("세로 3:4", 720, 960),
                           "square": ("정사각", 720, 720), "landscape": ("가로 16:9", 1280, 720)}
            for key, purl in PHOTOS.items():
                ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(2)), tag="B%s:" % key, init_script=NATIVE_INIT)
                onboard(page)
                seed_mine(page, purl)
                open_group(page)
                mbp = page.evaluate(TEAM_JS)
                my = mbp["cards"][0] if mbp["cards"] else None
                okp, det = fill_ok(my)
                lbl, ew, eh = ratio_label[key]
                nw, nh = my["img"]["natural"] if my and my["img"] else (0, 0)
                check("B-%s 사진 꽉 채우기(%s %d×%d) — img 경계 == .tbl-shot 경계(빈 여백 0 · letterbox 0) · .ph-fit == .tbl-shot · object-fit:cover · display:block · 1:1 사진 148×148 · 내 폴라로이드 '룩말♡ · 06:48 나'" % (key, lbl, nw, nh),
                      okp and my and my["isMine"] and my["hasPhoto"] and (nw, nh) == (ew, eh)
                      and my["cap"]["me"] == "나" and "룩말♡ · 06:48" in my["cap"]["txt"]
                      and my["cap"]["dot"] and "is-off" not in my["cap"]["dot"]["cls"],
                      [det, my and my["img"] and my["img"]["natural"], my and my["cap"] and my["cap"]["txt"]])
                if key in ("portrait", "landscape"):
                    shot(page, "04-group-photo-%s-360.png" % key)
                ctx.close()

            # ================= C. 카메라 기상 인증(성공 06:48) → 모임 폴라로이드(가로 사진도 꽉) =================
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
            wb, wi = (pix or {}).get("wmBand", {}), (pix or {}).get("wmInner", {})
            check("C1 성공 인증(06:48) 미리보기 — '기상 인증 완료' · Canvas 합성 사진(JPEG) 우상단 새 '아침나무' 워터마크(새싹+아침나무+MORNING TREE) · 좌하단 날짜·시간 · '2026.12.28 06:48'",
                  ws["done"] == "기상 인증 완료" and ws["imgSrc"].startswith("data:image/jpeg") and ws["prevCap"] == "2026.12.28 06:48"
                  and pix and wb.get("bright", 0) >= 1800 and wi.get("vb", 0) >= 600
                  and pix.get("topMidLeft", {}).get("vb", 999) < wi.get("vb", 0) * 0.6
                  and pix.get("botLeft", {}).get("bright", 0) >= 400,
                  [ws, pix and {k: pix[k] for k in ("w", "h", "wmBand", "wmInner", "topMidLeft", "botLeft")}])
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_selector(".gift-card", timeout=6000)
            page.wait_for_timeout(1000)
            page.locator(".gift-ok").click()
            page.wait_for_timeout(650)
            open_group(page)
            mc = page.evaluate(TEAM_JS)
            my = mc["cards"][0] if mc["cards"] else None
            okc, detc = fill_ok(my)
            check("C2 모임 내 내 폴라로이드 — 촬영 사진(가로 640×480)이 1:1 사진 영역을 꽉 채움(img 경계 == .tbl-shot · cover) · data-stamped=1 · 오버레이 워터마크 display none(합성본과 이중 겹침 0) · '나' 라벨 · 채운 크림 점 · '룩말♡ · 06:48' · 4명 함께 · 커피잔 겹침 0",
                  okc and my and my["isMine"] and my["hasPhoto"] and my["stamped"] == "1"
                  and my["wm"] and my["wm"]["display"] == "none" and my["cap"]["me"] == "나"
                  and my["cap"]["dot"] and "is-off" not in my["cap"]["dot"]["cls"]
                  and (my["cap"]["txt"] or "").startswith("룩말♡ · 06:48")
                  and mc["count"] == "4명 함께" and mc["seated"] == 4
                  and not any(intersects(c["pola"]["rect"], mc["cupSpot"]) for c in mc["cards"]),
                  [detc, my and my["stamped"], my and my["wm"] and my["wm"]["display"], mc["count"]])
            shot(page, "05-group-my-photo-360.png")
            ctx.close()

            # ================= D. 시간 외 사진(세로) 표시 · 시드 =================
            ctx, page, api, ab = new_ctx(browser, dt(10, 24, 20), api=MockAPI(feed_rows(2)), tag="D:", init_script=NATIVE_INIT)
            onboard(page, nick="룩말♡")
            seed_mine(page, PHOTOS["portrait"], offtime=True, taken="2026-12-28T10:24:00+09:00", hhmm="10:24")
            open_group(page)
            mo = page.evaluate(TEAM_JS)
            of = mo["cards"][0] if mo["cards"] else None
            oko, deto = fill_ok(of)
            check("D1 시간 외 사진(세로 720×1280 · 10:24) → 모임 폴라로이드 — 사진 꽉 채움(cover) · is-offtime · 점 빈 링(투명 bg · inset ring) · 시각 한 톤 옅게(#A3927C) · '룩말♡ · 10:24 나' · '3명 함께' · 커피잔 겹침 0",
                  oko and of and of["isOfftime"] and of["isMine"]
                  and of["cap"]["dot"] and "is-off" in of["cap"]["dot"]["cls"]
                  and of["cap"]["dot"]["bg"] == "rgba(0, 0, 0, 0)" and "inset" in (of["cap"]["dot"]["sh"] or "")
                  and of["cap"]["timeColor"] == "rgb(163, 146, 124)" and "10:24" in (of["cap"]["txt"] or "") and of["cap"]["me"] == "나"
                  and mo["count"] == "3명 함께" and mo["seated"] == 3,
                  [deto, of and of["cap"], mo["count"]])
            shot(page, "06-group-offtime-360.png")
            ctx.close()

            # ================= E. 인원수 시나리오 0 / 1 / 2 / 4명 (360×780) =================
            scen = {}
            for n in (0, 1, 2, 4):
                ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(n)), tag="E%d:" % n, init_script=NATIVE_INIT)
                onboard(page)
                open_group(page)
                scen[n] = page.evaluate(TEAM_JS)
                if n in (0, 4):
                    shot(page, "07-group-%dpeople-360.png" % n, full=True)
                ctx.close()
            m0 = scen[0]
            check("E1 0명 — '빈 테이블' · 빈 전광판('여기를 눌러 오늘 아침 한마디 남기기'만 · '서로 다른 공간' 없음) 테이블 안 맨 위 · 폴라로이드 0 · 커피잔 1개 · 한 화면 · 가로 넘침 0",
                  m0["count"] == "빈 테이블" and m0["seated"] == 0 and m0["empties"] == 1 and m0["cupSvg"]
                  and "tbl-board is-empty" in (m0["boardCls"] or "") and m0["boardTxt"] == "여기를 눌러 오늘 아침 한마디 남기기"
                  and m0["boardInTable"] and m0["boardFirstInTable"] and (not m0["subInBody"])
                  and m0["docH"] <= 780 and m0["sw"] <= 360,
                  [m0["count"], m0["seated"], m0["boardCls"], m0["boardTxt"], m0["docH"]])
            m1 = scen[1]
            check("E2 1명 — '1명 함께' · 폴라로이드 1장(156px · 사진 148px) 2열 첫 칸 · 캡션 한 줄 · 커피잔과 겹침 0 · 한 화면",
                  m1["count"] == "1명 함께" and m1["seated"] == 1 and m1["empties"] == 1
                  and len((m1["gridCols"] or "").split()) == 2 and m1["cards"][0]["pola"]["offW"] == 156
                  and m1["cards"][0]["shot"]["offW"] == 148
                  and m1["cards"][0]["cap"]["scrollW"] <= m1["cards"][0]["cap"]["clientW"]
                  and not any(intersects(c["pola"]["rect"], m1["cupSpot"]) for c in m1["cards"])
                  and m1["docH"] <= 780 and m1["sw"] <= 360,
                  [m1["count"], m1["seated"], m1["gridCols"], m1["cards"][0]["pola"] if m1["cards"] else None])
            m2 = scen[2]
            same_row2 = abs(m2["cards"][0]["pola"]["rect"]["t"] - m2["cards"][1]["pola"]["rect"]["t"]) <= 4
            pair2 = intersects(m2["cards"][0]["pola"]["rect"], m2["cards"][1]["pola"]["rect"])
            check("E3 2명 — '2명 함께' · 두 폴라로이드가 한 줄(같은 row) · 2열 폭 동일(156px) · 서로 겹침 0 · 커피잔 겹침 0 · 테이블 탭바 바로 위 · 한 화면",
                  m2["count"] == "2명 함께" and m2["seated"] == 2 and m2["empties"] == 1 and same_row2
                  and m2["cards"][0]["pola"]["offW"] == m2["cards"][1]["pola"]["offW"] == 156
                  and not pair2 and not any(intersects(c["pola"]["rect"], m2["cupSpot"]) for c in m2["cards"])
                  and m2["table"]["h"] >= 600 and 16 <= m2["tabbar"]["t"] - m2["table"]["b"] <= 40
                  and m2["docH"] <= 780 and m2["sw"] <= 360,
                  [m2["count"], m2["seated"], [c["pola"]["rect"]["t"] for c in m2["cards"]], pair2, m2["table"], m2["docH"]])
            m4 = scen[4]
            rows4 = sorted(set(round(c["pola"]["rect"]["t"] / 20) for c in m4["cards"]))
            pair4 = any(intersects(m4["cards"][i]["pola"]["rect"], m4["cards"][j]["pola"]["rect"]) for i in range(len(m4["cards"])) for j in range(i + 1, len(m4["cards"])))
            check("E4 4명 — '4명 함께' · 2열×2행 · 서로 겹침 0 · 그리드가 커피잔 영역 위에서 끝남(grid.bottom ≤ cupZone.top - 8) · 커피잔 겹침 0 · 가로 넘침 0",
                  m4["count"] == "4명 함께" and m4["seated"] == 4 and len(rows4) == 2 and not pair4
                  and m4["grid"]["b"] <= m4["cupZone"]["t"] - 8
                  and not any(intersects(c["pola"]["rect"], m4["cupSpot"]) for c in m4["cards"])
                  and m4["sw"] <= 360,
                  [m4["count"], m4["seated"], rows4, pair4, m4["grid"], m4["cupZone"]])

            # ================= F. 3/4 '닉네임' 라벨 + 설정/방문자 통계 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(2)), tag="F:", init_script=NATIVE_INIT)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            page.wait_for_timeout(220)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#obNick", timeout=5000)
            page.wait_for_timeout(260)
            o3 = page.evaluate(OB_JS)
            check("F1 3/4 '이름과 기상송을 정해요' — 라벨 '닉네임' · '모임 이름' 없음 · placeholder '예: 룩말♡' · maxlength 16 · 기상송 6곡 · 안내 띠 · 4칸 '3 / 4' · '다음'",
                  o3 and o3["meta"] == "3 / 4" and o3["segs"] == 4 and o3["h1"] == "이름과 기상송을 정해요"
                  and o3["nickLabel"] == "닉네임" and o3["nickAria"] == "닉네임" and "모임 이름" not in (o3["txt"] or "")
                  and o3["nickPh"] == "예: 룩말♡" and o3["nickMax"] == 16 and o3["alarmRows"] == 6
                  and o3["alarmNotice"] and "알람이 꺼지지 않아요" in o3["alarmNotice"] and o3["toggle"] is True
                  and o3["nextBtn"] and o3["nextBtn"]["txt"] == "다음" and o3["sw"] <= 360,
                  [o3 and o3["nickLabel"], o3 and o3["nickAria"], o3 and o3["meta"]])
            shot(page, "08-onboarding-3-nickname-360.png", full=True)
            page.fill("#obNick", "아침산책")
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(260)
            o4 = page.evaluate(OB_JS)
            check("F2 4/4 '환경과 보상을 정해요' — '일어나서 하고 싶은 일 (인증사진 찍기)' · '세팅 예시' 없음 · 저장 버튼 · 가로 넘침 0",
                  o4 and o4["meta"] == "4 / 4" and o4["h1"] == "환경과 보상을 정해요" and o4["hasPurpose"] and o4["saveBtn"] and "습관 시작!" in o4["saveBtn"]
                  and "세팅 예시" not in (o4["txt"] or "") and o4["sw"] <= 360,
                  [o4 and o4["meta"], o4 and o4["h1"], o4 and o4["saveBtn"]])
            page.fill("#fWakePurpose", "커피한잔")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            st_f = state(page)
            open_group(page)
            me = page.evaluate(TEAM_JS)
            check("F3 3/4에서 정한 닉네임 '아침산책' 저장 → tinyme.nick.v1 '아침산책' · 모임 탭은 2열 폴라로이드(156px) 그대로 · '2명 함께' · 상단바 로고 옆 제목 정상",
                  st_f["nick"] == "아침산책" and len((me["gridCols"] or "").split()) == 2 and me["cards"][0]["pola"]["offW"] == 156
                  and me["count"] == "2명 함께" and me["titleInTopbar"] and me["brandVisible"],
                  [st_f["nick"], me["gridCols"], me["count"]])
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(420)
            stset = page.evaluate("""() => {
              const ov = document.querySelector('#overlayRoot .page-overlay'); if (!ov) return null;
              const row = ov.querySelector('[data-action="openNickEdit"]');
              const stats = ov.querySelector('[data-action="openVisitorStats"]');
              const secs = Array.from(ov.querySelectorAll('.set-section'));
              return { nickVal: row && row.querySelector('.set-nick-val') ? row.querySelector('.set-nick-val').textContent.trim() : null,
                statsInLast: !!(stats && secs.length && secs[secs.length - 1].contains(stats)),
                sw: document.documentElement.scrollWidth };
            }""")
            check("F4 설정 화면 — '닉네임 변경'(현재 '아침산책') · 방문자 통계 맨 아래 · 일반 화면에 '방문자' 없음",
                  stset and stset["nickVal"] == "아침산책" and stset["statsInLast"] and stset["sw"] <= 360
                  and "방문자" not in page.evaluate("() => document.getElementById('view-group').textContent")
                  and "방문자" not in page.evaluate("() => document.getElementById('view-today').textContent"),
                  [stset and stset["nickVal"], stset and stset["statsInLast"]])
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(460)
            ps = page.evaluate("""() => { const sh = document.querySelector('.sheet'); const p = document.getElementById('statsPassInput'); return { h3: sh && sh.querySelector('h3') ? sh.querySelector('h3').textContent.trim() : null, pass: p ? { type: p.type, maxlength: p.maxLength } : null }; }""")
            page.fill("#statsPassInput", "3712")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(700)
            ss = page.evaluate("""() => ({ h3: document.querySelector('.sheet h3') ? document.querySelector('.sheet h3').textContent.trim() : null, today: document.getElementById('stToday') ? document.getElementById('stToday').textContent : null, total: document.getElementById('stTotal') ? document.getElementById('stTotal').textContent : null, install: document.getElementById('stInstall') ? document.getElementById('stInstall').textContent : null })""")
            check("F5 비공개 방문자 통계 — 비밀번호 시트 → 3712 → 오늘 56명 · 누적 1,234명 · 앱 실행 7명 · abacus 요청 전부 모의(실제 카운터 요청 0) · hit visitors-total/visitors-20261228/app-installs-total",
                  ps["h3"] == "비밀번호" and ps["pass"] and ps["pass"]["type"] == "password" and ps["pass"]["maxlength"] == 4
                  and ss["h3"] == "방문자 통계" and ss["today"] == "56명" and ss["total"] == "1,234명" and ss["install"] == "7명"
                  and ab.hit_keys() == ["visitors-total", "visitors-20261228", "app-installs-total"] and not ab.other
                  and all(h["ns"] == "habittree-github-io" for h in ab.hits),
                  [ps, ss, ab.hit_keys(), ab.other[:3]])
            ctx.close()

            # ================= G. 390×844 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows(3)), tag="G390:", init_script=NATIVE_INIT)
            onboard(page)
            t390 = page.evaluate(TODAY_JS)
            open_group(page)
            m390 = page.evaluate(TEAM_JS)
            c390 = m390["cards"][0] if m390["cards"] else None
            bc3 = (m390["brandRect"]["t"] + m390["brandRect"]["b"]) / 2
            tc3 = (m390["titleRect"]["t"] + m390["titleRect"]["b"]) / 2
            sc3 = (m390["sunRect"]["t"] + m390["sunRect"]["b"]) / 2
            gap390 = m390["tabbar"]["t"] - m390["table"]["b"]
            cols390 = (m390["gridCols"] or "").split()
            check("G1 390×844 오늘 — 로고 그대로 · 66칸 한 화면 · 가로 넘침 0",
                  t390["brandVisible"] and t390["headHidden"] is True and t390["cells"] == 66 and t390["docH"] <= 844 and t390["sw"] <= 390,
                  [t390["brandVisible"], t390["cells"], t390["docH"]])
            check("G2 390×844 모임 상단 — 로고 보임 + '6:50 테이블' 옆 같은 줄(중심 차 ≤ 3px) · 부제 없음 · '3명 함께' 해 아이콘 아래 오른쪽 · 상단바 76px 이하 · 전광판 테이블 안 맨 위 · 가로 넘침 0",
                  m390["brandDisplay"] == "flex" and m390["brandVisible"] and m390["brandText"] == "아침나무"
                  and abs(bc3 - tc3) <= 3 and abs(tc3 - sc3) <= 3
                  and m390["titleRect"]["l"] >= m390["brandRect"]["r"] + 4 and m390["titleRect"]["r"] <= m390["sunRect"]["l"] - 4
                  and m390["count"] == "3명 함께" and m390["countRect"]["t"] >= m390["sunRect"]["b"] - 1
                  and abs(m390["countRect"]["r"] - m390["sunRect"]["r"]) <= 2
                  and m390["subCount"] == 0 and not m390["subInBody"]
                  and m390["boardInTable"] and m390["boardFirstInTable"]
                  and abs((m390["board"]["l"] - m390["table"]["l"]) - 10) <= 1 and m390["board"]["w"] == 350
                  and m390["topbar"]["h"] <= 76 and m390["sw"] <= 390,
                  [m390["brandDisplay"], m390["brandVisible"], bc3, tc3, sc3, m390["titleRect"], m390["brandRect"], m390["sunRect"], m390["countRect"], m390["topbar"]])
            f390_ok, f390_det = fill_ok(c390)
            check("G3 390×844 모임 2열 큰 폴라로이드 — 2트랙(179px 179px) · 폴라로이드 166px · 사진 158×158 · 흰 테두리/테이프/기울기 · 캡션 한 줄 · 새 워터마크 우상단(폭 44% · 여백 5%) · 커피잔 1개 겹침 0 · 테이블 탭바 바로 위(여백 16~40 · 높이 ≥600) · 한 화면",
                  len(cols390) == 2 and cols390[0] == cols390[1] == "179px" and c390 and c390["pola"]["offW"] == 166
                  and c390["shot"]["offW"] == 158 and c390["shot"]["offH"] == 158
                  and "255, 254, 251" in (c390["pola"]["bgImage"] or "") and c390["tape"] and "matrix(" in c390["pola"]["transform"]
                  and c0["cap"]["scrollW"] <= c0["cap"]["clientW"] and c390["wm"] and c390["wm"]["display"] == "block"
                  and abs(c390["wm"]["offW"] / c390["wm"]["fitW"] - 0.44) <= 0.02
                  and not any(intersects(c["pola"]["rect"], m390["cupSpot"]) for c in m390["cards"])
                  and m390["seated"] == 3 and m390["empties"] == 1 and m390["table"]["h"] >= 600 and 16 <= gap390 <= 40
                  and m390["docH"] <= 844 and m390["sw"] <= 390,
                  [cols390, c390 and c390["pola"], c390 and c390["shot"], c390 and c390["wm"], m390["table"], gap390, m390["docH"]])
            shot(page, "09-group-390.png")
            ctx.close()

            # 390 사진 꽉 채우기(세로 사진) — 별도 컨텍스트
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows(2)), tag="G390p:", init_script=NATIVE_INIT)
            onboard(page)
            seed_mine(page, PHOTOS["portrait"])
            open_group(page)
            mp390 = page.evaluate(TEAM_JS)
            my390 = mp390["cards"][0] if mp390["cards"] else None
            ok390, det390 = fill_ok(my390)
            check("G4 390×844 세로 사진(720×1280) 꽉 채우기 — img 경계 == .tbl-shot(158×158) · object-fit:cover · 빈 여백 0 · 폴라로이드 166px 안에서 꽉 참",
                  ok390 and my390 and my390["isMine"] and my390["pola"]["offW"] == 166 and my390["shot"]["offW"] == 158
                  and my390["shot"]["offH"] == 158 and mp390["seated"] == 3 and mp390["docH"] <= 844 and mp390["sw"] <= 390,
                  [det390, my390 and my390["pola"], mp390["seated"], mp390["docH"]])
            shot(page, "10-group-390-portrait-360.png")
            ctx.close()

            # ================= H. 버전 문자열·캐시 =================
            def fetch(path):
                with urllib.request.urlopen(base_root.rstrip("/") + path, timeout=15) as r:
                    return r.read().decode("utf-8", "replace")
            try:
                idx = fetch("/index.html?qa=1")
                swj = fetch("/sw.js?qa=1")
                man = fetch("/manifest.json?qa=1")
                dat = fetch("/js/data.js?qa=1")
                check("H1 버전 20261228-69 — index.html ?v=20261228-69 · manifest.json ?v=20261228-69 · data.js version '20261228-69' · sw.js CACHE 'habitgarden-20261228-69'(이전 68 캐시 아님)",
                      "styles.css?v=20261228-69" in idx and "js/app.js?v=20261228-69" in idx and "?v=20261228-69" in man
                      and "version: '20261228-69'" in dat and "var CACHE = 'habitgarden-20261228-69'" in swj
                      and "habitgarden-20261228-68" not in swj,
                      [("20261228-69" in idx), ("20261228-69" in man), ("version: '20261228-69'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
            except Exception as ex:
                check("H1 버전 20261228-69 — 파일 확인", False, str(ex))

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
