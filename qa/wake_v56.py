"""아침나무 v20261227-56 로컬/라이브 QA (360×780 · 390×844) —
① 오늘 화면: 나무 위 '환경 체크' 알약·하단 시트 제거 · '오늘 밤 취침 23:50' 줄 복원 ·
   '6일/30일/30일'(동적) 막대 아래 '환경 체크' 항목이 바로 펼쳐 보이고 체크 토글 동작
② 1/3 '지금 / 목표' 두 시각 → 10분 간격 동적 단계(6:50→6:00 = 6단계, 6:30→6:00 = 4단계, 7:10→6:00 = 8단계) ·
   66일 자동 배분(6+30+30 / 6+20+40 / 6+40+20) · 2/3 사다리 · 66일 완성 흐름 막대·설명 3칸 막대 비율 가운데 정렬
③ 3/3 세팅 예시 3개('11시 50분 전에 자기'·'주말에도 비슷하게 일어나기'·'핸드폰 멀리 두기', '11시 전에 잠들기' 제거)
④ 오늘 메인 버튼 '기상 인증하기' → 3초 꾹 + 물 한 잔 → 오늘 완료 + 모임 '기상 인증' 자동 기록(중복 방지) ·
   모임에서 먼저 인증해도 오늘 화면이 완료 표시 · 실패를 기록해도 나무·N/66일 그대로
⑤ 설정 화면: '습관'·'전날 밤 준비' 섹션 제거 → 데이터·지원 현황·정보만 남음
⑥ 수정 1/3(지금·목표 불러오기) → 2/3 → 3/3 → 저장 → 오늘 화면 동적 반영

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v56.py [--base URL]
"""
import argparse
import json
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261227-56"
SHOTS = ROOT / "qa" / "shots" / "wake56"
OUT = ROOT / "qa" / "wake_v56.json"

UNIT_COLOR = "rgb(78, 107, 85)"  # #4E6B55
NEW_REASONS = ["너무 늦게 잤어요.", "알람을 끄고 다시 잤어요.", "알람을 못 들었어요.", "자기 전 폰을 오래 봤어요.", "목표 시간이 너무 빨랐어요.", "몸이 좋지 않았어요.", "기타 (직접 입력)"]
ENV_EX_DEFAULT = ["11시 50분 전에 자기", "주말에도 비슷하게 일어나기", "핸드폰 멀리 두기"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://jisun0914-dotcom.github.io/tiny-me/")
    args = ap.parse_args()
    base = args.base.rstrip("/") + f"/?v={VERSION}"
    SHOTS.mkdir(parents=True, exist_ok=True)
    results = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:170]) if detail else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(420)
        page.screenshot(path=str(SHOTS / name))

    def new_page(browser, vw, vh, errors, tag=""):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1,
                                  has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.on("pageerror", lambda e: errors.append(tag + str(e)))
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", lambda r: r.continue_() if r.request.method in ("GET", "OPTIONS") else r.abort())
        page.goto(base, wait_until="networkidle")
        page.evaluate("() => { localStorage.clear(); }")
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob")
        page.wait_for_timeout(250)
        return ctx, page

    CLOCK_JS = """() => ({
      h1: document.querySelector('.ob h1').textContent.trim(),
      lead: document.querySelector('.ob .lead').textContent.trim(),
      picks: Array.from(document.querySelectorAll('.clock-pick')).map(b => b.textContent.replace(/\\s+/g, '').trim()),
      pickOn: (document.querySelector('.clock-pick.is-on') || {}).dataset ? document.querySelector('.clock-pick.is-on').dataset.field : null,
      ap: document.querySelector('.clock-ampm').textContent.trim(),
      time: document.getElementById('obClockTime').textContent.trim(),
      flow: document.querySelector('.clock-flow') && document.querySelector('.clock-flow').textContent.replace(/\\s+/g, ' ').trim(),
      steps: Array.from(document.querySelectorAll('.clock-step')).map(b => b.textContent.trim()),
      dis: Array.from(document.querySelectorAll('.clock-step')).map(b => b.disabled),
      btns: Array.from(document.querySelectorAll('.ob .btn')).map(b => b.textContent.trim()),
      sw: document.documentElement.scrollWidth,
      scroll: [document.querySelector('.page-overlay').scrollHeight, document.querySelector('.page-overlay').clientHeight],
      grid: document.querySelectorAll('.time-grid, .time-cell, .clock-sub').length,
      txt: document.querySelector('.ob').textContent.replace(/\\s+/g, ' ').trim()
    })"""

    ROAD_JS = """() => {
      const r = document.querySelector('.road66');
      const bar = r.querySelector('.road66-bar');
      const br = bar.getBoundingClientRect();
      const segs = Array.from(r.querySelectorAll('.road66-seg')).map(s => { const b = s.getBoundingClientRect(); return { t: s.textContent.trim(), l: Math.round(b.left), r: Math.round(b.right), c: Math.round(b.left + b.width / 2), w: Math.round(b.width), flex: getComputedStyle(s).flexGrow }; });
      const cols = Array.from(r.querySelectorAll('.road66-col')).map(c => { const b = c.getBoundingClientRect(); const ph = c.querySelector('.road66-phase'); const rg = document.createRange(); rg.selectNodeContents(ph); const tb = rg.getBoundingClientRect(); return { phase: ph.textContent.trim(), l: Math.round(b.left), r: Math.round(b.right), c: Math.round(b.left + b.width / 2), textC: Math.round(tb.left + tb.width / 2), align: getComputedStyle(c).textAlign, tm: c.querySelector('.road66-tm').textContent.trim(), note: c.querySelector('.road66-note').textContent.trim(), top: Math.round(b.top) }; });
      const ov = document.querySelector('.page-overlay');
      return { sum: r.querySelector('.road66-sum').textContent.trim(), barL: Math.round(br.left), barR: Math.round(br.right), barH: Math.round(br.height), barBottom: Math.round(br.bottom),
        segs, cols, old: r.querySelectorAll('.road66-list, .road66-step, .road66-mark').length,
        steps: Array.from(document.querySelectorAll('.rule5-step')).map(s => s.textContent.replace(/\\s+/g, ' ').trim()),
        legendTxt: r.querySelector('.road66-legend').textContent.replace(/\\s+/g, ' ').trim(),
        sw: document.documentElement.scrollWidth, scroll: [ov.scrollHeight, ov.clientHeight] };
    }"""

    TODAY_JS = """() => {
      const q = document.getElementById('questCard');
      const tabs = document.getElementById('tabbar');
      const rec = sel => { const e = q.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), h: Math.round(b.height) }; };
      const hero = q.querySelector('.today-hero');
      const unit = q.querySelector('.today-hero-unit');
      return {
        hero: hero && hero.textContent.trim(), unit: unit && unit.textContent.trim(),
        unitFont: unit && getComputedStyle(unit).fontSize, unitWeight: unit && getComputedStyle(unit).fontWeight, unitColor: unit && getComputedStyle(unit).color,
        level: q.querySelector('.today-level') && q.querySelector('.today-level').textContent.trim(),
        sub: q.querySelector('.today-hero-sub') && q.querySelector('.today-hero-sub').textContent.replace(/\\s+/g, ' ').trim(),
        subB: q.querySelector('.today-hero-sub b') && q.querySelector('.today-hero-sub b').textContent.trim(),
        subColor: q.querySelector('.today-hero-sub') && getComputedStyle(q.querySelector('.today-hero-sub')).color,
        subBColor: q.querySelector('.today-hero-sub b') && getComputedStyle(q.querySelector('.today-hero-sub b')).color,
        subFont: q.querySelector('.today-hero-sub') && getComputedStyle(q.querySelector('.today-hero-sub')).fontSize,
        pills: q.querySelectorAll('.env-pill, .today-env-pill').length,
        envCards: q.querySelectorAll('.env-card, .env-head, .env-body, .env-sheet-list, .env-sleep').length,
        envDirect: q.querySelectorAll('.env-direct').length,
        envHead: q.querySelector('.env-direct-head') && q.querySelector('.env-direct-head').textContent.replace(/\\s+/g, ' ').trim(),
        envIco: q.querySelector('.env-direct-head .env-ico') && q.querySelector('.env-direct-head .env-ico').textContent.trim(),
        envCount: q.querySelector('.env-direct-head .env-count') && q.querySelector('.env-direct-head .env-count').textContent.trim(),
        envRows: Array.from(q.querySelectorAll('.env-direct .env-row')).map(r => ({ t: r.querySelector('.env-t').textContent.trim(), on: r.classList.contains('is-on'), pressed: r.getAttribute('aria-pressed'), top: Math.round(r.getBoundingClientRect().top), h: Math.round(r.getBoundingClientRect().height) })),
        envNote: q.querySelector('.env-direct .env-note') && q.querySelector('.env-direct .env-note').textContent.trim(),
        envEdit: q.querySelector('.env-direct .env-edit') && q.querySelector('.env-direct .env-edit').textContent.trim(),
        bars: Array.from(q.querySelectorAll('.wc-seg')).map(s => s.textContent.trim()),
        barFlex: Array.from(q.querySelectorAll('.wc-seg')).map(s => getComputedStyle(s).flexGrow),
        count: q.querySelector('.wc-count') && q.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(),
        mainBtn: q.querySelector('.actions .btn') && q.querySelector('.actions .btn').textContent.trim(),
        mainAction: q.querySelector('.actions .btn') && q.querySelector('.actions .btn').dataset.action,
        link: q.querySelector('.quest-link') && q.querySelector('.quest-link').textContent.trim(),
        rp: q.querySelector('.record-panel') && q.querySelector('.record-panel').textContent.replace(/\\s+/g, ' ').trim(),
        rpLine: q.querySelector('.rp-line') && q.querySelector('.rp-line').textContent.trim(),
        rects: { head: rec('.today-head'), tree: rec('.quest-tree'), course: rec('.wake-course'), env: rec('.env-direct'), actions: rec('.actions'), record: rec('.record-panel') },
        envN: q.dataset.envN,
        cardTop: Math.round(q.getBoundingClientRect().top), cardBottom: Math.round(q.getBoundingClientRect().bottom), tabsTop: Math.round(tabs.getBoundingClientRect().top),
        docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
        treeStage: q.querySelector('.quest-tree') && q.querySelector('.quest-tree').dataset.stage,
        treeDay: q.querySelector('.quest-tree') && q.querySelector('.quest-tree').dataset.day,
        sheet: document.querySelectorAll('.sheet').length
      };
    }"""

    def hold_wake(page):
        """기상 미션: 3초 꾹 누르기 → 물 한 잔 마셨어요."""
        page.wait_for_selector("#wakeHold", timeout=3000)
        page.wait_for_timeout(450)
        box = page.locator("#wakeHold").bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(cx, cy)
        page.mouse.down()
        page.wait_for_timeout(3350)
        page.mouse.up()
        page.wait_for_selector("#wakePhoto", state="attached", timeout=2500)
        page.get_by_role("button", name="물 한 잔 마셨어요").click()
        page.wait_for_selector(".gift-card", timeout=4000)
        page.wait_for_timeout(900)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        errors = []
        try:
            # ================= A. 온보딩 1/3 (기본 지금 6:50 → 목표 6:00) =================
            ctx, page = new_page(browser, 360, 780, errors, "A:")
            s1 = page.evaluate(CLOCK_JS)
            check("A1 1/3 제목/리드 — '지금'과 '목표' 두 시각 안내", s1["h1"] == "몇 시에 일어나고 싶나요?" and "지금" in s1["lead"] and "목표" in s1["lead"], [s1["h1"], s1["lead"]])
            check("A2 1/3 '지금 6:50 / 목표 6:00' 두 칸 · 기본 선택은 목표", s1["picks"] == ["지금오전6:50", "목표오전6:00"] and s1["pickOn"] == "goal", [s1["picks"], s1["pickOn"]])
            check("A3 1/3 큰 시계 = 고른 칸(목표 6:00) · -10분/+10분 · '다음'", s1["time"] == "6:00" and s1["ap"] == "오전" and s1["steps"] == ["-10분", "+10분"] and s1["btns"] == ["다음"], [s1["time"], s1["steps"], s1["btns"]])
            check("A4 1/3 흐름 한 줄 '6:50 → 6:00 · 6단계' (기본 6단계)", s1["flow"] == "6:50→6:00·6단계", s1["flow"])
            check("A5 1/3 시간 그리드·옛 시작줄 없음 · 360×780 한 화면", s1["grid"] == 0 and s1["scroll"][0] <= s1["scroll"][1] and s1["sw"] <= 360, [s1["grid"], s1["scroll"], s1["sw"]])
            shot(page, "01-onboarding-1.png")

            # 지금 칸 선택 → -10분 두 번 → 6:30 → 4단계
            page.locator(".clock-pick[data-field='start']").click()
            page.wait_for_timeout(120)
            c_pick = page.evaluate(CLOCK_JS)
            check("A6 '지금' 칸 누르면 큰 시계가 지금(6:50)으로 바뀜", c_pick["pickOn"] == "start" and c_pick["time"] == "6:50", [c_pick["pickOn"], c_pick["time"]])
            page.locator(".clock-step", has_text="-10분").click()
            page.locator(".clock-step", has_text="-10분").click()
            page.wait_for_timeout(150)
            c4 = page.evaluate(CLOCK_JS)
            check("A7 지금 6:30 → 목표 6:00 · 4단계로 동적 계산", c4["picks"] == ["지금오전6:30", "목표오전6:00"] and c4["flow"] == "6:30→6:00·4단계", [c4["picks"], c4["flow"]])
            shot(page, "01b-onboarding-1-630.png")

            # 목표 칸 → +10분 세 번: 목표가 지금과 같아지려 하면 지금도 함께 올라감(유효성)
            page.locator(".clock-pick[data-field='goal']").click()
            page.wait_for_timeout(100)
            for _ in range(3):
                page.locator(".clock-step", has_text="+10분").click()
                page.wait_for_timeout(70)
            cg = page.evaluate(CLOCK_JS)
            check("A8 목표가 지금과 같아지려 하면 지금도 +10분 함께 보정 (6:40→6:30 · 2단계)", cg["picks"] == ["지금오전6:40", "목표오전6:30"] and cg["flow"] == "6:40→6:30·2단계", [cg["picks"], cg["flow"]])

            # 지금 칸 → -10분: 지금이 목표보다 이르게 되면 목표도 함께 내려감
            page.locator(".clock-pick[data-field='start']").click()
            page.wait_for_timeout(100)
            page.locator(".clock-step", has_text="-10분").click()
            page.wait_for_timeout(120)
            cs = page.evaluate(CLOCK_JS)
            check("A9 지금이 목표보다 이르게 되면 목표도 -10분 함께 보정 (6:30→6:20 · 2단계)", cs["picks"] == ["지금오전6:30", "목표오전6:20"] and cs["flow"] == "6:30→6:20·2단계", [cs["picks"], cs["flow"]])

            # 차이 100분 상한: 지금 +10분 반복 → 상한에서 잠김
            for _ in range(14):
                if page.locator(".clock-step", has_text="+10분").is_disabled():
                    break
                page.locator(".clock-step", has_text="+10분").click()
                page.wait_for_timeout(45)
            cmax = page.evaluate(CLOCK_JS)
            check("A10 지금-목표 차이 100분(11단계)에서 +10분 잠김", cmax["flow"] == "8:00→6:20·11단계" and cmax["dis"][1] is True, [cmax["picks"], cmax["flow"], cmax["dis"]])

            # 새로 시작해 기본값 확인 후 다음
            ctx.close()
            ctx, page = new_page(browser, 360, 780, errors, "B:")
            # ================= B. 기본 6:50 → 6:00 온보딩 2/3·3/3 → 오늘 =================
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            page.wait_for_timeout(250)
            r66 = page.evaluate(ROAD_JS)
            check("B1 2/3 사다리 6단계 — '6시 50분 기상' ~ '6시 기상'", r66["steps"] == ["1단계6시 50분 기상", "2단계6시 40분 기상", "3단계6시 30분 기상", "4단계6시 20분 기상", "5단계6시 10분 기상", "6단계6시 기상"], r66["steps"])
            check("B2 66일 완성 흐름 합계 '6 + 30 + 30 = 66일' · 막대 '6일/30일/30일'", r66["sum"] == "6 + 30 + 30 = 66일" and [s["t"] for s in r66["segs"]] == ["6일", "30일", "30일"], [r66["sum"], [s["t"] for s in r66["segs"]]])
            check("B3 막대 비율 6:30:30 · 높이 24px · 간격 4px · 세로 타임라인 없음", [s["flex"] for s in r66["segs"]] == ["6", "30", "30"] and r66["barH"] == 24 and r66["segs"][1]["l"] - r66["segs"][0]["r"] == 4 and r66["old"] == 0, [[s["flex"] for s in r66["segs"]], r66["barH"]])
            check("B4 설명 3칸 = 적응기(6:50)/당기기(6:50 → 6:00)/정착기(6:00)", [c["phase"] for c in r66["cols"]] == ["적응기", "당기기", "정착기"] and [c["tm"] for c in r66["cols"]] == ["6:50", "6:50 → 6:00", "6:00"] and [c["note"] for c in r66["cols"]] == ["동작 익히기", "5일마다 -10분", "습관 완성"], r66["cols"])
            check("B5 설명 3칸 = 위 막대와 같은 비율(flex)로 가운데 정렬 — 당기기·정착기가 자기 막대 정중앙", abs(r66["cols"][1]["textC"] - r66["segs"][1]["c"]) <= 1 and abs(r66["cols"][2]["textC"] - r66["segs"][2]["c"]) <= 1 and r66["cols"][1]["align"] == "center" and r66["cols"][2]["align"] == "center", [{"textC": c["textC"], "segC": s["c"]} for c, s in zip(r66["cols"], r66["segs"])])
            check("B6 적응기 칸은 왼쪽 정렬 · 잘리지 않음(동작 익히기 표시)", r66["cols"][0]["align"] == "left" and "동작 익히기" in r66["legendTxt"] and r66["cols"][0]["l"] == r66["barL"], r66["legendTxt"])
            check("B7 2/3 360×780 한 화면 · 가로 넘침 없음", r66["scroll"][0] <= r66["scroll"][1] and r66["sw"] <= 360, [r66["scroll"], r66["sw"]])
            shot(page, "02-onboarding-2.png")

            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.wait_for_timeout(250)
            s3 = page.evaluate("""() => { const ob = document.querySelector('.ob'); const env = ob.querySelector('.env-block'); return { ex: Array.from(env.querySelectorAll('.env-ex-item .env-ex-txt')).map(e => e.textContent.trim()), exOn: Array.from(env.querySelectorAll('.env-ex-item .env-cb')).map(c => c.checked), add: env.querySelector('.env-add').textContent.trim(), title: env.querySelector('.t3-title').textContent.trim(), guide: env.querySelector('.env-guide').textContent.trim(), exLabel: env.querySelector('.env-ex-label').textContent.trim(), txt: env.textContent.replace(/\\s+/g, ' ').trim(), scroll: [document.querySelector('.page-overlay').scrollHeight, document.querySelector('.page-overlay').clientHeight], sw: document.documentElement.scrollWidth }; }""")
            check("B8 3/3 세팅 예시 3개 — '11시 50분 전에 자기'·'주말에도 비슷하게 일어나기'·'핸드폰 멀리 두기'", s3["ex"] == ENV_EX_DEFAULT and len(s3["ex"]) == 3, s3["ex"])
            check("B9 '11시 전에 잠들기' 제거 · 7시간 수면 문구 없음", "11시 전에 잠들기" not in s3["txt"] and "7시간 수면" not in s3["txt"] and "눕기" not in s3["txt"], s3["txt"][:120])
            check("B10 3/3 세팅 예시 3개 기본 체크 · '+ 추가' 유지 · 한 화면", s3["exOn"] == [True, True, True] and s3["add"] == "+ 추가" and s3["scroll"][0] <= s3["scroll"][1] and s3["sw"] <= 360, [s3["exOn"], s3["add"], s3["scroll"]])
            shot(page, "02c-onboarding-3.png")
            page.fill("#fWakePurpose", "조용히 커피 한 잔")
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(600)

            t = page.evaluate(TODAY_JS)
            check("B11 오늘 상단 · '1단계' + 큰 '6:50' + 작은 '기상' (baseline 스타일 유지)", t["level"] == "1단계" and t["hero"] == "6:50기상" and t["unit"] == "기상" and t["unitFont"] == "15.5px" and t["unitWeight"] == "500" and t["unitColor"] == UNIT_COLOR, [t["hero"], t["unitFont"], t["unitWeight"], t["unitColor"]])
            check("B12 '오늘 밤 취침 23:50' 줄 복원 — 12px 은은한 회색 + 숫자 진한 그린", t["sub"] == "오늘 밤 취침 23:50" and t["subB"] == "23:50" and t["subFont"] == "12px" and t["subColor"] == "rgb(111, 122, 112)" and t["subBColor"] == "rgb(31, 74, 45)", [t["sub"], t["subFont"], t["subColor"], t["subBColor"]])
            check("B13 나무 위 '환경 체크' 알약 제거 · 아코디언/시트 요소 없음", t["pills"] == 0 and t["envCards"] == 0 and t["envDirect"] == 1, [t["pills"], t["envCards"], t["envDirect"]])
            check("B14 '환경 체크' 바로 펼침 — 0/3 · 항목 3개('11시 50분 전에 자기' 등) · 안내+수정", t["envCount"] == "0/3" and [r["t"] for r in t["envRows"]] == ENV_EX_DEFAULT and t["envNote"] == "의지보다 환경이 좋은 습관을 만들어요." and t["envEdit"] == "수정" and all(r["on"] is False and r["pressed"] == "false" for r in t["envRows"]), [t["envHead"], t["envRows"]])
            check("B15 순서 · 나무 → 6일/30일/30일 막대 → 환경 체크 펼침 → 버튼", t["rects"]["course"]["bottom"] <= t["rects"]["env"]["top"] and t["rects"]["env"]["bottom"] <= t["rects"]["actions"]["top"] and t["rects"]["tree"]["bottom"] <= t["rects"]["course"]["top"], t["rects"])
            check("B16 오늘 막대 '6일/30일/30일' (6:30:30) · '0 / 66일'", t["bars"] == ["6일", "30일", "30일"] and t["barFlex"] == ["6", "30", "30"] and t["count"] == "0 / 66일", [t["bars"], t["count"]])
            check("B17 오늘 메인 버튼 = '기상 인증하기' · 아래 '최소만 했어요 · 아쉽게 못 했어요'", t["mainBtn"] == "기상 인증하기" and t["mainAction"] == "openWakeMission" and t["link"] == "최소만 했어요 · 아쉽게 못 했어요", [t["mainBtn"], t["mainAction"], t["link"]])
            check("B18 360×780 한 화면 · 카드가 탭바 위에 여유롭게 · 가로 넘침 없음", t["docH"] <= 780 and t["cardBottom"] <= t["tabsTop"] and t["sw"] <= 360, [t["docH"], t["cardBottom"], t["tabsTop"], t["sw"], t["rects"]])
            shot(page, "04-today.png")

            # 환경 체크 토글 1 → 1/3, 다시 → 0/3
            page.locator(".env-direct .env-row").nth(0).click()
            page.wait_for_timeout(300)
            t1 = page.evaluate(TODAY_JS)
            check("B19 환경 항목 탭 → 1/3 체크(그 자리에서 바로 반영)", t1["envCount"] == "1/3" and t1["envIco"] == "🌿" and t1["envRows"][0]["on"] is True and t1["envRows"][0]["pressed"] == "true" and t1["envRows"][1]["on"] is False and t1["docH"] <= 780, [t1["envCount"], t1["envIco"], [r["on"] for r in t1["envRows"]]])
            page.locator(".env-direct .env-row").nth(0).click()
            page.wait_for_timeout(250)
            t0 = page.evaluate(TODAY_JS)
            check("B20 다시 탭 → 0/3 해제 (그 자리에서 토글)", t0["envCount"] == "0/3" and t0["envRows"][0]["on"] is False, [t0["envCount"], [r["on"] for r in t0["envRows"]]])
            page.locator(".env-direct .env-row").nth(1).click()
            page.wait_for_timeout(250)
            t1b = page.evaluate(TODAY_JS)
            check("B21 두 번째 항목만 체크 → 1/3 (항목별 상태 유지)", t1b["envCount"] == "1/3" and [r["on"] for r in t1b["envRows"]] == [False, True, False], [t1b["envCount"], [r["on"] for r in t1b["envRows"]]])
            page.locator(".env-direct .env-row").nth(1).click()
            page.wait_for_timeout(200)

            # ================= C. 기상 인증하기 → 오늘 완료 + 모임 기상 인증 자동 =================
            page.get_by_role("button", name="기상 인증하기").click()
            hold_wake(page)
            gf = page.evaluate("""() => { const k = document.querySelector('.gift-k'), r = document.querySelector('.gift-reward'), s = document.querySelector('.gift-sub'); const loc = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); const ck = Array.isArray(loc.checkins) ? loc.checkins : []; return { k: k && k.textContent.trim(), r: r && r.textContent.trim(), s: s && s.textContent.trim(), checkins: ck.map(c => c.group_key + '|' + c.date + '|' + (c.mine ? 'mine' : '')) }; }""")
            check("C1 완료 축하 상자 '오늘의 기상, 해냈어요!'", gf["k"] == "오늘의 작은 성공" and gf["r"] == "오늘의 기상, 해냈어요!" and gf["s"] == "🌅 조용히 커피 한 잔", gf)
            check("C2 '기상 인증하기' 한 번 → 모임 기상 인증(6:50) 자동 기록 1건", len(gf["checkins"]) == 1 and gf["checkins"][0].startswith("wake-650|") and gf["checkins"][0].endswith("mine"), gf["checkins"])
            shot(page, "05-gift.png")
            page.locator(".gift-ok").click()
            page.wait_for_timeout(500)
            td = page.evaluate(TODAY_JS)
            check("C3 오늘 카드 완료 상태 — '✓ 오늘도 해냈어요!' + '오늘 기록 보기 ›' · 1 / 66일", td["rpLine"] == "오늘도 해냈어요!" and td["rp"] == "✓오늘도 해냈어요!오늘 기록 보기 ›" and td["count"] == "1 / 66일" and td["envDirect"] == 1, [td["rp"], td["count"]])
            check("C4 완료 상태도 360×780 한 화면 (카드 아래 여유) · 환경 체크 그대로 보임", td["docH"] <= 780 and td["cardBottom"] <= td["tabsTop"] and len(td["envRows"]) == 3, [td["docH"], td["cardBottom"], td["tabsTop"]])
            shot(page, "06-today-done.png")

            # 완료 후 모임 탭 → 기상 인증 탭: '오늘 인증 ✓' · 중복 없음
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(700)
            tm = page.evaluate("""() => { const g = document.getElementById('view-group'); const loc = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); return { h1: g.querySelector('.page-head h1') && g.querySelector('.page-head h1').textContent.trim(), desc: g.querySelectorAll('.page-head p').length, chips: Array.from(g.querySelectorAll('.team-chips .group-chip')).map(c => c.textContent.trim()), chipOn: (g.querySelector('.team-chips .group-chip.is-on') || {}).textContent, cardTitle: g.querySelector('.team-card .card-head h2') && g.querySelector('.team-card .card-head h2').textContent.trim(), me: g.querySelector('.team-me span') && g.querySelector('.team-me span').textContent.replace(/\\s+/g, ' ').trim(), ok: g.querySelector('.team-ok') && g.querySelector('.team-ok').textContent.trim(), cta: g.querySelectorAll('.wake-cta').length, checkins: (loc.checkins || []).length, minCount: (loc.checkins || []).filter(c => c.mine).length, hasTeamWord: g.textContent.includes('팀'), sw: document.documentElement.scrollWidth }; }""")
            check("C5 모임 탭 = '기상 인증' · 칩 6:50~6:00 시간만 ('팀' 없음)", tm["h1"] == "기상 인증" and tm["desc"] == 0 and tm["chips"] == ["6:50", "6:40", "6:30", "6:20", "6:10", "6:00"] and tm["chipOn"] == "6:50" and not tm["hasTeamWord"], [tm["h1"], tm["chips"], tm["hasTeamWord"]])
            check("C6 기상 인증 자동 반영 — '6:50 · 나의 기상 · 연속 1일째 · 오늘 인증 ✓' · 인증 버튼 사라짐", tm["cardTitle"] == "6:50" and tm["me"] == "나의 기상 · 6:50 · 연속 1일째" and tm["ok"] == "오늘 인증 ✓" and tm["cta"] == 0, [tm["cardTitle"], tm["me"], tm["ok"], tm["cta"]])
            check("C7 모임 인증 1건만 (중복 없음)", tm["checkins"] == 1 and tm["minCount"] == 1, [tm["checkins"], tm["minCount"]])
            shot(page, "07-team-authed.png")

            # ================= D. 설정 화면: '습관'·'전날 밤 준비' 제거 =================
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(400)
            page.locator("[data-action='openSettings']").first.click()
            page.wait_for_timeout(450)
            st = page.evaluate("""() => { const ov = document.querySelector('.page-overlay'); const txt = ov.textContent.replace(/\\s+/g, ' ').trim(); return { titles: Array.from(ov.querySelectorAll('.set-title')).map(e => e.textContent.trim()), txt, pick: ov.querySelectorAll('#setWakeBed, #setWakeWeekend, #evEnabled, #evTime, #evTime + *, .habit-row').length, btns: Array.from(ov.querySelectorAll('.set-btn')).map(b => b.textContent.replace(/\\s+/g, ' ').trim()), sw: document.documentElement.scrollWidth }; }""")
            check("D1 설정 섹션 = 데이터 · 지원 현황 · 정보만", st["titles"] == ["데이터", "지원 현황", "정보"], st["titles"])
            check("D2 '습관' 섹션 삭제 (목표 취침·주말 토글·기상 미션 미리보기·이 습관 초기화 없음)", all(x not in st["txt"] for x in ["목표 취침", "주말에도 비슷하게 일어나기", "기상 미션 미리보기", "이 습관 초기화하고"]) and st["pick"] == 0, st["txt"][:160])
            check("D3 '전날 밤 준비' 섹션 삭제 (준비 체크리스트·알림 시간·알림 권한·지금 체크리스트 열기 없음)", all(x not in st["txt"] for x in ["전날 밤 준비", "준비 체크리스트", "알림 시간", "알림 권한", "지금 체크리스트", "기상 인증하기 "]) and st["sw"] <= 360, st["txt"][:200])
            check("D4 데이터 버튼 유지 — JSON 백업·복원·모든 기록 지우기", st["btns"][:3] == ["JSON으로 백업하기 ↓", "JSON 백업 복원하기 ↑", "모든 기록 지우기 ›"], st["btns"])
            shot(page, "08-settings.png")
            page.locator("[data-action='closeSettings']").click()
            page.wait_for_timeout(300)

            # ================= E. 실패를 기록해도 나무·N/66일 그대로 =================
            page.locator("#questCard .rp-link").click()
            page.wait_for_timeout(350)
            page.locator(".sheet [data-action='openRecord']").click()
            page.wait_for_timeout(350)
            page.locator(".sheet .choice[data-action='pickMissed']").click()
            page.wait_for_timeout(350)
            ms = page.evaluate("() => ({ reasons: Array.from(document.querySelectorAll('.sheet .reason')).map(b => b.textContent.trim()), h3: document.querySelector('.sheet h3').textContent.trim() })")
            check("E1 실패 이유 시트 · 기상 특화 6개 + 기타 유지", ms["reasons"] == NEW_REASONS and ms["h3"] == "오늘은 왜 못 했을까요?", ms["reasons"])
            page.locator(".sheet [data-action='closeSheet']").first.click()
            page.wait_for_timeout(300)
            ctx.close()
            # 앞선 두 날 성공 + 오늘 실패 → 나무·성공일수·N/66일 그대로인지 (별도 컨텍스트)
            ctx, page = new_page(browser, 360, 780, errors, "E:")
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(500)
            page.evaluate("""() => {
              const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0];
              const d = new Date(); const k = (n) => { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate() - n); return x.getFullYear() + '-' + String(x.getMonth()+1).padStart(2,'0') + '-' + String(x.getDate()).padStart(2,'0'); };
              h.logs = {}; h.logs[k(2)] = { status: 'done', met: true, minutes: 2, level: 1 }; h.logs[k(1)] = { status: 'done', met: true, minutes: 2, level: 1 };
              localStorage.setItem('tinyme.v1', JSON.stringify(st));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(500)
            before_fail = page.evaluate("() => { const h = TM.active(); return { days: TM.metrics(h).successDays, stage: TM.stage(h).index, count: document.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(), treeStage: document.querySelector('.quest-tree').dataset.stage, treeDay: document.querySelector('.quest-tree').dataset.day }; }")
            check("E2 앞선 두 날 성공 + 오늘은 아직 → '2 / 66일' · 어린나무 단계", before_fail["count"] == "2 / 66일" and before_fail["days"] == 2 and before_fail["stage"] == 2, before_fail)
            page.locator("#questCard .quest-link").click()
            page.wait_for_timeout(350)
            page.locator(".sheet .choice[data-action='pickMissed']").click()
            page.wait_for_timeout(350)
            page.locator(".sheet .reason", has_text="너무 늦게 잤어요.").click()
            page.wait_for_timeout(350)
            page.locator(".sheet [data-action='closeSheet']").first.click()
            page.wait_for_timeout(500)
            tf = page.evaluate(TODAY_JS)
            fail_state = page.evaluate("() => { const h = TM.active(); const ks = Object.keys(h.logs).sort(); return { days: TM.metrics(h).successDays, stage: TM.stage(h).index, count: document.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(), treeStage: document.querySelector('.quest-tree').dataset.stage, treeDay: document.querySelector('.quest-tree').dataset.day, status: h.logs[ks[ks.length - 1]].status, rp: document.querySelector('.record-sub') && document.querySelector('.record-sub').textContent.trim() }; }")
            check("E3 오늘 실패 기록 — 카드 '오늘은 못 했어요' · 이유 표시", tf["rpLine"] == "오늘은 못 했어요" and fail_state["status"] == "missed" and fail_state["rp"] == "이유 · 너무 늦게 잤어요.", [tf["rp"], fail_state["rp"]])
            check("E4 실패해도 나무·성공일수·N/66일 그대로 (까이거나 시들지 않음)", fail_state["days"] == before_fail["days"] == 2 and fail_state["stage"] == before_fail["stage"] and fail_state["count"] == before_fail["count"] == "2 / 66일" and fail_state["treeStage"] == before_fail["treeStage"] and fail_state["treeDay"] == before_fail["treeDay"], [before_fail, fail_state])
            shot(page, "09-today-missed.png")
            ctx.close()

            # ================= F. 모임에서 먼저 인증 → 오늘 화면 자동 완료 =================
            ctx, page = new_page(browser, 360, 780, errors, "F:")
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(500)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(700)
            cta = page.evaluate("() => ({ n: document.querySelectorAll('.wake-cta').length, txt: document.querySelector('.wake-cta') && document.querySelector('.wake-cta').textContent.trim(), ok: document.querySelector('.team-ok') && document.querySelector('.team-ok').textContent.trim() })")
            check("F1 모임 → 기상 인증 탭 · '기상 인증하기' 버튼 · 인증 전 표시", cta["n"] == 1 and cta["txt"] == "기상 인증하기" and cta["ok"] == "오늘 인증 전", cta)
            page.locator(".wake-cta").click()
            hold_wake(page)
            page.locator(".gift-ok").click()
            page.wait_for_timeout(600)
            tafter = page.evaluate("""() => { const g = document.getElementById('view-group'); const h = TM.active(); const loc = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); return { ok: g.querySelector('.team-ok') && g.querySelector('.team-ok').textContent.trim(), cta: g.querySelectorAll('.wake-cta').length, checkins: (loc.checkins || []).length, days: TM.metrics(h).successDays }; }""")
            check("F2 모임에서 먼저 인증 → '오늘 인증 ✓' · 인증 1건 · 성공 1일", tafter["ok"] == "오늘 인증 ✓" and tafter["cta"] == 0 and tafter["checkins"] == 1 and tafter["days"] == 1, tafter)
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(500)
            tt = page.evaluate(TODAY_JS)
            check("F3 모임 인증이 오늘 화면에도 자동 완료로 표시 ('오늘도 해냈어요!' · 1 / 66일 · 버튼 없음)", tt["rpLine"] == "오늘도 해냈어요!" and tt["count"] == "1 / 66일" and tt["mainBtn"] is None, [tt["rp"], tt["count"], tt["mainBtn"]])
            shot(page, "10-today-from-team.png")
            ctx.close()

            # ================= G. 동적 단계: 지금 6:30 → 목표 6:00 (4단계 · 6+20+40) =================
            ctx, page = new_page(browser, 360, 780, errors, "G:")
            page.locator(".clock-pick[data-field='start']").click()
            page.locator(".clock-step", has_text="-10분").click()
            page.locator(".clock-step", has_text="-10분").click()
            page.wait_for_timeout(150)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            page.wait_for_timeout(250)
            r4 = page.evaluate(ROAD_JS)
            check("G1 6:30→6:00 → 2/3 사다리 4단계 ('6시 30분 기상' ~ '6시 기상')", r4["steps"] == ["1단계6시 30분 기상", "2단계6시 20분 기상", "3단계6시 10분 기상", "4단계6시 기상"], r4["steps"])
            check("G2 66일 자동 배분 '6 + 20 + 40 = 66일' · 막대 '6일/20일/40일' (6:20:40)", r4["sum"] == "6 + 20 + 40 = 66일" and [s["t"] for s in r4["segs"]] == ["6일", "20일", "40일"] and [s["flex"] for s in r4["segs"]] == ["6", "20", "40"], [r4["sum"], [s["t"] for s in r4["segs"]]])
            check("G3 4단계 설명 3칸 — 당기기(6:30 → 6:00)가 초록 20일 정중앙 · 정착기(6:00)가 골드 40일 정중앙", [c["tm"] for c in r4["cols"]] == ["6:30", "6:30 → 6:00", "6:00"] and abs(r4["cols"][1]["textC"] - r4["segs"][1]["c"]) <= 1 and abs(r4["cols"][2]["textC"] - r4["segs"][2]["c"]) <= 1, [{"textC": c["textC"], "segC": s["c"]} for c, s in zip(r4["cols"], r4["segs"])])
            shot(page, "11-onboarding-2-4step.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.wait_for_timeout(250)
            e4 = page.evaluate("() => Array.from(document.querySelectorAll('.env-ex-item .env-ex-txt')).map(x => x.textContent.trim())")
            check("G4 1단계 6:30 기준 세팅 예시 첫 줄 '11시 30분 전에 자기' (6:30 − 7시간)", e4 == ["11시 30분 전에 자기", "주말에도 비슷하게 일어나기", "핸드폰 멀리 두기"], e4)
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(500)
            t4 = page.evaluate(TODAY_JS)
            h4 = page.evaluate("() => ({ n: TM.active().levels.length, lvls: TM.active().levels.map(l => l.action), start: TM.active().wakeStart, plan: TM.wakePlanOf(TM.active()) })")
            check("G5 4단계 오늘 화면 — '6:30 기상' · '오늘 밤 취침 23:30' · 막대 '6일/20일/40일'", t4["hero"] == "6:30기상" and t4["sub"] == "오늘 밤 취침 23:30" and t4["bars"] == ["6일", "20일", "40일"] and h4["n"] == 4, [t4["hero"], t4["sub"], t4["bars"], h4["n"]])
            check("G6 저장된 단계 4개(6시 30분 ~ 6시) · wakeStart '아침 6시 30분' · 66일 6/20/40", h4["lvls"] == ["6시 30분 기상", "6시 20분 기상", "6시 10분 기상", "6시 기상"] and h4["start"] == "아침 6시 30분" and h4["plan"]["climb"] == 20 and h4["plan"]["settle"] == 40, h4)
            check("G7 4단계(항목 3개) 360×780 한 화면", t4["docH"] <= 780 and t4["cardBottom"] <= t4["tabsTop"] and t4["sw"] <= 360, [t4["docH"], t4["cardBottom"], t4["tabsTop"]])
            shot(page, "12-today-4step.png")
            ctx.close()

            # ================= H. 8단계(7:10→6:00 · 6+40+20) + 390×844 =================
            ctx, page = new_page(browser, 390, 844, errors, "H:")
            page.locator(".clock-pick[data-field='start']").click()
            page.locator(".clock-step", has_text="+10분").click()
            page.locator(".clock-step", has_text="+10분").click()
            page.wait_for_timeout(150)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            page.wait_for_timeout(250)
            r8 = page.evaluate(ROAD_JS)
            check("H1 7:10→6:00 → 8단계 사다리 · '6 + 40 + 20 = 66일' · 막대 '6일/40일/20일'", len(r8["steps"]) == 8 and r8["steps"][0] == "1단계7시 10분 기상" and r8["steps"][-1] == "8단계6시 기상" and r8["sum"] == "6 + 40 + 20 = 66일" and [s["t"] for s in r8["segs"]] == ["6일", "40일", "20일"], [r8["steps"], r8["sum"]])
            check("H2 390×844 2/3 한 화면 · 설명 3칸 막대 정중앙", r8["scroll"][0] <= r8["scroll"][1] and r8["sw"] <= 390 and abs(r8["cols"][1]["textC"] - r8["segs"][1]["c"]) <= 1 and abs(r8["cols"][2]["textC"] - r8["segs"][2]["c"]) <= 1, [r8["scroll"], r8["cols"]])
            shot(page, "13-onboarding-2-8step-390.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(500)
            t8 = page.evaluate(TODAY_JS)
            check("H3 390×844 8단계 오늘 화면 — '7:10 기상' · 막대 6/40/20 · 한 화면", t8["hero"] == "7:10기상" and t8["bars"] == ["6일", "40일", "20일"] and t8["docH"] <= 844 and t8["cardBottom"] <= t8["tabsTop"], [t8["hero"], t8["bars"], t8["docH"], t8["cardBottom"]])
            shot(page, "14-today-8step-390.png")
            ctx.close()

            # ================= I. 수정 1/3 → 동적 변경(6:50→6:00 에서 지금 6:30) → 저장 =================
            ctx, page = new_page(browser, 360, 780, errors, "I:")
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.fill("#fWakePurpose", "커피")
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(500)
            page.locator("#questCard .quest-edit").click()
            page.wait_for_selector(".ob .clock-pick", timeout=3000)
            page.wait_for_timeout(300)
            e1 = page.evaluate(CLOCK_JS)
            check("I1 수정 1/3 — 저장된 '지금 6:50 / 목표 6:00' 두 칸 불러옴 · '6:50 → 6:00 · 6단계'", e1["picks"] == ["지금오전6:50", "목표오전6:00"] and e1["flow"] == "6:50→6:00·6단계", [e1["picks"], e1["flow"]])
            page.locator(".clock-pick[data-field='start']").click()
            page.locator(".clock-step", has_text="-10분").click()
            page.locator(".clock-step", has_text="-10분").click()
            page.wait_for_timeout(150)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            page.wait_for_timeout(250)
            er4 = page.evaluate(ROAD_JS)
            check("I2 수정 2/3 — 4단계 사다리 · '6 + 20 + 40 = 66일' · 막대 6/20/40", len(er4["steps"]) == 4 and er4["sum"] == "6 + 20 + 40 = 66일" and [s["t"] for s in er4["segs"]] == ["6일", "20일", "40일"], [er4["steps"], er4["sum"]])
            shot(page, "15-edit-step2-4step.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.wait_for_timeout(250)
            e3 = page.evaluate("() => ({ ex: Array.from(document.querySelectorAll('.env-ex-item .env-ex-txt')).map(e => e.textContent.trim()), exOn: Array.from(document.querySelectorAll('.env-ex-item .env-cb')).map(c => c.checked), custom: Array.from(document.querySelectorAll('.env-custom-list .env-item')).map(e => e.querySelector('.env-input').value), purpose: document.getElementById('fWakePurpose').value })")
            check("I3 수정 3/3 — 세팅 예시 '11시 30분 전에 자기' 3개 · 기존 선택 유지 · 커피 유지", e3["ex"] == ["11시 30분 전에 자기", "주말에도 비슷하게 일어나기", "핸드폰 멀리 두기"] and e3["exOn"] == [True, True, True] and e3["custom"] == [] and e3["purpose"] == "커피", e3)
            page.get_by_role("button", name="저장하기").click()
            page.wait_for_selector("#questCard", timeout=4000)
            page.wait_for_timeout(600)
            ta = page.evaluate(TODAY_JS)
            ha = page.evaluate("() => ({ n: TM.active().levels.length, lvls: TM.active().levels.map(l => l.action), start: TM.active().wakeStart, envs: TM.active().envs, plan: TM.wakePlanOf(TM.active()) })")
            check("I4 저장 후 오늘 — '6:30 기상' '오늘 밤 취침 23:30' 막대 6/20/40 · 환경 체크 3개 유지", ta["hero"] == "6:30기상" and ta["sub"] == "오늘 밤 취침 23:30" and ta["bars"] == ["6일", "20일", "40일"] and len(ta["envRows"]) == 3 and ha["n"] == 4, [ta["hero"], ta["sub"], ta["bars"], ha["envs"]])
            check("I5 저장된 단계 4개 · wakeStart '아침 6시 30분' · 오늘 360×780 한 화면", ha["lvls"] == ["6시 30분 기상", "6시 20분 기상", "6시 10분 기상", "6시 기상"] and ha["start"] == "아침 6시 30분" and ta["docH"] <= 780 and ta["cardBottom"] <= ta["tabsTop"], [ha, ta["docH"], ta["cardBottom"]])
            shot(page, "16-today-after-edit.png")
            ctx.close()

            check("pageerror 0", len(errors) == 0, errors[:3])
        except Exception as e:  # noqa: BLE001
            print("EXCEPTION", e, "PAGEERRORS", errors[:5])
            results.append({"name": "exception", "ok": False, "detail": str(e)[:300]})
        finally:
            try:
                browser.close()
            except Exception:
                pass

    ok_n = sum(1 for r in results if r["ok"])
    total = len(results)
    OUT.write_text(json.dumps({"version": VERSION, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "base": base,
                               "passed": ok_n, "total": total, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{ok_n}/{total} 통과 · 결과 {OUT.relative_to(ROOT)}")
    return 0 if ok_n == total else 1


if __name__ == "__main__":
    sys.exit(main())
