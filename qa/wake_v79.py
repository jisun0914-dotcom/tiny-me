r"""아침나무 v20261228-79 QA — 폴라로이드 하단 중복 시간('· HH:MM') 제거

사용자 캡처: attachments/2026-12-28/1000015160-...jpg (아침카페 탭) —
첫 폴라로이드 아래 '· 16:11' 에 파란 동그라미 + X. 사진 안 좌하단에 '2026.12.28 16:11' 이
이미 선명하게 찍혀 있어 흰 여백 캡션의 시간이 중복이었습니다.

① 아침카페 폴라로이드 캡션 — '· HH:MM'(.tbl-time) 0개 · 시간/가운뎃점 0
   - 본인 카드: ● 닉네임 + '나' 배지 (시간 외 사진은 빈 링 ○ + 옅은 '나') · 가운데 정렬
   - 다른 사람 카드: 닉네임만 가운데 정렬 (긴 닉네임은 기존처럼 4자 말줄임)
② 사진 안 워터마크·날짜 각인은 그대로 — 저장본(정사각 JPEG) 우상단 '아침나무'·좌하단 날짜·시간 흰 픽셀 확인
③ v78 회귀 — 66일 도장판 6색 그라데이션(tones 0~5) · 밝은 오크 · 전광판 테이프 제거 · 저장 후 아침카페 자동 이동
④ 버전 20261228-79 · 코드 반영 · 콘솔/JS 에러 0
· 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 방문자 카운터 절대 안 올림).

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v79.py [--base URL] [--local]
"""
import argparse
import base64
import datetime
import io
import json
import pathlib
import re
import sys
import urllib.request

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73
import wake_v71 as V71
import wake_v78 as V78
import wake_v74 as V74

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-79"
SHOTS = ROOT / "qa" / "shots" / "wake79"
OUT = ROOT / "qa" / "wake_v79.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = V73.TODAY

dt = V73.dt
PHOTOS = V73.PHOTOS
NATIVE_INIT = V73.NATIVE_INIT
CAM_INIT = V71.CAM_INIT

TITLE_DONE = V78.TITLE_DONE
TOAST_DONE = V78.TOAST_DONE
TOAST_OFF = V78.TOAST_OFF

OAK = "rgb(226, 206, 174)"      # #E2CEAE 밝은 오크
SAGE = "rgb(91, 126, 99)"       # --sage 계열(점 활성)
ME_OFF = "rgb(169, 188, 166)"   # #A9BCA6 시간 외 '나' 배지


def row(rid, nick, hhmm, cheers=0, streak=3):
    return {
        "id": rid, "group_key": "wake-650", "nickname": nick,
        "message": "기상 인증 · " + hhmm + " · 커피 한 잔", "cheers": cheers,
        "days": streak, "streak": streak, "created_at": TODAY + "T" + hhmm + ":12+09:00",
        "habit_group_comments": []
    }


CAPTION_JS = r"""() => {
  const rg = el => el ? el.getBoundingClientRect() : null;
  const txt = el => el ? (el.textContent || '').replace(/\s+/g, ' ').trim() : '';
  const seats = Array.from(document.querySelectorAll('#view-group .tbl-seat.is-seated'));
  /* 기울기(±1.9°)를 잠시 끄고 사각형을 재서 '가운데 정렬'을 정확히 잽니다(동기 측정 후 바로 원복 — 화면 깜빡임 없음). */
  const polas = Array.from(document.querySelectorAll('#view-group .tbl-pola'));
  const savedTf = polas.map(x => x.style.transform);
  const savedTr = polas.map(x => x.style.transition);
  /* transition(.16s)이 있으면 즉시 반영되지 않으므로 잠시 transition 도 끕니다. */
  polas.forEach(x => { x.style.transition = 'none'; x.style.transform = 'none'; });
  const items = seats.map(s => {
    const cap = s.querySelector('.tbl-cap');
    const pola = s.querySelector('.tbl-pola');
    const nick = cap ? cap.querySelector('.tbl-nick') : null;
    const me = cap ? cap.querySelector('.tbl-me') : null;
    const dot = cap ? cap.querySelector('.tbl-dot') : null;
    const times = cap ? Array.from(cap.querySelectorAll('.tbl-time')) : [];
    const kids = cap ? Array.from(cap.children).filter(k => getComputedStyle(k).display !== 'none') : [];
    const first = kids[0] ? rg(kids[0]) : null, last = kids[kids.length - 1] ? rg(kids[kids.length - 1]) : null;
    const pr = rg(pola);
    const unionC = (first && last) ? ((first.left + last.right) / 2) : null;
    const polaC = pr ? (pr.left + pr.width / 2) : null;
    const img = s.querySelector('img.cafe-photo');
    const fit = s.querySelector('.ph-fit');
    const wm = s.querySelector('.wake-wm');
    const cr = rg(cap);
    return {
      cls: s.className, aria: s.getAttribute('aria-label') || '',
      capText: txt(cap), capHtml: cap ? cap.innerHTML : '',
      nick: txt(nick), me: me ? txt(me) : null,
      meBg: me ? getComputedStyle(me).backgroundColor : null,
      hasDot: !!dot, dotBg: dot ? getComputedStyle(dot).backgroundColor : null,
      dotShadow: dot ? getComputedStyle(dot).boxShadow : null,
      timeCount: times.length, capHasTimeEl: cap ? !!cap.querySelector('.tbl-time') : null,
      capKids: kids.map(k => k.className),
      capH: cr ? +cr.height.toFixed(2) : null, capW: cr ? +cr.width.toFixed(2) : null,
      capOffsetH: cap ? cap.offsetHeight : null,
      capOverflow: cap ? (cap.scrollWidth - cap.clientWidth) : null,
      nickOverflow: nick ? (nick.scrollWidth - nick.clientWidth) : null,
      centerDelta: (unionC != null && polaC != null) ? +(unionC - polaC).toFixed(2) : null,
      foto: img ? { src: (img.getAttribute('src') || '').slice(0, 22), len: (img.getAttribute('src') || '').length,
                    nat: [img.naturalWidth, img.naturalHeight] } : null,
      stamped: fit ? fit.getAttribute('data-stamped') : null,
      wmDisplay: wm ? getComputedStyle(wm).display : null,
      wmText: wm ? (wm.textContent || '').trim() : null
    };
  });
  polas.forEach((x, i) => { x.style.transform = savedTf[i]; x.style.transition = savedTr[i]; });
  const grid = document.querySelector('#view-group .tbl-grid');
  const table = document.querySelector('#view-group .tbl-table');
  const board = document.querySelector('#view-group .tbl-board');
  const tapes = Array.from(document.querySelectorAll('#view-group .tbl-tape'));
  const tabbar = document.querySelector('.tabbar');
  const cr = rg(grid), tr = rg(tabbar), tbr = rg(table);
  const capAll = items.map(x => x.capText);
  let local = null;
  try { local = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); } catch (e) { local = null; }
  const ci = (local && local.checkins && local.checkins[0]) || null;
  return {
    seats: items, seatCount: seats.length,
    timeElsTotal: document.querySelectorAll('#view-group .tbl-time').length,
    capTimeMatches: capAll.filter(t => /\d{1,2}:\d{2}/.test(t)),
    capMiddleDots: capAll.filter(t => t.indexOf('·') >= 0),
    gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null,
    tableBg: table ? getComputedStyle(table).backgroundColor : null,
    boardText: board ? (board.innerText || '').replace(/\s+/g, ' ').trim() : null,
    boardBefore: board ? getComputedStyle(board, '::before').display : null,
    boardAfter: board ? getComputedStyle(board, '::after').display : null,
    tapeCount: tapes.length, tapeDisplays: tapes.map(t => getComputedStyle(t).display),
    activeTab: document.querySelector('.tab.is-active') ? document.querySelector('.tab.is-active').textContent.trim() : '',
    tabs: Array.from(document.querySelectorAll('.tabbar .tab')).map(t => t.textContent.trim()),
    todayHidden: document.getElementById('view-today') ? document.getElementById('view-today').hidden : null,
    groupHidden: document.getElementById('view-group') ? document.getElementById('view-group').hidden : null,
    toast: document.getElementById('toast') ? document.getElementById('toast').textContent.trim() : '',
    docH: Math.round(document.documentElement.scrollHeight), innerH: innerHeight,
    sw: document.documentElement.scrollWidth, vw: innerWidth, scrollY: scrollY,
    gridTop: cr ? +cr.top.toFixed(1) : null, tableTop: tbr ? +tbr.top.toFixed(1) : null,
    gapGridTab: (cr && tr) ? +(tr.top - cr.bottom).toFixed(2) : null,
    checkin: ci ? { id: ci.id, stamped: ci.stamped, photoLen: (ci.photo || '').length, offtime: !!ci.offtime,
                    taken_at: ci.taken_at || '', reward: ci.reward || '', date: ci.date || '' } : null
  };
}"""


def centered(seat, tol=1.2):
    cd = seat.get("centerDelta")
    return cd is not None and abs(cd) <= tol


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
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:4000]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:700]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(220)
        page.screenshot(path=str(SHOTS / name))

    def new_ctx(browser, vw=360, vh=780, rows=None, tag="", clock=None, cam_fail=False):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(CAM_INIT + NATIVE_INIT)
        if cam_fail:
            # 통제 사진 파일 업로드 경로(getUserMedia 실패 → fallback 파일 버튼)를 쓰기 위한 모의 거부
            ctx.add_init_script("(() => { try { navigator.mediaDevices.getUserMedia = function () { return Promise.reject(new Error('qa-no-cam')); }; } catch (e) {} })()")
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (js_errors.append(tag + "console:" + m.text) if m.type == "error" else None))
        api = V73.MockAPI(rows if rows is not None else [])
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        page.route("**/abacus.jasoncameron.dev/**", V73.MockAbacus().handle)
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

    def snap_wake(page):
        page.locator('[data-action="openWakeMission"]').click()
        page.wait_for_timeout(500)
        page.locator('.sheet [data-action="wakeCameraOpen"]').click()
        page.wait_for_selector("#wakeCamVideo", timeout=6000)
        page.wait_for_timeout(800)
        page.locator('.sheet [data-action="wakeCamSnap"]').click()
        page.wait_for_timeout(1500)

    def close_gift(page):
        for sel in (".gift-ok", '[data-action="closeGift"]'):
            if page.locator(sel).count():
                try:
                    page.locator(sel).first.click(force=True)
                    page.wait_for_timeout(700)
                    return True
                except Exception as e:
                    js_errors.append("gift:" + str(e))
        return False

    def cafe_ready(page):
        try:
            page.wait_for_selector("#view-group .tbl-seat.is-seated", timeout=6000)
        except Exception:
            pass
        page.wait_for_timeout(650)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ============ A1. 360×780 — 본인(카메라 인증 저장) + 다른 사람 1명 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[row(501, "아침햇살", "06:42", cheers=2)], clock=dt(6, 48, 20), tag="A1:")
            onboard(page)
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1500)
            pa0 = page.evaluate(CAPTION_JS)
            auto_ok = (pa0["activeTab"] == "아침카페" and pa0["todayHidden"] is True and pa0["toast"] == TOAST_DONE)
            close_gift(page)
            cafe_ready(page)
            p1 = page.evaluate(CAPTION_JS)
            mine, other = (p1["seats"] + [{}, {}])[:2]
            ok1 = (
                auto_ok and p1["seatCount"] == 2 and p1["tabs"] == ["오늘", "아침카페"] and p1["groupHidden"] is False
                and "is-mine" in mine.get("cls", "") and "is-mine" not in other.get("cls", "")
                and mine.get("nick") == "룩말♡" and mine.get("me") == "나" and mine.get("hasDot") is True
                and mine.get("capKids") == ["tbl-dot", "tbl-nick", "tbl-me"]
                and mine.get("timeCount") == 0 and mine.get("capHasTimeEl") is False
                and mine.get("capText") == "룩말♡나" and "tbl-time" not in (mine.get("capHtml") or "")
                and other.get("nick") == "아침햇살" and other.get("me") is None and other.get("hasDot") is False
                and other.get("capKids") == ["tbl-nick"] and other.get("timeCount") == 0
                and other.get("capText") == "아침햇살"
                and p1["timeElsTotal"] == 0 and p1["capTimeMatches"] == [] and p1["capMiddleDots"] == []
                and centered(mine) and centered(other)
                and (mine.get("capOverflow") or 0) <= 0 and (other.get("capOverflow") or 0) <= 0
                and mine.get("capOffsetH") == 24 and other.get("capOffsetH") == 24
                and mine.get("stamped") == "1" and mine.get("wmDisplay") == "none"
                and (mine.get("foto") or {}).get("src") == "data:image/jpeg;base64"
                and (p1["checkin"] or {}).get("stamped") == 1
                and p1["tableBg"] == OAK and p1["boardBefore"] == "none" and p1["boardAfter"] == "none"
                and p1["tapeCount"] == 2 and all(d != "none" for d in p1["tapeDisplays"])
                and p1["sw"] == 360 and len((p1["gridCols"] or "").split()) == 2
            )
            check("A1 360×780 카메라 인증 저장 → 아침카페 자동 이동 · 본인 카드 캡션 '● 룩말♡ [나]' · 다른 사람 카드 '아침햇살' — 캡션 '· HH:MM' 0개(.tbl-time 0 · 시간/가운뎃점 0) · 두 캡션 모두 가운데 정렬(±1.2px) · 한 줄 넘침 0 · 사진 각인 유지(data-stamped=1 · 오버레이 워터마크 숨김) · 밝은 오크 · 전광판 테이프 제거 · 스와이프 넘침 0 · 토스트 '오늘 성공! 🌅'",
                  ok1, {"auto": [auto_ok, pa0["activeTab"], pa0["todayHidden"], pa0["toast"]], "mine": mine, "other": other,
                        "timeElsTotal": p1["timeElsTotal"], "capTimeMatches": p1["capTimeMatches"], "capMiddleDots": p1["capMiddleDots"],
                        "grid": p1["gridCols"], "tableBg": p1["tableBg"], "board": [p1["boardBefore"], p1["boardAfter"], p1["tapeCount"]],
                        "checkin": p1["checkin"], "sw": p1["sw"], "docH": p1["docH"], "innerH": p1["innerH"]})
            shot(page, "a1-cafe-caption-360.png")

            # ---- v78 회귀: 같은 360 컨텍스트에서 오늘 탭 도장판 6색 ----
            logs = [{"date": "2026-12-%02d" % (20 + i), "log": V78.stamp_log(i + 1)} for i in range(6)]
            page.evaluate(V78.SEED_JS, {"logs": logs, "currentLevel": None, "createdAt": None})
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(650)
            if page.locator(".tab[data-view='today']").count():
                page.locator(".tab[data-view='today']").click()
                page.wait_for_timeout(400)
            pb = page.evaluate(V78.BOARD78_JS)
            layout_ok = (pb["docH"] == 780 and pb["scrollY"] == 0 and pb["sw"] == 360
                         and abs(pb["gapCardTab"] - 14) <= 0.5 and pb["cardOverflow"] == 0 and pb["tabbarH"] == 65)
            okb = (
                pb["doneCount"] == 6 and pb["doneTones"] == ["0", "1", "2", "3", "4", "5"]
                and pb["doneColors"] == V78.RGB and len(set(pb["doneColors"])) == 6
                and pb["nextIndex"] == 6 and pb["wcCount"] == "6 / 66일"
                and pb["courseChildren"] == ["wc-count", "wc-grid", "wc-labels"] and pb["legendWords"] == []
                and pb["labels"] == ["6일", "30일", "30일"] and layout_ok
            )
            check("B1 360×780 v78 회귀 — 66일 도장판 6일(1→6단계) 6색 그라데이션(피치→포레스트) 유지 · 범례 0 · '6 / 66일' · 스크롤 0 · 카드↔탭바 14px · 카드 넘침 0",
                  okb, {"tones": pb["doneTones"], "colors": pb["doneColors"], "next": pb["nextIndex"], "count": pb["wcCount"],
                        "course": pb["courseChildren"], "labels": pb["labels"], "layout": [pb["docH"], pb["scrollY"], pb["sw"], pb["gapCardTab"], pb["cardOverflow"], pb["tabbarH"]]})
            shot(page, "b1-stamps-360.png")
            ctx.close()

            # ============ A2. 390×844 — 통제한 원본 사진(720×960 업로드) → 각인 픽셀 확인 + 다른 사람 2명(긴 닉네임) ============
            src = SHOTS / "_src_720x960.jpg"
            V74.make_src_photo(720, 960, src)
            rows2 = [row(511, "아침햇살처럼긴닉네임", "06:40", cheers=1), row(512, "커피콩", "06:41")]
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=rows2, clock=dt(6, 47, 20), tag="A2:", cam_fail=True)
            onboard(page, nick="룩말♡")
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_timeout(700)
            if not page.locator("#wakeCapture").count():
                page.locator('[data-action="wakeCameraOpen"]').click(timeout=4000)
                page.wait_for_selector("#wakeCapture", timeout=6000)
                page.wait_for_timeout(400)
            has_file = page.locator("#wakeCapture").count() > 0
            if has_file:
                page.set_input_files("#wakeCapture", str(src))
                page.wait_for_selector(".wake-prev img", timeout=8000)
                page.wait_for_timeout(500)
            page.locator('.sheet [data-action="wakeMissionDone"]').click(timeout=8000)
            page.wait_for_timeout(1700)
            close_gift(page)
            cafe_ready(page)
            p2 = page.evaluate(CAPTION_JS)
            s2 = p2["seats"]
            by = {x.get("nick"): x for x in s2}
            mine2 = by.get("룩말♡", {})
            o1 = by.get("아침햇살", {})
            o2 = by.get("커피콩", {})
            data = page.evaluate("() => { const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); const c = (t.checkins || [])[0] || {}; return c.photo || ''; }")
            st = None
            if data.startswith("data:image/jpeg;base64,"):
                raw = base64.b64decode(data.split(",", 1)[1])
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                (SHOTS / "_saved_a2.jpg").write_bytes(raw)
                st = V74.photo_stats(im)
            photo_ok = (st is not None and st["W"] == st["H"] and st["W"] == 720
                        and st["wm_n"] >= 120 and st["wm_minY"] >= int(st["H"] * 0.04) and st["wm_maxY"] <= int(st["H"] * 0.30)
                        and st["wm_minX"] >= int(st["W"] * 0.45) and st["wm_maxX"] <= st["W"] - int(st["W"] * 0.03)
                        and st["dt_n"] >= 80 and st["dt_minY"] >= int(st["H"] * 0.84) and st["dt_maxY"] <= st["H"] - int(st["H"] * 0.02)
                        and st["dt_minX"] <= int(st["W"] * 0.12))
            ok2 = (
                has_file and p2["seatCount"] == 3 and p2["timeElsTotal"] == 0
                and mine2.get("nick") == "룩말♡" and mine2.get("me") == "나" and mine2.get("capText") == "룩말♡나"
                and mine2.get("capKids") == ["tbl-dot", "tbl-nick", "tbl-me"]
                and o1.get("nick") == "아침햇살" and o1.get("me") is None and o1.get("capKids") == ["tbl-nick"]
                and o2.get("nick") == "커피콩" and o2.get("me") is None and o2.get("capKids") == ["tbl-nick"]
                and all((s.get("timeCount") == 0 and (s.get("capOverflow") or 0) <= 0 and centered(s)) for s in s2)
                and p2["capTimeMatches"] == [] and p2["capMiddleDots"] == []
                and photo_ok and mine2.get("stamped") == "1" and mine2.get("wmDisplay") == "none"
                and (mine2.get("foto") or {}).get("nat") == [720, 720]
                and p2["sw"] == 390 and p2["tableBg"] == OAK
            )
            check("A2 390×844 통제 사진(720×960) 업로드 인증 → 저장본 1:1 정사각 720×720 · 우상단 '아침나무' 워터마크·좌하단 날짜·시간 흰 픽셀 그대로(각인 유지) · 카드 3장(본인+다른 사람 2명, 긴 닉네임 '아침햇살처럼…'→'아침햇살' 말줄임) 캡션 시간 0 · 모두 가운데 정렬 · 넘침 0",
                  ok2, {"has_file": has_file, "seats": s2, "timeEls": p2["timeElsTotal"], "stats": st, "sw": p2["sw"]})
            shot(page, "a2-cafe-390.png")
            ctx.close()

            # ============ A3. 360×780 — 시간 외(10:24) 사진: 빈 링 ○ + 옅은 '나' 배지, 시간 0 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], clock=dt(10, 24, 20), tag="A3:")
            onboard(page)
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1500)
            p3a = page.evaluate(CAPTION_JS)
            off_auto = (p3a["activeTab"] == "아침카페" and p3a["toast"] == TOAST_OFF)
            close_gift(page)
            cafe_ready(page)
            p3 = page.evaluate(CAPTION_JS)
            m3 = p3["seats"][0] if p3["seats"] else {}
            ok3 = (
                off_auto and p3["seatCount"] == 1
                and "is-offtime" in m3.get("cls", "") and "is-mine" in m3.get("cls", "")
                and m3.get("hasDot") is True and m3.get("dotShadow") not in (None, "none")
                and m3.get("me") == "나" and m3.get("meBg") == ME_OFF
                and [k.split()[0] for k in (m3.get("capKids") or [])] == ["tbl-dot", "tbl-nick", "tbl-me"]
                and m3.get("capText") == "룩말♡나" and m3.get("timeCount") == 0 and m3.get("capHasTimeEl") is False
                and p3["timeElsTotal"] == 0 and p3["capTimeMatches"] == [] and p3["capMiddleDots"] == []
                and centered(m3)
                and (p3["checkin"] or {}).get("offtime") is True and p3["sw"] == 360
            )
            check("A3 360×780 시간 외(10:24) 사진 저장 → 아침카페 자동 이동 · 시간 외 토스트 · 본인 카드 '○ 룩말♡ [나]'(빈 링 점 · 옅은 '나' 배지 #A9BCA6) · 캡션 '· HH:MM' 0개 · 가운데 정렬 · 스와이프 넘침 0",
                  ok3, {"auto": [off_auto, p3a["activeTab"], p3a["toast"]], "mine": m3, "timeEls": p3["timeElsTotal"], "checkin": p3["checkin"]})
            shot(page, "a3-offtime-caption-360.png")
            ctx.close()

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
                check("H1 버전 20261228-79 — index.html ?v=20261228-79 · manifest.json ?v=20261228-79 · data.js version '20261228-79' · sw.js CACHE 'habitgarden-20261228-79'(이전 78 캐시 아님)",
                      "styles.css?v=20261228-79" in idx and "js/app.js?v=20261228-79" in idx and "?v=20261228-79" in man
                      and "version: '20261228-79'" in dat and "var CACHE = 'habitgarden-20261228-79'" in swj
                      and "habitgarden-20261228-78" not in swj and "?v=20261228-78" not in idx and "?v=20261228-78" not in man,
                      [("idx79", "20261228-79" in idx), ("man79", "20261228-79" in man), ("data", "version: '20261228-79'" in dat),
                       [l for l in swj.splitlines() if "CACHE" in l][:1]])

                cap_i = appjs.find('<span class="tbl-cap">')
                cap_body = appjs[cap_i:cap_i + 600] if cap_i >= 0 else ""
                app_nc = re.sub(r'/\*.*?\*/', '', appjs, flags=re.S)
                css_nc = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
                cap_ok = (cap_i > 0 and 'tbl-time' not in app_nc and 'tbl-time' not in css_nc
                          and "'<span class=\"tbl-nick\">' + esc(nm) + '</span>' +" in cap_body
                          and "(it.mine ? '<em class=\"tbl-me\">나</em>' : '')" in cap_body
                          and "· ' + esc(tLabel)" not in cap_body)
                modal_i = appjs.find("function teamCardModalHtml(it)")
                modal_body = appjs[modal_i:modal_i + 3200] if modal_i >= 0 else ""
                modal_ok = ("esc(meta[0]) + '</b> · ' + esc(meta[1])" in modal_body and 'cm-stamp' in modal_body
                            and "teamClock(it.taken_at || it.created_at)" in modal_body)
                aria_ok = ("esc(nm) + ' · ' + esc(tLabel)" in appjs)
                check("H2 app.js 캡션 — 폴라로이드 하단 캡션에서 .tbl-time('· HH:MM') 삭제(닉네임 + '나' 배지만) · 확대 시트 '닉네임 · HH:MM · 연속 N일째'·각인 캡션 유지 · 접근성 라벨(aria-label)엔 시각 유지 · CSS .tbl-time 규칙 삭제",
                      cap_ok and modal_ok and aria_ok, {"cap": cap_ok, "modal": modal_ok, "aria": aria_ok,
                                                        "cap_body": cap_body[:260]})

                v79css = css.split("v20261228-79")[-1] if "v20261228-79" in css else ""
                v78css = css.split("v20261228-78")[-1] if "v20261228-78" in css else ""
                tones_ok = all(('.wc-cell.is-done[data-tone="%d"]{background:%s;' % (i, V78.HEX[i])) in v78css for i in range(6))
                rings_ok = all((('inset 0 0 0 %s %s,' % (V78.RING_W[i], V78.RING_HEX[i])) in v78css) for i in range(6))
                v77ok = (
                    ".today-hero.today-hero-clock{font-size:47px}" in css and ".today-level{height:26px;padding:0 12px;font-size:14px}" in css
                    and ".quest-card .actions .btn{font-size:18.5px}" in css and "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css
                    and "background-color:#E2CEAE" in css and "wake-prev-cap" not in appjs
                    and "<span>아침카페</span>" in idx and "group: '아침카페'" in dat
                    and appjs.count("goCafeAfterWakeSave();") == 2 and ".ob-step-meta{font-size:13.5px}" in css
                    and ".set-btn{font-size:16px}" in css
                    and ".tbl-board::before,.tbl-board::after{display:none;content:none}" in css
                )
                stamp_ok = ("function stampWakePhoto(src, meta, cb)" in appjs and "ctx.fillText(meta.stamp || ''" in appjs
                            and "MORNING TREE" in appjs and "Math.min(sw, sh)" in appjs
                            and "getFullYear() + '.' + pad2n(d.getMonth() + 1) + '.' + pad2n(d.getDate()) + ' ' + pad2n(d.getHours()) + ':' + pad2n(d.getMinutes())" in appjs)
                check("H3 v78 회귀 코드 유지 — 도장 6색 data-tone 0~5 + 진한 안쪽 링 · 밝은 오크 #E2CEAE · 탭 '아침카페' · 저장 후 아침카페 자동 이동(2회) · 오늘 메인 47/14·26·18.5 · 새싹 202~276 · 위저드·설정 글씨 · 전광판 테이프 제거 · 사진 1:1 크롭 각인(날짜·시간 + '아침나무/MORNING TREE' 워터마크)",
                      tones_ok and rings_ok and v77ok and stamp_ok,
                      {"tones": tones_ok, "rings": rings_ok, "v77": v77ok, "stamp": stamp_ok})
            except Exception as ex:
                check("H1–H3 버전·코드 확인", False, str(ex))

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
