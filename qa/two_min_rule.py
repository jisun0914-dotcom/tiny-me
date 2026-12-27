"""아침나무 1단계(LV.1) 설정 화면의 '2분 규칙' + 습관 종류별 5단계 예시 QA (v20261218-31).

- 390×844 / 360×780 두 뷰포트
- 새 습관 설계 2단계(1단계 퀘스트를 정해요)에서만 보이는지(1·3단계엔 없음, 수정 1단계엔 있음)
- 문구·5단계 순서·첫 단계(1단계 = 무척 쉬움) 강조
- 현재 설계 중인 습관 종류(d.type)에 맞는 예시 제목·5단계가 나오는지(wake·reading·exercise·english·saving)
- 5단계 목록이 가로 넘침·글자 잘림·겹침 없이 한 줄로 첫 화면에 들어오는지
- 콘솔 에러 0건
"""
import argparse
import json
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"

STEPS = [
    ("1단계", "무척 쉬움", "밤 11시 폰 거실에 올려두기"),
    ("2단계", "쉬움", "11시 전 불 끄고 눕기"),
    ("3단계", "중간", "6시 알람에 거실 나와 물 한 잔"),
    ("4단계", "어려움", "6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기"),
    ("5단계", "무척 어려움", "6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기"),
]

# 습관 종류별로 상황에 맞는 예시 제목·5단계가 나오는지 확인한다.
EXAMPLES = {
    "wake": {"goal": "매일 오전 6시에 일찍 일어나기", "title": "예시일찍 일어난다", "steps": STEPS},
    "reading": {"goal": "매일 책 읽기", "title": "예시매일 책 읽기", "steps": [
        ("1단계", "무척 쉬움", "책 펼쳐 1쪽 읽기"),
        ("2단계", "쉬움", "책 펼쳐 3쪽 읽기"),
        ("3단계", "중간", "책 펼쳐 10쪽 읽기"),
        ("4단계", "어려움", "책 펼쳐 15쪽 읽기"),
        ("5단계", "무척 어려움", "책 펼쳐 20쪽 읽기"),
    ]},
    "exercise": {"goal": "매일 운동하기", "title": "예시매일 운동하기", "steps": [
        ("1단계", "무척 쉬움", "2분 걷기"),
        ("2단계", "쉬움", "5분 걷기"),
        ("3단계", "중간", "10분 걷기"),
        ("4단계", "어려움", "20분 걷기"),
        ("5단계", "무척 어려움", "30분 걷기"),
    ]},
    "english": {"goal": "매일 아침 6시 영어 공부 1시간", "title": "예시영어 공부", "steps": [
        ("1단계", "무척 쉬움", "영어 음원 틀고 2분 따라 말하기"),
        ("2단계", "쉬움", "영어 음원 틀고 5분 따라 말하기"),
        ("3단계", "중간", "영어 음원 틀고 10분 따라 말하기"),
        ("4단계", "어려움", "영어 음원 틀고 20분 따라 말하기"),
        ("5단계", "무척 어려움", "영어 음원 틀고 30분 따라 말하기"),
    ]},
    "tidy": {"goal": "집 안 깔끔하게 정리하기", "title": "예시정리·청소", "steps": [
        ("1단계", "무척 쉬움", "보이는 물건 1개 제자리에 두기"),
        ("2단계", "쉬움", "보이는 물건 3개 제자리에 두기"),
        ("3단계", "중간", "보이는 물건 5개 제자리에 두기"),
        ("4단계", "어려움", "보이는 물건 10개 제자리에 두기"),
        ("5단계", "무척 어려움", "보이는 물건 15개 제자리에 두기"),
    ]},
    "saving": {"goal": "매일 5,000원 저축하기", "title": "예시매일 저축하기", "steps": [
        ("1단계", "무척 쉬움", "하루 1,000원 저축하기"),
        ("2단계", "쉬움", "하루 3,000원 저축하기"),
        ("3단계", "중간", "하루 10,000원 저축하기"),
        ("4단계", "어려움", "하루 30,000원 저축하기"),
        ("5단계", "무척 어려움", "하루 67,000원 저축하기"),
    ]},
}

INJECT = """() => {
  const s = {
    version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-12-01'
  };
  const pad = n => String(n).padStart(2, '0');
  const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const d = window.TM.design('매일 운동하기');
  d.id = 'h1'; d.theme = 'sage';
  d.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1));
  d.currentLevel = 1; d.logs = {};
  s.habits.push(d); s.activeId = d.id;
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

MEASURE = """() => {
  const $ = s => document.querySelector(s);
  const all = s => Array.from(document.querySelectorAll(s));
  const box = el => { const r = el.getBoundingClientRect(); return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height}; };
  const rule = $('.rule2');
  const ov = $('.ob-overlay');
  if (!rule) return {exists: false};
  const table = $('.rule5');
  const stepInfo = el => {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    const lv = el.querySelector('.rule5-lv');
    const tx = el.querySelector('.rule5-text');
    const dg = el.querySelector('.rule5-deg');
    const csTx = getComputedStyle(tx);
    const rTx = tx.getBoundingClientRect();
    const csLv = getComputedStyle(lv);
    return {
      lv: lv.textContent.trim(), text: tx.textContent.trim(), deg: dg.textContent.trim(),
      className: el.className, bg: cs.backgroundColor,
      lvBg: csLv.backgroundColor, lvColor: csLv.color,
      textWeight: parseInt(csTx.fontWeight, 10) || 400, textColor: csTx.color,
      lvFont: parseFloat(csLv.fontSize), textFont: parseFloat(csTx.fontSize),
      degFont: parseFloat(getComputedStyle(dg).fontSize),
      rowClientWidth: el.clientWidth, rowScrollWidth: el.scrollWidth,
      rowOverflowX: el.scrollWidth > el.clientWidth + 1,
      textOverflowX: tx.scrollWidth > tx.clientWidth + 1,
      textOverflowY: tx.scrollHeight > tx.clientHeight + 1,
      textLines: Math.round(rTx.height / parseFloat(csTx.lineHeight) * 100) / 100,
      w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10,
      left: Math.round(r.left * 10) / 10, right: Math.round(r.right * 10) / 10,
      top: Math.round(r.top * 10) / 10, bottom: Math.round(r.bottom * 10) / 10,
    };
  };
  const steps = all('.rule5-step');
  return {
    exists: true,
    vw: window.innerWidth, vh: window.innerHeight,
    overlay: {clientWidth: ov.clientWidth, scrollWidth: ov.scrollWidth, scrollTop: ov.scrollTop, scrollHeight: ov.scrollHeight, clientHeight: ov.clientHeight},
    rule: box(rule),
    table: box(table),
    ruleVisibleInFirstScreen: box(rule).bottom <= window.innerHeight + 0.5,
    badge: $('.rule2-badge') ? $('.rule2-badge').textContent.trim() : '',
    quote: $('.rule2-quote') ? $('.rule2-quote').textContent.replace(/\\s+/g, ' ').trim() : '',
    hint: $('.rule2-hint') ? $('.rule2-hint').textContent.replace(/\\s+/g, ' ').trim() : '',
    hintLines: $('.rule2-hint') ? $('.rule2-hint').innerText.split(String.fromCharCode(10)).map(t => t.trim()).filter(Boolean) : [],
    hintH: $('.rule2-hint') ? Math.round($('.rule2-hint').getBoundingClientRect().height * 10) / 10 : 0,
    hintLineH: $('.rule2-hint') ? parseFloat(getComputedStyle($('.rule2-hint')).lineHeight) : 0,
    hintOverflowX: $('.rule2-hint') ? ($('.rule2-hint').scrollWidth > $('.rule2-hint').clientWidth + 1) : true,
    title: $('.rule5-title') ? $('.rule5-title').textContent.replace(/\\s+/g, ' ').trim() : '',
    stepCount: steps.length,
    steps: steps.map(stepInfo),
    ruleFont: parseFloat(getComputedStyle($('.rule2-quote')).fontSize),
    badgeFont: parseFloat(getComputedStyle($('.rule2-badge')).fontSize),
    hintFont: parseFloat(getComputedStyle($('.rule2-hint')).fontSize),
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
    base = args.base.rstrip("/") + f"/?v={args.version}"
    checks = []
    errors, pageerrors = [], []
    report = {"version": args.version, "viewports": {}}

    def check(name, cond, extra=""):
        checks.append({"name": name, "ok": bool(cond), "extra": extra})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + str(extra)) if extra and not cond else ""))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        for w, h in ((390, 844), (360, 780)):
            tag = f"{w}x{h}"
            ctx = browser.new_context(
                viewport={"width": w, "height": h}, device_scale_factor=2,
                locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True,
            )
            page = ctx.new_page()
            page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
            page.on("console", lambda m, t=tag: errors.append({"vp": t, "text": m.text}) if m.type == "error" else None)
            page.on("pageerror", lambda e, t=tag: pageerrors.append({"vp": t, "text": str(e)}))
            page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(
                status=503, content_type="application/json",
                body=json.dumps({"ok": False, "error": "테스트: AI 연결 차단"}),
            ))

            def shot(name, el=None):
                if el is not None:
                    page.locator(el).screenshot(path=str(out / f"two-min-{tag}-{name}.png"))
                else:
                    page.screenshot(path=str(out / f"two-min-{tag}-{name}.png"))

            page.goto(base, wait_until="networkidle")
            page.wait_for_selector("#obGoal", timeout=15000)
            check(f"{tag}: 1단계(목표 입력)에는 2분 규칙 없음", page.locator(".rule2").count() == 0)

            # 앱 내 템플릿/폴백 설계: 기상·결과 목표는 전날 밤 선행 행동이 1단계(2분 이하 진입 관문)이고 '일찍 일어나기 현실판' 흐름을 따릅니다.
            wake_design = page.evaluate("""() => {
              const pick = (g) => { const d = window.TM.design(g); return {
                type: d.type, acts: d.levels.map(l => l.action), mins: d.levels.map(l => l.minutes),
                sizes: d.levels.map(l => l.label), goal: d.goal, minSuccess: d.minSuccess,
              }; };
              const tpl = window.TM.D.TYPES.wake;
              const A = (acts, whens, wheres) => ({
                type: 'wake', identity: '매일 아침을 여는 사람', goal: '오전 6시에 일찍 일어나기', unit: '분',
                levels: acts.map((a, i) => ({ action: a, amount: [2,5,10,20,30][i], minutes: [2,5,10,20,30][i], reward: '커피', when: whens[i], where: wheres[i] })),
                signal: '잠자리에 들기 전 거실 충전기에 폰을 올려두면', environment: '폰 충전기를 거실에 두기',
                envs: ['폰 충전기를 거실에 꽂아 두기', '알람 맞춰 두기', '물컵 꺼내 두기'], minSuccess: '밤 11시 폰 거실에 올려두기',
                prep: ['알람 맞추기', '충전기 옮기기', '물컵 준비하기'],
              });
              const ai = A(
                ['밤 11시 폰 거실에 올려두기','11시 전 불 끄고 눕기','6시 알람에 거실 나와 물 한 잔','6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기','6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기'],
                ['잠들기 전 밤 11시 전','밤 11시 전','아침 6시 알람이 울리면','물 한 잔 마신 직후','아침 6시 알람이 울리면'],
                ['거실 충전기 앞','침실 침대 위에서','거실 정수기 앞에서','거실 식탁에서','거실 소파에서']);
              const ai2 = window.TM.designFromAI('오전 6시에 일찍 일어나기', ai);
              return {
                tpl: { acts: tpl.actions, whens: tpl.whens, wheres: tpl.wheres, min: tpl.minSuccess },
                six: pick('매일 오전 6시에 일찍 일어나기'),
                seven: pick('매일 아침 7시에 일어나기'),
                miracle: pick('미라클모닝 1시간'),
                chip: pick('매일 아침 6시 기상하기'),
                ai2: ai2 ? { whens: ai2.levels.map(l => l.when), wheres: ai2.levels.map(l => l.where), acts: ai2.levels.map(l => l.action) } : null,
              };
            }""")
            EXPECT_SIX = [
                "밤 11시 폰 거실에 올려두기",
                "11시 전 불 끄고 눕기",
                "6시 알람에 거실 나와 물 한 잔",
                "6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기",
                "6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기",
            ]
            EXPECT_SEVEN = [
                "밤 12시 폰 거실에 올려두기",
                "12시 전 불 끄고 눕기",
                "7시 알람에 거실 나와 물 한 잔",
                "7시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기",
                "7시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기",
            ]
            tpl = wake_design["tpl"]
            check(f"{tag}: data.js wake 템플릿 5단계 actions·whens·wheres 일관 (1·2단계 분리 · 3·4·5단계 거실 연결)",
                  tpl["acts"] == EXPECT_SIX and
                  tpl["whens"] == ["잠들기 전 밤 11시 전", "밤 11시 전", "아침 6시 알람이 울리면", "물 한 잔 마신 직후", "아침 6시 알람이 울리면"] and
                  tpl["wheres"] == ["거실 충전기 앞", "침실 침대 위에서", "거실 정수기 앞에서", "거실 식탁에서", "거실 소파에서"] and
                  tpl["min"] == "밤 11시 폰 거실에 올려두기", str(tpl))
            for key in ("six", "seven", "miracle", "chip"):
                wd = wake_design[key]
                check(f"{tag}: 폴백 '{key}' → 기상 유형 · 1단계 폰 거실 · 2단계 불 끄고 눕기 · 3~5단계 거실 아침 루틴",
                      wd["type"] == "wake" and wd["mins"][0] <= 2 and
                      "폰 거실에 올려두기" in wd["acts"][0] and "불 끄고 눕기" in wd["acts"][1] and
                      all(x not in wd["acts"][0] for x in ["일어나", "기상", "세수", "스트레칭", "불 끄", "눕기"]) and
                      "거실 나와 물 한 잔" in wd["acts"][2] and wd["acts"][3].endswith("물 한 잔 마시고 10분 안 자기") and
                      wd["acts"][4].endswith("물 한 잔 마시고 완전히 깨기") and
                      wd["mins"] == sorted(wd["mins"]) and len(set(wd["mins"])) == 5,
                      str(wd))
            check(f"{tag}: 폴백 '오전 6시' → 현실판 5단계(밤 11시 폰 → 11시 불 끄고 눕기 → 거실 물 한 잔 → 물 잔 마시고 10분 안 자기 → 완전히 깨기)",
                  wake_design["six"]["acts"] == EXPECT_SIX and wake_design["six"]["sizes"] == ["2분", "5분", "10분", "20분", "30분"],
                  str(wake_design["six"]))
            check(f"{tag}: 폴백 '오전 6시' 칩(매일 아침 6시 기상하기)도 같은 현실판 5단계",
                  wake_design["chip"]["acts"] == EXPECT_SIX and wake_design["miracle"]["acts"] == EXPECT_SIX, str(wake_design["chip"]))
            check(f"{tag}: 폴백 '아침 7시' → 밤 12시 폰 → 12시 불 끄고 눕기 → 7시 알람 거실 물 한 잔 · 4·5단계 7시 동적 치환",
                  wake_design["seven"]["acts"] == EXPECT_SEVEN, str(wake_design["seven"]))
            check(f"{tag}: AI 설계(wake) 1단계 거실·2단계 침실 분리 · 3~5단계 거실 아침 루틴",
                  wake_design["ai2"] and
                  wake_design["ai2"]["whens"] == ["잠들기 전 밤 11시 전", "밤 11시 전", "아침 6시 알람이 울리면", "물 한 잔 마신 직후", "아침 6시 알람이 울리면"] and
                  wake_design["ai2"]["wheres"] == ["거실 충전기 앞", "침실 침대 위에서", "거실 정수기 앞에서", "거실 식탁에서", "거실 소파에서"] and
                  wake_design["ai2"]["acts"] == EXPECT_SIX,
                  str(wake_design["ai2"]))

            page.fill("#obGoal", "매일 오전 6시에 일찍 일어나기")
            page.click('[data-action="obDesign"]')
            page.wait_for_selector("#fAct1")
            page.wait_for_timeout(300)
            check(f"{tag}: 화면 설계 1단계에 '밤 11시 폰 거실에 올려두기' 추천이 흐린 placeholder로 표시(입력칸은 빈칸, 숫자 입력칸 없음, v20261218-37)",
                  page.input_value("#fAct1") == "" and page.get_attribute("#fAct1", "placeholder") == "밤 11시 폰 거실에 올려두기" and
                  page.locator("#fSize1, .stage-size").count() == 0 and
                  "".join(page.inner_text(".stage-card .stage-head").split()) == "1단계2분안에끝나는크기",
                  f"{page.input_value('#fAct1')!r} / {page.get_attribute('#fAct1', 'placeholder')!r} / {page.locator('#fSize1, .stage-size').count()} / {page.inner_text('.stage-card .stage-head')}")
            wake_phs = [page.get_attribute(s, "placeholder") for s in ("#fWhen1", "#fWhere1", "#fReward1")]
            check(f"{tag}: 기상 설계에서도 언제·어디서·보상 placeholder는 고정 가이드 문구 (v20261219-41)",
                  wake_phs == ["매일 하는 습관(일) 뒤", "한 공간 한 가지 일만", "자신을 위한 즉시적인 보상"], str(wake_phs))
            shot("step2-top")

            m = page.evaluate(MEASURE)
            report["viewports"][tag] = m
            check(f"{tag}: 1단계 설정 화면에 2분 규칙 블록 표시", m.get("exists") is True)
            if not m.get("exists"):
                ctx.close()
                continue

            check(f"{tag}: '2분 규칙' 배지", m["badge"] == "2분 규칙", m["badge"])
            check(f"{tag}: 2분 규칙 핵심 문구", m["quote"] == "새로운 습관을 시작할 때, 그 일을 2분 이하로 해라.", m["quote"])
            check(f"{tag}: 1단계가 첫 단계 무척 쉬움이라는 안내",
                  "지금 정하는 1단계가 첫 단계, 무척 쉬움이에요." in m["hint"], m["hint"])
            check(f"{tag}: 2분 규칙 안내 두 문장이 각 한 줄씩 (v20261218-24 · 문구 1단계 v31)",
                  m.get("hintLines") == ["지금 정하는 1단계가 첫 단계, 무척 쉬움이에요.", "작은 시작이 5단계까지 이어져요."] and
                  abs(m.get("hintH", 0) - 2 * m.get("hintLineH", 0)) <= 1.5 and not m.get("hintOverflowX", True),
                  f"lines={m.get('hintLines')} h={m.get('hintH')} lh={m.get('hintLineH')} ovf={m.get('hintOverflowX')}")
            check(f"{tag}: 예시 제목 '일찍 일어난다'", m["title"] == "예시일찍 일어난다", m["title"])
            got = [(s["lv"], s["deg"], s["text"]) for s in m["steps"]]
            check(f"{tag}: '일찍 일어난다' 5단계 순서·문구", got == STEPS, str(got))
            check(f"{tag}: 첫 단계(1단계 = 무척 쉬움)만 강조",
                  "is-now" in m["steps"][0]["className"] and all("is-now" not in s["className"] for s in m["steps"][1:]) and
                  m["steps"][0]["bg"] != m["steps"][1]["bg"] and m["steps"][0]["lvBg"] != m["steps"][1]["lvBg"] and
                  m["steps"][0]["textWeight"] >= 700 and m["steps"][1]["textWeight"] < 700,
                  f"{m['steps'][0]['bg']} vs {m['steps'][1]['bg']} / w {m['steps'][0]['textWeight']} vs {m['steps'][1]['textWeight']}")

            check(f"{tag}: 오버레이 가로 스크롤 없음", m["overlay"]["scrollWidth"] <= m["overlay"]["clientWidth"] + 1,
                  f"{m['overlay']['scrollWidth']} > {m['overlay']['clientWidth']}")
            check(f"{tag}: 규칙 블록이 화면 좌우 안에 들어옴",
                  m["rule"]["left"] >= 0 and m["rule"]["right"] <= m["vw"] + 0.5 and m["rule"]["width"] > 0,
                  f"{m['rule']['left']}~{m['rule']['right']} / vw {m['vw']}")
            bad_overflow = [(s["lv"], s["text"], s["deg"]) for s in m["steps"] if s["rowOverflowX"] or s["textOverflowX"] or s["textOverflowY"]]
            check(f"{tag}: 5단계 모두 텍스트 가로·세로 잘림 없음", len(bad_overflow) == 0, str(bad_overflow))
            max_lines = max(s["textLines"] for s in m["steps"])
            check(f"{tag}: 5단계 문구 모두 한 줄에 들어옴 (v20261218-25)", max_lines <= 1.05,
                  str([(s["lv"], s["text"], s["textLines"]) for s in m["steps"]]))
            stacked = all(m["steps"][i]["top"] >= m["steps"][i - 1]["bottom"] - 0.5 for i in range(1, len(m["steps"])))
            inside = all(s["left"] >= m["table"]["left"] - 0.6 and s["right"] <= m["table"]["right"] + 0.6 for s in m["steps"])
            check(f"{tag}: 5단계가 위→아래 순서로 겹침 없이 표 안쪽에 있음", stacked and inside,
                  f"table {m['table']['left']}~{m['table']['right']} steps " + str([(s['lv'], s['top'], s['bottom'], s['left'], s['right']) for s in m['steps']]))
            check(f"{tag}: 컴팩트한 글자 크기(단계 배지 ≥ 9px, 문구 ≥ 11.5px, 난이도 ≥ 8px, 규칙 문구 ≥ 12px)",
                  min(s["lvFont"] for s in m["steps"]) >= 9 and min(s["textFont"] for s in m["steps"]) >= 11.5 and
                  min(s["degFont"] for s in m["steps"]) >= 8 and m["ruleFont"] >= 12,
                  f"lv {min(s['lvFont'] for s in m['steps'])} text {min(s['textFont'] for s in m['steps'])} deg {min(s['degFont'] for s in m['steps'])} rule {m['ruleFont']}")
            check(f"{tag}: 첫 화면(스크롤 전)에 2분 규칙 블록이 모두 보임", m["ruleVisibleInFirstScreen"] is True,
                  f"rule bottom {m['rule']['bottom']} / vh {m['vh']} (scrollTop {m['overlay']['scrollTop']})")
            # 핵심 문구가 한눈에 읽히는지: 규칙 문구 2줄 이내
            quote_lines = page.evaluate("() => { const el = document.querySelector('.rule2-quote'); const cs = getComputedStyle(el); return Math.round(el.getBoundingClientRect().height / parseFloat(cs.lineHeight) * 100) / 100; }")
            check(f"{tag}: 2분 규칙 문구는 2줄 이내", quote_lines <= 2.1, str(quote_lines))

            shot("step2-rule", ".rule2")

            # 3단계에는 없음 (행동도 사용자가 직접 적는다)
            page.fill("#fWhen1", "퇴근 후")
            page.fill("#fWhere1", "거실에서")
            page.fill("#fAct1", "밤 11시 폰 거실에 올려두기")
            page.click('[data-action="obNext"]')
            page.wait_for_selector("#fGoal")
            page.wait_for_timeout(200)
            check(f"{tag}: 3단계(환경·최종 목표)에는 2분 규칙 없음", page.locator(".rule2").count() == 0)

            # 수정 화면 1단계에도 있음 (새 습관 자동 설계: 매일 운동하기 → exercise)
            page.evaluate(INJECT)
            page.wait_for_selector(".today-card", timeout=15000)
            page.wait_for_timeout(300)
            page.click('[data-action="editHabit"][data-id="h1"]')
            page.wait_for_selector("#obGoal", timeout=10000)
            check(f"{tag}: 수정 1단계에는 2분 규칙 없음", page.locator(".rule2").count() == 0)
            page.click('[data-action="obNext"]')
            page.wait_for_selector("#fAct1")
            page.wait_for_timeout(250)
            check(f"{tag}: 수정 화면 1단계에도 2분 규칙 표시",
                  page.locator(".rule2").count() == 1 and page.locator(".rule5-step").count() == 5)
            m2 = page.evaluate(MEASURE)
            check(f"{tag}: 수정 화면에서도 가로 넘침 없음",
                  m2["exists"] and m2["overlay"]["scrollWidth"] <= m2["overlay"]["clientWidth"] + 1 and
                  all((not s["rowOverflowX"]) and (not s["textOverflowX"]) and (not s["textOverflowY"]) for s in m2["steps"]))
            check(f"{tag}: 수정 화면(운동 습관) 예시는 '매일 운동하기'",
                  m2.get("title") == EXAMPLES["exercise"]["title"], str(m2.get("title")))
            shot("edit-step2")

            # 습관 종류별 동적 예시: reading · exercise · english · saving · tidy (wake 외 5종)
            for ex_type in ("reading", "exercise", "english", "saving", "tidy"):
                ex = EXAMPLES[ex_type]
                page.evaluate("() => { localStorage.removeItem('tinyme.v1'); location.reload(); }")
                page.wait_for_selector("#obGoal", timeout=15000)
                page.fill("#obGoal", ex["goal"])
                page.click('[data-action="obDesign"]')
                page.wait_for_selector("#fAct1")
                page.wait_for_timeout(200)
                em = page.evaluate(MEASURE)
                got_ex = [(s["lv"], s["deg"], s["text"]) for s in em["steps"]]
                check(f"{tag}: '{ex_type}' 예시 제목 '{ex['title']}'",
                      em.get("exists") and em.get("title") == ex["title"] and em.get("stepCount") == 5,
                      str(em.get("title")))
                check(f"{tag}: '{ex_type}' 5단계 순서·문구가 상황에 맞게 표시",
                      got_ex == ex["steps"], str(got_ex))
                check(f"{tag}: '{ex_type}' 5단계 모두 한 줄·가로 넘침/잘림 없음",
                      all(s["textLines"] <= 1.05 and not s["rowOverflowX"] and not s["textOverflowX"] and not s["textOverflowY"] for s in em["steps"]),
                      str([(s["lv"], s["text"], s["textLines"]) for s in em["steps"]]))
                check(f"{tag}: '{ex_type}' 첫 화면에 2분 규칙 블록이 모두 보임",
                      em.get("ruleVisibleInFirstScreen") is True and em["overlay"]["scrollWidth"] <= em["overlay"]["clientWidth"] + 1,
                      f"bottom={em.get('rule', {}).get('bottom')} vh={em.get('vh')}")
                shot(f"step2-{ex_type}-rule", ".rule2")

            ctx.close()

        browser.close()

    bad = [e for e in errors if "favicon" not in e["text"].lower() and "503" not in e["text"]]
    print("\nconsole errors:", len(bad), "page errors:", len(pageerrors))
    for e in bad[:5]:
        print("  console:", e)
    for e in pageerrors[:5]:
        print("  pageerror:", e)
    check("콘솔 에러 0건", len(bad) == 0 and len(pageerrors) == 0, f"{len(bad)} console / {len(pageerrors)} pageerror")

    passed = sum(1 for c in checks if c["ok"])
    report["checks"] = checks
    report["passed"] = passed
    report["total"] = len(checks)
    (ROOT / "qa" / "two-min-rule.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{passed}/{len(checks)} passed · saved qa/two-min-rule.json")
    print("RESULT:", "PASS" if passed == len(checks) else "FAIL")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
