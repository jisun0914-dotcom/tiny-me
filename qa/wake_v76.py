r"""아침나무 v20261228-76 QA —
⓪ 사용자 캡처(1000015146) 요청: `"저거없애고 메인화면글씨만좀더키워볼까"`
  ① 보상 사진 찍기 '미리보기' 화면에서 사진 아래 두 줄 삭제 —
     `2026.12.28 15:42` 캡션(.wake-prev-cap) + `시간 외라 도장 없이 아침카페에 올라가요`(.wake-offtime-note) 0개.
     미리보기에는 큰 버튼('기록 저장하기' / '기상 인증 완료')과 '사진 다시 찍기' 링크만.
     (라이브 카메라 뷰 '찰칵' 아래 한 줄 안내 .wake-shot-note 는 그대로)
  ② 미리보기 사진 좌우 어두운 배경 띠 0px — .wake-prev { aspect-ratio:1/1 } + img { width:100%; height:100%; object-fit:cover }.
     prev 1:1 · img 가 테두리 안쪽을 빈틈없이 꽉 채움(img.w = prev.w − 2px).
  ③ 오늘 메인 화면 핵심 글씨 한 단계 더 확대 —
     큰 시각 45px(≤380)/47px · '기상' 18.5px · '1단계' 알약 14px(높이 26px) · 환경 캡션 14.5px ·
     '0 / 66일' 13.5px · '6일/30일/30일' 12.5px · 인증 문구 제목 18px · 설명 14.5px ·
     '기상 인증하기' 버튼 18.5px · 우상단 '수정' 14px.
  ④ 360×780 · 390×844 · 412×915 모두 한 줄 요소 줄바꿈·잘림·겹침 0 ·
     360×780 기본/시간 외 스크롤 0 · 카드↔탭바 14px · 새싹 202/264/276px 유지.
  ⑤ v75 회귀 — 밝은 오크 테이블 · 탭명 '아침카페' · 전광판 테이프 2개 제거 · 한 문장 순차 흐름 ·
     본인 글 최신 1개 · 보상 사진 1:1 정사각 크롭 각인 · 2열 큰 폴라로이드 · 4단계 온보딩 3/4 닉네임·기상송 ·
     설정 중복 제거 · 방문자 통계 3712 · 버전 20261228-76.
  · 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v76.py [--base URL] [--local]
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
import wake_v75 as V75
import wake_v71 as V71

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-76"
SHOTS = ROOT / "qa" / "shots" / "wake76"
OUT = ROOT / "qa" / "wake_v76.json"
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
CAM_IN = "촬영 시각이 사진 아래에 자동으로 찍혀요."
ENV2 = ["11시 50분 전에 자기", "핸드폰 멀리 두기"]


def rect_int(a, b, pad=0.5):
    if not a or not b:
        return False
    return not (a["r"] <= b["l"] + pad or b["r"] <= a["l"] + pad or a["b"] <= b["t"] + pad or b["b"] <= a["t"] + pad)


TODAY76_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const txtw = el => { if (!el) return null; const rg = document.createRange(); rg.selectNodeContents(el); return +rg.getBoundingClientRect().width.toFixed(1); };
  const m = el => { if (!el) return null; const cs = getComputedStyle(el); const b = el.getBoundingClientRect(); const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2;
    return { txt: el.textContent.replace(/\s+/g, ' ').trim(), fs: cs.fontSize, lh: cs.lineHeight, ws: cs.whiteSpace, w: +b.width.toFixed(1), h: +b.height.toFixed(1),
      lines: +(b.height / lh).toFixed(2), sw: el.scrollWidth, cw: el.clientWidth, sh: el.scrollHeight, ch: el.clientHeight, textW: txtw(el), l: +b.left.toFixed(1), r: +b.right.toFixed(1), t: +b.top.toFixed(1), b: +b.bottom.toFixed(1) }; };
  const q = document.getElementById('questCard');
  const tab = document.getElementById('tabbar');
  if (!q) return { hasCard: false, vw: innerWidth, vh: innerHeight, docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth };
  const tree = q.querySelector('.quest-tree'), svg = q.querySelector('.qt-svg');
  const top = q.querySelector('.quest-top'), edit = q.querySelector('.quest-edit');
  const head = q.querySelector('.today-head'), row = q.querySelector('.today-head-row');
  const lv = q.querySelector('.today-level'), hero = q.querySelector('.today-hero'), unit = q.querySelector('.today-hero-unit');
  const env = q.querySelector('.today-env-cap'), envItems = Array.from(q.querySelectorAll('.today-env-cap .tec-item'));
  const guide = q.querySelector('.wake-course'), wcCount = q.querySelector('.wc-count'), wcLabels = Array.from(q.querySelectorAll('.wc-labels span'));
  const rp = q.querySelector('.record-panel'), rpHead = q.querySelector('.rp-head'), mark = q.querySelector('.rp-head .mark'), rpLine = q.querySelector('.rp-line'), rsub = q.querySelector('.record-sub');
  const act = q.querySelector('.actions'), btn = q.querySelector('.actions .btn');
  const tcs = tree ? getComputedStyle(tree) : null, rcs = row ? getComputedStyle(row) : null;
  const cb = q.getBoundingClientRect(), tb = tab.getBoundingClientRect(), tr = tree.getBoundingClientRect(), sr = svg.getBoundingClientRect();
  const tabs = Array.from(document.querySelectorAll('.tabbar .tab')).map(t => ({ txt: t.textContent.trim(),
    label: (() => { const s = t.querySelector('span'); if (!s) return null; const cs = getComputedStyle(s); const b = s.getBoundingClientRect(); return { fs: cs.fontSize, w: +b.width.toFixed(1), h: +b.height.toFixed(1), sw: s.scrollWidth, cw: s.clientWidth }; })() }));
  const toastEl = document.getElementById('toast');
  const qBase = q.querySelector('.qt-base');
  return {
    hasCard: true, vw: innerWidth, vh: innerHeight, docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, scrollY: scrollY,
    card: rec(q), tabbar: rec(tab), cardBottom: +cb.bottom.toFixed(2), gapCardTab: +(tb.top - cb.bottom).toFixed(2), cardH: +cb.height.toFixed(2),
    cardOverflow: q.scrollHeight - q.clientHeight, cardCs: { display: getComputedStyle(q).display, dir: getComputedStyle(q).flexDirection },
    top: rec(top), editM: m(edit), head: rec(head), row: rec(row), lv: rec(lv), hero: rec(hero), unit: rec(unit),
    tree: rec(tree), svg: rec(svg), guide: rec(guide), rp: rec(rp), act: rec(act), btn: rec(btn),
    rowCs: rcs ? { display: rcs.display, ai: rcs.alignItems, jc: rcs.justifyContent, gap: rcs.gap } : null,
    treeCs: tcs ? { display: tcs.display, ai: tcs.alignItems, jc: tcs.justifyContent, flexGrow: tcs.flexGrow } : null,
    lvM: m(lv), heroM: m(hero), unitM: m(unit), envM: env ? { ...m(env), dir: getComputedStyle(env).flexDirection, items: envItems.length } : null,
    envItems: envItems.map(el => ({ ...m(el), rect: rec(el), before: (() => { const ps = getComputedStyle(el, '::before'); return { content: ps.content, fs: ps.fontSize }; })() })),
    wcCountM: m(wcCount), wcLabelsM: wcLabels.map(m), wcLabelsRect: rec(q.querySelector('.wc-labels')),
    guideM: m(guide), rpHeadM: m(rpHead), rpLineM: m(rpLine), rsubM: m(rsub),
    rpMarkBg: mark ? getComputedStyle(mark).backgroundColor : null, rpMarkWh: mark ? [mark.offsetWidth, mark.offsetHeight] : null,
    rpMarkDot: mark ? (() => { const ps = getComputedStyle(mark, '::before'); return { w: ps.width, h: ps.height, bg: ps.backgroundColor }; })() : null,
    btnM: m(btn), btnTxt: btn ? btn.textContent.replace(/\s+/g, ' ').trim() : null,
    rpCls: rp ? rp.className : null,
    svgRatio: +(sr.width / sr.height).toFixed(3), svgW: +sr.width.toFixed(2), svgH: +sr.height.toFixed(2),
    svgInside: sr.top >= tr.top - 0.5 && sr.bottom <= tr.bottom + 0.5 && sr.left >= tr.left - 0.5 && sr.right <= tr.right + 0.5,
    svgCenterDy: +Math.abs(((sr.top + sr.bottom) / 2) - ((tr.top + tr.bottom) / 2)).toFixed(2),
    cells: q.querySelectorAll('.wc-cell').length, done: q.querySelectorAll('.wc-cell.is-done').length, groups: Array.from(q.querySelectorAll('.wc-grp')).map(g => g.children.length),
    actions: Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    tabs, tabbarH: +tb.height.toFixed(2),
    toast: toastEl ? toastEl.textContent.trim() : '',
    envN: q.getAttribute('data-env-n'), baseSrc: qBase ? qBase.getAttribute('src') : null, decos: q.querySelectorAll('.qt-deco').length,
    cardTxt: q.innerText.replace(/\s+/g, ' ').trim(),
    hasBanner: !!document.querySelector('.banner, .wake-suggest, .level-suggest, .skip-warn')
  };
}"""

SHEET76_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const m = el => { if (!el) return null; const cs = getComputedStyle(el); const b = el.getBoundingClientRect();
    return { txt: el.textContent.replace(/\s+/g, ' ').trim(), fs: cs.fontSize, lh: cs.lineHeight, w: +b.width.toFixed(1), h: +b.height.toFixed(1), sw: el.scrollWidth, cw: el.clientWidth, l: +b.left.toFixed(1), r: +b.right.toFixed(1), t: +b.top.toFixed(1), b: +b.bottom.toFixed(1) }; };
  const s = document.querySelector('#sheetRoot .sheet'); if (!s) return null;
  const sb = rec(s);
  const prev = s.querySelector('.wake-prev'), img = s.querySelector('.wake-prev img');
  const foot = s.querySelector('.sheet-foot'), btn = foot ? foot.querySelector('.btn') : null;
  const retake = s.querySelector('.wake-retake');
  const note = s.querySelector('.wake-shot-note'), snap = s.querySelector('.wake-cam-snap');
  const all = Array.from(s.children).map(el => el.className || el.tagName);
  const P = rec(prev), I = rec(img), F = rec(foot), BTN = rec(btn), R = rec(retake);
  return {
    sheet: sb, sheetScrollH: s.scrollHeight, sheetClientH: s.clientHeight, sheetOverflow: s.scrollHeight - s.clientHeight, sheetPadB: parseFloat(getComputedStyle(s).paddingBottom) || 0,
    prev: P, img: I, imgFit: img ? getComputedStyle(img).objectFit : null, imgDisp: img ? getComputedStyle(img).display : null,
    imgNatural: img ? [img.naturalWidth, img.naturalHeight] : null,
    prevCs: prev ? { aspect: getComputedStyle(prev).aspectRatio, disp: getComputedStyle(prev).display, bg: getComputedStyle(prev).backgroundColor } : null,
    foot: F, btn: BTN, btnM: m(btn), retake: R, retakeM: m(retake),
    h3: m(s.querySelector('h3')), kicker: m(s.querySelector('.sheet-kicker')), reward: m(s.querySelector('.wake-reward')),
    camNote: m(note), snap: rec(snap),
    capCount: s.querySelectorAll('.wake-prev-cap').length, offNoteCount: s.querySelectorAll('.wake-offtime-note').length,
    prevAll: s.querySelectorAll('.wake-prev').length, pCount: s.querySelectorAll('p').length,
    pTxts: Array.from(s.querySelectorAll('p')).map(p => p.textContent.replace(/\s+/g, ' ').trim()),
    all, txt: s.innerText.replace(/\s+/g, ' ').trim(),
    sw: document.documentElement.scrollWidth, vw: innerWidth, vh: innerHeight,
    closeBtns: s.querySelectorAll('.sheet-close').length,
    videoW: (() => { const v = document.getElementById('wakeCamVideo'); return v ? v.getBoundingClientRect().width : 0; })(),
    doneBtn: btn ? btn.textContent.replace(/\s+/g, ' ').trim() : null,
    gapImgFoot: (P && F) ? +(F.t - P.b).toFixed(1) : null,
    gapFootRetake: (F && R) ? +(R.t - F.b).toFixed(1) : null,
    retakeGapBottom: R ? +(innerHeight - R.b).toFixed(1) : null,
    imgFillL: (P && I) ? +(I.l - P.l).toFixed(1) : null, imgFillR: (P && I) ? +(P.r - I.r).toFixed(1) : null,
    imgFillT: (P && I) ? +(I.t - P.t).toFixed(1) : null, imgFillB: (P && I) ? +(P.b - I.b).toFixed(1) : null, imgFillW: (P && I) ? +(I.w - P.w).toFixed(1) : null, imgFillH: (P && I) ? +(I.h - P.h).toFixed(1) : null,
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

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:1200]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:600]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(220)
        page.screenshot(path=str(SHOTS / name))

    def new_ctx(browser, vw=360, vh=780, rows=None, tag="", clock=None):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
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

    def set_log(page, data, wait=600):
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0];
          h.logs = h.logs || {};
          h.logs['2026-12-28'] = Object.assign({ level: h.currentLevel, mission: 'reward_photo', reward: '따뜻한 물 한 잔', at: Date.now() }, o);
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", data)
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(wait)

    def set_envs(page, envs, offtime=None):
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0];
          h.envs = o.envs; h.envChecked = o.envs.map(() => true);
          if (o.off) { h.logs = h.logs || {}; h.logs['2026-12-28'] = Object.assign({ level: h.currentLevel, mission: 'reward_photo', reward: '따뜻한 물 한 잔', at: Date.now() }, o.off); }
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", {"envs": envs, "off": offtime})
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(600)

    def one_line(m):
        if not m:
            return False
        lh = float(str(m["lh"]).replace("px", "")) if "px" in str(m["lh"]) else 0
        return abs(m["h"] - lh) <= 0.8 and m["sw"] <= m["cw"] + 0.6

    def header76_ok(f):
        """오늘 상단 [1단계] 6:50 기상 한 줄 · v76 글씨(알약 14px/높이 26 · 시각 45/47px · 기상 18.5px) · 겹침 0."""
        if not f or not f.get("row") or not f.get("lv") or not f.get("hero") or not f.get("unit"):
            return False, "missing head"
        lv, hero, unit, row = f["lv"], f["hero"], f["unit"], f["row"]
        rc = f["rowCs"] or {}
        lvc, hvc, rowc = (lv["t"] + lv["b"]) / 2, (hero["t"] + hero["b"]) / 2, (row["t"] + row["b"]) / 2
        exp_hero = "45px" if f["vw"] <= 380 else "47px"
        ok = (
            rc.get("display") == "flex" and rc.get("ai") == "center" and rc.get("jc") == "center" and rc.get("gap") == "10px"
            and f["lvM"]["txt"] == "1단계" and f["lvM"]["fs"] == "14px" and f["lvM"]["ws"] == "nowrap" and abs(lv["h"] - 26) <= 0.6
            and f["heroM"]["fs"] == exp_hero and f["heroM"]["ws"] == "nowrap" and f["heroM"]["txt"] == "6:50기상"
            and f["unitM"]["fs"] == "18.5px" and f["unitM"]["txt"] == "기상"
            and one_line(f["heroM"])
            and abs(lvc - hvc) <= 1.5 and abs(rowc - hvc) <= 1.6
            and lv["r"] <= hero["l"] + 0.5 and unit["l"] >= hero["l"] and unit["r"] <= hero["r"] + 0.5 and abs(lv["r"] + 10 - hero["l"]) <= 1.5
            and not rect_int(lv, hero, 0.5)
            and abs(((row["l"] + row["r"]) / 2) - ((f["card"]["l"] + f["card"]["r"]) / 2)) <= 1.0
            and (row["t"] - f["head"]["t"]) <= 1.0 and abs(row["h"] - hero["h"]) <= 0.6
            and f["row"]["w"] <= f["card"]["w"]
        )
        return ok, {"rowCs": rc, "lv": f["lvM"], "hero": f["heroM"], "unit": f["unitM"], "lvRect": lv, "heroRect": hero}

    def env76_ok(f):
        """환경 캡션(항목마다 14.5px · 한 줄 · 카드 안쪽 폭 안) + 줄 간격."""
        items = f.get("envItems") or []
        if not items:
            return False, "no env items"
        inner_w = f["card"]["w"] - 2 * 16.0 if f["vw"] <= 380 else f["card"]["w"] - 2 * 18.0
        ok = True
        bad = []
        for e in items:
            lh = float(str(e["lh"]).replace("px", ""))
            good = (e["fs"] == "14.5px" and e["sw"] <= e["cw"] + 0.6 and abs(e["h"] - (lh + 4.0)) <= 0.8
                    and e["textW"] <= inner_w + 0.5 and e["rect"]["l"] >= f["card"]["l"] and e["rect"]["r"] <= f["card"]["r"])
            if not good:
                ok = False
                bad.append(e)
        # 각 항목은 세로 한 줄씩, 서로 겹치지 않음
        rects = [e["rect"] for e in items]
        overlap = any(rect_int(rects[i], rects[i + 1], 0.2) for i in range(len(rects) - 1))
        env = f.get("envM") or {}
        ok = ok and (not overlap) and env.get("fs") == "14.5px" and env.get("dir") == "column"
        return ok, {"items": [{"txt": e["txt"], "fs": e["fs"], "w": e["w"], "h": e["h"], "sw": e["sw"], "cw": e["cw"], "textW": e["textW"]} for e in items], "overlap": overlap, "bad": bad[:2]}

    def base76_ok(f, vw, vh, need_actions=True, exp_tree=None):
        if exp_tree is None:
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
        return ok, {k: f.get(k) for k in ("docH", "sw", "scrollY", "card", "gapCardTab", "cardH", "cardOverflow", "tabbarH", "svgW", "svgH", "svgInside", "svgCenterDy", "cells", "groups", "actions", "head", "tree", "guide", "rp", "act")}

    def typo76_ok(f):
        """오늘 카드 핵심 글씨 크기(v76) + 한 줄 고정 요소."""
        E = f["editM"]; C = f["wcCountM"]; L = f["wcLabelsM"]; B = f["btnM"]
        ok = (
            E and E["txt"] == "수정" and E["fs"] == "14px" and E["sh"] <= E["ch"] + 1 and E["sw"] <= E["cw"] + 0.5 and E["textW"] <= 34
            and C and C["fs"] == "13.5px" and C["txt"] == "0 / 66일" and one_line(C) and C["textW"] <= C["cw"] + 0.5
            and len(L) == 3 and [x["txt"] for x in L] == ["6일", "30일", "30일"]
            and all(x["fs"] == "12.5px" and x["sw"] <= x["cw"] + 1.0 and abs(x["h"] - float(str(x["lh"]).replace("px", ""))) <= 0.8 for x in L)
            and B and B["fs"] == "18.5px" and B["txt"] == "기상 인증하기" and B["sh"] <= B["ch"] + 1 and B["sw"] <= B["cw"] + 0.5 and B["textW"] <= B["cw"]
            and f["btn"] and abs(f["btn"]["h"] - 58) <= 0.6
            and f["tree"]["b"] <= f["guide"]["t"] + 0.5 and not rect_int(f["top"], f["head"], 0.5)
        )
        return ok, {"edit": E, "wcCount": C, "labels": L, "btn": B, "top": f["top"], "head": f["head"]}

    def offtime76_ok(f, vw, vh):
        if not f or not f.get("rp"):
            return False, "missing rp"
        ok0, d0 = base76_ok(f, vw, vh)
        okh, dh = header76_ok(f)
        oke, de = env76_ok(f)
        okt, dt_ = typo76_ok(f)
        ln = f["rpLineM"]; sb = f["rsubM"]; he = f["rpHeadM"]
        lh_sb = float(str(sb["lh"]).replace("px", "")) if sb else 0
        lh_ln = float(str(ln["lh"]).replace("px", "")) if ln else 0
        ok = (
            ok0 and okh and oke and okt and f["gapCardTab"] == 14
            and "is-offtime" in (f["rpCls"] or "")
            and he and he["txt"] == ("·" + TITLE_OFF) and ln and ln["txt"] == TITLE_OFF
            and ln["fs"] == "18px" and abs(ln["h"] - lh_ln) <= 0.8 and ln["sw"] <= ln["cw"] + 0.5 and he["w"] <= f["rp"]["w"] + 0.5
            and sb and sb["txt"] == SUB_OFF and sb["fs"] == "14.5px" and sb["ws"] == "nowrap"
            and abs(sb["h"] - lh_sb) <= 0.8 and sb["sw"] <= sb["cw"] + 0.5 and sb["textW"] <= f["rp"]["w"] + 0.5
            and f["rpMarkBg"] == "rgb(246, 231, 190)" and f["rpMarkDot"]["w"] == "5px" and f["rpMarkDot"]["h"] == "5px" and f["rpMarkDot"]["bg"] == "rgb(166, 124, 36)"
            and f["btn"] is not None and f["btn"]["b"] <= f["tabbar"]["t"] - 16
            and f["rp"]["t"] - f["guide"]["b"] >= 10 and f["act"]["t"] - f["rp"]["b"] >= 12
            and not rect_int(f["rp"], f["guide"], 0.5) and not rect_int(f["rp"], f["act"], 0.5) and not rect_int(f["head"], f["tree"], 0.5)
        )
        return ok, {"base": None if ok0 else d0, "head": None if okh else dh, "env": None if oke else de, "typo": None if okt else dt_, "rpHead": he, "rpLine": ln, "sub": sb, "rp": f["rp"], "act": f["act"], "guide": f["guide"], "btn": f["btn"], "tabbar": f["tabbar"]}

    def done76_ok(f, vw, vh):
        if not f or not f.get("rp"):
            return False, "missing rp"
        ok0, d0 = base76_ok(f, vw, vh, need_actions=False)
        okh, dh = header76_ok(f)
        oke, de = env76_ok(f)
        ln = f["rpLineM"]; he = f["rpHeadM"]
        lh_ln = float(str(ln["lh"]).replace("px", "")) if ln else 0
        ok = (
            ok0 and okh and oke and f["actions"] == [] and f["gapCardTab"] == 14
            and "is-cleared" in (f["rpCls"] or "")
            and ln and ln["txt"] == TITLE_DONE and ln["fs"] == "18px" and abs(ln["h"] - lh_ln) <= 0.8 and ln["sw"] <= ln["cw"] + 0.5
            and he["sw"] <= he["cw"] + 0.5 and he["w"] <= f["rp"]["w"] + 0.5
        )
        return ok, {"base": None if ok0 else d0, "head": None if okh else dh, "env": None if oke else de, "rpLine": ln, "rp": f["rp"]}

    def preview76_ok(s, official, vw, vh):
        """미리보기: 캡션·시간 외 안내 0 · 1:1 꽉 채움(띠 0px) · 버튼→다시 찍기만 · 시트 넘침 0."""
        if not s or not s.get("prev") or not s.get("img"):
            return False, "missing preview"
        p, im = s["prev"], s["img"]
        btn_txt = "기상 인증 완료" if official else "기록 저장하기"
        ok = (
            s["capCount"] == 0 and s["offNoteCount"] == 0
            and "2026.12." not in s["txt"] and "시간 외라 도장 없이" not in s["txt"]
            and not any(t.startswith("2026.") for t in s["pTxts"])
            and s["prevCs"]["aspect"] == "1 / 1" and s["prevCs"]["disp"] == "block"
            and abs(p["w"] - p["h"]) <= 0.5
            and abs((p["w"] - im["w"]) - 2.0) <= 0.6
            and abs((p["h"] - im["h"]) - 2.0) <= 0.6
            and abs(s["imgFillL"] - 1.0) <= 0.3 and abs(s["imgFillR"] - 1.0) <= 0.3
            and abs(s["imgFillT"] - 1.0) <= 0.3 and abs(s["imgFillB"] - 1.0) <= 0.3
            and s["imgFit"] == "cover" and s["imgDisp"] == "block"
            and s["doneBtn"] == btn_txt and s["retakeM"] and s["retakeM"]["txt"] == "사진 다시 찍기"
            and s["foot"] and s["btn"] and p["b"] <= s["foot"]["t"] and s["foot"]["b"] <= s["retake"]["t"]
            and 14 <= s["gapImgFoot"] <= 24 and 6 <= s["gapFootRetake"] <= 16
            and s["retakeGapBottom"] >= 12 and s["sheet"]["t"] >= 0
            and s["sheetOverflow"] == 0 and s["sw"] <= vw and s["prevAll"] == 1
            and s["closeBtns"] == 1 and s["pCount"] == 2
        )
        return ok, {k: s.get(k) for k in ("prev", "img", "prevCs", "imgFit", "foot", "btnM", "retakeM", "capCount", "offNoteCount", "pCount", "pTxts", "doneBtn", "gapImgFoot", "gapFootRetake", "retakeGapBottom", "sheetOverflow", "sheet", "sw", "imgNatural", "txt")}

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

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ================= A. 오늘 탭 — 360×780 · 390×844 · 412×915 =================
            for vw, vh in ((360, 780), (390, 844), (412, 915)):
                ctx, page, api = new_ctx(browser, vw=vw, vh=vh, tag="A%d:" % vw)
                onboard(page)
                page.wait_for_timeout(2000)
                f = page.evaluate(TODAY76_JS)
                okb, detb = base76_ok(f, vw, vh)
                okh, deth = header76_ok(f)
                oke, dete = env76_ok(f)
                okt, dett = typo76_ok(f)
                exp_tree = 202 if vw <= 380 else (264 if vw <= 400 else 276)
                exp_hero = 45 if vw <= 380 else 47
                check("A1 %d×%d 기본 — 스크롤·넘침 0 · 카드↔탭바 14px(탭바 65) · 새싹 %dpx 정사각·가운데 · 66칸(6·30·30) · 상단 [1단계 14px·높이26] %dpx 시각 + '기상' 18.5px 한 줄 · 환경 14.5px 한 줄씩 · '0 / 66일' 13.5px · '6/30/30일' 12.5px · 버튼 18.5px · '수정' 14px" % (
                    vw, vh, exp_tree, exp_hero), okb and okh and oke and okt,
                    {"base": None if okb else detb, "head": None if okh else deth, "env": None if oke else dete, "typo": None if okt else dett})
                shot(page, "a1-basic-%dx%d.png" % (vw, vh))

                set_log(page, OFFTIME_LOG)
                f2 = page.evaluate(TODAY76_JS)
                oko, deto = offtime76_ok(f2, vw, vh)
                check("A2 %d×%d 시간 외 — '늦었지만 함께한 아침' 18px 1줄 · '도장 없이 아침카페에 올라갔어요' 14.5px nowrap 1줄 · 새싹 %dpx 정사각 · 카드↔탭바 14px · 스크롤 0 · 버튼 탭바 위" % (
                    vw, vh, f2["svgW"] if f2 else -1), oko, None if oko else deto)
                shot(page, "a2-offtime-%dx%d.png" % (vw, vh))

                set_log(page, {"status": "done", "met": True, "minutes": 0})
                f3 = page.evaluate(TODAY76_JS)
                okd, detd = done76_ok(f3, vw, vh)
                check("A3 %d×%d 기상 성공 — '오늘도 성공했어요!' 18px 1줄 · 세이지 ✓ 마크 · 새싹 %dpx 정사각 · 카드↔탭바 14px · 스크롤 0" % (
                    vw, vh, f3["svgW"] if f3 else -1), okd, None if okd else detd)
                shot(page, "a3-done-%dx%d.png" % (vw, vh))

                # 66일 완성 나무
                page.evaluate("""() => {
                  const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0]; h.createdAt = '2026-10-01';
                  h.logs = {}; const end = Date.UTC(2026, 11, 28);
                  for (let i = 0; i < 83; i++) { const d = new Date(end - (82 - i) * 86400000); const k = d.toISOString().slice(0, 10);
                    h.logs[k] = (i % 5 === 0) ? { status: 'missed', met: false, minutes: 0, level: h.currentLevel, reason: '몸이 좋지 않았어요', at: Date.now() }
                      : { status: 'done', met: true, minutes: 0, level: h.currentLevel, mission: 'reward_photo', reward: '따뜻한 물 한 잔', at: Date.now() }; }
                  localStorage.setItem('tinyme.v1', JSON.stringify(s));
                }""")
                page.reload(wait_until="networkidle"); page.wait_for_selector("#questCard", timeout=6000); page.wait_for_timeout(700)
                f4 = page.evaluate(TODAY76_JS)
                okh4, dh4 = header76_ok(f4)
                ok4 = (f4["hasCard"] and not f4["hasBanner"] and f4["done"] == 66 and "tree.webp" in (f4["baseSrc"] or "") and f4["decos"] == 30
                       and f4["svgRatio"] == 1 and abs(f4["svgW"] - exp_tree) <= 1.2 and f4["svgInside"] is True and f4["svgCenterDy"] <= 1.0
                       and f4["docH"] == vh and f4["sw"] == vw and f4["card"]["b"] <= f4["tabbar"]["t"] + 0.5 and f4["cardOverflow"] == 0
                       and okh4 and f4["head"]["b"] <= f4["tree"]["t"] + 0.5 and f4["tree"]["b"] <= f4["guide"]["t"] + 0.5
                       and not rect_int(f4["tree"], f4["head"], 0.5) and not rect_int(f4["tree"], f4["guide"], 0.5)
                       and f4["rpLineM"] and f4["rpLineM"]["txt"] == TITLE_DONE and f4["rpLineM"]["fs"] == "18px"
                       and one_line(f4["rpLineM"]))
                check("A4 %d×%d 66일 완성 나무(30열매) %dpx 정사각·가운데 · 상단·하단 겹침 0 · 도장 66칸 · '오늘도 성공했어요!' 18px 1줄 · 스크롤 0" % (
                    vw, vh, exp_tree), ok4,
                    {k: f4[k] for k in ("hasBanner", "done", "baseSrc", "decos", "svgW", "svgInside", "svgCenterDy", "docH", "gapCardTab", "cardOverflow", "rpLineM")} if f4 else None)
                shot(page, "a4-day66-%dx%d.png" % (vw, vh))
                ctx.close()

            # A5 360×780 사용자 실제 환경 2줄(11시 50분 전에 자기 · 핸드폰 멀리 두기) 기본·시간 외
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="A5:")
            onboard(page)
            set_envs(page, ENV2)
            f5a = page.evaluate(TODAY76_JS)
            ok5a = (base76_ok(f5a, 360, 780)[0] and header76_ok(f5a)[0] and env76_ok(f5a)[0] and typo76_ok(f5a)[0]
                    and f5a["envItems"] and len(f5a["envItems"]) == 2)
            set_envs(page, ENV2, OFFTIME_LOG)
            f5 = page.evaluate(TODAY76_JS)
            ok5, d5 = offtime76_ok(f5, 360, 780)
            ok5 = ok5 and len(f5["envItems"]) == 2 and f5["svgW"] == 202
            check("A5 360×780 환경 2줄('11시 50분 전에 자기'·'핸드폰 멀리 두기') — 기본·시간 외 모두 스크롤 0 · 카드↔탭바 14px · 새싹 202px · 한 줄씩 · 겹침 0",
                  ok5a and ok5, {"basic": f5a["envItems"] if f5a else None, "off": None if ok5 else d5, "basicOk": ok5a})
            shot(page, "a5-env2-offtime-360.png")
            ctx.close()

            # A6 360×780 극단: 환경 5개 + 시간 외
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="A6:")
            onboard(page)
            set_envs(page, ["11시 50분 전에 자기", "핸드폰 멀리 두기", "아침에 마실 물컵을 정수기 옆에 두기", "주말에도 비슷하게 일어나기", "알람을 침대 멀리 두기"], OFFTIME_LOG)
            f6 = page.evaluate(TODAY76_JS)
            ok6 = (f6["docH"] == 780 and f6["scrollY"] == 0 and f6["sw"] == 360 and abs(f6["gapCardTab"] - 14) <= 0.5 and f6["cardOverflow"] == 0
                   and f6["svgRatio"] == 1 and f6["svgInside"] is True and 120 <= f6["svgW"] <= 202
                   and f6["btn"]["b"] <= f6["tabbar"]["t"] - 8 and f6["rpLineM"]["txt"] == TITLE_OFF and f6["rpLineM"]["fs"] == "18px"
                   and one_line(f6["rsubM"]) and f6["rsubM"]["fs"] == "14.5px" and f6["envN"] == "5")
            check("A6 360×780 환경 5개+시간 외 극단 — 스크롤 0 · 카드↔탭바 14px · 버튼 탭바 위 · 새싹 정사각 축소(%dpx, 잘림 0) · 안내 14.5px 1줄" % (f6["svgW"] if f6 else -1),
                  ok6, {k: f6[k] for k in ("docH", "gapCardTab", "svgW", "svgInside", "svgRatio", "cardOverflow", "btn", "tabbar", "rsubM", "rpLineM")} if f6 else None)
            shot(page, "a6-5env-offtime-360.png")
            ctx.close()

            # A7 360×780 6단계(6:00) 상단 한 줄 확인
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="A7:")
            onboard(page)
            page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0]; h.currentLevel = 6; localStorage.setItem('tinyme.v1', JSON.stringify(s)); }""")
            page.reload(wait_until="networkidle"); page.wait_for_selector("#questCard", timeout=6000); page.wait_for_timeout(500)
            f7 = page.evaluate(TODAY76_JS)
            ok7 = f7["lvM"]["txt"] == "6단계" and f7["heroM"]["txt"] in ("6:00기상", "6:00 기상") and f7["heroM"]["fs"] == "45px" and f7["lvM"]["fs"] == "14px" \
                  and f7["lvM"]["ws"] == "nowrap" and f7["heroM"]["ws"] == "nowrap" and f7["row"]["w"] <= f7["card"]["w"] \
                  and not rect_int(f7["lv"], f7["hero"], 0.5) and f7["docH"] == 780
            check("A7 360×780 6단계(6:00) — '6단계' 알약 14px + '6:00 기상' 45px 한 줄 · 겹침 0 · 스크롤 0",
                  ok7, {"lv": f7.get("lvM"), "hero": f7.get("heroM"), "lvRect": f7.get("lv"), "heroRect": f7.get("hero")})
            ctx.close()

            # ================= C. 보상 사진 미리보기 — 360/390/412 × (시간 안 · 시간 밖) =================
            for vw, vh in ((360, 780), (390, 844), (412, 915)):
                for official, hh in ((False, 10), (True, 6)):
                    ctx, page, api = new_ctx(browser, vw=vw, vh=vh, tag="C%d%s:" % (vw, "in" if official else "off"), clock=dt(hh, 24 if not official else 48, 20))
                    onboard(page)
                    page.locator('[data-action="openWakeMission"]').click(); page.wait_for_timeout(500)
                    page.locator('.sheet [data-action="wakeCameraOpen"]').click(); page.wait_for_selector("#wakeCamVideo", timeout=6000); page.wait_for_timeout(800)
                    shc = page.evaluate(SHEET76_JS)
                    okc = (shc["camNote"] and shc["camNote"]["txt"] == (CAM_IN if official else CAM_OFF) and shc["camNote"]["fs"] == "12px"
                           and shc["snap"] and shc["videoW"] > 0 and shc["closeBtns"] == 1)
                    page.locator('.sheet [data-action="wakeCamSnap"]').click(); page.wait_for_timeout(1500)
                    shp = page.evaluate(SHEET76_JS)
                    okp, detp = preview76_ok(shp, official, vw, vh)
                    tag = "시간 안" if official else "시간 밖"
                    check("C %d×%d %s 미리보기 — 캡션·'시간 외라 도장 없이…' 0개 · 1:1 꽉 채움(좌우 띠 0px · img=prev−2px · cover) · '%s' 버튼 + '사진 다시 찍기'만 · 시트 넘침 0 · 카메라 뷰 안내 1줄 유지" % (
                        vw, vh, tag, "기상 인증 완료" if official else "기록 저장하기"),
                        okc and okp, {"cam": shc["camNote"], "preview": None if okp else detp, "camOk": okc})
                    if vw == 360 or (vw == 390 and not official):
                        shot(page, "c-preview-%s-%dx%d.png" % ("in" if official else "off", vw, vh))
                    if vw == 360 and not official:
                        # 기록 저장하기 → 토스트 · 오늘 카드 · 기록 시트 사진 1:1 꽉 채움
                        page.locator('.sheet [data-action="wakeMissionDone"]').click(); page.wait_for_timeout(800)
                        fa = page.evaluate(TODAY76_JS)
                        check("C5 360 '기록 저장하기' 직후 — 토스트 '시간 외라 도장 없이 아침카페에 올렸어요.' · 오늘 카드 '늦었지만 함께한 아침' 18px + '도장 없이 아침카페에 올라갔어요' 14.5px 1줄 · 도장 0 · 스크롤 0 · 카드↔탭바 14px",
                              fa["toast"].startswith("시간 외라 도장 없이 아침카페에 올렸어요.") and fa["done"] == 0 and fa["rpLineM"] and fa["rpLineM"]["txt"] == TITLE_OFF
                              and fa["rpLineM"]["fs"] == "18px" and one_line(fa["rsubM"]) and fa["rsubM"]["txt"] == SUB_OFF and fa["rsubM"]["fs"] == "14.5px"
                              and fa["actions"] == ["기상 인증하기"] and fa["docH"] == 780 and abs(fa["gapCardTab"] - 14) <= 0.5 and fa["svgW"] == 202,
                              {"toast": fa["toast"], "rpLine": fa["rpLineM"], "rsub": fa["rsubM"], "gap": fa["gapCardTab"], "docH": fa["docH"], "svgW": fa["svgW"]})
                        page.evaluate("""() => { const b = document.createElement('button'); b.id = 'qaOpenRec'; b.setAttribute('data-action', 'openHabitRecordSheet');
                          b.style.cssText = 'position:fixed;left:-999px;top:0'; document.body.appendChild(b); b.click(); b.remove(); }""")
                        page.wait_for_timeout(600)
                        rec = page.evaluate(SHEET76_JS)
                        rp_ok = False
                        rdet = rec
                        if rec and rec.get("prev") and rec.get("img"):
                            pv, im = rec["prev"], rec["img"]
                            rp_ok = (abs(pv["w"] - pv["h"]) <= 0.5 and abs((pv["w"] - im["w"]) - 2.0) <= 0.6 and abs((pv["h"] - im["h"]) - 2.0) <= 0.6
                                     and rec["imgFit"] == "cover" and rec["sw"] <= 360)
                            rdet = {"prev": pv, "img": im, "fit": rec["imgFit"], "sw": rec["sw"]}
                        check("C6 360 오늘 기록 시트 시간 외 사진 — 1:1 꽉 채움(좌우 띠 0px, img=prev−2px, cover) · 가로 넘침 0",
                              rp_ok, rdet)
                    ctx.close()

            # ================= B. v75 회귀 — 아침카페(모임) 360·390 =================
            for vw, vh in ((360, 780), (390, 844)):
                ctx, page, api = new_ctx(browser, vw=vw, vh=vh, rows=V73.feed_rows(3), tag="B%d:" % vw)
                onboard(page)
                page.wait_for_timeout(2000)
                page.evaluate("""(photo) => {
                  const t = { checkins: [{ id: 'lwmine1', group_key: 'wake-650', nickname: '룩말♡', message: '기상 인증 · 06:48 · 따뜻한 물 한 잔', cheers: 1, days: 1, streak: 1, created_at: '2026-12-28T06:48:00+09:00', date: '2026-12-28', mine: true, method: 'photo', reward: '따뜻한 물 한 잔', taken_at: '2026-12-28T06:48:00+09:00', target: '6:50', level: 1, photo: photo, stamped: 1 }], likes: {}, reacts: {} };
                  localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(t));
                  localStorage.setItem('tinyme.board.v1', JSON.stringify({ says: [{ id: 'bs1', nickname: '룩말♡', message: '좋은 아침이에요', created_at: '2026-12-28T06:40:00+09:00', date: '2026-12-28', mine: true }] }));
                }""", PHOTOS["portrait"])
                page.reload(wait_until="networkidle"); page.wait_for_selector("#questCard", timeout=6000); page.wait_for_timeout(400)
                page.locator(".tab[data-view='group']").click(); page.wait_for_timeout(1000)
                tm = page.evaluate(V73.TEAM_JS)
                gs = page.evaluate(V75.GROUP75_JS)
                okg, detg = group_header_ok(tm, gs, vw)
                oko, deto = oak_ok(gs)
                tape_ok = (gs["boardTapeBefore"] in ("none", "", None) or gs["boardTapeBeforeDisplay"] == "none") and (gs["boardTapeAfter"] in ("none", "", None) or gs["boardTapeAfterDisplay"] == "none")
                cards = tm["cards"]
                gcols = (tm["gridCols"] or "").split()
                okc = (len(gcols) == 2 and gcols[0] == gcols[1] and 150 <= float(gcols[0].replace("px", "")) <= 200 and len(cards) == 4 and tm["seated"] == 4 and tm["empties"] == 1
                       and all(c["shot"] and c["cap"] and c["cap"]["insidePola"] for c in cards)
                       and gs["cupCount"] == 1 and gs["boardFirst"] and gs["boardSeqs"] == 1 and gs["boardTracks"] == 1 and gs["boardDots"] == 0
                       and gs["sw"] == vw)
                tabs_v = page.evaluate(TODAY76_JS)["tabs"]
                check("B1 %d×%d 아침카페 v75 회귀 — 헤더 한 줄('6:50 테이블 · N명 함께 · [해]') 겹침 0 · 탭 '오늘/아침카페' · 밝은 오크 rgb(226,206,174) · 전광판 테이프 0 · 폴라로이드 테이프 4 · 2열 큰 폴라로이드 4장 · 빈 커피잔 1 · 전광판 1문장" % (vw, vh),
                      okg and oko and tape_ok and okc and gs["polaTapeCount"] == 4 and [t["txt"] for t in tabs_v] == ["오늘", "아침카페"] and tm["count"] == "4명 함께",
                      {"header": detg if not okg else None, "oak": None if oko else deto, "tape": [gs["boardTapeBefore"], gs["boardTapeBeforeDisplay"], gs["boardTapeAfter"], gs["boardTapeAfterDisplay"]], "polaTape": gs["polaTapeCount"], "okc": okc, "tabs": [t["txt"] for t in tabs_v], "count": tm.get("count"), "gridCols": tm.get("gridCols")})
                shot(page, "b1-group-%dx%d.png" % (vw, vh))
                ctx.close()

            # ================= D. v74 회귀 — 3:4 세로 원본 → 1:1 정사각 크롭 각인 · 미리보기 꽉 채움 =================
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
            shp = page.evaluate(SHEET76_JS)
            prev_nat = shp["imgNatural"] if shp else None
            ok_prev = preview76_ok(shp, True, 390, 844) if shp else (False, None)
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
            check("D1 v74 회귀 — 3:4 원본 720×960 → 미리보기·저장본 1:1 정사각(720×720) · 미리보기 사진 꽉 채움(좌우 띠 0px · 캡션 0) · 우상단 워터마크·좌하단 날짜·시간 완전",
                  prev_nat == [720, 720] and ok_prev[0] and st is not None and st["W"] == st["H"] == 720 and st["wm_n"] >= 120 and st["dt_n"] >= 80
                  and st["wm_minY"] >= int(720 * 0.04) and st["wm_maxY"] <= int(720 * 0.30) and st["dt_minY"] >= int(720 * 0.84),
                  {"prev": prev_nat, "preview": None if ok_prev[0] else ok_prev[1], "stats": st})
            ctx.close()
            browser_nocam.close()

            # ================= C7 설정 · 3/4 온보딩 (360) =================
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="C7:")
            onboard(page); page.wait_for_timeout(1800)
            page.locator('[data-action="openSettings"]').click(); page.wait_for_timeout(600)
            st7 = page.evaluate(V73.SETTINGS_JS)
            check("C7 360 설정 — 버전 20261228-76 · 닉네임 변경·기상송 없음 · 데이터(백업/복원/지우기) · 방문자 통계 맨 아래 · 가로 넘침 0",
                  st7 and st7["version"] == "20261228-76" and (not st7["hasNickTxt"]) and (not st7["hasAlarmWord"]) and st7["statsInLast"]
                  and "JSON으로 백업하기" in st7["txt"] and "모든 기록 지우기" in st7["txt"] and st7["sw"] <= 360,
                  st7 and {k: st7.get(k) for k in ("version", "hasNickTxt", "hasAlarmWord", "statsInLast", "sw")})
            page.locator('[data-action="closeSettings"]').click(); page.wait_for_timeout(400)
            page.locator('[data-action="editHabit"]').first.click(); page.wait_for_selector(".ob", timeout=5000); page.wait_for_timeout(300)
            page.locator('.ob-actions .btn-game').click(); page.wait_for_selector(".ob .rule5-step", timeout=5000); page.wait_for_timeout(300)
            page.locator('.ob-actions [data-action="obNext"]').click(); page.wait_for_selector("#obNick", timeout=5000); page.wait_for_timeout(400)
            w3 = page.evaluate("""() => { const ov = document.getElementById('overlayRoot'); const inp = document.getElementById('obNick');
              return { hasNick: !!inp, nickVal: inp ? inp.value : null, alarmRows: ov.querySelectorAll('.alarm-row').length, meta: ov.querySelector('.ob-step-meta b') ? ov.querySelector('.ob-step-meta b').textContent.trim() : null,
                sw: document.documentElement.scrollWidth, nickLabel: ov.querySelector('.ob-nick h2') ? ov.querySelector('.ob-nick h2').textContent.trim() : null }; }""")
            check("C8 360 3/4 '이름과 기상송을 정해요' 유지 — 닉네임 입력(룩말♡) · 기상송 6곡 · '3 / 4' · 가로 넘침 0",
                  w3["hasNick"] and w3["nickVal"] == "룩말♡" and w3["alarmRows"] == 6 and w3["meta"] == "3 / 4" and w3["sw"] <= 360 and w3["nickLabel"] == "닉네임", w3)
            ctx.close()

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
                check("H1 버전 20261228-76 — index.html ?v=20261228-76 · manifest.json ?v=20261228-76 · data.js version '20261228-76' · sw.js CACHE 'habitgarden-20261228-76'(이전 75 캐시 아님)",
                      "styles.css?v=20261228-76" in idx and "js/app.js?v=20261228-76" in idx and "?v=20261228-76" in man
                      and "version: '20261228-76'" in dat and "var CACHE = 'habitgarden-20261228-76'" in swj
                      and "habitgarden-20261228-75" not in swj and "?v=20261228-75" not in idx and "?v=20261228-75" not in man,
                      [("20261228-76" in idx), ("20261228-76" in man), ("version: '20261228-76'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
                # 미리보기 두 줄 삭제 · 1:1 꽉 채움 코드
                v76css = css.split("v20261228-76")[-1]
                check("H2 미리보기 정리 코드 — app.js 에 wake-prev-cap·wake-offtime-note 마크업 없음 · '시간 외라 도장 없이 아침카페에 올라가요'(카메라 뷰 .wake-shot-note) 1곳만 · CSS 에 .wake-prev aspect-ratio:1/1 + img width/height 100% object-fit:cover · .wake-prev-cap/.wake-offtime-note 선택자 없음",
                      "wake-prev-cap" not in appjs and "wake-offtime-note" not in appjs and appjs.count("시간 외라 도장 없이 아침카페에 올라가요") == 1
                      and ".wake-prev{position:relative;margin-top:14px;border-radius:16px;overflow:hidden;border:1px solid var(--line);background:#0f1f16;display:block;aspect-ratio:1/1}" in css
                      and ".wake-prev img{display:block;width:100%;height:100%;object-fit:cover;object-position:center;margin:0}" in css
                      and ".wake-prev-cap{" not in css and ".wake-offtime-note{" not in css and "wake-prev-cap" not in css and "wake-offtime-note" not in css,
                      [("cap", "wake-prev-cap" in appjs), ("off", "wake-offtime-note" in appjs), ("camCount", appjs.count("시간 외라 도장 없이 아침카페에 올라가요")),
                       ("prevCss", ".wake-prev{position:relative;margin-top:14px;border-radius:16px;overflow:hidden;border:1px solid var(--line);background:#0f1f16;display:block;aspect-ratio:1/1}" in css),
                       ("imgCss", ".wake-prev img{display:block;width:100%;height:100%;object-fit:cover;object-position:center;margin:0}" in css),
                       ("oldCss", [(".wake-prev-cap{" in css), (".wake-offtime-note{" in css)])])
                typo_checks = [
                    ("시각 47px", ".today-hero.today-hero-clock{font-size:47px}" in v76css),
                    ("시각 ≤380 45px", "@media (max-width:380px){\n  .today-hero.today-hero-clock{font-size:45px}" in v76css),
                    ("기상 18.5px", ".today-hero.today-hero-clock .today-hero-unit{font-size:18.5px}" in v76css),
                    ("알약 14px/26px", ".today-level{height:26px;padding:0 12px;font-size:14px}" in v76css),
                    ("환경 14.5px", ".quest-card .today-env-cap{font-size:14.5px}" in v76css),
                    ("0/66일 13.5px", ".wc-count{font-size:13.5px}" in v76css),
                    ("라벨 12.5px", ".wc-labels span{font-size:12.5px}" in v76css),
                    ("제목 18px", ".rp-head{font-size:18px}" in v76css),
                    ("설명 14.5px", ".record-sub,.record-panel.is-offtime .record-sub{font-size:14.5px}" in v76css),
                    ("버튼 18.5px", ".quest-card .actions .btn{font-size:18.5px}" in v76css),
                    ("수정 14px", ".quest-edit{font-size:14px}" in v76css),
                ]
                check("H3 오늘 메인 핵심 글씨 확대 코드 — " + " · ".join(k for k, v in typo_checks if v) + (" · 누락: " + str([k for k, v in typo_checks if not v]) if any(not v for k, v in typo_checks) else ""),
                      all(v for k, v in typo_checks), [k for k, v in typo_checks if not v])
                check("H4 v75 기능 코드 유지 — --tree-size clamp 202~276px · 밝은 오크 #E9D7BC/#DFC9A8/#D6BD97·#E2CEAE · 탭 '아침카페' · 문구 '오늘도 성공했어요!'/'늦었지만 함께한 아침' · 전광판 테이프 제거",
                      "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css and "background-color:#E2CEAE" in css
                      and "linear-gradient(180deg, #E9D7BC 0%, #DFC9A8 35%, #D6BD97 70%, #E9D7BC 100%)" in css
                      and "<span>아침카페</span>" in idx and "group: '아침카페'" in dat
                      and "line = '오늘도 성공했어요!';" in appjs and "늦었지만 함께한 아침</span>" in appjs
                      and ".tbl-board::before,.tbl-board::after{display:none;content:none}" in css,
                      {"tree": "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css, "oak": "background-color:#E2CEAE" in css, "tab": "<span>아침카페</span>" in idx})
            except Exception as ex:
                check("H1 버전 20261228-76 — 파일 확인", False, str(ex))
                check("H2 미리보기 정리 코드", False, str(ex))
                check("H3 오늘 메인 글씨 확대 코드", False, str(ex))
                check("H4 v75 기능 유지 코드", False, str(ex))

            check("Z1 JS 오류·콘솔 에러 0건 (abacus·API 모두 로컬 모의 응답)", len(js_errors) == 0, js_errors[:8])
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
