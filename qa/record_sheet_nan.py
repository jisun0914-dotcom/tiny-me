"""오늘의 기록('오늘은 어땠어요?') 시트 NaN 회귀 QA.

- 신규 데이터 + 구버전/손상 저장값 모두에서 시트와 오늘 화면에 NaN·undefined가 노출되지 않는지 확인한다.
- 시트 맨 아래에 '닫기' 버튼이 정상 표시되는지 확인한다.
- 정체성 문구 글씨체·굵기가 '오늘은 어땠어요?' 시트 제목(.sheet h3)과 같은지 확인한다.
- (v20261218-29 · 표기 1단계 v31) 오늘 기록 시트에는 상태·단계·실행 시간·🎁 보상(성공 시)·이유(미실천 시에만)만 보이고
  체감 난이도 행은 없으며, 미실천(이유 있음) → 완료로 다시 기록하면 이유가 남지 않고 체감 난이도도
  비워지는지, 미실천 → 휴식 기록에서도 이유가 남지 않는지 확인한다.
사용: python3 qa/record_sheet_nan.py --base http://127.0.0.1:8765
"""
import argparse, json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"

PAD = "const pad = n => String(n).padStart(2, '0');\nconst dkey = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());\nconst now = new Date();\nconst todayK = dkey(now);\nconst yest = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);\n"

INJECT_NEW = """() => {
  const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-12-01' };
  const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
  h.id = 'h1'; h.theme = 'sage'; h.identity = '나는 매일 일찍 일어나는 사람이다';
  h.currentLevel = 1; h.createdAt = '2026-12-01';
  const pad = n => String(n).padStart(2, '0');
  const now = new Date();
  const k = now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());
  h.logs = {};
  h.logs[k] = { status: 'done', met: true, minutes: h.levels[0].minutes, level: 1, at: Date.now() };
  s.habits.push(h); s.activeId = h.id;
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

INJECT_LEGACY = """() => {
  const pad = n => String(n).padStart(2, '0');
  const dkey = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const todayK = dkey(now);
  const s = { version: 1, habits: [], activeId: 'old1', lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-11-20' };
  s.habits.push({
    id: 'old1', type: 'exercise', title: '매일 1시간 운동하기',
    identity: '나는 매일 몸을 가볍고 건강하게 돌보는 사람이다.',
    goal: '매일 1시간 운동하기', signal: '현관에서 운동화를 신으면',
    environment: '운동화를 현관에 꺼내 두기', minSuccess: '스트레칭 2분',
    currentLevel: 1, maintain: false, createdAt: '2026-11-20', levelHistory: [],
    logs: {
      '2026-11-28': { status: 'done', level: 1 },
      '2026-11-29': { status: 'partial', met: true },
      [todayK]: { status: 'done', level: 1 }
    },
    levels: [
      { level: 1, action: '스트레칭 2분' },
      { level: 2, action: '빠르게 걷기 5분' },
      { level: 3, action: '운동 15분' },
      { level: 4, action: '운동 30분' },
      { level: 5, action: '운동 60분' }
    ]
  });
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

INJECT_RELOG = """() => {
  const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-12-01' };
  const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
  h.id = 'h1'; h.theme = 'sage'; h.identity = '나는 매일 일찍 일어나는 사람이다';
  h.currentLevel = 1; h.createdAt = '2026-12-01';
  const pad = n => String(n).padStart(2, '0');
  const now = new Date();
  const k = now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());
  h.logs = {};
  /* 이전 미실천 기록(이유 + 체감 난이도 easy)이 남아 있는 상태 */
  h.logs[k] = { status: 'missed', reason: '시간이 부족했어요.', reasonKey: 'time', difficulty: 'easy', level: 1, at: Date.now() };
  s.habits.push(h); s.activeId = h.id;
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

INJECT_CORRUPT = """() => {
  const pad = n => String(n).padStart(2, '0');
  const dkey = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const todayK = dkey(now);
  const s = { version: 1, habits: [], activeId: 'bad1', lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: 'not-a-date' };
  s.habits.push({
    id: 'bad1', type: 'english', theme: 'sage', title: '영어 공부',
    identity: '나는 매일 꾸준히 운동하고 건강한 식사를 챙기는 단단한 사람이다.',
    goal: '영어 공부', signal: '아침에', environment: '책상', minSuccess: '1문장',
    currentLevel: 'x', maintain: false, createdAt: 'not-a-date', levelHistory: [],
    logs: {
      [todayK]: { status: 'done', met: true, minutes: 'abc', level: 'x' },
      'broken-key': { status: 'partial', met: true, minutes: null }
    },
    levels: [
      { level: 1, action: '영어 1문장', minutes: 'abc', amount: null, label: null },
      { level: 2, action: '', minutes: undefined, amount: undefined },
      { level: 3, action: null },
      { level: 4, action: '영어 4문장' },
      { level: 5, action: '영어 5문장', minutes: NaN }
    ]
  });
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

CHECK_RECORD_SHEET = """() => {
  const h1 = document.querySelector('#questCard .identity h1');
  const h3 = document.querySelector('.sheet h3');
  const sheet = document.querySelector('.sheet');
  const a = h1 ? getComputedStyle(h1) : null, b = h3 ? getComputedStyle(h3) : null;
  const link = sheet ? sheet.querySelector('.sheet-link') : null;
  const d = sheet ? sheet.querySelector('.choice[data-action="pickDone"] .desc') : null;
  const h0 = window.TM.active();
  const lv = h0 ? ((h0.levels || [])[0] || {}) : {};
  return {
    sheetText: sheet ? sheet.innerText : '',
    title: h3 ? h3.textContent.trim() : '',
    choices: sheet ? sheet.querySelectorAll('.choice').length : 0,
    linkText: link ? link.textContent.trim() : '',
    doneDesc: d ? d.textContent.trim() : '',
    lv1Action: lv.action == null ? '' : String(lv.action).trim(),
    lv1Label: lv.label == null ? '' : String(lv.label).trim(),
    idFamily: a ? a.fontFamily : '', idWeight: a ? parseInt(a.fontWeight, 10) : 0,
    sheetFamily: b ? b.fontFamily : '', sheetWeight: b ? parseInt(b.fontWeight, 10) : 0
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--version", default=VERSION)
    ap.add_argument("--out", default="qa/shots")
    args = ap.parse_args()
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    fails = []
    rows = []

    def check(name, cond, extra=""):
        rows.append({"name": name, "ok": bool(cond), "extra": extra})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + str(extra)[:300]) if extra and not cond else ""))
        if not cond:
            fails.append(name)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        for w, h in ((390, 844), (360, 780)):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
            pageerrors, console_errors = [], []
            page.on("pageerror", lambda e: pageerrors.append(str(e)))
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(status=503, content_type="application/json", body='{"ok":false}'))
            url = f"{args.base.rstrip('/')}/?v={args.version}"

            for label, inject in (("new", INJECT_NEW), ("legacy", INJECT_LEGACY), ("corrupt", INJECT_CORRUPT)):
                page.goto(url, wait_until="networkidle")
                page.evaluate(inject)
                page.wait_for_selector("#questCard", timeout=15000)
                page.wait_for_timeout(500)
                today_txt = page.inner_text("body")
                bad_today = [x for x in ("NaN", "undefined") if x in today_txt]
                check(f"{w}x{h} {label}: 오늘 화면에 NaN·undefined 없음", not bad_today, str(bad_today) + " / " + today_txt[:200])

                # 오늘 기록 자세히 시트
                page.click('[data-action="openHabitRecordSheet"]')
                page.wait_for_selector(".sheet h3", timeout=8000)
                page.wait_for_timeout(320)
                detail_text = page.inner_text(".sheet")
                check(f"{w}x{h} {label}: 오늘 기록 자세히 시트에 NaN·undefined 없음",
                      "NaN" not in detail_text and "undefined" not in detail_text, detail_text[:240])
                shot = out / f"nan-{label}-{w}-detail.png"
                page.screenshot(path=str(shot))

                # 다시 기록하기 → '오늘은 어땠어요?' 시트
                page.click('.sheet [data-action="openRecord"]')
                page.wait_for_timeout(400)
                page.wait_for_selector('.sheet .choice-list', timeout=8000)
                info = page.evaluate(CHECK_RECORD_SHEET)
                check(f"{w}x{h} {label}: '오늘은 어땠어요?' 시트에 NaN 없이 선택지 3개·닫기 버튼",
                      info["title"] == "오늘은 어땠어요?" and "NaN" not in info["sheetText"] and "undefined" not in info["sheetText"]
                      and info["choices"] == 3 and info["linkText"] == "닫기" and info["sheetText"].rstrip().endswith("닫기"),
                      json.dumps(info, ensure_ascii=False)[:300])
                check(f"{w}x{h} {label}: 정체성 문구 글씨체·굵기 = 시트 제목과 동일",
                      info["idFamily"] == info["sheetFamily"] and info["idWeight"] == info["sheetWeight"] == 500
                      and "Noto Serif KR" in info["idFamily"], json.dumps(info, ensure_ascii=False)[:300])
                expect_desc = info["lv1Action"] or info["lv1Label"]
                check(f"{w}x{h} {label}: '완료했어요!' 아래 문구는 행동만 — 단계 크기 라벨('2분 ·' 등) 없음 (v20261219-41)",
                      bool(expect_desc) and info["doneDesc"] == expect_desc and " · " not in info["doneDesc"],
                      json.dumps(info, ensure_ascii=False)[:300])
                if label == "new":
                    page.screenshot(path=str(out / f"nan-new-{w}-record.png"))

                # 조금만 했어요 시트에도 NaN·undefined 없음
                page.click('.sheet [data-action="pickPartial"]')
                page.wait_for_selector("#partialMin", timeout=8000)
                page.wait_for_timeout(250)
                part = page.inner_text(".sheet")
                check(f"{w}x{h} {label}: '조금 했어요' 시트에 NaN·undefined 없음",
                      "NaN" not in part and "undefined" not in part and page.input_value("#partialMin").isdigit(), part[:200])
                page.click('.sheet [data-action="closeSheet"]')
                page.wait_for_timeout(350)

            # ---------- 다시 기록: 이전 미실천 이유·체감 난이도 초기화 (v20261218-29) ----------
            page.goto(url, wait_until="networkidle")
            page.evaluate(INJECT_RELOG)
            page.wait_for_selector("#questCard", timeout=15000)
            page.wait_for_timeout(500)
            today_txt = page.inner_text("#view-today")
            check(f"{w}x{h} relog: 미실천 상태에 이유 표시",
                  "오늘은 못 했어요" in today_txt and "시간이 부족했어요." in today_txt, today_txt[:200])
            page.click('[data-action="openHabitRecordSheet"]')
            page.wait_for_selector(".sheet h3", timeout=8000)
            page.wait_for_timeout(300)
            t_missed = page.inner_text(".sheet")
            check(f"{w}x{h} relog: 미실천 기록 시트에 이유 행만 · 체감 난이도 행 없음 (v20261218-29)",
                  "미실천" in t_missed and "이유" in t_missed and "시간이 부족했어요." in t_missed and
                  "체감 난이도" not in t_missed and "가뿐해요" not in t_missed and "아주 쉬웠어요." not in t_missed
                  and "🎁 보상" not in t_missed, t_missed[:300])

            # 다시 기록하기 → 완료(pickDone) → 이전 이유·난이도 초기화
            page.click('.sheet [data-action="openRecord"]')
            page.wait_for_selector(".sheet .choice-list", timeout=8000)
            page.click('.sheet [data-action="pickDone"]')
            page.wait_for_selector(".gift-ok", timeout=6000)
            page.wait_for_timeout(220)
            page.click(".gift-ok")
            page.wait_for_timeout(420)
            log_done = page.evaluate("() => window.TM.logOf(window.TM.active().id, window.TM.dkey(window.TM.today()))")
            check(f"{w}x{h} relog: 미실천 → 완료 다시 기록 시 reason·reasonKey·difficulty 비움",
                  log_done.get("status") == "done" and not log_done.get("reason") and not log_done.get("reasonKey")
                  and not log_done.get("difficulty"), json.dumps(log_done, ensure_ascii=False)[:300])
            page.click('[data-action="openHabitRecordSheet"]')
            page.wait_for_selector(".sheet h3", timeout=8000)
            page.wait_for_timeout(300)
            t_done = page.inner_text(".sheet")
            check(f"{w}x{h} relog: 완료 기록 시트에 상태·단계·실행 시간만 · 이유·체감 난이도 행 없음",
                  "완료" in t_done and "이유" not in t_done and "시간이 부족했어요." not in t_done and
                  "체감 난이도" not in t_done and "기록 안 함" not in t_done and "가뿐해요" not in t_done and
                  "레벨" not in t_done and "LEVEL" not in t_done and "1단계" in t_done and
                  all(x in t_done for x in ["상태", "단계", "실행 시간"]), t_done[:300])
            page.screenshot(path=str(out / f"relog-done-{w}-sheet.png"))
            page.click('.sheet [data-action="closeSheet"]')
            page.wait_for_timeout(300)
            comp_txt = page.evaluate("""() => { const c = document.querySelector('#questCard').cloneNode(true); c.querySelectorAll('.growth-next').forEach(e => e.remove()); return c.innerText; }""")
            check(f"{w}x{h} relog: 완료 화면에 체감 난이도 칩·질문·난이도별 내일 안내 줄 없음 (v20261218-29 · 성장 코스 .growth-next 제외)",
                  page.locator(".quest-card .diff-chip, .quest-card .diff-pick, .quest-card .rp-next").count() == 0 and
                  "오늘의 실천은 어땠나요" not in comp_txt and "내일" not in comp_txt, comp_txt[:300])

            # 미실천(이유 있음) → 휴식으로 다시 기록해도 이유·난이도가 남지 않음
            page.click('[data-action="openHabitRecordSheet"]')
            page.wait_for_selector('.sheet [data-action="openRecord"]', timeout=8000)
            page.click('.sheet [data-action="openRecord"]')
            page.wait_for_selector(".sheet .choice-list", timeout=8000)
            page.click('.sheet [data-action="pickMissed"]')
            page.wait_for_selector('[data-action="pickReason"]', timeout=8000)
            page.click('.sheet [data-action="pickReason"][data-key="time"]')
            page.wait_for_selector(".quote-box", timeout=8000)
            page.wait_for_timeout(250)
            log_missed = page.evaluate("() => window.TM.logOf(window.TM.active().id, window.TM.dkey(window.TM.today()))")
            check(f"{w}x{h} relog: 미실천으로 다시 기록하면 reason 유지 · difficulty 비움",
                  log_missed.get("status") == "missed" and log_missed.get("reason") == "시간이 부족했어요."
                  and not log_missed.get("difficulty"), json.dumps(log_missed, ensure_ascii=False)[:300])
            page.click('.sheet .sheet-foot [data-action="closeSheet"]')
            page.wait_for_timeout(320)
            page.click('[data-action="openHabitRecordSheet"]')
            page.wait_for_selector('.sheet [data-action="openRecord"]', timeout=8000)
            page.click('.sheet [data-action="openRecord"]')
            page.wait_for_selector(".sheet .choice-list", timeout=8000)
            page.click('.sheet [data-action="pickMissed"]')
            page.wait_for_selector('[data-action="recordRest"]', timeout=8000)
            page.click('.sheet [data-action="recordRest"]')
            page.wait_for_timeout(450)
            log_rest = page.evaluate("() => window.TM.logOf(window.TM.active().id, window.TM.dkey(window.TM.today()))")
            check(f"{w}x{h} relog: 미실천 → 휴식 기록 시 reason·reasonKey·difficulty 비움",
                  log_rest.get("status") == "rest" and not log_rest.get("reason") and not log_rest.get("reasonKey")
                  and not log_rest.get("difficulty"), json.dumps(log_rest, ensure_ascii=False)[:300])
            page.click('[data-action="openHabitRecordSheet"]')
            page.wait_for_selector(".sheet h3", timeout=8000)
            page.wait_for_timeout(250)
            t_rest = page.inner_text(".sheet")
            check(f"{w}x{h} relog: 휴식 기록 시트에 이유 행 없음 · 체감 난이도 행 없음",
                  "휴식" in t_rest and "이유" not in t_rest and "시간이 부족했어요." not in t_rest
                  and "체감 난이도" not in t_rest and "기록 안 함" not in t_rest, t_rest[:300])
            page.click('.sheet [data-action="closeSheet"]')
            page.wait_for_timeout(250)

            check(f"{w}x{h}: 콘솔·페이지 에러 0건", not pageerrors and not console_errors,
                  str(pageerrors[:2] + console_errors[:2]))
            ctx.close()
        b.close()

    (ROOT / "qa" / "record-sheet-nan.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{sum(1 for r in rows if r['ok'])}/{len(rows)} checks passed")
    print("FAILS:", fails if fails else "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
