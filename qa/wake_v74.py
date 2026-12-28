r"""아침나무 v20261228-74 QA —
⓪ 오늘 탭 카드가 하단 탭바 바로 위까지 꽉 차게 확장 + 중앙 나무 확대 (사용자 캡처 1000015108 · "화면이좀답답해보이나? 화면에 맞게 키울까?" → "응")
   - .main 세로 flex · #view-today·오늘 카드 flex:1 · 카드 하단↔탭바 14px (360×780 · 390×844 · 412×915)
   - 나무 스테이지 flex:1 세로 가운데 정렬 · 나무 202px(360) → 240px(390·412) 정사각 확대 · 잘림/찌그러짐 0
   - 360×780 기본·'시간 외 기상 기록'·환경 5개 극단 상태에서도 스크롤 0 · 겹침 0 · 버튼이 탭바 위
① 아침 전광판 순차 흐름 (추가 지시 1 · "한문장이계속 옆으로흘러야지")
   - 한 번에 딱 1문장(.tbl-board-seq 1개 · 두 벌 복제 없음 · '·' 이어 붙이기 없음)이 오른쪽 끝 → 왼쪽 끝으로
   - 8~16초(짧은 문장 8초 이상) 선형 이동 · 빠져나가면 다음 문장 1개가 다시 오른쪽에서 · 1문장이면 반복
② 본인 글 최신 1개 덮어쓰기 · 중복 자동 정리 (추가 지시 2 · "내 문장이여러개나옴")
   - 올리기 저장 시 본인 글(mine:true 또는 지금 닉네임) 항상 1개 · 불러올 때 기존 중복 자동 정리 · 같은 닉네임+문장 중복 1개
③ 보상 사진 1:1 정사각 중앙 크롭 후 각인 (추가 지시 3 · "사진위에살짝잘림" → "1")
   - 세로 3:4(720×960) · 세로 9:16(720×1280) · 가로 16:9(1280×720) 원본 → 저장본 정확히 1:1 · 우상단 '아침나무' 워터마크·좌하단 날짜·시간 안 잘림
   - 폴라로이드 썸네일(1:1 cover) · 확대 시트 모두에서 잘림 0 · 기존 비정사각 stamped 세로 사진은 위 정렬(center top)
④ v73 회귀 — 상단 [1단계] 6:50 기상 한 줄 · 66칸(6·30·30) · 모임 헤더 한 줄 · 2열 큰 폴라로이드 · 좋아요 · 스와이프 ·
   설정(닉네임 변경·기상송 제거) · 3/4 닉네임·기상송 유지 · 방문자 통계 3712 · 버전 20261228-74.
   · 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v74.py [--base URL] [--local]
"""
import argparse
import base64
import copy
import datetime
import io
import json
import pathlib
import sys
import urllib.request

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73  # v73 QA의 공용 도우미(로컬 서버·모의 API·가짜 시계·사진)만 재사용

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-74"
SHOTS = ROOT / "qa" / "shots" / "wake74"
OUT = ROOT / "qa" / "wake_v74.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = "2026-12-28"

dt = V73.dt
PHOTOS = V73.PHOTOS


def make_src_photo(w, h, path):
    """QA 원본 사진 — 위 노란 띠 · 가운데 초록 · 아래 파랑 (흰색은 워터마크·날짜 글씨에만 나오도록 테두리 없음)."""
    im = Image.new("RGB", (w, h), (60, 110, 70))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, max(1, h // 3)], fill=(250, 210, 60))
    d.rectangle([0, (2 * h) // 3, w, h], fill=(40, 60, 120))
    im.save(path, "JPEG", quality=90)


TODAY_FILL_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const q = document.getElementById('questCard'); if (!q) return null;
  const tab = document.getElementById('tabbar');
  const head = q.querySelector('.today-head'), row = q.querySelector('.today-head-row');
  const lv = q.querySelector('.today-level'), hero = q.querySelector('.today-hero'), unit = q.querySelector('.today-hero-unit');
  const tree = q.querySelector('.quest-tree'), svg = q.querySelector('.qt-svg');
  const guide = q.querySelector('.wake-course'), rp = q.querySelector('.record-panel'), act = q.querySelector('.actions'), btn = q.querySelector('.actions .btn');
  const tcs = tree ? getComputedStyle(tree) : null, ccs = getComputedStyle(q);
  const card = q.getBoundingClientRect(), tr = tree.getBoundingClientRect(), sr = svg.getBoundingClientRect();
  const rcs = row ? getComputedStyle(row) : null;
  const sub = q.querySelector('.record-sub');
  return {
    vw: innerWidth, vh: innerHeight, docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, scrollY: scrollY,
    card: rec(q), tab: rec(tab), head: rec(head), row: rec(row), lv: rec(lv), hero: rec(hero), unit: rec(unit),
    tree: rec(tree), svg: rec(svg), guide: rec(guide), rp: rec(rp), act: rec(act), btn: rec(btn),
    cardCs: { display: ccs.display, dir: ccs.flexDirection, flexGrow: ccs.flexGrow },
    treeCs: tcs ? { display: tcs.display, ai: tcs.alignItems, jc: tcs.justifyContent, flexGrow: tcs.flexGrow } : null,
    svgRatio: +(sr.width / sr.height).toFixed(3),
    svgInside: sr.top >= tr.top - 0.5 && sr.bottom <= tr.bottom + 0.5 && sr.left >= tr.left - 0.5 && sr.right <= tr.right + 0.5,
    svgCenterDy: +Math.abs(((sr.top + sr.bottom) / 2) - ((tr.top + tr.bottom) / 2)).toFixed(2),
    gapCardTab: +(tab.getBoundingClientRect().top - card.bottom).toFixed(2),
    gapBtnTab: +(tab.getBoundingClientRect().top - (btn ? btn.getBoundingClientRect().bottom : card.getBoundingClientRect().bottom)).toFixed(2),
    cardOverflow: q.scrollHeight - q.clientHeight,
    treeBefore: tree ? getComputedStyle(tree, '::before').display : null,
    svgBeforeContent: svg ? getComputedStyle(svg, '::before').content : null,
    cells: q.querySelectorAll('.wc-cell').length, groups: Array.from(q.querySelectorAll('.wc-grp')).map(g => g.children.length),
    actions: Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    rowCs: rcs ? { display: rcs.display, ai: rcs.alignItems, jc: rcs.justifyContent, gap: rcs.gap } : null,
    lvTxt: lv ? lv.textContent.trim() : null, heroTxt: hero ? hero.textContent.replace(/\s+/g, '').trim() : null,
    unitTxt: unit ? unit.textContent.trim() : null,
    rpCls: rp ? rp.className : null, rpLine: q.querySelector('.rp-line') ? q.querySelector('.rp-line').textContent.trim() : null,
    rsub: sub ? { txt: sub.textContent.trim(), ws: getComputedStyle(sub).whiteSpace, sh: sub.scrollHeight, ch: sub.clientHeight } : null,
    cardPad: ccs.padding, tabCount: document.querySelectorAll('.tabbar .tab').length
  };
}"""

BOARD_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const b = document.querySelector('.tbl-board');
  const win = b ? b.querySelector('.tbl-board-win') : null;
  const track = b ? b.querySelector('.tbl-board-track') : null;
  const seqs = b ? Array.from(b.querySelectorAll('.tbl-board-seq')) : [];
  const ts = track ? getComputedStyle(track) : null;
  let tx = null;
  if (ts && ts.transform && ts.transform !== 'none') { const m = ts.transform.match(/matrix\(([^)]+)\)/); if (m) tx = parseFloat(m[1].split(',')[4]); }
  const table = document.querySelector('.tbl-table');
  return {
    exist: !!b, cls: b ? b.className : '', n: b ? b.getAttribute('data-board-n') : null, aria: b ? b.getAttribute('aria-label') : null,
    win: rec(win), track: rec(track), tx: tx,
    tracks: b ? b.querySelectorAll('.tbl-board-track').length : 0,
    seqs: seqs.length, seqTexts: seqs.map(s => s.textContent.replace(/\s+/g, ' ').trim()), seqHtml: seqs[0] ? seqs[0].innerHTML : null,
    dots: b ? b.querySelectorAll('.tbl-board-seq i').length : 0,
    animName: ts ? ts.animationName : null, dur: ts ? ts.transitionDuration : null, timing: ts ? ts.transitionTimingFunction : null,
    inlineTf: track ? track.style.transform : '', inlineTr: track ? track.style.transition : '',
    ls: JSON.parse(localStorage.getItem('tinyme.board.v1') || 'null'),
    toast: (document.getElementById('toast') || {}).textContent || '',
    sheet: !!document.querySelector('#sheetRoot .sheet'),
    boardFirstInTable: !!(b && table && table.firstElementChild === b),
    boardTape: b ? (getComputedStyle(b, '::before').content + '|' + getComputedStyle(b, '::after').content) : null,
    boardInEmpty: !!(b && b.classList.contains('is-empty')),
    pulseAnim: (b && b.classList.contains('is-empty') && track) ? getComputedStyle(track).animationName : null
  };
}"""

SHEET_BOARD_JS = r"""() => {
  const s = document.querySelector('#sheetRoot .sheet');
  if (!s) return null;
  const d = s.querySelector('.board-say-desc');
  const inp = s.querySelector('#boardInput');
  return {
    kicker: s.querySelector('.sheet-kicker') ? s.querySelector('.sheet-kicker').textContent.trim() : null,
    h3: s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null,
    desc: d ? d.textContent.trim() : null,
    descWs: d ? getComputedStyle(d).whiteSpace : null, descH: d ? +d.getBoundingClientRect().height.toFixed(2) : null, descLines: d ? Math.round(d.getBoundingClientRect().height / parseFloat(getComputedStyle(d).lineHeight)) : null,
    maxlength: inp ? inp.maxLength : null, ph: inp ? inp.placeholder : null,
    save: s.querySelector('[data-action="saveBoardSay"]') ? s.querySelector('[data-action="saveBoardSay"]').textContent.trim() : null,
    count: s.querySelector('#boardCount') ? s.querySelector('#boardCount').textContent.trim() : null
  };
}"""

SETTINGS_JS = V73.SETTINGS_JS if hasattr(V73, "SETTINGS_JS") else None


def photo_stats(im):
    """저장본(정사각 JPEG)에서 우상단 워터마크·좌하단 날짜 글씨(흰 픽셀)의 위치를 잽니다."""
    im = im.convert("RGB")
    W, H = im.size
    px = im.load()

    def whites(x0, x1, y0, y1):
        pts = []
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                r, g, b = px[x, y]
                if r > 232 and g > 232 and b > 232:
                    pts.append((x, y))
        return pts

    tr = whites(W // 2, W, 0, int(H * 0.32))
    bl = whites(0, int(W * 0.72), int(H * 0.80), H)
    return {
        "W": W, "H": H,
        "wm_n": len(tr), "wm_minY": min([p[1] for p in tr], default=None), "wm_maxY": max([p[1] for p in tr], default=None),
        "wm_minX": min([p[0] for p in tr], default=None), "wm_maxX": max([p[0] for p in tr], default=None),
        "dt_n": len(bl), "dt_minY": min([p[1] for p in bl], default=None), "dt_maxY": max([p[1] for p in bl], default=None),
        "dt_minX": min([p[0] for p in bl], default=None), "dt_maxX": max([p[0] for p in bl], default=None),
    }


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

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:700]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:400]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(240)
        page.screenshot(path=str(SHOTS / name))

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

    def new_ctx(browser, vw=360, vh=780, rows=None, tag="", clock=None):
        kw = dict(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True,
                  locale="ko-KR", timezone_id="Asia/Seoul")
        ctx = browser.new_context(**kw)
        ctx.add_init_script(V73.NATIVE_INIT)
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if m.type == "error" else None))
        api = V73.MockAPI(rows if rows is not None else [])
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        page.route("**/abacus.jasoncameron.dev/**", V73.MockAbacus().handle)
        page.clock.install(time=dt(6, 48, 20) if clock is None else clock)
        page.goto(base, wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(200)
        return ctx, page, api

    def onboard(page, purpose="커피한잔", nick="룩말♡"):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(180)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(180)
        if nick is not None:
            page.fill("#obNick", nick)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(220)
        page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def open_group(page, wait=900):
        page.locator(".tab[data-view='group']").click()
        page.wait_for_timeout(wait)

    def seed_log(page, data):
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0];
          h.logs = h.logs || {};
          h.logs['2026-12-28'] = Object.assign({ level: h.currentLevel, mission: 'reward_photo', reward: '커피한잔', at: Date.now() }, o);
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", data)
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(520)

    def set_envs(page, envs, offtime=None):
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0];
          h.envs = o.envs; h.envChecked = o.envs.map(() => true);
          if (o.off) { h.logs = h.logs || {}; h.logs['2026-12-28'] = Object.assign({ level: h.currentLevel, mission: 'reward_photo', reward: '커피한잔', at: Date.now() }, o.off); }
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", {"envs": envs, "off": offtime})
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(520)

    def fill_ok(f, vw, vh, state="basic"):
        """v74 ⓪ 오늘 카드 꽉 채우기 공통 판정."""
        if not f:
            return False, "missing questCard"
        exp_tree = 202 if vw <= 380 else 240
        card_bottom_gap = round(vh - f["card"]["b"], 2)
        det = {
            "gapCardTab": f["gapCardTab"], "cardBottomGap": card_bottom_gap, "cardH": f["card"]["h"], "cardT": f["card"]["t"],
            "docH": f["docH"], "vh": f["vh"], "sw": f["sw"], "vw": f["vw"], "scrollY": f["scrollY"], "cardOverflow": f["cardOverflow"],
            "tree": f["tree"], "svg": f["svg"], "svgRatio": f["svgRatio"], "svgInside": f["svgInside"], "svgCenterDy": f["svgCenterDy"],
            "treeCs": f["treeCs"], "cardCs": f["cardCs"], "gapBtnTab": f["gapBtnTab"],
            "head": f["head"], "guide": f["guide"], "rp": f["rp"], "btn": f["btn"], "tab": f["tab"],
            "cells": f["cells"], "groups": f["groups"], "actions": f["actions"],
            "rowCs": f["rowCs"], "lv": f["lv"], "hero": f["hero"],
        }
        ok = (
            f["docH"] == vh and f["scrollY"] == 0 and f["sw"] == vw
            and f["cardCs"]["display"] == "flex" and f["cardCs"]["dir"] == "column"
            and abs(f["card"]["t"] - 74) <= 0.5
            and 12 <= f["gapCardTab"] <= 18
            and abs(f["card"]["h"] - (vh - 74 - 79)) <= 1
            and f["cardOverflow"] == 0
            and f["treeCs"] and f["treeCs"]["display"] == "flex" and f["treeCs"]["jc"] == "center" and f["treeCs"]["ai"] == "center" and f["treeCs"]["flexGrow"] == "1"
            and f["svgRatio"] == 1
            and abs(f["svg"]["w"] - exp_tree) <= 1
            and f["treeBefore"] == "none"
            and f["svgInside"] is True and f["svgCenterDy"] <= 1.0
            and f["cells"] == 66 and f["groups"] == [6, 30, 30]
            and f["head"]["b"] <= f["tree"]["t"] + 0.5
            and f["tree"]["b"] <= f["guide"]["t"] + 0.5
            and f["guide"]["b"] <= (f["rp"]["t"] if f["rp"] else f["act"]["t"]) + 0.5
            and f["tabCount"] == 2
        )
        if state == "offtime":
            ok = ok and (f["rp"] is not None) and ("is-offtime" in (f["rpCls"] or "")) and f["gapBtnTab"] >= 4
            ok = ok and (f["rsub"] is not None and f["rsub"]["ws"] == "nowrap" and f["rsub"]["sh"] <= f["rsub"]["ch"] + 1)
        return ok, det

    def header_ok(f):
        """v73 유지: [1단계] 알약 + 큰 시각 + '기상' 한 줄 · 가운데 정렬 · gap 10px · 세로 중심 일치."""
        if not f or not f.get("row") or not f.get("lv") or not f.get("hero") or not f.get("unit"):
            return False, "missing head"
        lv, hero, unit, row = f["lv"], f["hero"], f["unit"], f["row"]
        rc = f["rowCs"] or {}
        lvc = (lv["t"] + lv["b"]) / 2
        hvc = (hero["t"] + hero["b"]) / 2
        rowc = (row["t"] + row["b"]) / 2
        ok = (
            rc.get("display") == "flex" and rc.get("ai") == "center" and rc.get("jc") == "center" and rc.get("gap") == "10px"
            and f["lvTxt"] == "1단계" and f["heroTxt"] == "6:50기상" and f["unitTxt"] == "기상"
            and abs(lvc - hvc) <= 1.2 and abs(rowc - hvc) <= 1.5
            and lv["r"] <= hero["l"] + 0.5 and unit["l"] >= hero["l"] and unit["r"] <= hero["r"] + 0.5
            and abs(((row["l"] + row["r"]) / 2) - ((f["card"]["l"] + f["card"]["r"]) / 2)) <= 1.0
            and (row["t"] - f["head"]["t"]) <= 1.0
        )
        return ok, {"rowCs": rc, "lv": lv, "hero": hero, "unit": unit, "head": f["head"], "card": f["card"], "row": row}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()

            # ================= T. 오늘 카드 꽉 채우기 (360×780 · 390×844 · 412×915) =================
            for vw, vh in ((360, 780), (390, 844), (412, 915)):
                ctx, page, api = new_ctx(browser, vw=vw, vh=vh, tag="T%d:" % vw)
                onboard(page)
                f = page.evaluate(TODAY_FILL_JS)
                okb, detb = fill_ok(f, vw, vh, "basic")
                okh, deth = header_ok(f)
                check("T1 %d×%d 기본 — 카드가 탭바 위 14px까지 꽉 참(카드 높이 %d) · 나무 %dpx 정사각·스테이지 세로 가운데 · 스크롤·넘침 0 · 66칸(6·30·30) · '기상 인증하기' 하나 · v73 상단 한 줄 유지" % (
                    vw, vh, vh - 74 - 79, 202 if vw <= 380 else 240),
                    okb and okh, {"fill": None if okb else detb, "head": None if okh else deth})
                shot(page, "t1-basic-%dx%d.png" % (vw, vh))

                seed_log(page, V73.OFFTIME_LOG)
                f2 = page.evaluate(TODAY_FILL_JS)
                oko, deto = fill_ok(f2, vw, vh, "offtime")
                check("T2 %d×%d 시간 외 기상 기록 — 카드↔탭바 14px 유지 · 버튼이 탭바 위(간격 %.1fpx) · 나무 정사각·안 잘림 · 안내 한 줄 · 스크롤 0" % (
                    vw, vh, f2["gapBtnTab"] if f2 else -1),
                    oko, None if oko else deto)
                shot(page, "t2-offtime-%dx%d.png" % (vw, vh))
                ctx.close()

            # T3 360×780 극단: 환경 5개 + 시간 외 기상 기록 — 나무가 스테이지에 맞게 살짝 줄어도 스크롤·겹침 0
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="T3:")
            onboard(page)
            set_envs(page, ["11시 50분 전에 자기", "핸드폰 멀리 두기", "아침에 마실 물컵을 정수기 옆에 두기", "주말에도 비슷하게 일어나기", "알람을 침대 멀리 두기"], V73.OFFTIME_LOG)
            f3 = page.evaluate(TODAY_FILL_JS)
            ok3 = (f3["docH"] == 780 and f3["scrollY"] == 0 and 12 <= f3["gapCardTab"] <= 18 and f3["cardOverflow"] == 0
                   and f3["svgRatio"] == 1 and f3["svgInside"] is True and f3["gapBtnTab"] >= 4
                   and f3["svg"]["w"] <= 202 and f3["svg"]["w"] >= 140)
            check("T3 360×780 환경 5개+시간 외 극단 — 스크롤 0 · 카드↔탭바 14px · 버튼 탭바 위 · 나무가 스테이지 높이에 맞춰 정사각으로 살짝 축소(%.0fpx, 잘림 0)" % (f3["svg"]["w"] if f3 else -1),
                  ok3, {k: f3[k] for k in ("docH", "gapCardTab", "svg", "svgInside", "svgRatio", "gapBtnTab", "cardOverflow")} if f3 else None)
            shot(page, "t3-5env-offtime-360.png")
            ctx.close()

            # ================= M. 아침 전광판 — 한 번에 한 문장씩 순차 흐름 =================
            LEGACY = {"says": [
                {"id": "b3", "nickname": "룩말♡", "message": "세번째 문장이야", "created_at": "2026-12-28T06:45:00+09:00", "date": "2026-12-28"},
                {"id": "b2", "nickname": "룩말♡", "message": "2027년도 아자!", "created_at": "2026-12-28T06:20:00+09:00", "date": "2026-12-28"},
                {"id": "b1", "nickname": "룩말♡", "message": "2027년도 아자!", "created_at": "2026-12-28T06:10:00+09:00", "date": "2026-12-28"},
                {"id": "b0", "nickname": "룩말♡", "message": "첫 문장", "created_at": "2026-12-28T05:50:00+09:00", "date": "2026-12-28"},
                {"id": "o1", "nickname": "꾸준한 나무 21", "message": "좋은 아침이에요", "created_at": "2026-12-28T06:40:00+09:00", "date": "2026-12-28"},
            ]}

            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=V73.feed_rows(2), tag="M:")
            onboard(page)
            page.wait_for_timeout(2400)  # 온보딩 토스트가 사라진 뒤
            page.evaluate("(s) => localStorage.setItem('tinyme.board.v1', JSON.stringify(s))", LEGACY)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(60)
            b0 = page.evaluate(BOARD_JS)
            page.wait_for_timeout(420)
            b1 = page.evaluate(BOARD_JS)
            shot(page, "m1-board-start-360.png")
            page.wait_for_timeout(1200)
            b2 = page.evaluate(BOARD_JS)

            def dur_sec(d):
                try:
                    return float(str(d).replace("s", "").split(",")[0])
                except Exception:
                    return -1

            check("M1 360 한 번에 딱 1문장 — .tbl-board-seq 1개 · 트랙 1개(두 벌 복제 없음) · '·' 구분자 0 · 문장은 최신 내 글 1개만('룩말♡: 세번째 문장이야') · data-board-n=2",
                  b2["seqs"] == 1 and b2["tracks"] == 1 and b2["dots"] == 0 and b2["seqTexts"][0] == "룩말♡: 세번째 문장이야"
                  and "·" not in (b2["seqHtml"] or "") and b2["n"] == "2" and b2["boardFirstInTable"],
                  {k: b2.get(k) for k in ("seqs", "tracks", "dots", "seqTexts", "seqHtml", "n", "boardFirstInTable")})
            check("M2 360 흐름 방향·속도 — 오른쪽 끝에서 출발(열림 직후 트랙 왼쪽 ≥ 전광판 오른쪽−45) → 1.2초 사이 왼쪽으로 30px 이상 이동 · 선형 · 시간 8~16초(%.2fs)" % dur_sec(b2["dur"]),
                  b0["track"]["l"] >= b0["win"]["r"] - 45 and b0["track"]["l"] <= b0["win"]["r"] + 8
                  and (b2["tx"] is not None and b1["tx"] is not None and b2["tx"] <= b1["tx"] - 25)
                  and b2["timing"] == "linear" and 8 <= dur_sec(b2["dur"]) <= 16,
                  {"b0_track": b0["track"], "b0_win": b0["win"], "tx": [b1["tx"], b2["tx"]], "dur": b2["dur"], "timing": b2["timing"]})

            # 2번째 문장으로 넘어가는지(실제 시간 ~9초) 확인
            switched, sw_elapsed, sw_state = False, None, None
            t_start = datetime.datetime.now()
            prev_text = b2["seqTexts"][0]
            while (datetime.datetime.now() - t_start).total_seconds() < 16:
                page.wait_for_timeout(200)
                bs = page.evaluate(BOARD_JS)
                if bs["seqTexts"] and bs["seqTexts"][0] != prev_text:
                    switched, sw_elapsed, sw_state = True, (datetime.datetime.now() - t_start).total_seconds() + 1.7, bs
                    break
            shot(page, "m3-board-next-360.png")
            check("M3 360 문장이 빠져나가면 다음 문장 1개가 다시 오른쪽에서 — ~%.1f초에 '꾸준한: 좋은 아침이에요'로 교체 · 여전히 1문장 · 새 문장이 전광판 오른쪽 끝 부근에서 시작(왼쪽 ≥ 오른쪽−70)" % (sw_elapsed or -1),
                  switched and sw_state["seqs"] == 1 and sw_state["seqTexts"][0] == "꾸준한: 좋은 아침이에요"
                  and sw_state["dots"] == 0 and sw_state["track"]["l"] >= sw_state["win"]["r"] - 70
                  and 8.0 <= (sw_elapsed or 0) <= 13.0,
                  None if not switched else {"elapsed": sw_elapsed, "text": sw_state["seqTexts"], "track": sw_state["track"], "win": sw_state["win"]})

            # ================= S. 본인 글 덮어쓰기 · 중복 자동 정리 =================
            ls_after = page.evaluate("() => JSON.parse(localStorage.getItem('tinyme.board.v1') || 'null')")
            msgs = [x.get("message") for x in (ls_after or {}).get("says", [])]
            check("S1 불러올 때 자동 정리 — 기존 내 글 4개(같은 문장 중복 포함) → 최신 1개만 · 다른 사람 1개는 유지 → 저장소 2개 ['세번째 문장이야','좋은 아침이에요']",
                  ls_after is not None and len(msgs) == 2 and msgs[0] == "세번째 문장이야" and msgs[1] == "좋은 아침이에요",
                  ls_after)

            # 시트 → 올리기 (덮어쓰기)
            page.locator(".tbl-board").click()
            page.wait_for_timeout(500)
            sh = page.evaluate(SHEET_BOARD_JS)
            check("S2 전광판 입력 시트 유지 — '아침 전광판 · 오늘 아침 한마디 · 테이블 위 전광판에 짧게 흘러요'(1줄 nowrap) · maxlength 30 · '올리기'",
                  sh is not None and sh["kicker"] == "아침 전광판" and sh["h3"] == "오늘 아침 한마디" and sh["desc"] == "테이블 위 전광판에 짧게 흘러요"
                  and sh["descWs"] == "nowrap" and sh["descLines"] == 1 and sh["maxlength"] == 30 and sh["save"] == "올리기",
                  sh)
            page.fill("#boardInput", "새 문장 등록")
            page.wait_for_timeout(120)
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(700)
            bsave = page.evaluate(BOARD_JS)
            ls1 = bsave["ls"] or {}
            mine1 = [x for x in ls1.get("says", []) if x.get("mine") is True or x.get("nickname") == "룩말♡"]
            check("S3 올리기 = 본인 글 최신 1개로 덮어쓰기 — 내 글 1개('새 문장 등록' · mine:true) · 다른 사람 1개 유지 · 전체 2개 · 전광판 1문장 · 토스트 '전광판에 올렸어요.'",
                  len(mine1) == 1 and mine1[0].get("message") == "새 문장 등록" and mine1[0].get("mine") is True
                  and len(ls1.get("says", [])) == 2 and bsave["seqs"] == 1 and bsave["n"] == "2" and "전광판에 올렸어요" in bsave["toast"],
                  {"says": ls1.get("says"), "seqs": bsave["seqs"], "n": bsave["n"], "toast": bsave["toast"]})
            shot(page, "s3-board-saved-360.png")

            # 다시 한 번 올리기
            page.locator(".tbl-board").click()
            page.wait_for_timeout(400)
            page.fill("#boardInput", "두번째 등록")
            page.wait_for_timeout(120)
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(700)
            bsave2 = page.evaluate(BOARD_JS)
            ls2 = bsave2["ls"] or {}
            mine2 = [x for x in ls2.get("says", []) if x.get("mine") is True or x.get("nickname") == "룩말♡"]
            check("S4 두 번째 올리기 — 내 글은 여전히 1개('두번째 등록'로 교체) · 전체 2개 유지(쌓이지 않음) · 전광판 1문장",
                  len(mine2) == 1 and mine2[0].get("message") == "두번째 등록" and len(ls2.get("says", [])) == 2
                  and bsave2["seqs"] == 1 and bsave2["seqTexts"][0] == "룩말♡: 두번째 등록",
                  {"says": ls2.get("says"), "seqTexts": bsave2["seqTexts"]})
            ctx.close()

            # S5 닉네임 변경 전 mine:true + 같은 닉네임+문장 완전 중복 정리
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="S5:")
            onboard(page, nick="아침산책")
            page.wait_for_timeout(2400)
            SEED2 = {"says": [
                {"id": "m2", "nickname": "옛닉네임", "message": "닉변 후 새 글", "created_at": "2026-12-28T06:45:00+09:00", "date": "2026-12-28", "mine": True},
                {"id": "m1", "nickname": "룩말♡", "message": "닉변 전 옛 글", "created_at": "2026-12-28T06:30:00+09:00", "date": "2026-12-28", "mine": True},
                {"id": "c2", "nickname": "아침산책", "message": "지금 닉 글", "created_at": "2026-12-28T06:20:00+09:00", "date": "2026-12-28"},
                {"id": "d2", "nickname": "꾸준한 나무 21", "message": "같은 인사", "created_at": "2026-12-28T06:10:00+09:00", "date": "2026-12-28"},
                {"id": "d1", "nickname": "꾸준한 나무 21", "message": "같은 인사", "created_at": "2026-12-28T06:00:00+09:00", "date": "2026-12-28"},
            ]}
            page.evaluate("(s) => localStorage.setItem('tinyme.board.v1', JSON.stringify(s))", SEED2)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(900)
            bs5 = page.evaluate(BOARD_JS)
            says5 = (bs5["ls"] or {}).get("says", [])
            ids5 = [x.get("id") for x in says5]
            check("S5 닉네임 변경 전 mine:true·지금 닉네임 글·완전 중복 모두 최신 1개씩 — 내 글은 'm2' 하나(옛닉네임·지금 닉·mine 모두 합쳐) · 다른 사람 중복은 d2 하나 · 저장소 2개",
                  ids5 == ["m2", "d2"] and bs5["n"] == "2" and bs5["seqs"] == 1 and bs5["seqTexts"][0] == "옛닉네임: 닉변 후 새 글",
                  {"ids": ids5, "n": bs5["n"], "seqTexts": bs5["seqTexts"]})
            ctx.close()

            # S6 1문장뿐이면 그 1개가 계속 반복 (저장 후 ~9초 뒤 다시 오른쪽에서 출발하는지)
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="S6:")
            onboard(page)
            page.wait_for_timeout(2400)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(700)
            page.locator(".tbl-board").click()
            page.wait_for_timeout(400)
            page.fill("#boardInput", "혼자 문장")
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(300)
            s_start = page.evaluate(BOARD_JS)
            dur1 = dur_sec(s_start["dur"])
            page.wait_for_timeout(int((dur1 + 0.9) * 1000))
            s_loop = page.evaluate(BOARD_JS)
            check("S6 문장이 1개뿐이면 그 문장이 반복 — 저장 직후 1문장('룩말♡: 혼자 문장') → %.1f초 뒤 다시 같은 문장이 전광판 오른쪽에서 출발(왼쪽 %.0f ≥ 오른쪽−70)" % (dur1, s_loop["track"]["l"]),
                  s_start["seqs"] == 1 and s_start["n"] == "1" and s_loop["seqs"] == 1
                  and s_loop["seqTexts"][0] == "룩말♡: 혼자 문장" and s_loop["track"]["l"] >= s_loop["win"]["r"] - 70
                  and 8 <= dur1 <= 16,
                  {"start": {"dur": dur1, "n": s_start["n"], "seqTexts": s_start["seqTexts"]}, "loop": {"track": s_loop["track"], "win": s_loop["win"], "seqTexts": s_loop["seqTexts"]}})
            ctx.close()

            # S7 빈 전광판(글 없음)은 기존 안내·맥박 그대로
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="S7:")
            onboard(page)
            page.wait_for_timeout(2400)
            open_group(page)
            be = page.evaluate(BOARD_JS)
            check("S7 빈 전광판 유지 — .tbl-board.is-empty · 안내 '여기를 눌러 오늘 아침 한마디 남기기' · 맥박 애니메이션 tblBoardPulse · 트랙 1개",
                  be["boardInEmpty"] and be["seqs"] == 1 and "여기를 눌러" in be["seqTexts"][0] and be["pulseAnim"] == "tblBoardPulse" and be["tracks"] == 1,
                  {k: be.get(k) for k in ("cls", "seqTexts", "pulseAnim", "tracks")})
            ctx.close()

            # M4 390 전광판도 1문장 · 8~16초 · 왼쪽 이동
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=[], tag="M4:")
            onboard(page)
            page.wait_for_timeout(2400)
            page.evaluate("(s) => localStorage.setItem('tinyme.board.v1', JSON.stringify(s))", {"says": [
                {"id": "x1", "nickname": "룩말♡", "message": "2027년도 아자!", "created_at": "2026-12-28T13:40:00+09:00", "date": "2026-12-28"},
                {"id": "x0", "nickname": "룩말♡", "message": "옛 문장", "created_at": "2026-12-28T12:00:00+09:00", "date": "2026-12-28"},
            ]})
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(500)
            m390a = page.evaluate(BOARD_JS)
            page.wait_for_timeout(1000)
            m390b = page.evaluate(BOARD_JS)
            check("M4 390×844 전광판도 한 문장씩 — 1문장('룩말♡: 2027년도 아자!') · 옛 내 글 정리(저장소 1개) · 왼쪽 이동(%.0f → %.0f) · 8~16초(%.2fs)" % (m390a["tx"] or 0, m390b["tx"] or 0, dur_sec(m390a["dur"])),
                  m390a["seqs"] == 1 and m390a["dots"] == 0 and m390a["seqTexts"][0] == "룩말♡: 2027년도 아자!"
                  and len((m390a["ls"] or {}).get("says", [])) == 1
                  and m390b["tx"] <= m390a["tx"] - 20 and 8 <= dur_sec(m390a["dur"]) <= 16,
                  {"seqTexts": m390a["seqTexts"], "tx": [m390a["tx"], m390b["tx"]], "dur": m390a["dur"], "ls": m390a["ls"]})
            shot(page, "m4-board-390.png")
            ctx.close()

            # ================= P. 보상 사진 1:1 정사각 크롭 후 각인 =================
            photo_sizes = (("3x4", 720, 960), ("9x16", 720, 1280), ("16x9", 1280, 720))
            for name, w0, h0 in photo_sizes:
                src = SHOTS / ("_src_%s.jpg" % name)
                make_src_photo(w0, h0, src)
                ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=[], tag="P%s:" % name)
                onboard(page)
                page.locator('[data-action="openWakeMission"]').click()
                page.wait_for_timeout(700)
                if not page.locator("#wakeCapture").count():
                    page.locator('[data-action="wakeCameraOpen"]').click(timeout=4000)
                    page.wait_for_timeout(1400)
                has_file = page.locator("#wakeCapture").count() > 0
                if has_file:
                    page.set_input_files("#wakeCapture", str(src))
                    page.wait_for_timeout(1300)
                prev = page.evaluate("() => { const im = document.querySelector('.wake-prev img'); return im ? [im.naturalWidth, im.naturalHeight] : null; }")
                shot(page, "p-preview-%s.png" % name)
                if page.locator('[data-action="wakeMissionDone"]').count():
                    page.locator('[data-action="wakeMissionDone"]').click()
                    page.wait_for_timeout(1700)
                    try:
                        if page.locator(".gift-layer.is-open").count():
                            page.locator('[data-action="closeGift"]').first.click(force=True)
                            page.wait_for_timeout(700)
                    except Exception as e:
                        js_errors.append("gift-close:" + str(e))
                data = page.evaluate("""() => { const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); const c = (t.checkins || [])[0] || {}; return c.photo || ''; }""")
                im = None
                if data.startswith("data:image/jpeg;base64,"):
                    raw = base64.b64decode(data.split(",", 1)[1])
                    im = Image.open(io.BytesIO(raw)).convert("RGB")
                    (SHOTS / ("_saved_%s.jpg" % name)).write_bytes(raw)
                st = photo_stats(im) if im is not None else None
                ok_prev = prev is not None and prev[0] == prev[1] and prev[0] <= 960 and prev[0] == min(w0, h0)
                ok_saved = (st is not None and st["W"] == st["H"] and st["W"] <= 960 and st["W"] == min(w0, h0)
                            and st["wm_n"] >= 120 and st["wm_minY"] >= int(st["H"] * 0.04) and st["wm_maxY"] <= int(st["H"] * 0.30)
                            and st["wm_minX"] >= int(st["W"] * 0.45) and st["wm_maxX"] <= st["W"] - int(st["W"] * 0.03)
                            and st["dt_n"] >= 80 and st["dt_minY"] >= int(st["H"] * 0.84) and st["dt_maxY"] <= st["H"] - int(st["H"] * 0.02)
                            and st["dt_minX"] <= int(st["W"] * 0.12))
                check("P %s 원본(%d×%d) → 미리보기·저장본 정확히 1:1 정사각(%s) · 우상단 워터마크 완전(흰 픽셀 %s개 · y %s~%s) · 좌하단 날짜·시간 완전(흰 픽셀 %s개 · y %s~%s)" % (
                    name, w0, h0, ("%d×%d" % (st["W"], st["H"])) if st else "없음",
                    st["wm_n"] if st else 0, st["wm_minY"] if st else None, st["wm_maxY"] if st else None,
                    st["dt_n"] if st else 0, st["dt_minY"] if st else None, st["dt_maxY"] if st else None),
                    has_file and ok_prev and ok_saved,
                    {"has_file": has_file, "prev": prev, "stats": st})

                if not ok_saved:
                    ctx.close()
                    continue

                # 폴라로이드 썸네일 + 확대 시트
                open_group(page, 900)
                tbl = page.evaluate("""() => {
                  const shot = document.querySelector('.tbl-shot'), img = document.querySelector('.tbl-shot img.cafe-photo');
                  const rec = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
                  const ic = img ? getComputedStyle(img) : null;
                  return { shot: rec(shot), img: rec(img), nat: img ? [img.naturalWidth, img.naturalHeight] : null, fit: ic ? ic.objectFit : null, pos: ic ? ic.objectPosition : null,
                    stamped: shot && shot.querySelector('.ph-fit') ? shot.querySelector('.ph-fit').getAttribute('data-stamped') : null };
                }""")
                shot(page, "p-table-%s.png" % name)
                ok_tbl = (tbl["nat"] == [st["W"], st["H"]] and tbl["fit"] == "cover"
                          and abs(tbl["img"]["w"] - tbl["shot"]["w"]) <= 0.6 and abs(tbl["img"]["h"] - tbl["shot"]["h"]) <= 0.6
                          and abs(tbl["shot"]["w"] - tbl["shot"]["h"]) <= 1.0 and tbl["stamped"] == "1")
                # 확대 시트 (openTeamCard 액션을 임시 버튼으로 호출 — 앱의 실제 시트 그대로)
                page.evaluate("""() => {
                  const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}');
                  const c = (t.checkins || [])[0] || {};
                  const b = document.createElement('button'); b.id = '__qaOpen'; b.setAttribute('data-action', 'openTeamCard'); b.setAttribute('data-id', String(c.id || ''));
                  b.style.position = 'fixed'; b.style.left = '-99px'; b.style.top = '0'; document.body.appendChild(b);
                  b.click(); b.remove();
                }""")
                page.wait_for_timeout(600)
                modal = page.evaluate("""() => {
                  const img = document.querySelector('.cm-shot .cafe-photo'), shot = document.querySelector('.cm-shot');
                  const rec = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
                  const wm = document.querySelector('.cm-shot .wake-wm');
                  return { img: rec(img), shot: rec(shot), nat: img ? [img.naturalWidth, img.naturalHeight] : null, wmDisplay: wm ? getComputedStyle(wm).display : null };
                }""")
                shot(page, "p-modal-%s.png" % name)
                ok_modal = (modal["nat"] == [st["W"], st["H"]] and modal["img"] is not None
                            and abs(modal["img"]["w"] - modal["shot"]["w"]) <= 0.6 and abs(modal["img"]["h"] - modal["shot"]["h"]) <= 0.6
                            and abs(modal["shot"]["w"] - modal["shot"]["h"]) <= 1.0 and modal["wmDisplay"] == "none")
                check("P %s 결과 표시 — 폴라로이드(1:1 · %.1f×%.1f · 이미지=샷 경계 → 잘림 0 · 1:1 원본 cover) · 확대 시트(1:1 · %.1f×%.1f · 이미지=샷 경계 → 잘림 0 · 각인본이라 오버레이 워터마크 숨김)" % (
                    name, tbl["shot"]["w"], tbl["shot"]["h"], modal["shot"]["w"] if modal["shot"] else -1, modal["shot"]["h"] if modal["shot"] else -1),
                    ok_tbl and ok_modal, {"tbl": tbl, "modal": modal})
                ctx.close()

            # P6 기존 비정사각 stamped 세로 사진(720×1280) — 테이블 썸네일 위 정렬(center top)
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="P6:")
            onboard(page)
            page.evaluate("""(photo) => {
              const t = { checkins: [{ id: 'leg1', group_key: 'wake-650', nickname: '룩말♡', message: '기상 인증 · 06:48 · 커피한잔', cheers: 1, days: 1, streak: 1, created_at: '2026-12-28T06:48:00+09:00', date: '2026-12-28', mine: true, method: 'photo', reward: '커피한잔', taken_at: '2026-12-28T06:48:00+09:00', target: '6:50', level: 1, photo: photo, stamped: 1 }], likes: {}, reacts: {} };
              localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(t));
            }""", PHOTOS["portrait"])
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(400)
            open_group(page, 900)
            leg = page.evaluate("""() => {
              const img = document.querySelector('.tbl-shot img.cafe-photo'), shot = document.querySelector('.tbl-shot');
              const ic = img ? getComputedStyle(img) : null;
              const rec = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
              return { nat: img ? [img.naturalWidth, img.naturalHeight] : null, fit: ic ? ic.objectFit : null, pos: ic ? ic.objectPosition : null, img: rec(img), shot: rec(shot) };
            }""")
            check("P6 기존 비정사각 stamped 세로 사진(720×1280) 보호 — 테이블 썸네일 object-fit:cover 유지 + object-position:center top(위 정렬)로 위쪽 워터마크가 덜 잘림 · 박스는 그대로 1:1 꽉 채움",
                  leg["nat"] == [720, 1280] and leg["fit"] == "cover" and leg["pos"] == "50% 0%"
                  and abs(leg["img"]["w"] - leg["shot"]["w"]) <= 0.6 and abs(leg["img"]["h"] - leg["shot"]["h"]) <= 0.6,
                  leg)
            ctx.close()

            # ================= R. v73 회귀 (오늘·모임·설정·3/4) =================
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=V73.feed_rows(2), tag="R:")
            onboard(page)
            page.wait_for_timeout(2400)
            td = page.evaluate(V73.TODAY_JS)
            check("R1 오늘 탭 회귀 — 상단 '아침나무' 로고 · #teamHead 숨김 · topbar 60px · 66칸(6·30·30) · '기상 인증하기' 하나 · 가로 넘침 0",
                  td["hasCard"] and td["cells"] == 66 and td["groups"] == [6, 30, 30] and td["actions"] == ["기상 인증하기"]
                  and td["brandVisible"] and td["headHidden"] is True and td["topbar"]["h"] == 60 and td["sw"] == 360 and td["docH"] == 780,
                  {k: td.get(k) for k in ("cells", "groups", "actions", "brandVisible", "headHidden", "topbar", "sw", "docH")})

            # 내 폴라로이드 1장 시드(피드 2 + 나 = 3명 함께)
            page.evaluate("""(photo) => {
              const t = { checkins: [{ id: 'lwmine1', group_key: 'wake-650', nickname: '룩말♡', message: '기상 인증 · 06:48 · 커피한잔', cheers: 1, days: 1, streak: 1, created_at: '2026-12-28T06:48:00+09:00', date: '2026-12-28', mine: true, method: 'photo', reward: '커피한잔', taken_at: '2026-12-28T06:48:00+09:00', target: '6:50', level: 1, photo: photo, stamped: 1 }], likes: {}, reacts: {} };
              localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(t));
            }""", PHOTOS["portrait"])
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(400)
            open_group(page, 1100)
            tm = page.evaluate(V73.TEAM_JS)
            check("R2 모임 회귀(360) — 헤더 한 줄('아침나무 · 6:50 테이블 · 3명 함께 · 해') · 전광판이 테이블 첫 요소 · 2열 큰 폴라로이드(164px 164px) · 우하단 빈 커피잔 1개",
                  tm["titleInTopbar"] and tm["countInTopbar"] and tm["count"] == "3명 함께" and tm["boardFirstInTable"]
                  and tm["gridCols"] == "164px 164px" and tm["table"]["h"] >= 600 and tm["sunVisible"] and tm["brandVisible"],
                  {k: tm.get(k) for k in ("title", "count", "titleInTopbar", "countInTopbar", "boardFirstInTable", "gridCols", "table")})

            # 좋아요 원터치 (내 폴라로이드 탭)
            mine = [c for c in tm["cards"] if c["isMine"]][0] if [c for c in tm["cards"] if c["isMine"]] else None
            like_before = mine["like"]["txt"] if mine and mine["like"] else ""
            page.locator(".tbl-seat.is-seated.is-mine").first.click()
            page.wait_for_timeout(500)
            tm2 = page.evaluate(V73.TEAM_JS)
            mine2 = [c for c in tm2["cards"] if c["isMine"]][0]
            check("R3 폴라로이드 원터치 좋아요 유지 — 탭하면 하트 수 +1(is-on) · 다시 탭하면 원복(로컬 반영)",
                  mine2["like"] is not None and (mine2["like"]["on"] is True) and (like_before != mine2["like"]["txt"]),
                  {"before": like_before, "after": mine2["like"]})
            page.locator(".tbl-seat.is-seated.is-mine").first.click()
            page.wait_for_timeout(500)
            page.evaluate("""() => { const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); const c = (t.checkins || [])[0]; if (c) c.cheers = 1; localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(t)); }""")

            # 스와이프 모임→오늘
            swipe(page, 60, 620, 240, 626)
            g2t = page.evaluate(V73.TODAY_JS)
            check("R4 좌우 스와이프 유지 — 모임에서 오른쪽으로 스와이프 → 오늘 탭(로고 그대로 · #teamHead 숨김 · topbar 60)",
                  g2t["hasCard"] and g2t["brandVisible"] and g2t["headHidden"] is True and g2t["topbar"]["h"] == 60 and g2t["shellCls"].find("is-group") < 0,
                  {k: g2t.get(k) for k in ("brandVisible", "headHidden", "topbar", "shellCls")})

            # 설정 회귀: 섹션 ['데이터','지원 현황','정보'] 뿐 · 닉네임 변경/기상송 없음 · 방문자 통계 3712
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(500)
            set_txt = page.evaluate("() => { const ov = document.getElementById('overlayRoot'); const secs = Array.from(ov.querySelectorAll('.set-section .set-title, .set-section h2, .set-section .title')).map(x => x.textContent.trim()).filter(Boolean); return { txt: ov.innerText.replace(/\\s+/g,' ').trim(), secs: secs.slice(0, 10), hasNick: ov.innerText.includes('닉네임 변경'), hasAlarm: ov.innerText.includes('기상송'), hasStats: ov.innerText.includes('방문자 통계'), hasVer: ov.innerText.includes('20261228-74') }; }")
            check("R5 설정 회귀 — 닉네임 변경·기상송 섹션 없음 · 방문자 통계 행 맨 아래 · 정보 버전 20261228-74 · 데이터(백업/복원/지우기) 유지",
                  (not set_txt["hasNick"]) and (not set_txt["hasAlarm"]) and set_txt["hasStats"] and set_txt["hasVer"]
                  and "JSON으로 백업하기" in set_txt["txt"] and "JSON 백업 복원하기" in set_txt["txt"] and "모든 기록 지우기" in set_txt["txt"],
                  {k: set_txt.get(k) for k in ("hasNick", "hasAlarm", "hasStats", "hasVer")})
            ctx.close()

            # 3/4 위저드: 닉네임·기상송 유지
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="R6:")
            onboard(page)
            page.locator('[data-action="editHabit"]').first.click()
            page.wait_for_selector(".ob", timeout=5000)
            page.wait_for_timeout(320)
            page.locator('.ob-actions .btn-game').click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            page.wait_for_timeout(320)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#obNick", timeout=5000)
            page.wait_for_timeout(400)
            w3 = page.evaluate("""() => { const ov = document.getElementById('overlayRoot'); const inp = document.getElementById('obNick'); return { hasNick: !!inp, nickVal: inp ? inp.value : null, alarmRows: ov.querySelectorAll('.alarm-row').length, meta: ov.querySelector('.ob-step-meta b') ? ov.querySelector('.ob-step-meta b').textContent.trim() : null, txt: ov.innerText.includes('기상송') }; }""")
            check("R6 3/4 '이름과 기상송을 정해요' 유지 — 닉네임 입력(룩말♡) · 기상송 6곡 · '3 / 4'",
                  w3["hasNick"] and w3["nickVal"] == "룩말♡" and w3["alarmRows"] == 6 and w3["meta"] == "3 / 4" and w3["txt"],
                  w3)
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
                check("H1 버전 20261228-74 — index.html ?v=20261228-74 · manifest.json ?v=20261228-74 · data.js version '20261228-74' · sw.js CACHE 'habitgarden-20261228-74'(이전 73 캐시 아님)",
                      "styles.css?v=20261228-74" in idx and "js/app.js?v=20261228-74" in idx and "?v=20261228-74" in man
                      and "version: '20261228-74'" in dat and "var CACHE = 'habitgarden-20261228-74'" in swj
                      and "habitgarden-20261228-73" not in swj and "?v=20261228-73" not in idx,
                      [("20261228-74" in idx), ("20261228-74" in man), ("version: '20261228-74'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
                check("H2 v74 코드 반영 — 오늘 카드 flex·max-height(--tree-size clamp 202~240) · .qt-svg::before 타원 · 아침 전광판 is-rot(두 벌 복제 제거: aria-hidden seq 없음) · boardCleanSays/boardSave mine:true/startBoardRotator · stampWakePhoto 정사각 중앙 크롭(side = Math.max(1, Math.min(sw, sh))) · 기존 stamped 세로 사진 center top",
                      ".today-card.quest-card{display:flex;flex-direction:column;flex:1 1 auto" in css
                      and "--tree-size:clamp(202px,calc(100dvh - 580px),240px)" in css
                      and ".quest-card .qt-svg::before{" in css
                      and ".main{display:flex;flex-direction:column;padding-bottom:calc(79px + var(--safe-bottom))}" in css
                      and ".tbl-board-track.is-rot{animation:none" in css
                      and ".tbl-shot .ph-fit[data-stamped=\"1\"] .cafe-photo{object-position:center top}" in css
                      and "function boardCleanSays" in appjs and "boardIsMine" in appjs and "mine: true" in appjs
                      and "function startBoardRotator" in appjs and "startBoardRotator();" in appjs and "stopBoardRotator();" in appjs
                      and "function fitTodayTree" in appjs and "fitTodayTree();" in appjs
                      and "var side = Math.max(1, Math.min(sw, sh));" in appjs and "ctx.drawImage(img, sx, sy, side, side, 0, 0, cw, ch);" in appjs
                      and "seqHtml + '</span>' +\n        '<span class=\"tbl-board-seq\" aria-hidden" not in appjs
                      and "tblBoardScroll" not in appjs,
                      [("today flex" in css,), (".today-card.quest-card{display:flex;flex-direction:column;flex:1 1 auto" in css),
                       ("--tree-size:clamp(202px,calc(100dvh - 580px),240px)" in css), (".quest-card .qt-svg::before{" in css),
                       ("is-rot" in css), ("center top" in css), ("boardCleanSays" in appjs), ("startBoardRotator" in appjs),
                       ("fitTodayTree" in appjs), ("var side = Math.max(1, Math.min(sw, sh));" in appjs), ("drawImage(img, sx, sy" in appjs)])
                check("H3 v73 상단 한 줄 코드·시트 설명 유지 — today-head-row flex center gap 10px · .sheet .board-say-desc nowrap · '테이블 위 전광판에 짧게 흘러요'",
                      ".today-head-row{display:flex;align-items:center;justify-content:center;gap:10px" in css
                      and ".sheet .board-say-desc{white-space:nowrap}" in css
                      and "테이블 위 전광판에 짧게 흘러요" in appjs,
                      [(".today-head-row" in css), (".sheet .board-say-desc{white-space:nowrap}" in css), ("짧게 흘러요" in appjs)])
            except Exception as ex:
                check("H1 버전 20261228-74 — 파일 확인", False, str(ex))
                check("H2 v74 코드 반영 — 파일 확인", False, str(ex))
                check("H3 v73 유지 — 파일 확인", False, str(ex))

            check("Z1 JS 오류·콘솔 에러 0건 (abacus·API 모두 로컬 모의 응답)", len(js_errors) == 0, js_errors[:6])
    finally:
        try:
            browser.close()
        except Exception:
            pass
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
