"""두 번 거르기 주의 배너 QA — v20261218-29 · 조건 변경 v20261219-41.

확인 항목 (390×844 · 360×780)
  1. 오늘 카드 배너: 그제·어제 이틀 모두 습관 시작일 이후이면서 성공 기록이 아니고 오늘도 성공 기록이 없을 때
     미션 박스 바로 아래(환경 카드 위)에 얇은 `⚠️ 두 번 거르는 것은 새로운 습관의 시작이에요.` 배너가 뜬다.
     - 어제 `missed` → `.is-strong`(더 진한 코랄), 어제 기록 없음/휴식/최소 미달 → 일반 앰버
     - 어제 1일만 거른 경우(그제 성공), 그제가 습관 시작일 이전, 오늘 완료/최소 달성, 어제 성공이면 뜨지 않는다.
  2. `아쉽게 못 했어요` 시트 상단에는 2일 연속 미실천일 때만 같은 문구가 보인다
     (어제 `missed` → `.is-strong`).
  3. 실패 원인 분석 시트(이유 선택 뒤 해결책 시트)에는 v20261219-41부터 이 경고 배너가 뜨지 않는다.
  4. 미실천 → 완료로 다시 기록하면 카드 배너가 사라진다.
  5. 배너가 카드 폭을 넘지 않고, 문구가 잘리지 않으며, 콘솔·페이지 에러 0건.

사용: python3 qa/skip_warn.py --base http://127.0.0.1:8765
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"
TEXT = "두 번 거르는 것은 새로운 습관의 시작이에요."

INJECT = """(state) => {
  const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-11-01' };
  const pad = n => String(n).padStart(2, '0');
  const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const todayK = key(now);
  const yestK = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1));
  const zestK = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 2));
  const daysAgo = n => key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - n));
  const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
  h.id = 'h1'; h.theme = 'sage'; h.currentLevel = 1; h.createdAt = daysAgo(5); h.logs = {};
  const lvMin = h.levels[0].minutes;
  const done = (at) => ({ status: 'done', met: true, minutes: lvMin, level: 1, at: at });
  const missed = (at) => ({ status: 'missed', reason: '바빠서', at: at });
  if (state === 'created_today') h.createdAt = todayK;
  if (state === 'created_yesterday') h.createdAt = yestK;
  if (state === 'created_two_days_ago') h.createdAt = zestK;
  if (state === 'yst_missed' || state === 'today_done' || state === 'today_partial_met' || state === 'zst_success_yst_missed') h.logs[yestK] = missed(Date.now() - 86400000);
  if (state === 'zst_missed_yst_missed') { h.logs[zestK] = missed(Date.now() - 172800000); h.logs[yestK] = missed(Date.now() - 86400000); }
  if (state === 'zst_missed_yst_none') h.logs[zestK] = missed(Date.now() - 172800000);
  if (state === 'yst_success') h.logs[yestK] = done(Date.now() - 86400000);
  if (state === 'zst_success' || state === 'zst_success_yst_missed' || state === 'zst_success_yst_none') h.logs[zestK] = done(Date.now() - 172800000);
  if (state === 'yst_rest') h.logs[yestK] = { status: 'rest', level: 1, at: Date.now() - 86400000 };
  if (state === 'yst_partial_fail') h.logs[yestK] = { status: 'partial', met: false, minutes: 1, level: 1, at: Date.now() - 86400000 };
  if (state === 'today_done') h.logs[todayK] = done(Date.now());
  if (state === 'today_partial_met') {
    h.logs[todayK] = { status: 'partial', met: true, minutes: lvMin, level: 1, at: Date.now() };
  }
  s.habits.push(h); s.activeId = h.id;
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

MEASURE_CARD = """() => {
  const q = s => document.querySelector(s);
  const card = q('#questCard');
  const warn = card ? card.querySelector('.skip-warn') : null;
  const mission = q('.today-mission-box'), env = q('.env-card');
  const r = warn ? warn.getBoundingClientRect() : null;
  const cr = card ? card.getBoundingClientRect() : null;
  const tx = warn ? warn.querySelector('.skip-t') : null;
  const cs = warn ? getComputedStyle(warn) : null;
  return {
    exists: !!warn,
    text: warn ? warn.textContent.replace(/\\s+/g, ' ').trim() : '',
    strong: warn ? warn.classList.contains('is-strong') : false,
    h: r ? Math.round(r.height * 10) / 10 : 0,
    w: r ? Math.round(r.width * 10) / 10 : 0,
    left: r ? Math.round(r.left * 10) / 10 : 0,
    right: r ? Math.round(r.right * 10) / 10 : 0,
    cardLeft: cr ? Math.round(cr.left * 10) / 10 : 0,
    cardRight: cr ? Math.round(cr.right * 10) / 10 : 0,
    overflowX: warn ? warn.scrollWidth > warn.clientWidth + 1 : false,
    textOverflow: tx ? (tx.scrollWidth > tx.clientWidth + 1 || tx.scrollHeight > tx.clientHeight + 1) : false,
    afterMission: !!(warn && mission && (mission.compareDocumentPosition(warn) & Node.DOCUMENT_POSITION_FOLLOWING)),
    beforeEnv: !!(warn && env && (warn.compareDocumentPosition(env) & Node.DOCUMENT_POSITION_FOLLOWING)),
    textLines: tx ? Math.round(tx.getBoundingClientRect().height / parseFloat(getComputedStyle(tx).lineHeight) * 100) / 100 : 0,
    color: cs ? cs.color : '',
    bg: cs ? cs.backgroundColor : '',
    font: cs ? parseFloat(cs.fontSize) : 0
  };
}"""

MEASURE_SHEET = """() => {
  const sh = document.querySelector('.sheet');
  if (!sh) return { exists: false };
  const w = sh.querySelector('.skip-warn');
  const r = w ? w.getBoundingClientRect() : null;
  const tx = w ? w.querySelector('.skip-t') : null;
  return {
    exists: !!w,
    text: w ? w.textContent.replace(/\\s+/g, ' ').trim() : '',
    strong: w ? w.classList.contains('is-strong') : false,
    overflowX: w ? w.scrollWidth > w.clientWidth + 1 : false,
    textOverflow: tx ? (tx.scrollWidth > tx.clientWidth + 1 || tx.scrollHeight > tx.clientHeight + 1) : false,
    w: r ? Math.round(r.width * 10) / 10 : 0,
    sheetW: Math.round(sh.getBoundingClientRect().width * 10) / 10,
    h3: sh.querySelector('h3') ? sh.querySelector('h3').textContent.trim() : '',
    hasQuote: !!sh.querySelector('.quote-box'),
    hasWarnAnywhere: sh.textContent.indexOf('두 번 거르는 것은 새로운 습관의 시작이에요.') !== -1,
    isSolution: !!sh.querySelector('.quote-box')
  };
}"""

# (state, expect_show, expect_strong) — 메인 화면 배너는 그제·어제 2일 연속 미실천일 때만
CARD_CASES = [
    ("zst_missed_yst_missed", True, True),
    ("yst_missed", True, True),
    ("yst_none", True, False),
    ("zst_missed_yst_none", True, False),
    ("yst_rest", True, False),
    ("yst_partial_fail", True, False),
    ("created_two_days_ago", True, False),
    ("zst_success_yst_none", False, False),
    ("zst_success_yst_missed", False, False),
    ("yst_success", False, False),
    ("created_yesterday", False, False),
    ("created_today", False, False),
    ("today_done", False, False),
    ("today_partial_met", False, False),
]

# (state, expect_show, expect_strong) — '아쉽게 못 했어요' 시트 상단
SHEET_CASES = [
    ("yst_missed", True, True),
    ("yst_none", True, False),
    ("zst_success_yst_missed", False, False),
    ("yst_success", False, False),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--version", default=VERSION)
    ap.add_argument("--out", default="qa/shots")
    args = ap.parse_args()
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    url = f"{args.base.rstrip('/')}/?v={args.version}"
    rows, fails = [], []

    def check(name, cond, extra=""):
        rows.append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + str(extra)[:300]) if not cond else ""))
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

            for state, show, strong in CARD_CASES:
                page.goto(url, wait_until="networkidle")
                page.evaluate(INJECT, state)
                page.wait_for_selector("#questCard", timeout=15000)
                page.wait_for_timeout(550)
                m = page.evaluate(MEASURE_CARD)
                tag = f"{w}x{h} {state}"
                if show:
                    check(f"{tag}: 오늘 카드에 두 번 거르기 배너 표시 · 문구 일치",
                          m["exists"] and TEXT in m["text"] and "⚠" in m["text"], m)
                    check(f"{tag}: 배너 강조 {'is-strong' if strong else '기본 앰버'}",
                          m["strong"] is strong, m["strong"])
                    check(f"{tag}: 배너는 미션 박스 바로 아래·환경 카드 위 · 카드 폭 안 · 잘림 없음",
                          m["afterMission"] and m["beforeEnv"] and
                          m["left"] >= m["cardLeft"] - 0.5 and m["right"] <= m["cardRight"] + 0.5 and
                          not m["overflowX"] and not m["textOverflow"], m)
                    check(f"{tag}: 배너는 얇고 작게(높이 ≤ 60px, 글자 11~12px, 줄 수 ≤ 2)",
                          m["h"] <= 60 and 10.5 <= m["font"] <= 12.5 and m["textLines"] <= 2.05, m)
                else:
                    check(f"{tag}: 두 번 거르기 배너 없음 (2일 연속 미실천 아님)", not m["exists"], m)
                if state in ("zst_missed_yst_missed", "yst_missed", "zst_success_yst_missed"):
                    page.screenshot(path=str(out / f"skip-warn-{state}-{w}x{h}.png"))

            # ---- '아쉽게 못 했어요' 시트: 2일 연속 미실천일 때만, 어제도 missed면 강조 ----
            for state, show, strong in SHEET_CASES:
                page.goto(url, wait_until="networkidle")
                page.evaluate(INJECT, state)
                page.wait_for_selector("#questCard", timeout=15000)
                page.wait_for_timeout(450)
                page.click('[data-action="recordMissed"]')
                page.wait_for_selector(".sheet h3", timeout=8000)
                page.wait_for_timeout(320)
                sm = page.evaluate(MEASURE_SHEET)
                tag = f"{w}x{h} missed-sheet {state}"
                if show:
                    check(f"{tag}: 시트 상단에 배너 표시 · 문구 일치 · 강조 {'is-strong' if strong else '기본'}",
                          sm.get("exists") and TEXT in sm.get("text", "") and sm.get("strong") is strong,
                          sm)
                    check(f"{tag}: 시트 배너 가로 넘침·글자 잘림 없음",
                          not sm.get("overflowX") and not sm.get("textOverflow"), sm)
                else:
                    check(f"{tag}: 시트 상단에 배너 없음", not sm.get("exists") and not sm.get("hasWarnAnywhere"), sm)
                page.screenshot(path=str(out / f"skip-warn-missed-sheet-{state}-{w}x{h}.png"))
                if state == "yst_missed":
                    # 이유 선택 → 실패 원인 분석 시트(해결책 화면)에는 v20261219-41부터 경고 박스가 없다
                    page.click('.sheet [data-action="pickReason"][data-key="time"]')
                    page.wait_for_selector(".sheet .quote-box", timeout=8000)
                    page.wait_for_timeout(320)
                    sol = page.evaluate(MEASURE_SHEET)
                    tag2 = f"{w}x{h} solution-sheet yst_missed"
                    check(f"{tag2}: 실패 원인 분석 시트에 두 번 거르기 경고 박스 미노출 (v20261219-41)",
                          sol.get("isSolution") and not sol.get("exists") and not sol.get("hasWarnAnywhere"),
                          sol)
                    page.screenshot(path=str(out / f"skip-warn-solution-{w}x{h}.png"))
                    page.click('.sheet .sheet-foot [data-action="closeSheet"]')
                    page.wait_for_timeout(380)
                    m2 = page.evaluate(MEASURE_CARD)
                    check(f"{w}x{h} missed-record: 미실천 기록 뒤에도 카드 배너 유지(2일 연속·강조)",
                          m2["exists"] and m2["strong"] is True and TEXT in m2["text"], m2)
                    # 미실천 → 완료로 다시 기록하면 배너가 사라진다
                    page.click('[data-action="openHabitRecordSheet"]')
                    page.wait_for_selector('.sheet [data-action="openRecord"]', timeout=8000)
                    page.click('.sheet [data-action="openRecord"]')
                    page.wait_for_selector(".sheet .choice-list", timeout=8000)
                    page.click('.sheet [data-action="pickDone"]')
                    page.wait_for_selector(".gift-ok", timeout=6000)
                    page.wait_for_timeout(200)
                    page.click(".gift-ok")
                    page.wait_for_timeout(450)
                    m3 = page.evaluate(MEASURE_CARD)
                    check(f"{w}x{h} done-after-missed: 오늘 완료하면 두 번 거르기 배너가 사라짐",
                          not m3["exists"] and page.locator("#questCard .record-panel").count() == 1, m3)
                else:
                    page.click(".sheet .sheet-close")
                    page.wait_for_timeout(300)

            # ---- 2일 연속 미실천 상태에서도 실패 원인 분석 시트에는 배너가 없다 ----
            page.goto(url, wait_until="networkidle")
            page.evaluate(INJECT, "zst_missed_yst_missed")
            page.wait_for_selector("#questCard", timeout=15000)
            page.wait_for_timeout(450)
            page.click('[data-action="recordMissed"]')
            page.wait_for_selector(".sheet h3", timeout=8000)
            page.wait_for_timeout(300)
            page.click('.sheet [data-action="pickReason"][data-key="forgot"]')
            page.wait_for_selector(".sheet .quote-box", timeout=8000)
            page.wait_for_timeout(300)
            sol2 = page.evaluate(MEASURE_SHEET)
            tag3 = f"{w}x{h} solution-sheet zst_missed_yst_missed"
            check(f"{tag3}: 2일 연속 미실천이어도 실패 원인 분석 시트엔 경고 박스 없음",
                  sol2.get("isSolution") and not sol2.get("exists") and not sol2.get("hasWarnAnywhere") and
                  "실패 원인 분석" in page.inner_text(".sheet"), sol2)
            page.screenshot(path=str(out / f"skip-warn-solution-2day-{w}x{h}.png"))

            check(f"{w}x{h}: 콘솔·페이지 에러 0건", not errs, str(errs[:2]))
            ctx.close()
        b.close()

    (ROOT / "qa" / "skip-warn.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for r in rows if r["ok"])
    print(f"\n{ok}/{len(rows)} checks passed")
    print("FAILS:", fails if fails else "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
