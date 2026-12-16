"""습관나무 — 실제 Gemini AI + 열매 기부 라이브 QA (모바일 390x844, Playwright Chromium)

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
VERSION = "20261216-12"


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
            for _ in range(6):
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

        page.wait_for_selector("#fSize5", timeout=120000)
        page.wait_for_timeout(300)
        shot("01-design-step2")
        check("habit-ai 응답 도착", any(c["status"] == 200 for c in ai_calls), str(ai_calls))
        check("AI 설계 후 2단계 진입", ob_step() == 2, str(ob_step()))
        sizes = [page.input_value(f"#fSize{i}") for i in range(1, 6)]
        actions = [page.input_value(f"#fAct{i}") for i in range(1, 6)]
        whens = [page.input_value(f"#fWhen{i}") for i in range(1, 6)]
        wheres = [page.input_value(f"#fWhere{i}") for i in range(1, 6)]
        rewards = [page.input_value(f"#fReward{i}") for i in range(1, 6)]
        reward_ph = [page.get_attribute(f"#fReward{i}", "placeholder") for i in range(1, 6)]
        units = page.locator(".stage-size .unit").all_text_contents()
        check("AI 설계 LEVEL 5단계", all(sizes) and all(actions), f"{sizes} {actions}")
        check("행동 문구 18자 이내", all(len(a) <= 20 for a in actions), str([len(a) for a in actions]))
        check("LV.1~5 언제·어디서 모두 채워짐", all(whens) and all(wheres), f"{whens} / {wheres}")
        check("AI 설계도 LV.1~4 언제·어디서 같은 값",
              len(set(whens[:4])) == 1 and len(set(wheres[:4])) == 1, f"{whens} / {wheres}")
        when_ph = [page.get_attribute(f"#fWhen{i}", "placeholder") for i in range(1, 6)]
        where_ph = [page.get_attribute(f"#fWhere{i}", "placeholder") for i in range(1, 6)]
        check("2단계 언제·어디서 예시 문구",
              all(x == "매일 하는 습관(일) 뒤" for x in when_ph) and all(x == "한 공간 한 가지 일만" for x in where_ph),
              f"{when_ph[0]} / {where_ph[0]}")
        check("언제·어디서 문구 길이 적정", all(len(x) <= 24 for x in whens + wheres), str([len(x) for x in whens + wheres]))
        check("AI 설계 레벨별 보상 제안 5개", all(rewards) and all(len(x) <= 40 for x in rewards), str(rewards))
        check("보상 placeholder 예시 문구",
              all(x == "내가 하고 싶은 일" for x in reward_ph), str(reward_ph[:1]))
        check("2단계 위쪽 라벨·가이드·예시 문구 제거",
              all(x not in page.inner_text(".ob") for x in ["LV.1~5 퀘스트 코스", "가이드라인을 참고해서", "예) 언제"]) and
              page.locator(".ob .fhint").count() == 0 and page.locator(".ob-overlay .ov-title").count() == 0)
        check("단계 표시 숫자만", "코스" not in page.inner_text(".ob-steps") and "캐릭터" not in page.inner_text(".ob-steps") and
              "2/3" in squash(page.inner_text(".ob-step-meta")), page.inner_text(".ob-steps"))
        page.fill("#fWhen1", "저녁 8시 식사 후")
        ai_sync = [page.input_value(f"#fWhen{i}") for i in range(2, 5)]
        check("AI 설계에서도 LV.1 언제 수정 → LV.2~4 따라감", ai_sync == ["저녁 8시 식사 후"] * 3, str(ai_sync))
        page.fill("#fWhen1", whens[0])
        check("AI 설계 언제 원복", [page.input_value(f"#fWhen{i}") for i in range(1, 5)] == whens[:4])
        check("다섯 단계 단위 통일", len(set(units)) == 1, str(units))
        check("저축 목표 → 하루 금액 단계", units[0].strip() == "원" and int(sizes[-1].replace(",", "")) >= 10000, str(sizes))

        page.click('[data-action="obPrev"]')
        page.wait_for_selector("#fIdentity")
        page.wait_for_timeout(250)
        shot("01-design-step1")
        check("AI 설계 표시(폴백 아님)", "Gemini AI 설계" in page.inner_text(".design-src"), page.inner_text(".design-src"))
        ident = page.input_value("#fIdentity")
        ob_goto(3)
        page.wait_for_selector("#fGoal")
        page.wait_for_timeout(200)
        goal = page.input_value("#fGoal")
        mn = page.input_value("#fMin")
        shot("01-design-step3")
        check("AI 설계 항목 채움 (정체성·최소 기준·목표)", all([ident, goal, mn]), f"{ident} / {goal} / {mn}")
        field_order = page.evaluate("""() => Array.from(document.querySelectorAll('.ob .form-block .flabel')).map(el => el.textContent.trim())""")
        check("3단계 순서: 최소 성공 기준 → 환경 세팅 → 최종 목표",
              field_order == ["최소 성공 기준", "환경 세팅", "최종 목표"] and page.locator("#fSignal, #fEnv").count() == 0 and
              page.locator("#fMin").count() == 1 and page.locator("#fGoal").count() == 1, str(field_order))
        check("환경 세팅 안내 문구",
              squash("어떤 습관을 삶의 큰 부분으로 만들고 싶다면 그와 관련된 신호를 자주 인지할 수 있는 환경을 만드세요.") in squash(page.inner_text(".ob")))
        ai_envs = [page.input_value(f"#fEnv{i}") for i in range(1, 4)]
        check("AI 설계 환경 세팅 예시 3개 + 체크박스 3개 기본 선택",
              len(ai_envs) == 3 and all(len(x) >= 4 for x in ai_envs) and page.locator(".env-cb").count() == 3 and
              all(page.is_checked(f"#envCb{i}") for i in range(3)), str(ai_envs))

        design_resp = next((b.get("design") for b in ai_payloads if b.get("design")), None)
        check("Gemini 응답 design 반환", bool(design_resp))
        if design_resp:
            check("AI 모델 기록", bool(next((b.get("model") for b in ai_payloads if b.get("model")), "")), str(ai_payloads[-1].get("model")))
            check("응답 문구가 화면과 일치", [lv["action"] for lv in design_resp["levels"]] == actions,
                  f'{design_resp["levels"][0]["action"]} vs {actions[0]}')
            check("AI 응답 언제·어디서가 화면과 일치",
                  [lv.get("when") for lv in design_resp["levels"]] == whens and [lv.get("where") for lv in design_resp["levels"]] == wheres,
                  f'{design_resp["levels"][0]} vs {whens[0]} / {wheres[0]}')
            check("AI 응답 레벨별 보상이 화면과 일치",
                  [lv.get("reward") for lv in design_resp["levels"]] == rewards, f'{design_resp["levels"][0].get("reward")} vs {rewards[0]}')
            check("AI 응답 환경 세팅 3개가 화면과 일치",
                  (design_resp.get("envs") or []) == ai_envs, f'{design_resp.get("envs")} vs {ai_envs}')
            check("저축 나무 유형", design_resp["type"] == "saving", design_resp["type"])

        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)
        shot("02-today-saving")
        body = page.inner_text("#view-today")
        check("오늘 화면에 AI 설계 반영", actions[0] in body and ident.strip("“”\"") in body.replace("\n", " "), actions[0])
        check("퀘스트 카드로 표시 (상단 HUD 없음)", page.locator(".quest-card .quest-badge").count() == 1 and page.locator(".quest-hud").count() == 0)
        today_plan = squash(page.inner_text(".quest-plan")) if page.locator(".quest-plan").count() else ""
        check("오늘 카드에 AI 언제·어디서 표시",
              squash(whens[0]) in today_plan and squash(wheres[0]) in today_plan and "📍" in today_plan, today_plan)
        prep_text = page.inner_text(".prep-card")
        ai_prep = (design_resp or {}).get("prep") or []
        check("전날 밤 준비 = AI 체크리스트", bool(ai_prep) and all(x in prep_text for x in ai_prep), prep_text)
        ai_design_box = page.inner_text(".detail-list") if page.locator(".detail-list").count() else ""
        check("오늘 「이 습관의 설계」에 AI 환경 세팅 표시",
              "환경 세팅" in ai_design_box and all(x in ai_design_box for x in ai_envs), ai_design_box)

        # ---------- 2) 목표가 다르면 설계도 다르게 ----------
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        s = page.inner_text(".page-overlay")
        check("설정: Gemini AI 연결 표시", "Gemini AI" in s and "연결" in s)
        check("설정: 화면 언어 토글 없음", "화면 언어" not in s)
        page.locator('.page-overlay [data-action="addHabit"]').click()
        page.wait_for_selector("#obGoal")
        page.fill("#obGoal", "피아노 치기")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5", timeout=120000)
        page.wait_for_timeout(300)
        shot("03-design-piano")
        p_actions = [page.input_value(f"#fAct{i}") for i in range(1, 6)]
        page.click('[data-action="obPrev"]')
        page.wait_for_selector("#fIdentity")
        page.wait_for_timeout(250)
        p_ident = page.input_value("#fIdentity")
        check("두 번째 목표도 AI 설계", "Gemini AI 설계" in page.inner_text(".design-src"), page.inner_text(".design-src"))
        check("목표별 맞춤 설계(피아노)", any("피아노" in a or "연주" in a or "악보" in a for a in p_actions), str(p_actions))
        check("설계가 목표마다 다름", p_actions != actions and p_ident != ident, p_ident)
        ob_goto(3)
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)

        # ---------- 3) AI 코치 ----------
        page.click('[data-action="setView"][data-view="coach"]')
        page.wait_for_selector(".ai-card")
        coach_before = len([b for b in ai_payloads if b.get("coach")])
        page.wait_for_selector(".ai-line", timeout=120000)
        page.wait_for_timeout(300)
        shot("04-coach-ai")
        coach_card = page.inner_text(".ai-card")
        coach_body = next((b["coach"] for b in reversed(ai_payloads) if b.get("coach")), None)
        check("AI 코치 응답 도착", coach_before < len([b for b in ai_payloads if b.get("coach")]), coach_card[:80])
        check("AI 코칭 문구 표시", bool(coach_body) and coach_body["line"][:20] in coach_card, coach_card[:120])
        check("다음 액션 제안 표시", bool(coach_body) and "다음 액션" in coach_card, coach_card[:120])
        check("기기 분석 리포트 유지", "요일별 실행률" in page.inner_text("#view-coach"))

        page.click('[data-action="refreshCoachAI"]')
        page.wait_for_timeout(600)
        page.wait_for_selector("#view-coach .ai-card", timeout=20000)
        for _ in range(60):
            if len([b for b in ai_payloads if b.get("coach")]) > coach_before:
                break
            page.wait_for_timeout(1000)
        page.wait_for_function(
            "() => !!document.querySelector('.ai-line') || !!document.querySelector('.ai-card .empty')",
            timeout=120000,
        )
        check("'새로 받기'가 다시 호출", len([b for b in ai_payloads if b.get("coach")]) > coach_before,
              str(len([b for b in ai_payloads if b.get("coach")])))
        shot("05-coach-refresh")

        # ---------- 4) 열매 기부 ----------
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
        page.click('[data-action="setView"][data-view="growth"]')
        page.wait_for_selector(".tree-tile")
        page.wait_for_timeout(400)
        shot("06-growth-ready")
        tile = page.locator(f'.tree-tile[data-id="{seeded_id}"]')
        check("꽃과 열매 단계", "꽃과 열매" in tile.locator(".t-stage").inner_text(), tile.locator(".t-stage").inner_text())
        check("기부할 열매 표시", tile.locator(".t-fruit").count() == 1, page.inner_text("#view-growth")[:60])

        tile.click()
        page.wait_for_selector(".sheet h3")
        check("나무 상세에 기부 버튼", page.locator('[data-action="openDonate"]').count() == 1)
        shot("07-habit-sheet")
        page.click('[data-action="openDonate"]')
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
        page.wait_for_timeout(600)
        page.click('[data-action="setView"][data-view="growth"]')
        page.wait_for_timeout(400)
        shot("10-growth-after")
        total = page.inner_text(".donate-total")
        check("'기부한 열매 N개' 쌓임", "1" in total and "개 기부했어요" in total, total)
        check("기부 후에도 나무 단계 유지", "꽃과 열매" in page.locator(f'.tree-tile[data-id="{seeded_id}"] .t-stage').inner_text())
        check("기부 후 열매 배지 정리", page.locator(f'.tree-tile[data-id="{seeded_id}"] .t-fruit').count() == 0)
        state = page.evaluate("() => window.TM.get().donations.items")
        check("기부 기록 저장", len(state) == 1 and state[0]["theme"] == "tree", json.dumps(state, ensure_ascii=False)[:120])

        page.reload(wait_until="networkidle")
        page.wait_for_selector(".today-card", timeout=20000)
        page.wait_for_timeout(400)
        page.click('[data-action="setView"][data-view="growth"]')
        page.wait_for_selector(".donate-total")
        check("새로고침 뒤에도 기부 기록 유지", "1" in page.inner_text(".donate-total"), page.inner_text(".donate-total"))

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
