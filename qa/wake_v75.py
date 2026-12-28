r"""아침나무 v20261228-75 QA —
⓪ 사용자 ChatGPT 피드백 4가지 반영 + 테이블 색감 '1. 밝은 오크' 선택
  ① 오늘 탭 초기 새싹/나무 추가 확대(390→264px · 412→276px · 360→202px 유지) · 짧은 화면·환경 5개·시간 외에서 fitTodayTree() 축소로 스크롤/겹침 0 · 66일 완성 나무도 겹침 0
  ② 아침카페 테이블 색감 → 밝은 오크(Light Oak: #E9D7BC ~ #DFC9A8 ~ #D6BD97 · 은은한 밝은 나뭇결) · 흰 폴라로이드·크림 전광판·커피잔 대비/그림자
  ③ 하단 탭 라벨 '모임' → '아침카페' (상단 '6:50 테이블' · 'N명 함께' 유지) · '모임 테이블' 안내 문구 → '아침카페'
  ④ 인증 문구 따뜻하게 — done '오늘도 성공했어요!' · offtime '늦었지만 함께한 아침' (노란/따뜻한 점 배지 유지)
  추가 지시: 앱 전체 글씨 살짝 확대(+1~1.5px 비율 유지) · 한 줄 고정 요소(헤더·오늘 상단·인증 문구·촬영 시트 안내·전광판 시트 설명·탭 라벨) 줄바꿈/잘림/겹침 0 ·
  360×780 기본/시간 외 스크롤 0 · 카드↔탭바 14px · v74 기능 회귀(전광판 1문장 흐름 · 본인 글 1개 · 1:1 크롭 각인 · 좋아요 · 스와이프 · 설정 · 3/4 닉네임·기상송 · 방문자 통계 3712)
  · 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v75.py [--base URL] [--local]
"""
import argparse
import base64
import datetime
import io
import json
import pathlib
import sys
import urllib.request

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73
import wake_v74 as V74
import wake_v71 as V71

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-75"
SHOTS = ROOT / "qa" / "shots" / "wake75"
OUT = ROOT / "qa" / "wake_v75.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = "2026-12-28"

dt = V73.dt
PHOTOS = V73.PHOTOS
OFFTIME_LOG = V73.OFFTIME_LOG
CAM_INIT = V71.CAM_INIT
NATIVE_INIT = V73.NATIVE_INIT

TITLE_OFF = "늦었지만 함께한 아침"
TITLE_DONE = "오늘도 성공했어요!"
SUB_OFF = "도장 없이 아침카페에 올라갔어요"
CAM_OFF = "시간 외라 도장 없이 아침카페에 올라가요"
TOAST_OFF = "시간 외라 도장 없이 아침카페에 올렸어요."
CAM_IN = "촬영 시각이 사진 아래에 자동으로 찍혀요."
BOARD_DESC = "테이블 위 전광판에 짧게 흘러요"


def rect_int(a, b, pad=0.5):
    """Return True if two rect dicts overlap (with tolerance). Use keys l,r,t,b."""
    if not a or not b:
        return False
    return not (a["r"] <= b["l"] + pad or b["r"] <= a["l"] + pad or a["b"] <= b["t"] + pad or b["b"] <= a["t"] + pad)


TODAY75_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const txtw = el => { if (!el) return null; const rg = document.createRange(); rg.selectNodeContents(el); return +rg.getBoundingClientRect().width.toFixed(1); };
  const m = el => { if (!el) return null; const cs = getComputedStyle(el); const b = el.getBoundingClientRect(); const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2;
    return { txt: el.textContent.replace(/\s+/g, ' ').trim(), fs: cs.fontSize, lh: cs.lineHeight, ws: cs.whiteSpace, w: +b.width.toFixed(1), h: +b.height.toFixed(1),
      lines: +(b.height / lh).toFixed(2), sw: el.scrollWidth, cw: el.clientWidth, sh: el.scrollHeight, ch: el.clientHeight, textW: txtw(el), l: +b.left.toFixed(1), r: +b.right.toFixed(1), t: +b.top.toFixed(1), b: +b.bottom.toFixed(1) }; };
  const q = document.getElementById('questCard');
  const tab = document.getElementById('tabbar');
  if (!q) return { hasCard: false, vw: innerWidth, vh: innerHeight, docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, tabbar: rec(tab) };
  const tree = q.querySelector('.quest-tree'), svg = q.querySelector('.qt-svg');
  const head = q.querySelector('.today-head'), row = q.querySelector('.today-head-row');
  const lv = q.querySelector('.today-level'), hero = q.querySelector('.today-hero'), unit = q.querySelector('.today-hero-unit');
  const guide = q.querySelector('.wake-course'), rp = q.querySelector('.record-panel'), act = q.querySelector('.actions'), btn = q.querySelector('.actions .btn');
  const rsub = q.querySelector('.record-sub'), rpLine = q.querySelector('.rp-line'), mark = q.querySelector('.rp-head .mark');
  const tcs = tree ? getComputedStyle(tree) : null, rcs = row ? getComputedStyle(row) : null;
  const cb = q.getBoundingClientRect(), tb = tab.getBoundingClientRect(), tr = tree.getBoundingClientRect(), sr = svg.getBoundingClientRect();
  const tabs = Array.from(document.querySelectorAll('.tabbar .tab')).map(t => ({ txt: t.textContent.trim(), rect: rec(t),
    label: (() => { const s = t.querySelector('span'); if (!s) return null; const cs = getComputedStyle(s); const b = s.getBoundingClientRect(); return { fs: cs.fontSize, lh: cs.lineHeight, ws: cs.whiteSpace, w: +b.width.toFixed(1), h: +b.height.toFixed(1), sw: s.scrollWidth, cw: s.clientWidth, sh: s.scrollHeight, ch: s.clientHeight }; })() }));
  const toastEl = document.getElementById('toast');
  const qBase = q.querySelector('.qt-base');
  return {
    hasCard: true, vw: innerWidth, vh: innerHeight, docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, scrollY: scrollY,
    card: rec(q), tabbar: rec(tab), gapCardTab: +(tb.top - cb.bottom).toFixed(2), cardH: +cb.height.toFixed(2),
    cardOverflow: q.scrollHeight - q.clientHeight, cardCs: { display: getComputedStyle(q).display, dir: getComputedStyle(q).flexDirection },
    head: rec(head), row: rec(row), lv: rec(lv), hero: rec(hero), unit: rec(unit), tree: rec(tree), svg: rec(svg), guide: rec(guide), rp: rec(rp), act: rec(act), btn: rec(btn),
    rowCs: rcs ? { display: rcs.display, ai: rcs.alignItems, jc: rcs.justifyContent, gap: rcs.gap } : null,
    treeCs: tcs ? { display: tcs.display, ai: tcs.alignItems, jc: tcs.justifyContent, flexGrow: tcs.flexGrow } : null,
    lvM: m(lv), heroM: m(hero), unitM: m(unit), rpHeadM: m(q.querySelector('.rp-head')), rpLineM: m(rpLine), rsubM: m(rsub), guideM: m(guide),
    rpCls: rp ? rp.className : null, rpMarkBg: mark ? getComputedStyle(mark).backgroundColor : null,
    rpMarkDot: mark ? (() => { const ps = getComputedStyle(mark, '::before'); return { w: ps.width, h: ps.height, bg: ps.backgroundColor, content: ps.content }; })() : null,
    svgRatio: +(sr.width / sr.height).toFixed(3), svgW: +sr.width.toFixed(2), svgH: +sr.height.toFixed(2), svgInside: sr.top >= tr.top - 0.5 && sr.bottom <= tr.bottom + 0.5 && sr.left >= tr.left - 0.5 && sr.right <= tr.right + 0.5,
    svgCenterDy: +Math.abs(((sr.top + sr.bottom) / 2) - ((tr.top + tr.bottom) / 2)).toFixed(2),
    cells: q.querySelectorAll('.wc-cell').length, done: q.querySelectorAll('.wc-cell.is-done').length, groups: Array.from(q.querySelectorAll('.wc-grp')).map(g => g.children.length),
    actions: Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    tabs, tabbarH: +tb.height.toFixed(2),
    toast: toastEl ? toastEl.textContent.trim() : '',
    cat: q.querySelector('.today-env-cap') ? q.querySelector('.today-env-cap').textContent.replace(/\s+/g, ' ').trim() : null,
    envN: q.getAttribute('data-env-n'), baseSrc: qBase ? qBase.getAttribute('src') : null, decos: q.querySelectorAll('.qt-deco').length,
    cardTxt: q.innerText.replace(/\s+/g, ' ').trim(),
    hasBanner: !!document.querySelector('.banner, .wake-suggest, .level-suggest, .skip-warn')
  };
}"""

GROUP75_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const q = s => document.querySelector(s);
  const table = q('.tbl-table'), board = q('.tbl-board'), grid = q('.tbl-grid'), tc = table ? getComputedStyle(table) : null;
  const tabel = table ? rec(table) : null, tabb = rec(q('.tabbar'));
  const pola = q('.tbl-pola'), shot = q('.tbl-shot'), cap = q('.tbl-cap'), nick = q('.tbl-nick'), time = q('.tbl-time'), seq = q('.tbl-board-seq');
  const tTrack = board ? board.querySelector('.tbl-board-track') : null;
  let tx = null; if (tTrack && getComputedStyle(tTrack).transform && getComputedStyle(tTrack).transform !== 'none') { const mm = getComputedStyle(tTrack).transform.match(/matrix\(([^)]+)\)/); if (mm) tx = parseFloat(mm[1].split(',')[4]); }
  return {
    table: tabel, tableH: tabel ? tabel.h : null, tableBottomGap: tabel && tabb ? +(tabb.t - tabel.b).toFixed(1) : null,
    tableBg: tc ? tc.backgroundColor : null, tableBgi: tc ? tc.backgroundImage : null, tableShadow: tc ? tc.boxShadow : null,
    tableBeforeBg: table ? getComputedStyle(table, '::before').backgroundImage : null,
    tableAfterShadow: table ? getComputedStyle(table, '::after').boxShadow : null,
    polaBg: pola ? getComputedStyle(pola).backgroundImage : null, polaShadow: pola ? getComputedStyle(pola).boxShadow : null,
    boardBg: board ? getComputedStyle(board).backgroundImage : null, boardShadow: board ? getComputedStyle(board).boxShadow : null,
    boardSeqFs: seq ? getComputedStyle(seq).fontSize : null, boardSeqLh: seq ? getComputedStyle(seq).lineHeight : null, boardSeqH: seq ? +seq.getBoundingClientRect().height.toFixed(1) : null,
    boardBoardH: board ? +board.getBoundingClientRect().height.toFixed(1) : null, boardTxt: board ? board.textContent.replace(/\s+/g, ' ').trim() : null,
    boardSeqs: board ? board.querySelectorAll('.tbl-board-seq').length : 0, boardTracks: board ? board.querySelectorAll('.tbl-board-track').length : 0, boardDots: board ? board.querySelectorAll('.tbl-board-seq i').length : 0,
    tx: tx, boardWin: rec(board ? board.querySelector('.tbl-board-win') : null), boardTrack: rec(tTrack),
    capH: cap ? +cap.getBoundingClientRect().height.toFixed(1) : null, capTxt: cap ? cap.textContent.replace(/\s+/g, ' ').trim() : null, capSh: cap ? cap.scrollHeight : null, capCh: cap ? cap.clientHeight : null,
    nickFs: nick ? getComputedStyle(nick).fontSize : null, timeFs: time ? getComputedStyle(time).fontSize : null, meFs: q('.tbl-me') ? getComputedStyle(q('.tbl-me')).fontSize : null,
    shot: rec(shot), cap: rec(cap), capInsideShot: !!(shot && shot.contains(cap)),
    gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null, grid: rec(grid),
    cupCount: document.querySelectorAll('.tbl-cup-zone .tbl-seat.is-empty').length, cupSvg: !!q('.tbl-cup-svg'),
    boardFirst: !!(table && board && table.firstElementChild === board),
    boardTapeBefore: board ? getComputedStyle(board, '::before').content : null, boardTapeBeforeDisplay: board ? getComputedStyle(board, '::before').display : null,
    boardTapeAfter: board ? getComputedStyle(board, '::after').content : null, boardTapeAfterDisplay: board ? getComputedStyle(board, '::after').display : null,
    polaTapeCount: document.querySelectorAll('.tbl-tape').length, polaTapeW: q('.tbl-tape') ? q('.tbl-tape').offsetWidth : null, polaTapeH: q('.tbl-tape') ? q('.tbl-tape').offsetHeight : null,
    boardInTable: !!(table && board && table.contains(board)),
    txt: document.getElementById('view-group').innerText.replace(/\s+/g, ' ').trim(),
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight, innerH: innerHeight
  };
}"""

SHEET75_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const txtw = el => { if (!el) return null; const rg = document.createRange(); rg.selectNodeContents(el); return +rg.getBoundingClientRect().width.toFixed(1); };
  const m = el => { if (!el) return null; const cs = getComputedStyle(el); const b = el.getBoundingClientRect(); const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2;
    return { txt: el.textContent.replace(/\s+/g, ' ').trim(), fs: cs.fontSize, lh: cs.lineHeight, ws: cs.whiteSpace, w: +b.width.toFixed(1), h: +b.height.toFixed(1), lines: +(b.height / lh).toFixed(2), sw: el.scrollWidth, cw: el.clientWidth, textW: txtw(el), l: +b.left.toFixed(1), r: +b.right.toFixed(1), t: +b.top.toFixed(1), b: +b.bottom.toFixed(1) }; };
  const s = document.querySelector('#sheetRoot .sheet'); if (!s) return null;
  const sb = rec(s);
  const snap = document.querySelector('.wake-cam-snap'), note = document.querySelector('.wake-shot-note'), off = document.querySelector('.wake-offtime-note');
  const foot = document.querySelector('.sheet-foot'), cap = document.querySelector('.wake-prev-cap'), prev = document.querySelector('.wake-prev');
  const bdesc = document.querySelector('.board-say-desc');
  return { sheet: sb, sheetPadB: parseFloat(getComputedStyle(s).paddingBottom) || 0,
    h3: m(s.querySelector('h3')), kicker: m(s.querySelector('.sheet-kicker')), reward: m(s.querySelector('.wake-reward')),
    camNote: m(note), offNote: m(off), snap: rec(snap), foot: rec(foot), prevCap: m(cap), prevImg: rec(prev),
    boardDesc: m(bdesc), boardTitle: m(document.querySelector('#sheetRoot h3')),
    docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, innerH: innerHeight, vw: innerWidth,
    txt: s.innerText.replace(/\s+/g, ' ').trim(),
    closeBtns: s.querySelectorAll('.sheet-close').length, videoW: (() => { const v = document.getElementById('wakeCamVideo'); return v ? v.getBoundingClientRect().width : 0; })(),
    doneBtn: (() => { const b = s.querySelector('[data-action="wakeMissionDone"]'); return b ? b.textContent.trim() : null; })()
  };
}"""

RECORD75_JS = r"""() => {
  const s = document.querySelector('#sheetRoot .sheet'); if (!s) return null;
  const rows = Array.from(s.querySelectorAll('.record-row')).map(r => ({ k: r.querySelector('.rk') ? r.querySelector('.rk').textContent.trim() : '', v: r.querySelector('.rv') ? r.querySelector('.rv').textContent.trim() : '',
    wrap: r.querySelector('.rv') ? (() => { const cs = getComputedStyle(r.querySelector('.rv')); const b = r.querySelector('.rv').getBoundingClientRect(); return { ws: cs.whiteSpace, fs: cs.fontSize, h: +b.height.toFixed(1), lh: cs.lineHeight, w: +b.width.toFixed(1), sw: r.querySelector('.rv').scrollWidth, cw: r.querySelector('.rv').clientWidth }; })() : null }));
  return { h3: s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null, rows, txt: s.innerText.replace(/\s+/g, ' ').trim(),
    btn: s.querySelector('[data-action="openRecord"]') ? s.querySelector('[data-action="openRecord"]').textContent.trim() : null,
    photo: !!s.querySelector('.wake-rec-photo img'), sw: document.documentElement.scrollWidth };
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

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:900]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:500]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(220)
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
        kw = dict(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx = browser.new_context(**kw)
        ctx.add_init_script(CAM_INIT + NATIVE_INIT)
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
        page.wait_for_timeout(180)
        return ctx, page, api

    def onboard(page, purpose="커피한잔", nick="룩말♡"):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(160)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(160)
        if nick is not None:
            page.fill("#obNick", nick)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(200)
        page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def seed_log(page, data, wait=600):
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0];
          h.logs = h.logs || {};
          h.logs['2026-12-28'] = Object.assign({ level: h.currentLevel, mission: 'reward_photo', reward: '커피한잔', at: Date.now() }, o);
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", data)
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(wait)

    def set_envs(page, envs, offtime=None):
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0];
          h.envs = o.envs; h.envChecked = o.envs.map(() => true);
          if (o.off) { h.logs = h.logs || {}; h.logs['2026-12-28'] = Object.assign({ level: h.currentLevel, mission: 'reward_photo', reward: '커피한잔', at: Date.now() }, o.off); }
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", {"envs": envs, "off": offtime})
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(600)

    def one_line(m):
        """m() metrics: nowrap·height == line-height(1줄)·scrollWidth<=clientWidth."""
        if not m:
            return False
        lh = float(str(m["lh"]).replace("px", "")) if "px" in str(m["lh"]) else 0
        return m["ws"] == "nowrap" and abs(m["h"] - lh) <= 0.8 and m["sw"] <= m["cw"] + 0.5

    def header_ok(f):
        """오늘 탭 상단 [1단계] 6:50 기상 한 줄 · 가운데 정렬 · 겹침 0."""
        if not f or not f.get("row") or not f.get("lv") or not f.get("hero") or not f.get("unit"):
            return False, "missing head"
        lv, hero, unit, row = f["lv"], f["hero"], f["unit"], f["row"]
        rc = f["rowCs"] or {}
        lvc, hvc, rowc = (lv["t"] + lv["b"]) / 2, (hero["t"] + hero["b"]) / 2, (row["t"] + row["b"]) / 2
        hf = float(str(f["heroM"]["fs"]).replace("px", ""))
        exp = 42.0 if f["vw"] <= 380 else 44.0
        ok = (
            rc.get("display") == "flex" and rc.get("ai") == "center" and rc.get("jc") == "center" and rc.get("gap") == "10px"
            and f["lvM"]["txt"] == "1단계" and f["lvM"]["fs"] == "12.5px" and f["heroM"]["fs"] == ("%gpx" % exp) and f["unitM"]["fs"] == "16.5px"
            and f["heroM"]["txt"] == "6:50기상" and f["unitM"]["txt"] == "기상" and f["lvM"]["ws"] == "nowrap" and f["heroM"]["ws"] == "nowrap"
            and abs(lvc - hvc) <= 1.5 and abs(rowc - hvc) <= 1.6
            and lv["r"] <= hero["l"] + 0.5 and unit["l"] >= hero["l"] and unit["r"] <= hero["r"] + 0.5 and abs(lv["r"] + 10 - hero["l"]) <= 1.5
            and not rect_int(lv, hero, 0.5)
            and abs(((row["l"] + row["r"]) / 2) - ((f["card"]["l"] + f["card"]["r"]) / 2)) <= 1.0
            and (row["t"] - f["head"]["t"]) <= 1.0
        )
        return ok, {"rowCs": rc, "lv": f["lvM"]["fs"], "hero": f["heroM"]["fs"], "unit": f["unitM"]["fs"], "lvRect": lv, "heroRect": hero}

    def today_base_ok(f, vw, vh, need_actions=True):
        exp_tree = 202 if vw <= 380 else (264 if vw <= 400 else 276)
        if not f or not f.get("hasCard"):
            return False, "missing card"
        ok = (
            f["docH"] == vh and f["scrollY"] == 0 and f["sw"] == vw
            and f["cardCs"]["display"] == "flex" and f["cardCs"]["dir"] == "column"
            and abs(f["card"]["t"] - 74) <= 0.5 and abs(f["gapCardTab"] - 14) <= 0.5 and abs(f["cardH"] - (vh - 74 - 79)) <= 1.2
            and f["cardOverflow"] == 0 and f["tabbarH"] == 65
            and f["treeCs"] and f["treeCs"]["display"] == "flex" and f["treeCs"]["jc"] == "center" and f["treeCs"]["ai"] == "center" and f["treeCs"]["flexGrow"] == "1"
            and f["svgRatio"] == 1 and abs(f["svgW"] - exp_tree) <= 1.2 and abs(f["svgH"] - exp_tree) <= 1.2
            and f["svgInside"] is True and f["svgCenterDy"] <= 1.0
            and f["cells"] == 66 and f["groups"] == [6, 30, 30] and ((not need_actions) or f["actions"] == ["기상 인증하기"])
            and f["head"]["b"] <= f["tree"]["t"] + 0.5 and f["tree"]["b"] <= f["guide"]["t"] + 0.5
            and f["guide"]["b"] <= (f["rp"]["t"] if f["rp"] else f["act"]["t"]) + 0.5
            and len(f["tabs"]) == 2
        )
        return ok, {k: f[k] for k in ("docH", "sw", "scrollY", "card", "gapCardTab", "cardH", "cardOverflow", "tabbarH", "svgW", "svgH", "svgInside", "svgCenterDy", "cells", "groups", "actions", "treeCs")}

    def offtime_ok(f, vw, vh):
        exp_tree = 202 if vw <= 380 else (264 if vw <= 400 else 276)
        if not f or not f.get("rp"):
            return False, "missing rp"
        ok0, d0 = today_base_ok(f, vw, vh)
        # offtime: 하단 버튼이 있으므로 actions ['기상 인증하기'] 그대로 (today_base_ok의 actions 조건도 성립)
        he = f["rpHeadM"]; ln = f["rpLineM"]; sb = f["rsubM"]
        ok = (
            ok0 and f["gapCardTab"] == 14
            and "is-offtime" in (f["rpCls"] or "")
            and he and he["txt"] == ("·" + TITLE_OFF) and ln and ln["txt"] == TITLE_OFF
            and ln["fs"] == "16px" and ln["ws"] == "normal" and ln["sw"] <= ln["cw"] + 0.5 and abs(ln["h"] - float(str(ln["lh"]).replace("px", ""))) <= 0.8
            and he["sw"] <= he["cw"] + 0.5 and he["w"] <= f["rp"]["w"] + 0.5
            and sb and sb["txt"] == SUB_OFF and sb["fs"] == "13px" and sb["ws"] == "nowrap"
            and abs(sb["h"] - float(str(sb["lh"]).replace("px", ""))) <= 0.8 and sb["sw"] <= sb["cw"] + 0.5 and sb["textW"] <= f["rp"]["w"] + 0.5
            and f["rpMarkBg"] == "rgb(246, 231, 190)" and f["rpMarkDot"]["w"] == "5px" and f["rpMarkDot"]["h"] == "5px" and f["rpMarkDot"]["bg"] == "rgb(166, 124, 36)"
            and f["btn"] is not None and f["btn"]["b"] <= f["tabbar"]["t"] - 4
            and abs(f["svgW"] - exp_tree) <= 1.2 and f["svgInside"] is True and f["svgCenterDy"] <= 1.0
            and not rect_int(f["rp"], f["guide"], 0.5) and not rect_int(f["rp"], f["act"], 0.5) and not rect_int(f["head"], f["tree"], 0.5)
        )
        return ok, {"base": None if ok0 else d0, "rpHead": he, "rpLine": ln, "sub": sb, "mark": f["rpMarkBg"], "dot": f["rpMarkDot"], "btn": f["btn"], "tabbar": f["tabbar"], "gap": f["gapCardTab"], "svgW": f["svgW"], "rp": f["rp"], "act": f["act"]}

    def done_ok(f, vw, vh):
        if not f or not f.get("rp"):
            return False, "missing rp"
        ok0, d0 = today_base_ok(f, vw, vh, need_actions=False)
        ln = f["rpLineM"]; he = f["rpHeadM"]
        ok = (
            ok0 and "is-cleared" in (f["rpCls"] or "")
            and ln and ln["txt"] == TITLE_DONE and ln["fs"] == "16px" and ln["sw"] <= ln["cw"] + 0.5
            and abs(ln["h"] - float(str(ln["lh"]).replace("px", ""))) <= 0.8 and he["sw"] <= he["cw"] + 0.5 and he["w"] <= f["rp"]["w"] + 0.5
            and f["actions"] == [] and f["gapCardTab"] == 14
        )
        return ok, {"base": None if ok0 else d0, "rpLine": ln, "rp": f["rp"]}

    def group_header_ok(tm, gs, vw):
        ti, co, sun, br, hl = tm.get("titleRect"), tm.get("countRect"), tm.get("sunRect"), tm.get("brandRect"), tm.get("headlineRect")
        if not (ti and co and sun and br and hl):
            return False, "missing header parts"
        ok = (
            tm["titleInTopbar"] and tm["countInTopbar"] and tm["title"] == "6:50 테이블"
            and tm["titleScrollW"] <= tm["titleClientW"] + 0.5
            and tm["countWs"] == "nowrap" and co["h"] <= float(tm["countFontSize"].replace("px", "")) * 1.45
            and br["r"] <= ti["l"] + 0.5 and ti["r"] <= co["l"] + 0.5 and co["r"] <= sun["l"] - 3
            and not rect_int(br, ti, 0.5) and not rect_int(ti, co, 0.5) and not rect_int(co, sun, 0.5)
            and tm["topbar"]["h"] == 60 and tm["topbar"]["t"] == 0
            and abs(((br["t"] + br["b"]) / 2) - ((sun["t"] + sun["b"]) / 2)) <= 1.5
            and abs(((ti["t"] + ti["b"]) / 2) - ((sun["t"] + sun["b"]) / 2)) <= 1.5
            and abs(((co["t"] + co["b"]) / 2) - ((sun["t"] + sun["b"]) / 2)) <= 8
            and sun["l"] > 0 and sun["r"] <= vw
            and gs["sw"] == vw
        )
        return ok, {"title": tm.get("title"), "count": tm.get("count"), "ti": ti, "co": co, "sun": sun, "br": br, "hl": hl, "titleFs": tm.get("titleFontSize"), "countFs": tm.get("countFontSize"), "topbar": tm.get("topbar")}

    def oak_ok(gs):
        bgi = gs["tableBgi"] or ""
        ok = (
            gs["tableBg"] == "rgb(226, 206, 174)"
            and "rgb(233, 215, 188)" in bgi and "rgb(223, 201, 168)" in bgi and "rgb(214, 189, 151)" in bgi
            and ("rgb(124, 90, 50)" in bgi or "rgba(124, 90, 50" in bgi or "rgba(124, 90, 50," in bgi)
            and "rgb(196, 145, 97)" not in bgi and "rgb(206, 156, 107)" not in bgi and "rgb(200, 149, 101)" not in bgi
            and "rgba(74, 48, 22, 0.44)" in (gs["polaShadow"] or "") and gs["polaBg"] and "rgb(255, 254, 251)" in gs["polaBg"]
            and gs["boardBg"] and "rgba(255, 251, 240" in gs["boardBg"] and gs["boardShadow"] and "rgba(88, 60, 30" in gs["boardShadow"]
            and gs["cupCount"] == 1 and gs["cupSvg"]
        )
        return ok, {"tableBg": gs["tableBg"], "tableBgi": bgi[:520], "polaShadow": gs["polaShadow"], "polaBg": gs["polaBg"], "boardBg": gs["boardBg"], "boardShadow": gs["boardShadow"]}

    def nowrap_ok(m, inner_w, label):
        if not m:
            return False, "missing " + label
        lh = float(str(m["lh"]).replace("px", ""))
        ok = (m["ws"] == "nowrap" and abs(m["h"] - lh) <= 0.8 and m["sw"] <= m["cw"] + 0.5 and m["textW"] is not None and m["textW"] <= inner_w + 1.0 and m["l"] >= 19 and m["r"] <= m["l"] + inner_w + 40)
        return ok, m

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ================= A. 오늘 탭 — 360×780 · 390×844 · 412×915 =================
            for vw, vh in ((360, 780), (390, 844), (412, 915)):
                ctx, page, api = new_ctx(browser, vw=vw, vh=vh, tag="A%d:" % vw)
                onboard(page)
                page.wait_for_timeout(2200)
                f = page.evaluate(TODAY75_JS)
                okb, detb = today_base_ok(f, vw, vh)
                okh, deth = header_ok(f)
                exp_tree = 202 if vw <= 380 else (264 if vw <= 400 else 276)
                check("A1 %d×%d 기본 — 카드↔탭바 14px(탭바 65) · 스크롤·넘침 0 · 새싹 %dpx 정사각·스테이지 가운데(중심오차 %.2f) · 66칸(6·30·30) · '기상 인증하기' 하나 · 상단 [1단계] 6:50 기상 한 줄 · 글씨 12.5/42~44/16.5px" % (
                    vw, vh, exp_tree, f["svgCenterDy"] if f else -1),
                    okb and okh, {"base": None if okb else detb, "head": None if okh else deth})
                check("A1h %d×%d 탭 라벨 '오늘' · '아침카페' — 2개 · 11.5px · 한 줄 · 탭바 65px" % (vw, vh),
                    len(f["tabs"]) == 2 and [t["txt"] for t in f["tabs"]] == ["오늘", "아침카페"]
                    and all(t["label"]["fs"] == "11.5px" and t["label"]["sw"] <= t["label"]["cw"] + 0.5 and t["label"]["sh"] <= t["label"]["ch"] + 1 for t in f["tabs"])
                    and f["tabbarH"] == 65,
                    f["tabs"])
                shot(page, "a1-basic-%dx%d.png" % (vw, vh))

                seed_log(page, OFFTIME_LOG)
                f2 = page.evaluate(TODAY75_JS)
                oko, deto = offtime_ok(f2, vw, vh)
                check("A2 %d×%d 시간 외 — 제목 '늦었지만 함께한 아침' 1줄(16px, 노란 점 5px) · '도장 없이 아침카페에 올라갔어요' 1줄(13px nowrap) · 카드↔탭바 14px · 버튼 탭바 위 · 새싹 %dpx 정사각·잘림 0 · 스크롤 0" % (
                    vw, vh, f2["svgW"] if f2 else -1), oko, None if oko else deto)
                shot(page, "a2-offtime-%dx%d.png" % (vw, vh))

                page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0];
                  h.logs['2026-12-28'] = { status: 'done', met: true, minutes: 0, level: h.currentLevel, mission: 'reward_photo', reward: '커피한잔', at: Date.now() }; localStorage.setItem('tinyme.v1', JSON.stringify(s)); }""")
                page.reload(wait_until="networkidle"); page.wait_for_selector("#questCard", timeout=6000); page.wait_for_timeout(600)
                f3 = page.evaluate(TODAY75_JS)
                okd, detd = done_ok(f3, vw, vh)
                check("A3 %d×%d 기상 성공 — '오늘도 성공했어요!' 16px 1줄 · 노란 점 없음(세이지 ✓) · 카드↔탭바 14px · 스크롤 0 · 새싹 %dpx 정사각" % (
                    vw, vh, f3["svgW"] if f3 else -1), okd, None if okd else detd)
                shot(page, "a3-done-%dx%d.png" % (vw, vh))

                # 66일 완성 나무 — 83일 중 17일 거름(5일 연속 제안 배너 없음) + 66일 성공
                page.evaluate("""() => {
                  const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0]; h.createdAt = '2026-10-01';
                  h.logs = {}; const end = Date.UTC(2026, 11, 28);
                  for (let i = 0; i < 83; i++) { const d = new Date(end - (82 - i) * 86400000); const k = d.toISOString().slice(0, 10);
                    h.logs[k] = (i % 5 === 0) ? { status: 'missed', met: false, minutes: 0, level: h.currentLevel, reason: '몸이 좋지 않았어요', at: Date.now() }
                      : { status: 'done', met: true, minutes: 0, level: h.currentLevel, mission: 'reward_photo', reward: '커피한잔', at: Date.now() }; }
                  localStorage.setItem('tinyme.v1', JSON.stringify(s));
                }""")
                page.reload(wait_until="networkidle"); page.wait_for_selector("#questCard", timeout=6000); page.wait_for_timeout(700)
                f4 = page.evaluate(TODAY75_JS)
                ok4 = (f4["hasCard"] and not f4["hasBanner"] and f4["done"] == 66 and "tree.webp" in (f4["baseSrc"] or "") and f4["decos"] == 30
                       and f4["svgRatio"] == 1 and abs(f4["svgW"] - exp_tree) <= 1.2 and f4["svgInside"] is True and f4["svgCenterDy"] <= 1.0
                       and f4["docH"] == vh and f4["sw"] == vw and f4["card"]["b"] <= f4["tabbar"]["t"] + 0.5 and f4["cardOverflow"] == 0
                       and f4["head"]["b"] <= f4["tree"]["t"] + 0.5 and f4["tree"]["b"] <= f4["guide"]["t"] + 0.5
                       and not rect_int(f4["tree"], f4["head"], 0.5) and not rect_int(f4["tree"], f4["guide"], 0.5)
                       and f4["rpLineM"] and f4["rpLineM"]["txt"] == TITLE_DONE and abs(f4["rpLineM"]["h"] - float(str(f4["rpLineM"]["lh"]).replace("px", ""))) <= 0.8 and f4["rpLineM"]["sw"] <= f4["rpLineM"]["cw"] + 0.5)
                check("A4 %d×%d 66일 완성 나무 — 큰 나무(30열매) %dpx 정사각·스테이지 가운데 · 상단 환경 체크·하단 도장판과 겹침 0 · 도장 66칸 · '오늘도 성공했어요!' 1줄 · 스크롤 0(완성 리셋 버튼은 카드 아래)" % (
                    vw, vh, exp_tree), ok4,
                    {k: f4[k] for k in ("hasBanner", "done", "baseSrc", "decos", "svgW", "svgInside", "svgCenterDy", "docH", "gapCardTab", "cardOverflow", "card", "tabbar", "head", "tree", "guide", "rpLineM")})
                shot(page, "a4-day66-%dx%d.png" % (vw, vh))
                ctx.close()

            # A5 360×780 극단: 환경 5개 + 시간 외
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="A5:")
            onboard(page)
            set_envs(page, ["11시 50분 전에 자기", "핸드폰 멀리 두기", "아침에 마실 물컵을 정수기 옆에 두기", "주말에도 비슷하게 일어나기", "알람을 침대 멀리 두기"], OFFTIME_LOG)
            f5 = page.evaluate(TODAY75_JS)
            ok5 = (f5["docH"] == 780 and f5["scrollY"] == 0 and f5["sw"] == 360 and abs(f5["gapCardTab"] - 14) <= 0.5 and f5["cardOverflow"] == 0
                   and f5["svgRatio"] == 1 and f5["svgInside"] is True and 120 <= f5["svgW"] <= 202
                   and f5["btn"]["b"] <= f5["tabbar"]["t"] - 4 and f5["rpLineM"]["txt"] == TITLE_OFF and one_line(f5["rsubM"])
                   and f5["envN"] == "5")
            check("A5 360×780 환경 5개+시간 외 극단 — 스크롤 0 · 카드↔탭바 14px · 버튼 탭바 위 · 새싹이 스테이지에 맞게 정사각 축소(%dpx, 잘림 0) · 안내 1줄" % (f5["svgW"] if f5 else -1),
                  ok5, {k: f5[k] for k in ("docH", "gapCardTab", "svgW", "svgInside", "svgRatio", "cardOverflow", "btn", "tabbar")} if f5 else None)
            shot(page, "a5-5env-offtime-360.png")
            ctx.close()

            # ================= B. 아침카페(모임) 탭 — 360 · 390 · 412 =================
            for vw, vh in ((360, 780), (390, 844), (412, 915)):
                ctx, page, api = new_ctx(browser, vw=vw, vh=vh, rows=V73.feed_rows(3), tag="B%d:" % vw)
                onboard(page)
                page.wait_for_timeout(2200)
                page.evaluate("""(photo) => {
                  const t = { checkins: [{ id: 'lwmine1', group_key: 'wake-650', nickname: '룩말♡', message: '기상 인증 · 06:48 · 커피한잔', cheers: 1, days: 1, streak: 1, created_at: '2026-12-28T06:48:00+09:00', date: '2026-12-28', mine: true, method: 'photo', reward: '커피한잔', taken_at: '2026-12-28T06:48:00+09:00', target: '6:50', level: 1, photo: photo, stamped: 1 }], likes: {}, reacts: {} };
                  localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(t));
                  localStorage.setItem('tinyme.board.v1', JSON.stringify({ says: [{ id: 'bs1', nickname: '룩말♡', message: '좋은 아침이에요', created_at: '2026-12-28T06:40:00+09:00', date: '2026-12-28', mine: true }] }));
                }""", PHOTOS["portrait"])
                page.reload(wait_until="networkidle"); page.wait_for_selector("#questCard", timeout=6000); page.wait_for_timeout(400)
                page.locator(".tab[data-view='group']").click(); page.wait_for_timeout(1000)
                tm = page.evaluate(V73.TEAM_JS)
                gs = page.evaluate(GROUP75_JS)
                okg, detg = group_header_ok(tm, gs, vw)
                check("B1 %d×%d 아침카페 헤더 한 줄 — '🌳 아침나무 · 6:50 테이블 · 4명 함께 · [해]' 겹침·잘림 0 · 상단바 60px · 탭 라벨 '아침카페'" % (vw, vh),
                      okg and tm["count"] == "4명 함께" and tm["brandVisible"] and tm["sunVisible"]
                      and [t["label"] and t["label"]["fs"] for t in page.evaluate(TODAY75_JS)["tabs"]] == ["11.5px", "11.5px"],
                      detg)
                oko, deto = oak_ok(gs)
                check("B2 %d×%d 밝은 오크 테이블 — 배경 rgb(226,206,174) · 그라데이션 #E9D7BC/#DFC9A8/#D6BD97 · 은은한 밝은 나뭇결 · 진한 갈색(#C49161·#CE9C6B) 제거 · 흰 폴라로이드·크림 전광판·커피잔 그림자/대비 유지" % (vw, vh),
                      oko, None if oko else deto)
                cards = tm["cards"]
                gcols = (tm["gridCols"] or "").split()
                okc = (len(gcols) == 2 and gcols[0] == gcols[1] and 150 <= float(gcols[0].replace("px", "")) <= 200 and len(cards) == 4 and tm["seated"] == 4 and tm["empties"] == 1
                       and all(c["shot"] and c["cap"] and c["cap"]["insidePola"] and c["cap"]["offH"] == 24 and c["cap"]["scrollW"] <= c["cap"]["clientW"] + 1 for c in cards)
                       and gs["nickFs"] == "13px" and gs["timeFs"] == "11.5px" and gs["meFs"] == "10px"
                       and gs["cupCount"] == 1 and gs["boardFirst"] and gs["boardSeqs"] == 1 and gs["boardTracks"] == 1 and gs["boardDots"] == 0
                       and gs["boardSeqFs"] == "12.5px" and abs(gs["boardSeqH"] - 32) <= 1.0
                       and gs["tableH"] >= 590 and gs["sw"] == vw)
                # 폴라로이드끼리 겹침 0
                rects = [c["pola"]["rect"] for c in cards if c["pola"]]
                no_overlap = all(not rect_int(rects[i], rects[j]) for i in range(len(rects)) for j in range(i + 1, len(rects)))
                check("B3 %d×%d 폴라로이드·전광판 — 2열 큰 폴라로이드 4장(겹침 0) · 흰 여백 캡션 24px 한 줄(닉 13px · 시각 11.5px · '나' 10px) · 사진 1:1 꽉 채움 · 빈 커피잔 1개 · 전광판 한 문장(12.5px) · 테이블 높이 %dpx" % (
                    vw, vh, gs["tableH"] or 0), okc and no_overlap,
                    {"gridCols": tm["gridCols"], "seated": tm["seated"], "empties": tm["empties"], "nickFs": gs["nickFs"], "timeFs": gs["timeFs"], "boardSeqFs": gs["boardSeqFs"], "boardSeqH": gs["boardSeqH"], "tableH": gs["tableH"], "no_overlap": no_overlap,
                     "caps": [c["cap"]["offH"] if c["cap"] else None for c in cards]})
                tape_ok = (gs["boardTapeBefore"] in ("none", "", None) or gs["boardTapeBeforeDisplay"] == "none")
                tape_ok = tape_ok and (gs["boardTapeAfter"] in ("none", "", None) or gs["boardTapeAfterDisplay"] == "none")
                check("B5 %d×%d 아침 전광판 위 마스킹 테이프 2개 제거 — 전광판 ::before/::after 테이프 없음(content none/display none) · 폴라로이드 사진 카드 테이프 %d개는 그대로(36×12px)" % (vw, vh, gs["polaTapeCount"]),
                      tape_ok and gs["polaTapeCount"] == 4 and abs((gs["polaTapeW"] or 0) - 36) <= 0.5 and abs((gs["polaTapeH"] or 0) - 12) <= 0.5,
                      {"before": gs["boardTapeBefore"], "beforeDisplay": gs["boardTapeBeforeDisplay"], "after": gs["boardTapeAfter"], "afterDisplay": gs["boardTapeAfterDisplay"], "polaTapes": gs["polaTapeCount"], "w": gs["polaTapeW"], "h": gs["polaTapeH"]})
                shot(page, "b1-group-%dx%d.png" % (vw, vh))
                ctx.close()

            # B4 360 헤더 최장 상태 — '빈 테이블' & '12명 함께'
            for label, n, exp in (("빈 테이블", 0, "빈 테이블"), ("12명 함께", 12, "12명 함께")):
                ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=V73.feed_rows(n), tag="B4%s:" % label)
                onboard(page); page.wait_for_timeout(2200)
                page.locator(".tab[data-view='group']").click(); page.wait_for_timeout(900)
                tm = page.evaluate(V73.TEAM_JS); gs = page.evaluate(GROUP75_JS)
                okg, detg = group_header_ok(tm, gs, 360)
                check("B4 360 헤더 '%s' — 한 줄 · 겹침·잘림 0 · 상단바 60px" % exp, okg and tm["count"] == exp, detg)
                ctx.close()

            # ================= C. 시트·문구·탭·설정 =================
            # C1 전광판 시트 설명(360 · 390 · 412)
            for vw, vh in ((360, 780), (390, 844), (412, 915)):
                ctx, page, api = new_ctx(browser, vw=vw, vh=vh, rows=[], tag="C1%d:" % vw)
                onboard(page); page.wait_for_timeout(2200)
                page.locator(".tab[data-view='group']").click(); page.wait_for_timeout(800)
                page.locator(".tbl-board").click(); page.wait_for_timeout(600)
                sh = page.evaluate(SHEET75_JS)
                inner_w = sh["sheet"]["w"] - 40.0
                okd, detd = nowrap_ok(sh["boardDesc"], inner_w, "boardDesc")
                check("C1 %d×%d '오늘 아침 한마디' 시트 — 설명 '%s' 14px 한 줄(nowrap · 글자 폭 %.1f ≤ %.0f) · 제목 22px 한 줄 · 가로 넘침 0" % (
                    vw, vh, BOARD_DESC, (sh["boardDesc"] or {}).get("textW") or -1, inner_w),
                    okd and sh["boardDesc"]["txt"] == BOARD_DESC and sh["boardDesc"]["fs"] == "14px"
                    and sh["boardTitle"]["txt"] == "오늘 아침 한마디" and sh["boardTitle"]["fs"] == "22px" and sh["boardTitle"]["h"] <= 33 and sh["sw"] <= vw,
                    detd)
                if vw == 360:
                    shot(page, "c1-board-sheet-360.png")
                ctx.close()

            # C2·C3·C4 카메라 뷰(시간 안/밖) · 미리보기 · 저장 · 기록 시트 — 360
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="C234:")
            onboard(page); page.wait_for_timeout(2200)
            page.locator('[data-action="openWakeMission"]').click(); page.wait_for_timeout(500)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click(); page.wait_for_selector("#wakeCamVideo", timeout=6000); page.wait_for_timeout(800)
            shi = page.evaluate(SHEET75_JS)
            inner_w = shi["sheet"]["w"] - 40.0
            oki, deti = nowrap_ok(shi["camNote"], inner_w, "camNote")
            gap_snap = round(shi["camNote"]["t"] - shi["snap"]["b"], 1) if shi["camNote"] and shi["snap"] else None
            check("C2 360 시간 안 카메라 뷰 — 안내 '%s' 12px 한 줄(nowrap · 글자 폭 %.1f ≤ %.0f) · '찰칵'과 %.1fpx · 영상 표시" % (
                CAM_IN, (shi["camNote"] or {}).get("textW") or -1, inner_w, gap_snap or -1),
                oki and shi["camNote"]["txt"] == CAM_IN and shi["camNote"]["fs"] == "12px" and gap_snap is not None and 8 <= gap_snap <= 12
                and shi["videoW"] > 0 and shi["sw"] <= 360 and shi["closeBtns"] == 1,
                deti)
            page.locator('[data-action="closeSheet"]').first.click(); page.wait_for_timeout(400)

            # 시간 밖(10:24)
            page.clock.set_fixed_time(dt(10, 24, 20)); page.wait_for_timeout(200)
            page.reload(wait_until="networkidle"); page.wait_for_selector("#questCard", timeout=6000); page.wait_for_timeout(500)
            page.locator('[data-action="openWakeMission"]').click(); page.wait_for_timeout(500)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click(); page.wait_for_selector("#wakeCamVideo", timeout=6000); page.wait_for_timeout(800)
            shc = page.evaluate(SHEET75_JS)
            okc, detc = nowrap_ok(shc["camNote"], inner_w, "camNote")
            gap_snap2 = round(shc["camNote"]["t"] - shc["snap"]["b"], 1) if shc["camNote"] and shc["snap"] else None
            check("C3 360 시간 밖(10:24) 라이브 카메라 뷰 — 안내 '%s' 12px 한 줄(nowrap · 글자 폭 %.1f ≤ %.0f) · '찰칵'과 %.1fpx · 겹침 0 · v71 긴 문구 없음" % (
                CAM_OFF, (shc["camNote"] or {}).get("textW") or -1, inner_w, gap_snap2 or -1),
                okc and shc["camNote"]["txt"] == CAM_OFF and shc["camNote"]["fs"] == "12px" and gap_snap2 is not None and 8 <= gap_snap2 <= 12
                and "모임 테이블" not in shc["txt"] and "기상 시각" not in shc["txt"] and shc["sw"] <= 360,
                detc)
            shot(page, "c3-cam-offtime-360.png")

            # 찰칵 → 미리보기
            page.locator('.sheet [data-action="wakeCamSnap"]').click(); page.wait_for_timeout(1500)
            shp = page.evaluate(SHEET75_JS)
            okp, detp = nowrap_ok(shp["offNote"], inner_w, "offNote")
            gap_cap = round(shp["offNote"]["t"] - shp["prevCap"]["b"], 1) if shp["offNote"] and shp["prevCap"] else None
            gap_foot = round(shp["foot"]["t"] - shp["offNote"]["b"], 1) if shp["offNote"] and shp["foot"] else None
            check("C4 360 시간 밖 미리보기 — 안내 '%s' 13px 한 줄(nowrap · 글자 폭 %.1f ≤ %.0f) · 캡션과 %.1fpx · 버튼과 %.1fpx · '기록 저장하기'" % (
                CAM_OFF, (shp["offNote"] or {}).get("textW") or -1, inner_w, gap_cap or -1, gap_foot or -1),
                okp and shp["offNote"]["txt"] == CAM_OFF and shp["offNote"]["fs"] == "13px"
                and gap_cap is not None and 8 <= gap_cap <= 14 and gap_foot is not None and 14 <= gap_foot <= 24
                and shp["doneBtn"] == "기록 저장하기" and not rect_int(shp["offNote"], shp["foot"]) and shp["sw"] <= 360,
                detp)
            shot(page, "c4-preview-offtime-360.png")

            # 기록 저장하기 → 토스트 · 오늘 카드
            page.locator('.sheet [data-action="wakeMissionDone"]').click(); page.wait_for_timeout(800)
            fa = page.evaluate(TODAY75_JS)
            check("C5 360 '기록 저장하기' 직후 — 토스트 '%s' · 오늘 카드 '늦었지만 함께한 아침' + '%s' 1줄 · 도장 0 · '기상 인증하기' 유지 · 카드↔탭바 14px · 스크롤 0" % (TOAST_OFF, SUB_OFF),
                  fa["toast"].startswith(TOAST_OFF) and fa["done"] == 0 and fa["rpLineM"] and fa["rpLineM"]["txt"] == TITLE_OFF and one_line(fa["rsubM"])
                  and fa["rsubM"]["txt"] == SUB_OFF and fa["actions"] == ["기상 인증하기"] and fa["docH"] == 780 and abs(fa["gapCardTab"] - 14) <= 0.5,
                  {"toast": fa["toast"], "rpLine": fa["rpLineM"]["txt"] if fa["rpLineM"] else None, "rsub": fa["rsubM"]["txt"] if fa["rsubM"] else None, "gap": fa["gapCardTab"], "docH": fa["docH"]})
            shot(page, "c5-today-after-save-360.png")

            # 오늘 기록 시트
            page.evaluate("""() => { const b = document.createElement('button'); b.id = 'qaOpenRec'; b.setAttribute('data-action', 'openHabitRecordSheet');
              b.style.cssText = 'position:fixed;left:-999px;top:0'; document.body.appendChild(b); b.click(); b.remove(); }""")
            page.wait_for_timeout(600)
            rec = page.evaluate(RECORD75_JS)
            rmap = {r["k"]: r["v"] for r in (rec or {}).get("rows", [])}
            check("C6 360 오늘 기록 시트 — 상태 '늦었지만 함께한 아침' · 안내 '시간 외라 도장 없이 아침카페에 올렸어요' · '모임 테이블' 없음 · 시간 외 사진 표시 · '다시 기록하기' · 가로 넘침 0",
                  rec and rmap.get("상태") == TITLE_OFF and rmap.get("안내") == "시간 외라 도장 없이 아침카페에 올렸어요"
                  and "모임 테이블" not in (rec["txt"] or "") and "시간 외 기상 기록" not in (rec["txt"] or "")
                  and rec["photo"] and rec["btn"] == "다시 기록하기" and rec["sw"] <= 360,
                  rec and [rec["rows"], rec["photo"], rec["btn"]])
            ctx.close()

            # C7 설정 · 3/4 온보딩 (360)
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="C7:")
            onboard(page); page.wait_for_timeout(2200)
            page.locator('[data-action="openSettings"]').click(); page.wait_for_timeout(600)
            st = page.evaluate(V73.SETTINGS_JS)
            check("C7 360 설정 — 버전 20261228-75 · 닉네임 변경·기상송 없음 · 데이터(백업/복원/지우기) · 방문자 통계 맨 아래 · 가로 넘침 0",
                  st and st["version"] == "20261228-75" and (not st["hasNickTxt"]) and (not st["hasAlarmWord"]) and st["statsInLast"]
                  and "JSON으로 백업하기" in st["txt"] and "모든 기록 지우기" in st["txt"] and st["sw"] <= 360,
                  st and {k: st.get(k) for k in ("version", "hasNickTxt", "hasAlarmWord", "statsInLast", "sw")})
            page.locator('[data-action="closeSettings"]').click(); page.wait_for_timeout(400)
            page.locator('[data-action="editHabit"]').first.click(); page.wait_for_selector(".ob", timeout=5000); page.wait_for_timeout(300)
            page.locator('.ob-actions .btn-game').click(); page.wait_for_selector(".ob .rule5-step", timeout=5000); page.wait_for_timeout(300)
            page.locator('.ob-actions [data-action="obNext"]').click(); page.wait_for_selector("#obNick", timeout=5000); page.wait_for_timeout(400)
            w3 = page.evaluate("""() => { const ov = document.getElementById('overlayRoot'); const inp = document.getElementById('obNick');
              return { hasNick: !!inp, nickVal: inp ? inp.value : null, alarmRows: ov.querySelectorAll('.alarm-row').length, meta: ov.querySelector('.ob-step-meta b') ? ov.querySelector('.ob-step-meta b').textContent.trim() : null,
                sw: document.documentElement.scrollWidth, nickLabel: ov.querySelector('.ob-nick h2') ? ov.querySelector('.ob-nick h2').textContent.trim() : null }; }""")
            check("C8 360 3/4 '이름과 기상송을 정해요' 유지 — 닉네임 입력(룩말♡) · 기상송 6곡 · '3 / 4' · 가로 넘침 0",
                  w3["hasNick"] and w3["nickVal"] == "룩말♡" and w3["alarmRows"] == 6 and w3["meta"] == "3 / 4" and w3["sw"] <= 360 and w3["nickLabel"] == "닉네임",
                  w3)
            shot(page, "c8-onboard-3-360.png")
            ctx.close()

            # ================= D. v74 회귀 — 전광판 1문장 흐름 · 좋아요 · 스와이프 =================
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=V73.feed_rows(2), tag="D:")
            onboard(page); page.wait_for_timeout(2200)
            page.evaluate("""(s) => localStorage.setItem('tinyme.board.v1', JSON.stringify(s))""", {"says": [
                {"id": "b2", "nickname": "룩말♡", "message": "한 문장만 흘러요", "created_at": "2026-12-28T06:45:00+09:00", "date": "2026-12-28"},
                {"id": "o1", "nickname": "꾸준한 나무 21", "message": "좋은 아침이에요", "created_at": "2026-12-28T06:40:00+09:00", "date": "2026-12-28"}]})
            page.locator(".tab[data-view='group']").click(); page.wait_for_timeout(500)
            b1 = page.evaluate(V73.BOARD_SHEET_JS) if False else None
            g1 = page.evaluate(GROUP75_JS)
            page.wait_for_timeout(1100)
            g2 = page.evaluate(GROUP75_JS)
            dur = None
            try:
                bj = page.evaluate(V74.BOARD_JS)
                dur = float(str(bj["dur"]).replace("s", "").split(",")[0])
                seq_txt = bj["seqTexts"]
                seqs, tracks, dots, timing = bj["seqs"], bj["tracks"], bj["dots"], bj["timing"]
            except Exception:
                seq_txt, seqs, tracks, dots, timing = [g1["boardTxt"]], g1["boardSeqs"], g1["boardTracks"], g1["boardDots"], "linear"
            check("D1 v74 회귀 — 전광판 한 번에 1문장('룩말♡: 한 문장만 흘러요') · 두 벌 복제/'·' 없음 · 1.1초 사이 왼쪽 이동(%.0f → %.0f) · 8~16초(%.2fs)" % (g1["tx"] or 0, g2["tx"] or 0, dur or -1),
                  seqs == 1 and tracks == 1 and dots == 0 and seq_txt[0] == "룩말♡: 한 문장만 흘러요" and "·" not in (seq_txt[0] or "")
                  and g1["tx"] is not None and g2["tx"] is not None and g2["tx"] <= g1["tx"] - 25 and dur is not None and 8 <= dur <= 16,
                  {"seqs": seqs, "tracks": tracks, "dots": dots, "seq": seq_txt, "tx": [g1["tx"], g2["tx"]], "dur": dur})

            # 내 폴라로이드 시드 → 좋아요 → 스와이프
            page.evaluate("""(photo) => { const t = { checkins: [{ id: 'lwmine1', group_key: 'wake-650', nickname: '룩말♡', message: '기상 인증 · 06:48 · 커피한잔', cheers: 1, days: 1, streak: 1, created_at: '2026-12-28T06:48:00+09:00', date: '2026-12-28', mine: true, method: 'photo', reward: '커피한잔', taken_at: '2026-12-28T06:48:00+09:00', target: '6:50', level: 1, photo: photo, stamped: 1 }], likes: {}, reacts: {} };
              localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(t)); }""", PHOTOS["portrait"])
            page.reload(wait_until="networkidle"); page.wait_for_selector("#questCard", timeout=6000); page.wait_for_timeout(400)
            page.locator(".tab[data-view='group']").click(); page.wait_for_timeout(1000)
            tm1 = page.evaluate(V73.TEAM_JS)
            mine = [c for c in tm1["cards"] if c["isMine"]][0]
            page.locator(".tbl-seat.is-seated.is-mine").first.click(); page.wait_for_timeout(500)
            tm2 = page.evaluate(V73.TEAM_JS)
            mine2 = [c for c in tm2["cards"] if c["isMine"]][0]
            check("D2 v74 회귀 — 폴라로이드 원터치 좋아요 토글(하트 +1 · is-on) · 사진 1:1 꽉 채움 · 캡션 '%s' 한 줄" % (mine["cap"]["txt"] if mine["cap"] else ""),
                  mine2["like"] is not None and mine2["like"]["on"] is True and mine["like"] is not None and mine["like"]["txt"] != mine2["like"]["txt"]
                  and mine["img"] is not None and mine["img"]["css"]["objectFit"] == "cover" and abs(mine["img"]["rect"]["w"] - mine["shot"]["rect"]["w"]) <= 0.6,
                  {"before": mine["like"], "after": mine2["like"]})
            swipe(page, 60, 620, 240, 626)
            td = page.evaluate(V73.TODAY_JS)
            check("D3 v74 회귀 — 아침카페에서 오른쪽 스와이프 → 오늘 탭(로고 표시 · 상단바 60px · 66칸)",
                  td["hasCard"] and td["brandVisible"] and td["headHidden"] is True and td["topbar"]["h"] == 60 and td["cells"] == 66
                  and td["shellCls"].find("is-group") < 0,
                  {k: td.get(k) for k in ("brandVisible", "headHidden", "topbar", "shellCls")})
            ctx.close()

            # D4 보상 사진 1:1 정사각 크롭 각인 (v74 회귀, 3:4 세로 1장)
            src = SHOTS / "_src_3x4.jpg"
            V74.make_src_photo(720, 960, src)
            browser_nocam = p.chromium.launch()
            ctx, page, api = new_ctx(browser_nocam, vw=390, vh=844, tag="D4:")
            onboard(page)
            page.locator('[data-action="openWakeMission"]').click(); page.wait_for_timeout(700)
            if not page.locator("#wakeCapture").count():
                page.locator('[data-action="wakeCameraOpen"]').click(timeout=4000); page.wait_for_timeout(1200)
            if page.locator("#wakeCapture").count():
                page.set_input_files("#wakeCapture", str(src)); page.wait_for_timeout(1300)
            elif page.locator(".wake-cam-snap").count():
                page.locator(".wake-cam-snap").click(); page.wait_for_timeout(1400)
            prev = page.evaluate("() => { const im = document.querySelector('.wake-prev img'); return im ? [im.naturalWidth, im.naturalHeight] : null; }")
            if page.locator('[data-action="wakeMissionDone"]').count():
                page.locator('[data-action="wakeMissionDone"]').click(); page.wait_for_timeout(1800)
                try:
                    if page.locator(".gift-layer.is-open").count():
                        page.locator('[data-action="closeGift"]').first.click(force=True); page.wait_for_timeout(700)
                except Exception as e:
                    js_errors.append("gift-close:" + str(e))
            data = page.evaluate("""() => { const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); const c = (t.checkins || [])[0] || {}; return c.photo || ''; }""")
            im = None; st = None
            if data.startswith("data:image/jpeg;base64,"):
                raw = base64.b64decode(data.split(",", 1)[1]); im = Image.open(io.BytesIO(raw)).convert("RGB"); st = V74.photo_stats(im)
            check("D4 v74 회귀 — 보상 사진 원본 720×960 → 미리보기·저장본 1:1 정사각(720×720) · 우상단 워터마크·좌하단 날짜·시간 완전",
                  prev == [720, 720] and st is not None and st["W"] == st["H"] == 720 and st["wm_n"] >= 120 and st["dt_n"] >= 80
                  and st["wm_minY"] >= int(720 * 0.04) and st["wm_maxY"] <= int(720 * 0.30) and st["dt_minY"] >= int(720 * 0.84),
                  {"prev": prev, "stats": st})
            ctx.close()
            browser_nocam.close()

            # ================= H. 버전 · 코드 반영 =================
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
                check("H1 버전 20261228-75 — index.html ?v=20261228-75 · manifest.json ?v=20261228-75 · data.js version '20261228-75' · sw.js CACHE 'habitgarden-20261228-75'(이전 74 캐시 아님)",
                      "styles.css?v=20261228-75" in idx and "js/app.js?v=20261228-75" in idx and "?v=20261228-75" in man
                      and "version: '20261228-75'" in dat and "var CACHE = 'habitgarden-20261228-75'" in swj
                      and "habitgarden-20261228-74" not in swj and "?v=20261228-74" not in idx,
                      [("20261228-75" in idx), ("20261228-75" in man), ("version: '20261228-75'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
                check("H2 새싹 확대·밝은 오크·탭명·문구 코드 — --tree-size clamp 202~276px · 오크 #E9D7BC/#DFC9A8/#D6BD97·#E2CEAE(진한 #C49161·#CE9C6B 없음) · index 탭 '아침카페' · data i18n '아침카페' · groupLabel '아침카페'",
                      "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css
                      and "background-color:#E2CEAE" in css and "linear-gradient(180deg, #E9D7BC 0%, #DFC9A8 35%, #D6BD97 70%, #E9D7BC 100%)" in css
                      and "#C49161" not in css.split("v20261228-75")[-1] and "#CE9C6B" not in css.split("v20261228-75")[-1]
                      and "<span>아침카페</span>" in idx and "aria-label=\"아침카페\"" in idx
                      and "group: '아침카페'" in dat and "return '아침카페';" in appjs
                      and ".tbl-board::before,.tbl-board::after{display:none;content:none}" in css,
                      [("clamp276" , "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css), ("oak", "background-color:#E2CEAE" in css), ("tab", "<span>아침카페</span>" in idx)])
                check("H3 따뜻한 문구 코드 — '오늘도 성공했어요!' · '늦었지만 함께한 아침' · '도장 없이 아침카페에 올라갔어요' · '시간 외라 도장 없이 아침카페에 올라가요' · '시간 외라 도장 없이 아침카페에 올렸어요' · '아침카페 닉네임' · 예전 '오늘도 해냈어요!'/'모임 테이블' 없음",
                      "line = '오늘도 성공했어요!';" in appjs and "늦었지만 함께한 아침</span>" in appjs and "도장 없이 아침카페에 올라갔어요" in appjs
                      and appjs.count("시간 외라 도장 없이 아침카페에 올라가요") == 2 and "toast('시간 외라 도장 없이 아침카페에 올렸어요.');" in appjs
                      and "아침카페 닉네임" in appjs and "오늘도 해냈어요!" not in appjs
                      and "시간 외라 도장 없이 모임 테이블" not in appjs and "도장 없이 모임 테이블" not in appjs and "<p class=\"sheet-kicker\">모임 닉네임" not in appjs,
                      [("done", "line = '오늘도 성공했어요!';" in appjs), ("off", "늦었지만 함께한 아침</span>" in appjs), ("sub", "도장 없이 아침카페에 올라갔어요" in appjs)])
                # 타이포그래피 확대: 대표 값 +1~1.5px, SVG 워터마크(22.5/7.2)는 그대로
                typo_checks = [
                    ("body 17px", "font-size:17px;\n  line-height:1.6;" in css),
                    (".rp-head 16px", ".rp-head{display:inline-flex;align-items:center;justify-content:center;gap:8px;font-size:16px" in css),
                    (".record-sub 13px", ".record-sub{margin-top:3px;font-size:13px" in css),
                    (".sheet .sheet-desc 14px", ".sheet .sheet-desc{font-size:14px" in css),
                    (".tab 11.5px", "color:#9AA096;font-size:11.5px" in css),
                    (".wc-labels 10.5px", ".wc-labels span{text-align:center;font-size:10.5px" in css),
                    (".tbl-nick 13px", ".tbl-nick{min-width:0;font-size:13px" in css),
                    (".tbl-time 11.5px", ".tbl-time{flex:0 0 auto;font-size:11.5px" in css),
                    (".tbl-board-seq 12.5px", ".tbl-board-seq{display:inline-block;padding-right:2.2em;font-size:12.5px" in css),
                    (".wake-shot-note 12px", ".wake-shot-note{margin-top:9px;text-align:center;font-size:12px" in css),
                    (".wake-offtime-note 13px", ".wake-offtime-note{margin-top:10px;text-align:center;font-size:13px" in css),
                    (".today-hero 44px", ".today-hero.today-hero-clock{margin-top:5px;font-size:44px" in css),
                    (".today-level 12.5px", "border:1px solid var(--sage-line);font-size:12.5px;font-weight:800;line-height:1" in css),
                    ("watermark untouched 22.5px/7.2px", ".wake-wm-name{fill:currentColor;font-family:var(--sans);font-size:22.5px" in css and ".wake-wm-sub{fill:currentColor;font-family:var(--sans);font-size:7.2px" in css),
                    ("tab padding keep 65", ".tab{padding:8px 0 5px}" in css),
                ]
                check("H4 전체 글씨 살짝 확대(+1~1.5px) — " + " · ".join(k for k, v in typo_checks if v) + (" · 누락: " + str([k for k, v in typo_checks if not v]) if any(not v for k, v in typo_checks) else ""),
                      all(v for k, v in typo_checks), [k for k, v in typo_checks if not v])
            except Exception as ex:
                check("H1 버전 20261228-75 — 파일 확인", False, str(ex))
                check("H2 새싹 확대·밝은 오크·탭명·문구 코드", False, str(ex))
                check("H3 따뜻한 문구 코드", False, str(ex))
                check("H4 전체 글씨 확대 코드", False, str(ex))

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
