"""오늘의 기록('오늘은 어땠어요?') 시트 NaN 회귀 QA.

- 신규 데이터 + 구버전/손상 저장값 모두에서 시트와 오늘 화면에 NaN·undefined가 노출되지 않는지 확인한다.
- 시트 맨 아래에 '닫기' 버튼이 정상 표시되는지 확인한다.
- 정체성 문구 글씨체·굵기가 '오늘은 어땠어요?' 시트 제목(.sheet h3)과 같은지 확인한다.
사용: python3 qa/record_sheet_nan.py --base http://127.0.0.1:8765
"""
import argparse, json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261218-23"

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
  return {
    sheetText: sheet ? sheet.innerText : '',
    title: h3 ? h3.textContent.trim() : '',
    choices: sheet ? sheet.querySelectorAll('.choice').length : 0,
    linkText: link ? link.textContent.trim() : '',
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
