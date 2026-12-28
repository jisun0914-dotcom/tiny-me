r"""아침나무 v20261228-78 QA — 66일 도장판 시간별 6색 그라데이션 ('아침 햇살 → 숲')

사용자 요청: "시간별로도장색깔다르게하자" → 1. 아침 햇살 → 숲 그라데이션.
 1단계(늦은 시각, 6:50) #E7B18F · 2단계 6:40 #E8CF82 · 3단계 6:30 #BBD38F ·
 4단계 6:20 #8BC3A0 · 5단계 6:10 #5B9E75 · 6단계(목표, 6:00) #2E6B47

① 66일 도장판(6·30·30) — 완료한 날의 단계(시간대) 색으로 도장을 채운다
   - 6단계 기록 6일 → 6칸이 서로 다른 6색 그라데이션(피치→버터→연두→민트→세이지→포레스트)으로 채워짐
   - 밝은 색(피치·버터)도 흰 카드 위에서 또렷 — 채움/안쪽 링 대비(contrast) 검사
   - 도장판 아래 군더더기 범례 0 (wc-count · wc-grid · wc-labels 3개뿐 · 색 이름/범례 단어 0)
   - 360×780 · 390×844 · 412×915 기본/성공: 스크롤 0 · 카드↔탭바 14px · 넘침 0
② 기상 인증 저장 시 그날의 단계 스냅샷을 기록에 저장 → 나중에 단계가 올라가도 예전 도장 색은 그대로
   - 실제 카메라 인증 저장(시간 내): logs[date] 에 stampTone · stageIdx · stageLevel · stageTotal ·
     stageClock · stageStart · stageGoal · targetMin 저장
   - 1단계로 5일 성공 후 2단계로 올라가 오늘 인증 → 앞 5칸 피치 그대로, 오늘 6번째 칸만 버터
   - 예전 기록(단계 정보 없음)은 1단계 색(피치) 폴백 · level/stageIdx 만 있어도 매핑 · 저장된 stampTone 우선
   - 6단계가 아닌 4단계(6:30→6:00) 습관: 1~4단계 → 6색 사이 [피치·연두·민트·포레스트]로 자연스럽게 매핑
③ 시간 외(offtime) 기록은 기존 규칙대로 도장 0 · v77 회귀(저장 후 아침카페 자동 이동 · 밝은 오크 · 탭명) ·
   버전 20261228-78 · 콘솔/JS 에러 0.
· 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 방문자 카운터 절대 안 올림).

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v78.py [--base URL] [--local]
"""
import argparse
import datetime
import json
import pathlib
import re
import sys
import urllib.request

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73
import wake_v71 as V71

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-78"
SHOTS = ROOT / "qa" / "shots" / "wake78"
OUT = ROOT / "qa" / "wake_v78.json"
KST = datetime.timezone(datetime.timedelta(hours=9))

dt = V73.dt
PHOTOS = V73.PHOTOS
NATIVE_INIT = V73.NATIVE_INIT
CAM_INIT = V71.CAM_INIT

HEX = ["#E7B18F", "#E8CF82", "#BBD38F", "#8BC3A0", "#5B9E75", "#2E6B47"]
RGB = ["rgb(231, 177, 143)", "rgb(232, 207, 130)", "rgb(187, 211, 143)", "rgb(139, 195, 160)", "rgb(91, 158, 117)", "rgb(46, 107, 71)"]
RING = ["rgb(181, 116, 79)", "rgb(176, 142, 51)", "rgb(123, 154, 72)", "rgb(76, 138, 103)", "rgb(47, 110, 75)", "rgb(23, 64, 42)"]
RING_HEX = ["#B5744F", "#B08E33", "#7B9A48", "#4C8A67", "#2F6E4B", "#17402A"]
RING_W = ["1.2px", "1.2px", "1.2px", "1px", "1px", "1px"]
CARD_BG = (252, 254, 250)   # var(--paper) #FCFEFA
NEXT_BG = "rgb(244, 248, 241)"   # .wc-cell.is-next #F4F8F1

TITLE_DONE = "오늘도 성공했어요!"
TITLE_OFF = "늦었지만 함께한 아침"
TOAST_DONE = "오늘 성공! 🌅"
TOAST_OFF = "시간 외라 도장 없이 아침카페에 올렸어요."

BOARD78_JS = r"""() => {
  const card = document.getElementById('questCard');
  const course = card ? card.querySelector('.wake-course') : null;
  const cells = Array.from(document.querySelectorAll('#questCard .wc-cell'));
  const labels = Array.from(document.querySelectorAll('#questCard .wc-labels span'));
  const info = c => {
    const cs = getComputedStyle(c); const b = c.getBoundingClientRect();
    return { tone: c.getAttribute('data-tone'), cls: c.className, bg: cs.backgroundColor, shadow: cs.boxShadow,
             w: +b.width.toFixed(2), h: +b.height.toFixed(2), l: +b.left.toFixed(1), t: +b.top.toFixed(1) };
  };
  const done = cells.filter(c => c.classList.contains('is-done'));
  const tabbar = document.querySelector('.tabbar');
  const r = el => el ? el.getBoundingClientRect() : null;
  const cr = r(card), tr = r(tabbar);
  const cardCs = card ? getComputedStyle(card) : null;
  let h = null;
  try { const s = JSON.parse(localStorage.getItem('tinyme.v1')); h = s && s.habits ? s.habits[0] : null; } catch (e) { h = null; }
  return {
    hasCard: !!card, cells: cells.length, doneCount: done.length,
    nextIndex: cells.findIndex(c => c.classList.contains('is-next')),
    doneTones: done.map(c => c.getAttribute('data-tone')),
    doneColors: done.map(c => getComputedStyle(c).backgroundColor),
    doneShadows: done.map(c => getComputedStyle(c).boxShadow),
    samples: cells.slice(0, 8).map(info),
    cellSize: cells.length ? [info(cells[0]).w, info(cells[0]).h] : null,
    groups: Array.from(document.querySelectorAll('#questCard .wc-grp')).map(g => +g.getAttribute('data-cells')),
    courseChildren: course ? Array.from(course.children).map(c => c.className) : [],
    courseText: course ? (course.innerText || '').replace(/\s+/g, ' ').trim() : '',
    legendWords: course ? ((course.innerText || '').match(/범례|피치|버터|올리브|민트|포레스트|살구|그라데이션/g) || []) : [],
    labels: labels.map(s => s.textContent.trim()),
    wcCount: card && card.querySelector('.wc-count') ? card.querySelector('.wc-count').textContent.replace(/\s+/g, ' ').trim() : '',
    cardBg: cardCs ? cardCs.backgroundColor : null,
    docH: Math.round(document.documentElement.scrollHeight), innerH: innerHeight, scrollY: scrollY,
    sw: document.documentElement.scrollWidth, vw: innerWidth,
    gapCardTab: (cr && tr) ? +(tr.top - cr.bottom).toFixed(2) : null,
    tabbarH: tr ? +tr.height.toFixed(1) : null,
    cardOverflow: card ? (card.scrollHeight - card.clientHeight) : null,
    levelPill: card && card.querySelector('.today-level') ? card.querySelector('.today-level').textContent.trim() : '',
    hero: card && card.querySelector('.today-hero') ? card.querySelector('.today-hero').textContent.replace(/\s+/g, ' ').trim() : '',
    rpTitle: card && card.querySelector('.record-panel .rp-line') ? card.querySelector('.record-panel .rp-line').textContent.replace(/\s+/g, ' ').trim() : '',
    actions: Array.from(document.querySelectorAll('#questCard .actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    tabs: Array.from(document.querySelectorAll('.tabbar .tab')).map(t => t.textContent.trim()),
    activeTab: document.querySelector('.tab.is-active') ? document.querySelector('.tab.is-active').textContent.trim() : '',
    todayHidden: document.getElementById('view-today') ? document.getElementById('view-today').hidden : null,
    sheetOn: !!document.querySelector('#sheetRoot .sheet.is-on'),
    toast: document.getElementById('toast') ? document.getElementById('toast').textContent.trim() : '',
    todayLog: h ? (((h.logs || {})['2026-12-28']) || null) : null,
    habit: h ? { currentLevel: h.currentLevel, levels: (h.levels || []).length, wakeStart: h.wakeStart, goal: h.goal,
                 created: h.createdAt, logKeys: Object.keys(h.logs || {}).sort() } : null
  };
}"""

SEED_JS = r"""(o) => {
  const st = JSON.parse(localStorage.getItem('tinyme.v1'));
  const h = st.habits[0];
  if (o.currentLevel) h.currentLevel = o.currentLevel;
  if (o.createdAt) h.createdAt = o.createdAt;
  h.logs = {};
  (o.logs || []).forEach(x => { h.logs[x.date] = x.log; });
  localStorage.setItem('tinyme.v1', JSON.stringify(st));
}"""


def _lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(rgb):
    return 0.2126 * _lin(rgb[0]) + 0.7152 * _lin(rgb[1]) + 0.0722 * _lin(rgb[2])


def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def parse_rgb(s):
    m = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", s or "")
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def stamp_log(level, total=6, clock="", start="6:50", goal="6:00", tone=None):
    """QA용 기상 성공 기록 — 앱이 저장하는 단계 스냅샷과 같은 모양."""
    t = tone if tone is not None else max(0, min(5, round((level - 1) / max(1, total - 1) * 5)))
    return {"status": "done", "met": True, "minutes": 0, "level": level, "mission": "reward_photo", "reward": "커피한잔",
            "stampTone": t, "stageIdx": level - 1, "stageLevel": level, "stageTotal": total,
            "stageClock": clock or ("6:%02d" % (50 - (level - 1) * 10) if level <= 5 else "6:00"),
            "stageStart": start, "stageGoal": goal, "targetMin": 360, "at": 1798416000000}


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
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:1400]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:700]) if detail != "" and not ok else ""))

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

    def snap_wake(page):
        page.locator('[data-action="openWakeMission"]').click()
        page.wait_for_timeout(500)
        page.locator('.sheet [data-action="wakeCameraOpen"]').click()
        page.wait_for_selector("#wakeCamVideo", timeout=6000)
        page.wait_for_timeout(800)
        page.locator('.sheet [data-action="wakeCamSnap"]').click()
        page.wait_for_timeout(1500)

    def seed(page, logs, currentLevel=None, createdAt=None):
        page.evaluate(SEED_JS, {"logs": logs, "currentLevel": currentLevel, "createdAt": createdAt})
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(650)

    def layout_ok(p, vw, vh):
        return (p["hasCard"] and p["docH"] == vh and p["scrollY"] == 0 and p["sw"] == vw
                and abs(p["gapCardTab"] - 14) <= 0.5 and p["cardOverflow"] == 0 and p["tabbarH"] == 65)

    def no_legend_ok(p):
        return (p["courseChildren"] == ["wc-count", "wc-grid", "wc-labels"] and p["legendWords"] == []
                and p["labels"] == ["6일", "30일", "30일"])

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ================= A. 66일 도장판 6색 그라데이션 (360·390·412) =================
            for vw, vh in ((360, 780), (390, 844), (412, 915)):
                ctx, page, api = new_ctx(browser, vw=vw, vh=vh, rows=[], clock=dt(6, 48, 20), tag="A%d:" % vw)
                onboard(page)
                p0 = page.evaluate(BOARD78_JS)
                ok0 = (
                    layout_ok(p0, vw, vh)
                    and p0["cells"] == 66 and p0["groups"] == [6, 30, 30]
                    and p0["doneCount"] == 0 and p0["nextIndex"] == 0
                    and all(c["tone"] is None for c in p0["samples"][:6])
                    and p0["samples"][0]["bg"] == NEXT_BG
                    and no_legend_ok(p0) and p0["wcCount"] == "0 / 66일"
                    and p0["samples"][0]["w"] > 0 and abs(p0["samples"][0]["w"] - p0["samples"][0]["h"]) <= 0.6
                )
                check("A1 %d×%d 기본(0/66) — 66칸(6·30·30) · 완료 0 · 첫 칸 연한 세이지 테두리 그대로 · 완료 칸 data-tone 없음 · 도장판 자식 3개뿐(범례 0, 색 이름 0) · 라벨 6일/30일/30일 · 스크롤 0 · 카드↔탭바 14px" % (vw, vh), ok0,
                      {k: p0[k] for k in ("cells", "groups", "doneCount", "nextIndex", "samples", "courseChildren", "courseText", "labels", "docH", "scrollY", "sw", "gapCardTab", "cardOverflow", "tabbarH", "wcCount")})
                shot(page, "a1-basic-%dx%d.png" % (vw, vh))

                # 6단계(6:50→6:00) 도장 6일 — 단계별로 다른 6색 (12-20 ~ 12-25, 습관 시작 12-28 이전이라 제안 배너 없음)
                logs = [{"date": "2026-12-%02d" % (20 + i), "log": stamp_log(i + 1)} for i in range(6)]
                seed(page, logs)
                p1 = page.evaluate(BOARD78_JS)
                fills = [parse_rgb(c) for c in p1["doneColors"]]
                rings = [parse_rgb(s) for s in p1["doneShadows"]]
                min_fill = min(contrast(c, CARD_BG) for c in fills) if all(fills) else 0
                min_ring = min(contrast(c, CARD_BG) for c in rings) if all(rings) else 0
                ok1 = (
                    p1["doneCount"] == 6 and p1["nextIndex"] == 6
                    and p1["doneTones"] == ["0", "1", "2", "3", "4", "5"]
                    and p1["doneColors"] == RGB and len(set(p1["doneColors"])) == 6
                    and all(rings) and [rings[i] == parse_rgb(RING[i]) for i in range(6)] == [True] * 6
                    and min_fill >= 1.45 and min_ring >= 2.4
                    and p1["samples"][6]["cls"] == "wc-cell is-next" and p1["samples"][6]["bg"] == NEXT_BG
                    and p1["samples"][6]["tone"] is None
                    and p1["wcCount"] == "6 / 66일"
                    and no_legend_ok(p1) and layout_ok(p1, vw, vh)
                )
                check("A2 %d×%d 도장 6일(1→6단계) — 6칸이 피치→버터→연두→민트→세이지→포레스트 6색 그라데이션(서로 다른 6색) · 7번째 칸 '다음' 그대로 · 밝은 피치/버터도 링+대비(채움 %.2f↑ · 링 %.2f↑)로 또렷 · 범례 0 · 스크롤 0 · 카드↔탭바 14px" % (vw, vh, min_fill, min_ring), ok1,
                      {"tones": p1["doneTones"], "colors": p1["doneColors"], "minFill": round(min_fill, 2), "minRing": round(min_ring, 2), "rings": p1["doneShadows"][:2], "next": p1["samples"][6], "count": p1["wcCount"], "layout": [p1["docH"], p1["scrollY"], p1["sw"], p1["gapCardTab"], p1["cardOverflow"]], "legend": p1["courseChildren"]})
                shot(page, "a2-six-tones-%dx%d.png" % (vw, vh))

                if vw == 360:
                    # A3 오늘 성공(7번째 도장) — 6색 뒤 새 도장은 다시 1단계 색(피치), 스크롤 0
                    logs7 = logs + [{"date": "2026-12-28", "log": stamp_log(1)}]
                    seed(page, logs7)
                    p3 = page.evaluate(BOARD78_JS)
                    ok3 = (
                        p3["doneCount"] == 7 and p3["doneTones"] == ["0", "1", "2", "3", "4", "5", "0"]
                        and p3["doneColors"][6] == RGB[0] and p3["rpTitle"] == TITLE_DONE
                        and p3["wcCount"] == "7 / 66일" and no_legend_ok(p3)
                        and p3["docH"] == 780 and p3["scrollY"] == 0 and p3["sw"] == 360 and p3["cardOverflow"] == 0
                    )
                    check("A3 360×780 오늘 성공 포함 7칸 — 1→6단계 6색 뒤 오늘(1단계) 도장은 피치 · '7 / 66일' · '오늘도 성공했어요!' · 범례 0 · 스크롤 0(7일째부터 카드 아래 '새 습관 시작하기' 버튼은 기존 규칙 그대로)", ok3,
                          {k: p3[k] for k in ("doneCount", "doneTones", "doneColors", "rpTitle", "wcCount", "docH", "scrollY", "gapCardTab", "cardOverflow", "courseChildren")})
                    shot(page, "a3-seven-360.png")

                    # A4 예전 기록 폴백 — 단계 정보 없음 → 피치 · level 만 → 매핑 · stageIdx 만 → 매핑 · 저장된 stampTone 우선
                    legacy = [
                        {"date": "2026-12-21", "log": {"status": "done", "met": True, "minutes": 0, "at": 1}},
                        {"date": "2026-12-22", "log": {"status": "done", "met": True, "minutes": 0, "level": 3, "at": 2}},
                        {"date": "2026-12-23", "log": {"status": "done", "met": True, "minutes": 0, "stageIdx": 4, "stageTotal": 6, "at": 3}},
                        {"date": "2026-12-24", "log": {"status": "done", "met": True, "minutes": 0, "level": 1, "stampTone": 5, "at": 4}},
                    ]
                    seed(page, legacy)
                    p4 = page.evaluate(BOARD78_JS)
                    ok4 = (
                        p4["doneCount"] == 4 and p4["doneTones"] == ["0", "2", "4", "5"]
                        and p4["doneColors"] == [RGB[0], RGB[2], RGB[4], RGB[5]]
                        and p4["wcCount"] == "4 / 66일" and layout_ok(p4, 360, 780)
                    )
                    check("A4 360×780 예전 기록 폴백 — 단계 정보 없는 기록은 1단계 색(피치) · level=3 만 있으면 연두(인덱스 2) · stageIdx=4/6 이면 세이지(인덱스 4) · 저장된 stampTone=5 는 level 과 무관하게 포레스트", ok4,
                          {"tones": p4["doneTones"], "colors": p4["doneColors"], "count": p4["wcCount"]})
                ctx.close()

            # ================= B. 단계가 올라가도 과거 도장 색은 그대로 (360×780 실제 저장 흐름) =================
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], clock=dt(6, 38, 20), tag="B:")
            onboard(page)
            five = [{"date": "2026-12-%02d" % (23 + i), "log": stamp_log(1)} for i in range(5)]
            seed(page, five)
            pb0 = page.evaluate(BOARD78_JS)
            okb0 = (pb0["doneCount"] == 5 and pb0["doneTones"] == ["0"] * 5 and pb0["doneColors"] == [RGB[0]] * 5
                    and pb0["wcCount"] == "5 / 66일" and layout_ok(pb0, 360, 780))
            check("B1 360×780 1단계 5일 성공 — 5칸 모두 피치(#E7B18F) · '5 / 66일' · 스크롤 0 · 카드↔탭바 14px", okb0,
                  {k: pb0[k] for k in ("doneCount", "doneTones", "doneColors", "wcCount", "docH", "scrollY", "gapCardTab", "cardOverflow")})

            # 단계 올리기(2단계 6:40) 후 다시 그려도 예전 도장 색 그대로
            seed(page, five, currentLevel=2)
            pb1 = page.evaluate(BOARD78_JS)
            okb1 = (pb1["levelPill"] == "2단계" and pb1["hero"].startswith("6:40")
                    and pb1["doneCount"] == 5 and pb1["doneTones"] == ["0"] * 5 and pb1["doneColors"] == [RGB[0]] * 5
                    and layout_ok(pb1, 360, 780))
            check("B2 360×780 2단계로 올림 — 오늘 헤더 '[2단계] 6:40 기상' · 예전 1단계 도장 5칸은 그대로 피치(색 바뀜 0) · 스크롤 0 · 카드↔탭바 14px", okb1,
                  {k: pb1[k] for k in ("levelPill", "hero", "doneCount", "doneTones", "doneColors", "docH", "scrollY", "gapCardTab")})

            # 6:38 카메라 인증(6:40 ±10분) → 오늘 기록에 단계 스냅샷 저장 · 6번째 칸만 버터
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1500)
            pb2 = page.evaluate(BOARD78_JS)
            okb2a = (pb2["activeTab"] == "아침카페" and pb2["todayHidden"] is True and pb2["toast"] == TOAST_DONE)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
                page.wait_for_timeout(600)
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(700)
            pb3 = page.evaluate(BOARD78_JS)
            lg = pb3["todayLog"] or {}
            snap_ok = (lg.get("status") == "done" and lg.get("stampTone") == 1 and lg.get("stageIdx") == 1 and lg.get("stageLevel") == 2
                       and lg.get("stageTotal") == 6 and lg.get("stageClock") == "6:40" and lg.get("stageStart") == "6:50"
                       and lg.get("stageGoal") == "6:00" and lg.get("targetMin") == 360 and lg.get("level") == 2)
            okb2 = (okb2a and snap_ok
                    and pb3["doneCount"] == 6 and pb3["doneTones"] == ["0", "0", "0", "0", "0", "1"]
                    and pb3["doneColors"] == [RGB[0]] * 5 + [RGB[1]]
                    and pb3["nextIndex"] == 6 and pb3["wcCount"] == "6 / 66일"
                    and pb3["rpTitle"] == TITLE_DONE and no_legend_ok(pb3) and layout_ok(pb3, 360, 780))
            check("B3 360×780 2단계(6:40)로 오늘 인증 저장 → 기록에 stampTone 1 · stageIdx 1 · stageLevel 2 · stageTotal 6 · stageClock 6:40 · stageStart 6:50 · stageGoal 6:00 · targetMin 360 저장 · 앞 5칸 피치 그대로 + 오늘 6번째 칸만 버터(#E8CF82) · 저장 후 아침카페 자동 이동(v77) · 스크롤 0 · 범례 0", okb2,
                  {"toast": pb2["toast"], "cafe": [pb2["activeTab"], pb2["todayHidden"]], "log": lg, "tones": pb3["doneTones"], "colors": pb3["doneColors"], "layout": [pb3["docH"], pb3["scrollY"], pb3["sw"], pb3["gapCardTab"], pb3["cardOverflow"]]})
            shot(page, "b3-levelup-360.png")
            ctx.close()

            # ================= C. 시간 내 성공 첫 도장 + 시간 외 0 + v77 회귀 (360·390) =================
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], clock=dt(6, 48, 20), tag="C:")
            onboard(page)
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1500)
            pc0 = page.evaluate(BOARD78_JS)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
                page.wait_for_timeout(600)
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(700)
            pc = page.evaluate(BOARD78_JS)
            lc = pc["todayLog"] or {}
            okc = (
                pc0["activeTab"] == "아침카페" and pc0["todayHidden"] is True and pc0["toast"] == TOAST_DONE
                and lc.get("status") == "done" and lc.get("stampTone") == 0 and lc.get("stageIdx") == 0 and lc.get("stageLevel") == 1
                and lc.get("stageTotal") == 6 and lc.get("stageClock") == "6:50" and lc.get("stageGoal") == "6:00"
                and lc.get("stageStart") == "6:50" and lc.get("targetMin") == 360 and lc.get("level") == 1
                and pc["doneCount"] == 1 and pc["doneTones"] == ["0"] and pc["doneColors"] == [RGB[0]]
                and pc["nextIndex"] == 1 and pc["wcCount"] == "1 / 66일" and pc["rpTitle"] == TITLE_DONE
                and pc["actions"] == [] and no_legend_ok(pc) and layout_ok(pc, 360, 780)
                and pc["tabs"] == ["오늘", "아침카페"]
            )
            check("C1 360×780 6:48 첫 기상 인증(6:50 ±10분) → 오늘 기록에 stampTone 0 · stageIdx 0 · stageLevel 1 · stageTotal 6 · stageClock 6:50 · stageStart/Goal 저장 · 도장 1칸 피치(#E7B18F) · 2번째 칸 '다음' · 스크롤 0 · 카드↔탭바 14px · 범례 0 · 저장 후 아침카페 자동 이동", okc,
                  {"cafe": [pc0["activeTab"], pc0["todayHidden"], pc0["toast"]], "log": lc, "tones": pc["doneTones"], "colors": pc["doneColors"], "rp": pc["rpTitle"], "layout": [pc["docH"], pc["scrollY"], pc["sw"], pc["gapCardTab"], pc["cardOverflow"]], "tabs": pc["tabs"]})
            shot(page, "c1-first-stamp-360.png")
            ctx.close()

            # C2 390×844 시간 외(10:24) — 도장 0 유지 · 스크롤 0 · 카드↔탭바 14px · 새싹 264
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=[], clock=dt(10, 24, 20), tag="C2:")
            onboard(page)
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1500)
            pc2a = page.evaluate(BOARD78_JS)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
                page.wait_for_timeout(600)
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(700)
            pc2 = page.evaluate(BOARD78_JS)
            l2 = pc2["todayLog"] or {}
            okc2 = (
                pc2a["activeTab"] == "아침카페" and pc2a["toast"] == TOAST_OFF
                and l2.get("status") == "offtime" and l2.get("met") is False
                and pc2["doneCount"] == 0 and pc2["nextIndex"] == 0 and pc2["wcCount"] == "0 / 66일"
                and pc2["rpTitle"] == TITLE_OFF and pc2["actions"] == ["기상 인증하기"]
                and no_legend_ok(pc2) and layout_ok(pc2, 390, 844) and pc2["tabs"] == ["오늘", "아침카페"]
            )
            check("C2 390×844 시간 외(10:24) 저장 → 도장 0칸 그대로('0 / 66일') · '늦었지만 함께한 아침' · 시간 외 토스트 + 아침카페 자동 이동(v77) · 범례 0 · 스크롤 0 · 카드↔탭바 14px", okc2,
                  {"cafe": [pc2a["activeTab"], pc2a["toast"]], "log": l2, "done": pc2["doneCount"], "next": pc2["nextIndex"], "rp": pc2["rpTitle"], "actions": pc2["actions"], "layout": [pc2["docH"], pc2["scrollY"], pc2["sw"], pc2["gapCardTab"], pc2["cardOverflow"]]})
            shot(page, "c2-offtime-390.png")
            ctx.close()

            # ================= D. 4단계(6:30→6:00) 습관 — 6색 사이 자연 매핑 (360×780) =================
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], clock=dt(6, 28, 20), tag="D:")
            page.locator('.clock-pick[data-field="start"]').click()
            page.wait_for_timeout(150)
            page.locator('[data-action="obTimeStep"][data-delta="-10"]').click()
            page.wait_for_timeout(150)
            page.locator('[data-action="obTimeStep"][data-delta="-10"]').click()
            page.wait_for_timeout(180)
            flow = page.locator(".clock-flow").inner_text().replace("\n", " ").strip()
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            page.wait_for_timeout(150)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#obNick", timeout=5000)
            page.wait_for_timeout(150)
            page.fill("#obNick", "룩말♡")
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(180)
            page.fill("#fWakePurpose", "따뜻한 물 한 잔")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(450)
            pd0 = page.evaluate(BOARD78_JS)
            okd0 = (re.sub(r"\s+", "", flow) == "6:30→6:00·4단계"
                    and pd0["habit"] and pd0["habit"]["levels"] == 4
                    and pd0["groups"] == [6, 20, 40] and pd0["cells"] == 66
                    and pd0["hero"].startswith("6:30") and pd0["levelPill"] == "1단계"
                    and layout_ok(pd0, 360, 780)
                    and pd0["courseChildren"] == ["wc-count", "wc-grid", "wc-labels"] and pd0["legendWords"] == []
                    and pd0["labels"] == ["6일", "20일", "40일"])
            check("D1 360×780 4단계(6:30→6:00) 습관 만들기 — 1/4 '6:30 → 6:00 · 4단계' · 도장판 66칸(6·20·40 · 라벨 6일/20일/40일) · 오늘 '[1단계] 6:30 기상' · 스크롤 0 · 범례 0", okd0,
                  {"flow": flow, "habit": pd0["habit"], "groups": pd0["groups"], "labels": pd0["labels"], "hero": pd0["hero"], "layout": [pd0["docH"], pd0["scrollY"], pd0["gapCardTab"], pd0["cardOverflow"]]})

            # 4단계: 1~4단계 기록 → 6색 사이 [0, 2, 3, 5] (피치·연두·민트·포레스트) · stampTone 없는 기록으로 매핑 검사
            l4 = [{"date": "2026-12-%02d" % (24 + i), "log": {"status": "done", "met": True, "minutes": 0, "level": i + 1, "stageIdx": i, "stageTotal": 4, "at": i}} for i in range(4)]
            seed(page, l4)
            pd1 = page.evaluate(BOARD78_JS)
            okd1 = (pd1["doneCount"] == 4 and pd1["doneTones"] == ["0", "2", "3", "5"]
                    and pd1["doneColors"] == [RGB[0], RGB[2], RGB[3], RGB[5]]
                    and pd1["wcCount"] == "4 / 66일" and layout_ok(pd1, 360, 780))
            check("D2 360×780 4단계 기록 매핑 — 1단계 피치(0) · 2단계 연두(2) · 3단계 민트(3) · 4단계 포레스트(5) — 6색 사이에 자연스럽게 매핑 · 스크롤 0", okd1,
                  {"tones": pd1["doneTones"], "colors": pd1["doneColors"], "count": pd1["wcCount"], "layout": [pd1["docH"], pd1["scrollY"], pd1["gapCardTab"]]})

            # 6:28 카메라 인증(6:30 ±10분) → 4단계 습관의 저장 스냅샷 · 5번째 칸 피치
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1500)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
                page.wait_for_timeout(600)
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(700)
            pd2 = page.evaluate(BOARD78_JS)
            ld = pd2["todayLog"] or {}
            okd2 = (ld.get("status") == "done" and ld.get("stampTone") == 0 and ld.get("stageIdx") == 0 and ld.get("stageLevel") == 1
                    and ld.get("stageTotal") == 4 and ld.get("stageClock") == "6:30" and ld.get("stageStart") == "6:30"
                    and ld.get("stageGoal") == "6:00" and ld.get("targetMin") == 360
                    and pd2["doneCount"] == 5 and pd2["doneTones"] == ["0", "2", "3", "5", "0"]
                    and pd2["doneColors"] == [RGB[0], RGB[2], RGB[3], RGB[5], RGB[0]]
                    and layout_ok(pd2, 360, 780))
            check("D3 360×780 4단계 6:28 인증 저장 — 기록에 stampTone 0 · stageTotal 4 · stageClock 6:30 · stageStart 6:30 · stageGoal 6:00 · targetMin 360 저장 · 5번째 칸 피치 · 스크롤 0 · 카드↔탭바 14px", okd2,
                  {"log": ld, "tones": pd2["doneTones"], "colors": pd2["doneColors"], "layout": [pd2["docH"], pd2["scrollY"], pd2["gapCardTab"], pd2["cardOverflow"]]})
            shot(page, "d3-four-levels-360.png")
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
                check("H1 버전 20261228-78 — index.html ?v=20261228-78 · manifest.json ?v=20261228-78 · data.js version '20261228-78' · sw.js CACHE 'habitgarden-20261228-78'(이전 77 캐시 아님)",
                      "styles.css?v=20261228-78" in idx and "js/app.js?v=20261228-78" in idx and "?v=20261228-78" in man
                      and "version: '20261228-78'" in dat and "var CACHE = 'habitgarden-20261228-78'" in swj
                      and "habitgarden-20261228-77" not in swj and "?v=20261228-77" not in idx and "?v=20261228-77" not in man,
                      [("idx78", "20261228-78" in idx), ("man78", "20261228-78" in man), ("data", "version: '20261228-78'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])

                tones_decl = "var WAKE_STAMP_TONES = ['#E7B18F', '#E8CF82', '#BBD38F', '#8BC3A0', '#5B9E75', '#2E6B47'];"
                done_i = appjs.find("status: 'done', met: true, minutes: lv.minutes, level: h.currentLevel, mission: 'reward_photo', reward: reward, photoAt: takenIso, photo: '' }, stageMeta)")
                off_i = appjs.find("status: 'offtime', met: false, minutes: 0, level: h.currentLevel, mission: 'reward_photo', reward: reward, photoAt: takenIso, photo: photo }, stageMeta)")
                meta_i = appjs.find("var stageMeta = wakeStageStampMeta(h);")
                tone_attr_i = appjs.find("var toneAttr = g < doneTotal ? ' data-tone=\"' + tone + '\"' : '';")
                course_i = appjs.find("function wakeCourseHtml(g, h)")
                course_body = appjs[course_i:course_i + 1700] if course_i >= 0 else ""
                check("H2 6색 코드 — WAKE_STAMP_TONES 6색 선언 · wakeStageStampMeta(저장 스냅샷) · wakeStampToneOfLog(저장 색 우선→단계 매핑→폴백) · 도장 칸 data-tone · wakeMissionDone 시간 내/외 모두 stageMeta 저장 · wakeCourseHtml 에 범례 없음",
                      tones_decl in appjs and "function wakeStageStampMeta(h)" in appjs and "function wakeStampToneOfLog(h, log)" in appjs
                      and "function wakeStampTones(h, count)" in appjs and tone_attr_i > 0 and done_i > 0 and off_i > 0 and meta_i > 0 and done_i > meta_i
                      and "wakeStampTones(h, dayN)" in course_body and "범례" not in course_body,
                      {"tones": tones_decl in appjs, "meta": meta_i, "done": done_i, "off": off_i, "toneAttr": tone_attr_i, "course": course_i})

                v78css = css.split("v20261228-78")[-1] if "v20261228-78" in css else ""
                css_ok = all(('.wc-cell.is-done[data-tone="%d"]{background:%s;' % (i, HEX[i])) in v78css for i in range(6))
                ring_ok = all((('inset 0 0 0 %s %s,' % (RING_W[i], RING_HEX[i])) in v78css) for i in range(6))
                check("H3 CSS v20261228-78 블록 — data-tone 0~5 각각 지정색(#E7B18F·#E8CF82·#BBD38F·#8BC3A0·#5B9E75·#2E6B47) + 같은 계열 진한 안쪽 링(밝은 칸 대비) · 기존 is-next 규칙 유지",
                      css_ok and ring_ok and ".wc-cell.is-next{background:#F4F8F1;box-shadow:inset 0 0 0 1.4px #7FA083}" in css,
                      {"css_ok": css_ok, "ring_ok": ring_ok, "missing": [i for i in range(6) if ('.wc-cell.is-done[data-tone="%d"]{background:%s;' % (i, HEX[i])) not in v78css]})

                v77ok = (
                    ".today-hero.today-hero-clock{font-size:47px}" in css and ".today-level{height:26px;padding:0 12px;font-size:14px}" in css
                    and ".quest-card .actions .btn{font-size:18.5px}" in css and "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css
                    and "background-color:#E2CEAE" in css and "wake-prev-cap" not in appjs
                    and ".wake-prev{position:relative;margin-top:14px;border-radius:16px;overflow:hidden;border:1px solid var(--line);background:#0f1f16;display:block;aspect-ratio:1/1}" in css
                    and "<span>아침카페</span>" in idx and "group: '아침카페'" in dat
                    and appjs.count("goCafeAfterWakeSave();") == 2
                    and ".ob-step-meta{font-size:13.5px}" in css and ".set-btn{font-size:16px}" in css
                    and ".tbl-board::before,.tbl-board::after{display:none;content:none}" in css
                )
                check("H4 v77 회귀 코드 유지 — 저장 후 아침카페 자동 이동(goCafeAfterWakeSave 2회) · 오늘 메인 글씨(47/14·26·18.5) · 새싹 202~276 · 밝은 오크 #E2CEAE · 탭 '아침카페' · 미리보기 캡션 0 · 위저드·설정 글씨 확대 · 전광판 테이프 제거",
                      v77ok, {"todayHero": ".today-hero.today-hero-clock{font-size:47px}" in css, "oak": "background-color:#E2CEAE" in css,
                              "tab": "<span>아침카페</span>" in idx, "goCafe": appjs.count("goCafeAfterWakeSave();"), "ob": ".ob-step-meta{font-size:13.5px}" in css})
            except Exception as ex:
                check("H1–H4 버전·코드 확인", False, str(ex))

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
