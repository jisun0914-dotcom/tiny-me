"""아침나무 v20261219-41 QA — 2단계 설계 화면 정리 + 빈칸·흐린 예시(placeholder).

- 390×844 / 360×780 두 뷰포트
- 2단계 큰 제목('퀘스트 코스를 수정해요' / '1단계 퀘스트를 정해요') 제거 · 앱 화면에 '퀘스트' 문구 없음
- 새 습관 2단계: 언제·어디서·행동·보상 4개 입력칸은 빈칸(value 없음), 흐린 placeholder 예시
  (저축: 매일 하는 습관(일) 뒤 / 한 공간 한 가지 일만 / 하루 1,000원 저축하기 / 자신을 위한 즉시적인 보상)
- 언제·어디서·보상 placeholder는 항상 고정 가이드 문구(v20261219-41) · 행동만 추천 행동(유형별 예시)
- 빈 채 다음 → 흐린 예시를 참고해 직접 적어 달라는 안내 토스트 · 보상은 비워도 통과
- 위쪽 숫자·금액 입력칸(#fSize) 제거 · 머리줄은 '1단계' 배지 + '2분 안에 끝나는 크기'만
- 행동 칸의 숫자를 고치면 amount·label·minutes가 함께 반영(하루 2,000원 저축하기 등)
- 수정 2단계는 저장된 값이 채워지고 빈칸용 placeholder 예시 유지 · 'n단계를 정해요' 시트도 placeholder 유지
- 콘솔 에러 0건
"""
import argparse
import json
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"

INJECT = """() => {
  const s = {
    version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
    donations: {items: []}, archive: [], createdAt: '2026-12-01'
  };
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""

SEED_30 = """() => {
  const s = JSON.parse(localStorage.getItem('tinyme.v1'));
  const h = s.habits[0];
  const pad = n => String(n).padStart(2, '0');
  const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  h.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 29));
  h.currentLevel = 1; h.levelHistory = []; h.maintain = false; h.logs = {};
  for (let i = 29; i >= 1; i--) {
    const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
    h.logs[key(d)] = {status: 'done', met: true, minutes: 2, level: 1};
  }
  s.dismissed = {};
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  location.reload();
}"""


TITLE_JS = """() => {
  const h1 = document.querySelector('.ob h1');
  if (!h1) return null;
  const r = h1.getBoundingClientRect();
  const range = document.createRange(); range.selectNodeContents(h1);
  const rects = Array.from(range.getClientRects()).filter(x => x.width > 0);
  const lineTops = [...new Set(rects.map(x => Math.round(x.top)))];
  const ov = document.querySelector('.ob-overlay');
  const cs = getComputedStyle(h1);
  return { text: h1.innerText, lines: lineTops.length, height: Math.round(r.height),
           lineHeight: parseFloat(cs.lineHeight), fontSize: cs.fontSize, whiteSpace: cs.whiteSpace,
           right: Math.round(rects.length ? Math.max(...rects.map(x => x.right)) : r.right),
           vw: ov.clientWidth, scrollW: ov.scrollWidth };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--out", default="qa/shots")
    args = ap.parse_args()
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip("/") + f"/?v={VERSION}"
    checks = []
    errors, pageerrors = [], []
    report = {"version": VERSION, "viewports": {}}

    def check(name, cond, extra=""):
        checks.append({"name": name, "ok": bool(cond), "extra": extra})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + str(extra)) if extra and not cond else ""))

    def squash(txt):
        return "".join(str(txt).split())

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

            def shot(name):
                page.screenshot(path=str(out / f"step2-{tag}-{name}.png"))

            page.goto(base, wait_until="networkidle")
            page.wait_for_selector("#obGoal", timeout=15000)
            check(f"{tag}: 설계 1단계에 '퀘스트' 문구 없음 · 새 습관 제목", 
                  "퀘스트" not in page.inner_text(".ob-overlay") and "어떤 습관을" in page.inner_text(".ob h1"),
                  page.inner_text(".ob h1"))

            # ---------- 새 습관 2단계 (기기 안 설계) ----------
            page.fill("#obGoal", "매일 5,000원 저축하기")
            page.click('[data-action="obDesign"]')
            page.wait_for_selector("#fAct1")
            page.wait_for_timeout(250)
            shot("01-step2")

            step2_text = page.inner_text(".ob")
            layout = page.evaluate("""() => {
              const ob = document.querySelector('.ob');
              const head = document.querySelector('.stage-card .stage-head');
              const badge = head.querySelector('.stage-lv');
              const hint = head.querySelector('.stage-hint');
              const inputs = Array.from(head.querySelectorAll('input')).length;
              const br = badge.getBoundingClientRect(), hr = hint ? hint.getBoundingClientRect() : null;
              const phs = ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => {
                const el = document.querySelector(s);
                return el ? (el.getAttribute('placeholder') || '') : null;
              });
              const box = (el) => { const r = el.getBoundingClientRect(); return {left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), bottom: Math.round(r.bottom)}; };
              return {
                h1Count: document.querySelectorAll('.ob h1').length,
                firstIsLead: !!(ob && ob.firstElementChild === ob.querySelector('.lead')),
                questWord: ob.innerText.indexOf('퀘스트') >= 0,
                headText: head.innerText,
                headInputs: inputs,
                fsizeCount: document.querySelectorAll('#fSize1, #fSize2, .stage-size').length,
                badgeLeft: Math.round(br.left), hintRight: hr ? Math.round(hr.right) : null,
                card: box(document.querySelector('.stage-card')),
                overlayScrollW: document.querySelector('.ob-overlay').scrollWidth,
                overlayClientW: document.querySelector('.ob-overlay').clientWidth,
                scrollTop: Math.round(document.querySelector('.ob-overlay').scrollTop),
                stepsBottom: Math.round(document.querySelector('.ob-steps').getBoundingClientRect().bottom),
                leadTop: Math.round(document.querySelector('.ob .lead').getBoundingClientRect().top),
                vw: window.innerWidth,
                phs,
                vals: ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => document.querySelector(s).value),
                act: document.querySelector('#fAct1') ? document.querySelector('#fAct1').value : null,
                rewardLabel: (document.querySelector('.stage-reward .sc-k') || {}).textContent || '',
                rewardIcon: ((document.querySelector('.stage-reward .sc-k') || {}).textContent || '').indexOf('🎁') >= 0,
                inputsCount: document.querySelectorAll('.stage-card input').length,
                fields: ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => !!document.querySelector(s)),
              };
            }""")
            report["viewports"][tag] = {"step2": layout}
            check(f"{tag}: 2단계 큰 제목 없음 · 안내 두 줄이 맨 위 (v20261218-35)",
                  layout["h1Count"] == 0 and layout["firstIsLead"] and "작은 성공들로 스스로에게 증명해보세요." in step2_text and
                  "언제 · 어디서 · 어떤 행동" in step2_text, str(layout))
            check(f"{tag}: 2단계 화면에 '퀘스트' 문구 없음", not layout["questWord"] and "퀘스트" not in step2_text)
            check(f"{tag}: 머리줄은 '1단계' 배지와 '2분 안에 끝나는 크기'만 · 입력칸 없음",
                  squash(layout["headText"]) == "1단계2분안에끝나는크기" and layout["headInputs"] == 0 and layout["fsizeCount"] == 0,
                  f"{layout['headText']} / inputs {layout['headInputs']} / fsize {layout['fsizeCount']}")
            check(f"{tag}: 머리줄 배지는 왼쪽·안내는 오른쪽",
                  layout["badgeLeft"] < layout["card"]["left"] + 40 and layout["hintRight"] is not None and
                  layout["hintRight"] > layout["card"]["right"] - 40,
                  f"badge {layout['badgeLeft']} hintR {layout['hintRight']} card {layout['card']}")
            check(f"{tag}: 언제·어디서·행동·보상 입력칸 4개 모두 빈칸으로 시작 (v20261218-37)",
                  all(layout["fields"]) and layout["vals"] == ["", "", "", ""], str(layout["vals"]))
            check(f"{tag}: 흐린 placeholder 예시 — 언제·어디서·보상은 고정 가이드 문구, 행동은 추천 행동 (v20261219-41)",
                  layout["phs"] == ["매일 하는 습관(일) 뒤", "한 공간 한 가지 일만", "하루 1,000원 저축하기", "자신을 위한 즉시적인 보상"], str(layout["phs"]))
            check(f"{tag}: 입력칸은 4개만 (언제·어디서·행동·보상) · 보상 라벨·아이콘 유지",
                  layout["inputsCount"] == 4 and layout["rewardIcon"] and "보상" in layout["rewardLabel"],
                  f"{layout['inputsCount']} / {layout['rewardLabel']}")
            check(f"{tag}: 저축 1단계 추천 행동은 placeholder로 (값은 빈칸)", layout["act"] == "" and layout["phs"][2] == "하루 1,000원 저축하기", str(layout["act"]))
            # 빈 채로 다음 → 흐린 예시를 참고해 직접 적으라는 안내
            page.click('[data-action="obNext"]')
            page.wait_for_timeout(200)
            empty_toast = page.inner_text("#toast")
            check(f"{tag}: 빈 채 다음 → 흐린 예시를 참고해 직접 적으라는 안내 (v20261218-37)",
                  "흐린 예시를 참고해 1단계의 언제·어디서 칸에 직접 적어 주세요" in empty_toast and squash(page.inner_text(".ob-step-meta")) == "2/3", empty_toast)
            check(f"{tag}: 2단계 진입 직후 맨 위부터 보임 (안내 두 줄이 진행 바 아래·가림 없음)",
                  layout["scrollTop"] == 0 and layout["leadTop"] >= layout["stepsBottom"] - 1,
                  f"scrollTop {layout['scrollTop']} / lead {layout['leadTop']} / stepsB {layout['stepsBottom']}")
            check(f"{tag}: 가로 넘침 없음", layout["overlayScrollW"] <= layout["overlayClientW"] + 1, f"{layout['overlayScrollW']} > {layout['overlayClientW']}")

            # 행동 칸의 숫자를 바꿔 적으면 amount·label이 따라온다
            page.fill("#fWhen1", "아침 커피 마신 직후")
            page.fill("#fWhere1", "주방 식탁에서")
            page.fill("#fAct1", "하루 2,000원 저축하기")
            page.click('[data-action="obNext"]')
            page.wait_for_selector("#fGoal")
            page.wait_for_timeout(200)
            title_new = page.evaluate(TITLE_JS)
            report["viewports"][tag]["step3_title"] = title_new
            shot("01b-step3")
            check(f"{tag}: 3단계 제목 '환경과 최종 목표를 정해요' 한 줄 · 가로 넘침 없음 (v20261218-37)",
                  bool(title_new) and title_new["lines"] == 1 and
                  title_new["height"] <= title_new["lineHeight"] + 2 and
                  title_new["right"] <= title_new["vw"] - 8 and title_new["scrollW"] <= title_new["vw"] + 1,
                  str(title_new))
            page.click('[data-action="obSave"]')
            page.wait_for_selector(".today-card")
            page.wait_for_timeout(350)

            saved = page.evaluate("""() => {
              const h = window.TM.active();
              return { levels: h.levels.map(l => ({level: l.level, amount: l.amount, label: l.label, minutes: l.minutes, action: l.action, locked: !!l.locked})),
                       min: h.minSuccess, toast: (document.getElementById('toast') || {}).textContent || '',
                       mission: (document.querySelector('.today-mission-box .today-action') || {}).textContent || '',
                       ladder: Array.from(document.querySelectorAll('.ladder-labels span')).map(e => e.textContent.trim()) };
            }""")
            report["viewports"][tag]["saved"] = saved
            l0 = saved["levels"][0]
            check(f"{tag}: 행동 칸 '하루 2,000원 저축하기' → amount 2000 · label 2,000원",
                  l0["action"] == "하루 2,000원 저축하기" and l0["amount"] == 2000 and l0["label"] == "2,000원",
                  str(l0))
            check(f"{tag}: 최소 성공 기준도 바뀐 1단계 행동으로 저장", saved["min"] == "하루 2,000원 저축하기", saved["min"])
            check(f"{tag}: 오늘 카드 미션 문구·진행 바 첫 칸이 2,000원",
                  saved["mission"] == "하루 2,000원 저축하기" and saved["ladder"][0] == "2,000원",
                  f"{saved['mission']} / {saved['ladder']}")
            check(f"{tag}: 2~5단계는 잠김 유지 + 추천 문구의 숫자도 각각 유지",
                  [x["locked"] for x in saved["levels"]] == [False, True, True, True, True] and
                  all(x["amount"] > 0 and x["label"] for x in saved["levels"]) and
                  [x["label"] for x in saved["levels"][1:]] == ["2,000원", "3,000원", "4,000원", "5,000원"],
                  str([(x["amount"], x["label"], x["locked"]) for x in saved["levels"]]))
            today_body = page.inner_text("#view-today")
            check(f"{tag}: 오늘·설정 화면에 '퀘스트' 문구 없음", "퀘스트" not in today_body)
            shot("02-today")

            # 새로고침 뒤에도 행동 문구 기준 크기 유지
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".today-card", timeout=15000)
            page.wait_for_timeout(300)
            after_reload = page.evaluate("() => { const l = window.TM.active().levels[0]; return { amount: l.amount, label: l.label }; }")
            check(f"{tag}: 새로고침 뒤에도 amount 2000 · label 2,000원", after_reload["amount"] == 2000 and after_reload["label"] == "2,000원", str(after_reload))

            # ---------- 수정 2단계 ----------
            page.click("#view-today .quest-edit")
            page.wait_for_selector("#obGoal")
            edit_body = page.inner_text(".ob-overlay")
            check(f"{tag}: 수정 1단계에도 '퀘스트' 없음", "퀘스트" not in edit_body)
            page.click('[data-action="obNext"]')
            page.wait_for_selector("#fAct1")
            page.wait_for_timeout(200)
            edit2 = page.evaluate("""() => {
              const ob = document.querySelector('.ob');
              return {
                h1: document.querySelectorAll('.ob h1').length,
                text: ob.innerText,
                phs: ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => (document.querySelector(s).getAttribute('placeholder') || '')),
                vals: ['#fWhen1', '#fWhere1', '#fAct1', '#fReward1'].map(s => document.querySelector(s).value),
                fsize: document.querySelectorAll('#fSize1, .stage-size').length,
                head: document.querySelector('.stage-card .stage-head').innerText,
                act: document.querySelector('#fAct1').value,
                when: document.querySelector('#fWhen1').value,
                where: document.querySelector('#fWhere1').value,
                reward: document.querySelector('#fReward1').value,
              };
            }""")
            shot("03-edit-step2")
            check(f"{tag}: 수정 2단계 제목·'퀘스트 코스' 문구 없음",
                  edit2["h1"] == 0 and "퀘스트" not in edit2["text"] and "코스를 수정" not in edit2["text"], edit2["text"][:120])
            check(f"{tag}: 수정 2단계 숫자 입력칸 없음 · 저장된 값 채워짐 · placeholder 예시 유지 (v20261218-37 · 고정 가이드 v20261219-41)",
                  edit2["fsize"] == 0 and squash(edit2["head"]) == "1단계2분안에끝나는크기" and
                  edit2["vals"] == ["아침 커피 마신 직후", "주방 식탁에서", "하루 2,000원 저축하기", ""] and
                  edit2["phs"] == ["매일 하는 습관(일) 뒤", "한 공간 한 가지 일만", "하루 1,000원 저축하기", "자신을 위한 즉시적인 보상"],
                  f"{edit2['fsize']} / {edit2['vals']} / {edit2['phs']} / {edit2['head']}")
            check(f"{tag}: 수정 2단계에 기존 값 유지", edit2["when"] == "아침 커피 마신 직후" and edit2["where"] == "주방 식탁에서" and
                  edit2["act"] == "하루 2,000원 저축하기" and edit2["reward"] == "",
                  f"{edit2['when']} / {edit2['where']} / {edit2['act']} / {edit2['reward']!r}")

            page.fill("#fAct1", "하루 2,500원 저축하기")
            page.click('[data-action="obNext"]')
            page.wait_for_selector("#fGoal")
            page.wait_for_timeout(200)
            title_edit = page.evaluate(TITLE_JS)
            report["viewports"][tag]["edit_step3_title"] = title_edit
            check(f"{tag}: 수정 3단계 제목도 한 줄 (v20261218-37)",
                  bool(title_edit) and title_edit["lines"] == 1 and
                  title_edit["height"] <= title_edit["lineHeight"] + 2 and
                  title_edit["right"] <= title_edit["vw"] - 8, str(title_edit))
            page.click('[data-action="obSave"]')
            page.wait_for_selector(".today-card")
            page.wait_for_timeout(300)
            edited = page.evaluate("() => { const l = window.TM.active().levels[0]; return { amount: l.amount, label: l.label, act: l.action }; }")
            check(f"{tag}: 수정에서 행동 숫자를 2,500원으로 바꾸면 amount 2500 · label 2,500원",
                  edited["amount"] == 2500 and edited["label"] == "2,500원" and edited["act"] == "하루 2,500원 저축하기", str(edited))

            # ---------- 단계 올리기 시트 ('2단계를 정해요') ----------
            page.evaluate(SEED_30)
            page.wait_for_selector(".today-card", timeout=15000)
            page.wait_for_timeout(500)
            check(f"{tag}: 30일 실천 후 '새로운 잎이 자랐어요!' 상향 제안 카드",
                  page.locator(".banner.banner-up").count() == 1 and "🌱 새로운 잎이 자랐어요!" in page.inner_text(".banner") and
                  "하루 2,500원 저축하기를" in page.inner_text(".banner") and "일 동안 실천했어요." in page.inner_text(".banner") and
                  "이제 하루 2,000원 저축하기에 도전해 볼까요?" in page.inner_text(".banner") and
                  "성장하는 속도는 내가 결정해요." in page.inner_text(".banner"),
                  page.inner_text(".banner") if page.locator(".banner").count() else "")
            page.click('[data-action="acceptSuggestion"]')
            page.wait_for_selector(".sheet h3")
            page.wait_for_timeout(250)
            sheet = page.evaluate("""() => {
              const sh = document.querySelector('.sheet');
              return {
                h3: (sh.querySelector('h3') || {}).textContent || '',
                text: sh.innerText,
                phs: ['#lvWhen', '#lvWhere', '#lvAction', '#lvReward'].map(s => { const el = document.querySelector(s); return el ? (el.getAttribute('placeholder') || '') : null; }),
                act: (document.querySelector('#lvAction') || {}).value || '',
                when: (document.querySelector('#lvWhen') || {}).value || '',
                where: (document.querySelector('#lvWhere') || {}).value || '',
              };
            }""")
            shot("04-level-sheet")
            check(f"{tag}: 단계 올리기 시트 제목 '2단계를 정해요' · '퀘스트' 문구 없음",
                  sheet["h3"] == "2단계를 정해요" and "퀘스트" not in sheet["text"], f"{sheet['h3']} / {sheet['text'][:120]}")
            check(f"{tag}: 시트 입력칸 placeholder 예시 유지 — 고정 가이드 + 해당 단계 추천 행동 (v20261219-41)",
                  sheet["phs"] == ["매일 하는 습관(일) 뒤", "한 공간 한 가지 일만", "하루 2,000원 저축하기", "자신을 위한 즉시적인 보상"], str(sheet["phs"]))
            check(f"{tag}: 시트에 이전 단계 언제·어디서와 추천 행동 채워짐",
                  sheet["when"] == "아침 커피 마신 직후" and sheet["where"] == "주방 식탁에서" and "2,000원" in sheet["act"],
                  f"{sheet['when']} / {sheet['where']} / {sheet['act']}")
            page.fill("#lvAction", "하루 4,500원 저축하기")
            page.click('[data-action="saveLevelSetup"]')
            page.wait_for_selector(".sheet", state="detached")
            page.wait_for_timeout(400)
            raised = page.evaluate("""() => {
              const h = window.TM.active(); const l = h.levels[1];
              return { current: h.currentLevel, amount: l.amount, label: l.label, act: l.action,
                       toast: (document.getElementById('toast') || {}).textContent || '',
                       ladder: Array.from(document.querySelectorAll('.ladder-labels span')).map(e => e.textContent.trim()) };
            }""")
            check(f"{tag}: 시트에서 행동을 '하루 4,500원 저축하기'로 바꾸면 2단계 amount 4500 · label 4,500원",
                  raised["current"] == 2 and raised["amount"] == 4500 and raised["label"] == "4,500원" and raised["act"] == "하루 4,500원 저축하기", str(raised))
            check(f"{tag}: 토스트에 '2단계를 정했어요' · 진행 바 2단계 칸 4,500원",
                  "2단계를 정했어요" in raised["toast"] and "퀘스트" not in raised["toast"] and raised["ladder"][1] == "4,500원",
                  f"{raised['toast']} / {raised['ladder']}")

            # ---------- 단위별 숫자 읽기 (store.actionAmount) ----------
            if w == 390:
                units = page.evaluate("""() => {
                  const A = (a, u, f = 5) => window.TM.actionAmount(a, u, f);
                  return {
                    won_comma: A('하루 2,000원 저축하기', '원'),
                    won_man: A('하루 1만원 저축하기', '원'),
                    won_man_decimal: A('하루 1.5만원 저축하기', '원'),
                    won_cheon: A('하루 2천원 저축하기', '원'),
                    min: A('7분 걷기', '분'),
                    min_hour: A('영어 음원 틀고 1시간 따라 말하기', '분'),
                    min_hour_min: A('영어 음원 틀고 1시간 30분 따라 말하기', '분'),
                    page: A('책 펼쳐 12쪽 읽기', '페이지'),
                    glass: A('물 3잔 마시기', '잔'),
                    ea: A('보이는 물건 4개 제자리에 두기', '개'),
                    fallback: A('숫자 없는 행동', '분', 5),
                  };
                }""")
                report["units"] = units
                expect_units = {"won_comma": 2000, "won_man": 10000, "won_man_decimal": 15000, "won_cheon": 2000,
                                "min": 7, "min_hour": 60, "min_hour_min": 90, "page": 12, "glass": 3, "ea": 4, "fallback": 5}
                check("단위별 행동 문구 숫자 읽기 (원·만원·천원·분·시간·쪽·잔·개·숫자 없음)",
                      units == expect_units, str(units))
                # 기상은 행동 문구 숫자(10분 등)와 무관하게 기존 크기 유지
                wake = page.evaluate("""() => { const d = window.TM.design('매일 오전 6시에 일찍 일어나기'); return d.levels.map(l => l.label); }""")
                check("기상 유형은 기존 단계 크기(2·5·10·20·30분) 유지", wake == ["2분", "5분", "10분", "20분", "30분"], str(wake))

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
    report["summary"] = {"passed": passed, "total": len(checks)}
    (ROOT / "qa" / "step2-cleanup.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{passed}/{len(checks)} passed")
    raise SystemExit(0 if passed == len(checks) else 1)


if __name__ == "__main__":
    main()
