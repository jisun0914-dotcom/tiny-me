r"""아침나무 v20261228-71 QA (360×780 · 390×844) —
⓪ 보상 사진 찍기 바텀시트 하단 시간 외 안내 한 줄 정리
   - 라이브 카메라 뷰(.wake-shot-note) = '시간 외라 도장 없이 모임 테이블에 올라가요'
   - 미리보기(.wake-offtime-note) = '시간 외라 도장 없이 모임 테이블에 올라가요'
   - 예전 긴 문구('지금은 기상 시각(6:40~7:00) 밖이에요. 찍은 사진은...', '기상 시각(...) 밖이에요 · 저장하면...') 제거
   - 360×780 · 390×844 모두 정확히 1줄(nowrap · height == line-height · 가로 넘침 0)
   - 찰칵/미리보기 캡션/버튼과 겹침 0 · 시트 하단 여백(22px) 안 · 뷰포트 바닥(안드로이드 내비게이션 바 자리) 위
① 시간 외(10:24) 저장 → 토스트 '시간 외라 도장 없이 모임 테이블에 올렸어요.' · 오늘 카드 v70 문구 유지
② 오늘 기록 시트 안내 row = '시간 외라 도장 없이 모임 테이블에 올렸어요' (예전 '기상 시각 밖이라...' 제거)
③ 촬영 가능 시간(6:48) 라이브 카메라 안내 '촬영 시각이 사진 아래에 자동으로 찍혀요.' 한 줄 유지 · 미리보기는 '기상 인증 완료'
④ v70 회귀 — 오늘 카드 시간 외 한 줄 패널(nowrap · 17.4px · 여백 13/7/16) · 성공(done) 패널 9/8px · 기본 오늘 한 화면
⑤ v69 회귀 — 모임 2열 큰 폴라로이드 · 전광판 테이블 안 맨 위 · 사진 object-fit:cover · 워터마크 · 3/4 온보딩 '닉네임' · 방문자 통계 3712
⑥ 버전 20261228-71 (index.html · manifest.json · data.js · sw.js CACHE) · 새 문구/스타일 반영
⑦ 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v71.py [--base URL] [--local]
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
VERSION = "20261228-71"
SHOTS = ROOT / "qa" / "shots" / "wake71"
OUT = ROOT / "qa" / "wake_v71.json"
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
            ns = parts[1] if len(parts) > 2 else ""
            key = parts[-1]
            self.hits.append({"ns": ns, "key": key})
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values.get(key, 1)}))
        elif parts and parts[0] == "get":
            ns = parts[1] if len(parts) > 2 else ""
            key = parts[-1]
            self.gets.append({"ns": ns, "key": key})
            if key in self.values:
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values[key]}))
            else:
                route.fulfill(status=404, content_type="application/json", body='{"error":"not found"}')
        elif parts and parts[0] == "create":
            ns = parts[1] if len(parts) > 2 else ""
            key = parts[-1]
            self.creates.append({"ns": ns, "key": key})
            route.fulfill(status=200, content_type="application/json", body='{"value":0}')
        else:
            self.other.append(route.request.url)
            route.abort()

    def hit_keys(self):
        return [h["key"] for h in self.hits]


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

OB_JS = r"""() => {
  const ov = document.querySelector('#overlayRoot .page-overlay'); if (!ov) return null;
  const segs = Array.from(ov.querySelectorAll('.ob-step-seg')).map(s => s.className);
  const nk = ov.querySelector('.ob-nick');
  const inp = document.getElementById('obNick');
  return {
    meta: ov.querySelector('.ob-step-meta b') ? ov.querySelector('.ob-step-meta b').textContent.trim() : null,
    segs: segs.length,
    h1: ov.querySelector('h1') ? ov.querySelector('h1').textContent.replace(/\s+/g,' ').trim() : null,
    nickLabel: nk ? (nk.querySelector('h2') ? nk.querySelector('h2').textContent.trim() : null) : null,
    nickAria: inp ? inp.getAttribute('aria-label') : null,
    nickPh: inp ? inp.placeholder : null, nickMax: inp ? inp.maxLength : null,
    alarmRows: ov.querySelectorAll('.alarm-row').length,
    alarmNotice: ov.querySelector('.alarm-notice') ? ov.querySelector('.alarm-notice').textContent.replace(/\s+/g,' ').trim() : null,
    toggle: (() => { const t = document.getElementById('setAlarmEnabled'); return t ? t.checked : null; })(),
    txt: ov.textContent.replace(/\s+/g,' ').trim(),
    sw: document.documentElement.scrollWidth
  };
}"""

WAKE_JS = r"""() => {
  const s = document.querySelector('.sheet'); if (!s) return null;
  const r1 = v => Math.round(v * 10) / 10;
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); const c = getComputedStyle(el); return {
    t: r1(b.top), b: r1(b.bottom), l: r1(b.left), r: r1(b.right), w: r1(b.width), h: r1(b.height),
    sw: el.scrollWidth, cw: el.clientWidth, sh: el.scrollHeight, ch: el.clientHeight,
    fs: c.fontSize, lh: c.lineHeight, ws: c.whiteSpace, mt: c.marginTop, mb: c.marginBottom, pb: c.paddingBottom, pt: c.paddingTop, ta: c.textAlign
  }; };
  const textW = el => { if (!el) return null; try { const r = document.createRange(); r.selectNodeContents(el); return r1(r.getBoundingClientRect().width); } catch(e) { return null; } };
  const note = el => { if (!el) return null; const x = rec(el); x.txt = el.textContent.trim(); x.textW = textW(el); x.lines = Math.round((x.h / parseFloat(x.lh)) * 100) / 100; return x; };
  const q = sel => s.querySelector(sel);
  const snap = q('.wake-cam-snap'), done = q('[data-action="wakeMissionDone"]'), shot = q('.wake-shot'), retake = q('.wake-retake');
  const v = q('#wakeCamVideo');
  return {
    h3: q('h3') ? q('h3').textContent.trim() : null,
    kicker: q('.sheet-kicker') ? q('.sheet-kicker').textContent.trim() : null,
    reward: q('.wake-reward') ? q('.wake-reward').textContent.trim() : null,
    txt: s.textContent.replace(/\s+/g, ' ').trim(),
    shot: shot ? { tag: shot.tagName, action: shot.getAttribute('data-action'), txt: shot.textContent.replace(/\s+/g, ' ').trim(), rect: rec(shot) } : null,
    locked: q('.wake-shot-locked') ? q('.wake-shot-locked').textContent.trim() : null,
    cam: !!v,
    videoW: v ? (v.videoWidth || 0) : 0, videoH: v ? (v.videoHeight || 0) : 0,
    tracks: v && v.srcObject && v.srcObject.getTracks ? v.srcObject.getTracks().map(t => t.readyState) : [],
    snap: snap ? { txt: snap.textContent.replace(/\s+/g, ' ').trim(), rect: rec(snap) } : null,
    camNote: note(q('.wake-shot-note')),
    offNote: note(q('.wake-offtime-note')),
    prevImg: !!q('.wake-prev img'),
    prevCap: q('.wake-prev-cap') ? Object.assign(rec(q('.wake-prev-cap')), { txt: q('.wake-prev-cap').textContent.trim() }) : null,
    doneBtn: done ? Object.assign(rec(done), { txt: done.textContent.trim() }) : null,
    retake: retake ? Object.assign(rec(retake), { txt: retake.textContent.replace(/\s+/g, ' ').trim() }) : null,
    foot: rec(q('.sheet-foot')),
    sheet: rec(s),
    sheetPadB: parseFloat(getComputedStyle(s).paddingBottom),
    closeBtns: s.querySelectorAll('.sheet-close').length,
    innerH: innerHeight, innerW: innerWidth,
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight
  };
}"""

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
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:700]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:400]) if detail != "" and not ok else ""))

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

    def onboard(page, purpose="커피한잔", nick="룩말♡", on_nick=None):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(220)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(260)
        if on_nick:
            on_nick(page)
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
    NEW_NOTE = "시간 외라 도장 없이 모임 테이블에 올라가요"
    NEW_TOAST = "시간 외라 도장 없이 모임 테이블에 올렸어요."
    NEW_RECORD_NOTE = "시간 외라 도장 없이 모임 테이블에 올렸어요"
    OLD_FRAGS = ["지금은 기상 시각(", "기상 시각(", "밖이에요", "찍은 사진은", "저장하면 도장 없이", "밖이라 도장은 안 찍혔지만", "기상 시각 밖이라"]

    def layout_ok(d, vw):
        """v70 오늘 카드 시간 외 패널 — 한 줄 · 겹침 0 · 여백 정돈 · 카드가 탭바 위."""
        if not d or not d["rp"] or not d["sub"] or not d["act"] or not d["btn"] or not d["head"]:
            return False, "missing element"
        sub, rp, head, act, btn, card = d["sub"], d["rp"], d["head"], d["act"], d["btn"], d["card"]
        pad_r = float(d["cardPad"].split()[1].replace("px", ""))
        gap_head_sub = round(sub["t"] - head["b"], 1)
        gap_sub_btn = round(btn["t"] - sub["b"], 1)
        gap_div_head = round(head["t"] - rp["t"], 1)
        gap_rp_act = round(act["t"] - rp["b"], 1)
        ok = (d["rpOff"] and d["rpLineTxt"] == "시간 외 기상 기록" and d["subTxt"] == NEW_SUB
              and "밖이라" not in d["cardTxt"] and "올렸어요" not in d["cardTxt"]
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

    def one_line_ok(d, key, fs, lh, vw):
        """시트 하단 안내 — 정확히 1줄(nowrap · height == line-height) · 시트 안쪽 폭 · 하단 22px 여백 위."""
        n = d.get(key)
        s = d.get("sheet")
        if not n or not s:
            return False, "missing note/sheet"
        inner_w = s["w"] - 40.0
        lh_num = float(lh.replace("px", ""))
        pad_b = d.get("sheetPadB", 22.0)
        ok = (n["ws"] == "nowrap" and n["fs"] == fs and n["lh"] == lh
              and n["lines"] == 1.0 and abs(n["h"] - lh_num) <= 0.7
              and n["textW"] is not None and n["textW"] <= inner_w
              and n["sw"] <= n["cw"] + 0.5
              and n["l"] >= s["l"] + 20 - 0.5 and n["r"] <= s["r"] - 20 + 0.5
              and n["b"] <= s["b"] - pad_b + 0.5 and n["b"] <= d["innerH"] - pad_b + 0.5
              and d["sw"] <= vw)
        return ok, {"note": {k: n.get(k) for k in ("txt", "ws", "fs", "lh", "h", "lines", "textW", "l", "r", "b", "mt")},
                    "sheet": {"b": s["b"], "w": s["w"], "padB": pad_b}, "innerH": d["innerH"], "sw": d["sw"]}

    def cam_view_ok(d, vw):
        ok1, det = one_line_ok(d, "camNote", "11px", "16.5px", vw)
        n, snap = d.get("camNote"), d.get("snap")
        gap = round(n["t"] - snap["rect"]["b"], 1) if n and snap else None
        ok = (ok1 and n["txt"] == NEW_NOTE and d["cam"] and d["videoW"] > 0 and d["tracks"] == ["live"]
              and snap and "찰칵" in snap["txt"] and not intersects(n, snap["rect"])
              and gap is not None and 8 <= gap <= 12
              and d["locked"] is None and d["closeBtns"] == 1
              and all(f not in d["txt"] for f in OLD_FRAGS))
        det["gap_snap_note"] = gap
        det["tracks"] = d.get("tracks")
        return ok, det

    def preview_ok(d, vw):
        ok1, det = one_line_ok(d, "offNote", "12px", "18px", vw)
        n, cap, foot, done, retake = d.get("offNote"), d.get("prevCap"), d.get("foot"), d.get("doneBtn"), d.get("retake")
        gap_cap = round(n["t"] - cap["b"], 1) if n and cap else None
        gap_foot = round(foot["t"] - n["b"], 1) if n and foot else None
        ok = (ok1 and n["txt"] == NEW_NOTE
              and d["prevImg"] and cap and cap["txt"].startswith("2026.12.28 10:24")
              and done and done["txt"] == "기록 저장하기" and retake and retake["txt"] == "사진 다시 찍기"
              and not intersects(n, cap) and not intersects(n, foot) and not intersects(n, done) and not intersects(n, retake)
              and gap_cap is not None and 8 <= gap_cap <= 14
              and gap_foot is not None and 16 <= gap_foot <= 22
              and d["closeBtns"] == 1
              and all(f not in d["txt"] for f in OLD_FRAGS))
        det["gap_cap_note"] = gap_cap
        det["gap_note_foot"] = gap_foot
        det["doneBtn"] = done and done["txt"]
        det["prevCap"] = cap and cap["txt"]
        return ok, det

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 360×780 — 시간 밖(10:24) 시트 카메라 뷰·미리보기·저장 =================
            ctx, page, ab = new_ctx(browser, dt(10, 24, 20), tag="A:", init_script=CAM_INIT + NATIVE_INIT)
            o3 = {}

            def grab_nick(pg):
                o3.update(pg.evaluate(OB_JS))

            onboard(page, on_nick=grab_nick)
            check("A1 3/4 온보딩 '닉네임' 유지 — 라벨 '닉네임' · aria '닉네임' · placeholder '예: 룩말♡' · maxlength 16 · 기상송 6곡 · 4칸 '3 / 4' · '모임 이름' 없음",
                  bool(o3) and o3.get("meta") == "3 / 4" and o3.get("segs") == 4 and o3.get("nickLabel") == "닉네임"
                  and o3.get("nickAria") == "닉네임" and o3.get("nickPh") == "예: 룩말♡" and o3.get("nickMax") == 16
                  and o3.get("alarmRows") == 6 and "모임 이름" not in (o3.get("txt") or "") and o3.get("sw", 999) <= 360,
                  [o3.get("nickLabel") if o3 else None, o3.get("meta") if o3 else None])

            d0 = page.evaluate(TODAY_JS)
            check("A2 360 기본 오늘(기록 없음) 유지 — 66칸(6·30·30) · '기상 인증하기' 하나 · record-panel 없음 · 한 화면(docH ≤ 780) · 상단 '아침나무' · 가로 넘침 0",
                  d0 and not d0["rp"] and d0["cells"] == 66 and d0["groups"] == [6, 30, 30] and d0["actions"] == ["기상 인증하기"]
                  and d0["docH"] <= 780 and d0["brandDisplay"] == "flex" and d0["sw"] <= 360,
                  [d0 and d0["cells"], d0 and d0["docH"], d0 and d0["actions"]])

            # 시트 열기 (카메라 열기 전: '📷 보상 사진 찍기' 버튼만 — 시간 외 안내는 카메라 뷰/미리보기에서)
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(340)
            w0 = page.evaluate(WAKE_JS)
            check("A3 360 시트 열기(카메라 전) — 제목 '보상 사진 찍기' · 캡션 '기상 인증 · 6:40~7:00' · 보상 '커피한잔' · '📷 보상 사진 찍기'(wakeCameraOpen) · 잠금/연습 없음 · 시간 외 안내 없음",
                  w0 and w0["h3"] == "보상 사진 찍기" and w0["kicker"] == "기상 인증 · 6:40~7:00" and w0["reward"] == "커피한잔"
                  and w0["shot"] and w0["shot"]["action"] == "wakeCameraOpen" and "보상 사진 찍기" in (w0["shot"]["txt"] or "")
                  and w0["locked"] is None and w0["camNote"] is None and w0["offNote"] is None and "연습" not in (w0["txt"] or ""),
                  w0 and [w0["h3"], w0["shot"], w0["camNote"], w0["offNote"]])

            # 라이브 카메라 뷰 (찰칵 전) — 시간 외 안내 한 줄
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            wc = page.evaluate(WAKE_JS)
            okc, detc = cam_view_ok(wc, 360)
            check("A4 360 라이브 카메라 뷰(시간 밖 10:24) — #wakeCamVideo live · '📸 찰칵' · 하단 안내 정확히 '시간 외라 도장 없이 모임 테이블에 올라가요' · 예전 긴 문구 제거 · ✕ 1개 · '연습' 0",
                  okc and "연습" not in (wc["txt"] or ""), detc)
            check("A5 360 카메라 뷰 안내 한 줄 — nowrap · 11px/16.5px · height == line-height(1줄) · 글자 폭 ≤ 시트 안쪽(320px) · 찰칵과 9px 간격 · 시트 하단 22px 여백 위(뷰포트 바닥과 겹침 0)",
                  okc, detc)
            shot(page, "01-wake-cam-offtime-360.png")

            # 찰칵 → 미리보기 (시간 외 안내 한 줄)
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(520)
            wp = page.evaluate(WAKE_JS)
            okp, detp = preview_ok(wp, 360)
            check("A6 360 시간 밖 미리보기 — '기록 저장하기' · '사진 다시 찍기' · 캡션 '2026.12.28 10:24' · 하단 안내 정확히 '시간 외라 도장 없이 모임 테이블에 올라가요' · 예전 긴 문구 제거 · '기상 인증 완료' 0",
                  okp and "기상 인증 완료" not in (wp["txt"] or ""), detp)
            check("A7 360 미리보기 안내 한 줄 — nowrap · 12px/18px · height == line-height(1줄) · 글자 폭 ≤ 시트 안쪽(320px) · 캡션과 10px·버튼과 18px 간격 · 시트 하단 22px 여백 위(겹침 0)",
                  okp, detp)
            shot(page, "02-wake-preview-offtime-360.png")

            # 기록 저장하기 → 토스트 · 오늘 카드 · 오늘 기록 시트
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(700)
            dc = page.evaluate(TODAY_JS)
            okc2, detc2 = layout_ok(dc, 360)
            check("A8 '기록 저장하기' 직후 — 토스트 '시간 외라 도장 없이 모임 테이블에 올렸어요.' · 오늘 카드 v70 문구 '도장 없이 모임 테이블에 올라갔어요' 한 줄 유지 · 도장 0 · 0 / 66일 · '기상 인증하기' 유지",
                  okc2 and dc["done"] == 0 and "시간 외 기상 기록" in dc["cardTxt"]
                  and dc["toast"] == NEW_TOAST and dc["actions"] == ["기상 인증하기"],
                  [detc2, dc["toast"], dc["cardTxt"][-120:]])
            shot(page, "03-today-after-save-360.png")

            # 오늘 기록 시트 (openHabitRecordSheet)
            page.evaluate("""() => {
              const b = document.createElement('button');
              b.id = 'qaOpenRec'; b.setAttribute('data-action', 'openHabitRecordSheet');
              b.style.cssText = 'position:fixed;left:-999px;top:0';
              document.body.appendChild(b); b.click();
            }""")
            page.wait_for_timeout(520)
            rec = page.evaluate(r"""() => {
              const s = document.querySelector('.sheet'); if (!s) return null;
              const rows = Array.from(s.querySelectorAll('.record-row')).map(r => ({
                k: r.querySelector('.rk') ? r.querySelector('.rk').textContent.trim() : '',
                v: r.querySelector('.rv') ? r.querySelector('.rv').textContent.trim() : ''
              }));
              return { h3: s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null, rows,
                txt: s.textContent.replace(/\s+/g, ' ').trim(),
                btn: s.querySelector('[data-action="openRecord"]') ? s.querySelector('[data-action="openRecord"]').textContent.trim() : null,
                photo: !!s.querySelector('.wake-rec-photo img'), sw: document.documentElement.scrollWidth };
            }""")
            rows_map = {r["k"]: r["v"] for r in (rec or {}).get("rows", [])}
            check("A9 오늘 기록 시트 — 상태 '시간 외 기상 기록' · 안내 '시간 외라 도장 없이 모임 테이블에 올렸어요' · 예전 '기상 시각 밖이라...' 없음 · 시간 외 사진 표시 · '다시 기록하기' · 가로 넘침 0",
                  rec and rows_map.get("상태") == "시간 외 기상 기록" and rows_map.get("안내") == NEW_RECORD_NOTE
                  and all(f not in (rec["txt"] or "") for f in OLD_FRAGS) and rec["photo"] and rec["btn"] == "다시 기록하기"
                  and rec["sw"] <= 360,
                  rec and [rec["rows"], rec["photo"], rec["btn"]])
            shot(page, "04-record-sheet-360.png")
            page.evaluate("() => { const b = document.getElementById('qaOpenRec'); if (b) b.remove(); }")
            ctx.close()

            # ================= B. 390×844 — 시트 카메라 뷰·미리보기 + 모임 회귀 + 설정/통계 =================
            ctx, page, ab = new_ctx(browser, dt(10, 24, 20), vw=390, vh=844, tag="B:", init_script=CAM_INIT + NATIVE_INIT)
            onboard(page)
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(340)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            wc390 = page.evaluate(WAKE_JS)
            okc390, detc390 = cam_view_ok(wc390, 390)
            check("B1 390 라이브 카메라 뷰(10:24) — 안내 '시간 외라 도장 없이 모임 테이블에 올라가요' 한 줄(nowrap · 16.5px · 글자 폭 ≤ 350px) · 찰칵과 9px · 시트 하단 22px 여백 위 · 가로 넘침 0",
                  okc390, detc390)
            shot(page, "05-wake-cam-offtime-390.png")

            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(520)
            wp390 = page.evaluate(WAKE_JS)
            okp390, detp390 = preview_ok(wp390, 390)
            check("B2 390 시간 밖 미리보기 — 안내 '시간 외라 도장 없이 모임 테이블에 올라가요' 한 줄(nowrap · 18px · 글자 폭 ≤ 350px) · 캡션/버튼 간격 · 시트 하단 22px 여백 위 · '기록 저장하기' · 가로 넘침 0",
                  okp390, detp390)
            shot(page, "06-wake-preview-offtime-390.png")

            page.locator('.sheet [data-action="closeSheet"]').first.click()
            page.wait_for_timeout(460)

            # v70 오늘 카드 회귀 (390 · 시간 외 시드)
            seed_log(page, OFFTIME_LOG)
            d390 = page.evaluate(TODAY_JS)
            ok390, det390 = layout_ok(d390, 390)
            check("B3 v70 오늘 카드 회귀(390) — 제목 '시간 외 기상 기록' · 설명 '도장 없이 모임 테이블에 올라갔어요' 한 줄(nowrap · 17.4px) · 여백 13/7/16 · 카드 하단 ≤ 탭바 · 가로 넘침 0",
                  ok390 and abs(d390["sub"]["h"] - 17.4) <= 0.5 and d390["card"]["b"] <= d390["rpBelowTab"] + 0.5 and d390["sw"] <= 390,
                  det390)

            # v69 모임 회귀
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(900)
            g = page.evaluate(GROUP_JS)
            check("B4 v69 모임 기능 유지 — 2열 큰 폴라로이드(.tbl-pola 1장 이상 · grid 2트랙) · 아침 전광판 테이블 안 맨 위 · 사진 object-fit:cover 꽉 채움 · 가로 넘침 0",
                  g["view"] == "group" and g["polaCount"] >= 1 and len((g["gridCols"] or "").split()) == 2
                  and g["boardInTable"] and g["boardFirst"] and g["coverOk"] and g["sw"] <= 390,
                  g)
            shot(page, "07-group-390.png")

            # 설정 → 닉네임 변경 · 방문자 통계(3712, abacus 모의)
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(460)
            stset = page.evaluate("""() => {
              const ov = document.querySelector('#overlayRoot .page-overlay'); if (!ov) return null;
              const row = ov.querySelector('[data-action="openNickEdit"]');
              const stats = ov.querySelector('[data-action="openVisitorStats"]');
              const secs = Array.from(ov.querySelectorAll('.set-section'));
              return { nickVal: row && row.querySelector('.set-nick-val') ? row.querySelector('.set-nick-val').textContent.trim() : null,
                statsInLast: !!(stats && secs.length && secs[secs.length - 1].contains(stats)),
                noVisitorMain: !document.getElementById('view-today').textContent.includes('방문자') && !document.getElementById('view-group').textContent.includes('방문자'),
                sw: document.documentElement.scrollWidth };
            }""")
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(460)
            page.fill("#statsPassInput", "3712")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(700)
            ss = page.evaluate("""() => ({ h3: document.querySelector('.sheet h3') ? document.querySelector('.sheet h3').textContent.trim() : null, today: document.getElementById('stToday') ? document.getElementById('stToday').textContent : null, total: document.getElementById('stTotal') ? document.getElementById('stTotal').textContent : null, install: document.getElementById('stInstall') ? document.getElementById('stInstall').textContent : null })""")
            check("B5 설정·방문자 통계(3712) 유지 — '닉네임 변경'(룩말♡) · 방문자 통계 맨 아래 · 비밀번호 시트 → 3712 → 오늘 56명 · 누적 1,234명 · 앱 실행 7명 · abacus 요청 전부 모의(실제 카운터 0)",
                  stset and stset["nickVal"] == "룩말♡" and stset["statsInLast"] and stset["noVisitorMain"] and stset["sw"] <= 390
                  and ss["h3"] == "방문자 통계" and ss["today"] == "56명" and ss["total"] == "1,234명" and ss["install"] == "7명"
                  and ab.hit_keys() == ["visitors-total", "visitors-20261228", "app-installs-total"] and not ab.other
                  and all(h["ns"] == "habittree-github-io" for h in ab.hits),
                  [stset, ss, ab.hit_keys(), ab.other[:3]])
            shot(page, "08-stats-390.png")
            ctx.close()

            # ================= C. 촬영 가능 시간(6:48) — 카메라 안내·공식 미리보기 회귀 없음 =================
            ctx, page, ab = new_ctx(browser, dt(6, 48, 20), tag="C:", init_script=CAM_INIT + NATIVE_INIT)
            onboard(page)
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(320)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            wi = page.evaluate(WAKE_JS)
            okci, detci = one_line_ok(wi, "camNote", "11px", "16.5px", 360)
            check("C1 시간 안(6:48) 라이브 카메라 뷰 — 안내 '촬영 시각이 사진 아래에 자동으로 찍혀요.' 한 줄(nowrap · 16.5px) · 시간 외 안내 없음 · 찰칵 · ✕ 1개",
                  okci and wi["camNote"]["txt"] == "촬영 시각이 사진 아래에 자동으로 찍혀요."
                  and wi["offNote"] is None and wi["cam"] and wi["videoW"] > 0 and wi["tracks"] == ["live"]
                  and wi["snap"] and "찰칵" in wi["snap"]["txt"] and wi["closeBtns"] == 1,
                  [detci, wi and wi["camNote"] and wi["camNote"]["txt"]])
            shot(page, "09-wake-cam-inwindow-360.png")

            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(520)
            wpi = page.evaluate(WAKE_JS)
            check("C2 시간 안(6:48) 미리보기 — '기상 인증 완료' 버튼 · 시간 외 안내(.wake-offtime-note) 없음 · 캡션 '2026.12.28 06:48' · '기록 저장하기' 0",
                  wpi and wpi["prevImg"] and wpi["doneBtn"] and wpi["doneBtn"]["txt"] == "기상 인증 완료"
                  and wpi["offNote"] is None and wpi["prevCap"] and wpi["prevCap"]["txt"] == "2026.12.28 06:48"
                  and "기록 저장하기" not in (wpi["txt"] or ""),
                  wpi and [wpi["doneBtn"], wpi["offNote"], wpi["prevCap"]])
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

            # ================= H. 버전 문자열·새 문구·스타일 =================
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
                check("H1 버전 20261228-71 — index.html ?v=20261228-71 · manifest.json ?v=20261228-71 · data.js version '20261228-71' · sw.js CACHE 'habitgarden-20261228-71'(이전 70 캐시 아님)",
                      "styles.css?v=20261228-71" in idx and "js/app.js?v=20261228-71" in idx and "?v=20261228-71" in man
                      and "version: '20261228-71'" in dat and "var CACHE = 'habitgarden-20261228-71'" in swj
                      and "habitgarden-20261228-70" not in swj,
                      [("20261228-71" in idx), ("20261228-71" in man), ("version: '20261228-71'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
                check("H2 새 시간 외 문구 반영 — app.js 카메라/미리보기 '시간 외라 도장 없이 모임 테이블에 올라가요' 2곳 · 토스트/오늘 기록 시트 '시간 외라 도장 없이 모임 테이블에 올렸어요' 2곳 · 예전 긴 문구 4종 제거",
                      appjs.count("시간 외라 도장 없이 모임 테이블에 올라가요") == 2
                      and appjs.count("시간 외라 도장 없이 모임 테이블에 올렸어요") == 2
                      and "지금은 기상 시각(" not in appjs and "밖이에요 · 저장하면" not in appjs
                      and "밖이라 도장은 안 찍혔지만" not in appjs and "기상 시각 밖이라" not in appjs,
                      [appjs.count("시간 외라 도장 없이 모임 테이블에 올라가요"), appjs.count("시간 외라 도장 없이 모임 테이블에 올렸어요"),
                       ("지금은 기상 시각(" in appjs), ("밖이라 도장은 안 찍혔지만" in appjs)])
                shot_rule = css.split(".wake-shot-note{", 1)[1][:200] if ".wake-shot-note{" in css else ""
                off_rule = css.split(".wake-offtime-note{", 1)[1][:200] if ".wake-offtime-note{" in css else ""
                check("H3 시트 하단 안내 한 줄 스타일 — .wake-shot-note · .wake-offtime-note 둘 다 white-space:nowrap · v69 워터마크(wake-wm · logo.webp) 유지",
                      "white-space:nowrap" in shot_rule and "white-space:nowrap" in off_rule
                      and ".wake-wm" in css and "logo.webp" in idx and "function wakeWmHtml" in appjs,
                      [shot_rule[:120], off_rule[:120]])
            except Exception as ex:
                check("H1 버전 20261228-71 — 파일 확인", False, str(ex))
                check("H2 새 시간 외 문구 반영 — 파일 확인", False, str(ex))
                check("H3 시트 하단 안내 한 줄 스타일 — 파일 확인", False, str(ex))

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
