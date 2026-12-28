r"""아침나무 v20261228-80 QA — 아침 전광판 닉네임 뒤 콜론(':') 제거

사용자 캡처: attachments/2026-12-28/1000015161-...jpg (아침카페 탭) — 전광판의
'룩말♡: 2027년도 아자!' 에서 ':' 를 지우고 ":빼줘" 라고 요청.

① 아침 전광판 — 콜론 0개 · 굵은 갈색 닉네임과 문구 사이 6px 간격만('룩말♡  2027년도 아자!')
   - .tbl-board-seq 자식 = <b>닉네임</b> + <span.tbl-board-msg>문구</span> (구분자 i · ': ' 없음)
   - DOM 텍스트·innerHTML·aria-label 모두 ':' 0개 · 닉네임 #8A5A2B 800 · 문구 #6E5638 600
   - 한 문장씩 오른쪽 → 왼쪽 순차 흐름 유지 · 마스킹 테이프 2개 제거 유지 · 빈 전광판 안내 유지
② v79 회귀 — 폴라로이드 하단 캡션 중복 시간('· HH:MM') 0 · 저장 후 아침카페 자동 이동 · 밝은 오크
③ v78 회귀 — 66일 도장판 시간별 6색 그라데이션(tones 0~5)
④ 버전 20261228-80 · 코드 반영 · 콘솔/JS 에러 0
· 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 방문자 카운터 절대 안 올림).

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v80.py [--base URL] [--local]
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
import wake_v74 as V74
import wake_v78 as V78
import wake_v79 as V79

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-80"
SHOTS = ROOT / "qa" / "shots" / "wake80"
OUT = ROOT / "qa" / "wake_v80.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = V73.TODAY

dt = V73.dt
NATIVE_INIT = V73.NATIVE_INIT
CAM_INIT = V71.CAM_INIT
CAPTION_JS = V79.CAPTION_JS

TOAST_DONE = V78.TOAST_DONE
OAK = "rgb(226, 206, 174)"          # #E2CEAE 밝은 오크
NICK_RGB = "rgb(138, 90, 43)"       # #8A5A2B 굵은 갈색 닉네임
MSG_RGB = "rgb(110, 86, 56)"        # #6E5638 문구
GAP = 6.0                           # 닉네임↔문구 사이 margin-right 6px


def row(rid, nick, hhmm, cheers=0, streak=3):
    return {
        "id": rid, "group_key": "wake-650", "nickname": nick,
        "message": "기상 인증 · " + hhmm + " · 커피 한 잔", "cheers": cheers,
        "days": streak, "streak": streak, "created_at": TODAY + "T" + hhmm + ":12+09:00",
        "habit_group_comments": []
    }


BOARD80_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const b = document.querySelector('#view-group .tbl-board');
  const win = b ? b.querySelector('.tbl-board-win') : null;
  const track = b ? b.querySelector('.tbl-board-track') : null;
  const seqs = b ? Array.from(b.querySelectorAll('.tbl-board-seq')) : [];
  const seq = seqs[0] || null;
  const nick = seq ? seq.querySelector('b') : null;
  const msg = seq ? seq.querySelector('.tbl-board-msg') : null;
  const ts = track ? getComputedStyle(track) : null;
  let tx = null;
  if (ts && ts.transform && ts.transform !== 'none') { const m = ts.transform.match(/matrix\(([^)]+)\)/); if (m) tx = parseFloat(m[1].split(',')[4]); }
  const ncs = nick ? getComputedStyle(nick) : null;
  const mcs = msg ? getComputedStyle(msg) : null;
  const scs = seq ? getComputedStyle(seq) : null;
  const table = document.querySelector('#view-group .tbl-table');
  const nr = nick ? nick.getBoundingClientRect() : null;
  const mr = msg ? msg.getBoundingClientRect() : null;
  const seqRaw = seq ? seq.textContent : null;
  const boardRaw = b ? b.innerText : null;
  const oleHtml = seq ? seq.innerHTML : '';
  const bTape = Array.from(document.querySelectorAll('#view-group .tbl-board .tbl-tape')).length;
  return {
    exist: !!b, cls: b ? b.className : '', n: b ? b.getAttribute('data-board-n') : null, aria: b ? b.getAttribute('aria-label') : null,
    win: rec(win), track: rec(track), tx: tx,
    tracks: b ? b.querySelectorAll('.tbl-board-track').length : 0,
    seqs: seqs.length, seqTexts: seqs.map(s => norm(s.innerText)),
    seqRaw: seqRaw, seqHtml: oleHtml,
    kids: seq ? Array.from(seq.children).map(k => k.tagName + (k.className ? '.' + k.className : '')) : [],
    nickTxt: nick ? nick.textContent : null, msgTxt: msg ? msg.textContent : null,
    nickRec: rec(nick), msgRec: rec(msg),
    gap: (nr && mr) ? +(mr.left - nr.right).toFixed(2) : null,
    nickColor: ncs ? ncs.color : null, nickWeight: ncs ? ncs.fontWeight : null, nickMarginR: ncs ? ncs.marginRight : null,
    msgColor: mcs ? mcs.color : null, msgWeight: mcs ? mcs.fontWeight : null,
    seqFont: scs ? scs.fontSize : null, seqColor: scs ? scs.color : null,
    boardText: norm(boardRaw), boardRaw: boardRaw,
    colonBoard: (boardRaw || '').split(':').length - 1,
    colonSeq: (seqRaw || '').split(':').length - 1,
    colonHtml: (oleHtml || '').split(':').length - 1,
    colonAria: ((b && b.getAttribute('aria-label')) || '').split(':').length - 1,
    dots: b ? b.querySelectorAll('.tbl-board-seq i').length : 0,
    animName: ts ? ts.animationName : null, dur: ts ? ts.transitionDuration : null, timing: ts ? ts.transitionTimingFunction : null,
    isRot: track ? track.classList.contains('is-rot') : null, isStatic: track ? track.classList.contains('is-static') : null,
    redu: !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches),
    ls: JSON.parse(localStorage.getItem('tinyme.board.v1') || 'null'),
    toast: (document.getElementById('toast') || {}).textContent || '',
    sheetOpen: !!document.querySelector('#sheetRoot .sheet'),
    boardFirstInTable: !!(b && table && table.firstElementChild === b),
    boardBefore: b ? getComputedStyle(b, '::before').display : null,
    boardAfter: b ? getComputedStyle(b, '::after').display : null,
    boardInEmpty: !!(b && b.classList.contains('is-empty')),
    pulseAnim: (b && b.classList.contains('is-empty') && track) ? getComputedStyle(track).animationName : null,
    boardTape: bTape,
    sw: document.documentElement.scrollWidth, vw: innerWidth
  };
}"""

SHEET80_JS = r"""() => {
  const s = document.querySelector('#sheetRoot .sheet');
  if (!s) return null;
  const inp = s.querySelector('#boardInput');
  return {
    kicker: s.querySelector('.sheet-kicker') ? s.querySelector('.sheet-kicker').textContent.trim() : null,
    h3: s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null,
    desc: s.querySelector('.board-say-desc') ? s.querySelector('.board-say-desc').textContent.trim() : null,
    maxlength: inp ? inp.maxLength : null,
    save: s.querySelector('[data-action="saveBoardSay"]') ? s.querySelector('[data-action="saveBoardSay"]').textContent.trim() : null
  };
}"""


def dur_sec(d):
    try:
        return float(str(d).replace("s", "").split(",")[0])
    except Exception:
        return -1


def board_basic_ok(bd, nick, msg, n=None):
    """전광판 한 문장의 v80 규칙(콜론 0 · 6px 간격 · 색/굵기 · 한 문장)을 검사합니다."""
    if not bd:
        return False
    ok = (
        bd["exist"] and bd["seqs"] == 1 and bd["tracks"] == 1 and bd["dots"] == 0
        and bd["kids"] == ["B", "SPAN.tbl-board-msg"]
        and bd["nickTxt"] == nick and bd["msgTxt"] == msg
        and bd["seqRaw"] == nick + msg
        and bd["colonBoard"] == 0 and bd["colonSeq"] == 0 and bd["colonHtml"] == 0 and bd["colonAria"] == 0
        and bd["gap"] is not None and abs(bd["gap"] - GAP) <= 0.6
        and bd["nickMarginR"] == "6px"
        and bd["nickColor"] == NICK_RGB and bd["nickWeight"] == "800"
        and bd["msgColor"] == MSG_RGB and bd["msgWeight"] == "600"
        and bd["boardFirstInTable"] and bd["boardBefore"] == "none" and bd["boardAfter"] == "none"
        and bd["boardTape"] == 0
    )
    if n is not None:
        ok = ok and bd["n"] == str(n)
    return ok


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
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:900]) if detail != "" and not ok else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(220)
        page.screenshot(path=str(SHOTS / name))

    def new_ctx(browser, vw=360, vh=780, rows=None, tag="", clock=None):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(CAM_INIT + NATIVE_INIT)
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
        page.wait_for_timeout(180)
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

    def seed_board(page, says):
        page.evaluate("(s) => localStorage.setItem('tinyme.board.v1', JSON.stringify(s))", {"says": says})

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ============ A1. 360×780 — 사용자 캡처 재현: 카메라 인증 저장 → 아침카페 자동 이동 + 전광판 '룩말♡  2027년도 아자!' ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[row(501, "아침햇살", "06:42", cheers=2)], clock=dt(6, 48, 20), tag="A1:")
            onboard(page)
            seed_board(page, [
                {"id": "x1", "nickname": "룩말♡", "message": "2027년도 아자!", "created_at": TODAY + "T16:11:00+09:00", "date": TODAY, "mine": True}
            ])
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1500)
            pa0 = page.evaluate(CAPTION_JS)
            auto_ok = (pa0["activeTab"] == "아침카페" and pa0["todayHidden"] is True and pa0["toast"] == TOAST_DONE)
            close_gift(page)
            cafe_ready(page)
            p1 = page.evaluate(CAPTION_JS)
            mine, other = (p1["seats"] + [{}, {}])[:2]
            cap_ok = (
                p1["seatCount"] == 2 and p1["tabs"] == ["오늘", "아침카페"] and p1["groupHidden"] is False
                and "is-mine" in mine.get("cls", "") and mine.get("nick") == "룩말♡" and mine.get("me") == "나" and mine.get("hasDot") is True
                and mine.get("capText") == "룩말♡나" and mine.get("timeCount") == 0 and mine.get("capHasTimeEl") is False
                and other.get("nick") == "아침햇살" and other.get("me") is None and other.get("capText") == "아침햇살"
                and p1["timeElsTotal"] == 0 and p1["capTimeMatches"] == [] and p1["capMiddleDots"] == []
                and V79.centered(mine) and V79.centered(other)
                and p1["tableBg"] == OAK and p1["sw"] == 360 and len((p1["gridCols"] or "").split()) == 2
            )
            # 전광판 — 흐른 지 가 버퍼 안에서 측정 → 1초 뒤 왼쪽 이동 확인
            b0 = page.evaluate(BOARD80_JS)
            page.wait_for_timeout(1000)
            b1 = page.evaluate(BOARD80_JS)
            board_ok = (
                board_basic_ok(b0, "룩말♡", "2027년도 아자!", n=1)
                and b0["isRot"] is True and b0["timing"] == "linear" and 5.5 <= dur_sec(b0["dur"]) <= 16.0
                and b0["tx"] is not None and b1["tx"] is not None and b1["tx"] <= b0["tx"] - 20
                and b0["seqFont"] == "12.5px" and b0["seqColor"] == MSG_RGB
                and b0["sw"] == 360
            )
            # 사용자 캡처처럼 '룩말♡: 2027년도 아자!' 였다면 이제 콜론 없이 '룩말♡  2027년도 아자!' 로 보입니다.
            check("A1 360×780 카메라 인증 저장 → 아침카페 자동 이동 · 전광판 '룩말♡  2027년도 아자!' — 콜론 0개(텍스트·HTML·aria) · <b>닉네임</b>+<span.tbl-board-msg>문구</span> · 간격 6px(±0.6) · 닉네임 #8A5A2B 800 · 문구 #6E5638 600 · 한 문장씩 오른쪽→왼쪽 흐름(선형 · 8~16초 · 자동 이동 후 측정한 남은 시간 %.2fs) · 테이프 0 · v79 폴라로이드 캡션 시간 0·가운데 정렬·밝은 오크 유지" % dur_sec(b0["dur"]),
                  auto_ok and cap_ok and board_ok,
                  {"auto": [auto_ok, pa0["activeTab"], pa0["todayHidden"], pa0["toast"]], "cap": cap_ok, "board": board_ok,
                   "b0": {k: b0.get(k) for k in ("n", "seqs", "kids", "nickTxt", "msgTxt", "seqRaw", "gap", "nickMarginR", "nickColor", "nickWeight", "msgColor", "msgWeight", "colonBoard", "colonSeq", "colonHtml", "colonAria", "dur", "timing", "tx", "seqFont", "seqColor", "isRot")},
                   "b1tx": b1.get("tx"), "capMine": mine.get("capText"), "timeEls": p1["timeElsTotal"], "tableBg": p1["tableBg"], "sw": p1["sw"]})
            shot(page, "a1-board-nocolon-360.png")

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

            # ============ A2. 390×844 — 두 사람·옛 내 글 정리 → 한 문장씩 흐름(다음 문장도 콜론 0 · 긴 닉네임 4자 말줄임) ============
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=[], clock=dt(6, 47, 20), tag="A2:")
            onboard(page, nick="룩말♡")
            page.wait_for_timeout(2300)   # 온보딩 토스트가 사라진 뒤
            seed_board(page, [
                {"id": "y2", "nickname": "룩말♡", "message": "2027년도 아자!", "created_at": TODAY + "T16:11:00+09:00", "date": TODAY, "mine": True},
                {"id": "y1", "nickname": "룩말♡", "message": "옛 내 문장", "created_at": TODAY + "T15:00:00+09:00", "date": TODAY},
                {"id": "o2", "nickname": "아침햇살처럼긴닉네임", "message": "좋은 아침이에요", "created_at": TODAY + "T06:40:00+09:00", "date": TODAY},
            ])
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(80)
            m0 = page.evaluate(BOARD80_JS)
            page.wait_for_timeout(1000)
            m1 = page.evaluate(BOARD80_JS)
            ls2 = (m0["ls"] or {}).get("says", [])
            # 첫 문장(내 최신 글)이 빠져나가면 다음 문장이 오른쪽에서 나옴
            switched, sw_elapsed, sw_state = False, None, None
            t_start = datetime.datetime.now()
            while (datetime.datetime.now() - t_start).total_seconds() < 16:
                page.wait_for_timeout(200)
                bs = page.evaluate(BOARD80_JS)
                if bs["seqRaw"] and bs["seqRaw"] != m0["seqRaw"]:
                    switched, sw_elapsed, sw_state = True, (datetime.datetime.now() - t_start).total_seconds() + 1.08, bs
                    break
            shot(page, "a2-board-next-390.png")
            ok2 = (
                board_basic_ok(m0, "룩말♡", "2027년도 아자!", n=2)
                and [x.get("id") for x in ls2] == ["y2", "o2"]
                and m0["track"]["l"] >= m0["win"]["r"] - 70 and m0["track"]["l"] <= m0["win"]["r"] + 12
                and m0["tx"] is not None and m1["tx"] is not None and m1["tx"] <= m0["tx"] - 20
                and m0["timing"] == "linear" and 8.0 <= dur_sec(m0["dur"]) <= 16.0
                and m0["sw"] == 390
                and switched and sw_state is not None and 8.0 <= (sw_elapsed or 0) <= 14.5
                and board_basic_ok(sw_state, "아침햇살", "좋은 아침이에요", n=2)
                and sw_state["track"]["l"] >= sw_state["win"]["r"] - 70
                and sw_state["seqs"] == 1
            )
            check("A2 390×844 두 사람 전광판 — 옛 내 글 자동 정리(저장소 2개: y2·o2) · 첫 문장 '룩말♡  2027년도 아자!' 콜론 0·간격 6px·오른쪽 끝에서 출발해 왼쪽으로 이동 · ~%.1f초 뒤 다음 문장 '아침햇살  좋은 아침이에요'(긴 닉네임 4자 말줄임)로 교체·콜론 0·간격 6px·오른쪽 끝에서 시작 · 선형 8~16초(%.2fs) · 가로 넘침 0" % ((sw_elapsed or -1), dur_sec(m0["dur"])),
                  ok2,
                  {"m0": {k: m0.get(k) for k in ("n", "kids", "seqRaw", "gap", "colonBoard", "colonAria", "dur", "timing", "tx", "track", "win", "sw")}, "lsIds": [x.get("id") for x in ls2],
                   "m1tx": m1.get("tx"), "switched": switched, "sw_elapsed": sw_elapsed,
                   "sw": None if (not switched or sw_state is None) else {k: sw_state.get(k) for k in ("seqRaw", "nickTxt", "msgTxt", "gap", "colonBoard", "colonAria", "seqs", "track", "win")}})
            ctx.close()

            # ============ A3. 360×780 — 빈 전광판 안내 유지 → 시트에서 올리기 → 새 문장 콜론 0 · 본인 글 1개 덮어쓰기 ============
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], clock=dt(6, 46, 20), tag="A3:")
            onboard(page)
            page.wait_for_timeout(2300)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(600)
            be = page.evaluate(BOARD80_JS)
            empty_ok = (be["boardInEmpty"] and be["seqs"] == 1 and "여기를 눌러 오늘 아침 한마디 남기기" in (be["seqTexts"][0] if be["seqTexts"] else "")
                        and be["pulseAnim"] == "tblBoardPulse" and be["tracks"] == 1 and be["colonBoard"] == 0 and be["boardTape"] == 0)
            shot(page, "a3-board-empty-360.png")

            page.locator(".tbl-board").click()
            page.wait_for_timeout(450)
            sh = page.evaluate(SHEET80_JS)
            sheet_ok = (sh is not None and sh["kicker"] == "아침 전광판" and sh["h3"] == "오늘 아침 한마디"
                        and sh["desc"] == "테이블 위 전광판에 짧게 흘러요" and sh["maxlength"] == 30 and sh["save"] == "올리기")
            page.fill("#boardInput", "새 문장 등록")
            page.wait_for_timeout(120)
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(180)
            s0 = page.evaluate(BOARD80_JS)
            page.wait_for_timeout(1000)
            s1 = page.evaluate(BOARD80_JS)
            ls_s0 = (s0["ls"] or {}).get("says", [])
            mine_s0 = [x for x in ls_s0 if x.get("mine") is True or x.get("nickname") == "룩말♡"]
            save_ok = (
                sheet_ok and board_basic_ok(s0, "룩말♡", "새 문장 등록", n=1)
                and len(mine_s0) == 1 and mine_s0[0].get("message") == "새 문장 등록" and mine_s0[0].get("mine") is True
                and "전광판에 올렸어요" in s0["toast"]
                and s0["track"]["l"] >= s0["win"]["r"] - 90 and s0["track"]["l"] <= s0["win"]["r"] + 12
                and s0["tx"] is not None and s1["tx"] is not None and s1["tx"] <= s0["tx"] - 20
                and 8.0 <= dur_sec(s0["dur"]) <= 16.0 and s0["timing"] == "linear"
            )
            shot(page, "a3-board-saved-360.png")

            # 두 번째 올리기 — 본인 글은 항상 최신 1개로 덮어쓰기
            page.locator(".tbl-board").click()
            page.wait_for_timeout(420)
            page.fill("#boardInput", "두번째 등록")
            page.wait_for_timeout(120)
            page.locator('[data-action="saveBoardSay"]').click()
            page.wait_for_timeout(600)
            s2 = page.evaluate(BOARD80_JS)
            ls_s2 = (s2["ls"] or {}).get("says", [])
            mine_s2 = [x for x in ls_s2 if x.get("mine") is True or x.get("nickname") == "룩말♡"]
            overwrite_ok = (
                board_basic_ok(s2, "룩말♡", "두번째 등록", n=1)
                and len(ls_s2) == 1 and len(mine_s2) == 1 and mine_s2[0].get("message") == "두번째 등록"
            )
            check("A3 360×780 빈 전광판 안내 유지('여기를 눌러 오늘 아침 한마디 남기기'·맥박) → 입력 시트('아침 전광판 · 오늘 아침 한마디 · 테이블 위 전광판에 짧게 흘러요 · maxlength 30 · 올리기') → 올리기 '룩말♡  새 문장 등록' 콜론 0·간격 6px·오른쪽 끝에서 출발해 왼쪽 이동·토스트 '전광판에 올렸어요.' → 다시 올리기 '두번째 등록'으로 본인 글 1개만 유지(1개 · n=1)",
                  empty_ok and save_ok and overwrite_ok,
                  {"empty": [be["boardInEmpty"], be["seqTexts"], be["pulseAnim"]], "sheet": sh, "save": save_ok,
                   "s0": {k: s0.get(k) for k in ("n", "seqRaw", "gap", "colonBoard", "colonHtml", "colonAria", "toast", "track", "win", "tx", "dur")} if s0 else None,
                   "s1tx": s1.get("tx"), "overwrite": overwrite_ok, "ls_s2": [x.get("message") for x in ls_s2], "seq_s2": s2.get("seqRaw")})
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
                check("H1 버전 20261228-80 — index.html ?v=20261228-80 · manifest.json ?v=20261228-80 · data.js version '20261228-80' · sw.js CACHE 'habitgarden-20261228-80'(이전 79 캐시 아님)",
                      "styles.css?v=20261228-80" in idx and "js/app.js?v=20261228-80" in idx and "?v=20261228-80" in man
                      and "version: '20261228-80'" in dat and "var CACHE = 'habitgarden-20261228-80'" in swj
                      and "habitgarden-20261228-79" not in swj and "?v=20261228-79" not in idx and "?v=20261228-79" not in man,
                      [("idx80", "20261228-80" in idx), ("man80", "20261228-80" in man), ("data", "version: '20261228-80'" in dat),
                       [l for l in swj.splitlines() if "CACHE" in l][:1]])

                app_nc = re.sub(r"/\*.*?\*/", "", appjs, flags=re.S)
                css_nc = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
                bi = app_nc.find("function boardItemHtml(it)")
                body = app_nc[bi:bi + 500] if bi >= 0 else ""
                item_ok = (bi > 0 and "'<b>' + esc(teamFirstName(it.nickname || '익명')) + '</b>' +" in body
                           and "'<span class=\"tbl-board-msg\">' + esc(it.message) + '</span>'" in body
                           and "</b>: " not in body and ": ' + esc(it.message)" not in body)
                old_aria = "teamFirstName(x.nickname || '익명') + ': ' + String(x.message || '')"
                new_aria = "teamFirstName(x.nickname || '익명') + ' ' + String(x.message || '')"
                aria_ok = (old_aria not in app_nc and new_aria in app_nc and "</b>: " not in app_nc)
                css_ok = (".tbl-board-seq b{font-weight:800;color:#8A5A2B;margin-right:6px}" in css_nc
                          and ".tbl-board-seq .tbl-board-msg{font-weight:600;color:#6E5638}" in css_nc)
                check("H2 app.js 전광판 — boardItemHtml 이 '<b>닉네임</b>: 문구'에서 콜론을 빼고 '<b>닉네임</b><span class=\"tbl-board-msg\">문구</span>'로 · aria-label 문장 이어 붙이기도 ': ' 대신 공백 · CSS .tbl-board-seq b margin-right:6px + .tbl-board-msg 색/굵기",
                      item_ok and aria_ok and css_ok, {"item": item_ok, "aria": aria_ok, "css": css_ok, "body": body[:260]})

                tones_ok = all(('.wc-cell.is-done[data-tone="%d"]{background:%s;' % (i, V78.HEX[i])) in css_nc for i in range(6))
                rings_ok = all((('inset 0 0 0 %s %s,' % (V78.RING_W[i], V78.RING_HEX[i])) in css_nc) for i in range(6))
                cap_ok = ('tbl-time' not in app_nc and 'tbl-time' not in css_nc
                          and "'<span class=\"tbl-nick\">' + esc(nm) + '</span>' +" in appjs
                          and "(it.mine ? '<em class=\"tbl-me\">나</em>' : '')" in appjs)
                v_reg = (
                    ".today-hero.today-hero-clock{font-size:47px}" in css and ".today-level{height:26px;padding:0 12px;font-size:14px}" in css
                    and ".quest-card .actions .btn{font-size:18.5px}" in css and "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css
                    and "background-color:#E2CEAE" in css and "wake-prev-cap" not in appjs
                    and "<span>아침카페</span>" in idx and "group: '아침카페'" in dat
                    and appjs.count("goCafeAfterWakeSave();") == 2 and ".ob-step-meta{font-size:13.5px}" in css
                    and ".set-btn{font-size:16px}" in css
                    and ".tbl-board::before,.tbl-board::after{display:none;content:none}" in css
                    and "function startBoardRotator()" in appjs and ".tbl-board-track.is-rot{animation:none;" in css
                    and "function boardSave(message)" in appjs and "var BOARD_PLACEHOLDER = '여기를 눌러 오늘 아침 한마디 남기기';" in appjs
                )
                stamp_ok = ("function stampWakePhoto(src, meta, cb)" in appjs and "MORNING TREE" in appjs
                            and "Math.min(sw, sh)" in appjs
                            and "getFullYear() + '.' + pad2n(d.getMonth() + 1) + '.' + pad2n(d.getDate()) + ' ' + pad2n(d.getHours()) + ':' + pad2n(d.getMinutes())" in appjs)
                check("H3 회귀 코드 유지 — v79 폴라로이드 캡션 .tbl-time 제거·저장 후 아침카페 자동 이동(2회) · v78 도장 6색 data-tone 0~5 + 진한 안쪽 링 · 밝은 오크 #E2CEAE · 탭 '아침카페' · 오늘 메인 47/14·26·18.5 · 새싹 202~276 · 위저드·설정 글씨 · v74 전광판 한 문장씩 순차 회전(startBoardRotator)·본인 글 덮어쓰기(boardSave) · 빈 전광판 안내 · 테이프 제거 · 사진 1:1 크롭 각인(날짜·시간 + '아침나무/MORNING TREE' 워터마크)",
                      tones_ok and rings_ok and cap_ok and v_reg and stamp_ok,
                      {"tones": tones_ok, "rings": rings_ok, "cap": cap_ok, "vreg": v_reg, "stamp": stamp_ok})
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
