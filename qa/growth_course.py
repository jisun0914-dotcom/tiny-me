"""습관나무 v20261222-43 로컬 QA — '딱 30일 완성형' 성장 코스 · 매일 꽃/열매 · 열매 기부 UI 숨김.

확인 항목
1. store 헬퍼: stageIndex · flowerCount · fruitCount · nextMilestone 표(0~35일)
   - 0일 씨앗 · 1일 새싹 · 2일 어린나무 · 3일 큰 나무
   - 4~15일 꽃 1~12송이 · 16~27일 꽃이 하나씩 열매로(꽃 11→0, 열매 1→12)
   - 28~30일 열매 13~15알 만개(30일 이후 15알 유지)
2. 화면: 오늘 카드 나무 SVG에 실제 꽃(금)·열매(산호) 원이 flowerCount·fruitCount 만큼 그려짐
   - 성장 코스 한 줄(0일 씨앗 · 1일 새싹 · 2일 어린나무 · 3일 큰 나무 · 4~15일 꽃 · 16~30일 열매)과
     현재 단계 강조(.is-now) · 다음 안내 한 줄(.growth-next)
3. 열매 기부 UI 완전 숨김: qt-give · 기부·수확 문구 · openDonate 없음 (store 의 donations 데이터는 보존)
4. 위젯 브리지 syncState payload: flowerCount · fruitCount · nextMilestone 포함
5. 390×844에서 가로 넘침 없음 · pageerror 0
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
VERSION = "20261222-43"
SHOTS = ROOT / "qa" / "shots" / "growth"
COURSE = ["0일 씨앗", "1일 새싹", "2일 어린나무", "3일 큰 나무", "4~15일 꽃", "16~30일 열매"]

# days → (stageIndex, stageName, flowerCount, fruitCount, nextMilestone, currentChipIndex)
TABLE = {
    0: (0, "씨앗", 0, 0, "내일은 새싹!", 0),
    1: (1, "새싹", 0, 0, "내일은 어린나무!", 1),
    2: (2, "어린나무", 0, 0, "내일은 큰 나무!", 2),
    3: (3, "큰 나무", 0, 0, "내일은 꽃 1송이째!", 3),
    4: (4, "꽃과 열매", 1, 0, "내일은 꽃 2송이째!", 4),
    6: (4, "꽃과 열매", 3, 0, "내일은 꽃 4송이째!", 4),
    8: (4, "꽃과 열매", 5, 0, "내일은 꽃 6송이째!", 4),
    9: (4, "꽃과 열매", 6, 0, "내일은 꽃 7송이째!", 4),
    12: (4, "꽃과 열매", 9, 0, "내일은 꽃 10송이째!", 4),
    14: (4, "꽃과 열매", 11, 0, "내일은 꽃 12송이째!", 4),
    15: (4, "꽃과 열매", 12, 0, "내일은 꽃이 열매로 바뀌어요!", 4),
    16: (4, "꽃과 열매", 11, 1, "내일은 열매 2알째!", 5),
    18: (4, "꽃과 열매", 9, 3, "내일은 열매 4알째!", 5),
    21: (4, "꽃과 열매", 6, 6, "내일은 열매 7알째!", 5),
    24: (4, "꽃과 열매", 3, 9, "내일은 열매 10알째!", 5),
    27: (4, "꽃과 열매", 0, 12, "내일은 열매 13알째!", 5),
    28: (4, "꽃과 열매", 0, 13, "내일은 열매 14알째!", 5),
    29: (4, "꽃과 열매", 0, 14, "내일은 열매 15알 완성!", 5),
    30: (4, "꽃과 열매", 0, 15, "", 5),
    35: (4, "꽃과 열매", 0, 15, "", 5),
}
SHOT_DAYS = [0, 1, 2, 3, 4, 6, 8, 9, 12, 15, 16, 18, 24, 27, 30]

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
  const svg = t ? t.querySelector('svg') : null;
  const circles = svg ? Array.from(svg.querySelectorAll('circle')) : [];
  const gold = circles.filter(c => (c.getAttribute('fill') || '').toUpperCase() === '#F2D27A').length;
  const fruit = circles.filter(c => (c.getAttribute('fill') || '').toUpperCase() === '#E07A5F').length;
  const guide = document.querySelector('.growth-guide');
  const chips = guide ? Array.from(guide.querySelectorAll('.gg')).map(e => e.textContent.trim()) : [];
  const nowEl = guide ? guide.querySelector('.gg.is-now') : null;
  const nextEl = document.querySelector('.growth-next');
  const label = document.querySelector('.date-label');
  const card = document.querySelector('#questCard');
  const cr = card ? card.getBoundingClientRect() : null;
  const gr = guide ? guide.getBoundingClientRect() : null;
  return {
    stage: t ? t.getAttribute('data-stage') : null,
    stageName: t ? t.getAttribute('data-stage-name') : null,
    flowers: t ? t.getAttribute('data-flowers') : null,
    fruits: t ? t.getAttribute('data-fruits') : null,
    gold: gold, fruit: fruit,
    chips: chips, now: nowEl ? nowEl.textContent.trim() : null,
    nowIndex: nowEl ? Array.from(guide.querySelectorAll('.gg')).indexOf(nowEl) : -1,
    next: nextEl ? nextEl.textContent.trim() : '',
    label: label ? label.textContent.trim() : '',
    guideInside: !!(cr && gr && gr.left >= cr.left - 0.5 && gr.right <= cr.right + 0.5),
    guideLines: guide ? Math.round(guide.getBoundingClientRect().height / parseFloat(getComputedStyle(guide).lineHeight)) : 0,
    text: document.body.innerText,
    givers: document.querySelectorAll('.qt-give, [data-action="openDonate"], [data-action="donateTo"]').length,
    scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth
  };
}"""


def seed_day(page, days):
    page.evaluate(SEED, days)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("#questCard", timeout=15000)
    page.wait_for_timeout(180)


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
        check(f"store 헬퍼 표: 0~35일 {len(TABLE)}개 날짜 (씨앗→새싹→어린나무→큰 나무→꽃 12→열매 15)", not bad, " / ".join(bad[:4]))

        # ---------- 2) 화면 확인 + 캡처 ----------
        for d in sorted(TABLE.keys()):
            seed_day(page, d)
            s = page.evaluate(SNAP)
            idx, name, fl, fr, nxt, chip = TABLE[d]
            ok_meta = (s["stage"] == str(idx) and s["stageName"] == name and s["flowers"] == str(fl) and s["fruits"] == str(fr))
            ok_svg = (s["gold"] == fl and s["fruit"] == fr)
            ok_guide = (s["chips"] == COURSE and s["nowIndex"] == chip)
            ok_next = (s["next"] == nxt)
            ok_label = (s["label"] == f"성공 {d}일째")
            ok_ui = (s["givers"] == 0 and "기부" not in s["text"] and "수확" not in s["text"])
            ok_layout = (s["scrollW"] <= s["innerW"] and s["guideInside"])
            if not (ok_meta and ok_svg and ok_guide and ok_next and ok_label and ok_ui and ok_layout):
                check(f"{d}일 화면", False, json.dumps({k: s[k] for k in ("stage", "stageName", "flowers", "fruits", "gold", "fruit", "now", "nowIndex", "next", "label", "guideInside", "givers", "scrollW")}, ensure_ascii=False))
            else:
                check(f"{d}일: {name} · 꽃 {fl} · 열매 {fr} · '{nxt or '완성'}' · 기부 UI 없음", True)
            if d in SHOT_DAYS:
                page.locator("#questCard").screenshot(path=str(SHOTS / f"day-{d:02d}.png"))

        # ---------- 3) 열매 기부 UI 숨김 + 저장 구조 보존 ----------
        seed_day(page, 30)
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

        # ---------- 4) 위젯 브리지 payload ----------
        for d in (0, 16, 30):
            seed_day(page, d)
            last = page.evaluate("() => window.__nativeCalls.sync[window.__nativeCalls.sync.length - 1] || null")
            idx, name, fl, fr, nxt, _chip = TABLE[d]
            check(f"위젯 syncState {d}일: flowerCount {fl} · fruitCount {fr} · nextMilestone '{nxt}'",
                  bool(last) and last.get("successDays") == d and last.get("stage") == idx and last.get("stageName") == name
                  and last.get("flowerCount") == fl and last.get("fruitCount") == fr and last.get("nextMilestone") == nxt,
                  json.dumps(last, ensure_ascii=False))

        # ---------- 5) 360px 좁은 화면 가로 넘침/가이드 확인 ----------
        ctx2 = b.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2,
                             locale="ko-KR", timezone_id="Asia/Seoul")
        pg2 = ctx2.new_page()
        pg2.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg2.on("pageerror", lambda e: perrs.append(str(e)))
        pg2.goto(base, wait_until="domcontentloaded")
        pg2.wait_for_selector("#obGoal", timeout=15000)
        for d in (4, 15, 18, 30):
            pg2.evaluate(SEED, d)
            pg2.reload(wait_until="domcontentloaded")
            pg2.wait_for_selector("#questCard", timeout=15000)
            pg2.wait_for_timeout(150)
            s2 = pg2.evaluate(SNAP)
            check(f"360px {d}일: 가로 넘침 없음 · 성장 코스 카드 안에 들어감(꽃 {s2['gold']} · 열매 {s2['fruit']})",
                  s2["scrollW"] <= s2["innerW"] and s2["guideInside"] and s2["gold"] == TABLE[d][2] and s2["fruit"] == TABLE[d][3],
                  json.dumps({k: s2[k] for k in ("scrollW", "innerW", "guideInside", "gold", "fruit")}))
            if d == 15:
                pg2.locator("#questCard").screenshot(path=str(SHOTS / "day-15-360.png"))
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
