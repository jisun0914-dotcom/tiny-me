"""아침나무 v20261226-51 로컬 QA — 홈 화면 위젯 앱 브리지 + 2단계 빈칸 → placeholder 자동 적용.

확인 항목
1. 일반 브라우저(window.HabitTreeNative 없음): 앱은 그대로 동작하고 브리지는 아무 일도 하지 않는다.
2. 온보딩 2단계: 언제·어디서·행동·보상 칸을 모두 비운 채 다음 → 각 칸의 placeholder 값이 그대로 저장된다.
3. 수정 2단계: 칸을 비우고 다음·저장 → placeholder 값으로 저장된다.
4. window.HabitTreeNative 목:
   - 앱 시작 시 consumePendingCheckin()으로 받은 오늘 날짜가 실제 완료 기록이 되어 성공 N일째·나무 단계가 맞춰진다.
   - render 마다 syncState(json)가 불리고 payload(title·identity·day·goalDays 66·successDays·stage·stageName·flowerCount·fruitCount·flowerTotal·fruitTotal·nextMilestone·completedToday·todayStatus·missedToday·missReason·accentHex·date)가 맞다.
   - 이미 완료된 날짜를 다시 받으면 중복으로 세지 않는다.
5. '오늘은 못 했어요'(missed) 상태 (v20261226-49):
   - 앱에서 '아쉽게 못 했어요'→이유를 고르면 sync payload todayStatus='missed' · completedToday=false · missedToday=true · missReason.
   - 이미 missed 로 남긴 날은 위젯의 늦은 완료(pending)가 덮어쓰지 않는다.
   - 오늘 기록이 없으면 todayStatus='none'.
6. 위젯 상단 정체성 문구 (v20261226-49):
   - sync payload identity = h.identity 정리본(앞뒤 따옴표·중복 공백 제거)이고 title 도 identity 와 같은 값(v1.3 앱 호환).
   - identity 가 비어 있으면 title 은 짧은 습관 제목(h.title).
"""
import functools
import http.server
import json
import pathlib
import socketserver
import threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261226-51"
WHEN_HINT = "매일 하는 습관(일) 뒤"
WHERE_HINT = "한 공간 한 가지 일만"
REWARD_HINT = "자신을 위한 즉시적인 보상"
ACTION_HINT = "영어 음원 틀고 2분 따라 말하기"

results = []


def check(name, ok, detail=""):
    results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f" :: {detail}"))


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


NATIVE_MOCK = """
window.__nativeCalls = { sync: [], consumed: 0 };
window.HabitTreeNative = {
  syncState: function (json) { try { window.__nativeCalls.sync.push(JSON.parse(json)); } catch (e) { window.__nativeCalls.sync.push({bad: String(json)}); } },
  consumePendingCheckin: function () {
    window.__nativeCalls.consumed += 1;
    var v = sessionStorage.getItem('__pending') || '';
    sessionStorage.removeItem('__pending');
    return v;
  }
};
"""


def route_offline(page):
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(status=503, content_type="application/json", body='{"ok":false}'))


def main():
    srv, port = serve()
    base = f"http://127.0.0.1:{port}/?v={VERSION}"
    errs, perrs = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])

        # ---------- 1) 일반 브라우저: 온보딩 2단계 빈칸 → placeholder 저장 ----------
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        route_offline(page)
        page.on("pageerror", lambda e: perrs.append(str(e)))
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_selector("#obGoal", timeout=15000)
        check("일반 브라우저: HabitTreeNative 없음 · TM_NATIVE 정의됨",
              page.evaluate("() => !window.HabitTreeNative && !!(window.TM_NATIVE && window.TM_NATIVE.sync)"))
        page.fill("#obGoal", "매일 아침 6시 영어 공부 1시간")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fAct1", timeout=15000)
        phs = page.evaluate("() => ['#fWhen1','#fWhere1','#fAct1','#fReward1'].map(s => document.querySelector(s).getAttribute('placeholder'))")
        check("온보딩 2단계: 4개 칸 빈칸 · placeholder 그대로 유지 (v20261219-41)",
              page.input_value("#fWhen1") == "" and page.input_value("#fWhere1") == "" and
              page.input_value("#fAct1") == "" and page.input_value("#fReward1") == "" and
              phs == [WHEN_HINT, WHERE_HINT, ACTION_HINT, REWARD_HINT], str(phs))
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal", timeout=8000)
        page.wait_for_timeout(150)
        check("온보딩 2단계: 모두 빈칸으로 다음 → 안내 토스트 없이 3/3 진행",
              page.locator("#fGoal").count() == 1 and (page.inner_text("#toast") or "").strip() == "",
              page.inner_text("#toast"))
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card", timeout=8000)
        lv1 = page.evaluate("() => { const h = window.TM.active(); const l = h.levels[0]; return {when:l.when, where:l.where, action:l.action, reward:l.reward, min:h.minSuccess, amt:l.amount}; }")
        check("온보딩 저장: 빈칸 4개가 placeholder 문구로 채워져 저장됨",
              lv1["when"] == WHEN_HINT and lv1["where"] == WHERE_HINT and lv1["action"] == ACTION_HINT and lv1["reward"] == REWARD_HINT and lv1["min"] == ACTION_HINT,
              json.dumps(lv1, ensure_ascii=False))
        txt = page.inner_text(".today-card")
        check("오늘 카드에 저장된 1단계 행동·언제·어디서 표시", ACTION_HINT in txt and WHEN_HINT in txt and WHERE_HINT in txt, txt[:200])
        check("일반 브라우저: sync 는 HabitTreeNative 없이도 오류 없음",
              page.evaluate("() => { window.TM_NATIVE.sync(); return true; }"))

        # ---------- 2) 수정 2단계: 칸 비우고 다음·저장 → placeholder ----------
        page.click('.quest-edit')
        page.wait_for_selector("#obGoal", timeout=8000)
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fAct1", timeout=8000)
        page.fill("#fWhen1", "   ")
        page.fill("#fWhere1", "")
        page.fill("#fAct1", "")
        page.fill("#fReward1", "")
        page.click('[data-action="obNext"]')
        page.wait_for_selector("#fGoal", timeout=8000)
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card", timeout=8000)
        lv1e = page.evaluate("() => { const l = window.TM.active().levels[0]; return {when:l.when, where:l.where, action:l.action, reward:l.reward}; }")
        check("수정 2단계: 비운 칸 → placeholder 값으로 저장",
              lv1e["when"] == WHEN_HINT and lv1e["where"] == WHERE_HINT and lv1e["action"] == ACTION_HINT and lv1e["reward"] == REWARD_HINT,
              json.dumps(lv1e, ensure_ascii=False))
        ctx.close()

        # ---------- 3) 안드로이드 위젯 브리지 목 ----------
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(NATIVE_MOCK)
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        route_offline(page)
        page.on("pageerror", lambda e: perrs.append(str(e)))
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_selector("#obGoal", timeout=15000)
        today = page.evaluate("() => window.TM.dkey(window.TM.today())")
        # 습관 1개 + 과거 성공 2일을 심는다 (빈 상태에서 위젯 완료가 소비되지 않는지도 확인)
        page.evaluate("""(today) => {
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
            evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
            donations: {items: []}, archive: [], createdAt: key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 6)) };
          const d = window.TM.design('매일 아침 6시 영어 공부 1시간');
          d.id = 'h1'; d.theme = 'sage'; d.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 6));
          d.logs = {};
          for (const back of [3, 2]) {
            const k = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - back));
            d.logs[k] = {status: 'done', met: true, minutes: 2, level: 1};
          }
          s.habits.push(d); s.activeId = d.id;
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", today)
        # 위젯에서 먼저 오늘 완료를 눌렀다 치고, pendingCheckinDate=today 로 앱을 연다
        page.evaluate("(t) => { sessionStorage.setItem('__pending', t); }", today)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(300)
        after = page.evaluate("""() => {
          const h = window.TM.active();
          const m = window.TM.metrics(h);
          const calls = window.__nativeCalls;
          return { successDays: m.successDays, stage: window.TM.stageIndex(m.successDays),
                   todayDone: window.TM.isSuccess(window.TM.logOf(h.id, window.TM.dkey(window.TM.today()))),
                   consumed: calls.consumed, last: calls.sync[calls.sync.length - 1] || null,
                   label: document.querySelector('.date-label').textContent };
        }""")
        last = after["last"] or {}
        check("위젯 완료(pending) → 앱 시작 시 오늘 완료로 기록 · 성공 3일째 · 어린나무(단계 2 · 66일 완성형)",
              after["successDays"] == 3 and after["stage"] == 2 and after["todayDone"] and after["label"] == "성공 3일째",
              json.dumps(after, ensure_ascii=False))
        check("syncState payload: title·identity·day·goalDays·successDays·stage·stageName·flowerCount·fruitCount·flowerTotal·fruitTotal·nextMilestone·completedToday·todayStatus·accentHex·date",
              last.get("title") == "나는 매일 영어를 공부하는 사람이다" and last.get("identity") == "나는 매일 영어를 공부하는 사람이다" and last.get("successDays") == 3 and last.get("day") == 3 and
              last.get("goalDays") == 66 and last.get("stage") == 2 and
              last.get("completedToday") is True and last.get("todayStatus") == "done" and
              last.get("missedToday") is False and last.get("missReason") == "" and
              last.get("accentHex") == "#3E6B45" and last.get("date") == today and
              last.get("habitType") == "english" and last.get("stageName") == "어린나무" and
              last.get("flowerCount") == 0 and last.get("fruitCount") == 0 and
              last.get("flowerTotal") == 0 and last.get("fruitTotal") == 0 and last.get("nextMilestone") == "내일은 큰 나무!",
              json.dumps(last, ensure_ascii=False))
        check("위젯 완료는 한 번만 소비됨", after["consumed"] == 1, after["consumed"])

        # ---------- 6) 위젯 상단 정체성 문구 (v20261226-49) ----------
        ident = page.evaluate("""() => {
          const h = window.TM.active();
          const keep = h.identity;
          h.identity = '  \u201C 나는   매일 아침 일찍 일어나는 사람이다 \u201D  ';
          window.TM_NATIVE.sync();
          const calls = window.__nativeCalls.sync;
          const quoted = calls[calls.length - 1];
          h.identity = '';
          window.TM_NATIVE.sync();
          const fallback = calls[calls.length - 1];
          h.identity = keep;
          window.TM_NATIVE.sync();
          return { quoted, fallback, restored: calls[calls.length - 1] };
        }""")
        q1 = ident["quoted"] or {}
        check("정체성 문구 정리: 앞뒤 따옴표·중복 공백 제거 → identity·title 모두 '나는 매일 아침 일찍 일어나는 사람이다'(따옴표 없음)",
              q1.get("identity") == "나는 매일 아침 일찍 일어나는 사람이다" and q1.get("title") == "나는 매일 아침 일찍 일어나는 사람이다",
              json.dumps(q1, ensure_ascii=False))
        fb = ident["fallback"] or {}
        check("정체성이 비면 identity='' · title 은 짧은 습관 제목('아침 6시 영어 공부 1시간') → v1.4 앱은 title 로 대체",
              fb.get("identity") == "" and fb.get("title") == "아침 6시 영어 공부 1시간",
              json.dumps(fb, ensure_ascii=False))
        rs = ident["restored"] or {}
        check("정체성 복원 후 sync → identity·title 다시 '나는 매일 영어를 공부하는 사람이다'",
              rs.get("identity") == "나는 매일 영어를 공부하는 사람이다" and rs.get("title") == "나는 매일 영어를 공부하는 사람이다",
              json.dumps(rs, ensure_ascii=False))

        # 위젯에서 여러 날을 누른 채 앱을 열지 않았다면 쉼표로 이어진 날짜를 모두 반영한다
        page.evaluate("""() => {
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          const yday = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1));
          const d2 = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 4));
          sessionStorage.setItem('__pending', yday + ',' + d2 + ',' + yday);
        }""")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(200)
        multi = page.evaluate("() => { const h = window.TM.active(); const m = window.TM.metrics(h); return { successDays: m.successDays, last: window.__nativeCalls.sync[window.__nativeCalls.sync.length-1] }; }")
        check("위젯 완료 여러 날(쉼표) → 중복 없이 모두 반영 · 성공 5일째 · 큰 나무(큰 나무 단계 3 · 꽃 0)",
              multi["successDays"] == 5 and multi["last"]["successDays"] == 5 and multi["last"]["day"] == 5 and
              multi["last"]["stage"] == 3 and multi["last"]["stageName"] == "큰 나무" and
              multi["last"]["flowerCount"] == 0 and multi["last"]["fruitCount"] == 0 and
              multi["last"]["flowerTotal"] == 0 and multi["last"]["fruitTotal"] == 0 and
              multi["last"]["nextMilestone"] == "내일은 큰 나무가 더 자라요!",
              json.dumps(multi, ensure_ascii=False))

        # 이틀 더 반영해 7일째 — 꽃이 피는 나무(단계 4), 꽃 1송이
        page.evaluate("""() => {
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          const back5 = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 5));
          const back6 = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 6));
          sessionStorage.setItem('__pending', back5 + ',' + back6);
        }""")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(200)
        week = page.evaluate("() => { const h = window.TM.active(); const m = window.TM.metrics(h); return { successDays: m.successDays, last: window.__nativeCalls.sync[window.__nativeCalls.sync.length-1] }; }")
        check("위젯 완료 이틀 더 → 성공 7일째 · 꽃나무(단계 4) · 꽃 1송이 · 다음 '내일은 꽃 2송이째!'",
              week["successDays"] == 7 and week["last"]["day"] == 7 and week["last"]["stage"] == 4 and
              week["last"]["stageName"] == "꽃나무" and week["last"]["flowerCount"] == 1 and
              week["last"]["flowerTotal"] == 1 and week["last"]["fruitCount"] == 0 and week["last"]["fruitTotal"] == 0 and
              week["last"]["nextMilestone"] == "내일은 꽃 2송이째!",
              json.dumps(week, ensure_ascii=False))

        # 이미 완료된 날짜를 다시 받아도 중복으로 세지 않는다
        page.evaluate("(t) => { sessionStorage.setItem('__pending', t); }", today)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(200)
        again = page.evaluate("() => { const h = window.TM.active(); const m = window.TM.metrics(h); return { successDays: m.successDays, calls: window.__nativeCalls.sync.length, last: window.__nativeCalls.sync[window.__nativeCalls.sync.length-1] }; }")
        check("이미 완료된 날짜 재수신 → 중복 증가 없음 · syncState 계속 호출",
              again["successDays"] == 7 and again["calls"] >= 1 and again["last"]["completedToday"] is True and
              again["last"]["successDays"] == 7 and again["last"]["flowerCount"] == 1,
              json.dumps(again, ensure_ascii=False))

        # ---------- 5) '오늘은 못 했어요'(missed) 상태 → 위젯 버튼 '오늘은 못 했어요' (v20261226-49) ----------
        page.click('[data-action="openHabitRecordSheet"]')
        page.wait_for_selector('[data-action="openRecord"]', timeout=8000)
        page.click('[data-action="openRecord"]')
        page.wait_for_selector('[data-action="pickMissed"]', timeout=8000)
        page.click('[data-action="pickMissed"]')
        page.wait_for_selector('[data-action="pickReason"][data-key="forgot"]', timeout=8000)
        page.click('[data-action="pickReason"][data-key="forgot"]')
        page.wait_for_selector('.solution', timeout=8000)
        page.wait_for_timeout(200)
        missed = page.evaluate("""() => {
          const h = window.TM.active();
          const l = window.TM.logOf(h.id, window.TM.dkey(window.TM.today()));
          const m = window.TM.metrics(h);
          const calls = window.__nativeCalls.sync;
          return { status: l && l.status, reason: l && l.reason, successDays: m.successDays,
                   last: calls[calls.length - 1] || null };
        }""")
        ml = missed["last"] or {}
        check("앱에서 '오늘은 못 했어요'(깜빡했어요.) 기록 → todayStatus=missed · completedToday=false · missedToday=true · missReason · 성공 6일째(오늘 완료 취소)",
              missed["status"] == "missed" and missed["reason"] == "깜빡했어요." and missed["successDays"] == 6 and
              ml.get("todayStatus") == "missed" and ml.get("completedToday") is False and
              ml.get("missedToday") is True and ml.get("missReason") == "깜빡했어요." and
              ml.get("successDays") == 6 and ml.get("date") == today,
              json.dumps(missed, ensure_ascii=False))
        page.keyboard.press("Escape")

        # 이미 missed 로 남긴 날은 위젯의 늦은 완료(pending)가 덮어쓰지 않는다
        page.evaluate("(t) => { sessionStorage.setItem('__pending', t); }", today)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(250)
        kept = page.evaluate("""() => {
          const h = window.TM.active();
          const l = window.TM.logOf(h.id, window.TM.dkey(window.TM.today()));
          const m = window.TM.metrics(h);
          const calls = window.__nativeCalls.sync;
          return { status: l && l.status, reason: l && l.reason, successDays: m.successDays,
                   pending: sessionStorage.getItem('__pending'),
                   last: calls[calls.length - 1] || null };
        }""")
        kl = kept["last"] or {}
        check("이미 '오늘은 못 했어요'인 날 + 위젯 늦은 완료(pending) → 덮어쓰지 않고 missed 유지 · 성공 6일째 그대로",
              kept["status"] == "missed" and kept["reason"] == "깜빡했어요." and kept["successDays"] == 6 and
              kept["pending"] is None and kl.get("todayStatus") == "missed" and
              kl.get("completedToday") is False and kl.get("missedToday") is True and kl.get("successDays") == 6,
              json.dumps(kept, ensure_ascii=False))
        # 습관이 없을 때는 pending 을 소비하지 않는다
        page.evaluate("(t) => { localStorage.removeItem('tinyme.v1'); sessionStorage.setItem('__pending', t); }", today)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#obGoal", timeout=15000)
        page.wait_for_timeout(200)
        empty = page.evaluate("() => { return { consumed: window.__nativeCalls.consumed, pending: sessionStorage.getItem('__pending'), last: window.__nativeCalls.sync[window.__nativeCalls.sync.length-1] }; }")
        check("습관 없는 첫 실행: pending 을 소비하지 않고 보관 · 빈 상태 sync(day 0 · goalDays 66 · todayStatus none)",
              empty["consumed"] == 0 and empty["pending"] == today and empty["last"] is not None and empty["last"]["title"] == "" and empty["last"].get("identity") == "" and empty["last"]["successDays"] == 0 and empty["last"]["day"] == 0 and empty["last"]["goalDays"] == 66 and empty["last"]["stage"] == 0 and empty["last"]["flowerCount"] == 0 and empty["last"]["fruitCount"] == 0 and empty["last"]["flowerTotal"] == 0 and empty["last"]["fruitTotal"] == 0 and empty["last"]["nextMilestone"] == "내일은 새싹!" and empty["last"]["todayStatus"] == "none" and empty["last"]["completedToday"] is False and empty["last"]["missedToday"] is False,
              json.dumps(empty, ensure_ascii=False))
        ctx.close()

        # ---------- 6) 오늘 기록이 없으면 todayStatus='none' (날짜가 바뀐 다음 날) ----------
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(NATIVE_MOCK)
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        route_offline(page)
        page.on("pageerror", lambda e: perrs.append(str(e)))
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_selector("#obGoal", timeout=15000)
        page.evaluate("""() => {
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
            evening: {enabled: true, time: '21:00', plans: {}, notified: {}},
            donations: {items: []}, archive: [], createdAt: key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 6)) };
          const d = window.TM.design('매일 아침 6시 영어 공부 1시간');
          d.id = 'h1'; d.theme = 'sage'; d.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 6));
          d.logs = {};
          d.logs[key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1))] = {status: 'missed', reason: '깜빡했어요.'};
          d.logs[key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 2))] = {status: 'done', met: true, minutes: 2, level: 1};
          s.habits.push(d); s.activeId = d.id;
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(250)
        none = page.evaluate("() => { const calls = window.__nativeCalls.sync; return calls[calls.length - 1] || null; }")
        check("오늘 기록 없음(어제 missed · 그제 done) → todayStatus=none · completedToday=false · missedToday=false · 성공 1일째",
              none is not None and none.get("todayStatus") == "none" and none.get("completedToday") is False and
              none.get("missedToday") is False and none.get("missReason") == "" and none.get("successDays") == 1,
              json.dumps(none, ensure_ascii=False))
        ctx.close()
        b.close()

    srv.shutdown()
    check("pageerror 없음", len(perrs) == 0, perrs[:3])
    passed = sum(1 for r in results if r["ok"])
    print(f"\n{passed}/{len(results)} checks passed")
    out = ROOT / "qa" / "widget_bridge.json"
    out.write_text(json.dumps({"version": VERSION, "passed": passed, "total": len(results), "results": results}, ensure_ascii=False, indent=2))
    print("wrote", out)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
