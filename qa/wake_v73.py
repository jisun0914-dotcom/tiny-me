r"""아침나무 v20261228-73 QA (360×780 · 390×844) —
⓪ 오늘 탭 카드 상단 '[1단계]  6:50 기상' 한 줄 배치 (사용자 캡처 1000015096 · "옆으로가는건어때")
   - '1단계' 알약을 큰 기상 시각 왼쪽 같은 줄로 (flex · align-items:center · justify-content:center · gap 10px)
   - 1~6단계 모두 360·390에서 한 줄 · 수평 가운데 정렬 · 세로 중심 일치 · 겹침/줄바꿈/잘림 0
   - 옆으로 옮겨 확보한 세로 31px: '시간 외 기상 기록' 상태에서도 초록 '기상 인증하기' 버튼·카드 하단이
     하단 탭바 위에 여유 있게 들어옴(360 카드 하단↔탭바 37px · 버튼↔탭바 50px · 스크롤 0)
① 모임 '아침 전광판 → 오늘 아침 한마디' 시트 설명 한 줄 정리 (사용자 캡처 1000015099 · "정리")
   - '테이블 위 전광판에 천천히 흘러요. 짧고 따뜻한 인사 한 줄 남겨 주세요.' → '테이블 위 전광판에 짧게 흘러요'
   - .board-say-desc white-space:nowrap · 360·390 정확히 1줄(21.45px) · 시트 안쪽 폭 안
② v72 회귀 — 모임 헤더 한 줄('🌳 아침나무  6:50 테이블  N명 함께  [해]') · 설정에서 닉네임 변경·기상송 제거 ·
   3/4 위저드 닉네임·기상송 유지 · 오늘·촬영 시트 시간 외 안내 한 줄 · 전광판 테이블 안 맨 위 ·
   2열 큰 폴라로이드 · 100% cover · '아침나무' 워터마크 · 우하단 커피잔 1개 · 좋아요 · 오늘↔모임 스와이프 ·
   방문자 통계 3712 · 버전 20261228-73.
   · 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v73.py [--base URL] [--local]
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
VERSION = "20261228-73"
SHOTS = ROOT / "qa" / "shots" / "wake73"
OUT = ROOT / "qa" / "wake_v73.json"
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
    "landscape": make_photo(1280, 720, (124, 104, 34), "L"),
}

# v73 ⓪: 오늘 카드 '시간 외 기상 기록' 상태 (목표 시각 ±10분 밖에서 찍은 사진)
OFFTIME_LOG = {"status": "offtime", "met": False, "minutes": 0, "photoAt": "2026-12-28T10:24:00+09:00", "photo": PHOTOS["portrait"]}
# v73 ⓪: 1~6단계 기상 시각 (6:50 → 6:00, 10분 간격)
CLOCKS = ["6:50", "6:40", "6:30", "6:20", "6:10", "6:00"]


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
        self.cheer_posts = []
        self.next_id = 700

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
        if route.request.method == "POST":
            route.fulfill(status=201, content_type="application/json", body="[]")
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
  const tgl = document.getElementById('setAlarmEnabled');
  return {
    meta: ov.querySelector('.ob-step-meta b') ? ov.querySelector('.ob-step-meta b').textContent.trim() : null,
    segs: segs.length,
    h1: ov.querySelector('h1') ? ov.querySelector('h1').textContent.replace(/\s+/g, ' ').trim() : null,
    nextBtn: (() => { const b = ov.querySelector('.ob-actions [data-action="obNext"]'); return b ? { txt: b.textContent.trim() } : null; })(),
    saveBtn: (() => { const b = ov.querySelector('.ob-actions [data-action="obSave"]'); return b ? b.textContent.trim() : null; })(),
    nickLabel: nk ? (nk.querySelector('.t3-title') ? nk.querySelector('.t3-title').textContent.trim() : (nk.querySelector('h2') ? nk.querySelector('h2').textContent.trim() : null)) : null,
    nickVal: inp ? inp.value : null,
    nickAria: inp ? inp.getAttribute('aria-label') : null,
    nickPh: inp ? inp.placeholder : null, nickMax: inp ? inp.maxLength : null,
    alarmRows: ov.querySelectorAll('.alarm-row').length,
    alarmSounds: Array.from(ov.querySelectorAll('.alarm-row')).map(r => r.getAttribute('data-sound')),
    alarmOn: Array.from(ov.querySelectorAll('.alarm-row.is-on')).map(r => r.getAttribute('data-sound')),
    alarmPlay: ov.querySelectorAll('.alarm-play').length,
    alarmChecked: Array.from(ov.querySelectorAll('.alarm-pick')).map(b => b.getAttribute('aria-checked')),
    alarmNotice: ov.querySelector('.alarm-notice') ? ov.querySelector('.alarm-notice').textContent.replace(/\s+/g, ' ').trim() : null,
    toggle: tgl ? tgl.checked : null,
    alarmTitle: (() => { const ts = Array.from(ov.querySelectorAll('.set-title')).map(t => t.textContent.trim()); return ts; })(),
    hasPurpose: !!document.getElementById('fWakePurpose'),
    txt: ov.innerText.replace(/\s+/g, ' ').trim(),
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

HEAD_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); const cs = getComputedStyle(el); return {
    t: +b.top.toFixed(2), b: +b.bottom.toFixed(2), l: +b.left.toFixed(2), r: +b.right.toFixed(2), w: +b.width.toFixed(2), h: +b.height.toFixed(2),
    fs: cs.fontSize, lh: cs.lineHeight, mt: cs.marginTop, pt: cs.paddingTop, ws: cs.whiteSpace,
    sh: el.scrollHeight, ch: el.clientHeight, sw: el.scrollWidth, cw: el.clientWidth }; };
  const q = document.getElementById('questCard'); if (!q) return null;
  const head = q.querySelector('.today-head'), row = q.querySelector('.today-head-row');
  const lv = q.querySelector('.today-level'), hero = q.querySelector('.today-hero'), unit = q.querySelector('.today-hero-unit');
  const sub = q.querySelector('.today-hero-sub, .today-env-cap');
  const tree = q.querySelector('.quest-tree'), guide = q.querySelector('.growth-guide, .wake-course');
  const rp = q.querySelector('.record-panel'), rpLine = q.querySelector('.rp-line'), rsub = q.querySelector('.record-sub');
  const mark = q.querySelector('.rp-head .mark');
  const act = q.querySelector('.actions'), btn = q.querySelector('.actions .btn');
  const tab = document.getElementById('tabbar');
  const rcs = row ? getComputedStyle(row) : null, rpcs = rp ? getComputedStyle(rp) : null, acs = act ? getComputedStyle(act) : null;
  const card = q.getBoundingClientRect();
  return {
    card: rec(q), head: rec(head), row: rec(row), lv: rec(lv), hero: rec(hero), unit: rec(unit), sub: rec(sub), tree: rec(tree), guide: rec(guide),
    rp: rec(rp), act: rec(act), btn: rec(btn), tab: rec(tab),
    rowCs: rcs ? { display: rcs.display, ai: rcs.alignItems, jc: rcs.justifyContent, gap: rcs.gap } : null,
    lvTxt: lv ? lv.textContent.trim() : null, heroTxt: hero ? hero.textContent.replace(/\s+/g, '').trim() : null,
    unitTxt: unit ? unit.textContent.trim() : null,
    rpOff: !!(rp && rp.classList.contains('is-offtime')), rpCls: rp ? rp.className : null,
    rpLineTxt: rpLine ? rpLine.textContent.trim() : null, rsubTxt: rsub ? rsub.textContent.trim() : null,
    rpMt: rpcs ? rpcs.marginTop : null, rpPt: rpcs ? rpcs.paddingTop : null, rpGap: rpcs ? rpcs.rowGap : null,
    actMt: acs ? acs.marginTop : null, cardPad: getComputedStyle(q).padding,
    markCss: mark ? { fs: getComputedStyle(mark).fontSize, bg: getComputedStyle(mark).backgroundColor } : null,
    actions: Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    cells: q.querySelectorAll('.wc-cell').length, doneCells: q.querySelectorAll('.wc-cell.is-done').length,
    groups: Array.from(q.querySelectorAll('.wc-grp')).map(g => g.children.length),
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth, scrollY: scrollY,
    cardCenter: +((card.left + card.right) / 2).toFixed(2)
  };
}"""

TEAM_JS = r"""() => {
  const recf = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t: +b.top.toFixed(2), b: +b.bottom.toFixed(2), l: +b.left.toFixed(2), r: +b.right.toFixed(2), w: +b.width.toFixed(2), h: +b.height.toFixed(2)}; };
  const q = s => document.querySelector(s);
  const g = document.getElementById('view-group');
  const brand = q('.brand'), head = q('#teamHead'), tb = q('.topbar');
  const title = q('.tbl-title'), count = q('.tbl-count'), sun = q('.top-actions .icon-btn');
  const table = q('.tbl-table'), board = q('.tbl-board'), grid = q('.tbl-grid'), cupZone = q('.tbl-cup-zone');
  const seats = Array.from(g.querySelectorAll('.tbl-seat'));
  const seated = seats.filter(s => s.classList.contains('is-seated'));
  const bTrack = board ? board.querySelector('.tbl-board-track') : null;
  const bSeqs = board ? Array.from(board.querySelectorAll('.tbl-board-seq')) : [];
  const bWin = board ? board.querySelector('.tbl-board-win') : null;
  const brandImg = brand ? brand.querySelector('.brand-mark img') : null;
  const cs = count ? getComputedStyle(count) : null;
  const tcs = title ? getComputedStyle(title) : null;
  const cards = seated.map(s => {
    const pola = s.querySelector('.tbl-pola'), tape = s.querySelector('.tbl-tape');
    const shot = s.querySelector('.tbl-shot'), cap = s.querySelector('.tbl-cap');
    const wm = s.querySelector('.wake-wm'), fit = s.querySelector('.ph-fit'), like = s.querySelector('.tbl-like');
    const img = s.querySelector('.cafe-photo');
    const ic = img ? getComputedStyle(img) : null;
    return {
      cls: s.className, aria: s.getAttribute('aria-label'), pressed: s.getAttribute('aria-pressed'),
      rect: recf(s), isMine: s.classList.contains('is-mine'), isOfftime: s.classList.contains('is-offtime'), isLiked: s.classList.contains('is-liked'),
      stamped: fit ? fit.getAttribute('data-stamped') : null,
      hasPhoto: !!img, hasIllus: !!(s.querySelector('.ph-fit.is-illus') && s.querySelector('.ph-fit.is-illus svg')),
      pola: pola ? { rect: recf(pola), offW: pola.offsetWidth, offH: pola.offsetHeight, bgImage: getComputedStyle(pola).backgroundImage, padding: getComputedStyle(pola).padding, radius: getComputedStyle(pola).borderRadius, shadow: getComputedStyle(pola).boxShadow, transform: getComputedStyle(pola).transform } : null,
      tape: tape ? { rect: recf(tape), offW: tape.offsetWidth, offH: tape.offsetHeight, offL: tape.offsetLeft, offT: tape.offsetTop } : null,
      shot: shot ? { rect: recf(shot), offW: shot.offsetWidth, offH: shot.offsetHeight, offT: shot.offsetTop } : null,
      fit: fit ? { rect: recf(fit) } : null,
      img: img ? { rect: recf(img), natural: [img.naturalWidth, img.naturalHeight], css: { objectFit: ic.objectFit, display: ic.display, maxW: ic.maxWidth, maxH: ic.maxHeight } } : null,
      cap: cap ? { rect: recf(cap), offH: cap.offsetHeight, txt: cap.textContent.replace(/\s+/g, ' ').trim(), ws: getComputedStyle(cap).whiteSpace, scrollW: cap.scrollWidth, clientW: cap.clientWidth,
        nickColor: s.querySelector('.tbl-nick') ? getComputedStyle(s.querySelector('.tbl-nick')).color : null,
        timeColor: s.querySelector('.tbl-time') ? getComputedStyle(s.querySelector('.tbl-time')).color : null,
        dot: s.querySelector('.tbl-dot') ? { cls: s.querySelector('.tbl-dot').className, bg: getComputedStyle(s.querySelector('.tbl-dot')).backgroundColor, sh: getComputedStyle(s.querySelector('.tbl-dot')).boxShadow } : null,
        me: s.querySelector('.tbl-me') ? s.querySelector('.tbl-me').textContent.trim() : null,
        insidePola: !!(pola && pola.contains(cap)) } : null,
      like: like ? { txt: like.textContent.replace(/\s+/g, ' ').trim(), on: like.classList.contains('is-on'), rect: recf(like), insidePola: !!(pola && pola.contains(like)) } : null,
      wm: wm ? { display: getComputedStyle(wm).display, rect: recf(wm), text: wm.textContent, svg: !!wm.querySelector('svg'), ic: !!wm.querySelector('.wake-wm-ic'),
        name: wm.querySelector('.wake-wm-name') ? wm.querySelector('.wake-wm-name').textContent : null,
        sub: wm.querySelector('.wake-wm-sub') ? wm.querySelector('.wake-wm-sub').textContent : null,
        filter: getComputedStyle(wm).filter, bg: getComputedStyle(wm).backgroundColor, border: getComputedStyle(wm).borderStyle,
        offW: wm.offsetWidth, offH: wm.offsetHeight, offL: wm.offsetLeft, offT: wm.offsetTop, fitW: fit ? fit.offsetWidth : null, fitH: fit ? fit.offsetHeight : null } : null
    };
  });
  const kids = table ? Array.from(table.children).map(c => c.className) : [];
  return {
    view: g.hidden ? 'today' : 'group',
    brandDisplay: brand ? getComputedStyle(brand).display : null,
    brandVisible: brand ? brand.getClientRects().length > 0 : false,
    brandRect: recf(brand),
    brandLogo: brandImg ? { src: brandImg.getAttribute('src'), loaded: brandImg.complete && brandImg.naturalWidth > 0 } : null,
    brandText: brand ? (brand.querySelector('.brand-text') ? brand.querySelector('.brand-text').textContent.trim() : null) : null,
    headHidden: head ? head.hidden : null,
    headInTopbar: !!(head && tb && tb.contains(head)),
    titleInTopbar: !!(title && tb && tb.contains(title)),
    title: title ? title.textContent.replace(/\s+/g, ' ').trim() : null, titleRect: recf(title),
    titleScrollW: title ? title.scrollWidth : 0, titleClientW: title ? title.clientWidth : 0, titleFontSize: tcs ? tcs.fontSize : null,
    count: count ? count.textContent.replace(/\s+/g, ' ').trim() : null, countRect: recf(count), countAria: count ? count.getAttribute('aria-label') : null,
    countInTopbar: !!(count && tb && tb.contains(count)),
    countInHead: !!(head && head.querySelectorAll('.tbl-count').length),
    countInTable: !!(table && table.querySelector('.tbl-count')),
    allCount: document.querySelectorAll('.tbl-count').length,
    metaCount: document.querySelectorAll('.tbl-meta').length,
    countFontSize: cs ? cs.fontSize : null, countColor: cs ? cs.color : null, countWs: cs ? cs.whiteSpace : null, countFw: cs ? cs.fontWeight : null,
    countBg: cs ? cs.backgroundColor : null, countRadius: cs ? cs.borderRadius : null,
    headlineRect: recf(q('.tbl-headline')),
    sunRect: recf(sun), sunVisible: sun ? sun.getClientRects().length > 0 : false,
    topbar: recf(tb), topbarText: tb ? (tb.innerText || '').replace(/\s+/g, ' ').trim() : null,
    tableText: table ? (table.innerText || '').replace(/\s+/g, ' ').trim() : '',
    groupText: (g.innerText || '').replace(/\s+/g, ' ').trim(),
    subCount: document.querySelectorAll('.tbl-sub').length,
    subInBody: document.body.innerText.indexOf('서로 다른 공간') >= 0,
    board: recf(board), boardCls: board ? board.className : null, boardTxt: board ? board.textContent.replace(/\s+/g, ' ').trim() : null,
    boardInTable: !!(board && table && table.contains(board)),
    boardFirstInTable: !!(board && table && table.firstElementChild === board),
    boardBeforeGrid: !!(board && grid && (board.compareDocumentPosition(grid) & Node.DOCUMENT_POSITION_FOLLOWING)),
    boardTape: board ? (getComputedStyle(board, '::before').content + '|' + getComputedStyle(board, '::after').content) : null,
    boardBg: board ? getComputedStyle(board).backgroundImage : null,
    boardRadius: board ? getComputedStyle(board).borderRadius : null,
    boardAnim: bTrack ? getComputedStyle(bTrack).animationName : null,
    boardIter: bTrack ? getComputedStyle(bTrack).animationIterationCount : null,
    boardTiming: bTrack ? getComputedStyle(bTrack).animationTimingFunction : null,
    boardSeqs: bSeqs.length, boardSecondAria: bSeqs.length > 1 ? bSeqs[1].getAttribute('aria-hidden') : null,
    boardSeqW: bSeqs[0] ? Math.round(bSeqs[0].scrollWidth) : 0, boardWinW: bWin ? Math.round(bWin.clientWidth) : 0,
    table: recf(table), grid: recf(grid), gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null,
    kids: kids,
    cupZone: recf(cupZone), cupSpot: recf(q('.tbl-spot')), cupSvg: !!q('.tbl-cup-svg'),
    seats: seats.map(s => ({ cls: s.className, rect: recf(s), inCupZone: !!(cupZone && cupZone.contains(s)), isEmpty: s.classList.contains('is-empty'), spot: recf(s.querySelector('.tbl-spot')), cup: !!s.querySelector('.tbl-cup-svg'), aria: s.getAttribute('aria-label') })),
    seated: seated.length, empties: seats.filter(s => s.classList.contains('is-empty')).length,
    cards, polaCount: document.querySelectorAll('.tbl-pola').length, tapeCount: document.querySelectorAll('.tbl-tape').length,
    tabbar: recf(q('.tabbar')), docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    sheet: !!document.querySelector('.sheet')
  };
}"""

BOARD_SHEET_JS = r"""() => {
  const s = document.querySelector('.sheet'); if (!s) return null;
  const inp = document.getElementById('boardInput');
  const d = s.querySelector('.board-say-desc') || s.querySelector('.sheet-desc');
  const dc = d ? getComputedStyle(d) : null, db = d ? d.getBoundingClientRect() : null, sb = s.getBoundingClientRect();
  let textW = 0;
  if (d) { const rg = document.createRange(); rg.selectNodeContents(d); textW = +rg.getBoundingClientRect().width.toFixed(1); }
  return { txt: s.textContent.replace(/\s+/g, ' ').trim(), h3: s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null,
    kicker: s.querySelector('.sheet-kicker') ? s.querySelector('.sheet-kicker').textContent.trim() : null,
    maxlength: inp ? inp.maxLength : null, hasInput: !!inp, save: s.querySelector('[data-action="saveBoardSay"]') ? s.querySelector('[data-action="saveBoardSay"]').textContent.trim() : null,
    desc: d ? { txt: d.textContent.trim(), ws: dc.whiteSpace, fs: dc.fontSize, lh: dc.lineHeight, h: +db.height.toFixed(2),
      lines: +(db.height / parseFloat(dc.lineHeight)).toFixed(2), sw: d.scrollWidth, cw: d.clientWidth, textW: textW,
      l: +db.left.toFixed(1), r: +db.right.toFixed(1), sheetL: +sb.left.toFixed(1), sheetR: +sb.right.toFixed(1),
      inSheet: s.contains(d), hasOld: /천천히 흘러요|짧고 따뜻한 인사 한 줄/.test(d.textContent),
      hasOldSheet: /천천히 흘러요|짧고 따뜻한 인사 한 줄/.test(s.textContent) } : null };
}"""

SETTINGS_JS = r"""() => {
  const ov = document.querySelector('#overlayRoot .page-overlay'); if (!ov) return null;
  const secEls = Array.from(ov.querySelectorAll('.set-section'));
  const txt = ov.innerText.replace(/\s+/g, ' ').trim();
  const stats = ov.querySelector('[data-action="openVisitorStats"]');
  const verRow = Array.from(ov.querySelectorAll('.set-row')).find(r => r.querySelector('.rk') && r.querySelector('.rk').textContent.trim() === '버전');
  return {
    secs: secEls.map(s => s.querySelector('.set-title') ? s.querySelector('.set-title').textContent.trim() : ''),
    txt,
    hasNickRow: !!ov.querySelector('[data-action="openNickEdit"]'),
    hasAlarmToggle: !!ov.querySelector('#setAlarmEnabled'),
    alarmRows: ov.querySelectorAll('.alarm-row').length,
    alarmNotice: !!ov.querySelector('.alarm-notice'),
    alarmPlay: ov.querySelectorAll('.alarm-play').length,
    hasNickTxt: txt.indexOf('닉네임 변경') >= 0,
    hasNickWord: txt.indexOf('닉네임') >= 0,
    hasAlarmWord: txt.indexOf('기상송') >= 0,
    hasAlarmUse: txt.indexOf('알람 사용') >= 0,
    hasNoticeTxt: txt.indexOf('사진을 찍어 인증하기 전까지') >= 0,
    hasPreviewTxt: txt.indexOf('미리듣기') >= 0,
    buttons: Array.from(ov.querySelectorAll('.set-btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    version: verRow && verRow.querySelector('.rv') ? verRow.querySelector('.rv').textContent.trim() : null,
    statsInLast: !!(stats && secEls.length && secEls[secEls.length - 1].contains(stats)),
    statsAria: stats ? stats.getAttribute('aria-label') : null,
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight, innerH: innerHeight
  };
}"""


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
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:700]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:400]) if detail != "" and not ok else ""))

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

    def new_ctx(browser, clock, vw=360, vh=780, api=None, tag="", abacus=None, init_script=None):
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
        page.goto(base, wait_until="networkidle")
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

    def ls_state(page):
        return page.evaluate("""() => {
          const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}');
          let alarm = null; try { alarm = JSON.parse(localStorage.getItem('tinyme.alarm.v1') || 'null'); } catch (e) {}
          return { nick: localStorage.getItem('tinyme.nick.v1'), alarm: alarm,
            likes: t.likes || {}, board: JSON.parse(localStorage.getItem('tinyme.board.v1') || 'null'),
            native: (window.__native || []).filter(x => x.fn === 'syncAlarmConfig').map(x => { try { return JSON.parse(x.arg); } catch (e) { return x.arg; } }),
            nativeCount: (window.__native || []).length };
        }""")

    def seed_log(page, data):
        """오늘(tinyme.v1) 기록을 지정 상태로 바꿉니다(예: offtime 시간 외 기상 기록)."""
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1'));
          const h = s.habits[0];
          h.logs = h.logs || {};
          h.logs['2026-12-28'] = Object.assign({ level: h.currentLevel, mission: 'reward_photo', reward: '커피한잔', at: Date.now() }, o);
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", data)
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(520)

    def clear_log(page, api=None, rows=None):
        """오늘 기록과(시간 외 기록이 모임 자리로 자동 등록된) 내 모임 인증·모의 서버 행까지 지워 처음 상태로 되돌립니다."""
        page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0]; if (h.logs) delete h.logs['2026-12-28']; localStorage.setItem('tinyme.v1', JSON.stringify(s)); localStorage.removeItem('tinyme.wakeTeams.v1'); }""")
        if api is not None:
            api.rows[:] = copy.deepcopy(rows or [])
            api.cheer_posts[:] = []
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def set_level(page, n):
        page.evaluate("""(n) => { const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0]; h.currentLevel = n; localStorage.setItem('tinyme.v1', JSON.stringify(s)); }""", n)
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def head_ok(h, vw, lvl_n, clock):
        """v73 ⓪ 오늘 카드 상단 한 줄 — [N단계] 알약 · 큰 시각 + 기상이 한 줄 · 가운데 정렬 · gap 10px · 세로 중심 일치."""
        if not h or not h.get("row") or not h.get("lv") or not h.get("hero") or not h.get("head") or not h.get("unit") or not h.get("sub"):
            return False, "missing head element"
        row, lv, hero, unit, sub, card = h["row"], h["lv"], h["hero"], h["unit"], h["sub"], h["card"]
        rc = h["rowCs"] or {}
        exp_fs = "40px" if vw <= 380 else "42px"
        exp_lh = 42.0 if vw <= 380 else 44.1
        lvc = (lv["t"] + lv["b"]) / 2
        hvc = (hero["t"] + hero["b"]) / 2
        rowc = (row["t"] + row["b"]) / 2
        grp_c = (lv["l"] + hero["r"]) / 2
        row_c = (row["l"] + row["r"]) / 2
        gap_lh = round(hero["l"] - lv["r"], 2)
        sub_gap = round(sub["t"] - row["b"], 2)
        ok = (rc.get("display") == "flex" and rc.get("ai") == "center" and rc.get("jc") == "center" and rc.get("gap") == "10px"
              and h["lvTxt"] == ("%d단계" % lvl_n) and h["heroTxt"] == (clock + "기상") and h["unitTxt"] == "기상"
              and 48 <= lv["w"] <= 58 and lv["h"] == 23 and lv["fs"] == "11.5px" and lv["ws"] == "nowrap" and lv["sw"] <= lv["cw"] + 0.5
              and hero["fs"] == exp_fs and hero["ws"] == "nowrap" and hero["mt"] == "0px"
              and 8 <= gap_lh <= 10 and lv["r"] <= hero["l"]
              and lv["t"] >= row["t"] - 0.75 and lv["b"] <= row["b"] + 0.75
              and hero["t"] >= row["t"] - 0.75 and hero["b"] <= row["b"] + 0.75
              and abs(lvc - rowc) <= 0.75 and abs(hvc - rowc) <= 0.75
              and abs(grp_c - row_c) <= 1.0 and abs(row_c - h["cardCenter"]) <= 1.0
              and abs(row["h"] - exp_lh) <= 1.0
              and hero["sw"] <= hero["cw"] + 0.5 and row["sw"] <= row["cw"] + 0.5
              and unit["t"] >= hero["t"] and unit["b"] <= hero["b"]
              and abs(sub_gap - 3.0) <= 0.6
              and lv["l"] >= card["l"] + 16 - 0.5 and hero["r"] <= card["r"] - 16 + 0.5
              and h["sw"] <= vw and h["groups"] == [6, 30, 30] and h["cells"] == 66)
        return ok, {"rowCs": rc, "lv": h["lvTxt"], "hero": h["heroTxt"], "gap": gap_lh, "centers": [lvc, hvc, rowc],
                    "groupCenter": [grp_c, row_c, h["cardCenter"]], "rowH": row["h"], "expLh": exp_lh,
                    "heroSW": [hero["sw"], hero["cw"]], "rowSW": [row["sw"], row["cw"]], "subGap": sub_gap,
                    "lv": lv, "hero": hero, "sw": h["sw"], "groups": h["groups"], "cells": h["cells"]}

    def offtime_ok(h, vw, vh):
        """v73 ⓪-2 '시간 외 기상 기록' 상태 — 카드·버튼 하단이 탭바 위 여유(카드 ≥30px · 버튼 ≥40px) · 스크롤/잘림 0."""
        if not h or not h.get("rp") or not h.get("act") or not h.get("btn") or not h.get("tab"):
            return False, "missing offtime element"
        card, rp, act, btn, tab = h["card"], h["rp"], h["act"], h["btn"], h["tab"]
        gap_card_tab = round(tab["t"] - card["b"], 2)
        gap_btn_tab = round(tab["t"] - btn["b"], 2)
        gap_btn_card = round(card["b"] - btn["b"], 2)
        gap_rp_act = round(act["t"] - rp["b"], 2)
        mark = h.get("markCss") or {}
        ok = (h["rpOff"] and h["rpLineTxt"] == "시간 외 기상 기록" and h["rsubTxt"] == "도장 없이 모임 테이블에 올라갔어요"
              and h["actions"] == ["기상 인증하기"] and h["doneCells"] == 0 and h["cells"] == 66
              and h["rpMt"] == "13px" and h["rpPt"] == "12px" and h["rpGap"] == "7px" and h["actMt"] == "16px"
              and mark.get("bg") == "rgb(246, 231, 190)" and mark.get("fs") == "0px"
              and gap_rp_act >= 15.5
              and not intersects(rp, act) and not intersects(btn, tab) and not intersects(card, tab)
              and gap_card_tab >= 30 and gap_btn_tab >= 40 and gap_btn_card >= 8
              and h["docH"] <= vh and h["innerH"] == vh and h["scrollY"] == 0
              and h["sw"] <= vw)
        return ok, {"gap_card_tab": gap_card_tab, "gap_btn_tab": gap_btn_tab, "gap_btn_card": gap_btn_card, "gap_rp_act": gap_rp_act,
                    "card": card, "rp": rp, "btn": btn, "tab": tab, "docH": h["docH"], "vh": vh, "scrollY": h["scrollY"],
                    "rpLine": h["rpLineTxt"], "rsub": h["rsubTxt"], "actions": h["actions"], "mark": mark}

    def desc_ok(d, vw):
        """v73 ① 아침 전광판 '오늘 아침 한마디' 시트 설명 — '테이블 위 전광판에 짧게 흘러요' 정확히 한 줄."""
        if not d:
            return False, "no sheet desc"
        ok = (d["txt"] == "테이블 위 전광판에 짧게 흘러요" and d["ws"] == "nowrap" and d["fs"] == "13px"
              and abs(d["lines"] - 1.0) <= 0.05 and abs(d["h"] - 21.45) <= 0.6
              and d["sw"] <= d["cw"] + 0.5 and d["textW"] <= d["cw"] + 0.5
              and d["inSheet"] and not d["hasOld"] and not d["hasOldSheet"]
              and d["l"] >= d["sheetL"] + 19.5 and d["r"] <= d["sheetR"] - 19.5)
        return ok, d

    def header_ok(m, exp, vw, vh):
        """모임 상단 헤더 한 줄 — 아침나무 · 6:50 테이블 · 인원 · 해 아이콘 · 겹침/줄바꿈/잘림 0."""
        if not m or not m.get("titleRect") or not m.get("countRect") or not m.get("brandRect") or not m.get("sunRect"):
            return False, "missing header element"
        br, tr, cr, sr = m["brandRect"], m["titleRect"], m["countRect"], m["sunRect"]
        bc = (br["t"] + br["b"]) / 2
        tc = (tr["t"] + tr["b"]) / 2
        sc = (sr["t"] + sr["b"]) / 2
        gap_bt = round(tr["l"] - br["r"], 1)
        gap_tc = round(cr["l"] - tr["r"], 1)
        gap_cs = round(sr["l"] - cr["r"], 1)
        exp_fs = "11px" if vw <= 374 else "11.5px"
        ok = (m["view"] == "group" and m["brandDisplay"] == "flex" and m["brandVisible"]
              and m["brandLogo"] and "assets/trees/logo.webp" in (m["brandLogo"]["src"] or "") and m["brandLogo"]["loaded"]
              and m["brandText"] == "아침나무" and m["sunVisible"]
              and m["title"] == "6:50 테이블" and m["titleInTopbar"] and m["headInTopbar"] and m["headHidden"] is False
              and m["count"] == exp and m["countAria"] == exp
              and m["countInTopbar"] and not m["countInTable"] and m["metaCount"] == 0 and m["allCount"] == 1
              and ("명 함께" not in (m["tableText"] or "")) and ("빈 테이블" not in (m["tableText"] or ""))
              and gap_bt >= 4 and gap_tc >= 4 and gap_cs >= 8
              and not intersects(br, tr) and not intersects(tr, cr) and not intersects(cr, sr) and not intersects(tr, sr)
              and m["titleScrollW"] <= m["titleClientW"] + 1
              and abs(bc - tc) <= 3 and abs(tc - sc) <= 3 and abs(bc - sc) <= 3
              and cr["t"] >= tr["t"] - 0.5 and cr["b"] <= tr["b"] + 0.5
              and m["topbar"]["h"] == 60 and m["countFontSize"] == exp_fs
              and m["countColor"] == "rgb(111, 124, 110)" and m["countWs"] == "nowrap"
              and m["countBg"] in ("rgba(0, 0, 0, 0)", "transparent")
              and m["sw"] <= vw and m["docH"] <= vh )
        return ok, {"gap_bt": gap_bt, "gap_tc": gap_tc, "gap_cs": gap_cs, "centers": [bc, tc, sc],
                    "titleW": [m["titleScrollW"], m["titleClientW"]], "countFs": m["countFontSize"], "countColor": m["countColor"],
                    "topbar": m["topbar"], "countInTopbar": m["countInTopbar"], "countInTable": m["countInTable"],
                    "metaCount": m["metaCount"], "allCount": m["allCount"], "sw": m["sw"], "docH": m["docH"]}

    def table_ok(m):
        """우드 테이블 안 — 전광판 맨 위 → 바로 폴라로이드(인원 없음) · 전광판 맨 위 · 그리드 아래."""
        kids = m.get("kids") or []
        first_ok = len(kids) >= 2 and kids[0].split()[0] == "tbl-board" and kids[1].split()[0] == "tbl-grid" and len(kids) <= 3
        return (first_ok and m["boardInTable"] and m["boardFirstInTable"] and m["boardBeforeGrid"]
                and m["board"]["b"] <= m["grid"]["t"] + 0.5 and 8 <= m["board"]["t"] - m["table"]["t"] <= 12
                and "255, 250, 236" in (m["boardBg"] or "") and m["boardRadius"] == "8px"
                and m["boardTape"] not in ("none|none", "normal|normal")), {"kids": kids, "board": m["board"], "grid": m["grid"], "table": m["table"]}

    def fill_ok(card):
        if not card or not card.get("img") or not card.get("shot"):
            return False, None
        i, s = card["img"]["rect"], card["shot"]["rect"]
        css = card["img"]["css"]
        same = all(abs(i[k] - s[k]) <= 0.6 for k in ("t", "b", "l", "r", "w", "h"))
        fit_same = card.get("fit") and all(abs(card["fit"]["rect"][k] - s[k]) <= 0.6 for k in ("t", "b", "l", "r", "w", "h"))
        ok = (same and fit_same and abs(card["shot"]["offW"] - card["shot"]["offH"]) <= 1
              and css["objectFit"] == "cover" and css["display"] == "block" and css["maxW"] == "none" and css["maxH"] == "none")
        return ok, {"img": i, "shot": s, "css": css}

    def polaroid_ok(m, vw):
        """2열 큰 폴라로이드 — 트랙 2개 · 흰 테두리 · 테이프 · 미세 기울기 · 그림자 · 캡션 한 줄 · 워터마크."""
        cols = (m.get("gridCols") or "").split()
        exp_w = 156 if vw == 360 else 166
        exp_shot = 148 if vw == 360 else 158
        exp_colw = "164px" if vw == 360 else "179px"
        c0 = m["cards"][0] if m["cards"] else None
        if not c0:
            return False, "no cards"
        ok = (len(cols) == 2 and cols[0] == cols[1] == exp_colw
              and c0["pola"] and c0["pola"]["offW"] == exp_w and c0["shot"]["offW"] == exp_shot and c0["shot"]["offH"] == exp_shot
              and "255, 254, 251" in (c0["pola"]["bgImage"] or "") and c0["pola"]["padding"].startswith("4px") and c0["pola"]["radius"] == "3px"
              and "matrix(" in c0["pola"]["transform"] and c0["pola"]["shadow"] not in ("none", "")
              and c0["tape"] and c0["tape"]["offW"] == 36 and c0["tape"]["offH"] == 12
              and c0["cap"] and c0["cap"]["insidePola"] and abs(c0["cap"]["rect"]["b"] - c0["pola"]["rect"]["b"]) <= 1.5
              and c0["cap"]["offH"] == 24 and c0["cap"]["ws"] == "nowrap" and c0["cap"]["scrollW"] <= c0["cap"]["clientW"]
              and c0["wm"] and c0["wm"]["display"] == "block" and c0["wm"]["name"] == "아침나무" and c0["wm"]["sub"] == "MORNING TREE"
              and abs(c0["wm"]["offW"] / c0["wm"]["fitW"] - 0.44) <= 0.02
              and (not c0.get("like") or not intersects(c0["like"]["rect"], c0["wm"]["rect"])))
        return ok, {"cols": cols, "pola": c0["pola"], "shot": c0["shot"], "cap": c0["cap"] and c0["cap"]["txt"], "wm": c0["wm"] and c0["wm"]["display"]}

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 360×780 — 헤더 한 줄 · 테이블 안 깔끔 · 2열 폴라로이드 (피드 3명) =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(3)), tag="A:", init_script=NATIVE_INIT)
            onboard(page)
            # v73 ⓪-1: 360 오늘 카드 상단 한 줄 '[1단계] 6:50 기상'
            h0 = page.evaluate(HEAD_JS)
            okh0, deth0 = head_ok(h0, 360, 1, "6:50")
            check("V1 360 오늘 카드 상단 한 줄 — [1단계] 알약(11.5px·23px)이 '6:50 기상' 왼쪽 같은 줄 · flex center · gap 10px · 세로 중심 일치(≤0.75px) · 카드 가운데 정렬(≤1px) · 행 42px(2줄 70px→1줄) · 헤드 154.3→123px(−31px) · 겹침/줄바꿈 0 · 서브 줄과 3px",
                  okh0 and abs(h0["head"]["h"] - 123.0) <= 1.5, [deth0, h0["head"] and h0["head"]["h"]])
            shot(page, "00-today-head-360.png")
            # v73 ⓪-2: 360 '시간 외 기상 기록' 상태 — 카드·버튼이 탭바 위 여유 있게 (스크롤 0)
            seed_log(page, OFFTIME_LOG)
            hoff = page.evaluate(HEAD_JS)
            oko0, deto0 = offtime_ok(hoff, 360, 780)
            check("V2 360 시간 외 상태 — [1단계] 6:50 기상 한 줄 유지 · 카드 하단↔탭바 37px(≥30) · 버튼 하단↔탭바 50px(≥40) · 버튼이 카드 안(≥8px) · 스크롤·잘림 0(docH ≤ 780) · 여백 13/7/16 유지 · 도장 0",
                  oko0 and head_ok(hoff, 360, 1, "6:50")[0], deto0)
            shot(page, "01-today-offtime-360.png")
            clear_log(page, api, feed_rows(3))
            td0 = page.evaluate(TODAY_JS)
            check("A1 오늘 탭 회귀 — 상단 '아침나무' 로고 그대로 · #teamHead 숨김 · topbar 60px · 66칸(6·30·30) 한 화면 · '기상 인증하기' 하나 · 가로 넘침 0",
                  td0["brandVisible"] and td0["brandDisplay"] == "flex" and td0["headHidden"] is True and not td0["groupTitle"]
                  and td0["topbar"]["h"] == 60 and td0["cells"] == 66 and td0["groups"] == [6, 30, 30]
                  and td0["docH"] <= 780 and td0["sw"] <= 360 and td0["actions"] == ["기상 인증하기"],
                  [td0["brandDisplay"], td0["topbar"], td0["cells"], td0["docH"], td0["actions"]])

            open_group(page)
            m = page.evaluate(TEAM_JS)
            okh, deth = header_ok(m, "3명 함께", 360, 780)
            check("A2 360 모임 헤더 한 줄 — 🌳 아침나무 · 6:50 테이블 · '3명 함께'(제목 바로 오른쪽) · 해 아이콘 순서 · 세로 중심 차 ≤ 3px · 겹침 0 · 제목 잘림 0 · 상단바 60px(오늘 탭과 동일)",
                  okh, deth)
            check("A3 인원 배지 위치 — 해 아이콘 아래 배지 제거(우드 테이블 안 .tbl-count 0 · .tbl-meta 0 · 문서 전체 .tbl-count 1개) · '3명 함께'는 topbar 안 · 세이지 그레이(11px · nowrap · 배경 투명) · '빈 테이블'·'명 함께'가 테이블 안에 없음",
                  m["countInTopbar"] and not m["countInTable"] and m["metaCount"] == 0 and m["allCount"] == 1
                  and m["countFontSize"] == "11px" and m["countColor"] == "rgb(111, 124, 110)" and m["countWs"] == "nowrap"
                  and m["countBg"] == "rgba(0, 0, 0, 0)"
                  and "명 함께" not in m["tableText"] and "빈 테이블" not in m["tableText"]
                  and "아침나무" in m["topbarText"] and "6:50 테이블" in m["topbarText"] and "3명 함께" in m["topbarText"],
                  [m["count"], m["countRect"], m["countFontSize"], m["countColor"], m["tableText"][:80]])
            okt, dett = table_ok(m)
            check("A4 우드 테이블 안 깔끔 — 전광판이 테이블 첫 요소 · 바로 아래 그리드(사이에 인원 칩 없음) · 전광판 크림색 띠·테이프·radius 8px 유지 · 부제 '서로 다른 공간, 같은 아침.' 없음",
                  okt and m["subCount"] == 0 and not m["subInBody"], dett)
            okp, detp = polaroid_ok(m, 360)
            check("A5 2열 큰 폴라로이드 유지(360) — 그리드 2트랙(164px 164px) · 3장(.tbl-pola/.tbl-tape 각 3) · 폴라로이드 156px · 사진 148×148 · 흰 테두리·테이프·기울기·그림자 · 캡션 한 줄 · '아침나무' 워터마크(44%) · ♥ 배지와 겹침 0",
                  okp and m["polaCount"] == 3 and m["tapeCount"] == 3, detp)
            cup = m["seats"][-1] if m["seats"] else None
            overlap_cup = any(intersects(c["pola"]["rect"], m["cupSpot"]) for c in m["cards"])
            pair_overlap = any(intersects(m["cards"][i]["pola"]["rect"], m["cards"][j]["pola"]["rect"]) for i in range(len(m["cards"])) for j in range(i + 1, len(m["cards"])))
            gap = m["tabbar"]["t"] - m["table"]["b"]
            check("A6 우하단 빈 커피잔 1개(96px) 고정 · 폴라로이드끼리/커피잔 겹침 0 · 롱테이블 높이 ≥ 600 · 탭바 위 여백 16~40 · 한 화면",
                  cup and cup["isEmpty"] and cup["cup"] and cup["inCupZone"] and m["empties"] == 1
                  and not overlap_cup and not pair_overlap and m["table"]["h"] >= 600 and 16 <= gap <= 40
                  and m["docH"] <= 780, [cup, m["cupSpot"], overlap_cup, pair_overlap, m["table"]["h"], gap])
            shot(page, "01-group-header-360.png")

            # A7 좋아요 토글
            page.evaluate("""() => { const b = Array.from(document.querySelectorAll('.tbl-seat.is-seated')).find(s => s.querySelector('.tbl-like') && s.querySelector('.tbl-like').textContent.indexOf('2') >= 0); if (b) b.click(); }""")
            page.wait_for_timeout(700)
            ml1 = page.evaluate(TEAM_JS)
            l1c = next((c for c in ml1["cards"] if c["like"] and c["like"]["txt"].endswith("3")), None)
            page.evaluate("""() => { const b = Array.from(document.querySelectorAll('.tbl-seat.is-seated')).find(s => s.querySelector('.tbl-like') && s.querySelector('.tbl-like').textContent.indexOf('3') >= 0); if (b) b.click(); }""")
            page.wait_for_timeout(700)
            ml2 = page.evaluate(TEAM_JS)
            l2c = next((c for c in ml2["cards"] if c["like"] and c["like"]["txt"] == "♥ 2"), None)
            check("A7 폴라로이드 원터치 좋아요 유지 — 탭하면 ♥ 2 → ♥ 3(is-on · PATCH cheers=3) · 다시 탭하면 ♥ 2(PATCH cheers=2) · 시트 안 열림",
                  l1c is not None and l1c["like"]["on"] and l1c["pressed"] == "true" and ml1["sheet"] is False
                  and len(api.patches) >= 2 and any(p["body"].get("cheers") == 3 for p in api.patches)
                  and api.patches[-1]["body"].get("cheers") == 2 and l2c is not None and (not l2c["like"]["on"]),
                  [l1c and l1c["like"], l2c and l2c["like"], api.patches[-2:]])

            # A8 전광판 탭 → 한마디 등록 → 마퀴 · 헤더 인원 그대로
            page.locator(".tbl-board").click()
            page.wait_for_timeout(520)
            bs = page.evaluate(BOARD_SHEET_JS)
            page.fill("#boardInput", "오늘도 힘내요!")
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(700)
            mb = page.evaluate(TEAM_JS)
            bstate = ls_state(page)
            check("A8 아침 전광판 유지 — 탭 → '아침 전광판 · 오늘 아침 한마디' 시트(maxlength 30 · '올리기') → 등록 즉시 반영 · 마퀴(tblBoardScroll · linear · infinite · 두 벌) · 여전히 테이블 맨 위 · localStorage 저장 · 헤더 '3명 함께' 그대로",
                  bs and bs["h3"] == "오늘 아침 한마디" and bs["kicker"] == "아침 전광판" and bs["maxlength"] == 30 and bs["save"] == "올리기"
                  and mb["boardFirstInTable"] and mb["boardInTable"] and mb["boardAnim"] == "tblBoardScroll" and mb["boardIter"] == "infinite"
                  and mb["boardTiming"] == "linear" and mb["boardSeqs"] == 2 and mb["boardSecondAria"] == "true" and mb["boardSeqW"] > mb["boardWinW"]
                  and mb["count"] == "3명 함께" and mb["countInTopbar"] and not mb["countInTable"]
                  and "오늘도 힘내요!" in json.dumps(bstate["board"], ensure_ascii=False),
                  [bs, mb["boardAnim"], mb["boardSeqs"], mb["count"], bstate["board"]])
            okd360, detd360 = desc_ok(bs["desc"] if bs else None, 360)
            check("V6 360 아침 전광판 시트 설명 한 줄 — '테이블 위 전광판에 짧게 흘러요'(13px · nowrap · 21.45px · 1줄) · 예전 문구('천천히 흘러요'·'짧고 따뜻한 인사 한 줄') 없음 · 시트 안쪽 폭 안 · 글자 폭 ≤ 320px",
                  okd360, detd360)
            shot(page, "02-group-board-say-360.png")

            # A9 스와이프 오늘↔모임
            swipe(page, 60, 620, 240, 626)
            t_back = page.evaluate(TODAY_JS)
            swipe(page, 300, 430, 120, 434)
            g_back = page.evaluate(TEAM_JS)
            okh2, deth2 = header_ok(g_back, "3명 함께", 360, 780)
            check("A9 오늘↔모임 좌우 스와이프 유지 — 오른쪽: 모임→오늘(로고 그대로 · #teamHead 숨김 · topbar 60) · 왼쪽: 오늘→모임(헤더 한 줄 '아침나무 · 6:50 테이블 · 3명 함께 · 해' 유지) · 가로 넘침 0",
                  t_back["brandVisible"] and t_back["headHidden"] is True and not t_back["groupTitle"] and t_back["hasCard"] and t_back["topbar"]["h"] == 60
                  and okh2, deth2)
            ctx.close()

            # ================= B. 내 폴라로이드(사진 꽉 채우기 · 1명 함께 · 시간 외) =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(2)), tag="B:", init_script=NATIVE_INIT)
            onboard(page)
            seed_mine(page, PHOTOS["portrait"])
            open_group(page)
            mbp = page.evaluate(TEAM_JS)
            my = mbp["cards"][0] if mbp["cards"] else None
            okc, detc = fill_ok(my)
            okhb, dethb = header_ok(mbp, "3명 함께", 360, 780)
            check("B1 세로 사진(720×1280) 꽉 채우기 유지 — img 경계 == .tbl-shot(빈 여백 0) · object-fit:cover · 내 폴라로이드 '룩말♡ · 06:48 나' · 헤더 '3명 함께'(피드 2 + 나) 한 줄",
                  okc and my and my["isMine"] and my["hasPhoto"] and my["img"]["natural"] == [720, 1280]
                  and my["cap"]["me"] == "나" and "룩말♡ · 06:48" in my["cap"]["txt"] and okhb,
                  [detc, my and my["cap"], dethb])
            shot(page, "03-group-photo-360.png")
            ctx.close()

            ctx, page, api, ab = new_ctx(browser, dt(10, 24, 20), api=MockAPI(feed_rows(1)), tag="B2:", init_script=NATIVE_INIT)
            onboard(page, nick="룩말♡")
            seed_mine(page, PHOTOS["portrait"], offtime=True, taken="2026-12-28T10:24:00+09:00", hhmm="10:24")
            open_group(page)
            mo = page.evaluate(TEAM_JS)
            of = mo["cards"][0] if mo["cards"] else None
            oko, _ = fill_ok(of)
            okho, detho = header_ok(mo, "2명 함께", 360, 780)
            check("B2 시간 외 사진(세로 · 10:24) 표시 유지 — is-offtime · 점 빈 링 · 시각 한 톤 옅게 · '룩말♡ · 10:24 나' · 헤더 '2명 함께'(피드 1 + 나) 한 줄",
                  oko and of and of["isOfftime"] and of["isMine"] and "is-off" in (of["cap"]["dot"]["cls"] if of["cap"]["dot"] else "")
                  and of["cap"]["dot"]["bg"] == "rgba(0, 0, 0, 0)" and of["cap"]["timeColor"] == "rgb(163, 146, 124)"
                  and "10:24" in of["cap"]["txt"] and of["cap"]["me"] == "나" and okho, detho)
            ctx.close()

            # 사용자 캡처와 같은 1명 함께 (내 사진 1장 + 빈 피드)
            ctx, page, api, ab = new_ctx(browser, dt(13, 19, 20), api=MockAPI(feed_rows(0)), tag="B3:", init_script=NATIVE_INIT)
            onboard(page, nick="룩말♡")
            seed_mine(page, PHOTOS["portrait"], offtime=True, taken="2026-12-28T13:19:00+09:00", hhmm="13:19")
            open_group(page)
            m1 = page.evaluate(TEAM_JS)
            okh1, deth1 = header_ok(m1, "1명 함께", 360, 780)
            okt1, dett1 = table_ok(m1)
            check("B3 사용자 캡처 시나리오(360 · 1명) — 헤더 '🌳 아침나무 6:50 테이블 1명 함께 [해]' 한 줄 · 우드 테이블 안엔 전광판 아래 바로 내 폴라로이드 1장 · 테이블 안 인원 표시 0 · 커피잔 1개 겹침 0",
                  okh1 and okt1 and m1["seated"] == 1 and m1["count"] == "1명 함께" and m1["countInTopbar"]
                  and m1["cards"][0]["cap"]["txt"].startswith("룩말♡ · 13:19")
                  and not any(intersects(c["pola"]["rect"], m1["cupSpot"]) for c in m1["cards"]),
                  [deth1, dett1, m1["count"]])
            shot(page, "04-group-1person-mine-360.png")
            ctx.close()

            # ================= C. 인원수 시나리오 0 / 1 / 2 / 4명 (360×780) =================
            scen = {}
            for n in (0, 1, 2, 4):
                ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(n)), tag="C%d:" % n, init_script=NATIVE_INIT)
                onboard(page)
                open_group(page)
                scen[n] = page.evaluate(TEAM_JS)
                if n in (0, 4):
                    shot(page, "05-group-%dpeople-360.png" % n, full=True)
                ctx.close()
            exp_map = {0: "빈 테이블", 1: "1명 함께", 2: "2명 함께", 4: "4명 함께"}
            c1 = scen[0]
            okh, deth = header_ok(c1, "빈 테이블", 360, 780)
            okt, dett = table_ok(c1)
            check("C1 0명(360) — 헤더 '빈 테이블' 한 줄(잘림/겹침 0) · 빈 전광판('여기를 눌러 오늘 아침 한마디 남기기') 테이블 맨 위 · 폴라로이드 0 · 커피잔 1개 · 테이블 안 인원 표시 0 · 한 화면",
                  okh and okt and c1["seated"] == 0 and c1["empties"] == 1 and c1["cupSvg"]
                  and "tbl-board is-empty" in (c1["boardCls"] or "") and c1["boardTxt"] == "여기를 눌러 오늘 아침 한마디 남기기",
                  [deth, dett, c1["boardCls"], c1["boardTxt"]])
            c2 = scen[1]
            okh2, deth2 = header_ok(c2, "1명 함께", 360, 780)
            okt2, dett2 = table_ok(c2)
            check("C2 1명(360) — 헤더 '1명 함께' 한 줄 · 폴라로이드 1장(156px · 사진 148px) 2열 첫 칸 · 캡션 한 줄 · 커피잔 겹침 0 · 테이블 안 인원 0 · 한 화면",
                  okh2 and okt2 and c2["seated"] == 1 and c2["empties"] == 1 and c2["cards"][0]["pola"]["offW"] == 156
                  and c2["cards"][0]["shot"]["offW"] == 148
                  and not any(intersects(c["pola"]["rect"], c2["cupSpot"]) for c in c2["cards"]), deth2)
            c3 = scen[2]
            okh3, deth3 = header_ok(c3, "2명 함께", 360, 780)
            okt3, dett3 = table_ok(c3)
            same_row = abs(c3["cards"][0]["pola"]["rect"]["t"] - c3["cards"][1]["pola"]["rect"]["t"]) <= 4
            pair3 = intersects(c3["cards"][0]["pola"]["rect"], c3["cards"][1]["pola"]["rect"])
            check("C3 2명(360) — 헤더 '2명 함께' 한 줄 · 두 폴라로이드 한 줄 · 2열 폭 156px 동일 · 서로/커피잔 겹침 0 · 한 화면",
                  okh3 and okt3 and c3["seated"] == 2 and same_row and not pair3
                  and c3["cards"][0]["pola"]["offW"] == c3["cards"][1]["pola"]["offW"] == 156
                  and not any(intersects(c["pola"]["rect"], c3["cupSpot"]) for c in c3["cards"]), deth3)
            c4 = scen[4]
            okh4, deth4 = header_ok(c4, "4명 함께", 360, 780)
            okt4, dett4 = table_ok(c4)
            rows4 = sorted(set(round(c["pola"]["rect"]["t"] / 20) for c in c4["cards"]))
            pair4 = any(intersects(c4["cards"][i]["pola"]["rect"], c4["cards"][j]["pola"]["rect"]) for i in range(len(c4["cards"])) for j in range(i + 1, len(c4["cards"])))
            check("C4 4명(360) — 헤더 '4명 함께' 한 줄(간격 유지 · 잘림 0) · 2열×2행 · 서로 겹침 0 · 그리드가 커피잔 영역 위에서 끝남 · 가로 넘침 0",
                  okh4 and okt4 and c4["seated"] == 4 and len(rows4) == 2 and not pair4
                  and c4["grid"]["b"] <= c4["cupZone"]["t"] - 8
                  and not any(intersects(c["pola"]["rect"], c4["cupSpot"]) for c in c4["cards"]), [deth4, rows4, pair4])

            # ================= D. 390×844 — 헤더 한 줄 · 인원 시나리오 0/1/4명 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows(3)), tag="D390:", init_script=NATIVE_INIT)
            onboard(page)
            # v73 ⓪-3: 390 오늘 카드 상단 한 줄 · 시간 외 상태 여유
            h390t = page.evaluate(HEAD_JS)
            okh390t, deth390t = head_ok(h390t, 390, 1, "6:50")
            check("V3 390 오늘 카드 상단 한 줄 — [1단계] 6:50 기상 · 시계 42px · gap 10px · 세로 중심 일치 · 가운데 정렬 · 행 44.1px · 겹침/줄바꿈 0",
                  okh390t, deth390t)
            seed_log(page, OFFTIME_LOG)
            hoff390 = page.evaluate(HEAD_JS)
            oko390, deto390 = offtime_ok(hoff390, 390, 844)
            check("V4 390 시간 외 상태 — 한 줄 유지 · 카드 하단↔탭바 91px(≥30) · 버튼 하단↔탭바 106px(≥40) · 스크롤·잘림 0(docH ≤ 844) · 여백 13/7/16 유지",
                  oko390 and head_ok(hoff390, 390, 1, "6:50")[0], deto390)
            shot(page, "13-today-offtime-390.png")
            clear_log(page, api, feed_rows(3))
            t390 = page.evaluate(TODAY_JS)
            open_group(page)
            m390 = page.evaluate(TEAM_JS)
            okh390, deth390 = header_ok(m390, "3명 함께", 390, 844)
            okt390, dett390 = table_ok(m390)
            okp390, detp390 = polaroid_ok(m390, 390)
            c390 = m390["cards"][0] if m390["cards"] else None
            gap390 = m390["tabbar"]["t"] - m390["table"]["b"]
            check("D1 390 모임 헤더 한 줄 — 아침나무 · 6:50 테이블(21px) · '3명 함께'(11.5px 세이지 그레이) · 해 아이콘 · 겹침/잘림 0 · 상단바 60px · 우드 테이블 안 인원 0",
                  t390["brandVisible"] and t390["topbar"]["h"] == 60 and okh390 and okt390
                  and m390["countFontSize"] == "11.5px" and m390["titleFontSize"] == "21px",
                  [deth390, t390["topbar"]])
            check("D2 390×844 모임 회귀 — 2열 큰 폴라로이드(179px 179px · 166px · 사진 158×158) · 테이프/기울기/캡션 한 줄 · 워터마크 44% · 커피잔 겹침 0 · 테이블 탭바 바로 위(여백 16~40 · 높이 ≥ 600) · 한 화면(docH ≤ 844) · 가로 넘침 0",
                  okp390 and m390["seated"] == 3 and m390["empties"] == 1 and c390 and c390["pola"]["offW"] == 166
                  and c390["shot"]["offW"] == 158 and m390["table"]["h"] >= 600 and 16 <= gap390 <= 40
                  and m390["docH"] <= 844 and m390["sw"] <= 390,
                  [detp390, m390["table"], gap390, m390["docH"]])
            shot(page, "06-group-390.png")
            page.locator(".tbl-board").click()
            page.wait_for_timeout(520)
            bs390 = page.evaluate(BOARD_SHEET_JS)
            okd390, detd390 = desc_ok(bs390["desc"] if bs390 else None, 390)
            check("V5 390 아침 전광판 시트 설명 한 줄 — '테이블 위 전광판에 짧게 흘러요'(nowrap · 21.45px · 1줄) · 예전 문구 없음 · 시트 안쪽 폭 안 · 글자 폭 ≤ 350px",
                  okd390 and bs390 and bs390["h3"] == "오늘 아침 한마디" and bs390["kicker"] == "아침 전광판", detd390)
            shot(page, "14-board-sheet-390.png")
            ctx.close()

            scen390 = {}
            for n in (0, 1, 4):
                ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows(n)), tag="D390-%d:" % n, init_script=NATIVE_INIT)
                onboard(page)
                open_group(page)
                scen390[n] = page.evaluate(TEAM_JS)
                if n in (1, 4):
                    shot(page, "07-group-390-%dpeople.png" % n, full=True)
                ctx.close()
            for n in (0, 1, 4):
                mm = scen390[n]
                okx, detx = header_ok(mm, exp_map[n], 390, 844)
                oktx, dettx = table_ok(mm)
                check("D3 390×844 %s — 헤더 한 줄(겹침·줄바꿈·잘림 0 · 상단바 60px) · 테이블 안 인원 0 · 폴라로이드 %d장 · 가로 넘침 0" % (exp_map[n], n),
                      okx and oktx and mm["seated"] == n and mm["count"] == exp_map[n],
                      [detx, dettx, mm["count"], mm["seated"]])

            # ================= E. 설정 화면 — 닉네임 변경 · 기상송 섹션 제거 (추가 지시) =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(2)), tag="E:", init_script=NATIVE_INIT)
            onboard(page)
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(460)
            st = page.evaluate(SETTINGS_JS)
            check("E1 설정 화면에서 '모임(닉네임 변경)' · '기상송' 완전히 제거 — 섹션 ['데이터','지원 현황','정보']뿐 · #setAlarmEnabled 0 · .alarm-row 0 · .alarm-notice 0 · .alarm-play 0 · openNickEdit 0 · 문구(닉네임·기상송·알람 사용·미리듣기·사진을 찍어 인증하기 전까지) 0",
                  st and st["secs"] == ["데이터", "지원 현황", "정보"]
                  and (not st["hasNickRow"]) and (not st["hasAlarmToggle"]) and st["alarmRows"] == 0
                  and (not st["alarmNotice"]) and st["alarmPlay"] == 0
                  and (not st["hasNickTxt"]) and (not st["hasNickWord"]) and (not st["hasAlarmWord"])
                  and (not st["hasAlarmUse"]) and (not st["hasNoticeTxt"]) and (not st["hasPreviewTxt"])
                  and st["sw"] <= 360,
                  st and [st["secs"], st["hasNickRow"], st["hasAlarmToggle"], st["alarmRows"], st["hasNickTxt"], st["hasAlarmWord"], st["hasPreviewTxt"]])
            check("E2 설정 나머지 유지 — JSON 백업/복원/모든 기록 지우기 · 지원 현황 · 정보(버전 20261228-73 · 설계 원리) · 방문자 통계 행은 맨 아래 섹션 · 한 화면",
                  st and st["buttons"] == ["JSON으로 백업하기 ↓", "JSON 백업 복원하기 ↑", "모든 기록 지우기 ›"]
                  and st["version"] == "20261228-73" and st["statsInLast"] and st["statsAria"] == "방문자 통계"
                  and "지원 현황" in st["txt"] and "서버 동기화 · 로그인" in st["txt"]
                  and st["docH"] <= 780 + 1,
                  st and [st["buttons"], st["version"], st["statsInLast"], st["docH"]])
            shot(page, "08-settings-360.png")
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(460)
            ps = page.evaluate("""() => { const sh = document.querySelector('.sheet'); const p = document.getElementById('statsPassInput'); return { h3: sh && sh.querySelector('h3') ? sh.querySelector('h3').textContent.trim() : null, pass: p ? { type: p.type, maxlength: p.maxLength } : null }; }""")
            page.fill("#statsPassInput", "3712")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(700)
            ss = page.evaluate("""() => ({ h3: document.querySelector('.sheet h3') ? document.querySelector('.sheet h3').textContent.trim() : null, today: document.getElementById('stToday') ? document.getElementById('stToday').textContent : null, total: document.getElementById('stTotal') ? document.getElementById('stTotal').textContent : null, install: document.getElementById('stInstall') ? document.getElementById('stInstall').textContent : null })""")
            check("E3 방문자 통계(3712) 유지 — 비밀번호 시트 → 3712 → 오늘 56명 · 누적 1,234명 · 앱 실행 7명 · abacus 요청 전부 모의 응답(실제 카운터 0) · hit visitors-total/visitors-20261228/app-installs-total",
                  ps["h3"] == "비밀번호" and ps["pass"] and ps["pass"]["type"] == "password" and ps["pass"]["maxlength"] == 4
                  and ss["h3"] == "방문자 통계" and ss["today"] == "56명" and ss["total"] == "1,234명" and ss["install"] == "7명"
                  and ab.hit_keys() == ["visitors-total", "visitors-20261228", "app-installs-total"] and not ab.other
                  and all(h["ns"] == "habittree-github-io" for h in ab.hits),
                  [ps, ss, ab.hit_keys(), ab.other[:3]])
            shot(page, "09-stats-360.png")
            ctx.close()

            # ================= F. 3/4 온보딩 — 닉네임 · 기상송 기능 유지 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(2)), tag="F:", init_script=NATIVE_INIT)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            page.wait_for_timeout(220)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#obNick", timeout=5000)
            page.wait_for_timeout(260)
            o3 = page.evaluate(OB_JS)
            check("F1 3/4 '이름과 기상송을 정해요' 유지 — 라벨 '닉네임' · placeholder '예: 룩말♡' · maxlength 16 · 기상송 6곡(acoustic~classic) · 알람 사용 ON · 안내 띠 '사진을 찍어 인증하기 전까지 알람이 꺼지지 않아요.' · 미리듣기 6개 · 4칸 '3 / 4' · '모임 이름' 없음",
                  o3 and o3["meta"] == "3 / 4" and o3["segs"] == 4 and o3["h1"] == "이름과 기상송을 정해요"
                  and o3["nickLabel"] == "닉네임" and o3["nickAria"] == "닉네임" and o3["nickPh"] == "예: 룩말♡" and o3["nickMax"] == 16
                  and o3["alarmRows"] == 6 and o3["alarmSounds"] == ["acoustic", "energetic", "instrumental", "comic", "hiphop", "classic"]
                  and o3["alarmOn"] == ["acoustic"] and o3["alarmPlay"] == 6 and o3["toggle"] is True
                  and o3["alarmNotice"] and "사진을 찍어 인증하기 전까지 알람이 꺼지지 않아요." in o3["alarmNotice"]
                  and "기상송" in o3["alarmTitle"] and "모임 이름" not in (o3["txt"] or "") and o3["sw"] <= 360,
                  o3 and [o3["nickLabel"], o3["alarmRows"], o3["alarmOn"], o3["toggle"], o3["alarmNotice"], o3["meta"]])
            shot(page, "10-onboarding-3-alarm-360.png", full=True)

            # 3/4에서 닉네임 · 기상송(classic) · 알람 끄기 → localStorage · native sync
            page.fill("#obNick", "아침산책")
            page.locator('.alarm-row[data-sound="classic"] .alarm-pick').click()
            page.wait_for_timeout(320)
            o3b = page.evaluate(OB_JS)
            page.locator("#setAlarmEnabled").uncheck()
            page.wait_for_timeout(320)
            st_mid = ls_state(page)
            check("F2 3/4 조작 동작 — '은은한 모닝 클래식' 선택 → .alarm-row.is-on classic 이동 · 알람 스위치 끄기 → tinyme.alarm.v1 {enabled:false, soundId:'classic'} · HabitTreeNative.syncAlarmConfig 호출 · 미리듣기 버튼 6개 그대로",
                  o3b["alarmOn"] == ["classic"] and st_mid["alarm"] == {"enabled": False, "soundId": "classic"}
                  and len(st_mid["native"]) >= 2
                  and any(isinstance(n, dict) and n.get("enabled") is False and n.get("soundId") == "classic" for n in st_mid["native"]),
                  [o3b["alarmOn"], st_mid["alarm"], st_mid["native"][-2:]])
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(260)
            page.fill("#fWakePurpose", "커피한잔")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            st_f = ls_state(page)
            check("F3 3/4에서 정한 닉네임 저장 유지 — 저장 후 tinyme.nick.v1 '아침산책' · tinyme.alarm.v1 그대로 · 오늘 카드 복귀 · 알람 설정 다시 열어도 남아 있음",
                  st_f["nick"] == "아침산책" and st_f["alarm"] == {"enabled": False, "soundId": "classic"},
                  [st_f["nick"], st_f["alarm"]])
            ctx.close()

            # F4 수정 버튼 → 1/4 → 2/4 → 3/4에서 닉네임 변경 가능
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(1)), tag="F4:", init_script=NATIVE_INIT)
            onboard(page, nick="아침산책")
            page.locator('[data-action="editHabit"]').first.click()
            page.wait_for_selector(".ob", timeout=5000)
            page.wait_for_timeout(320)
            e1 = page.evaluate(OB_JS)
            page.locator('.ob-actions .btn-game').click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            page.wait_for_timeout(320)
            e2 = page.evaluate(OB_JS)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#obNick", timeout=5000)
            page.wait_for_timeout(320)
            e3 = page.evaluate(OB_JS)
            page.fill("#obNick", "새벽산책")
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(300)
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            st_edit = ls_state(page)
            check("F4 오늘 '수정' → 1/4 → 2/4 → 3/4에서 닉네임 변경 유지 — 3/4 #obNick에 '아침산책'이 들어 있고 '새벽산책'으로 바꿔 저장 → tinyme.nick.v1 '새벽산책' · 오늘 화면 복귀 · 가로 넘침 0",
                  e3 and e3.get("nickVal") == "아침산책" and e3.get("meta") == "3 / 4" and e3.get("alarmRows") == 6
                  and e1 and e1.get("meta") == "1 / 4" and e2 and e2.get("meta") == "2 / 4"
                  and st_edit["nick"] == "새벽산책",
                  [e1 and e1.get("meta"), e2 and e2.get("meta"), e3 and e3.get("nickVal"), st_edit["nick"]])
            ctx.close()

            # ================= L. 1~6단계 오늘 카드 상단 한 줄 (360 · 390) =================
            for vw, vh in ((360, 780), (390, 844)):
                ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=vw, vh=vh, api=MockAPI([]), tag="L%d:" % vw, init_script=NATIVE_INIT)
                onboard(page)
                ok_all = True
                rows = []
                for n in range(1, 7):
                    set_level(page, n)
                    hl = page.evaluate(HEAD_JS)
                    okn, detn = head_ok(hl, vw, n, CLOCKS[n - 1])
                    ok_all = ok_all and okn
                    rows.append({"ok": okn, "detail": None if okn else detn})
                    if n in (1, 6):
                        shot(page, "1%d-today-level%d-%d.png" % (n, n, vw))
                check("L1 %s 1~6단계 모두 '[N단계]  6:50→6:00 기상' 한 줄 · 가운데 정렬 · gap 10px · 세로 중심/겹침/줄바꿈 0 · 가로 넘침 0" % ("360×780" if vw == 360 else "390×844"),
                      ok_all, [r["detail"] for r in rows if not r["ok"]])
                ctx.close()

            # ================= H. 버전 문자열 · 코드 반영 =================
            def fetch(path):
                with urllib.request.urlopen(base_root.rstrip("/") + path, timeout=20) as r:
                    return r.read().decode("utf-8", "replace")
            try:
                idx = fetch("/index.html?qa=1")
                swj = fetch("/sw.js?qa=1")
                man = fetch("/manifest.json?qa=1")
                dat = fetch("/js/data.js?qa=1")
                appjs = fetch("/js/app.js?qa=1")
                css = fetch("/styles.css?qa=1")
                check("H1 버전 20261228-73 — index.html ?v=20261228-73 · manifest.json ?v=20261228-73 · data.js version '20261228-73' · sw.js CACHE 'habitgarden-20261228-73'(이전 72 캐시 아님)",
                      "styles.css?v=20261228-73" in idx and "js/app.js?v=20261228-73" in idx and "?v=20261228-73" in man
                      and "version: '20261228-73'" in dat and "var CACHE = 'habitgarden-20261228-73'" in swj
                      and "habitgarden-20261228-72" not in swj and "?v=20261228-72" not in idx,
                      [("20261228-73" in idx), ("20261228-73" in man), ("version: '20261228-73'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
                check("H2 v73 코드 반영 — app.js today-head-row 안에 today-level + today-hero · board-say-desc '테이블 위 전광판에 짧게 흘러요' · 예전 긴 설명 제거 · styles.css .today-head-row flex center gap 10px · .today-head-row .today-hero.today-hero-clock margin-top 0 · .sheet .board-say-desc nowrap · .today-level/.today-hero.today-hero-clock nowrap",
                      "today-head-row" in appjs and "board-say-desc" in appjs and "테이블 위 전광판에 짧게 흘러요" in appjs
                      and "테이블 위 전광판에 천천히 흘러요" not in appjs and "짧고 따뜻한 인사 한 줄" not in appjs
                      and ".today-head-row{display:flex;align-items:center;justify-content:center;gap:10px" in css
                      and ".today-head-row .today-hero.today-hero-clock{margin-top:0}" in css
                      and ".sheet .board-say-desc{white-space:nowrap}" in css
                      and "color:var(--sage);white-space:nowrap}" in css
                      and "font-variant-numeric:tabular-nums;white-space:nowrap}" in css,
                      [("today-head-row" in appjs), ("board-say-desc" in appjs), ("테이블 위 전광판에 짧게 흘러요" in appjs),
                       ("테이블 위 전광판에 천천히 흘러요" in appjs), (".today-head-row{display:flex;align-items:center;justify-content:center;gap:10px" in css),
                       (".sheet .board-say-desc{white-space:nowrap}" in css)])
                check("H3 v72 코드 반영 유지 — app.js 헤더 .tbl-headline(제목 + .tbl-count) · .tbl-meta 없음 · .tbl-count 세이지 그레이(#6F7C6E) · 설정에서 닉네임 변경·기상송 제거(alarmSettingsSectionHtml() 2회 · 3/4에서만 호출)",
                      "tbl-headline" in appjs and "tbl-meta" not in appjs and "tbl-meta" not in css
                      and ".app-shell.is-group .topbar .tbl-headline" in css
                      and "color:#6F7C6E" in css and "white-space:nowrap" in css.split(".tbl-count{", 1)[1][:220]
                      and "닉네임 변경<small>" not in appjs and "모임</div>" not in appjs
                      and appjs.count("alarmSettingsSectionHtml()") == 2
                      and "alarmSettingsSectionHtml()" in appjs.split("function obStep3Html", 1)[1][:600],
                      [("tbl-headline" in appjs), ("tbl-meta" in appjs), ("tbl-meta" in css), ("닉네임 변경<small>" in appjs), appjs.count("alarmSettingsSectionHtml()")])
            except Exception as ex:
                check("H1 버전 20261228-73 — 파일 확인", False, str(ex))
                check("H2 v73 코드 반영 — 파일 확인", False, str(ex))
                check("H3 v72 코드 반영 유지 — 파일 확인", False, str(ex))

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
