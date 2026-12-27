"""아침나무 v20261226-51 로컬 QA — 3/3 환경 세팅 '1개로 시작 + 필요할 때 + 추가 · 삭제'.

확인 항목
1. 3/3 화면: 처음에는 추천 1개만 채워진 줄 1개 · 삭제 버튼 없음 · '+ 추가' 버튼 있음 · 안내 문구에 '3개' 없음
2. '+ 추가': 줄이 늘고 추가한 줄은 빈칸 + 다음 추천 문구 placeholder(추천이 없으면 '환경 세팅 예시')
3. 줄 삭제: 2개 이상일 때만 × 버튼 · 지우면 입력값·체크 상태가 그대로 유지
4. 1개만 저장 → 오늘 탭 환경 카드 1/1 · 설계 카드 환경 세팅 1줄 · envDone 인덱스 정상
5. 수정에서 줄 추가(빈 줄 포함)·삭제·전부 비우고 저장 → envs/envChecked 정리 · 빈 줄 없음 · 전부 비우면 첫 추천 1개로 복구
6. 4개 저장 → envDone 4개 보관(새로고침 유지) · 오늘 탭 4줄
7. AI 설계(AI 환경 세팅 3개)여도 화면은 첫 1개로 시작 · 추가 줄 placeholder는 AI 추천 2·3번째
8. 기존 3개 저장 데이터(백업)는 수정 화면에 3줄 그대로 · 저장해도 3개 유지
9. 390×844 · 360×780 가로 넘침 없음 · pageerror 0 · 콘솔 에러 0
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
SHOTS = ROOT / "qa" / "shots" / "env"
ENV_EN = ["책상 위에 교재와 이어폰 올려두기", "휴대폰 첫 화면에 영어 앱 놓기", "거울 옆에 영어 문장 한 줄 붙이기"]
GENERIC_PH = "환경 세팅 예시"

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


def route_local(page, ai_body=None):
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    if ai_body is None:
        page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(
            status=503, content_type="application/json", body='{"ok":false}'))
    else:
        page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(
            status=200, content_type="application/json", body=json.dumps(ai_body, ensure_ascii=False)))


def env_rows(page):
    return page.evaluate("""() => Array.from(document.querySelectorAll('.ob .env-item')).map(it => {
        const inp = it.querySelector('.env-input');
        const cb = it.querySelector('.env-cb');
        return { value: inp.value, ph: inp.getAttribute('placeholder'), checked: cb.checked,
                 on: it.classList.contains('is-on'), del: !!it.querySelector('.env-del') };
    })""")


def ob_to_step3(page, goal="매일 아침 6시 영어 공부 1시간"):
    page.wait_for_selector("#obGoal", timeout=15000)
    page.fill("#obGoal", goal)
    page.click('[data-action="obDesign"]')
    page.wait_for_selector("#fAct1", timeout=15000)
    page.click('[data-action="obNext"]')
    page.wait_for_selector("#fGoal", timeout=8000)
    page.wait_for_timeout(120)


def today_env(page):
    return page.evaluate("""() => {
        const h = window.TM.active();
        const card = document.querySelector('#questCard .env-card');
        return {
            envs: h.envs, checked: h.envChecked,
            count: card ? card.querySelector('.env-count').textContent.trim() : '',
            open: card ? card.classList.contains('is-open') : false,
            rows: card ? Array.from(card.querySelectorAll('.env-row')).map(r => ({
                text: r.querySelector('.env-t').textContent.trim(), on: r.classList.contains('is-on')
            })) : [],
            design: (document.querySelector('#questCard').innerText || '').includes('환경 세팅'),
            toast: (document.getElementById('toast').innerText || '').trim()
        };
    }""")


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    srv, port = serve()
    base = f"http://127.0.0.1:{port}/?v={VERSION}"
    errs, perrs = [], []

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])

        # ========== 1) 새 설계: 1개로 시작 · 추가 · 삭제 · 1개 저장 ==========
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: perrs.append(str(e)))
        route_local(page)
        page.goto(base, wait_until="domcontentloaded")
        ob_to_step3(page)

        rows = env_rows(page)
        lead = page.inner_text(".ob .lead")
        check("3/3 처음: 환경 세팅 줄 1개만 표시", len(rows) == 1, str(rows))
        check("3/3 처음: 첫 추천 문구가 채워져 있고 체크 기본 선택",
              rows and rows[0]["value"] == ENV_EN[0] and rows[0]["checked"] and rows[0]["on"], str(rows))
        check("3/3 처음: 줄 1개일 때 삭제 버튼 없음 · '+ 추가' 버튼 있음",
              len(rows) == 1 and not rows[0]["del"] and
              page.locator('.ob .env-add').count() == 1 and page.inner_text('.ob .env-add').strip() == "+ 추가",
              str(rows))
        check("3/3 안내 문구: '3개' 문구 제거 · '환경 세팅과 최종 목표만 정하면 돼요.'",
              "환경 세팅과 최종 목표만 정하면 돼요." in lead and "3개" not in lead, lead)
        page.screenshot(path=str(SHOTS / "01-initial-one-row.png"))

        # + 추가 3번 → 4줄
        page.click('.ob .env-add')
        page.wait_for_timeout(80)
        rows = env_rows(page)
        check("+ 추가 1번: 2줄 · 새 줄은 빈칸 + 2번째 추천 placeholder · 삭제 버튼 2개",
              len(rows) == 2 and rows[1]["value"] == "" and rows[1]["ph"] == ENV_EN[1] and
              rows[1]["checked"] and sum(1 for r in rows if r["del"]) == 2 and rows[0]["value"] == ENV_EN[0], str(rows))
        check("+ 추가 1번: 새 줄에 포커스", page.evaluate("() => document.activeElement && document.activeElement.id") == "fEnv2")
        page.click('.ob .env-add')
        page.wait_for_timeout(80)
        rows = env_rows(page)
        check("+ 추가 2번: 3줄 · 3번째 줄 placeholder = 3번째 추천",
              len(rows) == 3 and rows[2]["ph"] == ENV_EN[2] and rows[2]["value"] == "", str(rows))
        page.click('.ob .env-add')
        page.wait_for_timeout(80)
        rows = env_rows(page)
        check("+ 추가 3번: 4줄 · 추천이 없는 줄은 '환경 세팅 예시' placeholder",
              len(rows) == 4 and rows[3]["ph"] == GENERIC_PH and rows[3]["value"] == "", str(rows))
        page.screenshot(path=str(SHOTS / "02-four-rows.png"))

        # 값 입력 · 체크 해제 · 4번째 줄 삭제 → 입력값 유지
        page.fill("#fEnv2", "휴대폰 거치대 옆에 교재 놓기")
        page.click('label[for="envCb2"]')
        page.click('[data-action="removeEnvRow"][data-idx="3"]')
        page.wait_for_timeout(80)
        rows = env_rows(page)
        check("4번째 줄 삭제: 3줄 · 입력값·체크 해제 상태 그대로 유지",
              len(rows) == 3 and rows[1]["value"] == "휴대폰 거치대 옆에 교재 놓기" and
              rows[2]["checked"] is False and rows[2]["on"] is False and rows[2]["value"] == "" and
              rows[2]["ph"] == ENV_EN[2], str(rows))

        # 2번째 줄 삭제 → 체크 해제된 3번째 줄이 2번째로 올라옴
        page.click('[data-action="removeEnvRow"][data-idx="1"]')
        page.wait_for_timeout(80)
        rows = env_rows(page)
        check("2번째 줄 삭제: 2줄 · 남은 줄 값·체크 상태 유지(빈 3번째 줄이 2번째로 이동)",
              len(rows) == 2 and rows[0]["value"] == ENV_EN[0] and rows[0]["checked"] and
              rows[1]["value"] == "" and rows[1]["checked"] is False and rows[1]["ph"] == ENV_EN[1], str(rows))

        # 2번째 줄 삭제 → 1줄만 남김
        page.click('[data-action="removeEnvRow"][data-idx="1"]')
        page.wait_for_timeout(80)
        rows = env_rows(page)
        check("한 줄까지 삭제: 1줄 · 삭제 버튼 사라짐",
              len(rows) == 1 and rows[0]["value"] == ENV_EN[0] and rows[0]["del"] is False, str(rows))

        # 저장 (1개)
        page.click('[data-action="obSave"]')
        page.wait_for_selector("#questCard", timeout=8000)
        page.wait_for_timeout(150)
        t = today_env(page)
        check("1개만 저장: habit.envs = [첫 추천 1개] · envChecked = [True]",
              t["envs"] == [ENV_EN[0]] and t["checked"] == [True], str(t))
        check("오늘 탭 환경 카드: 0/1 · 1줄 · 문구 일치",
              t["count"] == "0/1" and len(t["rows"]) == 1 and t["rows"][0]["text"] == ENV_EN[0] and t["rows"][0]["on"] is False, str(t))
        page.click('.env-row[data-idx="0"]')
        page.wait_for_timeout(100)
        t = today_env(page)
        check("오늘 탭 환경 체크: 1/1 · is-on", t["count"] == "1/1" and t["rows"][0]["on"] is True, str(t))
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#questCard", timeout=8000)
        page.wait_for_timeout(100)
        t = today_env(page)
        check("새로고침 후에도 1줄 · 오늘 체크 유지(1/1)",
              t["envs"] == [ENV_EN[0]] and t["count"] == "1/1" and t["rows"][0]["on"] is True, str(t))

        # ========== 2) 수정: 줄 추가(빈 줄 포함) · 저장 · 4개 · 삭제 · 전부 비우기 ==========
        page.click('[data-action="editEnvItems"]')
        page.wait_for_selector("#fGoal", timeout=8000)
        page.wait_for_timeout(150)
        rows = env_rows(page)
        check("환경 카드 '수정' → 3/3 수정 화면: 저장된 1줄 그대로 · '+ 추가'·삭제 버튼 없음",
              len(rows) == 1 and rows[0]["value"] == ENV_EN[0] and rows[0]["del"] is False and
              page.locator('.ob .env-add').count() == 1, str(rows))

        page.click('.ob .env-add')   # 2번째 줄(빈칸) 추가
        page.wait_for_timeout(80)
        page.click('.ob .env-add')   # 3번째 줄 추가
        page.wait_for_timeout(80)
        page.fill("#fEnv3", "침대 옆 충전기 치우기")
        page.click('[data-action="obSave"]')
        page.wait_for_selector("#questCard", timeout=8000)
        page.wait_for_timeout(150)
        t = today_env(page)
        check("수정 저장: 빈 추가 줄은 버리고 [기존 1개, 입력한 3번째 줄] 2개만 저장",
              t["envs"] == [ENV_EN[0], "침대 옆 충전기 치우기"] and t["checked"] == [True, True], str(t))
        t = today_env(page)
        check("오늘 탭 환경 카드: 빈 줄 없이 2줄 · 기존 줄의 오늘 체크(1/2) 유지",
              t["count"] == "1/2" and [r["text"] for r in t["rows"]] == [ENV_EN[0], "침대 옆 충전기 치우기"] and
              [r["on"] for r in t["rows"]] == [True, False], str(t))

        # 수정에서 4개 만들기
        page.click('[data-action="editEnvItems"]')
        page.wait_for_selector("#fGoal", timeout=8000)
        page.wait_for_timeout(150)
        rows = env_rows(page)
        check("수정 화면: 저장된 2줄 그대로 표시", len(rows) == 2 and rows[1]["value"] == "침대 옆 충전기 치우기", str(rows))
        page.click('.ob .env-add')
        page.wait_for_timeout(80)
        page.fill("#fEnv3", "거실 정수기 옆에 물컵 두기")
        page.click('.ob .env-add')
        page.wait_for_timeout(80)
        page.fill("#fEnv4", "현관 신발장 위에 운동화 꺼내 두기")
        page.click('[data-action="obSave"]')
        page.wait_for_selector("#questCard", timeout=8000)
        page.wait_for_timeout(150)
        t = today_env(page)
        check("4개 저장: envs 4개 · envChecked 4개 모두 True",
              len(t["envs"]) == 4 and t["checked"] == [True, True, True, True], str(t))
        page.click('.env-row[data-idx="3"]')
        page.wait_for_timeout(100)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#questCard", timeout=8000)
        page.wait_for_timeout(100)
        t = today_env(page)
        check("4줄 환경 카드: 4번째 줄 체크(2/4) · 새로고침 후에도 유지(envDone 4개 보관)",
              len(t["rows"]) == 4 and t["rows"][3]["on"] is True and t["rows"][0]["on"] is True and t["count"] == "2/4", str(t))
        page.screenshot(path=str(SHOTS / "03-today-four-rows.png"))

        # 수정에서 두 줄 삭제 → 2줄
        page.click('[data-action="editEnvItems"]')
        page.wait_for_selector("#fGoal", timeout=8000)
        page.wait_for_timeout(150)
        page.click('[data-action="removeEnvRow"][data-idx="1"]')
        page.wait_for_timeout(80)
        rows = env_rows(page)
        check("4줄 중 2번째 줄 삭제 → 3줄로 줄고 나머지 순서 유지",
              [r["value"] for r in rows] == [t["envs"][0], t["envs"][2], t["envs"][3]], str(rows))
        page.click('[data-action="removeEnvRow"][data-idx="2"]')
        page.wait_for_timeout(80)
        page.click('[data-action="obSave"]')
        page.wait_for_selector("#questCard", timeout=8000)
        page.wait_for_timeout(150)
        t = today_env(page)
        check("삭제 후 저장: envs 2개로 정리", len(t["envs"]) == 2 and t["checked"] == [True, True], str(t))

        # 수정에서 모든 줄 비우고 저장 → 첫 추천 1개로 복구
        page.click('[data-action="editEnvItems"]')
        page.wait_for_selector("#fGoal", timeout=8000)
        page.wait_for_timeout(150)
        page.fill("#fEnv1", "")
        page.click('[data-action="removeEnvRow"][data-idx="1"]')
        page.wait_for_timeout(80)
        page.click('[data-action="obSave"]')
        page.wait_for_selector("#questCard", timeout=8000)
        page.wait_for_timeout(150)
        t = today_env(page)
        check("모든 칸을 비우고 저장: 유형 첫 추천 1개로 복구(빈 환경 세팅 없음)",
              t["envs"] == [ENV_EN[0]] and t["checked"] == [True], str(t))
        ctx.close()

        # ========== 3) AI 설계: AI 추천 3개 → 화면은 1개 · 추가 placeholder는 AI 추천 ==========
        ai_design = {
            "type": "english", "identity": "나는 매일 영어로 말하는 사람이다",
            "goal": "매일 아침 영어 공부 1시간", "minSuccess": "영어 음원 틀고 2분 따라 말하기",
            "signal": "아침 세수 후 책상에 앉으면", "environment": "책상 위에 교재 올려두기",
            "envs": ["AI 추천 하나: 책상 위에 마이크 세팅", "AI 추천 둘: 핸드폰 첫 화면에 회화 앱", "AI 추천 셋: 현관 거울에 영어 문장"],
            "prep": ["교재 펼치기", "이어폰 충전", "알람 확인"],
            "levels": [
                {"action": "영어 음원 틀고 2분 따라 말하기", "amount": 2, "minutes": 2, "unit": "분", "when": "아침 세수 후", "where": "책상에서"},
                {"action": "영어 음원 틀고 5분 따라 말하기", "amount": 5, "minutes": 5, "unit": "분", "when": "아침 세수 후", "where": "책상에서"},
                {"action": "영어 음원 틀고 10분 따라 말하기", "amount": 10, "minutes": 10, "unit": "분", "when": "아침 세수 후", "where": "책상에서"},
                {"action": "영어 음원 틀고 20분 따라 말하기", "amount": 20, "minutes": 20, "unit": "분", "when": "아침 세수 후", "where": "책상에서"},
                {"action": "영어 음원 틀고 30분 따라 말하기", "amount": 30, "minutes": 30, "unit": "분", "when": "주말 오전 9시", "where": "카페에서"},
            ],
        }
        ctx2 = b.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2,
                             locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True)
        pg = ctx2.new_page()
        pg.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perrs.append(str(e)))
        route_local(pg, {"ok": True, "model": "mock", "design": ai_design})
        pg.goto(base, wait_until="domcontentloaded")
        ob_to_step3(pg)
        rows = env_rows(pg)
        check("AI 설계: 3/3 화면은 AI 추천 1번째 1줄로 시작",
              len(rows) == 1 and rows[0]["value"] == ai_design["envs"][0] and rows[0]["checked"], str(rows))
        pg.click('.ob .env-add')
        pg.wait_for_timeout(80)
        pg.click('.ob .env-add')
        pg.wait_for_timeout(80)
        rows = env_rows(pg)
        check("AI 설계: 추가한 줄 placeholder = AI 추천 2·3번째",
              len(rows) == 3 and rows[1]["ph"] == ai_design["envs"][1] and rows[2]["ph"] == ai_design["envs"][2] and
              rows[1]["value"] == "" and rows[2]["value"] == "", str(rows))
        check("360px: 3줄 화면 가로 넘침 없음",
              pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth"),
              pg.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]"))
        pg.screenshot(path=str(SHOTS / "04-ai-three-rows-360.png"))
        pg.click('[data-action="obSave"]')
        pg.wait_for_selector("#questCard", timeout=8000)
        pg.wait_for_timeout(150)
        t = today_env(pg)
        check("AI 설계: 빈 추가 줄은 저장하지 않고 AI 추천 1개만 저장",
              t["envs"] == [ai_design["envs"][0]] and t["checked"] == [True], str(t))
        check("360px 오늘 탭: 가로 넘침 없음", pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth"))
        ctx2.close()

        # ========== 4) 기존 3개 저장 데이터(백업) 호환 ==========
        ctx3 = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                             locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True)
        p3 = ctx3.new_page()
        p3.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        p3.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p3.on("pageerror", lambda e: perrs.append(str(e)))
        route_local(p3)
        p3.goto(base, wait_until="domcontentloaded")
        p3.wait_for_selector("#obGoal", timeout=15000)
        p3.evaluate("""() => {
          const pad = n => String(n).padStart(2, '0');
          const d = new Date(); const key = d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const h = window.TM.design('매일 아침 6시 영어 공부 1시간');
          h.id = 'h-legacy'; h.theme = 'sage'; h.createdAt = key;
          h.envs = ['알람 시계를 침대에서 먼 곳에 두기', '거실 정수기 옆에 물컵 미리 두기', '잠들기 전 거실 충전기 세팅하기'];
          h.envChecked = [true, true, true];
          h.envDone = {}; h.envDone[key] = [true, false, true];
          const s = { version: 1, habits: [h], activeId: h.id, lang: 'ko', dismissed: {},
            evening: { enabled: false, time: '21:00', plans: {}, notified: {} },
            donations: { items: [] }, archive: [], createdAt: key };
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
        }""")
        p3.reload(wait_until="domcontentloaded")
        p3.wait_for_selector("#questCard", timeout=8000)
        p3.wait_for_timeout(100)
        t = today_env(p3)
        check("기존 3개 데이터: 오늘 탭 환경 카드 3줄 · 2/3 유지",
              len(t["rows"]) == 3 and t["count"] == "2/3" and t["rows"][0]["on"] and not t["rows"][1]["on"] and t["rows"][2]["on"], str(t))
        p3.click('[data-action="editEnvItems"]')
        p3.wait_for_selector("#fGoal", timeout=8000)
        p3.wait_for_timeout(150)
        rows = env_rows(p3)
        check("기존 3개 데이터: 수정 화면에 3줄 그대로 · 삭제 버튼 3개",
              len(rows) == 3 and [r["value"] for r in rows] == ['알람 시계를 침대에서 먼 곳에 두기', '거실 정수기 옆에 물컵 미리 두기', '잠들기 전 거실 충전기 세팅하기'] and
              all(r["del"] for r in rows), str(rows))
        p3.click('[data-action="obSave"]')
        p3.wait_for_selector("#questCard", timeout=8000)
        p3.wait_for_timeout(150)
        t = today_env(p3)
        check("기존 3개 데이터: 그대로 저장해도 3개 유지",
              t["envs"] == ['알람 시계를 침대에서 먼 곳에 두기', '거실 정수기 옆에 물컵 미리 두기', '잠들기 전 거실 충전기 세팅하기'] and
              t["checked"] == [True, True, True], str(t))
        ctx3.close()
        b.close()

    srv.shutdown()
    check("pageerror 없음", len(perrs) == 0, perrs[:3])
    real_errs = [e for e in errs if "ERR_FAILED" not in e and "503" not in e]
    check("console error 없음(차단된 외부 요청·모의 503 제외)", len(real_errs) == 0, real_errs[:3])
    passed = sum(1 for r in results if r["ok"])
    print(f"\n{passed}/{len(results)} checks passed")
    out = ROOT / "qa" / "env_settings.json"
    out.write_text(json.dumps({"version": VERSION, "passed": passed, "total": len(results), "results": results},
                              ensure_ascii=False, indent=2))
    print("wrote", out)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
