"""완료(CLEAR) 화면 하단 디자인 QA — ?v=20261218-23 시안.

확인 항목
  0. 카드 완료 영역에 '🎁 나를 위한 보상' 한 줄(알약)이 없음(v20261218-20에서 제거) · 선물상자 연출은 유지
  0-1. '보너스 도전' 줄(버튼)이 어느 난이도에서도 없음 — v20261218-21에서 보너스 도전 자체를 없앰(예전 bonus 기록도 일반 완료로 표시)
  0-2. 완료 카드의 'LEVEL n · m분 실천 완료' 요약 줄(.record-sub) 없음 — v20261218-23에서 제거(최소 습관 달성에서도 없음).
       '✓ 오늘도 해냈어요!' 바로 아래에 '오늘의 실천은 어땠나요?'(.diff-pick)가 이어짐.
       조금 했어요 / 쉬어가기 / 못 했어요의 안내 서브텍스트는 그대로 유지.
  1. CLEAR 도장 제거 · 가운데 정렬 완료 패널 (✓ 오늘도 해냈어요! / 난이도 칩 / 내일 안내 / 오늘 기록 보기)
  2. '다시 기록하기'는 카드 밖에서 사라지고 '오늘 기록 보기' 시트 안에만 있음
  3. 보너스 도전 줄·버튼은 모든 상태에서 없음
  4. 내일 안내 문구가 난이도 선택에 따라 바뀜
  5. 390×844에서 완료 블록이 탭바 위 한 화면에 들어오는지(360×780은 참고 수치 보고)

사용: python3 qa/complete_layout.py --base http://127.0.0.1:8765
"""
import argparse, json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261218-24"

INJECT = """(state) => {
  const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-12-01' };
  const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
  h.id = 'h1'; h.theme = 'sage'; h.identity = '나는 매일 꾸준히 운동하는 건강한 사람이다';
  h.currentLevel = 1; h.createdAt = '2026-12-15';
  h.levels[0].reward = '따뜻한 물 한 모금';
  const pad = n => String(n).padStart(2, '0');
  const now = new Date();
  const k = now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());
  h.logs = {};
  if (state === 'hard') h.logs[k] = { status: 'done', met: true, minutes: h.levels[0].minutes, level: 1, at: Date.now(), difficulty: 'hard' };
  if (state === 'ok') h.logs[k] = { status: 'done', met: true, minutes: h.levels[0].minutes, level: 1, at: Date.now(), difficulty: 'ok' };
  if (state === 'easy') h.logs[k] = { status: 'done', met: true, minutes: h.levels[0].minutes, level: 1, at: Date.now(), difficulty: 'easy' };
  if (state === 'nodiff') h.logs[k] = { status: 'done', met: true, minutes: h.levels[0].minutes, level: 1, at: Date.now() };
  /* 예전 버전이 남긴 bonus 기록도 일반 완료로만 그려야 합니다. */
  if (state === 'bonus') h.logs[k] = { status: 'done', met: true, minutes: h.levels[0].minutes, level: 1, at: Date.now(), bonus: true, difficulty: 'easy' };
  if (state === 'missed') h.logs[k] = { status: 'missed', reason: '바빠서' };
  if (state === 'partialmet') h.logs[k] = { status: 'partial', met: true, minutes: h.levels[0].minutes, level: 1, at: Date.now() };
  if (state === 'partial') h.logs[k] = { status: 'partial', met: false, minutes: h.levels[0].minutes, level: 1, at: Date.now() };
  if (state === 'rest') h.logs[k] = { status: 'rest', level: 1, at: Date.now() };
  s.habits.push(h); s.activeId = h.id;
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

MEASURE = """() => {
  const q = s => document.querySelector(s);
  const box = s => { const el = q(s); if (!el) return null; const r = el.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) }; };
  const card = q('#questCard'), tab = q('#tabbar');
  const panel = q('.record-panel');
  return {
    cardBottom: Math.round(card.getBoundingClientRect().bottom),
    tabTop: Math.round(tab.getBoundingClientRect().top),
    scrollY: window.scrollY,
    panelAlign: panel ? getComputedStyle(panel).textAlign : '',
    stamp: document.querySelectorAll('#questCard .quest-stamp').length,
    headLine: q('.rp-head .rp-line') ? q('.rp-head .rp-line').textContent.trim() : '',
    topLabel: q('.quest-card .date-label') ? q('.quest-card .date-label').textContent.trim() : '',
    sub: q('.record-sub') ? q('.record-sub').textContent.trim() : '',
    subCount: document.querySelectorAll('.record-panel .record-sub').length,
    headNext: q('.rp-head') && q('.rp-head').nextElementSibling ? q('.rp-head').nextElementSibling.className : '',
    reward: q('.reward-got') ? q('.reward-got').textContent.replace(/\\s+/g, ' ').trim() : '',
    diffLabel: q('.diff-k') ? q('.diff-k').textContent.trim() : '',
    chips: document.querySelectorAll('.diff-chip').length,
    chipsOn: q('.diff-chip.is-on') ? q('.diff-chip.is-on').textContent.trim() : '',
    next: q('.rp-next') ? q('.rp-next').textContent.trim() : '',
    bonusMini: document.querySelectorAll('.bonus-mini').length,
    bonusText: q('.bonus-mini') ? q('.bonus-mini').textContent.replace(/\\s+/g, ' ').trim() : '',
    oldBonus: document.querySelectorAll('.btn-bonus').length,
    linkText: q('.rp-link') ? q('.rp-link').textContent.trim() : '',
    cardActions: document.querySelectorAll('#questCard [data-action="openRecord"]').length,
    panel: box('.record-panel')
  };
}"""

EXPECT_NEXT = {
    "easy": "내일은 한 단계 더 올려 봐도 좋겠어요. ✨",
    "ok": "지금 속도가 딱 좋아요. 내일도 이어가요! 🌿",
    "hard": "내일도 2분부터 가볍게 시작해요. 🌱",
    "nodiff": "오늘의 느낌을 눌러 주시면 내일 난이도를 맞춰 드려요.",
    "bonus": "내일은 한 단계 더 올려 봐도 좋겠어요. ✨",
    "missed": "내일은 2분부터 다시 시작해요. 🌱",
}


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
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(status=503, content_type="application/json", body='{"ok":false}'))
            url = f"{args.base.rstrip('/')}/?v={args.version}"

            for state in ("hard", "ok", "easy", "nodiff", "bonus", "missed"):
                page.goto(url, wait_until="networkidle")
                page.evaluate(INJECT, state)
                page.wait_for_selector("#questCard", timeout=15000)
                page.wait_for_timeout(700)
                env_default = page.evaluate("() => { const c = document.querySelector('#questCard .env-card'); return c ? c.classList.contains('is-open') : null; }")
                check(f"{w}x{h} {state}: 환경 카드 기본 펼침", env_default is True, env_default)
                if env_default:
                    # 완료 블록의 '탭바 위 한 화면' 검증은 환경 카드를 접고 본다(v20261217-19 기본 펼침).
                    page.click('[data-action="toggleEnv"]')
                    page.wait_for_timeout(260)
                m = page.evaluate(MEASURE)
                m["state"] = state
                m["viewport"] = f"{w}x{h}"
                rows.append(m)
                tag = f"{w}x{h} {state}"
                pan = m["panel"] or {}
                check(f"{tag}: 상단 라벨은 경과일 D+ 대신 실제 성공 횟수",
                      m["topLabel"] == ("성공 0일째" if state == "missed" else "성공 1일째"), m["topLabel"])
                if state != "missed":
                    check(f"{tag}: CLEAR 도장 없음", m["stamp"] == 0, m["stamp"])
                    check(f"{tag}: 카드에 '다시 기록하기' 없음 (시트에만)", m["cardActions"] == 0, m["cardActions"])
                    check(f"{tag}: 완료 패널 가운데 정렬 + LEVEL 요약 줄 없음 (v20261218-23)",
                          m["panelAlign"] == "center" and m["headLine"] == "오늘도 해냈어요!" and
                          m["subCount"] == 0 and m["sub"] == "" and
                          "diff-pick" in m["headNext"], m)
                    check(f"{tag}: 카드 완료 영역에 보상 알약 없음", m["reward"] == "", m["reward"])
                    check(f"{tag}: 난이도 칩 3개 · 질문 문구", m["chips"] == 3 and m["diffLabel"] == "오늘의 실천은 어땠나요?", m)
                    check(f"{tag}: 내일 안내 문구(난이도별)", m["next"] == EXPECT_NEXT[state], m["next"])
                    check(f"{tag}: '오늘 기록 보기' 링크", m["linkText"].startswith("오늘 기록 보기"), m["linkText"])
                check(f"{tag}: 보너스 도전 줄·버튼 없음 (v20261218-21 제거)",
                      m["bonusMini"] == 0 and m["oldBonus"] == 0 and m["bonusText"] == "", m)
                if w == 390:
                    check(f"{tag}: 390×844 완료 블록이 탭바 위 (스크롤 없이)", m["cardBottom"] <= m["tabTop"], m)
                page.screenshot(path=str(out / f"complete-{state}-{w}x{h}.png"))
                # 난이도 칩을 눌렀을 때 안내 문구가 즉시 바뀌고 보너스 줄이 끼어들지 않는지
                if state == "nodiff":
                    page.click('[data-action="pickDifficulty"][data-value="easy"]')
                    page.wait_for_timeout(350)
                    after = page.evaluate(MEASURE)
                    check(f"{tag}: '가뿐해요' 누르면 안내 문구가 즉시 바뀌고 보너스 줄 없음",
                          after["chipsOn"] == "가뿐해요" and after["next"] == EXPECT_NEXT["easy"] and
                          after["bonusMini"] == 0 and after["oldBonus"] == 0, after)
                    page.click('[data-action="pickDifficulty"][data-value="ok"]')
                    page.wait_for_timeout(350)
                    after2 = page.evaluate(MEASURE)
                    check(f"{tag}: '딱 좋아요'로 바꿔도 보너스 줄 없음",
                          after2["chipsOn"] == "딱 좋아요" and after2["next"] == EXPECT_NEXT["ok"] and
                          after2["bonusMini"] == 0, after2)
            # 최소 습관 달성 / 조금 했어요 / 쉬어가기 — 요약 줄은 완료 상태에서만 없앴습니다.
            for state in ("partialmet", "partial", "rest"):
                page.goto(url, wait_until="networkidle")
                page.evaluate(INJECT, state)
                page.wait_for_selector("#questCard", timeout=15000)
                page.wait_for_timeout(600)
                m = page.evaluate(MEASURE)
                m["state"] = state
                m["viewport"] = f"{w}x{h}"
                rows.append(m)
                tag = f"{w}x{h} {state}"
                check(f"{tag}: 상단 라벨은 실제 성공 횟수",
                      m["topLabel"] == ("성공 1일째" if state == "partialmet" else "성공 0일째"), m["topLabel"])
                if state == "partialmet":
                    check(f"{tag}: 최소 습관 달성 — 완료 패널 · LEVEL 요약 줄 없음",
                          m["panelAlign"] == "center" and m["headLine"] == "최소 습관 달성" and
                          m["subCount"] == 0 and m["chips"] == 3 and "diff-pick" in m["headNext"], m)
                elif state == "partial":
                    check(f"{tag}: 조금 했어요 — 안내 서브텍스트 유지",
                          m["headLine"] == "조금 했어요" and "최소 기준엔 못 미쳤어요" in m["sub"], m)
                else:
                    check(f"{tag}: 쉬어가기 — 안내 서브텍스트 유지",
                          m["headLine"] == "오늘은 쉬어가요" and "계획된 휴식" in m["sub"], m)
                page.screenshot(path=str(out / f"complete-{state}-{w}x{h}.png"))
            check(f"{w}x{h}: 콘솔·페이지 에러 0건", not errs, str(errs[:2]))
            ctx.close()
        b.close()

    (ROOT / "qa" / "complete-layout.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for r in rows if "ok" in r and r["ok"])
    total = sum(1 for r in rows if "ok" in r)
    print(f"\n{ok}/{total} checks passed")
    print("FAILS:", fails if fails else "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
