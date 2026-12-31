r"""아침나무 v20270101-86 QA — 공휴일 쉬기 버튼 (2026~2028 법정공휴일 · restDays · 연속일/5일 연속/66칸 도장판 보호)

v86 변경:
· 오늘 화면 '기상 인증하기' 아래 작은 필 버튼 '공휴일 쉬기' — 오늘이 공휴일이면 '오늘 공휴일 쉬기'(data-holiday),
  평일에도 눌러서 오늘 하루 쉴 수 있음. 누르면 '오늘 쉬는 중 · 취소'(다시 누르면 해제).
· 오늘 날짜를 tinyme.v1.restDays('YYYY-MM-DD': true)에 저장 + 그날 휴식 기록(log.status='rest')을 남기고,
  오늘 카드에는 '오늘 쉬어요' 한 줄 안내만 조용히 보여 줌.
· 쉬는 날은 연속일(comboOf) · 5일 연속 당기기(wakeStreakAtLevel) · 66칸 도장판(successDays) · 실행률에서 건너뜀(실패 아님).
· 대한민국 법정공휴일 2026~2028(대체공휴일·선거일 포함) 내장 — 2027-01-01 신정 인식.
· native-bridge: syncAlarmConfig payload 에 restDays, syncState 에 restToday 추가(현재 알람 앱 v1.10.0 은 무시).
· 회귀: v85 온보딩·기상 인증(사진 업로드)·아침카페·설정·서버 공유 폴백.

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v86.py [--base URL] [--local]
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
VERSION = "20270101-86"
SHOTS = ROOT / "qa" / "shots" / "wake86"
OUT = ROOT / "qa" / "wake_v86.json"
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
  const btn = q('#questCard .rest-toggle');
  const main = q('#questCard .btn-game');
  const panel = q('#questCard .record-panel');
  let st = null; try { st = JSON.parse(localStorage.getItem('tinyme.v1') || 'null'); } catch (e) {}
  const alarm = [], synced = [];
  (window.__native || []).forEach(x => {
    if (x.fn === 'syncAlarmConfig') { try { alarm.push(JSON.parse(x.arg)); } catch (e) {} }
    if (x.fn === 'syncState') { try { synced.push(JSON.parse(x.arg)); } catch (e) {} }
  });
  const h = st && st.habits && st.habits[0];
  const rect = el => { if (!el) return null; const r = el.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
  return {
    btnText: norm(btn ? btn.textContent : ''),
    btnPressed: btn ? btn.getAttribute('aria-pressed') : null,
    btnCls: btn ? btn.className : null,
    holiday: btn ? btn.getAttribute('data-holiday') : null,
    btnAria: btn ? (btn.getAttribute('aria-label') || '') : '',
    hasMain: !!main, mainText: norm(main ? main.textContent : ''),
    panelCls: panel ? panel.className : null, panelText: norm(panel ? panel.textContent : ''),
    panelLine: norm((panel && panel.querySelector('.rp-line') ? panel.querySelector('.rp-line').textContent : '')),
    panelSubCount: document.querySelectorAll('#questCard .record-panel .record-sub').length,
    panelLines: panel ? panel.querySelectorAll('.rp-head').length : 0,
    restOn: !!(st && st.restDays && st.restDays[dateKey]),
    restKeys: st && st.restDays ? Object.keys(st.restDays) : [],
    logToday: h && h.logs ? (h.logs[dateKey] || null) : null,
    alarm: alarm.length ? alarm[alarm.length - 1] : null,
    syncedRest: synced.length ? synced[synced.length - 1].restToday : null,
    syncedCount: synced.length, alarmCount: alarm.length,
    toast: norm((q('#toast') || {}).textContent),
    sw: document.documentElement.scrollWidth, innerW: innerWidth,
    docH: document.documentElement.scrollHeight, innerH: innerHeight,
    btnBox: rect(btn), mainBox: rect(main), cardBox: rect(q('#questCard'))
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


def done(day):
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

    def onboard(page, purpose="따뜻한 물 한 잔", nick="룩말♡"):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(150)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(150)
        if nick is not None:
            page.fill("#obNick", nick)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(180)
        page.fill("#fWakePurpose", purpose)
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

    def seed_habit(page, logs, rest_days, created_at="2026-12-20"):
        page.evaluate("""(o) => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1'));
          const h = s.habits[0];
          h.createdAt = o.createdAt; h.currentLevel = 1; h.maintain = false; h.levelHistory = []; h.wakeKept = null;
          s.dismissed = {};
          h.logs = o.logs;
          s.restDays = o.restDays;
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""", {"logs": logs, "restDays": rest_days, "createdAt": created_at})

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ============ V: 버전 · 파일 ============
            html = urllib.request.urlopen(base, timeout=20).read().decode("utf-8", "replace")
            check("V1 버전 20270101-86 — index.html 이 새 버전 스크립트(js/app.js?v=20270101-86·data.js·store.js·styles.css·sw)를 가리키고 이전 20261230-85 없음",
                  "20270101-86" in html and "20261230-85" not in html
                  and "./js/app.js?v=20270101-86" in html and "./js/store.js?v=20270101-86" in html
                  and "./styles.css?v=20270101-86" in html and "./js/native-bridge.js?v=20270101-86" in html)
            try:
                sw_txt = urllib.request.urlopen(base_root.rstrip("/") + "/sw.js", timeout=20).read().decode("utf-8", "replace")
                dj = urllib.request.urlopen(base_root.rstrip("/") + "/js/data.js", timeout=20).read().decode("utf-8", "replace")
                check("V2 sw.js 캐시 habitgarden-20270101-86 + data.js APP.version 20270101-86 · HOLIDAYS 내장",
                      "habitgarden-20270101-86" in sw_txt and "20261230-85" not in sw_txt
                      and "version: '20270101-86'" in dj and "HOLIDAYS" in dj)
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

            # ============ T1: 2027-01-01 신정 · 360×780 — 버튼 · 토글 · 새로고침 유지 · 알람 브리지 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="T1:", clock=dts(2027, 1, 1, 6, 48))
            onboard(page, nick="룩말♡")
            d0 = page.evaluate(REST_JS, DAY_HOL)
            okT0 = (
                d0["btnText"] == "오늘 공휴일 쉬기" and d0["btnPressed"] == "false"
                and d0["holiday"] == "신정" and "is-holiday" in (d0["btnCls"] or "") and "신정" in d0["btnAria"]
                and d0["hasMain"] and "기상 인증하기" in d0["mainText"]
                and d0["btnBox"] and d0["mainBox"] and d0["btnBox"]["y"] >= d0["mainBox"]["y"] + d0["mainBox"]["h"]
                and d0["panelCls"] is None and not d0["restOn"]
                and d0["sw"] <= d0["innerW"] and d0["docH"] <= d0["innerH"]
            )
            check("T1a 2027-01-01 신정 360×780 — 기상 인증하기 아래 작은 필 버튼 '오늘 공휴일 쉬기'(data-holiday=신정 · aria-label 신정 · is-holiday) · 가로 넘침 0 · 세로 스크롤 0",
                  okT0, d0)
            shot(page, "t1a-holiday-default-360.png")
            page.locator("#questCard .rest-toggle").click()
            page.wait_for_timeout(420)
            d1 = page.evaluate(REST_JS, DAY_HOL)
            okT1 = (
                d1["btnText"] == "오늘 쉬는 중 · 취소" and d1["btnPressed"] == "true" and "is-on" in (d1["btnCls"] or "")
                and not d1["hasMain"] and "is-rest" in (d1["panelCls"] or "") and d1["panelLine"] == "오늘 쉬어요"
                and d1["panelSubCount"] == 0 and d1["panelLines"] == 1
                and d1["restOn"] and d1["logToday"] and d1["logToday"].get("status") == "rest"
                and d1["sw"] <= d1["innerW"] and d1["docH"] <= d1["innerH"]
            )
            check("T1b '오늘 공휴일 쉬기' 탭 — 버튼 '오늘 쉬는 중 · 취소'(aria-pressed true) · '오늘 쉬어요' 한 줄 안내 · 기상 인증 버튼 대신 · restDays['2027-01-01']=true · log.status='rest' · 360×780 스크롤 0",
                  okT1, d1)
            shot(page, "t1b-rest-on-360.png")
            al = d1["alarm"] or {}
            okT1c = (
                isinstance(al.get("restDays"), list) and al.get("restDays") == [DAY_HOL]
                and al.get("enabled") is True and al.get("targetTime") == "6:50" and al.get("wakeWindowMin") == 10
                and d1["syncedRest"] is True
            )
            check("T1c 알람 브리지 — syncAlarmConfig payload 에 restDays ['2027-01-01'] (enabled true · targetTime 6:50 · wakeWindowMin 10) · syncState.restToday=true",
                  okT1c, {"alarm": al, "syncedRest": d1["syncedRest"]})

            d2 = reload_today(page, DAY_HOL)
            okT2 = (
                d2["btnText"] == "오늘 쉬는 중 · 취소" and d2["btnPressed"] == "true"
                and d2["panelLine"] == "오늘 쉬어요" and "is-rest" in (d2["panelCls"] or "") and d2["panelSubCount"] == 0
                and d2["restOn"] and d2["logToday"] and d2["logToday"].get("status") == "rest" and not d2["hasMain"]
            )
            check("T1d 새로고침 후 유지 — '오늘 쉬는 중 · 취소' · '오늘 쉬어요' · restDays·휴식 기록 그대로",
                  okT2, d2)

            page.locator("#questCard .rest-toggle").click()
            page.wait_for_timeout(420)
            d3 = page.evaluate(REST_JS, DAY_HOL)
            okT3 = (
                d3["btnText"] == "오늘 공휴일 쉬기" and d3["btnPressed"] == "false" and d3["holiday"] == "신정"
                and d3["hasMain"] and "기상 인증하기" in d3["mainText"] and d3["panelCls"] is None
                and not d3["restOn"] and d3["logToday"] is None
            )
            check("T1e '오늘 쉬는 중 · 취소' 탭 — '오늘 공휴일 쉬기'로 복귀 · 기상 인증하기 버튼 돌아옴 · restDays·휴식 기록 삭제",
                  okT3, d3)
            d4 = reload_today(page, DAY_HOL)
            okT4 = (
                d4["btnText"] == "오늘 공휴일 쉬기" and not d4["restOn"] and d4["logToday"] is None and d4["hasMain"]
                and isinstance((d4["alarm"] or {}).get("restDays"), list) and (d4["alarm"] or {}).get("restDays") == []
            )
            check("T1f 취소 후 새로고침 유지 — '오늘 공휴일 쉬기' · restDays 비움 · syncAlarmConfig restDays []",
                  okT4, d4)
            ctx.close()

            # ============ T2: 평일(2027-01-04 월) — '공휴일 쉬기' 로 직접 쉬기 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="T2:", clock=dts(2027, 1, 4, 6, 48))
            onboard(page, nick="룩말♡")
            w0 = page.evaluate(REST_JS, DAY_WEEK)
            okW0 = (
                w0["btnText"] == "공휴일 쉬기" and w0["holiday"] is None and "is-holiday" not in (w0["btnCls"] or "")
                and w0["hasMain"] and "기상 인증하기" in w0["mainText"]
            )
            check("T2a 평일 2027-01-04(월) — 버튼 '공휴일 쉬기'(공휴일 표시 없음 · is-holiday 없음) · 기상 인증하기 그대로",
                  okW0, w0)
            page.locator("#questCard .rest-toggle").click()
            page.wait_for_timeout(420)
            w1 = page.evaluate(REST_JS, DAY_WEEK)
            okW1 = (
                w1["btnText"] == "오늘 쉬는 중 · 취소" and w1["restOn"] and w1["logToday"] and w1["logToday"].get("status") == "rest"
                and w1["panelLine"] == "오늘 쉬어요" and not w1["hasMain"]
                and ((w1["alarm"] or {}).get("restDays") == [DAY_WEEK])
            )
            check("T2b 평일에도 눌러서 오늘 하루 쉬기 — '오늘 쉬는 중 · 취소' · restDays['2027-01-04'] · '오늘 쉬어요' · restDays 브리지 ['2027-01-04']",
                  okW1, w1)
            shot(page, "t2b-weekday-rest-on-360.png")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            w2 = page.evaluate(REST_JS, DAY_WEEK)
            check("T2c 평일 쉬기 새로고침 유지 — '오늘 쉬는 중 · 취소' · '오늘 쉬어요'", w2["btnText"] == "오늘 쉬는 중 · 취소" and w2["panelLine"] == "오늘 쉬어요" and w2["restOn"], w2)
            ctx.close()

            # ============ U: 연속일 · 5일 연속 · 66칸 도장판 — 쉬는 날 건너뛰기 (단위/통합) ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="U:", clock=dts(2027, 1, 1, 6, 48))
            onboard(page, nick="룩말♡")
            logsA = {
                "2026-12-26": done("2026-12-26"), "2026-12-27": done("2026-12-27"),
                "2026-12-28": done("2026-12-28"), "2026-12-29": done("2026-12-29"),
                "2026-12-30": rest_log(), "2026-12-31": done("2026-12-31"),
                "2027-01-01": rest_log()
            }
            seed_habit(page, logsA, {"2026-12-30": True, "2027-01-01": True})
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(520)
            uA = page.evaluate(STATE_JS)
            okUA = (
                uA["successDays"] == 5 and uA["courseDay"] == "5" and uA["doneCells"] == 5 and uA["nextCells"] == 1
                and uA["growth"]["successDays"] == 5 and uA["growth"]["stage"] == 3
                and uA["combo"] == 5 and uA["levelStreak"] == 5 and uA["restDays"] == 2
                and uA["suggestion"] and uA["suggestion"]["kind"] == "up" and uA["suggestion"]["days"] == 5
                and uA["bannerText"] and "5일 연속 성공" in uA["bannerText"]
                and uA["weekRate"] == 100
            )
            check("U1 쉬는 날 건너뛰기(성공 12/26~29 · 쉼 12/30 · 성공 12/31 · 오늘 1/1 쉼) — comboOf 5 · wakeStreakAtLevel 5 → '5일 연속 성공!' 배너 · 66칸 도장 5칸(쉬는 날은 칸을 차지/깨뜨리지 않음) · 다음 칸 1 · 실행률 100%(분모에서 휴식일 제외) · restDays 2",
                  okUA, uA)
            shot(page, "u1-rest-skip-360.png")

            # U2: 쉬는 날이 끼어도 '미실천'이 있으면 끊긴다(쉬는 날만 건너뛰고 실패는 끊김)
            logsB = dict(logsA)
            logsB["2026-12-30"] = {"status": "missed", "reason": "늦게 잤어요.", "reasonKey": "lateBed", "level": 1, "at": 1766000000000}
            seed_habit(page, logsB, {"2027-01-01": True})
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(520)
            uB = page.evaluate(STATE_JS)
            okUB = (
                uB["combo"] == 1 and uB["levelStreak"] == 1 and uB["suggestion"] is None
                and uB["successDays"] == 5 and uB["courseDay"] == "5" and uB["doneCells"] == 5
                and uB["restDays"] == 1 and uB["weekRate"] == 83
            )
            check("U2 12/30 '미실천'이면 쉬는 날이 아니라 끊김 — comboOf 1 · wakeStreakAtLevel 1 · 5일 연속 제안 없음 · 성공 5칸 유지 · 실행률 5/6=83%",
                  okUB, uB)

            # U3: 예전 휴식 기록(log.status='rest' 만 있고 restDays 날짜 없음)도 건너뜀
            seed_habit(page, logsA, {"2027-01-01": True})
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(520)
            uC = page.evaluate(STATE_JS)
            check("U3 예전 방식 휴식 기록(status='rest' · restDays 날짜 없음)도 연속 성공에서 건너뜀 — comboOf 5 · wakeStreakAtLevel 5 · 제안 'up' 5일",
                  uC["combo"] == 5 and uC["levelStreak"] == 5 and (uC["suggestion"] or {}).get("kind") == "up", uC)

            # U4: 쉬는 날에 기상 인증(성공 기록)을 남기면 쉬기가 풀리고 성공 날이 된다
            page.locator("#questCard .rest-toggle").click()
            page.wait_for_timeout(400)
            page.evaluate("""() => { const S = window.TM; const h = S.active(); S.setLog(h.id, '2027-01-01', { status: 'done', met: true, minutes: 60, level: 1 }); }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(480)
            uD = page.evaluate(STATE_JS)
            uD0 = page.evaluate(REST_JS, DAY_HOL)
            okUD = (
                uD["successDays"] == 6 and uD["courseDay"] == "6" and uD["combo"] == 6 and uD["levelStreak"] == 6
                and not uD0["restOn"] and (uD0["logToday"] or {}).get("status") == "done"
            )
            check("U4 쉬는 날에 기상 인증(성공 기록)을 남기면 쉬기가 풀리고 성공 날이 됨 — restDays 에서 오늘 제거 · 성공 6칸 · 연속 6",
                  okUD, {"state": uD, "rest": uD0})
            ctx.close()

            # ============ R1: v85 회귀 — 온보딩 · 기상 인증(사진 업로드) · 아침카페 · 설정 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, tag="R1:", clock=dts(2026, 12, 28, 6, 48))
            onboard(page, nick="룩말♡")
            r0 = page.evaluate(REST_JS, DAY_V85)
            hb = page.evaluate("""() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0]; return { n: st.habits.length, type: h.type, levels: h.levels.length, lv: h.currentLevel, barHidden: document.getElementById('tabbar').hidden }; }""")
            okR0 = (hb["n"] == 1 and hb["type"] == "wake" and hb["levels"] == 6 and hb["lv"] == 1 and not hb["barHidden"]
                    and r0["hasMain"] and "기상 인증하기" in r0["mainText"] and r0["btnText"] == "공휴일 쉬기")
            check("R1a 온보딩 4단계 완료 → 오늘 카드 · 기상 습관(6단계 · 1단계) · 탭바 표시 · 12/28 평일은 '공휴일 쉬기' · v85 흐름 그대로",
                  okR0, {"habit": hb, "rest": r0})

            page.locator('.top-actions [data-action="openSettings"]').click()
            page.wait_for_selector(".page-overlay", timeout=4000)
            page.wait_for_timeout(250)
            stx = page.evaluate("""() => { const o = document.querySelector('.page-overlay'); return { txt: (o ? o.textContent : '').replace(/\\s+/g, ' ').trim() }; }""")
            okSet = all(x in stx["txt"] for x in ["설정", "데이터", "JSON으로 백업하기", "방문자 통계", "20270101-86"])
            check("R1b 설정 화면 — 데이터(JSON 백업)·방문자 통계·버전 20270101-86 표시", okSet, stx)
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
