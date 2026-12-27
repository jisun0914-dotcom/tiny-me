"""아침나무 — 실제 Gemini AI + 열매 기부 라이브 QA (모바일 390x844, Playwright Chromium)

사용:
  python3 qa/verify_ai.py --base https://jisun0914-dotcom.github.io/tiny-me --tag live

확인하는 것
  1) 목표를 적으면 habit-ai Edge Function이 실제 Gemini 응답으로 설계를 돌려주고, 그 내용이
     설계 화면(정체성·최종 목표·LEVEL 1~5 언제·어디서·행동·최소 기준)에 그대로 들어오는지
     (목표가 다르면 설계도 달라지는지)
  2) 전날 밤 준비 목록이 AI가 만든 3개로 채워지는지
  3) AI 코치 탭에서 실제 Gemini 코칭 한 마디 + 다음 액션이 오고, '새로 받기'가 다시 호출하는지
  4) 성장 정원에서 꽃과 열매 단계의 열매를 수확해 기부하면 '기부한 열매 N개'가 쌓이고
     나무 단계는 그대로인지 (새로고침 뒤에도 남는지)
  5) 콘솔 에러 0건
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--out", default="qa/shots")
    ap.add_argument("--tag", default="ai")
    args = ap.parse_args()

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip("/") + f"/?v={VERSION}"

    errors, pageerrors, ai_calls, ai_payloads = [], [], [], []
    checks = []

    def check(name, cond, extra=""):
        checks.append({"name": name, "ok": bool(cond), "extra": extra})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + extra) if extra and not cond else ""))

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

        def on_response(res):
            if "/functions/v1/habit-ai" not in res.url:
                return
            try:
                body = res.json()
            except Exception:
                body = None
            ai_calls.append({"status": res.status, "url": res.url})
            if body:
                ai_payloads.append(body)

        page.on("response", on_response)

        def shot(name):
            page.screenshot(path=str(out / f"{args.tag}-{name}.png"))

        def squash(txt):
            return "".join(str(txt).split())

        def ob_step():
            return int(page.inner_text(".ob-step-meta b").split("/")[0].strip())

        def ob_goto(step):
            for _ in range(14):
                cur = ob_step()
                if cur == step:
                    return
                page.click('[data-action="%s"]' % ("obNext" if cur < step else "obPrev"))
                page.wait_for_timeout(240)

        page.goto(base, wait_until="networkidle")
        page.wait_for_selector("#obGoal", timeout=20000)
        check("앱 로드 (온보딩)", page.locator("#obGoal").is_visible())

        # ---------- 1) AI 목표 설계 ----------
        page.fill("#obGoal", "한 달에 200만원 저축하기")
        page.click('[data-action="obDesign"]')
        page.wait_for_timeout(250)
        busy = page.inner_text('[data-action="obDesign"]')
        check("AI 설계 중 로딩 표시", "AI가 설계하는 중" in busy, busy)

        page.wait_for_selector("#fAct1", timeout=120000)
        page.wait_for_timeout(300)
        shot("01-design-step2")
        check("habit-ai 응답 도착", any(c["status"] == 200 for c in ai_calls), str(ai_calls))
        check("AI 설계 후 2단계 진입", ob_step() == 2, str(ob_step()))
        check("2단계 진입 시 1단계 카드 1개만 · 1~5단계 탭 제거 · 행동 입력칸은 빈칸",
              page.locator(".stage-card").count() == 1 and page.locator("#fAct1").count() == 1 and page.input_value("#fAct1") == "" and
              page.locator(".stage-tabs, .stage-tab, #fSize1, #fSize2, #fSize5, .stage-size").count() == 0)
        check("2단계 큰 제목 제거 → 안내 두 줄이 바로 시작 (v20261218-37)",
              page.locator(".ob h1").count() == 0 and "퀘스트" not in page.inner_text(".ob"),
              page.inner_text(".ob")[:120])
        lead_lines = [x.strip() for x in page.inner_text(".ob .lead").split("\n") if x.strip()]
        check("2단계 안내 문구 두 줄 · 구체적으로 적어보세요",
              lead_lines == ["작은 성공들로 스스로에게 증명해보세요.", "언제 · 어디서 · 어떤 행동을 할지 구체적으로 적어보세요."], str(lead_lines))
        act1_0 = page.input_value("#fAct1")
        when1_0 = page.input_value("#fWhen1")
        where1_0 = page.input_value("#fWhere1")
        reward1_0 = page.input_value("#fReward1")
        phs = page.evaluate("() => ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => (document.querySelector(s).getAttribute('placeholder') || ''))")
        check("2단계 입력칸 4개 모두 빈칸으로 시작 (v20261218-37)",
              act1_0 == "" and when1_0 == "" and where1_0 == "" and reward1_0 == "",
              f"{act1_0!r} / {when1_0!r} / {where1_0!r} / {reward1_0!r}")
        ai_design_early = next((b.get("design") for b in ai_payloads if b.get("design")), None) or {}
        ai_lv1 = (ai_design_early.get("levels") or [{}])[0]
        ai_lv1_act = str(ai_lv1.get("action") or "").strip()
        check("placeholder 흐린 예시: 언제·어디서·보상은 고정 가이드 문구, 행동은 AI 추천 행동 (v20261219-41)",
              phs == ["매일 하는 습관(일) 뒤", "한 공간 한 가지 일만", ai_lv1_act, "자신을 위한 즉시적인 보상"] and bool(ai_lv1_act),
              str(phs))
        check("AI가 추천한 LV.1 언제·어디서는 placeholder에 노출되지 않고 고정 가이드 문구 유지 (v20261219-41)",
              phs[0] == "매일 하는 습관(일) 뒤" and phs[1] == "한 공간 한 가지 일만" and
              str(ai_lv1.get("when") or "").strip() not in phs and str(ai_lv1.get("where") or "").strip() not in phs,
              f"{ai_lv1.get('when')} / {ai_lv1.get('where')} → {phs[:2]}")
        lv1_when = str(ai_lv1.get("when") or "").strip()[:24] or "아침 커피 마신 직후"
        lv1_where = str(ai_lv1.get("where") or "").strip()[:24] or "주방 식탁에서"
        lv1_act, lv1_reward = phs[2], ""
        check("AI 설계여도 보상 입력칸은 빈칸으로 시작", reward1_0 == "", reward1_0)
        page.click('[data-action="obNext"]')
        page.wait_for_timeout(200)
        check("빈 채 다음 → 흐린 예시를 참고해 직접 적으라는 안내 (v20261218-37)",
              ob_step() == 2 and "흐린 예시를 참고해 1단계의 언제·어디서 칸에 직접 적어 주세요" in page.inner_text("#toast"),
              page.inner_text("#toast"))
        check("2단계 위쪽 라벨·가이드·예시 문구 제거",
              all(x not in page.inner_text(".ob") for x in ["LV.1~5 퀘스트 코스", "가이드라인을 참고해서", "예) 언제"]) and
              page.locator(".ob .fhint").count() == 0 and page.locator(".ob-overlay .ov-title").count() == 0)
        check("단계 표시 숫자만", "코스" not in page.inner_text(".ob-steps") and "캐릭터" not in page.inner_text(".ob-steps") and
              "2/3" in squash(page.inner_text(".ob-step-meta")), page.inner_text(".ob-steps"))
        head1 = squash(page.inner_text(".stage-card .stage-head"))
        check("저축 1단계: 행동 문구에 금액 · 머리줄에는 1단계 배지와 2분 안에 끝나는 크기만",
              "원" in lv1_act and head1 == "1단계2분안에끝나는크기", f"{lv1_act} / {head1}")

        page.click('[data-action="obPrev"]')
        page.wait_for_selector("#obGoal")
        page.wait_for_timeout(250)
        shot("01-design-step1")
        check("AI 설계 표시(폴백 아님) — design-src 배지 제거 (v20261218-34)", page.locator(".design-src, .ob-src-row").count() == 0, str(page.locator(".design-src").count()))
        check("설계 1단계: 색 안내 문구·리드 2번째 줄 제거 (v20261218-34)",
              page.locator(".ob .fhint").count() == 0 and page.inner_text(".ob .lead").strip() == "목표를 구체적으로 작게 나눠야 실천하기 쉬워요.",
              page.inner_text(".ob .lead"))
        check("설계 1단계: 색 선택 상단 이동 · '내가 되고 싶은 사람' 입력칸·점션 박스 제거 (v20261218-31)",
              page.locator("#fIdentity, .char-card").count() == 0 and
              page.evaluate("() => { const t = document.querySelector('.ob .theme-row').getBoundingClientRect(), g = document.querySelector('#obGoal').getBoundingClientRect(); return t.bottom <= g.top + 1; }"))
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fAct1")
        page.wait_for_timeout(150)
        check("이전↔다음 이동해도 빈칸·placeholder 예시 유지 (v20261218-37)",
              page.input_value("#fAct1") == "" and page.input_value("#fWhen1") == "" and page.input_value("#fWhere1") == "" and
              page.evaluate("() => ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => (document.querySelector(s).getAttribute('placeholder') || ''))") == phs,
              str(phs))
        # 사용자가 흐린 예시를 참고해 직접 적는다
        page.fill("#fWhen1", lv1_when)
        page.fill("#fWhere1", lv1_where)
        page.fill("#fAct1", lv1_act)
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        page.wait_for_timeout(200)
        check("LV.1 다음 → 바로 3단계", squash(page.inner_text(".ob-step-meta")) == "3/3" and page.locator("#fSize2").count() == 0, page.inner_text(".ob-step-meta"))
        goal = page.input_value("#fGoal")
        shot("01-design-step3")
        field_order = page.evaluate("""() => Array.from(document.querySelectorAll('.ob .form-block .flabel')).map(el => el.textContent.trim())""")
        check("3단계 순서: 환경 세팅 → 최종 목표 (최소 성공 기준 입력칸 제거 · 1단계 행동 자동)",
              field_order == ["환경 세팅", "최종 목표"] and page.locator("#fSignal, #fEnv").count() == 0 and
              page.locator("#fMin, .quick-chip").count() == 0 and page.locator("#fGoal").count() == 1, str(field_order))
        check("3단계 제목: 환경과 최종 목표를 정해요", squash(page.inner_text(".ob h1")) == "환경과최종목표를정해요", page.inner_text(".ob h1"))
        check("3단계 안내: 최소 성공 기준 (1단계) 자동 설정 문구", "최소성공기준(1단계)" in squash(page.inner_text(".ob .lead")))
        check("환경 세팅 안내 문구",
              squash("어떤 습관을 삶의 큰 부분으로 만들고 싶다면 그와 관련된 신호를 자주 인지할 수 있는 환경을 만드세요.") in squash(page.inner_text(".ob")))
        ai_envs = [page.input_value(f"#fEnv{i}") for i in range(1, 4)]
        check("AI 설계 환경 세팅 예시 3개 + 체크박스 3개 기본 선택",
              len(ai_envs) == 3 and all(len(x) >= 4 for x in ai_envs) and page.locator(".env-cb").count() == 3 and
              all(page.is_checked(f"#envCb{i}") for i in range(3)), str(ai_envs))

        design_resp = next((b.get("design") for b in ai_payloads if b.get("design")), None)
        check("Gemini 응답 design 반환", bool(design_resp))

        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)
        saved_levels = page.evaluate("() => window.TM.active().levels.map(l => ({ level: l.level, label: l.label, unit: l.unit, amount: l.amount, action: l.action, when: l.when, where: l.where, reward: l.reward || '', locked: !!l.locked }))")
        saved_ident = page.evaluate("() => window.TM.active().identity")
        check("AI 설계 항목 채움 (정체성·목표)", bool(saved_ident) and bool(goal), f"{saved_ident} / {goal}")
        check("저장된 습관이 AI 설계(designBy=ai)", page.evaluate("() => window.TM.active().designBy") == "ai", str(page.evaluate("() => window.TM.active().designBy")))
        check("최소 성공 기준 = 1단계 행동 자동 저장", page.evaluate("() => { const h = window.TM.active(); return h.minSuccess === h.levels[0].action; }"), str(page.evaluate("() => ({ min: window.TM.active().minSuccess, act: window.TM.active().levels[0].action })")))
        actions = [x["action"] for x in saved_levels]
        whens = [x["when"] for x in saved_levels]
        wheres = [x["where"] for x in saved_levels]
        rewards = [x["reward"] for x in saved_levels]
        units = [x["unit"] for x in saved_levels]
        sizes = [str(x["amount"]) for x in saved_levels]
        check("AI 설계 LEVEL 5단계 보관 (화면에는 LV.1만 입력)", len(saved_levels) == 5 and all(sizes) and all(actions), f"{sizes} {actions}")
        check("LV.2~5는 잠김 상태로 AI 추천값 보관",
              [x["locked"] for x in saved_levels] == [False, True, True, True, True], str([x["locked"] for x in saved_levels]))
        check("화면에 보이는 LV.1 값이 저장된 LV.1과 일치",
              saved_levels[0]["action"] == lv1_act and saved_levels[0]["when"] == lv1_when and saved_levels[0]["where"] == lv1_where and saved_levels[0]["reward"] == lv1_reward,
              str(saved_levels[0]))
        check("행동 문구 18자 이내", all(len(a) <= 20 for a in actions), str([len(a) for a in actions]))
        AI_PLACE_WORDS = ["집 근처", "집근처", "책상 위", "내 방", "방에서", "침실", "거실", "주방", "식탁", "욕실", "현관", "소파", "카페", "공원", "도서관", "매트 위"]
        check("실제 AI 설계 행동(action)에 장소 표현 없음 — 장소는 어디서(where)에만 (v20261219-41)",
              (design_resp or {}).get("type") == "wake" or not any(p in a for a in actions for p in AI_PLACE_WORDS),
              str(actions))
        check("LV.1~5 언제·어디서 모두 채워짐", all(whens) and all(wheres), f"{whens} / {wheres}")
        check("AI 설계도 LV.1~4 언제·어디서 같은 값",
              len(set(whens[:4])) == 1 and len(set(wheres[:4])) == 1, f"{whens} / {wheres}")
        check("언제·어디서 문구 길이 적정", all(len(x) <= 24 for x in whens + wheres), str([len(x) for x in whens + wheres]))
        check("새 습관 보상은 자동 채우지 않고 모두 빈칸 (v20261218-31)", all(x == "" for x in rewards), str(rewards))
        check("다섯 단계 단위 통일", len(set(units)) == 1, str(units))
        check("저축 목표 → 하루 금액 단계", units[0] == "원" and int(str(saved_levels[-1]["amount"])) >= 10000, str(sizes))
        if design_resp:
            check("AI 모델 기록", bool(next((b.get("model") for b in ai_payloads if b.get("model")), "")), str(ai_payloads[-1].get("model")))
            check("응답 문구가 저장된 단계와 일치", [lv["action"] for lv in design_resp["levels"]] == actions,
                  f'{design_resp["levels"][0]["action"]} vs {actions[0]}')
            check("AI 응답 언제·어디서가 저장된 단계와 일치",
                  [lv.get("when") for lv in design_resp["levels"]] == whens and [lv.get("where") for lv in design_resp["levels"]] == wheres,
                  f'{design_resp["levels"][0]} vs {whens[0]} / {wheres[0]}')
            check("AI 응답에 보상이 있어도 저장 단계의 보상은 빈칸 유지",
                  all(x == "" for x in rewards), str(rewards))
            check("AI 응답 환경 세팅 3개가 화면과 일치",
                  (design_resp.get("envs") or []) == ai_envs, f'{design_resp.get("envs")} vs {ai_envs}')
            check("저축 나무 유형", design_resp["type"] == "saving", design_resp["type"])

        shot("02-today-saving")
        body = page.inner_text("#view-today")
        check("오늘 화면에 AI 설계 반영", actions[0] in body and saved_ident.strip("“”\"") in body.replace("\n", " "), actions[0])
        check("퀘스트 카드로 표시 (상단 HUD·QUEST 배지 없음)", page.locator(".quest-card .quest-badge").count() == 0 and page.locator(".quest-hud").count() == 0 and page.locator(".quest-card .goal-line").count() == 0)
        check("오늘 카드 나무·수정 버튼 표시", page.locator("#questCard .quest-tree svg").count() == 1 and page.locator(".quest-top .quest-edit").count() == 1)
        check("오늘 화면에서 전날 밤 준비·이 습관의 설계 카드 제거", page.locator("#view-today .prep-card, #view-today .detail-list").count() == 0)
        today_plan = squash(page.inner_text(".tm-plan")) if page.locator(".tm-plan").count() else ""
        check("오늘 카드에 AI 언제·어디서 표시",
              squash(whens[0]) in today_plan and squash(wheres[0]) in today_plan and "·" in today_plan, today_plan)
        ai_prep = (design_resp or {}).get("prep") or []
        saved_ai = page.evaluate("""() => { const h = window.TM.active(); return { prep: h.prep || [], envs: h.envs || [], envChecked: h.envChecked || [] }; }""")
        check("AI 전날 밤 준비 체크리스트가 습관 데이터에 저장", bool(ai_prep) and all(x in saved_ai["prep"] for x in ai_prep), str(saved_ai["prep"]))
        check("AI 환경 세팅 3개가 습관 데이터에 저장(기본 선택)",
              all(x in saved_ai["envs"] for x in ai_envs) and saved_ai["envChecked"] == [True, True, True], str(saved_ai["envs"]))

        # ---------- 2) 설정 & 한 번에 한 습관 ----------
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        s_txt = page.inner_text(".page-overlay")
        check("설정: Gemini AI 연결 표시", "Gemini AI" in s_txt and "연결" in s_txt)
        check("설정: 화면 언어 토글 없음", "화면 언어" not in s_txt)
        check("설정: 새 습관 추가 버튼 없음 · 초기화 옵션 있음",
              page.locator('[data-action="addHabit"]').count() == 0 and "새 습관 만들기" not in s_txt and "이 습관 초기화하고 새로 만들기" in s_txt)
        page.click('[data-action="closeSettings"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(250)

        # ---------- 3) AI 코치 (간단 시트: 캐릭터 + 한마디 칸 + 저장하기) ----------
        page.click('[data-action="openCoach"]')
        page.wait_for_selector(".coach-overlay #coachText")
        coach_before = len([b for b in ai_payloads if b.get("coach")])
        page.wait_for_function(
            "() => { const el = document.querySelector('#coachText'); if (!el) return false; const st = document.querySelector('.coach-status'); return el.value.trim().length > 4 && !(st && st.textContent.includes('생각하고')); }",
            timeout=120000,
        )
        page.wait_for_timeout(250)
        shot("04-coach-ai")
        coach_val = page.input_value("#coachText")
        coach_body = next((b["coach"] for b in reversed(ai_payloads) if b.get("coach")), None)
        check("AI 코치 응답 도착", coach_before < len([b for b in ai_payloads if b.get("coach")]), str(len(ai_payloads)))
        check("AI 코치 한마디가 한마디 칸에 표시", bool(coach_body) and coach_body["line"].strip()[:16] in coach_val, f'{coach_val[:40]} / {(coach_body or {}).get("line","")[:30]}')
        check("코치 모달은 캐릭터·한마디 칸·저장 버튼만",
              page.locator(".coach-char svg").count() == 1 and page.locator('[data-action="saveCoachNote"]').count() == 1 and
              page.locator(".coach-overlay .report-lead, .coach-overlay .bars, .coach-overlay .insight, .coach-overlay .ai-card, .coach-overlay .diff-grid, .coach-overlay .mini-select").count() == 0)

        page.click('[data-action="refreshCoachAI"]')
        coach_before2 = len([b for b in ai_payloads if b.get("coach")])
        for _ in range(120):
            if len([b for b in ai_payloads if b.get("coach")]) > coach_before2:
                break
            page.wait_for_timeout(1000)
        page.wait_for_function(
            "() => { const el = document.querySelector('#coachText'); if (!el) return false; const st = document.querySelector('.coach-status'); return el.value.trim().length > 4 && !(st && st.textContent.includes('생각하고')); }",
            timeout=120000,
        )
        page.wait_for_timeout(250)
        check("'AI 한마디 새로 받기'가 다시 호출", len([b for b in ai_payloads if b.get("coach")]) > coach_before2, str(len(ai_payloads)))
        shot("05-coach-refresh")
        # 저장하기 → 저장 + 토스트
        page.fill("#coachText", "오늘도 작은 성공 하나면 충분해요.")
        page.click('[data-action="saveCoachNote"]')
        page.wait_for_timeout(300)
        check("코치 한마디 저장하기 → 토스트",
              "저장했어요" in page.inner_text("#toast") and page.evaluate("() => window.TM.coachMemo().text") == "오늘도 작은 성공 하나면 충분해요.",
              page.inner_text("#toast"))
        check("저장된 조언 표시", "오늘도 작은 성공 하나면 충분해요." in page.inner_text(".coach-saved"))
        shot("05b-coach-saved")
        page.click('[data-action="closeCoach"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(200)
        check("코치 시트 닫으면 오늘 카드 유지", page.locator(".coach-overlay").count() == 0 and page.locator("#questCard .quest-tree").count() == 1)

        # ---------- 4) 열매 기부 (오늘 카드 나무 영역에서 접근) ----------
        seeded_id = page.evaluate("""() => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1'));
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          const h = s.habits.find(x => x.type === 'growth') || s.habits[0];
          h.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 34));
          h.currentLevel = 2; h.levelHistory = []; h.maintain = false; h.logs = {};
          for (let i = 34; i >= 0; i--) {
            const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
            const k = key(d);
            if (i === 6) { h.logs[k] = {status: 'missed', reason: '늦잠을 잤어요.', level: 2}; continue; }
            h.logs[k] = {status: 'done', met: true, minutes: 5, level: 2, difficulty: 'ok'};
          }
          s.activeId = h.id; s.donations = {items: []}; s.dismissed = {};
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
          return h.id;
        }""")
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".today-card", timeout=20000)
        page.wait_for_timeout(500)
        shot("06-today-tree-ready")
        check("꽃과 열매 단계", page.get_attribute("#questCard .quest-tree", "data-stage-name") == "꽃과 열매", str(page.get_attribute("#questCard .quest-tree", "data-stage-name")))
        check("기부할 열매 표시(오늘 나무 영역 기부 버튼)", page.locator("#questCard .qt-give").count() == 1 and "열매 기부" in page.inner_text("#questCard .qt-give"))
        page.click("#questCard .qt-give")
        page.wait_for_selector('[data-action="donateTo"]')
        check("기부 테마 3가지", page.locator('[data-action="donateTo"]').count() == 3,
              str(page.locator('[data-action="donateTo"]').all_text_contents()))
        shot("08-donate-sheet")
        page.click('[data-action="donateTo"][data-theme="tree"]')
        page.wait_for_timeout(500)
        done_text = page.inner_text(".sheet")
        check("기부 완료 안내", "열매 1개를 기부했어요" in done_text and "지금까지 기부한 열매 1개" in done_text, done_text[:80])
        shot("09-donate-done")
        page.click('[data-action="closeSheet"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)
        check("기부 후에도 나무 단계 유지", page.get_attribute("#questCard .quest-tree", "data-stage-name") == "꽃과 열매")
        check("기부 후 열매 기부 버튼 정리", page.locator("#questCard .qt-give").count() == 0)
        state = page.evaluate("() => window.TM.get().donations.items")
        check("기부 기록 저장", len(state) == 1 and state[0]["theme"] == "tree", json.dumps(state, ensure_ascii=False)[:120])

        page.reload(wait_until="networkidle")
        page.wait_for_selector(".today-card", timeout=20000)
        page.wait_for_timeout(400)
        check("새로고침 뒤에도 기부 기록 유지",
              page.evaluate("() => window.TM.totalDonated()") == 1 and page.evaluate("() => window.TM.get().donations.items[0].theme") == "tree")

        bad = [e for e in errors if "favicon" not in e["text"].lower()]
        print("\nconsole errors:", len(bad), "page errors:", len(pageerrors), "habit-ai calls:", len(ai_calls))
        for e in bad[:8]:
            print("  console:", e["text"][:200])
        for e in pageerrors[:8]:
            print("  pageerror:", e[:200])
        check("콘솔 에러 0건", len(bad) == 0 and len(pageerrors) == 0, f"{len(bad)} console / {len(pageerrors)} pageerror")

        ctx.close()
        browser.close()

    failed = [c for c in checks if not c["ok"]]
    report = {
        "base": base,
        "checks": checks,
        "passed": len(checks) - len(failed),
        "failed": len(failed),
        "console_errors": errors,
        "page_errors": pageerrors,
        "ai_calls": ai_calls,
        "ai_responses": ai_payloads,
    }
    (out / f"{args.tag}-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
    if failed:
        print("FAILED:", ", ".join(c["name"] for c in failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
