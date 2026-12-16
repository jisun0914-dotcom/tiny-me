"""시각 점검용 — 여러 상태를 스크린샷으로 남긴다(전체 페이지 포함)."""
import argparse, json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261216-12"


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
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: perrs.append(str(e)))
        page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(status=503, content_type="application/json", body='{"ok":false}'))
        page.goto(args.base.rstrip("/") + f"/?v={VERSION}", wait_until="networkidle")
        # 습관 3개 + 30일 기록을 미리 심는다
        page.evaluate("""() => {
          const s = {
            version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
            evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
            donations: {items: []}, createdAt: '2026-11-17'
          };
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          const specs = [
            ['매일 아침 6시 영어 공부 1시간', 'english', 'sage'],
            ['매일 책 30페이지 읽기', 'reading', 'sand'],
            ['매일 10분 명상하기', 'meditation', 'mist']
          ];
          specs.forEach(([goal, type, theme], idx) => {
            const d = window.TM.design(goal);
            d.id = 'h' + (idx + 1);
            d.theme = theme;
            d.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 20));
            d.currentLevel = 1 + (idx % 3);
            d.logs = {};
            for (let i = 20; i >= 0; i--) {
              const k = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - i));
              if (i === 6 || i === 11) { d.logs[k] = {status: 'missed', reason: '깜빡했어요.', level: 1}; continue; }
              if (i === 9) { d.logs[k] = {status: 'rest', reason: '휴식', level: 1}; continue; }
              if (idx === 2 && i > 3) continue;
              d.logs[k] = {status: 'done', met: true, minutes: 15, level: 1, difficulty: 'ok'};
            }
            s.habits.push(d);
          });
          s.activeId = s.habits[0].id;
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
          location.reload();
        }""")
        page.wait_for_selector(".quest-card", timeout=15000)
        page.wait_for_timeout(600)
        page.screenshot(path=str(out / f"{args.tag}-today-full.png"), full_page=True)
        page.screenshot(path=str(out / f"{args.tag}-today-top.png"))
        page.locator(".other-quests").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(out / f"{args.tag}-other-quests.png"))
        # 기록 시트
        page.click('[data-action="addHabit"]')
        page.wait_for_selector("#obGoal")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / f"{args.tag}-new-quest1.png"))
        page.fill("#obGoal", "매일 10분 일기 쓰기")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5")
        page.wait_for_timeout(400)
        page.screenshot(path=str(out / f"{args.tag}-new-quest2.png"), full_page=True)
        page.fill("#fWhen1", "잠자리에 들기 전 밤 10시")
        page.fill("#fWhere1", "침대 옆 협탁에서")
        page.wait_for_timeout(150)
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / f"{args.tag}-new-quest3.png"), full_page=True)
        # 360px 좁은 화면도 확인
        page.set_viewport_size({"width": 360, "height": 800})
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / f"{args.tag}-360-step3.png"))
        print("console:", errs[:5], "pageerrors:", perrs[:5])
        b.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
