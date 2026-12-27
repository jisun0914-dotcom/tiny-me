r"""아침나무 v20261227-59 QA (360×780 · 390×844) —
① 오늘 화면
   - 환경 캡션 세로 줄(가운데 정렬 column · 항목별 터치 영역 여유) · ○↔✓ 토글 유지
   - '기상 인증하기' 아래 '최소만 했어요 · 아쉽게 못 했어요' 링크 완전히 삭제
   - 66칸 진행(사용자 지정 '6칸 30칸 30칸') — 6칸(2×3) · 30칸(10×3) · 30칸(10×3) = 66칸
     · 0 / 66일(첫 칸만 is-next) · 7 / 66일(1구간 6칸 전부 + 2구간 1칸) · 동적 일수(6+20+40) 칸 수 정확
     · 완료 칸 진한 세이지(#4B7759) · 미완료 크림그레이(#E7EAE4) · 360×780 한 화면 유지
② 기상 인증 시트 초심플 + ±10분(총 20분)
   - 캡션 '기상 인증 · 6:40~7:00' · 제목 '보상 사진 찍기' · 보상 이름 한 줄(이모지 없음)
   - 중복 '인증 시간:' 줄 · 긴 안내 줄 · '지금 바로 인증 가능' 삭제 · 잠금 '6:40~7:00에 열려요' · '연습으로 찍어 보기'
   - 경계: 06:39 잠금 / 06:40 열림 / 07:00 열림 / 07:01 잠금 · 2단계 6:40 → 6:30~6:50
③ 모임 → 모닝 카페 테이블 뷰
   - '{기상 시각} 테이블 · N명 착석' 헤더 + 좌석 줄(착석 아바타 ☕/✓ · 빈 의자 점선 원)
   - 모임 탭 안 '기상 인증하기' 버튼 완전히 삭제 · 시간대 선택 칩 없음(자동 진입 유지)
   - 폴라로이드 카드(#FFFDF8/#F6EFE6) — 사진은 프레임 안에, 사진 없는 기록은 아침 창가 커피 잔 일러스트 + 보상 + YYYY.MM.DD HH:MM
   - 원터치 아침 인사 3종(☕ 굿모닝 · 👏 대단해요 · 🌿 파이팅) 토글 · 새로고침 유지 · 👏 는 cheers PATCH 동기화
   - 짧은 한마디(댓글) POST·Enter·빈 입력 거부·새로고침 유지 · 빈 상태 · 여러 명 착석 · 오프라인 대체
④ 내 사진 인증 → 좌석 ✓ + 폴라로이드 사진 카드

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v59.py [--base URL] [--local]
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
VERSION = "20261227-59"
SHOTS = ROOT / "qa" / "shots" / "wake59"
OUT = ROOT / "qa" / "wake_v59.json"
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
        rows.append({"id": 600 + i, "group_key": "wake-650", "nickname": "손님%d" % (i + 1), "message": "기상 인증 · 06:%02d · 따뜻한 차" % (50 - i),
                     "cheers": i, "days": i + 1, "streak": i, "created_at": today + "T06:%02d:10+09:00" % (50 - i), "habit_group_comments": []})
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
  const cards = Array.from(g.querySelectorAll('.cafe-card'));
  const head = g.querySelector('.cafe-head');
  const cs = (el, p) => el ? getComputedStyle(el)[p] : null;
  const txt = g.textContent.replace(/\s+/g, ' ').trim();
  return {
    chips: g.querySelectorAll('.group-chips, .team-chips, [data-action="teamFilter"]').length,
    eyebrow: g.querySelector('.cafe-eyebrow') && g.querySelector('.cafe-eyebrow').textContent.replace(/\s+/g, ' ').trim(),
    eyebrowWin: g.querySelector('.cafe-eyebrow b') && g.querySelector('.cafe-eyebrow b').textContent.trim(),
    title: g.querySelector('.cafe-title') && g.querySelector('.cafe-title').textContent.replace(/\s+/g, ' ').trim(),
    h1: g.querySelector('h1') && g.querySelector('h1').textContent.replace(/\s+/g, ' ').trim(),
    status: g.querySelector('.cafe-status') && g.querySelector('.cafe-status').textContent.trim(),
    cta: g.querySelectorAll('.wake-cta, [data-action="openWakeMission"]').length,
    hasInjeongBtn: txt.includes('기상 인증하기'),
    headBg: (cs(head, 'backgroundImage') || '') + '|' + cs(head, 'backgroundColor'),
    headRect: rec(head),
    seats: Array.from(g.querySelectorAll('.cafe-seat')).map(s => ({ cls: s.className, ava: s.querySelector('.cafe-ava') && s.querySelector('.cafe-ava').textContent.trim(), badge: s.querySelector('.cafe-seat-badge') && s.querySelector('.cafe-seat-badge').textContent.trim(), label: s.querySelector('.cafe-seat-n') && s.querySelector('.cafe-seat-n').textContent.trim(), border: s.querySelector('.cafe-ava') ? cs(s.querySelector('.cafe-ava'), 'borderStyle') : null })),
    empty: g.querySelector('.cafe-empty') && g.querySelector('.cafe-empty').textContent.replace(/\s+/g, ' ').trim(),
    emptyIllus: !!g.querySelector('.cafe-empty .cafe-illus svg'),
    loading: !!g.querySelector('.cafe-loading'),
    offline: g.querySelector('.group-offline') && g.querySelector('.group-offline').textContent.trim(),
    cards: cards.map(c => ({
      id: c.dataset.teamId, mine: c.classList.contains('is-mine'),
      bg: cs(c, 'backgroundColor'), polaroidBg: cs(c.querySelector('.cafe-polaroid'), 'backgroundColor'),
      hasIllus: !!c.querySelector('.cafe-illus svg'), hasPhoto: !!c.querySelector('.cafe-shot .cafe-photo'),
      photoSrc: c.querySelector('.cafe-photo') ? c.querySelector('.cafe-photo').src.slice(0, 23) : null,
      photoNw: c.querySelector('.cafe-photo') ? c.querySelector('.cafe-photo').naturalWidth : 0,
      reward: c.querySelector('.cafe-reward-t') && c.querySelector('.cafe-reward-t').textContent.trim(),
      stamp: c.querySelector('.cafe-stamp') && c.querySelector('.cafe-stamp').textContent.trim(),
      nick: c.querySelector('.cafe-by-nick') && c.querySelector('.cafe-by-nick').textContent.replace(/\s+/g, ' ').trim(),
      sub: c.querySelector('.cafe-by-sub') && c.querySelector('.cafe-by-sub').textContent.trim(),
      reacts: Array.from(c.querySelectorAll('.cafe-react')).map(b => ({ kind: b.dataset.kind, txt: b.textContent.replace(/\s+/g, ' ').trim(), on: b.classList.contains('is-on'), pressed: b.getAttribute('aria-pressed'), num: b.querySelector('b') && b.querySelector('b').textContent.trim(), bg: cs(b, 'backgroundColor') })),
      says: Array.from(c.querySelectorAll('.cafe-say-item')).map(p => p.textContent.replace(/\s+/g, ' ').trim()),
      input: (() => { const i = c.querySelector('.cafe-say-input'); return i ? { id: i.id, ph: i.placeholder, val: i.value, h: rec(i).h } : null; })(),
      send: c.querySelector('.cafe-say-btn') && c.querySelector('.cafe-say-btn').textContent.trim(),
      note: c.querySelector('.cafe-note') && c.querySelector('.cafe-note').textContent.trim(),
      rect: rec(c)
    })),
    toast: document.getElementById('toast') && document.getElementById('toast').textContent.trim(),
    toastOn: !!(document.getElementById('toast') && document.getElementById('toast').classList.contains('is-on')),
    docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth,
    tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top),
    lastBottom: cards.length ? Math.round(cards[cards.length - 1].getBoundingClientRect().bottom) : null,
    scrollY: Math.round(window.scrollY)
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

            # ================= D. 모임 → 모닝 카페 테이블 뷰 (모의 피드 2명 + 어제 1명) =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="D:")
            onboard(page, "커피한잔")
            goto_group(page)
            tm = page.evaluate(TEAM_JS)
            check("D1 모임 탭 — 시간대 선택 칩 없음 · '{기상 시각} 테이블 · N명 착석' 헤더(6:50 테이블 · 2명 착석)",
                  tm["chips"] == 0 and tm["title"] == "6:50 테이블 · 2명 착석" and tm["h1"] == "6:50 테이블 · 2명 착석",
                  [tm["chips"], tm["title"], tm["h1"]])
            check("D2 헤더 작은 캡션 '기상 인증 · 6:40~7:00'(±10분 기준) · 따뜻한 모닝 카페 그라데이션",
                  tm["eyebrow"] == "기상 인증 · 6:40~7:00" and tm["eyebrowWin"] == "6:40~7:00" and "linear-gradient" in tm["headBg"],
                  [tm["eyebrow"], tm["eyebrowWin"], tm["headBg"][:80]])
            check("D3 모임 탭 안 '기상 인증하기' 버튼 완전히 삭제(오늘 탭에서만 인증)",
                  tm["cta"] == 0 and (not tm["hasInjeongBtn"]), [tm["cta"], tm["hasInjeongBtn"]])
            check("D4 좌석 줄 — 착석 아바타 2명(룩/☕·성/☕) + 내 빈 의자(점선·'나') + 빈 의자 2개(점선) = 5자리",
                  len(tm["seats"]) == 5 and tm["seats"][0]["ava"] == "룩☕" and tm["seats"][0]["label"] == "룩말" and "is-seated" in tm["seats"][0]["cls"]
                  and tm["seats"][1]["ava"] == "성☕" and tm["seats"][1]["label"] == "성실한" and "is-seated" in tm["seats"][1]["cls"]
                  and tm["seats"][2]["ava"] == "나" and tm["seats"][2]["label"] == "나" and "is-me" in tm["seats"][2]["cls"] and tm["seats"][2]["border"] == "dashed"
                  and tm["seats"][3]["border"] == "dashed" and tm["seats"][4]["border"] == "dashed",
                  [[s["cls"], s["ava"], s["label"], s["badge"], s["border"]] for s in tm["seats"]])
            check("D5 피드 카드 2개(오늘 것만 · 어제 행 제외) — 사진 없는 기록은 아침 창가 커피 잔 일러스트 + 보상 + YYYY.MM.DD HH:MM",
                  len(tm["cards"]) == 2 and tm["cards"][0]["hasIllus"] and not tm["cards"][0]["hasPhoto"] and tm["cards"][0]["reward"] == "커피 한 잔"
                  and tm["cards"][0]["stamp"] == "2026.12.27 06:47" and tm["cards"][1]["reward"] == "따뜻한 유자차" and tm["cards"][1]["stamp"] == "2026.12.27 06:44",
                  [[c["id"], c["hasIllus"], c["reward"], c["stamp"]] for c in tm["cards"]])
            check("D6 카드 작성 줄 — 닉네임·'나' 배지 없음(남의 카드) · '06:47 · 연속 3일째'",
                  tm["cards"][0]["nick"] == "룩말" and tm["cards"][0]["sub"] == "06:47 · 연속 3일째" and tm["cards"][1]["nick"] == "성실한 산들바람 21" and tm["cards"][1]["sub"] == "06:44 · 연속 1일째",
                  [[c["nick"], c["sub"]] for c in tm["cards"]])
            check("D7 카페 톤 — 카드 #F6EFE6(rgb(246, 239, 230)) · 폴라로이드 프레임 #FFFDF8(rgb(255, 253, 248))",
                  tm["cards"][0]["bg"] == "rgb(246, 239, 230)" and tm["cards"][0]["polaroidBg"] == "rgb(255, 253, 248)",
                  [tm["cards"][0]["bg"], tm["cards"][0]["polaroidBg"]])
            r0 = tm["cards"][0]["reacts"]
            check("D8 원터치 아침 인사 3종 — ☕ 굿모닝 · 👏 대단해요 · 🌿 파이팅 · 기존 cheers(2)는 '대단해요'에 연결",
                  [r["kind"] for r in r0] == ["good", "wow", "cheer"] and [r["txt"] for r in r0] == ["☕ 굿모닝 0", "👏 대단해요 2", "🌿 파이팅 0"]
                  and tm["cards"][1]["reacts"][1]["num"] == "0",
                  [r["txt"] for r in r0])
            check("D9 기존 한마디(서버 댓글)가 카드에 표시 — '성실한' 닉네임 + '좋은 아침이에요!'",
                  len(tm["cards"][0]["says"]) == 1 and "성실한" in tm["cards"][0]["says"][0] and "좋은 아침이에요!" in tm["cards"][0]["says"][0] and tm["cards"][1]["says"] == [], tm["cards"][0]["says"])
            check("D10 카드마다 한 줄 입력 — placeholder '한마디 건네기' · 전송 버튼 · 입력칸 높이 34px 이상",
                  tm["cards"][0]["input"] and tm["cards"][0]["input"]["ph"] == "한마디 건네기" and tm["cards"][0]["input"]["h"] >= 34
                  and tm["cards"][0]["send"] == "전송" and tm["cards"][1]["input"]["ph"] == "한마디 건네기",
                  [tm["cards"][0]["input"], tm["cards"][0]["send"]])
            check("D11 가로 스크롤 0px(360) · 스크롤 끝에서도 마지막 카드가 탭바에 가리지 않음",
                  tm["sw"] <= 360, [tm["sw"], tm["docH"]])
            shot(page, "09-cafe-feed-360.png")
            page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_timeout(320)
            tmb = page.evaluate(TEAM_JS)
            check("D12 맨 아래까지 스크롤 — 마지막 카드 하단 ≤ 탭바 상단(가림 없음)",
                  tmb["lastBottom"] is not None and tmb["lastBottom"] <= tmb["tabsTop"], [tmb["lastBottom"], tmb["tabsTop"], tmb["docH"]])
            page.evaluate("() => window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
            shot(page, "09-cafe-feed-full.png", full=True)

            # 리액션 토글 — ☕ 굿모닝 on/off
            page.locator('.cafe-card[data-team-id="501"] .cafe-react[data-kind="good"]').click()
            page.wait_for_timeout(260)
            r1 = page.evaluate(TEAM_JS)["cards"][0]["reacts"][0]
            check("D13 '☕ 굿모닝' 탭 → 활성(따뜻한 강조·aria-pressed=true) + 숫자 1",
                  r1["on"] and r1["pressed"] == "true" and r1["num"] == "1" and r1["bg"] == "rgb(247, 230, 204)", r1)
            shot(page, "10-cafe-react-good-360.png")
            page.locator('.cafe-card[data-team-id="501"] .cafe-react[data-kind="good"]').click()
            page.wait_for_timeout(260)
            r2 = page.evaluate(TEAM_JS)["cards"][0]["reacts"][0]
            check("D14 한 번 더 탭 → 해제(비활성) + 숫자 0", (not r2["on"]) and r2["pressed"] == "false" and r2["num"] == "0", r2)

            # 👏 대단해요 토글 → cheers PATCH
            page.locator('.cafe-card[data-team-id="502"] .cafe-react[data-kind="wow"]').click()
            page.wait_for_timeout(320)
            tm3 = page.evaluate(TEAM_JS)
            w1 = tm3["cards"][1]["reacts"][1]
            check("D15 '👏 대단해요' 탭 → 0→1 활성 + 서버 cheers PATCH {cheers:1} (id=eq.502)",
                  w1["on"] and w1["num"] == "1" and len(api.patches) == 1 and api.patches[-1]["body"] == {"cheers": 1} and "id=eq.502" in api.patches[-1]["url"],
                  [w1, api.patches[-1] if api.patches else None])
            page.locator('.cafe-card[data-team-id="502"] .cafe-react[data-kind="cheer"]').click()
            page.wait_for_timeout(260)
            tm4 = page.evaluate(TEAM_JS)
            ch1 = tm4["cards"][1]["reacts"][2]
            check("D16 '🌿 파이팅' 탭 → 0→1 활성(로컬)", ch1["on"] and ch1["num"] == "1", ch1)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(300)
            goto_group(page)
            tm5 = page.evaluate(TEAM_JS)
            w2 = tm5["cards"][1]["reacts"][1]
            ch2 = tm5["cards"][1]["reacts"][2]
            good2 = tm5["cards"][0]["reacts"][0]
            check("D17 새로고침 후 유지 — 👏 대단해요 1(서버 cheers 반영)·활성 · 🌿 파이팅 1·활성 · ☕ 굿모닝 0",
                  w2["on"] and w2["num"] == "1" and ch2["on"] and ch2["num"] == "1" and (not good2["on"]) and good2["num"] == "0",
                  [w2, ch2, good2])
            # 해제 → PATCH cheers 0
            page.locator('.cafe-card[data-team-id="502"] .cafe-react[data-kind="wow"]').click()
            page.wait_for_timeout(320)
            w3 = page.evaluate(TEAM_JS)["cards"][1]["reacts"][1]
            check("D18 '👏 대단해요' 다시 탭 → 해제(0) + 서버 cheers PATCH {cheers:0}",
                  (not w3["on"]) and w3["num"] == "0" and len(api.patches) == 2 and api.patches[-1]["body"] == {"cheers": 0},
                  [w3, api.patches[-1] if len(api.patches) >= 2 else None])

            # 짧은 한마디 — 전송 버튼 / Enter / 빈 입력 거부
            page.fill("#teamSay-501", "굿모닝이에요")
            page.locator('.cafe-card[data-team-id="501"] .cafe-say-btn').click()
            page.wait_for_timeout(420)
            tm6 = page.evaluate(TEAM_JS)
            cpost = api.comments_posts[-1] if api.comments_posts else None
            check("D19 한마디 '굿모닝이에요' 전송 → habit_group_comments POST {post_id:501, nickname, message} · 카드에 표시",
                  cpost is not None and cpost.get("post_id") == 501 and cpost.get("message") == "굿모닝이에요" and bool(cpost.get("nickname"))
                  and any("굿모닝이에요" in x for x in tm6["cards"][0]["says"]) and tm6["cards"][0]["input"]["val"] == "",
                  [cpost, tm6["cards"][0]["says"], tm6["cards"][0]["input"]])
            page.fill("#teamSay-502", "좋은 아침!")
            page.locator("#teamSay-502").press("Enter")
            page.wait_for_timeout(420)
            tm7 = page.evaluate(TEAM_JS)
            cpost2 = api.comments_posts[-1] if api.comments_posts else None
            check("D20 한마디 Enter 전송 — '좋은 아침!' 이 두 번째 카드에 표시",
                  cpost2 is not None and cpost2.get("post_id") == 502 and cpost2.get("message") == "좋은 아침!"
                  and any("좋은 아침!" in x for x in tm7["cards"][1]["says"]),
                  [cpost2, tm7["cards"][1]["says"]])
            shot(page, "11-cafe-replies-360.png")
            n_posts = len(api.comments_posts)
            page.locator('.cafe-card[data-team-id="501"] .cafe-say-btn').click()
            page.wait_for_timeout(300)
            tm8 = page.evaluate(TEAM_JS)
            check("D21 빈 한마디 전송 → 거부(토스트 '한마디를 적어 주세요.') · POST 없음",
                  len(api.comments_posts) == n_posts and tm8["toast"] == "한마디를 적어 주세요.", [len(api.comments_posts), tm8["toast"]])
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(300)
            goto_group(page)
            tm9 = page.evaluate(TEAM_JS)
            check("D22 새로고침 후 한마디 유지 — 두 카드 모두 방금 남긴 한마디 표시",
                  any("굿모닝이에요" in x for x in tm9["cards"][0]["says"]) and any("좋은 아침!" in x for x in tm9["cards"][1]["says"]),
                  [tm9["cards"][0]["says"], tm9["cards"][1]["says"]])
            ctx.close()

            # ================= E. 내 보상 사진 인증 → 좌석 ✓ + 폴라로이드 사진 카드 =================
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
            shot(page, "12-sheet-live-camera-360.png")
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=8000)
            page.wait_for_timeout(420)
            sp3 = page.evaluate(SHEET_JS.replace("EMOJI_RE", EMOJI_RE))
            check("E2 찰칵 → 정식 미리보기 — 타임스탬프 사진(가짜 카메라 640×480, 최대 720px) · '연습' 배지 없음 · 캡션 '2026.12.27 06:48' · 버튼 '기상 인증 완료'",
                  sp3["prev"] and sp3["prev"]["nw"] in (640, 720) and sp3["prev"]["nh"] in (480, 540) and sp3["badge"] is None
                  and sp3["prevCap"] == "2026.12.27 06:48" and sp3["btns"] == ["기상 인증 완료"] and sp3["links"] == ["사진 다시 찍기"]
                  and sp3["reward"] == "커피한잔" and sp3["kicker"] == "기상 인증 · 6:40~7:00",
                  [sp3["prev"], sp3["badge"], sp3["prevCap"], sp3["btns"], sp3["links"], sp3["reward"]])
            shot(page, "13-sheet-preview-official-360.png")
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
            shot(page, "14-today-done-360.png")
            cpost_e = api.cheer_posts[-1] if api.cheer_posts else None
            check("E4 서버 기록 POST — group_key 'wake-650' · message '기상 인증 · 06:48 · 커피한잔' · cheers 0",
                  cpost_e is not None and cpost_e.get("group_key") == "wake-650" and cpost_e.get("message") == "기상 인증 · 06:48 · 커피한잔" and cpost_e.get("cheers") == 0,
                  cpost_e)
            goto_group(page)
            page.wait_for_timeout(500)
            tme = page.evaluate(TEAM_JS)
            me_card = [c for c in tme["cards"] if c["mine"]]
            check("E5 모임 탭 — '6:50 테이블 · 3명 착석' · '✓ 오늘 착석' · 내 좌석은 ✓ 배지(세이지)로 착석",
                  tme["title"] == "6:50 테이블 · 3명 착석" and tme["status"] == "✓ 오늘 착석"
                  and any(s["badge"] == "✓" and "is-mine" in s["cls"] and "is-seated" in s["cls"] for s in tme["seats"]),
                  [tme["title"], tme["status"], [(s["cls"], s["badge"]) for s in tme["seats"]]])
            check("E6 내 카드 = 폴라로이드 프레임 안 타임스탬프 사진(720px JPEG) · 보상 '커피한잔' · '2026.12.27 06:48' · '나' 배지",
                  len(me_card) == 1 and me_card[0]["hasPhoto"] and me_card[0]["photoSrc"] == "data:image/jpeg;base64," and me_card[0]["photoNw"] in (640, 720)
                  and me_card[0]["reward"] == "커피한잔" and me_card[0]["stamp"] == "2026.12.27 06:48" and "나" in me_card[0]["nick"]
                  and me_card[0]["sub"].startswith("06:48 · 연속 1일째"),
                  [[c["hasPhoto"], c["photoSrc"], c["photoNw"], c["reward"], c["stamp"], c["nick"], c["sub"]] for c in tme["cards"]])
            check("E7 피드는 내 카드 + 다른 사람 카드 2개 = 3장 · 가로 넘침 0",
                  len(tme["cards"]) == 3 and tme["sw"] <= 360, [len(tme["cards"]), tme["sw"]])
            shot(page, "15-cafe-my-photo-360.png")
            ctx.close()

            # ================= F. 빈 상태(아무도 없음) + 390×844 =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="F:")
            onboard(page, "커피한잔")
            goto_group(page)
            tf = page.evaluate(TEAM_JS)
            check("F1 빈 상태 — '6:50 테이블 · 0명 착석' · 내 빈 의자(점선) + 빈 의자 4 · 인증 버튼 없음",
                  tf["title"] == "6:50 테이블 · 0명 착석" and tf["cta"] == 0 and len(tf["seats"]) == 5
                  and tf["seats"][0]["ava"] == "나" and tf["seats"][0]["border"] == "dashed" and all(s["border"] == "dashed" for s in tf["seats"])
                  and tf["status"] is None and tf["eyebrow"] == "기상 인증 · 6:40~7:00",
                  [tf["title"], tf["seats"], tf["cta"], tf["eyebrow"]])
            check("F2 빈 상태 카드 — 아침 창가 커피 잔 일러스트 + '아직 아무도 자리에 없어요.' · 가로 넘침 0",
                  bool(tf["empty"]) and tf["empty"].startswith("아직 아무도 자리에 없어요.") and "오늘 첫 번째 손님이 되어 보세요." in tf["empty"] and tf["emptyIllus"] and tf["sw"] <= 360,
                  [tf["empty"], tf["emptyIllus"], tf["sw"]])
            shot(page, "16-cafe-empty-360.png")
            ctx.close()

            ctx, page, api = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows()), tag="F2:")
            onboard(page, "커피한잔")
            goto_group(page)
            t390 = page.evaluate(TEAM_JS)
            check("F3 390×844 — '6:50 테이블 · 2명 착석' · 카드 2장 · 가로 넘침 0 · 헤더 오른쪽 ≤ 370",
                  t390["title"] == "6:50 테이블 · 2명 착석" and len(t390["cards"]) == 2 and t390["sw"] <= 390 and t390["headRect"]["right"] <= 370,
                  [t390["title"], len(t390["cards"]), t390["sw"], t390["headRect"]])
            shot(page, "17-cafe-feed-390.png")
            ctx.close()

            # ================= G. 여러 명 착석(7명) — 좌석 5자리 캡 + '+N' =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), api=MockAPI(many_rows(7)), tag="G:")
            onboard(page, "커피한잔")
            goto_group(page)
            tg = page.evaluate(TEAM_JS)
            check("G1 7명 착석 — '6:50 테이블 · 7명 착석' · 좌석은 5자리(착석 3 + '+4' + 나) · 카드 7장 · 가로 넘침 0",
                  tg["title"] == "6:50 테이블 · 7명 착석" and len(tg["seats"]) == 5 and sum(1 for s in tg["seats"] if "is-seated" in s["cls"]) == 3
                  and any("is-more" in s["cls"] and s["ava"].startswith("+") for s in tg["seats"]) and any("is-me" in s["cls"] for s in tg["seats"])
                  and len(tg["cards"]) == 7 and tg["sw"] <= 360,
                  [tg["title"], [s["cls"] + ":" + s["ava"] for s in tg["seats"]], len(tg["cards"]), tg["sw"]])
            shot(page, "18-cafe-many-seats-360.png")
            ctx.close()

            # ================= H. 오프라인 대체 — 서버 실패해도 오류 없이 이 기기에서 동작 =================
            ctx, page, api = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows(), fail=True), tag="H:")
            onboard(page, "커피한잔")
            goto_group(page)
            th = page.evaluate(TEAM_JS)
            check("H1 서버 연결 실패 — 안내 한 줄 · 빈 상태 그대로 · 가로 넘침 0",
                  th["offline"] == "지금은 서버에 연결하지 못해 이 기기에만 표시되고 있어요." and th["title"] == "6:50 테이블 · 0명 착석" and th["sw"] <= 360,
                  [th["offline"], th["title"], th["sw"]])
            # 내 인증(로컬)이 있으면 오프라인에서도 카드·리액션·한마디가 로컬로 동작
            page.evaluate(r"""() => {
              const wt = { checkins: [{ id: 'lwoff1', group_key: 'wake-650', nickname: '용기있는 새싹 12', message: '기상 인증 · 06:47 · 커피한잔', cheers: 0, days: 1, streak: 1, created_at: '2026-12-27T06:47:00+09:00', date: '2026-12-27', mine: true, method: 'photo', reward: '커피한잔', taken_at: '2026-12-27T06:47:00+09:00', target: '6:50', level: 1 }], likes: {}, reacts: {} };
              localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(wt));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(300)
            goto_group(page)
            page.locator('.cafe-card[data-team-id="lwoff1"] .cafe-react[data-kind="good"]').click()
            page.wait_for_timeout(260)
            page.fill("#teamSay-lwoff1", "혼자서도 굿모닝")
            page.locator('.cafe-card[data-team-id="lwoff1"] .cafe-say-btn').click()
            page.wait_for_timeout(360)
            th2 = page.evaluate(TEAM_JS)
            hc = th2["cards"][0] if th2["cards"] else None
            check("H2 오프라인에서도 내 카드 표시(일러스트 폴백) · ☕ 굿모닝 토글 · 한마디 로컬 저장 — 오류 없음",
                  hc is not None and hc["reward"] == "커피한잔" and hc["hasIllus"] and hc["reacts"][0]["on"] and hc["reacts"][0]["num"] == "1"
                  and any("혼자서도 굿모닝" in x for x in hc["says"]),
                  [hc["reward"] if hc else None, hc["reacts"][0] if hc else None, hc["says"] if hc else None])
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
