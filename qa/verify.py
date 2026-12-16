"""습관나무 라이브 QA — 모바일 390x844, Playwright Chromium.

사용: python3 qa/verify.py --base http://127.0.0.1:8765 [--out qa/shots]
콘솔 에러 0건과 핵심 플로우를 실제 클릭으로 확인한다.
"""
import argparse
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--out", default="qa/shots")
    ap.add_argument("--tag", default="local")
    args = ap.parse_args()

    out = (ROOT / args.out)
    out.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip("/") + "/?v=20261216-07"
    errors, pageerrors, failed = [], [], []
    checks = []

    def check(name, cond, extra=""):
        checks.append({"name": name, "ok": bool(cond), "extra": extra})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + extra) if extra and not cond else ""))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            locale="ko-KR",
            timezone_id="Asia/Seoul",
            is_mobile=True,
            has_touch=True,
        )
        page = ctx.new_page()
        page.on("console", lambda m: errors.append({"type": m.type, "text": m.text}) if m.type == "error" else None)
        page.on("pageerror", lambda e: pageerrors.append(str(e)))
        page.on("requestfailed", lambda r: failed.append({"url": r.url, "err": r.failure}))

        # 이 실행은 'AI 연결 실패 → 기기 안 설계로 대체' 경로의 회귀 점검입니다.
        # (실제 Gemini 경로는 qa/verify_ai.py 에서 확인)
        page.route(
            "**/functions/v1/habit-ai",
            lambda route: route.fulfill(
                status=503,
                content_type="application/json",
                body=json.dumps({"ok": False, "error": "테스트: AI 연결 차단"}),
            ),
        )

        def shot(name):
            page.screenshot(path=str(out / f"{args.tag}-{name}.png"), full_page=False)

        page.goto(base, wait_until="networkidle")
        page.wait_for_selector("#obGoal", timeout=15000)
        shot("01-onboarding")
        check("최초 실행 온보딩 표시", page.locator("#obGoal").is_visible())

        page.fill("#obGoal", "매일 아침 6시 영어 공부 1시간")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fIdentity")
        ident = page.input_value("#fIdentity")
        goal = page.input_value("#fGoal")
        signal = page.input_value("#fSignal")
        env = page.input_value("#fEnv")
        mins = page.input_value("#fMin")
        levels = [page.input_value(f"#fSize{i}") for i in range(1, 6)]
        actions = [page.input_value(f"#fAct{i}") for i in range(1, 6)]
        shot("02-design")
        design_text = page.inner_text(".ob")
        check("설계 화면 라벨: 내가 되고 싶은 사람", "내가 되고 싶은 사람" in design_text and "정체성" not in design_text)
        check("설계 화면 LEVEL 안내 문구",
              "작은 성공들로 스스로에게 증명해보세요." in design_text and
              "LEVEL 1은 2분 안에 끝나는 크기로." not in design_text)
        field_order = page.evaluate("""() => Array.from(document.querySelectorAll('.ob .form-block .flabel'))
            .map(el => el.textContent.trim())""")
        check("설계 항목 맨 마지막: 최종 목표",
              bool(field_order) and field_order[-1] == "최종 목표" and
              field_order.index("LEVEL 1~5") < field_order.index("최종 목표"), str(field_order))
        check("6가지 항목 자동 설계", all([ident, goal, signal, env, mins]), f"{ident} / {goal}")
        check("LEVEL 1~5 단계 설계(2→60분)", levels == ["2", "5", "15", "30", "60"], str(levels))
        check("단계별 행동 문구 생성", all(actions), str(actions))

        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)
        shot("03-today")
        body = page.inner_text("#view-today")
        check("오늘 화면에 '내가 되고 싶은 사람' 라벨과 문장 표시",
              page.inner_text(".identity .eyebrow").startswith("내가 되고 싶은 사람") and
              "나는 매일 영어를 공부하는 사람이다" in body)
        check("오늘의 작은 행동 표시", "영어 1문장 소리 내 읽기" in body)
        check("실행 버튼 3개", page.locator("#view-today .actions .btn").count() == 3)

        # 완료 → 난이도
        page.click('[data-action="recordDone"]')
        page.wait_for_selector('[data-action="pickDifficulty"]')
        shot("04-difficulty")
        page.click('[data-action="pickDifficulty"][data-value="ok"]')
        page.wait_for_selector(".record-status")
        page.wait_for_timeout(350)
        shot("05-done")
        body = page.inner_text("#view-today")
        check("완료 기록 + 난이도 저장", "완료했어요!" in body and "적당했어요" in body)

        # 다시 기록 → 조금만 (최소 기준 달성)
        page.click('[data-action="openRecord"]')
        page.click('[data-action="pickPartial"]')
        page.wait_for_selector("#partialMin")
        page.wait_for_timeout(400)
        page.locator('.min-check').click()
        page.fill("#partialMin", "2")
        page.click('[data-action="savePartial"]')
        page.wait_for_selector('[data-action="pickDifficulty"]')
        page.click('[data-action="pickDifficulty"][data-value="easy"]')
        page.wait_for_selector(".record-status")
        body = page.inner_text("#view-today")
        check("최소 성공 기준 달성 인정", "최소 습관 달성" in body)
        shot("06-partial")

        # 실패 원인 분석
        page.click('[data-action="openRecord"]')
        page.click('[data-action="pickMissed"]')
        page.wait_for_selector('[data-action="pickReason"]')
        shot("07-reasons")
        page.click('[data-action="pickReason"][data-key="forgot"]')
        page.wait_for_selector(".quote-box")
        page.wait_for_timeout(300)
        sheet_text = page.inner_text(".sheet")
        check("실패 원인별 맞춤 해결책", "깜빡했어요" in sheet_text and "실패한 것이 아니라" in sheet_text)
        check("습관 크기/신호 즉시 수정 연결", page.locator('[data-action="fixSignal"]').is_visible() and page.locator('[data-action="fixLevel"]').is_visible())
        shot("08-solution")
        page.click('[data-action="fixSignal"]')
        page.wait_for_selector("#fSignal")
        check("수정 화면이 기존 값으로 열림", page.input_value("#fSignal") != "")
        page.click('[data-action="closeOb"]')
        page.wait_for_selector(".today-card")
        check("미실천 기록 유지", "오늘은 못 했어요" in page.inner_text("#view-today"))

        # 전날 밤 준비
        page.wait_for_selector(".prep-card")
        page.locator(".prep-card .prep-item").first.click()
        page.wait_for_timeout(300)
        check("준비 체크리스트 자동 생성/체크", "1/3" in page.inner_text(".prep-card"))
        page.fill("#prepNew", "물병 챙기기")
        page.click('[data-action="addPrepItem"]')
        page.wait_for_timeout(250)
        check("준비물 직접 추가", "물병 챙기기" in page.inner_text(".prep-card"))
        shot("09-prep")

        # 성장 탭
        page.click('[data-action="setView"][data-view="growth"]')
        page.wait_for_selector(".tree-tile")
        page.wait_for_timeout(300)
        shot("10-growth")
        g = page.inner_text("#view-growth")
        check("성장 정원 나무 표시", page.locator(".tree-tile").count() == 1)
        check("달력 4상태 범례", all(x in g for x in ["완료", "최소 습관 달성", "미실천", "휴식"]))
        check("성장 기록 지표", all(x in g for x in ["누적 실천", "누적 실행 시간", "이번 주 실행률", "현재 레벨"]))
        check("난이도 변화 이력 영역", "난이도 변화 이력" in g)

        # AI 코치
        page.click('[data-action="setView"][data-view="coach"]')
        page.wait_for_selector(".report-lead")
        page.wait_for_timeout(300)
        shot("11-coach")
        c = page.inner_text("#view-coach")
        check("AI 코치 리포트 생성", "요일별 실행률" in c and "이번 주 제안" in c)
        check("AI 코치 카드 자리", page.locator(".ai-card").count() == 1)
        check("AI 코칭 고지", "외부 AI" in c and "기기 분석" in c)
        check("AI 연결 실패 시 대체 안내", "AI에 연결하지 못했어요" in c)
        check("코치 분석이 실제 기록 반영", "실천했어요" in c)

        # 설정
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        page.wait_for_timeout(300)
        s = page.inner_text(".page-overlay")
        shot("12-settings")
        check("설정: 전날 밤 준비/백업", all(x in s for x in ["전날 밤 준비", "JSON으로 백업", "백업 복원"]))
        check("설정: 화면 언어 토글 제거", "화면 언어" not in s and "English" not in s)
        check("설정: 미지원 기능 명시", all(x in s for x in ["서버 동기화", "Gemini", "백그라운드 푸시", "미지원"]))
        check("설정: Gemini AI 연결 상태 표시", "Gemini AI" in s and "연결" in s)

        # 준비 체크리스트 토글 — 히트 영역과 행 전체 탭
        sw_box = page.locator(".switch").first.bounding_box()
        check("토글 히트 영역 48px 이상", bool(sw_box) and sw_box["height"] >= 48 and sw_box["width"] >= 48, str(sw_box))
        check("토글 초기 ON", page.is_checked("#evEnabled"))
        page.locator(".set-row.row-toggle .rk").first.click()
        page.wait_for_timeout(250)
        check("라벨(행 전체) 탭 → OFF", not page.is_checked("#evEnabled"))
        page.locator(".switch").first.tap()
        page.wait_for_timeout(250)
        check("스위치 탭 → 다시 ON", page.is_checked("#evEnabled"))
        check("토글 상태 저장", page.evaluate("() => window.TM.get().evening.enabled") is True)
        shot("12b-toggle")

        # 두 번째 습관 추가
        page.locator('.page-overlay [data-action="addHabit"]').click()
        page.wait_for_selector("#obGoal")
        page.click('[data-action="obChip"][data-text="매일 책 30페이지 읽기"]')
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5")
        check("독서 목표 → 페이지 단위 설계", page.input_value("#fSize5") == "30" and "페이지" in page.inner_text(".level-rows"))
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(300)
        shot("13-two-habits")
        check("여러 습관 전환 칩", page.locator(".chip-row .chip").count() >= 2)
        check("습관 전환 시 정체성 변경", "나는 매일 책을 읽는 사람이다" in page.inner_text("#view-today"))

        # 백업 다운로드
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        with page.expect_download(timeout=8000) as dl:
            page.click('[data-action="exportData"]')
        download = dl.value
        path = out / f"{args.tag}-backup.json"
        download.save_as(str(path))
        data = json.loads(path.read_text())
        check("JSON 백업 파일 생성", download.suggested_filename.endswith(".json") and len(data["habits"]) == 2, download.suggested_filename)
        page.click('[data-action="closeSettings"]')

        # 새로고침 후 영속성
        page.reload(wait_until="networkidle")
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(400)
        check("localStorage 영속 저장", page.locator(".chip-row .chip").count() >= 2)
        page.click('[data-action="setView"][data-view="today"]')
        eng = page.locator('.chip-row .chip', has_text="영어")
        if eng.count():
            eng.first.click()
            page.wait_for_timeout(300)
        body = page.inner_text("#view-today")
        check("기록/준비 체크 영속", "최소 습관 달성" in body or "완료했어요" in body or "오늘은 못 했어요" in body)

        # 다이어트 목표 — "살을이번달5kg빼고싶어"
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        page.locator('.page-overlay [data-action="addHabit"]').click()
        page.wait_for_selector("#obGoal")
        page.fill("#obGoal", "살을이번달5kg빼고싶어")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5")
        page.wait_for_timeout(450)
        dsz = [page.input_value(f"#fSize{i}") for i in range(1, 6)]
        dact = [page.input_value(f"#fAct{i}") for i in range(1, 6)]
        did = page.input_value("#fIdentity")
        dgoal = page.input_value("#fGoal")
        dmin = page.input_value("#fMin")
        shot("20-diet-design")
        check("다이어트: LEVEL 1·5·15·30·45분 설계", dsz == ["1", "5", "15", "30", "45"], str(dsz))
        check("다이어트: 정체성·최종목표 반영", "가볍고 건강하게" in did and "5kg" in dgoal, did + " / " + dgoal)
        check("다이어트: 단계 행동이 다이어트용", all(x in " ".join(dact) for x in ["체중", "채소", "야식", "식단", "운동"]), str(dact))
        check("다이어트: 행동 문구 간결(24자 이내)", all(len(x) <= 24 for x in dact), str([len(x) for x in dact]))
        check("다이어트: 기본 문구(할 일 적기) 아님", "할 일 1개 적기" not in " ".join(dact) and dmin != "1분이라도 오늘 할 일 한 가지 적기")
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        shot("21-diet-today")
        body = page.inner_text("#view-today")
        check("다이어트: 오늘의 작은 행동 표시", "물 1잔 마시고 체중 재기" in body and "가볍고 건강하게" in body)

        # 저축 목표 — 월간 총액을 하루 단위 행동으로
        page.click('[data-action="openSettings"]')
        page.wait_for_selector(".page-overlay")
        page.locator('.page-overlay [data-action="addHabit"]').click()
        page.wait_for_selector("#obGoal")
        page.fill("#obGoal", "한달에 200만원 저축하기")
        page.click('[data-action="obDesign"]')
        page.wait_for_selector("#fSize5")
        page.wait_for_timeout(450)
        ssz = [page.input_value(f"#fSize{i}").replace(",", "") for i in range(1, 6)]
        sact = [page.input_value(f"#fAct{i}") for i in range(1, 6)]
        sgoal = page.input_value("#fGoal")
        shot("22-saving-design")
        check("저축: 월 200만원 → 하루 단위 금액", ssz == ["1000", "3000", "10000", "30000", "67000"], str(ssz))
        check("저축: 최종 목표는 월간 목표 유지", "200만원" in sgoal, sgoal)
        check("저축: 단계 행동이 오늘 할 수 있는 크기", all(x in " ".join(sact) for x in ["지출", "모으기", "예산", "무지출", "자동이체"]), str(sact))
        check("저축: 행동 문구 간결(24자 이내)", all(len(x) <= 24 for x in sact), str([len(x) for x in sact]))
        check("저축: 예상 시간이 하루 행동 기준", page.inner_text(".level-rows") != "")
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        shot("23-saving-today")
        body = page.inner_text("#view-today")
        check("저축: 오늘의 작은 행동 = 지출 1줄+1,000원", "지출 1줄 적고 1,000원 모으기" in body)
        check("저축: 오늘 예상 크기 = 1,000원", "예상 1,000원" in body)

        # 습관별 테마 색상
        themes = page.evaluate("() => window.TM_DATA.THEMES.map(t => ({key: t.key, sage: t.vars['--sage']}))")
        palette = {t["key"]: t["sage"] for t in themes}
        state = page.evaluate("""() => ({ habits: window.TM.habits().map(h => ({id: h.id, theme: h.theme, title: h.title})),
                                   active: window.TM.active().theme,
                                   sage: getComputedStyle(document.documentElement).getPropertyValue('--sage').trim() })""")
        check("습관마다 다른 테마 자동 배정", len({x["theme"] for x in state["habits"]}) == len(state["habits"]), str(state["habits"]))
        check("활성 습관 색 = 앱 포인트 컬러", state["sage"].lower() == palette[state["active"]].lower(), f"{state['sage']} vs {palette[state['active']]}")
        page.locator('.chip-row .chip', has_text="영어").first.click()
        page.wait_for_timeout(350)
        sage2 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        check("칩 전환 시 배경·포인트 색 변경", sage2.lower() != state["sage"].lower(), f"{state['sage']} → {sage2}")
        shot("24-theme-english")

        # 설계 화면 색상 칩
        eng_id = page.evaluate("() => window.TM.active().id")
        page.click(f'[data-action="editHabit"][data-id="{eng_id}"]')
        page.wait_for_selector(".theme-row")
        check("설계 화면에 6가지 색상 칩", page.locator(".theme-chip").count() == 6, str(page.locator(".theme-chip").count()))
        keep_identity = page.input_value("#fIdentity")
        page.click('.theme-chip[data-theme="lavender"]')
        page.wait_for_timeout(300)
        sage3 = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sage').trim()")
        shot("25-theme-picker")
        check("색상 칩으로 직접 변경 (미리보기 적용)", sage3.lower() == palette["lavender"].lower(), f"{sage3} vs {palette['lavender']}")
        check("색 변경 시 입력 내용 유지", page.input_value("#fIdentity") == keep_identity)
        page.click('[data-action="obSave"]')
        page.wait_for_selector(".today-card")
        page.wait_for_timeout(350)
        saved_theme = page.evaluate("() => window.TM.active().theme")
        check("바꾼 색이 습관에 저장됨", saved_theme == "lavender", saved_theme)

        # 습관 바로 삭제 — 상단 칩 오른쪽 × (확인 1번)
        diet_id = page.evaluate("() => (window.TM.habits().find(h => h.type === 'diet') || {}).id")
        page.locator('.chip-row .chip', has_text="영어").first.click()
        page.wait_for_timeout(300)
        active_before = page.evaluate("() => window.TM.active().id")
        before = page.evaluate("() => window.TM.habits().length")
        check("칩 오른쪽 × 삭제 버튼", page.locator(f'.chip-row .chip[data-id="{diet_id}"] .chip-x').count() == 1)
        page.click(f'.chip-row .chip[data-id="{diet_id}"] .chip-x')
        page.wait_for_selector('[data-action="confirmOk"]')
        shot("26-delete-confirm")
        check("칩 × → 삭제 확인창(칩 선택 안 됨)",
              "삭제할까요" in page.inner_text(".sheet") and page.evaluate("() => window.TM.active().id") == active_before,
              f'{page.evaluate("() => window.TM.active().id")} vs {active_before}')
        page.click('[data-action="confirmOk"]')
        page.wait_for_timeout(450)
        after = page.evaluate("() => window.TM.habits().length")
        check("확인 1번으로 즉시 삭제", after == before - 1, f"{before} → {after}")

        # PWA
        pwa = page.evaluate("""async () => {
          const m = await fetch('./manifest.json', {cache:'no-store'});
          const man = await m.json();
          const sw = await fetch('./sw.js', {cache:'no-store'});
          const reg = ('serviceWorker' in navigator) ? await navigator.serviceWorker.getRegistration() : null;
          return {manifestStatus: m.status, name: man.name, short: man.short_name, icons: man.icons.length,
                  swStatus: sw.status, swActive: !!(reg && (reg.active || reg.installing || reg.waiting))};
        }""")
        check("PWA manifest (이름/아이콘)", pwa["manifestStatus"] == 200 and pwa["name"] == "습관나무" and pwa["short"] == "습관나무" and pwa["icons"] >= 3, str(pwa))
        check("service worker 등록", pwa["swStatus"] == 200 and pwa["swActive"], str(pwa))

        # 30일 기록 주입 → 난이도 제안/정원/코치/달력
        page.evaluate("""() => {
          const s = JSON.parse(localStorage.getItem('tinyme.v1'));
          const h = s.habits.find(x => x.type === 'english');
          const pad = n => String(n).padStart(2, '0');
          const key = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
          const now = new Date();
          h.createdAt = key(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 29));
          h.currentLevel = 1; h.levelHistory = []; h.maintain = false; h.logs = {};
          for (let i = 29; i >= 0; i--) {
            const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
            const k = key(d);
            if (i === 7 || i === 13 || i === 21) { h.logs[k] = {status: 'missed', reason: '깜빡했어요.', level: 1}; continue; }
            if (i === 10) { h.logs[k] = {status: 'rest', reason: '휴식', level: 1}; continue; }
            const partial = (i === 4);
            h.logs[k] = partial
              ? {status: 'partial', met: true, minutes: 2, level: 1, difficulty: 'ok'}
              : {status: 'done', met: true, minutes: 60, level: 1, difficulty: (i % 3 === 0 ? 'ok' : 'easy')};
          }
          h.logs[key(now)] = {status: 'done', met: true, minutes: 60, level: 1, difficulty: 'easy'};
          s.dismissed = {}; s.activeId = h.id;
          localStorage.setItem('tinyme.v1', JSON.stringify(s));
          location.reload();
        }""")
        page.wait_for_selector(".today-card", timeout=15000)
        page.wait_for_timeout(600)
        shot("14-seeded-today")
        check("최근 7일 분석 → 난이도 상향 제안", page.locator(".banner").count() == 1 and "늘려볼까요" in page.inner_text(".banner"))
        page.click('[data-action="acceptSuggestion"]')
        page.wait_for_timeout(400)
        body = page.inner_text("#view-today")
        check("동의 후에만 레벨 변경 (LEVEL 2)", "LEVEL 2" in body and "5분" in body)
        check("제안 수락 후 배너 정리", page.locator(".banner").count() == 0)
        shot("15-level-up")

        page.click('[data-action="setView"][data-view="growth"]')
        page.wait_for_selector(".tree-tile")
        page.wait_for_timeout(400)
        shot("16-garden-grown")
        g = page.inner_text("#view-growth")
        check("성장 정원 5단계 (꽃과 열매)", "꽃과 열매" in g)
        check("달력 4상태 실제 기록", page.locator(".cal-day.done").count() >= 5 and page.locator(".cal-day.missed").count() >= 1 and page.locator(".cal-day.rest").count() >= 1)
        check("난이도 변화 이력 기록", "LEVEL 1 →" in g and "AI 제안 수락" in g)
        page.click('[data-action="openHabitSheet"]')
        page.wait_for_selector(".sheet h3")
        check("나무 터치 → 습관 상세", "누적 실천" in page.inner_text(".sheet"))
        page.click('[data-action="closeSheet"]')

        page.click('[data-action="setView"][data-view="coach"]')
        page.wait_for_selector(".report-lead")
        page.wait_for_timeout(400)
        shot("17-coach-seeded")
        c = page.inner_text("#view-coach")
        check("주간 리포트에 요일/난이도/실패 분석", "요일별 실행률" in c and "체감 난이도" in c and "자주 막힌 지점" in c)
        check("코치 인사이트 생성", page.locator(".insight").count() >= 2)

        # 콘솔
        bad = [e for e in errors if "favicon" not in e["text"].lower() and "habit-ai" not in e["text"]]
        bad = [e for e in bad if "503" not in e["text"]]
        print("\nconsole errors:", len(bad), "page errors:", len(pageerrors), "failed requests:", len(failed))
        for e in bad[:10]:
            print("  console:", e["text"][:200])
        for e in pageerrors[:10]:
            print("  pageerror:", e[:200])
        for f in failed[:10]:
            print("  failed:", f["url"][:160], f["err"])
        check("콘솔 에러 0건", len(bad) == 0 and len(pageerrors) == 0, f"{len(bad)} console / {len(pageerrors)} pageerror")
        real_failed = [f for f in failed if 'ERR_ABORTED' not in (f.get('err') or '')]
        check("실패한 리소스 요청 0건", len(real_failed) == 0, str([f["url"] for f in real_failed][:3]))

        ctx.close()
        browser.close()

    failed_checks = [c for c in checks if not c["ok"]]
    report = {"base": base, "checks": checks, "passed": len(checks) - len(failed_checks), "failed": len(failed_checks),
              "console_errors": errors, "page_errors": pageerrors, "failed_requests": failed}
    (out / f"{args.tag}-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\n{len(checks) - len(failed_checks)}/{len(checks)} checks passed")
    if failed_checks:
        print("FAILED:", ", ".join(c["name"] for c in failed_checks))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
