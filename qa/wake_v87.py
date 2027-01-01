r"""아침나무 v20270101-87 QA — 3/4 토글 이동: 갤럭시 스타일 요일 선택(일~토 원형 칩) + '공휴일에는 끄기' 스위치

v87 변경:
· 오늘 화면: v86의 '공휴일 쉬기' 필 버튼을 완전히 제거(기상 인증하기 버튼 하나만).
· 3/4 이름과 기상송을 정해요: '알람 사용' 바로 아래 → 요약 문구 + 일~토 원형 칩 7개(선택=세이지 채움+흰 글씨,
  미선택=옅은 배경+짙은 글씨, 일요일 미선택=테라코타) + '공휴일에는 끄기' 스위치(기본 ON).
· 요일(0=일~6=토)은 state.alarmDays(기본 월~금) · tinyme.alarm.v1.days · syncAlarmConfig.days 로 전달.
· skipHolidays(기본 ON) · restDays · 공휴일·요일 꺼짐은 isRestDay 로 연속일·5일 연속·66칸 도장판·실행률 분모에서 건너뜀.
· 회귀: v85 온보딩·기상 인증(사진 업로드)·아침카페·설정·서버 공유 폴백.

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v87.py [--base URL] [--local]
"""
import argparse
import copy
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
import wake_v83 as V83
import wake_v85 as V85

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20270101-87"
SHOTS = ROOT / "qa" / "shots" / "wake87"
OUT = ROOT / "qa" / "wake_v87.json"
KST = datetime.timezone(datetime.timedelta(hours=9))

DAY_HOL = "2027-01-01"     # 신정 (금)
DAY_WEEK = "2027-01-04"    # 월요일 (평일)
DAY_V85 = V85.TODAY        # 2026-12-28 (월요일 · 평일)

NATIVE_INIT = V73.NATIVE_INIT
CAM_INIT = V71.CAM_INIT
PUBLIC_BASE = V85.PUBLIC_BASE


def dts(y, m, d, hh, mm, ss=20):
    return datetime.datetime(y, m, d, hh, mm, ss, tzinfo=KST)


REST_JS = r"""(dateKey) => {
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const q = sel => document.querySelector(sel);
  const card = q('#questCard');
  const main = q('#questCard .btn-game');
  const panel = q('#questCard .record-panel');
  let st = null; try { st = JSON.parse(localStorage.getItem('tinyme.v1') || 'null'); } catch (e) {}
  let alarmRaw = null; try { alarmRaw = JSON.parse(localStorage.getItem('tinyme.alarm.v1') || 'null'); } catch (e) {}
  const alarm = [], synced = [];
  (window.__native || []).forEach(x => {
    if (x.fn === 'syncAlarmConfig') { try { alarm.push(JSON.parse(x.arg)); } catch (e) {} }
    if (x.fn === 'syncState') { try { synced.push(JSON.parse(x.arg)); } catch (e) {} }
  });
  const h = st && st.habits && st.habits[0];
  const rect = el => { if (!el) return null; const r = el.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
  const cardTxt = norm(card ? card.textContent : '');
  return {
    hasRestBtn: !!document.querySelector('#questCard .rest-toggle, [data-action="toggleRestDay"]'),
    hasHolidayWord: cardTxt.includes('공휴일'),
    btnText: norm(q('#questCard .rest-toggle') ? q('#questCard .rest-toggle').textContent : ''),
    hasMain: !!main, mainText: norm(main ? main.textContent : ''),
    panelCls: panel ? panel.className : null, panelText: norm(panel ? panel.textContent : ''),
    panelLine: norm((panel && panel.querySelector('.rp-line') ? panel.querySelector('.rp-line').textContent : '')),
    panelSubCount: document.querySelectorAll('#questCard .record-panel .record-sub').length,
    panelLines: panel ? panel.querySelectorAll('.rp-head').length : 0,
    restOn: !!(st && st.restDays && st.restDays[dateKey]),
    restKeys: st && st.restDays ? Object.keys(st.restDays) : [],
    skip: !!(st && st.skipHolidays !== false),
    days: st && Array.isArray(st.alarmDays) ? st.alarmDays : null,
    alarmRaw: alarmRaw,
    isRest: !!(window.TM && window.TM.isRestDay(dateKey)),
    logToday: h && h.logs ? (h.logs[dateKey] || null) : null,
    alarm: alarm.length ? alarm[alarm.length - 1] : null,
    syncedRest: synced.length ? synced[synced.length - 1].restToday : null,
    syncedCount: synced.length, alarmCount: alarm.length,
    toast: norm((q('#toast') || {}).textContent),
    sw: document.documentElement.scrollWidth, innerW: innerWidth,
    docH: document.documentElement.scrollHeight, innerH: innerHeight,
    mainBox: rect(main), cardBox: rect(card)
  };
}"""

STEP3_JS = r"""() => {
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const rect = el => { if (!el) return null; const r = el.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
  let st = null; try { st = JSON.parse(localStorage.getItem('tinyme.v1') || 'null'); } catch (e) {}
  let alarmRaw = null; try { alarmRaw = JSON.parse(localStorage.getItem('tinyme.alarm.v1') || 'null'); } catch (e) {}
  const rows = [...document.querySelectorAll('.ob-step3 .set-row')].map(r => ({ txt: norm(r.textContent), box: rect(r) }));
  const chips = [...document.querySelectorAll('.ob-step3 .alarm-day')].map(c => ({
    t: norm(c.textContent), day: c.getAttribute('data-day'), on: c.classList.contains('is-on'),
    pressed: c.getAttribute('aria-pressed'), aria: c.getAttribute('aria-label'),
    bg: getComputedStyle(c).backgroundColor, col: getComputedStyle(c).color,
    fs: getComputedStyle(c).fontSize, box: rect(c)
  }));
  const enabledRow = [...document.querySelectorAll('.ob-step3 .set-row')].find(r => norm(r.textContent).startsWith('알람 사용'));
  const skipRow = [...document.querySelectorAll('.ob-step3 .set-row')].find(r => norm(r.textContent).startsWith('공휴일에는 끄기'));
  const alarm = [];
  (window.__native || []).forEach(x => { if (x.fn === 'syncAlarmConfig') { try { alarm.push(JSON.parse(x.arg)); } catch (e) {} } });
  const sumEl = document.querySelector('.ob-step3 #setAlarmDaysSum');
  const daysBox = document.querySelector('.ob-step3 .alarm-days');
  return {
    hasStep3: !!document.querySelector('.ob-step3'),
    title: norm((document.querySelector('.ob-step3 .ob-h1-one') || {}).textContent),
    sum: sumEl ? norm(sumEl.textContent) : null,
    sumBox: rect(sumEl),
    chips: chips,
    rows: rows,
    enabledBox: rect(enabledRow), skipBox: rect(skipRow), noticeBox: rect(document.querySelector('.ob-step3 .alarm-notice')),
    daysBox: rect(daysBox),
    skipChecked: (() => { const c = document.querySelector('#setSkipHolidays'); return c ? c.checked : null; })(),
    skipTitle: norm((skipRow ? skipRow.querySelector('.rk') : {}).textContent),
    enabledChecked: (() => { const c = document.querySelector('#setAlarmEnabled'); return c ? c.checked : null; })(),
    stateSkip: st ? st.skipHolidays : null,
    stateDays: st ? st.alarmDays : null,
    alarmRaw: alarmRaw,
    alarm: alarm.length ? alarm[alarm.length - 1] : null,
    alarmCount: alarm.length,
    sw: document.documentElement.scrollWidth, innerW: innerWidth,
    docH: document.documentElement.scrollHeight, innerH: innerHeight
  };
}"""

STATE_JS = r"""() => {
  const S = window.TM; const h = S.active();
  const m = S.metrics(h); const sg = S.suggestion(h);
  const course = document.querySelector('#questCard .wake-course');
  const banner = document.querySelector('#view-today .banner');
  const g = S.growthOf(m.successDays);
  return {
    combo: S.comboOf(h), levelStreak: S.wakeStreakAtLevel(h),
    successDays: m.successDays, restDays: m.restDays, weekRate: m.weekRate, monthRate: m.monthRate,
    suggestion: sg ? { kind: sg.kind, days: sg.days, title: sg.title || '', text: sg.text || '' } : null,
    courseDay: course ? course.getAttribute('data-day') : null,
    doneCells: document.querySelectorAll('#questCard .wc-cell.is-done').length,
    nextCells: document.querySelectorAll('#questCard .wc-cell.is-next').length,
    bannerText: banner ? banner.textContent.replace(/\s+/g, ' ').trim().slice(0, 140) : null,
    growth: { stage: g.stage, stageName: g.stageName, successDays: g.successDays, flowerCount: g.flowerCount, fruitCount: g.fruitCount }
  };
}"""


def done(day=None):
    return {"status": "done", "met": True, "minutes": 60, "level": 1, "at": 1766000000000}


def rest_log():
    return {"status": "rest", "restDay": True, "level": 1, "at": 1766000000000}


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
    abacus_logs = []
    abacus_all = []
    abacus_mocks = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:3000]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:800]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(220)
        page.screenshot(path=str(SHOTS / name))

    def new_ctx(browser, vw=360, vh=780, rows=None, board=None, tag="", clock=None, fail=False, fail_upload=False, device=None):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True,
                                  is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        ctx.add_init_script(CAM_INIT + NATIVE_INIT)
        mab = V73.MockAbacus()
        abacus_mocks.append(mab)
        ctx.route("**/abacus.jasoncameron.dev/**", mab.handle)
        ctx.route(re.compile(r"^https://jisun0914-dotcom\.github\.io/daily-english-reading/(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=V83.MOCK_PAGE))
        ctx.route(re.compile(r"^https://jisun0914-dotcom\.github\.io/morning-news/(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=V83.MOCK_PAGE))
        ctx.on("request", lambda req: ((abacus_logs.append(req.url), abacus_all.append(req.url)) if "abacus.jasoncameron.dev" in req.url else None))
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if (m.type == "error" and not m.text.startswith("Failed to load resource")) else None))
        api = V85.MockV85(rows if rows is not None else [], board if board is not None else [], fail=fail, fail_upload=fail_upload)
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        page.route("**/rest/v1/morning_board_says*", api.handle_board)
        page.route("**/rest/v1/rpc/bump_morning_like*", api.handle_rpc)
        page.route("**/storage/v1/object/morning-photos/**", api.handle_storage)
        page.route("**/storage/v1/object/public/morning-photos/**", api.handle_storage)
        page.clock.install(time=clock or dts(2027, 1, 1, 6, 48))
        page.goto(base, wait_until="networkidle")
        if device:
            page.evaluate("(d) => { try { localStorage.setItem('tinyme.device.v1', d); } catch (e) {} }", device)
            page.reload(wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(160)
        return ctx, page, api

    def onboard(page, purpose="따뜻한 물 한 잔", nick="룩말♡", at3=None):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(150)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(150)
        if nick is not None:
            page.fill("#obNick", nick)
        if at3 is not None:
            at3(page)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(180)
        page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def goto_step3(page):
        """첫 화면에서 온보딩 3/4까지 이동(닉네임 칸이 보일 때까지)."""
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(140)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(180)

    def open_edit_step3(page):
        """오늘 화면 '수정' → 기존 습관 편집 3/4까지 이동(1/4 시계 → 다음(obDesign) → 2/4 다음 → 3/4)."""
        page.locator('[data-action="editHabit"]').first.click()
        page.wait_for_selector(".ob-clock", timeout=5000)
        page.wait_for_timeout(180)
        page.locator('.ob-actions [data-action="obDesign"]').click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(140)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(180)

    def finish_edit_from_step3(page):
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(160)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def goto_cafe(page, timeout=6000):
        page.locator('.tab[data-view="group"]').click()
        try:
            page.wait_for_function("() => { const g = document.querySelector('#view-group .tbl-grid'); return !!g && !!document.querySelector('#teamHead .tbl-title') && !document.getElementById('view-group').hidden; }", timeout=timeout)
        except Exception:
            pass
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(450)

    def snap_wake(page):
        page.locator('[data-action="openWakeMission"]').click()
        page.wait_for_timeout(500)
        page.locator('.sheet [data-action="wakeCameraOpen"]').click()
        page.wait_for_selector("#wakeCamVideo", timeout=6000)
        page.wait_for_timeout(800)
        page.locator('.sheet [data-action="wakeCamSnap"]').click()
        page.wait_for_timeout(1500)

    def reload_today(page, date_key):
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(480)
        return page.evaluate(REST_JS, date_key)

    def seed_habit(page, logs, rest_days, created_at="2026-12-20", skip=None, days=None):
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1'));
          const h = s.habits[0];
          h.createdAt = o.createdAt; h.currentLevel = 1; h.maintain = false; h.levelHistory = []; h.wakeKept = null;
          s.dismissed = {};
          h.logs = o.logs;
          s.restDays = o.restDays;
          if (o.skip !== null) s.skipHolidays = o.skip;
          if (o.days !== null) s.alarmDays = o.days;
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", {"logs": logs, "restDays": rest_days, "createdAt": created_at, "skip": skip, "days": days})

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ============ V: 버전 · 파일 ============
            html = urllib.request.urlopen(base, timeout=20).read().decode("utf-8", "replace")
            check("V1 버전 20270101-87 — index.html 이 새 버전 스크립트(js/app.js?v=20270101-87·data.js·store.js·styles.css·sw)를 가리키고 이전 20261230-85 없음",
                  "20270101-87" in html and "20261230-85" not in html
                  and "./js/app.js?v=20270101-87" in html and "./js/store.js?v=20270101-87" in html
                  and "./styles.css?v=20270101-87" in html and "./js/native-bridge.js?v=20270101-87" in html)
            try:
                sw_txt = urllib.request.urlopen(base_root.rstrip("/") + "/sw.js", timeout=20).read().decode("utf-8", "replace")
                dj = urllib.request.urlopen(base_root.rstrip("/") + "/js/data.js", timeout=20).read().decode("utf-8", "replace")
                check("V2 sw.js 캐시 habitgarden-20270101-87 + data.js APP.version 20270101-87 · HOLIDAYS 내장",
                      "habitgarden-20270101-87" in sw_txt and "20261230-85" not in sw_txt
                      and "version: '20270101-87'" in dj and "HOLIDAYS" in dj)
            except Exception as ex:
                check("V2 sw.js·data.js 확인", False, ex)
            try:
                pv = urllib.request.urlopen(base_root.rstrip("/") + "/privacy.html", timeout=20).read().decode("utf-8", "replace")
                check("V3 privacy.html 그대로 배포(200) — 개인정보처리방침 회귀 없음", "개인정보처리방침" in pv and "jisun0914@naver.com" in pv)
            except Exception as ex:
                check("V3 privacy.html 그대로 배포(200)", False, ex)

            # ============ H: 공휴일 2026~2028 인식 (단위) ============
            ctx, page, api = new_ctx(browser, tag="H:", clock=dts(2027, 1, 1, 6, 48))
            hol = page.evaluate(r"""() => {
              const H = window.TM.D.HOLIDAYS; const S = window.TM;
              const years = { '2026': 0, '2027': 0, '2028': 0 };
              Object.keys(H).forEach(k => { const y = k.slice(0, 4); if (years[y] != null) years[y]++; });
              const dow = k => { const p = k.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]).getDay(); };
              const badKey = Object.keys(H).filter(k => !/^\d{4}-\d{2}-\d{2}$/.test(k));
              return {
                years, badKey, total: Object.keys(H).length,
                h0101: S.holidayOf('2027-01-01'), d0101: dow('2027-01-01'),
                seol: S.holidayOf('2026-02-17'), seolSub: S.holidayOf('2027-02-09'),
                buddhaSub: S.holidayOf('2026-05-25'), hangeulSub: S.holidayOf('2027-10-11'),
                chuseok: S.holidayOf('2026-09-25'), chuseok28: S.holidayOf('2028-10-03'), sub28: S.holidayOf('2028-10-05'),
                xmas: S.holidayOf('2026-12-25'), children: S.holidayOf('2027-05-05'),
                weekday: S.holidayOf('2027-01-04'), sat: S.holidayOf('2027-01-02'), v85day: S.holidayOf('2026-12-28')
              };
            }""")
            okH = (
                hol["years"]["2026"] == 22 and hol["years"]["2027"] == 24 and hol["years"]["2028"] == 18
                and not hol["badKey"]
                and hol["h0101"] == "신정" and hol["d0101"] == 5
                and hol["seol"] == "설날" and hol["seolSub"].startswith("대체공휴일")
                and hol["buddhaSub"].startswith("대체공휴일") and hol["hangeulSub"].startswith("대체공휴일")
                and hol["chuseok"] == "추석" and "추석" in hol["chuseok28"] and hol["sub28"].startswith("대체공휴일")
                and hol["xmas"] == "성탄절" and hol["children"] == "어린이날"
                and hol["weekday"] == "" and hol["sat"] == "" and hol["v85day"] == ""
            )
            check("H1 법정공휴일 2026~2028 내장 — 2026년 22일 · 2027년 24일 · 2028년 18일 · 대체공휴일(설날·부처님오신날·한글날·개천절) · 2027-01-01(금) 신정 · 평일/토요일은 공휴일 아님",
                  okH, hol)
            ctx.close()

            # ============ T1: 3/4 요일 선택(갤럭시 스타일) + 공휴일에는 끄기 — 2027-01-01 신정(금) ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="T1:", clock=dts(2027, 1, 1, 6, 48))
            goto_step3(page)
            s0 = page.evaluate(STEP3_JS)
            chips0 = s0["chips"]
            okS0 = (
                s0["title"] == "이름과 기상송을 정해요"
                and s0["sum"] == "매주 월, 화, 수, 목, 금"
                and len(chips0) == 7 and [c["t"] for c in chips0] == ["일", "월", "화", "수", "목", "금", "토"]
                and [c["pressed"] for c in chips0] == ["false", "true", "true", "true", "true", "true", "false"]
                and [c["on"] for c in chips0] == [False, True, True, True, True, True, False]
                and chips0[1]["bg"] == "rgb(62, 107, 69)" and chips0[1]["col"] == "rgb(255, 255, 255)"
                and chips0[0]["col"] == "rgb(184, 92, 70)" and chips0[6]["col"] == "rgb(84, 97, 90)"
                and chips0[6]["bg"].startswith("rgba(236, 239, 230")
                and all(c["box"]["w"] >= 34 and c["box"]["h"] >= 34 and c["box"]["x"] >= 0 and c["box"]["x"] + c["box"]["w"] <= 360 for c in chips0)
                and all(chips0[i]["box"]["x"] + chips0[i]["box"]["w"] <= chips0[i + 1]["box"]["x"] + 1 for i in range(6))
                and s0["sumBox"]["y"] + s0["sumBox"]["h"] <= chips0[0]["box"]["y"] + 1
                and s0["skipChecked"] is True and s0["stateSkip"] in (None, True)
                and s0["skipTitle"] == "공휴일에는 끄기법정공휴일·대체공휴일엔 알람을 쉬어요"
            )
            check("T1a 3/4 '이름과 기상송을 정해요' 360×780 — 요약 '매주 월, 화, 수, 목, 금' + 일~토 원형 칩 7개(글자 표시 · 월~금 선택=세이지 채움 rgb(62,107,69)+흰 글씨 · 미선택 옅은 배경+짙은 글씨 · 일=테라코타) · '공휴일에는 끄기' 기본 ON",
                  okS0, {"sum": s0["sum"], "chips": chips0, "skip": s0["skipChecked"], "skipTitle": s0["skipTitle"]})
            okPos = (
                s0["enabledBox"] and s0["daysBox"] and s0["skipBox"] and s0["noticeBox"]
                and s0["enabledBox"]["y"] + s0["enabledBox"]["h"] - 1 <= s0["daysBox"]["y"]
                and s0["daysBox"]["y"] + s0["daysBox"]["h"] - 1 <= s0["skipBox"]["y"]
                and s0["skipBox"]["y"] + s0["skipBox"]["h"] - 1 <= s0["noticeBox"]["y"]
                and [r["txt"] for r in s0["rows"]][0].startswith("알람 사용") and [r["txt"] for r in s0["rows"]][1].startswith("공휴일에는 끄기")
            )
            check("T1b 배치 순서 — '알람 사용' 행 바로 아래 요일 선택(요약+칩 7개), 그 아래 '공휴일에는 끄기' 행, 그 아래 노란 안내 띠(💡 사진을 찍어 인증하기 전까지…)",
                  okPos, {"enabled": s0["enabledBox"], "days": s0["daysBox"], "skip": s0["skipBox"], "notice": s0["noticeBox"], "rows": s0["rows"][:2]})
            shot(page, "t1a-step3-days-360.png")

            # T1c: 요일 칩 토글 — 토 켜기 → 요약·state·tinyme.alarm.v1.days 즉시 반영
            page.locator('.ob-step3 .alarm-day[data-day="6"]').click()
            page.wait_for_timeout(260)
            s1 = page.evaluate(STEP3_JS)
            okS1 = (
                s1["sum"] == "매주 월, 화, 수, 목, 금, 토"
                and s1["chips"][6]["on"] is True and s1["chips"][6]["pressed"] == "true"
                and s1["chips"][6]["bg"] == "rgb(62, 107, 69)" and s1["chips"][6]["col"] == "rgb(255, 255, 255)"
                and s1["stateDays"] == [1, 2, 3, 4, 5, 6]
                and (s1["alarmRaw"] or {}).get("days") == [1, 2, 3, 4, 5, 6]
                and (s1["alarm"] or {}).get("days") == [1, 2, 3, 4, 5, 6]
            )
            check("T1c '토' 칩 탭 → 즉시 선택(세이지 채움+흰 글씨) · 요약 '매주 월, 화, 수, 목, 금, 토' · state.alarmDays [1..6] · tinyme.alarm.v1.days [1..6] · syncAlarmConfig.days [1..6]",
                  okS1, s1)
            page.locator('.ob-step3 .alarm-day[data-day="1"]').click()
            page.wait_for_timeout(260)
            s2 = page.evaluate(STEP3_JS)
            okS2 = (
                s2["sum"] == "매주 화, 수, 목, 금, 토"
                and s2["chips"][1]["on"] is False and s2["chips"][1]["pressed"] == "false"
                and s2["chips"][1]["bg"] != "rgb(62, 107, 69)" and s2["chips"][1]["col"] != "rgb(255, 255, 255)"
                and s2["stateDays"] == [2, 3, 4, 5, 6]
                and (s2["alarmRaw"] or {}).get("days") == [2, 3, 4, 5, 6]
            )
            check("T1d '월' 칩 탭(해제) → 미선택 스타일(옅은 배경+짙은 글씨) · 요약 '매주 화, 수, 목, 금, 토' · state.alarmDays [2,3,4,5,6] · tinyme.alarm.v1.days [2,3,4,5,6]",
                  okS2, s2)
            shot(page, "t1d-step3-toggled-360.png")

            # T1e: 새로고침 유지 — 다시 3/4로 와서 선택 상태 확인
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob", timeout=9000)
            goto_step3(page)
            s3 = page.evaluate(STEP3_JS)
            okS3 = (
                s3["sum"] == "매주 화, 수, 목, 금, 토"
                and [c["pressed"] for c in s3["chips"]] == ["false", "false", "true", "true", "true", "true", "true"]
                and s3["stateDays"] == [2, 3, 4, 5, 6]
            )
            check("T1e 새로고침 후 요일 선택 유지 — 칩 상태 [토·화·수·목·금 선택] · 요약 '매주 화, 수, 목, 금, 토' 그대로",
                  okS3, {"sum": s3["sum"], "pressed": [c["pressed"] for c in s3["chips"]], "days": s3["stateDays"]})
            # 기본 [월~금]으로 복원
            page.locator('.ob-step3 .alarm-day[data-day="1"]').click()
            page.wait_for_timeout(180)
            page.locator('.ob-step3 .alarm-day[data-day="6"]').click()
            page.wait_for_timeout(180)
            s3b = page.evaluate(STEP3_JS)
            check("T1f 요일 복원(월 켜기·토 끄기) → 요약 '매주 월, 화, 수, 목, 금' · state.alarmDays [1,2,3,4,5]",
                  s3b["sum"] == "매주 월, 화, 수, 목, 금" and s3b["stateDays"] == [1, 2, 3, 4, 5], {"sum": s3b["sum"], "days": s3b["stateDays"]})

            # T1g: 공휴일에는 끄기 OFF → 목록 비움, 다시 ON → 다가오는 법정공휴일 전체
            page.locator("#setSkipHolidays").click()
            page.wait_for_timeout(300)
            s4 = page.evaluate(STEP3_JS)
            okS4 = (
                s4["skipChecked"] is False and s4["stateSkip"] is False
                and (s4["alarmRaw"] or {}).get("skipHolidays") is False
                and (s4["alarm"] or {}).get("skipHolidays") is False
                and (s4["alarm"] or {}).get("restDays") == []
            )
            check("T1g '공휴일에는 끄기' OFF — 스위치 해제 · state.skipHolidays false · tinyme.alarm.v1.skipHolidays false · syncAlarmConfig restDays []",
                  okS4, {"skip": s4["skipChecked"], "stateSkip": s4["stateSkip"], "alarm": s4["alarm"]})
            page.locator("#setSkipHolidays").click()
            page.wait_for_timeout(300)
            s5 = page.evaluate(STEP3_JS)
            exp_rest = page.evaluate("""() => { const H = window.TM.D.HOLIDAYS || {}; return Object.keys(H).filter(k => k >= '2027-01-01').sort(); }""")
            al5 = s5["alarm"] or {}
            okS5 = (
                s5["skipChecked"] is True and s5["stateSkip"] is True
                and al5.get("skipHolidays") is True and al5.get("days") == [1, 2, 3, 4, 5]
                and al5.get("restDays") == exp_rest and len(exp_rest) >= 20 and exp_rest[0] == "2027-01-01"
                and al5.get("enabled") is True and al5.get("wakeWindowMin") == 10
            )
            check("T1h '공휴일에는 끄기' ON — 스위치 켜짐 · syncAlarmConfig.skipHolidays true · restDays = 2027-01-01 신정부터 2028년 말까지 다가오는 내장 법정공휴일 전체(오름차순, %d개) · days [1..5] · wakeWindowMin 10" % len(exp_rest),
                  okS5, {"alarm": al5, "expHead": exp_rest[:4]})

            # T1i: 온보딩 마무리 → 오늘 화면(2027-01-01 신정) — 공휴일 쉬기 버튼 없음 · '오늘 쉬어요' 한 줄 + 기상 인증하기
            page.fill("#obNick", "룩말♡")
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(160)
            page.fill("#fWakePurpose", "따뜻한 물 한 잔")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(520)
            d0 = page.evaluate(REST_JS, DAY_HOL)
            okT0 = (
                not d0["hasRestBtn"] and not d0["hasHolidayWord"]
                and d0["hasMain"] and "기상 인증하기" in d0["mainText"]
                and "is-rest" in (d0["panelCls"] or "") and d0["panelLine"] == "오늘 쉬어요"
                and d0["panelSubCount"] == 0 and d0["panelLines"] == 1
                and d0["isRest"] is True and d0["skip"] is True and d0["days"] == [1, 2, 3, 4, 5]
                and not d0["restOn"] and d0["logToday"] is None
                and d0["sw"] <= d0["innerW"] and d0["docH"] <= d0["innerH"]
            )
            check("T1i 2027-01-01 신정 오늘 화면 360×780 — '공휴일 쉬기' 버튼 없음(카드에 공휴일 문구 0) · '오늘 쉬어요' 한 줄 안내 · 기상 인증하기 버튼 유지 · 가로 넘침 0 · 세로 스크롤 0",
                  okT0, d0)
            shot(page, "t1i-today-holiday-360.png")
            al = d0["alarm"] or {}
            okT1 = (
                al.get("enabled") is True and al.get("targetTime") == "6:50" and al.get("wakeWindowMin") == 10
                and al.get("days") == [1, 2, 3, 4, 5] and al.get("skipHolidays") is True
                and al.get("restDays") == exp_rest
            )
            check("T1j 온보딩 저장 뒤 알람 브리지 — syncAlarmConfig {enabled true, targetTime 6:50, wakeWindowMin 10, days [1..5], skipHolidays true, restDays 법정공휴일 전체}",
                  okT1, al)

            # T1k: 새로고침 유지
            d1 = reload_today(page, DAY_HOL)
            okT2 = (
                not d1["hasRestBtn"] and not d1["hasHolidayWord"] and d1["hasMain"]
                and "is-rest" in (d1["panelCls"] or "") and d1["panelLine"] == "오늘 쉬어요"
                and d1["isRest"] is True and d1["skip"] is True and d1["days"] == [1, 2, 3, 4, 5]
                and (d1["alarm"] or {}).get("restDays") == exp_rest
                and d1["docH"] <= d1["innerH"]
            )
            check("T1k 새로고침 후 유지 — '오늘 쉬어요' · skipHolidays true · restDays 전체 그대로 · 스크롤 0",
                  okT2, d1)

            # T1l: 수정 → 3/4에서 '공휴일에는 끄기' OFF → 저장 → 평일처럼 기상 인증하기만
            open_edit_step3(page)
            se0 = page.evaluate(STEP3_JS)
            okE0 = (se0["skipChecked"] is True and [c["pressed"] for c in se0["chips"]] == ["false", "true", "true", "true", "true", "true", "false"] and se0["sum"] == "매주 월, 화, 수, 목, 금")
            check("T1l 수정 3/4 — 저장된 설정이 그대로 보임(공휴일에는 끄기 ON · 월~금 선택 · 요약 '매주 월, 화, 수, 목, 금')",
                  okE0, {"sum": se0["sum"], "skip": se0["skipChecked"]})
            page.locator("#setSkipHolidays").click()
            page.wait_for_timeout(260)
            finish_edit_from_step3(page)
            d2 = page.evaluate(REST_JS, DAY_HOL)
            okT3 = (
                not d2["hasRestBtn"] and d2["hasMain"] and d2["panelCls"] is None
                and d2["isRest"] is False and d2["skip"] is False
                and (d2["alarm"] or {}).get("skipHolidays") is False and (d2["alarm"] or {}).get("restDays") == []
                and d2["docH"] <= d2["innerH"]
            )
            check("T1m '공휴일에는 끄기' OFF 저장 → 신정에도 쉬지 않음 — '오늘 쉬어요' 없음 · 기상 인증하기 · syncAlarmConfig skipHolidays false · restDays []",
                  okT3, d2)
            shot(page, "t1m-holiday-off-360.png")
            d2r = reload_today(page, DAY_HOL)
            check("T1n 끄기 새로고침 유지 — isRest false · skipHolidays false · restDays [] · '오늘 쉬어요' 없음",
                  d2r["isRest"] is False and d2r["skip"] is False and d2r["panelCls"] is None
                  and (d2r["alarm"] or {}).get("restDays") == [], d2r)
            # 다시 ON → 저장 → 신정 휴식 복귀
            open_edit_step3(page)
            page.locator("#setSkipHolidays").click()
            page.wait_for_timeout(260)
            finish_edit_from_step3(page)
            d3 = page.evaluate(REST_JS, DAY_HOL)
            okT4 = (
                d3["isRest"] is True and d3["skip"] is True and "is-rest" in (d3["panelCls"] or "")
                and d3["panelLine"] == "오늘 쉬어요" and d3["hasMain"]
                and (d3["alarm"] or {}).get("restDays") == exp_rest
            )
            check("T1o 다시 ON 저장 → 신정 휴식 보호 복귀 — '오늘 쉬어요' · isRest true · restDays 법정공휴일 전체",
                  okT4, {"rest": d3["isRest"], "panel": d3["panelCls"], "alarm": (d3["alarm"] or {}).get("restDays", [])[:3]})
            ctx.close()

            # ============ T2: 평일 2027-01-04(월) — 오늘 화면에 공휴일 쉬기 버튼 없음 · 기본 요일 월~금 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="T2:", clock=dts(2027, 1, 4, 6, 48))
            onboard(page, nick="룩말♡")
            w0 = page.evaluate(REST_JS, DAY_WEEK)
            rest_w = (w0["alarm"] or {}).get("restDays") or []
            okW0 = (
                not w0["hasRestBtn"] and not w0["hasHolidayWord"]
                and w0["hasMain"] and "기상 인증하기" in w0["mainText"]
                and w0["panelCls"] is None and w0["isRest"] is False
                and w0["skip"] is True and w0["days"] == [1, 2, 3, 4, 5]
                and "2027-01-01" not in rest_w and "2027-02-06" in rest_w and "2027-03-01" in rest_w
                and rest_w == sorted(rest_w)
                and w0["sw"] <= w0["innerW"] and w0["docH"] <= w0["innerH"]
            )
            check("T2a 평일 2027-01-04(월) 360×780 — '공휴일 쉬기' 버튼 없음 · 기상 인증하기 하나 · 오늘은 쉬는 날 아님 · days [1..5] · restDays 는 1/1 제외하고 2/6 설날 연휴부터 · 스크롤 0",
                  okW0, {"restDaysHead": rest_w[:4], "days": w0["days"], "panel": w0["panelCls"]})
            shot(page, "t2a-weekday-today-360.png")
            ctx.close()

            # ============ U: 요일 꺼짐(주말) · 공휴일(신정) 쉬기 보호 — 연속일 · 5일 연속 · 66칸 도장판 · 실행률 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="U:", clock=dts(2027, 1, 4, 6, 48))
            onboard(page, nick="룩말♡")
            logsA = {
                "2026-12-28": done(), "2026-12-29": done(),
                "2026-12-30": done(), "2026-12-31": done()
            }
            # U1: 월~금 + 공휴일 끄기 ON — 1/1 신정(무기록) + 1/2·1/3 주말(무기록)을 건너뛰고 연속 4
            seed_habit(page, logsA, {}, created_at="2026-12-28")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(520)
            uA = page.evaluate(STATE_JS)
            okUA = (
                uA["successDays"] == 4 and uA["courseDay"] == "4" and uA["doneCells"] == 4 and uA["nextCells"] == 1
                and uA["growth"]["successDays"] == 4 and uA["growth"]["stage"] == 3
                and uA["combo"] == 4 and uA["levelStreak"] == 4 and uA["restDays"] == 3
                and uA["weekRate"] == 75 and uA["monthRate"] == 80
            )
            check("U1 1/4(월) — 성공 12/28~31 · 신정 1/1(공휴일)·1/2 토·1/3 일은 쉬는 날: comboOf 4 · wakeStreakAtLevel 4 · 66칸 도장 4칸+다음 1칸 · restDays 3 · 주간 실행률 3/4=75% · 월간 4/5=80% (쉬는 날은 분모에서 제외)",
                  okUA, uA)
            shot(page, "u1-weekend-holiday-skip-360.png")

            # U2: '공휴일에는 끄기' OFF — 1/1 신정은 실패(미기록)로 끊김, 주말은 여전히 보호
            seed_habit(page, logsA, {}, created_at="2026-12-28", skip=False)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(520)
            uB = page.evaluate(STATE_JS)
            okUB = (
                uB["combo"] == 0 and uB["levelStreak"] == 0
                and uB["successDays"] == 4 and uB["doneCells"] == 4
                and uB["restDays"] == 2 and uB["weekRate"] == 60 and uB["monthRate"] == 67
            )
            check("U2 공휴일에는 끄기 OFF — 신정 1/1 미기록이 끊김: comboOf 0 · wakeStreakAtLevel 0 · 성공 4칸은 유지 · 주말 2일만 쉼(restDays 2) · 주간 3/5=60% · 월간 4/6=67%",
                  okUB, uB)

            # U3: 매일(일~토 모두 선택) + 공휴일 끄기 ON — 신정 1/1만 쉼
            ctx3, page3, api3 = new_ctx(browser, vw=360, vh=780, tag="U3:", clock=dts(2027, 1, 1, 6, 48))
            onboard(page3, nick="룩말♡")
            logsC = {"2026-12-28": done(), "2026-12-29": done(), "2026-12-30": done(), "2026-12-31": done()}
            seed_habit(page3, logsC, {}, created_at="2026-12-28", skip=True, days=[0, 1, 2, 3, 4, 5, 6])
            page3.reload(wait_until="networkidle")
            page3.wait_for_selector("#questCard", timeout=6000)
            page3.wait_for_timeout(520)
            uC = page3.evaluate(STATE_JS)
            okUC = (
                uC["combo"] == 4 and uC["levelStreak"] == 4 and uC["successDays"] == 4
                and uC["restDays"] == 1 and uC["weekRate"] == 100
            )
            check("U3 매일(일~토) 선택 + 공휴일에는 끄기 ON, 2027-01-01 신정 당일 — 신정만 쉬는 날: comboOf 4 · wakeStreakAtLevel 4 · restDays 1 · 주간 실행률 4/4=100%",
                  okUC, uC)

            # U4: 공휴일(신정)에 기상 인증(성공 기록)을 남기면 성공 날이 된다
            page3.evaluate("""() => { const S = window.TM; const h = S.active(); S.setLog(h.id, '2027-01-01', { status: 'done', met: true, minutes: 60, level: 1 }); }""")
            page3.reload(wait_until="networkidle")
            page3.wait_for_selector("#questCard", timeout=6000)
            page3.wait_for_timeout(480)
            uD = page3.evaluate(STATE_JS)
            uD0 = page3.evaluate(REST_JS, DAY_HOL)
            okUD = (
                uD["successDays"] == 5 and uD["courseDay"] == "5" and uD["combo"] == 5 and uD["levelStreak"] == 5
                and uD["restDays"] == 0 and uD["weekRate"] == 100
                and (uD0["panelCls"] or "").find("is-cleared") >= 0 and uD0["panelLine"] == "오늘도 성공했어요!"
            )
            check("U4 신정에 기상 인증(성공 기록)을 남기면 성공 날이 됨 — 성공 5칸 · 연속 5 · restDays 0 · '오늘도 성공했어요!' · 달력상 휴식일이어도 성공 기록이 우선",
                  okUD, {"state": uD, "panel": uD0["panelCls"], "line": uD0["panelLine"]})
            ctx3.close()

            # U5: v86 수동 restDays 호환 — 12/30 restDays + 휴식 기록은 여전히 건너뜀
            ctx5, page5, api5 = new_ctx(browser, vw=360, vh=780, tag="U5:", clock=dts(2027, 1, 1, 6, 48))
            onboard(page5, nick="룩말♡")
            logsE = {"2026-12-28": done(), "2026-12-29": done(), "2026-12-30": rest_log(), "2026-12-31": done()}
            seed_habit(page5, logsE, {"2026-12-30": True}, created_at="2026-12-28", skip=True, days=[1, 2, 3, 4, 5])
            page5.reload(wait_until="networkidle")
            page5.wait_for_selector("#questCard", timeout=6000)
            page5.wait_for_timeout(520)
            uE = page5.evaluate(STATE_JS)
            okUE = (uE["combo"] == 3 and uE["levelStreak"] == 3 and uE["successDays"] == 3 and uE["restDays"] == 2)
            check("U5 수동 restDays 호환 — 12/30 수동 휴식 + 1/1 신정: comboOf 3 · wakeStreakAtLevel 3 · 성공 3 · restDays 2",
                  okUE, uE)
            ctx5.close()
            ctx.close()

            # ============ R1: v85 회귀 — 온보딩 · 기상 인증(사진 업로드) · 아침카페 · 설정 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="R1:", clock=dts(2026, 12, 28, 6, 48))
            onboard(page, nick="룩말♡")
            r0 = page.evaluate(REST_JS, DAY_V85)
            hb = page.evaluate("""() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0]; return { n: st.habits.length, type: h.type, levels: h.levels.length, lv: h.currentLevel, barHidden: document.getElementById('tabbar').hidden }; }""")
            okR0 = (hb["n"] == 1 and hb["type"] == "wake" and hb["levels"] == 6 and hb["lv"] == 1 and not hb["barHidden"]
                    and r0["hasMain"] and "기상 인증하기" in r0["mainText"] and not r0["hasRestBtn"] and not r0["hasHolidayWord"]
                    and r0["panelCls"] is None and r0["isRest"] is False)
            check("R1a 온보딩 4단계 완료 → 오늘 카드 · 기상 습관(6단계 · 1단계) · 탭바 표시 · 12/28 평일은 '공휴일 쉬기' 버튼 없이 기상 인증하기 하나 · v85 흐름 그대로",
                  okR0, {"habit": hb, "rest": r0})

            page.locator('.top-actions [data-action="openSettings"]').click()
            page.wait_for_selector(".page-overlay", timeout=4000)
            page.wait_for_timeout(250)
            stx = page.evaluate("""() => { const o = document.querySelector('.page-overlay'); return { txt: (o ? o.textContent : '').replace(/\\s+/g, ' ').trim() }; }""")
            okSet = all(x in stx["txt"] for x in ["설정", "데이터", "JSON으로 백업하기", "방문자 통계", "20270101-87"])
            check("R1b 설정 화면 — 데이터(JSON 백업)·방문자 통계·버전 20270101-87 표시", okSet, stx)
            page.locator('.page-overlay [data-action="closeSettings"]').click()
            page.wait_for_timeout(300)

            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(2200)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
                page.wait_for_timeout(600)
            page.wait_for_timeout(500)
            d = page.evaluate(V85.CAFE_JS)
            did = d["dev"]
            up = api.uploads
            po = api.posts
            pb = po[0] if po else {}
            pub_url = PUBLIC_BASE + up[0]["url"].split("/morning-photos/", 1)[1] if up else ""
            okR1c = (
                len(up) == 1 and up[0]["ctype"].startswith("image/jpeg") and up[0]["len"] > 500
                and re.search(r"/storage/v1/object/morning-photos/" + V85.TODAY + "/" + re.escape(did) + r"/[a-z0-9]+\.jpg$", up[0]["url"])
                and len(po) == 1 and pb.get("photo_url") == pub_url and pb.get("display_name") == "룩말♡"
                and pb.get("date") == V85.TODAY and pb.get("time_label") == "06:48" and pb.get("is_offtime") is False
                and pb.get("device_id") == did and pb.get("group_key") == "wake-650"
                and len(d["seats"]) == 1 and d["seats"][0]["me"] and d["seats"][0]["imgSrc"].startswith("data:image")
                and "1명 함께" in d["headText"]
            )
            check("R1c 기상 인증 06:48 — JPEG 업로드(photo_url) → habit_group_cheers INSERT(display_name·date·time_label·is_offtime false·device_id) → 아침카페 자동 이동(1명 함께 · 내 사진)",
                  okR1c, {"uploads": up, "post": pb, "head": d["headText"], "seats": d["seats"]})
            shot(page, "r1c-after-wake-360.png")

            # ============ R2: 서버 공유 회귀 — 다른 기기 행·좋아요 RPC·전광판 upsert ============
            server_rows = copy.deepcopy(api.rows) + [V85.srow(601, "other1", "아침햇살", "06:42", likes=3, photo=PUBLIC_BASE + V85.TODAY + "/other1/a.jpg")]
            board = [{"id": 1, "device_id": "other1", "display_name": "아침햇살", "message": "오늘도 화이팅", "date": V85.TODAY, "created_at": V85.TODAY + "T06:30:00+09:00"}]
            ctx2, page2, api2 = new_ctx(browser, vw=360, vh=780, rows=server_rows, board=board, tag="R2:", device="devqabbbb2", clock=dts(2026, 12, 28, 6, 48))
            onboard(page2, nick="다른기기")
            goto_cafe(page2)
            try:
                page2.wait_for_function("() => document.querySelectorAll('#view-group .tbl-seat.is-seated').length === 2", timeout=8000)
            except Exception:
                pass
            page2.wait_for_timeout(400)
            d2 = page2.evaluate(V85.CAFE_JS)
            by_id = {s["id"]: s for s in d2["seats"]}
            s901 = by_id.get("901") or {}
            s601 = by_id.get("601") or {}
            okR2a = (
                len(d2["seats"]) == 2 and s901.get("nick") == "룩말♡" and not s901.get("me") and s901.get("imgSrc") == pub_url
                and s601.get("nick") == "아침햇살" and s601.get("imgSrc", "").endswith("/other1/a.jpg") and s601.get("like") == "♥ 3"
                and d2["boardN"] == "1" and "아침햇살" in d2["boardAria"]
            )
            check("R2a 다른 기기 아침카페 — 서버 행 사진(photo_url)·이름·좋아요 표시 · 전광판 서버 글 1줄",
                  okR2a, {"seats": d2["seats"], "board": d2["boardAria"]})

            page2.locator('#view-group .tbl-seat[data-id="601"]').click()
            page2.wait_for_timeout(420)
            l1 = {s["id"]: s for s in page2.evaluate(V85.CAFE_JS)["seats"]}["601"]
            page2.locator('#view-group .tbl-seat[data-id="601"]').click()
            page2.wait_for_timeout(420)
            l2 = {s["id"]: s for s in page2.evaluate(V85.CAFE_JS)["seats"]}["601"]
            okR2b = (api2.rpcs == [{"p_id": 601, "p_delta": 1}, {"p_id": 601, "p_delta": -1}]
                     and l1["like"] == "♥ 4" and l2["like"] == "♥ 3")
            check("R2b 좋아요(♥) 토글 — RPC bump_morning_like +1 → ♥ 4, -1 → ♥ 3",
                  okR2b, {"rpcs": api2.rpcs, "l1": l1.get("like"), "l2": l2.get("like")})

            page2.locator('#view-group .tbl-board').click()
            page2.wait_for_selector('#boardInput', timeout=4000)
            page2.fill('#boardInput', '같이 힘내요!')
            page2.locator('.sheet [data-action="saveBoardSay"]').click()
            page2.wait_for_timeout(650)
            d2b = page2.evaluate(V85.CAFE_JS)
            bp = api2.board_posts
            okR2c = (len(bp) == 1 and "on_conflict=device_id" in bp[0]["url"] and bp[0]["body"].get("message") == "같이 힘내요!"
                     and bp[0]["body"].get("display_name") == "다른기기" and d2b["boardN"] == "2"
                     and "다른기기" in d2b["boardText"] and "같이 힘내요!" in d2b["boardText"])
            check("R2c 전광판 한마디 저장 — morning_board_says upsert(on_conflict=device_id) · 내 글이 맨 앞 · 서버 2줄",
                  okR2c, {"posts": bp, "board": d2b["boardText"]})
            ctx2.close()

            # ============ R3: 오프라인 폴백 회귀 ============
            ctx3, page3, api3 = new_ctx(browser, vw=360, vh=780, tag="R3:", fail=True, clock=dts(2026, 12, 28, 6, 48))
            onboard(page3, nick="룩말♡")
            snap_wake(page3)
            page3.locator('.sheet [data-action="wakeMissionDone"]').click()
            page3.wait_for_timeout(1600)
            if page3.locator(".gift-ok").count():
                page3.locator(".gift-ok").click()
                page3.wait_for_timeout(400)
            d3o = page3.evaluate(V85.CAFE_JS)
            page3.locator('#view-group .tbl-board').click()
            page3.wait_for_selector('#boardInput', timeout=4000)
            page3.fill('#boardInput', '오프라인 한마디')
            page3.locator('.sheet [data-action="saveBoardSay"]').click()
            page3.wait_for_timeout(500)
            d3o2 = page3.evaluate(V85.CAFE_JS)
            okR3 = (d3o["offNote"] and len(d3o["seats"]) == 1 and d3o["seats"][0]["imgSrc"].startswith("data:image")
                    and d3o["seats"][0]["me"] and "오프라인 한마디" in d3o2["boardText"])
            check("R3 오프라인 폴백 — 서버가 모두 실패해도 이 기기 사진·전광판 한마디가 보이고 '이 기기에만' 안내",
                  okR3, {"off": d3o["offNote"], "seats": d3o["seats"], "board": d3o2["boardText"]})
            ctx3.close()

            # ============ H: 콘솔/JS 오류 0 · abacus 실제 호출 0 ============
            check("H2 콘솔/JS 오류 0", len(js_errors) == 0, js_errors[:5])
            mocked_hits = sum(len(m.hits) for m in abacus_mocks)
            check("H3 방문자 통계(abacus) 요청은 전부 모의 응답으로 처리 — 실제 카운터로 나간 요청 0",
                  mocked_hits > 0 and len(abacus_all) == mocked_hits, {"mocked": mocked_hits, "seen": len(abacus_all)})

            browser.close()
    finally:
        if srv:
            srv.shutdown()

    passed = sum(1 for r in results if r["ok"])
    OUT.write_text(json.dumps({"version": VERSION, "passed": passed, "total": len(results), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n%d/%d PASS → %s" % (passed, len(results), OUT))
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
