"""아침나무 라이브 QA — 모바일 390x844, Playwright Chromium.

사용: python3 qa/verify.py --base http://127.0.0.1:8765 [--out qa/shots]
콘솔 에러 0건과 핵심 플로우를 실제 클릭으로 확인한다.
  · 3단계 퀘스트 생성기 (1 캐릭터 → 2 퀘스트 코스 → 3 출발 신호)
  · 퀘스트 카드 (QUEST · LV, 게임 액션 버튼) — 상단 HUD 카드 제거 확인
  · 클리어 연출 (CLEAR 도장 · '작은 성공!' 플로팅 · 보상 플로팅 · XP 숫자 미표시) · 보너스 도전 없음(v20261218-21)
  · 기존 기능 회귀 (기록·난이도·실패 분석·정원·달력·코치·설정·백업·삭제·PWA)
"""
import argparse
import json
import pathlib
import sys
import time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--out", default="qa/shots")
    ap.add_argument("--tag", default="local")
    args = ap.parse_args()

    out = (ROOT / args.out)
    out.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip("/") + f"/?v={VERSION}"
    errors, pageerrors, failed = [], [], []
    checks = []

    def check(name, cond, extra=""):
        checks.append({"name": name, "ok": bool(cond), "extra": extra})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + extra) if extra and not cond else ""))

    def ob_step(page):
        txt = page.inner_text(".ob-step-meta b")
        return int(txt.split("/")[0].strip())

    def ob_goto(page, step):
        """설계 3단계 사이를 이전/다음 버튼으로 이동한다."""
        for _ in range(14):
            cur = ob_step(page)
            if cur == step:
                return True
            page.click('[data-action="%s"]' % ("obNext" if cur < step else "obPrev"))
            page.wait_for_timeout(220)
        return ob_step(page) == step

    def squash(txt):
        return "".join(str(txt).split())

    def xp_of(page):
        return page.evaluate("() => window.TM.xpOf(window.TM.active())")

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            locale="ko-KR",
            timezone_id="Asia/Seoul",
            is_mobile=True,
            has_touch=True,
        )
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.on("console", lambda m: errors.append({"type": m.type, "text": m.text}) if m.type == "error" else None)
        page.on("pageerror", lambda e: pageerrors.append(str(e)))
        page.on("requestfailed", lambda r: failed.append({"url": r.url, "err": r.failure}))

        # 이 실행은 'AI 연결 실패 → 기기 안 설계로 대체' 경로의 회귀 점검입니다.
        # (실제 Gemini 경로는 qa/verify_ai.py 에서 확인)
        page.route(
            "**/functions/v1/habit-ai",
            lambda route: route.fulfill(
                status=503,
                content_type="application/json",
                body=json.dumps({"ok": False, "error": "테스트: AI 연결 차단"}),
            ),
        )

        def shot(name):
            page.screenshot(path=str(out / f"{args.tag}-{name}.png"), full_page=False)

        # ---------- 1단계: 캐릭터 정하기 ----------
        page.goto(base, wait_until="networkidle")
        page.wait_for_selector("#obGoal", timeout=15000)
        shot("01-onboarding")
        check("최초 실행 온보딩 표시", page.locator("#obGoal").is_visible())
        check("상단 '퀘스트 설계' 제목 제거", page.locator(".ob-overlay .ov-title").count() == 0 and "퀘스트 설계" not in page.inner_text(".ob-overlay"))
        check("3단계 스테이지 바 표시 (1 / 3, 단계 이름 없음)",
              ob_step(page) == 1 and squash(page.inner_text(".ob-step-meta")) == "1/3" and
              all(x not in page.inner_text(".ob-steps") for x in ["캐릭터 정하기", "퀘스트 코스", "최소 기준"]),
              page.inner_text(".ob-steps"))
        check("1단계에는 '이전' 버튼 없음", page.locator('[data-action="obPrev"]').is_visible() is False)
        theme_1 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")

        page.fill("#obGoal", "매일 아침 6시 영어 공부 1시간")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fAct1")

        # ---------- 2단계: LV.1만 정하기 (LV.2~5는 레벨 업 때) ----------
        page.wait_for_timeout(250)
        shot("02-design-step2")
        check("AI 설계 후 2단계로 이동 (2 / 3)", ob_step(page) == 2 and squash(page.inner_text(".ob-step-meta")) == "2/3", str(ob_step(page)))
        theme_2 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("1단계→2단계 이동 시 테마 색 유지", theme_1.lower() == theme_2.lower(), f"{theme_1} → {theme_2}")
        design_text = page.inner_text(".ob")
        check("2단계 큰 제목 제거 → 안내 두 줄이 바로 시작 (v20261218-35)",
              page.locator(".ob h1").count() == 0 and "퀘스트" not in design_text and
              page.evaluate("() => { const ob = document.querySelector('.ob'); const lead = ob && ob.querySelector('.lead'); return !!(lead && ob.firstElementChild === lead); }"),
              page.inner_text(".ob")[:160])
        check("2단계 안내 문구 유지", "작은 성공들로 스스로에게 증명해보세요." in design_text
              and "LEVEL 1은 2분 안에 끝나는 크기로." not in design_text)
        lead_lines = [x.strip() for x in page.inner_text(".ob .lead").split("\n") if x.strip()]
        check("2단계 안내 문구 두 줄 분리 · 구체적으로 적어보세요",
              lead_lines == ["작은 성공들로 스스로에게 증명해보세요.",
                             "언제 · 어디서 · 어떤 행동을 할지 구체적으로 적어보세요."],
              str(lead_lines))
        check("2단계 위쪽 라벨·가이드·예시 문구 3줄 제거",
              all(x not in design_text for x in ["LV.1~5 퀘스트 코스", "가이드라인을 참고해서", "예) 언제"])
              and page.locator(".ob .fhint").count() == 0, design_text[:200])
        check("2단계 1~5단계 탭 제거 · 1단계 카드 1개만 표시",
              page.locator(".stage-tabs, .stage-tab").count() == 0 and
              page.locator(".stage-card").count() == 1 and page.locator("#fAct1").count() == 1 and page.locator("#fSize1, #fSize2, #fSize5, .stage-size").count() == 0,
              str(page.locator(".stage-card").count()))
        act1_0 = page.input_value("#fAct1")
        when1_0 = page.input_value("#fWhen1")
        where1_0 = page.input_value("#fWhere1")
        reward1_0 = page.input_value("#fReward1")
        head1 = squash(page.inner_text(".stage-card .stage-head"))
        ph_now = page.evaluate("() => ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => { const el = document.querySelector(s); return el ? (el.getAttribute('placeholder') || '') : null; })")
        check("2단계 입력칸(언제·어디서·행동·보상) 4개 모두 빈칸으로 시작 (v20261218-37)",
              act1_0 == "" and when1_0 == "" and where1_0 == "" and reward1_0 == "", f"{act1_0!r} / {when1_0!r} / {where1_0!r} / {reward1_0!r}")
        check("흐린 placeholder 예시: 언제·어디서·보상은 고정 가이드 문구, 행동은 추천 행동 (v20261219-41)",
              ph_now == ["매일 하는 습관(일) 뒤", "한 공간 한 가지 일만", "영어 음원 틀고 2분 따라 말하기", "자신을 위한 즉시적인 보상"], str(ph_now))
        lv1_act = ph_now[2]
        check("1단계 설계(2분) · 머리줄은 1단계 배지와 '2분 안에 끝나는 크기'만 (숫자·금액 입력칸 제거 v20261218-35)",
              lv1_act == "영어 음원 틀고 2분 따라 말하기" and head1 == "1단계2분안에끝나는크기", f"{head1} / {lv1_act}")
        check("기본 설계 1단계 언제·어디서 입력값은 비워 둠", when1_0 == "" and where1_0 == "", f"{when1_0} / {where1_0}")
        plan_inputs = page.locator(".stage-card .stage-plan .stage-cell").count()
        check("1단계 카드에 언제·어디서 입력칸", plan_inputs == 2 and page.locator(".stage-card .stage-act").count() == 1, str(plan_inputs))
        check("행동 아래 보상 입력칸",
              page.locator(".stage-card .stage-reward").count() == 1 and page.locator("#fReward1").count() == 1 and
              page.evaluate("() => { const a = document.querySelector('.stage-act'), r = document.querySelector('.stage-reward'); return !!(a && r && (a.compareDocumentPosition(r) & Node.DOCUMENT_POSITION_FOLLOWING)); }"))
        check("보상은 선택 입력 · 기본 설계에서는 빈 칸", reward1_0 == "", reward1_0)
        # 빈 채로 다음 → LV.1 입력 안내
        page.click('[data-action="obNext"]')
        page.wait_for_timeout(200)
        check("빈 채 다음 → 흐린 예시를 참고해 직접 적어 달라는 안내 (v20261218-37)",
              ob_step(page) == 2 and page.locator("#fAct1").count() == 1 and "흐린 예시를 참고해 1단계의 언제·어디서 칸에 직접 적어 주세요" in page.inner_text("#toast"),
              page.inner_text("#toast"))
        # LV.1 입력 (행동도 사용자가 직접 적는다)
        custom_when, custom_where = "아침 7시 기상 직후", "거실 창가에서"
        page.fill("#fWhen1", custom_when)
        page.fill("#fWhere1", custom_where)
        page.fill("#fAct1", lv1_act)
        page.fill("#fReward1", "좋아하는 커피 한 잔")

        # 1단계로 돌아가 색 선택 위치·'내가 되고 싶은 사람' 입력칸 제거 확인 후 다시 2단계로 (v20261218-31)
        page.click('[data-action="obPrev"]')
        page.wait_for_selector("#obGoal")
        page.wait_for_timeout(200)
        ident = page.evaluate("() => window.TM_DATA.TYPES.english.identity")
        step1_layout = page.evaluate("""() => {
          const bar = document.querySelector('.ob-steps').getBoundingClientRect();
          const theme = document.querySelector('.ob .theme-row');
          const goal = document.querySelector('#obGoal');
          const tr = theme ? theme.getBoundingClientRect() : null, gr = goal ? goal.getBoundingClientRect() : null;
          return { barBottom: Math.round(bar.bottom), themeTop: tr ? Math.round(tr.top) : -1,
                   themeAboveGoal: !!(tr && gr && tr.bottom <= gr.top + 1),
                   nearBar: !!(tr && tr.top >= bar.bottom && tr.top - bar.bottom <= 40),
                   hasIdentityInput: !!document.querySelector('#fIdentity'),
                   hasCharCard: !!document.querySelector('.char-card') };
        }""")
        page1_text = page.inner_text(".ob")
        shot("03-design-step1")
        theme_back = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("2단계→1단계 돌아와도 테마 색 유지", theme_back.lower() == theme_1.lower(), f"{theme_1} → {theme_back}")
        check("설계 1단계: 색 선택 칩이 진행 바 바로 아래 · 목표 입력칸 위로 이동 (v20261218-31)",
              step1_layout["themeAboveGoal"] and step1_layout["nearBar"] and
              step1_layout["hasIdentityInput"] is False and step1_layout["hasCharCard"] is False, str(step1_layout))
        check("설계 1단계: '내가 되고 싶은 사람' 입력칸·내 캐릭터 점선 박스 제거",
              "내가 되고 싶은 사람" not in page1_text and "내 캐릭터" not in page1_text and "정체성" not in page1_text)
        check("설계 1단계 리드: 목표를 구체적으로 작게 나눠야 실천하기 쉬워요.",
              "목표를 구체적으로 작게 나눠야 실천하기 쉬워요." in page.inner_text(".ob .lead"), page.inner_text(".ob .lead"))
        check("설계 1단계: 리드 1줄만 · 색 안내 문구·design-src 배지 제거 (v20261218-34)",
              page.inner_text(".ob .lead").strip() == "목표를 구체적으로 작게 나눠야 실천하기 쉬워요." and
              "이루고 싶은 걸 적으면" not in page1_text and "안 쓴 색이 자동으로 배정돼요" not in page1_text and
              page.locator(".ob .fhint, .design-src, .ob-src-row").count() == 0,
              f"{page.inner_text('.ob .lead')!r} / fhint {page.locator('.ob .fhint').count()}")
        check("1단계 색상 칩 6개", page.locator(".theme-chip").count() == 6, str(page.locator(".theme-chip").count()))
        check("정체성 문장은 유형/설계 결과로 자동 유지", bool(ident), ident)
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fAct1")
        page.wait_for_timeout(200)
        theme_2b = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("1단계→2단계 재이동 테마 색 유지", theme_2b.lower() == theme_1.lower(), f"{theme_1} → {theme_2b}")
        check("이전↔다음 이동해도 입력 유지",
              page.input_value("#fAct1") == lv1_act and page.input_value("#fWhen1") == custom_when and
              page.input_value("#fWhere1") == custom_where and page.input_value("#fReward1") == "좋아하는 커피 한 잔")

        # LV.1 다음 → 바로 3단계 (LV.2~5는 레벨 업 때 하나씩)
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        page.wait_for_timeout(250)
        shot("04-design-step3")
        theme_3 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("2단계→3단계 이동 시 테마 색 유지", theme_3.lower() == theme_1.lower(), f"{theme_1} → {theme_3}")
        check("LV.1 다음 → 바로 3단계 (3 / 3)",
              squash(page.inner_text(".ob-step-meta")) == "3/3" and page.locator("#fSize1, #fSize2, #fSize5, .stage-tab").count() == 0,
              page.inner_text(".ob-step-meta"))

        # ---------- 3단계: 환경 세팅·최종 목표 (최소 성공 기준은 1단계 행동 자동) ----------
        goal = page.input_value("#fGoal")
        field_order = page.evaluate("""() => Array.from(document.querySelectorAll('.ob .form-block .flabel'))
            .map(el => el.textContent.trim())""")
        check("3단계 항목 순서 · 맨 마지막이 최종 목표",
              bool(field_order) and field_order[-1] == "최종 목표" and field_order == ["환경 세팅", "최종 목표"], str(field_order))
        check("3단계 제목: 환경과 최종 목표를 정해요",
              squash(page.inner_text(".ob h1")) == "환경과최종목표를정해요", page.inner_text(".ob h1"))
        title_fit = page.evaluate("""() => {
          const h1 = document.querySelector('.ob h1');
          const r = h1.getBoundingClientRect();
          const range = document.createRange(); range.selectNodeContents(h1);
          const rects = Array.from(range.getClientRects()).filter(x => x.width > 0);
          const lineTops = [...new Set(rects.map(x => Math.round(x.top)))];
          const ov = document.querySelector('.ob-overlay');
          const cs = getComputedStyle(h1);
          return { lines: lineTops.length, height: Math.round(r.height), lineHeight: parseFloat(cs.lineHeight),
                   right: Math.round(rects.length ? Math.max(...rects.map(x => x.right)) : r.right),
                   vw: ov.clientWidth, scrollW: ov.scrollWidth };
        }""")
        check("3단계 제목 한 줄 · 가로 넘침 없음 (v20261218-37)",
              title_fit["lines"] == 1 and title_fit["height"] <= title_fit["lineHeight"] + 2 and
              title_fit["right"] <= title_fit["vw"] - 8 and title_fit["scrollW"] <= title_fit["vw"] + 1, str(title_fit))
        check("3단계 최소 성공 기준 입력칸·빠른 선택 칩 제거 · (1단계) 안내",
              page.locator("#fMin, .quick-chip").count() == 0 and
              "최소성공기준(1단계)" in squash(page.inner_text(".ob .lead")), page.inner_text(".ob .lead")[:120])
        step3_text = squash(page.inner_text(".ob"))
        check("환경 세팅 안내 문구",
              squash("어떤 습관을 삶의 큰 부분으로 만들고 싶다면 그와 관련된 신호를 자주 인지할 수 있는 환경을 만드세요.") in step3_text)
        env_texts = [page.input_value(f"#fEnv{i}") for i in range(1, 4)]
        env_checked = [page.is_checked(f"#envCb{i}") for i in range(0, 3)]
        check("영어 습관 환경 세팅 예시 3개", len(env_texts) == 3 and all(env_texts) and
              "교재" in env_texts[0] and "영어 앱" in env_texts[1] and "영어 문장" in env_texts[2], str(env_texts))
        check("환경 세팅 체크박스 3개 기본 선택", page.locator(".env-item .env-cb").count() == 3 and env_checked == [True, True, True], str(env_checked))
        check("최종 목표 입력칸이 저장 버튼 바로 위", page.evaluate("""() => {
          const blocks = Array.from(document.querySelectorAll('.ob .form-block'));
          const last = blocks[blocks.length - 1];
          const btn = document.querySelector('.ob [data-action="obSave"]');
          return last.querySelector('#fGoal') !== null && !!(last.compareDocumentPosition(btn) & Node.DOCUMENT_POSITION_FOLLOWING);
        }"""))
        # 둘째 환경 세팅은 해제, 셋째는 문구 수정
        page.click('label.env-box[for="envCb1"]')
        page.fill("#fEnv3", "거실 책상 위에 영어 책 펼쳐 두기")
        check("환경 세팅 체크 해제 시 행 스타일 반영",
              "is-on" not in (page.locator(".env-item").nth(1).get_attribute("class") or ""))
        check("3단계 항목 자동 설계", all([ident, goal, lv1_act]), f"{ident} / {goal} / {lv1_act}")

        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)

        # ---------- 오늘 화면: 상단 HUD 제거 + 습관 칩 + 퀘스트 카드 ----------
        shot("05-today")
        body = page.inner_text("#view-today")
        check("상단 HUD 카드 제거됨", page.locator(".quest-hud, #questHud, .hud-lv, .hud-streak, .hud-note, #xpFill, .xp-bar, .xp-fill").count() == 0)
        check("상단 HUD 문구 없음", all(x not in body for x in ["다음 LV까지", "오늘부터 시작", " / 100 XP", "오늘 퀘스트 0/1"]))
        first_child = page.evaluate("() => { const el = document.getElementById('view-today').firstElementChild; return el ? el.className : ''; }")
        check("헤더 바로 아래 퀘스트 카드가 먼저 (다중 습관 탭 줄 제거)", "quest-card" in first_child and page.locator("#view-today .chip-row, #view-today .chip, #view-today .other-quests").count() == 0, str(first_child))
        order = page.evaluate("""() => {
          const card = document.getElementById('questCard').getBoundingClientRect();
          const tb = document.getElementById('topbar').getBoundingClientRect();
          return {gapTop: Math.round(card.top - tb.bottom)};
        }""")
        check("헤더 → 퀘스트 카드가 바로 이어짐", 0 <= order["gapTop"] <= 30, str(order))
        quest_text = page.inner_text(".quest-card")
        check("퀘스트 카드 QUEST · LV 배지 제거", page.locator(".quest-badge").count() == 0 and "QUEST" not in quest_text, quest_text[:120])
        top_info = page.evaluate("""() => {
          const top = document.querySelector('.quest-card .quest-top'); if (!top) return null;
          const label = top.querySelector('.qt-label'), date = top.querySelector('.date-label'), edit = top.querySelector('.quest-edit');
          const t = top.getBoundingClientRect();
          const rr = edit ? edit.getBoundingClientRect() : null;
          const es = edit ? getComputedStyle(edit) : null;
          const tr = top.querySelector('.qt-topright');
          return { label: label ? label.textContent.trim() : '', labelCount: top.querySelectorAll('.qt-label').length,
                   date: date ? date.textContent.trim() : '',
                   edit: edit ? edit.textContent.trim() : '', editBorder: es ? es.borderTopWidth : '',
                   editBg: es ? es.backgroundColor : '',
                   rightAlign: rr ? Math.round(t.right - rr.right) : -99,
                   groupRight: tr ? Math.round(t.right - tr.getBoundingClientRect().right) : -99,
                   editAction: top.querySelectorAll('[data-action="editHabit"]').length };
        }""")
        check("오늘 카드 상단: 왼쪽 라벨 없음 · 오른쪽 '성공 0일째 · 수정'(오른쪽 정렬 · 테두리 없는 텍스트 버튼)",
              bool(top_info) and top_info["labelCount"] == 0 and top_info["date"] == "성공 0일째" and
              top_info["edit"] == "수정" and top_info["editAction"] == 1 and
              top_info["editBorder"] == "0px" and top_info["editBg"] in ("rgba(0, 0, 0, 0)", "transparent") and
              abs(top_info["rightAlign"]) <= 4 and abs(top_info["groupRight"]) <= 4, str(top_info))
        check("상단 라벨·문장 영역 정리 (옛 eyebrow · '내가 되고 싶은 사람' 라벨 · 날짜/요일 표기 없음)",
              page.locator(".quest-card .eyebrow, .quest-card .qt-label").count() == 0 and
              "월 " not in quest_text and "요일" not in quest_text and
              "내가 되고 싶은 사람" not in quest_text, quest_text[:160])
        check("오늘 카드에서 최종 목표 줄 제거", page.locator(".quest-card .goal-line").count() == 0 and "최종 목표" not in quest_text, quest_text[:200])
        ident_info = page.evaluate("""() => {
          const h1 = document.querySelector('.quest-card .identity h1'); if (!h1) return null;
          const cs = getComputedStyle(h1); const rect = h1.getBoundingClientRect();
          const card = document.getElementById('questCard').getBoundingClientRect();
          return { text: h1.textContent.trim(), align: cs.textAlign, font: parseFloat(cs.fontSize),
                   weight: parseInt(cs.fontWeight, 10), family: cs.fontFamily,
                   centerDelta: Math.round((rect.left + rect.right) / 2 - (card.left + card.right) / 2) };
        }""")
        check("오늘 카드에 되고 싶은 사람 문장 표시 (가운데 정렬·세리프 500·읽기 좋은 크기)",
              bool(ident_info) and ident_info["text"] == "“나는 매일 영어를 공부하는 사람이다”" and
              "나는 매일 영어를 공부하는 사람이다" in body and ident_info["align"] == "center" and
              ident_info["weight"] == 500 and "Noto Serif KR" in ident_info["family"] and
              16 <= ident_info["font"] <= 20.5 and
              abs(ident_info["centerDelta"]) <= 2, str(ident_info))
        top_follow = page.evaluate("""() => {
          const top = document.querySelector('.quest-card .quest-top');
          const id = document.querySelector('.quest-card .identity');
          const r = id.getBoundingClientRect(), t = top.getBoundingClientRect();
          return {gap: Math.round(r.top - t.bottom), firstChildClass: id.firstElementChild.tagName};
        }""")
        check("상단 라벨 아래에 문장이 이어짐",
              top_follow["firstChildClass"] == "H1" and -4 <= top_follow["gap"] <= 24, str(top_follow))
        check("오늘 미션 머리말: 1단계 · 오늘의 작은 행동 (칩 배지 없음)",
              page.inner_text(".today-mission-box .tm-kicker").strip() == "1단계 · 오늘의 작은 행동" and
              "영어 음원 틀고 2분 따라 말하기" in body and
              page.locator(".today-mission-box .lv-chip, .today-mission-box .qp-chip").count() == 0)
        plan_text = squash(page.inner_text(".tm-plan")) if page.locator(".tm-plan").count() else ""
        check("오늘 미션 부제: 언제·어디서 깔끔한 텍스트 한 줄 (동그란 칩 없음)",
              page.locator(".quest-card .tm-plan").count() == 1 and
              page.locator(".quest-card .qp-chip").count() == 0 and
              custom_when.replace(" ", "") in plan_text and custom_where.replace(" ", "") in plan_text and "·" in plan_text, plan_text)
        mission = page.evaluate("""() => {
          const box = document.querySelector('.today-mission-box'); if (!box) return null;
          const act = box.querySelector('.today-action'), cs = getComputedStyle(act), bs = getComputedStyle(box);
          const range = document.createRange(); range.selectNodeContents(act);
          const lines = new Set(Array.from(range.getClientRects()).filter(x => x.width > 1).map(x => Math.round(x.top))).size;
          const timeEl = box.querySelector('.tm-time');
          const kicker = box.querySelector('.tm-kicker'), kcs = kicker ? getComputedStyle(kicker) : null;
          const planEl = box.querySelector('.tm-plan');
          const kr = kicker.getBoundingClientRect(), pr = planEl.getBoundingClientRect(), ar = act.getBoundingClientRect();
          return { action: act.textContent.trim(), fs: parseFloat(cs.fontSize), fw: parseInt(cs.fontWeight, 10),
                   lines: lines, radius: parseFloat(bs.borderRadius), borderW: bs.borderTopWidth,
                   bg: bs.backgroundColor, lvChips: box.querySelectorAll('.lv-chip').length,
                   kicker: kicker ? kicker.textContent.trim() : '', kickerColor: kcs ? kcs.color : '',
                   time: timeEl ? timeEl.textContent.trim() : '', timeCount: box.querySelectorAll('.tm-time').length,
                   boxText: box.innerText,
                   gapKP: Math.round(pr.top - kr.bottom), gapPA: Math.round(ar.top - pr.bottom),
                   actLH: Math.round(parseFloat(cs.lineHeight) / parseFloat(cs.fontSize) * 100) / 100,
                   padTop: parseFloat(bs.paddingTop), padBottom: parseFloat(bs.paddingBottom),
                   order: !!(kicker.compareDocumentPosition(planEl) & Node.DOCUMENT_POSITION_FOLLOWING) &&
                          !!(planEl.compareDocumentPosition(act) & Node.DOCUMENT_POSITION_FOLLOWING) };
        }""")
        check("오늘 미션 박스: 테두리 없는 옅은 틴트 면 + 21px/700 행동 · '예상 소요 시간' 줄 없음 (v20261218-23)",
              bool(mission) and mission["action"] == "영어 음원 틀고 2분 따라 말하기" and
              20 <= mission["fs"] <= 21.5 and 600 <= mission["fw"] <= 700 and mission["lines"] == 1 and
              mission["radius"] >= 14 and mission["borderW"] == "0px" and (mission["bg"].startswith("rgb(") or mission["bg"].startswith("color(")) and
              mission["bg"] != "rgba(0, 0, 0, 0)" and
              mission["lvChips"] == 0 and mission["kicker"] == "1단계 · 오늘의 작은 행동" and
              mission["timeCount"] == 0 and mission["time"] == "" and "예상 소요 시간" not in mission["boxText"] and mission["order"], str(mission))
        check("오늘 미션 박스 3줄 간격 넓힘(v20261218-24): 라벨→언제/어디서 ≥6px · →행동 ≥8px · 행동 줄간격 ≥1.4 · 위아래 여백",
              bool(mission) and mission["gapKP"] >= 6 and mission["gapPA"] >= 8 and mission["actLH"] >= 1.38 and
              mission["padTop"] >= 12 and mission["padBottom"] >= 12, str(mission))
        env_saved = page.evaluate("""() => { const h = window.TM.active(); return { envs: h.envs, checked: h.envChecked, env: h.environment }; }""")
        check("선택·수정한 환경 세팅이 습관 데이터에 저장",
              env_saved["checked"] == [True, False, True] and env_saved["envs"][2] == "거실 책상 위에 영어 책 펼쳐 두기" and
              env_saved["envs"][0] in env_saved["env"] and env_saved["envs"][2] in env_saved["env"] and env_saved["envs"][1] not in env_saved["env"],
              str(env_saved))
        check("오늘 화면에서 「전날 밤 준비」·「이 습관의 설계」 카드 제거",
              page.locator("#view-today .prep-card, #view-today .detail-list").count() == 0 and
              "이 습관의 설계" not in body and "전날 밤 준비" not in body and "환경 세팅" not in body, body[:200])
        def env_is_open():
            return page.evaluate("() => !!document.querySelector('#questCard .env-card.is-open')")

        def set_env(want):
            if env_is_open() != want:
                page.click('[data-action="toggleEnv"]')
                page.wait_for_timeout(280)

        # 환경 카드는 기본 펼침(v20261217-19)이라, '한 화면에' 검증은 접은 상태에서 본다.
        set_env(False)
        tree_info = page.evaluate("""() => {
          const t = document.querySelector('#questCard .quest-tree');
          if (!t) return null;
          const r = t.getBoundingClientRect(), cs = getComputedStyle(t);
          const btn = document.querySelector('#questCard .btn-game').getBoundingClientRect();
          const row = document.querySelector('#questCard .btn-row').getBoundingClientRect();
          const link = document.querySelector('#questCard .quest-link').getBoundingClientRect();
          const card = document.getElementById('questCard').getBoundingClientRect();
          const tab = document.getElementById('tabbar').getBoundingClientRect();
          const note = document.querySelector('#questCard .tree-note');
          const days = document.querySelector('#questCard .stage-days');
          return { h: Math.round(r.height), svg: !!t.querySelector('svg'), stageName: t.getAttribute('data-stage-name'),
                   days: days ? days.textContent.trim() : '', note: note ? note.textContent.trim() : '',
                   boxBorder: cs.borderTopWidth, boxBg: cs.backgroundColor,
                   btnBottom: Math.round(btn.bottom), rowBottom: Math.round(row.bottom),
                   linkBottom: Math.round(link.bottom), cardBottom: Math.round(card.bottom), tabTop: Math.round(tab.top),
                   vh: window.innerHeight, docH: document.documentElement.scrollHeight, scrollY: window.scrollY, dataStage: t.getAttribute('data-stage') };
        }""")
        check("오늘 카드 성장 나무: 테두리·배경 박스 없이 SVG만 (높이 88~120px)",
              bool(tree_info) and tree_info["svg"] and 88 <= tree_info["h"] <= 120 and
              tree_info["boxBorder"] == "0px" and tree_info["boxBg"] == "rgba(0, 0, 0, 0)", str(tree_info))
        check("성장 단계 헤드: '습관 성장 단계'만 · 'N일 실천' 없음(v20261218-23) · 나무 아래 한 줄 (씨앗)",
              tree_info["stageName"] == "씨앗" and tree_info["dataStage"] == "0" and
              tree_info["days"] == "" and page.locator("#questCard .stage-days").count() == 0 and
              "일 실천" not in page.inner_text("#questCard .stage-head") and
              tree_info["note"] == "작은 행동이 나를 키우고 있어요." and
              "습관 성장 단계" in page.inner_text("#questCard .stage-head") and
              page.locator("#questCard .qt-stage, #questCard .qt-days").count() == 0, str(tree_info))
        check("하단 2탭(오늘 / 모임) · 성장·긴 코치 화면 제거 · 상단 코치 버튼",
              page.locator("#tabbar .tab").count() == 2 and squash(page.inner_text("#tabbar")) == "오늘모임" and
              page.locator("#view-growth, #view-coach, .tree-tile, .stat-grid").count() == 0 and page.locator('[data-action="openCoach"]').count() == 1)
        check("390×844 첫 화면: 카드·버튼·링크가 탭바 위 한 화면에",
              tree_info["linkBottom"] <= tree_info["tabTop"] and tree_info["docH"] <= tree_info["vh"] + 1 and tree_info["scrollY"] == 0, str(tree_info))
        set_env(True)
        env390 = page.evaluate("""() => {
          const c = document.querySelector('#questCard .env-card');
          const m = document.querySelector('#questCard .today-mission-box').getBoundingClientRect();
          const s = document.querySelector('#questCard .stage-head').getBoundingClientRect();
          const cr = c.getBoundingClientRect();
          return { open: c.classList.contains('is-open'), rows: c.querySelectorAll('.env-row').length,
                   between: Math.round(cr.top) >= Math.round(m.bottom) && Math.round(cr.bottom) <= Math.round(s.top),
                   overflowX: document.documentElement.scrollWidth > innerWidth,
                   cardOverflow: c.scrollWidth > c.clientWidth + 1,
                   rowH: Math.round(c.querySelector('.env-row').getBoundingClientRect().height),
                   hasEdit: !!c.querySelector('.env-edit') };
        }""")
        check("390×844 환경 카드 펼침: 미션 박스 아래·성장 단계 위 · 3개 항목 · 가로 넘침 없음",
              env390["open"] and env390["rows"] == 3 and env390["between"] and not env390["overflowX"] and
              not env390["cardOverflow"] and env390["rowH"] >= 28 and env390["hasEdit"], str(env390))
        set_env(False)
        saved_rewards = page.evaluate("() => window.TM.active().levels.map(l => l.reward || '')")
        check("레벨별 보상 저장 (1단계 입력, 2~5단계 빈 칸 허용)",
              saved_rewards == ["좋아하는 커피 한 잔", "", "", "", ""], str(saved_rewards))
        saved_levels = page.evaluate("() => window.TM.active().levels.map(l => ({label: l.label, locked: !!l.locked, action: l.action, when: l.when, where: l.where}))")
        check("2~5단계는 잠김 상태로 추천값 보관",
              [x["locked"] for x in saved_levels] == [False, True, True, True, True] and
              [x["label"] for x in saved_levels] == ["2분", "5분", "10분", "20분", "60분"] and all(x["action"] for x in saved_levels), str(saved_levels))
        check("최소 성공 기준은 1단계 행동 자동 저장", page.evaluate("() => { const h = window.TM.active(); return h.minSuccess === h.levels[0].action && h.minSuccess === '" + lv1_act + "'; }"), str(page.evaluate("() => ({min: window.TM.active().minSuccess, act: window.TM.active().levels[0].action})")))
        check("오늘 카드 진행 바: 1단계는 구체 크기 · 미래 2~5단계는 n단계 잠김",
              [x.strip() for x in page.locator(".ladder-labels span").all_inner_texts()] == ["2분", "2단계", "3단계", "4단계", "5단계"],
              str([x.strip() for x in page.locator(".ladder-labels span").all_inner_texts()]))
        check("환경 세팅 예시가 유형별 11종에 모두 3개씩 존재", page.evaluate("""() => Object.values(window.TM_DATA.TYPES).every(t => Array.isArray(t.envs) && t.envs.length === 3 && t.envs.every(x => typeof x === 'string' && x.length >= 6))"""))
        check("실행 버튼 3개 (클리어/최소/쉬어가기)", page.locator("#view-today .actions .btn").count() == 3)
        btn_h = page.evaluate("() => { const b = document.querySelector('.btn-game'); const r = b.getBoundingClientRect(); return {h: Math.round(r.height), shadow: getComputedStyle(b).boxShadow}; }")
        check("게임 액션 버튼 입체감(높이·그림자)", btn_h["h"] >= 56 and "rgb" in btn_h["shadow"], str(btn_h))

        # 360×780 좁은 화면에서도 카드·버튼이 스크롤 없이 한 화면에
        page.set_viewport_size({"width": 360, "height": 780})
        page.wait_for_timeout(350)
        fit360 = page.evaluate("""() => {
          const r = s => { const el = document.querySelector(s); if (!el) return null; const b = el.getBoundingClientRect(); return Math.round(b.bottom); };
          return { vh: innerHeight, topbar: r('#topbar'), chips: r('#view-today .chip-row'), card: r('#questCard'), tree: r('#questTree'),
                   btn: r('#questCard .btn-game'), row: r('#questCard .btn-row'), link: r('#questCard .quest-link'),
                   tab: r('#tabbar'), vh: innerHeight, docH: document.documentElement.scrollHeight, scrollY: window.scrollY };
        }""")
        shot("13b-today-360x780")
        check("360×780 첫 화면: 나무·버튼·링크까지 탭바 위 스크롤 없이 들어옴",
              bool(fit360) and fit360["link"] is not None and fit360["link"] <= fit360["tab"] and fit360["tab"] <= fit360["vh"] and
              fit360["docH"] <= fit360["vh"] + 1 and fit360["scrollY"] == 0, str(fit360))
        set_env(True)
        env360 = page.evaluate("""() => {
          const c = document.querySelector('#questCard .env-card');
          const row = c.querySelector('.env-row');
          return { open: c.classList.contains('is-open'), rows: c.querySelectorAll('.env-row').length,
                   overflowX: document.documentElement.scrollWidth > innerWidth,
                   cardOverflow: c.scrollWidth > c.clientWidth + 1,
                   rowH: Math.round(row.getBoundingClientRect().height),
                   textW: Math.round(row.querySelector('.env-t').getBoundingClientRect().width) };
        }""")
        check("360×780 환경 카드 펼침: 3개 항목 · 글이 잘리지 않고 가로 넘침 없음",
              env360["open"] and env360["rows"] == 3 and not env360["overflowX"] and not env360["cardOverflow"] and
              env360["rowH"] >= 28 and env360["textW"] >= 150, str(env360))
        set_env(False)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(250)

        # ---------- 습관을 위한 환경 만들기 (기본 펼침 · 접기/펼치기 토글) ----------
        # v20261217-19: 접어 두지 않고 처음부터 펼쳐서 보여 줍니다(새로고침·완료 화면 포함).
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=15000)
        page.wait_for_timeout(450)
        env_default = page.evaluate("""() => {
          const c = document.querySelector('#questCard .env-card');
          if (!c) return null;
          const r = c.getBoundingClientRect();
          const head = c.querySelector('.env-head');
          const bar = c.querySelector('.env-bar span');
          const m = document.querySelector('#questCard .today-mission-box').getBoundingClientRect();
          const s = document.querySelector('#questCard .stage-head').getBoundingClientRect();
          return { h: Math.round(r.height), open: c.classList.contains('is-open'),
                   hasBody: !!c.querySelector('.env-body'), expanded: head.getAttribute('aria-expanded'),
                   count: (c.querySelector('.env-count') || {}).textContent || '',
                   title: (c.querySelector('.env-k') || {}).textContent || '',
                   rows: c.querySelectorAll('.env-row').length,
                   note: (c.querySelector('.env-note') || {}).textContent || '',
                   hasEdit: !!c.querySelector('.env-edit'),
                   barW: bar ? bar.style.width : '',
                   between: Math.round(r.top) >= Math.round(m.bottom) && Math.round(r.bottom) <= Math.round(s.top) };
        }""")
        check("환경 만들기 카드: 미션 박스와 성장 단계 사이 · 첫 진입부터 펼침",
              bool(env_default) and env_default["title"] == "습관을 위한 환경 만들기" and env_default["between"] and
              env_default["open"] and env_default["hasBody"] and env_default["expanded"] == "true" and
              env_default["rows"] == 3 and env_default["count"] == "0/3" and env_default["barW"] == "0%" and
              env_default["note"] == "의지보다 환경이 좋은 습관을 만들어요." and env_default["hasEdit"] and
              env_default["h"] > 120, str(env_default))
        page.click('[data-action="toggleEnv"]')
        page.wait_for_timeout(280)
        env_folded = page.evaluate("""() => {
          const c = document.querySelector('#questCard .env-card');
          const head = c.querySelector('.env-head');
          return { open: c.classList.contains('is-open'), hasBody: !!c.querySelector('.env-body'),
                   expanded: head.getAttribute('aria-expanded'),
                   h: Math.round(c.getBoundingClientRect().height) };
        }""")
        check("접기 버튼: 한 줄로 접히고 aria-expanded=false", 
              not env_folded["open"] and not env_folded["hasBody"] and env_folded["expanded"] == "false" and
              env_folded["h"] <= 40, str(env_folded))
        page.click('[data-action="toggleEnv"]')
        page.wait_for_timeout(280)
        env_open = page.evaluate("""() => {
          const c = document.querySelector('#questCard .env-card');
          const head = c.querySelector('.env-head');
          return { open: c.classList.contains('is-open'), expanded: head.getAttribute('aria-expanded'),
                   rows: c.querySelectorAll('.env-row').length,
                   h: Math.round(c.getBoundingClientRect().height) };
        }""")
        check("다시 펼치기: 진행률 바 + 3개 체크 항목 + 안내 문구 + 수정 버튼",
              env_open["open"] and env_open["expanded"] == "true" and env_open["rows"] == 3 and
              env_open["h"] > 120 and page.locator('.env-card .env-note').count() == 1 and
              page.locator('.env-card .env-edit').count() == 1, str(env_open))
        page.click('.env-row[data-idx="0"]')
        page.wait_for_timeout(300)
        env_checked = page.evaluate("""() => {
          const c = document.querySelector('#questCard .env-card');
          const h = window.TM.active();
          const k = window.TM.dkey(window.TM.today());
          const bar = c.querySelector('.env-bar span');
          return { count: (c.querySelector('.env-count') || {}).textContent || '',
                   on: c.querySelectorAll('.env-row.is-on').length,
                   barW: bar ? bar.style.width : '',
                   done: h.envDone ? h.envDone[k] : null,
                   pressed: c.querySelector('.env-row[data-idx="0"]').getAttribute('aria-pressed') };
        }""")
        check("환경 항목 체크 → 오늘 날짜로 저장(1/3 · 33% · 취소선)",
              env_checked["count"] == "1/3" and env_checked["on"] == 1 and env_checked["barW"].startswith("33") and
              env_checked["done"] == [True, False, False] and env_checked["pressed"] == "true", str(env_checked))
        shot("13c-env-open")
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=15000)
        page.wait_for_timeout(400)
        env_reload = page.evaluate("""() => {
          const c = document.querySelector('#questCard .env-card');
          const k = window.TM.dkey(window.TM.today());
          const h = window.TM.active();
          return { count: (c.querySelector('.env-count') || {}).textContent || '',
                   open: c.classList.contains('is-open'), done: h.envDone ? h.envDone[k] : null };
        }""")
        check("새로고침 뒤에도 오늘 환경 체크 유지 · 카드는 기본 펼침",
              env_reload["count"] == "1/3" and env_reload["open"] and env_reload["done"] == [True, False, False], str(env_reload))
        # 설계(3단계)의 환경 세팅과 같은 데이터를 쓰는지 — 수정으로 문구를 바꾸면 카드에도 반영
        old_env_text = page.inner_text('.env-row[data-idx="0"] .env-t')
        page.click('.env-edit')
        page.wait_for_selector("#fEnv1", timeout=8000)
        check("환경 카드 수정 → 3단계 설계의 환경 세팅 칸이 기존 문구로 열림",
              ob_step(page) == 3 and page.input_value("#fEnv1") == old_env_text, old_env_text + " / " + page.input_value("#fEnv1"))
        page.fill("#fEnv1", "책상 위에 영어 책과 이어폰 놓아 두기")
        page.click('[data-action="obSave"]')
        page.wait_for_selector("#questCard", timeout=8000)
        page.wait_for_timeout(400)
        env_synced = page.evaluate("""() => ({ env0: window.TM.active().envs[0], card: document.querySelector('#questCard .env-card').innerText }) """)
        check("환경 문구 수정이 카드·데이터에 함께 반영",
              env_synced["env0"] == "책상 위에 영어 책과 이어폰 놓아 두기" and "책상 위에 영어 책과 이어폰 놓아 두기" in env_synced["card"], str(env_synced)[:200])
        check("설계 저장 뒤에도 카드는 펼친 상태 유지",
              page.evaluate("() => !!document.querySelector('#questCard .env-card.is-open')"))
        page.wait_for_timeout(200)

        # ---------- 클리어 연출 ----------
        xp_before = xp_of(page)
        page.click('[data-action="recordDone"]')
        page.wait_for_selector(".fx-layer .quest-stamp", timeout=4000)
        stamp_now = page.inner_text(".fx-layer .quest-stamp")
        has_float = page.locator(".fx-float").count() == 1
        sparks = page.locator(".spark").count()
        shot("06-clear-fx")
        check("클리어 즉시 CLEAR 도장", stamp_now.strip() == "CLEAR!", stamp_now)
        check("클리어 플로팅 문구 '작은 성공!' (XP 숫자 없음)", has_float and page.inner_text(".fx-float").strip() == "작은 성공!", page.inner_text(".fx-float") if has_float else "")
        check("클리어 즉시 나무 물주기·반짝임 연출",
              page.locator(".quest-tree.is-watering").count() == 1 and page.locator(".tree-drop").count() >= 3 and page.locator(".tree-spark").count() >= 3)
        check("반짝임 연출", sparks >= 8, str(sparks))
        # ---------- 보상 선물상자 연출 (v20261217-19) ----------
        page.wait_for_selector(".gift-layer .gift-box", timeout=4000)
        gift_pop = page.evaluate("""() => {
          const l = document.querySelector('.gift-layer');
          const r = l.querySelector('.gift-box').getBoundingClientRect();
          return { layer: !!l, open: l.classList.contains('is-open'),
                   boxW: Math.round(r.width), boxH: Math.round(r.height),
                   rewardFloat: document.querySelectorAll('.fx-layer .reward-float').length };
        }""")
        check("완료 순간 보상 선물상자가 톡 튀어나옴(카드 안 보상 알약은 대신 숨김)",
              bool(gift_pop) and gift_pop["boxW"] > 60 and gift_pop["boxH"] > 50 and gift_pop["rewardFloat"] == 0, str(gift_pop))
        shot("06b-gift-pop")
        page.wait_for_timeout(1150)
        gift_open = page.evaluate("""() => {
          const l = document.querySelector('.gift-layer');
          const lid = l.querySelector('.gift-lid');
          const card = l.querySelector('.gift-card');
          const ok = l.querySelector('.gift-ok');
          const title = l.querySelector('.gift-reward');
          return { open: l.classList.contains('is-open'), ready: l.classList.contains('is-ready'),
                   lidOpen: getComputedStyle(lid).transform !== 'none',
                   k: (l.querySelector('.gift-k') || {}).textContent || '',
                   reward: (title || {}).textContent || '',
                   sub: (l.querySelector('.gift-sub') || {}).textContent || '',
                   cardShown: parseFloat(getComputedStyle(card).opacity) > .9,
                   okShown: parseFloat(getComputedStyle(ok).opacity) > .9 && getComputedStyle(ok).pointerEvents === 'auto',
                   sparks: l.querySelectorAll('.gift-spark').length,
                   bodyLock: getComputedStyle(document.body).overflow };
        }""")
        check("선물상자 뚜껑이 열리고 설정한 보상이 반짝이며 나타남 + 확인 버튼",
              gift_open["open"] and gift_open["ready"] and gift_open["lidOpen"] and
              gift_open["k"] == "오늘의 보상" and gift_open["reward"] == "좋아하는 커피 한 잔" and
              gift_open["cardShown"] and gift_open["okShown"] and gift_open["sparks"] >= 12 and
              gift_open["bodyLock"] == "hidden", str(gift_open))
        shot("06c-gift-open")
        page.click(".gift-ok")
        page.wait_for_timeout(420)
        gift_closed = page.evaluate("""() => ({ layers: document.querySelectorAll('.gift-layer').length,
          overflow: getComputedStyle(document.body).overflow,
          cleared: !!document.querySelector('.quest-card.is-cleared') })""")
        check("확인을 누르면 선물상자가 닫히고 완료 화면으로 이어짐",
              gift_closed["layers"] == 0 and gift_closed["overflow"] == "visible" and gift_closed["cleared"], str(gift_closed))
        page.wait_for_selector(".quest-card.is-cleared .record-panel", timeout=6000)
        page.wait_for_timeout(350)
        shot("07-cleared")
        env_open_clear = page.evaluate("() => !!document.querySelector('#questCard .env-card.is-open')")
        check("완료 화면에서도 환경 카드는 펼친 기본 상태", env_open_clear)
        set_env(False)   # 완료 블록 자체의 '한 화면' 검증은 환경 카드를 접고 본다
        clear_fit = page.evaluate("""() => {
          const c = document.getElementById('questCard').getBoundingClientRect();
          const t = document.getElementById('tabbar').getBoundingClientRect();
          return { cardBottom: Math.round(c.bottom), tabTop: Math.round(t.top), scrollY: window.scrollY };
        }""")
        check("390×844 완료 화면: 완료 블록·오늘 기록 보기가 탭바 위 한 화면에(환경 카드 접음)",
              clear_fit["cardBottom"] <= clear_fit["tabTop"] and clear_fit["scrollY"] == 0, str(clear_fit))
        page.set_viewport_size({"width": 360, "height": 780})
        page.wait_for_timeout(320)
        clear_fit360 = page.evaluate("""() => {
          const c = document.getElementById('questCard').getBoundingClientRect();
          const t = document.getElementById('tabbar').getBoundingClientRect();
          return { cardBottom: Math.round(c.bottom), tabTop: Math.round(t.top), scrollY: window.scrollY };
        }""")
        check("360×780 완료 화면: 완료 블록이 탭바 위에 들어옴(환경 카드 접음)",
              clear_fit360["cardBottom"] <= clear_fit360["tabTop"], str(clear_fit360))
        set_env(True)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(260)
        xp_after = xp_of(page)
        body = page.inner_text("#view-today")
        check("클리어 뒤 상단 라벨: 실제 성공 횟수 '성공 1일째' (D+ 경과일 표기 없음)",
              page.inner_text(".quest-card .date-label").strip() == "성공 1일째" and
              "D+" not in page.inner_text(".quest-card .quest-top"),
              page.inner_text(".quest-card .quest-top"))
        check("클리어 후 카드에 완료 패널 유지 · CLEAR 도장 없음",
              page.locator(".quest-card.is-cleared .record-panel").count() == 1 and
              page.locator(".quest-card .quest-stamp, .quest-card.is-cleared .quest-stamp").count() == 0)
        check("내부 XP 계산 유지 (+20)", xp_after - xp_before == 20, f"{xp_before} → {xp_after}")
        check("완료 화면에 XP 숫자 표시 없음", page.locator(".xp-got").count() == 0 and "XP" not in body, body[:200])
        qs1 = page.evaluate("() => window.TM.todayQuests()")
        check("오늘 퀘스트 1/1 클리어 (데이터)", qs1["cleared"] == 1 and qs1["total"] == 1, str(qs1))
        check("클리어 뒤에도 상단 HUD 없음", page.locator(".quest-hud").count() == 0)
        check("완료 기록 표시 (가운데 정렬 · 오늘도 해냈어요! · LEVEL 요약 줄 없음)",
              "오늘도 해냈어요!" in body and "LEVEL 1 · 2분 실천 완료" not in body and
              page.locator(".quest-card .record-sub").count() == 0 and "적당했어요" not in body and
              page.evaluate("() => getComputedStyle(document.querySelector('.record-panel')).textAlign") == "center",
              body[:200])
        check("완료 카드: '오늘도 해냈어요!' 바로 아래에 '오늘 기록 보기'만 (체감 난이도 질문·칩·내일 안내 없음, v20261218-29)",
              page.evaluate("() => { const h = document.querySelector('.quest-card .rp-head'); return !!(h && h.nextElementSibling && h.nextElementSibling.classList.contains('rp-link')); }") and
              page.locator(".quest-card .diff-pick, .quest-card .diff-chip, .quest-card .rp-next, .quest-card [data-action=\"pickDifficulty\"]").count() == 0 and
              "오늘의 실천은 어땠나요" not in page.inner_text(".quest-card") and
              "내일" not in page.inner_text(".record-panel"), page.inner_text(".record-panel")[:200])
        check("첫 클리어 후 나무가 씨앗 → 새싹으로 성장",
              page.get_attribute("#questCard .quest-tree", "data-stage") == "1" and
              page.get_attribute("#questCard .quest-tree", "data-stage-name") == "새싹")
        reward_got = page.inner_text(".quest-card .reward-got") if page.locator(".quest-card .reward-got").count() else ""
        check("클리어 후 카드 완료 영역에 🎁 보상 알약 없음 (v20261218-20 제거)",
              page.locator(".quest-card .reward-got").count() == 0 and reward_got == "", reward_got)
        page.click('[data-action="openHabitRecordSheet"]')
        page.wait_for_selector(".sheet")
        sheet_txt = page.inner_text(".sheet")
        check("오늘 기록 자세히에 보상 표시", "🎁 보상" in sheet_txt and "좋아하는 커피 한 잔" in sheet_txt, sheet_txt[:120])
        check("오늘 기록 보기 시트: 상태·단계·실행 시간·보상만 · 체감 난이도·이유 행 없음 (v20261218-29)",
              "체감 난이도" not in sheet_txt and "아주 쉬웠어요" not in sheet_txt and "이유" not in sheet_txt and
              "레벨" not in sheet_txt and "LEVEL" not in sheet_txt and "1단계" in sheet_txt and
              all(x in sheet_txt for x in ["상태", "단계", "실행 시간", "🎁 보상"]), sheet_txt[:240])
        check("오늘 기록 보기 시트 안에 '다시 기록하기' · 카드에는 링크 없음",
              page.locator('.sheet [data-action="openRecord"]').count() == 1 and
              page.locator('#questCard [data-action="openRecord"]').count() == 0 and
              page.locator('#questCard .rp-link').count() == 1)
        page.click('[data-action="closeSheet"]')
        page.wait_for_timeout(200)

        # ---------- 체감 난이도 질문·보너스 도전 제거 확인 (v20261218-21 · v20261218-29) ----------
        shot("08-cleared-clean")
        easy_txt = page.inner_text("#questCard")
        check("완료 화면에 난이도 칩·질문·내일 안내 줄 없음",
              page.locator(".diff-chip, .diff-pick, .rp-next, [data-action=\"pickDifficulty\"]").count() == 0 and
              "오늘의 실천은 어땠나요" not in easy_txt and "내일" not in easy_txt, easy_txt[:300])
        check("완료 화면에 보너스 도전 줄·버튼 없음",
              page.locator(".bonus-mini, .btn-bonus, [data-action=\"bonusChallenge\"]").count() == 0, easy_txt[:300])
        check("보너스 문구가 화면 어디에도 남지 않음",
              "보너스" not in easy_txt and "한 단계 더 도전해" not in easy_txt and "LV.2 · " not in easy_txt,
              easy_txt[:400])
        check("완료 카드에 LEVEL 요약 줄 없음 (v20261218-23)",
              page.locator(".quest-card .record-sub").count() == 0 and "LEVEL 1 · 2분 실천 완료" not in easy_txt,
              easy_txt[:300])
        shot("09-easy-no-bonus")
        log = page.evaluate("() => window.TM.logOf(window.TM.active().id, window.TM.dkey(window.TM.today()))")
        check("완료 기록에 bonus 표시 없음", not log.get("bonus"), str(log))

        # 다시 기록 → 오늘 기록 보기 시트 → 다시 기록하기 → 오늘의 기록 시트 → 조금만 (최소 기준 달성)
        page.click('[data-action="openHabitRecordSheet"]')
        page.wait_for_selector('.sheet [data-action="openRecord"]')
        page.click('.sheet [data-action="openRecord"]')
        page.wait_for_selector(".sheet h3")
        page.wait_for_timeout(320)
        rec_sheet = page.inner_text(".sheet")
        rec_style = page.evaluate("""() => {
          const h1 = document.querySelector('#questCard .identity h1');
          const h3 = document.querySelector('.sheet h3');
          const a = getComputedStyle(h1), b = getComputedStyle(h3);
          return { sheetTitle: h3.textContent.trim(), idFamily: a.fontFamily, idWeight: parseInt(a.fontWeight, 10),
                   sheetFamily: b.fontFamily, sheetWeight: parseInt(b.fontWeight, 10),
                   linkText: (document.querySelector('.sheet .sheet-link') || {}).textContent || '' };
        }""")
        shot("09b-record-sheet")
        check("오늘의 기록 시트: NaN·undefined 없이 선택지 3개와 닫기 버튼 표시",
              rec_style["sheetTitle"] == "오늘은 어땠어요?" and "NaN" not in rec_sheet and "undefined" not in rec_sheet and
              page.locator(".sheet .choice").count() == 3 and rec_style["linkText"].strip() == "닫기" and
              "완료했어요!" in rec_sheet and "조금만 했어요." in rec_sheet and "오늘은 못 했어요." in rec_sheet, rec_sheet[:240])
        rec_desc = page.evaluate("""() => {
          const d = document.querySelector('.sheet .choice[data-action="pickDone"] .desc');
          const h = window.TM.active(); const lv = (h.levels || [])[h.currentLevel - 1] || {};
          return { desc: d ? d.textContent.trim() : '', action: String(lv.action || '').trim(), label: String(lv.label || '').trim() };
        }""")
        check("오늘의 기록 시트 '완료했어요!' 아래 문구는 행동만 — 앞쪽 단계 크기 라벨('2분 ·') 없음 (v20261219-41)",
              bool(rec_desc["action"]) and rec_desc["desc"] == rec_desc["action"] and rec_desc["desc"] == lv1_act and
              " · " not in rec_desc["desc"] and (rec_desc["label"] + " · ") not in rec_sheet, str(rec_desc))
        check("정체성 문구 글씨체·굵기 = '오늘은 어땠어요?' 시트 제목과 동일 (Noto Serif KR · 500)",
              rec_style["idFamily"] == rec_style["sheetFamily"] and
              rec_style["idWeight"] == rec_style["sheetWeight"] == 500 and
              "Noto Serif KR" in rec_style["idFamily"], str(rec_style))
        page.click('[data-action="pickPartial"]')
        page.wait_for_selector("#partialMin")
        page.wait_for_timeout(300)
        page.locator('.min-check').click()
        page.fill("#partialMin", "2")
        page.click('[data-action="savePartial"]')
        page.wait_for_selector('.quest-card .rp-head:has-text("최소 습관 달성")', timeout=8000)
        page.wait_for_timeout(300)
        body = page.inner_text("#view-today")
        log = page.evaluate("() => window.TM.logOf(window.TM.active().id, window.TM.dkey(window.TM.today()))")
        check("최소 성공 기준 달성 인정", "최소 습관 달성" in body)
        check("최소 달성 카드에도 LEVEL 요약 줄 없음 · 바로 아래 '오늘 기록 보기' (v20261218-29)",
              page.locator(".quest-card .record-sub").count() == 0 and
              page.locator(".quest-card .diff-pick, .quest-card .diff-chip, .quest-card .rp-next").count() == 0 and
              page.evaluate("() => { const h = document.querySelector('.quest-card .rp-head'); return !!(h && h.nextElementSibling && h.nextElementSibling.classList.contains('rp-link')); }"))
        check("다시 기록해도 bonus 표시 없음 (v20261218-21)", "bonus" not in log, str(log))
        check("최소 달성도 완료 패널로 표시 (CLEAR 도장 없음)",
              page.locator(".record-panel.is-cleared").count() == 1 and "CLEAR!" not in body)
        shot("10-partial")

        # ---------- 실패 원인 분석 ----------
        page.click('[data-action="openHabitRecordSheet"]')
        page.wait_for_selector('.sheet [data-action="openRecord"]')
        page.click('.sheet [data-action="openRecord"]')
        page.click('[data-action="pickMissed"]')
        page.wait_for_selector('[data-action="pickReason"]')
        shot("11-reasons")
        page.click('[data-action="pickReason"][data-key="forgot"]')
        page.wait_for_selector(".quote-box")
        page.wait_for_timeout(300)
        sheet_text = page.inner_text(".sheet")
        check("실패 원인별 맞춤 해결책", "깜빡했어요" in sheet_text and "실패한 것이 아니라" in sheet_text)
        check("실패 원인 분석 시트에 두 번 거르기 경고 박스 미노출 (v20261219-41)",
              page.locator(".sheet .skip-warn").count() == 0 and
              "두 번 거르는 것은 새로운 습관의 시작이에요." not in sheet_text)
        check("습관 크기/신호 즉시 수정 연결", page.locator('[data-action="fixSignal"]').is_visible() and page.locator('[data-action="fixLevel"]').is_visible())
        shot("12-solution")
        page.click('[data-action="fixSignal"]')
        page.wait_for_selector("#fWhen1")
        check("수정 화면이 기존 값으로 열림 (2단계)", ob_step(page) == 2 and page.input_value("#fWhen1") == custom_when and page.input_value("#fWhere1") == custom_where)
        page.click('[data-action="closeOb"]')
        page.wait_for_selector(".today-card")
        check("미실천 기록 유지", "오늘은 못 했어요" in page.inner_text("#view-today"))

        # ---------- 오늘 화면 정리: 카드 제거 후에도 수정 버튼으로 편집 가능 ----------
        check("전날 밤 준비·이 습관의 설계 카드 제거 유지",
              page.locator("#view-today .prep-card, #view-today .detail-list").count() == 0)
        page.click('#view-today .quest-edit')
        page.wait_for_selector("#obGoal")
        check("퀘스트 카드 수정 버튼 → 습관 수정 열림", page.locator(".ob-overlay").count() == 1 and page.input_value("#obGoal") == goal)
        page.click('[data-action="closeOb"]')
        page.wait_for_selector(".today-card")
        check("수정 닫으면 오늘 카드 유지", page.locator(".quest-tree").count() == 1)
        shot("13-today-clean")
        # ---------- 성장 탭 제거 확인 ----------
        check("성장 탭·정원 화면 제거 (하단은 오늘·모임 2탭)", page.locator("#view-growth, .tree-tile, .stat-grid").count() == 0 and "성장" not in page.inner_text("#tabbar"))

        # ---------- AI 코치: 간단 시트(캐릭터 + 한마디 + 저장하기) ----------
        page.click('[data-action="openCoach"]')
        page.wait_for_selector(".coach-overlay #coachText")
        page.wait_for_timeout(400)
        check("AI 코치 버튼 → 간단 모달 열림", page.locator(".coach-overlay").count() == 1 and page.locator('[data-action="saveCoachNote"]').count() == 1)
        check("코치 캐릭터 1개 표시", page.locator(".coach-char svg").count() == 1)
        check("코치 모달은 캐릭터·한마디 칸·저장 버튼만 (긴 리포트 제외)",
              page.locator(".coach-overlay .report-lead, .coach-overlay .bars, .coach-overlay .insight, .coach-overlay .ai-card, .coach-overlay .diff-grid").count() == 0 and
              page.locator(".coach-overlay textarea").count() == 1 and page.locator(".coach-overlay button").count() <= 5,
              str(page.locator(".coach-overlay button").count()))
        page.wait_for_timeout(900)
        status_txt = page.inner_text(".coach-status") if page.locator(".coach-status").count() else ""
        check("AI 연결 실패 시에도 직접 적을 수 있게 안내", "AI 연결" in status_txt or "직접" in status_txt, status_txt)
        page.fill("#coachText", "오늘은 2분만 해도 충분해요.")
        page.click('[data-action="saveCoachNote"]')
        page.wait_for_timeout(300)
        check("코치 한마디 저장하기 → 토스트", "저장했어요" in page.inner_text("#toast"), page.inner_text("#toast"))
        check("저장된 조언이 코치 시트·데이터에 보관",
              "오늘은 2분만 해도 충분해요." in page.inner_text(".coach-saved") and
              page.evaluate("() => window.TM.coachMemo().text") == "오늘은 2분만 해도 충분해요.")
        shot("15-coach-simple")
        page.click('[data-action="closeCoach"]')
        page.wait_for_selector(".today-card")
        check("코치 시트 닫으면 오늘 카드 유지", page.locator(".coach-overlay").count() == 0 and page.locator("#questCard").count() == 1)

        # ---------- 설정 ----------
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        page.wait_for_timeout(300)
        s = page.inner_text(".page-overlay")
        shot("16-settings")
        check("설정: 전날 밤 준비/백업", all(x in s for x in ["전날 밤 준비", "JSON으로 백업", "백업 복원"]))
        check("설정: 화면 언어 토글 제거", "화면 언어" not in s and "English" not in s)
        check("설정: 미지원 기능 명시", all(x in s for x in ["서버 동기화", "Gemini", "백그라운드 푸시", "미지원"]))
        check("설정: Gemini AI 연결 상태 표시", "Gemini AI" in s and "연결" in s)

        sw_box = page.locator(".switch").first.bounding_box()
        check("토글 히트 영역 48px 이상", bool(sw_box) and sw_box["height"] >= 48 and sw_box["width"] >= 48, str(sw_box))
        check("토글 초기 ON", page.is_checked("#evEnabled"))
        page.locator(".set-row.row-toggle .rk").first.click()
        page.wait_for_timeout(250)
        check("라벨(행 전체) 탭 → OFF", not page.is_checked("#evEnabled"))
        page.locator(".switch").first.tap()
        page.wait_for_timeout(250)
        check("스위치 탭 → 다시 ON", page.is_checked("#evEnabled"))
        check("토글 상태 저장", page.evaluate("() => window.TM.get().evening.enabled") is True)

        # ---------- 한 번에 한 습관: 새 습관 추가 버튼 없음 ----------
        check("설정에 새 습관 추가 버튼 제거(한 번에 한 습관)",
              page.locator('[data-action="addHabit"]').count() == 0 and "새 습관 만들기" not in s and "이 습관 초기화하고 새로 만들기" in s)
        page.click('[data-action="closeSettings"]')
        page.wait_for_selector(".today-card")

        # ---------- 모임 탭: 상황 공유 + 댓글 피드백 (실서버) ----------
        GROUP_LOADED = "() => { const g = document.querySelector('#view-group'); if (!g) return false; if (g.querySelector('.group-offline')) return true; if (g.querySelectorAll('.cheer-card').length > 0) return true; const e = g.querySelector('.group-card .empty'); return !!e && !/불러오는/.test(e.textContent); }"
        page.click('.tab[data-view="group"]')
        page.wait_for_selector("#view-group")
        page.wait_for_selector(".group-card", timeout=8000)
        page.wait_for_function(GROUP_LOADED, timeout=12000)
        page.wait_for_timeout(300)
        shot("17-group")
        check("모임 탭 = 이미 해내고 있는 사람들의 모임, 기본 선택은 내 습관 '영어'",
              page.locator(".group-chip.is-on").inner_text().strip() == "영어" and "영어 잘하는 사람들" in page.inner_text(".group-card") and
              "이미 해내고 있는 사람들의 모임" in page.inner_text("#view-group") and
              "내 상황을 나누고, 서로에게 피드백을 남겨요." in page.inner_text("#view-group"),
              page.inner_text("#view-group")[:140])
        sub_info = page.evaluate("() => { const p = document.querySelector('.page-head p'); const cs = getComputedStyle(p); return { text: p.textContent.trim(), h: p.getBoundingClientRect().height, lh: parseFloat(cs.lineHeight), sw: p.scrollWidth, cw: p.clientWidth }; }")
        check("모임 부제목 간결 문구 · 390px 한 줄",
              sub_info["text"] == "내 상황을 나누고, 서로에게 피드백을 남겨요." and
              sub_info["h"] <= sub_info["lh"] * 1.4 and sub_info["sw"] <= sub_info["cw"] + 1, str(sub_info))
        page.set_viewport_size({"width": 360, "height": 780})
        page.wait_for_timeout(300)
        sub360 = page.evaluate("() => { const p = document.querySelector('.page-head p'); const cs = getComputedStyle(p); return { h: p.getBoundingClientRect().height, lh: parseFloat(cs.lineHeight), sw: p.scrollWidth, cw: p.clientWidth }; }")
        check("360px 모임 부제목도 한 줄", sub360["h"] <= sub360["lh"] * 1.4 and sub360["sw"] <= sub360["cw"] + 1, str(sub360))
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(250)
        check("모임 카테고리 칩 필터 제공", page.locator(".group-chip").count() == 11 and all(x in page.inner_text(".group-chips") for x in ["운동", "아침기상", "독서", "영어", "저축", "마음챙김"]))
        composer = page.evaluate("""() => { const t = document.querySelector('#groupInput'); const b = document.querySelector('[data-action=\"submitStory\"]'); const tg = document.querySelector('#groupHabitToggle'); return { tag: t && t.tagName, max: t && t.maxLength, ph: t && t.placeholder, btn: b && b.innerText.trim(), toggle: !!tg, checked: tg && tg.checked, label: document.querySelector('.habit-toggle') && document.querySelector('.habit-toggle').innerText }; }""")
        check("상황 공유 = 여러 줄 textarea(최대 500자) · 상황 남기기 버튼",
              composer["tag"] == "TEXTAREA" and composer["max"] == 500 and "요즘 잘 안 되는 점이나 오늘 시도한 작은 변화" in composer["ph"] and composer["btn"] == "상황 남기기", str(composer))
        check("내 습관·성공일수 함께 표시 토글 기본 ON · 현재 습관 미리보기",
              composer["toggle"] and composer["checked"] and "내 습관·성공일수 함께 표시" in composer["label"] and "🌳" in composer["label"] and "성공" in composer["label"], str(composer))
        check("내 습관 안내 표시", page.locator(".group-me").count() == 1 and "🌳" in page.inner_text(".group-me") and "성공" in page.inner_text(".group-me"), page.inner_text(".group-me"))
        # ---------- 모임 닉네임 변경 ----------
        nick_btn = page.locator('[data-action="openNickEdit"]')
        check("모임 배지 옆 닉네임 변경 버튼",
              nick_btn.count() == 1 and "닉네임 변경" in nick_btn.inner_text() and "✎" in nick_btn.inner_text(),
              nick_btn.inner_text() if nick_btn.count() else "")
        before_nick = page.evaluate("() => localStorage.getItem('tinyme.nick.v1') || ''")
        nick_btn.click()
        page.wait_for_selector("#nickInput")
        check("닉네임 변경 시트 · 현재 닉네임 표시",
              bool(before_nick) and page.input_value("#nickInput") == before_nick and "닉네임" in page.inner_text(".sheet"), before_nick)
        shot("17a-nick-sheet")
        new_nick = "햇살맘"
        page.fill("#nickInput", new_nick)
        page.click('[data-action="saveNick"]')
        page.wait_for_selector(".sheet", state="detached")
        page.wait_for_timeout(300)
        check("닉네임 저장 → localStorage · 모임 버튼에 반영",
              page.evaluate("() => localStorage.getItem('tinyme.nick.v1')") == new_nick and
              new_nick in (page.locator('[data-action="openNickEdit"]').get_attribute("aria-label") or ""),
              page.locator('[data-action="openNickEdit"]').get_attribute("aria-label") or "")
        server_offline = page.locator(".group-offline").count() > 0
        stamp = str(int(time.time()))[-5:]
        qa_msg = "요즘 영어가 잘 안 돼요 " + stamp + ".\n아침에 일어나서 5분만 해보려고 해요."
        page.fill("#groupInput", qa_msg)
        check("상황 글자 수 표시", str(len(qa_msg)) + " / 500" in page.inner_text("#groupCount"), page.inner_text("#groupCount"))
        page.click('[data-action="submitStory"]')
        page.wait_for_timeout(1500)
        cards_text = page.inner_text(".group-list")
        check("여러 줄 상황 남기기 → 목록에 실제 저장·표시", ("요즘 영어가 잘 안 돼요 " + stamp) in cards_text and "5분만 해보려고 해요." in cards_text, cards_text[:200])
        story_card = page.locator(".cheer-card", has_text=("요즘 영어가 잘 안 돼요 " + stamp)).first
        check("글 카드에 익명 닉네임 표시", page.locator(".cheer-card .cheer-nick").count() >= 1 and len(story_card.locator(".cheer-nick").inner_text().strip()) >= 2)
        check("새 상황 글에 바꾼 닉네임 반영", story_card.locator(".cheer-nick").inner_text().strip() == new_nick, story_card.locator(".cheer-nick").inner_text())
        ws = story_card.locator(".cheer-msg").evaluate("el => getComputedStyle(el).whiteSpace")
        check("여러 줄 본문 줄바꿈 유지", story_card.locator(".cheer-msg").inner_text().strip() == qa_msg and ws == "pre-wrap", ws + " / " + story_card.locator(".cheer-msg").inner_text())
        badge_txt = story_card.locator(".cheer-badge").inner_text().strip()
        active_title = page.evaluate("() => window.TM.active().title")
        check("글 카드 상단에 내 습관명 · 성공 N일째 배지", "🌳" in badge_txt and active_title in badge_txt and "성공" in badge_txt and "일째" in badge_txt, badge_txt)
        check("글 카드에 작성 시간 표시", bool(story_card.locator(".cheer-time").inner_text().strip()), story_card.locator(".cheer-time").inner_text())
        check("모임 서버 연결 상태(실패 시 로컬·안내)", (not server_offline and page.locator(".group-offline").count() == 0) or page.locator(".group-offline").count() == 1, "offline" if server_offline else "server")
        before_like = int(story_card.locator(".cheer-like b").inner_text().strip())
        story_card.locator(".cheer-like").click()
        page.wait_for_timeout(400)
        after_like = int(page.locator(".cheer-card", has_text=("요즘 영어가 잘 안 돼요 " + stamp)).first.locator(".cheer-like b").inner_text().strip())
        check("👏 응원해요 좋아요 증가", after_like == before_like + 1, f"{before_like} → {after_like}")
        # ---------- 댓글 피드백 실제 저장 ----------
        story_card = page.locator(".cheer-card", has_text=("요즘 영어가 잘 안 돼요 " + stamp)).first
        check("💬 피드백 버튼 표시 (접힘)", story_card.locator(".cheer-feedback").count() == 1 and "피드백" in story_card.locator(".cheer-feedback").inner_text() and story_card.locator(".cheer-comments").count() == 0)
        story_card.locator(".cheer-feedback").click()
        page.wait_for_timeout(300)
        check("피드백 펼치면 댓글 입력창·남기기 버튼 표시", story_card.locator(".cheer-comments").count() == 1 and story_card.locator(".comment-input").count() == 1 and story_card.locator(".comment-submit").inner_text().strip() == "남기기" and "아직 피드백이 없어요" in story_card.inner_text())
        qa_comment = "저도 같이 해봐요! " + stamp
        story_card.locator(".comment-input").fill(qa_comment)
        story_card.locator(".comment-submit").click()
        page.wait_for_timeout(1500)
        story_card = page.locator(".cheer-card", has_text=("요즘 영어가 잘 안 돼요 " + stamp)).first
        check("댓글 피드백 남기기 → 글 아래 목록에 실제 저장·표시", story_card.locator(".comment-item").count() == 1 and qa_comment in story_card.locator(".comment-item").first.inner_text(), story_card.locator(".comment-list").inner_text() if story_card.locator(".comment-list").count() else "")
        check("댓글에 바꾼 닉네임 표시", story_card.locator(".comment-item .comment-nick").inner_text().strip() == new_nick, story_card.locator(".comment-item .comment-nick").inner_text())
        check("💬 피드백 개수 1로 갱신", "1" in story_card.locator(".cheer-feedback b").inner_text(), story_card.locator(".cheer-feedback").inner_text())
        shot("17c-group-feedback")
        page.locator(".group-chip", has_text="운동").click()
        page.wait_for_timeout(900)
        page.wait_for_function(GROUP_LOADED, timeout=12000)
        exercise_text = page.inner_text(".group-card")
        check("모임 칩 필터 전환", page.locator(".group-chip.is-on").inner_text().strip() == "운동" and "운동 잘하는 사람들" in exercise_text, exercise_text[:100])
        check("운동 모임 기존 글·실천 배지 유지", "오늘도 운동열심히" in exercise_text and "화이팅" in exercise_text and "일째 실천" in exercise_text, exercise_text[:220])
        shot("17b-group-exercise")
        page.locator(".group-chip", has_text="영어").click()
        page.wait_for_timeout(900)
        page.wait_for_function(GROUP_LOADED, timeout=12000)
        story_card = page.locator(".cheer-card", has_text=("요즘 영어가 잘 안 돼요 " + stamp)).first
        check("영어 모임으로 돌아오면 남긴 상황·피드백 수 유지", story_card.count() == 1 and "1" in story_card.locator(".cheer-feedback b").inner_text())
        page.click('.tab[data-view="today"]')
        page.wait_for_selector("#questCard")
        check("모임 → 오늘 탭 전환", page.locator("#view-today").is_visible() and page.locator("#view-group").is_hidden())

        # ---------- 백업 다운로드 ----------
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        with page.expect_download(timeout=8000) as dl:
            page.click('[data-action="exportData"]')
        download = dl.value
        path = out / f"{args.tag}-backup.json"
        download.save_as(str(path))
        data = json.loads(path.read_text())
        check("JSON 백업 파일 생성", download.suggested_filename.endswith(".json") and len(data["habits"]) == 1, download.suggested_filename)
        page.click('[data-action="closeSettings"]')

        # ---------- 새로고침 후 영속성 ----------
        xp_before_reload = page.evaluate("() => window.TM.xpOf(window.TM.active())")
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)
        check("localStorage 영속 저장(습관 1개)", page.evaluate("() => window.TM.habits().length") == 1)
        body = page.inner_text("#view-today")
        check("기록/준비 체크 영속", any(x in body for x in ["최소 습관 달성", "오늘도 해냈어요!", "완료했어요", "오늘은 못 했어요"]))
        xp_now = page.evaluate("() => window.TM.xpOf(window.TM.active())")
        check("XP도 새로고침 뒤 유지", xp_now == xp_before_reload, f"{xp_before_reload} → {xp_now}")
        page.click('.tab[data-view="group"]')
        page.wait_for_selector(".group-card")
        page.wait_for_function(GROUP_LOADED, timeout=12000)
        page.wait_for_timeout(300)
        check("새로고침 뒤에도 상황 글 유지", ("요즘 영어가 잘 안 돼요 " + stamp) in page.inner_text(".group-list"))
        story_card = page.locator(".cheer-card", has_text=("요즘 영어가 잘 안 돼요 " + stamp)).first
        story_card.locator(".cheer-feedback").click()
        page.wait_for_timeout(300)
        check("새로고침 뒤에도 댓글 피드백 유지", story_card.locator(".comment-item").count() == 1 and qa_comment in story_card.locator(".comment-item").first.inner_text(), story_card.locator(".comment-list").inner_text() if story_card.locator(".comment-list").count() else "")
        page.click('.tab[data-view="today"]')
        page.wait_for_selector("#questCard")

        # ---------- 기본 설계 엔진 (독서·다이어트·저축) ----------
        designs = page.evaluate("""() => {
          const pick = (g) => { const d = window.TM.design(g); return { type: d.type, sizes: d.levels.map(l => l.label), mins: d.levels.map(l => l.minutes), acts: d.levels.map(l => l.action), whens: d.levels.map(l => l.when), wheres: d.levels.map(l => l.where), ident: d.identity, rewards: d.levels.map(l => l.reward || '') }; };
          return { reading: pick('매일 책 30페이지 읽기'), diet: pick('살을이번달5kg빼고싶어'), saving: pick('한달에 200만원 저축하기'), exercise: pick('매일 운동하기'), tidy: pick('집 안 깔끔하게 정리하기'), english: pick('매일 아침 6시 영어 공부 1시간') };
        }""")
        dr = designs["reading"]; dd = designs["diet"]; ds = designs["saving"]; dx = designs["exercise"]; dt = designs["tidy"]; de = designs["english"]
        check("독서 목표 → 페이지 단위 설계", dr["type"] == "reading" and dr["sizes"] == ["1페이지", "3페이지", "10페이지", "15페이지", "30페이지"], str(dr["sizes"]))
        check("독서 기본 설계: 기본 베이스 '책 펼쳐 N쪽 읽기' · 쪽수만 증가 · 장소 없음 (v20261219-41)",
              dr["acts"] == ["책 펼쳐 1쪽 읽기", "책 펼쳐 3쪽 읽기", "책 펼쳐 10쪽 읽기", "책 펼쳐 15쪽 읽기", "책 펼쳐 30쪽 읽기"], str(dr["acts"]))
        check("운동 기본 설계: 'N분 걷기' 순수 행동 — 공원·집 근처 같은 장소 중복 없음·시간만 증가 (v20261219-41)",
              dx["type"] == "exercise" and dx["sizes"] == ["2분", "5분", "10분", "20분", "30분"] and
              all("공원" not in (a + b) for a, b in zip(dx["acts"], dx["wheres"] + [""])) and
              dx["acts"] == ["2분 걷기", "5분 걷기", "10분 걷기", "20분 걷기", "30분 걷기"], str(dx))
        check("정리 기본 설계: 기본 베이스 '보이는 물건 N개 제자리에 두기' · 1단계 2분 이하 (v20261218-34)",
              dt["type"] == "tidy" and dt["sizes"] == ["1개", "3개", "5개", "10개", "15개"] and dt["mins"][0] <= 2 and
              dt["acts"] == ["보이는 물건 1개 제자리에 두기", "보이는 물건 3개 제자리에 두기", "보이는 물건 5개 제자리에 두기", "보이는 물건 10개 제자리에 두기", "보이는 물건 15개 제자리에 두기"], str(dt))
        check("영어 기본 설계: 기본 베이스 '영어 음원 틀고 N분 따라 말하기' · 2·5·10·20·60분 (v20261218-34)",
              de["type"] == "english" and de["sizes"] == ["2분", "5분", "10분", "20분", "60분"] and
              de["acts"] == ["영어 음원 틀고 2분 따라 말하기", "영어 음원 틀고 5분 따라 말하기", "영어 음원 틀고 10분 따라 말하기", "영어 음원 틀고 20분 따라 말하기", "영어 음원 틀고 60분 따라 말하기"], str(de))
        check("다이어트: LEVEL 1·5·15·30·45분 설계", dd["type"] == "diet" and dd["sizes"] == ["1분", "5분", "15분", "30분", "45분"], str(dd["sizes"]))
        check("다이어트: 기본 베이스 '식후 N분 걷기' · 시간만 증가 (v20261218-34)",
              dd["acts"] == ["식후 1분 걷기", "식후 5분 걷기", "식후 15분 걷기", "식후 30분 걷기", "식후 45분 걷기"] and "가벼운" in dd["ident"], str(dd["acts"]))
        check("저축: 월 200만원 → 하루 단위 금액", ds["type"] == "saving" and ds["sizes"] == ["1,000원", "3,000원", "10,000원", "30,000원", "67,000원"], str(ds["sizes"]))
        check("저축: 기본 베이스 '하루 N원 저축하기' · 금액만 증가 (v20261218-34)",
              ds["acts"] == ["하루 1,000원 저축하기", "하루 3,000원 저축하기", "하루 10,000원 저축하기", "하루 30,000원 저축하기", "하루 67,000원 저축하기"], str(ds["acts"]))
        check("기본 설계 언제·어디서는 모두 비워 둠", all(x == "" for x in dr["whens"] + dr["wheres"] + dd["whens"] + dd["wheres"] + ds["whens"] + ds["wheres"] + dx["whens"] + dx["wheres"] + dt["whens"] + dt["wheres"] + de["whens"] + de["wheres"]))
        check("기본 설계 보상도 빈 칸", all(x == "" for x in dr["rewards"] + dd["rewards"] + ds["rewards"] + dx["rewards"] + dt["rewards"] + de["rewards"]))

        # ---------- 행동 칸 장소 중복 제거 (v20261219-41) ----------
        all_acts = page.evaluate("""() => {
          const goals = ['매일 아침 6시 영어 공부 1시간', '매일 책 30페이지 읽기', '매일 운동하기', '한달에 200만원 저축하기', '살을이번달5kg빼고싶어', '매일 물 8잔 마시기', '매일 10분 일기 쓰기', '집 안 깔끔하게 정리하기', '매일 10분 명상하기', '자기 성장 10분'];
          const out = {};
          goals.forEach(g => { const d = window.TM.design(g); out[d.type] = d.levels.map(l => l.action); });
          return out;
        }""")
        place_words = ["집 근처", "집근처", "책상 위", "내 방", "방에서", "침실", "거실", "주방", "식탁", "욕실", "현관", "소파", "카페", "공원", "도서관", "매트 위"]
        dups = {t: [a for a in acts if any(p in a for p in place_words)] for t, acts in all_acts.items()}
        dups = {t: v for t, v in dups.items() if v}
        check("기본 템플릿 10종 행동(action) 문구에 장소 표현 없음 — 장소는 어디서(where)에만 (v20261219-41)",
              len(all_acts) == 10 and len(dups) == 0, str(dups))
        strip_ai = page.evaluate("""() => {
          const mk = (type, acts, wheres, whens, goal, unit) => ({ type, identity: '나는 매일 몸을 움직이는 사람이다', goal, unit: unit || '분',
            levels: acts.map((a, i) => ({ action: a, amount: [2, 5, 10, 20, 30][i], minutes: [2, 5, 10, 20, 30][i], reward: '', when: (whens && whens[i]) || '저녁 식사 후', where: (wheres && wheres[i]) || '집 근처에서' })),
            signal: '저녁 식사를 마치면', environment: '운동화를 현관에 꺼내 두기', envs: ['운동화와 운동복을 현관에 꺼내 두기', '스마트폰에 운동 알람 설정하기', '외출용 가방 미리 정리해 두기'], minSuccess: acts[0], prep: ['운동화 챙기기', '물 챙기기', '옷 챙기기'] });
          const ex = window.TM.designFromAI('매일 운동하기', mk('exercise', ['집 근처 2분 걷기', '집 근처 5분 걷기', '집 근처 10분 걷기', '집 근처 20분 걷기', '집 근처 30분 걷기'], Array(5).fill('집 근처에서'), null, '매일 운동하기'));
          const rd = window.TM.designFromAI('한 달에 책 2권 읽기', mk('reading', ['책상 위 책 펼쳐 1쪽 읽기', '책상 위 책 펼쳐 3쪽 읽기', '책상 위 책 펼쳐 10쪽 읽기', '책상 위 책 펼쳐 15쪽 읽기', '책상 위 책 펼쳐 20쪽 읽기'], Array(5).fill('내 방 책상에서'), null, '한 달에 책 2권 읽기', '페이지'));
          const wr = window.TM.designFromAI('매일 10분 일기 쓰기', mk('writing', ['내 방 책상에 앉아 2분 일기 쓰기', '내 방 책상에 앉아 4분 일기 쓰기', '내 방 책상에 앉아 6분 일기 쓰기', '내 방 책상에 앉아 8분 일기 쓰기', '내 방 책상에 앉아 10분 일기 쓰기'], Array(5).fill('내 방 책상 앞에서'), null, '매일 10분 일기 쓰기'));
          const wk = window.TM.designFromAI('매일 오전 6시에 일찍 일어나기', mk('wake', ['밤 11시 폰 거실에 올려두기', '11시 전 불 끄고 눕기', '6시 알람에 거실 나와 물 한 잔', '6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기', '6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기'], ['거실 충전기 앞', '침실 침대 위에서', '거실 정수기 앞에서', '거실 식탁에서', '거실 소파에서'], ['잠들기 전 밤 11시 전', '밤 11시 전', '아침 6시 알람이 울리면', '물 한 잔 마신 직후', '아침 6시 알람이 울리면'], '매일 오전 6시에 일찍 일어나기'));
          const f = d => d ? d.levels.map(l => l.action) : null;
          return { ex: f(ex), rd: f(rd), wr: f(wr), wk: f(wk), exMin: ex && ex.minSuccess, exWhere: ex && ex.levels.map(l => l.where) };
        }""")
        check("designFromAI 후처리: AI가 행동에 넣은 '집 근처'·'책상 위'·'내 방 책상에 앉아'를 떼어 순수 행동만 남김 (v20261219-41)",
              strip_ai["ex"] == ["2분 걷기", "5분 걷기", "10분 걷기", "20분 걷기", "30분 걷기"] and
              strip_ai["rd"] == ["책 펼쳐 1쪽 읽기", "책 펼쳐 3쪽 읽기", "책 펼쳐 10쪽 읽기", "책 펼쳐 15쪽 읽기", "책 펼쳐 20쪽 읽기"] and
              strip_ai["wr"] == ["2분 일기 쓰기", "4분 일기 쓰기", "6분 일기 쓰기", "8분 일기 쓰기", "10분 일기 쓰기"] and
              strip_ai["exMin"] == "2분 걷기" and strip_ai["exWhere"] == ["집 근처에서"] * 5, str(strip_ai))
        check("designFromAI 후처리: 기상(wake) 행동의 '거실' 흐름은 그대로 유지 (v20261219-41)",
              strip_ai["wk"] == ["밤 11시 폰 거실에 올려두기", "11시 전 불 끄고 눕기", "6시 알람에 거실 나와 물 한 잔", "6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기", "6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기"], str(strip_ai["wk"]))

        # ---------- 습관 테마 색 ----------
        themes = page.evaluate("() => window.TM_DATA.THEMES.map(t => ({key: t.key, sage: t.vars['--sage']}))")
        palette = {t["key"]: t["sage"] for t in themes}
        state = page.evaluate("""() => ({ active: window.TM.active().theme, sage: getComputedStyle(document.documentElement).getPropertyValue('--sage').trim(), next: window.TM.nextTheme(window.TM.habits()), keys: window.TM_DATA.THEMES.map(t => t.key) })""")
        check("활성 습관 색 = 앱 포인트 컬러", state["sage"].lower() == palette[state["active"]].lower(), f"{state['sage']} vs {palette[state['active']]}")
        check("테마 6종 · 새 습관 색 자동 배정(안 쓴 색)", len(state["keys"]) == 6 and state["next"] in state["keys"] and state["next"] != state["active"], str(state))

        # ---------- 설계 화면에서 색 변경 ----------
        eng_id = page.evaluate("() => window.TM.active().id")
        page.click(f'[data-action="editHabit"][data-id="{eng_id}"]')
        page.wait_for_selector(".theme-row")
        check("설계 화면에 6가지 색상 칩 (1단계)", page.locator(".theme-chip").count() == 6, str(page.locator(".theme-chip").count()))
        keep_goal = page.input_value("#obGoal")
        page.click('.theme-chip[data-theme="lavender"]')
        page.wait_for_timeout(300)
        sage3 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        shot("23-theme-picker")
        check("색상 칩으로 직접 변경 (미리보기 적용)", sage3.lower() == palette["lavender"].lower(), f"{sage3} vs {palette['lavender']}")
        check("색 변경 시 입력 내용 유지", page.input_value("#obGoal") == keep_goal)
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fAct1")
        edit_text = page.inner_text(".ob")
        edit_ph = page.evaluate("() => ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => (document.querySelector(s).getAttribute('placeholder') || ''))")
        edit_vals = [page.input_value(s) for s in ("#fWhen1", "#fWhere1", "#fAct1", "#fReward1")]
        check("수정 2단계: 큰 제목·퀘스트 문구 없음 · 숫자 입력칸 없음 · 저장된 값 채워짐 (v20261218-37)",
              page.locator(".ob h1").count() == 0 and "퀘스트" not in edit_text and "코스를 수정" not in edit_text and
              page.locator("#fSize1, .stage-size").count() == 0 and edit_vals == [custom_when, custom_where, lv1_act, "좋아하는 커피 한 잔"] and
              squash(page.inner_text(".stage-card .stage-head")) == "1단계2분안에끝나는크기", f"{edit_vals} / {edit_text[:100]}")
        check("수정 2단계에도 빈칸용 placeholder 예시 유지 — 고정 가이드(언제·어디서·보상) + 행동 예시 (v20261219-41)",
              edit_ph == ["매일 하는 습관(일) 뒤", "한 공간 한 가지 일만", "영어 음원 틀고 2분 따라 말하기", "자신을 위한 즉시적인 보상"], str(edit_ph))
        page.fill("#fAct1", "영어 음원 틀고 7분 따라 말하기")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        act_sync = page.evaluate("() => { const h = window.TM.active(); const l = h.levels[0]; return { amount: l.amount, label: l.label, minutes: l.minutes, action: l.action, min: h.minSuccess }; }")
        check("행동 칸 숫자를 고치면 단계 크기·표시·시간이 함께 반영 (v20261218-35)",
              act_sync["action"] == "영어 음원 틀고 7분 따라 말하기" and act_sync["amount"] == 7 and act_sync["label"] == "7분" and
              act_sync["minutes"] == 7 and act_sync["min"] == act_sync["action"], str(act_sync))
        # 다음 검사를 위해 2분으로 되돌려 둔다
        page.click(f'[data-action="editHabit"][data-id="{eng_id}"]')
        page.wait_for_selector("#obGoal")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fAct1")
        page.fill("#fAct1", "영어 음원 틀고 2분 따라 말하기")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        act_back = page.evaluate("() => { const l = window.TM.active().levels[0]; return { amount: l.amount, label: l.label, minutes: l.minutes }; }")
        check("행동 숫자를 2분으로 되돌리면 amount 2 · label 2분 · minutes 2",
              act_back["amount"] == 2 and act_back["label"] == "2분" and act_back["minutes"] == 2, str(act_back))
        saved_theme = page.evaluate("() => window.TM.active().theme")
        check("바꾼 색이 습관에 저장됨", saved_theme == "lavender", saved_theme)
        keep_state = page.evaluate("() => { const h = window.TM.active(); return { logs: Object.keys(h.logs).length, createdAt: h.createdAt }; }")
        check("색·문구만 고친 수정은 기존 기록 유지", keep_state["logs"] >= 1, str(keep_state))

        # ---------- 목표를 바꿔 수정하면 새 목표로 오늘부터 다시 시작 (v20261218-31) ----------
        page.click(f'[data-action="editHabit"][data-id="{eng_id}"]')
        page.wait_for_selector("#obGoal")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fAct1")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        check("수정 3단계 최종 목표는 기존 목표 유지", page.input_value("#fGoal") == goal, page.input_value("#fGoal"))
        page.fill("#fGoal", "매일 저녁 10분 요가하기")
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        reset_h = page.evaluate("""() => { const h = window.TM.active(); const k = window.TM.dkey(window.TM.today()); return { goal: h.goal, createdAt: h.createdAt, logs: h.logs, levelHistory: h.levelHistory, currentLevel: h.currentLevel, envDone: h.envDone, maintain: h.maintain, min: h.minSuccess, act: h.levels[0].action, locked: h.levels.map(l => !!l.locked), todayKey: k, toast: (document.getElementById('toast')||{}).textContent || '', top: (document.querySelector('.quest-card .date-label')||{}).textContent || '' }; }""")
        check("목표를 바꿔 수정 저장 → 오늘 날짜로 createdAt 재설정", reset_h["goal"] == "매일 저녁 10분 요가하기" and reset_h["createdAt"] == reset_h["todayKey"], str(reset_h))
        check("새 목표 저장 → logs·levelHistory·envDone·maintain 초기화 · 1단계부터 · 2~5단계 잠김",
              reset_h["logs"] == {} and reset_h["levelHistory"] == [] and reset_h["envDone"] == {} and reset_h["maintain"] is False and
              reset_h["currentLevel"] == 1 and reset_h["locked"] == [False, True, True, True, True], str(reset_h))
        check("새 목표 저장 → '성공 0일째' · 토스트 안내 · 최소 성공 기준 1단계 자동",
              reset_h["top"].startswith("성공 0일째") and "새 목표로 오늘부터 다시 시작해요." in reset_h["toast"] and reset_h["min"] == reset_h["act"], str(reset_h))

        # ---------- PWA ----------
        pwa = page.evaluate("""async () => {
          const m = await fetch('./manifest.json', {cache:'no-store'});
          const man = await m.json();
          const sw = await fetch('./sw.js', {cache:'no-store'});
          const reg = ('serviceWorker' in navigator) ? await navigator.serviceWorker.getRegistration() : null;
          return {manifestStatus: m.status, name: man.name, short: man.short_name, icons: man.icons.length,
                  swStatus: sw.status, swActive: !!(reg && (reg.active || reg.installing || reg.waiting))};
        }""")
        check("PWA manifest (이름/아이콘)", pwa["manifestStatus"] == 200 and pwa["name"] == "아침나무" and pwa["short"] == "아침나무" and pwa["icons"] >= 3, str(pwa))
        check("service worker 등록", pwa["swStatus"] == 200 and pwa["swActive"], str(pwa))

        # ---------- 30일 기록 주입 → 난이도 제안 / 정원 / 코치 / 달력 ----------
        page.evaluate("""() => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1'));
          const h = s.habits.find(x => x.type === 'english');
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          h.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 29));
          h.currentLevel = 1; h.levelHistory = []; h.maintain = false; h.logs = {};
          for (let i = 29; i >= 0; i--) {
            const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
            const k = key(d);
            if (i === 7 || i === 13 || i === 21) { h.logs[k] = {status: 'missed', reason: '깜빡했어요.', level: 1}; continue; }
            if (i === 10) { h.logs[k] = {status: 'rest', reason: '휴식', level: 1}; continue; }
            const partial = (i === 4);
            h.logs[k] = partial
              ? {status: 'partial', met: true, minutes: 2, level: 1, difficulty: 'ok'}
              : {status: 'done', met: true, minutes: 60, level: 1, difficulty: (i % 3 === 0 ? 'ok' : 'easy')};
          }
          h.logs[key(now)] = {status: 'done', met: true, minutes: 60, level: 1, difficulty: 'easy'};
          s.dismissed = {}; s.activeId = h.id;
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
          location.reload();
        }""")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(600)
        shot("25-seeded-today")
        check("최근 성공 흐름(3~5일 성공 일수) → '새로운 잎이 자랐어요!' 상향 제안 카드 (v20261218-35)",
              page.locator(".banner.banner-up").count() == 1 and
              "🌱 새로운 잎이 자랐어요!" in page.inner_text(".banner") and
              "영어 음원 틀고 2분 따라 말하기를 26일 동안 실천했어요." in page.inner_text(".banner") and
              "이제 영어 음원 틀고 5분 따라 말하기에 도전해 볼까요?" in page.inner_text(".banner") and
              [x.strip() for x in page.locator(".banner .banner-btns .btn").all_inner_texts()] == ["다음 단계 도전하기", "현재 단계 더 유지하기"] and
              "성장하는 속도는 내가 결정해요." in page.inner_text(".banner"),
              page.inner_text(".banner") if page.locator(".banner").count() else "")
        combo = page.evaluate("() => window.TM.comboOf(window.TM.active())")
        lvl = page.evaluate("() => window.TM.xpLevel(window.TM.xpOf(window.TM.active())).level")
        check("연속 콤보 계산", combo >= 3, f"combo={combo}")
        check("누적 XP → LV 상승", lvl >= 6, f"LV={lvl}")
        qs = page.evaluate("() => window.TM.todayQuests()")
        check("오늘 퀘스트 클리어 요약 반영", qs["cleared"] >= 1 and qs["total"] >= 1, str(qs))
        seeded_tree = page.evaluate("""() => { const t = document.querySelector('#questCard .quest-tree'); const d = document.querySelector('#questCard .stage-days'); const top = document.querySelector('#questCard .date-label'); return t ? { stage: t.getAttribute('data-stage-name'), dataStage: t.getAttribute('data-stage'), days: d ? d.textContent.trim() : '', top: top ? top.textContent.trim() : '' } : null; }""")
        check("30일 실천 후 오늘 카드 나무가 꽃과 열매 단계 · 상단 '성공 N일째'가 횟수를 보여 줌 · 'N일 실천' 없음",
              bool(seeded_tree) and seeded_tree["stage"] == "꽃과 열매" and seeded_tree["dataStage"] == "4" and
              seeded_tree["days"] == "" and seeded_tree["top"].startswith("성공 ") and seeded_tree["top"].endswith("일째") and
              int(seeded_tree["top"].replace("성공 ", "").replace("일째", "").strip()) >= 20, str(seeded_tree))
        check("30일 기록 주입 후에도 상단 HUD 없음", page.locator(".quest-hud").count() == 0)
        page.click('[data-action="acceptSuggestion"]')
        page.wait_for_selector(".sheet h3")
        page.wait_for_timeout(250)
        sheet_lv = page.inner_text(".sheet")
        sheet_ph = page.evaluate("() => ['#lvWhen', '#lvWhere', '#lvAction', '#lvReward'].map(s => (document.querySelector(s).getAttribute('placeholder') || ''))")
        check("상향 제안 카드 '다음 단계 도전하기' → 2단계 정하기 시트",
              "2단계를 정해요" in sheet_lv and "퀘스트" not in sheet_lv and
              page.locator("#lvWhen, #lvWhere, #lvAction, #lvReward").count() == 4 and
              sheet_ph == ["매일 하는 습관(일) 뒤", "한 공간 한 가지 일만", "영어 음원 틀고 5분 따라 말하기", "자신을 위한 즉시적인 보상"],
              f"{sheet_lv[:80]} / {sheet_ph}")
        check("시트에서 저장하기 전에는 레벨이 바뀌지 않음", page.evaluate("() => window.TM.active().currentLevel") == 1)
        check("2단계 시트 기본값: 이전 1단계 언제·어디서 + 추천 행동",
              page.input_value("#lvWhen") == custom_when and page.input_value("#lvWhere") == custom_where and
              page.input_value("#lvAction") == "영어 음원 틀고 5분 따라 말하기" and page.input_value("#lvReward") == "",
              f'{page.input_value("#lvWhen")} / {page.input_value("#lvWhere")} / {page.input_value("#lvAction")}')
        shot("25b-level2-sheet")
        page.fill("#lvWhere", "거실 소파에서")
        page.fill("#lvReward", "따뜻한 차 한 잔")
        page.click('[data-action="saveLevelSetup"]')
        page.wait_for_selector(".sheet", state="detached")
        page.wait_for_timeout(400)
        body = page.inner_text("#view-today")
        lv_now = page.evaluate("() => window.TM.active().currentLevel")
        check("동의 후 LV.2 시트 저장 → LEVEL 2 시작 (예상 소요 시간 줄 없음)",
              lv_now == 2 and "영어 음원 틀고 5분 따라 말하기" in body and "거실 소파에서" in body and
              page.locator(".today-mission-box .tm-time").count() == 0 and "예상 소요 시간" not in body, f"level={lv_now}")
        lv2 = page.evaluate("() => { const h = window.TM.active(); return { lv2: h.levels[1], locked: h.levels.map(l => !!l.locked) }; }")
        check("LV.2 확정 저장 (언제·어디서·행동·보상) · LV.3~5는 잠김",
              lv2["lv2"]["when"] == custom_when and lv2["lv2"]["where"] == "거실 소파에서" and
              lv2["lv2"]["action"] == "영어 음원 틀고 5분 따라 말하기" and lv2["lv2"]["reward"] == "따뜻한 차 한 잔" and
              lv2["locked"] == [False, False, True, True, True], str(lv2))
        check("제안 수락 후 배너 정리", page.locator(".banner").count() == 0)
        check("레벨업 후 2단계 반영 (배지 없이 머리말 2단계)", page.locator(".quest-badge").count() == 0 and page.inner_text(".today-mission-box .tm-kicker").strip() == "2단계 · 오늘의 작은 행동")
        check("진행 바: 2단계는 5분으로 채워지고 3~5단계는 잠김",
              [x.strip() for x in page.locator(".ladder-labels span").all_inner_texts()] == ["2분", "5분", "3단계", "4단계", "5단계"],
              str([x.strip() for x in page.locator(".ladder-labels span").all_inner_texts()]))
        shot("26-level-up")

        page.wait_for_timeout(300)
        shot("27-tree-grown")
        check("난이도 변화 이력 기록", "1" in page.evaluate("() => JSON.stringify(window.TM.active().levelHistory)") and
              page.evaluate("() => window.TM.active().levelHistory.length") >= 1)
        # 열매가 열리면 오늘 나무 영역에 기부 버튼이 생긴다
        page.evaluate("""() => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1'));
          const h = s.habits.find(x => x.type === 'english');
          const pad = n => String(n).padStart(2, '0'); const now = new Date();
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          h.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 35));
          for (let i = 35; i <= 40; i++) {
            const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
            h.logs[key(d)] = {status: 'done', met: true, minutes: 60, level: 1};
          }
          localStorage.setItem('tinyme.v1', JSON.stringify(s)); location.reload();
        }""")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(500)
        check("열매 수확 가능 시 오늘 나무 영역에 기부 버튼", page.locator("#questCard .qt-give").count() == 1 and "열매 기부" in page.inner_text("#questCard .qt-give"))
        page.click("#questCard .qt-give")
        page.wait_for_selector(".sheet h3")
        check("나무 영역 기부 버튼 → 기부 테마 시트", page.locator('[data-action="donateTo"]').count() == 3 and "열매 1개를 어디에 기부할까요" in page.inner_text(".sheet"))
        page.click('[data-action="donateTo"][data-theme="tree"]')
        page.wait_for_selector('[data-action="saveCoachNote"], .sheet')
        page.wait_for_timeout(300)
        done_txt = page.inner_text(".sheet")
        check("기부 완료 안내", "열매 1개를 기부했어요" in done_txt and "지금까지 기부한 열매 1개" in done_txt, done_txt[:100])
        shot("28-donate-done")
        page.click('[data-action="closeSheet"]')
        page.wait_for_selector(".today-card")
        check("기부 후 오늘 나무·카드 유지", page.locator("#questCard .quest-tree").count() == 1)
        check("기부해도 나무 단계 유지", page.get_attribute("#questCard .quest-tree", "data-stage-name") == "꽃과 열매")
        # 시드 후 코치 버튼도 간단 모달 그대로 동작
        page.click('[data-action="openCoach"]')
        page.wait_for_selector(".coach-overlay #coachText")
        check("시드 후에도 코치 모달은 캐릭터·한마디·저장 버튼만", page.locator(".coach-char svg").count() == 1 and page.locator('[data-action="saveCoachNote"]').count() == 1 and page.locator(".coach-overlay .report-lead, .coach-overlay .bars").count() == 0)
        page.click('[data-action="closeCoach"]')
        page.wait_for_selector(".today-card")

        # ---------- 완성 후 리셋하고 새 습관 시작하기 ----------
        check("완성(꽃과 열매·기부) 후 새 습관 시작하기(리셋) 버튼 열림",
              page.locator(".restart-btn").count() == 1 and "새 습관 시작하기" in page.inner_text(".restart-btn"), page.inner_text("#view-today")[-80:])
        shot("28b-restart-button")
        page.click(".restart-btn")
        page.wait_for_selector('[data-action="confirmOk"]')
        confirm_txt = page.inner_text(".sheet")
        check("리셋 확인창에 완성 안내·기록 보관", "완성" in confirm_txt and "보관" in confirm_txt and "새 습관 시작" in confirm_txt, confirm_txt[:120])
        page.click('[data-action="confirmOk"]')
        page.wait_for_selector("#obGoal", timeout=8000)
        check("리셋 후 기록은 보관하고 새 습관 설계(온보딩) 시작",
              page.evaluate("() => window.TM.habits().length") == 0 and
              page.evaluate("() => window.TM.archivedHabits().length") == 1 and
              "요가" in page.evaluate("() => window.TM.archivedHabits()[0].habit.title") and
              page.locator("#obGoal").is_visible())
        shot("28c-after-reset-onboarding")

        # ---------- 기존 백업(구데이터) 호환: when/where 없는 levels ----------
        legacy = {
            "version": 1,
            "habits": [{
                "id": "legacy1", "type": "exercise", "theme": "sage", "title": "매일 1시간 운동하기",
                "identity": "나는 매일 몸을 움직이는 사람이다.", "goal": "매일 1시간 운동하기",
                "signal": "출근 준비를 마치고 현관에서 운동화를 신으면",
                "environment": "운동화와 운동복을 현관에 꺼내 두기",
                "minSuccess": "스트레칭 2분", "currentLevel": 1, "maintain": False,
                "createdAt": "2026-12-01", "logs": {}, "levelHistory": [],
                "levels": [
                    {"level": 1, "amount": 2, "unit": "분", "label": "2분", "minutes": 2, "action": "스트레칭 2분"},
                    {"level": 2, "amount": 5, "unit": "분", "label": "5분", "minutes": 5, "action": "빠르게 걷기 5분"},
                    {"level": 3, "amount": 15, "unit": "분", "label": "15분", "minutes": 15, "action": "운동 15분"},
                    {"level": 4, "amount": 30, "unit": "분", "label": "30분", "minutes": 30, "action": "운동 30분 + 정리 운동"},
                    {"level": 5, "amount": 60, "unit": "분", "label": "60분", "minutes": 60, "action": "운동 60분"},
                ],
            }],
            "activeId": "legacy1",
            "evening": {"enabled": True, "time": "21:00", "plans": {}, "notified": {}},
            "donations": {"items": []}, "lang": "ko", "dismissed": {}, "createdAt": "2026-12-01",
        }
        legacy_raw = json.dumps(legacy, ensure_ascii=False)
        imported = page.evaluate("""(raw) => {
          window.TM.importJSON(raw);
          const h = window.TM.active();
          return { when: h.levels[0].when, where: h.levels[0].where, action: h.levels[0].action };
        }""", legacy_raw)
        check("구데이터 importJSON → 언제·어디서 가이드라인 채움",
              imported.get("when") == "저녁 식사 후" and imported.get("where") == "집 근처에서" and imported.get("action") == "스트레칭 2분", str(imported))
        page.evaluate("""(raw) => { localStorage.setItem('tinyme.v1', raw); location.reload(); }""", legacy_raw)
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(500)
        shot("29-legacy")
        legacy_plan = squash(page.inner_text(".tm-plan")) if page.locator(".tm-plan").count() else ""
        legacy_body = squash(page.inner_text("#view-today"))
        check("구데이터도 오늘 카드에 언제·어디서 표시",
              "저녁식사후" in legacy_plan and "집근처에서" in legacy_plan and "스트레칭2분" in legacy_body, legacy_plan)
        page.click('[data-action="editHabit"][data-id="legacy1"]')
        page.wait_for_selector("#obGoal")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fWhen1")
        check("구데이터 수정 화면(2단계)에 가이드라인 채워짐",
              page.input_value("#fWhen1") == "저녁 식사 후" and page.input_value("#fWhere1") == "집 근처에서" and page.input_value("#fAct1") == "스트레칭 2분")

        # ---------- 콘솔 ----------
        bad = [e for e in errors if "favicon" not in e["text"].lower() and "habit-ai" not in e["text"]]
        bad = [e for e in bad if "503" not in e["text"]]
        print("\nconsole errors:", len(bad), "page errors:", len(pageerrors), "failed requests:", len(failed))
        for e in bad[:10]:
            print("  console:", e["text"][:200])
        for e in pageerrors[:10]:
            print("  pageerror:", e[:200])
        for f in failed[:10]:
            print("  failed:", f["url"][:160], f["err"])
        check("콘솔 에러 0건", len(bad) == 0 and len(pageerrors) == 0, f"{len(bad)} console / {len(pageerrors)} pageerror")
        real_failed = [f for f in failed if 'ERR_ABORTED' not in (f.get('err') or '')]
        check("실패한 리소스 요청 0건", len(real_failed) == 0, str([f["url"] for f in real_failed][:3]))

        ctx.close()
        browser.close()

    failed_checks = [c for c in checks if not c["ok"]]
    report = {"base": base, "checks": checks, "passed": len(checks) - len(failed_checks), "failed": len(failed_checks),
              "console_errors": errors, "page_errors": pageerrors, "failed_requests": failed}
    (out / f"{args.tag}-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\n{len(checks) - len(failed_checks)}/{len(checks)} checks passed")
    if failed_checks:
        print("FAILED:", ", ".join(c["name"] for c in failed_checks))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
