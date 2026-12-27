"""아침나무 v20261226-53 로컬/라이브 QA — 온보딩 1/3 '다음' 직행 + 2/3 초미니멀 통일.

확인 항목 (360×780 모바일 뷰)
1. 온보딩 1/3: 큰 버튼이 '다음'(✨ 다시 설계·✨ Gemini AI 설계 없음) · '설계된 내용은…' 안내 없음 · 상단 우측 '다음' 숨김(중복 제거)
2. 온보딩 2/3: AI 호출 없이 즉시 이동(대기 없음) · 안내 2줄/난이도 텍스트/2분 규칙/예시 줄/입력칸 없음 · 동작 한 줄 '알람 → 거실 → 물 한 잔 마시고 기상' + '1단계 6시 50분 기상'~'6단계 6시 기상' · 66일 카드 날짜 라벨 없음 · '6:50 기상 (동작 익히기)' / '6:00 기상 (습관 완성)' · 한 화면
3. 온보딩 3/3: 일어나서 하고 싶은 일 · 오늘 밤 목표 취침 23:50(6:50 - 7시간) · 주말에도 비슷하게 일어나기
4. 오늘: 1단계 · 6:50 기상 · 나무 · 66일 진행 바 한 화면
5. 기상 미션: 3초 꾹 → 물 한 잔 → 오늘 성공 · 성공 1일째 · 선물상자에 목적 한 줄
6. 시간대별 기상 모임: 6:50 팀 ~ 6:00 팀 · 내 팀 기본 선택 · 오늘 N명 기상 · 응원하기
7. 5일 연속 성공 제안: ⏰ 5일 연속 성공! → 다음 시간대로 당기기 / 조금 더 유지 · 당기면 2단계 6:40
8. 미션 미리보기: 기록 없이 체험 · 가로 넘침 없음
9. 습관 수정 1/3 → 2/3: 같은 초미니멀 화면 · 저장된 언제·어디서·행동 그대로 유지 · 저장 → 오늘
10. 7시 목표: '7시 50분 기상'~'7시 기상' 사다리 · 66일 흐름 7:50 → 7:00 도착 · 저장값 7시 기준 · 수정에서 목표 시각 변경 시 재계산
11. pageerror 0

실행: LD_LIBRARY_PATH=<chromedeps> python3 qa/wake_v53.py [--base URL]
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
VERSION = "20261226-53"
SHOTS = ROOT / "qa" / "shots" / "wake53"
OUT = ROOT / "qa" / "wake_v53.json"

SUPABASE = "https://ppiidimdbncxfkdbivzc.supabase.co/rest/v1/habit_group_cheers"
SB_KEY = "sb_publishable_nsPJV5jKD7VDn88GHfkSwA_gKpJ3aBg"
WAKE_CHIPS = ["아침 6시", "아침 6시 30분", "아침 7시", "아침 7시 30분", "아침 8시"]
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

            # ---------- 1. 온보딩 1/3 ----------
            info = page.evaluate("""() => {
              const root = document.getElementById('overlayRoot');
              const txt = root.textContent.replace(/\\s+/g, ' ').trim();
              return {
                vw: window.innerWidth, vh: window.innerHeight,
                sw: document.documentElement.scrollWidth,
                themeChips: root.querySelectorAll('.theme-chip').length,
                themeRow: !!root.querySelector('.theme-row'),
                labels: Array.from(root.querySelectorAll('.flabel')).map(x => x.textContent.trim()),
                chips: Array.from(root.querySelectorAll('.chip')).map(x => x.textContent.trim()),
                h1: root.querySelector('h1') && root.querySelector('h1').textContent.trim(),
                lead: root.querySelector('.lead') && root.querySelector('.lead').textContent.trim(),
                ph: document.getElementById('obGoal').placeholder,
                sage: document.documentElement.style.getPropertyValue('--sage').trim(),
                btns: Array.from(root.querySelectorAll('.ob .btn')).map(b => b.textContent.trim()),
                fine: root.querySelectorAll('.ob .fine').length,
                txt: txt,
                topBtns: Array.from(root.querySelectorAll('.ob-step-btn')).filter(b => !b.hidden).map(b => b.textContent.trim())
              };
            }""")
            check("360×780 뷰포트", info["vw"] == 360 and info["vh"] == 780, f'{info["vw"]}×{info["vh"]}')
            check("1/3 색 라벨·색상 선택 칩 6개 없음", info["themeChips"] == 0 and not info["themeRow"] and "색" not in info["labels"], info["labels"])
            check("1/3 기상 목표 칩 5개만", info["chips"] == WAKE_CHIPS, info["chips"])
            check("1/3 제목/안내", info["h1"] == "몇 시에 일어나고 싶나요?" and info["lead"] == "목표 기상 시각을 정하면 50분 전부터 10분씩 당겨 드려요.", info["h1"])
            check("1/3 placeholder 짧게 '예: 아침 6시'", info["ph"] == "예: 아침 6시", info["ph"])
            check("색 세이지 그린 고정", info["sage"] == "#3E6B45", info["sage"])
            check("1/3 가로 넘침 없음", info["sw"] <= 360, info["sw"])
            check("1/3 큰 버튼 하나가 '다음' (✨ 다시 설계·✨ Gemini AI 설계 없음)", info["btns"] == ["다음"] and "다시 설계" not in info["txt"] and "Gemini AI 설계" not in info["txt"], info["btns"])
            check("1/3 '설계된 내용은…' 안내 문구 없음", info["fine"] == 0 and "설계된 내용" not in info["txt"] and "고칠 수 있어요" not in info["txt"], [info["fine"], info["txt"][-40:]])
            check("1/3 상단 우측 '다음' 숨김 (아래 큰 '다음'과 중복 제거)", info["topBtns"] == [], info["topBtns"])
            shot(page, "01-onboarding-1.png")

            # 빈 목표로 '다음' → 안내 토스트 · 1/3 유지
            page.locator(".ob .btn-game").click()
            page.wait_for_timeout(200)
            em = page.evaluate("() => ({toast: document.getElementById('toast').textContent, meta: document.querySelector('.ob-step-meta').textContent.trim(), ta: document.activeElement && document.activeElement.id})")
            check("1/3 빈 목표로 다음 → 안내 토스트 · 1/3 유지", em["toast"] == "목표 기상 시각을 적어 주세요." and em["meta"].startswith("1 / 3") and em["ta"] == "obGoal", em)

            # ---------- 2. 온보딩 2/3 ----------
            page.get_by_role("button", name="아침 6시", exact=True).click()
            check("칩 '아침 6시' 누르면 목표 입력칸에 들어감", page.input_value("#obGoal") == "아침 6시", page.input_value("#obGoal"))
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
                flow: card && card.querySelector('.wake-flow') && card.querySelector('.wake-flow').textContent.trim(),
                flowCount: root.querySelectorAll('.wake-flow').length,
                steps: Array.from(root.querySelectorAll('.rule5-step')).map(li => (li.querySelector('.rule5-lv').textContent.trim() + ' ' + li.querySelector('.rule5-text').textContent.trim()).replace(/\\s+/g, ' ').trim()),
                cardText: card ? card.textContent.replace(/\\s+/g, ' ').trim() : '',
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
            check("2/3 카드 상단 짧은 한 줄 '알람 → 거실 → 물 한 잔 마시고 기상'", s2["flow"] == "알람 → 거실 → 물 한 잔 마시고 기상" and s2["flowCount"] == 1, [s2["flow"], s2["flowCount"]])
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
            check("2/3 가로 넘침 없음", s2["sw"] <= 360, s2["sw"])
            shot(page, "02-onboarding-2.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)


            # ---------- 3. 온보딩 3/3 ----------
            s3 = page.evaluate("""() => ({
              h1: document.querySelector('.ob-h1-one') && document.querySelector('.ob-h1-one').textContent,
              bed: document.getElementById('fWakeBed').value,
              bedLabel: document.querySelector('.wake-set-row .rk') && document.querySelector('.wake-set-row .rk').textContent,
              wk7: document.querySelector('.wk-7h') && document.querySelector('.wk-7h').textContent,
              weekend: document.getElementById('fWakeWeekend').checked,
              purposeLabel: Array.from(document.querySelectorAll('.wake-extra .flabel')).map(x => x.textContent.trim()),
              sw: document.documentElement.scrollWidth
            })""")
            check("3/3 환경과 최종 목표", s3["h1"] == "환경과 최종 목표를 정해요", s3["h1"])
            check("3/3 목표 취침 자동 23:50 (6:50 - 7시간)", s3["bed"] == "23:50" and "7시간 수면" in (s3["wk7"] or ""), s3["bed"])
            check("3/3 일어나서 하고 싶은 일 한 줄", s3["purposeLabel"] == ["일어나서 하고 싶은 일"], s3["purposeLabel"])
            check("3/3 주말에도 비슷하게 일어나기 기본 켜짐", s3["weekend"] is True)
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
                edit: Q('.quest-edit') && Q('.quest-edit').textContent.trim(),
                hero: Q('.today-hero') && Q('.today-hero').textContent.trim(),
                sub: Q('.today-hero-sub') && Q('.today-hero-sub').textContent.trim(),
                heroFont: Q('.today-hero') && getComputedStyle(Q('.today-hero')).fontSize,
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
                wcPhases: Array.from(q.querySelectorAll('.wc-phases b')).map(b => [b.textContent.trim(), b.classList.contains('is-now')]),
                wcToday: Q('.wc-today') && Q('.wc-today').textContent.replace(/\\s+/g, ' ').trim(),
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
            check("오늘 상단 · 성공 0일째 · 수정", t["top"] == "성공 0일째" and t["edit"] == "수정", [t["top"], t["edit"]])
            check("오늘 큰 한 줄 · 1단계 · 6:50 기상", t["hero"] == "1단계 · 6:50 기상" and t["heroFont"] == "25px", [t["hero"], t["heroFont"]])
            check("오늘 작은 한 줄 · 오늘 밤 취침 23:50", t["sub"] == "오늘 밤 취침 23:50", t["sub"])
            check("오늘 카드 · 정체성 인용구 없음", t["identity"] == 0)
            check("오늘 카드 · 큰 행동 박스 없음", t["missionBox"] == 0)
            check("오늘 카드 · 두 번 거르기 경고 없음", t["skipWarn"] == 0)
            check("오늘 카드 · 습관 성장 단계 막대 없음", t["ladder"] == 0)
            check("오늘 카드 · 모토/긴 성장 코스 설명/wake 메모 없음", t["motto"] == 0 and t["guide"] == 0 and t["notes"] == 0, [t["motto"], t["guide"], t["notes"]])
            check("오늘 카드 · 나무 그림 중앙 · 크게", t["tree"] and t["treeH"] == 258 and t["treeBase"].endswith("seed.webp?v=20261222-44") and abs(t["svgRect"]["left"] + t["svgRect"]["right"] - 360) <= 1, [t["treeH"], t["treeBase"], t["svgRect"]])
            check("66일 진행 바 한 줄 · 6일 · 30일 · 30일 + 66일 중 0일째", t["wcSegs"] == 3 and "6 + 30 + 30 = 66" in (t["wcAria"] or "") and t["wcPhases"] == [["6일", True], ["30일", False], ["30일", False]] and t["wcToday"] == "66일 중 0일째", [t["wcPhases"], t["wcToday"], t["wcAria"]])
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
                      date: document.querySelector('.date-label').textContent.trim(),
                      line: document.querySelector('.rp-line').textContent.trim(),
                      toast: document.getElementById('toast').textContent,
                      checkins: (team.checkins || []).map(x => [x.group_key, x.date, x.mine])};
            }""")
            check("물 한 잔 → 오늘 성공 기록", d1["status"] == "done" and d1["mission"] == "water" and d1["met"] is True, d1)
            check("오늘 성공 · 성공 1일째", d1["line"] == "오늘도 해냈어요!" and d1["date"] == "성공 1일째", [d1["line"], d1["date"]])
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
                      top: q.querySelector('.date-label').textContent.trim(), wcToday: q.querySelector('.wc-today').textContent.replace(/\\s+/g, ' ').trim(),
                      cardBottom: Math.round(q.getBoundingClientRect().bottom), tabsTop: Math.round(tabs.getBoundingClientRect().top),
                      docH: document.documentElement.scrollHeight, link: q.querySelector('.rp-link') && q.querySelector('.rp-link').textContent.trim()};
            }""")
            check("완료 화면 · 오늘도 해냈어요 + 성공 1일째 + 66일 중 1일째", done["cleared"] and done["line"] == "오늘도 해냈어요!" and done["top"] == "성공 1일째" and done["wcToday"] == "66일 중 1일째", done)
            check("완료 화면 · 360×780 한 화면 유지", done["docH"] <= 780 and done["cardBottom"] <= done["tabsTop"], [done["docH"], done["cardBottom"], done["tabsTop"]])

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
                          date: document.querySelector('.date-label').textContent.trim()} : null;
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
                      sub: document.querySelector('.today-hero-sub').textContent.trim(),
                      wcToday: document.querySelector('.wc-today').textContent.replace(/\\s+/g, ' ').trim(),
                      toast: document.getElementById('toast').textContent, banner: !!document.querySelector('.banner-up'),
                      hist: h.levelHistory, teamKey: TM.wakeTeamKey(h), bed: TM.wakeBedOf(h)};
            }""")
            check("다음 시간대로 당기기 → 2단계 · 6:40 기상", lv2["level"] == 2 and lv2["hero"] == "2단계 · 6:40 기상" and "6:40" in lv2["toast"], lv2)
            check("2단계 → 목표 취침 자동 23:40", lv2["bed"] == "23:40" and lv2["sub"] == "오늘 밤 취침 23:40", lv2["sub"])
            check("2단계 → 66일 중 5일째", lv2["wcToday"] == "66일 중 5일째", lv2["wcToday"])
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
              return {meta: root.querySelector('.ob-step-meta').textContent.trim(), val: document.getElementById('obGoal').value,
                big: Array.from(root.querySelectorAll('.ob .btn')).map(b => b.textContent.trim()),
                fine: root.querySelectorAll('.ob .fine').length,
                topBtns: Array.from(root.querySelectorAll('.ob-step-btn')).filter(b => !b.hidden).map(b => b.textContent.trim()),
                txt: root.textContent.replace(/\\s+/g, ' ').trim()};
            }""")
            check("수정 1/3: 목표 채워짐 · 큰 버튼 '다음' · '설계된 내용' 없음 · 상단 다음 숨김", ed1["meta"].startswith("1 / 3") and ed1["val"] == "아침 6시" and ed1["big"] == ["다음"] and ed1["fine"] == 0 and "설계된 내용" not in ed1["txt"] and ed1["topBtns"] == [], ed1)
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
                flow: root.querySelector('.wake-flow') && root.querySelector('.wake-flow').textContent.trim(),
                steps: Array.from(root.querySelectorAll('.rule5-step')).map(li => (li.querySelector('.rule5-lv').textContent.trim() + ' ' + li.querySelector('.rule5-text').textContent.trim()).replace(/\\s+/g, ' ').trim()),
                descs: Array.from(root.querySelectorAll('.road66-desc')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
                ranges: root.querySelectorAll('.road66-range').length,
                hasOldHint: txt.includes('지금 정하는 1단계가 첫 단계') || txt.includes('작은 시작이'),
                hasDegWords: ['무척 쉬움', '무척 어려움', '조금 어려움', '어려움', '쉬움', '중간'].some(w => txt.includes(w)),
                hasLongAct: txt.includes('알람에 거실 나와'),
                scroll: [ov.scrollHeight, ov.clientHeight],
                sw: document.documentElement.scrollWidth
              };
            }""")
            check("수정 2/3 = 온보딩 2/3와 같은 초미니멀 화면", ed["meta"] == "2 / 3" and ed["lead"] == "5일마다 10분씩 앞당겨요." and ed["card"] == 0 and ed["tabs"] == 0 and ed["inputs"] == 0 and ed["rule2"] == 0, ed)
            check("수정 2/3: 안내 2줄·난이도 없음 · 동작 한 줄 + 6단계 사다리", ed["hint"] == 0 and ed["deg"] == 0 and not ed["hasOldHint"] and not ed["hasDegWords"] and not ed["hasLongAct"] and ed["flow"] == "알람 → 거실 → 물 한 잔 마시고 기상" and ed["steps"] == ["1단계 6시 50분 기상", "2단계 6시 40분 기상", "3단계 6시 30분 기상", "4단계 6시 20분 기상", "5단계 6시 10분 기상", "6단계 6시 기상"], ed)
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
            page.get_by_role("button", name="아침 6시 30분", exact=True).click()
            check("칩 '아침 6시 30분' 클릭 → 입력칸에 그대로", page.input_value("#obGoal") == "아침 6시 30분", page.input_value("#obGoal"))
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
            page.get_by_role("button", name="아침 7시", exact=True).click()
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=3000)
            s7 = page.evaluate("""() => ({
              flow: document.querySelector('.wake-flow') && document.querySelector('.wake-flow').textContent.trim(),
              steps: Array.from(document.querySelectorAll('.rule5-step')).map(li => (li.querySelector('.rule5-lv').textContent.trim() + ' ' + li.querySelector('.rule5-text').textContent.trim()).replace(/\\s+/g, ' ').trim()),
              descs: Array.from(document.querySelectorAll('.road66-desc')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
              cells: Array.from(document.querySelectorAll('.road66-cell .road66-time')).map(x => x.textContent.trim())
            })""")
            check("7시 목표 사다리 '1단계 7시 50분 기상' ~ '6단계 7시 기상'", s7["steps"] == ["1단계 7시 50분 기상", "2단계 7시 40분 기상", "3단계 7시 30분 기상", "4단계 7시 20분 기상", "5단계 7시 10분 기상", "6단계 7시 기상"], s7["steps"])
            check("7시 목표 66일 흐름 자동 계산 (7:50 → 7:00 도착)", s7["descs"] == ["7:50 기상 (동작 익히기)", "7:00 기상 (습관 완성)"] and s7["cells"] == ["7:50", "7:40", "7:30", "7:20", "7:10", "7:00 도착"], s7)
            shot(page, "14-ladder-7am.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")
            h7 = page.evaluate("""() => { const h = TM.active(); return {when0: h.levels[0].when, act0: h.levels[0].action, when5: h.levels[5].when, bed: TM.wakeBedOf(h),
              hero: document.querySelector('.today-hero').textContent.trim(), sub: document.querySelector('.today-hero-sub').textContent.trim()}; }""")
            check("7시 목표 저장값 · 목표 취침 00:50 · 오늘 화면 1단계 · 7:50 기상", h7["when0"] == "아침 7시 50분 알람이 울리면" and h7["act0"].startswith("7시 50분") and h7["when5"] == "아침 7시 알람이 울리면" and h7["bed"] == "00:50" and h7["hero"] == "1단계 · 7:50 기상" and h7["sub"] == "오늘 밤 취침 00:50", h7)

            # 수정에서 목표 시각을 7시→6시로 바꾸면 사다리·저장값도 6시 기준으로 다시 계산
            page.locator(".top-actions [data-action='openSettings']").click()
            page.wait_for_selector(".page-overlay")
            page.locator(".hedit").first.click()
            page.wait_for_selector(".ob")
            page.get_by_role("button", name="아침 6시", exact=True).click()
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
