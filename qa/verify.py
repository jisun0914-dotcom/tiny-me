"""습관나무 라이브 QA — 모바일 390x844, Playwright Chromium.

사용: python3 qa/verify.py --base http://127.0.0.1:8765 [--out qa/shots]
콘솔 에러 0건과 핵심 플로우를 실제 클릭으로 확인한다.
  · 3단계 퀘스트 생성기 (1 캐릭터 → 2 퀘스트 코스 → 3 출발 신호)
  · 퀘스트 카드 (QUEST · LV, 게임 액션 버튼) — 상단 HUD 카드 제거 확인
  · 클리어 연출 (CLEAR 도장 · +XP 플로팅 · 오늘 +XP 표시) · 보너스 도전
  · 기존 기능 회귀 (기록·난이도·실패 분석·정원·달력·코치·설정·백업·삭제·PWA)
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261216-12"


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
        for _ in range(6):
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
        page.wait_for_selector("#fSize5")

        # ---------- 2단계: LV.1~5 퀘스트 코스 ----------
        page.wait_for_timeout(250)
        shot("02-design-step2")
        check("AI 설계 후 2단계로 이동 (2 / 3)", ob_step(page) == 2 and squash(page.inner_text(".ob-step-meta")) == "2/3", str(ob_step(page)))
        theme_2 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("1단계→2단계 이동 시 테마 색 유지", theme_1.lower() == theme_2.lower(), f"{theme_1} → {theme_2}")
        design_text = page.inner_text(".ob")
        check("2단계 안내 문구 유지", "작은 성공들로 스스로에게 증명해보세요." in design_text
              and "LEVEL 1은 2분 안에 끝나는 크기로." not in design_text)
        check("2단계 위쪽 라벨·가이드·예시 문구 3줄 제거",
              all(x not in design_text for x in ["LV.1~5 퀘스트 코스", "가이드라인을 참고해서", "예) 언제"])
              and page.locator(".ob .fhint").count() == 0, design_text[:200])
        levels = [page.input_value(f"#fSize{i}") for i in range(1, 6)]
        actions = [page.input_value(f"#fAct{i}") for i in range(1, 6)]
        whens = [page.input_value(f"#fWhen{i}") for i in range(1, 6)]
        wheres = [page.input_value(f"#fWhere{i}") for i in range(1, 6)]
        rewards = [page.input_value(f"#fReward{i}") for i in range(1, 6)]
        reward_ph = [page.get_attribute(f"#fReward{i}", "placeholder") for i in range(1, 6)]
        check("LEVEL 1~5 단계 설계(2→60분)", levels == ["2", "5", "15", "30", "60"], str(levels))
        check("단계별 행동 문구 생성", all(actions), str(actions))
        check("기본 설계 LV.1~5 언제·어디서는 비워 둠", whens == [""] * 5 and wheres == [""] * 5, f"{whens} / {wheres}")
        when_ph = [page.get_attribute(f"#fWhen{i}", "placeholder") for i in range(1, 6)]
        where_ph = [page.get_attribute(f"#fWhere{i}", "placeholder") for i in range(1, 6)]
        check("언제 placeholder 예시 문구", all(x == "매일 하는 습관(일) 뒤" for x in when_ph), str(when_ph))
        check("어디서 placeholder 예시 문구", all(x == "한 공간 한 가지 일만" for x in where_ph), str(where_ph))
        check("스테이지 카드 5개", page.locator(".stage-card").count() == 5)
        plan_inputs = page.locator(".stage-card .stage-plan .stage-cell").count()
        check("각 레벨 카드에 언제·어디서 입력칸", plan_inputs == 10 and page.locator(".stage-card .stage-act").count() == 5, str(plan_inputs))
        check("각 레벨 카드 행동 아래 보상 입력칸 5개",
              page.locator(".stage-card .stage-reward").count() == 5 and page.locator("#fReward1").count() == 1 and
              page.evaluate("""() => Array.from(document.querySelectorAll('.stage-card')).every(c => {
                const a = c.querySelector('.stage-act'), r = c.querySelector('.stage-reward');
                return a && r && !!(a.compareDocumentPosition(r) & Node.DOCUMENT_POSITION_FOLLOWING);
              })"""))
        check("보상은 선택 입력 · 기본 설계에서는 빈 칸", rewards == [""] * 5, str(rewards))
        check("보상 placeholder 예시 문구", all(x == "내가 하고 싶은 일" for x in reward_ph), str(reward_ph))
        # 빈 채로 다음 → LV.1 입력 안내
        page.click('[data-action="obNext"]')
        page.wait_for_timeout(200)
        check("언제·어디서 빈 채 다음 → LV.1 입력 안내",
              ob_step(page) == 2 and "LV.1의 언제·어디서 칸을 채워 주세요" in page.inner_text("#toast"),
              page.inner_text("#toast"))
        # 직접 수정: LV.1에 적으면 나머지 레벨도 실시간 자동 입력
        custom_when, custom_where = "아침 7시 기상 직후", "거실 창가에서"
        page.fill("#fWhen1", custom_when)
        page.fill("#fWhere1", custom_where)
        synced_whens = [page.input_value(f"#fWhen{i}") for i in range(1, 6)]
        synced_wheres = [page.input_value(f"#fWhere{i}") for i in range(1, 6)]
        check("LV.1 언제 입력 → LV.2~5 자동 동기화", synced_whens == [custom_when] * 5, str(synced_whens))
        check("LV.1 어디서 입력 → LV.2~5 자동 동기화", synced_wheres == [custom_where] * 5, str(synced_wheres))
        # 개별 레벨을 직접 고치면 그 값은 LV.1 수정에 덮어쓰지 않는다
        page.fill("#fWhen2", "저녁 8시 식사 후")
        page.fill("#fWhen1", "아침 7시 30분")
        indiv = [page.input_value(f"#fWhen{i}") for i in range(1, 6)]
        check("직접 고친 LV.2 언제는 LV.1 수정에 덮어쓰지 않음",
              indiv == ["아침 7시 30분", "저녁 8시 식사 후", "아침 7시 30분", "아침 7시 30분", "아침 7시 30분"], str(indiv))
        page.fill("#fWhen2", custom_when)
        page.fill("#fWhen1", custom_when)
        check("확정 전 LV.1~5 언제·어디서 맞춰짐",
              [page.input_value(f"#fWhen{i}") for i in range(1, 6)] == [custom_when] * 5 and
              [page.input_value(f"#fWhere{i}") for i in range(1, 6)] == [custom_where] * 5)
        # 레벨별 보상: LV.1만 적고 LV.2~5는 비워 두어도 저장 가능
        page.fill("#fReward1", "좋아하는 커피 한 잔")

        # 1단계로 돌아가 캐릭터(색·정체성) 확인
        page.click('[data-action="obPrev"]')
        page.wait_for_selector("#fIdentity")
        page.wait_for_timeout(200)
        ident = page.input_value("#fIdentity")
        page1_text = page.inner_text(".ob")
        shot("03-design-step1")
        theme_back = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("2단계→1단계 돌아와도 테마 색 유지", theme_back.lower() == theme_1.lower(), f"{theme_1} → {theme_back}")
        check("설계 화면 라벨: 내가 되고 싶은 사람", "내가 되고 싶은 사람" in page1_text and "정체성" not in page1_text)
        check("1단계 색상 칩 6개", page.locator(".theme-chip").count() == 6, str(page.locator(".theme-chip").count()))
        check("1단계 캐릭터 문장 자동 설계", bool(ident), ident)

        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fSize5")
        page.wait_for_timeout(200)
        theme_2b = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("1단계→2단계 재이동 테마 색 유지", theme_2b.lower() == theme_1.lower(), f"{theme_1} → {theme_2b}")
        check("이전↔다음 이동해도 입력 유지",
              [page.input_value(f"#fSize{i}") for i in range(1, 6)] == levels and
              page.input_value("#fWhen1") == custom_when and page.input_value("#fWhere1") == custom_where)

        # ---------- 3단계: 최소 기준·환경 세팅·최종 목표 ----------
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        page.wait_for_timeout(250)
        shot("04-design-step3")
        theme_3 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("2단계→3단계 이동 시 테마 색 유지", theme_3.lower() == theme_1.lower(), f"{theme_1} → {theme_3}")
        check("3단계 단계 표시 3 / 3", squash(page.inner_text(".ob-step-meta")) == "3/3", page.inner_text(".ob-step-meta"))
        goal = page.input_value("#fGoal")
        mins = page.input_value("#fMin")
        field_order = page.evaluate("""() => Array.from(document.querySelectorAll('.ob .form-block .flabel'))
            .map(el => el.textContent.trim())""")
        check("3단계 항목 순서 · 맨 마지막이 최종 목표",
              bool(field_order) and field_order[-1] == "최종 목표" and field_order == ["최소 성공 기준", "환경 세팅", "최종 목표"], str(field_order))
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
        check("빠른 선택 칩 제공", page.locator(".quick-chip").count() >= 3, str(page.locator(".quick-chip").count()))
        check("3단계 항목 자동 설계", all([ident, goal, mins]), f"{ident} / {goal} / {mins}")
        page.click('[data-action="obQuick"][data-field="fMin"]')
        page.wait_for_timeout(150)
        check("빠른 선택 칩 → 입력값 반영", page.input_value("#fMin") != "" )
        page.fill("#fMin", mins)

        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)

        # ---------- 오늘 화면: 상단 HUD 제거 + 습관 칩 + 퀘스트 카드 ----------
        shot("05-today")
        body = page.inner_text("#view-today")
        check("상단 HUD 카드 제거됨", page.locator(".quest-hud, #questHud, .hud-lv, .hud-streak, .hud-note, #xpFill, .xp-bar, .xp-fill").count() == 0)
        check("상단 HUD 문구 없음", all(x not in body for x in ["다음 LV까지", "오늘부터 시작", " / 100 XP", "오늘 퀘스트 0/1"]))
        first_child = page.evaluate("() => { const el = document.getElementById('view-today').firstElementChild; return el ? el.className : ''; }")
        check("헤더 바로 아래 습관 칩이 먼저", first_child == "chip-row", str(first_child))
        order = page.evaluate("""() => {
          const chip = document.querySelector('#view-today .chip-row').getBoundingClientRect();
          const card = document.getElementById('questCard').getBoundingClientRect();
          const tb = document.getElementById('topbar').getBoundingClientRect();
          return {gapTop: Math.round(chip.top - tb.bottom), gapCard: Math.round(card.top - chip.bottom)};
        }""")
        check("습관 칩 → 퀘스트 카드가 바로 이어짐", 0 <= order["gapTop"] <= 40 and 0 <= order["gapCard"] <= 40, str(order))
        badge = squash(page.inner_text(".quest-badge"))
        check("퀘스트 배지 QUEST · LV.1", "QUEST" in badge and "LV.1" in badge, badge)
        quest_text = page.inner_text(".quest-card")
        check("오늘 카드에 '내가 되고 싶은 사람 · 날짜' 줄 제거",
              page.locator(".quest-card .eyebrow").count() == 0 and
              "내가 되고 싶은 사람" not in quest_text and
              "월 " not in quest_text and "요일" not in quest_text,
              quest_text[:160])
        check("오늘 카드에 되고 싶은 사람 문장 표시",
              page.inner_text(".quest-card .identity h1").strip() == "“나는 매일 영어를 공부하는 사람이다.”" and
              "나는 매일 영어를 공부하는 사람이다" in body)
        top_follow = page.evaluate("""() => {
          const top = document.querySelector('.quest-card .quest-top');
          const id = document.querySelector('.quest-card .identity');
          const r = id.getBoundingClientRect(), t = top.getBoundingClientRect();
          return {gap: Math.round(r.top - t.bottom), firstChildClass: id.firstElementChild.tagName};
        }""")
        check("QUEST 배지 바로 아래에 문장이 이어짐",
              top_follow["firstChildClass"] == "H1" and -4 <= top_follow["gap"] <= 24, str(top_follow))
        check("현재 레벨 행동(L1) 표시", page.locator(".lv-chip").inner_text().strip() == "L1" and "영어 1문장 소리 내 읽기" in body)
        plan_text = squash(page.inner_text(".quest-plan")) if page.locator(".quest-plan").count() else ""
        check("오늘 퀘스트 카드에 현재 레벨 언제·어디서 표시",
              page.locator(".quest-card .quest-plan").count() == 1 and
              custom_when.replace(" ", "") in plan_text and custom_where.replace(" ", "") in plan_text, plan_text)
        design_box = page.inner_text(".detail-list") if page.locator(".detail-list").count() else ""
        check("이 습관의 설계에 언제·어디서 표시", "언제" in design_box and "어디서" in design_box and custom_when in design_box and custom_where in design_box)
        env_saved = page.evaluate("""() => { const h = window.TM.active(); return { envs: h.envs, checked: h.envChecked, env: h.environment }; }""")
        check("선택·수정한 환경 세팅이 습관 데이터에 저장",
              env_saved["checked"] == [True, False, True] and env_saved["envs"][2] == "거실 책상 위에 영어 책 펼쳐 두기" and
              env_saved["envs"][0] in env_saved["env"] and env_saved["envs"][2] in env_saved["env"] and env_saved["envs"][1] not in env_saved["env"],
              str(env_saved))
        check("오늘 화면 「이 습관의 설계」에 선택한 환경 세팅 표시",
              "환경 세팅" in design_box and "책상 위에 교재와 이어폰 올려두기" in design_box and
              "거실 책상 위에 영어 책 펼쳐 두기" in design_box and "휴대폰 첫 화면에 영어 앱 놓기" not in design_box,
              design_box)
        saved_rewards = page.evaluate("() => window.TM.active().levels.map(l => l.reward || '')")
        check("레벨별 보상 저장 (LV.1 입력, LV.2~5 빈 칸 허용)",
              saved_rewards == ["좋아하는 커피 한 잔", "", "", "", ""], str(saved_rewards))
        check("환경 세팅 예시가 유형별 11종에 모두 3개씩 존재", page.evaluate("""() => Object.values(window.TM_DATA.TYPES).every(t => Array.isArray(t.envs) && t.envs.length === 3 && t.envs.every(x => typeof x === 'string' && x.length >= 6))"""))
        check("실행 버튼 3개 (클리어/최소/쉬어가기)", page.locator("#view-today .actions .btn").count() == 3)
        btn_h = page.evaluate("() => { const b = document.querySelector('.btn-game'); const r = b.getBoundingClientRect(); return {h: Math.round(r.height), shadow: getComputedStyle(b).boxShadow}; }")
        check("게임 액션 버튼 입체감(높이·그림자)", btn_h["h"] >= 56 and "rgb" in btn_h["shadow"], str(btn_h))

        # ---------- 클리어 연출 ----------
        xp_before = xp_of(page)
        page.click('[data-action="recordDone"]')
        page.wait_for_selector(".fx-layer .quest-stamp", timeout=4000)
        stamp_now = page.inner_text(".fx-layer .quest-stamp")
        has_float = page.locator(".xp-float").count() == 1
        sparks = page.locator(".spark").count()
        shot("06-clear-fx")
        check("클리어 즉시 CLEAR 도장", stamp_now.strip() == "CLEAR!", stamp_now)
        check("+XP 플로팅 텍스트", has_float and "+20 XP" in page.inner_text(".xp-float"))
        fx_reward = page.inner_text(".fx-layer .reward-float") if page.locator(".fx-layer .reward-float").count() else ""
        check("클리어 즉시 보상 플로팅", squash(fx_reward) == squash("🎁 보상: 좋아하는 커피 한 잔"), fx_reward)
        check("반짝임 연출", sparks >= 8, str(sparks))
        page.wait_for_selector(".quest-card.is-cleared .quest-stamp", timeout=6000)
        page.wait_for_timeout(350)
        shot("07-cleared")
        xp_after = xp_of(page)
        body = page.inner_text("#view-today")
        check("클리어 후 카드에 CLEAR 배지 유지", page.locator(".quest-card.is-cleared .quest-stamp").count() == 1)
        check("XP 증가 (+20)", xp_after - xp_before == 20, f"{xp_before} → {xp_after}")
        check("오늘 +20 XP 표시", "+20XP" in squash(page.inner_text(".xp-got")), page.inner_text(".xp-got") if page.locator(".xp-got").count() else "")
        qs1 = page.evaluate("() => window.TM.todayQuests()")
        check("오늘 퀘스트 1/1 클리어 (데이터)", qs1["cleared"] == 1 and qs1["total"] == 1, str(qs1))
        check("클리어 뒤에도 상단 HUD 없음", page.locator(".quest-hud").count() == 0)
        check("완료 기록 표시", "완료했어요!" in body and "적당했어요" not in body)
        reward_got = page.inner_text(".quest-card .reward-got") if page.locator(".quest-card .reward-got").count() else ""
        check("클리어 후 카드에 🎁 보상 표시", squash(reward_got) == squash("🎁 보상: 좋아하는 커피 한 잔"), reward_got)
        page.click('[data-action="openHabitRecordSheet"]')
        page.wait_for_selector(".sheet")
        sheet_txt = page.inner_text(".sheet")
        check("오늘 기록 자세히에 보상 표시", "🎁 보상" in sheet_txt and "좋아하는 커피 한 잔" in sheet_txt, sheet_txt[:120])
        page.click('[data-action="closeSheet"]')
        page.wait_for_timeout(200)

        # 체감 난이도 인라인 칩
        check("체감 난이도 인라인 칩 3개", page.locator(".diff-chip").count() == 3)
        page.click('[data-action="pickDifficulty"][data-value="ok"]')
        page.wait_for_timeout(300)
        check("난이도 저장 (인라인 칩)",
              page.evaluate("() => window.TM.logOf(window.TM.active().id, window.TM.dkey(window.TM.today())).difficulty") == "ok" and
              "적당했어요" in page.inner_text("#view-today"))
        shot("08-difficulty")

        # ---------- 보너스 도전 ----------
        check("보너스 도전 버튼 노출", page.locator(".btn-bonus").count() == 1)
        xp_before = xp_of(page)
        page.click('[data-action="bonusChallenge"]')
        page.wait_for_selector(".fx-layer .quest-stamp", timeout=4000)
        check("보너스 도전 연출", "BONUS!" in page.inner_text(".fx-layer .quest-stamp"))
        page.wait_for_selector('.quest-card .record-sub:has-text("BONUS")', timeout=8000)
        page.wait_for_timeout(300)
        shot("09-bonus")
        log = page.evaluate("() => window.TM.logOf(window.TM.active().id, window.TM.dkey(window.TM.today()))")
        check("보너스 도전 기록 (+10 XP)", log.get("bonus") is True and xp_of(page) - xp_before == 10, str(log.get("bonus")))
        check("보너스 배지 유지", "BONUS!" in page.inner_text(".quest-card .quest-stamp"))

        # 다시 기록 → 조금만 (최소 기준 달성) : 보너스 표시는 초기화
        page.click('[data-action="openRecord"]')
        page.click('[data-action="pickPartial"]')
        page.wait_for_selector("#partialMin")
        page.wait_for_timeout(300)
        page.locator('.min-check').click()
        page.fill("#partialMin", "2")
        page.click('[data-action="savePartial"]')
        page.wait_for_selector('.quest-card .record-status:has-text("최소 습관 달성")', timeout=8000)
        page.wait_for_timeout(300)
        body = page.inner_text("#view-today")
        log = page.evaluate("() => window.TM.logOf(window.TM.active().id, window.TM.dkey(window.TM.today()))")
        check("최소 성공 기준 달성 인정", "최소 습관 달성" in body)
        check("다시 기록하면 보너스 표시 초기화", log.get("bonus") is False, str(log))
        check("최소 달성 = CLEAR 배지 유지", "CLEAR!" in body)
        shot("10-partial")

        # ---------- 실패 원인 분석 ----------
        page.click('[data-action="openRecord"]')
        page.click('[data-action="pickMissed"]')
        page.wait_for_selector('[data-action="pickReason"]')
        shot("11-reasons")
        page.click('[data-action="pickReason"][data-key="forgot"]')
        page.wait_for_selector(".quote-box")
        page.wait_for_timeout(300)
        sheet_text = page.inner_text(".sheet")
        check("실패 원인별 맞춤 해결책", "깜빡했어요" in sheet_text and "실패한 것이 아니라" in sheet_text)
        check("습관 크기/신호 즉시 수정 연결", page.locator('[data-action="fixSignal"]').is_visible() and page.locator('[data-action="fixLevel"]').is_visible())
        shot("12-solution")
        page.click('[data-action="fixSignal"]')
        page.wait_for_selector("#fWhen1")
        check("수정 화면이 기존 값으로 열림 (2단계)", ob_step(page) == 2 and page.input_value("#fWhen1") == custom_when and page.input_value("#fWhere1") == custom_where)
        page.click('[data-action="closeOb"]')
        page.wait_for_selector(".today-card")
        check("미실천 기록 유지", "오늘은 못 했어요" in page.inner_text("#view-today"))

        # ---------- 전날 밤 준비 ----------
        page.wait_for_selector(".prep-card")
        page.locator(".prep-card .prep-item").first.click()
        page.wait_for_timeout(300)
        check("준비 체크리스트 자동 생성/체크", "1/3" in page.inner_text(".prep-card"))
        page.fill("#prepNew", "물병 챙기기")
        page.click('[data-action="addPrepItem"]')
        page.wait_for_timeout(250)
        check("준비물 직접 추가", "물병 챙기기" in page.inner_text(".prep-card"))
        shot("13-prep")

        # ---------- 성장 탭 ----------
        page.click('[data-action="setView"][data-view="growth"]')
        page.wait_for_selector(".tree-tile")
        page.wait_for_timeout(300)
        shot("14-growth")
        g = page.inner_text("#view-growth")
        check("성장 정원 나무 표시", page.locator(".tree-tile").count() == 1)
        check("달력 4상태 범례", all(x in g for x in ["완료", "최소 습관 달성", "미실천", "휴식"]))
        check("성장 기록 지표", all(x in g for x in ["누적 실천", "누적 실행 시간", "이번 주 실행률", "현재 레벨"]))
        check("난이도 변화 이력 영역", "난이도 변화 이력" in g)

        # ---------- AI 코치 ----------
        page.click('[data-action="setView"][data-view="coach"]')
        page.wait_for_selector(".report-lead")
        page.wait_for_timeout(300)
        shot("15-coach")
        c = page.inner_text("#view-coach")
        check("AI 코치 리포트 생성", "요일별 실행률" in c and "이번 주 제안" in c)
        check("AI 코치 카드 자리", page.locator(".ai-card").count() == 1)
        check("AI 코칭 고지", "외부 AI" in c and "기기 분석" in c)
        check("AI 연결 실패 시 대체 안내", "AI에 연결하지 못했어요" in c)
        check("코치 분석이 실제 기록 반영", "실천했어요" in c)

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

        # ---------- 두 번째 습관 (3단계 흐름) ----------
        page.locator('.page-overlay [data-action="addHabit"]').click()
        page.wait_for_selector("#obGoal")
        t_new_1 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        page.click('[data-action="obChip"][data-text="매일 책 30페이지 읽기"]')
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5")
        t_new_2 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("새 습관 모달 열 때 정한 색이 설계 후에도 유지", t_new_1.lower() == t_new_2.lower(), f"{t_new_1} → {t_new_2}")
        check("독서 목표 → 페이지 단위 설계", page.input_value("#fSize5") == "30" and "페이지" in page.inner_text(".stage-path"))
        page.fill("#fWhen1", "잠들기 전 밤 10시")
        page.fill("#fWhere1", "침대 옆 협탁에서")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(300)
        shot("17-two-habits")
        check("여러 습관 전환 칩", page.locator(".chip-row .chip").count() >= 2)
        check("습관 전환 시 정체성 변경", "나는 매일 책을 읽는 사람이다" in page.inner_text("#view-today"))
        check("다른 퀘스트 보드 표시", page.locator(".other-quests .oq-row").count() == 1)
        qs2 = page.evaluate("() => window.TM.todayQuests()")
        check("오늘 퀘스트 총계 2개 · 다른 퀘스트 보드 요약",
              qs2["total"] == 2 and f'{qs2["cleared"]}/{qs2["total"]}' in squash(page.inner_text(".other-quests .pill-note")), str(qs2))
        page.click('[data-action="recordDone"]')
        page.wait_for_selector('.quest-card .record-status:has-text("완료했어요")', timeout=8000)
        page.wait_for_timeout(200)
        xp_pre = page.evaluate("() => ({id: window.TM.active().id, xp: window.TM.xpOf(window.TM.active())})")
        check("두 번째 습관도 퀘스트 클리어 (+20 XP)", xp_pre["xp"] == 20, str(xp_pre))

        # ---------- 백업 다운로드 ----------
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        with page.expect_download(timeout=8000) as dl:
            page.click('[data-action="exportData"]')
        download = dl.value
        path = out / f"{args.tag}-backup.json"
        download.save_as(str(path))
        data = json.loads(path.read_text())
        check("JSON 백업 파일 생성", download.suggested_filename.endswith(".json") and len(data["habits"]) == 2, download.suggested_filename)
        page.click('[data-action="closeSettings"]')

        # ---------- 새로고침 후 영속성 ----------
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)
        check("localStorage 영속 저장", page.locator(".chip-row .chip").count() >= 2)
        page.click('[data-action="setView"][data-view="today"]')
        eng = page.locator('.chip-row .chip', has_text="영어")
        if eng.count():
            eng.first.click()
            page.wait_for_timeout(300)
        body = page.inner_text("#view-today")
        check("기록/준비 체크 영속", "최소 습관 달성" in body or "완료했어요" in body or "오늘은 못 했어요" in body)
        xp_now = page.evaluate("(id) => window.TM.xpOf(window.TM.habit(id))", xp_pre["id"])
        check("XP도 새로고침 뒤 유지", xp_now == xp_pre["xp"] and xp_now > 0, f'{xp_pre["xp"]} → {xp_now}')

        # ---------- 다이어트 목표 ----------
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        page.locator('.page-overlay [data-action="addHabit"]').click()
        page.wait_for_selector("#obGoal")
        page.fill("#obGoal", "살을이번달5kg빼고싶어")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5")
        page.wait_for_timeout(450)
        dsz = [page.input_value(f"#fSize{i}") for i in range(1, 6)]
        dact = [page.input_value(f"#fAct{i}") for i in range(1, 6)]
        shot("18-diet-step2")
        check("다이어트: LEVEL 1·5·15·30·45분 설계", dsz == ["1", "5", "15", "30", "45"], str(dsz))
        check("다이어트: 단계 행동이 다이어트용", all(x in " ".join(dact) for x in ["체중", "채소", "야식", "식단", "운동"]), str(dact))
        check("다이어트: 행동 문구 간결(24자 이내)", all(len(x) <= 24 for x in dact), str([len(x) for x in dact]))
        check("다이어트: 기본 문구(할 일 적기) 아님", "할 일 1개 적기" not in " ".join(dact))
        page.fill("#fWhen1", "아침 7시 기상 직후")
        page.fill("#fWhere1", "욕실 체중계 앞에서")
        page.click('[data-action="obPrev"]')
        page.wait_for_selector("#fIdentity")
        did = page.input_value("#fIdentity")
        check("다이어트: 정체성 반영", "가볍고 건강하게" in did, did)
        ob_goto(page, 3)
        dgoal = page.input_value("#fGoal")
        dmin = page.input_value("#fMin")
        check("다이어트: 최종목표 반영", "5kg" in dgoal, dgoal)
        check("다이어트: 최소 기준이 다이어트용", dmin != "1분이라도 오늘 할 일 한 가지 적기", dmin)
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        shot("19-diet-today")
        body = page.inner_text("#view-today")
        check("다이어트: 오늘의 작은 행동 표시", "물 1잔 마시고 체중 재기" in body and "가볍고 건강하게" in body)

        # ---------- 저축 목표 ----------
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        page.locator('.page-overlay [data-action="addHabit"]').click()
        page.wait_for_selector("#obGoal")
        page.fill("#obGoal", "한달에 200만원 저축하기")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5")
        page.wait_for_timeout(450)
        ssz = [page.input_value(f"#fSize{i}").replace(",", "") for i in range(1, 6)]
        sact = [page.input_value(f"#fAct{i}") for i in range(1, 6)]
        shot("20-saving-step2")
        check("저축: 월 200만원 → 하루 단위 금액", ssz == ["1000", "3000", "10000", "30000", "67000"], str(ssz))
        check("저축: 단계 행동이 오늘 할 수 있는 크기", all(x in " ".join(sact) for x in ["지출", "모으기", "예산", "무지출", "자동이체"]), str(sact))
        check("저축: 행동 문구 간결(24자 이내)", all(len(x) <= 24 for x in sact), str([len(x) for x in sact]))
        check("저축: 기본 설계 LV.1~5 언제·어디서는 비어 있음", [page.input_value(f"#fWhen{i}") for i in range(1, 6)] == [""] * 5)
        page.fill("#fWhen1", "아침 커피 마신 직후")
        page.fill("#fWhere1", "주방 식탁에서")
        check("저축: LV.1 입력 → LV.2~5 자동 동기화",
              [page.input_value(f"#fWhen{i}") for i in range(1, 6)] == ["아침 커피 마신 직후"] * 5 and
              [page.input_value(f"#fWhere{i}") for i in range(1, 6)] == ["주방 식탁에서"] * 5)
        ob_goto(page, 3)
        sgoal = page.input_value("#fGoal")
        check("저축: 최종 목표는 월간 목표 유지", "200만원" in sgoal, sgoal)
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        shot("21-saving-today")
        body = page.inner_text("#view-today")
        check("저축: 오늘의 작은 행동 = 지출 1줄+1,000원", "지출 1줄 적고 1,000원 모으기" in body)
        check("저축: 오늘 예상 크기 = 1,000원", "예상 1,000원" in body)

        # ---------- 습관별 테마 색상 ----------
        themes = page.evaluate("() => window.TM_DATA.THEMES.map(t => ({key: t.key, sage: t.vars['--sage']}))")
        palette = {t["key"]: t["sage"] for t in themes}
        state = page.evaluate("""() => ({ habits: window.TM.habits().map(h => ({id: h.id, theme: h.theme, title: h.title})),
                                   active: window.TM.active().theme,
                                   sage: getComputedStyle(document.documentElement).getPropertyValue('--sage').trim() })""")
        check("습관마다 다른 테마 자동 배정", len({x["theme"] for x in state["habits"]}) == len(state["habits"]), str(state["habits"]))
        check("활성 습관 색 = 앱 포인트 컬러", state["sage"].lower() == palette[state["active"]].lower(), f"{state['sage']} vs {palette[state['active']]}")
        page.locator('.chip-row .chip', has_text="영어").first.click()
        page.wait_for_timeout(350)
        sage2 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("칩 전환 시 배경·포인트 색 변경", sage2.lower() != state["sage"].lower(), f"{state['sage']} → {sage2}")
        shot("22-theme-english")

        # ---------- 설계 화면에서 색 변경 ----------
        eng_id = page.evaluate("() => window.TM.active().id")
        page.click(f'[data-action="editHabit"][data-id="{eng_id}"]')
        page.wait_for_selector(".theme-row")
        check("설계 화면에 6가지 색상 칩 (1단계)", page.locator(".theme-chip").count() == 6, str(page.locator(".theme-chip").count()))
        keep_identity = page.input_value("#fIdentity")
        page.click('.theme-chip[data-theme="lavender"]')
        page.wait_for_timeout(300)
        sage3 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        shot("23-theme-picker")
        check("색상 칩으로 직접 변경 (미리보기 적용)", sage3.lower() == palette["lavender"].lower(), f"{sage3} vs {palette['lavender']}")
        check("색 변경 시 입력 내용 유지", page.input_value("#fIdentity") == keep_identity)
        ob_goto(page, 3)
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        saved_theme = page.evaluate("() => window.TM.active().theme")
        check("바꾼 색이 습관에 저장됨", saved_theme == "lavender", saved_theme)

        # ---------- 습관 바로 삭제 (칩 ×) ----------
        diet_id = page.evaluate("() => (window.TM.habits().find(h => h.type === 'diet') || {}).id")
        page.locator('.chip-row .chip', has_text="영어").first.click()
        page.wait_for_timeout(300)
        active_before = page.evaluate("() => window.TM.active().id")
        before = page.evaluate("() => window.TM.habits().length")
        check("칩 오른쪽 × 삭제 버튼", page.locator(f'.chip-row .chip[data-id="{diet_id}"] .chip-x').count() == 1)
        page.click(f'.chip-row .chip[data-id="{diet_id}"] .chip-x')
        page.wait_for_selector('[data-action="confirmOk"]')
        shot("24-delete-confirm")
        check("칩 × → 삭제 확인창(칩 선택 안 됨)",
              "삭제할까요" in page.inner_text(".sheet") and page.evaluate("() => window.TM.active().id") == active_before,
              f'{page.evaluate("() => window.TM.active().id")} vs {active_before}')
        page.click('[data-action="confirmOk"]')
        page.wait_for_timeout(450)
        after = page.evaluate("() => window.TM.habits().length")
        check("확인 1번으로 즉시 삭제", after == before - 1, f"{before} → {after}")

        # ---------- PWA ----------
        pwa = page.evaluate("""async () => {
          const m = await fetch('./manifest.json', {cache:'no-store'});
          const man = await m.json();
          const sw = await fetch('./sw.js', {cache:'no-store'});
          const reg = ('serviceWorker' in navigator) ? await navigator.serviceWorker.getRegistration() : null;
          return {manifestStatus: m.status, name: man.name, short: man.short_name, icons: man.icons.length,
                  swStatus: sw.status, swActive: !!(reg && (reg.active || reg.installing || reg.waiting))};
        }""")
        check("PWA manifest (이름/아이콘)", pwa["manifestStatus"] == 200 and pwa["name"] == "습관나무" and pwa["short"] == "습관나무" and pwa["icons"] >= 3, str(pwa))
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
        check("최근 7일 분석 → 난이도 상향 제안", page.locator(".banner").count() == 1 and "늘려볼까요" in page.inner_text(".banner"))
        combo = page.evaluate("() => window.TM.comboOf(window.TM.active())")
        lvl = page.evaluate("() => window.TM.xpLevel(window.TM.xpOf(window.TM.active())).level")
        check("연속 콤보 계산", combo >= 3, f"combo={combo}")
        check("누적 XP → LV 상승", lvl >= 6, f"LV={lvl}")
        qs = page.evaluate("() => window.TM.todayQuests()")
        check("오늘 퀘스트 클리어 요약 반영", qs["cleared"] >= 1 and qs["total"] >= 1 and
              f'{qs["cleared"]}/{qs["total"]}' in squash(page.inner_text(".other-quests .pill-note")), str(qs))
        check("30일 기록 주입 후에도 상단 HUD 없음", page.locator(".quest-hud").count() == 0)
        page.click('[data-action="acceptSuggestion"]')
        page.wait_for_timeout(400)
        body = page.inner_text("#view-today")
        lv_now = page.evaluate("() => window.TM.active().currentLevel")
        check("동의 후에만 레벨 변경 (LEVEL 2)", lv_now == 2 and "영어 3문장 따라 말하기" in body and "예상 5분" in body, f"level={lv_now}")
        check("제안 수락 후 배너 정리", page.locator(".banner").count() == 0)
        check("퀘스트 배지 LV.2 반영", "LV.2" in squash(page.inner_text(".quest-badge")) and page.locator(".lv-chip").inner_text().strip() == "L2",
              squash(page.inner_text(".quest-badge")))
        shot("26-level-up")

        page.click('[data-action="setView"][data-view="growth"]')
        page.wait_for_selector(".tree-tile")
        page.wait_for_timeout(400)
        shot("27-garden-grown")
        g = page.inner_text("#view-growth")
        check("성장 정원 5단계 (꽃과 열매)", "꽃과 열매" in g)
        check("달력 4상태 실제 기록", page.locator(".cal-day.done").count() >= 5 and page.locator(".cal-day.missed").count() >= 1 and page.locator(".cal-day.rest").count() >= 1)
        check("난이도 변화 이력 기록", "LEVEL 1 →" in g and "AI 제안 수락" in g)
        page.click('[data-action="openHabitSheet"]')
        page.wait_for_selector(".sheet h3")
        check("나무 터치 → 습관 상세", "누적 실천" in page.inner_text(".sheet"))
        page.click('[data-action="closeSheet"]')

        page.click('[data-action="setView"][data-view="coach"]')
        page.wait_for_selector(".report-lead")
        page.wait_for_timeout(400)
        shot("28-coach-seeded")
        c = page.inner_text("#view-coach")
        check("주간 리포트에 요일/난이도/실패 분석", "요일별 실행률" in c and "체감 난이도" in c and "자주 막힌 지점" in c)
        check("코치 인사이트 생성", page.locator(".insight").count() >= 2)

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
              imported.get("when") == "아침 6시 기상 직후" and imported.get("where") == "거실 매트 위에서" and imported.get("action") == "스트레칭 2분", str(imported))
        page.evaluate("""(raw) => { localStorage.setItem('tinyme.v1', raw); location.reload(); }""", legacy_raw)
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(500)
        shot("29-legacy")
        legacy_plan = squash(page.inner_text(".quest-plan")) if page.locator(".quest-plan").count() else ""
        legacy_body = squash(page.inner_text("#view-today"))
        check("구데이터도 오늘 카드에 언제·어디서 표시",
              "아침6시기상직후" in legacy_plan and "거실매트위에서" in legacy_plan and "스트레칭2분" in legacy_body, legacy_plan)
        page.click('[data-action="editHabit"][data-id="legacy1"]')
        page.wait_for_selector("#fIdentity")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fWhen1")
        check("구데이터 수정 화면(2단계)에 가이드라인 채워짐",
              page.input_value("#fWhen1") == "아침 6시 기상 직후" and page.input_value("#fWhere1") == "거실 매트 위에서" and page.input_value("#fAct1") == "스트레칭 2분")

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
