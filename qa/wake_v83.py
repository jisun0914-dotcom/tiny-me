r"""아침나무 v20261229-83 QA — 8번째 기상송 '📰 오늘의 아침뉴스' (morning_news)

사용자 요청: "오늘의 아침뉴스 / 날씨.경제. 미국증시.금리위주"
· 온보딩 3/4 '이름과 기상송을 정해요'에 8번째 기상송 `morning_news`를 더한다 —
  이름 '📰 오늘의 아침뉴스' · 설명 '매일 새벽 업데이트 · 날씨·경제·미국증시·금리' ·
  같은 행 아래 링크 '아침뉴스 보기 ↗' (https://jisun0914-dotcom.github.io/morning-news/ ·
  target="_blank" · rel="noopener noreferrer" · onclick event.stopPropagation()).
· 미리듣기(▶)는 https://jisun0914-dotcom.github.io/morning-news/today.json 을 cache:'no-store'로
  읽어 audioUrl || audio (상대경로면 morning-news/ 기준 절대 URL) MP3를 재생, 실패 시 안내 토스트.

① D1 360×780 — 3/4 표시 · 8곡 · morning_news 행 이름/설명/링크 · 룩말영어 행(7) 회귀 ·
   링크 정렬·겹침 0·가로 넘침 0
② D2 360×780 — '아침뉴스 보기 ↗' 클릭 → 새 탭(아침뉴스 주소)만 열리고 선택·미리듣기·저장·today.json 요청 변화 0
③ D2b~D7 — 미리듣기(today.json no-store → 최신 MP3) · 정지/재요청 · 상대경로 해석 · 503 안내 토스트 ·
   룩말영어 미리듣기 회귀 · 한 번에 한 곡 · 선택 저장/브리지 · 저장→새로고침→수정 3/4 유지
④ D8 390×844 — 3/4 표시 · 8곡 · 두 링크 위치·넘침 0 · 링크 클릭 미간섭 · 미리듣기
⑤ L1·L2 — 실제 아침뉴스 today.json/MP3 · 아침뉴스 페이지 200 응답
⑥ H1·H2 — 버전 20261229-83 · 코드 반영/회귀 · Z1 콘솔/JS 에러 0 · abacus.jasoncameron.dev는 전부 로컬 모의 응답

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v83.py [--base URL] [--local]
"""
import argparse
import datetime
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261229-83"
SHOTS = ROOT / "qa" / "shots" / "wake83"
OUT = ROOT / "qa" / "wake_v83.json"
KST = datetime.timezone(datetime.timedelta(hours=9))

dt = V73.dt
NATIVE_INIT = V73.NATIVE_INIT

SOUND_IDS = ["acoustic", "energetic", "instrumental", "comic", "hiphop", "classic", "lookmal_english", "morning_news"]
LOOKMAL = {
    "name": "📖 오늘의 룩말영어",
    "desc": "매일 새벽 업데이트 · 글·단어는 룩말영어에서",
    "link_text": "룩말영어 보기 ↗",
    "app": "https://jisun0914-dotcom.github.io/daily-english-reading/",
    "meta": "https://jisun0914-dotcom.github.io/daily-english-reading/today.json",
    "base": "https://jisun0914-dotcom.github.io/daily-english-reading/",
    "toast_fail": "룩말영어 음원을 불러오지 못했어요. 연결을 확인해 주세요.",
}
NEWS = {
    "name": "📰 오늘의 아침뉴스",
    "desc": "매일 새벽 업데이트 · 날씨·경제·미국증시·금리",
    "link_text": "아침뉴스 보기 ↗",
    "app": "https://jisun0914-dotcom.github.io/morning-news/",
    "meta": "https://jisun0914-dotcom.github.io/morning-news/today.json",
    "base": "https://jisun0914-dotcom.github.io/morning-news/",
    "toast_fail": "아침뉴스 음원을 불러오지 못했어요. 연결을 확인해 주세요.",
}
MP3_BODY = (ROOT / "audio" / "morning-tree-alarm-v1-acoustic.mp3").read_bytes()
EN_STATE = {"mode": "abs"}   # abs(절대 audioUrl) | rel(상대 audio) | fail(503)
EN_META_REQS = []
EN_MP3_REQS = []
MN_STATE = {"mode": "abs"}   # abs(절대 audioUrl) | rel(상대 audio) | fail(503)
MN_META_REQS = []
MN_MP3_REQS = []
ABACUS_LOGS = []             # 페이지가 실제로 요청한 abacus URL (전부 모의 응답으로만 처리됐는지 확인)


def en_meta_route(route):
    req = route.request
    EN_META_REQS.append({"url": req.url, "headers": {k.lower(): v for k, v in req.headers.items()}})
    mode = EN_STATE["mode"]
    if mode == "fail":
        route.fulfill(status=503, content_type="application/json", body="{}",
                      headers={"access-control-allow-origin": "*"})
        return
    if mode == "rel":
        payload = {"day": 8, "date": "2026-12-30", "title": "QA Relative", "audio": "day8.mp3"}
    else:
        payload = {"day": 7, "date": "2026-12-29", "title": "Why Ikea Wants You to Build Your Own Furniture",
                   "audioUrl": LOOKMAL["base"] + "day7.mp3", "durationSeconds": 130}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False),
                  headers={"access-control-allow-origin": "*", "cache-control": "no-store"})


def en_mp3_route(route):
    req = route.request
    EN_MP3_REQS.append({"url": req.url, "range": req.headers.get("range")})
    route.fulfill(status=200, content_type="audio/mpeg", body=MP3_BODY,
                  headers={"access-control-allow-origin": "*", "accept-ranges": "bytes"})


def mn_meta_route(route):
    req = route.request
    MN_META_REQS.append({"url": req.url, "headers": {k.lower(): v for k, v in req.headers.items()}})
    mode = MN_STATE["mode"]
    if mode == "fail":
        route.fulfill(status=503, content_type="application/json", body="{}",
                      headers={"access-control-allow-origin": "*"})
        return
    if mode == "rel":
        payload = {"date": "2026-12-30", "title": "2026-12-30 오늘의 아침뉴스", "audio": "news-2026-12-30.mp3"}
    else:
        payload = {"date": "2026-12-29", "title": "2026-12-29 오늘의 아침뉴스",
                   "summary": "판교 맑음 · 뉴욕 3대 지수 소폭 하락 · 미국채 10년물 5.04%",
                   "audioUrl": NEWS["base"] + "news-2026-12-29.mp3", "durationSec": 120,
                   "topics": ["날씨", "미국증시", "금리", "경제"]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False),
                  headers={"access-control-allow-origin": "*", "cache-control": "no-store"})


def mn_mp3_route(route):
    req = route.request
    MN_MP3_REQS.append({"url": req.url, "range": req.headers.get("range")})
    route.fulfill(status=200, content_type="audio/mpeg", body=MP3_BODY,
                  headers={"access-control-allow-origin": "*", "accept-ranges": "bytes"})


OB83_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(1), b:+b.bottom.toFixed(1), l:+b.left.toFixed(1), r:+b.right.toFixed(1), w:+b.width.toFixed(1), h:+b.height.toFixed(1)}; };
  const ob = document.querySelector('#overlayRoot .page-overlay');
  const meta = ob ? ob.querySelector('.ob-step-meta b') : null;
  const h1 = ob ? ob.querySelector('h1') : null;
  const rows = ob ? Array.from(ob.querySelectorAll('.alarm-row')).map(r => {
    const b = r.querySelector('.alarm-meta b'); const sm = r.querySelector('.alarm-meta small');
    const pl = r.querySelector('.alarm-play'); const pk = r.querySelector('.alarm-pick');
    const a = r.querySelector('.alarm-link');
    return { id: r.getAttribute('data-sound'), on: r.classList.contains('is-on'), hasLinkCls: r.classList.contains('has-link'),
      name: b ? b.textContent.trim() : '', desc: sm ? sm.textContent.trim() : '',
      play: pl ? pl.textContent.trim() : '', playing: !!(pl && pl.classList.contains('is-playing')),
      pressed: pl ? pl.getAttribute('aria-pressed') : null,
      checked: pk ? pk.getAttribute('aria-checked') : null, role: pk ? pk.getAttribute('role') : null,
      rect: rec(r), pickRect: rec(pk), playRect: rec(pl), metaRect: rec(r.querySelector('.alarm-meta')), descRect: rec(sm),
      descScroll: sm ? [sm.scrollWidth, sm.clientWidth] : null, descLH: sm ? parseFloat(getComputedStyle(sm).lineHeight) : null,
      linkCount: r.querySelectorAll('.alarm-link').length,
      link: a ? { tag: a.tagName, text: a.textContent.trim(), href: a.getAttribute('href'), hrefProp: a.href,
        target: a.getAttribute('target'), rel: a.getAttribute('rel'), onclick: a.getAttribute('onclick'),
        inButton: !!a.closest('button'), inAction: !!a.closest('[data-action]'), rect: rec(a) } : null };
  }) : [];
  return { meta: meta ? meta.textContent.replace(/\s+/g, ' ').trim() : null,
    h1: h1 ? h1.textContent.trim() : null, rows,
    obOpen: !!document.querySelector('#overlayRoot .ob'),
    sw: document.documentElement.scrollWidth, vw: innerWidth,
    toast: (document.getElementById('toast') || {}).textContent.trim(),
    ls: localStorage.getItem('tinyme.alarm.v1'),
    native: (window.__native || []).filter(x => x.fn === 'syncAlarmConfig').map(x => JSON.parse(x.arg)),
    nick: document.getElementById('obNick') ? document.getElementById('obNick').value : null,
    cntReqs: (window.__abacus || []).length };
}"""

ST83_JS = r"""() => {
  const s = JSON.parse(localStorage.getItem('tinyme.v1') || '{}'); const h = (s.habits || [])[0] || {};
  return { ob: !!document.querySelector('#overlayRoot .ob'), habits: (s.habits || []).length,
    nick: localStorage.getItem('tinyme.nick.v1'), alarm: localStorage.getItem('tinyme.alarm.v1'),
    native: (window.__native || []).filter(x => x.fn === 'syncAlarmConfig').map(x => JSON.parse(x.arg)) };
}"""

MOCK_PAGE = "<!doctype html><html lang='ko'><head><meta charset='utf-8'><title>아침뉴스 QA</title></head><body>morning news</body></html>"


def overlap(a, b):
    """두 rect 가 겹치는지 (0.5px 여유)."""
    if not a or not b:
        return False
    return not (a["r"] <= b["l"] + 0.5 or a["l"] >= b["r"] - 0.5 or a["b"] <= b["t"] + 0.5 or a["t"] >= b["b"] - 0.5)


def row_link_ok(r, spec, vw):
    """한 행의 링크 버튼·설명 배치가 깨끗한지 확인합니다."""
    lk = r.get("link")
    if not lk:
        return False, {"link": None}
    lines = (r["descRect"]["h"] / r["descLH"]) if (r.get("descRect") and r.get("descLH")) else 99
    ok = (
        lk["tag"] == "A" and lk["text"] == spec["link_text"]
        and lk["href"] == spec["app"] and lk["hrefProp"] == spec["app"]
        and lk["target"] == "_blank" and lk["rel"] == "noopener noreferrer"
        and (lk["onclick"] or "").replace(" ", "") == "event.stopPropagation()"
        and lk["inButton"] is False and lk["inAction"] is False
        and r["linkCount"] == 1
        and r["hasLinkCls"] is True
        # 링크는 설명 아래 줄 · 메타 글자 시작점 정렬 · 행 안에 들어옴
        and lk["rect"]["t"] >= r["pickRect"]["b"] - 0.6
        and abs(lk["rect"]["l"] - r["metaRect"]["l"]) <= 1.2
        and lk["rect"]["r"] <= r["rect"]["r"] - 9.5 and lk["rect"]["l"] >= r["rect"]["l"] + 0.5
        and lk["rect"]["b"] <= r["rect"]["b"] - 0.5
        and lk["rect"]["r"] <= vw + 0.5 and lk["rect"]["l"] >= -0.5
        # 라디오(선택 버튼)·미리듣기 버튼과 겹침 0
        and not overlap(lk["rect"], r["playRect"]) and not overlap(lk["rect"], r["pickRect"])
        and r["pickRect"]["r"] <= r["playRect"]["l"] + 0.5
        # 설명은 2줄 이하 · 넘침 없음
        and lines <= 2.05 and r["descScroll"][0] <= r["descScroll"][1] + 1
    )
    return ok, {"link": lk, "row": r, "lines": round(lines, 2)}


def layout_ok(d, vw):
    """8곡 행 중 7(룩말영어)·8(아침뉴스) 행의 링크·설명 배치와 전체 폭을 확인합니다."""
    if len(d["rows"]) != 8:
        return False, {"rows": len(d["rows"])}
    r_ok6, lay6 = row_link_ok(d["rows"][6], LOOKMAL, vw)
    r_ok7, lay7 = row_link_ok(d["rows"][7], NEWS, vw)
    others_ok = all(r["linkCount"] == 0 and r["hasLinkCls"] is False for i, r in enumerate(d["rows"]) if i not in (6, 7))
    widths_ok = (
        all(r["rect"]["r"] <= vw + 0.5 and r["rect"]["l"] >= -0.5 for r in d["rows"])
        and all(r["playRect"]["r"] <= r["rect"]["r"] + 0.5 for r in d["rows"])
        and d["sw"] <= vw and d["vw"] == vw
    )
    return bool(r_ok6 and r_ok7 and others_ok and widths_ok), {"lay6": lay6, "lay7": lay7, "othersOk": others_ok, "widthsOk": widths_ok}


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
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        ctx.add_init_script(NATIVE_INIT)
        mab = V73.MockAbacus()
        abacus_mocks.append(mab)
        ctx.route("**/abacus.jasoncameron.dev/**", mab.handle)
        # 링크 클릭으로 열리는 새 탭은 모의 HTML로만 응답 — QA에서 실제 외부 페이지를 불러오지 않는다.
        ctx.route(re.compile(r"^https://jisun0914-dotcom\.github\.io/daily-english-reading/(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=MOCK_PAGE))
        ctx.route(re.compile(r"^https://jisun0914-dotcom\.github\.io/morning-news/(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=MOCK_PAGE))
        ctx.on("request", lambda req: (ABACUS_LOGS.append(req.url) if "abacus.jasoncameron.dev" in req.url else None))
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if m.type == "error" else None))
        api = V73.MockAPI(rows if rows is not None else [])
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        page.route("**/daily-english-reading/today.json*", en_meta_route)
        page.route("**/daily-english-reading/*.mp3", en_mp3_route)
        page.route("**/morning-news/today.json*", mn_meta_route)
        page.route("**/morning-news/*.mp3", mn_mp3_route)
        page.clock.install(time=dt(6, 48, 20) if clock is None else clock)
        page.goto(base, wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(180)
        return ctx, page, api

    def goto_step3(page):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(150)
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#obNick", timeout=5000)
        page.wait_for_timeout(220)

    def click_link_and_catch(page, ctx, sound_id):
        """링크 클릭 → 새 탭(page) 이벤트를 잡아 URL을 돌려줍니다."""
        opened = []
        ctx.on("page", lambda pg: opened.append(pg))
        page.locator('.ob .alarm-row[data-sound="%s"] .alarm-link' % sound_id).click()
        t0 = datetime.datetime.now()
        while not opened and (datetime.datetime.now() - t0).total_seconds() < 3.0:
            page.wait_for_timeout(100)
        url = None
        if opened:
            pg = opened[-1]
            try:
                pg.wait_for_load_state("load", timeout=3000)
            except Exception:
                pass
            url = pg.url
            try:
                pg.close()
            except Exception:
                pass
        return url, bool(opened)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()

            # ================= D1 · D2 · D2b~D7 : 360×780 =================
            EN_STATE["mode"] = "abs"; MN_STATE["mode"] = "abs"
            EN_META_REQS.clear(); EN_MP3_REQS.clear(); MN_META_REQS.clear(); MN_MP3_REQS.clear()
            ABACUS_LOGS.clear()
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], clock=dt(6, 48, 20), tag="360:")
            goto_step3(page)
            d0 = page.evaluate(OB83_JS)
            lay_ok, lay = layout_ok(d0, 360)
            r6 = d0["rows"][6] if len(d0["rows"]) == 8 else {}
            r7 = d0["rows"][7] if len(d0["rows"]) == 8 else {}
            d1_ok = (
                d0["meta"] == "3 / 4" and d0["h1"] == "이름과 기상송을 정해요"
                and [r["id"] for r in d0["rows"]] == SOUND_IDS
                and r6.get("name") == LOOKMAL["name"] and r6.get("desc") == LOOKMAL["desc"]
                and r6.get("link", {}).get("text") == LOOKMAL["link_text"] and r6.get("link", {}).get("href") == LOOKMAL["app"]
                and r7.get("name") == NEWS["name"] and r7.get("desc") == NEWS["desc"]
                and r7.get("play") == "▶ 미리듣기" and r7.get("playing") is False and r7.get("pressed") == "false"
                and r7.get("role") == "radio" and r7.get("checked") == "false" and r7.get("on") is False
                and d0["rows"][0]["on"] is True
                and lay_ok
            )
            check("D1 360×780 온보딩 3/4 — 기상송 8곡 · 8번째 '📰 오늘의 아침뉴스' 설명 '매일 새벽 업데이트 · 날씨·경제·미국증시·금리'(2줄 이하·넘침 0) · 같은 행 아래 링크 '아침뉴스 보기 ↗'(href 아침뉴스 주소 · target=_blank · rel=noopener noreferrer · onclick stopPropagation · 버튼/라디오 밖 · 설명 글자 시작점 정렬 · 겹침 0 · 행/화면 안) · 7번째 룩말영어 행·링크 그대로 · 가로 넘침 0",
                  d1_ok,
                  {"meta": d0["meta"], "h1": d0["h1"], "ids": [r["id"] for r in d0["rows"]], "layoutOk": lay_ok, "lay": lay,
                   "names": [r["name"] for r in d0["rows"]], "descs": [r["desc"] for r in d0["rows"]], "sw": d0["sw"]})
            shot(page, "d1-step3-8sounds-360.png")

            # D2 아침뉴스 링크 클릭 — 새 탭만 열리고 선택·미리듣기·저장·토스트·today.json 변화 0
            EN_META_REQS.clear(); EN_MP3_REQS.clear(); MN_META_REQS.clear(); MN_MP3_REQS.clear()
            n0 = len(d0["native"])
            url, opened = click_link_and_catch(page, ctx, "morning_news")
            page.wait_for_timeout(500)
            d2 = page.evaluate(OB83_JS)
            exp_checked0 = ["true"] + ["false"] * 7
            d2_ok = (
                opened and url is not None and url.rstrip("/") == NEWS["app"].rstrip("/")
                and [r["id"] for r in d2["rows"] if r["on"]] == ["acoustic"]
                and [r["checked"] for r in d2["rows"]] == [r["checked"] for r in d0["rows"]] == exp_checked0
                and d2["ls"] is None and d2["toast"] == ""
                and all(r["play"] == "▶ 미리듣기" and r["playing"] is False and r["pressed"] == "false" for r in d2["rows"])
                and len(EN_META_REQS) == 0 and len(EN_MP3_REQS) == 0 and len(MN_META_REQS) == 0 and len(MN_MP3_REQS) == 0
                and d2["obOpen"] is True and d2["meta"] == "3 / 4"
                and len(d2["native"]) == n0
            )
            check("D2 360×780 '아침뉴스 보기 ↗' 클릭 → 새 탭이 아침뉴스 주소로 열림 · 라디오 선택(acoustic) 그대로 · aria-checked 그대로 · tinyme.alarm.v1 그대로(null) · 토스트 없음 · 8곡 모두 '▶ 미리듣기' 유지 · today.json/MP3 요청 0 · syncAlarmConfig 호출 0 · 3/4 화면 그대로",
                  d2_ok, {"opened": opened, "url": url, "on": [r["id"] for r in d2["rows"] if r["on"]],
                          "checked": [r["checked"] for r in d2["rows"]], "ls": d2["ls"], "toast": d2["toast"],
                          "metaReqs": len(MN_META_REQS), "mp3Reqs": len(MN_MP3_REQS),
                          "nativeBefore": n0, "nativeAfter": len(d2["native"]), "obOpen": d2["obOpen"], "meta": d2["meta"]})

            # D2b 링크 클릭 뒤에도 morning_news 미리듣기 정상 — today.json 1회 → news-2026-12-29.mp3 1회 → '■ 정지'
            MN_META_REQS.clear(); MN_MP3_REQS.clear()
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(1300)
            d2b = page.evaluate(OB83_JS)
            r7b = d2b["rows"][7]
            d2b_ok = (
                len(MN_META_REQS) == 1 and MN_META_REQS[0]["url"].startswith(NEWS["meta"])
                and len(MN_MP3_REQS) == 1 and MN_MP3_REQS[0]["url"] == NEWS["base"] + "news-2026-12-29.mp3"
                and r7b["playing"] is True and r7b["play"] == "■ 정지" and r7b["pressed"] == "true"
                and all((not r["playing"]) and r["play"] == "▶ 미리듣기" and r["pressed"] == "false" for i, r in enumerate(d2b["rows"]) if i != 7)
                and d2b["toast"] == ""
            )
            check("D2b 링크 클릭 뒤 morning_news ▶ 미리듣기 — today.json 요청 1회 → audioUrl 절대 URL news-2026-12-29.mp3 요청 1회 → 그 버튼만 '■ 정지'·is-playing·aria-pressed=true · 나머지 7곡 '▶ 미리듣기' · 토스트 없음",
                  d2b_ok, {"metaReqs": MN_META_REQS, "mp3Reqs": MN_MP3_REQS,
                           "rows": [(r["id"], r["play"], r["playing"], r["pressed"]) for r in d2b["rows"]], "toast": d2b["toast"]})
            shot(page, "d2-morning-news-preview-360.png")

            # D2c 다시 탭 정지 → 다시 탭하면 today.json을 또 새로 읽어 재생(no-store)
            MN_META_REQS.clear(); MN_MP3_REQS.clear()
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(350)
            d2c = page.evaluate(OB83_JS)
            stop_ok = all(r["play"] == "▶ 미리듣기" and (not r["playing"]) and r["pressed"] == "false" for r in d2c["rows"])
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(1200)
            d2d = page.evaluate(OB83_JS)
            d2c_ok = (stop_ok and d2d["rows"][7]["playing"] is True and d2d["rows"][7]["play"] == "■ 정지"
                      and len(MN_META_REQS) == 1 and len(MN_MP3_REQS) == 1)
            check("D2c 재생 중 다시 탭 → 정지(8곡 모두 '▶ 미리듣기'·aria-pressed=false) · 다시 탭 → today.json을 또 요청(1회)하고 news-2026-12-29.mp3 다시 요청(1회) 후 재생 — 매번 새로 읽음(cache:'no-store')",
                  d2c_ok, {"stopOk": stop_ok, "meta": len(MN_META_REQS), "mp3": len(MN_MP3_REQS),
                           "rows": [(r["id"], r["play"], r["playing"]) for r in d2d["rows"]]})
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(300)

            # D3 상대경로 audio('news-2026-12-30.mp3') → 아침뉴스 Pages 기준 절대 URL
            MN_STATE["mode"] = "rel"
            MN_META_REQS.clear(); MN_MP3_REQS.clear()
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(1200)
            d3 = page.evaluate(OB83_JS)
            d3_ok = (len(MN_MP3_REQS) == 1 and MN_MP3_REQS[0]["url"] == NEWS["base"] + "news-2026-12-30.mp3"
                     and d3["rows"][7]["playing"] is True)
            check("D3 아침뉴스 today.json에 상대경로(audio: 'news-2026-12-30.mp3') → https://jisun0914-dotcom.github.io/morning-news/news-2026-12-30.mp3 로 절대 URL 해석해 재생",
                  d3_ok, {"mp3Reqs": MN_MP3_REQS, "row8": d3["rows"][7]})
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(300)

            # D4 아침뉴스 today.json 실패 → 안내 토스트 · 버튼 복구
            MN_STATE["mode"] = "fail"
            MN_META_REQS.clear(); MN_MP3_REQS.clear()
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(1000)
            d4 = page.evaluate(OB83_JS)
            d4_ok = (d4["toast"] == NEWS["toast_fail"]
                     and d4["rows"][7]["play"] == "▶ 미리듣기" and d4["rows"][7]["playing"] is False and d4["rows"][7]["pressed"] == "false"
                     and len(MN_MP3_REQS) == 0 and len(MN_META_REQS) == 1)
            check("D4 아침뉴스 today.json 실패(503) → 안내 토스트 '아침뉴스 음원을 불러오지 못했어요. 연결을 확인해 주세요.' · 버튼 '▶ 미리듣기'·aria-pressed=false 복구 · MP3 요청 0",
                  d4_ok, {"toast": d4["toast"], "row8": d4["rows"][7], "meta": len(MN_META_REQS), "mp3": len(MN_MP3_REQS)})
            js_errors[:] = [e for e in js_errors if not (e.startswith("360:console:Failed to load resource") and "503" in e)]
            MN_STATE["mode"] = "abs"
            page.wait_for_timeout(2300)

            # D4b 룩말영어 회귀 — today.json → day7.mp3 재생 · 503 토스트 그대로
            EN_META_REQS.clear(); EN_MP3_REQS.clear()
            page.locator('.ob .alarm-play[data-sound="lookmal_english"]').click()
            page.wait_for_timeout(1200)
            d4b = page.evaluate(OB83_JS)
            d4b_ok = (len(EN_META_REQS) == 1 and len(EN_MP3_REQS) == 1 and EN_MP3_REQS[0]["url"] == LOOKMAL["base"] + "day7.mp3"
                      and d4b["rows"][6]["playing"] is True and d4b["rows"][6]["play"] == "■ 정지"
                      and all((not r["playing"]) for i, r in enumerate(d4b["rows"]) if i != 6))
            page.locator('.ob .alarm-play[data-sound="lookmal_english"]').click()
            page.wait_for_timeout(300)
            EN_STATE["mode"] = "fail"; EN_META_REQS.clear(); EN_MP3_REQS.clear()
            page.locator('.ob .alarm-play[data-sound="lookmal_english"]').click()
            page.wait_for_timeout(1000)
            d4c = page.evaluate(OB83_JS)
            d4c_ok = (d4c["toast"] == LOOKMAL["toast_fail"] and d4c["rows"][6]["play"] == "▶ 미리듣기"
                      and d4c["rows"][6]["playing"] is False and len(EN_META_REQS) == 1 and len(EN_MP3_REQS) == 0)
            check("D4b 7번째 룩말영어 회귀 — ▶ 미리듣기 → 룩말영어 today.json 1회 → day7.mp3 재생('■ 정지') · 503이면 '룩말영어 음원을 불러오지 못했어요. 연결을 확인해 주세요.' 토스트 · 요청·재생 그대로",
                  d4b_ok and d4c_ok, {"play": d4b_ok, "fail": d4c_ok, "toast": d4c["toast"], "row7": d4c["rows"][6],
                                     "enMeta": len(EN_META_REQS), "enMp3": len(EN_MP3_REQS)})
            js_errors[:] = [e for e in js_errors if not (e.startswith("360:console:Failed to load resource") and "503" in e)]
            EN_STATE["mode"] = "abs"
            page.wait_for_timeout(2300)

            # D5 한 번에 한 곡 — acoustic ↔ morning_news ↔ lookmal_english
            MN_META_REQS.clear(); MN_MP3_REQS.clear(); EN_META_REQS.clear(); EN_MP3_REQS.clear()
            page.locator('.ob .alarm-play[data-sound="acoustic"]').click()
            page.wait_for_timeout(700)
            d5a = page.evaluate(OB83_JS)
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(1200)
            d5b = page.evaluate(OB83_JS)
            page.locator('.ob .alarm-play[data-sound="lookmal_english"]').click()
            page.wait_for_timeout(1200)
            d5c = page.evaluate(OB83_JS)
            page.locator('.ob .alarm-play[data-sound="acoustic"]').click()
            page.wait_for_timeout(700)
            d5d = page.evaluate(OB83_JS)
            d5_ok = (d5a["rows"][0]["playing"] is True
                     and d5b["rows"][0]["playing"] is False and d5b["rows"][0]["play"] == "▶ 미리듣기"
                     and d5b["rows"][7]["playing"] is True and d5b["rows"][7]["play"] == "■ 정지"
                     and d5b["rows"][6]["playing"] is False
                     and d5c["rows"][7]["playing"] is False and d5c["rows"][7]["play"] == "▶ 미리듣기"
                     and d5c["rows"][6]["playing"] is True and d5c["rows"][6]["play"] == "■ 정지"
                     and d5d["rows"][6]["playing"] is False and d5d["rows"][6]["play"] == "▶ 미리듣기"
                     and d5d["rows"][0]["playing"] is True and d5d["rows"][0]["play"] == "■ 정지")
            check("D5 한 번에 한 곡 — acoustic 재생 중 morning_news ▶ → acoustic 정지·아침뉴스 '■ 정지' · 이어서 lookmal ▶ → 아침뉴스 정지·룩말영어 '■ 정지' · 이어서 acoustic ▶ → 룩말영어 정지·acoustic '■ 정지'",
                  d5_ok, {"a": [d5a["rows"][0]["playing"], d5a["rows"][7]["playing"]],
                          "b": [d5b["rows"][0]["play"], d5b["rows"][7]["play"]],
                          "c": [d5c["rows"][6]["play"], d5c["rows"][7]["play"]],
                          "d": [d5d["rows"][0]["play"], d5d["rows"][6]["play"]]})
            page.locator('.ob .alarm-play[data-sound="acoustic"]').click()
            page.wait_for_timeout(300)

            # D6 선택 → tinyme.alarm.v1 · 브리지
            page.locator('.ob .alarm-pick[data-sound="morning_news"]').click()
            page.wait_for_timeout(350)
            d6 = page.evaluate(OB83_JS)
            d6_ok = ([r["id"] for r in d6["rows"] if r["on"]] == ["morning_news"]
                     and [r["checked"] for r in d6["rows"]] == ["false"] * 7 + ["true"]
                     and d6["ls"] == '{"enabled":true,"soundId":"morning_news"}'
                     and d6["toast"] == "📰 오늘의 아침뉴스 기상송을 골랐어요."
                     and bool(d6["native"]) and d6["native"][-1] == {"enabled": True, "soundId": "morning_news", "targetTime": "", "wakeWindowMin": 10}
                     and d6["rows"][7]["link"]["href"] == NEWS["app"]
                     and d6["rows"][6]["link"]["href"] == LOOKMAL["app"])
            check("D6 '📰 오늘의 아침뉴스' 선택(라디오 버튼) → 그 행만 is-on·aria-checked=true · tinyme.alarm.v1 {enabled:true, soundId:'morning_news'} · 토스트 '📰 오늘의 아침뉴스 기상송을 골랐어요.' · HabitTreeNative.syncAlarmConfig {enabled:true, soundId:'morning_news', targetTime:'', wakeWindowMin:10} · 두 링크 그대로",
                  d6_ok,
                  {"on": [r["id"] for r in d6["rows"] if r["on"]], "ls": d6["ls"], "toast": d6["toast"], "cfg": d6["native"][-1] if d6["native"] else None})
            shot(page, "d3-morning-news-picked-360.png")

            # D7 저장 → 새로고침 → 수정 3/4까지 유지 + 두 링크 그대로
            page.fill("#obNick", "룩말♡")
            page.wait_for_timeout(150)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(180)
            page.fill("#fWakePurpose", "따뜻한 물 한 잔")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(500)
            d7 = page.evaluate(ST83_JS)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(500)
            d7b = page.evaluate(ST83_JS)
            page.locator('.quest-edit').click()
            page.wait_for_timeout(420)
            goto_step3(page)
            d7c = page.evaluate(OB83_JS)
            exp_cfg = {"enabled": True, "soundId": "morning_news", "targetTime": "6:50", "wakeWindowMin": 10}
            d7_ok = ((not d7["ob"]) and d7["alarm"] == '{"enabled":true,"soundId":"morning_news"}'
                     and d7["native"][-1] == exp_cfg
                     and d7b["alarm"] == '{"enabled":true,"soundId":"morning_news"}' and d7b["native"][-1] == exp_cfg
                     and d7c["meta"] == "3 / 4" and [r["id"] for r in d7c["rows"] if r["on"]] == ["morning_news"]
                     and d7c["rows"][7]["checked"] == "true" and d7c["nick"] == "룩말♡"
                     and d7c["rows"][7]["link"]["href"] == NEWS["app"] and d7c["rows"][7]["link"]["text"] == NEWS["link_text"]
                     and d7c["rows"][6]["link"]["href"] == LOOKMAL["app"] and d7c["rows"][6]["link"]["text"] == LOOKMAL["link_text"])
            check("D7 4/4 저장 → syncAlarmConfig {enabled:true, soundId:'morning_news', targetTime:'6:50', wakeWindowMin:10} · 새로고침 후에도 알람 설정·로드 시 syncAlarmConfig 그대로 · '수정' 3/4에서 '📰 오늘의 아침뉴스' 선택(aria-checked=true)·닉네임 '룩말♡'·두 링크 유지",
                  d7_ok,
                  {"afterSave": [d7["alarm"], d7["native"][-1] if d7["native"] else None],
                   "afterReload": [d7b["alarm"], d7b["native"][-1] if d7b["native"] else None],
                   "editStep3": {"meta": d7c["meta"], "on": [r["id"] for r in d7c["rows"] if r["on"]], "nick": d7c["nick"],
                                 "checked8": d7c["rows"][7]["checked"], "link8": d7c["rows"][7]["link"], "link7": d7c["rows"][6]["link"]}})

            # abacus — 이 360 컨텍스트에서 나간 요청은 전부 로컬 모의 응답으로만 처리(실제 카운터 0)
            ab_mock = abacus_mocks[-1]
            ab_ok_360 = (len(ABACUS_LOGS) > 0 and
                         len(ab_mock.hits) + len(ab_mock.gets) + len(ab_mock.creates) >= len(ABACUS_LOGS) and
                         len(ab_mock.other) == 0)
            ab_log_360 = len(ABACUS_LOGS)
            ctx.close()

            # ================= D8 : 390×844 =================
            EN_STATE["mode"] = "abs"; MN_STATE["mode"] = "abs"
            EN_META_REQS.clear(); EN_MP3_REQS.clear(); MN_META_REQS.clear(); MN_MP3_REQS.clear()
            ABACUS_LOGS.clear()
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=[], clock=dt(6, 47, 20), tag="390:")
            goto_step3(page)
            d8 = page.evaluate(OB83_JS)
            lay8_ok, lay8 = layout_ok(d8, 390)
            r7c = d8["rows"][7] if len(d8["rows"]) == 8 else {}
            url8, opened8 = click_link_and_catch(page, ctx, "morning_news")
            page.wait_for_timeout(400)
            d8b = page.evaluate(OB83_JS)
            link_clk_ok = (opened8 and url8 is not None and url8.rstrip("/") == NEWS["app"].rstrip("/")
                           and [r["id"] for r in d8b["rows"] if r["on"]] == ["acoustic"]
                           and [r["checked"] for r in d8b["rows"]] == [r["checked"] for r in d8["rows"]] == ["true"] + ["false"] * 7
                           and d8b["ls"] is None and d8b["toast"] == ""
                           and all(r["play"] == "▶ 미리듣기" and r["playing"] is False for r in d8b["rows"])
                           and len(MN_META_REQS) == 0 and len(MN_MP3_REQS) == 0 and d8b["meta"] == "3 / 4")
            url8b, opened8b = click_link_and_catch(page, ctx, "lookmal_english")
            page.wait_for_timeout(300)
            link_clk_ok2 = (opened8b and url8b is not None and url8b.rstrip("/") == LOOKMAL["app"].rstrip("/")
                            and len(EN_META_REQS) == 0 and len(EN_MP3_REQS) == 0)
            page.locator('.ob .alarm-play[data-sound="morning_news"]').click()
            page.wait_for_timeout(1200)
            d8c = page.evaluate(OB83_JS)
            d8_ok = (d8["meta"] == "3 / 4" and len(d8["rows"]) == 8
                     and r7c.get("name") == NEWS["name"] and r7c.get("desc") == NEWS["desc"]
                     and lay8_ok and link_clk_ok and link_clk_ok2
                     and d8c["rows"][7]["playing"] is True and d8c["rows"][7]["play"] == "■ 정지"
                     and len(MN_META_REQS) == 1 and len(MN_MP3_REQS) == 1 and MN_MP3_REQS[0]["url"] == NEWS["base"] + "news-2026-12-29.mp3")
            check("D8 390×844 — 온보딩 3/4 8곡·'📰 오늘의 아침뉴스' 설명·링크 '아침뉴스 보기 ↗'(href·target=_blank·rel·stopPropagation·설명 아래 정렬·겹침 0·가로 넘침 0) · 두 링크 클릭 → 새 탭만 열리고 선택·미리듣기 변화 0 · 미리듣기 today.json→news-2026-12-29.mp3 재생('■ 정지')",
                  d8_ok, {"sw": d8["sw"], "layoutOk": lay8_ok, "lay": lay8, "url8": url8, "linkClk": link_clk_ok, "linkClk2": link_clk_ok2,
                          "meta": len(MN_META_REQS), "mp3": [x["url"] for x in MN_MP3_REQS], "row8": r7c})
            shot(page, "d4-morning-news-390.png")
            ab_mock2 = abacus_mocks[-1]
            ab_ok_390 = (len(ABACUS_LOGS) > 0 and len(ab_mock2.other) == 0)
            ab_log_390 = len(ABACUS_LOGS)
            ctx.close()

            # ================= L. 실제 아침뉴스 확인 =================
            try:
                with urllib.request.urlopen(NEWS["meta"] + "?qa=" + str(int(time.time())), timeout=15) as r:
                    live_meta = json.loads(r.read().decode("utf-8"))
                raw_audio = str(live_meta.get("audioUrl") or live_meta.get("audio") or "")
                live_url = urllib.parse.urljoin(NEWS["base"], raw_audio)
                with urllib.request.urlopen(urllib.request.Request(live_url, method="HEAD"), timeout=15) as hr:
                    hstatus, hct, hlen = hr.status, hr.headers.get("Content-Type", ""), hr.headers.get("Content-Length", "")
                l_ok = bool(raw_audio) and hstatus == 200 and ("audio" in hct)
                check("L1 실제 아침뉴스 today.json — %s · %s · audioUrl/audio '%s' → %s (HEAD %s · %s · %s bytes)"
                      % (live_meta.get("date"), live_meta.get("title"), raw_audio, live_url, hstatus, hct, hlen),
                      l_ok, {"meta": {k: live_meta.get(k) for k in ("date", "title", "summary", "audioUrl", "audio", "durationSec", "topics") if k in live_meta},
                             "status": hstatus, "ct": hct, "len": hlen})
            except Exception as ex:
                check("L1 실제 아침뉴스 today.json 확인", False, str(ex))
            try:
                req = urllib.request.Request(NEWS["app"], method="GET", headers={"User-Agent": "Mozilla/5.0 morning-tree-qa"})
                with urllib.request.urlopen(req, timeout=15) as ar:
                    astatus, act, abody = ar.status, ar.headers.get("Content-Type", ""), ar.read(4000).decode("utf-8", "replace")
                l2_ok = astatus == 200 and "text/html" in act and ("<html" in abody.lower() or "<!doctype" in abody.lower())
                check("L2 '아침뉴스 보기 ↗' 링크 대상 %s — HTTP %s · %s · HTML 응답" % (NEWS["app"], astatus, act),
                      l2_ok, {"status": astatus, "ct": act, "head": abody[:160]})
            except Exception as ex:
                check("L2 아침뉴스 페이지 확인", False, str(ex))

            check("Z0 abacus.jasoncameron.dev 차단 — 360 컨텍스트 %d건·390 컨텍스트 %d건 모두 로컬 모의 응답으로만 처리(실제 카운터 요청 0)" % (ab_log_360, ab_log_390),
                  ab_ok_360 and ab_ok_390, {"360": {"logs": ab_log_360, "hits": len(abacus_mocks[-2].hits), "gets": len(abacus_mocks[-2].gets),
                                                     "creates": len(abacus_mocks[-2].creates), "other": abacus_mocks[-2].other},
                                              "390": {"logs": ab_log_390, "other": ab_mock2.other}})

            # ================= H. 버전 · 코드 반영 =================
            def fetch(path):
                with urllib.request.urlopen(base_root.rstrip("/") + path, timeout=20) as r:
                    return r.read().decode("utf-8", "replace")
            try:
                idx = fetch("/index.html?qa=1")
                swj = fetch("/sw.js?qa=1")
                man = fetch("/manifest.json?qa=1")
                dat = fetch("/js/data.js?qa=1")
                appjs = fetch("/js/app.js?qa=1")
                css = fetch("/styles.css?qa=1")
                bridge = fetch("/js/native-bridge.js?qa=1")
                check("H1 버전 20261229-83 — index.html ?v=20261229-83 · manifest.json ?v=20261229-83 · data.js version '20261229-83' · sw.js CACHE 'habitgarden-20261229-83' · native-bridge.js (v20261229-83) · 이전 82 버전 쿼리 없음",
                      "styles.css?v=20261229-83" in idx and "js/app.js?v=20261229-83" in idx and "js/native-bridge.js?v=20261229-83" in idx
                      and "?v=20261229-83" in man and "?v=20261229-82" not in man
                      and "version: '20261229-83'" in dat and "var CACHE = 'habitgarden-20261229-83'" in swj
                      and "habitgarden-20261229-82" not in swj and "?v=20261229-82" not in idx
                      and "브리지 (v20261229-83)" in bridge,
                      [("idx83", "20261229-83" in idx and "?v=20261229-82" not in idx), ("man83", "20261229-83" in man),
                       ("data", "version: '20261229-83'" in dat), ("bridge", "브리지 (v20261229-83)" in bridge),
                       [l for l in swj.splitlines() if "CACHE" in l][:1]])

                app_nc = re.sub(r"/\*.*?\*/", "", appjs, flags=re.S)
                css_nc = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
                news_ok = (
                    "{ id: 'morning_news', name: '📰 오늘의 아침뉴스', desc: '매일 새벽 업데이트 · 날씨·경제·미국증시·금리', file: null, dynamic: true }" in appjs
                    and "var MORNING_NEWS_META = 'https://jisun0914-dotcom.github.io/morning-news/today.json';" in appjs
                    and "var MORNING_NEWS_BASE = 'https://jisun0914-dotcom.github.io/morning-news/';" in appjs
                    and "'<a class=\"alarm-link\" href=\"' + MORNING_NEWS_BASE + '\" target=\"_blank\" rel=\"noopener noreferrer\" onclick=\"event.stopPropagation()\">아침뉴스 보기 ↗</a>'" in appjs
                    and "var news = (s.id === 'morning_news');" in app_nc
                    and "var hasLink = looks || news;" in app_nc
                    and "(hasLink ? ' has-link' : '')" in appjs
                    and "fetch(MORNING_NEWS_META, { cache: 'no-store' })" in appjs
                    and "json.audioUrl || json.audio" in appjs
                    and "new URL(raw, MORNING_NEWS_BASE).href" in appjs
                    and "function startMorningNewsPreview(" in appjs
                    and "if (snd.id === 'morning_news') { startMorningNewsPreview(snd); return; }" in appjs
                    and "아침뉴스 음원을 불러오지 못했어요. 연결을 확인해 주세요." in appjs
                    and "var ALARM_IDS = ['acoustic', 'energetic', 'instrumental', 'comic', 'hiphop', 'classic', 'lookmal_english', 'morning_news'];" in bridge
                )
                reg_ok = (
                    "{ id: 'lookmal_english', name: '📖 오늘의 룩말영어', desc: '매일 새벽 업데이트 · 글·단어는 룩말영어에서', file: null, dynamic: true }" in appjs
                    and "var LOOKMAL_EN_BASE = 'https://jisun0914-dotcom.github.io/daily-english-reading/';" in appjs
                    and "'<a class=\"alarm-link\" href=\"' + LOOKMAL_EN_BASE + '\" target=\"_blank\" rel=\"noopener noreferrer\" onclick=\"event.stopPropagation()\">룩말영어 보기 ↗</a>'" in appjs
                    and "fetch(LOOKMAL_EN_META, { cache: 'no-store' })" in appjs
                    and "new URL(raw, LOOKMAL_EN_BASE).href" in appjs
                    and "function startLookmalEnPreview(" in appjs
                    and "알람(v1.9.0)" in appjs
                    and ".alarm-row.has-link{display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-areas:\"pick play\" \"link link\"" in css_nc
                    and ".alarm-link{grid-area:link;justify-self:start;display:inline-flex;" in css_nc
                    and "if (snd.id === 'lookmal_english') { startLookmalEnPreview(snd); return; }" in appjs
                )
                check("H2 코드 반영 — app.js ALARM_SOUNDS 8번째 morning_news '📰 오늘의 아침뉴스' · desc '매일 새벽 업데이트 · 날씨·경제·미국증시·금리' · has-link 그리드(pick/play 윗줄 · link 아랫줄) · morning_news 행에만 '아침뉴스 보기 ↗'(MORNING_NEWS_BASE · target=_blank · rel=noopener noreferrer · stopPropagation) · today.json cache:no-store · audioUrl||audio · 상대경로 절대화 · startMorningNewsPreview/startLookmalEnPreview · native-bridge ALARM_IDS 8곡 · v82 기능(룩말영어+링크·7곡·알람(v1.9.0) 안내) 유지",
                      news_ok and reg_ok,
                      {"news": news_ok, "reg": reg_ok,
                       "desc": "날씨·경제·미국증시·금리" in appjs, "anchor": "아침뉴스 보기 ↗" in appjs,
                       "stop": "event.stopPropagation()" in appjs, "grid": ".alarm-row.has-link{display:grid" in css_nc,
                       "alink": ".alarm-link{" in css_nc})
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
