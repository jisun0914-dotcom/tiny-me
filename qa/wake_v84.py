r"""아침나무 v20261229-84 QA — 아침 테이블 시간 통합 (기상 시간과 무관한 하나의 테이블)

사용자 요청: "아침나무 지금은사람없으니까 시간상관없이 가고 사람많아지면시간대별로나누자"
· `아침카페` 헤더는 `6:50 테이블` / `7:20 테이블` 대신 하나의 **`아침 테이블`**.
· Supabase 조회(ensureTeamLoad)에서 `group_key=eq.` 조건을 빼고 최근 60건을 한 번에 불러온다
  (loadedKey 는 단일 키 'all').
· teamTodayItems() 는 group_key 필터 없이 오늘 인증(서버 행·로컬 기록)을 모두 모은다.
· 인증 저장/전송 시 group_key 기록은 그대로 남긴다(사람이 많아지면 시간대별로 다시 나눌 수 있게).

① H360 360×780 — 헤더 '아침 테이블' · 시간 표기 0 · 한 줄 배치/겹침 0 ·
   서로 다른 group_key(wake-650·wake-720)의 오늘 로컬 사진 2장 + 서버 인증 2건이 한 테이블에 함께 · '4명 함께' ·
   어제 서버·로컬 인증은 안 보임 · 로컬 원본 group_key 보존 · 요청 URL 에 group_key=eq. 없음 ·
   탭 왕복 시 재요청 0(loadedKey 'all') · 기상 단계를 바꿔도 오늘 본인 사진 그대로
② H390 390×844 — 빈 테이블('빈 테이블') · 1명('1명 함께') 헤더 '아침 테이블' 한 줄 배치/넘침 0
③ R83 v83 회귀 — 온보딩 3/4 기상송 8곡 · 룩말영어/아침뉴스 링크 · 아침뉴스 링크 클릭 새 탭 · 미리듣기(today.json→MP3)
④ H1·H2 — 버전 20261229-84 · 코드 반영/회귀(group_key 기록 유지·8곡) · Z1 콘솔/JS 에러 0 ·
   abacus.jasoncameron.dev 는 전부 로컬 모의 응답

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v84.py [--base URL] [--local]
"""
import argparse
import datetime
import json
import pathlib
import re
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73
import wake_v71 as V71
import wake_v78 as V78
import wake_v83 as V83

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261229-84"
SHOTS = ROOT / "qa" / "shots" / "wake84"
OUT = ROOT / "qa" / "wake_v84.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = V73.TODAY              # 2026-12-28 (페이지 시계 기준)
YESTERDAY = "2026-12-27"

dt = V73.dt
NATIVE_INIT = V73.NATIVE_INIT
CAM_INIT = V71.CAM_INIT
PHOTOS = V73.PHOTOS

TITLE = "아침 테이블"
GET_URLS = []                  # habit_group_cheers 로 나간 GET 요청 URL


def srow(rid, key, nick, hhmm, date=TODAY, cheers=0, streak=3):
    """서버(habit_group_cheers) 모의 행 — group_key 가 서로 달라도 한 테이블에 모여야 합니다."""
    return {
        "id": rid, "group_key": key, "nickname": nick,
        "message": "기상 인증 · " + hhmm + " · 커피 한 잔", "cheers": cheers,
        "days": streak, "streak": streak, "created_at": date + "T" + hhmm + ":12+09:00",
        "habit_group_comments": []
    }


def lci(cid, key, nick, hhmm, date, photo, target="6:50"):
    """이 기기 로컬(tinyme.wakeTeams.v1) 인증 기록 — 서버로 보낼 때처럼 group_key 를 그대로 적어 둡니다."""
    return {
        "id": cid, "group_key": key, "nickname": nick,
        "message": "기상 인증 · " + hhmm + " · 커피 한 잔", "cheers": 0,
        "days": 3, "streak": 3, "created_at": date + "T" + hhmm + ":12+09:00",
        "date": date, "mine": True, "method": "photo", "reward": "커피 한 잔",
        "taken_at": date + "T" + hhmm + ":12+09:00", "target": target, "level": 1,
        "photo": photo, "stamped": 1
    }


CAFE84_JS = r"""() => {
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2), cy:+((b.top+b.bottom)/2).toFixed(2)}; };
  const head = document.getElementById('teamHead');
  const title = head ? head.querySelector('.tbl-title') : null;
  const count = head ? head.querySelector('.tbl-count') : null;
  const brand = document.querySelector('.topbar .brand');
  const settings = document.querySelector('.topbar .top-actions .icon-btn');
  const seats = Array.from(document.querySelectorAll('#view-group .tbl-seat.is-seated')).map(s => {
    const img = s.querySelector('img.cafe-photo');
    const fit = s.querySelector('.ph-fit');
    const illus = s.querySelector('.ph-fit.is-illus');
    return {
      id: s.getAttribute('data-id'), cls: s.className,
      aria: s.getAttribute('aria-label') || '',
      nick: norm((s.querySelector('.tbl-nick') || {}).textContent),
      me: !!s.querySelector('.tbl-me'),
      dot: !!s.querySelector('.tbl-dot'),
      hasPhoto: !!(img && (img.getAttribute('src') || '').indexOf('data:image') === 0),
      photoLen: img ? (img.getAttribute('src') || '').length : 0,
      isIllus: !!(fit && fit.classList.contains('is-illus')),
      illus: !!illus
    };
  });
  const grid = document.querySelector('#view-group .tbl-grid');
  const viewGroup = document.getElementById('view-group');
  let local = null; try { local = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); } catch (e) { local = null; }
  let habit = null; try { const st = JSON.parse(localStorage.getItem('tinyme.v1') || '{}'); habit = (st.habits || [])[0] || null; } catch (e) { habit = null; }
  const titleCs = title ? getComputedStyle(title) : null;
  const cs = count ? getComputedStyle(count) : null;
  return {
    headHidden: head ? head.hidden : null,
    headText: norm(head ? head.textContent : ''),
    headHtml: head ? head.innerHTML : '',
    titleText: title ? norm(title.textContent) : null,
    titleHtml: title ? title.innerHTML : null,
    titleTag: title ? title.tagName : null,
    titleFont: titleCs ? titleCs.fontSize : null,
    titleWS: titleCs ? titleCs.whiteSpace : null,
    titleOverflow: title ? (title.scrollWidth - title.clientWidth) : null,
    titleLines: title ? +(title.getBoundingClientRect().height / parseFloat(titleCs.lineHeight)).toFixed(2) : null,
    titleRect: rec(title), brandRect: rec(brand), settingsRect: rec(settings), countRect: rec(count), headRect: rec(head),
    countText: norm(count ? count.textContent : ''),
    countAria: count ? count.getAttribute('aria-label') : null,
    countNum: count && count.querySelector('b') ? norm(count.querySelector('b').textContent) : null,
    countFont: cs ? cs.fontSize : null,
    hasClockInHead: /\d{1,2}:\d{2}/.test(norm(head ? head.textContent : '')),
    gridAria: grid ? grid.getAttribute('aria-label') : null,
    seats: seats, seatCount: seats.length, nicks: seats.map(x => x.nick),
    seatIds: seats.map(x => x.id),
    viewText: norm(viewGroup ? viewGroup.innerText : ''),
    gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null,
    localKeys: ((local && local.checkins) || []).map(x => x.group_key),
    localDates: ((local && local.checkins) || []).map(x => x.date),
    habitLevel: habit ? habit.currentLevel : null,
    habitFirstAction: habit && habit.levels && habit.levels[0] ? habit.levels[0].action : null,
    habitCurAction: habit && habit.levels && habit.levels[(habit.currentLevel || 1) - 1] ? habit.levels[(habit.currentLevel || 1) - 1].action : null,
    activeTab: document.querySelector('.tab.is-active') ? norm(document.querySelector('.tab.is-active').textContent) : '',
    sw: document.documentElement.scrollWidth, vw: innerWidth,
    toast: document.getElementById('toast') ? norm(document.getElementById('toast').textContent) : ''
  };
}"""

SEED_TEAM_JS = r"""(o) => { localStorage.setItem('tinyme.wakeTeams.v1', JSON.stringify(o)); }"""
SET_LEVEL_JS = r"""(lv) => {
  const st = JSON.parse(localStorage.getItem('tinyme.v1') || '{}');
  const h = (st.habits || [])[0]; if (!h) return null;
  h.currentLevel = lv;
  localStorage.setItem('tinyme.v1', JSON.stringify(st));
  return { currentLevel: h.currentLevel, levels: (h.levels || []).map(x => x.action) };
}"""


def header_layout_ok(h, vw):
    """헤더 한 줄: 아침나무 로고 → 아침 테이블 → N명 함께 → 해(설정) 아이콘. 겹침·줄바꿈·잘림 0."""
    tr, br, cr, sr = h.get("titleRect"), h.get("brandRect"), h.get("countRect"), h.get("settingsRect")
    if not (tr and br and cr and sr):
        return False, {"rects": [tr, br, cr, sr]}
    gap_brand = tr["l"] - br["r"]
    gap_title = cr["l"] - tr["r"]
    gap_count = sr["l"] - cr["r"]
    cy = [br["cy"], tr["cy"], sr["cy"]]
    same_line = (max(cy) - min(cy)) <= 2.0 and abs(tr["b"] - cr["b"]) <= 3.5
    ok = (
        gap_brand >= 2.0 and gap_title >= 1.5 and gap_count >= 2.0
        and same_line
        and tr["r"] <= cr["l"] + 0.5 and cr["r"] <= sr["l"] + 0.5
        and tr["l"] >= 0 and sr["r"] <= vw + 0.5
        and (h.get("titleOverflow") or 0) <= 0
        and h.get("titleLines") is not None and h["titleLines"] <= 1.05
        and h.get("titleWS") == "nowrap"
        and h["sw"] <= vw
    )
    return ok, {"gapBrand": round(gap_brand, 2), "gapTitle": round(gap_title, 2), "gapCount": round(gap_count, 2),
                "cy": cy, "baselineDelta": round(tr["b"] - cr["b"], 2), "sameLine": same_line, "titleRect": tr, "countRect": cr, "brandRect": br, "settingsRect": sr,
                "titleLines": h.get("titleLines"), "titleOverflow": h.get("titleOverflow"), "sw": h.get("sw"), "vw": vw}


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
    abacus_mocks = []
    abacus_logs = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:4000]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:900]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(220)
        page.screenshot(path=str(SHOTS / name))

    def new_ctx(browser, vw=360, vh=780, rows=None, tag="", clock=None):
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
        ctx.on("request", lambda req: (abacus_logs.append(req.url) if "abacus.jasoncameron.dev" in req.url else None))
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if m.type == "error" else None))
        api = V73.MockAPI(rows if rows is not None else [])

        def cheers_route(route):
            if route.request.method == "GET":
                GET_URLS.append(route.request.url)
            api.handle_cheers(route)

        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", cheers_route)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        page.route("**/morning-news/today.json*", V83.mn_meta_route)
        page.route("**/morning-news/*.mp3", V83.mn_mp3_route)
        page.clock.install(time=dt(6, 48, 20) if clock is None else clock)
        page.goto(base, wait_until="networkidle")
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

    def wait_seats(page, n, timeout=8000):
        try:
            page.wait_for_function("(n) => document.querySelectorAll('#view-group .tbl-seat.is-seated').length === n", arg=n, timeout=timeout)
        except Exception:
            pass
        page.wait_for_timeout(350)

    def reload_cafe(page, n=None):
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(450)
        goto_cafe(page)
        if n is not None:
            wait_seats(page, n)

    def goto_step3(page):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(150)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(220)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ================= ① H360 360×780 =================
            GET_URLS.clear()
            abacus_logs.clear()
            rows360 = [
                srow(501, "wake-650", "아침햇살", "06:42", TODAY, cheers=2),
                srow(502, "wake-720", "소나무", "07:21", TODAY),
                srow(511, "wake-650", "어제여섯", "06:41", YESTERDAY),
                srow(512, "wake-720", "어제일곱", "07:19", YESTERDAY),
            ]
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=rows360, tag="360:", clock=dt(6, 48, 20))
            onboard(page)
            # 오늘: 서로 다른 group_key(wake-650·wake-720)의 로컬 사진 2장. 어제: 로컬 사진 2장(안 보여야 함).
            seed = {
                "checkins": [
                    lci("lwT650", "wake-650", "룩말♡", "06:45", TODAY, PHOTOS["portrait"], "6:50"),
                    lci("lwT720", "wake-720", "일곱시", "07:22", TODAY, PHOTOS["landscape"], "7:20"),
                    lci("lwY650", "wake-650", "어제로컬", "06:44", YESTERDAY, PHOTOS["portrait"], "6:50"),
                    lci("lwY720", "wake-720", "어제일곱", "07:20", YESTERDAY, PHOTOS["landscape"], "7:20"),
                ],
                "likes": {}, "reacts": {}
            }
            page.evaluate(SEED_TEAM_JS, seed)
            GET_URLS.clear()
            reload_cafe(page, n=4)
            d1 = page.evaluate(CAFE84_JS)
            lay1_ok, lay1 = header_layout_ok(d1, 360)
            exp_nicks = ["일곱시", "룩말♡", "소나무", "아침햇살"]
            photo_ids = sorted([s["id"] for s in d1["seats"] if s["hasPhoto"]])
            illus_ids = sorted([s["id"] for s in d1["seats"] if s["isIllus"]])
            get_urls_after_first = list(GET_URLS)
            first_get_ok = (
                len(get_urls_after_first) == 1
                and "group_key=eq." not in get_urls_after_first[0]
                and "order=created_at.desc&limit=60" in get_urls_after_first[0]
                and "habit_group_cheers" in get_urls_after_first[0]
            )
            h360_ok = (
                d1["headHidden"] is False and d1["titleText"] == TITLE
                and d1["titleHtml"] == TITLE
                and d1["hasClockInHead"] is False
                and "6:50" not in d1["headText"] and "7:20" not in d1["headText"]
                and d1["countText"] == "4명 함께" and d1["countAria"] == "4명 함께" and d1["countNum"] == "4"
                and d1["gridAria"] == "아침 테이블 · 4명 함께"
                and d1["seatCount"] == 4 and sorted(d1["nicks"]) == sorted(exp_nicks)
                and d1["nicks"][0] == "일곱시" and d1["seats"][0]["me"] is True  # 내 카드가 맨 앞
                and sorted(photo_ids) == ["lwT650", "lwT720"]
                and sorted(illus_ids) == ["501", "502"]
                and all(s["hasPhoto"] and s["photoLen"] > 100 for s in d1["seats"] if s["id"].startswith("lw"))
                and "어제" not in d1["viewText"] and "어제여섯" not in d1["viewText"] and "어제일곱" not in d1["viewText"]
                and "어제로컬" not in d1["viewText"]
                and d1["localKeys"] == ["wake-650", "wake-720", "wake-650", "wake-720"]
                and d1["localDates"] == [TODAY, TODAY, YESTERDAY, YESTERDAY]
                and lay1_ok and first_get_ok
                and d1["titleFont"] == "21px" and d1["countFont"] == "12px"  # 360(≤374px) 좁은 폭 배치 그대로
            )
            check("H360 360×780 아침카페 헤더 — '아침 테이블' 한 줄(시간·콜론 0) · 로고↔제목↔'4명 함께'↔해 아이콘 배치 그대로(겹침/줄바꿈/잘림 0) · wake-650·wake-720 오늘 로컬 사진 2장 + 서버 인증 2건이 한 테이블에 함께(4자리) · 어제 서버·로컬 4건은 안 보임 · 로컬 group_key 기록 보존 · 요청 1회(group_key=eq. 없음 · limit=60)",
                  h360_ok,
                  {"title": d1["titleText"], "headText": d1["headText"], "count": [d1["countText"], d1["countAria"], d1["countNum"]],
                   "gridAria": d1["gridAria"], "nicks": d1["nicks"], "ids": d1["seatIds"], "photoIds": photo_ids, "illusIds": illus_ids,
                   "seats": d1["seats"], "localKeys": d1["localKeys"], "lay": lay1, "fonts": [d1["titleFont"], d1["countFont"]],
                   "gets": get_urls_after_first, "first_get_ok": first_get_ok, "viewText": d1["viewText"][:400]})
            shot(page, "h360-cafe-360.png")

            # 탭 왕복 — loadedKey 'all' 로 같은 테이블을 다시 열어도 재요청 0
            page.locator('.tab[data-view="today"]').click()
            page.wait_for_timeout(450)
            goto_cafe(page)
            d1b = page.evaluate(CAFE84_JS)
            gets_after_roundtrip = list(GET_URLS)
            roundtrip_ok = (
                len(gets_after_roundtrip) == len(get_urls_after_first) == 1
                and d1b["seatCount"] == 4 and d1b["titleText"] == TITLE and d1b["countText"] == "4명 함께"
            )
            check("H360b 탭 왕복(오늘 ↔ 아침카페) — 테이블 재요청 0(loadedKey 'all' 유지) · 4자리·'아침 테이블'·'4명 함께' 그대로 · GET %d회" % len(gets_after_roundtrip),
                  roundtrip_ok, {"gets": gets_after_roundtrip, "seats": d1b["seatCount"], "title": d1b["titleText"], "count": d1b["countText"]})

            # 기상 단계를 바꿔도(내 시간대 키가 바뀌어도) 오늘 올린 본인 사진이 그대로 보임
            lvres = page.evaluate(SET_LEVEL_JS, 2)
            GET_URLS.clear()
            reload_cafe(page, n=4)
            d1c = page.evaluate(CAFE84_JS)
            level_ok = (
                d1c["habitLevel"] == 2 and "6시 40분" in (d1c["habitCurAction"] or "")
                and d1c["titleText"] == TITLE and "6:40" not in d1c["headText"] and "6:50" not in d1c["headText"]
                and "6시 40분" not in d1c["headText"] and "6시 50분" not in d1c["headText"]
                and d1c["seatCount"] == 4 and sorted(d1c["nicks"]) == sorted(exp_nicks)
                and "lwT650" in [s["id"] for s in d1c["seats"] if s["hasPhoto"]]
                and d1c["countText"] == "4명 함께"
                and "group_key=eq." not in (GET_URLS[0] if GET_URLS else "group_key=eq.")
            )
            check("H360c 기상 단계를 2단계(6:40)로 바꿔 시간대 키가 달라져도 — 헤더는 그대로 '아침 테이블'(6:40/6:50 표시 0) · wake-650 오늘 본인 사진 포함 4자리 그대로 · '4명 함께'",
                  level_ok, {"habit": [d1c["habitLevel"], lvres], "title": d1c["titleText"], "head": d1c["headText"],
                             "nicks": d1c["nicks"], "count": d1c["countText"], "gets": list(GET_URLS)})
            shot(page, "h360c-cafe-level2-360.png")
            ab_mock_360 = abacus_mocks[-1]
            ab_log_360 = len(abacus_logs)
            ab_ok_360 = (ab_log_360 > 0 and len(ab_mock_360.other) == 0
                         and len(ab_mock_360.hits) + len(ab_mock_360.gets) + len(ab_mock_360.creates) >= ab_log_360)
            ctx.close()

            # ================= ② H390 390×844 =================
            abacus_logs.clear()
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=[], tag="390:", clock=dt(6, 47, 20))
            onboard(page, nick="룩말♡")
            goto_cafe(page)
            wait_seats(page, 0)
            e0 = page.evaluate(CAFE84_JS)
            lay0_ok, lay0 = header_layout_ok(e0, 390)
            h390_empty_ok = (
                e0["titleText"] == TITLE and e0["hasClockInHead"] is False
                and e0["countText"] == "빈 테이블" and e0["countAria"] == "빈 테이블"
                and e0["gridAria"] == "아침 테이블 · 빈 테이블"
                and e0["seatCount"] == 0 and lay0_ok
            )
            check("H390a 390×844 빈 테이블 — 헤더 '아침 테이블' · '빈 테이블'(aria 포함) · 시간 표시 0 · 로고↔제목↔카운트↔해 아이콘 한 줄(겹침/넘침 0)",
                  h390_empty_ok, {"title": e0["titleText"], "headText": e0["headText"], "count": [e0["countText"], e0["countAria"]],
                                  "gridAria": e0["gridAria"], "seats": e0["seatCount"], "lay": lay0})
            shot(page, "h390a-empty-390.png")

            # 서버 행 1건(wake-720) 추가 → '1명 함께'
            api.rows.append(srow(601, "wake-720", "소나무", "07:21", TODAY))
            GET_URLS.clear()
            reload_cafe(page, n=1)
            e1 = page.evaluate(CAFE84_JS)
            lay1b_ok, lay1b = header_layout_ok(e1, 390)
            h390_one_ok = (
                e1["titleText"] == TITLE and e1["hasClockInHead"] is False
                and e1["countText"] == "1명 함께" and e1["countAria"] == "1명 함께" and e1["countNum"] == "1"
                and e1["gridAria"] == "아침 테이블 · 1명 함께"
                and e1["seatCount"] == 1 and e1["nicks"] == ["소나무"] and e1["seats"][0]["isIllus"] is True
                and lay1b_ok and len(GET_URLS) == 1 and "group_key=eq." not in GET_URLS[0]
            )
            check("H390b 390×844 1명 함께 — wake-720 서버 인증 1건만으로 '1명 함께' · '아침 테이블' 한 줄 배치/넘침 0 · 요청 URL group_key=eq. 없음",
                  h390_one_ok, {"title": e1["titleText"], "count": [e1["countText"], e1["countAria"]], "nicks": e1["nicks"],
                                "gridAria": e1["gridAria"], "lay": lay1b, "gets": list(GET_URLS)})
            shot(page, "h390b-one-390.png")
            ctx.close()

            # ================= ③ R83 v83 회귀 (기상송 8곡 · 링크 · 미리듣기) =================
            V83.EN_STATE["mode"] = "abs"; V83.MN_STATE["mode"] = "abs"
            V83.EN_META_REQS.clear(); V83.EN_MP3_REQS.clear(); V83.MN_META_REQS.clear(); V83.MN_MP3_REQS.clear()
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], tag="r83:", clock=dt(6, 48, 20))
            goto_step3(page)
            o83 = page.evaluate(V83.OB83_JS)
            lay83_ok, lay83 = V83.layout_ok(o83, 360)
            r6 = o83["rows"][6] if len(o83["rows"]) == 8 else {}
            r7 = o83["rows"][7] if len(o83["rows"]) == 8 else {}
            r83_list_ok = (
                o83["meta"] == "3 / 4" and o83["h1"] == "이름과 기상송을 정해요"
                and [r["id"] for r in o83["rows"]] == V83.SOUND_IDS and len(o83["rows"]) == 8
                and r6.get("name") == V83.LOOKMAL["name"] and r6.get("link", {}).get("text") == V83.LOOKMAL["link_text"]
                and r6.get("link", {}).get("href") == V83.LOOKMAL["app"]
                and r7.get("name") == V83.NEWS["name"] and r7.get("desc") == V83.NEWS["desc"]
                and r7.get("link", {}).get("text") == V83.NEWS["link_text"] and r7.get("link", {}).get("href") == V83.NEWS["app"]
                and r7.get("link", {}).get("target") == "_blank" and r7.get("link", {}).get("rel") == "noopener noreferrer"
                and (r7.get("link", {}).get("onclick") or "").replace(" ", "") == "event.stopPropagation()"
                and lay83_ok
            )
            # 아침뉴스 링크 클릭 → 새 탭만 열림
            opened = []
            ctx.on("page", lambda pg: opened.append(pg))
            page.locator('.ob .alarm-row[data-sound="morning_news"] .alarm-link').click()
            t0 = datetime.datetime.now()
            while not opened and (datetime.datetime.now() - t0).total_seconds() < 3.0:
                page.wait_for_timeout(100)
            link_url = None
            if opened:
                try:
                    opened[-1].wait_for_load_state("load", timeout=3000)
                except Exception:
                    pass
                link_url = opened[-1].url
                try:
                    opened[-1].close()
                except Exception:
                    pass
            page.wait_for_timeout(350)
            o83b = page.evaluate(V83.OB83_JS)
            r83_link_ok = (
                link_url is not None and link_url.rstrip("/") == V83.NEWS["app"].rstrip("/")
                and [r["id"] for r in o83b["rows"] if r["on"]] == ["acoustic"]
                and o83b["ls"] is None and o83b["toast"] == ""
                and len(V83.MN_META_REQS) == 0 and len(V83.MN_MP3_REQS) == 0
            )
            # 아침뉴스 미리듣기 — today.json(cache no-store) → MP3 1회 → '■ 정지'
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(1300)
            o83c = page.evaluate(V83.OB83_JS)
            r83_play_ok = (
                len(V83.MN_META_REQS) == 1 and V83.MN_META_REQS[0]["url"].startswith(V83.NEWS["meta"])
                and len(V83.MN_MP3_REQS) == 1 and V83.MN_MP3_REQS[0]["url"] == V83.NEWS["base"] + "news-2026-12-29.mp3"
                and o83c["rows"][7]["playing"] is True and o83c["rows"][7]["play"] == "■ 정지"
                and all((not r["playing"]) and r["play"] == "▶ 미리듣기" for i, r in enumerate(o83c["rows"]) if i != 7)
            )
            check("R83 v83 회귀 360×780 — 온보딩 3/4 기상송 8곡(…lookmal_english·morning_news) · 룩말영어/아침뉴스 링크 버튼 그대로 · '아침뉴스 보기 ↗' 클릭 → 새 탭만(선택·요청 변화 0) · ▶ 미리듣기 → today.json 1회 → news-2026-12-29.mp3 1회 → '■ 정지'",
                  r83_list_ok and r83_link_ok and r83_play_ok,
                  {"list": r83_list_ok, "link": r83_link_ok, "play": r83_play_ok, "ids": [r["id"] for r in o83["rows"]],
                   "lay": lay83, "linkUrl": link_url, "meta": len(V83.MN_META_REQS), "mp3": [x["url"] for x in V83.MN_MP3_REQS]})
            shot(page, "r83-step3-360.png")
            ctx.close()

            # Z0 abacus
            ab_mock_390 = abacus_mocks[-2]
            ab_log_390 = 0  # 390 컨텍스트는 새 로그 리스트로 세지 않고 mock 상태로 확인
            ab_all_mock = all(len(m.other) == 0 for m in abacus_mocks)
            ab_total_hits = sum(len(m.hits) + len(m.gets) + len(m.creates) for m in abacus_mocks)
            check("Z0 abacus.jasoncameron.dev 전 요청 로컬 모의 응답 — 360 %d건 · 390·r83 컨텍스트 포함 모든 요청이 mock 처리(실제 카운터 요청 0) · mock 응답 %d회 · other 0"
                  % (ab_log_360, ab_total_hits),
                  ab_ok_360 and ab_all_mock and len(abacus_logs) >= 0 and ab_total_hits >= 1,
                  {"360_logs": ab_log_360, "total_logs": len(abacus_logs), "mock_hits": ab_total_hits,
                   "others": [m.other for m in abacus_mocks if m.other]})

            # ================= ④ H1·H2 버전 · 코드 반영 =================
            def fetch(path):
                with urllib.request.urlopen(base_root.rstrip("/") + path, timeout=20) as r:
                    return r.read().decode("utf-8", "replace")
            try:
                idx = fetch("/index.html?qa=1")
                swj = fetch("/sw.js?qa=1")
                man = fetch("/manifest.json?qa=1")
                dat = fetch("/js/data.js?qa=1")
                appjs = fetch("/js/app.js?qa=1")
                bridge = fetch("/js/native-bridge.js?qa=1")
                h1_ok = (
                    "styles.css?v=20261229-84" in idx and "js/app.js?v=20261229-84" in idx
                    and "js/native-bridge.js?v=20261229-84" in idx and "?v=20261229-83" not in idx
                    and "?v=20261229-84" in man and "?v=20261229-83" not in man
                    and "version: '20261229-84'" in dat
                    and "var CACHE = 'habitgarden-20261229-84'" in swj
                    and "habitgarden-20261229-83" not in swj and "?v=20261229-83" not in swj
                    and "브리지 (v20261229-84)" in bridge
                )
                check("H1 버전 20261229-84 — index.html ?v=20261229-84 · manifest.json ?v=20261229-84 · data.js version '20261229-84' · sw.js CACHE 'habitgarden-20261229-84' · native-bridge.js (v20261229-84) · 이전 83 버전 쿼리 없음",
                      h1_ok,
                      {"idx84": "?v=20261229-84" in idx and "?v=20261229-83" not in idx,
                       "man84": "?v=20261229-84" in man and "?v=20261229-83" not in man,
                       "data": "version: '20261229-84'" in dat,
                       "sw": [l for l in swj.splitlines() if "CACHE" in l][:1],
                       "bridge": "브리지 (v20261229-84)" in bridge})

                app_nc = re.sub(r"/\*.*?\*/", "", appjs, flags=re.S)
                i_team = app_nc.find("function teamTodayItems()")
                i_load = app_nc.find("function ensureTeamLoad()")
                i_next = app_nc.find("function addWakeTeamCheckin(")
                team_slice = app_nc[i_team:i_load] if 0 <= i_team < i_load else ""
                load_slice = app_nc[i_load:i_next] if 0 <= i_load < i_next else ""
                i_head = app_nc.find("function teamHeadHtml()")
                i_view = app_nc.find("function viewTeamHtml()")
                head_slice = app_nc[i_head:i_view] if 0 <= i_head < i_view else ""
                view_slice = app_nc[i_view:i_view + 6000] if i_view >= 0 else ""
                code_ok = (
                    len(team_slice) > 200 and "group_key" not in team_slice
                    and "S.dkey(dt) !== today" in team_slice and "r.date !== today" in team_slice
                    and len(load_slice) > 200 and "group_key=eq." not in load_slice
                    and "var TEAM_ALL_KEY = 'all';" in app_nc
                    and "var key = TEAM_ALL_KEY;" in load_slice
                    and "&order=created_at.desc&limit=60'" in load_slice
                    # 저장/전송 group_key 기록은 그대로 유지
                    and "group_key: key, nickname: anonNick(), message: msg," in appjs
                    and "group_key: rec.group_key, nickname: rec.nickname, message: rec.message," in appjs
                    # 헤더는 '아침 테이블' 하나 · 시간 라벨 없음
                    and '<h1 class="tbl-title">아침 테이블</h1>' in head_slice
                    and "teamTimeLabel" not in head_slice and "6:50" not in head_slice
                    and 'aria-label="아침 테이블 · \' + countAria' in view_slice
                    # v83 회귀(8곡·링크·동적 today.json)
                    and "{ id: 'morning_news', name: '📰 오늘의 아침뉴스', desc: '매일 새벽 업데이트 · 날씨·경제·미국증시·금리', file: null, dynamic: true }" in appjs
                    and "var MORNING_NEWS_META = 'https://jisun0914-dotcom.github.io/morning-news/today.json';" in appjs
                    and "{ id: 'lookmal_english', name: '📖 오늘의 룩말영어', desc: '매일 새벽 업데이트 · 글·단어는 룩말영어에서', file: null, dynamic: true }" in appjs
                    and "var ALARM_IDS = ['acoustic', 'energetic', 'instrumental', 'comic', 'hiphop', 'classic', 'lookmal_english', 'morning_news'];" in bridge
                    and "function syncAlarmConfig" in bridge
                )
                check("H2 코드 반영 — teamTodayItems·ensureTeamLoad 에서 group_key 필터 제거(서버 조회 URL 에 group_key=eq. 없음 · limit=60 · loadedKey 'all') · teamHeadHtml '아침 테이블' · viewTeamHtml aria '아침 테이블 · N명 함께' · 인증 저장/전송 group_key 기록 유지 · v83 8곡·룩말영어/아침뉴스 링크·syncAlarmConfig 그대로",
                      code_ok,
                      {"team_slice_has_group": "group_key" in team_slice, "load_has_filter": "group_key=eq." in load_slice,
                       "allkey": "var TEAM_ALL_KEY = 'all';" in app_nc, "head": "tbl-title\">아침 테이블</h1>" in appjs,
                       "aria": "아침 테이블 · " in appjs, "rec": "group_key: key, nickname: anonNick()" in appjs,
                       "payload": "group_key: rec.group_key" in appjs,
                       "news": "morning_news" in appjs, "bridge8": "'morning_news'];" in bridge})
            except Exception as ex:
                check("H1–H2 버전·코드 확인", False, str(ex))

            check("Z1 JS 오류·콘솔 에러 0건 (abacus·API 모두 로컬 모의 응답)", len(js_errors) == 0, js_errors[:8])
    finally:
        try:
            browser.close()
        except Exception:
            pass
        if srv:
            srv.shutdown()

    ok = sum(1 for r in results if r["ok"])
    print("\n%d/%d 통과" % (ok, len(results)))
    OUT.write_text(json.dumps({"version": VERSION, "passed": ok, "total": len(results),
                               "at": datetime.datetime.now(KST).isoformat(timespec="seconds"), "results": results},
                              ensure_ascii=False, indent=1))
    sys.exit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()
