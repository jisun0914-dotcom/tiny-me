"""오늘 카드 상단 '내가 되고 싶은 사람' 문장이 한 줄로 렌더링되는지 검사한다.

- 390×844 / 360×780 두 뷰포트
- 여러 길이의 문구(템플릿 11종 + AI 예시 + 사용자 직접 입력 아주 긴 문장)를 심어
  실제 줄 수(높이 ÷ line-height), 가로 넘침, 스크롤 여부를 확인한다.
"""
import argparse, json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"

CASES = [
    ("짧음", "나는 매일 물을 마시는 사람"),
    ("AI캡처", "나는 매일 꾸준히 운동하는 건강한 사람이다"),
    ("템플릿-영어", "나는 매일 영어를 공부하는 사람"),
    ("템플릿-저축", "나는 매일 미래를 준비하는 사람"),
    ("템플릿-운동", "나는 매일 몸을 움직이는 사람"),
    ("아주김", "나는 매일 꾸준히 운동하고 건강한 식사를 챙기는 단단한 사람이다"),
    # 예전 기본 템플릿(마침표 포함, 23~27자)을 이미 쓰고 있는 기존 습관
    ("기존-다이어트", "나는 매일 몸을 가볍고 건강하게 돌보는 사람이다."),
    ("기존-기상", "나는 매일 아침을 내 힘으로 시작하는 사람이다."),
    ("기존-저축", "나는 매일 미래를 위해 저축하는 사람이다."),
]

INJECT = """(identity) => {
  const s = {
    version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},\n    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-12-01'
  };
  const pad = n => String(n).padStart(2, '0');
  const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const d = window.TM.design('매일 운동하기');
  d.id = 'h1'; d.theme = 'sage';
  d.identity = identity;
  d.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1));
  d.currentLevel = 1; d.logs = {};
  s.habits.push(d); s.activeId = d.id;
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

MEASURE = """() => {
  const h1 = document.querySelector('#questCard .identity h1');
  if (!h1) return null;
  const cs = getComputedStyle(h1);
  const lh = parseFloat(cs.lineHeight);
  const r = h1.getBoundingClientRect();
  const range = document.createRange();
  range.selectNodeContents(h1);
  const rects = Array.from(range.getClientRects()).filter(x => x.width > 1);
  const lines = new Set(rects.map(x => Math.round(x.top))).size;
  return {
    text: h1.textContent,
    font: parseFloat(cs.fontSize),
    family: cs.fontFamily,
    weight: parseInt(cs.fontWeight, 10),
    align: cs.textAlign,
    lineHeight: lh,
    height: Math.round(r.height * 10) / 10,
    linesByRect: lines,
    linesByHeight: Math.round((r.height / lh) * 100) / 100,
    clientWidth: h1.clientWidth,
    scrollWidth: h1.scrollWidth,
    overflowX: h1.scrollWidth > h1.clientWidth + 1,
    scrollY: Math.round((document.scrollingElement.scrollHeight || 0)),
    innerH: window.innerHeight,
    bodyScroll: document.scrollingElement.scrollHeight - window.innerHeight,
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
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        for w, h in ((390, 844), (360, 780)):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
            page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(status=503, content_type="application/json", body='{"ok":false}'))
            for label, identity in CASES:
                page.goto(f"{args.base.rstrip('/')}/?v={args.version}", wait_until="networkidle")
                page.evaluate(INJECT, identity)
                page.wait_for_selector("#questCard .identity h1", timeout=15000)
                page.wait_for_timeout(450)
                # 환경 카드가 기본 펼침(v20261217-19)이라, 페이지 스크롤 없음 검증은 접은 상태에서 본다.
                if page.locator('#questCard .env-card.is-open').count():
                    page.click('[data-action="toggleEnv"]')
                    page.wait_for_timeout(260)
                m = page.evaluate(MEASURE)
                m["case"] = label
                m["viewport"] = f"{w}x{h}"
                rows.append(m)
                one_line = m["linesByRect"] == 1 and not m["overflowX"]
                style_ok = (m["align"] == "center" and m["weight"] == 500 and "Noto Serif KR" in m["family"])
                print(f"{w}x{h} {label:12s} font={m['font']:>5.1f}px lines={m['linesByRect']} "
                      f"h={m['height']:>5.1f} client={m['clientWidth']} scroll={m['scrollWidth']} "
                      f"weight={m['weight']} ok={one_line} style={style_ok}")
                if label != "아주김" and not one_line:
                    fails.append(f"{w}x{h} {label} not one line (lines={m['linesByRect']}, overflowX={m['overflowX']})")
                if not style_ok:
                    fails.append(f"{w}x{h} {label} style mismatch (align={m['align']}, weight={m['weight']}, family={m['family']})")
                if m["bodyScroll"] > 1:
                    fails.append(f"{w}x{h} {label} page scroll {m['bodyScroll']}px")
            page.screenshot(path=str(out / f"identity-{w}.png"))
            ctx.close()
        b.close()
    (ROOT / "qa" / "identity-line.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nFAILS:", fails if fails else "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
