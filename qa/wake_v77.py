r"""아침나무 v20261228-77 QA —
① 기상 인증 사진 저장 후 아침카페 자동 이동 (사용자 요청 "사진찍으면바로 까페로넘어가게하자")
   - 시간 외('기록 저장하기') / 시간 내('기상 인증 완료') 둘 다: 시트가 닫히고 기존 토스트가 뜨며
     아침카페 탭('6:50 테이블')으로 자동 전환 — 내 폴라로이드(방금 찍은 사진)가 테이블 첫 자리에서 바로 보임(뷰포트 안).
   - 오늘 탭으로 돌아가면 도장·'오늘도 성공했어요!' / '늦었지만 함께한 아침'이 그대로 반영.
   - 시트 × 닫기 · 이미 오늘 성공한 뒤 다시 저장은 이동하지 않음.
② 온보딩·수정 위저드 1/4~4/4 + 설정 화면 작은 글씨 확대 (사용자 캡처 1000015147 · "설정도 조그마한글씨는 키워보자" · "각각설정다")
   - 1/4 1/4라벨 13.5 · 리드 16 · 지금/목표 14 · 오전 13.5 · 6:50 22.5 · -10분/+10분 14 · 큰 오전 17 · 6:50→6:00·6단계 14.5 · 다음 18.5
   - 2/4 1단계 라벨 12/12.5 · 단계 문구 14.5/15 · 66일 완성 흐름 제목 15 · 합계 13.5 · 막대 13.5 · 단계명 14 · 시각 15 · 설명 12/12.5 · 다음 18.5
   - 3/4 닉네임 17.5 · 입력 16 · 기상송 13.5 · 알람 사용 16/14 · 노란 안내 14/14.5 한 줄 · 곡 제목 16 · 부제 13.5 · 미리듣기 14 · 하단 안내 14
   - 4/4 제목 17.5 · 환경 안내 14.5 · 입력 15.5 · + 추가 15 · 저장 버튼 18.5
   - 설정 브랜드 13.5 · 섹션 제목 13.5 · 데이터 버튼 16 · 행 16/15 · 배지 12.5 · 지원 제목 15 · 설명 14 · 하단 문구 14.5
   - 360×780 · 390×844 · 412×915 모두 가로 넘침·잘림·겹침 0. 오늘 메인 화면(v76) 글씨 크기는 그대로.
③ v76 회귀 — 미리보기 정리·1:1 꽉 채움 · 오늘 카드 글씨/레이아웃 · 밝은 오크 아침카페 · 버전 20261228-77.
· 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 방문자 카운터 절대 안 올림).

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v77.py [--base URL] [--local]
"""
import argparse
import datetime
import json
import pathlib
import sys
import urllib.request

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wake_v73 as V73
import wake_v75 as V75
import wake_v76 as V76
import wake_v71 as V71

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-77"
SHOTS = ROOT / "qa" / "shots" / "wake77"
OUT = ROOT / "qa" / "wake_v77.json"
KST = datetime.timezone(datetime.timedelta(hours=9))

dt = V73.dt
PHOTOS = V73.PHOTOS
OFFTIME_LOG = V73.OFFTIME_LOG
CAM_INIT = V71.CAM_INIT
NATIVE_INIT = V73.NATIVE_INIT

TITLE_OFF = "늦었지만 함께한 아침"
TITLE_DONE = "오늘도 성공했어요!"
SUB_OFF = "도장 없이 아침카페에 올라갔어요"
TOAST_OFF = "시간 외라 도장 없이 아침카페에 올렸어요."
TOAST_DONE = "오늘 성공! 🌅"
TOAST_ALREADY = "오늘은 이미 기상 인증을 마쳤어요."

CAFE77_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const q = s => document.querySelector(s);
  const today = document.getElementById('view-today'), group = document.getElementById('view-group');
  const tab = document.querySelector('.tab.is-active');
  const seat = document.querySelector('#view-group .tbl-seat.is-mine');
  const img = seat ? seat.querySelector('.cafe-photo') : null;
  const toastEl = document.getElementById('toast');
  const gift = q('.gift-layer');
  const table = q('.tbl-table'), tcs = table ? getComputedStyle(table) : null;
  const topbar = q('.topbar');
  const r = rec(seat);
  const topB = topbar ? +topbar.getBoundingClientRect().bottom.toFixed(1) : 0;
  return {
    todayHidden: today ? today.hidden : null, groupHidden: group ? group.hidden : null,
    activeTab: tab ? tab.textContent.trim() : null, activeView: tab ? tab.getAttribute('data-view') : null,
    title: q('#teamHead .tbl-title') ? q('#teamHead .tbl-title').textContent.replace(/\s+/g, ' ').trim() : null,
    count: q('#teamHead .tbl-count') ? q('#teamHead .tbl-count').textContent.replace(/\s+/g, ' ').trim() : null,
    headHidden: q('#teamHead') ? q('#teamHead').hidden : null,
    seated: document.querySelectorAll('#view-group .tbl-seat.is-seated').length,
    mine: !!seat, mineCls: seat ? seat.className : '', meTxt: seat && seat.querySelector('.tbl-me') ? seat.querySelector('.tbl-me').textContent.trim() : null,
    mineCap: seat && seat.querySelector('.tbl-cap') ? seat.querySelector('.tbl-cap').textContent.replace(/\s+/g, ' ').trim() : null,
    minePhoto: img ? String(img.getAttribute('src') || '').slice(0, 23) : '', mineNat: img ? [img.naturalWidth, img.naturalHeight] : null,
    mineStamped: seat && seat.querySelector('.ph-fit') ? seat.querySelector('.ph-fit').getAttribute('data-stamped') : null,
    mineRect: r, topbarB: topB,
    mineInView: r ? (r.t >= topB - 0.5 && r.b <= innerHeight + 0.5 && r.l >= 0 && r.r <= innerWidth + 0.5) : false,
    mineVisibleArea: r ? +Math.max(0, Math.min(r.b, innerHeight) - Math.max(r.t, 0)).toFixed(1) : 0,
    sheetOn: !!q('#sheetRoot .sheet.is-on'), sheetAny: !!q('#sheetRoot .sheet'),
    toast: toastEl ? toastEl.textContent.trim() : '', toastOn: toastEl ? toastEl.classList.contains('is-on') : false,
    giftAny: !!gift, giftOpen: !!gift && gift.classList.contains('is-open'), giftReady: !!gift && gift.classList.contains('is-ready'),
    giftReward: gift && gift.querySelector('.gift-reward') ? gift.querySelector('.gift-reward').textContent.trim() : null,
    tableBg: tcs ? tcs.backgroundColor : null,
    tablePreview: table ? (table.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 140) : '',
    scrollY: scrollY, sw: document.documentElement.scrollWidth, vw: innerWidth, innerH: innerHeight,
    gridCols: q('.tbl-grid') ? getComputedStyle(q('.tbl-grid')).gridTemplateColumns : null,
    cupCount: document.querySelectorAll('.tbl-cup-zone .tbl-seat.is-empty').length,
    tabs: Array.from(document.querySelectorAll('.tabbar .tab')).map(t => t.textContent.trim()),
    boardInTable: !!(q('.tbl-table') && q('.tbl-board') && q('.tbl-table').contains(q('.tbl-board'))),
    boardTape: q('.tbl-board') ? (getComputedStyle(q('.tbl-board'), '::before').display + '|' + getComputedStyle(q('.tbl-board'), '::after').display) : null,
    polaTapeCount: document.querySelectorAll('.tbl-tape').length,
    todayLog: (() => { try { const s = JSON.parse(localStorage.getItem('tinyme.v1')); const h = s.habits[0]; return (h.logs || {})['2026-12-28'] || null; } catch (e) { return null; } })(),
    teamLocal: (() => { try { const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}'); return (t.checkins || []).map(c => ({ id: c.id, group_key: c.group_key, mine: !!c.mine, offtime: !!c.offtime, stamped: !!c.stamped, hasPhoto: !!c.photo, target: c.target, reward: c.reward })); } catch (e) { return []; } })()
  };
}"""

OB77_JS = r"""() => {
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return {t:+b.top.toFixed(2), b:+b.bottom.toFixed(2), l:+b.left.toFixed(2), r:+b.right.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2)}; };
  const pick = sel => Array.from(document.querySelectorAll('#overlayRoot ' + sel)).filter(el => el.getClientRects().length).map(el => {
    const cs = getComputedStyle(el); const b = el.getBoundingClientRect(); const lh = parseFloat(cs.lineHeight) || (parseFloat(cs.fontSize) * 1.2);
    let tr = null; try { const rg = document.createRange(); rg.selectNodeContents(el); const rb = rg.getBoundingClientRect(); tr = {l:+rb.left.toFixed(2), r:+rb.right.toFixed(2), t:+rb.top.toFixed(2), b:+rb.bottom.toFixed(2)}; } catch (e) {}
    return { txt: el.textContent.replace(/\s+/g, ' ').trim().slice(0, 60), fs: +parseFloat(cs.fontSize).toFixed(2), lh: +lh.toFixed(2),
      rect: rec(el), tr: tr, w:+b.width.toFixed(2), h:+b.height.toFixed(2), sw: el.scrollWidth, cw: el.clientWidth, sh: el.scrollHeight, ch: el.clientHeight,
      lines: +(b.height / lh).toFixed(2), ws: cs.whiteSpace, tag: el.tagName, aria: el.getAttribute('aria-label') };
  });
  const ov = document.querySelector('#overlayRoot .page-overlay');
  if (!ov) return null;
  return {
    step: ov.querySelector('.ob-step-meta b') ? ov.querySelector('.ob-step-meta b').textContent.trim() : (ov.querySelector('.ov-head h1') ? ov.querySelector('.ov-head h1').textContent.trim() : ''),
    h1: ov.querySelector('h1') ? ov.querySelector('h1').textContent.replace(/\s+/g, ' ').trim() : '',
    vw: innerWidth, vh: innerHeight, sw: document.documentElement.scrollWidth,
    ovScrollTop: ov.scrollTop, ovScrollH: ov.scrollHeight, ovClientH: ov.clientHeight,
    stepBtn: pick('.ob-step-btn'), meta: pick('.ob-step-meta b'), lead: pick('.ob .lead'),
    h1El: pick('.ob h1'), obBtn: pick('.ob-actions .btn-game, .ob-actions [data-action="obSave"]'), obQuiet: pick('.ob-actions .btn-quiet'),
    cpK: pick('.clock-pick .cp-k'), cpAp: pick('.clock-pick .cp-ap'), cpT: pick('.clock-pick .cp-t'), cpPick: pick('.clock-pick'),
    clockStep: pick('.clock-step'), clockAmpm: pick('.clock-ampm'), clockFlow: pick('.clock-flow'), clockFace: pick('.clock-face'), clockRow: pick('.clock-row'), clockCard: pick('.clock-card'), clockTime: pick('.clock-time'),
    r5lv: pick('.rule5-lv'), r5text: pick('.rule5-text'), r5step: pick('.rule5-step'), rule2: pick('.rule2'),
    roadTitle: pick('.road66-title'), roadSum: pick('.road66-sum'), roadSeg: pick('.road66-seg'), roadPhase: pick('.road66-phase'), roadTm: pick('.road66-tm'), roadNote: pick('.road66-note'), roadCols: pick('.road66-col'), roadCard: pick('.road66'), roadBar: pick('.road66-bar'), roadLegend: pick('.road66-legend'), roadHead: pick('.road66-head'),
    t3Title: pick('.t3-title'), envGuide: pick('.t3-card .env-guide'), field: pick('.field'), envInput: pick('.env-input'), envAdd: pick('.env-add'), envItem: pick('.env-item'), fieldEl: pick('.field'), t3Card: pick('.t3-card'),
    setTitle: pick('.set-title'), setRowRk: pick('.set-row .rk'), setRowSmall: pick('.set-row .rk small'), setRowRv: pick('.set-row .rv'), setRow: pick('.set-row'),
    alarmNotice: pick('.alarm-notice'), alarmNoticeTxt: pick('.alarm-notice span:last-child'), alarmMetaB: pick('.alarm-meta b'), alarmMetaSmall: pick('.alarm-meta small'), alarmPlay: pick('.alarm-play'), alarmPick: pick('.alarm-pick'), alarmRow: pick('.alarm-row'), setNote: pick('.set-note'),
    ovBrand: pick('.ov-brand'), setBtn: pick('.set-btn'), badge: pick('.unsupported .badge, .supported .badge'), supX: pick('.unsupported .x, .supported .x'), supXB: pick('.unsupported .x b, .supported .x b'), supD: pick('.unsupported .d, .supported .d'), supRow: pick('.unsupported, .supported'), empty: pick('.page-overlay .empty'), settingsHead: pick('.ov-head h1'), setSection: pick('.set-section'), setCard: pick('.set-card')
  };
}"""


def rect_hit(a, b, pad=0.5):
    if not a or not b:
        return False
    return not (a["r"] <= b["l"] + pad or b["r"] <= a["l"] + pad or a["b"] <= b["t"] + pad or b["b"] <= a["t"] + pad)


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
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:1400]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:700]) if detail != "" and not ok else ""))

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
        """보상 사진 찍기 시트 → 라이브 카메라 → 찰칵 → 미리보기."""
        page.locator('[data-action="openWakeMission"]').click()
        page.wait_for_timeout(500)
        page.locator('.sheet [data-action="wakeCameraOpen"]').click()
        page.wait_for_selector("#wakeCamVideo", timeout=6000)
        page.wait_for_timeout(800)
        page.locator('.sheet [data-action="wakeCamSnap"]').click()
        page.wait_for_timeout(1500)

    def hit(a, b, pad=0.5):
        return rect_hit(a, b, pad)

    def text_rect(it):
        return it.get("tr") or it.get("rect")

    def fs_list(items):
        return [x["fs"] for x in items]

    def small_fit(items, tol=1.0):
        bad = [x for x in items if x["sw"] > x["cw"] + tol or x["sh"] > x["ch"] + tol]
        return len(bad) == 0, bad[:2]

    def today_ok(t, vw, vh):
        exp_tree = 202 if vw <= 380 else (264 if vw <= 400 else 276)
        exp_hero = "45px" if vw <= 380 else "47px"
        if not t or not t.get("hasCard"):
            return False, {"err": "missing today"}
        ok = (
            t["docH"] == vh and t["sw"] == vw and abs(t["gapCardTab"] - 14) <= 0.5 and t["cardOverflow"] == 0
            and t["svgRatio"] == 1 and abs(t["svgW"] - exp_tree) <= 1.2 and abs(t["svgH"] - exp_tree) <= 1.2 and t["svgInside"] is True
            and t["lvM"]["fs"] == "14px" and abs(t["lv"]["h"] - 26) <= 0.6 and t["lvM"]["ws"] == "nowrap" and t["lvM"]["txt"] == "1단계"
            and t["heroM"]["fs"] == exp_hero and t["heroM"]["ws"] == "nowrap" and t["unitM"]["fs"] == "18.5px"
            and t["envM"] and t["envM"]["fs"] == "14.5px"
            and t["wcCountM"]["fs"] == "13.5px" and len(t["wcLabelsM"]) == 3 and all(x["fs"] == "12.5px" for x in t["wcLabelsM"])
            and t["btnM"]["fs"] == "18.5px" and t["editM"]["fs"] == "14px"
            and t["cells"] == 66 and t["groups"] == [6, 30, 30] and len(t["tabs"]) == 2 and t["tabbarH"] == 65
            and t["head"]["b"] <= t["tree"]["t"] + 0.5 and t["tree"]["b"] <= t["guide"]["t"] + 0.5
        )
        return ok, {k: t.get(k) for k in ("docH", "sw", "gapCardTab", "cardOverflow", "svgW", "svgRatio", "svgInside", "lvM", "heroM", "unitM", "envM", "wcCountM", "wcLabelsM", "btnM", "editM", "cells", "groups", "tabs", "tabbarH")}

    def preview76_ok(s):
        if not s or not s.get("prev") or not s.get("img"):
            return False, "missing preview"
        p, im = s["prev"], s["img"]
        ok = (
            s["capCount"] == 0 and s["offNoteCount"] == 0
            and "2026.12." not in s["txt"] and "시간 외라 도장 없이" not in s["txt"]
            and s["prevCs"]["aspect"] == "1 / 1"
            and abs(p["w"] - p["h"]) <= 0.5
            and abs((p["w"] - im["w"]) - 2.0) <= 0.6 and abs((p["h"] - im["h"]) - 2.0) <= 0.6
            and abs(s["imgFillL"] - 1.0) <= 0.3 and abs(s["imgFillR"] - 1.0) <= 0.3
            and abs(s["imgFillT"] - 1.0) <= 0.3 and abs(s["imgFillB"] - 1.0) <= 0.3
            and s["imgFit"] == "cover" and s["doneBtn"] == "기록 저장하기"
            and s["retakeM"] and s["retakeM"]["txt"] == "사진 다시 찍기" and s["pCount"] == 2 and s["sheetOverflow"] == 0
        )
        return ok, {k: s.get(k) for k in ("capCount", "offNoteCount", "prev", "img", "imgFit", "doneBtn", "retakeM", "pCount", "sheetOverflow", "txt")}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

            # ================= A. 기상 인증 저장 → 아침카페 자동 이동 =================
            # A1 360×780 시간 외(10:24) '기록 저장하기' → 아침카페 자동 이동 + 내 폴라로이드(시간 외 표시)
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=V73.feed_rows(2), clock=dt(10, 24, 20), tag="A1:")
            onboard(page)
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(900)
            s = page.evaluate(CAFE77_JS)
            ok1 = (
                s["todayHidden"] is True and s["groupHidden"] is False and s["activeView"] == "group" and s["activeTab"] == "아침카페"
                and s["headHidden"] is False and s["title"] == "6:50 테이블" and s["tabs"] == ["오늘", "아침카페"]
                and s["mine"] is True and "is-mine" in s["mineCls"] and "is-offtime" in s["mineCls"] and s["meTxt"] == "나"
                and s["minePhoto"].startswith("data:image/") and s["mineNat"] and s["mineNat"][0] > 0 and s["mineNat"][0] == s["mineNat"][1]
                and s["mineStamped"] == "1" and s["mineInView"] is True and abs(s["mineVisibleArea"] - s["mineRect"]["h"]) <= 0.6
                and s["sheetOn"] is False and s["sheetAny"] is False
                and s["toast"].startswith(TOAST_OFF) and s["toastOn"] is True
                and s["tableBg"] == "rgb(226, 206, 174)" and s["cupCount"] == 1 and s["boardInTable"] is True
                and s["boardTape"] in ("none|none", "none|", "|none")
                and s["seated"] == 3 and s["scrollY"] == 0 and s["sw"] == 360
                and s["todayLog"] and s["todayLog"].get("status") == "offtime" and s["todayLog"].get("met") is False
                and len(s["teamLocal"]) == 1 and s["teamLocal"][0]["offtime"] is True and s["teamLocal"][0]["hasPhoto"] is True
            )
            gcols = (s["gridCols"] or "").split()
            ok1 = ok1 and (len(gcols) == 2 and gcols[0] == gcols[1] and 150 <= float(gcols[0].replace("px", "")) <= 200)
            check("A1 360×780 시간 외 '기록 저장하기' → 아침카페 탭 자동 전환('6:50 테이블') · 토스트 '시간 외라 도장 없이 아침카페에 올렸어요.' · 방금 찍은 내 폴라로이드(첫 자리·사진·'나'·시간 외 표시)가 뷰포트 안에 바로 보임 · 시트 닫힘 · 밝은 오크 · 가로 넘침 0",
                  ok1, {k: s.get(k) for k in ("todayHidden", "groupHidden", "activeView", "activeTab", "title", "headHidden", "mine", "mineCls", "meTxt", "minePhoto", "mineNat", "mineStamped", "mineInView", "mineVisibleArea", "mineRect", "topbarB", "sheetOn", "sheetAny", "toast", "toastOn", "tableBg", "cupCount", "boardInTable", "boardTape", "seated", "scrollY", "sw", "gridCols", "todayLog", "teamLocal")})
            shot(page, "a1-offtime-cafe-360x780.png")
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(650)
            fa = page.evaluate(V76.TODAY76_JS)
            lh = float(str(fa["rpLineM"]["lh"]).replace("px", "")) if fa["rpLineM"] else 0
            lh2 = float(str(fa["rsubM"]["lh"]).replace("px", "")) if fa["rsubM"] else 0
            ok1t = (
                fa["hasCard"] and fa["docH"] == 780 and fa["scrollY"] == 0 and fa["sw"] == 360 and abs(fa["gapCardTab"] - 14) <= 0.5
                and "is-offtime" in (fa["rpCls"] or "") and fa["done"] == 0 and fa["actions"] == ["기상 인증하기"]
                and fa["rpLineM"]["txt"] == TITLE_OFF and fa["rpLineM"]["fs"] == "18px" and abs(fa["rpLineM"]["h"] - lh) <= 0.8
                and fa["rsubM"]["txt"] == SUB_OFF and fa["rsubM"]["fs"] == "14.5px" and abs(fa["rsubM"]["h"] - lh2) <= 0.8
                and fa["svgW"] == 202 and fa["cells"] == 66
            )
            check("A1-t 오늘 탭 복귀 — '늦었지만 함께한 아침' 18px + '도장 없이 아침카페에 올라갔어요' 14.5px · 도장 0 · '기상 인증하기' 유지 · 360×780 스크롤 0 · 카드↔탭바 14px · 새싹 202px",
                  ok1t, {k: fa.get(k) for k in ("docH", "scrollY", "sw", "gapCardTab", "rpCls", "done", "actions", "rpLineM", "rsubM", "svgW", "cells")})
            shot(page, "a1-offtime-today-360x780.png")
            ctx.close()

            # A2 390×844 시간 안(6:48) '기상 인증 완료' → 아침카페 자동 이동 + 성공 축하 선물상자 + 내 폴라로이드
            ctx, page, api = new_ctx(browser, vw=390, vh=844, rows=V73.feed_rows(4), clock=dt(6, 48, 20), tag="A2:")
            onboard(page)
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1400)
            s2a = page.evaluate(CAFE77_JS)
            ok2a = (
                s2a["todayHidden"] is True and s2a["groupHidden"] is False and s2a["activeView"] == "group" and s2a["activeTab"] == "아침카페"
                and s2a["title"] == "6:50 테이블" and s2a["count"] == "5명 함께"
                and s2a["mine"] is True and "is-mine" in s2a["mineCls"] and "is-offtime" not in s2a["mineCls"] and s2a["meTxt"] == "나"
                and s2a["minePhoto"].startswith("data:image/") and s2a["mineStamped"] == "1"
                and s2a["sheetOn"] is False and s2a["sheetAny"] is False
                and s2a["toast"] == TOAST_DONE and s2a["toastOn"] is True
                and s2a["giftAny"] is True and s2a["giftOpen"] is True and s2a["giftReward"] == "오늘의 기상, 해냈어요!"
                and s2a["seated"] == 5 and s2a["sw"] == 390
                and s2a["todayLog"] and s2a["todayLog"].get("status") == "done" and s2a["todayLog"].get("met") is True
                and len(s2a["teamLocal"]) == 1 and not s2a["teamLocal"][0]["offtime"] and s2a["teamLocal"][0]["stamped"] is True
            )
            check("A2 390×844 시간 안 '기상 인증 완료' → 시트 닫힘 + 토스트 '오늘 성공! 🌅' + 아침카페 탭 자동 전환('6:50 테이블 · 5명 함께') + 성공 선물상자('오늘의 기상, 해냈어요!')가 그 위에 뜸, 내 자리 성공 표시(시간 외 아님)",
                  ok2a, {k: s2a.get(k) for k in ("todayHidden", "groupHidden", "activeView", "activeTab", "title", "count", "mine", "mineCls", "meTxt", "minePhoto", "mineStamped", "sheetOn", "sheetAny", "toast", "toastOn", "giftAny", "giftOpen", "giftReward", "seated", "sw", "todayLog", "teamLocal")})
            page.wait_for_timeout(500)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
            page.wait_for_timeout(600)
            s2b = page.evaluate(CAFE77_JS)
            ok2b = (
                s2b["giftAny"] is False and s2b["giftOpen"] is False
                and s2b["activeView"] == "group" and s2b["activeTab"] == "아침카페" and s2b["todayHidden"] is True
                and s2b["mine"] is True and s2b["mineInView"] is True and abs(s2b["mineVisibleArea"] - s2b["mineRect"]["h"]) <= 0.6
                and s2b["minePhoto"].startswith("data:image/") and s2b["mineNat"] and s2b["mineNat"][0] > 0 and s2b["mineNat"][0] == s2b["mineNat"][1]
                and s2b["tableBg"] == "rgb(226, 206, 174)" and s2b["sheetOn"] is False and s2b["sw"] == 390
            )
            check("A2-g 선물상자 확인 닫기 → 그대로 아침카페 탭 · 방금 올린 내 폴라로이드가 테이블 맨 위 첫 자리에서 뷰포트 안에 온전히 보임(밝은 오크 · 가로 넘침 0)",
                  ok2b, {k: s2b.get(k) for k in ("giftAny", "giftOpen", "activeView", "activeTab", "todayHidden", "mine", "mineInView", "mineVisibleArea", "mineRect", "topbarB", "minePhoto", "mineNat", "tableBg", "sheetOn", "sw")})
            shot(page, "a2-done-cafe-390x844.png")
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(650)
            f2 = page.evaluate(V76.TODAY76_JS)
            ok2t = (
                f2["hasCard"] and f2["docH"] == 844 and f2["scrollY"] == 0 and f2["sw"] == 390 and abs(f2["gapCardTab"] - 14) <= 0.5
                and "is-cleared" in (f2["rpCls"] or "") and f2["done"] == 1 and f2["actions"] == []
                and f2["rpLineM"]["txt"] == TITLE_DONE and f2["rpLineM"]["fs"] == "18px"
                and abs(f2["svgW"] - 264) <= 1.2 and f2["cells"] == 66
            )
            check("A2-t 오늘 탭 복귀 — '오늘도 성공했어요!' 18px · 도장 1칸 · 버튼 없음 · 390×844 스크롤 0 · 카드↔탭바 14px · 새싹 264px",
                  ok2t, {k: f2.get(k) for k in ("docH", "scrollY", "sw", "gapCardTab", "rpCls", "done", "actions", "rpLineM", "svgW", "cells")})
            shot(page, "a2-done-today-390x844.png")
            ctx.close()

            # A3 360×780 시간 안 → 선물상자 닫은 뒤 내 폴라로이드 즉시 보임 + 오늘 탭 성공 반영
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], clock=dt(6, 48, 20), tag="A3:")
            onboard(page)
            snap_wake(page)
            page.locator('.sheet [data-action="wakeMissionDone"]').click()
            page.wait_for_timeout(1800)
            if page.locator(".gift-ok").count():
                page.locator(".gift-ok").click()
            page.wait_for_timeout(600)
            s3 = page.evaluate(CAFE77_JS)
            ok3 = (
                s3["giftAny"] is False and s3["activeView"] == "group" and s3["activeTab"] == "아침카페" and s3["todayHidden"] is True
                and s3["title"] == "6:50 테이블" and s3["count"] == "1명 함께" and s3["seated"] == 1
                and s3["mine"] is True and "is-mine" in s3["mineCls"] and "is-offtime" not in s3["mineCls"] and s3["meTxt"] == "나"
                and s3["minePhoto"].startswith("data:image/") and s3["mineStamped"] == "1"
                and s3["mineInView"] is True and abs(s3["mineVisibleArea"] - s3["mineRect"]["h"]) <= 0.6
                and s3["tableBg"] == "rgb(226, 206, 174)" and s3["cupCount"] == 1 and s3["sheetOn"] is False and s3["sw"] == 360 and s3["scrollY"] == 0
            )
            check("A3 360×780 시간 안 저장 → 선물상자 확인 뒤 아침카페 탭 · '6:50 테이블 · 1명 함께' · 내 폴라로이드(첫 자리) 뷰포트 안 · 빈 커피잔 1 · 가로 넘침 0",
                  ok3, {k: s3.get(k) for k in ("giftAny", "activeView", "activeTab", "todayHidden", "title", "count", "seated", "mine", "mineCls", "meTxt", "minePhoto", "mineStamped", "mineInView", "mineVisibleArea", "mineRect", "topbarB", "tableBg", "cupCount", "sheetOn", "sw", "scrollY")})
            shot(page, "a3-done-cafe-360x780.png")
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(650)
            f3 = page.evaluate(V76.TODAY76_JS)
            check("A3-t 360×780 오늘 탭 복귀 — '오늘도 성공했어요!' 18px · 도장 1칸 · 스크롤 0 · 카드↔탭바 14px · 새싹 202px",
                  f3["hasCard"] and f3["docH"] == 780 and "is-cleared" in (f3["rpCls"] or "") and f3["done"] == 1 and f3["actions"] == []
                  and f3["rpLineM"]["txt"] == TITLE_DONE and f3["rpLineM"]["fs"] == "18px" and abs(f3["gapCardTab"] - 14) <= 0.5 and f3["svgW"] == 202,
                  {k: f3.get(k) for k in ("docH", "rpCls", "done", "actions", "rpLineM", "gapCardTab", "svgW")})
            ctx.close()

            # A4 360×780 미리보기에서 시트 × 닫기 — 이동하지 않고 오늘 탭 유지 · 기록 저장 안 됨 · v76 미리보기 회귀
            ctx, page, api = new_ctx(browser, vw=360, vh=780, rows=[], clock=dt(10, 24, 20), tag="A4:")
            onboard(page)
            snap_wake(page)
            pv = page.evaluate(V76.SHEET76_JS)
            okp, detp = preview76_ok(pv)
            check("A4-p v76 회귀 — 미리보기: 하단 캡션·'시간 외라 도장 없이…' 0줄 · 사진 1:1 꽉 채움(좌우 띠 0px · cover) · '기록 저장하기' + '사진 다시 찍기'만 · 시트 넘침 0",
                  okp, detp)
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(650)
            s4 = page.evaluate(CAFE77_JS)
            ok4 = (
                s4["todayHidden"] is False and s4["groupHidden"] is True and s4["activeView"] == "today" and s4["activeTab"] == "오늘"
                and s4["headHidden"] is True and s4["sheetOn"] is False and s4["sheetAny"] is False
                and s4["toast"] != TOAST_OFF and s4["todayLog"] is None and len(s4["teamLocal"]) == 0
                and s4["scrollY"] == 0 and s4["sw"] == 360
            )
            check("A4 360×780 시트 × 닫기 — 아침카페로 이동하지 않고 오늘 탭 그대로 · 시간 외 토스트·기록 저장 없음(오늘 로그 없음 · 모임 인증 0)",
                  ok4, {k: s4.get(k) for k in ("todayHidden", "groupHidden", "activeView", "activeTab", "headHidden", "sheetOn", "sheetAny", "toast", "todayLog", "teamLocal", "scrollY", "sw")})
            ctx.close()

            # ================= B. 온보딩 1/4~4/4 + 설정 작은 글씨 확대 (360·390·412) =================
            for vw, vh in ((360, 780), (390, 844), (412, 915)):
                narrow = vw <= 380
                ctx, page, api = new_ctx(browser, vw=vw, vh=vh, rows=[], clock=dt(6, 48, 20), tag="B%d:" % vw)
                # --- 1/4 ---
                m1 = page.evaluate(OB77_JS)
                cp_in = all(m1["cpPick"][i]["rect"]["t"] <= k["rect"]["t"] and m1["cpPick"][i]["rect"]["b"] >= k["rect"]["b"] and m1["cpPick"][i]["rect"]["l"] <= k["rect"]["l"] and m1["cpPick"][i]["rect"]["r"] >= k["rect"]["r"] for i in (0, 1) for k in (m1["cpK"][i], m1["cpAp"][i], m1["cpT"][i]))
                ok1 = (
                    m1["step"] == "1 / 4" and m1["meta"][0]["fs"] == 13.5
                    and m1["lead"][0]["fs"] == 16 and m1["lead"][0]["sw"] <= m1["lead"][0]["cw"] + 1
                    and (m1["lead"][0]["lines"] == 1 if vw > 380 else m1["lead"][0]["lines"] <= 2.1)
                    and fs_list(m1["cpK"]) == [14, 14] and [x["txt"] for x in m1["cpK"]] == ["지금", "목표"]
                    and fs_list(m1["cpAp"]) == [13.5, 13.5] and fs_list(m1["cpT"]) == [22.5, 22.5]
                    and fs_list(m1["clockStep"]) == [14, 14] and [x["txt"] for x in m1["clockStep"]] == ["-10분", "+10분"]
                    and small_fit(m1["clockStep"])[0] and small_fit(m1["cpK"])[0] and small_fit(m1["cpAp"])[0] and small_fit(m1["cpT"])[0]
                    and cp_in
                    and not hit(m1["clockStep"][0]["rect"], m1["clockFace"][0]["rect"]) and not hit(m1["clockFace"][0]["rect"], m1["clockStep"][1]["rect"])
                    and not hit(m1["cpPick"][0]["rect"], m1["cpPick"][1]["rect"])
                    and not hit(m1["cpPick"][0]["rect"], m1["clockRow"][0]["rect"])
                    and m1["clockAmpm"][0]["fs"] == 17 and m1["clockFlow"][0]["fs"] == 14.5 and m1["clockFlow"][0]["lines"] <= 1.1
                    and not hit(m1["clockRow"][0]["rect"], m1["clockFlow"][0]["rect"])
                    and m1["obBtn"][0]["fs"] == 18.5 and m1["obBtn"][0]["txt"] == "다음" and small_fit(m1["obBtn"])[0]
                    and m1["sw"] == vw and m1["ovScrollH"] <= m1["ovClientH"]
                )
                check("B1 %d×%d 1/4 글씨 확대 — '1 / 4' 13.5px · 리드 16px(%s) · 지금/목표 14px · 오전 13.5px · 6:50 22.5px · -10분/+10분 14px(버튼 안 · 겹침 0) · 큰 오전 17px · '6:50→6:00·6단계' 14.5px · 다음 18.5px · 스크롤/가로 넘침 0" % (
                    vw, vh, "360은 기존처럼 2줄" if narrow else "1줄"), ok1,
                    {"meta": m1["meta"], "lead": m1["lead"], "cpK": m1["cpK"], "cpAp": m1["cpAp"], "cpT": m1["cpT"], "step": m1["clockStep"], "face": m1["clockFace"], "row": m1["clockRow"], "flow": m1["clockFlow"], "ampm": m1["clockAmpm"], "btn": m1["obBtn"], "sw": m1["sw"], "ov": [m1["ovScrollH"], m1["ovClientH"]], "cpIn": cp_in})
                shot(page, "b1-1of4-%dx%d.png" % (vw, vh))

                # --- 2/4 ---
                page.locator(".ob .btn-game").click()
                page.wait_for_selector(".ob .rule5-step", timeout=5000)
                page.wait_for_timeout(220)
                m2 = page.evaluate(OB77_JS)
                exp_lv = 12 if narrow else 12.5
                exp_txt = 14.5 if narrow else 15
                exp_note = 12 if narrow else 12.5
                cols_ok = True
                cdet = {}
                for key in ("roadPhase", "roadTm", "roadNote"):
                    arr = m2[key]
                    if len(arr) != 3:
                        cols_ok = False
                        cdet[key] = "count %d" % len(arr)
                        continue
                    for i in range(2):
                        # 왼쪽(적응기)은 좌정렬 넘침 허용(기존 설계) — 실제 글자 상자끼리 겹치지 않는지만 확인
                        if hit(text_rect(arr[i]), text_rect(arr[i + 1]), 0.5):
                            cols_ok = False
                            cdet[key] = [text_rect(arr[i]), text_rect(arr[i + 1])]
                ok2 = (
                    m2["step"] == "2 / 4" and m2["meta"][0]["fs"] == 13.5
                    and m2["stepBtn"] and m2["stepBtn"][0]["fs"] == 14.5 and m2["stepBtn"][0]["txt"] == "이전" and small_fit(m2["stepBtn"])[0]
                    and m2["lead"][0]["fs"] == 16 and m2["lead"][0]["lines"] <= 1.1
                    and m2["obBtn"][0]["fs"] == 18.5 and m2["obBtn"][0]["txt"] == "다음"
                    and len(m2["r5lv"]) == 6 and fs_list(m2["r5lv"]) == [exp_lv] * 6 and [x["txt"] for x in m2["r5lv"]] == ["1단계", "2단계", "3단계", "4단계", "5단계", "6단계"]
                    and small_fit(m2["r5lv"])[0] and all(x["lines"] <= 1.35 for x in m2["r5lv"])
                    and len(m2["r5text"]) == 6 and fs_list(m2["r5text"]) == [exp_txt] * 6 and all(x["lines"] <= 1.05 and x["sw"] <= x["cw"] + 0.8 for x in m2["r5text"])
                    and m2["roadTitle"][0]["fs"] == 15 and m2["roadTitle"][0]["txt"] == "66일 완성 흐름" and m2["roadTitle"][0]["lines"] <= 1.1
                    and m2["roadSum"][0]["fs"] == 13.5 and m2["roadSum"][0]["txt"] == "6 + 30 + 30 = 66일" and m2["roadSum"][0]["lines"] <= 1.3 and small_fit(m2["roadSum"])[0]
                    and not hit(text_rect(m2["roadTitle"][0]), text_rect(m2["roadSum"][0]))
                    and len(m2["roadSeg"]) == 3 and fs_list(m2["roadSeg"]) == [13.5] * 3 and [x["txt"] for x in m2["roadSeg"]] == ["6일", "30일", "30일"]
                    and all(x["sw"] <= x["cw"] + 0.8 for x in m2["roadSeg"])
                    and len(m2["roadPhase"]) == 3 and fs_list(m2["roadPhase"]) == [14] * 3 and [x["txt"] for x in m2["roadPhase"]] == ["적응기", "당기기", "정착기"] and all(x["lines"] <= 1.05 for x in m2["roadPhase"])
                    and len(m2["roadTm"]) == 3 and fs_list(m2["roadTm"]) == [15] * 3 and [x["txt"] for x in m2["roadTm"]] == ["6:50", "6:50 → 6:00", "6:00"] and all(x["lines"] <= 1.05 for x in m2["roadTm"])
                    and len(m2["roadNote"]) == 3 and fs_list(m2["roadNote"]) == [exp_note] * 3 and [x["txt"] for x in m2["roadNote"]] == ["동작 익히기", "5일마다 -10분", "습관 완성"]
                    and all(x["lines"] <= 2.7 for x in m2["roadNote"]) and cols_ok
                    and m2["sw"] == vw and m2["ovScrollH"] <= m2["ovClientH"]
                )
                check("B2 %d×%d 2/4 글씨 확대 — 이전 14.5px · 1단계 라벨 %spx · 단계 문구 %spx(한 줄) · '66일 완성 흐름' 15px · 합계 13.5px · 막대 13.5px · 단계명 14px · 시각 15px · 설명 %spx · 글자 겹침 0 · 스크롤/가로 넘침 0" % (
                    vw, vh, exp_lv, exp_txt, exp_note), ok2,
                    {"stepBtn": m2["stepBtn"], "r5lv": m2["r5lv"][:2], "r5text": m2["r5text"][:2], "roadTitle": m2["roadTitle"], "roadSum": m2["roadSum"], "roadSeg": m2["roadSeg"], "roadPhase": m2["roadPhase"], "roadTm": m2["roadTm"], "roadNote": m2["roadNote"], "cols": cdet, "sw": m2["sw"], "ov": [m2["ovScrollH"], m2["ovClientH"]]})
                shot(page, "b2-2of4-%dx%d.png" % (vw, vh))

                # --- 3/4 ---
                page.locator('.ob-actions [data-action="obNext"]').click()
                page.wait_for_selector("#obNick", timeout=5000)
                page.wait_for_timeout(220)
                m3 = page.evaluate(OB77_JS)
                exp_notice = 14 if narrow else 14.5
                pick_vs_play = all(not hit(m3["alarmPick"][i]["rect"], m3["alarmPlay"][i]["rect"]) for i in range(6)) and len(m3["alarmPlay"]) == 6
                ok3 = (
                    m3["step"] == "3 / 4" and m3["meta"][0]["fs"] == 13.5 and m3["stepBtn"][0]["fs"] == 14.5 and m3["obBtn"][0]["fs"] == 18.5
                    and m3["t3Title"][0]["fs"] == 17.5 and m3["t3Title"][0]["txt"] == "닉네임"
                    and m3["field"][0]["fs"] == 16 and m3["field"][0]["txt"] == "" and m3["field"][0]["aria"] == "닉네임"
                    and m3["setTitle"][0]["fs"] == 13.5 and m3["setTitle"][0]["txt"] == "기상송"
                    and m3["setRowRk"][0]["fs"] == 16 and m3["setRowRk"][0]["txt"].startswith("알람 사용")
                    and m3["setRowSmall"][0]["fs"] == 14 and m3["setRowSmall"][0]["lines"] <= 1.1 and m3["setRowSmall"][0]["sw"] <= m3["setRowSmall"][0]["cw"] + 0.8
                    and m3["alarmNoticeTxt"][0]["fs"] == exp_notice and m3["alarmNoticeTxt"][0]["lines"] <= 1.1 and m3["alarmNoticeTxt"][0]["txt"] == "사진을 찍어 인증하기 전까지 알람이 꺼지지 않아요."
                    and m3["alarmNoticeTxt"][0]["sw"] <= m3["alarmNoticeTxt"][0]["cw"] + 0.8
                    and len(m3["alarmMetaB"]) == 6 and fs_list(m3["alarmMetaB"]) == [16] * 6 and all(x["lines"] <= 1.1 and x["sw"] <= x["cw"] + 0.8 for x in m3["alarmMetaB"])
                    and len(m3["alarmMetaSmall"]) == 6 and fs_list(m3["alarmMetaSmall"]) == [13.5] * 6
                    and len(m3["alarmPlay"]) == 6 and fs_list(m3["alarmPlay"]) == [14] * 6 and all(x["txt"] == "▶ 미리듣기" for x in m3["alarmPlay"])
                    and small_fit(m3["alarmPlay"])[0] and pick_vs_play
                    and not hit(m3["alarmNotice"][0]["rect"], m3["alarmRow"][0]["rect"])
                    and m3["setNote"][0]["fs"] == 14 and m3["setNote"][0]["sw"] <= m3["setNote"][0]["cw"] + 1
                    and m3["sw"] == vw
                )
                check("B3 %d×%d 3/4 글씨 확대 — 닉네임 17.5px · 입력 16px · 기상송 13.5px · 알람 사용 16/14px(한 줄) · 노란 안내 %spx 한 줄 · 곡 제목 16px · 부제 13.5px · 미리듣기 14px(버튼 안 · 곡 정보와 겹침 0) · 하단 안내 14px · 가로 넘침 0" % (
                    vw, vh, exp_notice), ok3,
                    {"t3": m3["t3Title"], "field": m3["field"], "setTitle": m3["setTitle"], "rk": m3["setRowRk"], "small": m3["setRowSmall"], "notice": m3["alarmNotice"], "noticeTxt": m3["alarmNoticeTxt"], "metaB": m3["alarmMetaB"][:2], "metaSmall": m3["alarmMetaSmall"][:2], "play": m3["alarmPlay"][:2], "pick": m3["alarmPick"][:2], "note": m3["setNote"], "pickVsPlay": pick_vs_play, "sw": m3["sw"]})
                shot(page, "b3-3of4-%dx%d.png" % (vw, vh))

                # --- 4/4 ---
                page.locator('.ob-actions [data-action="obNext"]').click()
                page.wait_for_selector("#fWakePurpose", timeout=5000)
                page.wait_for_timeout(220)
                m4 = page.evaluate(OB77_JS)
                s4b = page.evaluate("""() => { const ov = document.querySelector('#overlayRoot .page-overlay'); ov.scrollTop = ov.scrollHeight; const b = ov.querySelector('[data-action="obSave"]'); const r = b.getBoundingClientRect();
                  return { t: +r.top.toFixed(1), b: +r.bottom.toFixed(1), h: +r.height.toFixed(1), fs: getComputedStyle(b).fontSize, txt: b.textContent.trim(), sw: document.documentElement.scrollWidth, scrollTop: ov.scrollTop, ovH: ov.clientHeight, scrollH: ov.scrollHeight }; }""")
                ok4 = (
                    m4["step"] == "4 / 4" and m4["meta"][0]["fs"] == 13.5 and m4["stepBtn"][0]["fs"] == 14.5
                    and len(m4["t3Title"]) == 2 and fs_list(m4["t3Title"]) == [17.5, 17.5]
                    and [x["txt"] for x in m4["t3Title"]] == ["환경 세팅", "일어나서 하고 싶은 일 (인증사진 찍기)"]
                    and all(x["lines"] <= 1.1 and x["sw"] <= x["cw"] + 0.8 for x in m4["t3Title"])
                    and m4["envGuide"][0]["fs"] == 14.5 and m4["envGuide"][0]["lines"] <= 1.1 and m4["envGuide"][0]["sw"] <= m4["envGuide"][0]["cw"] + 0.8
                    and len(m4["field"]) == 1 and m4["field"][0]["fs"] == 16
                    and len(m4["envInput"]) == 3 and fs_list(m4["envInput"]) == [15.5] * 3 and small_fit(m4["envInput"])[0]
                    and m4["envAdd"][0]["fs"] == 15 and m4["envAdd"][0]["txt"] == "+ 추가" and small_fit(m4["envAdd"])[0]
                    and m4["obBtn"][0]["fs"] == 18.5 and m4["obBtn"][0]["txt"] == "🌱 습관 시작!" and small_fit(m4["obBtn"])[0]
                    and m4["sw"] == vw
                    and s4b["fs"] == "18.5px" and s4b["sw"] == vw and 0 < s4b["b"] <= vh and s4b["t"] >= 0 and abs(s4b["h"] - 58) <= 0.6
                )
                check("B4 %d×%d 4/4 글씨 확대 — '4 / 4' 13.5px · 이전 14.5px · '환경 세팅'·'일어나서 하고 싶은 일 (인증사진 찍기)' 17.5px 한 줄 · 환경 안내 14.5px 한 줄 · 입력 16/15.5px · '+ 추가' 15px · '🌱 습관 시작!' 18.5px(스크롤 끝에서 탭 가능) · 가로 넘침 0" % (vw, vh), ok4,
                      {"meta": m4["meta"], "stepBtn": m4["stepBtn"], "t3": m4["t3Title"], "guide": m4["envGuide"], "field": m4["field"], "envInput": m4["envInput"], "envAdd": m4["envAdd"], "btn": m4["obBtn"], "s4b": s4b, "sw": m4["sw"]})
                shot(page, "b4-4of4-%dx%d.png" % (vw, vh))

                # --- 저장 → 오늘 메인(v76 글씨 그대로) → 설정 ---
                page.fill("#fWakePurpose", "따뜻한 물 한 잔")
                page.locator('[data-action="obSave"]').click()
                page.wait_for_selector("#questCard", timeout=6000)
                page.wait_for_timeout(600)
                t76 = page.evaluate(V76.TODAY76_JS)
                okt, dett = today_ok(t76, vw, vh)
                check("B0 %d×%d 오늘 메인 화면(v76) 글씨는 그대로 — 시각 %s · 기상 18.5px · 1단계 14px/높이26 · 환경 14.5px · 0/66일 13.5px · 라벨 12.5px · 제목 18px · 버튼 18.5px · 수정 14px · 새싹 %dpx · 카드↔탭바 14px · 스크롤 0" % (
                    vw, vh, "45px" if narrow else "47px", 202 if narrow else (264 if vw <= 400 else 276)), okt, dett if not okt else "")
                page.locator('[data-action="openSettings"]').click()
                page.wait_for_timeout(550)
                ms = page.evaluate(OB77_JS)
                rk_rv_ok = all(not hit(ms["setRowRk"][i]["rect"], ms["setRowRv"][i]["rect"]) for i in range(min(len(ms["setRowRk"]), len(ms["setRowRv"]))))
                x_in_row = all(text_rect(b)["r"] <= row["rect"]["r"] + 1 and text_rect(b)["l"] >= row["rect"]["l"] - 1 for b, row in zip(ms["supX"], ms["supRow"]))
                ok_s = (
                    ms["settingsHead"][0]["txt"] == "설정"
                    and ms["ovBrand"][0]["fs"] == 13.5 and ms["ovBrand"][0]["lines"] <= 1.1
                    and len(ms["setTitle"]) == 3 and fs_list(ms["setTitle"]) == [13.5] * 3 and [x["txt"] for x in ms["setTitle"]] == ["데이터", "지원 현황", "정보"]
                    and len(ms["setBtn"]) == 3 and fs_list(ms["setBtn"]) == [16] * 3 and small_fit(ms["setBtn"])[0]
                    and m4["step"] == "4 / 4"
                    and ms["setNote"][0]["fs"] == 14 and ms["setNote"][0]["sw"] <= ms["setNote"][0]["cw"] + 1
                    and len(ms["setRowRk"]) == 3 and fs_list(ms["setRowRk"]) == [16] * 3 and [x["txt"] for x in ms["setRowRk"]] == ["버전", "설계 원리", "방문자 통계"]
                    and len(ms["setRowRv"]) == 3 and fs_list(ms["setRowRv"]) == [15] * 3 and ms["setRowRv"][0]["txt"] == VERSION
                    and rk_rv_ok
                    and len(ms["badge"]) == 3 and fs_list(ms["badge"]) == [12.5] * 3
                    and len(ms["supX"]) == 3 and fs_list(ms["supX"]) == [15] * 3 and x_in_row
                    and len(ms["supXB"]) == 3 and fs_list(ms["supXB"]) == [15] * 3
                    and len(ms["supD"]) == 3 and fs_list(ms["supD"]) == [14] * 3 and all(x["lines"] <= 1.1 and x["sw"] <= x["cw"] + 0.8 for x in ms["supD"])
                    and ms["empty"][0]["fs"] == 14.5 and ms["empty"][0]["lines"] <= 1.1
                    and small_fit(ms["badge"])[0] and small_fit(ms["supXB"])[0]
                    and ms["sw"] == vw
                )
                check("B5 %d×%d 설정 글씨 확대 — 브랜드 13.5px · 섹션 제목(데이터/지원 현황/정보) 13.5px · 데이터 버튼 16px · 하단 문구 14px · 버전/설계 원리/방문자 통계 16px · 값 15px(버전 %s) · 배지 12.5px · 지원 제목 15px · 설명 14px 한 줄 · 겹침/가로 넘침 0" % (
                    vw, vh, VERSION), ok_s,
                    {"brand": ms["ovBrand"], "titles": ms["setTitle"], "btns": ms["setBtn"], "note": ms["setNote"], "rk": ms["setRowRk"], "rv": ms["setRowRv"], "badge": ms["badge"], "supX": ms["supX"], "supXB": ms["supXB"], "supD": ms["supD"], "empty": ms["empty"], "rkRv": rk_rv_ok, "xIn": x_in_row, "sw": ms["sw"]})
                shot(page, "b5-settings-%dx%d.png" % (vw, vh))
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
                check("H1 버전 20261228-77 — index.html ?v=20261228-77 · manifest.json ?v=20261228-77 · data.js version '20261228-77' · sw.js CACHE 'habitgarden-20261228-77'(이전 76 캐시 아님)",
                      "styles.css?v=20261228-77" in idx and "js/app.js?v=20261228-77" in idx and "?v=20261228-77" in man
                      and "version: '20261228-77'" in dat and "var CACHE = 'habitgarden-20261228-77'" in swj
                      and "habitgarden-20261228-76" not in swj and "?v=20261228-76" not in idx and "?v=20261228-76" not in man,
                      [("idx77", "20261228-77" in idx), ("man77", "20261228-77" in man), ("data", "version: '20261228-77'" in dat), [l for l in swj.splitlines() if "CACHE" in l][:1]])
                # 자동 이동 코드: wakeMissionDone 의 두 분기 모두 토스트 뒤 goCafeAfterWakeSave() 호출
                off_i = appjs.find("toast('시간 외라 도장 없이 아침카페에 올렸어요.');")
                off_go = appjs.find("goCafeAfterWakeSave();", off_i)
                done_i = appjs.find("playClearFx(h, before, { giftFollow: true, toast: '오늘 성공! 🌅' });")
                done_go = appjs.find("goCafeAfterWakeSave();", done_i)
                gift_i = appjs.find("setTimeout(function () { showGift(S.active()); }, 620);", done_i)
                helper_i = appjs.find("function goCafeAfterWakeSave()")
                helper_body = appjs[helper_i:helper_i + 420] if helper_i >= 0 else ""
                already_i = appjs.find("toast('오늘은 이미 기상 인증을 마쳤어요.');")
                already_go = appjs.find("goCafeAfterWakeSave();", already_i) if already_i >= 0 else -1
                already_next = appjs.find("return;", already_i) if already_i >= 0 else -1
                check("H2 저장 후 아침카페 자동 이동 코드 — wakeMissionDone 시간 외(토스트 뒤)·시간 안(playClearFx 뒤·gift 예약 전) 모두 goCafeAfterWakeSave() 호출 · 헬퍼는 ui.view='group'+render()+scrollTo(0,0) · 이미 마침/시트 닫기 분기는 호출 안 함",
                      off_i > 0 and off_go > off_i and done_i > 0 and done_go > done_i and gift_i > done_go
                      and helper_i > 0 and "ui.view = 'group'" in helper_body and "render();" in helper_body and "window.scrollTo(0, 0);" in helper_body and "myTeamKey()" in helper_body
                      and appjs.count("goCafeAfterWakeSave();") == 2
                      and (already_go < 0 or already_go > already_next),
                      {"off": [off_i, off_go], "done": [done_i, done_go, gift_i], "helper": helper_i, "calls": appjs.count("goCafeAfterWakeSave();"), "already": [already_i, already_next, already_go]})
                v77css = css.split("v20261228-77")[-1] if "v20261228-77" in css else ""
                css_checks = [
                    ("ob-step-meta 13.5", ".ob-step-meta{font-size:13.5px}" in v77css),
                    ("ob lead 16", ".ob .lead{font-size:16px;letter-spacing:-.04em}" in v77css),
                    ("cp-k 14", ".clock-pick .cp-k{font-size:14px}" in v77css),
                    ("cp-ap 13.5", ".clock-pick .cp-ap{font-size:13.5px}" in v77css),
                    ("cp-t 22.5", ".clock-pick .cp-t{font-size:22.5px}" in v77css),
                    ("clock-step 14", ".clock-step{font-size:14px}" in v77css),
                    ("clock-ampm 17", ".clock-ampm{font-size:17px}" in v77css),
                    ("clock-flow 14.5", ".clock-flow{font-size:14.5px}" in v77css),
                    ("ob btn-game 18.5", ".ob .btn-game{font-size:18.5px}" in v77css),
                    ("rule5-lv 12.5", ".rule5-lv{min-width:36px;font-size:12.5px}" in v77css),
                    ("rule5-text 15", ".rule5-text{font-size:15px}" in v77css),
                    ("road66 title 15", ".road66-title{font-size:15px}" in v77css),
                    ("road66 sum 13.5", ".road66-sum{font-size:13.5px}" in v77css),
                    ("road66 seg 13.5", ".road66-seg{font-size:13.5px}" in v77css),
                    ("road66 phase 14", ".road66-col .road66-phase{font-size:14px}" in v77css),
                    ("road66 tm 15", ".road66-col .road66-tm{font-size:15px}" in v77css),
                    ("road66 note 12.5", ".road66-col .road66-note{font-size:12.5px}" in v77css),
                    ("t3-title 17.5", ".t3-title{font-size:17.5px}" in v77css),
                    ("env-guide 14.5", ".t3-card .env-guide{font-size:14.5px}" in v77css),
                    ("set-title 13.5", ".set-title{font-size:13.5px}" in v77css),
                    ("set-row rk 16", ".set-row .rk{font-size:16px}" in v77css),
                    ("alarm-meta b 16", ".alarm-meta b{font-size:16px}" in v77css),
                    ("alarm-meta small 13.5", ".alarm-meta small{font-size:13.5px}" in v77css),
                    ("alarm-play 14", ".alarm-play{font-size:14px;min-height:36px;padding:0 12px}" in v77css),
                    ("set-note 14", ".set-note{font-size:14px}" in v77css),
                    ("env-input 15.5", ".env-input{font-size:15.5px}" in v77css),
                    ("set-btn 16", ".set-btn{font-size:16px}" in v77css),
                    ("badge 12.5", ".unsupported .badge,.supported .badge{font-size:12.5px}" in v77css),
                    ("support x 15", ".unsupported .x,.supported .x{font-size:15px}" in v77css),
                    ("support d 14", ".unsupported .d,.supported .d{font-size:14px}" in v77css),
                    ("media 380", "@media (max-width:380px){" in v77css and ".alarm-notice{padding:10px 6px 10px 8px;font-size:14px}" in v77css),
                ]
                check("H3 위저드·설정 글씨 확대 코드 — " + " · ".join(k for k, v in css_checks if v) + (" · 누락: " + str([k for k, v in css_checks if not v]) if any(not v for k, v in css_checks) else ""),
                      all(v for k, v in css_checks), [k for k, v in css_checks if not v])
                v76ok = (
                    ".today-hero.today-hero-clock{font-size:47px}" in css and "@media (max-width:380px){\n  .today-hero.today-hero-clock{font-size:45px}" in css
                    and ".today-level{height:26px;padding:0 12px;font-size:14px}" in css and ".quest-card .actions .btn{font-size:18.5px}" in css
                    and "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css and "background-color:#E2CEAE" in css
                    and "wake-prev-cap" not in appjs and "wake-offtime-note" not in appjs
                    and ".wake-prev{position:relative;margin-top:14px;border-radius:16px;overflow:hidden;border:1px solid var(--line);background:#0f1f16;display:block;aspect-ratio:1/1}" in css
                    and ".wake-prev img{display:block;width:100%;height:100%;object-fit:cover;object-position:center;margin:0}" in css
                    and "<span>아침카페</span>" in idx and "group: '아침카페'" in dat
                    and "line = '오늘도 성공했어요!';" in appjs and "늦었지만 함께한 아침</span>" in appjs
                    and ".tbl-board::before,.tbl-board::after{display:none;content:none}" in css
                )
                check("H4 v76 회귀 기능 코드 유지 — 오늘 메인 글씨(45/47·18.5·14·26·13.5·12.5·18·14.5·18.5·14) · 미리보기 캡션·안내 0줄 · 1:1 꽉 채움(cover) · 밝은 오크 #E2CEAE · 탭 '아침카페' · 문구 '오늘도 성공했어요!'/'늦었지만 함께한 아침' · 전광판 테이프 제거",
                      v76ok, {"todayHero": ".today-hero.today-hero-clock{font-size:47px}" in css, "tree": "--tree-size:clamp(202px,calc(100dvh - 580px),276px)" in css, "oak": "background-color:#E2CEAE" in css, "tab": "<span>아침카페</span>" in idx, "prevCap": "wake-prev-cap" in appjs})
            except Exception as ex:
                check("H1–H4 버전·코드 확인", False, str(ex))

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
