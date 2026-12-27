"""아침나무 v20261226-51 로컬 QA — '66일간 아침나무 키우기' 성장 코스(6 + 30 + 30 = 66) · 3D 펠트 나무 · 꽃/열매 오버레이 · 열매 기부 UI 숨김.

확인 항목
1. store 헬퍼: stageIndex · flowerCount · fruitCount · nextMilestone 표(0~70일)
   - 0일 씨앗 · 1일 새싹 · 2~3일 어린나무 · 4~6일 큰 나무(6일째 나무 완성)
   - 7~36일 꽃나무 30일: flowerCount = d - 6 (7일 1송이 → 36일 30송이 · 꽃나무 완성!)
   - 37~66일 아침나무 30일: fruitCount = d - 36 (37일 1알 → 66일 30알 · 아침나무 완성!)
     이 기간에는 핀 꽃이 하루에 하나씩 열매로 바뀐다(꽃 29→0송이)
2. 화면: 오늘 카드 나무가 3D 양모 펠트 이미지(seed/sprout/sapling/tree.webp) + 수관 위
   펠트 꽃(.qt-flower)·열매(.qt-fruit) 오버레이로 그려지고, 개수가 flowerCount·fruitCount 와 같다
   - 모토 '66일간 아침나무 키우기' 한 줄 + 성장 코스 한 줄
     ('씨에서 나무까지 6일 · 꽃나무 30일(7~36일) · 아침나무 30일(37~66일)')과 현재 단계 강조(.is-now)
   - 다음 안내 한 줄(.growth-next) · 36일 '꽃나무 완성!' · 66일 '아침나무 완성!' 은 .is-done 강조
3. 열매 기부 UI 완전 숨김: qt-give · 기부·수확 문구 · openDonate 없음 (store 의 donations 데이터는 보존)
4. 위젯 브리지 syncState payload: day · goalDays(66) · flowerTotal · fruitTotal · flowerCount · fruitCount · nextMilestone
5. 390×844·360×780에서 가로 넘침 없음 · pageerror 0 · 이미지 로딩 실패 0
6. 각 날짜 화면 캡처: qa/shots/growth/day-NN.png
"""
import functools
import http.server
import json
import pathlib
import socketserver
import threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261226-51"
SHOTS = ROOT / "qa" / "shots" / "growth"
MOTTO = "66일간 아침나무 키우기"
COURSE = ["씨에서 나무까지 6일", "꽃나무 30일(7~36일)", "아침나무 30일(37~66일)"]

# days → (stageIndex, stageName, flowerCount, fruitCount, nextMilestone, currentChipIndex)
TABLE = {
    0: (0, "씨앗", 0, 0, "내일은 새싹!", 0),
    1: (1, "새싹", 0, 0, "내일은 어린나무!", 0),
    2: (2, "어린나무", 0, 0, "내일은 어린나무가 더 자라요!", 0),
    3: (2, "어린나무", 0, 0, "내일은 큰 나무!", 0),
    4: (3, "큰 나무", 0, 0, "내일은 큰 나무가 더 자라요!", 0),
    6: (3, "큰 나무", 0, 0, "내일은 꽃 1송이째!", 0),
    7: (4, "꽃나무", 1, 0, "내일은 꽃 2송이째!", 1),
    10: (4, "꽃나무", 4, 0, "내일은 꽃 5송이째!", 1),
    15: (4, "꽃나무", 9, 0, "내일은 꽃 10송이째!", 1),
    18: (4, "꽃나무", 12, 0, "내일은 꽃 13송이째!", 1),
    21: (4, "꽃나무", 15, 0, "내일은 꽃 16송이째!", 1),
    22: (4, "꽃나무", 16, 0, "내일은 꽃 17송이째!", 1),
    30: (4, "꽃나무", 24, 0, "내일은 꽃 25송이째!", 1),
    31: (4, "꽃나무", 25, 0, "내일은 꽃 26송이째!", 1),
    35: (4, "꽃나무", 29, 0, "내일은 꽃 30송이째!", 1),
    36: (4, "꽃나무", 30, 0, "꽃나무 완성!", 1),
    37: (5, "아침나무", 29, 1, "내일은 열매 2알째!", 2),
    40: (5, "아침나무", 26, 4, "내일은 열매 5알째!", 2),
    45: (5, "아침나무", 21, 9, "내일은 열매 10알째!", 2),
    51: (5, "아침나무", 15, 15, "내일은 열매 16알째!", 2),
    65: (5, "아침나무", 1, 29, "내일은 열매 30알째!", 2),
    66: (5, "아침나무", 0, 30, "아침나무 완성!", 2),
    70: (5, "아침나무", 0, 30, "아침나무 완성!", 2),
}
SHOT_DAYS = [0, 1, 2, 3, 4, 6, 7, 10, 15, 18, 21, 30, 31, 35, 36, 37, 40, 45, 51, 65, 66]


def base_for(stage):
    return {0: "seed", 1: "sprout", 2: "sapling", 3: "tree", 4: "tree", 5: "tree"}[stage]


results = []


def check(name, ok, detail=""):
    results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:500]})
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f" :: {detail}"))


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


NATIVE_MOCK = """
window.__nativeCalls = { sync: [], consumed: 0 };
window.HabitTreeNative = {
  syncState: function (json) { try { window.__nativeCalls.sync.push(JSON.parse(json)); } catch (e) {} },
  consumePendingCheckin: function () { window.__nativeCalls.consumed += 1; return ''; }
};
"""

SEED = """(days) => {
  const pad = n => String(n).padStart(2, '0');
  const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate() - Math.max(0, days - 1));
  const s = { version: 1, habits: [], activeId: null, lang: 'ko', dismissed: {},
    evening: { enabled: true, time: '21:00', plans: {}, notified: {} },
    donations: { items: [] }, archive: [], createdAt: key(start) };
  const d = window.TM.design('매일 아침 6시 영어 공부 1시간');
  d.id = 'h1'; d.theme = 'sage'; d.createdAt = key(start);
  d.currentLevel = 1; d.logs = {};
  for (let i = 0; i < days; i++) {
    const k = key(new Date(start.getFullYear(), start.getMonth(), start.getDate() + i));
    d.logs[k] = { status: 'done', met: true, minutes: 2, level: 1 };
  }
  s.habits.push(d); s.activeId = d.id;
  localStorage.setItem('tinyme.v1', JSON.stringify(s));
  return key(today);
}"""

SNAP = """() => {
  const t = document.querySelector('#questTree');
  const base = t ? t.querySelector('img.qt-base') : null;
  const flowers = t ? t.querySelectorAll('.qt-deco.qt-flower') : [];
  const fruits = t ? t.querySelectorAll('.qt-deco.qt-fruit') : [];
  const imgs = t ? Array.from(t.querySelectorAll('img')) : [];
  const imgsOk = imgs.length > 0 && imgs.every(i => i.complete && i.naturalWidth > 0);
  const guide = document.querySelector('.growth-guide');
  const motto = document.querySelector('.growth-motto');
  const chips = guide ? Array.from(guide.querySelectorAll('.gg')).map(e => e.textContent.trim()) : [];
  const nowEl = guide ? guide.querySelector('.gg.is-now') : null;
  const nextEl = document.querySelector('.growth-next');
  const label = document.querySelector('.date-label');
  const card = document.querySelector('#questCard');
  const cr = card ? card.getBoundingClientRect() : null;
  const gr = guide ? guide.getBoundingClientRect() : null;
  const mr = motto ? motto.getBoundingClientRect() : null;
  return {
    stage: t ? t.getAttribute('data-stage') : null,
    stageName: t ? t.getAttribute('data-stage-name') : null,
    flowers: t ? t.getAttribute('data-flowers') : null,
    fruits: t ? t.getAttribute('data-fruits') : null,
    baseSrc: base ? base.getAttribute('src') : '',
    baseOk: !!(base && base.complete && base.naturalWidth > 0),
    flowerEls: flowers.length, fruitEls: fruits.length,
    imgsOk: imgsOk, imgCount: imgs.length,
    chips: chips, now: nowEl ? nowEl.textContent.trim() : null,
    nowIndex: nowEl ? Array.from(guide.querySelectorAll('.gg')).indexOf(nowEl) : -1,
    motto: motto ? motto.textContent.trim() : '',
    next: nextEl ? nextEl.textContent.trim() : '',
    nextDone: !!(nextEl && nextEl.classList.contains('is-done')),
    label: label ? label.textContent.trim() : '',
    guideInside: !!(cr && gr && gr.left >= cr.left - 0.5 && gr.right <= cr.right + 0.5 && mr && mr.left >= cr.left - 0.5 && mr.right <= cr.right + 0.5),
    text: document.body.innerText,
    givers: document.querySelectorAll('.qt-give, [data-action="openDonate"], [data-action="donateTo"]').length,
    scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth
  };
}"""


def seed_day(page, days):
    page.evaluate(SEED, days)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("#questCard", timeout=15000)
    page.wait_for_function("() => { const b = document.querySelector('#questTree img.qt-base'); return b && b.complete && b.naturalWidth > 0; }", timeout=8000)
    page.wait_for_timeout(120)


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    srv, port = serve()
    base = f"http://127.0.0.1:{port}/?v={VERSION}"
    errs, perrs = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(NATIVE_MOCK)
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: perrs.append(str(e)))
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_selector("#obGoal", timeout=15000)

        # ---------- 1) store 헬퍼 표 ----------
        got = page.evaluate("""(daysList) => {
          const S = window.TM;
          const out = {};
          daysList.forEach(d => {
            out[d] = {
              stage: S.stageIndex(d), flower: S.flowerCount(d), fruit: S.fruitCount(d),
              next: S.nextMilestone(d), name: S.D.STAGE_NAMES[S.stageIndex(d)]
            };
          });
          return out;
        }""", sorted(TABLE.keys()))
        bad = []
        for d, (idx, name, fl, fr, nxt, _chip) in sorted(TABLE.items()):
            g = got[str(d)]
            if not (g["stage"] == idx and g["name"] == name and g["flower"] == fl and g["fruit"] == fr and g["next"] == nxt):
                bad.append(f"{d}일 got={g} want=({idx},{name},{fl},{fr},{nxt!r})")
        check(f"store 헬퍼 표: 0~70일 {len(TABLE)}개 날짜 (씨앗→새싹→어린나무→큰 나무→꽃 30→열매 30)", not bad, " / ".join(bad[:4]))
        full = page.evaluate("""() => {
          const S = window.TM; const errs = [];
          for (let d = 0; d <= 80; d++) {
            const st = S.stageIndex(d), fl = S.flowerCount(d), fr = S.fruitCount(d);
            if (d <= 0 && !(st === 0 && fl === 0 && fr === 0)) errs.push(d);
            if (d === 1 && st !== 1) errs.push(d);
            if (d >= 2 && d <= 3 && st !== 2) errs.push(d);
            if (d >= 4 && d <= 6 && st !== 3) errs.push(d);
            if (d >= 7 && d <= 36 && !(st === 4 && fl === d - 6 && fr === 0)) errs.push(d);
            if (d >= 37 && d <= 66 && !(st === 5 && fl === 66 - d && fr === d - 36)) errs.push(d);
            if (d >= 66 && !(fl === 0 && fr === 30)) errs.push(d);
          }
          return errs;
        }""")
        check("6 + 30 + 30 = 66 곡선 전 구간(0~80일) 공식 정합: 꽃=d-6(7~36=30송이) · 열매=d-36(37~66=30알)", not full, full[:8])

        # ---------- 2) 화면 확인 + 캡처 ----------
        for d in sorted(TABLE.keys()):
            seed_day(page, d)
            s = page.evaluate(SNAP)
            idx, name, fl, fr, nxt, chip = TABLE[d]
            done_expected = (d == 36 or d >= 66)
            ok_meta = (s["stage"] == str(idx) and s["stageName"] == name and s["flowers"] == str(fl) and s["fruits"] == str(fr))
            ok_art = (base_for(idx) in s["baseSrc"] and s["baseOk"] and s["imgsOk"]
                      and s["flowerEls"] == fl and s["fruitEls"] == fr)
            ok_guide = (s["chips"] == COURSE and s["nowIndex"] == chip and s["motto"] == MOTTO)
            ok_next = (s["next"] == nxt and s["nextDone"] == done_expected)
            ok_label = (s["label"] == f"성공 {d}일째")
            ok_ui = (s["givers"] == 0 and "기부" not in s["text"] and "수확" not in s["text"])
            ok_layout = (s["scrollW"] <= s["innerW"] and s["guideInside"])
            if not (ok_meta and ok_art and ok_guide and ok_next and ok_label and ok_ui and ok_layout):
                check(f"{d}일 화면", False, json.dumps({k: s[k] for k in ("stage", "stageName", "flowers", "fruits", "baseSrc", "baseOk", "flowerEls", "fruitEls", "imgsOk", "motto", "now", "nowIndex", "next", "nextDone", "label", "guideInside", "givers", "scrollW")}, ensure_ascii=False))
            else:
                check(f"{d}일: {name} · 꽃 {fl} · 열매 {fr} · 펠트 나무 {base_for(idx)}.webp + 오버레이 {fl + fr}개 · '{nxt}'", True)
            if d in SHOT_DAYS:
                page.locator("#questCard").screenshot(path=str(SHOTS / f"day-{d:02d}.png"))

        # ---------- 3) 열매 기부 UI 숨김 + 저장 구조 보존 ----------
        seed_day(page, 36)
        store_ok = page.evaluate("""() => {
          const S = window.TM;
          return { donateFn: typeof S.donate === 'function', info: !!S.fruitInfo(S.active()), donations: !!S.get().donations.items,
                   html: document.getElementById('main').innerHTML };
        }""")
        check("열매 기부 UI 완전 숨김(오늘 화면에 qt-give·openDonate·기부·수확 없음)",
              store_ok["donateFn"] and store_ok["info"] and store_ok["donations"] and
              all(x not in store_ok["html"] for x in ("qt-give", "openDonate", "donateTo", "기부", "수확")))
        page.click('.tab[data-view="group"]')
        page.wait_for_timeout(250)
        grp = page.inner_text("#main")
        check("모임 탭은 그대로 열리고 기부 문구 없음", "이미 해내고 있는 사람들의 모임" in grp and "기부" not in grp, grp[:120])
        page.click('.tab[data-view="today"]')
        page.wait_for_timeout(200)

        # ---------- 3-1) 브랜드 대표 이미지: 상단 로고 · 아이콘 · OG 메타 ----------
        brand = page.evaluate("""() => {
          const logo = document.querySelector('.brand-mark img');
          const og = document.querySelector('meta[property="og:image"]');
          const icon = document.querySelector('link[rel="icon"][type="image/png"]');
          const apple = document.querySelector('link[rel="apple-touch-icon"]');
          return {
            logoSrc: logo ? logo.getAttribute('src') : '', logoOk: !!(logo && logo.complete && logo.naturalWidth > 0),
            logoH: logo ? Math.round(logo.getBoundingClientRect().height) : 0,
            og: og ? og.getAttribute('content') : '', icon: icon ? icon.getAttribute('href') : '',
            apple: apple ? apple.getAttribute('href') : ''
          };
        }""")
        check("브랜드 대표 이미지: 상단 미니 로고(logo.webp) 로딩 · OG 이미지 · PNG 파비콘 · apple-touch-icon",
              brand["logoOk"] and "logo.webp" in brand["logoSrc"] and 20 <= brand["logoH"] <= 36 and
              brand["og"].endswith("/og-image.png?v=20261226-51") and "icon-192.png" in brand["icon"] and "apple-touch-icon.png" in brand["apple"],
              json.dumps(brand, ensure_ascii=False))

        # ---------- 4) 위젯 브리지 payload ----------
        for d in (0, 36, 40, 66):
            seed_day(page, d)
            last = page.evaluate("() => window.__nativeCalls.sync[window.__nativeCalls.sync.length - 1] || null")
            idx, name, fl, fr, nxt, _chip = TABLE[d]
            check(f"위젯 syncState {d}일: day {d} · goalDays 66 · flowerTotal {fl} · fruitTotal {fr} · '{nxt}'",
                  bool(last) and last.get("successDays") == d and last.get("day") == d and last.get("goalDays") == 66
                  and last.get("stage") == idx and last.get("stageName") == name
                  and last.get("flowerCount") == fl and last.get("fruitCount") == fr
                  and last.get("flowerTotal") == fl and last.get("fruitTotal") == fr
                  and last.get("nextMilestone") == nxt,
                  json.dumps(last, ensure_ascii=False))

        # ---------- 5) 360px 좁은 화면 가로 넘침/가이드 확인 ----------
        ctx2 = b.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2,
                             locale="ko-KR", timezone_id="Asia/Seoul")
        pg2 = ctx2.new_page()
        pg2.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        pg2.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg2.on("pageerror", lambda e: perrs.append(str(e)))
        pg2.goto(base, wait_until="domcontentloaded")
        pg2.wait_for_selector("#obGoal", timeout=15000)
        for d in (7, 36, 37, 66):
            pg2.evaluate(SEED, d)
            pg2.reload(wait_until="domcontentloaded")
            pg2.wait_for_selector("#questCard", timeout=15000)
            pg2.wait_for_function("() => { const b = document.querySelector('#questTree img.qt-base'); return b && b.complete && b.naturalWidth > 0; }", timeout=8000)
            pg2.wait_for_timeout(120)
            s2 = pg2.evaluate(SNAP)
            check(f"360px {d}일: 가로 넘침 없음 · 모토·성장 코스 카드 안에 들어감(꽃 {s2['flowerEls']} · 열매 {s2['fruitEls']})",
                  s2["scrollW"] <= s2["innerW"] and s2["guideInside"] and s2["flowerEls"] == TABLE[d][2] and s2["fruitEls"] == TABLE[d][3]
                  and s2["motto"] == MOTTO and s2["chips"] == COURSE,
                  json.dumps({k: s2[k] for k in ("scrollW", "innerW", "guideInside", "flowerEls", "fruitEls", "motto")}))
            if d == 36:
                pg2.locator("#questCard").screenshot(path=str(SHOTS / "day-36-360.png"))
        ctx2.close()
        ctx.close()
        b.close()
    srv.shutdown()
    check("pageerror 없음", len(perrs) == 0, perrs[:3])
    real_errs = [e for e in errs if "ERR_FAILED" not in e]   # 오프라인 QA에서 외부 AI·모임 요청 차단은 의도된 것
    check("console error 없음(차단된 외부 요청 제외)", len(real_errs) == 0, real_errs[:3])
    passed = sum(1 for r in results if r["ok"])
    print(f"\n{passed}/{len(results)} checks passed")
    out = ROOT / "qa" / "growth_course.json"
    out.write_text(json.dumps({"version": VERSION, "passed": passed, "total": len(results), "results": results},
                              ensure_ascii=False, indent=2))
    print("wrote", out)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
