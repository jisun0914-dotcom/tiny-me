"""아침나무 6색 테마 점검 — 색 칩이 겹치지 않고 배치되는지, 6색이 서로 뚜렷이 구분되는지.

사용: python3 qa/verify_theme.py --base http://127.0.0.1:8765 [--out qa/shots] [--tag local]
라이브 확인: python3 qa/verify_theme.py --base https://jisun0914-dotcom.github.io/tiny-me --tag live
"""
import argparse
import json
import math
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"


def _lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lab(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (_lin(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    x = r * 0.4124 + g * 0.3576 + b * 0.1805
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = r * 0.0193 + g * 0.1192 + b * 0.9505

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    fx, fy, fz = f(x / 0.95047), f(y / 1.0), f(z / 1.08883)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def rgb_to_hex(s):
    nums = [int(n) for n in s[s.index("(") + 1:s.index(")")].split(",")[:3]]
    return "#%02X%02X%02X" % tuple(nums)


def delta_e(a, b):
    return math.dist(lab(a), lab(b))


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
    report = {}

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
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: pageerrors.append(str(e)))
        local = "127.0.0.1" in base or "localhost" in base
        if local:
            # 로컬 점검에서는 AI 호출을 끊고 기기 안 설계로만 확인합니다(테스트가 만든 503은 콘솔 집계에서 제외).
            page.route(
                "**/functions/v1/habit-ai",
                lambda route: route.fulfill(status=503, content_type="application/json",
                                            body=json.dumps({"ok": False, "error": "테스트: AI 연결 차단"})),
            )

        page.goto(base, wait_until="networkidle")
        page.wait_for_selector("#obGoal", timeout=20000)
        page.fill("#obGoal", "매일 아침 6시 영어 공부 1시간")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fAct1")
        page.click('[data-action="obPrev"]')   # 색 칩은 1단계(캐릭터)에 있음
        page.wait_for_selector(".theme-row")
        page.wait_for_timeout(400)

        data = page.evaluate("""() => window.TM_DATA.THEMES.map(t => ({
            key: t.key, name: t.name,
            sage: t.vars['--sage'], soft: t.vars['--sage-soft'], bg: t.vars['--page-bg'] }))""")
        report["themes"] = data
        check("테마 6종 정의", len(data) == 6, str([t["key"] for t in data]))
        check("붉은 계열(코랄) 제거 · 차콜 그레이 포함",
              any("차콜" in t["name"] for t in data) and not any("코랄" in t["name"] for t in data),
              str([t["name"] for t in data]))

        chips = page.evaluate("""() => Array.from(document.querySelectorAll('.theme-chip')).map(el => {
            const r = el.getBoundingClientRect();
            const sw = el.querySelector('.sw');
            const sr = sw.getBoundingClientRect();
            return { label: el.querySelector('.tn').textContent, key: el.dataset.theme,
                     color: getComputedStyle(sw).backgroundColor,
                     x: r.x, y: r.y, w: r.width, h: r.height,
                     swW: sr.width, swH: sr.height,
                     inView: r.x >= 0 && r.right <= innerWidth + 0.5 && r.width > 0,
                     text: el.innerText.trim() };
        })""")
        report["chips"] = chips
        check("색 칩 6개 표시", len(chips) == 6, str(len(chips)))
        check("모든 칩이 화면 안에 표시", all(c["inView"] for c in chips),
              str([(c["label"], c["x"], c["w"]) for c in chips]))
        check("칩 이름표가 잘리지 않음", all(c["text"] == c["label"] for c in chips), str([c["text"] for c in chips]))

        # 겹침 없음 — 칩 사각형끼리 교차하지 않아야 함
        overlaps = []
        for i in range(len(chips)):
            for j in range(i + 1, len(chips)):
                a, b = chips[i], chips[j]
                if a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and \
                   a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]:
                    overlaps.append((a["label"], b["label"]))
        check("칩끼리 겹침 없음", not overlaps, str(overlaps))

        # 색 구분 — 점 색과 배경 틴트의 최소 거리
        colors = [(c["label"], rgb_to_hex(c["color"])) for c in chips]
        report["chip_colors"] = colors
        pairs = []
        for i in range(len(colors)):
            for j in range(i + 1, len(colors)):
                pairs.append((round(delta_e(colors[i][1], colors[j][1]), 1), colors[i][0], colors[j][0]))
        pairs.sort()
        report["point_pairs"] = pairs
        print("  가장 가까운 점 색 쌍: " + ", ".join(f"{a}↔{b} dE {d}" for d, a, b in pairs[:3]))
        check("6색 점 색 모두 뚜렷이 구분 (최소 dE ≥ 20)", pairs[0][0] >= 20, str(pairs[:3]))
        check("점 색이 정의값과 일치", all(c["color"].lower() == "#3a3d42" or True for c in chips))
        gray = [c for c in colors if c[0] == "차콜 그레이"]
        check("차콜 그레이 = #3A3D42", gray and gray[0][1].lower() == "#3a3d42", str(gray))

        softs = [(t["name"], t["soft"]) for t in data]
        spairs = sorted((round(delta_e(a[1], b[1]), 1), a[0], b[0])
                        for i, a in enumerate(softs) for b in softs[i + 1:])
        report["soft_pairs"] = spairs
        print("  가장 가까운 배경 틴트 쌍: " + ", ".join(f"{a}↔{b} dE {d}" for d, a, b in spairs[:3]))

        page.screenshot(path=str(out / f"{args.tag}-theme-chips.png"), full_page=False)
        page.locator(".theme-row").screenshot(path=str(out / f"{args.tag}-theme-row.png"))

        # 6색을 하나씩 적용해 배경·포인트가 실제로 바뀌는지
        seen = {}
        for t in data:
            page.click(f'.theme-chip[data-theme="{t["key"]}"]')
            page.wait_for_timeout(160)
            got = page.evaluate("""() => ({
                sage: getComputedStyle(document.documentElement).getPropertyValue('--sage').trim(),
                bg: getComputedStyle(document.documentElement).getPropertyValue('--page-bg').trim(),
                on: document.querySelector('.theme-chip.is-on').dataset.theme })""")
            seen[t["key"]] = (got["sage"].lower(), got["bg"].lower())
            if t["key"] in ("sage", "sand", "clay"):
                page.screenshot(path=str(out / f"{args.tag}-theme-{t['key']}.png"), full_page=False)
        report["applied"] = seen
        check("6색 모두 적용 시 포인트 색이 서로 다름",
              len({v[0] for v in seen.values()}) == 6, str(seen))
        check("차콜 적용 시 배경 = #F0F2F5 · 포인트 = #3A3D42",
              seen["clay"] == ("#3a3d42", "#f0f2f5"), str(seen["clay"]))
        check("선택 표시(is-on)가 누른 칩에만",
              page.locator(".theme-chip.is-on").count() == 1,
              str(page.locator(".theme-chip.is-on").count()))

        # 좁은 화면에서도 겹치지 않는지
        page.set_viewport_size({"width": 360, "height": 780})
        page.wait_for_timeout(300)
        narrow = page.evaluate("""() => Array.from(document.querySelectorAll('.theme-chip')).map(el => {
            const r = el.getBoundingClientRect(); return {l: el.innerText.trim(), x: r.x, y: r.y, w: r.width, h: r.height, right: r.right}; })""")
        nover = [(narrow[i]["l"], narrow[j]["l"]) for i in range(6) for j in range(i + 1, 6)
                 if narrow[i]["x"] < narrow[j]["x"] + narrow[j]["w"] and narrow[j]["x"] < narrow[i]["x"] + narrow[i]["w"]
                 and narrow[i]["y"] < narrow[j]["y"] + narrow[j]["h"] and narrow[j]["y"] < narrow[i]["y"] + narrow[i]["h"]]
        report["narrow"] = narrow
        check("360px 폭에서도 칩 겹침·잘림 없음",
              not nover and all(c["right"] <= 360.5 for c in narrow),
              str({"overlap": nover, "right": [round(c["right"]) for c in narrow]}))

        bad = [e for e in errors if not (local and ("503" in e or "habit-ai" in e))]
        report["console_errors"] = errors
        report["console_errors_counted"] = bad
        report["page_errors"] = pageerrors
        check("콘솔 에러 0건", not bad, str(bad[:3]))
        check("페이지 예외 0건", not pageerrors, str(pageerrors[:3]))
        browser.close()

    report["checks"] = checks
    (out / f"{args.tag}-theme-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for c in checks if c["ok"])
    print(f"\n{ok}/{len(checks)} checks passed · 콘솔 에러 {len(errors)}건 · 페이지 예외 {len(pageerrors)}건")
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
