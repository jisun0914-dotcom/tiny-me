"""아침나무 v20261227-55 로컬/라이브 QA —
① 오늘 상단 큰 '6:50' 오른쪽에 작은 '기상'(baseline·15.5px·500·#4E6B55)
② '조금 했어요' 시트: 체크 카드 문구 '6:50 기상'(현재 단계 시각 기준) · '실제 실행 시간' 줄 완전 삭제 · 기록 저장/오늘 기록 시트 정상
③ 실패 원인 6개(기상 특화) + 기타 교체 · '목표 시간이 너무 빨랐어요.' 해결책의 '10분 늦추기' 버튼(이전 단계 연결)
④ 온보딩 1/3 초미니멀: '시작 → 목표' 줄 · 3×2 시간 그리드 삭제, -10분 / 오전 6:00 / +10분 시계 카드와 '다음' 버튼만

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v55.py [--base URL]
"""
import argparse
import json
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261227-55"
SHOTS = ROOT / "qa" / "shots" / "wake55"
OUT = ROOT / "qa" / "wake_v55.json"

NEW_REASONS = [
    "너무 늦게 잤어요.",
    "알람을 끄고 다시 잤어요.",
    "알람을 못 들었어요.",
    "자기 전 폰을 오래 봤어요.",
    "목표 시간이 너무 빨랐어요.",
    "몸이 좋지 않았어요.",
    "기타 (직접 입력)",
]
SOLUTION_KEYS = {
    "너무 늦게 잤어요.": ["목표 취침 시간을 30분 앞당겨", "취침 1시간 전"],
    "알람을 끄고 다시 잤어요.": ["핸드폰을 침대 밖·거실에 두고"],
    "알람을 못 들었어요.": ["알람 볼륨·진동", "5분 간격 예비 알람"],
    "자기 전 폰을 오래 봤어요.": ["잠들기 30분 전", "폰을 방 밖에 올려"],
    "목표 시간이 너무 빨랐어요.": ["10분 늦추고", "5일 연속"],
    "몸이 좋지 않았어요.": ["무리하지 않고", "회복 먼저"],
}
OLD_REASONS = ["늦잠을 잤어요.", "시간이 부족했어요.", "깜빡했어요.", "너무 어려웠어요.", "의욕이 없었어요."]
UNIT_COLOR = "rgb(78, 107, 85)"  # #4E6B55


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://jisun0914-dotcom.github.io/tiny-me/")
    args = ap.parse_args()
    base = args.base.rstrip("/") + f"/?v={VERSION}"
    SHOTS.mkdir(parents=True, exist_ok=True)

    results = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:160]) if detail else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(420)
        page.screenshot(path=str(SHOTS / name))

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=1,
                                  has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", lambda r: r.continue_() if r.request.method in ("GET", "OPTIONS") else r.abort())

        def clock_state():
            return page.evaluate("""() => ({
              ampm: document.querySelector('.clock-ampm').textContent.trim(),
              time: document.getElementById('obClockTime').textContent.trim(),
              sub: document.querySelectorAll('.clock-sub, #obClockSub').length,
              grid: document.querySelectorAll('.time-grid').length,
              cells: document.querySelectorAll('.time-cell').length,
              steps: Array.from(document.querySelectorAll('.clock-step')).map(b => b.textContent.trim()),
              dis: Array.from(document.querySelectorAll('.clock-step')).map(b => b.disabled),
              btns: Array.from(document.querySelectorAll('.ob .btn')).map(b => b.textContent.trim()),
              sw: document.documentElement.scrollWidth,
              txt: document.querySelector('.ob').textContent.replace(/\\s+/g, ' ').trim()
            })""")

        try:
            page.goto(base, wait_until="networkidle")
            page.evaluate("() => { localStorage.clear(); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob")

            # ---------- 1. 온보딩 1/3 초미니멀 ----------
            s1 = page.evaluate("""() => {
              const ob = document.querySelector('.ob');
              const ov = document.querySelector('.page-overlay');
              const rect = e => { if (!e) return null; const r = e.getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right), h: Math.round(r.height)}; };
              return {
                h1: ob.querySelector('h1') && ob.querySelector('h1').textContent.trim(),
                lead: ob.querySelector('.lead') && ob.querySelector('.lead').textContent.trim(),
                card: rect(ob.querySelector('.clock-card')),
                cardPad: getComputedStyle(ob.querySelector('.clock-card')).padding,
                btn: rect(ob.querySelector('.ob .btn-game')),
                btnText: ob.querySelector('.ob .btn-game').textContent.trim(),
                cardToBtn: (() => { const c = ob.querySelector('.clock-card').getBoundingClientRect(); const b = ob.querySelector('.ob .btn-game').getBoundingClientRect(); return Math.round(b.top - c.bottom); })(),
                sub: ob.querySelectorAll('.clock-sub, #obClockSub').length,
                grid: ob.querySelectorAll('.time-grid, .time-cell').length,
                hasStartGoal: ob.textContent.includes('시작 ') || ob.textContent.includes('→ 목표'),
                hasGridText: ['5:30', '6:30', '7:00', '7:30', '8:00'].some(t => ob.textContent.includes(t)),
                scroll: [ov.scrollHeight, ov.clientHeight],
                sw: document.documentElement.scrollWidth,
                txt: ob.textContent.replace(/\\s+/g, ' ').trim()
              };
            }""")
            check("1/3 제목/부제 유지", s1["h1"] == "몇 시에 일어나고 싶나요?" and s1["lead"] == "목표 시각 50분 전부터 10분씩 당겨 드려요.", [s1["h1"], s1["lead"]])
            check("1/3 '시작 → 목표' 줄 삭제", s1["sub"] == 0 and not s1["hasStartGoal"], [s1["sub"], s1["hasStartGoal"]])
            check("1/3 3×2 시간 그리드 전체 삭제 (그리드·칸 0 · 5:30~8:00 텍스트 없음)", s1["grid"] == 0 and not s1["hasGridText"], [s1["grid"], s1["hasGridText"]])
            c0 = clock_state()
            check("1/3 큰 시계 카드 = -10분 / 오전 6:00 / +10분 · '다음' 버튼만", c0["steps"] == ["-10분", "+10분"] and c0["ampm"] == "오전" and c0["time"] == "6:00" and c0["btns"] == ["다음"] and s1["btnText"] == "다음", [c0["steps"], c0["ampm"], c0["time"], c0["btns"]])
            check("1/3 시계 카드 · 다음 버튼 여유 있는 여백 (카드-버튼 간격 24~32px)", 24 <= s1["cardToBtn"] <= 32, [s1["cardToBtn"], s1["cardPad"]])
            check("1/3 360×780 한 화면 · 가로 넘침 없음", s1["scroll"][0] <= s1["scroll"][1] and s1["sw"] <= 360, [s1["scroll"], s1["sw"]])
            shot(page, "01-onboarding-1.png")
            page.locator(".clock-step", has_text="+10분").click()
            page.wait_for_timeout(120)
            c1 = clock_state()
            check("1/3 '+10분' → 6:10", c1["time"] == "6:10" and c1["ampm"] == "오전", c1["time"])
            page.locator(".clock-step", has_text="-10분").click()
            page.locator(".clock-step", has_text="-10분").click()
            page.wait_for_timeout(120)
            c2 = clock_state()
            check("1/3 '-10분' 두 번 → 5:50", c2["time"] == "5:50", c2["time"])
            page.locator(".clock-step", has_text="+10분").click()
            page.wait_for_timeout(120)
            c3 = clock_state()
            check("1/3 '+10분' → 6:00 복귀", c3["time"] == "6:00", c3["time"])
            for _ in range(12):
                page.locator(".clock-step", has_text="-10분").click()
                page.wait_for_timeout(45)
            c4 = clock_state()
            check("1/3 그리드 없이도 -10분 미세 조정 · 하한 4:00 잠김", c4["time"] == "4:00" and c4["dis"] == [True, False], c4)
            for _ in range(42):
                page.locator(".clock-step", has_text="+10분").click()
                page.wait_for_timeout(35)
            c5 = clock_state()
            check("1/3 +10분 상한 11:00 잠김", c5["time"] == "11:00" and c5["dis"] == [False, True], c5)
            for _ in range(30):
                page.locator(".clock-step", has_text="-10분").click()
                page.wait_for_timeout(35)
            c6 = clock_state()
            check("1/3 다시 6:00으로 복귀", c6["time"] == "6:00" and c6["dis"] == [False, False], c6)

            # ---------- 2. 온보딩 2/3 (66일 완성 흐름 = 가로 3구간 알약 막대) → 3/3 → 오늘 ----------
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            r66 = page.evaluate("""() => {
              const r = document.querySelector('.road66');
              const ov = document.querySelector('.page-overlay');
              const rect = e => { const b = e.getBoundingClientRect(); return {left: Math.round(b.left), right: Math.round(b.right), top: Math.round(b.top), bottom: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
              const segs = Array.from(r.querySelectorAll('.road66-seg'));
              const cols = Array.from(r.querySelectorAll('.road66-col'));
              const txt = r.textContent.replace(/\\s+/g, ' ').trim();
              return {
                title: r.querySelector('.road66-title') && r.querySelector('.road66-title').textContent.trim(),
                sum: r.querySelector('.road66-sum') && r.querySelector('.road66-sum').textContent.trim(),
                bar: !!r.querySelector('.road66-bar'),
                barH: r.querySelector('.road66-bar') && Math.round(r.querySelector('.road66-bar').getBoundingClientRect().height),
                barRect: r.querySelector('.road66-bar') && rect(r.querySelector('.road66-bar')),
                segTexts: segs.map(s => s.textContent.trim()),
                segFlex: segs.map(s => getComputedStyle(s).flexGrow),
                segW: segs.map(s => Math.round(s.getBoundingClientRect().width)),
                segH: segs.map(s => Math.round(s.getBoundingClientRect().height)),
                segRadius: segs.map(s => getComputedStyle(s).borderRadius),
                segBg: segs.map(s => getComputedStyle(s).backgroundColor),
                segColor: segs.map(s => getComputedStyle(s).color),
                segGap: segs.length > 1 ? Math.round(segs[1].getBoundingClientRect().left - segs[0].getBoundingClientRect().right) : null,
                segCenter: segs.map(s => { const b = s.getBoundingClientRect(); return Math.round(b.left + b.width / 2); }),
                legend: cols.map(c => ({ cls: c.className, phase: c.querySelector('.road66-phase').textContent.trim(), tm: c.querySelector('.road66-tm').textContent.trim(), note: c.querySelector('.road66-note').textContent.trim(), left: Math.round(c.getBoundingClientRect().left), top: Math.round(c.getBoundingClientRect().top) })),
                oldTimeline: r.querySelectorAll('.road66-list, .road66-step, .road66-mark, .road66-grid, .road66-cell').length,
                oldTexts: ['7~11일차', '12~16일차', '도착', '앞 6일', '가운데 30일', '마지막 30일', '1단계', '6단계'].filter(t => txt.includes(t)),
                scroll: [ov.scrollHeight, ov.clientHeight],
                sw: document.documentElement.scrollWidth,
                txt: txt
              };
            }""")
            check("2/3 66일 완성 흐름 카드 · 제목/합계 유지", r66["title"] == "66일 완성 흐름" and r66["sum"] == "6 + 30 + 30 = 66일", [r66["title"], r66["sum"]])
            check("2/3 세로 타임라인 삭제 (선·마커·6단계 나열 없음)", r66["oldTimeline"] == 0 and r66["oldTexts"] == [], [r66["oldTimeline"], r66["oldTexts"]])
            check("2/3 가로 3구간 알약 막대 · 높이 24px · 둥근 pill · 안에 '6일 | 30일 | 30일'", r66["bar"] and r66["barH"] == 24 and r66["segTexts"] == ["6일", "30일", "30일"] and r66["segH"] == [24, 24, 24] and r66["segRadius"] == ["999px"] * 3, [r66["barH"], r66["segTexts"], r66["segH"], r66["segRadius"]])
            check("2/3 마디 6:30:30 비율 (flex-grow 6·30·30 · 너비 비율 일치 · 간격 4px)", r66["segFlex"] == ["6", "30", "30"] and r66["segW"][1] == r66["segW"][2] and abs(r66["segW"][0] / r66["segW"][1] - 0.2) < 0.04 and r66["segGap"] == 4, [r66["segFlex"], r66["segW"], r66["segGap"]])
            check("2/3 3톤 컬러 (연세이지 · 진세이지 · 앰버골드)", r66["segBg"] == ["rgb(197, 216, 191)", "rgb(62, 107, 69)", "rgb(193, 154, 62)"] and r66["segColor"][1] == "rgb(248, 246, 239)", [r66["segBg"], r66["segColor"]])
            check("2/3 막대 아래 3칸 설명 · 적응기(6:50) / 당기기(6:50 → 6:00 · 5일마다 -10분) / 정착기(6:00)", [c["phase"] for c in r66["legend"]] == ["적응기", "당기기", "정착기"] and [c["tm"] for c in r66["legend"]] == ["6:50", "6:50 → 6:00", "6:00"] and [c["note"] for c in r66["legend"]] == ["동작 익히기", "5일마다 -10분", "습관 완성"], r66["legend"])
            check("2/3 설명 3칸 = 막대 바로 아래 같은 줄 정렬", r66["legend"][0]["top"] == r66["legend"][1]["top"] == r66["legend"][2]["top"] and r66["legend"][0]["top"] >= r66["barRect"]["bottom"] and r66["legend"][0]["left"] < r66["legend"][1]["left"] < r66["legend"][2]["left"], r66["legend"])
            check("2/3 360×780 한 화면 · 가로 넘침 없음", r66["scroll"][0] <= r66["scroll"][1] and r66["sw"] <= 360, [r66["scroll"], r66["sw"]])
            shot(page, "02b-onboarding-2.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            # ---------- 2c. 온보딩 3/3 환경 세팅 = '세팅 예시' 체크리스트 4개 + '+ 추가' ----------
            s3 = page.evaluate("""() => {
              const ob = document.querySelector('.ob');
              const env = ob.querySelector('.env-block');
              const ov = document.querySelector('.page-overlay');
              const items = Array.from(env.querySelectorAll('.env-ex-item'));
              const rect = e => { const r = e.getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right)}; };
              return {
                h1: ob.querySelector('h1').textContent.trim(),
                title: env.querySelector('.t3-title').textContent.trim(),
                guide: env.querySelector('.env-guide').textContent.trim(),
                exLabel: env.querySelector('.env-ex-label') && env.querySelector('.env-ex-label').textContent.trim(),
                exLabelTop: env.querySelector('.env-ex-label') && rect(env.querySelector('.env-ex-label')).top,
                listTop: env.querySelector('.env-ex-list') && rect(env.querySelector('.env-ex-list')).top,
                exTexts: items.map(i => i.querySelector('.env-ex-txt').textContent.trim()),
                exChecked: items.map(i => i.querySelector('.env-cb').checked),
                exInputs: env.querySelectorAll('.env-ex-list input[type=text]').length,
                envInputs: env.querySelectorAll('.env-input').length,
                wakeBed: env.querySelectorAll('#fWakeBed, .wake-sleep-rows, .wake-set-row').length,
                wakeWeekend: env.querySelectorAll('#fWakeWeekend').length,
                addBtn: env.querySelector('.env-add') && env.querySelector('.env-add').textContent.trim(),
                addRect: env.querySelector('.env-add') && rect(env.querySelector('.env-add')),
                envRect: rect(env),
                btn: ob.querySelector('.ob .btn-game') && ob.querySelector('.ob .btn-game').textContent.trim(),
                scroll: [ov.scrollHeight, ov.clientHeight],
                sw: document.documentElement.scrollWidth,
                txt: env.textContent.replace(/\\s+/g, ' ').trim()
              };
            }""")
            check("3/3 제목 '환경과 보상을 정해요' · 환경 세팅 카드 유지", s3["h1"] == "환경과 보상을 정해요" and s3["title"] == "환경 세팅" and s3["guide"] == "의지보다 환경! 전날 밤 신호를 미리 만들어 둬요.", [s3["h1"], s3["title"], s3["guide"]])
            check("3/3 작은 서브 라벨 '세팅 예시' → 그 아래 예시 리스트", s3["exLabel"] == "세팅 예시" and s3["listTop"] > s3["exLabelTop"], [s3["exLabel"], s3["exLabelTop"], s3["listTop"]])
            check("3/3 예시 4줄 · 23:50 전에 눕기 (7시간 수면) / 주말에도 비슷하게 일어나기 / 11시 전에 잠들기 / 핸드폰 멀리 두기", s3["exTexts"] == ["23:50 전에 눕기 (7시간 수면)", "주말에도 비슷하게 일어나기", "11시 전에 잠들기", "핸드폰 멀리 두기"], s3["exTexts"])
            check("3/3 예시 항목 · 체크박스 4개 기본 체크 · 텍스트 입력칸 아님", s3["exChecked"] == [True, True, True, True] and s3["exInputs"] == 0 and s3["envInputs"] == 0, [s3["exChecked"], s3["exInputs"], s3["envInputs"]])
            check("3/3 목표 취침 입력줄 · 주말 토글 · 옛 체크박스 1줄 삭제 (#fWakeBed·#fWakeWeekend 없음)", s3["wakeBed"] == 0 and s3["wakeWeekend"] == 0, [s3["wakeBed"], s3["wakeWeekend"]])
            check("3/3 '+ 추가' 버튼 유지 · 카드 안 버튼 하나 · 한 화면 · 가로 넘침 없음", s3["addBtn"] == "+ 추가" and s3["addRect"]["bottom"] <= s3["envRect"]["bottom"] and s3["btn"] == "🌱 습관 시작!" and s3["scroll"][0] <= s3["scroll"][1] and s3["sw"] <= 360, [s3["addBtn"], s3["btn"], s3["scroll"], s3["sw"]])
            shot(page, "02c-onboarding-3.png")
            page.fill("#fWakePurpose", "조용히 커피 한 잔")
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(450)

            # ---------- 3. 오늘 상단 '6:50 기상' ----------
            t = page.evaluate("""() => {
              const h = TM.active();
              const q = document.getElementById('questCard');
              const hero = q.querySelector('.today-hero');
              const unit = q.querySelector('.today-hero-unit');
              const range = document.createRange();
              const tn = Array.from(hero.childNodes).find(n => n.nodeType === 3 && n.textContent.trim());
              range.selectNodeContents(tn);
              const tr = range.getBoundingClientRect();
              const ur = unit.getBoundingClientRect();
              const cs = getComputedStyle(unit), hs = getComputedStyle(hero);
              const rect = e => { const r = e.getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right)}; };
              /* baseline 측정: 0-size inline-block(overflow hidden)의 bottom = 기준선 */
              const probe = () => { const s = document.createElement('span'); s.style.cssText = 'display:inline-block;width:0;height:0;overflow:hidden'; return s; };
              const p1 = probe(); hero.insertBefore(p1, unit); const p2 = probe(); unit.appendChild(p2);
              const base1 = p1.getBoundingClientRect().bottom, base2 = p2.getBoundingClientRect().bottom;
              p1.remove(); p2.remove();
              return {
                heroText: hero.textContent.trim(),
                timeText: tn.textContent.trim(),
                unitText: unit.textContent.trim(),
                heroFont: hs.fontSize, heroWeight: hs.fontWeight, heroColor: hs.color, heroLS: hs.letterSpacing,
                unitFont: cs.fontSize, unitWeight: cs.fontWeight, unitColor: cs.color, unitML: cs.marginLeft,
                unitVA: cs.verticalAlign, unitDisplay: cs.display,
                timeRect: rect({ getBoundingClientRect: () => tr }),
                unitRect: rect(unit),
                gap: Math.round(ur.left - tr.right),
                baseDiff: Math.round(Math.abs(base1 - base2)),
                sameLine: Math.abs((ur.top + ur.bottom) / 2 - (tr.top + tr.bottom) / 2) < 14,
                pill: q.querySelector('.today-level') && q.querySelector('.today-level').textContent.trim(),
                sub: q.querySelector('.today-hero-sub') && q.querySelector('.today-hero-sub').textContent.trim(),
                subCount: q.querySelectorAll('.today-hero-sub').length,
                hasBedLine: q.textContent.includes('오늘 밤 취침'),
                envCard: q.querySelectorAll('.env-card, .env-head, .env-body').length,
                envPill: q.querySelector('.env-pill') && q.querySelector('.env-pill').textContent.split(' ').join('').trim(),
                envPillIco: q.querySelector('.env-pill .env-pill-ico') && q.querySelector('.env-pill .env-pill-ico').textContent.trim(),
                envPillR: rect(q.querySelector('.env-pill')),
                heroR: rect(q.querySelector('.today-hero')),
                treeR: rect(q.querySelector('.quest-tree')),
                headKids: Array.from(q.querySelectorAll('.today-head > *')).map(e => e.className.split(' ')[0] || e.tagName),
                docH: document.documentElement.scrollHeight, innerH: innerHeight,
                cardBottom: Math.round(q.getBoundingClientRect().bottom),
                tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top),
                sw: document.documentElement.scrollWidth,
                clock: TM.wakeLevelTime(h)
              };
            }""")
            check("오늘 상단 · 큰 '6:50' + 오른쪽 '기상' (한 줄)", t["timeText"] == "6:50" and t["unitText"] == "기상" and t["heroText"] == "6:50기상" and t["sameLine"] and t["unitRect"]["left"] > t["timeRect"]["right"], [t["heroText"], t["timeRect"], t["unitRect"]])
            check("'기상' 간격 4~5px · '6:50' 오른쪽 바로 옆", 4 <= t["gap"] <= 6, t["gap"])
            check("'기상' baseline 정렬 (밑선 차이 ≤ 2px)", t["baseDiff"] <= 2 and t["unitVA"] == "baseline", [t["baseDiff"], t["unitVA"]])
            check("'기상' 스타일 15~16px · 500 · #4E6B55", t["unitFont"] in ("15px", "15.5px", "16px") and t["unitWeight"] == "500" and t["unitColor"] == UNIT_COLOR, [t["unitFont"], t["unitWeight"], t["unitColor"]])
            check("큰 '6:50' 스타일 유지 (40px·600·#1F4A2D)", t["heroFont"] == "40px" and t["heroWeight"] == "600" and t["heroColor"] == "rgb(31, 74, 45)", [t["heroFont"], t["heroWeight"], t["heroColor"]])
            check("오늘 메인 · '오늘 밤 취침 23:50' 줄 제거", t["subCount"] == 0 and not t["hasBedLine"], [t["subCount"], t["hasBedLine"]])
            check("오늘 메인 · 환경 체크 박스/아코디언 삭제 → 작은 알약 하나만 ('🌱 환경 체크 0/4')", t["envCard"] == 0 and t["envPill"] == "🌱환경체크0/4" and t["envPillIco"] == "🌱", [t["envCard"], t["envPill"]])
            check("오늘 메인 순서 · 1단계 알약 → 6:50 기상 → 환경 체크 알약 → 나무", t["headKids"] == ["today-level", "today-hero", "today-env-pill"] and t["envPillR"]["top"] >= t["heroR"]["bottom"] and t["envPillR"]["bottom"] <= t["treeR"]["top"] and abs((t["envPillR"]["left"] + t["envPillR"]["right"]) / 2 - 180) <= 2, [t["headKids"], t["envPillR"], t["treeR"]])
            check("오늘 화면 360×780 한 화면 유지 · 여유 있음 · 가로 넘침 없음", t["docH"] <= 780 and t["cardBottom"] <= t["tabsTop"] and t["sw"] <= 360, [t["docH"], t["cardBottom"], t["tabsTop"], t["sw"]])
            shot(page, "02-today-650.png")
            saved0 = page.evaluate("() => ({ envs: TM.active().envs, ck: TM.active().envChecked })")
            check("3/3 저장 → 선택된 예시 4개가 환경 체크 항목(envs)으로 저장", saved0["envs"] == ["23:50 전에 눕기 (7시간 수면)", "주말에도 비슷하게 일어나기", "11시 전에 잠들기", "핸드폰 멀리 두기"] and saved0["ck"] == [True, True, True, True], saved0)

            # ---------- 3a. 모임 탭 = '기상 인증' (설명 줄 · '팀' 글자 삭제) ----------
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(600)
            tm = page.evaluate("""() => {
              const g = document.getElementById('view-group');
              const txt = g.textContent.replace(/\\s+/g, ' ').trim();
              return {
                h1: g.querySelector('.page-head h1') && g.querySelector('.page-head h1').textContent.trim(),
                desc: g.querySelectorAll('.page-head p').length,
                chips: Array.from(g.querySelectorAll('.team-chips .group-chip')).map(c => c.textContent.trim()),
                chipOn: (g.querySelector('.team-chips .group-chip.is-on') || {}).textContent,
                cardTitle: g.querySelector('.team-card .card-head h2') && g.querySelector('.team-card .card-head h2').textContent.trim(),
                me: g.querySelector('.team-me span') && g.querySelector('.team-me span').textContent.replace(/\\s+/g, ' ').trim(),
                hasTeamWord: txt.includes('팀'),
                tab: document.querySelector('.tab[data-view="group"]').textContent.trim(),
                sw: document.documentElement.scrollWidth,
                txt: txt
              };
            }""")
            check("모임 탭 제목 '기상 인증' · 설명 줄 삭제", tm["h1"] == "기상 인증" and tm["desc"] == 0 and "같은 시간에 일어나는" not in tm["txt"], [tm["h1"], tm["desc"], tm["txt"][:80]])
            check("모임 칩 = 시간만 ('6:50' ~ '6:00', '팀' 없음) · 내 시간대 강조", tm["chips"] == ["6:50", "6:40", "6:30", "6:20", "6:10", "6:00"] and tm["chipOn"] == "6:50", [tm["chips"], tm["chipOn"]])
            check("카드 제목 '6:50' · '나의 기상 · 6:50 · 연속 N일째' ('팀' 글자 없음)", tm["cardTitle"] == "6:50" and tm["me"].startswith("나의 기상 · 6:50 · 연속 ") and tm["me"].endswith("일째") and not tm["hasTeamWord"] and tm["sw"] <= 360, [tm["cardTitle"], tm["me"], tm["hasTeamWord"]])
            check("하단 탭 이름은 '모임' 유지", tm["tab"] == "모임", tm["tab"])
            shot(page, "02d-team-tab.png")
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(450)

            # ---------- 3b. 환경 체크 알약 → 하단 시트 체크 · 수정 → 3/3 편집 ----------
            page.locator(".env-pill").click()
            page.wait_for_selector(".sheet .env-sheet-list", timeout=3000)
            page.wait_for_timeout(300)
            es = page.evaluate("""() => {
              const sh = document.querySelector('.sheet');
              const rows = Array.from(sh.querySelectorAll('.env-sheet-list .env-row'));
              return {
                kicker: sh.querySelector('.sheet-kicker') && sh.querySelector('.sheet-kicker').textContent.trim(),
                h3: sh.querySelector('h3').textContent.trim(),
                desc: sh.querySelector('.sheet-desc') && sh.querySelector('.sheet-desc').textContent.trim(),
                sleep: sh.querySelector('.env-sleep') && sh.querySelector('.env-sleep').textContent.replace(/\\s+/g, ' ').trim(),
                rows: rows.map(r => r.querySelector('.env-t').textContent.trim()),
                on: rows.map(r => r.classList.contains('is-on')),
                editBtn: sh.querySelector('[data-action="editEnvItems"]') && sh.querySelector('[data-action="editEnvItems"]').textContent.trim(),
                bar: !!sh.querySelector('.env-bar'),
                sw: document.documentElement.scrollWidth
              };
            }""")
            check("환경 체크 알약 → 하단 시트 ('환경 체크 / 오늘의 환경 세팅')", es["kicker"] == "환경 체크" and es["h3"] == "오늘의 환경 세팅" and es["bar"], es)
            check("환경 체크 시트 맨 위 · '오늘 밤 목표 취침 23:50 · 7시간 수면'", es["sleep"] == "오늘 밤 목표 취침23:50· 7시간 수면", es["sleep"])
            check("환경 체크 시트 · 저장된 4개 항목 + '환경 세팅 수정' 버튼", es["rows"] == ["23:50 전에 눕기 (7시간 수면)", "주말에도 비슷하게 일어나기", "11시 전에 잠들기", "핸드폰 멀리 두기"] and es["on"] == [False] * 4 and es["editBtn"] == "환경 세팅 수정", es)
            shot(page, "03a-env-sheet.png")
            page.locator(".sheet .env-sheet-list .env-row").nth(0).click()
            page.wait_for_timeout(350)
            e1 = page.evaluate("""() => { const sh = document.querySelector('.sheet'); const rows = Array.from(sh.querySelectorAll('.env-sheet-list .env-row')); return { on: rows.map(r => r.classList.contains('is-on')), pressed: rows.map(r => r.getAttribute('aria-pressed')), pill: document.querySelector('.env-pill').textContent.replace(/\\s+/g, '').trim(), open: !!sh }; }""")
            check("시트에서 항목 체크 → 오늘 완료(1/4) · 시트 유지 · 알약 즉시 갱신", e1["on"] == [True, False, False, False] and e1["pressed"] == ["true", "false", "false", "false"] and e1["pill"] == "🌱환경체크1/4" and e1["open"], e1)
            for idx in (1, 2, 3):
                page.locator(".sheet .env-sheet-list .env-row").nth(idx).click()
                page.wait_for_timeout(220)
            e2 = page.evaluate("""() => { const p = document.querySelector('.env-pill'); return { pill: p.textContent.replace(/\\s+/g, '').trim(), all: p.classList.contains('is-all'), ico: p.querySelector('.env-pill-ico').textContent.trim(), rowsOn: Array.from(document.querySelectorAll('.sheet .env-sheet-list .env-row')).map(r => r.classList.contains('is-on')) }; }""")
            check("4/4 다 체크되면 알약 '✓ 환경 체크 4/4'", e2["pill"] == "✓환경체크4/4" and e2["all"] and e2["ico"] == "✓" and e2["rowsOn"] == [True] * 4, e2)
            shot(page, "03b-env-sheet-all.png")
            page.locator(".sheet [data-action='editEnvItems']").click()
            page.wait_for_selector(".ob .env-block", timeout=3000)
            page.wait_for_timeout(350)
            ed = page.evaluate("""() => {
              const ob = document.querySelector('.ob');
              const env = ob.querySelector('.env-block');
              return { h1: ob.querySelector('h1').textContent.trim(), exOn: Array.from(env.querySelectorAll('.env-ex-item .env-cb')).map(c => c.checked), custom: env.querySelectorAll('.env-custom-list .env-item').length, add: env.querySelector('.env-add').textContent.trim(), btn: ob.querySelector('.ob .btn-game').textContent.trim(), sheetOpen: !!document.querySelector('.sheet') };
            }""")
            check("'환경 세팅 수정' → 시트 닫히고 수정 3/3 (예시 4개 체크 상태 그대로)", not ed["sheetOpen"] and ed["h1"] == "환경과 보상을 정해요" and ed["exOn"] == [True] * 4 and ed["btn"] == "저장하기", ed)
            page.locator(".env-ex-item", has_text="11시 전에 잠들기").locator(".env-box").click()
            page.locator(".env-add").click()
            page.wait_for_timeout(350)
            cu = page.evaluate("() => ({ custom: document.querySelectorAll('.env-custom-list .env-item').length, input: !!document.getElementById('fEnv1'), ph: document.getElementById('fEnv1') && document.getElementById('fEnv1').placeholder, exOn: Array.from(document.querySelectorAll('.env-ex-item .env-cb')).map(c => c.checked) })")
            check("수정 3/3 · '+ 추가' → 직접 입력줄 · '11시 전에 잠들기' 체크 해제 유지", cu["custom"] == 1 and cu["input"] and cu["exOn"] == [True, True, False, True], cu)
            page.fill("#fEnv1", "커튼 열고 물 한 잔")
            shot(page, "03c-edit-step3-custom.png")
            page.get_by_role("button", name="저장하기").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(600)
            ed2 = page.evaluate("""() => { const h = TM.active(); return { envs: h.envs, ck: h.envChecked, pill: document.querySelector('.env-pill').textContent.replace(/\\s+/g, '').trim(), toast: document.getElementById('toast').textContent }; }""")
            check("수정 저장 → 선택된 예시 + 직접 입력만 환경 체크로 저장", ed2["envs"] == ["23:50 전에 눕기 (7시간 수면)", "주말에도 비슷하게 일어나기", "핸드폰 멀리 두기", "커튼 열고 물 한 잔"] and ed2["ck"] == [True] * 4, ed2)
            # 4/4 상태로 돌려두기(이후 테스트용): todo 없음 — envDone 은 그대로

            # ---------- 4. '조금 했어요' 시트 ----------
            page.locator("#questCard .quest-link").click()
            page.wait_for_selector(".sheet h3", timeout=3000)
            page.locator(".sheet .choice[data-action='pickPartial']").click()
            page.wait_for_timeout(350)
            ps = page.evaluate("""() => {
              const sh = document.querySelector('.sheet');
              const txt = sh.textContent.replace(/\\s+/g, ' ').trim();
              const b = sh.querySelector('.min-check .txt b');
              const label = sh.querySelector('.min-check .txt');
              const lv = document.createElement('div'); lv.innerHTML = label.innerHTML;
              lv.querySelector('b').remove();
              return {
                kicker: sh.querySelector('.sheet-kicker') && sh.querySelector('.sheet-kicker').textContent.trim(),
                h3: sh.querySelector('h3').textContent.trim(),
                desc: sh.querySelector('.sheet-desc') && sh.querySelector('.sheet-desc').textContent.trim(),
                b: b && b.textContent.trim(),
                val: lv.textContent.trim(),
                hasOld: txt.includes('알람에 거실') || txt.includes('물 한 잔') || txt.includes('6시 50분'),
                minuteRow: sh.querySelectorAll('.minute-row').length,
                minInput: sh.querySelectorAll('#partialMin, input[type=number]').length,
                hasTimeLabel: txt.includes('실제 실행 시간') || txt.includes('실행 시간'),
                btn: sh.querySelector('.sheet-foot .btn') && sh.querySelector('.sheet-foot .btn').textContent.trim(),
                check: sh.querySelectorAll('.min-check').length,
                sw: document.documentElement.scrollWidth,
                txt: txt
              };
            }""")
            check("'조금 했어요' 시트 · 제목/안내", ps["kicker"] == "조금 했어요" and ps["h3"] == "어디까지 했나요?" and ps["desc"] == "최소 기준을 채우면 오늘은 성공이에요.", [ps["kicker"], ps["h3"], ps["desc"]])
            check("체크 카드 · '최소 성공 기준 (1단계)' + 간결한 '6:50 기상'", ps["b"] == "최소 성공 기준 (1단계)" and ps["val"] == "6:50 기상" and ps["check"] == 1, [ps["b"], ps["val"]])
            check("체크 카드에 옛 문구('6시 50분 알람에 거실 나와…') 없음", not ps["hasOld"])
            check("'실제 실행 시간' 줄 완전히 삭제 (줄·숫자 입력칸 0)", ps["minuteRow"] == 0 and ps["minInput"] == 0 and not ps["hasTimeLabel"], [ps["minuteRow"], ps["minInput"], ps["hasTimeLabel"]])
            check("'기록 저장' 버튼만 남음 · 가로 넘침 없음", ps["btn"] == "기록 저장" and ps["sw"] <= 360, [ps["btn"], ps["sw"]])
            shot(page, "03-partial-sheet.png")

            page.locator(".min-check").click()
            page.wait_for_timeout(120)
            checked = page.evaluate("() => document.getElementById('partialMet').checked")
            check("체크 카드 누르면 최소 성공 기준 체크", checked is True)
            page.locator(".sheet [data-action='savePartial']").click()
            page.wait_for_timeout(1250)
            lg1 = page.evaluate("""() => {
              const h = TM.active(); const d = new Date(); const k = d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
              const l = h.logs[k] || {};
              return { status: l.status, met: l.met, minutes: l.minutes, level: l.level, toast: document.getElementById('toast').textContent, sheetOpen: !!document.querySelector('.sheet'), rpLine: document.querySelector('.rp-line') && document.querySelector('.rp-line').textContent.trim() };
            }""")
            check("기록 저장 → partial · met true · 내부 기본값 2분(1단계 minutes) 저장", lg1["status"] == "partial" and lg1["met"] is True and lg1["minutes"] == 2 and lg1["level"] == 1, lg1)
            check("저장 후 시트 닫힘 · 카드 '최소 습관 달성'", not lg1["sheetOpen"] and lg1["rpLine"] == "최소 습관 달성", [lg1["sheetOpen"], lg1["rpLine"]])
            # 오늘 기록 시트
            page.locator(".rp-link").click()
            page.wait_for_selector(".sheet h3", timeout=3000)
            rs = page.evaluate("""() => {
              const sh = document.querySelector('.sheet');
              return { h3: sh.querySelector('h3').textContent.trim(), rows: Array.from(sh.querySelectorAll('.record-row')).map(r => r.querySelector('.rk').textContent.trim() + '=' + r.querySelector('.rv').textContent.trim()), txt: sh.textContent.replace(/\\s+/g, ' ').trim() };
            }""")
            check("오늘 기록 시트 · 상태 '최소 습관 달성' · 단계 '1단계' (실행 시간 줄 없음)", rs["rows"] == ["상태=최소 습관 달성", "단계=1단계"] and "실행 시간" not in rs["txt"], rs)
            shot(page, "04-today-record.png")
            # 다시 기록하기 → 조금 했어요 → 체크 해제 → 저장
            page.locator(".sheet [data-action='openRecord']").click()
            page.wait_for_timeout(350)
            page.locator(".sheet .choice[data-action='pickPartial']").click()
            page.wait_for_timeout(350)
            page.locator(".sheet [data-action='savePartial']").click()
            page.wait_for_timeout(1250)
            lg2 = page.evaluate("""() => {
              const h = TM.active(); const d = new Date(); const k = d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
              const l = h.logs[k] || {};
              return { status: l.status, met: l.met, minutes: l.minutes, rpLine: document.querySelector('.rp-line') && document.querySelector('.rp-line').textContent.trim(), sub: document.querySelector('.record-sub') && document.querySelector('.record-sub').textContent.trim() };
            }""")
            check("체크 없이 기록 저장 → 조금 함(met false) · 기본값 2분 유지", lg2["status"] == "partial" and lg2["met"] is False and lg2["minutes"] == 2 and lg2["rpLine"] == "조금 했어요", lg2)

            # ---------- 5. 실패 원인 시트 (기상 특화 6 + 기타) ----------
            page.locator(".rp-link").click()
            page.wait_for_timeout(350)
            page.locator(".sheet [data-action='openRecord']").click()
            page.wait_for_timeout(350)
            page.locator(".sheet .choice[data-action='pickMissed']").click()
            page.wait_for_timeout(350)
            ms = page.evaluate("""() => {
              const sh = document.querySelector('.sheet');
              return {
                kicker: sh.querySelector('.sheet-kicker') && sh.querySelector('.sheet-kicker').textContent.trim(),
                h3: sh.querySelector('h3').textContent.trim(),
                desc: sh.querySelector('.sheet-desc') && sh.querySelector('.sheet-desc').textContent.trim(),
                reasons: Array.from(sh.querySelectorAll('.reason')).map(b => b.textContent.trim()),
                link: sh.querySelector('.sheet-link') && sh.querySelector('.sheet-link').textContent.trim(),
                cols: getComputedStyle(sh.querySelector('.reason-grid')).gridTemplateColumns,
                txt: sh.textContent.replace(/\\s+/g, ' ').trim()
              };
            }""")
            check("실패 이유 시트 · '오늘은 왜 못 했을까요?'", ms["kicker"] == "이유" and ms["h3"] == "오늘은 왜 못 했을까요?" and ms["desc"] == "이유를 고르면 해결책과 조정 버튼이 나와요.", [ms["kicker"], ms["h3"], ms["desc"]])
            check("기상 특화 6개 + 기타(직접 입력) 순서대로", ms["reasons"] == NEW_REASONS and len(ms["reasons"]) == 7, ms["reasons"])
            check("옛 범용 이유 5개 모두 없음", all(o not in ms["txt"] for o in OLD_REASONS))
            check("'오늘은 쉬어가기로 했어요 (휴식 기록)' 링크 유지", ms["link"] == "오늘은 쉬어가기로 했어요 (휴식 기록)", ms["link"])
            shot(page, "05-missed-reasons.png")

            for label, keys in SOLUTION_KEYS.items():
                page.locator(".sheet .reason", has_text=label).click()
                page.wait_for_timeout(320)
                sol = page.evaluate("""() => {
                  const sh = document.querySelector('.sheet');
                  const b = sh.querySelector('[data-action="fixLevel"]');
                  return { h3: sh.querySelector('h3').textContent.trim(), sol: sh.querySelector('.solution p') && sh.querySelector('.solution p').textContent.trim(), btn: b && b.textContent.trim(), dis: b && b.disabled, kicker: sh.querySelector('.sheet-kicker') && sh.querySelector('.sheet-kicker').textContent.trim() };
                }""")
                check(f"해결책 '{label}' · 문구", sol["kicker"] == "실패 원인 분석" and sol["h3"] == label and all(k in (sol["sol"] or "") for k in keys), sol)
                check(f"해결책 '{label}' · 1단계에선 '10분 늦추기' 잠김", sol["btn"] == "이미 가장 빠른 단계예요" and sol["dis"] is True, [sol["btn"], sol["dis"]])
                if label == "목표 시간이 너무 빨랐어요.":
                    shot(page, "06-solution-fast.png")
                page.locator(".sheet [data-action='closeSheet']").first.click()
                page.wait_for_timeout(320)
                # 해결책 시트를 닫으면 오늘 기록 시트로 돌아오지 않고 닫힘 → 다시 이유 시트로
                if not page.locator(".sheet .reason").count():
                    page.locator(".rp-link").click()
                    page.wait_for_timeout(320)
                    page.locator(".sheet [data-action='openRecord']").click()
                    page.wait_for_timeout(320)
                    page.locator(".sheet .choice[data-action='pickMissed']").click()
                    page.wait_for_timeout(320)

            # 기타 (직접 입력)
            page.locator(".sheet .reason", has_text="기타 (직접 입력)").click()
            page.wait_for_timeout(320)
            etc = page.evaluate("() => ({ h3: document.querySelector('.sheet h3').textContent.trim(), ta: !!document.getElementById('etcReason'), btn: document.querySelector('.sheet .sheet-foot .btn') && document.querySelector('.sheet .sheet-foot .btn').textContent.trim() })")
            check("기타 (직접 입력) → 이유 입력 시트", etc["h3"] == "어떤 이유였나요?" and etc["ta"] and etc["btn"] == "기록하고 해결책 보기", etc)
            page.fill("#etcReason", "아침에 아이가 아파서")
            page.locator(".sheet [data-action='saveEtcReason']").click()
            page.wait_for_timeout(320)
            etc2 = page.evaluate("""() => {
              const h = TM.active(); const d = new Date(); const k = d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
              const l = h.logs[k] || {};
              return { h3: document.querySelector('.sheet h3').textContent.trim(), sol: document.querySelector('.solution p').textContent.trim(), reason: l.reason, key: l.reasonKey, status: l.status };
            }""")
            check("기타 저장 → 내가 쓴 이유 + 해결책 · reasonKey etc", etc2["h3"] == "아침에 아이가 아파서" and etc2["reason"] == "아침에 아이가 아파서" and etc2["key"] == "etc" and etc2["status"] == "missed", etc2)
            page.locator(".sheet [data-action='closeSheet']").first.click()
            page.wait_for_timeout(350)

            # '너무 늦게 잤어요.' 저장 → 카드/오늘 기록 반영
            page.locator(".rp-link").click()
            page.wait_for_timeout(320)
            page.locator(".sheet [data-action='openRecord']").click()
            page.wait_for_timeout(320)
            page.locator(".sheet .choice[data-action='pickMissed']").click()
            page.wait_for_timeout(320)
            page.locator(".sheet .reason", has_text="너무 늦게 잤어요.").click()
            page.wait_for_timeout(320)
            page.locator(".sheet [data-action='closeSheet']").first.click()
            page.wait_for_timeout(400)
            lm = page.evaluate("""() => {
              const h = TM.active(); const d = new Date(); const k = d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
              const l = h.logs[k] || {};
              return { status: l.status, reason: l.reason, key: l.reasonKey, rpLine: document.querySelector('.rp-line') && document.querySelector('.rp-line').textContent.trim(), sub: document.querySelector('.record-sub') && document.querySelector('.record-sub').textContent.trim() };
            }""")
            check("'너무 늦게 잤어요.' 기록 → 미실천 · 이유/키 저장 · 카드 반영", lm["status"] == "missed" and lm["reason"] == "너무 늦게 잤어요." and lm["key"] == "lateBed" and lm["rpLine"] == "오늘은 못 했어요" and lm["sub"] == "이유 · 너무 늦게 잤어요.", lm)
            page.locator(".rp-link").click()
            page.wait_for_timeout(320)
            rs2 = page.evaluate("""() => { const sh = document.querySelector('.sheet'); return { rows: Array.from(sh.querySelectorAll('.record-row')).map(r => r.querySelector('.rk').textContent.trim() + '=' + r.querySelector('.rv').textContent.trim()) }; }""")
            check("오늘 기록 시트 · 상태 '미실천' · 단계 · 이유 표시", rs2["rows"] == ["상태=미실천", "단계=1단계", "이유=너무 늦게 잤어요."], rs2["rows"])
            page.locator(".sheet [data-action='closeSheet']").first.click()
            page.wait_for_timeout(350)

            # ---------- 6. 6단계 기상 시각 기준 ----------
            page.evaluate("() => { localStorage.clear(); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob")
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=4000)
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(350)
            page.evaluate("() => { TM.applyLevel(TM.active(), 6, 'user'); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(350)
            t6 = page.evaluate("""() => ({ hero: document.querySelector('.today-hero').textContent.trim(), pill: document.querySelector('.today-level').textContent.trim(), unit: document.querySelector('.today-hero-unit') && document.querySelector('.today-hero-unit').textContent.trim(), lvl: TM.active().currentLevel })""")
            check("6단계 오늘 화면 · '6단계' 알약 + '6:00 기상'", t6["lvl"] == 6 and t6["pill"] == "6단계" and t6["hero"] == "6:00기상" and t6["unit"] == "기상", t6)
            shot(page, "07-today-level6.png")
            page.locator("#questCard .quest-link").click()
            page.wait_for_timeout(320)
            page.locator(".sheet .choice[data-action='pickPartial']").click()
            page.wait_for_timeout(350)
            p6 = page.evaluate("""() => {
              const sh = document.querySelector('.sheet');
              const b = sh.querySelector('.min-check .txt b');
              const lv = document.createElement('div'); lv.innerHTML = sh.querySelector('.min-check .txt').innerHTML; lv.querySelector('b').remove();
              return { b: b.textContent.trim(), val: lv.textContent.trim(), minuteRow: sh.querySelectorAll('.minute-row').length, txt: sh.textContent.replace(/\\s+/g, ' ').trim() };
            }""")
            check("6단계 '조금 했어요' · '최소 성공 기준 (6단계)' + '6:00 기상'", p6["b"] == "최소 성공 기준 (6단계)" and p6["val"] == "6:00 기상" and p6["minuteRow"] == 0, p6)
            shot(page, "08-partial-level6.png")
            page.locator(".sheet [data-action='savePartial']").click()
            page.wait_for_timeout(1250)
            l6 = page.evaluate("""() => {
              const h = TM.active(); const d = new Date(); const k = d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
              const l = h.logs[k] || {}; return { status: l.status, met: l.met, minutes: l.minutes, level: l.level };
            }""")
            check("6단계 기록 저장 → 내부 기본값 30분(6단계 minutes) · level 6", l6["status"] == "partial" and l6["met"] is False and l6["minutes"] == 30 and l6["level"] == 6, l6)

            # 6단계에서 '목표 시간이 너무 빨랐어요.' → 10분 늦추기 버튼으로 5단계
            page.locator(".rp-link").click()
            page.wait_for_timeout(320)
            page.locator(".sheet [data-action='openRecord']").click()
            page.wait_for_timeout(320)
            page.locator(".sheet .choice[data-action='pickMissed']").click()
            page.wait_for_timeout(320)
            page.locator(".sheet .reason", has_text="목표 시간이 너무 빨랐어요.").click()
            page.wait_for_timeout(350)
            s6 = page.evaluate("""() => { const sh = document.querySelector('.sheet'); const b = sh.querySelector('[data-action="fixLevel"]'); return { h3: sh.querySelector('h3').textContent.trim(), sol: sh.querySelector('.solution p').textContent.trim(), btn: b.textContent.trim(), dis: b.disabled }; }""")
            check("6단계 해결책 · '10분 늦추기 · 5단계로' 버튼 활성", s6["btn"] == "10분 늦추기 · 5단계로" and s6["dis"] is False and "10분 늦추고" in s6["sol"], s6)
            shot(page, "09-solution-level6.png")
            page.locator(".sheet [data-action='fixLevel']").click()
            page.wait_for_timeout(600)
            lv5 = page.evaluate("""() => ({ lvl: TM.active().currentLevel, hero: document.querySelector('.today-hero').textContent.trim(), pill: document.querySelector('.today-level').textContent.trim(), toast: document.getElementById('toast').textContent, team: (document.querySelector('.group-chip.is-on') || {}).textContent })""")
            check("'10분 늦추기' 누르기 → 5단계(6:10)로 내려가고 토스트 안내", lv5["lvl"] == 5 and lv5["hero"] == "6:10기상" and lv5["pill"] == "5단계" and "6:10 알람으로 10분 늦췄어요" in lv5["toast"], lv5)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(350)
            page.locator(".rp-link").click()
            page.wait_for_timeout(320)
            page.locator(".sheet [data-action='openRecord']").click()
            page.wait_for_timeout(320)
            page.locator(".sheet .choice[data-action='pickPartial']").click()
            page.wait_for_timeout(350)
            p5 = page.evaluate("""() => {
              const sh = document.querySelector('.sheet');
              const b = sh.querySelector('.min-check .txt b');
              const lv = document.createElement('div'); lv.innerHTML = sh.querySelector('.min-check .txt').innerHTML; lv.querySelector('b').remove();
              return { b: b.textContent.trim(), val: lv.textContent.trim() };
            }""")
            check("5단계 '조금 했어요' · '최소 성공 기준 (5단계)' + '6:10 기상'", p5["b"] == "최소 성공 기준 (5단계)" and p5["val"] == "6:10 기상", p5)
            page.locator(".sheet [data-action='closeSheet']").first.click()
            page.wait_for_timeout(320)

            # ---------- 7. 390×844 확인 ----------
            ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                       has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
            page2 = ctx2.new_page()
            page2.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
            page2.on("pageerror", lambda e: errors.append("390:" + str(e)))
            page2.route("**/functions/v1/habit-ai*", lambda r: r.abort())
            page2.route("**/rest/v1/habit_group_cheers*", lambda r: r.continue_() if r.request.method in ("GET", "OPTIONS") else r.abort())
            page2.goto(base, wait_until="networkidle")
            page2.evaluate("() => { localStorage.clear(); }")
            page2.reload(wait_until="networkidle")
            page2.wait_for_selector("#overlayRoot .ob")
            a1 = page2.evaluate("""() => { const ob = document.querySelector('.ob'); const ov = document.querySelector('.page-overlay'); return { grid: ob.querySelectorAll('.time-grid, .time-cell, .clock-sub').length, time: document.getElementById('obClockTime').textContent.trim(), scroll: [ov.scrollHeight, ov.clientHeight], sw: document.documentElement.scrollWidth }; }""")
            check("390×844 1/3 · 그리드·시작줄 없음 · 6:00 · 한 화면", a1["grid"] == 0 and a1["time"] == "6:00" and a1["scroll"][0] <= a1["scroll"][1] and a1["sw"] <= 390, a1)
            shot(page2, "10-onboarding-1-390.png")
            page2.locator(".ob .btn-game").click()
            page2.wait_for_selector(".ob .rule5-step", timeout=4000)
            page2.get_by_role("button", name="다음").click()
            page2.wait_for_selector("#fWakePurpose", timeout=4000)
            page2.get_by_role("button", name="🌱 습관 시작!").click()
            page2.wait_for_selector("#questCard")
            page2.wait_for_timeout(400)
            a2 = page2.evaluate("""() => { const hero = document.querySelector('.today-hero'); const unit = document.querySelector('.today-hero-unit'); const r = document.createRange(); r.selectNodeContents(Array.from(hero.childNodes).find(n => n.nodeType === 3 && n.textContent.trim())); const tr = r.getBoundingClientRect(), ur = unit.getBoundingClientRect(); const cs = getComputedStyle(unit); const probe = () => { const s = document.createElement('span'); s.style.cssText = 'display:inline-block;width:0;height:0;overflow:hidden'; return s; }; const p1 = probe(); hero.insertBefore(p1, unit); const p2 = probe(); unit.appendChild(p2); const b1 = p1.getBoundingClientRect().bottom, b2 = p2.getBoundingClientRect().bottom; p1.remove(); p2.remove(); return { hero: hero.textContent.trim(), font: cs.fontSize, weight: cs.fontWeight, color: cs.color, gap: Math.round(ur.left - tr.right), base: Math.round(Math.abs(b1 - b2)), va: cs.verticalAlign, subCount: document.querySelectorAll('.today-hero-sub').length, hasBed: document.querySelector('#questCard').textContent.includes('오늘 밤 취침'), pill: document.querySelector('.env-pill') && document.querySelector('.env-pill').textContent.replace(/\\s+/g, '').trim(), envCard: document.querySelectorAll('#questCard .env-card').length, docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth }; }""")
            check("390×844 오늘 · '6:50 기상' baseline 정렬 · 한 화면", a2["hero"] == "6:50기상" and a2["font"] == "15.5px" and a2["weight"] == "500" and a2["color"] == UNIT_COLOR and 4 <= a2["gap"] <= 6 and a2["base"] <= 1 and a2["va"] == "baseline" and a2["docH"] <= 844, a2)
            check("390×844 오늘 · 취침 줄·환경 박스 없이 '🌱 환경 체크 0/4' 알약만", a2["subCount"] == 0 and not a2["hasBed"] and a2["pill"] == "🌱환경체크0/4" and a2["envCard"] == 0, a2)
            shot(page2, "11-today-390.png")
            page2.locator("#questCard .quest-link").click()
            page2.wait_for_timeout(320)
            page2.locator(".sheet .choice[data-action='pickPartial']").click()
            page2.wait_for_timeout(350)
            a3 = page2.evaluate("""() => { const sh = document.querySelector('.sheet'); return { txt: sh.textContent.replace(/\\s+/g, ' ').trim(), minuteRow: sh.querySelectorAll('.minute-row').length, rows: sh.querySelector('.min-check .txt').textContent.replace(/\\s+/g, ' ').trim() }; }""")
            check("390×844 '조금 했어요' · '6:50 기상' · 실행 시간 줄 없음", a3["rows"] == "최소 성공 기준 (1단계)6:50 기상" and a3["minuteRow"] == 0 and "실제 실행 시간" not in a3["txt"], a3)
            shot(page2, "12-partial-390.png")
            page2.evaluate("() => { localStorage.clear(); }")
            ctx2.close()

            # ---------- 8. 완료 축하 상자 문구 ('오늘의 기상, 해냈어요!') ----------
            ctx3 = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=1,
                                       has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
            page3 = ctx3.new_page()
            page3.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
            page3.on("pageerror", lambda e: errors.append("gift:" + str(e)))
            page3.route("**/functions/v1/habit-ai*", lambda r: r.abort())
            page3.route("**/rest/v1/habit_group_cheers*", lambda r: r.continue_() if r.request.method in ("GET", "OPTIONS") else r.abort())
            page3.goto(base, wait_until="networkidle")
            page3.evaluate("() => { localStorage.clear(); }")
            page3.reload(wait_until="networkidle")
            page3.wait_for_selector("#overlayRoot .ob")
            for _ in range(6):
                page3.locator(".clock-step", has_text="+10분").click()
                page3.wait_for_timeout(60)
            c700 = page3.evaluate("() => document.getElementById('obClockTime').textContent.trim()")
            check("온보딩 1/3 +10분 6번 → 목표 7:00", c700 == "7:00", c700)
            page3.locator(".ob .btn-game").click()
            page3.wait_for_selector(".ob .rule5-step", timeout=4000)
            page3.get_by_role("button", name="다음").click()
            page3.wait_for_selector("#fWakePurpose", timeout=4000)
            e700 = page3.evaluate("() => Array.from(document.querySelectorAll('.env-ex-item .env-ex-txt')).map(x => x.textContent.trim())")
            check("3/3 목표 7:00 → 세팅 예시 '00:50 전에 눕기 (7시간 수면)' (7:50 − 7시간)", e700[0] == "00:50 전에 눕기 (7시간 수면)", e700)
            page3.fill("#fWakePurpose", "조용히 커피 한 잔")
            page3.get_by_role("button", name="🌱 습관 시작!").click()
            page3.wait_for_selector("#questCard")
            page3.wait_for_timeout(350)
            g7 = page3.evaluate("() => ({ hero: document.querySelector('.today-hero').textContent.trim(), pill: document.querySelector('.env-pill').textContent.replace(/\\s+/g, '').trim() })")
            check("7:00 목표 오늘 화면 · '7:50 기상' + 환경 체크 0/4", g7["hero"] == "7:50기상" and g7["pill"] == "🌱환경체크0/4", g7)
            page3.get_by_role("button", name="기상 완료").click()
            page3.wait_for_selector("#wakeHold")
            page3.wait_for_timeout(500)
            box = page3.locator("#wakeHold").bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page3.mouse.move(cx, cy)
            page3.mouse.down()
            page3.wait_for_timeout(3350)
            page3.mouse.up()
            page3.wait_for_selector("#wakePhoto", state="attached", timeout=2000)
            page3.get_by_role("button", name="물 한 잔 마셨어요").click()
            page3.wait_for_selector(".gift-card", timeout=4000)
            page3.wait_for_timeout(1200)
            gf = page3.evaluate("""() => { const k = document.querySelector('.gift-k'), r = document.querySelector('.gift-reward'), s = document.querySelector('.gift-sub'); return { k: k && k.textContent.trim(), r: r && r.textContent.trim(), s: s && s.textContent.trim() }; }""")
            check("완료 축하 상자 · '오늘의 기상, 해냈어요!' (옛 '오늘의 2분' 없음)", gf["k"] == "오늘의 작은 성공" and gf["r"] == "오늘의 기상, 해냈어요!" and "2분" not in (gf["r"] or "") and gf["s"] == "🌅 조용히 커피 한 잔", gf)
            shot(page3, "13-gift.png")
            page3.locator(".gift-ok").click()
            page3.wait_for_timeout(400)
            page3.evaluate("() => { localStorage.clear(); }")
            ctx3.close()

            # 테스트 데이터 초기화
            page.evaluate("() => { localStorage.clear(); }")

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
