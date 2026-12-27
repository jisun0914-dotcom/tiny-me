"""보상 선물상자 연출 QA — ?v=20261217-19.

확인 항목
  1. 보상을 정해 둔 습관: 완료를 누르면 선물상자가 톡 튀어나와 뚜껑이 열리고 보상 문구가 나타남
  2. 보상이 비어 있는 습관: 응원 문구로 자연스럽게 대신함
  3. 확인 버튼(또는 바깥)으로 닫히고 완료 화면이 그대로 이어짐 · body 스크롤 잠금 해제
  4. 390×844 · 360×780 두 화면에서 잘림·가로 넘침 없음 · 콘솔/페이지 에러 0건

사용: python3 qa/gift_reward.py --base http://127.0.0.1:8765 [--out qa/shots]
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"

INJECT = """(opts) => {
  const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-12-01' };
  const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
  h.id = 'h1'; h.theme = 'sage'; h.identity = '나는 매일 꾸준히 아침을 여는 사람이다';
  h.currentLevel = 1; h.createdAt = '2026-12-15';
  h.levels[0].reward = opts.reward || '';
  h.logs = {};
  s.habits.push(h); s.activeId = h.id;
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

PICK = """() => {
  const l = document.querySelector('.gift-layer');
  if (!l) return null;
  const lid = l.querySelector('.gift-lid');
  const card = l.querySelector('.gift-card');
  const ok = l.querySelector('.gift-ok');
  const cr = card.getBoundingClientRect();
  return { open: l.classList.contains('is-open'), ready: l.classList.contains('is-ready'),
           lidOpen: getComputedStyle(lid).transform !== 'none' && getComputedStyle(lid).transform !== 'none',
           k: (l.querySelector('.gift-k') || {}).textContent || '',
           reward: (l.querySelector('.gift-reward') || {}).textContent || '',
           sub: (l.querySelector('.gift-sub') || {}).textContent || '',
           cardShown: parseFloat(getComputedStyle(card).opacity) > .9,
           okShown: parseFloat(getComputedStyle(ok).opacity) > .9 && getComputedStyle(ok).pointerEvents === 'auto',
           sparks: l.querySelectorAll('.gift-spark').length,
           boxW: Math.round(l.querySelector('.gift-box').getBoundingClientRect().width),
           bodyLock: getComputedStyle(document.body).overflow,
           overflowX: document.documentElement.scrollWidth > innerWidth,
           cardFits: cr.left >= 0 && cr.right <= innerWidth && cr.top >= 0 && cr.bottom <= innerHeight,
           rewardFloat: document.querySelectorAll('.fx-layer .reward-float').length };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--version", default=VERSION)
    ap.add_argument("--out", default="qa/shots")
    args = ap.parse_args()
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    rows, fails = [], []

    def check(name, cond, extra=""):
        rows.append({"name": name, "ok": bool(cond), "extra": str(extra)[:300]})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + str(extra)[:240]) if not cond else ""))
        if not cond:
            fails.append(name)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        for w, hgt in ((390, 844), (360, 780)):
            ctx = b.new_context(viewport={"width": w, "height": hgt}, device_scale_factor=2,
                                locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(status=503, content_type="application/json", body='{"ok":false}'))
            url = f"{args.base.rstrip('/')}/?v={args.version}"

            for reward, tag in (("따뜻한 아메리카노 한 잔", "보상 있음"), ("", "보상 없음")):
                label = f"{w}x{hgt} {tag}"
                page.goto(url, wait_until="networkidle")
                page.evaluate(INJECT, {"reward": reward})
                page.wait_for_selector("#questCard", timeout=15000)
                page.wait_for_timeout(500)
                check(f"{label}: 환경 카드는 기본 펼침",
                      page.evaluate("() => !!document.querySelector('#questCard .env-card.is-open')"))
                page.click('[data-action="recordDone"]')
                page.wait_for_selector(".gift-layer .gift-box", timeout=5000)
                pop = page.evaluate("""() => { const l = document.querySelector('.gift-layer');
                  return { boxW: Math.round(l.querySelector('.gift-box').getBoundingClientRect().width),
                           rewardFloat: document.querySelectorAll('.fx-layer .reward-float').length }; }""")
                page.screenshot(path=str(out / f"gift-pop-{w}x{hgt}-{'has' if reward else 'none'}.png"))
                check(f"{label}: 완료 순간 선물상자가 나타남(카드 보상 알약은 숨김)",
                      pop["boxW"] > 60 and pop["rewardFloat"] == 0, str(pop))
                page.wait_for_timeout(1200)
                g = page.evaluate(PICK) or {}
                expect_reward = reward if reward else "오늘의 2분, 해냈어요!"
                expect_k = "오늘의 보상" if reward else "오늘의 작은 성공"
                check(f"{label}: 뚜껑이 열리고 '{expect_reward}' 문구가 반짝이며 나타남 + 확인 버튼",
                      g.get("open") and g.get("ready") and g.get("lidOpen") and g.get("k") == expect_k and
                      g.get("reward") == expect_reward and g.get("cardShown") and g.get("okShown") and
                      g.get("sparks", 0) >= 12 and g.get("bodyLock") == "hidden", str(g)[:260])
                check(f"{label}: 보상 카드가 화면 안에 들어옴 · 가로 넘침 없음",
                      g.get("cardFits") and not g.get("overflowX"), str(g)[:200])
                page.screenshot(path=str(out / f"gift-open-{w}x{hgt}-{'has' if reward else 'none'}.png"))
                page.click(".gift-ok")
                page.wait_for_timeout(420)
                after = page.evaluate("""() => ({ layers: document.querySelectorAll('.gift-layer').length,
                  overflow: getComputedStyle(document.body).overflow,
                  cleared: !!document.querySelector('.quest-card.is-cleared'),
                  envOpen: !!document.querySelector('#questCard .env-card.is-open') })""")
                check(f"{label}: 확인을 누르면 닫히고 완료 화면·환경 카드 펼침이 그대로 이어짐",
                      after["layers"] == 0 and after["overflow"] == "visible" and after["cleared"] and after["envOpen"], str(after))
                page.screenshot(path=str(out / f"gift-after-{w}x{hgt}-{'has' if reward else 'none'}.png"))
            check(f"{w}x{hgt}: 콘솔·페이지 에러 0건", not errs, str(errs[:2]))
            ctx.close()
        b.close()

    (ROOT / "qa" / "gift-reward.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for r in rows if r["ok"])
    print(f"\n{ok}/{len(rows)} checks passed")
    print("FAILS:", fails if fails else "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
