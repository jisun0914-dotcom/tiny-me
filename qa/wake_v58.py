"""아침나무 v20261227-58 QA (360×780 · 390×844) —
① 환경 해제 버그 수정: 3/3 에서 세팅 예시를 모두 해제하고 저장 → 오늘 화면 얇은 환경 캡션에 아무것도 안 뜸
   (옛 예시 '11시 전에 잠들기 · 핸드폰 멀리 두기 · 아침에 마실 물컵을 거실 정수기 옆에 두기' fallback 금지)
   · 새로고침해도 유지 · 표시할 항목이 없을 때만 '오늘 밤 취침 23:50' 한 줄 폴백 · 360×780 한 화면 유지
② 일부만 체크(+ 직접 추가) → 체크한 항목만 캡션에 정확히 표시 · 새로고침 유지 · 수정 3/3 상태와 동기화
③ 오늘 화면 환경 캡션 = 직접 탭해서 오늘 밤 체크/해제(envDone) — 안 됨: 흐린 회색 + ○ / 됨: 세이지 그린 + ✓ + 취소선
   · 탭 → envDone[today] 저장 · 새로고침 후 유지
④ 2/3 화면(온보딩 + 수정) 1~6단계 문구 단축 — '1단계 6시 50분 기상' ~ '6단계 6시 기상'
   · '알람에 거실 나와 물 한 잔 마시고' 반복 문구 없음 · 1~6단계 박스 → 66일 완성 흐름 박스 순서 그대로
⑤ 동적 단계(1/3 지금 6:30 → 목표 6:00 = 4단계): '6시 30분 기상' ~ '6시 기상' · '6 + 20 + 40 = 66일'
⑥ 옛 저장값 마이그레이션: 긴 문구 action + v57 버그로 저장된 옛 기상 예시 3개(envs) → 짧은 문구·빈 환경으로 정리
⑦ v57 핵심 회귀: 360×780 한 화면에 '오늘 기록 보기 ›'까지 안 잘림(완료 상태 포함) · 390×844 한 화면
⑧ 모임(기상 인증) 탭 — 시간대 선택 칩 6개 제거 · 현재 활성 단계 기상 시각 모임으로 자동 진입
   (1단계 6:50 · 2단계 6:40 · 동적 6:30) · 카드 구조('6:50' / '오늘 N명 기상' / '나의 기상 · 6:50') 유지

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v58.py [--base URL] [--local]
"""
import argparse
import datetime
import functools
import json
import pathlib
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261227-58"
SHOTS = ROOT / "qa" / "shots" / "wake58"
OUT = ROOT / "qa" / "wake_v58.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
ENV_DEFAULT = ["11시 50분 전에 자기", "주말에도 비슷하게 일어나기", "핸드폰 멀리 두기"]
ENV_LEGACY = ["11시 전에 잠들기", "핸드폰 멀리 두기", "아침에 마실 물컵을 거실 정수기 옆에 두기"]
ACT_LEGACY = [
    "6시 50분 알람에 거실 나와 물 한 잔 마시고 기상",
    "6시 40분 알람에 거실 나와 물 한 잔 마시고 기상",
    "6시 30분 알람에 거실 나와 물 한 잔 마시고 기상",
    "6시 20분 알람에 거실 나와 물 한 잔 마시고 기상",
    "6시 10분 알람에 거실 나와 물 한 잔 마시고 기상",
    "6시 알람에 거실 나와 물 한 잔 마시고 기상",
]
ACT_SHORT = ["6시 50분 기상", "6시 40분 기상", "6시 30분 기상", "6시 20분 기상", "6시 10분 기상", "6시 기상"]


def dt(h, m, s=0):
    return datetime.datetime(2026, 12, 27, h, m, s, tzinfo=KST)


def make_photo(path, w, h):
    im = Image.new("RGB", (w, h), (238, 224, 198))
    d = ImageDraw.Draw(im)
    for i in range(h):
        d.line([(0, i), (w, i)], fill=(245 - i * 40 // h, 228 - i * 30 // h, 198 + i * 20 // h))
    d.ellipse([w * 0.32, h * 0.28, w * 0.68, h * 0.80], fill=(250, 246, 238), outline=(120, 96, 70), width=max(4, w // 150))
    d.rectangle([w * 0.26, h * 0.60, w * 0.74, h * 0.68], fill=(122, 150, 120))
    im.save(path, "JPEG", quality=92)
    return path


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_local():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://jisun0914-dotcom.github.io/tiny-me/")
    ap.add_argument("--local", action="store_true", help="로컬 tinyme 폴더를 HTTP로 띄워 검증")
    args = ap.parse_args()
    srv = None
    base_root = args.base
    if args.local:
        srv, base_root = start_local()
    base = base_root.rstrip("/") + "/?v=" + VERSION
    SHOTS.mkdir(parents=True, exist_ok=True)
    img_land = make_photo(SHOTS / "test-cup-land.jpg", 1600, 1200)
    results = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:200]) if detail else ""))

    def shot(page, name):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(380)
        page.screenshot(path=str(SHOTS / name))

    def new_ctx(browser, clock, vw=360, vh=780, errors=None, tag=""):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1,
                                  has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.on("pageerror", lambda e: errors.append(tag + str(e)) if errors is not None else None)
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        page.route("**/rest/v1/habit_group_cheers*", lambda r: r.fulfill(status=200, content_type="application/json", body="[]") if r.request.method == "GET" else r.abort())
        if clock is not None:
            page.clock.install(time=clock)
        page.goto(base, wait_until="networkidle")
        page.evaluate("() => { localStorage.clear(); }")
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(200)
        return ctx, page

    def onboard_start(page, purpose="조용히 커피 한 잔"):
        """온보딩 1/3 → 2/3(사다리 표시 대기). 호출 뒤 검증하고 onboard_finish()로 저장."""
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)

    def onboard_finish(page, purpose="조용히 커피 한 잔"):
        page.locator('[data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        if purpose:
            page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(450)

    def onboard(page, purpose="조용히 커피 한 잔"):
        onboard_start(page, purpose)
        onboard_finish(page, purpose)

    def goto_step3(page):
        """수정 → 3/3 (대기)."""
        page.locator(".quest-edit").click()
        page.wait_for_selector(".ob.ob-clock, .ob #obGoal", timeout=4000)
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.locator('[data-action="obNext"]').click()
        page.wait_for_selector(".env-ex-list", timeout=5000)
        page.wait_for_timeout(200)

    def save_step3(page):
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    TODAY_JS = """() => {
      const q = document.getElementById('questCard');
      const tabs = document.getElementById('tabbar');
      const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height), left: Math.round(b.left), right: Math.round(b.right) }; };
      const items = Array.from(q.querySelectorAll('.today-env-cap .tec-item'));
      return {
        cardTxt: q.textContent.replace(/\\s+/g, ' ').trim(),
        level: q.querySelector('.today-level') && q.querySelector('.today-level').textContent.trim(),
        hero: q.querySelector('.today-hero') && q.querySelector('.today-hero').textContent.trim(),
        cap: q.querySelectorAll('.today-env-cap').length,
        capTxt: q.querySelector('.today-env-cap') && q.querySelector('.today-env-cap').textContent.replace(/\\s+/g, ' ').trim(),
        capItems: items.map(b => { const cs = getComputedStyle(b); const bs = getComputedStyle(b, '::before'); return {
          t: b.textContent.trim(), on: b.classList.contains('is-on'), pressed: b.getAttribute('aria-pressed'),
          deco: cs.textDecorationLine, color: cs.color, font: cs.fontSize, weight: cs.fontWeight, before: bs.content, beforeColor: bs.color
        }; }),
        capFont: items.length ? getComputedStyle(items[0]).fontSize : null,
        capRect: rec(q.querySelector('.today-env-cap')),
        sub: q.querySelector('.today-hero-sub') && q.querySelector('.today-hero-sub').textContent.replace(/\\s+/g, ' ').trim(),
        envDirect: q.querySelectorAll('.env-direct, .env-direct-head, .env-row, .env-card').length,
        tree: rec(q.querySelector('.quest-tree')),
        course: rec(q.querySelector('.wake-course')),
        actions: rec(q.querySelector('.actions')),
        record: rec(q.querySelector('.record-panel')),
        mainBtn: q.querySelector('.actions .btn') && q.querySelector('.actions .btn').textContent.trim(),
        link: q.querySelector('.quest-link') && q.querySelector('.quest-link').textContent.trim(),
        rp: q.querySelector('.record-panel') && q.querySelector('.record-panel').textContent.replace(/\\s+/g, ' ').trim(),
        count: q.querySelector('.wc-count') && q.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(),
        docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
        cardBottom: Math.round(q.getBoundingClientRect().bottom), tabsTop: Math.round(tabs.getBoundingClientRect().top)
      };
    }"""

    LADDER_JS = """() => {
      const ladder = document.querySelector('.rule5');
      const road = document.querySelector('.road66');
      const steps = Array.from(document.querySelectorAll('.rule5-step')).map(li => ({
        lv: li.querySelector('.rule5-lv').textContent.trim(),
        txt: li.querySelector('.rule5-text').textContent.trim()
      }));
      return {
        steps, n: steps.length,
        ladder: ladder ? { top: Math.round(ladder.getBoundingClientRect().top), bottom: Math.round(ladder.getBoundingClientRect().bottom), h: Math.round(ladder.getBoundingClientRect().height) } : null,
        road: road ? { top: Math.round(road.getBoundingClientRect().top), bottom: Math.round(road.getBoundingClientRect().bottom) } : null,
        roadTitle: road && road.querySelector('.road66-title') && road.querySelector('.road66-title').textContent.trim(),
        sum: road && road.querySelector('.road66-sum') && road.querySelector('.road66-sum').textContent.trim(),
        lead: document.querySelector('.ob .lead') && document.querySelector('.ob .lead').textContent.trim(),
        obTxt: document.querySelector('.ob') && document.querySelector('.ob').textContent.replace(/\\s+/g, ' ').trim(),
        docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, innerH: innerHeight
      };
    }"""

    ENV33_JS = """() => ({
      ex: Array.from(document.querySelectorAll('.env-ex-item')).map(d => ({ t: d.querySelector('.env-ex-txt').textContent.trim(), on: d.querySelector('.env-cb').checked })),
      cus: Array.from(document.querySelectorAll('.env-custom-list .env-item')).map(d => ({ text: d.querySelector('.env-input').value, on: d.querySelector('.env-cb').checked, ph: d.querySelector('.env-input').placeholder })),
      title: document.querySelector('.ob-h1-one') && document.querySelector('.ob-h1-one').textContent.trim(),
      saveBtn: document.querySelector('[data-action="obSave"]') && document.querySelector('[data-action="obSave"]').textContent.trim()
    })"""

    STORE_JS = """() => {
      const s = JSON.parse(localStorage.getItem('tinyme.v1') || '{}');
      const h = (s.habits || [])[0] || null;
      const mem = (window.TM && TM.active) ? TM.active() : null;
      const d = new Date(); const k = d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
      return {
        today: k,
        envs: h ? h.envs : null, envChecked: h ? h.envChecked : null,
        envDone: h && h.envDone ? h.envDone : null, envDoneToday: h && h.envDone ? h.envDone[k] : null,
        wakePurpose: h ? h.wakePurpose : null,
        actions: h && h.levels ? h.levels.map(l => l.action) : null,
        wakeStart: h ? h.wakeStart : null,
        memEnvs: mem ? mem.envs : null, memEnvChecked: mem ? mem.envChecked : null,
        memActions: mem && mem.levels ? mem.levels.map(l => l.action) : null
      };
    }"""

    TEAM_JS = """() => {
      const g = document.getElementById('view-group');
      return {
        chips: g.querySelectorAll('.group-chips, .team-chips').length,
        chipBtns: g.querySelectorAll('[data-action=\"teamFilter\"]').length,
        h1: g.querySelector('.page-head h1') && g.querySelector('.page-head h1').textContent.trim(),
        title: g.querySelector('.team-card h2') && g.querySelector('.team-card h2').textContent.trim(),
        pill: g.querySelector('.pill-note') && g.querySelector('.pill-note').textContent.trim(),
        me: g.querySelector('.team-me') && g.querySelector('.team-me').textContent.replace(/\\s+/g, ' ').trim(),
        ok: g.querySelector('.team-ok') && g.querySelector('.team-ok').textContent.trim(),
        cta: g.querySelectorAll('.wake-cta').length,
        cardTop: g.querySelector('.team-card') ? Math.round(g.querySelector('.team-card').getBoundingClientRect().top) : null,
        headBottom: g.querySelector('.page-head') ? Math.round(g.querySelector('.page-head').getBoundingClientRect().bottom) : null,
        docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth
      };
    }"""

    PHOTO_JS = """() => {
      const s = document.querySelector('.sheet'); if (!s) return null;
      const btn = s.querySelector('.wake-shot');
      const input = s.querySelector('#wakeCapture');
      const album = s.querySelector('#wakeCaptureAlbum');
      const box = el => { if (!el) return null; const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return { tag: el.tagName, w: Math.round(r.width), h: Math.round(r.height), pos: cs.position, opacity: cs.opacity, accept: el.accept || null, capture: el.hasAttribute('capture') ? el.getAttribute('capture') : null, type: el.type || null }; };
      const vid = s.querySelector('#wakeCamVideo');
      const img = s.querySelector('.wake-prev img');
      return {
        reward: s.querySelector('.wake-reward') && s.querySelector('.wake-reward').textContent.replace(/\\s+/g,' ').trim(),
        h3: s.querySelector('h3') && s.querySelector('h3').textContent.trim(),
        shotBtn: btn ? { tag: btn.tagName, action: btn.dataset.action || null, txt: btn.textContent.replace(/\\s+/g,' ').trim(), box: box(btn) } : null,
        shotInput: input ? box(input) : null,
        shotInputInsideLabel: !!(btn && input && btn.contains(input)),
        album: album ? box(album) : null,
        albumInsideLabel: !!(album && album.closest('label')),
        cam: vid ? { w: vid.videoWidth, h: vid.videoHeight, ready: vid.readyState } : null,
        snap: s.querySelector('.wake-cam-snap') ? s.querySelector('.wake-cam-snap').textContent.replace(/\\s+/g,' ').trim() : null,
        camClose: s.querySelector('.wake-cam-close') ? s.querySelector('.wake-cam-close').textContent.trim() : null,
        hint: s.querySelector('.wake-cam-hint') && s.querySelector('.wake-cam-hint').textContent.trim(),
        offWin: s.querySelector('.wake-win.is-off') && s.querySelector('.wake-win.is-off').textContent.replace(/\\s+/g,' ').trim(),
        practice: s.querySelector('.wake-win.is-practice') ? s.querySelector('.wake-win.is-practice').textContent.replace(/\\s+/g,' ').trim() : null,
        inWin: s.querySelector('.wake-win.is-on') && s.querySelector('.wake-win.is-on').textContent.replace(/\\s+/g,' ').trim(),
        shotTag: btn && btn.tagName,
        prev: img ? { src: img.src.slice(0, 23), len: img.src.length, nw: img.naturalWidth, nh: img.naturalHeight } : null,
        badge: s.querySelector('.wake-prev-badge') && s.querySelector('.wake-prev-badge').textContent.trim(),
        prevCap: s.querySelector('.wake-prev-cap') && s.querySelector('.wake-prev-cap').textContent.trim(),
        practiceNote: s.querySelector('.wake-practice-note') && s.querySelector('.wake-practice-note').textContent.trim(),
        retake: s.querySelector('.wake-retake') ? { tag: s.querySelector('.wake-retake').tagName, txt: s.querySelector('.wake-retake').textContent.trim(), hasInput: !!s.querySelector('.wake-retake input[type=file]') } : null,
        btns: Array.from(s.querySelectorAll('.btn')).map(b => b.textContent.replace(/\\s+/g,' ').trim()),
        lock: s.querySelector('.wake-shot-locked') ? s.querySelector('.wake-shot-locked').textContent.replace(/\\s+/g,' ').trim() : null,
        practiceLink: s.querySelector('.wake-practice-link') && s.querySelector('.wake-practice-link').textContent.trim(),
        docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth
      };
    }"""

    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 온보딩 2/3 문구 단축 + 오늘 화면 캡션 토글 =================
            ctx, page = new_ctx(browser, dt(1, 20, 10), errors=errors, tag="A:")
            onboard_start(page)
            L = page.evaluate(LADDER_JS)
            check("A1 온보딩 2/3 — 1~6단계가 'N단계 H시 M분 기상' 짧은 문구 6개 (정각은 '6시 기상')",
                  [x["lv"] for x in L["steps"]] == ["1단계", "2단계", "3단계", "4단계", "5단계", "6단계"] and [x["txt"] for x in L["steps"]] == ACT_SHORT,
                  [x["txt"] for x in L["steps"]])
            check("A2 2/3 — '알람에 거실 나와 물 한 잔 마시고' 반복 문구 없음", "알람" not in L["obTxt"] and "거실" not in L["obTxt"] and "물 한 잔" not in L["obTxt"], L["obTxt"][:160])
            check("A3 2/3 순서 그대로 — 1~6단계 박스가 66일 완성 흐름 박스 위 + '6 + 30 + 30 = 66일' + 리드 한 줄",
                  L["ladder"] and L["road"] and L["ladder"]["bottom"] <= L["road"]["top"] and L["sum"] == "6 + 30 + 30 = 66일" and L["roadTitle"] == "66일 완성 흐름" and L["lead"] == "5일마다 10분씩 앞당겨요.",
                  [L["ladder"], L["road"], L["sum"], L["lead"]])
            shot(page, "01-onboarding-step2-short.png")
            onboard_finish(page)

            t0 = page.evaluate(TODAY_JS)
            check("B1 오늘 화면 — 3/3 세팅 예시 3개가 6:50 기상 아래 얇은 캡션에 그대로(11.5px)",
                  t0["cap"] == 1 and [x["t"] for x in t0["capItems"]] == ENV_DEFAULT and t0["capFont"] == "11.5px" and t0["sub"] is None,
                  [t0["capTxt"], t0["capFont"], t0["sub"]])
            check("B2 캡션 항목 = 탭 가능한 미니 체크 버튼 — 안 됨: 흐린 회색 + ○",
                  all(x["pressed"] == "false" and x["on"] is False and "○" in x["before"] for x in t0["capItems"]) and len(t0["capItems"]) == 3,
                  [(x["before"], x["color"], x["pressed"]) for x in t0["capItems"]])
            check("B3 오늘 화면 360×780 한 화면 — 1단계 → 6:50 기상 → 캡션 → 나무 → 막대 → 버튼 안 잘림",
                  t0["docH"] <= 780 and t0["cardBottom"] <= t0["tabsTop"] and t0["actions"]["bottom"] <= t0["tabsTop"] and t0["sw"] <= 360 and t0["capRect"]["bottom"] <= t0["tree"]["top"],
                  [t0["docH"], t0["cardBottom"], t0["tabsTop"], t0["sw"], t0["capRect"], t0["tree"]])
            check("B4 아래 '환경 체크' 큰 박스 없음 · 옛 예시 문구 없음", t0["envDirect"] == 0 and "물컵을 거실 정수기 옆에" not in t0["cardTxt"], [t0["envDirect"]])
            shot(page, "02-today-caption-initial.png")

            # 캡션 항목 탭 → 체크(✓) → envDone 저장 → 새로고침 유지
            page.locator(".today-env-cap .tec-item").nth(0).click()
            page.wait_for_timeout(280)
            t1 = page.evaluate(TODAY_JS)
            st1 = page.evaluate(STORE_JS)
            check("B5 캡션 첫 항목 탭 → 체크 ✓ · 세이지 그린 · 취소선 · aria-pressed=true",
                  t1["capItems"][0]["on"] is True and t1["capItems"][0]["pressed"] == "true" and "✓" in t1["capItems"][0]["before"] and "line-through" in t1["capItems"][0]["deco"] and t1["capItems"][0]["color"] != t0["capItems"][0]["color"] and t1["capItems"][0]["beforeColor"] != t0["capItems"][0]["beforeColor"],
                  [t1["capItems"][0], t0["capItems"][0]])
            check("B6 envDone[today] = [true,false,false] 로 저장", st1["envDoneToday"] == [True, False, False] and st1["envDone"] and st1["today"] in st1["envDone"], st1["envDone"])
            shot(page, "03-today-caption-checked.png")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(350)
            t2 = page.evaluate(TODAY_JS)
            check("B7 새로고침 후에도 체크 상태 유지(✓ · is-on)", t2["capItems"][0]["on"] is True and "✓" in t2["capItems"][0]["before"] and t2["capItems"][1]["on"] is False, [(x["t"], x["on"], x["before"]) for x in t2["capItems"]])
            page.locator(".today-env-cap .tec-item").nth(0).click()
            page.wait_for_timeout(260)
            page.locator(".today-env-cap .tec-item").nth(2).click()
            page.wait_for_timeout(260)
            st2 = page.evaluate(STORE_JS)
            check("B8 다시 탭 → 해제(○), 다른 항목 탭 → 체크(✓) · envDone [false,false,true]",
                  st2["envDoneToday"] == [False, False, True], st2["envDoneToday"])
            shot(page, "04-today-caption-toggle2.png")

            # 수정 → 2/3(짧은 문구) → 3/3: 예시 모두 해제 후 저장
            page.locator(".quest-edit").click()
            page.wait_for_selector(".ob.ob-clock", timeout=4000)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            L2 = page.evaluate(LADDER_JS)
            check("C1 수정 → 2/3 도 같은 짧은 문구 — '6시 50분 기상' ~ '6시 기상' · 알람 문구 없음",
                  [x["txt"] for x in L2["steps"]] == ACT_SHORT and "알람" not in L2["obTxt"] and L2["sum"] == "6 + 30 + 30 = 66일",
                  [x["txt"] for x in L2["steps"]])
            page.locator('[data-action="obNext"]').click()
            page.wait_for_selector(".env-ex-list", timeout=5000)
            page.wait_for_timeout(200)
            e0 = page.evaluate(ENV33_JS)
            check("C2 수정 3/3 — 저장된 예시 3개가 모두 체크된 상태로 열림", [x["on"] for x in e0["ex"]] == [True, True, True] and e0["cus"] == [] and e0["title"] == "환경과 보상을 정해요", e0["ex"])
            shot(page, "05-step3-before-uncheck.png")
            for i in range(3):
                page.locator(f'label[for="envExCb{i}"]').click()
                page.wait_for_timeout(80)
            e1 = page.evaluate(ENV33_JS)
            check("C3 3/3 예시 3개 모두 해제", [x["on"] for x in e1["ex"]] == [False, False, False], e1["ex"])
            save_step3(page)

            t3 = page.evaluate(TODAY_JS)
            st3 = page.evaluate(STORE_JS)
            check("C4 모두 해제 저장 → 오늘 화면 환경 캡션 완전히 없음(0개 · 옛 예시 fallback 없음)",
                  t3["cap"] == 0 and t3["capTxt"] is None and "물컵을 거실 정수기 옆에" not in t3["cardTxt"] and "11시 전에 잠들기" not in t3["cardTxt"] and "주말에도 비슷하게 일어나기" not in t3["cardTxt"],
                  [t3["cap"], t3["capTxt"]])
            check("C5 저장된 envs=[] · envChecked=[] (예시로 되채우지 않음)", st3["envs"] == [] and st3["envChecked"] == [], [st3["envs"], st3["envChecked"]])
            check("C6 캡션이 비면 '오늘 밤 취침 23:50' 한 줄 폴백 · 빈 여백 없이 자연스럽고 360×780 한 화면",
                  t3["sub"] == "오늘 밤 취침 23:50" and t3["docH"] <= 780 and t3["cardBottom"] <= t3["tabsTop"] and t3["sw"] <= 360 and t3["capRect"] is None,
                  [t3["sub"], t3["docH"], t3["cardBottom"], t3["tabsTop"]])
            shot(page, "06-today-all-unchecked.png")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(350)
            t4 = page.evaluate(TODAY_JS)
            st4 = page.evaluate(STORE_JS)
            check("C7 새로고침 후에도 유지 — 캡션 0개 · envs=[] · '오늘 밤 취침 23:50'",
                  t4["cap"] == 0 and t4["sub"] == "오늘 밤 취침 23:50" and st4["envs"] == [] and t4["docH"] <= 780, [t4["cap"], t4["sub"], st4["envs"]])

            # 한 가지만 체크 + 직접 추가 → 그 항목만 캡션에
            goto_step3(page)
            e2 = page.evaluate(ENV33_JS)
            check("D1 수정 3/3 다시 열면 모두 해제된 상태 그대로 (예시 되살아나지 않음)", [x["on"] for x in e2["ex"]] == [False, False, False] and e2["cus"] == [], e2["ex"])
            page.locator('label[for="envExCb1"]').click()
            page.wait_for_timeout(120)
            page.locator('[data-action="addEnvRow"]').click()
            page.wait_for_timeout(200)
            page.fill("#fEnv1", "물컵 채워 두기")
            page.wait_for_timeout(120)
            e3 = page.evaluate(ENV33_JS)
            check("D2 예시 1개('주말에도 비슷하게 일어나기') + 직접 추가 1개('물컵 채워 두기') 체크 · 기상 placeholder 에 옛 예시 없음",
                  [x["on"] for x in e3["ex"]] == [False, True, False] and len(e3["cus"]) == 1 and e3["cus"][0]["text"] == "물컵 채워 두기" and e3["cus"][0]["on"] is True and "11시 전에 잠들기" not in e3["cus"][0]["ph"],
                  e3)
            shot(page, "07-step3-partial-custom.png")
            save_step3(page)
            t5 = page.evaluate(TODAY_JS)
            st5 = page.evaluate(STORE_JS)
            check("D3 일부만 체크 → 캡션에 체크한 2개만 정확히 표시",
                  t5["cap"] == 1 and [x["t"] for x in t5["capItems"]] == ["주말에도 비슷하게 일어나기", "물컵 채워 두기"] and st5["envs"] == ["주말에도 비슷하게 일어나기", "물컵 채워 두기"] and st5["envChecked"] == [True, True],
                  [t5["capTxt"], st5["envs"], st5["envChecked"]])
            check("D4 부분 체크 화면도 360×780 한 화면 · 항목 모두 ○(미체크)로 시작", t5["docH"] <= 780 and t5["cardBottom"] <= t5["tabsTop"] and all("○" in x["before"] and not x["on"] for x in t5["capItems"]), [t5["docH"], t5["cardBottom"], t5["tabsTop"]])
            shot(page, "08-today-partial.png")
            page.locator(".today-env-cap .tec-item").nth(0).click()
            page.wait_for_timeout(260)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            st6 = page.evaluate(STORE_JS)
            t6 = page.evaluate(TODAY_JS)
            check("D5 새로고침 유지 — envDone[today]=[true,false] · 캡션 2개 중 첫 항목만 ✓",
                  st6["envDoneToday"] == [True, False] and t6["capItems"][0]["on"] is True and t6["capItems"][1]["on"] is False and t6["docH"] <= 780, [st6["envDoneToday"], [(x["t"], x["on"]) for x in t6["capItems"]]])
            # 수정 3/3 상태 동기화 확인
            goto_step3(page)
            e4 = page.evaluate(ENV33_JS)
            check("D6 3/3 다시 열면 예시 1개 체크 + 직접 추가 1개 체크 그대로(동기화)",
                  [x["on"] for x in e4["ex"]] == [False, True, False] and len(e4["cus"]) == 1 and e4["cus"][0]["text"] == "물컵 채워 두기" and e4["cus"][0]["on"] is True, e4)
            page.locator('[data-action="obPrev"]').click()
            page.wait_for_timeout(250)
            page.locator(".ov-close").click()
            page.wait_for_timeout(300)
            ctx.close()

            # ================= E. 동적 단계: 1/3 지금 6:30 → 목표 6:00 = 4단계 =================
            ctx, page = new_ctx(browser, dt(6, 28, 10), errors=errors, tag="E:")
            page.locator('[data-action="obPickWake"][data-field="start"]').click()
            page.wait_for_timeout(120)
            page.locator('[data-action="obTimeStep"][data-delta="-10"]').click()
            page.wait_for_timeout(100)
            page.locator('[data-action="obTimeStep"][data-delta="-10"]').click()
            page.wait_for_timeout(120)
            flow = page.locator(".clock-flow").text_content().replace(" ", "")
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            L3 = page.evaluate(LADDER_JS)
            check("E1 1/3 지금 6:30 → 목표 6:00 · 4단계 동적", "6:30→6:00·4단계" in flow, flow)
            check("E2 동적 2/3 사다리 — '6시 30분 기상' '6시 20분 기상' '6시 10분 기상' '6시 기상' (정각은 '6시 기상')",
                  [x["txt"] for x in L3["steps"]] == ["6시 30분 기상", "6시 20분 기상", "6시 10분 기상", "6시 기상"] and "알람" not in L3["obTxt"], [x["txt"] for x in L3["steps"]])
            check("E3 동적 66일 완성 흐름 — '6 + 20 + 40 = 66일' · 1~4단계 박스가 위",
                  L3["sum"] == "6 + 20 + 40 = 66일" and L3["ladder"]["bottom"] <= L3["road"]["top"], [L3["sum"], L3["ladder"], L3["road"]])
            shot(page, "09-step2-dynamic-4steps.png")
            onboard_finish(page)
            t7 = page.evaluate(TODAY_JS)
            check("E4 저장 후 오늘 화면 — '1단계 · 6:30 기상' · 캡션 3개(동적 예시: 11시 30분 전에 자기) · 한 화면",
                  t7["level"] == "1단계" and t7["hero"] == "6:30기상" and t7["cap"] == 1 and t7["capItems"][0]["t"] == "11시 30분 전에 자기" and t7["docH"] <= 780 and t7["cardBottom"] <= t7["tabsTop"],
                  [t7["level"], t7["hero"], t7["capTxt"], t7["docH"], t7["cardBottom"], t7["tabsTop"]])
            # 모임 탭 — 동적 6:30 시작 습관도 내 현재 단계 시각으로 자동 진입
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(700)
            tmE = page.evaluate(TEAM_JS)
            check("E4b 모임 탭 — 선택 칩 없음 · 동적 6:30 시작 습관은 '6:30' 모임으로 자동 진입",
                  tmE["chips"] == 0 and tmE["chipBtns"] == 0 and tmE["title"] == "6:30" and "나의 기상 · 6:30" in (tmE["me"] or "") and tmE["h1"] == "기상 인증", tmE)
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(400)
            # 동적 3/3 일부 해제 → 캡션에도 그대로
            goto_step3(page)
            page.locator('label[for="envExCb0"]').click()
            page.locator('label[for="envExCb2"]').click()
            page.wait_for_timeout(150)
            save_step3(page)
            t8 = page.evaluate(TODAY_JS)
            check("E5 동적 단계에서도 일부 체크만 캡션 표시 — '주말에도 비슷하게 일어나기' 1개", t8["cap"] == 1 and [x["t"] for x in t8["capItems"]] == ["주말에도 비슷하게 일어나기"], t8["capTxt"])
            ctx.close()

            # ================= F. 옛 저장값 마이그레이션 (긴 문구 + v57 버그로 저장된 옛 예시 3개) =================
            ctx, page = new_ctx(browser, dt(6, 48, 10), errors=errors, tag="F:")
            onboard(page)
            seed = """(args) => {
              const st = JSON.parse(localStorage.getItem('tinyme.v1'));
              const h = st.habits[0];
              h.envs = args.envs; h.envChecked = [true, true, true];
              h.levels.forEach((lv, i) => { lv.action = args.acts[i]; });
              delete h.wakeStart;
              localStorage.setItem('tinyme.v1', JSON.stringify(st));
            }"""
            page.evaluate(seed, {"envs": ENV_LEGACY, "acts": ACT_LEGACY})
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(380)
            t9 = page.evaluate(TODAY_JS)
            st9 = page.evaluate(STORE_JS)
            check("F1 옛 예시 3개(envs)로 저장된 기상 습관 → 오늘 캡션 비움 + 옛 예시 문구 안 뜸",
                  t9["cap"] == 0 and "물컵을 거실 정수기 옆에" not in t9["cardTxt"] and "핸드폰 멀리 두기" not in t9["cardTxt"] and t9["sub"] == "오늘 밤 취침 23:50",
                  [t9["cap"], t9["sub"], t9["cardTxt"][:120]])
            check("F2 메모리 정리 — envs=[] · envChecked=[] · 단계 action 전부 짧은 문구('N시 [M분] 기상')",
                  st9["memEnvs"] == [] and st9["memEnvChecked"] == [] and st9["memActions"] == ACT_SHORT, [st9["memEnvs"], st9["memActions"]])
            check("F3 오늘 화면 한 화면 유지(6:50 기상 · 캡션 없음)", t9["hero"] == "6:50기상" and t9["docH"] <= 780 and t9["cardBottom"] <= t9["tabsTop"], [t9["hero"], t9["docH"], t9["cardBottom"], t9["tabsTop"]])
            shot(page, "10-legacy-migrated-today.png")
            page.locator(".quest-edit").click()
            page.wait_for_selector(".ob.ob-clock", timeout=4000)
            page.locator(".ob .btn-game").click()
            page.wait_for_selector(".ob .rule5-step", timeout=5000)
            L4 = page.evaluate(LADDER_JS)
            check("F4 옛 긴 문구가 남은 습관의 수정 2/3 — 1~6단계 짧은 문구로 표시",
                  [x["txt"] for x in L4["steps"]] == ACT_SHORT and "알람" not in L4["obTxt"], [x["txt"] for x in L4["steps"]])
            shot(page, "11-legacy-edit-step2-short.png")
            page.locator('[data-action="obNext"]').click()
            page.wait_for_selector(".env-ex-list", timeout=5000)
            page.wait_for_timeout(200)
            e5 = page.evaluate(ENV33_JS)
            check("F5 수정 3/3 — 예시 모두 해제 · 직접 추가 없음(옛 예시가 다시 체크돼 보이지 않음)",
                  [x["on"] for x in e5["ex"]] == [False, False, False] and e5["cus"] == [], e5)
            save_step3(page)
            st10 = page.evaluate(STORE_JS)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(350)
            t10 = page.evaluate(TODAY_JS)
            st11 = page.evaluate(STORE_JS)
            check("F6 저장 후 localStorage 에도 정리 — envs=[] · actions 짧은 문구 · 캡션 0개 · 새로고침 유지",
                  st10["envs"] == [] and st10["actions"] == ACT_SHORT and st11["envs"] == [] and st11["actions"] == ACT_SHORT and t10["cap"] == 0,
                  [st11["envs"], st11["actions"], t10["cap"]])
            ctx.close()

            # ================= G. v57 핵심 회귀 — 완료 상태 '오늘 기록 보기 ›'까지 360×780 한 화면 + 390×844 =================
            ctx, page = new_ctx(browser, dt(6, 48, 20), errors=errors, tag="G:")
            onboard(page)
            page.locator(".today-env-cap .tec-item").nth(0).click()
            page.wait_for_timeout(250)
            page.locator(".quest-link").click()
            page.wait_for_timeout(350)
            page.locator(".sheet .choice[data-action='pickDone']").first.click()
            page.wait_for_selector(".gift-card", timeout=6000)
            page.wait_for_timeout(900)
            page.locator(".gift-ok").click()
            page.wait_for_timeout(700)
            t11 = page.evaluate(TODAY_JS)
            check("G1 완료 상태 360×780 한 화면 — 환경 캡션(✓) + '오늘도 해냈어요! · 오늘 기록 보기 ›'까지 1px도 안 잘림",
                  t11["cap"] == 1 and t11["capItems"][0]["on"] is True and "오늘 기록 보기" in (t11["rp"] or "") and t11["docH"] <= 780 and t11["cardBottom"] <= t11["tabsTop"] and t11["record"] and t11["record"]["bottom"] <= t11["tabsTop"] and t11["sw"] <= 360,
                  [t11["rp"], t11["docH"], t11["cardBottom"], t11["tabsTop"], t11["record"]])
            shot(page, "12-today-done-360.png")
            ctx.close()

            ctx, page = new_ctx(browser, dt(6, 48, 25), vw=390, vh=844, errors=errors, tag="H:")
            onboard(page)
            t12 = page.evaluate(TODAY_JS)
            check("H1 390×844 오늘 화면 — 3개 캡션(○) · 한 화면 · 가로 넘침 없음",
                  t12["cap"] == 1 and len(t12["capItems"]) == 3 and t12["docH"] <= 844 and t12["cardBottom"] <= t12["tabsTop"] and t12["sw"] <= 390 and all("○" in x["before"] for x in t12["capItems"]),
                  [t12["docH"], t12["cardBottom"], t12["tabsTop"], t12["sw"]])
            shot(page, "13-today-390.png")
            ctx.close()

            # ================= I. 모임(기상 인증) 탭 — 시간 칩 제거 · 현재 단계 시각 자동 진입 =================
            ctx, page = new_ctx(browser, dt(6, 48, 30), errors=errors, tag="I:")
            onboard(page)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(800)
            tm1 = page.evaluate(TEAM_JS)
            check("I1 모임 탭 — 시간대 선택 칩 6개(줄) 없음", tm1["chips"] == 0 and tm1["chipBtns"] == 0, [tm1["chips"], tm1["chipBtns"]])
            check("I2 1단계(6:50) 습관 → '6:50' 모임 자동 표시 · '오늘 N명 기상' · '나의 기상 · 6:50 · 연속 N일째' · '오늘 인증 전' · 인증 버튼",
                  tm1["h1"] == "기상 인증" and tm1["title"] == "6:50" and tm1["pill"] and tm1["pill"].startswith("오늘 ") and tm1["pill"].endswith("명 기상") and "나의 기상 · 6:50" in (tm1["me"] or "") and tm1["ok"] == "오늘 인증 전" and tm1["cta"] == 1 and tm1["sw"] <= 360,
                  tm1)
            shot(page, "14-team-auto-650.png")
            # 2단계로 승급 → 같은 모임 탭이 '6:40' 으로 자동 전환
            page.evaluate("() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); st.habits[0].currentLevel = 2; localStorage.setItem('tinyme.v1', JSON.stringify(st)); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(300)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(800)
            tm2 = page.evaluate(TEAM_JS)
            check("I3 2단계(6:40) 승급 후 모임 탭 → '6:40' 모임으로 자동 전환 · '나의 기상 · 6:40' · 칩 없음",
                  tm2["chips"] == 0 and tm2["chipBtns"] == 0 and tm2["title"] == "6:40" and "나의 기상 · 6:40" in (tm2["me"] or "") and tm2["h1"] == "기상 인증" and tm2["cardTop"] is not None and tm2["cardTop"] > tm2["headBottom"], tm2)
            shot(page, "15-team-auto-640.png")
            # 모임에서 인증하기 CTA → 보상 사진 시트 열림(현재 2단계 6:45~6:55 창 밖인 06:48? 6:40 기준 6:35~6:45 이므로 시간 밖)
            page.locator(".wake-cta").click()
            page.wait_for_selector(".sheet .wake-win", timeout=3000)
            page.wait_for_timeout(300)
            kick2 = page.evaluate("() => { const k = document.querySelector('.sheet .sheet-kicker'); return k && k.textContent.trim(); }")
            check("I4 모임 탭 인증 버튼 → '기상 인증 · 2단계 6:40' 시트", kick2 == "기상 인증 · 2단계 6:40", kick2)
            ctx.close()

            # ================= J. 3/3 보상(커피한잔) → 오늘의 보상 사진 찍기 시트에 그대로 표시 =================
            ctx, page = new_ctx(browser, dt(6, 48, 20), errors=errors, tag="J:")
            onboard(page, "커피한잔")
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-reward", timeout=3000)
            page.wait_for_timeout(250)
            pj0 = page.evaluate(PHOTO_JS)
            check("J1 3/3 보상 '커피한잔' → '오늘의 보상 사진 찍기' 시트에 '🌅 커피한잔' 그대로 표시", pj0["reward"] == "🌅 커피한잔" and pj0["h3"] == "오늘의 보상 사진 찍기", [pj0["reward"], pj0["h3"]])
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(450)
            # 수정 → 3/3 에서 보상 변경 → 저장 → 시트에 새 보상
            goto_step3(page)
            check("J2 수정 3/3 보상 입력칸에 저장된 '커피한잔' 이 그대로 채워져 있음", page.input_value("#fWakePurpose") == "커피한잔", page.input_value("#fWakePurpose"))
            page.fill("#fWakePurpose", "따뜻한 유자차")
            page.wait_for_timeout(120)
            save_step3(page)
            stj = page.evaluate(STORE_JS)
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-reward", timeout=3000)
            page.wait_for_timeout(250)
            pj1 = page.evaluate(PHOTO_JS)
            check("J3 수정 3/3 보상 변경('따뜻한 유자차') → 저장 후 시트에 '🌅 따뜻한 유자차'", pj1["reward"] == "🌅 따뜻한 유자차" and stj.get("wakePurpose") == "따뜻한 유자차", [pj1["reward"], stj.get("wakePurpose")])
            shot(page, "16-sheet-reward-custom.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(450)
            # 기존 저장 데이터 보상 복구: wakePurpose 가 비어 있고 옛 levels[].reward 에만 '커피한잔' 이 있는 경우
            page.evaluate("""() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0]; h.wakePurpose = ''; h.wakeReward = undefined; h.reward = undefined; h.levels.forEach(l => { l.reward = ''; }); h.levels[0].reward = '커피한잔'; localStorage.setItem('tinyme.v1', JSON.stringify(st)); }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            legacy_mem = page.evaluate("() => { const h = TM.active(); return h ? h.wakePurpose : null; }")
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-reward", timeout=3000)
            page.wait_for_timeout(250)
            pj2 = page.evaluate(PHOTO_JS)
            check("J4 옛 저장값(levels[0].reward='커피한잔') → 시트에 '🌅 커피한잔' 자동 표시 + wakePurpose 로 옮김", pj2["reward"] == "🌅 커피한잔" and legacy_mem == "커피한잔", [pj2["reward"], legacy_mem])

            # 사진 입력 구조 + 앨범·파일에서 선택(오버레이 input, capture 없음) → 정식 미리보기 → 기상 인증 완료
            check("J5 카메라 지원 환경 — 메인은 getUserMedia 버튼 · '앨범·파일에서 선택' 은 label 안에 실제 file input(capture 없음) 을 영역 전체에 투명 오버레이",
                  pj2["shotBtn"] and pj2["shotBtn"]["tag"] == "BUTTON" and pj2["shotBtn"]["action"] == "wakeCameraOpen" and pj2["albumInsideLabel"] and pj2["album"] and pj2["album"]["type"] == "file" and pj2["album"]["accept"] == "image/*" and pj2["album"]["capture"] is None and pj2["album"]["pos"] == "absolute" and pj2["album"]["opacity"] == "0" and pj2["album"]["w"] >= 200,
                  [pj2["shotBtn"], pj2["album"], pj2["albumInsideLabel"]])
            page.set_input_files("#wakeCaptureAlbum", str(img_land))
            page.wait_for_selector(".wake-prev img", timeout=6000)
            page.wait_for_timeout(300)
            pj3 = page.evaluate(PHOTO_JS)
            check("J6 '앨범·파일에서 선택' 으로 사진 고르기 → 720×540 타임스탬프 각인 미리보기 · 정식(연습 배지 없음)",
                  pj3["prev"] and pj3["prev"]["src"].startswith("data:image/jpeg") and pj3["prev"]["nw"] == 720 and pj3["prev"]["nh"] == 540 and pj3["badge"] is None and pj3["prevCap"].startswith("2026.12.27 06:48") and pj3["btns"] == ["기상 인증 완료"] and pj3["retake"] and pj3["retake"]["hasInput"] and pj3["reward"] == "🌅 커피한잔",
                  [pj3["prev"], pj3["badge"], pj3["prevCap"], pj3["btns"], pj3["retake"]])
            shot(page, "17-preview-official-album.png")
            page.get_by_role("button", name="기상 인증 완료").click()
            page.wait_for_selector(".gift-card", timeout=5000)
            page.wait_for_timeout(900)
            gift_txt = page.evaluate("() => { const g = document.querySelector('.gift-card'); return g ? g.textContent.replace(/\\s+/g, ' ').trim() : ''; }")
            page.locator(".gift-ok").click()
            page.wait_for_timeout(650)
            tj = page.evaluate(TODAY_JS)
            check("J7 기상 인증 완료 → 축하 상자에 '🌅 커피한잔' · 오늘 완료 한 화면('오늘 기록 보기 ›'까지 360×780 안 잘림)",
                  "🌅 커피한잔" in gift_txt and "오늘 기록 보기" in (tj["rp"] or "") and tj["docH"] <= 780 and tj["cardBottom"] <= tj["tabsTop"] and tj["record"] and tj["record"]["bottom"] <= tj["tabsTop"] and tj["sw"] <= 360,
                  [gift_txt[:80], tj["rp"], tj["docH"], tj["cardBottom"], tj["tabsTop"], tj["record"]])
            shot(page, "18-today-done-after-photo.png")
            ctx.close()

            # ================= K. 보상 사진 찍기 — 라이브 카메라(찰칵) · fallback · 미지원 =================
            ctx, page = new_ctx(browser, dt(1, 20, 10), errors=errors, tag="K:")
            onboard(page, "커피한잔")
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-shot-locked", timeout=3000)
            page.wait_for_timeout(250)
            pk0 = page.evaluate(PHOTO_JS)
            check("K1 시간 밖 시트 — '인증 시간: 6:45 ~ 6:55' · 보상 '🌅 커피한잔' · '연습으로 찍어 보기'", pk0["lock"] and "6:45~6:55" in pk0["lock"] and pk0["reward"] == "🌅 커피한잔" and pk0["practiceLink"] == "연습으로 찍어 보기", [pk0["lock"], pk0["reward"], pk0["practiceLink"]])
            page.locator(".wake-practice-link").click()
            page.wait_for_selector(".sheet .wake-win.is-practice", timeout=3000)
            page.wait_for_timeout(250)
            pk1 = page.evaluate(PHOTO_JS)
            check("K2 연습 모드 시트 — 보상 '🌅 커피한잔' · 메인 '📷 보상 사진 찍기'(getUserMedia 시도) · 보조 '앨범·파일에서 선택'(오버레이 file input, capture 없음)",
                  pk1["reward"] == "🌅 커피한잔" and pk1["shotBtn"] and pk1["shotBtn"]["tag"] == "BUTTON" and pk1["shotBtn"]["action"] == "wakeCameraOpen" and "보상 사진 찍기" in pk1["shotBtn"]["txt"] and pk1["albumInsideLabel"] and pk1["album"] and pk1["album"]["accept"] == "image/*" and pk1["album"]["capture"] is None,
                  [pk1["reward"], pk1["shotBtn"], pk1["album"]])
            shot(page, "19-practice-sheet.png")
            page.locator('[data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=5000)
            try:
                page.wait_for_function("() => { const v = document.getElementById('wakeCamVideo'); return v && v.videoWidth > 0 && v.readyState >= 2; }", timeout=6000)
            except Exception:
                pass
            page.wait_for_timeout(300)
            pk2 = page.evaluate(PHOTO_JS)
            check("K3 '📷 보상 사진 찍기' 탭 → 시트 안 라이브 카메라 프리뷰(video) + '📸 찰칵' + '카메라 닫기'",
                  pk2["cam"] and pk2["cam"]["w"] > 0 and pk2["cam"]["h"] > 0 and pk2["snap"] and "찰칵" in pk2["snap"] and pk2["camClose"] == "카메라 닫기" and pk2["reward"] == "🌅 커피한잔",
                  [pk2["cam"], pk2["snap"], pk2["camClose"], pk2["reward"]])
            shot(page, "20-practice-live-camera.png")
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=7000)
            page.wait_for_timeout(350)
            pk3 = page.evaluate(PHOTO_JS)
            check("K4 '찰칵' 촬영 → 타임스탬프 각인 연습 미리보기(JPEG) · '연습' 배지 · 보상 '🌅 커피한잔' 유지",
                  pk3["prev"] and pk3["prev"]["src"].startswith("data:image/jpeg") and pk3["prev"]["len"] > 4000 and pk3["prev"]["nw"] > 0 and pk3["prev"]["nh"] > 0 and pk3["badge"] == "연습" and pk3["practiceNote"] == "연습 사진이에요 · 실제 인증과 모임에는 올라가지 않아요." and pk3["reward"] == "🌅 커피한잔" and pk3["prevCap"].endswith("· 연습"),
                  [pk3["prev"], pk3["badge"], pk3["practiceNote"], pk3["prevCap"]])
            check("K5 미리보기의 '사진 다시 찍기' 도 label + 영역 전체 오버레이 input(직접 탭)", pk3["retake"] and pk3["retake"]["tag"] == "LABEL" and pk3["retake"]["hasInput"] and pk3["retake"]["txt"] == "사진 다시 찍기" and pk3["album"] and pk3["album"]["pos"] == "absolute", pk3["retake"])
            shot(page, "21-practice-preview-live.png")
            # 연습 모드에서도 앨범·파일 선택 → 미리보기까지
            page.set_input_files("#wakeCaptureAlbum", str(img_land))
            page.wait_for_timeout(900)
            pk4 = page.evaluate(PHOTO_JS)
            check("K6 연습 모드 '사진 다시 찍기'/'앨범·파일에서 선택' → 720×540으로 다시 각인된 연습 미리보기",
                  pk4["prev"] and pk4["prev"]["nw"] == 720 and pk4["prev"]["nh"] == 540 and pk4["badge"] == "연습" and pk4["reward"] == "🌅 커피한잔", pk4["prev"])
            # 카메라 권한 거부/실패 → 자동 fallback (카메라·파일 label 버튼 + 앨범 버튼)
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(450)
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-shot-locked", timeout=3000)
            page.evaluate("() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('Permission denied', 'NotAllowedError')); }")
            page.locator(".wake-practice-link").click()
            page.wait_for_selector(".sheet .wake-win.is-practice", timeout=3000)
            page.wait_for_timeout(200)
            page.locator('[data-action="wakeCameraOpen"]').click()
            page.wait_for_selector(".wake-cam-hint", timeout=3000)
            page.wait_for_timeout(250)
            pk5 = page.evaluate(PHOTO_JS)
            check("K7 getUserMedia 거부/실패 → 자동 fallback — '카메라를 바로 열 수 없어요' 안내 + 메인 '📷 보상 사진 찍기' 가 label+오버레이 input(capture=environment, image/*)",
                  pk5["offWin"] == "카메라를 바로 열 수 없어요" and pk5["hint"] == "아래 버튼을 눌러 사진을 찍거나 앨범에서 골라 주세요." and pk5["shotTag"] == "LABEL" and pk5["shotInputInsideLabel"] and pk5["shotInput"] and pk5["shotInput"]["type"] == "file" and pk5["shotInput"]["accept"] == "image/*" and pk5["shotInput"]["capture"] == "environment" and pk5["shotInput"]["pos"] == "absolute" and pk5["shotInput"]["opacity"] == "0" and pk5["shotInput"]["w"] >= pk5["shotBtn"]["box"]["w"] - 2 and pk5["shotInput"]["h"] >= pk5["shotBtn"]["box"]["h"] - 2 and pk5["albumInsideLabel"] and pk5["album"]["capture"] is None,
                  [pk5["offWin"], pk5["hint"], pk5["shotTag"], pk5["shotInput"], pk5["shotBtn"], pk5["album"]])
            shot(page, "22-practice-fallback.png")
            page.set_input_files("#wakeCapture", str(img_land))
            page.wait_for_selector(".wake-prev img", timeout=6000)
            page.wait_for_timeout(350)
            pk6 = page.evaluate(PHOTO_JS)
            check("K8 fallback 카메라·파일 버튼으로 사진 고르기 → 연습 미리보기 720×540", pk6["prev"] and pk6["prev"]["nw"] == 720 and pk6["prev"]["nh"] == 540 and pk6["badge"] == "연습", pk6["prev"])
            # getUserMedia 자체가 없는 인앱 WebView 환경
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(450)
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-shot-locked", timeout=3000)
            no_media = page.evaluate("() => { try { Object.defineProperty(Navigator.prototype, 'mediaDevices', { get: () => undefined, configurable: true }); return !navigator.mediaDevices; } catch (e) { return false; } }")
            page.locator(".wake-practice-link").click()
            page.wait_for_selector(".sheet .wake-win.is-practice", timeout=3000)
            page.wait_for_timeout(250)
            pk7 = page.evaluate(PHOTO_JS)
            check("K9 getUserMedia 미지원(인앱 WebView) → 처음부터 메인 버튼 자체가 label+오버레이 input(capture=environment) · 빠진 게 없음",
                  no_media and pk7["shotTag"] == "LABEL" and pk7["shotInputInsideLabel"] and pk7["shotInput"] and pk7["shotInput"]["accept"] == "image/*" and pk7["shotInput"]["capture"] == "environment" and pk7["shotInput"]["pos"] == "absolute" and pk7["shotInput"]["opacity"] == "0" and pk7["shotInput"]["w"] >= pk7["shotBtn"]["box"]["w"] - 2 and pk7["shotInput"]["h"] >= pk7["shotBtn"]["box"]["h"] - 2 and pk7["albumInsideLabel"] and pk7["album"]["capture"] is None and pk7["reward"] == "🌅 커피한잔",
                  [no_media, pk7["shotTag"], pk7["shotInput"], pk7["shotBtn"], pk7["reward"]])
            shot(page, "23-practice-no-media-label.png")
            page.set_input_files("#wakeCapture", str(img_land))
            page.wait_for_selector(".wake-prev img", timeout=6000)
            page.wait_for_timeout(350)
            pk8 = page.evaluate(PHOTO_JS)
            check("K10 미지원 환경에서도 file input 으로 사진 선택 → 타임스탬프 연습 미리보기까지 완료", pk8["prev"] and pk8["prev"]["src"].startswith("data:image/jpeg") and pk8["prev"]["nw"] == 720 and pk8["prev"]["nh"] == 540 and pk8["badge"] == "연습", pk8["prev"])
            ctx.close()

            check("Z1 페이지 에러 없음", len(errors) == 0, errors)
        finally:
            browser.close()
            if srv:
                srv.shutdown()

    ok = sum(1 for r in results if r["ok"])
    print("\n%d/%d 통과" % (ok, len(results)))
    OUT.write_text(json.dumps({"version": VERSION, "passed": ok, "total": len(results),
                               "at": datetime.datetime.now(KST).isoformat(timespec="seconds"), "results": results}, ensure_ascii=False, indent=1))
    sys.exit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()
