r"""아침나무 v20261227-61 QA (360×780 · 390×844) —
① 모임 → 탑뷰 우드 롱테이블 ('서로 다른 공간, 같은 아침.')
   - 상단 '6:50 테이블' + 부제 + 우상단 'N명 함께'(0명이면 '빈 테이블') · 시간 칩·'기상 인증하기' 버튼 없음
   - 6자리 고정·'이전 테이블 더 보기 ›' 삭제 → 인증자 전부를 2열(repeat(2, 1fr))로 끝까지 이어 붙임
   - 맨 끝 빈 커피잔: 0~4명은 최소 6자리(2×3)까지 · 5명 이상은 홀수면 1잔(짝수 행 완성) / 짝수면 다음 줄 2잔
   - 우드 테이블(나뭇결 3겹 + 620px 주기로 이음매 없이 반복되는 원목 톤 + 위 고정 높이 햇살 사선 + 비네팅)이
     길이에 맞춰 끊기지 않고 아래까지 이어짐
   - 1명(실데이터 모양): '1명 함께' + 빈 커피잔 5잔 = 6자리 · 360×780 한 화면 · 8명: 8+2=10자리(5행) ·
     9명: 9+1=10자리(5행) — 스크롤 자연스러움 · 맨 끝 자리 탭바 가림 없음 · 가로 넘침 0
   - 폴라로이드 디자인·테이프·그림자·확대 시트(인사 3종·한마디) 그대로
② 확대 시트 — 리액션 3종 토글·cheers PATCH · 한마디 POST·Enter·빈 입력 거부·새로고침 유지
③ 빈 커피잔 자리 탭 → '아직 비어 있는 자리예요' 토스트
④ 내 보상 사진 인증 → 내 자리(첫 칸) 실제 사진 폴라로이드 + 확대 시트
⑤ 빈 테이블('빈 테이블' + 커피잔 6잔) · 390×844 · 오프라인 대체
⑥ 3/3 환경 세팅 예시 문구 인라인 편집(체크박스 + 입력칸) → 오늘 캡션 반영 · 수정 왕복
⑦ 위젯 딥링크 #verify / ?action=verify → 오늘 탭 + 보상 사진 시트 자동 열림
⑧ 기존 회귀: 오늘 66칸(6·30·30)·세로 환경 캡션 / 기상 인증 시트 초심플·±10분 경계

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v61.py [--base URL] [--local]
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
VERSION = "20261227-61"
SHOTS = ROOT / "qa" / "shots" / "wake61"
OUT = ROOT / "qa" / "wake_v61.json"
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
        {"id": 502, "group_key": "wake-650", "nickname": "성실한 산들바람 21", "message": "기상 인증 · 06:44 · 따뜻한 유자차", "cheers": 0, "days": 1, "streak": 1,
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
        cheer: s.querySelector('.tbl-cheer') && s.querySelector('.tbl-cheer').textContent.replace(/\s+/g, ' ').trim()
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
    reacts: Array.from(s.querySelectorAll('.cm-reacts .cafe-react')).map(b => ({ kind: b.dataset.kind, txt: b.textContent.replace(/\s+/g, ' ').trim(), on: b.classList.contains('is-on'), pressed: b.getAttribute('aria-pressed'), num: b.querySelector('b') && b.querySelector('b').textContent.trim(), bg: getComputedStyle(b).backgroundColor })),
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

            # ================= D. 모임 → 탑뷰 우드 테이블 카페 (모의 피드 2명 + 어제 1명) =================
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
            check("D7 응원 배지(있을 때만) — 첫 자리 '☕ 2' · 응원 0인 두 번째 자리는 배지 없음",
                  p0["cheer"] == "☕ 2" and p1["cheer"] is None, [p0["cheer"], p1["cheer"]])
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

            # 폴라로이드 탭 → 확대 시트
            page.locator('.tbl-seat.is-seated[data-id="501"]').click()
            page.wait_for_timeout(500)
            md = page.evaluate(MODAL_JS)
            check("D10 폴라로이드 탭 → 확대 시트 — 큰 폴라로이드(표보다 큼) · 보상 '커피 한 잔' · 스탬프 · '룩말 · 06:47 · 연속 3일째'",
                  bool(md) and md["hasModal"] and md["id"] == "501" and md["hasIllus"] and md["reward"] == "커피 한 잔"
                  and md["stamp"] == "2026.12.27 06:47" and md["by"] == "룩말 · 06:47 · 연속 3일째"
                  and md["shot"]["w"] >= 200 and md["shot"]["w"] > p0["rect"]["w"],
                  [md and md["reward"], md and md["by"], md and md["shot"]])
            check("D11 확대 시트 — 원터치 아침 인사 3종(☕ 굿모닝 0 · 👏 대단해요 2 · 🌿 파이팅 0) · 기존 한마디 표시 · 한마디 입력(placeholder '한마디 건네기'·전송)",
                  bool(md) and [r["kind"] for r in md["reacts"]] == ["good", "wow", "cheer"]
                  and [r["txt"] for r in md["reacts"]] == ["☕ 굿모닝 0", "👏 대단해요 2", "🌿 파이팅 0"]
                  and len(md["says"]) == 1 and "성실한" in md["says"][0] and "좋은 아침이에요!" in md["says"][0]
                  and md["input"] and md["input"]["ph"] == "한마디 건네기" and md["input"]["h"] >= 38 and md["send"] == "전송"
                  and md["sheetRect"]["right"] <= 360,
                  [md and [r["txt"] for r in md["reacts"]], md and md["says"], md and md["input"]])
            shot(page, "11-modal-360.png")

            page.locator('.sheet .cm-reacts .cafe-react[data-kind="good"]').click()
            page.wait_for_timeout(300)
            m1 = page.evaluate(MODAL_JS)
            r_good = m1["reacts"][0] if m1 else None
            check("D12 확대 시트에서 '☕ 굿모닝' 탭 → 활성(따뜻한 강조·aria-pressed=true) + 1 · 시트가 그대로 열려 있음",
                  bool(m1) and m1["hasModal"] and r_good["on"] and r_good["pressed"] == "true" and r_good["num"] == "1" and r_good["bg"] == "rgb(247, 230, 204)",
                  [m1 and m1["hasModal"], r_good])
            page.locator('.sheet .cm-reacts .cafe-react[data-kind="good"]').click()
            page.wait_for_timeout(300)
            m2 = page.evaluate(MODAL_JS)
            r_good2 = m2["reacts"][0]
            check("D13 한 번 더 탭 → 해제(비활성) + 0", m2["hasModal"] and (not r_good2["on"]) and r_good2["pressed"] == "false" and r_good2["num"] == "0", r_good2)

            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(420)
            check("D14 ✕ 닫기 → 확대 시트 닫힘", page.locator(".sheet .cafe-modal").count() == 0, page.locator(".sheet .cafe-modal").count())

            page.locator('.tbl-seat.is-seated[data-id="502"]').click()
            page.wait_for_timeout(460)
            page.locator('.sheet .cm-reacts .cafe-react[data-kind="wow"]').click()
            page.wait_for_timeout(340)
            m3 = page.evaluate(MODAL_JS)
            w1 = m3["reacts"][1]
            check("D15 '👏 대단해요' 탭 → 0→1 활성 · 시트 안에서 서버 cheers PATCH {cheers:1} (id=eq.502)",
                  m3["hasModal"] and m3["id"] == "502" and w1["on"] and w1["num"] == "1" and len(api.patches) == 1
                  and api.patches[-1]["body"] == {"cheers": 1} and "id=eq.502" in api.patches[-1]["url"],
                  [w1, api.patches[-1] if api.patches else None])
            page.locator('.sheet .cm-reacts .cafe-react[data-kind="cheer"]').click()
            page.wait_for_timeout(300)
            m4 = page.evaluate(MODAL_JS)
            c1 = m4["reacts"][2]
            check("D16 '🌿 파이팅' 탭 → 0→1 활성(로컬) · 보상 '따뜻한 유자차' · '성실한 산들바람 21 · 06:44 · 연속 1일째'",
                  c1["on"] and c1["num"] == "1" and m4["reward"] == "따뜻한 유자차"
                  and m4["by"] == "성실한 산들바람 21 · 06:44 · 연속 1일째",
                  [c1, m4["reward"], m4["by"]])
            shot(page, "12-modal-502-reacts-360.png")

            page.fill("#teamSay-502", "좋은 아침!")
            page.locator(".sheet .cm-say .cafe-say-btn").click()
            page.wait_for_timeout(460)
            m5 = page.evaluate(MODAL_JS)
            cpost2 = api.comments_posts[-1] if api.comments_posts else None
            check("D17 한마디 '좋은 아침!' 전송 → habit_group_comments POST {post_id:502, nickname, message} · 시트 댓글 목록에 표시 · 입력칸 비움",
                  cpost2 is not None and cpost2.get("post_id") == 502 and cpost2.get("message") == "좋은 아침!" and bool(cpost2.get("nickname"))
                  and any("좋은 아침!" in x for x in m5["says"]) and m5["input"]["val"] == "" and m5["hasModal"],
                  [cpost2, m5["says"], m5["input"]])
            shot(page, "13-modal-comment-360.png")
            page.fill("#teamSay-502", "굿모닝이에요")
            page.locator("#teamSay-502").press("Enter")
            page.wait_for_timeout(460)
            m6 = page.evaluate(MODAL_JS)
            cpost3 = api.comments_posts[-1] if api.comments_posts else None
            check("D18 한마디 Enter 전송 — '굿모닝이에요' POST · 시트 댓글 목록 2개",
                  cpost3 is not None and cpost3.get("message") == "굿모닝이에요" and any("굿모닝이에요" in x for x in m6["says"]) and len(m6["says"]) == 2,
                  [cpost3, m6["says"]])
            n_posts = len(api.comments_posts)
            page.locator(".sheet .cm-say .cafe-say-btn").click()
            page.wait_for_timeout(320)
            toast_txt = page.evaluate("() => document.getElementById('toast').textContent.trim()")
            check("D19 빈 한마디 전송 → 거부(토스트 '한마디를 적어 주세요.') · POST 없음",
                  len(api.comments_posts) == n_posts and toast_txt == "한마디를 적어 주세요.", [len(api.comments_posts), toast_txt])
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(420)

            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(300)
            goto_group(page)
            page.locator('.tbl-seat.is-seated[data-id="502"]').click()
            page.wait_for_timeout(480)
            m8 = page.evaluate(MODAL_JS)
            check("D20 새로고침 후 유지 — 👏 대단해요 1(서버 cheers)·활성 · 🌿 파이팅 1·활성 · 한마디 2개 표시",
                  bool(m8) and m8["reacts"][1]["on"] and m8["reacts"][1]["num"] == "1" and m8["reacts"][2]["on"] and m8["reacts"][2]["num"] == "1"
                  and len(m8["says"]) == 2 and any("좋은 아침!" in x for x in m8["says"]),
                  [m8 and m8["reacts"], m8 and m8["says"]])
            shot(page, "14-modal-after-reload-360.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(440)
            tm2 = page.evaluate(TEAM_JS)
            s502 = [s for s in tm2["seats"] if s["id"] == "502"][0]
            check("D21 테이블로 돌아오면 두 번째 폴라로이드에 '☕ 1' 배지 · 첫 자리 '☕ 2' 그대로 · '☕ 굿모닝'은 해제 유지",
                  s502["cheer"] == "☕ 1" and tm2["seats"][0]["cheer"] == "☕ 2" and (not m8["reacts"][0]["on"]),
                  [s502["cheer"], tm2["seats"][0]["cheer"]])
            page.locator('.tbl-seat.is-seated[data-id="502"]').click()
            page.wait_for_timeout(460)
            page.locator('.sheet .cm-reacts .cafe-react[data-kind="wow"]').click()
            page.wait_for_timeout(340)
            m9 = page.evaluate(MODAL_JS)
            w3 = m9["reacts"][1]
            check("D22 '👏 대단해요' 다시 탭 → 해제(0) + 서버 cheers PATCH {cheers:0}",
                  (not w3["on"]) and w3["num"] == "0" and len(api.patches) == 2 and api.patches[-1]["body"] == {"cheers": 0},
                  [w3, api.patches[-1] if len(api.patches) >= 2 else None])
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
            check("E3 기상 인증 완료 → 축하 상자에 보상 '커피한잔' · 오늘 완료 한 화면('오늘도 해냈어요!'·'오늘 기록 보기'까지 360×780 안 잘림)",
                  "커피한잔" in gift_txt and "오늘도 해냈어요!" in (te["rp"] or "") and "오늘 기록 보기" in (te["rp"] or "")
                  and te["links"] == 0 and te["docH"] <= 780 and te["cardBottom"] <= te["tabsTop"] and te["record"]["bottom"] <= te["tabsTop"] and te["sw"] <= 360,
                  [gift_txt[:60], te["rp"], te["links"], te["docH"], te["cardBottom"], te["tabsTop"], te["record"]])
            shot(page, "17-today-done-360.png")
            cpost_e = api.cheer_posts[-1] if api.cheer_posts else None
            check("E4 서버 기록 POST — group_key 'wake-650' · message '기상 인증 · 06:48 · 커피한잔' · cheers 0",
                  cpost_e is not None and cpost_e.get("group_key") == "wake-650" and cpost_e.get("message") == "기상 인증 · 06:48 · 커피한잔" and cpost_e.get("cheers") == 0,
                  cpost_e)
            goto_group(page)
            page.wait_for_timeout(500)
            tme = page.evaluate(TEAM_JS)
            me_seat = [s for s in tme["seats"] if s["isMine"]]
            check("E5 내가 인증하면 내 자리(첫 칸)에 실제 사진 폴라로이드 — '3명 함께' · 세이지 점 + '나' 라벨 · '… · 06:48' · 사진 720px JPEG",
                  tme["count"] == "3명 함께" and len(tme["seats"]) == 6 and tme["seated"] == 3 and tme["empties"] == 3
                  and len(me_seat) == 1 and me_seat[0]["hasPhoto"] and me_seat[0]["photoSrc"] == "data:image/jpeg;base64,"
                  and me_seat[0]["photoNw"] in (640, 720) and me_seat[0]["dot"] and me_seat[0]["me"] == "나"
                  and me_seat[0]["time"] == "· 06:48" and tme["seats"][0]["isMine"]
                  and tme["docH"] <= 780 and tme["sw"] <= 360,
                  [[s["cls"], s["hasPhoto"], s["photoNw"], s["cap"], s["dot"], s["me"]] for s in tme["seats"]])
            shot(page, "18-table-my-photo-360.png")
            page.locator(".tbl-seat.is-seated.is-mine").click()
            page.wait_for_timeout(500)
            me_mod = page.evaluate(MODAL_JS)
            check("E6 내 사진 확대 시트 — 큰 폴라로이드에 실제 사진 · 보상 '커피한잔' · '… · 06:48 · 연속 1일째' + '나' 라벨 · 시트 높이 ≤ 780",
                  bool(me_mod) and me_mod["hasModal"] and me_mod["hasPhoto"] and me_mod["photoSrc"] == "data:image/jpeg;base64,"
                  and me_mod["photoNw"] in (640, 720) and me_mod["reward"] == "커피한잔" and "06:48" in me_mod["by"]
                  and "연속 1일째" in me_mod["by"] and me_mod["mine"] and me_mod["by"].endswith("나")
                  and me_mod["sheetH"] <= 780 and me_mod["sheetRect"]["right"] <= 360,
                  [me_mod and me_mod["reward"], me_mod and me_mod["by"], me_mod and me_mod["photoNw"], me_mod and me_mod["sheetH"]])
            shot(page, "19-modal-my-photo-360.png")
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
            page.locator('.tbl-seat.is-seated[data-id="lwoff1"]').click()
            page.wait_for_timeout(480)
            page.locator('.sheet .cm-reacts .cafe-react[data-kind="good"]').click()
            page.wait_for_timeout(300)
            page.fill("#teamSay-lwoff1", "혼자서도 굿모닝")
            page.locator(".sheet .cm-say .cafe-say-btn").click()
            page.wait_for_timeout(400)
            mo = page.evaluate(MODAL_JS)
            check("H3 오프라인 확대 시트 — ☕ 굿모닝 토글 1·활성 · 한마디 로컬 저장 · 보상 '커피한잔'",
                  bool(mo) and mo["hasModal"] and mo["reacts"][0]["on"] and mo["reacts"][0]["num"] == "1" and mo["reward"] == "커피한잔"
                  and any("혼자서도 굿모닝" in x for x in mo["says"]),
                  [mo and mo["reacts"][0], mo and mo["says"], mo and mo["reward"]])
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
