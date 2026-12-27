"""습관 설계 매트릭스 점검 — 목표 문장별로 어떤 유형/단계가 나오는지 한 번에 본다.

사용: python3 qa/design_matrix.py --base http://127.0.0.1:8765
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]

GOALS = [
    "살을이번달5kg빼고싶어",
    "다이어트 10kg 감량",
    "매일 30분 운동하며 살 빼기",
    "한달에 200만원 저축하기",
    "매일 5,000원 저축하기",
    "매달 50만원 모으기",
    "가계부 정리해서 지출 줄이기",
    "매일 아침 6시 기상하기",
    "미라클모닝 1시간",
    "매일 물 2리터 마시기",
    "매일 물 8잔 마시기",
    "매일 10분 일기 쓰기",
    "하루 한 줄 기록하기",
    "매일 책상 정리하기",
    "주 1회 대청소",
    "매일 아침 6시 영어 공부 1시간",
    "매일 책 30페이지 읽기",
    "매일 1시간 운동하기",
    "매일 10분 명상하기",
    "매일 1시간 스트레칭",
    "그냥 좋은 사람 되기",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--out", default="qa/design-matrix.json")
    args = ap.parse_args()

    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(args.base.rstrip("/") + "/?v=20261219-41", wait_until="networkidle")
        page.wait_for_selector("#obGoal")
        rows = []
        for g in GOALS:
            d = page.evaluate("(g) => { const r = window.TM.design(g); return {type: r.type, theme: r.theme, title: r.title, goal: r.goal, identity: r.identity, signal: r.signal, min: r.minSuccess, levels: r.levels.map(l => ({size: l.label, min: l.minutes, when: l.when, where: l.where, action: l.action})) }; }", g)
            rows.append({"input": g, **d})
        browser.close()

    longest = max(len(x["action"]) for r in rows for x in r["levels"])
    for r in rows:
        print(f"\n[{r['input']}]  →  {r['type']} / {r['theme']} / {r['title']}")
        print(f"   goal: {r['goal']}")
        for lv in r["levels"]:
            print(f"   {lv['size']:>9} ({lv['min']}분)  {lv['when']} / {lv['where']}  →  {lv['action']}  ({len(lv['action'])})")
    print(f"\n가장 긴 행동 문구: {longest}자")
    print("console errors:", len(errors))
    (ROOT / args.out).write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
