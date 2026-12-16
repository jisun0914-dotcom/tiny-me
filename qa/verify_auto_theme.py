"""습관나무 자동 색 배정 점검 — 한 번에 한 습관 흐름에서 테마 색이 자동 배정·저장되는지.

사용: python3 qa/verify_auto_theme.py --base http://127.0.0.1:8765 [--out qa/shots] [--tag local]
라이브 확인: python3 qa/verify_auto_theme.py --base https://jisun0914-dotcom.github.io/tiny-me --tag live

1) 첫 습관: 설계 모달을 열 때 자동 배정된 색이 1→2→3단계를 거쳐 저장까지 유지되는지 확인
2) 초기화(다시 만들기) 후 새 습관: 온보딩이 다시 열리고 다시 자동 색이 배정되는지 확인
3) 직접 색을 고르면 그 선택이 저장되는지 확인
4) TM.nextTheme 순환 규칙(안 쓴 색 → 가장 적게 쓴 색)을 수식으로 확인
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261216-13"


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
            return page.evaluate("() => window.TM.habits().map(h => ({ id: h.id, title: h.title, theme: h.theme }))")

        def selected_theme():
            return page.get_attribute(".theme-chip.is-on", "data-theme")

        def back_to_step1():
            page.click('[data-action="obPrev"]')
            page.wait_for_selector(".theme-row")
            page.wait_for_timeout(150)

        def goto_save():
            page.click('[data-action="obNext"]')
            page.wait_for_selector("#fWhen1")
            page.wait_for_timeout(180)
            if not page.input_value("#fWhen1").strip():
                page.fill("#fWhen1", "아침 7시 기상 직후")
            if not page.input_value("#fWhere1").strip():
                page.fill("#fWhere1", "거실 창가에서")
            for lv in (2, 3, 4, 5):
                page.click('[data-action="obNext"]')
                page.wait_for_selector(f"#fSize{lv}")
                page.wait_for_timeout(100)
            page.click('[data-action="obNext"]')
            page.wait_for_timeout(220)
            page.wait_for_selector("#fGoal")
            page.click('[data-action="obSave"]')

        # ---------- 1) 첫 습관: 자동 색 ----------
        page.fill("#obGoal", "매일 아침 6시 영어 공부 1시간")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize1")
        back_to_step1()
        auto = selected_theme()
        keys = page.evaluate("() => window.TM_DATA.THEMES.map(t => t.key)")
        check("첫 습관 설계 화면에 자동 선택된 색 칩 1개", page.locator(".theme-chip.is-on").count() == 1, str(page.locator(".theme-chip.is-on").count()))
        check("첫 습관 자동 색 = 빈 상태의 다음 색", auto == keys[0], f"auto={auto} keys0={keys[0]}")
        goto_save()
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(250)
        after = saved()
        check("선택 없이 저장해도 자동 색 저장", len(after) == 1 and after[0]["theme"] == auto, f"saved={after}")

        # ---------- 2) 중간 초기화(다시 만들기) → 새 습관 자동 색 ----------
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        page.click('.page-overlay [data-action="resetHabit"]')
        page.wait_for_selector('[data-action="confirmOk"]')
        page.click('[data-action="confirmOk"]')
        page.wait_for_selector("#obGoal")
        check("설정의 초기화 → 기록 보관 후 새 습관 온보딩", page.evaluate("() => window.TM.habits().length") == 0 and page.evaluate("() => window.TM.archivedHabits().length") == 1)
        page.fill("#obGoal", "매일 책 30페이지 읽기")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize1")
        back_to_step1()
        auto2 = selected_theme()
        check("초기화 후 새 습관도 자동 색 배정", bool(auto2) and page.locator(".theme-chip.is-on").count() == 1, str(auto2))
        # 직접 다른 색 선택
        chosen = keys[(keys.index(auto2) + 1) % len(keys)]
        page.click(f'.theme-chip[data-theme="{chosen}"]')
        check("색 칩 탭 시 선택이 바로 바뀜", selected_theme() == chosen, f"{auto2} → {selected_theme()}")
        goto_save()
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(250)
        after2 = saved()
        check("직접 고른 색이 저장됨", len(after2) == 1 and after2[0]["theme"] == chosen, f"chosen={chosen} / saved={after2}")

        # ---------- 3) nextTheme 순환 규칙 ----------
        cycle = page.evaluate(
            """() => {
              const keys = window.TM_DATA.THEMES.map(t => t.key);
              const one = [{ id: 'one', theme: keys[0] }];
              const allSix = keys.map((k, i) => ({ id: 'a' + i, theme: k }));
              const sixPlusFirst = allSix.concat([{ id: 'extra', theme: keys[0] }]);
              const three = keys.slice(0, 3).map((k, i) => ({ id: 'b' + i, theme: k }));
              return { keys, next1: TM.nextTheme(one), four: TM.nextTheme(three), cycleNext: TM.nextTheme(sixPlusFirst) };
            }"""
        )
        check("한 색 사용 후 다음은 안 쓴 색", cycle["next1"] == cycle["keys"][1], str(cycle))
        check("세 색 사용 후 네 번째는 안 쓴 다음 색", cycle["four"] == cycle["keys"][3], str(cycle))
        check("여섯 색 사용 후 가장 적게 쓴 색으로 순환", cycle["cycleNext"] == cycle["keys"][1], str(cycle))

        page.screenshot(path=str(out / f"{args.tag}-auto-theme-single-habit.png"))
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
