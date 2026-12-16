"""습관나무 자동 색 배정 점검 — 색을 직접 고르지 않아도 습관마다 다른 색이 잡히는지.

사용: python3 qa/verify_auto_theme.py --base http://127.0.0.1:8765 [--out qa/shots] [--tag local]
라이브 확인: python3 qa/verify_auto_theme.py --base https://jisun0914-dotcom.github.io/tiny-me --tag live

연속으로 습관 3개를 추가해 설계 화면의 기본 선택 색과 저장된 색이 모두 다른지 확인하고,
직접 색을 탭했을 때 그 선택이 저장되는지, 여섯 색을 다 쓴 뒤에는 가장 적게 쓴 색으로
순환하는지도 확인한다.
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261216-12"
GOALS = [
    "매일 아침 6시 영어 공부 1시간",
    "매일 책 30페이지 읽기",
    "살을이번달5kg빼고싶어",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--out", default="qa/shots")
    ap.add_argument("--tag", default="local")
    args = ap.parse_args()

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip("/") + "/?v=" + VERSION
    errors, pageerrors = [], []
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
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: pageerrors.append(str(e)))

        # 기기 안 기본 설계 경로로 자동 색 배정을 결정적으로 확인한다(외부 AI 호출·비용 없음).
        page.route(
            "**/functions/v1/habit-ai",
            lambda route: route.fulfill(
                status=503,
                content_type="application/json",
                body=json.dumps({"ok": False, "error": "테스트: AI 연결 차단"}),
            ),
        )

        page.goto(base, wait_until="networkidle")
        page.wait_for_selector("#obGoal", timeout=15000)

        def saved():
            return page.evaluate(
                "() => window.TM.habits().map(h => ({ id: h.id, title: h.title, theme: h.theme }))"
            )

        def selected_theme():
            return page.get_attribute(".theme-chip.is-on", "data-theme")

        def back_to_step1():
            """설계 1단계(캐릭터·색)로 돌아간다."""
            page.click('[data-action="obPrev"]')
            page.wait_for_selector(".theme-row")
            page.wait_for_timeout(150)

        def goto_save():
            """2단계에서 LV.1 언제·어디서를 적고 3단계로 넘어가 저장한다."""
            page.click('[data-action="obNext"]')
            page.wait_for_selector("#fWhen1")
            page.wait_for_timeout(180)
            if not page.input_value("#fWhen1").strip():
                page.fill("#fWhen1", "아침 7시 기상 직후")
            if not page.input_value("#fWhere1").strip():
                page.fill("#fWhere1", "거실 창가에서")
            page.click('[data-action="obNext"]')
            page.wait_for_timeout(220)
            page.wait_for_selector("#fGoal")
            page.click('[data-action="obSave"]')

        def open_add():
            page.click('[data-action="openSettings"]')
            page.wait_for_selector(".page-overlay")
            page.locator('.page-overlay [data-action="addHabit"]').click()
            page.wait_for_selector("#obGoal")

        for i, goal in enumerate(GOALS):
            if i == 0:
                page.fill("#obGoal", goal)
            else:
                open_add()
                page.fill("#obGoal", goal)
            page.click('[data-action="obDesign"]')
            page.wait_for_selector("#fSize5")
            back_to_step1()
            auto = selected_theme()
            used = [h["theme"] for h in saved()]
            check(
                f"{i + 1}번째 습관 기본 선택 색이 기존과 겹치지 않음",
                bool(auto) and auto not in used,
                f"auto={auto} / used={used}",
            )
            check(
                f"{i + 1}번째 습관 설계 화면에 선택된 색 칩 1개",
                page.locator(".theme-chip.is-on").count() == 1,
                str(page.locator(".theme-chip.is-on").count()),
            )
            goto_save()
            page.wait_for_selector(".today-card")
            page.wait_for_timeout(250)
            after = saved()
            check(
                f"{i + 1}번째 습관 선택 없이 저장해도 자동 색 저장",
                len(after) == i + 1 and after[-1]["theme"] == auto,
                f"saved={after}",
            )

        habits3 = saved()
        check(
            "연속 추가한 습관 3개 색이 모두 다름",
            len(habits3) == 3 and len({h["theme"] for h in habits3}) == 3,
            str(habits3),
        )
        page.screenshot(path=str(out / f"{args.tag}-auto-theme-3-habits.png"))

        # 직접 다른 색을 탭하면 그 선택이 저장된다.
        open_add()
        page.fill("#obGoal", "매일 물 8잔 마시기")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5")
        back_to_step1()
        keys = page.evaluate("() => window.TM_DATA.THEMES.map(t => t.key)")
        auto4 = selected_theme()
        chosen = keys[(keys.index(auto4) + 1) % len(keys)]
        page.click(f'.theme-chip[data-theme="{chosen}"]')
        check("색 칩 탭 시 선택이 바로 바뀜", selected_theme() == chosen, f"{auto4} → {selected_theme()}")
        goto_save()
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(250)
        after4 = saved()
        check("직접 고른 색이 저장됨", after4[-1]["theme"] == chosen, f"chosen={chosen} / saved={after4[-1]['theme']}")

        # 여섯 색을 모두 쓴 뒤에는 가장 적게 쓴 색으로 순환한다.
        cycle = page.evaluate(
            """() => {
              const keys = window.TM_DATA.THEMES.map(t => t.key);
              const allSix = keys.map((k, i) => ({ id: 'a' + i, theme: k }));
              const sixPlusFirst = allSix.concat([{ id: 'extra', theme: keys[0] }]);
              const three = keys.slice(0, 3).map((k, i) => ({ id: 'b' + i, theme: k }));
              return { keys, four: TM.nextTheme(three), cycleNext: TM.nextTheme(sixPlusFirst) };
            }"""
        )
        check("세 색 사용 후 네 번째는 안 쓴 다음 색", cycle["four"] == cycle["keys"][3], str(cycle))
        check("여섯 색 사용 후 가장 적게 쓴 색으로 순환", cycle["cycleNext"] == cycle["keys"][1], str(cycle))

        bad = [e for e in errors if "habit-ai" not in e and "503" not in e]
        print("\nconsole errors:", len(bad), "page errors:", len(pageerrors))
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
    }
    (out / f"{args.tag}-auto-theme-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
    if failed:
        print("FAILED:", ", ".join(c["name"] for c in failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
