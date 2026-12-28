r"""아침나무 v20261228-70 QA (360×780 · 390×844) —
⓪ 오늘 탭 '시간 외 기상 기록' 안내 한 줄 정리
   - 제목 `시간 외 기상 기록` + 가운데 정렬된 도트 배지(21px 원 · 5px 점, 글자 '·' 숨김)
   - 설명 `도장 없이 모임 테이블에 올라갔어요` (예전 `기상 시각(6:40~7:00) 밖이라 도장은 안 찍혔지만 모임 테이블에 올렸어요.` 제거)
   - 360·390 모두 설명이 정확히 1줄(nowrap · height == line-height · 가로 넘침 0)
   - 구분선 → 제목 → 설명 → `기상 인증하기` 버튼 사이 여백 시원하게(겹침 0 · 간격 6/16/12px 이상)
   - 카드가 하단 탭바 위에 들어옴(card.bottom ≤ tabbar.top)
① 실제 카메라 시간 외(10:24) 인증 흐름으로 저장 → 카드에 새 한 줄 문구 · 토스트 기존 문구 유지 · 도장 0
② 다른 상태 회귀 없음 — 기본 오늘(기록 없음) 한 화면(360 docH ≤ 780) · 성공(done) 패널 스타일 그대로(record-panel 9/8px)
③ 기존 v69 기능 유지 — 66칸(6·30·30) · 모임 2열 큰 폴라로이드 · 전광판 테이블 안 맨 위 · 사진 cover · 4단계 온보딩 3/4 닉네임
④ 버전 20261228-70 (index.html · manifest.json · data.js · sw.js CACHE)
⑤ 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v70.py [--base URL] [--local]
"""
import argparse
import base64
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

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-70"
SHOTS = ROOT / "qa" / "shots" / "wake70"
OUT = ROOT / "qa" / "wake_v70.json"
KST = datetime.timezone(datetime.timedelta(hours=9))


def dt(h, m, s=0):
    return datetime.datetime(2026, 12, 28, h, m, s, tzinfo=KST)


def make_photo(w, h, color):
    im = Image.new("RGB", (w, h), color)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


PHOTO = make_photo(720, 1280, (42, 86, 124))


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


class MockAbacus:
    """abacus.jasoncameron.dev 모의 응답 — 실제 카운터로 절대 나가지 않게 route 로 가로채 로컬에서만 응답한다."""

    def __init__(self):
        self.values = {"visitors-total": 1234, "visitors-20261228": 56, "app-installs-total": 7}
        self.hits = []
        self.gets = []
        self.creates = []
        self.other = []

    def handle(self, route):
        p = urlparse(route.request.url)
        parts = [unquote(x) for x in p.path.strip("/").split("/")]
        if len(parts) >= 4 and parts[0] == "v2":
            ns, key, op = parts[1], parts[2], parts[3]
            if op == "hit":
                self.hits.append({"ns": ns, "key": key})
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values.get(key, 1)}))
            elif op == "get":
                self.gets.append({"ns": ns, "key": key})
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values.get(key, 1)}))
            elif op == "create":
                self.creates.append({"ns": ns, "key": key})
                route.fulfill(status=200, content_type="application/json", body='{"value":0}')
            else:
                self.other.append(route.request.url)
                route.abort()
        elif parts and parts[0] == "hit":
            self.hits.append({"ns": "", "key": parts[-1]})
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": 1}))
        elif parts and parts[0] == "get":
            key = parts[-1]
            self.gets.append({"ns": "", "key": key})
            if key in self.values:
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values[key]}))
            else:
                route.fulfill(status=404, content_type="application/json", body='{"error":"not found"}')
        elif parts and parts[0] == "create":
            self.creates.append({"ns": "", "key": parts[-1]})
            route.fulfill(status=200, content_type="application/json", body='{"value":0}')
        else:
            self.other.append(route.request.url)
            route.abort()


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

CAM_INIT = r"""
(() => {
  window.__qaCam = { calls: 0, stops: 0 };
  const md = navigator.mediaDevices;
  if (!md || typeof md.getUserMedia !== 'function') return;
  const orig = md.getUserMedia.bind(md);
  md.getUserMedia = function (c) { window.__qaCam.calls++; return orig(c); };
})();
"""

TODAY_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); const cs = getComputedStyle(el); return {
    t: Math.round(b.top * 10) / 10, b: Math.round(b.bottom * 10) / 10, l: Math.round(b.left * 10) / 10, r: Math.round(b.right * 10) / 10,
    w: Math.round(b.width * 10) / 10, h: Math.round(b.height * 10) / 10, sh: el.scrollHeight, ch: el.clientHeight, sw: el.scrollWidth, cw: el.clientWidth,
    fs: cs.fontSize, lh: cs.lineHeight, ws: cs.whiteSpace, mt: cs.marginTop, pt: cs.paddingTop, pb: cs.paddingBottom, bt: cs.borderTopWidth, ta: cs.textAlign
  }; };
  const q = document.getElementById('questCard');
  if (!q) return null;
  const rp = q.querySelector('.record-panel');
  const head = q.querySelector('.rp-head');
  const mark = q.querySelector('.rp-head .mark');
  const rpLine = q.querySelector('.rp-line');
  const sub = q.querySelector('.record-sub');
  const act = q.querySelector('.actions');
  const btn = q.querySelector('.actions .btn');
  const mk = mark ? getComputedStyle(mark, '::before') : null;
  const cells = Array.from(q.querySelectorAll('.wc-cell'));
  const rpcs = rp ? getComputedStyle(rp) : null;
  return {
    card: rec(q), rp: rec(rp), head: rec(head), mark: rec(mark), sub: rec(sub), act: rec(act), btn: rec(btn),
    rpBelowTab: Math.round(document.getElementById('tabbar').getBoundingClientRect().top * 10) / 10,
    rpOff: !!(rp && rp.classList.contains('is-offtime')),
    rpCleared: !!(rp && rp.classList.contains('is-cleared')),
    rpIsMissed: !!(rp && rp.classList.contains('is-missed')),
    rpHeadTxt: head ? head.textContent.replace(/\s+/g, ' ').trim() : null,
    rpLineTxt: rpLine ? rpLine.textContent.trim() : null,
    markTxt: mark ? mark.textContent : null,
    markCss: mark ? { bg: getComputedStyle(mark).backgroundColor, fs: getComputedStyle(mark).fontSize, pos: getComputedStyle(mark).position, w: getComputedStyle(mark).width, h: getComputedStyle(mark).height } : null,
    dot: mk ? { content: mk.content, w: mk.width, h: mk.height, bg: mk.backgroundColor, radius: mk.borderRadius, left: mk.left, top: mk.top, pos: mk.position, ml: mk.marginLeft, mt: mk.marginTop } : null,
    subTxt: sub ? sub.textContent : null,
    subLines: sub ? +(sub.getBoundingClientRect().height / parseFloat(getComputedStyle(sub).lineHeight)).toFixed(2) : 0,
    rpGap: rpcs ? rpcs.rowGap : null, rpMt: rpcs ? rpcs.marginTop : null, rpPt: rpcs ? rpcs.paddingTop : null, rpBorderTop: rpcs ? rpcs.borderTopWidth : null,
    cardPad: q ? getComputedStyle(q).padding : null,
    cardTxt: q.textContent.replace(/\s+/g, ' ').trim(),
    cells: cells.length, done: cells.filter(c => c.classList.contains('is-done')).length,
    groups: Array.from(q.querySelectorAll('.wc-grp')).map(g => g.children.length),
    actions: Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    toast: document.getElementById('toast') ? document.getElementById('toast').textContent.trim() : '',
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    tabbar: rec(document.getElementById('tabbar')),
    brandDisplay: getComputedStyle(document.querySelector('.brand')).display
  };
}"""

GROUP_JS = r"""() => {
  const table = document.querySelector('.tbl-table');
  const board = document.querySelector('.tbl-board');
  const grid = document.querySelector('.tbl-grid');
  const polas = Array.from(document.querySelectorAll('.tbl-pola'));
  const shots = Array.from(document.querySelectorAll('.tbl-shot'));
  return {
    view: (() => { const sec = document.getElementById('view-group'); return sec && !sec.hidden ? 'group' : 'today'; })(),
    hasTable: !!table, hasBoard: !!board, hasGrid: !!grid,
    boardInTable: !!(table && board && table.contains(board)),
    boardFirst: !!(table && board && table.firstElementChild === board),
    polaCount: polas.length,
    gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null,
    coverOk: shots.length > 0 && shots.every(s => { const im = s.querySelector('img'); if (!im) return true; const cs = getComputedStyle(im); const a = im.getBoundingClientRect(), b = s.getBoundingClientRect(); return cs.objectFit === 'cover' && Math.abs(a.width - b.width) <= 1 && Math.abs(a.height - b.height) <= 1; }),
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
    results = []
    js_errors = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:500]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:300]) if detail != "" and not ok else ""))

    def shot(page, name, full=False):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(320)
        page.screenshot(path=str(SHOTS / name), full_page=full)

    def intersects(a, b):
        return bool(a and b and not (a["r"] <= b["l"] or a["l"] >= b["r"] or a["b"] <= b["t"] or a["t"] >= b["b"]))

    def new_ctx(browser, clock, vw=360, vh=780, tag="", init_script=None, abacus=None):
        kw = dict(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True,
                  locale="ko-KR", timezone_id="Asia/Seoul")
        ctx = browser.new_context(**kw)
        ctx.add_init_script(init_script or NATIVE_INIT)
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if m.type == "error" else None))
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", lambda r: r.fulfill(status=200, content_type="application/json", body="[]"))
        page.route("**/rest/v1/habit_group_comments*", lambda r: r.fulfill(status=200, content_type="application/json", body="[]"))
        if abacus is None:
            abacus = MockAbacus()
        page.route("**/abacus.jasoncameron.dev/**", abacus.handle)
        page.clock.install(time=clock)
        page.goto(base, wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(220)
        return ctx, page, abacus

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

    def seed_log(page, data):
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

    OFFTIME_LOG = {"status": "offtime", "met": False, "minutes": 0, "photoAt": "2026-12-28T10:24:00+09:00", "photo": PHOTO}
    NEW_SUB = "도장 없이 모임 테이블에 올라갔어요"
    OLD_FRAG = "밖이라 도장은 안 찍혔지만"

    def layout_ok(d, vw):
        """시간 외 패널 — 한 줄 · 겹침 0 · 여백 정돈 · 카드가 탭바 위."""
        if not d or not d["rp"] or not d["sub"] or not d["act"] or not d["btn"] or not d["head"]:
            return False, "missing element"
        sub, rp, head, act, btn, card = d["sub"], d["rp"], d["head"], d["act"], d["btn"], d["card"]
        pad_r = float(d["cardPad"].split()[1].replace("px", ""))
        gap_head_sub = round(sub["t"] - head["b"], 1)
        gap_sub_btn = round(btn["t"] - sub["b"], 1)
        gap_div_head = round(head["t"] - rp["t"], 1)
        gap_rp_act = round(act["t"] - rp["b"], 1)
        ok = (d["rpOff"] and d["rpLineTxt"] == "시간 외 기상 기록" and d["subTxt"] == NEW_SUB
              and OLD_FRAG not in d["cardTxt"] and "올렸어요" not in d["cardTxt"]
              and sub["ws"] == "nowrap" and d["subLines"] == 1.0
              and sub["h"] <= float(sub["lh"].replace("px", "")) + 0.6 and sub["sw"] <= sub["cw"] + 0.5
              and sub["r"] <= card["r"] - pad_r + 0.5 and sub["l"] >= card["l"] + pad_r - 0.5
              and not intersects(head, sub) and not intersects(sub, act) and not intersects(sub, btn) and not intersects(rp, act)
              and gap_head_sub >= 6 and gap_sub_btn >= 15 and gap_div_head >= 12 and gap_rp_act == gap_sub_btn
              and d["rpBorderTop"] == "1px" and d["rpPt"] == "12px" and d["rpMt"] == "13px" and d["rpGap"] == "7px"
              and d["act"]["mt"] == "16px"
              and card["b"] <= d["rpBelowTab"] + 0.5 and d["sw"] <= vw
              and d["actions"] == ["기상 인증하기"])
        return ok, {"gap_div_head": gap_div_head, "gap_head_sub": gap_head_sub, "gap_sub_btn": gap_sub_btn, "gap_rp_act": gap_rp_act,
                    "subLines": d["subLines"], "sub": sub, "card_b": card["b"], "tabTop": d["rpBelowTab"], "sw": d["sw"]}

    def dot_ok(d):
        m, dot = d.get("markCss"), d.get("dot")
        return bool(m and dot and m["bg"] == "rgb(246, 231, 190)" and m["fs"] == "0px" and m["pos"] == "relative"
                    and m["w"] == "21px" and m["h"] == "21px"
                    and dot["content"] not in ("none", "normal", "") and dot["w"] == "5px" and dot["h"] == "5px"
                    and dot["radius"] == "50%" and dot["pos"] == "absolute"
                    and dot["left"] in ("50%", "10.5px") and dot["top"] in ("50%", "10.5px")
                    and dot["ml"] == "-2.5px" and dot["mt"] == "-2.5px"
                    and dot["bg"] == "rgb(166, 124, 36)")

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 360×780 — 시간 외 기록 카드 =================
            ctx, page, ab = new_ctx(browser, dt(10, 24, 20), tag="A:")
            onboard(page)
            d0 = page.evaluate(TODAY_JS)
            check("A1 360 기본 오늘(기록 없음) 유지 — 66칸(6·30·30) · '기상 인증하기' 하나 · record-panel 없음 · 한 화면(docH ≤ 780) · 상단 '아침나무' · 가로 넘침 0",
                  d0 and not d0["rp"] and d0["cells"] == 66 and d0["groups"] == [6, 30, 30] and d0["actions"] == ["기상 인증하기"]
                  and d0["docH"] <= 780 and d0["brandDisplay"] == "flex" and d0["sw"] <= 360,
                  [d0 and d0["cells"], d0 and d0["docH"], d0 and d0["actions"]])

            seed_log(page, OFFTIME_LOG)
            d = page.evaluate(TODAY_JS)
            ok, det = layout_ok(d, 360)
            check("A2 360 시간 외 카드 — 제목 '시간 외 기상 기록' · 설명 정확히 '도장 없이 모임 테이블에 올라갔어요' · 예전 긴 문구/외톨이 '올렸어요' 없음 · 도장 0 · '기상 인증하기' 유지",
                  ok and d["done"] == 0 and d["head"]["h"] == 24 and "0 / 66일" in d["cardTxt"],
                  [det, d["subTxt"], d["head"]["h"]])
            check("A3 360 설명 한 줄 — white-space nowrap · height == line-height(17.4px) · 줄 수 1.0 · scrollWidth ≤ clientWidth · 카드 안쪽 폭 안(넘침 0)",
                  d["sub"]["ws"] == "nowrap" and d["subLines"] == 1.0 and abs(d["sub"]["h"] - 17.4) <= 0.5
                  and d["sub"]["sw"] <= d["sub"]["cw"] + 0.5
                  and d["sub"]["l"] >= d["card"]["l"] + 16 - 0.5 and d["sub"]["r"] <= d["card"]["r"] - 16 + 0.5,
                  [d["sub"], d["card"]])
            check("A4 360 여백·구분선 정돈 — 구분선→제목 12px(padding-top) · 제목→설명 7px · 설명→버튼 16px · 겹침 0 · 카드 하단 ≤ 탭바 상단",
                  ok and round(d["sub"]["t"] - d["head"]["b"], 1) == 7 and round(d["btn"]["t"] - d["sub"]["b"], 1) == 16
                  and round(d["head"]["t"] - d["rp"]["t"], 1) == 13 and d["card"]["b"] <= d["rpBelowTab"] + 0.5,
                  det)
            check("A5 360 점 배지 균형 — 21px 원(#F6E7BE) 안 가운데 정렬된 5px 도트(#A67C24 · radius 50% · absolute 50%/50% · margin −2.5px) · 글자 '·'는 font-size 0으로 숨김",
                  dot_ok(d) and d["markTxt"] == "·", [d["markCss"], d["dot"]])
            shot(page, "01-today-offtime-360.png")
            ctx.close()

            # ================= B. 390×844 — 시간 외 기록 카드 =================
            ctx, page, ab = new_ctx(browser, dt(10, 24, 20), vw=390, vh=844, tag="B:")
            onboard(page)
            seed_log(page, OFFTIME_LOG)
            d390 = page.evaluate(TODAY_JS)
            ok390, det390 = layout_ok(d390, 390)
            check("B1 390 시간 외 카드 — 한 줄 설명(nowrap · 17.4px) · 제목/설명/버튼 여백(13/7/16px) · 겹침 0 · 도트 배지 · 카드 하단 ≤ 탭바 상단 · 가로 넘침 0",
                  ok390 and dot_ok(d390) and abs(d390["sub"]["h"] - 17.4) <= 0.5
                  and d390["card"]["b"] <= d390["rpBelowTab"] + 0.5 and d390["sw"] <= 390,
                  det390)
            shot(page, "02-today-offtime-390.png")

            # 같은 390 컨텍스트에서 v69 모임 기능 유지 확인
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(900)
            g = page.evaluate(GROUP_JS)
            check("B2 v69 모임 기능 유지 — 2열 큰 폴라로이드(.tbl-pola 1장 이상 · grid 2트랙) · 아침 전광판 테이블 안 맨 위 · 사진 object-fit:cover 꽉 채움 · 가로 넘침 0",
                  g["view"] == "group" and g["polaCount"] >= 1 and len((g["gridCols"] or "").split()) == 2
                  and g["boardInTable"] and g["boardFirst"] and g["coverOk"] and g["sw"] <= 390,
                  g)
            ctx.close()

            # ================= C. 실제 시간 외(10:24) 카메라 인증 흐름 (360) =================
            ctx, page, ab = new_ctx(browser, dt(10, 24, 20), tag="C:", init_script=CAM_INIT + NATIVE_INIT)
            onboard(page)
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(320)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(520)
            prev = page.evaluate("""() => { const s = document.querySelector('.sheet'); return {
              note: s.querySelector('.wake-offtime-note') ? s.querySelector('.wake-offtime-note').textContent.trim() : null,
              done: s.querySelector('[data-action="wakeMissionDone"]') ? s.querySelector('[data-action="wakeMissionDone"]').textContent.trim() : null }; }""")
            check("C1 시간 밖(10:24) 미리보기 — '기상 시각(6:40~7:00) 밖이에요 · 저장하면 도장 없이 모임 테이블에 올라가요.' · 버튼 '기록 저장하기' (기존 문구 그대로)",
                  prev["note"] == "기상 시각(6:40~7:00) 밖이에요 · 저장하면 도장 없이 모임 테이블에 올라가요." and prev["done"] == "기록 저장하기", prev)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(700)
            dc = page.evaluate(TODAY_JS)
            okc, detc = layout_ok(dc, 360)
            check("C2 '기록 저장하기' 직후 오늘 카드 — 새 한 줄 문구 · 토스트 기존 문구 유지 · 도장 0 · 0 / 66일 · '기상 인증하기' 유지",
                  okc and dc["done"] == 0 and "시간 외 기상 기록" in dc["cardTxt"]
                  and dc["toast"] == "기상 시각(6:40~7:00) 밖이라 도장은 안 찍혔지만 모임 테이블에 올렸어요."
                  and dc["actions"] == ["기상 인증하기"] and dc["docH"] <= 800,
                  [detc, dc["toast"], dc["cardTxt"][-120:]])
            shot(page, "03-flow-offtime-360.png")
            ctx.close()

            # ================= D. 성공(done) 패널 회귀 없음 =================
            ctx, page, ab = new_ctx(browser, dt(6, 48, 20), tag="D:")
            onboard(page)
            seed_log(page, {"status": "done", "met": True, "minutes": 1, "photoAt": "2026-12-28T06:48:00+09:00", "photo": ""})
            dd = page.evaluate(TODAY_JS)
            check("D1 성공(done) 패널 스타일 그대로 — is-cleared · 제목 '✓ 오늘도 해냈어요!' · record-panel margin-top 9px · padding-top 8px · 설명 없음 · 카드 안에 들어옴 · 가로 넘침 0",
                  dd and dd["rpCleared"] and not dd["rpOff"] and "오늘도 해냈어요!" in (dd["rpHeadTxt"] or "")
                  and dd["rp"] and dd["rp"]["mt"] == "9px" and dd["rp"]["pt"] == "8px" and not dd["sub"]
                  and dd["rp"]["b"] <= dd["card"]["b"] - 12 + 0.5 and dd["sw"] <= 360,
                  dd and [dd["rpHeadTxt"], dd["rp"] and dd["rp"]["mt"], dd["rp"] and dd["rp"]["pt"], dd["rp"] and dd["rp"]["b"], dd["card"] and dd["card"]["b"]])
            ctx.close()

            # ================= H. 버전 문자열·캐시 =================
            def fetch(path):
                with urllib.request.urlopen(base_root.rstrip("/") + path, timeout=20) as r:
                    return r.read().decode("utf-8", "replace")
            try:
                idx = fetch("/index.html?qa=1")
                swj = fetch("/sw.js?qa=1")
                man = fetch("/manifest.json?qa=1")
                dat = fetch("/js/data.js?qa=1")
                check("H1 버전 20261228-70 — index.html ?v=20261228-70 · manifest.json ?v=20261228-70 · data.js version '20261228-70' · sw.js CACHE 'habitgarden-20261228-70'(이전 69 캐시 아님)",
                      "styles.css?v=20261228-70" in idx and "js/app.js?v=20261228-70" in idx and "?v=20261228-70" in man
                      and "version: '20261228-70'" in dat and "var CACHE = 'habitgarden-20261228-70'" in swj
                      and "habitgarden-20261228-69" not in swj,
                      [("20261228-70" in idx), ("20261228-70" in man), ("version: '20261228-70'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
                appjs = fetch("/js/app.js?qa=1")
                css = fetch("/styles.css?qa=1")
                check("H2 새 문구·스타일 반영 — app.js 에 '도장 없이 모임 테이블에 올라갔어요' 존재 · 예전 '밖이라 도장은 안 찍혔지만 모임 테이블에 올렸어요.'(오늘 카드) 제거 · styles.css 에 .record-panel.is-offtime 한 줄(nowrap) 규칙 존재",
                      "도장 없이 모임 테이블에 올라갔어요" in appjs and ".record-panel.is-offtime .record-sub" in css
                      and "white-space:nowrap" in css.split(".record-panel.is-offtime .record-sub")[1][:200]
                      and "<p class=\"record-sub\">기상 시각('" not in appjs,
                      [("도장 없이 모임 테이블에 올라갔어요" in appjs), (".record-panel.is-offtime .record-sub" in css)])
            except Exception as ex:
                check("H1 버전 20261228-70 — 파일 확인", False, str(ex))
                check("H2 새 문구·스타일 반영 — 파일 확인", False, str(ex))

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
