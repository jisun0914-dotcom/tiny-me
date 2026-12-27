"""아침나무 v20261227-57 QA (360×780 · 390×844) —
① 오늘 화면: 아래 '환경 체크' 박스(.env-direct) 제거 → '6:50 기상' 바로 아래 얇은 환경 캡션(11.5px)
   · 중복되는 '오늘 밤 취침 23:50' 줄 제거(환경 항목이 있으면) · 누르면 취소선 토글(envDone)
   · 예전 저장값 '23:50 전에 눕기 (7시간 수면)' → '11시 50분 전에 자기' 자동 매핑
   · 환경 항목이 없을 때만 '오늘 밤 취침 23:50' 폴백
   · 360×780 한 화면에 1단계 → 6:50 기상 → 환경 캡션 → 나무 → N/66일 바 → 기상 인증하기 / 오늘도 해냈어요! + 오늘 기록 보기 › 까지 안 잘림
② 기상 인증 시트(±5분 창 · 총 10분):
   · 시간 안(6:45~6:55): '지금 바로 인증 가능! (6:45 ~ 6:55)' · '보상 사진 찍기'(capture=environment · accept=image/*)
   · 시간 밖: '인증 시간: 6:45 ~ 6:55' · 잠금 버튼 '6:45~6:55에 열려요'(disabled) · '연습으로 찍어 보기' 링크
   · 경계: 06:44 밖 · 06:45 안 · 06:55 안 · 06:56 밖 · 6단계(6:00) 06:03 → 5:55 ~ 6:05 안
③ 보상 사진(Canvas 타임스탬프 각인):
   · 입력 사진을 최대 720px JPEG(quality 0.72)로 리사이즈(가로 1600×1200 → 720×540, 세로 900×1600 → 405×720)
   · 아래 딥그린 스크림(하단 평균 밝기 < 상단) + 흰 글씨(촬영 시각 '2026.12.27 06:48' · '아침나무 · 1단계 6:50') 픽셀 확인
   · 연습 모드: '연습' 배지·'연습 사진이에요 · 실제 인증과 모임에는 올라가지 않아요.' · 기록/모임 저장 없음
④ 정식 인증 완료: 오늘 완료(done · mission reward_photo) + 축하 상자 '오늘의 기상, 해냈어요!' + '1 / 66일'
   + 모임 '기상 인증' 피드에 타임스탬프 사진·기상 시각(06:48)·보상 한 줄('🌅 조용히 커피 한 잔') 표시
   + localStorage checkins에 photo(data:image/jpeg) · reward · taken_at · target · message('기상 인증 · 06:48 · 조용히 커피 한 잔')
   + Supabase POST는 차단(라이브 QA에서 시험 행을 남기지 않음)
⑤ 서버 row(다른 사람) 표시: 새 메시지 '기상 인증 · 06:47 · 요가매트' → 텍스트로 표시, 옛 '물 한 잔 마시고 기상 인증'은 숨김
⑥ 보상이 비어 있으면 '나만의 아침 보상'
⑦ 실패를 기록해도 나무·N/66일 그대로
⑧ 390×844에서도 오늘 화면 한 화면

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v57.py [--base URL] [--local]
"""
import argparse
import base64
import datetime
import functools
import io
import json
import pathlib
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261227-57"
SHOTS = ROOT / "qa" / "shots" / "wake57"
OUT = ROOT / "qa" / "wake_v57.json"
TMP = ROOT / "qa" / "shots" / "wake57"
KST = datetime.timezone(datetime.timedelta(hours=9))
ENV_DEFAULT = ["11시 50분 전에 자기", "주말에도 비슷하게 일어나기", "핸드폰 멀리 두기"]


def dt(h, m, s=0):
    return datetime.datetime(2026, 12, 27, h, m, s, tzinfo=KST)


def make_photo(path, w, h):
    """합성 테스트 사진 — 위는 밝은 아침 그라데이션, 가운데 컵(흰 타원 + 세이지 받침)."""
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
    TMP.mkdir(parents=True, exist_ok=True)
    img_land = make_photo(TMP / "test-cup-land.jpg", 1600, 1200)
    img_port = make_photo(TMP / "test-cup-port.jpg", 900, 1600)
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

    def new_ctx(browser, clock, vw=360, vh=780, errors=None, tag="", fake_rows=None):
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1,
                                  has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.on("pageerror", lambda e: errors.append(tag + str(e)) if errors is not None else None)
        posts = []
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())

        def cheer_route(route):
            req = route.request
            if req.method in ("GET", "OPTIONS"):
                if req.method == "GET":
                    # 피드 개수 검증을 결정적으로 만들기 위해 서버 행은 모형(기본 빈 목록 / C는 fake_rows)으로 응답
                    rows = fake_rows if fake_rows is not None else []
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(rows, ensure_ascii=False))
                    return
                route.continue_()
                return
            posts.append(req.method)
            route.abort()

        page.route("**/rest/v1/habit_group_cheers*", cheer_route)
        if clock is not None:
            page.clock.install(time=clock)
        page.goto(base, wait_until="networkidle")
        page.evaluate("() => { localStorage.clear(); }")
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#overlayRoot .ob", timeout=9000)
        page.wait_for_timeout(200)
        return ctx, page, posts

    def onboard(page, purpose="조용히 커피 한 잔"):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.get_by_role("button", name="다음").click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        if purpose:
            page.fill("#fWakePurpose", purpose)
        page.get_by_role("button", name="🌱 습관 시작!").click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(450)

    TODAY_JS = """() => {
      const q = document.getElementById('questCard');
      const tabs = document.getElementById('tabbar');
      const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height), left: Math.round(b.left), right: Math.round(b.right) }; };
      return {
        level: q.querySelector('.today-level') && q.querySelector('.today-level').textContent.trim(),
        hero: q.querySelector('.today-hero') && q.querySelector('.today-hero').textContent.trim(),
        cap: q.querySelectorAll('.today-env-cap').length,
        capTxt: document.querySelector('.today-env-cap') && document.querySelector('.today-env-cap').textContent.replace(/\\s+/g, ' ').trim(),
        capItems: Array.from(document.querySelectorAll('.today-env-cap .tec-item')).map(b => ({ t: b.textContent.trim(), on: b.classList.contains('is-on'), pressed: b.getAttribute('aria-pressed'), deco: getComputedStyle(b).textDecorationLine })),
        capFont: document.querySelector('.today-env-cap .tec-item') ? getComputedStyle(document.querySelector('.today-env-cap .tec-item')).fontSize : null,
        sub: q.querySelector('.today-hero-sub') && q.querySelector('.today-hero-sub').textContent.replace(/\\s+/g, ' ').trim(),
        envDirect: document.querySelectorAll('.env-direct, .env-direct-head, .env-row, .env-card').length,
        tree: rec(q.querySelector('.quest-tree')),
        svg: rec(q.querySelector('.qt-svg')),
        course: rec(q.querySelector('.wake-course')),
        actions: rec(q.querySelector('.actions')),
        record: rec(q.querySelector('.record-panel')),
        mainBtn: q.querySelector('.actions .btn') && q.querySelector('.actions .btn').textContent.trim(),
        mainAction: q.querySelector('.actions .btn') && q.querySelector('.actions .btn').dataset.action,
        link: q.querySelector('.quest-link') && q.querySelector('.quest-link').textContent.trim(),
        rp: q.querySelector('.record-panel') && q.querySelector('.record-panel').textContent.replace(/\\s+/g, ' ').trim(),
        count: q.querySelector('.wc-count') && q.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(),
        treeStage: q.querySelector('.quest-tree') && q.querySelector('.quest-tree').dataset.stage,
        treeDay: q.querySelector('.quest-tree') && q.querySelector('.quest-tree').dataset.day,
        docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
        cardBottom: Math.round(q.getBoundingClientRect().bottom), tabsTop: Math.round(tabs.getBoundingClientRect().top)
      };
    }"""

    SHEET_JS = """() => {
      const s = document.querySelector('.sheet');
      if (!s) return null;
      const inp = document.getElementById('wakeCapture');
      return {
        txt: s.textContent.replace(/\\s+/g, ' ').trim(),
        kick: s.querySelector('.sheet-kicker') && s.querySelector('.sheet-kicker').textContent.trim(),
        h3: s.querySelector('h3') && s.querySelector('h3').textContent.trim(),
        reward: s.querySelector('.wake-reward') && s.querySelector('.wake-reward').textContent.replace(/\\s+/g, ' ').trim(),
        winOn: s.querySelectorAll('.wake-win.is-on').length,
        winOnTxt: s.querySelector('.wake-win.is-on') && s.querySelector('.wake-win.is-on').textContent.replace(/\\s+/g, ' ').trim(),
        winOff: s.querySelector('.wake-win.is-off') && s.querySelector('.wake-win.is-off').textContent.replace(/\\s+/g, ' ').trim(),
        winHint: s.querySelector('.wake-win-hint') && s.querySelector('.wake-win-hint').textContent.trim(),
        winPractice: s.querySelector('.wake-win.is-practice') && s.querySelector('.wake-win.is-practice').textContent.replace(/\\s+/g, ' ').trim(),
        shot: s.querySelector('.wake-shot') && s.querySelector('.wake-shot').textContent.replace(/\\s+/g, ' ').trim(),
        shotTag: s.querySelector('.wake-shot') && s.querySelector('.wake-shot').tagName,
        locked: s.querySelector('.wake-shot-locked') && { t: s.querySelector('.wake-shot-locked').textContent.replace(/\\s+/g, ' ').trim(), disabled: s.querySelector('.wake-shot-locked').disabled },
        practiceLink: s.querySelector('.wake-practice-link') && s.querySelector('.wake-practice-link').textContent.trim(),
        input: inp ? { accept: inp.accept, capture: inp.getAttribute('capture'), hidden: inp.hidden, type: inp.type } : null,
        prev: s.querySelector('.wake-prev img') ? { len: s.querySelector('.wake-prev img').src.length, src: s.querySelector('.wake-prev img').src.slice(0, 23) } : null,
        prevBadge: s.querySelector('.wake-prev-badge') && s.querySelector('.wake-prev-badge').textContent.trim(),
        prevCap: s.querySelector('.wake-prev-cap') && s.querySelector('.wake-prev-cap').textContent.trim(),
        practiceNote: s.querySelector('.wake-practice-note') && s.querySelector('.wake-practice-note').textContent.trim(),
        retake: s.querySelector('.wake-retake') && s.querySelector('.wake-retake').textContent.trim(),
        btns: Array.from(s.querySelectorAll('.btn')).map(b => b.textContent.replace(/\\s+/g, ' ').trim()),
        oldHold: s.querySelectorAll('.wake-hold, #wakeHold, .wake-hold-bar').length,
        has3s: s.textContent.includes('3초'),
        hasWater: s.textContent.includes('물 한 잔')
      };
    }"""

    PIXEL_JS = """async () => {
      const img = document.querySelector('.wake-prev img');
      if (!img) return null;
      const im = new Image(); im.src = img.src; await im.decode();
      const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight;
      const x = c.getContext('2d'); x.drawImage(im, 0, 0);
      const lum = (d, i) => 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
      const region = (rx, ry, rw, rh) => {
        const d = x.getImageData(Math.round(rx * c.width), Math.round(ry * c.height), Math.round(rw * c.width), Math.round(rh * c.height)).data;
        let s = 0, n = 0, w = 0, minY = 1e9, maxY = -1;
        for (let i = 0; i < d.length; i += 4) { const l = lum(d, i); s += l; n++; if (l > 225) { w++; const yy = Math.floor((i / 4) / Math.round(rw * c.width)); if (yy < minY) minY = yy; if (yy > maxY) maxY = yy; } }
        return { mean: +(s / n).toFixed(1), white: w, span: maxY - minY };
      };
      const src = img.src;
      const b64 = src.split(',')[1] || '';
      return { w: c.width, h: c.height, bytes: Math.floor(b64.length * 3 / 4), len: src.length, jpeg: src.startsWith('data:image/jpeg'),
        top: region(0.08, 0.04, 0.84, 0.16), mid: region(0.08, 0.42, 0.84, 0.10),
        botLeft: region(0.03, 0.72, 0.58, 0.27), botRight: region(0.66, 0.72, 0.31, 0.27) };
    }"""

    STORE_JS = """() => {
      const t = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}');
      const s = JSON.parse(localStorage.getItem('tinyme.v1') || '{}');
      const cks = (t.checkins || []);
      const h = (s.habits || [])[0] || null;
      const c = cks[0] || {};
      const logKeys = h ? Object.keys(h.logs || {}) : [];
      return {
        n: cks.length, keys: Object.keys(c), photo: typeof c.photo === 'string' ? c.photo.slice(0, 23) : '',
        photoLen: (c.photo || '').length, message: c.message || '', reward: c.reward || '', taken_at: c.taken_at || '',
        target: c.target || '', group: c.group_key || '', date: c.date || '', mine: !!c.mine, method: c.method || '',
        log: h && logKeys.length ? h.logs[logKeys[0]] : null, logKeys,
        habitEnvDone: h && h.envDone ? h.envDone : null
      };
    }"""

    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            # ================= A. 시간 밖(01:20) — 오늘 화면(환경 캡션)·시트 잠금·연습 사진 =================
            ctx, page, posts = new_ctx(browser, dt(1, 20, 10), errors=errors, tag="A:")
            onboard(page)
            t = page.evaluate(TODAY_JS)
            check("A1 오늘 화면 — 아래 '환경 체크' 박스(.env-direct) 완전히 제거", t["envDirect"] == 0 and t["cap"] == 1, [t["envDirect"], t["cap"]])
            check("A2 '6:50 기상' 바로 아래 얇은 환경 캡션 — 3/3 저장 항목 3개 그대로", t["capItems"] and [x["t"] for x in t["capItems"]] == ENV_DEFAULT and t["capFont"] == "11.5px", [t["capTxt"], t["capFont"]])
            check("A3 중복되는 '오늘 밤 취침 23:50' 줄 제거 (환경 항목이 있으면)", t["sub"] is None and "오늘 밤 취침" not in (t["capTxt"] or ""), [t["sub"], t["capTxt"]])
            check("A4 상단 순서 — 1단계 → 6:50 기상 → 환경 캡션(나무 위) … 나무 → 막대 → 버튼", t["level"] == "1단계" and t["hero"] == "6:50기상" and t["tree"]["top"] > 0 and t["course"]["top"] >= t["tree"]["bottom"] and t["actions"]["top"] >= t["course"]["bottom"], [t["level"], t["hero"], t["tree"], t["course"], t["actions"]])
            check("A5 오늘 화면 360×780 한 화면 — 카드·버튼·링크까지 1px도 안 잘림", t["docH"] <= 780 and t["cardBottom"] <= t["tabsTop"] and t["sw"] <= 360 and t["actions"]["bottom"] <= t["tabsTop"], [t["docH"], t["cardBottom"], t["tabsTop"], t["sw"]])
            check("A6 메인 버튼 '기상 인증하기' · 아래 '최소만 했어요 · 아쉽게 못 했어요'", t["mainBtn"] == "기상 인증하기" and t["mainAction"] == "openWakeMission" and t["link"] == "최소만 했어요 · 아쉽게 못 했어요", [t["mainBtn"], t["link"]])
            shot(page, "01-today-0120.png")

            # 캡션 항목 누르면 취소선 토글(envDone)
            page.locator(".today-env-cap .tec-item").nth(0).click()
            page.wait_for_timeout(280)
            t1 = page.evaluate(TODAY_JS)
            st1 = page.evaluate(STORE_JS)
            today_key = page.evaluate("() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); }")
            check("A7 캡션 항목 탭 → 취소선 + aria-pressed (envDone 저장)", t1["capItems"][0]["on"] is True and t1["capItems"][0]["pressed"] == "true" and "line-through" in t1["capItems"][0]["deco"] and t1["capItems"][1]["on"] is False and st1["habitEnvDone"] and st1["habitEnvDone"].get(today_key) == [True, False, False], [t1["capItems"][0], st1["habitEnvDone"]])
            page.locator(".today-env-cap .tec-item").nth(0).click()
            page.wait_for_timeout(250)
            t2 = page.evaluate(TODAY_JS)
            check("A8 다시 탭 → 해제(0으로 복귀)", t2["capItems"][0]["on"] is False and t2["capItems"][0]["pressed"] == "false", t2["capItems"][0])
            shot(page, "02-today-env-toggled.png")

            # 기상 인증하기 → 시간 밖 시트
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-win", timeout=3000)
            page.wait_for_timeout(350)
            s = page.evaluate(SHEET_JS)
            check("A9 시트 — '기상 인증 · 1단계 6:50' · '오늘의 보상 사진 찍기' · 보상 '🌅 조용히 커피 한 잔'", s["kick"] == "기상 인증 · 1단계 6:50" and s["h3"] == "오늘의 보상 사진 찍기" and s["reward"] == "🌅 조용히 커피 한 잔", [s["kick"], s["h3"], s["reward"]])
            check("A10 시간 밖 — '인증 시간: 6:45 ~ 6:55' + 시작 전 안내", s["winOff"] == "인증 시간: 6:45 ~ 6:55" and s["winHint"] == "6:45부터 찍을 수 있어요." and s["winOn"] == 0, [s["winOff"], s["winHint"]])
            check("A11 기본 버튼 잠금 — '6:45~6:55에 열려요' 비활성 · 아래 '연습으로 찍어 보기' 링크", s["locked"] and s["locked"]["disabled"] is True and s["locked"]["t"].replace("🔒 ", "") == "6:45~6:55에 열려요" and s["practiceLink"] == "연습으로 찍어 보기" and s["input"] is None, [s["locked"], s["practiceLink"]])
            check("A12 옛 3초 꾹 + 물 한 잔 안내 없음", s["oldHold"] == 0 and s["has3s"] is False and s["hasWater"] is False, [s["oldHold"], s["has3s"], s["hasWater"]])
            shot(page, "03-sheet-locked.png")

            # 연습으로 찍어 보기
            page.locator(".wake-practice-link").click()
            page.wait_for_timeout(350)
            sp = page.evaluate(SHEET_JS)
            check("A13 연습 모드 — '연습 모드 · 실제 인증과 모임에는 올라가지 않아요' + 사진 찍기 버튼 활성", sp["winPractice"] and "연습 모드" in sp["winPractice"] and "올라가지 않아요" in sp["winPractice"] and sp["shot"] and sp["shotTag"] == "LABEL", [sp["winPractice"], sp["shot"], sp["shotTag"]])
            check("A14 카메라 바로 촬영 입력 — type=file · accept=image/* · capture=environment", sp["input"] and sp["input"]["type"] == "file" and sp["input"]["accept"] == "image/*" and sp["input"]["capture"] == "environment", sp["input"])
            shot(page, "04-sheet-practice.png")

            # 세로 사진(900×1600) → 405×720 리사이즈 + 연습 배지
            page.set_input_files("#wakeCapture", str(img_port))
            page.wait_for_selector(".wake-prev img", timeout=6000)
            page.wait_for_timeout(350)
            sx = page.evaluate(SHEET_JS)
            px = page.evaluate(PIXEL_JS)
            check("A15 세로 사진 900×1600 → 최대 720px: 405×720 JPEG", px and px["jpeg"] and px["w"] == 405 and px["h"] == 720, px and [px["w"], px["h"], px["jpeg"]])
            check("A16 연습 미리보기 — '연습' 배지 · '연습 사진이에요 · 실제 인증과 모임에는 올라가지 않아요.' · 캡션 '… · 연습'", sx["prevBadge"] == "연습" and sx["practiceNote"] == "연습 사진이에요 · 실제 인증과 모임에는 올라가지 않아요." and sx["prevCap"].endswith("· 연습") and "기상 인증 완료" not in sx["btns"], [sx["prevBadge"], sx["practiceNote"], sx["prevCap"], sx["btns"]])
            check("A17 각인 픽셀(연습) — 하단 스크림(평균 밝기 상단>하단) · 흰 글씨 왼쪽(시각·단계) + 오른쪽('연습' 배지)", px["botLeft"]["mean"] < px["top"]["mean"] - 25 and px["botLeft"]["white"] > 40 and px["botRight"]["white"] > 10 and px["botLeft"]["span"] > 8, [px["top"]["mean"], px["botLeft"]["mean"], px["botLeft"]["white"], px["botRight"]["white"], px["botLeft"]["span"]])
            shot(page, "05-practice-preview.png")

            # 연습은 기록·모임에 남지 않음
            stp = page.evaluate(STORE_JS)
            check("A18 연습 사진은 오늘 완료·모임 인증에 저장되지 않음 (로그 0 · checkins 0)", stp["n"] == 0 and len(stp["logKeys"]) == 0, [stp["n"], stp["logKeys"]])
            page.get_by_role("button", name="닫기").first.click()
            page.wait_for_timeout(450)
            t3 = page.evaluate(TODAY_JS)
            check("A19 연습 후 닫기 → 오늘 화면은 여전히 '기상 인증하기' (미완료)", t3["mainBtn"] == "기상 인증하기" and t3["record"] is None, t3["mainBtn"])
            check("A20 Supabase 쓰기 차단 확인(연습에서는 시도 없음)", len(posts) == 0, posts)
            ctx.close()

            # ================= B. 시간 안(06:48) — 정식 인증·타임스탬프·오늘 완료·모임 피드 =================
            ctx, page, posts = new_ctx(browser, dt(6, 48, 5), errors=errors, tag="B:")
            onboard(page)
            t = page.evaluate(TODAY_JS)
            check("B1 시간 안 오늘 화면 — 환경 캡션 + 미완료 버튼", t["cap"] == 1 and t["mainBtn"] == "기상 인증하기" and t["docH"] <= 780 and t["cardBottom"] <= t["tabsTop"], [t["capTxt"], t["docH"], t["cardBottom"]])
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-win", timeout=3000)
            page.wait_for_timeout(350)
            s = page.evaluate(SHEET_JS)
            check("B2 시간 안 — '지금 바로 인증 가능! (6:45 ~ 6:55)' · 연습 링크 없음", s["winOn"] == 1 and s["winOnTxt"].replace("지금 바로 인증 가능! ", "").startswith("(6:45 ~ 6:55)") and s["practiceLink"] is None and s["locked"] is None, [s["winOnTxt"], s["practiceLink"], s["locked"]])
            check("B3 '📷 보상 사진 찍기' 버튼 활성 + capture=environment 입력", s["shot"] and "보상 사진 찍기" in s["shot"] and s["shotTag"] == "LABEL" and s["input"] and s["input"]["capture"] == "environment" and s["input"]["accept"] == "image/*", [s["shot"], s["shotTag"], s["input"]])
            shot(page, "06-sheet-in-window.png")

            # 가로 사진(1600×1200) → 720×540
            page.set_input_files("#wakeCapture", str(img_land))
            page.wait_for_selector(".wake-prev img", timeout=6000)
            page.wait_for_timeout(350)
            sx = page.evaluate(SHEET_JS)
            px = page.evaluate(PIXEL_JS)
            check("B4 가로 사진 1600×1200 → 720×540 JPEG · ~50~90KB급 용량", px["jpeg"] and px["w"] == 720 and px["h"] == 540 and 8000 <= px["bytes"] <= 180000, [px["w"], px["h"], px["bytes"]])
            check("B5 정식 미리보기 — '연습' 배지 없음 · 캡션 '2026.12.27 06:48 · 1단계 6:50' · '기상 인증 완료' + '사진 다시 찍기'", sx["prevBadge"] is None and sx["prevCap"] == "2026.12.27 06:48 · 1단계 6:50" and sx["btns"] == ["기상 인증 완료"] and sx["retake"] == "사진 다시 찍기", [sx["prevBadge"], sx["prevCap"], sx["btns"], sx["retake"]])
            check("B6 각인 픽셀(정식) — 스크림 + 왼쪽 흰 글씨(시각 YYYY.MM.DD HH:MM · 라벨) · 오른쪽 '연습' 배지 없음", px["botLeft"]["mean"] < px["top"]["mean"] - 25 and px["botLeft"]["mean"] < px["mid"]["mean"] and px["botLeft"]["white"] > 40 and px["botLeft"]["span"] > 10 and px["botRight"]["white"] == 0, [px["top"]["mean"], px["mid"]["mean"], px["botLeft"]["mean"], px["botLeft"]["white"], px["botLeft"]["span"], px["botRight"]["white"]])
            shot(page, "07-preview-stamped.png")

            # 완료 → 축하 상자
            page.get_by_role("button", name="기상 인증 완료").click()
            page.wait_for_selector(".gift-card", timeout=5000)
            page.wait_for_timeout(950)
            gf = page.evaluate("() => { const k = document.querySelector('.gift-k'), r = document.querySelector('.gift-reward'), s = document.querySelector('.gift-sub'); return { k: k && k.textContent.trim(), r: r && r.textContent.trim(), s: s && s.textContent.trim() }; }")
            check("B7 정식 인증 완료 → 축하 상자 '오늘의 기상, 해냈어요!' + '🌅 조용히 커피 한 잔'", gf["k"] == "오늘의 작은 성공" and gf["r"] == "오늘의 기상, 해냈어요!" and gf["s"] == "🌅 조용히 커피 한 잔", gf)
            shot(page, "08-gift.png")
            page.locator(".gift-ok").click()
            page.wait_for_timeout(550)
            td = page.evaluate(TODAY_JS)
            st = page.evaluate(STORE_JS)
            check("B8 오늘 카드 자동 완료 — '✓ 오늘도 해냈어요!' + '오늘 기록 보기 ›' · '1 / 66일' · 나무 1일 성장", td["rp"] == "✓오늘도 해냈어요!오늘 기록 보기 ›" and td["count"] == "1 / 66일" and td["treeDay"] == "1" and td["treeStage"] != "0", [td["rp"], td["count"], td["treeDay"], td["treeStage"]])
            check("B9 오늘 기록 저장 — done · mission reward_photo · reward '조용히 커피 한 잔'", st["log"] and st["log"]["status"] == "done" and st["log"].get("mission") == "reward_photo" and st["log"].get("reward") == "조용히 커피 한 잔" and st["log"].get("level") == 1, st["log"])
            check("B10 완료 화면도 360×780 한 화면 — '오늘 기록 보기 ›'까지 안 잘림", td["docH"] <= 780 and td["cardBottom"] <= td["tabsTop"] and td["record"] and td["record"]["bottom"] <= td["tabsTop"] and td["sw"] <= 360, [td["docH"], td["cardBottom"], td["tabsTop"], td["record"]])
            shot(page, "09-today-done.png")

            check("B11 모임 인증 1건 — photo(data:image/jpeg) · reward · taken_at · target 6:50 · message '기상 인증 · 06:48 · 조용히 커피 한 잔'",
                  st["n"] == 1 and st["photo"].startswith("data:image/jpeg") and st["photoLen"] > 8000 and st["reward"] == "조용히 커피 한 잔" and st["target"] == "6:50" and st["group"] == "wake-650" and st["mine"] is True and st["method"] == "photo" and st["message"] == "기상 인증 · 06:48 · 조용히 커피 한 잔" and st["date"] == today_key,
                  [st["n"], st["photo"], st["photoLen"], st["reward"], st["target"], st["group"], st["message"], st["taken_at"]])
            check("B12 Supabase POST는 QA에서 차단(시험 행 안 남김) · 시도는 1회", posts == ["POST"], posts)

            # 모임 탭 → 기상 인증 피드
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(1000)
            tm = page.evaluate("""() => { const g = document.getElementById('view-group'); const img = g.querySelector('.team-photo'); const row = g.querySelector('.team-row'); return {
              h1: g.querySelector('.page-head h1').textContent.trim(), title: g.querySelector('.team-card h2').textContent.trim(), pill: g.querySelector('.pill-note').textContent.trim(),
              me: g.querySelector('.team-me').textContent.replace(/\\s+/g, ' ').trim(), ok: g.querySelector('.team-ok') && g.querySelector('.team-ok').textContent.trim(), cta: g.querySelectorAll('.wake-cta').length,
              rows: g.querySelectorAll('.team-row').length, rowTxt: row && row.textContent.replace(/\\s+/g, ' ').trim(),
              nick: row && row.querySelector('.team-nick') && row.querySelector('.team-nick').textContent.trim(), mineEm: row && row.querySelector('.team-nick em') && row.querySelector('.team-nick em').textContent.trim(),
              sub: row && row.querySelector('.team-sub') && row.querySelector('.team-sub').textContent.trim(),
              img: img ? { len: img.src.length, nw: img.naturalWidth, nh: img.naturalHeight, src: img.src.slice(0, 23) } : null,
              cap: g.querySelector('.team-photo-cap') && g.querySelector('.team-photo-cap').textContent.trim(),
              sw: document.documentElement.scrollWidth }; }""")
            check("B13 모임 → '기상 인증' 피드 · 6:50 · '오늘 1명 기상' · '오늘 인증 ✓' · 인증 버튼 숨김", tm["h1"] == "기상 인증" and tm["title"] == "6:50" and tm["pill"] == "오늘 1명 기상" and tm["me"] == "나의 기상 · 6:50 · 연속 1일째오늘 인증 ✓" and tm["ok"] == "오늘 인증 ✓" and tm["cta"] == 0 and tm["rows"] == 1, [tm["h1"], tm["title"], tm["pill"], tm["me"], tm["cta"]])
            check("B14 피드 — 타임스탬프 박힌 보상 사진(720×540) + '나' + '06:48 · 연속 1일째' + '🌅 조용히 커피 한 잔'", tm["img"] and tm["img"]["nw"] == 720 and tm["img"]["nh"] == 540 and tm["img"]["src"].startswith("data:image/jpeg") and tm["mineEm"] == "나" and tm["sub"].startswith("06:48") and tm["cap"] == "🌅 조용히 커피 한 잔", [tm["img"], tm["nick"], tm["mineEm"], tm["sub"], tm["cap"]])
            check("B15 피드 가로 넘침 없음", tm["sw"] <= 360, tm["sw"])
            shot(page, "10-team-feed-photo.png")
            ctx.close()

            # ================= C. 서버 row(다른 사람) — 텍스트 보상 표시 / 옛 메시지 숨김 =================
            fake = [
                {"id": 201, "group_key": "wake-650", "nickname": "햇살 새싹 12", "message": "기상 인증 · 06:47 · 요가매트", "cheers": 2, "days": 5, "streak": 5, "created_at": "2026-12-26T21:47:00+00:00"},
                {"id": 202, "group_key": "wake-650", "nickname": "오래된 이웃", "message": "물 한 잔 마시고 기상 인증", "cheers": 0, "days": 3, "streak": 0, "created_at": "2026-12-26T21:30:00+00:00"},
            ]
            ctx, page, posts = new_ctx(browser, dt(6, 48, 10), errors=errors, tag="C:", fake_rows=fake)
            onboard(page)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(1100)
            cf = page.evaluate("""() => { const g = document.getElementById('view-group'); return { pill: g.querySelector('.pill-note').textContent.trim(), rows: Array.from(g.querySelectorAll('.team-row')).map(r => ({ txt: r.textContent.replace(/\\s+/g, ' ').trim(), msg: r.querySelector('.team-msg') && r.querySelector('.team-msg').textContent.trim(), rw: r.querySelector('.team-reward') && r.querySelector('.team-reward').textContent.trim(), img: !!r.querySelector('.team-photo'), sub: r.querySelector('.team-sub') && r.querySelector('.team-sub').textContent.trim() })) }; }""")
            r201 = [r for r in cf["rows"] if "햇살 새싹 12" in r["txt"]]
            r202 = [r for r in cf["rows"] if "오래된 이웃" in r["txt"]]
            check("C1 서버 row — 새 메시지 '기상 인증 · 06:47 · 요가매트'를 보상 한 줄로 한 번만 표시(사진 없는 다른 사람)", r201 and r201[0]["msg"] == "기상 인증 · 06:47 · 요가매트" and r201[0]["rw"] is None and r201[0]["img"] is False and r201[0]["sub"].startswith("06:47"), cf["rows"])
            check("C2 옛 메시지 '물 한 잔 마시고 기상 인증'은 숨김", r202 and r202[0]["msg"] is None and "물 한 잔" not in r202[0]["txt"] and r202[0]["sub"].startswith("06:30"), r202)
            check("C3 서버 오늘 2건 모두 표시('오늘 2명 기상')", cf["pill"] == "오늘 2명 기상", cf["pill"])
            shot(page, "11-team-server-rows.png")
            ctx.close()

            # ================= D. 시간 경계 · 단계별 창 =================
            def sheet_at(clock, tag, setup=None, purpose="커피 한 잔"):
                ctx, page, posts = new_ctx(browser, clock, errors=errors, tag=tag + ":")
                onboard(page, purpose)
                if setup:
                    page.evaluate(setup)
                    page.reload(wait_until="networkidle")
                    page.wait_for_selector("#questCard", timeout=6000)
                    page.wait_for_timeout(350)
                page.get_by_role("button", name="기상 인증하기").click()
                page.wait_for_selector(".sheet .wake-win", timeout=3000)
                page.wait_for_timeout(300)
                return ctx, page

            ctx, page = sheet_at(dt(6, 44, 20), "D1")
            s = page.evaluate(SHEET_JS)
            check("D1 06:44 → 시간 밖(시작 전) '6:45부터 찍을 수 있어요.'", s["winOn"] == 0 and s["winOff"] == "인증 시간: 6:45 ~ 6:55" and s["winHint"] == "6:45부터 찍을 수 있어요.", [s["winOff"], s["winHint"]])
            ctx.close()
            ctx, page = sheet_at(dt(6, 45, 20), "D2")
            s = page.evaluate(SHEET_JS)
            check("D2 06:45 → 시간 안(시작 경계) '지금 바로 인증 가능! (6:45 ~ 6:55)'", s["winOn"] == 1 and "(6:45 ~ 6:55)" in s["winOnTxt"] and s["shot"] and "보상 사진 찍기" in s["shot"], s["winOnTxt"])
            ctx.close()
            ctx, page = sheet_at(dt(6, 55, 20), "D3")
            s = page.evaluate(SHEET_JS)
            check("D3 06:55 → 시간 안(종료 경계)", s["winOn"] == 1 and "(6:45 ~ 6:55)" in s["winOnTxt"], s["winOnTxt"])
            ctx.close()
            ctx, page = sheet_at(dt(6, 56, 5), "D4")
            s = page.evaluate(SHEET_JS)
            check("D4 06:56 → 시간 밖(지남) '오늘 인증 시간이 지났어요. 내일 다시 이어가요.' + 잠금", s["winOn"] == 0 and s["winOff"] == "인증 시간: 6:45 ~ 6:55" and s["winHint"] == "오늘 인증 시간이 지났어요. 내일 다시 이어가요." and s["locked"] and s["locked"]["disabled"] is True, [s["winOff"], s["winHint"], s["locked"]])
            ctx.close()
            set_level6 = "() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); st.habits[0].currentLevel = 6; localStorage.setItem('tinyme.v1', JSON.stringify(st)); }"
            ctx, page = sheet_at(dt(6, 3, 10), "D5", setup=set_level6)
            s = page.evaluate(SHEET_JS)
            check("D5 6단계(6:00) 06:03 → 시간 안 '5:55 ~ 6:05' · '기상 인증 · 6단계 6:00'", s["winOn"] == 1 and "(5:55 ~ 6:05)" in s["winOnTxt"] and s["kick"] == "기상 인증 · 6단계 6:00", [s["winOnTxt"], s["kick"]])
            shot(page, "12-sheet-stage6-0603.png")
            ctx.close()
            ctx, page = sheet_at(dt(6, 6, 10), "D6", setup=set_level6)
            s = page.evaluate(SHEET_JS)
            check("D6 6단계(6:00) 06:06 → 시간 밖 '인증 시간: 5:55 ~ 6:05'", s["winOn"] == 0 and s["winOff"] == "인증 시간: 5:55 ~ 6:05", [s["winOff"]])
            ctx.close()

            # ================= E. 옛 저장값 매핑 · 환경 없음 폴백 · 보상 기본값 =================
            old_env = "() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); st.habits[0].envs = ['23:50 전에 눕기 (7시간 수면)', '주말에도 비슷하게 일어나기', '핸드폰 멀리 두기']; st.habits[0].envChecked = [true, true, true]; localStorage.setItem('tinyme.v1', JSON.stringify(st)); }"
            ctx, page, posts = new_ctx(browser, dt(6, 48, 20), errors=errors, tag="E:")
            onboard(page)
            page.evaluate(old_env)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(350)
            t = page.evaluate(TODAY_JS)
            check("E1 예전 저장값 '23:50 전에 눕기 (7시간 수면)' → '11시 50분 전에 자기'로 매핑", t["capItems"] and [x["t"] for x in t["capItems"]] == ENV_DEFAULT, [x["t"] for x in t["capItems"]])
            shot(page, "13-old-env-mapped.png")

            # 환경 항목을 모두 해제하면 '오늘 밤 취침 23:50' 폴백 + 보상 기본값
            page.evaluate("() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); st.habits[0].envChecked = [false, false, false]; st.habits[0].wakePurpose = ''; localStorage.setItem('tinyme.v1', JSON.stringify(st)); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(350)
            t = page.evaluate(TODAY_JS)
            check("E2 표시할 환경 항목이 없으면 '오늘 밤 취침 23:50' 폴백 한 줄", t["cap"] == 0 and t["sub"] == "오늘 밤 취침 23:50", [t["cap"], t["sub"]])
            page.get_by_role("button", name="기상 인증하기").click()
            page.wait_for_selector(".sheet .wake-win", timeout=3000)
            page.wait_for_timeout(300)
            s = page.evaluate(SHEET_JS)
            check("E3 보상이 비어 있으면 기본 '🌅 나만의 아침 보상'", s["reward"] == "🌅 나만의 아침 보상", s["reward"])
            ctx.close()

            # ================= F. 실패를 기록해도 나무·N/66일 그대로 =================
            ctx, page, posts = new_ctx(browser, dt(6, 48, 25), errors=errors, tag="F:")
            onboard(page)
            page.evaluate("""() => {
              const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0];
              const d = new Date(); const k = (n) => { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate() - n); return x.getFullYear() + '-' + String(x.getMonth()+1).padStart(2,'0') + '-' + String(x.getDate()).padStart(2,'0'); };
              h.logs = {}; h.logs[k(2)] = { status: 'done', met: true, minutes: 2, level: 1 }; h.logs[k(1)] = { status: 'done', met: true, minutes: 2, level: 1 };
              localStorage.setItem('tinyme.v1', JSON.stringify(st));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(400)
            before = page.evaluate("() => { const h = TM.active(); return { days: TM.metrics(h).successDays, stage: TM.stage(h).index, count: document.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(), treeDay: document.getElementById('questTree').dataset.day, treeStage: document.getElementById('questTree').dataset.stage }; }")
            page.locator(".quest-link").click()
            page.wait_for_timeout(350)
            page.locator(".sheet .choice[data-action='pickMissed']").click()
            page.wait_for_timeout(350)
            page.locator(".sheet .reason").first.click()
            page.wait_for_timeout(500)
            after = page.evaluate("() => { const h = TM.active(); return { days: TM.metrics(h).successDays, stage: TM.stage(h).index, count: document.querySelector('.wc-count').textContent.replace(/\\s+/g, ' ').trim(), treeDay: document.getElementById('questTree').dataset.day, treeStage: document.getElementById('questTree').dataset.stage, docH: document.documentElement.scrollHeight, cb: Math.round(document.getElementById('questCard').getBoundingClientRect().bottom), tt: Math.round(document.getElementById('tabbar').getBoundingClientRect().top) }; }")
            check("F1 실패 기록 후에도 성공일수·나무 단계·N/66일 그대로", before["days"] == 2 and after["days"] == 2 and before["stage"] == after["stage"] and before["count"] == after["count"] and after["treeDay"] == before["treeDay"] and after["treeStage"] == before["treeStage"], [before, after])
            check("F2 실패 기록 상태도 360×780 한 화면", after["docH"] <= 780 and after["cb"] <= after["tt"], [after["docH"], after["cb"], after["tt"]])
            shot(page, "14-today-missed.png")
            ctx.close()

            # ================= G. 390×844 오늘 화면 =================
            ctx, page, posts = new_ctx(browser, dt(6, 48, 30), vw=390, vh=844, errors=errors, tag="G:")
            onboard(page)
            t = page.evaluate(TODAY_JS)
            check("G1 390×844 오늘 화면 한 화면 — 환경 캡션 + 카드 끝 여유", t["cap"] == 1 and t["docH"] <= 844 and t["cardBottom"] <= t["tabsTop"] and t["sw"] <= 390, [t["docH"], t["cardBottom"], t["tabsTop"], t["sw"]])
            shot(page, "15-today-390.png")
            ctx.close()

            # ================= H. 모임 탭 '기상 인증하기' 버튼으로 먼저 인증해도 오늘 완료 연동 =================
            ctx, page, posts = new_ctx(browser, dt(6, 48, 35), errors=errors, tag="H:")
            onboard(page)
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(900)
            cta_n = page.locator(".wake-cta").count()
            page.locator(".wake-cta").click()
            page.wait_for_selector(".sheet .wake-win.is-on", timeout=3000)
            page.wait_for_timeout(300)
            page.set_input_files("#wakeCapture", str(img_land))
            page.wait_for_selector(".wake-prev img", timeout=6000)
            page.wait_for_timeout(300)
            page.get_by_role("button", name="기상 인증 완료").click()
            page.wait_for_selector(".gift-card", timeout=5000)
            page.wait_for_timeout(950)
            page.locator(".gift-ok").click()
            page.wait_for_timeout(600)
            gv = page.evaluate("""() => { const g = document.getElementById('view-group'); return { view: !document.getElementById('view-group').hidden, ok: g.querySelector('.team-ok') && g.querySelector('.team-ok').textContent.trim(), cta: g.querySelectorAll('.wake-cta').length, rows: g.querySelectorAll('.team-row').length, img: !!g.querySelector('.team-photo'), pill: g.querySelector('.pill-note') && g.querySelector('.pill-note').textContent.trim() }; }""")
            check("H1 모임 탭 CTA로 인증 → 피드에 바로 사진·'오늘 인증 ✓' · CTA 사라짐", cta_n == 1 and gv["view"] and gv["ok"] == "오늘 인증 ✓" and gv["cta"] == 0 and gv["rows"] == 1 and gv["img"] is True and gv["pill"] == "오늘 1명 기상", [cta_n, gv])
            page.locator(".tab[data-view='today']").click()
            page.wait_for_timeout(500)
            hd = page.evaluate(TODAY_JS)
            check("H2 모임에서 먼저 인증해도 오늘 화면이 '오늘도 해냈어요!' + '1 / 66일'", hd["rp"] == "✓오늘도 해냈어요!오늘 기록 보기 ›" and hd["count"] == "1 / 66일" and hd["treeDay"] == "1", [hd["rp"], hd["count"], hd["treeDay"]])
            shot(page, "16-today-from-team.png")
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
