"""아침나무 v20261226-54 로컬/라이브 QA — 1/3 큰 시계+3×2 시간 그리드 · 2/3 수직선 타임라인 · 3/3 카드 2장 재배치.

확인 항목 (360×780 모바일 뷰)
1. 온보딩 1/3: 메모장·칩 없음 · 큰 시계 '오전 6:00' + '시작 6:50 → 목표 6:00' · 좌우 -10분/+10분 · 3×2 대칭 그리드(5:30~8:00) · 기본 6:00 강조 · 스크롤 없음
    · 7:00/5:30 선택 · -10분/+10분 미세 조정 · 하한 4:00/상한 11:00 버튼 잠김
2. 온보딩 2/3: '알람 → 거실 → 물 한 잔 마시고 기상' 줄 제거 · 리드 '5일마다 10분씩 앞당겨요.' 한 줄 · 6단계 사다리 · 66일 완성 흐름 = 세로 수직선 타임라인(2px 선·동그라미 마커 3개·박스 테두리 없음) · 한 화면
3. 온보딩 3/3: 제목 '환경과 보상을 정해요' · 아래 2줄 안내 삭제 · 둥근 카드 2장(환경 세팅 / 일어나서 하고 싶은 일 (즉시적 보상)) 같은 제목 스타일
    · 환경 세팅 카드 안: 한 줄 설명 '의지보다 환경! 전날 밤 신호를 미리 만들어 둬요.' → 목표 취침 → 주말 토글 → 11시 전에 잠들기 → + 추가 · 최종 목표 블록 삭제 · 버튼 한 화면
4. 오늘: 헤더 '✨ 코치' 제거(설정만) · '성공 N일째' 삭제(수정만) · '1단계' 알약 + 큰 시계 6:50(40px) + 오늘 밤 취침 23:50 · 나무 · 22px 진행 바 안 6일/30일/30일 + 위 'N / 66일' · 한 화면
5. 기상 미션: 3초 꾹 → 물 한 잔 → 오늘 성공 · '1 / 66일' · 선물상자에 목적 한 줄 · 완료 화면 '오늘 기록 보기' 아래 줄 가운데
6. 시간대별 기상 모임: 6:50 팀 ~ 6:00 팀 · 내 팀 기본 선택 · 오늘 N명 기상 · 응원하기
7. 5일 연속 성공 제안: ⏰ 5일 연속 성공! → 다음 시간대로 당기기 / 조금 더 유지 · 당기면 2단계 6:40
8. 미션 미리보기: 기록 없이 체험 · 가로 넘침 없음
9. 습관 수정 1/3(현재 시각 강조) → 2/3 타임라인 · 저장된 언제·어디서·행동 그대로 유지 · 저장 → 오늘 · 6:30 선택 → 7:20~6:30
10. 7시 목표: 7시 50분 ~ 7시 사다리 · 66일 흐름 7:50 → 7:00 도착 · 저장값 7시 기준 · 수정에서 6:00 선택 시 재계산
11. pageerror 0

실행: LD_LIBRARY_PATH=<chromedeps> python3 qa/wake_v54.py [--base URL]
"""
import argparse
import json
import pathlib
import re
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261226-54"
SHOTS = ROOT / "qa" / "shots" / "wake54"
OUT = ROOT / "qa" / "wake_v54.json"

SUPABASE = "https://ppiidimdbncxfkdbivzc.supabase.co/rest/v1/habit_group_cheers"
SB_KEY = "sb_publishable_nsPJV5jKD7VDn88GHfkSwA_gKpJ3aBg"
TIME_CELLS = ["5:30", "6:00", "6:30", "7:00", "7:30", "8:00"]
TIME_STEPS = ["-10분", "+10분"]
SAGE = "rgb(62, 107, 69)"
SAGE_DEEP = "rgb(40, 72, 45)"
AMBER = "rgb(193, 154, 62)"
TIMES = ["6:50", "6:40", "6:30", "6:20", "6:10", "6:00"]
TEAMS = ["6:50 팀", "6:40 팀", "6:30 팀", "6:20 팀", "6:10 팀", "6:00 팀"]


def sb(method, query="", body=None):
    req = urllib.request.Request(SUPABASE + query, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY,
                                          "Content-Type": "application/json", "Prefer": "return=representation"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read().decode()
    try:
        return json.loads(raw) if raw else []
    except Exception:
        return []


def cleanup_wake_rows():
    try:
        rows = sb("GET", "?select=id&group_key=like.wake-*")
        if rows:
            sb("DELETE", "?group_key=like.wake-*")
        return [r.get("id") for r in rows]
    except Exception as e:  # noqa: BLE001
        return ["cleanup-error:" + str(e)[:60]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://jisun0914-dotcom.github.io/tiny-me/")
    ap.add_argument("--server-write", action="store_true", help="모임 인증을 실제 Supabase에 씁니다(기본은 읽기만 · QA 행이 남지 않게 POST/PATCH 차단)")
    args = ap.parse_args()
    base = args.base.rstrip("/") + f"/?v={VERSION}"
    SHOTS.mkdir(parents=True, exist_ok=True)

    results = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:160]) if detail else ""))

    def shot(page, name):
        # v20261226-53: 토스트 문구·오버레이 페이드인을 기다렸다가 깨끗한 화면으로 캡처합니다.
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
        if not args.server_write:
            page.route("**/rest/v1/habit_group_cheers*", lambda r: r.continue_() if r.request.method in ("GET", "OPTIONS") else r.abort())

        try:
            page.goto(base, wait_until="networkidle")
            page.evaluate("() => { localStorage.clear(); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob")

            # ---------- 1. 온보딩 1/3 (v54: 큰 시계 카드 + 3×2 시간 그리드) ----------
            info = page.evaluate("""() => {
              const root = document.getElementById('overlayRoot');
              const txt = root.textContent.replace(/\\s+/g, ' ').trim();
              const cells = Array.from(root.querySelectorAll('.time-cell'));
              const rect = e => { const r = e.getBoundingClientRect(); return {x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height)}; };
              const rects = cells.map(rect);
              const grid = root.querySelector('.time-grid');
              const gs = grid ? getComputedStyle(grid) : null;
              const onCell = root.querySelector('.time-cell.is-on');
              const offCell = cells.find(c => !c.classList.contains('is-on'));
              const deck = root.querySelector('.clock-card');
              const ov = root.querySelector('.page-overlay');
              return {
                vw: window.innerWidth, vh: window.innerHeight,
                sw: document.documentElement.scrollWidth,
                themeChips: root.querySelectorAll('.theme-chip').length,
                themeRow: !!root.querySelector('.theme-row'),
                labels: Array.from(root.querySelectorAll('.flabel')).map(x => x.textContent.trim()),
                chips: root.querySelectorAll('.chip').length,
                textarea: root.querySelectorAll('textarea, .ob-input').length,
                inputs: root.querySelectorAll('.ob input, .ob textarea').length,
                h1: root.querySelector('h1') && root.querySelector('h1').textContent.trim(),
                lead: root.querySelector('.lead') && root.querySelector('.lead').textContent.trim(),
                ampm: root.querySelector('.clock-ampm') && root.querySelector('.clock-ampm').textContent.trim(),
                time: root.querySelector('.clock-time') && root.querySelector('.clock-time').textContent.trim(),
                timeFont: root.querySelector('.clock-time') && getComputedStyle(root.querySelector('.clock-time')).fontSize,
                timeWeight: root.querySelector('.clock-time') && getComputedStyle(root.querySelector('.clock-time')).fontWeight,
                sub: root.querySelector('.clock-sub') && root.querySelector('.clock-sub').textContent.trim(),
                steps: Array.from(root.querySelectorAll('.clock-step')).map(b => b.textContent.trim()),
                stepDisabled: Array.from(root.querySelectorAll('.clock-step')).map(b => b.disabled),
                stepRects: Array.from(root.querySelectorAll('.clock-step')).map(rect),
                faceRect: root.querySelector('.clock-face') && rect(root.querySelector('.clock-face')),
                cells: cells.map(c => c.textContent.trim()),
                cellRects: rects,
                cols: gs && gs.gridTemplateColumns,
                gap: gs && gs.gap,
                on: onCell && onCell.textContent.trim(),
                onPressed: onCell && onCell.getAttribute('aria-pressed'),
                offPressed: offCell && offCell.getAttribute('aria-pressed'),
                onBg: onCell && getComputedStyle(onCell).backgroundColor,
                offBg: offCell && getComputedStyle(offCell).backgroundColor,
                onColor: onCell && getComputedStyle(onCell).color,
                onBorder: onCell && getComputedStyle(onCell).borderTopColor,
                cardBg: deck && getComputedStyle(deck).backgroundColor,
                sage: document.documentElement.style.getPropertyValue('--sage').trim(),
                btns: Array.from(root.querySelectorAll('.ob .btn')).map(b => b.textContent.trim()),
                fine: root.querySelectorAll('.ob .fine').length,
                txt: txt,
                scroll: ov ? [ov.scrollHeight, ov.clientHeight] : null,
                topBtns: Array.from(root.querySelectorAll('.ob-step-btn')).filter(b => !b.hidden).map(b => b.textContent.trim()),
                headerBtns: Array.from(document.querySelectorAll('.topbar .top-actions > *')).map(b => (b.getAttribute('data-action') || '') + ':' + (b.getAttribute('aria-label') || b.textContent.trim())),
                coachPill: document.querySelectorAll('.coach-pill, [data-action="openCoach"]').length,
                headerTxt: document.querySelector('.topbar') ? document.querySelector('.topbar').textContent.replace(/\\s+/g, ' ').trim() : ''
              };
            }""")
            check("360×780 뷰포트", info["vw"] == 360 and info["vh"] == 780, f'{info["vw"]}×{info["vh"]}')
            check("1/3 색 라벨·색상 선택 칩 없음", info["themeChips"] == 0 and not info["themeRow"] and "색" not in info["labels"], info["labels"])
            check("1/3 메모장 입력칸·칩 없음 (textarea 0 · .chip 0 · input 0)", info["textarea"] == 0 and info["chips"] == 0 and info["inputs"] == 0, [info["textarea"], info["chips"], info["inputs"]])
            check("1/3 제목/부제", info["h1"] == "몇 시에 일어나고 싶나요?" and info["lead"] == "목표 시각 50분 전부터 10분씩 당겨 드려요.", [info["h1"], info["lead"]])
            check("1/3 큰 시계 기본값 '오전' · '6:00' (56px 얇은 글씨)", info["ampm"] == "오전" and info["time"] == "6:00" and info["timeFont"] == "56px" and info["timeWeight"] == "300", [info["ampm"], info["time"], info["timeFont"], info["timeWeight"]])
            check("1/3 시계 아래 '시작 6:50 → 목표 6:00' (store.js 6단계 사다리와 일치)", info["sub"] == "시작 6:50 → 목표 6:00", info["sub"])
            check("1/3 좌우 -10분 · +10분 미세 조정 버튼 (시계 양옆)", info["steps"] == TIME_STEPS and info["stepDisabled"] == [False, False] and info["stepRects"][0]["x"] < info["faceRect"]["x"] and info["stepRects"][1]["x"] > info["faceRect"]["x"], [info["steps"], info["stepRects"], info["faceRect"]])
            check("1/3 3×2 시간 그리드 6개 (5:30 · 6:00 · 6:30 / 7:00 · 7:30 · 8:00)", info["cells"] == TIME_CELLS, info["cells"])
            rc = info["cellRects"]
            same_w = len({x["w"] for x in rc}) == 1
            row1 = [x["y"] for x in rc[:3]]; row2 = [x["y"] for x in rc[3:]]
            g10 = abs((rc[1]["x"] - (rc[0]["x"] + rc[0]["w"])) - 10) <= 1 and abs((rc[2]["x"] - (rc[1]["x"] + rc[1]["w"])) - 10) <= 1
            aligned = all(abs(rc[i]["x"] - rc[i + 3]["x"]) <= 1 for i in range(3))
            check("1/3 그리드 3×2 대칭 (같은 너비 · 두 줄 y 같음 · gap 10px · 좌우 정렬)", same_w and len(set(row1)) == 1 and len(set(row2)) == 1 and row2[0] > row1[0] and g10 and aligned, rc)
            check("1/3 그리드 3열 (repeat(3, 1fr) · gap 10px)", len(info["cols"].split()) == 3 and "10px" in info["gap"], [info["cols"], info["gap"]])
            check("1/3 기본 선택값 6:00 세이지 강조 (배경·진한 글씨·aria-pressed)", info["on"] == "6:00" and info["onPressed"] == "true" and info["offPressed"] == "false" and info["onBg"] == SAGE and info["onColor"] == "rgb(248, 246, 239)" and info["onBorder"] == SAGE_DEEP and info["offBg"] == "rgb(255, 255, 255)", [info["on"], info["onBg"], info["onColor"], info["onBorder"], info["offBg"]])
            check("색 세이지 그린 고정", info["sage"] == "#3E6B45", info["sage"])
            check("1/3 가로 넘침 없음", info["sw"] <= 360, info["sw"])
            check("1/3 360×780 스크롤 없음 한 화면", info["scroll"] and info["scroll"][0] <= info["scroll"][1], info["scroll"])
            check("1/3 큰 버튼 하나가 '다음' (✨ 다시 설계·✨ Gemini AI 설계 없음)", info["btns"] == ["다음"] and "다시 설계" not in info["txt"] and "Gemini AI 설계" not in info["txt"], info["btns"])
            check("1/3 '설계된 내용은…' 안내 문구 없음", info["fine"] == 0 and "설계된 내용" not in info["txt"] and "고칠 수 있어요" not in info["txt"], [info["fine"], info["txt"][-40:]])
            check("1/3 상단 우측 '다음' 숨김 (아래 큰 '다음'과 중복 제거)", info["topBtns"] == [], info["topBtns"])
            check("헤더 '✨ 코치' 버튼 제거 — 오른쪽 설정(해) 아이콘만", info["headerBtns"] == ["openSettings:설정"] and info["coachPill"] == 0 and "코치" not in info["headerTxt"], [info["headerBtns"], info["coachPill"], info["headerTxt"]])
            shot(page, "01-onboarding-1.png")

            def clock_state():
              return page.evaluate("""() => ({ampm: document.querySelector('.clock-ampm').textContent.trim(), time: document.getElementById('obClockTime').textContent.trim(), sub: document.getElementById('obClockSub').textContent.trim(), on: Array.from(document.querySelectorAll('.time-cell.is-on')).map(c => c.textContent.trim()), pressed: Array.from(document.querySelectorAll('.time-cell[aria-pressed="true"]')).map(c => c.textContent.trim()), dis: Array.from(document.querySelectorAll('.clock-step')).map(b => b.disabled), sw: document.documentElement.scrollWidth})""")

            page.locator(".time-cell", has_text="7:00").first.click()
            page.wait_for_timeout(150)
            c700 = clock_state()
            check("1/3 '7:00' 누르기 → 시계 7:00 · 시작 7:50 → 목표 7:00 · 7:00 선택 강조", c700["time"] == "7:00" and c700["ampm"] == "오전" and c700["sub"] == "시작 7:50 → 목표 7:00" and c700["on"] == ["7:00"] and c700["pressed"] == ["7:00"], c700)
            shot(page, "01b-step1-700.png")
            page.locator(".clock-step", has_text="-10분").click()
            page.wait_for_timeout(150)
            c650 = clock_state()
            check("1/3 '-10분' → 6:50 · 시작 7:40 → 목표 6:50 · 그리드 강조 없음", c650["time"] == "6:50" and c650["sub"] == "시작 7:40 → 목표 6:50" and c650["on"] == [], c650)
            page.locator(".clock-step", has_text="+10분").click()
            page.wait_for_timeout(150)
            c700b = clock_state()
            check("1/3 '+10분' → 7:00 복귀 · 7:00 다시 강조", c700b["time"] == "7:00" and c700b["sub"] == "시작 7:50 → 목표 7:00" and c700b["on"] == ["7:00"], c700b)
            page.locator(".time-cell", has_text="5:30").first.click()
            page.wait_for_timeout(150)
            c530 = clock_state()
            check("1/3 '5:30' 누르기 → 시계 5:30 · 시작 6:20 → 목표 5:30", c530["time"] == "5:30" and c530["sub"] == "시작 6:20 → 목표 5:30" and c530["on"] == ["5:30"], c530)
            for _ in range(9):
              page.locator(".clock-step", has_text="-10분").click()
              page.wait_for_timeout(40)
            cmin = clock_state()
            check("1/3 '-10분' 하한 4:00 · 시작 4:50 → 목표 4:00 · -10분 버튼 잠김", cmin["time"] == "4:00" and cmin["sub"] == "시작 4:50 → 목표 4:00" and cmin["on"] == [] and cmin["dis"] == [True, False], cmin)
            shot(page, "01c-step1-min.png")
            page.locator(".clock-step", has_text="+10분").click()
            page.wait_for_timeout(100)
            cmin2 = clock_state()
            check("1/3 하한에서 +10분 → 4:10 · -10분 다시 풀림", cmin2["time"] == "4:10" and cmin2["dis"] == [False, False], cmin2)
            page.locator(".time-cell", has_text="8:00").first.click()
            page.wait_for_timeout(100)
            for _ in range(18):
              page.locator(".clock-step", has_text="+10분").click()
              page.wait_for_timeout(30)
            cmax = clock_state()
            check("1/3 '+10분' 상한 11:00 · 시작 11:50 → 목표 11:00 · +10분 버튼 잠김", cmax["time"] == "11:00" and cmax["sub"] == "시작 11:50 → 목표 11:00" and cmax["dis"] == [False, True], cmax)
            page.locator(".time-cell", has_text="6:00").first.click()
            page.wait_for_timeout(150)
            c600 = clock_state()
            check("1/3 '6:00' 누르기 → 시계 6:00 · 시작 6:50 → 목표 6:00 · 6:00 강조", c600["time"] == "6:00" and c600["sub"] == "시작 6:50 → 목표 6:00" and c600["on"] == ["6:00"] and c600["dis"] == [False, False], c600)

            # ---------- 2. 온보딩 2/3 ----------
            ai_calls = []
            page.on("request", lambda r: ai_calls.append(r.url) if "/functions/v1/" in r.url else None)
            t0 = time.time()
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=3000)
            elapsed_ms = int((time.time() - t0) * 1000)
            s2 = page.evaluate("""() => {
              const root = document.getElementById('overlayRoot');
              const txt = root.textContent.replace(/\\s+/g, ' ').trim();
              const card = root.querySelector('.rule2-wake');
              return {
                lead: root.querySelector('.lead') && root.querySelector('.lead').textContent.trim(),
                stepMeta: root.querySelector('.ob-step-meta') && root.querySelector('.ob-step-meta').textContent.trim(),
                prevBtn: !!Array.from(root.querySelectorAll('.ob-step-btn')).find(b => b.textContent.trim() === '이전' && !b.hidden),
                nextBtn: !!Array.from(root.querySelectorAll('.ob-step-btn')).find(b => b.textContent.trim() === '다음' && !b.hidden),
                stageCard: root.querySelectorAll('.stage-card').length,
                stagePath: root.querySelectorAll('.stage-path').length,
                inputs: root.querySelectorAll('.ob input, .ob textarea').length,
                rule2Head: root.querySelectorAll('.rule2-head').length,
                rule2Badge: root.querySelectorAll('.rule2-badge').length,
                rule5Title: root.querySelectorAll('.rule5-title').length,
                hint: root.querySelectorAll('.rule2-hint').length,
                deg: root.querySelectorAll('.rule5-deg').length,
                hasRule2Text: txt.includes('2분 규칙') || txt.includes('새로운 습관을 시작할 때'),
                hasExampleTitle: txt.includes('일찍 일어난다'),
                hasFieldWords: txt.includes('언제 · 어디서') || txt.includes('어떤 행동') || txt.includes('적어보세요'),
                hasOldHint: txt.includes('지금 정하는 1단계가 첫 단계') || txt.includes('작은 시작이') || txt.includes('이어져요'),
                hasDegWords: ['무척 쉬움', '무척 어려움', '조금 어려움', '어려움', '쉬움', '중간'].some(w => txt.includes(w)),
                hasLongAct: txt.includes('알람에 거실 나와'),
                flowCount: root.querySelectorAll('.wake-flow').length,
                steps: Array.from(root.querySelectorAll('.rule5-step')).map(li => (li.querySelector('.rule5-lv').textContent.trim() + ' ' + li.querySelector('.rule5-text').textContent.trim()).replace(/\\s+/g, ' ').trim()),
                cardText: card ? card.textContent.replace(/\\s+/g, ' ').trim() : '',
                txt: txt,
                rule5Box: root.querySelectorAll('.rule2-wake .rule5').length,
                sw: document.documentElement.scrollWidth,
                pageH: root.querySelector('.page-overlay') && root.querySelector('.page-overlay').scrollHeight,
                clientH: root.querySelector('.page-overlay') && root.querySelector('.page-overlay').clientHeight
              };
            }""")
            check("2/3 리드 '5일마다 10분씩 앞당겨요.'", s2["lead"] == "5일마다 10분씩 앞당겨요.", s2["lead"])
            check("2/3 네비 이전 · 2 / 3 · 다음", s2["stepMeta"] == "2 / 3" and s2["prevBtn"] and s2["nextBtn"], s2["stepMeta"])
            check("2/3 큰 '다음' 누르면 AI 호출 없이 즉시 이동 (1초 안 · functions 호출 0)", elapsed_ms < 1000 and len(ai_calls) == 0, [elapsed_ms, ai_calls])
            check("2/3 1단계 카드·입력칸 없음", s2["stageCard"] == 0 and s2["stagePath"] == 0 and s2["inputs"] == 0, [s2["stageCard"], s2["stagePath"], s2["inputs"]])
            check("2/3 '2분 규칙' 줄 없음", s2["rule2Head"] == 0 and s2["rule2Badge"] == 0 and not s2["hasRule2Text"], [s2["rule2Head"], s2["hasRule2Text"]])
            check("2/3 '예시 일찍 일어난다' 줄 없음", s2["rule5Title"] == 0 and not s2["hasExampleTitle"], [s2["rule5Title"], s2["hasExampleTitle"]])
            check("2/3 언제·어디서·행동 안내 없음", not s2["hasFieldWords"])
            check("2/3 안내 2줄('지금 정하는 1단계가…') 삭제", s2["hint"] == 0 and not s2["hasOldHint"], [s2["hint"], s2["hasOldHint"]])
            check("2/3 난이도 텍스트 전부 삭제 (무척 쉬움~무척 어려움)", s2["deg"] == 0 and not s2["hasDegWords"], [s2["deg"], s2["hasDegWords"]])
            check("2/3 '알람 → 거실 → 물 한 잔 마시고 기상' 줄 제거 (리드 한 줄만)", s2["flowCount"] == 0 and "알람 → 거실" not in s2["txt"] and "물 한 잔 마시고 기상" not in s2["txt"], [s2["flowCount"], s2["txt"][:90]])
            check("2/3 반복 긴 행동 문구('…알람에 거실 나와…') 없음", not s2["hasLongAct"] and "알람에 거실 나와" not in s2["cardText"], s2["cardText"][:80])
            exp_steps = ["1단계 6시 50분 기상", "2단계 6시 40분 기상", "3단계 6시 30분 기상", "4단계 6시 20분 기상", "5단계 6시 10분 기상", "6단계 6시 기상"]
            check("2/3 6단계 표 '1단계 6시 50분 기상' ~ '6단계 6시 기상'", s2["steps"] == exp_steps, s2["steps"])
            check("2/3 6단계 표에 콜론(6:50) 표기 없음", ":" not in s2["cardText"], s2["cardText"][:80])
            rd = page.evaluate("""() => {
              const r = document.querySelector('.road66');
              if (!r) return null;
              return {
                title: r.querySelector('.road66-title').textContent.trim(),
                sum: r.querySelector('.road66-sum').textContent.trim(),
                names: Array.from(r.querySelectorAll('.road66-name')).map(x => x.textContent.trim()),
                ranges: r.querySelectorAll('.road66-range').length,
                descs: Array.from(r.querySelectorAll('.road66-desc')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
                cells: Array.from(r.querySelectorAll('.road66-cell')).map(c => [c.querySelector('.road66-lv').textContent.trim(), c.querySelector('.road66-day').textContent.trim(), c.querySelector('.road66-time').textContent.trim()]),
                goalCell: r.querySelectorAll('.road66-cell.is-goal').length,
                steps: r.querySelectorAll('.road66-step').length,
                marks: Array.from(r.querySelectorAll('.road66-mark')).map(m => m.textContent.trim()),
                markBg: Array.from(r.querySelectorAll('.road66-mark')).map(m => getComputedStyle(m).backgroundColor),
                markRadius: Array.from(r.querySelectorAll('.road66-mark')).map(m => getComputedStyle(m).borderRadius),
                markW: Array.from(r.querySelectorAll('.road66-mark')).map(m => Math.round(m.getBoundingClientRect().width)),
                markCx: Array.from(r.querySelectorAll('.road66-mark')).map(m => { const b = m.getBoundingClientRect(); return Math.round(b.left + b.width / 2); }),
                stepBorder: Array.from(r.querySelectorAll('.road66-step')).map(li => getComputedStyle(li).borderTopWidth),
                stepBg: Array.from(r.querySelectorAll('.road66-step')).map(li => getComputedStyle(li).backgroundColor),
                lineW: Array.from(r.querySelectorAll('.road66-step')).map(li => getComputedStyle(li, '::before').width),
                lineContent: Array.from(r.querySelectorAll('.road66-step')).map(li => getComputedStyle(li, '::before').content),
                cellBg: Array.from(r.querySelectorAll('.road66-cell')).map(c => getComputedStyle(c).backgroundColor),
                nameX: Array.from(r.querySelectorAll('.road66-name')).map(n => Math.round(n.getBoundingClientRect().left)),
                oldBoxes: r.querySelectorAll('.road66-no, .road66-top, .road66-range').length,
                lastMarkBottom: (() => { const ms = r.querySelectorAll('.road66-mark'); if (!ms.length) return null; const rr = r.getBoundingClientRect(); const b = ms[ms.length - 1].getBoundingClientRect(); return Math.round(rr.bottom - (b.top + b.height / 2)); })(),
                txt: r.textContent.replace(/\\s+/g, ' ').trim(),
                sw: document.documentElement.scrollWidth,
                overlayScroll: (() => { const o = document.querySelector('.page-overlay'); return [o.scrollHeight, o.clientHeight]; })()
              };
            }""")
            check("2/3 66일 완성 흐름 카드 제목", rd and rd["title"] == "66일 완성 흐름" and rd["sum"] == "6 + 30 + 30 = 66일", rd and [rd["title"], rd["sum"]])
            check("2/3 66일 3묶음 이름", rd and rd["names"] == ["앞 6일 · 적응기", "가운데 30일 · 10분씩 당기기", "마지막 30일 · 정착기"], rd and rd["names"])
            check("2/3 66일 섹션 날짜 라벨(1~6일차·7~36일차·37~66일차) 삭제", rd and rd["ranges"] == 0 and "1~6일차" not in rd["txt"] and "7~36일차" not in rd["txt"] and "37~66일차" not in rd["txt"], rd and rd["txt"][:120])
            check("2/3 ① '6:50 기상 (동작 익히기)' · ③ '6:00 기상 (습관 완성)'", rd and rd["descs"] == ["6:50 기상 (동작 익히기)", "6:00 기상 (습관 완성)"], rd and rd["descs"])
            exp_cells = [["1단계", "7~11일차", "6:50"], ["2단계", "12~16일차", "6:40"], ["3단계", "17~21일차", "6:30"], ["4단계", "22~26일차", "6:20"], ["5단계", "27~31일차", "6:10"], ["6단계", "32~36일차", "6:00 도착"]]
            check("2/3 ② 가운데 30일 6단계·일차·시각", rd and rd["cells"] == exp_cells and rd["goalCell"] == 1, rd and rd["cells"])
            check("2/3 66일 카드 포함 한 화면 · 가로 넘침 없음", rd and rd["overlayScroll"][0] <= rd["overlayScroll"][1] and rd["sw"] <= 360, rd and [rd["overlayScroll"], rd["sw"]])
            check("2/3 66일 카드 = 세로 타임라인 (둥근 박스 3개 → 마커 3개·박스 테두리 0·배경 투명)", rd and rd["steps"] == 3 and rd["marks"] == ["1", "2", "3"] and rd["oldBoxes"] == 0 and rd["stepBorder"] == ["0px", "0px", "0px"] and rd["stepBg"] == ["rgba(0, 0, 0, 0)"] * 3, rd and [rd["steps"], rd["marks"], rd["oldBoxes"], rd["stepBorder"], rd["stepBg"]])
            check("2/3 타임라인 마커 = 18px 동그라미 (세이지 → 진한 초록 → 앰버 골드)", rd and rd["markW"] == [18, 18, 18] and rd["markRadius"] == ["50%", "50%", "50%"] and rd["markBg"] == [SAGE, SAGE_DEEP, AMBER], rd and [rd["markW"], rd["markBg"]])
            check("2/3 타임라인 세로 수직선 2px (마커 3개 한 줄 정렬)", rd and rd["lineW"] == ["2px", "2px", "2px"] and all(c != "none" for c in rd["lineContent"]) and len(set(rd["markCx"])) == 1 and rd["lastMarkBottom"] is not None and rd["lastMarkBottom"] > 0, rd and [rd["lineW"], rd["markCx"], rd["lastMarkBottom"]])
            check("2/3 타임라인 6단계 미니 목록 = 박스·배경 없이 2열 정렬", rd and rd["cellBg"] == ["rgba(0, 0, 0, 0)"] * 6 and len(set(rd["nameX"])) == 1 and len(rd["nameX"]) == 3, rd and [rd["cellBg"][:2], rd["nameX"]])
            check("2/3 가로 넘침 없음", s2["sw"] <= 360, s2["sw"])
            shot(page, "02-onboarding-2.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)


            # ---------- 3. 온보딩 3/3 ----------
            s3 = page.evaluate("""() => {
              const ob = document.querySelector('.ob');
              const root = document.getElementById('overlayRoot');
              const txt = ob.textContent.replace(/\\s+/g, ' ').trim();
              const rect = e => { if (!e) return null; const r = e.getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right)}; };
              const cards = Array.from(ob.querySelectorAll('.t3-card'));
              const titles = Array.from(ob.querySelectorAll('.t3-title'));
              const ts = titles.map(t => getComputedStyle(t));
              const cs = cards.map(c => getComputedStyle(c));
              const env = ob.querySelector('.t3-card.env-block');
              const pur = ob.querySelector('.t3-card.wake-purpose');
              const btn = ob.querySelector('.ob .btn-game');
              const ov = root.querySelector('.page-overlay');
              return {
                h1: ob.querySelector('.ob-h1-one') && ob.querySelector('.ob-h1-one').textContent,
                bed: document.getElementById('fWakeBed').value,
                wk7: document.querySelector('.wk-7h') && document.querySelector('.wk-7h').textContent,
                weekend: document.getElementById('fWakeWeekend').checked,
                envBox: env && env.querySelectorAll('.env-item').length,
                envAdd: env && env.querySelector('.env-add') && env.querySelector('.env-add').textContent.trim(),
                envCb: env && env.querySelector('#envCb0') ? env.querySelector('#envCb0').checked : null,
                cardCount: cards.length,
                cardCls: cards.map(c => c.className),
                cardRadius: cs.map(c => c.borderRadius),
                cardBg: cs.map(c => c.backgroundColor),
                cardBorder: cs.map(c => c.borderTopWidth + ' ' + c.borderTopColor),
                titles: titles.map(t => t.textContent.trim()),
                titleFont: ts.map(t => t.fontSize + '/' + t.fontWeight),
                titleColor: ts.map(t => t.color),
                kids: env ? Array.from(env.children).map(e => (e.className || e.tagName).replace('t3-title ', '').replace('fhint ', '')) : [],
                envRect: rect(env), purRect: rect(pur),
                headRect: rect(ob.querySelector('.env-head-title')),
                guideRect: rect(ob.querySelector('.env-guide')),
                bedRect: rect(document.getElementById('fWakeBed')),
                weekRect: rect(document.getElementById('fWakeWeekend')),
                listRect: rect(ob.querySelector('.env-list')),
                addRect: rect(ob.querySelector('.env-add')),
                purTitleRect: rect(ob.querySelector('.wake-purpose-title')),
                purInputRect: rect(document.getElementById('fWakePurpose')),
                purposePh: document.getElementById('fWakePurpose').placeholder,
                purposeVal: document.getElementById('fWakePurpose').value,
                lead: ob.querySelectorAll('.lead').length,
                guide: ob.querySelector('.env-guide') && ob.querySelector('.env-guide').textContent.trim(),
                fGoal: ob.querySelectorAll('#fGoal').length,
                finalWords: (txt.match(/최종 목표/g) || []).length,
                hasOldGuide: txt.includes('어떤 습관을 삶의 큰 부분으로'),
                hasOldLead: txt.includes('최소 성공 기준 (1단계)은') || txt.includes('환경 세팅과 최종 목표만 정하면 돼요'),
                btn: btn && btn.textContent.trim(),
                btnRect: rect(btn),
                scroll: [ov.scrollHeight, ov.clientHeight],
                txt: txt,
                sw: document.documentElement.scrollWidth
              };
            }""")
            check("3/3 큰 제목 '환경과 보상을 정해요'", s3["h1"] == "환경과 보상을 정해요", s3["h1"])
            check("3/3 제목 아래 2줄 안내 삭제 (최소 성공 기준… / 환경 세팅과 최종 목표만…)", s3["lead"] == 0 and not s3["hasOldLead"], [s3["lead"], s3["hasOldLead"]])
            check("3/3 둥근 카드 2장 (환경 세팅 / 일어나서 하고 싶은 일 (즉시적 보상)) · 둥근 모서리·카드 배경", s3["cardCount"] == 2 and "env-block" in s3["cardCls"][0] and "wake-purpose" in s3["cardCls"][1] and s3["cardRadius"] == ["18px", "18px"] and s3["cardBg"] == ["rgb(252, 254, 250)"] * 2 and all(b.startswith("1px") for b in s3["cardBorder"]), [s3["cardCls"], s3["cardRadius"], s3["cardBg"], s3["cardBorder"]])
            check("3/3 두 석션 제목 같은 크기·굵기·색 (15px/800, 진한 세이지)", s3["titles"] == ["환경 세팅", "일어나서 하고 싶은 일 (즉시적 보상)"] and s3["titleFont"] == ["15px/800", "15px/800"] and s3["titleColor"][0] == s3["titleColor"][1], [s3["titles"], s3["titleFont"], s3["titleColor"]])
            check("3/3 환경 세팅 카드 안 순서: 제목 → 한 줄 설명 → 취침 → 주말 → 체크리스트 → + 추가", s3["kids"] == ["env-head-title", "env-guide", "wake-sleep-rows", "env-list", "env-add"], s3["kids"])
            check("3/3 환경 세팅 한 줄 설명 '의지보다 환경! 전날 밤 신호를 미리 만들어 둬요.'", s3["guide"] == "의지보다 환경! 전날 밤 신호를 미리 만들어 둬요." and not s3["hasOldGuide"], s3["guide"])
            check("3/3 취침·주말·체크리스트·+추가 모두 환경 세팅 카드 안 (위→아래 순서)", s3["bedRect"]["top"] < s3["weekRect"]["top"] < s3["listRect"]["top"] < s3["addRect"]["top"] and s3["bedRect"]["bottom"] <= s3["envRect"]["bottom"] and s3["addRect"]["bottom"] <= s3["envRect"]["bottom"] and s3["envBox"] == 1 and s3["envCb"] is True and s3["envAdd"] == "+ 추가", [s3["bedRect"], s3["weekRect"], s3["listRect"], s3["addRect"], s3["envRect"]])
            check("3/3 '일어나서 하고 싶은 일 (즉시적 보상)' 카드 안 입력칸 (placeholder 조용히 커피 한 잔)", s3["purTitleRect"]["top"] > s3["envRect"]["bottom"] and s3["purInputRect"]["top"] > s3["purTitleRect"]["bottom"] and s3["purInputRect"]["bottom"] <= s3["purRect"]["bottom"] and s3["purposePh"] == "조용히 커피 한 잔" and s3["purposeVal"] == "", [s3["purTitleRect"], s3["purInputRect"], s3["purRect"], s3["purposePh"]])
            check("3/3 맨 아래 '최종 목표' 블록 삭제 (입력칸 0 · '최종 목표' 문구 0)", s3["fGoal"] == 0 and s3["finalWords"] == 0 and "이 코스의 끝에서 도달할 목표" not in s3["txt"], [s3["fGoal"], s3["finalWords"]])
            check("3/3 목표 취침 자동 23:50 (6:50 - 7시간)", s3["bed"] == "23:50" and "7시간 수면" in (s3["wk7"] or ""), s3["bed"])
            check("3/3 주말에도 비슷하게 일어나기 기본 켜짐", s3["weekend"] is True)
            check("3/3 🌱 습관 시작! 버튼 360×780 한 화면에 보임", s3["btn"] == "🌱 습관 시작!" and s3["btnRect"] and s3["btnRect"]["bottom"] <= 780 and s3["scroll"][0] <= s3["scroll"][1], [s3["btn"], s3["btnRect"], s3["scroll"]])
            check("3/3 가로 넘침 없음", s3["sw"] <= 360, s3["sw"])
            page.fill("#fWakePurpose", "조용히 커피 한 잔")
            shot(page, "03-onboarding-3.png")
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")

            # ---------- 4. 오늘 화면 (초미니멀 · 360×780 한 화면) ----------
            page.wait_for_timeout(400)
            t = page.evaluate("""() => {
              const h = TM.active();
              const q = document.getElementById('questCard');
              const Q = s => q.querySelector(s);
              const rect = e => { if (!e) return null; const r = e.getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right), h: Math.round(r.height)}; };
              const btn = Q('.actions .btn-primary');
              const tree = Q('.quest-tree');
              const svg = Q('.qt-svg');
              return {
                top: Q('.date-label') && Q('.date-label').textContent.trim(),
                dateLabel: q.querySelectorAll('.date-label, .qt-sep').length,
                topTxt: Q('.quest-top') && Q('.quest-top').textContent.replace(/\\s+/g, ' ').trim(),
                edit: Q('.quest-edit') && Q('.quest-edit').textContent.trim(),
                hero: Q('.today-hero') && Q('.today-hero').textContent.trim(),
                sub: Q('.today-hero-sub') && Q('.today-hero-sub').textContent.trim(),
                heroFont: Q('.today-hero') && getComputedStyle(Q('.today-hero')).fontSize,
                heroWeight: Q('.today-hero') && getComputedStyle(Q('.today-hero')).fontWeight,
                heroColor: Q('.today-hero') && getComputedStyle(Q('.today-hero')).color,
                heroLS: Q('.today-hero') && getComputedStyle(Q('.today-hero')).letterSpacing,
                heroFvn: Q('.today-hero') && getComputedStyle(Q('.today-hero')).fontVariantNumeric,
                levelPill: Q('.today-level') && Q('.today-level').textContent.trim(),
                levelPillFont: Q('.today-level') && getComputedStyle(Q('.today-level')).fontSize,
                levelPillColor: Q('.today-level') && getComputedStyle(Q('.today-level')).color,
                levelPillBg: Q('.today-level') && getComputedStyle(Q('.today-level')).backgroundColor,
                levelPillRadius: Q('.today-level') && getComputedStyle(Q('.today-level')).borderRadius,
                subColor: Q('.today-hero-sub') && getComputedStyle(Q('.today-hero-sub')).color,
                subFont: Q('.today-hero-sub') && getComputedStyle(Q('.today-hero-sub')).fontSize,
                subNumColor: Q('.today-hero-sub b') && getComputedStyle(Q('.today-hero-sub b')).color,
                headOrder: Array.from(q.querySelectorAll('.today-head > *')).map(e => e.className.split(' ')[0] || e.tagName),
                identity: q.querySelectorAll('.identity').length,
                missionBox: q.querySelectorAll('.today-mission-box').length,
                skipWarn: q.querySelectorAll('.skip-warn').length,
                ladder: q.querySelectorAll('.ladder').length,
                motto: q.querySelectorAll('.growth-motto').length,
                guide: q.querySelectorAll('.growth-guide').length,
                notes: q.querySelectorAll('.wake-notes').length,
                tree: !!tree, treeH: tree ? Math.round(tree.getBoundingClientRect().height) : null,
                svgRect: rect(svg),
                treeBase: Q('.qt-base') && Q('.qt-base').getAttribute('src'),
                wcSegs: q.querySelectorAll('.wc-bar .wc-seg').length,
                wcAria: Q('.wake-course') && Q('.wake-course').getAttribute('aria-label'),
                wcCount: Q('.wc-count') && Q('.wc-count').textContent.replace(/\\s+/g, ' ').trim(),
                wcLabels: Array.from(q.querySelectorAll('.wc-seg-l')).map(b => b.textContent.trim()),
                wcBarH: Q('.wc-bar') && Math.round(Q('.wc-bar').getBoundingClientRect().height),
                wcBarW: Q('.wc-bar') && Math.round(Q('.wc-bar').getBoundingClientRect().width),
                wcSegW: Array.from(q.querySelectorAll('.wc-seg')).map(s => Math.round(s.getBoundingClientRect().width)),
                wcSegMinW: Q('.wc-seg') && getComputedStyle(Q('.wc-seg')).minWidth,
                wcSegBg: Array.from(q.querySelectorAll('.wc-seg')).map(s => getComputedStyle(s).backgroundColor),
                wcFillW: Array.from(q.querySelectorAll('.wc-seg i')).map(i => Math.round(i.getBoundingClientRect().width)),
                wcRadius: Q('.wc-seg') && getComputedStyle(Q('.wc-seg')).borderRadius,
                wcNow: Array.from(q.querySelectorAll('.wc-seg')).map(s => s.classList.contains('is-done') ? 'done' : (s.classList.contains('is-now') ? 'now' : '')),
                wcCountRect: rect(Q('.wc-count')), wcBarRect: rect(Q('.wc-bar')),
                wcOldLine: q.querySelectorAll('.wc-line, .wc-phases, .wc-today, .wc-labels').length,
                wcLblColors: Array.from(q.querySelectorAll('.wc-seg-l')).map(b => getComputedStyle(b).color),
                envOpen: !!Q('.env-card.is-open'), envExpanded: Q('.env-head') && Q('.env-head').getAttribute('aria-expanded'),
                envHead: Q('.env-head') && Q('.env-head').textContent.replace(/\\s+/g, ' ').trim(),
                mainBtn: btn && btn.textContent.trim(), mainAct: btn && btn.getAttribute('data-action'),
                btnRect: rect(btn),
                links: Array.from(q.querySelectorAll('.quest-link')).map(x => [x.textContent.trim(), x.getAttribute('data-action')]),
                btnRow: q.querySelectorAll('.btn-row').length,
                oldActions: q.querySelectorAll('[data-action="recordPartial"],[data-action="recordRest"],[data-action="recordMissed"]').length,
                tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top),
                docH: document.documentElement.scrollHeight, innerH: innerHeight,
                cardBottom: Math.round(q.getBoundingClientRect().bottom),
                purpose: h.wakePurpose, bed: TM.wakeBedOf(h), weekend: h.wakeWeekend, theme: h.theme,
                whens: h.levels.map(l => l.when),
                lvAct: h.levels.map(l => l.action),
                lvWhen: h.levels.map(l => l.when),
                lvWhere: h.levels.map(l => l.where),
                lvReward: h.levels.map(l => l.reward),
                lvLocked: h.levels.map(l => !!l.locked),
                lvAmount: h.levels.map(l => l.amount),
                clock: TM.wakeLevelTime(h),
                sw: document.documentElement.scrollWidth
              };
            }""")
            check("오늘 상단 · '성공 N일째' 삭제 · '수정' 링크만", t["dateLabel"] == 0 and t["top"] is None and t["topTxt"] == "수정" and t["edit"] == "수정", [t["dateLabel"], t["top"], t["topTxt"], t["edit"]])
            check("오늘 상단 시계 타이포 · '1단계' 알약(세이지) → 큰 '6:50'(40px·600·#1F4A2D·자간 -.03em) → '오늘 밤 취침 23:50'", t["headOrder"] == ["today-level", "today-hero", "today-hero-sub"] and t["levelPill"] == "1단계" and t["levelPillFont"] == "11.5px" and t["levelPillColor"] == SAGE and t["levelPillBg"] == "rgb(225, 238, 220)" and t["levelPillRadius"] == "999px" and t["hero"] == "6:50" and t["heroFont"] == "40px" and t["heroWeight"] == "600" and t["heroColor"] == "rgb(31, 74, 45)" and t["heroLS"] == "-1.2px" and "tabular-nums" in (t["heroFvn"] or "") and t["sub"] == "오늘 밤 취침 23:50" and t["subColor"] == "rgb(111, 122, 112)" and t["subFont"] == "12px" and t["subNumColor"] == "rgb(31, 74, 45)" and "기상" not in t["hero"], [t["headOrder"], t["levelPill"], t["hero"], t["heroFont"], t["heroWeight"], t["heroColor"], t["heroLS"], t["subColor"], t["subNumColor"]])
            check("오늘 카드 · 정체성 인용구 없음", t["identity"] == 0)
            check("오늘 카드 · 큰 행동 박스 없음", t["missionBox"] == 0)
            check("오늘 카드 · 두 번 거르기 경고 없음", t["skipWarn"] == 0)
            check("오늘 카드 · 습관 성장 단계 막대 없음", t["ladder"] == 0)
            check("오늘 카드 · 모토/긴 성장 코스 설명/wake 메모 없음", t["motto"] == 0 and t["guide"] == 0 and t["notes"] == 0, [t["motto"], t["guide"], t["notes"]])
            check("오늘 카드 · 나무 그림 중앙 · 크게", t["tree"] and t["treeH"] == 258 and t["treeBase"].endswith("seed.webp?v=20261222-44") and abs(t["svgRect"]["left"] + t["svgRect"]["right"] - 360) <= 1, [t["treeH"], t["treeBase"], t["svgRect"]])
            check("66일 진행 바 · 바 위 오른쪽 '0 / 66일' · 22px 둥근 막대 안 '6일/30일/30일' · 아래 라벨줄 없음", t["wcSegs"] == 3 and "6 + 30 + 30 = 66" in (t["wcAria"] or "") and t["wcCount"] == "0 / 66일" and t["wcLabels"] == ["6일", "30일", "30일"] and t["wcBarH"] == 22 and t["wcRadius"] == "999px" and t["wcSegMinW"] == "34px" and t["wcSegW"][0] >= 34 and t["wcSegW"][1] == t["wcSegW"][2] and t["wcNow"] == ["now", "", ""] and t["wcOldLine"] == 0 and abs(t["wcCountRect"]["right"] - t["wcBarRect"]["right"]) <= 2 and t["wcCountRect"]["bottom"] <= t["wcBarRect"]["top"], [t["wcCount"], t["wcLabels"], t["wcBarH"], t["wcSegW"], t["wcNow"], t["wcCountRect"], t["wcBarRect"]])
            check("환경 체크 · 기본 닫힘 한 줄", t["envOpen"] is False and t["envExpanded"] == "false" and t["envHead"] == "🌿환경 체크0/1", [t["envOpen"], t["envHead"]])
            check("오늘 메인 버튼 기상 완료 + 작은 기록 링크 하나", t["mainBtn"] == "기상 완료" and t["mainAct"] == "openWakeMission" and t["links"] == [["최소만 했어요 · 아쉽게 못 했어요", "openRecord"]] and t["btnRow"] == 0 and t["oldActions"] == 0, [t["mainBtn"], t["links"], t["btnRow"], t["oldActions"]])
            check("360×780 한 화면 · 스크롤 없음 (docH·카드 끝 ≤ 탭바 위)", t["docH"] <= 780 and t["innerH"] == 780 and t["cardBottom"] <= t["tabsTop"], [t["docH"], t["cardBottom"], t["tabsTop"]])
            check("기상 완료 버튼 탭바 위 완전히 보임", t["btnRect"] and t["btnRect"]["bottom"] <= t["tabsTop"] and t["btnRect"]["top"] >= 0, t["btnRect"])
            check("저장값 · 목적/취침/주말/세이지", t["purpose"] == "조용히 커피 한 잔" and t["bed"] == "23:50" and t["weekend"] is True and t["theme"] == "sage", [t["purpose"], t["bed"], t["theme"]])
            check("단계별 언제 6개 서로 다름", len(set(t["whens"])) == 6 and t["whens"][1] == "아침 6시 40분 알람이 울리면", t["whens"])
            exp_acts = ["6시 50분 알람에 거실 나와 물 한 잔 마시고 기상", "6시 40분 알람에 거실 나와 물 한 잔 마시고 기상", "6시 30분 알람에 거실 나와 물 한 잔 마시고 기상", "6시 20분 알람에 거실 나와 물 한 잔 마시고 기상", "6시 10분 알람에 거실 나와 물 한 잔 마시고 기상", "6시 알람에 거실 나와 물 한 잔 마시고 기상"]
            check("저장된 6단계 행동 = 기상 기본 베이스 6개 (2/3 표는 '○단계 ○시 ○분 기상'으로 간단히 표시)", t["lvAct"] == exp_acts, t["lvAct"])
            check("저장된 6단계 언제 = 기상 알람 시각", t["lvWhen"] == ["아침 6시 50분 알람이 울리면", "아침 6시 40분 알람이 울리면", "아침 6시 30분 알람이 울리면", "아침 6시 20분 알람이 울리면", "아침 6시 10분 알람이 울리면", "아침 6시 알람이 울리면"], t["lvWhen"])
            check("저장된 6단계 어디서 = 거실 정수기 앞에서", t["lvWhere"] == ["거실 정수기 앞에서"] * 6, t["lvWhere"])
            check("저장된 6단계 크기 2·5·10·15·20·30분 · 1단계만 열림 · 보상 빈칸", t["lvAmount"] == [2, 5, 10, 15, 20, 30] and t["lvLocked"] == [False, True, True, True, True, True] and all(r == "" for r in t["lvReward"]), [t["lvAmount"], t["lvLocked"], t["lvReward"]])
            check("오늘 화면 가로 넘침 없음", t["sw"] <= 360, t["sw"])
            shot(page, "04-today.png")
            # 환경 체크 펼치기 → 항목 1개
            page.locator(".env-head").click()
            page.wait_for_timeout(250)
            eo = page.evaluate("""() => ({open: !!document.querySelector('.env-card.is-open'), rows: document.querySelectorAll('.env-row').length, sw: document.documentElement.scrollWidth})""")
            check("환경 체크 누르면 펼침 (항목 1개)", eo["open"] is True and eo["rows"] == 1 and eo["sw"] <= 360, eo)
            shot(page, "04b-env-open.png")
            page.locator(".env-head").click()
            page.wait_for_timeout(200)
            # 작은 링크 → 오늘 기록 시트 (완료 · 조금 · 못 함)
            page.locator("#questCard .quest-link").click()
            page.wait_for_selector(".sheet h3", timeout=3000)
            sh = page.evaluate("() => ({h3: document.querySelector('.sheet h3').textContent.trim(), choices: Array.from(document.querySelectorAll('.sheet .choice')).map(c => c.textContent.replace(/\\s+/g, ' ').trim())})")
            check("작은 링크 → 오늘 기록 시트(완료·조금·못 함)", sh["h3"] == "오늘은 어땠어요?" and len(sh["choices"]) == 3, sh)
            shot(page, "04c-record-sheet.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(350)

            # ---------- 5. 기상 미션 (3초 꾹 → 물 한 잔) ----------
            page.get_by_role("button", name="기상 완료").click()
            page.wait_for_selector("#wakeHold")
            m1 = page.evaluate("""() => ({
              kicker: document.querySelector('.sheet .sheet-kicker').textContent,
              h3: document.querySelector('.sheet h3').textContent,
              desc: document.querySelector('.sheet-desc').textContent,
              txt: document.getElementById('wakeHoldText').textContent,
              bar: !!document.querySelector('.wake-hold-bar')
            })""")
            check("미션 1/2 제목", m1["kicker"] == "기상 미션 1 / 2" and m1["h3"] == "3초 꾹 눌러 기상 시작", m1)
            shot(page, "05-mission-1.png")
            page.wait_for_timeout(500)  # 시트 슬라이드인 애니메이션 끝난 뒤 좌표
            box = page.locator("#wakeHold").bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            # 짧게 눌렀다 떼면 처음부터 (취소)
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.wait_for_timeout(900)
            mid = page.evaluate("() => ({w: document.getElementById('wakeHoldFill').style.width, t: document.getElementById('wakeHoldText').textContent})")
            page.mouse.up()
            page.wait_for_timeout(200)
            after_up = page.evaluate("() => ({w: document.getElementById('wakeHoldFill').style.width, t: document.getElementById('wakeHoldText').textContent, step1: !!document.getElementById('wakeHold')})")
            check("꾹 누르는 동안 진행 바 차오름", float(mid["w"].rstrip("%") or 0) > 15 and "초" in mid["t"], mid)
            check("중간에 떼면 1/2에 머물고 처음부터", after_up["step1"] is True and after_up["w"] == "0%" and after_up["t"] == "3초 꾹 누르기", after_up)
            # 3초 꾹
            box = page.locator("#wakeHold").bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.wait_for_timeout(3350)
            page.mouse.up()
            page.wait_for_selector("#wakePhoto", state="attached", timeout=2000)
            m2 = page.evaluate("""() => ({
              kicker: document.querySelector('.sheet .sheet-kicker').textContent,
              h3: document.querySelector('.sheet h3').textContent,
              photoAdd: document.querySelector('.wake-photo-add span') && document.querySelector('.wake-photo-add span').textContent.trim()
            })""")
            check("3초 꾹 → 2/2 물 한 잔", m2["kicker"] == "기상 미션 2 / 2" and m2["h3"] == "물 한 잔 마셨어요", m2)
            check("2/2 선택 사진 첨부 한 줄", m2["photoAdd"] == "📷 사진으로 인증 (선택)", m2["photoAdd"])
            shot(page, "06-mission-2.png")
            page.get_by_role("button", name="물 한 잔 마셨어요").click()
            page.wait_for_selector(".record-panel.is-cleared", timeout=3000)
            d1 = page.evaluate("""() => {
              const h = TM.active();
              const k = TM.dkey(TM.today());
              const l = h.logs[k];
              const team = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}');
              return {status: l && l.status, mission: l && l.mission, met: l && l.met,
                      date: document.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(),
                      line: document.querySelector('.rp-line').textContent.trim(),
                      toast: document.getElementById('toast').textContent,
                      checkins: (team.checkins || []).map(x => [x.group_key, x.date, x.mine])};
            }""")
            check("물 한 잔 → 오늘 성공 기록", d1["status"] == "done" and d1["mission"] == "water" and d1["met"] is True, d1)
            check("오늘 성공 · 오늘도 해냈어요 + '1 / 66일'", d1["line"] == "오늘도 해냈어요!" and d1["date"] == "1 / 66일", [d1["line"], d1["date"]])
            check("시간대별 모임 오늘 인증 로컬 반영", len(d1["checkins"]) == 1 and d1["checkins"][0][0] == "wake-650" and d1["checkins"][0][2] is True, d1["checkins"])
            page.wait_for_selector(".gift-card", timeout=3000)
            page.wait_for_timeout(1200)
            gift_sub = page.evaluate("() => document.querySelector('.gift-sub') && document.querySelector('.gift-sub').textContent.trim()")
            check("완료 직후 선물상자에 하고 싶은 일 한 줄", gift_sub == "🌅 조용히 커피 한 잔", gift_sub)
            shot(page, "07-gift.png")
            page.locator(".gift-ok").click()
            page.wait_for_timeout(400)
            page.wait_for_timeout(1200)
            shot(page, "08-today-done.png")
            done = page.evaluate("""() => {
              const q = document.getElementById('questCard');
              const tabs = document.getElementById('tabbar');
              const rp = q.querySelector('.record-panel');
              return {cleared: !!q.querySelector('.record-panel.is-cleared'), line: q.querySelector('.rp-line') && q.querySelector('.rp-line').textContent.trim(),
                      top: q.querySelector('.quest-top').textContent.replace(/\\s+/g, ' ').trim(), wcCount: q.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(),
                      wcFillW: Array.from(q.querySelectorAll('.wc-seg i')).map(i => Math.round(i.getBoundingClientRect().width)),
                      wcNow: Array.from(q.querySelectorAll('.wc-seg')).map(s => s.classList.contains('is-done') ? 'done' : (s.classList.contains('is-now') ? 'now' : '')),
                      wcLblColors: Array.from(q.querySelectorAll('.wc-seg-l')).map(b => getComputedStyle(b).color),
                      cardBottom: Math.round(q.getBoundingClientRect().bottom), tabsTop: Math.round(tabs.getBoundingClientRect().top),
                      docH: document.documentElement.scrollHeight, link: q.querySelector('.rp-link') && q.querySelector('.rp-link').textContent.trim(),
                      rpDir: rp && getComputedStyle(rp).flexDirection, rpAlign: rp && getComputedStyle(rp).alignItems, rpGap: rp && getComputedStyle(rp).gap,
                      headRect: (() => { const r = q.querySelector('.rp-head').getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), cx: Math.round(r.left + r.width / 2)}; })(),
                      linkRect: (() => { const r = q.querySelector('.rp-link').getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), cx: Math.round(r.left + r.width / 2)}; })()};
            }""")
            check("완료 화면 · 오늘도 해냈어요 + '1 / 66일' + 진행된 6일 칸 채워짐", done["cleared"] and done["line"] == "오늘도 해냈어요!" and done["top"] == "수정" and done["wcCount"] == "1 / 66일" and done["wcNow"] == ["now", "", ""] and done["wcFillW"][0] > 0 and done["wcFillW"][1] == 0 and done["wcFillW"][2] == 0 and done["wcLblColors"][0] != done["wcLblColors"][1], [done["top"], done["wcCount"], done["wcNow"], done["wcFillW"], done["wcLblColors"]])
            check("완료 화면 · '오늘 기록 보기 ›'가 '오늘도 해냈어요!' 아래 줄 가운데 (column · gap 6px)", done["link"] == "오늘 기록 보기 ›" and done["rpDir"] == "column" and done["rpAlign"] == "center" and done["rpGap"] == "6px" and done["linkRect"]["top"] >= done["headRect"]["bottom"] and abs(done["linkRect"]["cx"] - 180) <= 2 and abs(done["headRect"]["cx"] - 180) <= 2, [done["rpDir"], done["rpAlign"], done["rpGap"], done["headRect"], done["linkRect"]])
            check("완료 화면 · 360×780 한 화면 유지", done["docH"] <= 780 and done["cardBottom"] <= done["tabsTop"], [done["docH"], done["cardBottom"], done["tabsTop"]])

            # 오늘 기록 시트 — 상태 · 단계만 (실행 시간 · 🎁 보상 삭제)
            page.locator("#questCard .rp-link").click()
            page.wait_for_selector(".sheet .record-table")
            page.wait_for_timeout(300)
            rs = page.evaluate("""() => {
              const s = document.querySelector('.sheet');
              return {
                rows: Array.from(s.querySelectorAll('.record-row')).map(r => [r.querySelector('.rk').textContent.trim(), r.querySelector('.rv').textContent.trim()]),
                txt: s.textContent.replace(/\\s+/g, ' ').trim(),
                h3: s.querySelector('h3').textContent.trim(),
                btn: s.querySelector('.sheet-foot .btn') && s.querySelector('.sheet-foot .btn').textContent.trim()
              };
            }""")
            check("오늘 기록 시트: '상태 · 단계' 두 줄만 (실행 시간 · 🎁 보상 삭제)", rs["rows"] == [["상태", "완료"], ["단계", "1단계"]] and "실행 시간" not in rs["txt"] and "보상" not in rs["txt"] and "🎁" not in rs["txt"] and rs["btn"] == "다시 기록하기", rs)
            shot(page, "08b-today-record-sheet.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(450)

            # 서버 반영 확인 (--server-write 일 때만)
            if args.server_write:
                rows = sb("GET", "?select=id,group_key,nickname,created_at&group_key=eq.wake-650")
                check("모임 서버(Supabase) 오늘 인증 반영", len(rows) >= 1 and rows[0]["group_key"] == "wake-650", rows[:1])

            # ---------- 6. 미션 미리보기 ----------
            page.locator(".top-actions [data-action='openSettings']").click()
            page.wait_for_selector(".page-overlay")
            page.get_by_role("button", name="⏰ 기상 미션 미리보기 ›").click()
            page.wait_for_selector("#wakeHold")
            pk = page.evaluate("() => document.querySelector('.sheet .sheet-kicker').textContent")
            check("미리보기 1/2 표시", pk == "미리보기 · 기상 미션 1 / 2", pk)
            page.wait_for_timeout(500)
            box = page.locator("#wakeHold").bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.wait_for_timeout(3300)
            page.mouse.up()
            page.wait_for_selector("#wakePhoto", state="attached", timeout=2000)
            page.get_by_role("button", name="물 한 잔 마셨어요").click()
            page.wait_for_timeout(600)
            pv = page.evaluate("""() => {
              const h = TM.active();
              const team = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}');
              return {toast: document.getElementById('toast').textContent, logs: Object.keys(h.logs).length,
                      checkins: (team.checkins || []).length, sheet: !!document.querySelector('.sheet')};
            }""")
            check("미리보기는 기록·인증을 남기지 않음", "미리보기" in pv["toast"] and pv["logs"] == 1 and pv["checkins"] == 1, pv)

            # ---------- 7. 시간대별 기상 모임 탭 ----------
            page.locator(".tab[data-view='group']").click()
            page.wait_for_selector(".team-row", timeout=6000)
            page.wait_for_timeout(900)
            g = page.evaluate("""() => ({
              chips: Array.from(document.querySelectorAll('.group-chips .group-chip')).map(c => c.textContent.trim()),
              on: document.querySelector('.group-chip.is-on') && document.querySelector('.group-chip.is-on').textContent.trim(),
              head: document.querySelector('.team-card .card-head h2').textContent.trim(),
              count: document.querySelector('.team-card .pill-note').textContent.trim(),
              me: document.querySelector('.team-me') && document.querySelector('.team-me').textContent.replace(/\\s+/g, ' ').trim(),
              ok: document.querySelector('.team-ok') && document.querySelector('.team-ok').textContent.trim(),
              rows: Array.from(document.querySelectorAll('.team-row')).map(r => [r.querySelector('.team-nick').textContent.trim(), r.querySelector('.team-sub').textContent.trim()]),
              sw: document.documentElement.scrollWidth,
              chipsSW: document.querySelector('.group-chips').scrollWidth,
              chipsCW: document.querySelector('.group-chips').clientWidth,
              offline: !!document.querySelector('.group-offline')
            })""")
            check("모임 탭 6:50 팀 ~ 6:00 팀", g["chips"] == TEAMS and g["on"] == "6:50 팀", g["chips"])
            check("팀 칩 6개가 360px 한 줄에 모두 보임", g["chipsSW"] <= g["chipsCW"], [g["chipsSW"], g["chipsCW"]])
            check("내 팀(6:50 팀) 기본 선택", g["head"] == "6:50 팀", g["head"])
            check("팀별 오늘 기상 인원 표시", g["count"] == f"오늘 {len(g['rows'])}명 기상" and len(g["rows"]) >= 1, [g["count"], g["rows"]])
            check("내 연속 일수 · 오늘 인증 ✓", "나의 기상 · 6:50 팀 · 연속 1일째" in (g["me"] or "") and g["ok"] == "오늘 인증 ✓", g["me"])
            check("내 인증 줄에 '나' 표시", len(g["rows"]) >= 1 and "나" in g["rows"][0][0] and "연속 1일째" in g["rows"][0][1], g["rows"][:1])
            check("모임 탭 가로 넘침 없음", g["sw"] <= 360, g["sw"])
            shot(page, "09-team.png")
            page.get_by_role("button", name="6:00 팀").click()
            page.wait_for_timeout(300)
            page.wait_for_function("() => { const e = document.querySelector('.team-list .empty'); return e && e.textContent.includes('아직 인증한'); }", timeout=6000)
            g2 = page.evaluate("""() => ({
              head: document.querySelector('.team-card .card-head h2').textContent.trim(),
              count: document.querySelector('.team-card .pill-note').textContent.trim(),
              empty: document.querySelector('.team-list .empty') && document.querySelector('.team-list .empty').textContent.trim(),
              cta: !!document.querySelector('.wake-cta')
            })""")
            check("다른 팀 둘러보기 (6:00 팀)", g2["head"] == "6:00 팀" and g2["count"] == "오늘 0명 기상" and "아직 인증한 사람이 없어요" in (g2["empty"] or "") and not g2["cta"], g2)
            page.get_by_role("button", name="6:50 팀").click()
            page.wait_for_selector(".team-row .cheer-like", timeout=6000)
            page.wait_for_timeout(400)
            before_cheer = page.evaluate("() => parseInt(document.querySelector('.team-row .cheer-like b').textContent, 10)")
            page.locator(".team-row .cheer-like").first.click()
            page.wait_for_timeout(300)
            after_cheer = page.evaluate("() => ({n: parseInt(document.querySelector('.team-row .cheer-like b').textContent, 10), on: document.querySelector('.team-row .cheer-like').classList.contains('is-on'), likes: Object.keys(JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}').likes || {}).length})")
            check("응원하기 누르면 +1", after_cheer["n"] == before_cheer + 1 and after_cheer["on"] is True and after_cheer["likes"] >= 1, [before_cheer, after_cheer])

            # ---------- 8. 5일 연속 성공 → 다음 시간대 제안 ----------
            page.locator(".tab[data-view='today']").click()
            page.wait_for_selector("#questCard")
            page.evaluate("""() => {
              const h = TM.active();
              const logs = h.logs;
              for (let i = 1; i <= 4; i++) {
                const k = TM.dkey(TM.addDays(TM.today(), -i));
                logs[k] = {status: 'done', met: true, minutes: 2, level: 1, at: Date.now()};
              }
              TM.updateHabit(h.id, {logs: logs, createdAt: TM.dkey(TM.addDays(TM.today(), -6))});
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard")
            sg = page.evaluate("""() => {
              const b = document.querySelector('.banner-up');
              return b ? {title: b.querySelector('.banner-title').textContent.trim(),
                          lines: Array.from(b.querySelectorAll('.banner-line')).map(x => x.textContent.trim()),
                          btns: Array.from(b.querySelectorAll('.banner-btns .btn')).map(x => x.textContent.trim()),
                          date: document.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim()} : null;
            }""")
            check("5일 연속 성공 제안 카드", bool(sg) and sg["title"] == "⏰ 5일 연속 성공!" and sg["lines"] == ["6:50 알람에 5일 연속 성공했어요.", "6:40 알람으로 10분 당겨 볼까요?"] and sg["btns"] == ["다음 시간대로 당기기", "조금 더 유지"], sg)
            shot(page, "10-suggestion.png")

            # 조금 더 유지
            page.get_by_role("button", name="조금 더 유지").click()
            page.wait_for_timeout(400)
            kept = page.evaluate("""() => { const h = TM.active(); return {banner: !!document.querySelector('.banner-up'), kept: h.wakeKept, level: h.currentLevel, toast: document.getElementById('toast').textContent}; }""")
            check("조금 더 유지 → 같은 단계 유지 + 다시 안 띄움", kept["banner"] is False and kept["level"] == 1 and kept["kept"] and kept["kept"]["level"] == 1, kept)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard")
            kept2 = page.evaluate("() => !!document.querySelector('.banner-up')")
            check("조금 더 유지 후 새로고침해도 안 띄움", kept2 is False)

            # 다시 5일 연속 → 다음 시간대로 당기기
            page.evaluate("""() => { const h = TM.active(); h.wakeKept = null; TM.save(); }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".banner-up")
            page.get_by_role("button", name="다음 시간대로 당기기").click()
            page.wait_for_timeout(800)
            lv2 = page.evaluate("""() => {
              const h = TM.active();
              return {level: h.currentLevel, hero: document.querySelector('.today-hero').textContent.trim(),
                      levelPill: document.querySelector('.today-level') && document.querySelector('.today-level').textContent.trim(),
                      sub: document.querySelector('.today-hero-sub').textContent.trim(),
                      wcCount: document.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(),
                      toast: document.getElementById('toast').textContent, banner: !!document.querySelector('.banner-up'),
                      hist: h.levelHistory, teamKey: TM.wakeTeamKey(h), bed: TM.wakeBedOf(h)};
            }""")
            check("다음 시간대로 당기기 → 2단계 · 6:40", lv2["level"] == 2 and lv2["levelPill"] == "2단계" and lv2["hero"] == "6:40" and "6:40" in lv2["toast"], lv2)
            check("2단계 → 목표 취침 자동 23:40", lv2["bed"] == "23:40" and lv2["sub"] == "오늘 밤 취침 23:40", lv2["sub"])
            check("2단계 → '5 / 66일'", lv2["wcCount"] == "5 / 66일", lv2["wcCount"])
            check("승급 이력 기록", len(lv2["hist"]) == 1 and lv2["hist"][0]["to"] == 2, lv2["hist"])
            shot(page, "11-level2.png")
            page.locator(".tab[data-view='group']").click()
            page.wait_for_selector(".team-card")
            page.wait_for_timeout(800)
            on_team = page.evaluate("() => ({on: document.querySelector('.group-chip.is-on').textContent.trim(), me: document.querySelector('.team-me') && document.querySelector('.team-me').textContent.replace(/\\s+/g, ' ').trim()})")
            check("승급 후 기본 팀이 6:40 팀으로", on_team["on"] == "6:40 팀" and "6:40 팀" in (on_team["me"] or ""), on_team)

            # ---------- 9. 습관 수정 1/3 '다음' → 2/3 초미니멀 통일 · 저장값 유지 · 저장 → 오늘 ----------
            page.locator(".tab[data-view='today']").click()
            page.wait_for_selector("#questCard")
            before_edit = page.evaluate("() => { const h = TM.active(); return {acts: h.levels.map(l => l.action), whens: h.levels.map(l => l.when), wheres: h.levels.map(l => l.where), lvl: h.currentLevel, goal: h.goal}; }")
            page.locator(".top-actions [data-action='openSettings']").click()
            page.wait_for_selector(".page-overlay")
            page.locator(".hedit").first.click()
            page.wait_for_selector(".ob")
            page.wait_for_timeout(150)
            ed1 = page.evaluate("""() => {
              const root = document.getElementById('overlayRoot');
              return {meta: root.querySelector('.ob-step-meta').textContent.trim(),
                clock: !!root.querySelector('.ob-clock'),
                ampm: root.querySelector('.clock-ampm') && root.querySelector('.clock-ampm').textContent.trim(),
                time: root.querySelector('.clock-time') && root.querySelector('.clock-time').textContent.trim(),
                sub: root.querySelector('.clock-sub') && root.querySelector('.clock-sub').textContent.trim(),
                on: Array.from(root.querySelectorAll('.time-cell.is-on')).map(c => c.textContent.trim()),
                textarea: root.querySelectorAll('textarea, #obGoal').length,
                big: Array.from(root.querySelectorAll('.ob .btn')).map(b => b.textContent.trim()),
                fine: root.querySelectorAll('.ob .fine').length,
                topBtns: Array.from(root.querySelectorAll('.ob-step-btn')).filter(b => !b.hidden).map(b => b.textContent.trim()),
                txt: root.textContent.replace(/\\s+/g, ' ').trim()};
            }""")
            check("수정 1/3: 저장된 목표 시각(6:00)이 시계·그리드에 표시 · 메모장 없음 · 큰 버튼 '다음' · 상단 다음 숨김", ed1["meta"].startswith("1 / 3") and ed1["clock"] and ed1["ampm"] == "오전" and ed1["time"] == "6:00" and ed1["sub"] == "시작 6:50 → 목표 6:00" and ed1["on"] == ["6:00"] and ed1["textarea"] == 0 and ed1["big"] == ["다음"] and ed1["fine"] == 0 and "설계된 내용" not in ed1["txt"] and ed1["topBtns"] == [], ed1)
            shot(page, "12-edit-step1.png")
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=3000)
            page.wait_for_timeout(100)
            ed = page.evaluate("""() => {
              const root = document.getElementById('overlayRoot');
              const ov = root.querySelector('.page-overlay');
              const txt = root.textContent.replace(/\\s+/g, ' ').trim();
              return {
                meta: root.querySelector('.ob-step-meta').textContent.trim(),
                lead: root.querySelector('.lead').textContent.trim(),
                card: root.querySelectorAll('.stage-card').length,
                tabs: root.querySelectorAll('.stage-tab').length,
                inputs: root.querySelectorAll('.ob input, .ob textarea').length,
                rule2: root.querySelectorAll('.rule2-head').length,
                deg: root.querySelectorAll('.rule5-deg').length,
                hint: root.querySelectorAll('.rule2-hint').length,
                flowCount: root.querySelectorAll('.wake-flow').length,
                marks: Array.from(root.querySelectorAll('.road66-mark')).map(m => m.textContent.trim()),
                lineW: Array.from(root.querySelectorAll('.road66-step')).map(li => getComputedStyle(li, '::before').width),
                steps: Array.from(root.querySelectorAll('.rule5-step')).map(li => (li.querySelector('.rule5-lv').textContent.trim() + ' ' + li.querySelector('.rule5-text').textContent.trim()).replace(/\\s+/g, ' ').trim()),
                descs: Array.from(root.querySelectorAll('.road66-desc')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
                ranges: root.querySelectorAll('.road66-range').length,
                hasOldHint: txt.includes('지금 정하는 1단계가 첫 단계') || txt.includes('작은 시작이'),
                hasDegWords: ['무척 쉬움', '무척 어려움', '조금 어려움', '어려움', '쉬움', '중간'].some(w => txt.includes(w)),
                hasLongAct: txt.includes('알람에 거실 나와'),
                txt: txt,
                scroll: [ov.scrollHeight, ov.clientHeight],
                sw: document.documentElement.scrollWidth
              };
            }""")
            check("수정 2/3 = 온보딩 2/3와 같은 초미니멀 화면", ed["meta"] == "2 / 3" and ed["lead"] == "5일마다 10분씩 앞당겨요." and ed["card"] == 0 and ed["tabs"] == 0 and ed["inputs"] == 0 and ed["rule2"] == 0, ed)
            check("수정 2/3: 안내 2줄·난이도·'알람→거실' 줄 없음 + 6단계 사다리 + 타임라인", ed["hint"] == 0 and ed["deg"] == 0 and not ed["hasOldHint"] and not ed["hasDegWords"] and not ed["hasLongAct"] and ed["flowCount"] == 0 and "알람 → 거실" not in ed["txt"] and ed["steps"] == ["1단계 6시 50분 기상", "2단계 6시 40분 기상", "3단계 6시 30분 기상", "4단계 6시 20분 기상", "5단계 6시 10분 기상", "6단계 6시 기상"] and ed["marks"] == ["1", "2", "3"] and ed["lineW"] == ["2px", "2px", "2px"], ed)
            check("수정 2/3: 66일 카드 날짜 라벨 없음 · '6:50 기상 (동작 익히기)' / '6:00 기상 (습관 완성)'", ed["ranges"] == 0 and ed["descs"] == ["6:50 기상 (동작 익히기)", "6:00 기상 (습관 완성)"], ed["descs"])
            check("수정 2/3: 360×780 한 화면 · 가로 넘침 없음", ed["scroll"][0] <= ed["scroll"][1] and ed["sw"] <= 360, ed["scroll"])
            shot(page, "13-edit-step2.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.get_by_role("button", name="저장하기").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(300)
            after_edit = page.evaluate("() => { const h = TM.active(); return {acts: h.levels.map(l => l.action), whens: h.levels.map(l => l.when), wheres: h.levels.map(l => l.where), lvl: h.currentLevel, goal: h.goal, toast: document.getElementById('toast').textContent}; }")
            check("수정 저장: 저장된 언제·어디서·행동 그대로 유지 · 단계 유지 · 오늘 화면", after_edit["acts"] == before_edit["acts"] and after_edit["whens"] == before_edit["whens"] and after_edit["wheres"] == before_edit["wheres"] and after_edit["lvl"] == before_edit["lvl"] and after_edit["goal"] == before_edit["goal"] and after_edit["toast"] == "습관을 저장했어요.", [after_edit["toast"], after_edit["lvl"], after_edit["acts"][0]])
            check("수정 저장 후 오늘 화면 표시", page.locator(".today-hero").count() == 1)

            # 칩 '아침 6시 30분' → 목표 시각 파싱 정확 (50분 전 7:20 → 6:30)
            page.locator(".top-actions [data-action='openSettings']").click()
            page.wait_for_selector(".page-overlay")
            page.locator(".hedit").first.click()
            page.wait_for_selector(".ob")
            page.locator(".time-cell", has_text="6:30").first.click()
            page.wait_for_timeout(150)
            e630 = clock_state()
            check("수정 1/3 '6:30' 클릭 → 시계 6:30 · 시작 7:20 → 목표 6:30", e630["time"] == "6:30" and e630["sub"] == "시작 7:20 → 목표 6:30" and e630["on"] == ["6:30"], e630)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=3000)
            c630 = page.evaluate("""() => ({
              steps: Array.from(document.querySelectorAll('.rule5-step')).map(li => (li.querySelector('.rule5-lv').textContent.trim() + ' ' + li.querySelector('.rule5-text').textContent.trim()).replace(/\\s+/g, ' ').trim()),
              descs: Array.from(document.querySelectorAll('.road66-desc')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
              cells: Array.from(document.querySelectorAll('.road66-cell .road66-time')).map(x => x.textContent.trim())
            })""")
            check("6시 30분 목표 파싱 → 사다리 7시 20분 ~ 6시 30분", c630["steps"] == ["1단계 7시 20분 기상", "2단계 7시 10분 기상", "3단계 7시 기상", "4단계 6시 50분 기상", "5단계 6시 40분 기상", "6단계 6시 30분 기상"] and c630["descs"] == ["7:20 기상 (동작 익히기)", "6:30 기상 (습관 완성)"] and c630["cells"] == ["7:20", "7:10", "7:00", "6:50", "6:40", "6:30 도착"], c630)
            page.locator(".ov-close").click()
            page.wait_for_timeout(300)

            # ---------- 10. 7시 목표 사다리 · 저장값 · 수정에서 목표 시각 변경 ----------
            page.evaluate("() => { localStorage.clear(); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob")
            page.locator(".time-cell", has_text="7:00").first.click()
            page.wait_for_timeout(150)
            c70 = clock_state()
            check("온보딩 1/3 '7:00' 선택 → 시계 7:00 · 시작 7:50 → 목표 7:00 · 7:00 강조", c70["time"] == "7:00" and c70["sub"] == "시작 7:50 → 목표 7:00" and c70["on"] == ["7:00"], c70)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=3000)
            s7 = page.evaluate("""() => ({
              flowCount: document.querySelectorAll('.wake-flow').length,
              marks: Array.from(document.querySelectorAll('.road66-mark')).map(m => m.textContent.trim()),
              steps: Array.from(document.querySelectorAll('.rule5-step')).map(li => (li.querySelector('.rule5-lv').textContent.trim() + ' ' + li.querySelector('.rule5-text').textContent.trim()).replace(/\\s+/g, ' ').trim()),
              descs: Array.from(document.querySelectorAll('.road66-desc')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
              cells: Array.from(document.querySelectorAll('.road66-cell .road66-time')).map(x => x.textContent.trim())
            })""")
            check("7시 목표 사다리 '1단계 7시 50분 기상' ~ '6단계 7시 기상' (동작 줄 없음)", s7["steps"] == ["1단계 7시 50분 기상", "2단계 7시 40분 기상", "3단계 7시 30분 기상", "4단계 7시 20분 기상", "5단계 7시 10분 기상", "6단계 7시 기상"] and s7["flowCount"] == 0 and s7["marks"] == ["1", "2", "3"], s7["steps"])
            check("7시 목표 66일 흐름 자동 계산 (7:50 → 7:00 도착)", s7["descs"] == ["7:50 기상 (동작 익히기)", "7:00 기상 (습관 완성)"] and s7["cells"] == ["7:50", "7:40", "7:30", "7:20", "7:10", "7:00 도착"], s7)
            shot(page, "14-ladder-7am.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            h7 = page.evaluate("""() => { const h = TM.active(); return {goal: h.goal, when0: h.levels[0].when, act0: h.levels[0].action, when5: h.levels[5].when, bed: TM.wakeBedOf(h),
              hero: document.querySelector('.today-hero').textContent.trim(), sub: document.querySelector('.today-hero-sub').textContent.trim(), pill: document.querySelector('.today-level') && document.querySelector('.today-level').textContent.trim()}; }""")
            check("7시 목표 저장값(goal '아침 7시') · 목표 취침 00:50 · 오늘 화면 1단계 · 7:50", h7["goal"] == "아침 7시" and h7["when0"] == "아침 7시 50분 알람이 울리면" and h7["act0"].startswith("7시 50분") and h7["when5"] == "아침 7시 알람이 울리면" and h7["bed"] == "00:50" and h7["hero"] == "7:50" and h7["pill"] == "1단계" and h7["sub"] == "오늘 밤 취침 00:50", h7)

            # 수정에서 목표 시각을 7시→6시로 바꾸면 사다리·저장값도 6시 기준으로 다시 계산
            page.locator(".top-actions [data-action='openSettings']").click()
            page.wait_for_selector(".page-overlay")
            page.locator(".hedit").first.click()
            page.wait_for_selector(".ob")
            e7 = clock_state()
            check("수정 1/3: 저장된 7:00 이 시계·그리드에 표시", e7["time"] == "7:00" and e7["sub"] == "시작 7:50 → 목표 7:00" and e7["on"] == ["7:00"], e7)
            page.locator(".time-cell", has_text="6:00").first.click()
            page.wait_for_timeout(150)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=3000)
            c6 = page.evaluate("""() => ({
              steps: Array.from(document.querySelectorAll('.rule5-step')).map(li => (li.querySelector('.rule5-lv').textContent.trim() + ' ' + li.querySelector('.rule5-text').textContent.trim()).replace(/\\s+/g, ' ').trim()),
              descs: Array.from(document.querySelectorAll('.road66-desc')).map(x => x.textContent.replace(/\\s+/g, ' ').trim())
            })""")
            check("수정에서 목표 시각 7시→6시 변경 → 사다리 6:50~6:00으로 재계산", c6["steps"] == ["1단계 6시 50분 기상", "2단계 6시 40분 기상", "3단계 6시 30분 기상", "4단계 6시 20분 기상", "5단계 6시 10분 기상", "6단계 6시 기상"] and c6["descs"] == ["6:50 기상 (동작 익히기)", "6:00 기상 (습관 완성)"], c6)
            shot(page, "15-edit-goal-6am.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.get_by_role("button", name="저장하기").click()
            page.wait_for_selector("#questCard")
            page.wait_for_timeout(300)
            h6 = page.evaluate("() => { const h = TM.active(); return {goal: h.goal, when0: h.levels[0].when, act0: h.levels[0].action, when5: h.levels[5].when, bed: TM.wakeBedOf(h), lvl: h.currentLevel, toast: document.getElementById('toast').textContent}; }")
            check("목표 변경 저장 → 6시 기준 저장값 · 새 목표로 다시 시작", h6["goal"] == "아침 6시" and h6["when0"] == "아침 6시 50분 알람이 울리면" and h6["act0"].startswith("6시 50분") and h6["when5"] == "아침 6시 알람이 울리면" and h6["bed"] == "23:50" and h6["lvl"] == 1 and h6["toast"] == "새 목표로 오늘부터 다시 시작해요.", h6)

            # 테스트 데이터 초기화
            page.evaluate("() => { localStorage.clear(); }")

            check("pageerror 0", len(errors) == 0, errors[:3])
        finally:
            try:
                browser.close()
            finally:
                removed = cleanup_wake_rows()

    ok_n = sum(1 for r in results if r["ok"])
    total = len(results)
    OUT.write_text(json.dumps({"version": VERSION, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "base": base,
                               "passed": ok_n, "total": total, "results": results,
                               "supabase_cleanup": removed}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{ok_n}/{total} 통과 · 결과 {OUT.relative_to(ROOT)} · QA 행 정리 {removed}")
    return 0 if ok_n == total else 1


if __name__ == "__main__":
    sys.exit(main())
