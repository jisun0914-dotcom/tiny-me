"""시각 점검용 — 주요 화면을 스크린샷으로 남긴다."""
import argparse, json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--out", default="qa/shots")
    ap.add_argument("--tag", default="vis")
    args = ap.parse_args()
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    errs, perrs = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: perrs.append(str(e)))
        page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(status=503, content_type="application/json", body='{"ok":false}'))
        page.goto(args.base.rstrip("/") + f"/?v={VERSION}", wait_until="networkidle")

        # 습관 1개 + 20일 기록을 심는다(한 번에 한 습관).
        page.evaluate("""() => {
          const s = {
            version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
            evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
            donations: {items: []}, archive: [], createdAt: '2026-11-26'
          };
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          const d = window.TM.design('매일 아침 6시 영어 공부 1시간');
          d.id = 'h1'; d.theme = 'sage';
          d.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 20));
          d.currentLevel = 1; d.logs = {};
          for (let i = 20; i >= 0; i--) {
            const k = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - i));
            if (i === 6 || i === 11) { d.logs[k] = {status: 'missed', reason: '깜빡했어요.', level: 1}; continue; }
            if (i === 9) { d.logs[k] = {status: 'rest', reason: '휴식', level: 1}; continue; }
            d.logs[k] = {status: 'done', met: true, minutes: 15, level: 1, difficulty: 'ok'};
          }
          s.habits.push(d); s.activeId = d.id;
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
          location.reload();
        }""")
        page.wait_for_selector(".quest-card", timeout=15000)
        page.wait_for_timeout(600)
        page.screenshot(path=str(out / f"{args.tag}-today-full.png"), full_page=True)
        page.screenshot(path=str(out / f"{args.tag}-today-top.png"))
        # 모임 탭
        page.click('.tab[data-view="group"]')
        page.wait_for_selector(".group-card", timeout=8000)
        page.wait_for_timeout(1200)
        page.screenshot(path=str(out / f"{args.tag}-group.png"))
        page.click('.tab[data-view="today"]')
        page.wait_for_selector(".quest-card")
        # 코치 간단 모달
        page.click('[data-action="openCoach"]')
        page.wait_for_selector(".coach-overlay")
        page.wait_for_timeout(700)
        page.screenshot(path=str(out / f"{args.tag}-coach.png"))
        page.click('[data-action="closeCoach"]')
        # 새 습관 온보딩(빈 상태)
        page.evaluate("() => { localStorage.removeItem('tinyme.v1'); location.reload(); }")
        page.wait_for_selector("#obGoal", timeout=15000)
        page.fill("#obGoal", "매일 10분 일기 쓰기")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fAct1")
        page.wait_for_timeout(400)
        page.screenshot(path=str(out / f"{args.tag}-new-quest1.png"), full_page=True)
        page.fill("#fWhen1", "잠자리에 들기 전 밤 10시")
        page.fill("#fWhere1", "침대 옆 협탁에서")
        page.fill("#fAct1", page.get_attribute("#fAct1", "placeholder") or "10분 일기 쓰기")
        page.wait_for_timeout(150)
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / f"{args.tag}-new-quest3.png"), full_page=True)
        page.set_viewport_size({"width": 360, "height": 780})
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / f"{args.tag}-360-step3.png"))
        print("console:", errs[:5], "pageerrors:", perrs[:5])
        b.close()


if __name__ == "__main__":
    main()
