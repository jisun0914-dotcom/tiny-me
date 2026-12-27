r"""아침나무 v20261227-62 QA (360×780 · 390×844) —
① 확대 시트(리액션 3종 삭제 · 한마디 전용)
   - '☕ 굿모닝 · 👏 대단해요 · 🌿 파이팅' 3개 버튼 줄 완전 삭제(.cm-reacts 없음 · .cafe-react 0개 · 시트 글자에 없음)
   - 남는 구성: 큰 폴라로이드 → '닉네임 · HH:MM · 연속 N일째' → 한마디 목록 → '한마디 건네기' 입력 + '전송'
   - 기존 한마디 POST·Enter 전송·빈 입력 거부·새로고침 유지 그대로 · 리액션 cheers PATCH 0건
② 테이블 위 폴라로이드 우상단 배지 — 한마디(댓글)가 있을 때만 '💬 N'(0개면 배지 없음, 응원 수로는 안 붙음)
   - 댓글 전송 후 테이블로 돌아오면 배지 수가 바로 늘고, 새로고침 후에도 유지
③ 모임 → 탑뷰 우드 롱테이블 ('서로 다른 공간, 같은 아침.' · 'N명 함께' · 2열 · 빈 커피잔 행 맞춤) v61 그대로
④ 빈 커피잔 자리 탭 → '아직 비어 있는 자리예요' 토스트
⑤ 내 보상 사진 인증 → 내 자리(첫 칸) 실제 사진 폴라로이드 + 확대 시트(댓글 0개 → 배지 없음)
⑥ 빈 테이블('빈 테이블' + 커피잔 6잔) · 390×844 · 1/4/5/6/8/9명 롱테이블 · 오프라인 대체(한마디 로컬 저장 → 💬 1)
⑦ 3/3 환경 세팅 예시 문구 인라인 편집(체크박스 + 입력칸) → 오늘 캡션 반영 · 수정 왕복
⑧ 위젯 딥링크 #verify / ?action=verify → 오늘 탭 + 보상 사진 시트 자동 열림
⑨ 기존 회귀: 오늘 66칸(6·30·30)·세로 환경 캡션 / 기상 인증 시트 초심플·±10분 경계

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v62.py [--base URL] [--local]
"""
import argparse
import copy
import datetime
import functools
import json
import pathlib
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261227-62"
SHOTS = ROOT / "qa" / "shots" / "wake62"
OUT = ROOT / "qa" / "wake_v62.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
ENV_DEFAULT = ["11시 50분 전에 자기", "주말에도 비슷하게 일어나기", "핸드폰 멀리 두기"]
EMOJI_RE = r"[\u{1F300}-\u{1FAFF}\u2600-\u27BF]"


def dt(h, m, s=0):
    return datetime.datetime(2026, 12, 27, h, m, s, tzinfo=KST)


def make_photo(path, w, h):
    im = Image.new("RGB", (w, h), (238, 224, 198))
    d = ImageDraw.Draw(im)
    for i in range(h):
        d.line([(0, i), (w, i)], fill=(245 - i * 40 // h, 228 - i * 30 // h, 198 + i * 20 // h))
    d.ellipse([w * 0.32, h * 0.28, w * 0.68, h * 0.80], fill=(250, 246, 238), outline=(120, 96, 70), width=max(4, w // 150))
    d.rectangle([w * 0.26, h * 0.60, w * 0.74, h * 0.68], fill=(122, 150, 120))
    im.save(path, "JPEG", quality=92)
    return path


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_local():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


def feed_rows(today="2026-12-27"):
    """QA 모의 피드 — 실제 Supabase에는 쓰지 않고 route 로만 응답합니다."""
    return [
        {"id": 501, "group_key": "wake-650", "nickname": "룩말", "message": "기상 인증 · 06:47 · 커피 한 잔", "cheers": 2, "days": 3, "streak": 3,
         "created_at": today + "T06:47:12+09:00",
         "habit_group_comments": [{"id": 9101, "nickname": "성실한 산들바람 21", "message": "좋은 아침이에요!", "created_at": today + "T06:49:00+09:00"}]},
        {"id": 502, "group_key": "wake-650", "nickname": "성실한 산들바람 21", "message": "기상 인증 · 06:44 · 따뜻한 유자차", "cheers": 3, "days": 1, "streak": 1,
         "created_at": today + "T06:44:30+09:00", "habit_group_comments": []},
        {"id": 490, "group_key": "wake-650", "nickname": "꾸준한 물방울 66", "message": "기상 인증 · 06:46 · 따뜻한 차", "cheers": 1, "days": 5, "streak": 0,
         "created_at": "2026-12-26T06:46:00+09:00", "habit_group_comments": []},
    ]


def many_rows(n=7, today="2026-12-27"):
    rows = []
    for i in range(n):
        rows.append({"id": 600 + i, "group_key": "wake-650", "nickname": "손님%d" % (i + 1), "message": "기상 인증 · 06:%02d · 따뜻한 차" % (56 - i),
                     "cheers": i % 4, "days": i + 1, "streak": i, "created_at": today + "T06:%02d:10+09:00" % (56 - i), "habit_group_comments": []})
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
            for r in self.rows:
                if ("id=eq.%s" % r["id"]) in req.url:
                    r["cheers"] = body.get("cheers", r.get("cheers", 0))
            route.fulfill(status=200, content_type="application/json", body="")
        elif req.method == "POST":
            body = json.loads(req.post_data or "{}")
            self.cheer_posts.append(body)
            self.next_id += 1
            rec = dict(body)
            rec["id"] = self.next_id
            rec["created_at"] = "2026-12-27T06:48:40+09:00"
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
                   "message": body.get("message"), "created_at": "2026-12-27T06:50:00+09:00"}
            for r in self.rows:
                if str(r.get("id")) == str(body.get("post_id")):
                    r.setdefault("habit_group_comments", []).append(
                        {"id": rec["id"], "nickname": rec["nickname"], "message": rec["message"], "created_at": rec["created_at"]})
            route.fulfill(status=201, content_type="application/json", body=json.dumps([rec], ensure_ascii=False))
        else:
            route.fulfill(status=200, content_type="application/json", body="[]")


TODAY_JS = r"""() => {
  const q = document.getElementById('questCard'), tabs = document.getElementById('tabbar');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width) }; };
  const cap = q.querySelector('.today-env-cap');
  const items = Array.from(q.querySelectorAll('.today-env-cap .tec-item'));
  const cells = Array.from(q.querySelectorAll('.wc-cell'));
  const course = q.querySelector('.wake-course');
  const doneCells = cells.filter(c => c.classList.contains('is-done'));
  const nextCell = cells.findIndex(c => c.classList.contains('is-next'));
  const plainCell = cells.filter(c => !c.classList.contains('is-done') && !c.classList.contains('is-next'))[0] || null;
  const cs = plainCell ? getComputedStyle(plainCell) : null;
  const doneCs = doneCells.length ? getComputedStyle(doneCells[0]) : null;
  const nextCs = nextCell >= 0 ? getComputedStyle(cells[nextCell]) : null;
  return {
    cardTxt: q.textContent.replace(/\s+/g, ' ').trim(),
    hero: q.querySelector('.today-hero') && q.querySelector('.today-hero').textContent.trim(),
    cap: cap ? { dir: getComputedStyle(cap).flexDirection, align: getComputedStyle(cap).alignItems, rect: rec(cap), text: cap.textContent.replace(/\s+/g, ' ').trim() } : null,
    capItems: items.map(b => { const r = rec(b); const bs = getComputedStyle(b, '::before'); return { t: b.textContent.trim(), on: b.classList.contains('is-on'), pressed: b.getAttribute('aria-pressed'), top: r.top, h: r.h, before: bs.content, color: getComputedStyle(b).color, deco: getComputedStyle(b).textDecorationLine }; }),
    sep: Array.from(q.querySelectorAll('.today-env-cap .tec-sep')).map(s => getComputedStyle(s).display),
    links: q.querySelectorAll('.quest-link').length,
    actionBtns: Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    cells: cells.length, done: doneCells.length, next: nextCell,
    groups: Array.from(q.querySelectorAll('.wc-grp')).map(g => ({ cells: g.children.length, cols: parseInt(g.dataset.cols, 10), done: g.querySelectorAll('.is-done').length, next: g.querySelectorAll('.is-next').length, rect: rec(g), cw: Math.round(g.children[0].getBoundingClientRect().width * 10) / 10, ch: Math.round(g.children[0].getBoundingClientRect().height * 10) / 10 })),
    labels: Array.from(q.querySelectorAll('.wc-labels span')).map(s => ({ t: s.textContent.trim(), now: s.classList.contains('is-now') })),
    day: course && course.dataset.day, total: course && course.dataset.total,
    count: q.querySelector('.wc-count') && q.querySelector('.wc-count').textContent.replace(/\s+/g, ' ').trim(),
    course: rec(course),
    cellBg: cs && cs.backgroundColor, doneBg: doneCs && doneCs.backgroundColor, nextShadow: nextCs && nextCs.boxShadow,
    tree: rec(q.querySelector('.quest-tree')),
    record: rec(q.querySelector('.record-panel')),
    rp: q.querySelector('.record-panel') && q.querySelector('.record-panel').textContent.replace(/\s+/g, ' ').trim(),
    rpLinks: q.querySelectorAll('.rp-link, [data-action="openHabitRecordSheet"]').length,
    rpRect: rec(q.querySelector('.record-panel')),
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    cardBottom: Math.round(q.getBoundingClientRect().bottom), tabsTop: Math.round(tabs.getBoundingClientRect().top)
  };
}"""

SHEET_JS = r"""() => {
  const s = document.querySelector('.sheet'); if (!s) return null;
  const txt = s.textContent.replace(/\s+/g, ' ').trim();
  const rw = s.querySelector('.wake-reward');
  const img = s.querySelector('.wake-prev img');
  return {
    kicker: s.querySelector('.sheet-kicker') && s.querySelector('.sheet-kicker').textContent.trim(),
    h3: s.querySelector('h3') && s.querySelector('h3').textContent.trim(),
    reward: rw && rw.textContent.trim(),
    rewardEmoji: rw ? /EMOJI_RE/u.test(rw.textContent) : null,
    locked: s.querySelector('.wake-shot-locked') && s.querySelector('.wake-shot-locked').textContent.replace(/\s+/g, ' ').trim(),
    lockedDisabled: !!(s.querySelector('.wake-shot-locked') && s.querySelector('.wake-shot-locked').disabled),
    link: s.querySelector('.wake-practice-link') && s.querySelector('.wake-practice-link').textContent.trim(),
    shot: s.querySelector('.wake-shot') && s.querySelector('.wake-shot').textContent.replace(/\s+/g, ' ').trim(),
    shotTag: s.querySelector('.wake-shot') && s.querySelector('.wake-shot').tagName,
    album: s.querySelector('.wake-album') && s.querySelector('.wake-album').textContent.trim(),
    albumInsideLabel: !!(s.querySelector('.wake-album') && s.querySelector('.wake-album').closest('label')),
    practiceLine: s.querySelector('.wake-practice-line') && s.querySelector('.wake-practice-line').textContent.trim(),
    winOn: !!s.querySelector('.wake-win.is-on'),
    winOff: s.querySelector('.wake-win.is-off') && s.querySelector('.wake-win.is-off').textContent.replace(/\s+/g, ' ').trim(),
    hint: s.querySelector('.wake-win-hint, .wake-shot-note') && s.querySelector('.wake-win-hint, .wake-shot-note').textContent.trim(),
    hasInjeongTime: txt.includes('인증 시간'),
    hasLongHint: txt.includes('지났어요') || txt.includes('부터 찍을 수 있어요'),
    hasNowOk: txt.includes('지금 바로 인증 가능'),
    txt,
    btns: Array.from(s.querySelectorAll('.btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    links: Array.from(s.querySelectorAll('.sheet-link')).map(b => b.textContent.trim()),
    sheetH: Math.round(s.getBoundingClientRect().height),
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight,
    prev: img ? { src: img.src.slice(0, 23), len: img.src.length, nw: img.naturalWidth, nh: img.naturalHeight } : null,
    badge: s.querySelector('.wake-prev-badge') && s.querySelector('.wake-prev-badge').textContent.trim(),
    prevCap: s.querySelector('.wake-prev-cap') && s.querySelector('.wake-prev-cap').textContent.trim(),
    cam: !!s.querySelector('#wakeCamVideo'),
    camSnap: s.querySelector('.wake-cam-snap') && s.querySelector('.wake-cam-snap').textContent.replace(/\s+/g, ' ').trim(),
    retake: s.querySelector('.wake-retake') && s.querySelector('.wake-retake').textContent.trim(),
    practiceNote: s.querySelector('.wake-practice-note') && s.querySelector('.wake-practice-note').textContent.trim()
  };
}"""

TEAM_JS = r"""() => {
  const g = document.getElementById('view-group');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  const cs = (el, p) => el ? getComputedStyle(el)[p] : null;
  const table = g.querySelector('.tbl-table');
  const seats = Array.from(g.querySelectorAll('.tbl-seat'));
  const txt = g.textContent.replace(/\s+/g, ' ').trim();
  return {
    chips: g.querySelectorAll('.group-chips, .team-chips, [data-action="teamFilter"]').length,
    title: g.querySelector('.tbl-title') && g.querySelector('.tbl-title').textContent.replace(/\s+/g, ' ').trim(),
    sub: g.querySelector('.tbl-sub') && g.querySelector('.tbl-sub').textContent.replace(/\s+/g, ' ').trim(),
    count: g.querySelector('.tbl-count') && g.querySelector('.tbl-count').textContent.replace(/\s+/g, ' ').trim(),
    countAria: g.querySelector('.tbl-count') && g.querySelector('.tbl-count').getAttribute('aria-label'),
    countBold: g.querySelector('.tbl-count b') && g.querySelector('.tbl-count b').textContent.trim(),
    countTag: g.querySelector('.tbl-count') && g.querySelector('.tbl-count').tagName,
    nickBtn: (() => { const b = g.querySelector('.tbl-head [data-action="openNickEdit"]'); if (!b) return null; const nb = b.querySelector('.tbl-nick-name'); return { txt: b.textContent.replace(/\s+/g, ' ').trim(), name: nb ? nb.textContent.trim() : b.textContent.replace(/\s+/g, ' ').trim(), aria: b.getAttribute('aria-label'), title: b.getAttribute('title'), rect: rec(b), h: rec(b).h, w: rec(b).w, inHead: !!b.closest('.tbl-head') }; })(),
    nickBtns: g.querySelectorAll('[data-action="openNickEdit"]').length,
    gridAria: g.querySelector('.tbl-grid') && g.querySelector('.tbl-grid').getAttribute('aria-label'),
    cta: g.querySelectorAll('.wake-cta, [data-action="openWakeMission"]').length,
    hasInjeongBtn: txt.includes('기상 인증하기'),
    headRect: rec(g.querySelector('.tbl-head')),
    tableRect: rec(table),
    tableBg: (cs(table, 'backgroundImage') || ''),
    tableBgSize: cs(table, 'backgroundSize'),
    tableBgRepeat: cs(table, 'backgroundRepeat'),
    beforeH: table ? getComputedStyle(table, '::before').height : null,
    beforeMask: table ? (getComputedStyle(table, '::before').webkitMaskImage || getComputedStyle(table, '::before').maskImage) : null,
    afterShadow: table ? getComputedStyle(table, '::after').boxShadow : null,
    tableShadow: cs(table, 'boxShadow'),
    gridCols: g.querySelector('.tbl-grid') ? getComputedStyle(g.querySelector('.tbl-grid')).gridTemplateColumns : null,
    gridRect: rec(g.querySelector('.tbl-grid')),
    seats: seats.map(s => {
      const p = s.querySelector('.tbl-pola');
      const m = p ? getComputedStyle(p).transform : null;
      let deg = null;
      if (m && m !== 'none') { const v = m.replace(/^matrix\(|\)$/g, '').split(',').map(Number); deg = Math.round(Math.atan2(v[1], v[0]) * 180 / Math.PI * 100) / 100; }
      const cup = s.querySelector('.tbl-cup-svg');
      return {
        cls: s.className, action: s.getAttribute('data-action'), id: s.getAttribute('data-id'), aria: s.getAttribute('aria-label'),
        rect: rec(s),
        isSeated: s.classList.contains('is-seated'), isMine: s.classList.contains('is-mine'), isEmpty: s.classList.contains('is-empty'),
        deg: deg, polaroidBg: p ? cs(p, 'backgroundColor') : null, polaroidBgImg: p ? (cs(p, 'backgroundImage') || '') : null, polaroidShadow: p ? cs(p, 'boxShadow') : null,
        tape: !!s.querySelector('.tbl-tape'),
        hasPhoto: !!s.querySelector('.tbl-shot .cafe-photo'), photoSrc: s.querySelector('.cafe-photo') ? s.querySelector('.cafe-photo').src.slice(0, 23) : null,
        photoNw: s.querySelector('.cafe-photo') ? s.querySelector('.cafe-photo').naturalWidth : 0,
        hasIllus: !!s.querySelector('.tbl-shot .tbl-illus svg'),
        hasCup: !!cup, cupParts: cup ? { circles: cup.querySelectorAll('circle').length, grads: cup.querySelectorAll('linearGradient, radialGradient').length, handle: !!cup.querySelector('path[stroke-width="7"]') } : null,
        cap: s.querySelector('.tbl-cap') && s.querySelector('.tbl-cap').textContent.replace(/\s+/g, ' ').trim(),
        nick: s.querySelector('.tbl-nick') && s.querySelector('.tbl-nick').textContent.trim(),
        time: s.querySelector('.tbl-time') && s.querySelector('.tbl-time').textContent.replace(/\s+/g, ' ').trim(),
        dot: !!s.querySelector('.tbl-dot'), me: s.querySelector('.tbl-me') && s.querySelector('.tbl-me').textContent.trim(),
        cheer: s.querySelector('.tbl-cheer') && s.querySelector('.tbl-cheer').textContent.replace(/\s+/g, ' ').trim(),
        cheerAria: s.querySelector('.tbl-cheer') && s.querySelector('.tbl-cheer').getAttribute('aria-label'),
        cheerCount: s.querySelectorAll('.tbl-cheer').length
      };
    }),
    seated: seats.filter(s => s.classList.contains('is-seated')).length,
    empties: seats.filter(s => s.classList.contains('is-empty')).length,
    more: g.querySelector('.tbl-more') && g.querySelector('.tbl-more').textContent.trim(),
    moreBtn: g.querySelectorAll('.tbl-more, [data-action="toggleTeamMore"]').length,
    hasOldMoreTxt: txt.includes('이전 테이블') || txt.includes('더 보기'),
    offline: g.querySelector('.tbl-offline') && g.querySelector('.tbl-offline').textContent.trim(),
    toast: document.getElementById('toast') && document.getElementById('toast').textContent.trim(),
    toastOn: !!(document.getElementById('toast') && document.getElementById('toast').classList.contains('is-on')),
    docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth,
    tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top),
    viewH: innerHeight
  };
}"""

MODAL_JS = r"""() => {
  const s = document.querySelector('.sheet');
  if (!s) return null;
  const m = s.querySelector('.cafe-modal');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  const img = s.querySelector('.cm-shot .cafe-photo');
  const rw = s.querySelector('.cm-reward');
  return {
    hasModal: !!m, id: m && m.dataset.teamId, mine: !!(m && m.classList.contains('is-mine')),
    txt: m ? m.textContent.replace(/\s+/g, ' ').trim() : '',
    pola: rec(s.querySelector('.cm-pola')), shot: rec(s.querySelector('.cm-shot')),
    hasPhoto: !!img, photoSrc: img ? img.src.slice(0, 23) : null, photoNw: img ? img.naturalWidth : 0, photoNh: img ? img.naturalHeight : 0,
    hasIllus: !!s.querySelector('.cm-shot .tbl-illus svg'),
    reward: rw && rw.textContent.trim(), stamp: s.querySelector('.cm-stamp') && s.querySelector('.cm-stamp').textContent.trim(),
    by: s.querySelector('.cm-by') && s.querySelector('.cm-by').textContent.replace(/\s+/g, ' ').trim(),
    byRect: rec(s.querySelector('.cm-by')),
    reacts: Array.from(s.querySelectorAll('.cm-reacts .cafe-react')).map(b => ({ kind: b.dataset.kind, txt: b.textContent.replace(/\s+/g, ' ').trim(), on: b.classList.contains('is-on'), pressed: b.getAttribute('aria-pressed'), num: b.querySelector('b') && b.querySelector('b').textContent.trim(), bg: getComputedStyle(b).backgroundColor })),
    reactsRow: !!s.querySelector('.cm-reacts, .cafe-reacts'),
    reactButtons: s.querySelectorAll('.cafe-react, [data-action="reactTeam"]').length,
    anyReactBtn: document.querySelectorAll('.cafe-react, [data-action="reactTeam"]').length,
    saysRect: rec(s.querySelector('.cm-says')),
    sayRect: rec(s.querySelector('.cm-say')),
    hasSaysBox: !!s.querySelector('.cm-says'),
    says: Array.from(s.querySelectorAll('.cm-says .cafe-say-item')).map(p => p.textContent.replace(/\s+/g, ' ').trim()),
    input: (() => { const i = s.querySelector('.cm-say .cafe-say-input'); return i ? { id: i.id, ph: i.placeholder, val: i.value, h: rec(i).h } : null; })(),
    send: s.querySelector('.cm-say .cafe-say-btn') && s.querySelector('.cm-say .cafe-say-btn').textContent.trim(),
    sheetRect: rec(s), sheetH: Math.round(s.getBoundingClientRect().height),
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight
  };
}"""

ENV3_JS = r"""() => {
  const o = document.querySelector('.ob-step3');
  if (!o) return null;
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  const ex = Array.from(o.querySelectorAll('.env-ex-item'));
  const cu = Array.from(o.querySelectorAll('.env-custom-list .env-item'));
  return {
    h1: o.querySelector('.ob-h1-one') && o.querySelector('.ob-h1-one').textContent.trim(),
    ex: ex.map(r => { const i = r.querySelector('input[type=text]'); const cb = r.querySelector('input[type=checkbox]'); return { id: i && i.id, val: i && i.value, ph: i && i.placeholder, cbId: cb && cb.id, checked: cb && cb.checked, on: r.classList.contains('is-on'), rect: rec(r), hasIcon: !!r.querySelector('.env-edit-ic'), aria: i && i.getAttribute('aria-label') }; }),
    cu: cu.map(r => { const i = r.querySelector('input[type=text]'); const cb = r.querySelector('input[type=checkbox]'); return { id: i && i.id, val: i && i.value, ph: i && i.placeholder, checked: cb && cb.checked, on: r.classList.contains('is-on'), hasDel: !!r.querySelector('.env-del') }; }),
    add: o.querySelector('.env-add') && o.querySelector('.env-add').textContent.trim(),
    docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth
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
    img_land = make_photo(SHOTS / "test-cup-land.jpg", 1600, 1200)
    results = []
    js_errors = []
    net_notes = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:220]) if detail != "" and not ok else ""))

    def shot(page, name, full=False):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(360)
        page.screenshot(path=str(SHOTS / name), full_page=full)

    def new_ctx(browser, clock, vw=360, vh=780, api=None, tag="", fail_api=False):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1,
                                  has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (net_notes.append(tag + m.text) if "Failed to load resource" in m.text else js_errors.append(tag + "console:" + m.text)) if m.type == "error" else None)
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        if api is None:
            api = MockAPI([], fail=fail_api)
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        if clock is not None:
            page.clock.install(time=clock)
        page.goto(base, wait_until="networkidle")
        page.evaluate("() => { localStorage.clear(); }")
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(200)
        return ctx, page, api

    def onboard_start(page):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)

    def onboard_finish(page, purpose="커피한잔"):
        page.locator('[data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        if purpose:
            page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def onboard(page, purpose="커피한잔"):
        onboard_start(page)
        onboard_finish(page, purpose)

    def open_sheet(page):
        page.locator('[data-action="openWakeMission"]').click()
        page.wait_for_selector(".sheet .wake-reward", timeout=4000)
        page.wait_for_timeout(320)

    def goto_group(page, wait=850):
        page.locator(".tab[data-view='group']").click()
        page.wait_for_timeout(wait)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 오늘 화면 — 세로 환경 캡션 · 링크 삭제 · 66칸(0/66) =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), tag="A:")
            onboard(page, "커피한잔")
            t0 = page.evaluate(TODAY_JS)
            check("A1 오늘 화면 — 환경 캡션이 세로 줄(column · 가운데 정렬) · 항목 3개",
                  t0["cap"] and t0["cap"]["dir"] == "column" and t0["cap"]["align"] == "center" and [x["t"] for x in t0["capItems"]] == ENV_DEFAULT,
                  [t0["cap"], [x["t"] for x in t0["capItems"]]])
            gaps = [t0["capItems"][i + 1]["top"] - (t0["capItems"][i]["top"] + t0["capItems"][i]["h"]) for i in range(len(t0["capItems"]) - 1)]
            check("A2 세로 캡션 항목 — 터치 영역 여유(높이 24px 이상) · 줄 사이 여유 6px 안팎 · '·' 구분 숨김",
                  all(x["h"] >= 24 for x in t0["capItems"]) and all(0 <= g <= 8 for g in gaps) and all(d == "none" for d in t0["sep"]),
                  [[x["h"] for x in t0["capItems"]], gaps, t0["sep"]])
            check("A3 '기상 인증하기' 아래 '최소만 했어요 · 아쉽게 못 했어요' 링크 완전히 삭제",
                  t0["links"] == 0 and "최소만" not in t0["cardTxt"] and "아쉽게" not in t0["cardTxt"] and t0["actionBtns"] == ["기상 인증하기"],
                  [t0["links"], t0["actionBtns"], t0["cardTxt"][-80:]])
            check("A4 66칸 진행 — 6칸(2열×3행) · 30칸(10열×3행) · 30칸(10열×3행) = 66칸 · 라벨 6일/30일/30일",
                  t0["cells"] == 66 and [g["cells"] for g in t0["groups"]] == [6, 30, 30] and [g["cols"] for g in t0["groups"]] == [2, 10, 10]
                  and [l["t"] for l in t0["labels"]] == ["6일", "30일", "30일"] and t0["total"] == "66",
                  [[g["cells"] for g in t0["groups"]], [g["cols"] for g in t0["groups"]], t0["labels"], t0["total"]])
            check("A5 0 / 66일 — 채운 칸 0 · 첫 칸(오늘 채울 차례)만 연한 세이지 테두리 · 나머지 크림그레이(#E7EAE4)",
                  t0["count"] == "0 / 66일" and t0["day"] == "0" and t0["done"] == 0 and t0["next"] == 0
                  and t0["cellBg"] == "rgb(231, 234, 228)" and t0["nextShadow"] and t0["nextShadow"] != "none" and "inset" in t0["nextShadow"],
                  [t0["count"], t0["day"], t0["done"], t0["next"], t0["cellBg"], t0["nextShadow"]])
            check("A6 칸이 또렷 — 칸 너비 9.5px 이상 정사각 · 3구간 모두 카드 폭 안 · 360×780 한 화면 · 가로 넘침 0",
                  all(g["cw"] >= 9.5 and abs(g["cw"] - g["ch"]) <= 0.6 for g in t0["groups"]) and t0["course"]["right"] <= 340
                  and t0["docH"] <= 780 and t0["cardBottom"] <= t0["tabsTop"] and t0["sw"] <= 360,
                  [[g["cw"] for g in t0["groups"]], [g["ch"] for g in t0["groups"]], t0["course"], t0["docH"], t0["cardBottom"], t0["tabsTop"], t0["sw"]])
            shot(page, "01-today-0of66-360.png")

            page.locator(".today-env-cap .tec-item").nth(0).click()
            page.wait_for_timeout(260)
            t1 = page.evaluate(TODAY_JS)
            check("A7 세로 캡션 항목 탭 → ✓ 체크(세이지 그린·취소선·aria-pressed=true) · 세로 정렬 유지",
                  t1["capItems"][0]["on"] and t1["capItems"][0]["pressed"] == "true" and "✓" in t1["capItems"][0]["before"]
                  and "line-through" in t1["capItems"][0]["deco"] and t1["cap"]["dir"] == "column",
                  [t1["capItems"][0], t1["cap"]["dir"]])
            shot(page, "02-today-env-checked-360.png")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            t1b = page.evaluate(TODAY_JS)
            check("A8 새로고침 후에도 세로 캡션 체크 유지", t1b["capItems"][0]["on"] and "✓" in t1b["capItems"][0]["before"] and t1b["capItems"][1]["on"] is False,
                  [(x["t"], x["on"]) for x in t1b["capItems"]])

            # ================= B. 7 / 66일 · 동적 칸 수(6+20+40) =================
            page.evaluate(r"""() => {
              const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0];
              const d0 = new Date(); d0.setHours(12, 0, 0, 0);
              for (let i = 1; i <= 7; i++) {
                const d = new Date(d0); d.setDate(d.getDate() - i);
                const k = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
                h.logs[k] = { status: 'done', met: true, minutes: 1, level: 1, at: d.toISOString() };
              }
              localStorage.setItem('tinyme.v1', JSON.stringify(st));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            t7 = page.evaluate(TODAY_JS)
            check("B1 7일 완료 → '7 / 66일' · 1구간 6칸 전부 채움 + 2구간 첫 1칸 채움(총 7칸) · 다음 차례는 2구간 2번째 칸",
                  t7["count"] == "7 / 66일" and t7["day"] == "7" and t7["done"] == 7 and [g["done"] for g in t7["groups"]] == [6, 1, 0]
                  and t7["groups"][1]["next"] == 1 and t7["groups"][0]["next"] == 0 and t7["next"] == 7,
                  [t7["count"], t7["done"], [g["done"] for g in t7["groups"]], [g["next"] for g in t7["groups"]], t7["next"]])
            check("B2 완료 칸 = 진한 세이지 그린(#4B7759) · 미완료 칸 = 연한 크림그레이(#E7EAE4)",
                  t7["doneBg"] == "rgb(75, 119, 89)" and t7["cellBg"] == "rgb(231, 234, 228)", [t7["doneBg"], t7["cellBg"]])
            check("B3 7일 상태도 360×780 한 화면 유지 · 가로 넘침 없음 · 구간 라벨 now=1구간→2구간",
                  t7["docH"] <= 780 and t7["cardBottom"] <= t7["tabsTop"] and t7["sw"] <= 360 and [l["now"] for l in t7["labels"]] == [False, True, False],
                  [t7["docH"], t7["cardBottom"], t7["tabsTop"], t7["sw"], t7["labels"]])
            shot(page, "03-today-7of66-360.png")

            page.evaluate(r"""() => {
              const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0];
              h.goal = '아침 6시'; h.wakeStart = '아침 6시 30분';
              if (h.levels && h.levels[0]) h.levels[0].action = '6시 30분 기상';
              localStorage.setItem('tinyme.v1', JSON.stringify(st));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            td = page.evaluate(TODAY_JS)
            check("B4 동적 일수(4단계: 6+20+40) — 칸 수도 정확히 6칸 · 20칸 · 40칸(총 66칸) · 라벨 6일/20일/40일",
                  [g["cells"] for g in td["groups"]] == [6, 20, 40] and td["cells"] == 66 and [l["t"] for l in td["labels"]] == ["6일", "20일", "40일"]
                  and [g["cols"] for g in td["groups"]] == [2, 7, 14],
                  [[g["cells"] for g in td["groups"]], [g["cols"] for g in td["groups"]], td["labels"], td["cells"]])
            check("B5 동적 66칸도 카드 폭 안에 들어옴(가로 넘침 0 · 칸 9px 이상)", td["sw"] <= 360 and td["course"]["right"] <= 340
                  and all(g["cw"] >= 9 for g in td["groups"]), [td["sw"], td["course"], [g["cw"] for g in td["groups"]]])
            shot(page, "04-today-dynamic-6-20-40.png")
            ctx.close()

            # ================= C. 시트 초심플 + ±10분(총 20분) 경계 =================
            ctx, page, api = new_ctx(browser, dt(6, 39, 30), tag="C:")
            onboard(page, "커피한잔")
            open_sheet(page)
            s = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("C1 시트 초심플 — 캡션 '기상 인증 · 6:40~7:00' · 제목 '보상 사진 찍기' · 보상 이름 한 줄(이모지 없음)",
                  s["kicker"] == "기상 인증 · 6:40~7:00" and s["h3"] == "보상 사진 찍기" and s["reward"] == "커피한잔" and s["rewardEmoji"] is False,
                  [s["kicker"], s["h3"], s["reward"], s["rewardEmoji"]])
            check("C2 06:39(창 밖) — 잠금 버튼 '6:40~7:00에 열려요'(disabled) · 아래 '연습으로 찍어 보기'",
                  s["locked"] == "6:40~7:00에 열려요" and s["lockedDisabled"] and s["link"] == "연습으로 찍어 보기",
                  [s["locked"], s["lockedDisabled"], s["link"]])
            check("C3 중복·군더더기 문구 삭제 — '인증 시간:' 줄 없음 · 긴 안내 줄 없음 · '지금 바로 인증 가능' 없음",
                  (not s["hasInjeongTime"]) and (not s["hasLongHint"]) and (not s["hasNowOk"]) and s["winOff"] is None and s["winOn"] is False,
                  [s["hasInjeongTime"], s["hasLongHint"], s["hasNowOk"], s["winOff"], s["txt"]])
            check("C4 시트 버튼·링크는 잠금 버튼과 연습 링크뿐 · 슬림(높이 300px 이하) · 가로 넘침 0",
                  s["btns"] == ["6:40~7:00에 열려요"] and s["links"] == ["연습으로 찍어 보기"] and s["sheetH"] <= 300 and s["sw"] <= 360,
                  [s["btns"], s["links"], s["sheetH"], s["sw"]])
            shot(page, "05-sheet-locked-0639-360.png")

            page.locator(".wake-practice-link").click()
            page.wait_for_timeout(320)
            sp = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("C5 연습 모드 — 한 줄 '연습 · 모임에는 올라가지 않아요' + 촬영 버튼(보상 사진 찍기) + 앨범·파일에서 선택",
                  sp["practiceLine"] == "연습 · 모임에는 올라가지 않아요" and sp["shot"] and "보상 사진 찍기" in sp["shot"] and sp["album"] == "앨범·파일에서 선택" and sp["albumInsideLabel"],
                  [sp["practiceLine"], sp["shot"], sp["album"], sp["albumInsideLabel"]])
            shot(page, "06-sheet-practice-360.png")
            page.set_input_files("#wakeCaptureAlbum", str(img_land))
            page.wait_for_selector(".wake-prev img", timeout=6000)
            page.wait_for_timeout(320)
            sp2 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("C6 연습 미리보기 — 720×540 타임스탬프 사진 · '연습' 배지 · 캡션 '2026.12.27 06:39 · 연습'",
                  sp2["prev"] and sp2["prev"]["src"].startswith("data:image/jpeg") and sp2["prev"]["nw"] == 720 and sp2["prev"]["nh"] == 540
                  and sp2["badge"] == "연습" and sp2["prevCap"] == "2026.12.27 06:39 · 연습",
                  [sp2["prev"], sp2["badge"], sp2["prevCap"]])
            shot(page, "07-sheet-practice-preview-360.png")
            ctx.close()

            ctx, page, api = new_ctx(browser, dt(6, 40, 0), tag="C2:")
            onboard(page, "커피한잔")
            open_sheet(page)
            s2 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("C7 06:40:00(창 시작, ±10분 포함) — 잠금 풀림 · 촬영 버튼 '보상 사진 찍기' · 보조 '앨범·파일에서 선택' · 캡션 '기상 인증 · 6:40~7:00'",
                  s2["kicker"] == "기상 인증 · 6:40~7:00" and s2["locked"] is None and s2["link"] is None and s2["shot"] and "보상 사진 찍기" in s2["shot"]
                  and s2["shotTag"] == "BUTTON" and s2["album"] == "앨범·파일에서 선택" and s2["winOn"] is False,
                  [s2["kicker"], s2["locked"], s2["shot"], s2["shotTag"], s2["album"]])
            shot(page, "08-sheet-inwindow-0640-360.png")
            ctx.close()

            ctx, page, api = new_ctx(browser, dt(7, 0, 0), tag="C3:")
            onboard(page, "커피한잔")
            open_sheet(page)
            s3 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("C8 07:00:00(창 끝, ±10분 포함) — 여전히 찍을 수 있음(잠금 없음)",
                  s3["locked"] is None and s3["shot"] and "보상 사진 찍기" in s3["shot"] and s3["kicker"] == "기상 인증 · 6:40~7:00",
                  [s3["kicker"], s3["locked"], s3["shot"]])
            ctx.close()

            ctx, page, api = new_ctx(browser, dt(7, 1, 0), tag="C4:")
            onboard(page, "커피한잔")
            open_sheet(page)
            s4 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("C9 07:01:00(창 끝 1분 뒤) — 다시 잠금 · '6:40~7:00에 열려요'",
                  s4["locked"] == "6:40~7:00에 열려요" and s4["shot"] is None and s4["link"] == "연습으로 찍어 보기",
                  [s4["locked"], s4["shot"], s4["link"]])
            ctx.close()

            ctx, page, api = new_ctx(browser, dt(6, 31, 0), tag="C5:")
            onboard(page, "커피한잔")
            page.evaluate("() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); st.habits[0].currentLevel = 2; localStorage.setItem('tinyme.v1', JSON.stringify(st)); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            open_sheet(page)
            s5 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("C10 2단계(목표 6:40) 06:31 — 캡션 '기상 인증 · 6:30~6:50' · 찍을 수 있음(창이 ±10분으로 넓어짐)",
                  s5["kicker"] == "기상 인증 · 6:30~6:50" and s5["locked"] is None and s5["shot"] and "보상 사진 찍기" in s5["shot"],
                  [s5["kicker"], s5["locked"], s5["shot"]])
            ctx.close()

            ctx, page, api = new_ctx(browser, dt(6, 29, 0), tag="C6:")
            onboard(page, "커피한잔")
            page.evaluate("() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); st.habits[0].currentLevel = 2; localStorage.setItem('tinyme.v1', JSON.stringify(st)); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            open_sheet(page)
            s6 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("C11 2단계(목표 6:40) 06:29 — 잠금 '6:30~6:50에 열려요' · 캡션 '기상 인증 · 6:30~6:50'",
                  s6["locked"] == "6:30~6:50에 열려요" and s6["kicker"] == "기상 인증 · 6:30~6:50",
                  [s6["locked"], s6["kicker"]])
            ctx.close()

            # ================= D. 모임 → 롱테이블 + v62 확대 시트(리액션 3종 삭제 · 한마디 전용) · 💬 N 배지 · 닉네임 버튼 =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="D:")
            onboard(page, "커피한잔")
            goto_group(page)
            tm = page.evaluate(TEAM_JS)
            check("D1 모임 탭 — 시간대 선택 칩 없음 · '6:50 테이블' + '서로 다른 공간, 같은 아침.' + '2명 함께' · '기상 인증하기' 버튼 없음",
                  tm["chips"] == 0 and tm["title"] == "6:50 테이블" and tm["sub"] == "서로 다른 공간, 같은 아침." and tm["count"] == "2명 함께"
                  and tm["countAria"] == "2명 함께" and tm["countBold"] == "2"
                  and tm["cta"] == 0 and (not tm["hasInjeongBtn"]),
                  [tm["chips"], tm["title"], tm["sub"], tm["count"], tm["cta"], tm["hasInjeongBtn"]])
            check("D2 우드 테이블 — 원목 나뭇결 3겹 + 이음매 없는 원목 톤(620px 주기 세로 반복) + 햇살 사선(상단 360px·아래로 사라짐) + 비네팅 · 2열 repeat(2,1fr)",
                  "repeating-linear-gradient" in tm["tableBg"] and tm["tableBg"].count("gradient") >= 4 and "rgb(206, 156, 107)" in tm["tableBg"]
                  and tm["tableBgSize"].endswith("100% 620px") and "repeat-y" in tm["tableBgRepeat"]
                  and tm["beforeH"] == "360px" and "linear-gradient" in (tm["beforeMask"] or "") and "inset" in (tm["afterShadow"] or ""),
                  [tm["tableBg"][:200], tm["tableBgSize"], tm["tableBgRepeat"], tm["beforeH"], tm["beforeMask"], tm["gridCols"], tm["tableRect"]])
            gcols = tm["gridCols"].split()
            check("D2b 2열 그리드 — repeat(2, 1fr) → 같은 너비 두 열 · 테이블 폭 330px 이상 · 펼침 버튼 없음",
                  tm["gridCols"] and len(gcols) == 2 and abs(float(gcols[0].replace("px", "")) - float(gcols[1].replace("px", ""))) <= 0.5
                  and tm["tableRect"]["w"] >= 330 and tm["gridAria"] and "롱테이블" in tm["gridAria"]
                  and tm["moreBtn"] == 0 and (not tm["hasOldMoreTxt"]) and tm["more"] is None,
                  [tm["gridCols"], tm["tableRect"], tm["gridAria"], tm["moreBtn"], tm["more"]])
            check("D2c 모임 헤더 — 닉네임 변경 버튼 없음(사용자 확정 '2번') · '6:50 테이블' / '서로 다른 공간, 같은 아침.' / 'N명 함께'만 깔끔하게 · 헤더 한 줄 · 가로 넘침 0",
                  tm["nickBtn"] is None and tm["nickBtns"] == 0 and tm["title"] == "6:50 테이블" and tm["sub"] == "서로 다른 공간, 같은 아침."
                  and tm["count"] == "2명 함께" and tm["headRect"]["h"] <= 60 and tm["sw"] <= 360,
                  [tm["nickBtn"], tm["nickBtns"], tm["headRect"], tm["sw"]])

            rs = tm["seats"]
            rows = sorted(set(s["rect"]["top"] for s in rs))
            cols = sorted(set(s["rect"]["left"] for s in rs))
            check("D3 기본 6자리 — 2열 × 3행(같은 행 좌우 나란히 · 3개 행) · 2명 착석(폴라로이드) + 4자리 빈 커피잔",
                  len(rs) == 6 and tm["seated"] == 2 and tm["empties"] == 4 and len(rows) == 3 and len(cols) == 2
                  and rs[0]["rect"]["top"] == rs[1]["rect"]["top"] and rs[2]["rect"]["top"] == rs[3]["rect"]["top"]
                  and rs[4]["rect"]["top"] == rs[5]["rect"]["top"] and rs[0]["rect"]["left"] < rs[1]["rect"]["left"],
                  [[s["cls"], s["rect"]["left"], s["rect"]["top"]] for s in rs])
            check("D4 빈 자리 — 코스터·커피잔 탑뷰 SVG(크레마 그라데이션 2개·손잡이·잔·김) · 탭하면 안내할 버튼",
                  all(s["isEmpty"] and s["hasCup"] and (not s["hasPhoto"]) and (not s["hasIllus"]) and s["action"] == "emptySeat"
                      and s["aria"] == "빈 자리" and s["cupParts"]["circles"] >= 7 and s["cupParts"]["grads"] == 2 and s["cupParts"]["handle"]
                      for s in rs[2:6]),
                  [[s["cls"], s["hasCup"], s["cupParts"]] for s in rs[2:6]])
            p0, p1 = rs[0], rs[1]
            check("D5 인증한 자리 — 살짝 기울어진 폴라로이드(-3°~+3°) · 크림 테이프 · 종이 그림자 · 사진 없는 기록은 아침 커피 일러스트",
                  all(s["isSeated"] and s["action"] == "openTeamCard" and s["deg"] is not None and -3.0 <= s["deg"] <= 3.0 and s["tape"]
                      and s["hasIllus"] and (not s["hasPhoto"]) and "rgba(40, 22, 8" in (s["polaroidShadow"] or "")
                      and "gradient" in (s["polaroidBgImg"] or "") for s in (p0, p1)),
                  [[(s["deg"], s["tape"], s["hasIllus"], s["polaroidBgImg"], s["polaroidShadow"]) for s in (p0, p1)]])
            check("D6 폴라로이드 흰 여백 캡션 '닉네임 · HH:MM' — '룩말 · 06:47' / '성실한 · 06:44' (남의 자리엔 '나' 라벨 없음)",
                  p0["nick"] == "룩말" and p0["time"] == "· 06:47" and p0["cap"] == "룩말 · 06:47"
                  and p1["nick"] == "성실한" and p1["time"] == "· 06:44" and p1["cap"] == "성실한 · 06:44"
                  and (not p0["dot"]) and p0["me"] is None,
                  [p0["cap"], p1["cap"], p0["dot"], p0["me"]])
            check("D7 한마디 배지 — 댓글 1개인 첫 자리는 '💬 1'(aria '한마디 1') · 댓글 0개인 두 번째 자리는 응원 3이어도 배지 없음 · '☕' 배지 없음",
                  p0["cheer"] == "💬 1" and p0["cheerAria"] == "한마디 1" and p1["cheer"] is None and p1["cheerCount"] == 0
                  and all("☕" not in (s["cheer"] or "") and "👏" not in (s["cheer"] or "") and "🌿" not in (s["cheer"] or "") for s in rs),
                  [p0["cheer"], p0["cheerAria"], p1["cheer"], [s["cheer"] for s in rs]])
            check("D8 360×780 한 화면 — 세로 스크롤 0(문서 높이 ≤ 780) · 가로 넘침 0 · 테이블과 6자리 모두 탭바 위",
                  tm["docH"] <= 780 and tm["sw"] <= 360 and tm["tableRect"]["bottom"] <= tm["tabsTop"]
                  and all(s["rect"]["bottom"] <= tm["tabsTop"] for s in rs),
                  [tm["docH"], tm["sw"], tm["tableRect"]["bottom"], tm["tabsTop"]])
            shot(page, "09-table-live-360.png")

            # 빈 커피잔 탭 → 안내 토스트
            page.locator(".tbl-seat.is-empty").first.click()
            page.wait_for_timeout(280)
            te = page.evaluate(TEAM_JS)
            check("D9 빈 커피잔 자리 탭 → '아직 비어 있는 자리예요' 토스트 · 확대 시트는 열리지 않음",
                  te["toast"] == "아직 비어 있는 자리예요" and te["toastOn"] and page.locator(".sheet .cafe-modal").count() == 0,
                  [te["toast"], te["toastOn"]])
            shot(page, "10-empty-toast-360.png")
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")

            # 폴라로이드(501) 탭 → 확대 시트: 리액션 3종 없음 · 한마디만
            page.locator('.tbl-seat.is-seated[data-id="501"]').click()
            page.wait_for_timeout(500)
            md = page.evaluate(MODAL_JS)
            check("D10 폴라로이드 탭 → 확대 시트 — 큰 폴라로이드(표보다 큼) · 보상 '커피 한 잔' · 스탬프 · '룩말 · 06:47 · 연속 3일째'",
                  bool(md) and md["hasModal"] and md["id"] == "501" and md["hasIllus"] and md["reward"] == "커피 한 잔"
                  and md["stamp"] == "2026.12.27 06:47" and md["by"] == "룩말 · 06:47 · 연속 3일째"
                  and md["shot"]["w"] >= 200 and md["shot"]["w"] > p0["rect"]["w"],
                  [md and md["reward"], md and md["by"], md and md["shot"]])
            check("D11 확대 시트 — 리액션 3종(☕ 굿모닝 · 👏 대단해요 · 🌿 파이팅) 버튼·줄 완전히 삭제 · 어떤 리액션 버튼도 DOM에 없음",
                  bool(md) and md["reacts"] == [] and md["reactButtons"] == 0 and (not md["reactsRow"]) and md["anyReactBtn"] == 0
                  and all(x not in md["txt"] for x in ["굿모닝", "대단해요", "파이팅", "☕", "👏", "🌿"]),
                  [md and md["reacts"], md and md["reactButtons"], md and md["reactsRow"], md and md["anyReactBtn"], md and md["txt"]])
            check("D11b 확대 시트 구성 — 큰 폴라로이드 → '닉네임 · HH:MM · 연속 N일째' → 한마디 목록 → '한마디 건네기' 입력·'전송' 순서 · 입력칸 38px 이상 · 한 화면",
                  bool(md) and md["input"] and md["input"]["ph"] == "한마디 건네기" and md["input"]["h"] >= 38 and md["send"] == "전송"
                  and len(md["says"]) == 1 and "성실한" in md["says"][0] and "좋은 아침이에요!" in md["says"][0]
                  and md["pola"]["bottom"] < md["byRect"]["top"] < md["saysRect"]["top"] < md["sayRect"]["top"]
                  and md["sheetRect"]["right"] <= 360 and md["sheetH"] <= 780 and md["sw"] <= 360,
                  [md and md["input"], md and md["says"], md and md["byRect"], md and md["saysRect"], md and md["sayRect"], md and md["sheetH"]])
            shot(page, "11-modal-501-only-say-360.png")

            # 한마디 전송(버튼) → POST · 목록 늘어남 · 입력칸 비움
            page.fill("#teamSay-501", "좋은 아침!")
            page.locator(".sheet .cm-say .cafe-say-btn").click()
            page.wait_for_timeout(460)
            m5 = page.evaluate(MODAL_JS)
            cpost1 = api.comments_posts[-1] if api.comments_posts else None
            n1 = (cpost1 or {}).get("nickname") or ""
            n1short = (n1.split()[0] if n1.split() else n1)[:4]
            check("D12 한마디 '좋은 아침!' 전송 → habit_group_comments POST {post_id:501, nickname, message} · 시트 댓글 목록 2개(내 닉네임 표시) · 입력칸 비움 · 시트 유지",
                  cpost1 is not None and cpost1.get("post_id") == 501 and cpost1.get("message") == "좋은 아침!" and bool(n1)
                  and len(m5["says"]) == 2 and any(n1short in x and "좋은 아침!" in x for x in m5["says"]) and m5["input"]["val"] == "" and m5["hasModal"],
                  [cpost1, m5["says"], m5["input"]])
            shot(page, "12-modal-501-comment-360.png")
            # Enter 전송
            page.fill("#teamSay-501", "굿모닝이에요")
            page.locator("#teamSay-501").press("Enter")
            page.wait_for_timeout(460)
            m6 = page.evaluate(MODAL_JS)
            cpost2 = api.comments_posts[-1] if api.comments_posts else None
            check("D13 한마디 Enter 전송 — '굿모닝이에요' POST(같은 내 닉네임) · 시트 댓글 목록 3개",
                  cpost2 is not None and cpost2.get("message") == "굿모닝이에요" and cpost2.get("nickname") == n1
                  and any("굿모닝이에요" in x for x in m6["says"]) and len(m6["says"]) == 3,
                  [cpost2, m6["says"]])
            # 빈 입력 거부
            n_posts = len(api.comments_posts)
            page.locator(".sheet .cm-say .cafe-say-btn").click()
            page.wait_for_timeout(320)
            toast_txt = page.evaluate("() => document.getElementById('toast').textContent.trim()")
            check("D14 빈 한마디 전송 → 거부(토스트 '한마디를 적어 주세요.') · POST 없음",
                  len(api.comments_posts) == n_posts and toast_txt == "한마디를 적어 주세요.", [len(api.comments_posts), toast_txt])
            check("D15 리액션 cheers PATCH 0건 — 리액션 요청이 서버로 나가지 않음", len(api.patches) == 0, api.patches)
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(440)
            tm2 = page.evaluate(TEAM_JS)
            s501 = [s for s in tm2["seats"] if s["id"] == "501"][0]
            check("D16 시트를 닫으면 첫 자리 배지가 '💬 3'으로 바로 늘어남(댓글 1→3) · 두 번째 자리는 여전히 배지 없음 · 모임 헤더에 닉네임 버튼 여전히 없음",
                  s501["cheer"] == "💬 3" and s501["cheerAria"] == "한마디 3" and [s for s in tm2["seats"] if s["id"] == "502"][0]["cheer"] is None
                  and tm2["nickBtns"] == 0,
                  [s501["cheer"], [s["cheer"] for s in tm2["seats"]], tm2["nickBtns"]])

            # 댓글 0개인 두 번째 폴라로이드(502, 응원 3) → 확대 시트에 한마디만 깔끔히
            page.locator('.tbl-seat.is-seated[data-id="502"]').click()
            page.wait_for_timeout(460)
            m7 = page.evaluate(MODAL_JS)
            check("D17 댓글 0개 확대 시트 — 한마디 목록 상자 없음 · 보상 '따뜻한 유자차' · '성실한 산들바람 21 · 06:44 · 연속 1일째' · 리액션 없음 · 입력·전송만",
                  bool(m7) and m7["hasModal"] and m7["id"] == "502" and m7["reward"] == "따뜻한 유자차"
                  and m7["by"] == "성실한 산들바람 21 · 06:44 · 연속 1일째" and m7["says"] == [] and (not m7["hasSaysBox"])
                  and m7["reactButtons"] == 0 and (not m7["reactsRow"]) and m7["input"]["ph"] == "한마디 건네기" and m7["send"] == "전송"
                  and m7["byRect"]["bottom"] < m7["sayRect"]["top"] and m7["sheetH"] <= 780 and m7["sw"] <= 360,
                  [m7 and m7["reward"], m7 and m7["by"], m7 and m7["says"], m7 and m7["hasSaysBox"], m7 and m7["byRect"], m7 and m7["sayRect"], m7 and m7["sheetH"]])
            shot(page, "13-modal-502-zero-comments-360.png")
            page.fill("#teamSay-502", "반가워요")
            page.locator(".sheet .cm-say .cafe-say-btn").click()
            page.wait_for_timeout(460)
            m8 = page.evaluate(MODAL_JS)
            cpost3 = api.comments_posts[-1] if api.comments_posts else None
            check("D18 두 번째 자리에도 한마디 '반가워요' 전송 → POST post_id 502 · 시트에 목록 생김 · 입력칸 비움",
                  cpost3 is not None and cpost3.get("post_id") == 502 and m8["hasSaysBox"] and len(m8["says"]) == 1
                  and any("반가워요" in x for x in m8["says"]) and m8["input"]["val"] == "",
                  [cpost3, m8["says"], m8["input"]])
            shot(page, "14-modal-502-one-comment-360.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(440)
            tm3 = page.evaluate(TEAM_JS)
            check("D19 두 번째 자리 배지 '💬 1' 등장 · 첫 자리 '💬 3' 유지",
                  [s for s in tm3["seats"] if s["id"] == "502"][0]["cheer"] == "💬 1"
                  and [s for s in tm3["seats"] if s["id"] == "501"][0]["cheer"] == "💬 3",
                  [s["cheer"] for s in tm3["seats"]])

            # 새로고침 후 유지
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(300)
            goto_group(page)
            tm4 = page.evaluate(TEAM_JS)
            b501 = [s for s in tm4["seats"] if s["id"] == "501"][0]["cheer"]
            b502 = [s for s in tm4["seats"] if s["id"] == "502"][0]["cheer"]
            check("D20 새로고침 후에도 배지 유지 — 501 '💬 3' · 502 '💬 1' · 테이블 한 화면 · 가로 넘침 0",
                  b501 == "💬 3" and b502 == "💬 1" and tm4["docH"] <= 780 and tm4["sw"] <= 360,
                  [b501, b502, tm4["docH"], tm4["sw"]])
            page.locator('.tbl-seat.is-seated[data-id="501"]').click()
            page.wait_for_timeout(480)
            m9 = page.evaluate(MODAL_JS)
            check("D21 새로고침 후 확대 시트 — 한마디 3개 그대로 · 리액션 3종 없음 · 입력칸 비어 있음",
                  bool(m9) and m9["hasModal"] and len(m9["says"]) == 3 and any("좋은 아침!" in x for x in m9["says"])
                  and any("굿모닝이에요" in x for x in m9["says"]) and m9["reactButtons"] == 0 and (not m9["reactsRow"]) and m9["input"]["val"] == "",
                  [m9 and m9["says"], m9 and m9["reactButtons"], m9 and m9["input"]])
            shot(page, "15-modal-501-after-reload-360.png")
            ctx.close()

            # ================= E. 내 보상 사진 인증 → 내 자리 폴라로이드(실제 사진) =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="E:")
            onboard(page, "커피한잔")
            open_sheet(page)
            page.locator('[data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=4000)
            page.wait_for_timeout(500)
            se = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("E1 시간 안 — 라이브 카메라 화면(찰칵) · 안내 '촬영 시각이 사진 아래에 자동으로 찍혀요.'",
                  se["cam"] and se["camSnap"] and "찰칵" in se["camSnap"] and se["hint"] == "촬영 시각이 사진 아래에 자동으로 찍혀요."
                  and se["kicker"] == "기상 인증 · 6:40~7:00" and se["h3"] == "보상 사진 찍기",
                  [se["cam"], se["camSnap"], se["hint"], se["kicker"], se["h3"]])
            shot(page, "15-sheet-live-camera-360.png")
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=8000)
            page.wait_for_timeout(420)
            sp3 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("E2 찰칵 → 정식 미리보기 — 타임스탬프 사진(가짜 카메라 640×480, 최대 720px) · '연습' 배지 없음 · 캡션 '2026.12.27 06:48' · 버튼 '기상 인증 완료'",
                  sp3["prev"] and sp3["prev"]["nw"] in (640, 720) and sp3["prev"]["nh"] in (480, 540) and sp3["badge"] is None
                  and sp3["prevCap"] == "2026.12.27 06:48" and sp3["btns"] == ["기상 인증 완료"] and sp3["links"] == ["사진 다시 찍기"]
                  and sp3["reward"] == "커피한잔" and sp3["kicker"] == "기상 인증 · 6:40~7:00",
                  [sp3["prev"], sp3["badge"], sp3["prevCap"], sp3["btns"], sp3["links"], sp3["reward"]])
            shot(page, "16-sheet-preview-official-360.png")
            page.get_by_role("button", name="기상 인증 완료").click()
            page.wait_for_selector(".gift-card", timeout=6000)
            page.wait_for_timeout(900)
            gift_txt = page.evaluate("() => { const g = document.querySelector('.gift-card'); return g ? g.textContent.replace(/\\s+/g, ' ').trim() : ''; }")
            page.locator(".gift-ok").click()
            page.wait_for_timeout(700)
            te = page.evaluate(TODAY_JS)
            check("E3 기상 인증 완료 → 축하 상자에 보상 '커피한잔' · 오늘 완료 한 화면('오늘도 해냈어요!'만 · '오늘 기록 보기' 링크 삭제 · 360×780 안 잘림)",
                  "커피한잔" in gift_txt and "오늘도 해냈어요!" in (te["rp"] or "") and te["rpLinks"] == 0
                  and "오늘 기록 보기" not in (te["rp"] or "") and "›" not in (te["rp"] or "")
                  and te["links"] == 0 and te["docH"] <= 780 and te["cardBottom"] <= te["tabsTop"] and te["record"]["bottom"] <= te["tabsTop"] and te["sw"] <= 360,
                  [gift_txt[:60], te["rp"], te["rpLinks"], te["links"], te["docH"], te["cardBottom"], te["tabsTop"], te["record"]])
            shot(page, "17-today-done-360.png")
            cpost_e = api.cheer_posts[-1] if api.cheer_posts else None
            check("E4 서버 기록 POST — group_key 'wake-650' · message '기상 인증 · 06:48 · 커피한잔' · cheers 0",
                  cpost_e is not None and cpost_e.get("group_key") == "wake-650" and cpost_e.get("message") == "기상 인증 · 06:48 · 커피한잔" and cpost_e.get("cheers") == 0,
                  cpost_e)
            goto_group(page)
            page.wait_for_timeout(500)
            tme = page.evaluate(TEAM_JS)
            me_seat = [s for s in tme["seats"] if s["isMine"]]
            check("E5 내가 인증하면 내 자리(첫 칸)에 실제 사진 폴라로이드 — '3명 함께' · 세이지 점 + '나' 라벨 · '… · 06:48' · 사진 720px JPEG · 댓글 0개라 배지 없음",
                  tme["count"] == "3명 함께" and len(tme["seats"]) == 6 and tme["seated"] == 3 and tme["empties"] == 3
                  and len(me_seat) == 1 and me_seat[0]["hasPhoto"] and me_seat[0]["photoSrc"] == "data:image/jpeg;base64,"
                  and me_seat[0]["photoNw"] in (640, 720) and me_seat[0]["dot"] and me_seat[0]["me"] == "나"
                  and me_seat[0]["time"] == "· 06:48" and tme["seats"][0]["isMine"] and me_seat[0]["cheer"] is None
                  and tme["docH"] <= 780 and tme["sw"] <= 360,
                  [[s["cls"], s["hasPhoto"], s["photoNw"], s["cap"], s["dot"], s["me"], s["cheer"]] for s in tme["seats"]])
            shot(page, "18-table-my-photo-360.png")

            # 닉네임 변경: 오늘 → 설정 → '닉네임 변경' 행 → 시트 → '룩말맘' 저장 → 설정·내 폴라로이드에 바로 반영
            check("E5a 모임 헤더에는 닉네임 버튼 없음(헤더 깔끔) · '3명 함께'·'6:50 테이블'만",
                  tme["nickBtns"] == 0 and tme["nickBtn"] is None and tme["count"] == "3명 함께" and tme["title"] == "6:50 테이블",
                  [tme["nickBtns"], tme["nickBtn"], tme["count"]])
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(420)
            page.locator('#topbar [data-action="openSettings"]').click()
            page.wait_for_selector('.page-overlay[aria-label="설정"]', timeout=4000)
            page.wait_for_timeout(360)
            SET_JS = r"""() => {
              const o = document.querySelector('.page-overlay[aria-label="설정"]'); if (!o) return null;
              const b = o.querySelector('[data-action="openNickEdit"]');
              const rec = el => { if (!el) return null; const r = el.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width), h: Math.round(r.height) }; };
              return {
                h1: o.querySelector('.ov-head h1') && o.querySelector('.ov-head h1').textContent.trim(),
                titles: Array.from(o.querySelectorAll('.set-title')).map(x => x.textContent.trim()),
                nickBtn: b ? { txt: b.textContent.replace(/\s+/g, ' ').trim(), val: b.querySelector('.set-nick-val') && b.querySelector('.set-nick-val').textContent.trim(), aria: b.getAttribute('aria-label'), rect: rec(b), h: rec(b).h, ic: b.querySelector('.set-arrow') && b.querySelector('.set-arrow').textContent.trim() } : null,
                nickCount: o.querySelectorAll('[data-action="openNickEdit"]').length,
                sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight
              };
            }"""
            st0 = page.evaluate(SET_JS)
            check("E5b 오늘 → 설정 화면 — '모임' 섹션 안 '닉네임 변경' 행(현재 닉네임 + ✎ · aria '닉네임 변경 (현재 …)') · 행 높이 48px 이상(탭 영역) · 가로 넘침 0",
                  bool(st0) and st0["h1"] == "설정" and "모임" in st0["titles"] and st0["nickCount"] == 1 and bool(st0["nickBtn"])
                  and "닉네임 변경" in st0["nickBtn"]["txt"] and "✎" in st0["nickBtn"]["txt"] and bool(st0["nickBtn"]["val"])
                  and st0["nickBtn"]["val"] in (st0["nickBtn"]["aria"] or "") and st0["nickBtn"]["h"] >= 48 and st0["sw"] <= 360,
                  st0)
            shot(page, "18b-settings-nick-row-360.png")
            nick_before = st0["nickBtn"]["val"]
            page.locator('.page-overlay[aria-label="설정"] [data-action="openNickEdit"]').click()
            page.wait_for_selector('#nickInput', timeout=3000)
            page.wait_for_timeout(360)
            nk0 = page.evaluate("() => { const i = document.getElementById('nickInput'); const sh = document.querySelector('.sheet'); const sv = document.querySelector('.sheet [data-action=saveNick]'); return { val: i ? i.value : '', sheetTxt: sh ? sh.textContent.replace(/\\s+/g, ' ').trim() : '', save: sv ? sv.textContent : '' }; }")
            check("E5c 설정의 '닉네임 변경' 행 탭 → 닉네임 시트 — '모임 닉네임' · 지금 닉네임이 입력칸에 채워짐 · '닉네임 저장' 버튼",
                  nk0["val"] == nick_before and "닉네임 저장" in (nk0["save"] or "") and "모임 닉네임" in nk0["sheetTxt"],
                  nk0)
            shot(page, "18c-nick-sheet-360.png")
            page.fill("#nickInput", "룩말맘")
            page.locator('.sheet [data-action="saveNick"]').click()
            page.wait_for_timeout(560)
            n_toast = page.evaluate("() => document.getElementById('toast').textContent.trim()")
            st1 = page.evaluate(SET_JS)
            check("E5d 닉네임 '룩말맘' 저장 → 시트 닫힘 · 설정 화면은 그대로 · '닉네임 변경' 행이 '룩말맘 ✎'로 바로 반영 · 토스트",
                  bool(st1) and bool(st1["nickBtn"]) and st1["nickBtn"]["val"] == "룩말맘" and "✎" in st1["nickBtn"]["txt"]
                  and "룩말맘" in (st1["nickBtn"]["aria"] or "") and n_toast == '닉네임을 "룩말맘"로 바꿨어요.'
                  and page.locator('.sheet .nick-input').count() == 0,
                  [st1 and st1["nickBtn"], n_toast])
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
            page.locator('.page-overlay[aria-label="설정"] .ov-close').click()
            page.wait_for_timeout(420)
            goto_group(page)
            tme2 = page.evaluate(TEAM_JS)
            me_seat2 = [s for s in tme2["seats"] if s["isMine"]][0]
            other_caps = [s["cap"] for s in tme2["seats"] if s["isSeated"] and not s["isMine"]]
            check("E5e 모임으로 돌아오면 — 헤더는 '6:50 테이블' / '서로 다른 공간, 같은 아침.' / '3명 함께'만(닉네임 버튼 없음) · 내 폴라로이드 캡션 '룩말맘 · 06:48' · '나' 라벨·배지 없음 유지 · 다른 사람 캡션 그대로('룩말 · 06:47' / '성실한 · 06:44')",
                  tme2["nickBtns"] == 0 and tme2["title"] == "6:50 테이블" and tme2["sub"] == "서로 다른 공간, 같은 아침."
                  and tme2["count"] == "3명 함께" and me_seat2["nick"] == "룩말맘"
                  and me_seat2["cap"].startswith("룩말맘 · 06:48") and me_seat2["me"] == "나" and me_seat2["dot"] and me_seat2["cheer"] is None
                  and "룩말 · 06:47" in other_caps and "성실한 · 06:44" in other_caps,
                  [tme2["nickBtns"], tme2["title"], me_seat2["cap"], me_seat2["nick"], other_caps])
            shot(page, "18d-table-nick-updated-360.png")

            page.locator(".tbl-seat.is-seated.is-mine").click()
            page.wait_for_timeout(500)
            me_mod = page.evaluate(MODAL_JS)
            check("E6 내 사진 확대 시트 — 큰 폴라로이드에 실제 사진 · 보상 '커피한잔' · '룩말맘 · 06:48 · 연속 1일째' + '나' 라벨 · 리액션 3종 없음 · 한마디 0개 상자 없음 · 시트 높이 ≤ 780",
                  bool(me_mod) and me_mod["hasModal"] and me_mod["hasPhoto"] and me_mod["photoSrc"] == "data:image/jpeg;base64,"
                  and me_mod["photoNw"] in (640, 720) and me_mod["reward"] == "커피한잔" and "06:48" in me_mod["by"]
                  and me_mod["by"].startswith("룩말맘") and "연속 1일째" in me_mod["by"] and me_mod["mine"] and me_mod["by"].endswith("나")
                  and me_mod["reactButtons"] == 0 and (not me_mod["reactsRow"]) and (not me_mod["hasSaysBox"])
                  and me_mod["sheetH"] <= 780 and me_mod["sheetRect"]["right"] <= 360,
                  [me_mod and me_mod["reward"], me_mod and me_mod["by"], me_mod and me_mod["photoNw"], me_mod and me_mod["sheetH"], me_mod and me_mod["reactButtons"]])
            shot(page, "19-modal-my-photo-360.png")
            me_id = me_mod["id"]
            page.fill("#teamSay-" + me_id, "첫 한마디")
            page.locator(".sheet .cm-say .cafe-say-btn").click()
            page.wait_for_timeout(460)
            me_mod2 = page.evaluate(MODAL_JS)
            cpost_me = api.comments_posts[-1] if api.comments_posts else None
            check("E6b 내 확대 시트에서 한마디 '첫 한마디' 전송 → POST nickname '룩말맘' · 시트 목록에 '룩말맘' 표시",
                  cpost_me is not None and cpost_me.get("nickname") == "룩말맘" and cpost_me.get("message") == "첫 한마디"
                  and me_mod2["hasSaysBox"] and len(me_mod2["says"]) == 1 and "룩말맘" in me_mod2["says"][0] and "첫 한마디" in me_mod2["says"][0],
                  [cpost_me, me_mod2["says"]])
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(440)
            tme3 = page.evaluate(TEAM_JS)
            me_seat3 = [s for s in tme3["seats"] if s["isMine"]][0]
            check("E6c 시트 닫으면 내 자리 배지 '💬 1' 등장(댓글 1개) · 내 폴라로이드 '룩말맘' 유지 · 모임 헤더 닉네임 버튼 없음",
                  me_seat3["cheer"] == "💬 1" and tme3["nickBtns"] == 0 and me_seat3["cap"].startswith("룩말맘 · 06:48"),
                  [me_seat3["cheer"], tme3["nickBtns"], me_seat3["cap"]])
            ctx.close()

            # ================= F. 빈 테이블(아무도 없음) + 390×844 =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="F:")
            onboard(page, "커피한잔")
            goto_group(page)
            tf = page.evaluate(TEAM_JS)
            check("F1 빈 테이블 — '빈 테이블' · 6자리 모두 커피잔 · '아직 아무도' 빈 카드 없음 · 인증 버튼·칩 없음",
                  tf["title"] == "6:50 테이블" and tf["count"] == "빈 테이블" and tf["countAria"] == "빈 테이블" and tf["countBold"] is None
                  and tf["seated"] == 0 and tf["empties"] == 6
                  and all(s["isEmpty"] and s["hasCup"] for s in tf["seats"]) and tf["cta"] == 0 and tf["chips"] == 0
                  and "아직 아무도" not in page.evaluate("() => document.getElementById('view-group').textContent")
                  and tf["docH"] <= 780 and tf["sw"] <= 360,
                  [tf["count"], tf["seated"], tf["empties"], tf["docH"]])
            shot(page, "20-table-empty-360.png")
            ctx.close()

            ctx, page, api = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows()), tag="F2:")
            onboard(page, "커피한잔")
            goto_group(page)
            t390 = page.evaluate(TEAM_JS)
            check("F2 390×844 — '2명 함께' · 6자리(2명+컵 4개) · 한 화면(문서 높이 ≤ 844) · 가로 넘침 0 · 테이블 오른쪽 ≤ 380",
                  t390["count"] == "2명 함께" and len(t390["seats"]) == 6 and t390["sw"] <= 390 and t390["docH"] <= 844
                  and t390["tableRect"]["right"] <= 380 and t390["tableRect"]["bottom"] <= t390["tabsTop"],
                  [t390["count"], t390["sw"], t390["docH"], t390["tableRect"], t390["tabsTop"]])
            shot(page, "21-table-390.png")
            ctx.close()

            # ================= G. 롱테이블 — 인증자 전부 2열 + 맨 끝 빈 커피잔(행 맞춤) · 펼침 버튼 없음 =================
            def long_ctx(n, tag):
                c, pg, a = new_ctx(browser, dt(6, 48, 20), api=MockAPI(many_rows(n)), tag=tag)
                onboard(pg, "커피한잔")
                goto_group(pg)
                return c, pg, a

            # G1 1명(실데이터 모양) — '1명 함께' + 빈 커피잔 5잔 = 6자리 · 360×780 한 화면
            ctx, page, api = long_ctx(1, "G1:")
            t1 = page.evaluate(TEAM_JS)
            check("G1 1명 — '1명 함께' + 빈 커피잔 5잔 = 6자리(2열×3행) · 펼침 버튼 없음 · 360×780 한 화면 · 맨 끝 자리 탭바 위",
                  t1["count"] == "1명 함께" and t1["countAria"] == "1명 함께" and t1["countBold"] == "1"
                  and t1["seated"] == 1 and t1["empties"] == 5 and len(t1["seats"]) == 6
                  and t1["moreBtn"] == 0 and (not t1["hasOldMoreTxt"])
                  and t1["docH"] <= 780 and t1["sw"] <= 360 and t1["tableRect"]["bottom"] <= t1["tabsTop"]
                  and all(s["rect"]["bottom"] <= t1["tabsTop"] for s in t1["seats"]),
                  [t1["count"], t1["seated"], t1["empties"], t1["docH"], t1["tableRect"]["bottom"], t1["tabsTop"]])
            shot(page, "22-table-1person-360.png")
            ctx.close()

            # G2 4명 — 4 + 빈 컵 2 = 6자리 (최소 6자리까지 채움)
            ctx, page, api = long_ctx(4, "G2:")
            t4 = page.evaluate(TEAM_JS)
            check("G2 4명 — '4명 함께' + 빈 커피잔 2잔 = 6자리(3행 · 최소 6자리) · 한 화면 · 펼침 버튼 없음",
                  t4["count"] == "4명 함께" and t4["seated"] == 4 and t4["empties"] == 2 and len(t4["seats"]) == 6
                  and t4["moreBtn"] == 0 and t4["docH"] <= 780 and t4["sw"] <= 360
                  and all(s["isEmpty"] for s in t4["seats"][4:6]),
                  [t4["count"], t4["seated"], t4["empties"], len(t4["seats"]), t4["docH"]])
            shot(page, "23-table-4person-360.png")
            ctx.close()

            # G3 5명 — 5 + 빈 컵 1 = 6자리 (홀수명 → 1잔으로 짝수 행 완성)
            ctx, page, api = long_ctx(5, "G3:")
            t5 = page.evaluate(TEAM_JS)
            check("G3 5명 — '5명 함께' + 빈 커피잔 1잔(홀수명) = 6자리(3행) · 마지막 한 칸만 빈 커피잔 · 한 화면",
                  t5["count"] == "5명 함께" and t5["seated"] == 5 and t5["empties"] == 1 and len(t5["seats"]) == 6
                  and t5["seats"][5]["isEmpty"] and t5["moreBtn"] == 0 and t5["docH"] <= 780 and t5["sw"] <= 360,
                  [t5["count"], t5["seated"], t5["empties"], len(t5["seats"]), t5["docH"]])
            shot(page, "24-table-5person-360.png")
            ctx.close()

            # G4 6명 — 6 + 빈 컵 2 = 8자리 (짝수명 → 다음 줄 빈 커피잔 2잔)
            ctx, page, api = long_ctx(6, "G4:")
            t6 = page.evaluate(TEAM_JS)
            check("G4 6명 — '6명 함께' + 빈 커피잔 2잔(짝수명·다음 줄) = 8자리(4행) · 빈 커피잔 둘 다 마지막 행",
                  t6["count"] == "6명 함께" and t6["seated"] == 6 and t6["empties"] == 2 and len(t6["seats"]) == 8
                  and all(s["isEmpty"] for s in t6["seats"][6:8]) and t6["seats"][6]["rect"]["top"] == t6["seats"][7]["rect"]["top"]
                  and t6["moreBtn"] == 0 and t6["sw"] <= 360,
                  [t6["count"], t6["seated"], t6["empties"], len(t6["seats"]), t6["docH"]])
            shot(page, "25-table-6person-360.png")
            ctx.close()

            # G5 8명 — 8 + 빈 컵 2 = 10자리 (5행 롱테이블) · 스크롤 · 배경 이어짐 · 맨 끝 탭바 위
            ctx, page, api = long_ctx(8, "G5:")
            t8 = page.evaluate(TEAM_JS)
            r8 = sorted(set(s["rect"]["top"] for s in t8["seats"]))
            e8 = [s for s in t8["seats"] if s["isEmpty"]]
            check("G5 8명 — '8명 함께' + 빈 커피잔 2잔 = 10자리(2열×5행 롱테이블) · 인증자 8명 전부 표시 · 펼침 버튼 없음",
                  t8["count"] == "8명 함께" and t8["seated"] == 8 and t8["empties"] == 2 and len(t8["seats"]) == 10
                  and len(r8) == 5 and t8["moreBtn"] == 0 and (not t8["hasOldMoreTxt"])
                  and all(s["isEmpty"] for s in t8["seats"][8:10])
                  and t8["seats"][8]["rect"]["top"] == t8["seats"][9]["rect"]["top"]
                  and t8["seats"][0]["rect"]["top"] == t8["seats"][1]["rect"]["top"]
                  and t8["seats"][0]["rect"]["left"] < t8["seats"][1]["rect"]["left"],
                  [t8["count"], t8["seated"], t8["empties"], len(t8["seats"]), len(r8), t8["moreBtn"]])
            check("G5b 8명 롱테이블 배경 — 테이블이 마지막 행까지 덮고(하단이 그리드보다 아래) 나뭇결 3겹·원목 톤 100% 620px repeat-y·햇살 상단 고정 360px·비네팅 그대로",
                  t8["tableRect"]["bottom"] >= t8["gridRect"]["bottom"] >= max(s["rect"]["bottom"] for s in t8["seats"])
                  and t8["tableBg"].count("gradient") >= 4 and "repeating-linear-gradient" in t8["tableBg"]
                  and t8["tableBgSize"].endswith("100% 620px") and "repeat-y" in t8["tableBgRepeat"]
                  and t8["beforeH"] == "360px" and "linear-gradient" in (t8["beforeMask"] or "") and "inset" in (t8["afterShadow"] or "")
                  and t8["gridCols"] and len(t8["gridCols"].split()) == 2,
                  [t8["tableRect"], t8["gridRect"], t8["tableBgSize"], t8["tableBgRepeat"], t8["beforeH"], t8["gridCols"]])
            check("G5c 8명 세로 스크롤 — 문서가 화면보다 길어 자연스럽게 스크롤(docH > 780) · 가로 넘침 0px",
                  t8["docH"] > 780 and t8["sw"] <= 360 and t8["tableRect"]["h"] >= 5 * 150,
                  [t8["docH"], t8["sw"], t8["tableRect"]["h"]])
            shot(page, "26-table-8person-top-360.png")
            sc8 = page.evaluate("() => { window.scrollTo(0, document.documentElement.scrollHeight); return { y: Math.round(window.scrollY), max: document.documentElement.scrollHeight - innerHeight }; }")
            page.wait_for_timeout(420)
            t8b = page.evaluate(TEAM_JS)
            sc8b = page.evaluate("() => ({ y: Math.round(window.scrollY), tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top) })")
            last8 = t8b["seats"][-1]["rect"]
            check("G5d 8명 맨 아래로 스크롤 — 마지막 빈 커피잔·맨 끝 행이 탭바에 가리지 않음(마지막 자리 bottom ≤ 탭바 top) · 스크롤 양 > 0",
                  sc8["y"] > 0 and abs(sc8["y"] - sc8["max"]) <= 2 and last8["bottom"] <= sc8b["tabsTop"]
                  and t8b["tableRect"]["bottom"] <= sc8b["tabsTop"] and t8b["sw"] <= 360,
                  [sc8, sc8b, last8, t8b["tableRect"]["bottom"]])
            shot(page, "27-table-8person-bottom-360.png")
            shot(page, "28-table-8person-full-360.png", full=True)
            ctx.close()

            # G6 9명 — 9 + 빈 컵 1 = 10자리 (5행) · 마지막 한 칸 빈 커피잔
            ctx, page, api = long_ctx(9, "G6:")
            t9 = page.evaluate(TEAM_JS)
            r9 = sorted(set(s["rect"]["top"] for s in t9["seats"]))
            check("G6 9명 — '9명 함께' + 빈 커피잔 1잔(홀수명) = 10자리(2열×5행 롱테이블) · 9명 전부 표시 · 마지막 칸만 빈 커피잔 · 펼침 버튼 없음",
                  t9["count"] == "9명 함께" and t9["seated"] == 9 and t9["empties"] == 1 and len(t9["seats"]) == 10
                  and len(r9) == 5 and t9["seats"][9]["isEmpty"] and all(s["isSeated"] for s in t9["seats"][:9])
                  and t9["moreBtn"] == 0 and (not t9["hasOldMoreTxt"]) and t9["sw"] <= 360 and t9["docH"] > 780,
                  [t9["count"], t9["seated"], t9["empties"], len(t9["seats"]), len(r9), t9["docH"]])
            check("G6b 9명 롱테이블 배경 — 테이블 하단이 5행 그리드까지 덮음 · 나뭇결 3겹 + 620px repeat-y 원목 톤 + 햇살 360px 페이드 마스크 + 비네팅",
                  t9["tableRect"]["bottom"] >= t9["gridRect"]["bottom"] >= max(s["rect"]["bottom"] for s in t9["seats"])
                  and t9["tableBg"].count("gradient") >= 4 and t9["tableBgSize"].endswith("100% 620px") and "repeat-y" in t9["tableBgRepeat"]
                  and t9["beforeH"] == "360px" and "linear-gradient" in (t9["beforeMask"] or "") and "inset" in (t9["afterShadow"] or ""),
                  [t9["tableRect"], t9["gridRect"], t9["tableBgSize"], t9["beforeH"]])
            shot(page, "29-table-9person-top-360.png")
            page.evaluate("() => { window.scrollTo(0, document.documentElement.scrollHeight); }")
            page.wait_for_timeout(420)
            t9b = page.evaluate(TEAM_JS)
            sc9 = page.evaluate("() => ({ y: Math.round(window.scrollY), tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top) })")
            last9 = t9b["seats"][-1]["rect"]
            check("G6c 9명 맨 아래로 스크롤 — 마지막 빈 커피잔이 탭바에 가리지 않음 · 스크롤 양 > 0 · 가로 넘침 0",
                  sc9["y"] > 0 and last9["bottom"] <= sc9["tabsTop"] and t9b["tableRect"]["bottom"] <= sc9["tabsTop"] and t9b["sw"] <= 360,
                  [sc9, last9, t9b["tableRect"]["bottom"], t9b["sw"]])
            shot(page, "30-table-9person-bottom-360.png")
            shot(page, "31-table-9person-full-360.png", full=True)
            ctx.close()

            # ================= H. 오프라인 대체 — 서버 실패해도 테이블·내 자리는 이 기기에서 동작 =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(), fail=True), tag="H:")
            onboard(page, "커피한잔")
            goto_group(page)
            th = page.evaluate(TEAM_JS)
            check("H1 서버 연결 실패 — 안내 한 줄 · '빈 테이블'(커피잔 6개) · 가로 넘침 0",
                  th["offline"] == "지금은 서버에 연결하지 못해 이 기기에만 표시되고 있어요." and th["count"] == "빈 테이블"
                  and th["seated"] == 0 and th["empties"] == 6 and th["sw"] <= 360,
                  [th["offline"], th["count"], th["sw"]])
            shot(page, "24-offline-table-360.png")
            page.evaluate(r"""() => {
              const wt = { checkins: [{ id: 'lwoff1', group_key: 'wake-650', nickname: '용기있는 새싹 12', message: '기상 인증 · 06:47 · 커피한잔', cheers: 0, days: 1, streak: 1, created_at: '2026-12-27T06:47:00+09:00', date: '2026-12-27', mine: true, method: 'photo', reward: '커피한잔', taken_at: '2026-12-27T06:47:00+09:00', target: '6:50', level: 1 }], likes: {}, reacts: {} };
              localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(wt));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(300)
            goto_group(page)
            th2 = page.evaluate(TEAM_JS)
            mine_off = [s for s in th2["seats"] if s["isMine"]]
            check("H2 오프라인에서도 내 자리 표시 — 일러스트 폴백 폴라로이드('1명 함께' + 빈 커피잔 5잔) · 세이지 점·'나' 라벨 · '커피한잔' 확대 시트",
                  th2["count"] == "1명 함께" and th2["seated"] == 1 and th2["empties"] == 5 and len(mine_off) == 1 and mine_off[0]["hasIllus"] and (not mine_off[0]["hasPhoto"]) and mine_off[0]["dot"] and mine_off[0]["me"] == "나",
                  [th2["count"], [s["cls"] for s in th2["seats"]], mine_off and mine_off[0]["cap"]])
            check("H2b 오프라인 내 자리 댓글 0개 → 배지 없음(☕ 배지도 없음) · 모임 헤더 닉네임 버튼 없음",
                  mine_off[0]["cheer"] is None and mine_off[0]["cheerCount"] == 0 and th2["nickBtns"] == 0,
                  [mine_off[0]["cheer"], mine_off[0]["cheerCount"], th2["nickBtns"]])
            page.locator('.tbl-seat.is-seated[data-id="lwoff1"]').click()
            page.wait_for_timeout(480)
            mh0 = page.evaluate(MODAL_JS)
            check("H3 오프라인 확대 시트 — 리액션 3종 없음 · 한마디 입력·전송만 · 보상 '커피한잔'",
                  bool(mh0) and mh0["hasModal"] and mh0["reactButtons"] == 0 and (not mh0["reactsRow"]) and mh0["reward"] == "커피한잔"
                  and mh0["input"] and mh0["input"]["ph"] == "한마디 건네기" and mh0["send"] == "전송",
                  [mh0 and mh0["reactButtons"], mh0 and mh0["reactsRow"], mh0 and mh0["reward"], mh0 and mh0["input"]])
            page.fill("#teamSay-lwoff1", "혼자서도 굿모닝")
            page.locator(".sheet .cm-say .cafe-say-btn").click()
            page.wait_for_timeout(400)
            mo = page.evaluate(MODAL_JS)
            check("H4 오프라인 한마디 — 로컬 저장·시트 목록 표시·입력칸 비움",
                  bool(mo) and mo["hasModal"] and any("혼자서도 굿모닝" in x for x in mo["says"]) and mo["input"]["val"] == "",
                  [mo and mo["says"], mo and mo["input"]])
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(440)
            th3 = page.evaluate(TEAM_JS)
            check("H5 오프라인에서도 한마디가 있으면 내 자리 배지 '💬 1' · 새로고침 후에도 유지",
                  [s for s in th3["seats"] if s["isMine"]][0]["cheer"] == "💬 1",
                  [[s["cheer"] for s in th3["seats"]]])
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            goto_group(page)
            th4 = page.evaluate(TEAM_JS)
            me_off4 = [s for s in th4["seats"] if s["isMine"]][0]
            check("H5b 오프라인 새로고침 후 — 내 자리 '나' 폴라로이드 · 배지 '💬 1' 그대로 · 가로 넘침 0",
                  me_off4["cheer"] == "💬 1" and me_off4["me"] == "나" and th4["offline"] == "지금은 서버에 연결하지 못해 이 기기에만 표시되고 있어요."
                  and th4["sw"] <= 360,
                  [me_off4["cheer"], th4["offline"], th4["sw"]])
            ctx.close()

            # ================= I. 3/3 환경 세팅 문구 인라인 편집 =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), tag="I:")
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            page.locator('[data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(320)
            e3 = page.evaluate(ENV3_JS)
            check("I1 3/3 세팅 예시 3줄이 인라인 편집 입력칸 — 왼쪽 체크박스 그대로 · 오른쪽 ✎ 힌트 · 기본 문구 3개 · '+ 추가'",
                  bool(e3) and e3["h1"] == "환경과 보상을 정해요" and len(e3["ex"]) == 3
                  and all(x["id"] == "fEnvEx%d" % i and x["cbId"] == "envExCb%d" % i and x["checked"] and x["on"] and x["hasIcon"]
                          and "문구 수정" in (x["aria"] or "") for i, x in enumerate(e3["ex"]))
                  and [x["val"] for x in e3["ex"]] == ENV_DEFAULT and e3["add"] == "+ 추가" and e3["sw"] <= 360,
                  [e3 and [x["val"] for x in e3["ex"]], e3 and [x["id"] for x in e3["ex"]], e3 and e3["add"]])
            shot(page, "25-step3-env-default-360.png")
            page.fill("#fEnvEx0", "11시 20분 전에 잠들기")
            page.locator('label[for="envExCb1"]').click()
            page.wait_for_timeout(220)
            e3b = page.evaluate(ENV3_JS)
            check("I2 체크박스 토글 — 두 번째 예시 해제(checked=false · is-on=false) · 입력칸에 고친 문구 유지",
                  (not e3b["ex"][1]["checked"]) and (not e3b["ex"][1]["on"]) and e3b["ex"][0]["val"] == "11시 20분 전에 잠들기"
                  and e3b["ex"][2]["checked"] and e3b["ex"][2]["val"] == "핸드폰 멀리 두기",
                  [[(x["checked"], x["on"], x["val"]) for x in e3b["ex"]]])
            page.locator(".env-add").click()
            page.wait_for_timeout(320)
            e3c = page.evaluate(ENV3_JS)
            check("I3 '+ 추가' → 직접 입력 줄 추가 · 고친 예시 문구·체크 상태 그대로",
                  len(e3c["cu"]) == 1 and e3c["cu"][0]["id"] == "fEnv1" and e3c["cu"][0]["hasDel"]
                  and e3c["ex"][0]["val"] == "11시 20분 전에 잠들기" and (not e3c["ex"][1]["checked"]),
                  [e3c["cu"], [x["val"] for x in e3c["ex"]]])
            page.fill("#fEnv1", "커피 머신 옆에 물컵 두기")
            page.fill("#fWakePurpose", "커피한잔")
            shot(page, "26-step3-env-edited-360.png")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            ti = page.evaluate(TODAY_JS)
            check("I4 저장 → 오늘 화면 세로 환경 캡션에 바뀐 문구 그대로 반영(체크한 3개만: 고친 예시·세 번째 예시·직접 추가) · 한 화면 유지",
                  [x["t"] for x in ti["capItems"]] == ["11시 20분 전에 잠들기", "핸드폰 멀리 두기", "커피 머신 옆에 물컵 두기"]
                  and ti["docH"] <= 780 and ti["sw"] <= 360,
                  [[x["t"] for x in ti["capItems"]], ti["docH"], ti["sw"]])
            shot(page, "27-today-env-edited-360.png")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            ti2 = page.evaluate(TODAY_JS)
            check("I5 새로고침 후에도 바뀐 환경 문구 유지",
                  [x["t"] for x in ti2["capItems"]] == ["11시 20분 전에 잠들기", "핸드폰 멀리 두기", "커피 머신 옆에 물컵 두기"],
                  [x["t"] for x in ti2["capItems"]])
            page.locator(".quest-edit").click()
            page.wait_for_timeout(520)
            page.locator('[data-action="obDesign"]').click()
            page.wait_for_timeout(620)
            page.locator('[data-action="obNext"]').click()
            page.wait_for_timeout(520)
            e3e = page.evaluate(ENV3_JS)
            check("I6 습관 수정 3/3으로 다시 들어오면 고친 예시 문구·해제한 체크·직접 추가 줄이 그대로 보임",
                  bool(e3e) and e3e["ex"][0]["val"] == "11시 20분 전에 잠들기" and (not e3e["ex"][1]["checked"]) and e3e["ex"][2]["checked"]
                  and len(e3e["cu"]) == 1 and e3e["cu"][0]["val"] == "커피 머신 옆에 물컵 두기",
                  [e3e and [x["val"] for x in e3e["ex"]], e3e and [(c["val"], c["checked"]) for c in e3e["cu"]]])
            shot(page, "28-step3-edit-roundtrip-360.png")
            ctx.close()

            # ================= J. 위젯 딥링크(#verify / ?action=verify) → 오늘 탭 + 보상 사진 시트 자동 열림 =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), tag="J:")
            onboard(page, "커피한잔")
            goto_group(page)
            page.wait_for_timeout(300)
            page.goto("about:blank")
            page.goto(base + "#verify", wait_until="networkidle")
            page.wait_for_timeout(800)
            j1 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            vv = page.evaluate("() => ({ todayHidden: document.getElementById('view-today').hidden, groupHidden: document.getElementById('view-group').hidden, hash: location.hash, search: location.search, tabsActive: (document.querySelector('.tab.is-active') || {}).getAttribute && document.querySelector('.tab.is-active').getAttribute('data-view') })")
            check("J1 위젯 딥링크 '#verify'(06:48 창 안) → 오늘 탭 + 보상 사진 시트가 저절로 열림 · 촬영 버튼(잠금 아님) · 주소 정리",
                  bool(j1) and j1["kicker"] == "기상 인증 · 6:40~7:00" and j1["h3"] == "보상 사진 찍기" and j1["reward"] == "커피한잔"
                  and j1["shot"] and "보상 사진 찍기" in j1["shot"] and j1["locked"] is None
                  and (not vv["todayHidden"]) and vv["groupHidden"] and vv["hash"] == "" and vv["tabsActive"] == "today",
                  [j1 and j1["kicker"], j1 and j1["shot"], vv])
            shot(page, "29-deeplink-verify-inwindow-360.png")
            ctx.close()

            ctx, page, api = new_ctx(browser, dt(8, 5, 0), tag="J2:")
            onboard(page, "커피한잔")
            page.goto(base + "&action=verify", wait_until="networkidle")
            page.wait_for_timeout(800)
            j2 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            vv2 = page.evaluate("() => ({ todayHidden: document.getElementById('view-today').hidden, hash: location.hash, search: location.search })")
            check("J2 위젯 딥링크 '?action=verify'(08:05 창 밖) → 잠금 상태 그대로 열림('6:40~7:00에 열려요' + '연습으로 찍어 보기') · action 파라미터 정리",
                  bool(j2) and j2["locked"] == "6:40~7:00에 열려요" and j2["shot"] is None and j2["link"] == "연습으로 찍어 보기"
                  and (not vv2["todayHidden"]) and "action=verify" not in vv2["search"],
                  [j2 and j2["locked"], j2 and j2["link"], vv2])
            shot(page, "30-deeplink-verify-locked-360.png")
            ctx.close()

            # ================= L. '오늘 기록 보기 ›' 링크 삭제 — 완료·최소달성·못함·휴식 카드 모두 =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), tag="L:")
            onboard(page, "커피한잔")

            def set_log(status, met=False, reason=""):
                page.evaluate("""(o) => {
                  const st = JSON.parse(localStorage.getItem('tinyme.v1'));
                  const h = st.habits[0];
                  if (!h.logs) h.logs = {};
                  const d = new Date(); const k = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
                  h.logs[k] = { status: o.status, met: !!o.met, minutes: 1, level: 1, reason: o.reason || '', at: new Date().toISOString() };
                  localStorage.setItem('tinyme.v1', JSON.stringify(st));
                }""", {"status": status, "met": met, "reason": reason})
                page.reload(wait_until="networkidle")
                page.wait_for_selector("#questCard", timeout=6000)
                page.wait_for_timeout(340)
                return page.evaluate(TODAY_JS)

            ld = set_log("done")
            check("L1 완료 카드 — '✓ 오늘도 해냈어요!'만 남고 '오늘 기록 보기 ›' 링크 삭제(.rp-link 0개) · 한 화면 · 카드 안 자연스럽게 마무리",
                  "오늘도 해냈어요!" in (ld["rp"] or "") and ld["rpLinks"] == 0 and "오늘 기록 보기" not in (ld["rp"] or "")
                  and "›" not in (ld["rp"] or "") and page.locator('.rp-link, [data-action="openHabitRecordSheet"]').count() == 0
                  and ld["docH"] <= 780 and ld["cardBottom"] <= ld["tabsTop"] and ld["record"]["bottom"] <= ld["tabsTop"] and ld["sw"] <= 360,
                  [ld["rp"], ld["rpLinks"], ld["docH"], ld["record"], ld["cardBottom"], ld["tabsTop"]])
            shot(page, "32-today-done-no-record-link-360.png")
            lp = set_log("partial", met=True)
            check("L2 최소 습관 달성 카드 — '최소 습관 달성' · '오늘 기록 보기 ›' 없음 · 한 화면 유지",
                  "최소 습관 달성" in (lp["rp"] or "") and lp["rpLinks"] == 0 and "오늘 기록 보기" not in (lp["rp"] or "")
                  and lp["docH"] <= 780 and lp["cardBottom"] <= lp["tabsTop"] and lp["sw"] <= 360,
                  [lp["rp"], lp["rpLinks"], lp["docH"]])
            lm = set_log("missed", reason="피곤해서")
            check("L3 못 한 카드 — '오늘은 못 했어요' + '이유 · 피곤해서' · '오늘 기록 보기 ›' 없음 · 가로 넘침 0",
                  "오늘은 못 했어요" in (lm["rp"] or "") and "피곤해서" in (lm["rp"] or "") and lm["rpLinks"] == 0
                  and "오늘 기록 보기" not in (lm["rp"] or "") and lm["sw"] <= 360,
                  [lm["rp"], lm["rpLinks"], lm["sw"]])
            lr = set_log("rest")
            check("L4 쉬어가요 카드 — '오늘은 쉬어가요' · '오늘 기록 보기 ›' 없음 · 가로 넘침 0",
                  "오늘은 쉬어가요" in (lr["rp"] or "") and lr["rpLinks"] == 0 and "오늘 기록 보기" not in (lr["rp"] or "") and lr["sw"] <= 360,
                  [lr["rp"], lr["rpLinks"], lr["sw"]])
            ctx.close()

            check("Z1 JS 오류·콘솔 에러 0건 (의도적으로 끊은 모의 API의 네트워크 로그 제외)", len(js_errors) == 0, js_errors[:6])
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
