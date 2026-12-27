"""레벨 상향·하향·유지 제안 QA — 체감 난이도 없이 최근 3~5일 성공 일수만으로 판단 (v20261218-29).

확인 항목 (390×844 · 360×780)
  1. `TM.suggestion(h)`가 체감 난이도 없이 최근 3~5일 성공 일수(완료 + 최소 달성)만으로
     상향 / 하향 / 유지 모드 제안을 내고, 조건에 못 미치면 제안하지 않는다.
  2. 예전 기록에 `difficulty: 'hard'`가 남아 있어도 제안 규칙에 영향을 주지 않는다.
  3. 레벨 변경 뒤 3일 안에는 제안하지 않는다.
  4. 성공 기록만 있는(체감 난이도 값이 전혀 없는) 습관에서도 오늘 카드에 제안 배너가 실제로 뜬다.

사용: python3 qa/level_suggestion.py --base http://127.0.0.1:8765
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"

SUGGEST = """(opts) => {
  const pad = n => String(n).padStart(2, '0');
  const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const dayK = n => key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - n));
  const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
  h.id = 'sg-' + opts.tag;
  h.currentLevel = opts.level || 1;
  h.createdAt = dayK(opts.elapsed - 1);
  h.logs = {};
  h.levelHistory = [];
  Object.keys(opts.logs || {}).forEach(k => {
    const st = opts.logs[k];
    const at = Date.now();
    const base = { level: h.currentLevel, at };
    if (opts.difficulty) base.difficulty = opts.difficulty;
    if (st === 'done') h.logs[dayK(parseInt(k, 10))] = Object.assign({ status: 'done', met: true, minutes: 60 }, base);
    else if (st === 'partialMet') h.logs[dayK(parseInt(k, 10))] = Object.assign({ status: 'partial', met: true, minutes: 2 }, base);
    else if (st === 'partial') h.logs[dayK(parseInt(k, 10))] = Object.assign({ status: 'partial', met: false, minutes: 1 }, base);
    else if (st === 'rest') h.logs[dayK(parseInt(k, 10))] = Object.assign({ status: 'rest' }, base);
    else if (st === 'missed') h.logs[dayK(parseInt(k, 10))] = Object.assign({ status: 'missed', reason: '바빠서' }, base);
  });
  if (opts.levelHistoryDaysAgo != null) {
    h.levelHistory.push({ date: dayK(opts.levelHistoryDaysAgo), from: 1, to: 1, by: 'user' });
  }
  const s = window.TM.suggestion(h);
  return s ? { kind: s.kind, from: s.from, to: s.to, text: s.text, title: s.title || '', line1: s.line1 || '',
               line2: s.line2 || '', okLabel: s.okLabel || '', keepLabel: s.keepLabel || '', foot: s.foot || '',
               days: s.days || 0, curAction: s.curAction || '', nextAction: s.nextAction || '' } : null;
}"""

INJECT_BANNER = """() => {
  const pad = n => String(n).padStart(2, '0');
  const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const dayK = n => key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - n));
  const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-11-01' };
  const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
  h.id = 'h1'; h.theme = 'sage'; h.currentLevel = 1; h.createdAt = dayK(6); h.logs = {};
  [0, 1, 2, 3].forEach(n => { h.logs[dayK(n)] = { status: n === 3 ? 'partial' : 'done', met: true, minutes: n === 3 ? 2 : 10, level: 1, at: Date.now() }; });
  h.logs[dayK(4)] = { status: 'missed', reason: '바빠서', level: 1, at: Date.now() };
  /* 체감 난이도(difficulty) 값은 어디에도 없습니다. */
  s.habits.push(h); s.activeId = h.id;
  s.dismissed = {};
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

INJECT_BANNER_UNLOCKED = """() => {
  const pad = n => String(n).padStart(2, '0');
  const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const dayK = n => key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - n));
  const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-11-01' };
  const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
  h.id = 'h1'; h.theme = 'sage'; h.currentLevel = 1; h.createdAt = dayK(6); h.logs = {};
  h.levels[1].locked = false; h.levels[1].when = '아침 6시 기상 직후'; h.levels[1].where = '내 방 책상에서';
  [0, 1, 2, 3].forEach(n => { h.logs[dayK(n)] = { status: n === 3 ? 'partial' : 'done', met: true, minutes: n === 3 ? 2 : 10, level: 1, at: Date.now() }; });
  h.logs[dayK(4)] = { status: 'missed', reason: '바빠서', level: 1, at: Date.now() };
  s.habits.push(h); s.activeId = h.id; s.dismissed = {};
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

# (tag, opts, expected kind or None)
CASES = [
    ("elapsed2", {"tag": "e2", "elapsed": 2, "logs": {"0": "done", "1": "done"}}, None),
    ("3일 모두 성공(완료+최소)", {"tag": "d3all", "elapsed": 3, "logs": {"0": "partialMet", "1": "done", "2": "done"}}, "up"),
    ("3일 중 2일 성공", {"tag": "d3two", "elapsed": 3, "logs": {"0": "done", "1": "missed", "2": "done"}}, None),
    ("4일 중 3일 성공(완료+최소)", {"tag": "d4three", "elapsed": 4, "logs": {"0": "done", "1": "done", "2": "partialMet", "3": "missed"}}, "up"),
    ("4일 중 2일 성공", {"tag": "d4two", "elapsed": 4, "logs": {"0": "done", "1": "missed", "2": "done", "3": "missed"}}, None),
    ("5일 중 4일 성공(완료+최소)", {"tag": "d5four", "elapsed": 5, "logs": {"0": "done", "1": "partialMet", "2": "missed", "3": "done", "4": "done"}}, "up"),
    ("5일 중 5일 성공", {"tag": "d5five", "elapsed": 5, "logs": {"0": "done", "1": "done", "2": "done", "3": "done", "4": "done"}}, "up"),
    ("5일 중 3일 성공", {"tag": "d5three", "elapsed": 5, "logs": {"0": "done", "1": "done", "2": "missed", "3": "done", "4": "missed"}}, None),
    ("예전 difficulty:'hard' 무시 → 5일 중 4일 성공이면 상향",
     {"tag": "d5hard", "elapsed": 5, "difficulty": "hard", "logs": {"0": "done", "1": "done", "2": "done", "3": "done", "4": "missed"}}, "up"),
    ("5일 중 2일 성공 · LV.2 → 하향",
     {"tag": "down2", "elapsed": 5, "level": 2, "logs": {"0": "done", "1": "missed", "2": "missed", "3": "done", "4": "missed"}}, "down"),
    ("5일 중 2일 성공 · LV.1 → 하향 없음",
     {"tag": "down1", "elapsed": 5, "level": 1, "logs": {"0": "done", "1": "missed", "2": "missed", "3": "done", "4": "missed"}}, None),
    ("3일 중 1일 성공 · LV.3 → 하향",
     {"tag": "d3down", "elapsed": 3, "level": 3, "logs": {"0": "done", "1": "missed", "2": "missed"}}, "down"),
    ("3일 모두 미실천 · LV.2 → 하향",
     {"tag": "d3zero", "elapsed": 3, "level": 2, "logs": {"0": "missed", "1": "missed", "2": "missed"}}, "down"),
    ("LV.5 · 5일 중 4일 성공 → 유지 모드",
     {"tag": "maint", "elapsed": 5, "level": 5, "logs": {"0": "done", "1": "done", "2": "done", "3": "done", "4": "missed"}}, "maintain"),
    ("레벨 변경 2일 전(쿨다운) → 제안 없음",
     {"tag": "cool2", "elapsed": 5, "levelHistoryDaysAgo": 2, "logs": {"0": "done", "1": "done", "2": "done", "3": "done", "4": "done"}}, None),
    ("레벨 변경 3일 전 → 제안 다시",
     {"tag": "cool3", "elapsed": 5, "levelHistoryDaysAgo": 3, "logs": {"0": "done", "1": "done", "2": "done", "3": "done", "4": "done"}}, "up"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--version", default=VERSION)
    args = ap.parse_args()
    url = f"{args.base.rstrip('/')}/?v={args.version}"
    rows, fails = [], []

    def check(name, cond, extra=""):
        rows.append({"name": name, "ok": bool(cond), "extra": str(extra)[:300]})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + str(extra)[:250]) if not cond else ""))
        if not cond:
            fails.append(name)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        for w, h in ((390, 844), (360, 780)):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(status=503, content_type="application/json", body='{"ok":false}'))
            page.goto(url, wait_until="networkidle")
            page.wait_for_selector("#obGoal", timeout=15000)

            for label, opts, want in CASES:
                got = page.evaluate(SUGGEST, opts)
                kind = got["kind"] if got else None
                check(f"{w}x{h} {label}: 제안 " + (want if want else "없음"),
                      kind == want, got)
                if want == "up" and got:
                    check(f"{w}x{h} {label}: 상향 카드 문구 — 제목·실천 N일·도전 (v20261218-37)",
                          got.get("title") == "🌱 새로운 잎이 자랐어요!" and
                          got.get("curAction") == "영어 음원 틀고 2분 따라 말하기" and
                          got.get("line1") == f"영어 음원 틀고 2분 따라 말하기를 {got.get('days')}일 동안 실천했어요." and
                          got.get("days") >= 3 and
                          got.get("line2") == "이제 영어 음원 틀고 5분 따라 말하기에 도전해 볼까요?" and
                          got.get("okLabel") == "다음 단계 도전하기" and got.get("keepLabel") == "현재 단계 더 유지하기" and
                          got.get("foot") == "성장하는 속도는 내가 결정해요." and
                          "늘려볼까요" not in got.get("text", "") and "난이도" not in got.get("text", ""),
                          str(got))
                if want == "down" and got:
                    check(f"{w}x{h} {label}: 하향 문구에 '줄여' · 난이도 언급 없음",
                          "줄여" in got["text"] and "어려웠어요" not in got["text"], got["text"])
                if want == "maintain" and got:
                    check(f"{w}x{h} {label}: 유지 모드 문구", "유지 모드" in got["text"], got["text"])

            # 실제 오늘 카드 배너: 성공 기록만 있고 difficulty 값이 없는 습관
            page.evaluate(INJECT_BANNER)
            page.wait_for_selector("#questCard", timeout=15000)
            page.wait_for_timeout(500)
            banner_txt = page.inner_text(".banner") if page.locator(".banner").count() else ""
            check(f"{w}x{h}: 성공 기록만 있는 습관에서도 오늘 카드에 상향 제안 카드 표시",
                  page.locator(".banner.banner-up").count() == 1 and "🌱 새로운 잎이 자랐어요!" in banner_txt, banner_txt)
            banner_dom = page.evaluate("""() => {
              const b = document.querySelector('.banner.banner-up');
              if (!b) return null;
              const btns = Array.from(b.querySelectorAll('.banner-btns .btn')).map(x => ({ text: x.textContent.trim(), action: x.getAttribute('data-action') }));
              return { title: (b.querySelector('.banner-title') || {}).textContent || '',
                       lines: Array.from(b.querySelectorAll('.banner-line')).map(x => x.textContent.trim()),
                       btns, foot: (b.querySelector('.banner-foot') || {}).textContent || '',
                       kicker: b.querySelectorAll('.banner-kicker').length };
            }""")
            check(f"{w}x{h}: 상향 카드 시안 구조 — 제목·실천 4일·도전 두 줄·버튼 2개·하단 문구",
                  bool(banner_dom) and banner_dom["title"] == "🌱 새로운 잎이 자랐어요!" and
                  banner_dom["lines"] == ["영어 음원 틀고 2분 따라 말하기를 4일 동안 실천했어요.",
                                          "이제 영어 음원 틀고 5분 따라 말하기에 도전해 볼까요?"] and
                  banner_dom["btns"] == [{"text": "다음 단계 도전하기", "action": "acceptSuggestion"},
                                         {"text": "현재 단계 더 유지하기", "action": "dismissSuggestion"}] and
                  banner_dom["foot"] == "성장하는 속도는 내가 결정해요." and banner_dom["kicker"] == 0,
                  str(banner_dom))
            has_diff = page.evaluate("() => Object.values(window.TM.active().logs).some(l => l && l.difficulty)")
            check(f"{w}x{h}: 제안 판단에 체감 난이도 값 없음", has_diff is False, has_diff)
            # '현재 단계 더 유지하기' → 단계 유지·다시 강요하지 않음
            before_keep = page.evaluate("() => { const h = window.TM.active(); return { level: h.currentLevel, lh: h.levelHistory.length, logs: Object.keys(h.logs).length }; }")
            page.click('[data-action="dismissSuggestion"]')
            page.wait_for_timeout(250)
            after_keep = page.evaluate("() => { const h = window.TM.active(); return { level: h.currentLevel, lh: h.levelHistory.length, logs: Object.keys(h.logs).length, sg: !!window.TM.suggestion(h) }; }")
            check(f"{w}x{h}: '현재 단계 더 유지하기' → 레벨·기록 그대로 · 카드 사라짐 · 같은 단계 다시 제안 안 함",
                  after_keep["level"] == before_keep["level"] == 1 and after_keep["lh"] == before_keep["lh"] and
                  after_keep["logs"] == before_keep["logs"] and after_keep["sg"] is False and page.locator(".banner").count() == 0,
                  f"{before_keep} -> {after_keep}")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=15000)
            page.wait_for_timeout(350)
            check(f"{w}x{h}: 유지하기는 새로고침 뒤에도 기억 · 제안 카드 다시 안 뜸",
                  page.locator(".banner").count() == 0 and page.evaluate("() => window.TM.active().currentLevel") == 1,
                  page.inner_text(".banner") if page.locator(".banner").count() else "")

            # '다음 단계 도전하기' → 다음 단계가 아직 잠겨(미정) 있으면 단계 정하기 시트로 연결
            page.evaluate(INJECT_BANNER)
            page.wait_for_selector("#questCard", timeout=15000)
            page.wait_for_timeout(400)
            check(f"{w}x{h}: 제안 카드가 떠도 자동으로 단계가 오르지 않음",
                  page.evaluate("() => window.TM.active().currentLevel") == 1 and page.locator(".banner.banner-up").count() == 1)
            page.click('[data-action="acceptSuggestion"]')
            page.wait_for_selector(".sheet h3")
            page.wait_for_timeout(200)
            sheet_txt = page.inner_text(".sheet")
            check(f"{w}x{h}: '다음 단계 도전하기' → '2단계를 정해요' 시트 · 저장 전에는 레벨 그대로",
                  page.inner_text(".sheet h3").strip() == "2단계를 정해요" and
                  page.evaluate("() => window.TM.active().currentLevel") == 1 and
                  page.input_value("#lvAction") == "영어 음원 틀고 5분 따라 말하기", sheet_txt[:100])
            page.fill("#lvWhen", "아침 6시 기상 직후")
            page.fill("#lvWhere", "내 방 책상에서")
            page.click('[data-action="saveLevelSetup"]')
            page.wait_for_selector(".sheet", state="detached")
            page.wait_for_timeout(350)
            accepted = page.evaluate("() => { const h = window.TM.active(); return { level: h.currentLevel, toast: (document.getElementById('toast')||{}).textContent || '', locked: h.levels.map(l => !!l.locked), sg: !!window.TM.suggestion(h) }; }")
            check(f"{w}x{h}: 시트 저장 후에만 2단계 시작 · 잠금 해제 · 카드 정리",
                  accepted["level"] == 2 and accepted["locked"] == [False, False, True, True, True] and
                  "2단계를 정했어요" in accepted["toast"] and page.locator(".banner").count() == 0, str(accepted))

            # 다음 단계가 이미 열려 있으면 도전하기로 바로 넘어간다
            page.evaluate(INJECT_BANNER_UNLOCKED)
            page.wait_for_selector("#questCard", timeout=15000)
            page.wait_for_timeout(400)
            page.click('[data-action="acceptSuggestion"]')
            page.wait_for_timeout(350)
            unlocked = page.evaluate("() => { const h = window.TM.active(); return { level: h.currentLevel, toast: (document.getElementById('toast')||{}).textContent || '', sheet: document.querySelectorAll('.sheet').length }; }")
            check(f"{w}x{h}: 다음 단계가 열려 있으면 '다음 단계 도전하기' → 바로 2단계 도전",
                  unlocked["level"] == 2 and unlocked["sheet"] == 0 and "2단계에 도전해요" in unlocked["toast"], str(unlocked))
            check(f"{w}x{h}: 콘솔·페이지 에러 0건", not errs, str(errs[:2]))
            ctx.close()
        b.close()

    (ROOT / "qa" / "level-suggestion.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for r in rows if r["ok"])
    print(f"\n{ok}/{len(rows)} checks passed")
    print("FAILS:", fails if fails else "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
