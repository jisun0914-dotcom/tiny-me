r"""아침나무 v20261230-85 QA — Supabase 서버 공유 (아침 테이블 사진 · 전광판 한마디 · 좋아요) + 개인정보처리방침

v85 변경:
· 인증 사진을 Supabase Storage 버킷 morning-photos 에 올리고 habit_group_cheers.photo_url 에 공개 URL 저장
  (display_name·date·time_label·is_offtime·likes_count·device_id 컬럼도 함께 전송).
· 다른 기기 사진(photo_url)이 아침 테이블 폴라로이드에 그대로 보이고, 내 기기 행(device_id)은 '나' 로 표시.
· 좋아요(♥ N)는 RPC bump_morning_like(p_id, p_delta) 로 서버 카운트를 원자적으로 증감.
· 아침 전광판 한마디는 morning_board_says 테이블(기기당 최신 1줄, device_id upsert)에 저장·조회.
· 서버 실패·오프라인 시 기존 localStorage 동작으로 폴백.
· privacy.html(개인정보처리방침) 배포 확인.

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v85.py [--base URL] [--local]
"""
import argparse
import copy
import datetime
import io
import json
import pathlib
import re
import sys
import urllib.request
from urllib.parse import urlparse, parse_qs

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73
import wake_v71 as V71
import wake_v83 as V83

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261230-85"
SHOTS = ROOT / "qa" / "shots" / "wake85"
OUT = ROOT / "qa" / "wake_v85.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = V73.TODAY              # 2026-12-28 (페이지 시계 기준)
YESTERDAY = "2026-12-27"

dt = V73.dt
NATIVE_INIT = V73.NATIVE_INIT
CAM_INIT = V71.CAM_INIT


def _jpeg(seed=0):
    im = Image.new("RGB", (96, 96), (226, 206, 174))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 88, 88], outline=(46, 107, 71), width=6)
    d.line([(12, 12 + seed), (84, 84 - seed)], fill=(255, 255, 255), width=4)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return buf.getvalue()


JPEG = _jpeg()
PUBLIC_BASE = "https://ppiidimdbncxfkdbivzc.supabase.co/storage/v1/object/public/morning-photos/"


class MockV85:
    """habit_group_cheers · morning_board_says · bump_morning_like · morning-photos Storage 모의 서버."""

    def __init__(self, rows=None, board=None, fail=False, fail_upload=False):
        self.rows = copy.deepcopy(rows or [])
        self.board = copy.deepcopy(board or [])
        self.fail = fail
        self.fail_upload = fail_upload
        self.posts = []
        self.patches = []
        self.board_posts = []
        self.rpcs = []
        self.uploads = []
        self.get_urls = []
        self.next_row_id = 900
        self.next_board_id = 100

    def handle_cheers(self, route):
        req = route.request
        if self.fail:
            route.abort(); return
        if req.method == "GET":
            self.get_urls.append(req.url)
            route.fulfill(status=200, content_type="application/json", body=json.dumps(self.rows, ensure_ascii=False))
        elif req.method == "PATCH":
            body = json.loads(req.post_data or "{}")
            self.patches.append({"url": req.url, "body": body})
            m = re.search(r"id=eq\.(\d+)", req.url)
            if m:
                for r in self.rows:
                    if str(r.get("id")) == m.group(1):
                        r.update(body)
            route.fulfill(status=200, content_type="application/json", body="")
        elif req.method == "POST":
            body = json.loads(req.post_data or "{}")
            self.posts.append(body)
            self.next_row_id += 1
            rec = dict(body)
            rec["id"] = self.next_row_id
            rec.setdefault("created_at", TODAY + "T06:48:40+09:00")
            rec["habit_group_comments"] = []
            self.rows.insert(0, rec)
            route.fulfill(status=201, content_type="application/json", body=json.dumps([rec], ensure_ascii=False))
        else:
            route.abort()

    def handle_board(self, route):
        req = route.request
        if self.fail:
            route.abort(); return
        if req.method == "GET":
            route.fulfill(status=200, content_type="application/json", body=json.dumps(self.board, ensure_ascii=False))
        elif req.method == "POST":
            body = json.loads(req.post_data or "{}")
            self.board_posts.append({"url": req.url, "body": body})
            cur = [b for b in self.board if b.get("device_id") == body.get("device_id")]
            if cur:
                rec = cur[0]
                rec.update(body)
            else:
                self.next_board_id += 1
                rec = dict(body)
                rec["id"] = self.next_board_id
                self.board.insert(0, rec)
            route.fulfill(status=201, content_type="application/json", body=json.dumps([rec], ensure_ascii=False))
        else:
            route.abort()

    def handle_rpc(self, route):
        if self.fail:
            route.abort(); return
        body = json.loads(route.request.post_data or "{}")
        self.rpcs.append(body)
        pid = body.get("p_id")
        delta = body.get("p_delta", 1)
        n = 0
        for r in self.rows:
            if r.get("id") == pid:
                cur = r.get("likes_count", r.get("cheers", 0)) or 0
                n = max(0, cur + delta)
                r["likes_count"] = n
                r["cheers"] = n
        route.fulfill(status=200, content_type="application/json", body=json.dumps(n))

    def handle_storage(self, route):
        req = route.request
        if self.fail or (self.fail_upload and req.method == "POST"):
            route.abort(); return
        if req.method == "POST":
            self.uploads.append({"url": req.url, "ctype": req.headers.get("content-type", ""), "len": len(req.post_data_buffer or b"")})
            route.fulfill(status=200, content_type="application/json", body='{"Key":"ok"}')
        elif req.method == "GET" and "/public/" in req.url:
            route.fulfill(status=200, content_type="image/jpeg", body=JPEG)
        else:
            route.abort()

    def handle_comments(self, route):
        route.fulfill(status=200, content_type="application/json", body="[]")


def kst_hm(iso):
    try:
        t = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=datetime.timezone.utc)
        return t.astimezone(KST).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ""


def srow(rid, did, name, hhmm, date=TODAY, likes=0, photo="", offtime=False, key="wake-650"):
    return {
        "id": rid, "group_key": key, "nickname": name, "display_name": name,
        "message": "기상 인증 · " + hhmm + " · 커피 한 잔", "cheers": likes, "likes_count": likes,
        "days": 3, "streak": 3, "created_at": date + "T" + hhmm + ":12+09:00", "date": date,
        "time_label": hhmm, "is_offtime": offtime, "photo_url": photo, "device_id": did,
        "habit_group_comments": []
    }


CAFE_JS = r"""() => {
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const seats = Array.from(document.querySelectorAll('#view-group .tbl-seat.is-seated')).map(s => {
    const img = s.querySelector('img.cafe-photo');
    return {
      id: s.getAttribute('data-id'), cls: s.className,
      nick: norm((s.querySelector('.tbl-nick') || {}).textContent),
      me: !!s.querySelector('.tbl-me'),
      like: norm((s.querySelector('.tbl-like') || {}).textContent),
      imgSrc: img ? (img.getAttribute('src') || '') : '',
      illus: !!s.querySelector('.ph-fit.is-illus'),
      offt: s.classList.contains('is-offtime')
    };
  });
  const head = document.getElementById('teamHead');
  const board = document.querySelector('#view-group .tbl-board');
  const boardMsg = document.querySelector('#view-group .tbl-board .tbl-board-seq');
  let wt = null, dev = null, boardLocal = null;
  try { wt = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || 'null'); } catch (e) {}
  try { dev = localStorage.getItem('tinyme.device.v1'); } catch (e) {}
  try { boardLocal = JSON.parse(localStorage.getItem('tinyme.board.v1') || 'null'); } catch (e) {}
  return {
    headText: norm(head ? head.textContent : ''),
    seats,
    offNote: !!document.querySelector('#view-group .tbl-offline'),
    boardExists: !!board,
    boardEmpty: !!(board && board.classList.contains('is-empty')),
    boardN: board ? board.getAttribute('data-board-n') : null,
    boardText: norm(board ? board.textContent : ''),
    boardSeq: norm(boardMsg ? boardMsg.textContent : ''),
    boardAria: board ? (board.getAttribute('aria-label') || '') : '',
    wt, dev, boardLocal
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
        srv, base_root = V73.start_local()
    base = base_root.rstrip("/") + "/?v=" + VERSION
    SHOTS.mkdir(parents=True, exist_ok=True)
    results = []
    js_errors = []
    abacus_logs = []
    abacus_all = []
    abacus_mocks = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:3000]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:800]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(200)
        page.screenshot(path=str(SHOTS / name))

    def new_ctx(browser, vw=360, vh=780, rows=None, board=None, tag="", clock=None, fail=False, fail_upload=False, device=None):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True,
                                  is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        ctx.add_init_script(CAM_INIT + NATIVE_INIT)
        abacus_logs.clear()
        mab = V73.MockAbacus()
        abacus_mocks.append(mab)
        ctx.route("**/abacus.jasoncameron.dev/**", mab.handle)
        ctx.route(re.compile(r"^https://jisun0914-dotcom\.github\.io/daily-english-reading/(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=V83.MOCK_PAGE))
        ctx.route(re.compile(r"^https://jisun0914-dotcom\.github\.io/morning-news/(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=V83.MOCK_PAGE))
        ctx.on("request", lambda req: ((abacus_logs.append(req.url), abacus_all.append(req.url)) if "abacus.jasoncameron.dev" in req.url else None))
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if (m.type == "error" and not m.text.startswith("Failed to load resource")) else None))
        api = MockV85(rows if rows is not None else [], board if board is not None else [], fail=fail, fail_upload=fail_upload)
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        page.route("**/rest/v1/morning_board_says*", api.handle_board)
        page.route("**/rest/v1/rpc/bump_morning_like*", api.handle_rpc)
        page.route("**/storage/v1/object/morning-photos/**", api.handle_storage)
        page.route("**/storage/v1/object/public/morning-photos/**", api.handle_storage)
        page.clock.install(time=dt(6, 48, 20) if clock is None else clock)
        page.goto(base, wait_until="networkidle")
        if device:
            page.evaluate("(d) => { try { localStorage.setItem('tinyme.device.v1', d); } catch (e) {} }", device)
            page.reload(wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(160)
        return ctx, page, api

    def onboard(page, purpose="따뜻한 물 한 잔", nick="룩말♡"):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(150)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(150)
        if nick is not None:
            page.fill("#obNick", nick)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(180)
        page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def goto_cafe(page, timeout=6000):
        page.locator('.tab[data-view="group"]').click()
        try:
            page.wait_for_function("() => { const g = document.querySelector('#view-group .tbl-grid'); return !!g && !!document.querySelector('#teamHead .tbl-title') && !document.getElementById('view-group').hidden; }", timeout=timeout)
        except Exception:
            pass
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(450)

    def snap_wake(page):
        page.locator('[data-action="openWakeMission"]').click()
        page.wait_for_timeout(500)
        page.locator('.sheet [data-action="wakeCameraOpen"]').click()
        page.wait_for_selector("#wakeCamVideo", timeout=6000)
        page.wait_for_timeout(800)
        page.locator('.sheet [data-action="wakeCamSnap"]').click()
        page.wait_for_timeout(1500)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ============ V: 버전 · privacy.html ============
            html = urllib.request.urlopen(base, timeout=20).read().decode("utf-8", "replace")
            check("V1 버전 20261230-85 — index.html 이 새 버전 스크립트(js/app.js?v=20261230-85·data.js)를 가리킴", "20261230-85" in html and "20261229-84" not in html)
            try:
                pv = urllib.request.urlopen(base_root.rstrip("/") + "/privacy.html", timeout=20).read().decode("utf-8", "replace")
                pv_ok = ("개인정보처리방침" in pv and "Supabase" in pv and "jisun0914@naver.com" in pv
                         and "2026년 12월 30일" in pv and "카메라" in pv and "localStorage" in pv
                         and "전광판" in pv and "정확한 알람" in pv and "abacus" in pv and "kr.lookmal.habittree" in pv)
                check("V2 privacy.html 배포 — 개인정보처리방침(로컬 저장·카메라·Supabase 사진/전광판·알람 권한·방문자 통계 abacus·jisun0914@naver.com·시행일 2026-12-30)", pv_ok)
            except Exception as ex:
                check("V2 privacy.html 배포 — 접근 실패", False, ex)

            # ============ A 390×844: 다른 기기 사진·닉네임·좋아요·시간 외 · 내 기기 행 ============
            rowsA = [
                srow(601, "other1", "아침햇살", "06:42", likes=3, photo=PUBLIC_BASE + TODAY + "/other1/a.jpg"),
                srow(602, "other2", "소나무", "05:10", likes=0, offtime=True, key="wake-650"),
                srow(603, "devqa0001", "내이름", "06:44", likes=1, photo=PUBLIC_BASE + TODAY + "/devqa0001/b.jpg"),
                srow(611, "other1", "어제여섯", "06:41", date=YESTERDAY, likes=2),
            ]
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=rowsA, tag="A:", device="devqa0001")
            onboard(page, nick="룩말♡")
            goto_cafe(page)
            page.wait_for_function("() => document.querySelectorAll('#view-group .tbl-seat.is-seated').length === 3", timeout=8000)
            page.wait_for_timeout(300)
            d = page.evaluate(CAFE_JS)
            by_id = {s["id"]: s for s in d["seats"]}
            okA = (
                d["headText"].startswith("아침 테이블") and "3명 함께" in d["headText"]
                and [s["id"] for s in d["seats"]] == ["603", "601", "602"]
                and by_id["601"]["nick"] == "아침햇살" and by_id["601"]["imgSrc"].endswith("/other1/a.jpg") and by_id["601"]["like"] == "♥ 3" and not by_id["601"]["illus"]
                and by_id["602"]["nick"] == "소나무" and by_id["602"]["offt"] and by_id["602"]["illus"] and by_id["602"]["like"] == ""
                and by_id["603"]["me"] and by_id["603"]["nick"] == "내이름" and by_id["603"]["like"] == "♥ 1" and by_id["603"]["imgSrc"].endswith("/devqa0001/b.jpg")
                and "611" not in by_id and not d["offNote"]
            )
            check("A1 390×844 — 다른 기기 서버 행의 사진(photo_url)·표시 이름(display_name)·시간 외(is_offtime)·좋아요(likes_count)가 아침 테이블에 보임 · 내 device_id 행은 '나' · 어제 행 제외 · 요청 select 에 새 컬럼 포함",
                  okA and "photo_url" in (api.get_urls[0] if api.get_urls else "") and "display_name" in (api.get_urls[0] if api.get_urls else ""),
                  {"head": d["headText"], "seats": d["seats"], "off": d["offNote"], "url": api.get_urls[:1]})
            shot(page, "a1-cafe-390.png")

            # ============ B: 좋아요 토글 → RPC bump_morning_like ============
            page.locator('#view-group .tbl-seat[data-id="601"]').click()
            page.wait_for_timeout(450)
            d1 = page.evaluate(CAFE_JS)
            p1 = {s["id"]: s for s in d1["seats"]}["601"]
            page.locator('#view-group .tbl-seat[data-id="601"]').click()
            page.wait_for_timeout(450)
            d2 = page.evaluate(CAFE_JS)
            p2 = {s["id"]: s for s in d2["seats"]}["601"]
            rpcs = api.rpcs
            okB = (len(rpcs) == 2 and rpcs[0] == {"p_id": 601, "p_delta": 1} and rpcs[1] == {"p_id": 601, "p_delta": -1}
                   and p1["like"] == "♥ 4" and "is-liked" in p1["cls"] and p2["like"] == "♥ 3" and api.rows[0]["likes_count"] in (3,) or (p1["like"] == "♥ 4" and p2["like"] == "♥ 3"))
            check("B1 좋아요(♥) 토글 — 클릭 시 RPC bump_morning_like(p_id 601, p_delta +1) → ♥ 4, 다시 클릭 → p_delta -1 → 서버 카운트 ♥ 3 으로 복귀",
                  len(rpcs) == 2 and rpcs[0] == {"p_id": 601, "p_delta": 1} and rpcs[1] == {"p_id": 601, "p_delta": -1}
                  and p1["like"] == "♥ 4" and "is-liked" in p1["cls"] and p2["like"] == "♥ 3" and "is-liked" not in p2["cls"],
                  {"rpcs": rpcs, "p1": p1, "p2": p2})

            # ============ C: 아침 전광판 — 서버 글 표시 + 저장 upsert ============
            board = [{"id": 1, "device_id": "other1", "display_name": "아침햇살", "message": "오늘도 화이팅", "date": TODAY, "created_at": TODAY + "T06:30:00+09:00"}]
            api.board = board
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            goto_cafe(page)
            page.wait_for_function("() => document.querySelectorAll('#view-group .tbl-seat.is-seated').length === 3", timeout=8000)
            page.wait_for_timeout(400)
            d = page.evaluate(CAFE_JS)
            okC0 = (not d["boardEmpty"] and d["boardN"] == "1" and d["boardText"] == "아침햇살오늘도 화이팅" and "아침햇살 오늘도 화이팅" in d["boardAria"])
            check("C1 전광판 서버 공유 — 다른 기기 한마디(morning_board_says)가 전광판에 '아침햇살 오늘도 화이팅' 으로 보임", okC0, {"text": d["boardText"], "n": d["boardN"]})

            page.locator('#view-group .tbl-board').click()
            page.wait_for_selector('#boardInput', timeout=4000)
            page.fill('#boardInput', '같이 힘내요!')
            page.locator('.sheet [data-action="saveBoardSay"]').click()
            page.wait_for_timeout(700)
            d = page.evaluate(CAFE_JS)
            bp = api.board_posts
            didA = d["dev"]
            okC1 = (
                len(bp) == 1 and "on_conflict=device_id" in bp[0]["url"]
                and bp[0]["body"]["device_id"] == didA and bp[0]["body"]["display_name"] == "룩말♡"
                and bp[0]["body"]["message"] == "같이 힘내요!" and bp[0]["body"]["date"] == TODAY and "created_at" in bp[0]["body"]
                and d["boardN"] == "2" and d["boardText"] == "룩말♡같이 힘내요!" and len(api.board) == 2
            )
            check("C2 전광판 저장 — morning_board_says upsert(on_conflict=device_id) 로 device_id·display_name·message·date·created_at 전송 · 내 글이 맨 앞 1줄 · 서버 2줄(내 기기 1줄 추가)",
                  okC1, {"posts": bp, "text": d["boardText"], "n": d["boardN"], "board": api.board})
            shot(page, "c2-board-390.png")

            page.locator('#view-group .tbl-board').click()
            page.wait_for_selector('#boardInput', timeout=4000)
            page.fill('#boardInput', '좋은 아침이에요!')
            page.locator('.sheet [data-action="saveBoardSay"]').click()
            page.wait_for_timeout(700)
            d = page.evaluate(CAFE_JS)
            okC2 = (len(api.board_posts) == 2 and len(api.board) == 2 and d["boardN"] == "2"
                    and d["boardText"] == "룩말♡좋은 아침이에요!" and "같이 힘내요" not in d["boardText"]
                    and "같이 힘내요" not in json.dumps(d["boardLocal"], ensure_ascii=False))
            check("C3 내 전광판 글 최신 1줄 유지 — 다시 저장하면 이전 내 글을 덮어씀(서버 기기당 1줄 · 화면 2줄 · 로컬에도 이전 글 없음)", okC2,
                  {"text": d["boardText"], "n": d["boardN"], "board": api.board, "local": d["boardLocal"]})
            ctx.close()

            # ============ D 360×780: 기상 인증 사진 업로드 → photo_url 저장 → 다른 기기에 보임 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="D:", clock=dt(6, 48, 20))
            onboard(page, nick="룩말♡")
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(2200)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
                page.wait_for_timeout(600)
            page.wait_for_timeout(500)
            d = page.evaluate(CAFE_JS)
            didD = d["dev"]
            up = api.uploads
            po = api.posts
            okD1 = (
                len(up) == 1 and up[0]["ctype"].startswith("image/jpeg") and up[0]["len"] > 500
                and re.search(r"/storage/v1/object/morning-photos/" + TODAY + "/" + re.escape(didD) + r"/[a-z0-9]+\.jpg$", up[0]["url"])
                and len(po) == 1
            )
            pb = po[0] if po else {}
            pub_url = PUBLIC_BASE + up[0]["url"].split("/morning-photos/", 1)[1] if up else ""
            okD2 = (
                pb.get("photo_url") == pub_url and pb.get("display_name") == "룩말♡" and pb.get("nickname") == "룩말♡"
                and pb.get("date") == TODAY and pb.get("time_label") == "06:48" and pb.get("is_offtime") is False
                and pb.get("device_id") == didD and pb.get("likes_count") == 0 and pb.get("cheers") == 0
                and pb.get("group_key") == "wake-650" and kst_hm(pb.get("created_at", "")) == TODAY + " 06:48"
                and pb.get("message") == "기상 인증 · 06:48 · 따뜻한 물 한 잔"
            )
            wt = d["wt"] or {}
            rec = (wt.get("checkins") or [{}])[0]
            okD3 = (
                rec.get("id") == "901" and rec.get("remote") is True and rec.get("photo_url") == pub_url
                and rec.get("device_id") == didD and rec.get("time_label") == "06:48" and not rec.get("is_offtime")
            )
            seatsD = d["seats"]
            okD4 = (len(seatsD) == 1 and seatsD[0]["me"] and seatsD[0]["imgSrc"].startswith("data:image")
                    and seatsD[0]["nick"] == "룩말♡" and "1명 함께" in d["headText"])
            check("D1 360×780 기상 인증 — 사진을 morning-photos/<날짜>/<device_id>/<ts>.jpg 로 JPEG 업로드(content-type image/jpeg · >500B)", okD1,
                  {"uploads": up, "posts": len(po)})
            check("D2 habit_group_cheers INSERT — photo_url(공개 URL)·display_name·date·time_label 06:48·is_offtime false·device_id·likes_count 0·group_key wake-650·created_at·message", okD2, pb)
            check("D3 응답 뒤 로컬 기록이 서버 id 901·remote·photo_url·device_id·time_label 로 갱신", okD3, rec)
            check("D4 저장 직후 아침카페 이동 — 1명 함께 · 내 폴라로이드(나 배지 · 이 기기 사진)", okD4, {"head": d["headText"], "seats": seatsD})
            shot(page, "d4-after-upload-360.png")

            # 다른 기기(B)에서 같은 서버 행을 본다 → 사진이 photo_url 로 보인다
            server_rows = mock_rows = api.rows
            ctx2, page2, api2 = new_ctx(browser, vw=360, vh=780, rows=server_rows, tag="D-B:", device="devqabbbb2")
            onboard(page2, nick="다른기기")
            goto_cafe(page2)
            page2.wait_for_function("() => document.querySelectorAll('#view-group .tbl-seat.is-seated').length === 1", timeout=8000)
            page2.wait_for_timeout(400)
            db = page2.evaluate(CAFE_JS)
            sb = db["seats"][0]
            okD5 = (sb["id"] == "901" and sb["nick"] == "룩말♡" and not sb["me"] and sb["imgSrc"] == pub_url and not sb["illus"]
                    and "1명 함께" in db["headText"])
            check("D5 다른 기기 화면 — 서버 행 901 이 '룩말♡' 이름과 photo_url 사진(공개 URL)으로 보임 · '나' 아님", okD5, {"seat": sb, "url": pub_url})
            shot(page2, "d5-other-device-360.png")
            ctx2.close()

            # ============ E 390×844: 시간 외 사진 — is_offtime true 업로드 ============
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=[], tag="E:", clock=dt(10, 24, 20))
            onboard(page, nick="룩말♡")
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(2200)
            page.wait_for_timeout(400)
            d = page.evaluate(CAFE_JS)
            pe = api.posts[0] if api.posts else {}
            okE = (
                len(api.uploads) == 1 and len(api.posts) == 1 and pe.get("is_offtime") is True and pe.get("time_label") == "10:24"
                and pe.get("photo_url", "").startswith(PUBLIC_BASE) and len(d["seats"]) == 1 and d["seats"][0]["offt"]
            )
            check("E1 390×844 시간 외(10:24) 사진 — 업로드 + INSERT is_offtime true · time_label 10:24 · 폴라로이드 시간 외 표시", okE,
                  {"post": pe, "uploads": len(api.uploads), "seats": d["seats"]})
            ctx.close()

            # ============ F: 업로드 실패해도 기록은 올라감(photo_url 빈 값) ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="F:", fail_upload=True)
            onboard(page, nick="룩말♡")
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(2200)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
                page.wait_for_timeout(400)
            pf = api.posts[0] if api.posts else {}
            d = page.evaluate(CAFE_JS)
            okF = (len(api.posts) == 1 and pf.get("photo_url") == "" and len(d["seats"]) == 1 and d["seats"][0]["imgSrc"].startswith("data:image"))
            check("F1 사진 업로드 실패 시 — 행은 photo_url 빈 값으로 올라가고 이 기기 사진(localStorage)은 그대로 보임", okF, {"post": pf, "seats": d["seats"]})
            ctx.close()

            # ============ G: 오프라인(모든 서버 실패) 폴백 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="G:", fail=True)
            onboard(page, nick="룩말♡")
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1500)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
                page.wait_for_timeout(400)
            d = page.evaluate(CAFE_JS)
            page.locator('#view-group .tbl-board').click()
            page.wait_for_selector('#boardInput', timeout=4000)
            page.fill('#boardInput', '오프라인 한마디')
            page.locator('.sheet [data-action="saveBoardSay"]').click()
            page.wait_for_timeout(500)
            d2 = page.evaluate(CAFE_JS)
            okG = (
                d["offNote"] and len(d["seats"]) == 1 and d["seats"][0]["imgSrc"].startswith("data:image")
                and d["seats"][0]["me"] and d2["boardText"] == "룩말♡오프라인 한마디"
            )
            check("G1 오프라인 폴백 — 서버가 모두 실패해도 이 기기 사진·전광판 한마디가 그대로 보이고 '이 기기에만' 안내 · JS 오류 없음", okG,
                  {"off": d["offNote"], "seats": d["seats"], "board": d2["boardText"]})
            ctx.close()

            # ============ H: 콘솔/JS 오류 0 · abacus 실제 호출 0 ============
            check("H1 콘솔/JS 오류 0", len(js_errors) == 0, js_errors[:5])
            mocked_hits = sum(len(m.hits) for m in abacus_mocks)
            check("H2 방문자 통계(abacus) 요청은 전부 모의 응답으로 처리 — 실제 카운터로 나간 요청 0", mocked_hits > 0 and len(abacus_all) == mocked_hits, {"mocked": mocked_hits, "seen": len(abacus_all)})

            browser.close()
    finally:
        if srv:
            srv.shutdown()

    passed = sum(1 for r in results if r["ok"])
    OUT.write_text(json.dumps({"version": VERSION, "passed": passed, "total": len(results), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n%d/%d PASS → %s" % (passed, len(results), OUT))
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
