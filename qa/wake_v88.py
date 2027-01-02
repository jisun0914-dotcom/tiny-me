r"""아침나무 v20270102-88 QA — '이 기기 방문 제외' 토글 제거 · 통계 비밀번호 통과 시 자동 제외

v88 변경:
· 설정 → 방문자 통계 → 비밀번호 3712 → 통계 시트에서 '이 기기 방문 제외' 토글 행(라벨·'제외 중'·스위치·CSS·핸들러)을 제거.
  오늘 방문 · 누적 방문 · 앱 실행(위젯) · 안내 문구 · 새로고침 · 닫기는 그대로.
· 통계 시트는 비밀번호를 통과한 뒤에만 열리므로, 시트를 여는 순간 tinyme.exclude_visit='1' 을 자동 저장.
  이미 플래그가 있는 기기는 계속 모든 abacus hit 를 건너뛴다.
· 다른 화면(v87 요일 칩 · 공휴일에는 끄기 · 알람 · 아침 테이블)은 그대로.

모든 abacus.jasoncameron.dev 요청은 브라우저 안에서 가로챈다(실제 카운터 0):
· A 문맥 — 로컬 모의 응답(route.fulfill)으로 숫자 표시·조회만 검증. 외부로 나간 요청 0.
· B·C 문맥 — route.abort() 로 차단해 자동 제외 후 hit 0건을 검증.

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v88.py [--base URL] [--local]
"""
import argparse
import datetime
import json
import pathlib
import re
import sys
import urllib.request

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73
import wake_v71 as V71
import wake_v85 as V85

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20270102-88"
PREV = "20270101-87"
SHOTS = ROOT / "qa" / "shots" / "wake88"
OUT = ROOT / "qa" / "wake_v88.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
NATIVE_INIT = V73.NATIVE_INIT
CAM_INIT = V71.CAM_INIT


def dts(y, m, d, hh, mm, ss=20):
    return datetime.datetime(y, m, d, hh, mm, ss, tzinfo=KST)


STATS_JS = r"""() => {
  const sh = document.querySelector('#sheetRoot .sheet') || document.querySelector('.sheet');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), h: Math.round(b.height), w: Math.round(b.width) }; };
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const rows = Array.from(document.querySelectorAll('.stat-list li')).map(li => ({
    k: li.querySelector('span') ? norm(li.querySelector('span').textContent) : null,
    v: li.querySelector('b') ? norm(li.querySelector('b').textContent) : null
  }));
  const refBtn = sh ? sh.querySelector('[data-action="refreshVisitorStats"]') : null;
  const closePrimary = sh ? sh.querySelector('.stat-btn.primary[data-action="closeSheet"]') : null;
  const note = sh ? sh.querySelector('.stat-note') : null;
  const list = sh ? sh.querySelector('.stat-list') : null;
  const actions = sh ? sh.querySelector('.stat-actions') : null;
  const sheetTxt = sh ? norm(sh.textContent) : '';
  const bodyTxt = norm(document.body.innerText);
  return {
    sheet: !!sh,
    txt: sheetTxt,
    bodyHasExclude: bodyTxt.includes('이 기기 방문 제외') || bodyTxt.includes('제외 중'),
    h3: sh && sh.querySelector('h3') ? norm(sh.querySelector('h3').textContent) : null,
    kicker: sh && sh.querySelector('.sheet-kicker') ? norm(sh.querySelector('.sheet-kicker').textContent) : null,
    rows: rows,
    today: document.getElementById('stToday') ? norm(document.getElementById('stToday').textContent) : null,
    total: document.getElementById('stTotal') ? norm(document.getElementById('stTotal').textContent) : null,
    install: document.getElementById('stInstall') ? norm(document.getElementById('stInstall').textContent) : null,
    note: note ? norm(note.textContent) : null,
    noteBox: rec(note), listBox: rec(list), actionsBox: rec(actions),
    refreshBtn: refBtn ? norm(refBtn.textContent) : null,
    refreshBox: rec(refBtn),
    closePrimaryTxt: closePrimary ? norm(closePrimary.textContent) : null,
    closePrimaryBox: rec(closePrimary),
    closeXCount: sh ? sh.querySelectorAll('.sheet-close[data-action="closeSheet"]').length : 0,
    excludeEls: document.querySelectorAll('#stExclude, #stExcludeState, .stat-exclude, [aria-label="이 기기 방문 제외"]').length,
    checkboxes: sh ? sh.querySelectorAll('input[type="checkbox"], .switch').length : 0,
    passInput: (() => { const p = document.getElementById('statsPassInput'); return p ? { type: p.type, maxlength: p.maxLength } : null; })(),
    passErr: (() => { const e = document.getElementById('statsPassError'); return e ? { hidden: e.hidden, txt: norm(e.textContent) } : null; })(),
    sheetBox: rec(sh),
    sheetScrollW: sh ? sh.scrollWidth : null,
    sheetClientW: sh ? sh.clientWidth : null,
    sw: document.documentElement.scrollWidth, innerW: innerWidth,
    docH: document.documentElement.scrollHeight, innerH: innerHeight,
    excl: localStorage.getItem('tinyme.exclude_visit'),
    countedTotal: localStorage.getItem('tinyme.counted.total'),
    countedDay: localStorage.getItem('tinyme.counted.day'),
    countedInstall: localStorage.getItem('tinyme.counted.install')
  };
}"""

SETTINGS_JS = r"""() => {
  const ov = document.querySelector('#overlayRoot .page-overlay');
  if (!ov) return null;
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  return {
    txt: norm(ov.textContent),
    version: Array.from(ov.querySelectorAll('.set-row')).map(r => norm(r.textContent)).find(t => t.startsWith('버전')) || null,
    statsBtn: !!ov.querySelector('[data-action="openVisitorStats"]'),
    sw: document.documentElement.scrollWidth
  };
}"""

STEP3_JS = r"""() => {
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const chips = Array.from(document.querySelectorAll('.ob-step3 .alarm-day')).map(c => ({
    t: norm(c.textContent), on: c.classList.contains('is-on')
  }));
  const sum = document.querySelector('.ob-step3 #setAlarmDaysSum');
  const skip = document.getElementById('setSkipHolidays');
  const enabled = document.getElementById('setAlarmEnabled');
  return {
    step3: !!document.querySelector('.ob-step3'),
    sum: sum ? norm(sum.textContent) : null,
    chips: chips,
    skipChecked: skip ? skip.checked : null,
    enabledChecked: enabled ? enabled.checked : null
  };
}"""

TODAY_JS = r"""() => {
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const card = document.getElementById('questCard');
  const main = card ? card.querySelector('.btn-game') : null;
  return {
    hasCard: !!card,
    mainText: main ? norm(main.textContent) : null,
    restToggle: document.querySelectorAll('[data-action="toggleRestDay"], #questCard .rest-toggle').length,
    hasHolidayWord: card ? norm(card.textContent).includes('공휴일') : null,
    sw: document.documentElement.scrollWidth, innerW: innerWidth
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://jisun0914-dotcom.github.io/tiny-me/")
    ap.add_argument("--local", action="store_true", help="로컬 tinyme 폴더를 HTTP로 띄워 검증")
    args = ap.parse_args()
    srv = None
    base_root = args.base
    if args.local:
        srv, base_root = V73.start_local()
    base = base_root.rstrip("/") + "/?v=" + VERSION
    SHOTS.mkdir(parents=True, exist_ok=True)
    results = []
    js_errors = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:3000]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:700]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(220)
        page.screenshot(path=str(SHOTS / name))

    def new_ctx(browser, vw=390, vh=844, tag="", clock=None, abacus="mock", native=True, init_ls=None):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True,
                                  is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        if native:
            ctx.add_init_script(CAM_INIT + NATIVE_INIT)
        if init_ls:
            ctx.add_init_script("(() => { try { %s } catch (e) {} })();" % "; ".join(
                "localStorage.setItem(%s, %s)" % (json.dumps(k), json.dumps(v)) for k, v in init_ls.items()))
        seen = []
        mab = V73.MockAbacus({"visitors-20270102": 56, "visitors-total": 1234, "app-installs-total": 7})
        aborted = []

        def on_req(req):
            if "abacus.jasoncameron.dev" in req.url:
                seen.append(req.url)

        def abort_handler(route):
            if "abacus.jasoncameron.dev" in route.request.url:
                aborted.append(route.request.url)
            route.abort()

        if abacus == "mock":
            ctx.route("**/abacus.jasoncameron.dev/**", mab.handle)
        else:
            ctx.route("**/abacus.jasoncameron.dev/**", abort_handler)
        ctx.on("request", on_req)
        ctx.route(re.compile(r"^https://jisun0914-dotcom\.github\.io/daily-english-reading/(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body="<html></html>"))
        ctx.route(re.compile(r"^https://jisun0914-dotcom\.github\.io/morning-news/(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body="<html></html>"))
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text)
                                      if (m.type == "error" and not m.text.startswith("Failed to load resource")) else None))
        api = V85.MockV85([], [])
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        page.route("**/rest/v1/morning_board_says*", api.handle_board)
        page.route("**/rest/v1/rpc/bump_morning_like*", api.handle_rpc)
        page.route("**/storage/v1/object/morning-photos/**", api.handle_storage)
        page.route("**/storage/v1/object/public/morning-photos/**", api.handle_storage)
        page.clock.install(time=clock or dts(2027, 1, 2, 14, 20))
        return {"ctx": ctx, "page": page, "api": api, "mab": mab, "seen": seen, "aborted": aborted}

    def open_page(c):
        c["page"].goto(base, wait_until="networkidle")

    def onboard(c, check_step3=False):
        page = c["page"]
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(180)
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(150)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(170)
        if check_step3:
            step3 = page.evaluate(STEP3_JS)
        else:
            step3 = None
        page.fill("#obNick", "룩말♡")
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(180)
        page.fill("#fWakePurpose", "따뜻한 물 한 잔")
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(430)
        return step3

    def open_settings(page):
        page.locator('[data-action="openSettings"]').click()
        page.wait_for_timeout(340)

    def open_stats_via_pass(page, code="3712"):
        page.locator('[data-action="openVisitorStats"]').click()
        page.wait_for_timeout(470)
        page.fill("#statsPassInput", code)
        page.locator('[data-action="submitStatsPass"]').click()
        page.wait_for_timeout(800)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ============ V: 버전 · 파일 ============
            html = urllib.request.urlopen(base, timeout=20).read().decode("utf-8", "replace")
            check("V1 버전 20270102-88 — index.html 이 새 버전 스크립트(app.js·data.js·store.js·styles.css·native-bridge)를 가리키고 이전 20270101-87 없음",
                  "20270102-88" in html and "20270101-87" not in html
                  and "./js/app.js?v=20270102-88" in html and "./js/store.js?v=20270102-88" in html
                  and "./styles.css?v=20270102-88" in html and "./js/native-bridge.js?v=20270102-88" in html)
            try:
                sw_txt = urllib.request.urlopen(base_root.rstrip("/") + "/sw.js", timeout=20).read().decode("utf-8", "replace")
                dj = urllib.request.urlopen(base_root.rstrip("/") + "/js/data.js", timeout=20).read().decode("utf-8", "replace")
                mf = urllib.request.urlopen(base_root.rstrip("/") + "/manifest.json", timeout=20).read().decode("utf-8", "replace")
                check("V2 sw.js 캐시 habitgarden-20270102-88 · data.js APP.version 20270102-88 · manifest.json 새 버전",
                      "habitgarden-20270102-88" in sw_txt and PREV not in sw_txt
                      and "version: '20270102-88'" in dj and "20270102-88" in mf and PREV not in mf)
            except Exception as ex:
                check("V2 sw.js·data.js·manifest.json 확인", False, ex)
            try:
                pv = urllib.request.urlopen(base_root.rstrip("/") + "/privacy.html", timeout=20).read().decode("utf-8", "replace")
                check("V3 privacy.html 그대로 배포(200) — 개인정보처리방침 회귀 없음", "개인정보처리방침" in pv and "jisun0914@naver.com" in pv)
            except Exception as ex:
                check("V3 privacy.html 그대로 배포(200)", False, ex)
            try:
                appjs = urllib.request.urlopen(base_root.rstrip("/") + "/js/app.js", timeout=20).read().decode("utf-8", "replace")
                css = urllib.request.urlopen(base_root.rstrip("/") + "/styles.css", timeout=20).read().decode("utf-8", "replace")
                check("V4 소스에서 토글 제거 확인 — app.js 에 '이 기기 방문 제외'·stExclude·setVisitExclude·updateStatsExcludeUI·stat-exclude 없음 / styles.css 에 .stat-exclude 없음 / VISIT_EXCLUDE_KEY 자동 저장 코드 유지",
                      "이 기기 방문 제외" not in appjs and "stExclude" not in appjs and "setVisitExclude" not in appjs
                      and "updateStatsExcludeUI" not in appjs and "stat-exclude" not in appjs and "stat-exclude" not in css
                      and "lsSet(VISIT_EXCLUDE_KEY, '1')" in appjs and "VISIT_EXCLUDE_KEY" in appjs)
            except Exception as ex:
                check("V4 소스 토글 제거 확인", False, ex)

            # ============ A: 새 localStorage · 모의 응답 — 토글 없음 · 자동 제외 · 숫자/레이아웃 ============
            ca = new_ctx(browser, vw=390, vh=844, tag="A:", abacus="mock", clock=dts(2027, 1, 2, 14, 20))
            page = ca["page"]
            ab = ca["mab"]
            open_page(ca)
            step3 = onboard(ca, check_step3=True)
            check("A1 v87 회귀 — 3/4 이름과 기상송을 정해요: 요일 칩 7개(일~토, 기본 월~금) · '공휴일에는 끄기' 기본 ON · 요약 '매주 월, 화, 수, 목, 금'",
                  step3 and step3["step3"] and len(step3["chips"]) == 7
                  and [c["t"] for c in step3["chips"]] == ["일", "월", "화", "수", "목", "금", "토"]
                  and [c["on"] for c in step3["chips"]] == [False, True, True, True, True, True, False]
                  and step3["sum"] == "매주 월, 화, 수, 목, 금" and step3["skipChecked"] is True and step3["enabledChecked"] is True,
                  step3)
            today = page.evaluate(TODAY_JS)
            check("A2 v87 회귀 — 오늘 화면: 기상 인증하기 버튼 하나(공휴일 쉬기 버튼 없음) · 가로 넘침 0",
                  today["hasCard"] and "기상 인증하기" in (today["mainText"] or "") and today["restToggle"] == 0
                  and today["hasHolidayWord"] is False and today["sw"] <= today["innerW"],
                  today)
            first_hits = ab.hit_keys()
            check("A3 새 기기 첫 로드 — abacus hit 는 visitors-total · visitors-20270102(KST) · app-installs-total 각 1회(모의 응답, 외부로 나간 요청 0)",
                  first_hits == ["visitors-total", "visitors-20270102", "app-installs-total"]
                  and all(h["ns"] == "habittree-github-io" for h in ab.hits)
                  and page.evaluate("() => localStorage.getItem('tinyme.exclude_visit')") is None,
                  {"hits": first_hits, "seen": len(ca["seen"])})

            open_settings(page)
            st = page.evaluate(SETTINGS_JS)
            check("A4 설정 화면 — 정보 버전 20270102-88 · 방문자 통계 행 유지 · 데이터/지원 현황 그대로",
                  st and st["version"] == "버전20270102-88" and st["statsBtn"]
                  and "JSON으로 백업하기" in st["txt"] and "모든 기록 지우기" in st["txt"] and "지원 현황" in st["txt"],
                  st)
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(470)
            ps = page.evaluate(STATS_JS)
            check("A5 '방문자 통계' 행 탭 → 4자리 비밀번호 시트(type=password · maxlength=4 · 확인) — 아직 통계·제외 플래그 없음",
                  ps["sheet"] and ps["h3"] == "비밀번호" and ps["passInput"] and ps["passInput"]["type"] == "password"
                  and str(ps["passInput"]["maxlength"]) == "4" and ps["excl"] is None and ps["today"] is None,
                  ps)
            page.fill("#statsPassInput", "0000")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(420)
            pw = page.evaluate(STATS_JS)
            check("A6 틀린 비밀번호(0000) → '비밀번호가 맞지 않아요' · 비밀번호 시트 유지 · exclude_visit 저장 안 함",
                  pw["h3"] == "비밀번호" and pw["passErr"] and pw["passErr"]["hidden"] is False
                  and pw["passErr"]["txt"] == "비밀번호가 맞지 않아요" and pw["excl"] is None and pw["today"] is None,
                  pw)
            page.fill("#statsPassInput", "3712")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(900)
            ss = page.evaluate(STATS_JS)
            okSeat = (
                ss["sheet"] and ss["h3"] == "방문자 통계" and ss["kicker"] == "나만 보는 통계"
                and ss["rows"] == [
                    {"k": "오늘 방문", "v": "56명"}, {"k": "누적 방문", "v": "1,234명"}, {"k": "앱 실행(위젯)", "v": "7명"}]
                and ss["today"] == "56명" and ss["total"] == "1,234명" and ss["install"] == "7명"
                and ss["note"] and "Play 스토어 실제 다운로드 수는 Play Console에서만 정확히 보여요." in ss["note"]
                and ss["refreshBtn"] == "새로고침" and ss["closePrimaryTxt"] == "닫기" and ss["closeXCount"] == 1
            )
            check("A7 3712 통과 → 통계 시트: 오늘 방문 56명 · 누적 방문 1,234명 · 앱 실행(위젯) 7명 · 안내 문구 · 새로고침 · 닫기 정상 표시",
                  okSeat, ss)
            check("A8 통계 시트에 '이 기기 방문 제외' 토글 완전히 없음 — 라벨·'제외 중' 문구 0 · 스위치/체크박스 0 · #stExclude 없음",
                  ss["excludeEls"] == 0 and ss["checkboxes"] == 0
                  and (not ss["bodyHasExclude"]) and "이 기기 방문 제외" not in ss["txt"] and "제외 중" not in ss["txt"],
                  {"excludeEls": ss["excludeEls"], "checkboxes": ss["checkboxes"], "txt": ss["txt"]})
            check("A9 3712 통과 시 자동 제외 — localStorage('tinyme.exclude_visit') === '1' 저장",
                  ss["excl"] == "1", ss["excl"])
            check("A10 통계 조회는 GET 만 — 시트를 열어도 새 hit 없음 · GET 키 오늘/누적/앱 실행 3개",
                  ab.hit_keys() == first_hits
                  and [g["key"] for g in ab.gets] == ["visitors-20270102", "visitors-total", "app-installs-total"],
                  {"hits": ab.hit_keys(), "gets": [g["key"] for g in ab.gets]})
            sb = ss["sheetBox"]
            okLayout = (
                sb and sb["h"] > 150 and sb["top"] >= -1 and sb["bottom"] <= 846
                and ss["listBox"]["top"] < ss["noteBox"]["top"] < ss["actionsBox"]["top"]
                and ss["noteBox"]["bottom"] <= ss["actionsBox"]["top"]
                and ss["actionsBox"]["h"] >= 44 and ss["refreshBox"]["h"] >= 44 and ss["closePrimaryBox"]["h"] >= 44
                and ss["refreshBox"]["right"] <= ss["closePrimaryBox"]["left"] + 1
                and ss["sheetScrollW"] <= ss["sheetClientW"] + 1 and ss["sw"] <= ss["innerW"]
            )
            check("A11 레이아웃 — 목록 → 안내 문구 → 새로고침·닫기 순서 자연스럽고 시트가 390×844 화면 안에 들어옴(가로 넘침 0, 버튼 44px 이상)",
                  okLayout, {"sheet": sb, "list": ss["listBox"], "note": ss["noteBox"], "actions": ss["actionsBox"],
                             "refresh": ss["refreshBox"], "close": ss["closePrimaryBox"]})
            shot(page, "a-stats-sheet-390.png")

            gets_before = len(ab.gets)
            page.locator('.sheet [data-action="refreshVisitorStats"]').click()
            page.wait_for_timeout(750)
            ssr = page.evaluate(STATS_JS)
            check("A12 새로고침 탭 → GET 3개 다시 조회 · 숫자 그대로(56명·1,234명·7명) · 새 hit 0 · 토글 여전히 없음",
                  len(ab.gets) == gets_before + 3 and ssr["today"] == "56명" and ssr["total"] == "1,234명"
                  and ssr["install"] == "7명" and ab.hit_keys() == first_hits and ssr["excludeEls"] == 0,
                  {"gets": [g["key"] for g in ab.gets], "rows": ssr["rows"]})
            page.locator('.sheet .stat-btn.primary[data-action="closeSheet"]').click()
            page.wait_for_timeout(420)
            check("A13 닫기 버튼 → 시트 닫힘", page.locator(".sheet").count() == 0, page.locator(".sheet").count())

            page.evaluate("() => { localStorage.removeItem('tinyme.counted.total'); localStorage.removeItem('tinyme.counted.day'); localStorage.removeItem('tinyme.counted.install'); }")
            seen_before = len(ca["seen"])
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(600)
            after = page.evaluate("() => ({ t: localStorage.getItem('tinyme.counted.total'), d: localStorage.getItem('tinyme.counted.day'), i: localStorage.getItem('tinyme.counted.install'), e: localStorage.getItem('tinyme.exclude_visit') })")
            check("A14 자동 제외 후 새로고침 — abacus 요청 0건(카운트 플래그를 지워도 다시 세지 않음) · counted 플래그도 안 생김 · exclude_visit '1' 유지",
                  len(ca["seen"]) == seen_before and ab.hit_keys() == first_hits and after["t"] is None and after["d"] is None
                  and after["i"] is None and after["e"] == "1",
                  {"new_reqs": ca["seen"][seen_before:], "after": after})

            seen_before2 = len(ca["seen"])
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(500)
            check("A15 한 번 더 새로고침 — 여전히 abacus 요청 0건", len(ca["seen"]) == seen_before2, ca["seen"][seen_before2:])

            open_settings(page)
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(900)
            ss2 = page.evaluate(STATS_JS)
            check("A16 같은 세션에서 다시 열기 — 비밀번호 없이 통계 시트 바로 · 토글 없음 · exclude '1' 유지 · 숫자 정상",
                  ss2["sheet"] and ss2["h3"] == "방문자 통계" and ss2["excludeEls"] == 0 and ss2["excl"] == "1"
                  and ss2["today"] == "56명" and ss2["total"] == "1,234명" and ss2["install"] == "7명",
                  ss2)
            ca["ctx"].close()

            # ============ B: route.abort() — 새 기기에서 3712 로 자동 제외된 뒤 요청 0건 ============
            cb = new_ctx(browser, vw=360, vh=780, tag="B:", abacus="abort", native=False, clock=dts(2027, 1, 2, 14, 25))
            pageb = cb["page"]
            open_page(cb)
            onboard(cb)
            pre = len(cb["aborted"])
            open_settings(pageb)
            pageb.locator('[data-action="openVisitorStats"]').click()
            pageb.wait_for_timeout(470)
            pageb.fill("#statsPassInput", "3712")
            pageb.locator('[data-action="submitStatsPass"]').click()
            pageb.wait_for_timeout(800)
            sb2 = pageb.evaluate(STATS_JS)
            check("B1 route.abort() 문맥 — 3712 통과로 통계 시트 열림 · 토글 없음 · 자동 제외 저장 · 숫자는 조회 실패로 '—' · 레이아웃 유지(360×780)",
                  sb2["sheet"] and sb2["h3"] == "방문자 통계" and sb2["excludeEls"] == 0 and sb2["excl"] == "1"
                  and sb2["rows"] == [{"k": "오늘 방문", "v": "—"}, {"k": "누적 방문", "v": "—"}, {"k": "앱 실행(위젯)", "v": "—"}]
                  and sb2["refreshBtn"] == "새로고침" and sb2["closePrimaryTxt"] == "닫기"
                  and sb2["sheetBox"]["bottom"] <= 780 and sb2["sw"] <= sb2["innerW"],
                  sb2)
            shot(pageb, "b-stats-aborted-360.png")
            pageb.locator('.sheet .stat-btn.primary[data-action="closeSheet"]').click()
            pageb.wait_for_timeout(420)
            pageb.evaluate("() => { localStorage.removeItem('tinyme.counted.total'); localStorage.removeItem('tinyme.counted.day'); localStorage.removeItem('tinyme.counted.install'); }")
            ab_before = len(cb["aborted"])
            pageb.reload(wait_until="networkidle")
            pageb.wait_for_selector("#questCard", timeout=6000)
            pageb.wait_for_timeout(600)
            check("B2 자동 제외 후 새로고침 — route.abort() 로 잡힌 abacus 요청 0건 · exclude_visit '1' 유지 · counted 플래그 없음",
                  len(cb["aborted"]) == ab_before
                  and pageb.evaluate("() => localStorage.getItem('tinyme.exclude_visit')") == "1"
                  and pageb.evaluate("() => localStorage.getItem('tinyme.counted.total')") is None,
                  {"new": cb["aborted"][ab_before:], "pre": pre})
            cb["ctx"].close()

            # ============ C: 기존 exclude_visit='1' 기기 — 계속 모든 hit 건너뜀 + #stats 딥링크 ============
            cc = new_ctx(browser, vw=360, vh=780, tag="C:", abacus="abort", native=False,
                         clock=dts(2027, 1, 2, 14, 30), init_ls={"tinyme.exclude_visit": "1"})
            pagec = cc["page"]
            open_page(cc)
            onboard(cc)
            check("C1 기존 tinyme.exclude_visit='1' 기기 — 첫 로드부터 abacus 요청 0건(모든 hit 건너뜀 유지) · counted 플래그 안 생김",
                  len(cc["aborted"]) == 0
                  and pagec.evaluate("() => localStorage.getItem('tinyme.counted.total')") is None
                  and pagec.evaluate("() => localStorage.getItem('tinyme.counted.day')") is None,
                  cc["aborted"])
            pagec.goto(base + "#stats", wait_until="networkidle")
            pagec.wait_for_timeout(700)
            ds = pagec.evaluate(STATS_JS)
            check("C2 #stats 딥링크 → 비밀번호 시트 자동 열림(해시 정리)",
                  ds["sheet"] and ds["h3"] == "비밀번호" and (pagec.evaluate("() => location.hash") == ""),
                  {"h3": ds["h3"], "hash": pagec.evaluate("() => location.hash")})
            pagec.fill("#statsPassInput", "3712")
            pagec.locator('[data-action="submitStatsPass"]').click()
            pagec.wait_for_timeout(800)
            ds2 = pagec.evaluate(STATS_JS)
            cc_hits = [u for u in cc["aborted"] if "/hit/" in u]
            check("C3 딥링크 경유 3712 통과 → 통계 시트(토글 없음 · exclude '1' 유지 · 숫자 '—') · hit 요청 0건(조회 GET 만 route.abort() 로 차단)",
                  ds2["sheet"] and ds2["h3"] == "방문자 통계" and ds2["excludeEls"] == 0 and ds2["excl"] == "1"
                  and ds2["rows"] == [{"k": "오늘 방문", "v": "—"}, {"k": "누적 방문", "v": "—"}, {"k": "앱 실행(위젯)", "v": "—"}]
                  and len(cc_hits) == 0 and all("/get/" in u for u in cc["aborted"]),
                  {"rows": ds2["rows"], "aborted": cc["aborted"]})
            cc["ctx"].close()

            # ============ H: 콘솔/JS 오류 0 · abacus 외부 유출 0 ============
            check("H1 콘솔/JS 오류 0", len(js_errors) == 0, js_errors[:5])
            handled_a = len(ab.hits) + len(ab.gets) + len(ab.creates) + len(ab.other)
            check("H2 abacus 실제 카운터 요청 0 — A 문맥의 모든 abacus 요청은 로컬 모의 응답(route.fulfill)으로만 처리(외부로 나간 요청 0), B·C 문맥은 route.abort() 로 차단",
                  len(ab.other) == 0 and handled_a == len(ca["seen"]) and len(ab.hits) > 0
                  and len(ca["seen"]) > 0,
                  {"handled": handled_a, "seen": len(ca["seen"]), "other": ab.other[:3]})

            browser.close()
    finally:
        if srv:
            srv.shutdown()

    passed = sum(1 for r in results if r["ok"])
    OUT.write_text(json.dumps({"version": VERSION, "passed": passed, "total": len(results), "results": results},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n%d/%d PASS → %s" % (passed, len(results), OUT))
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
