"""아침나무 v20261226-51 로컬/라이브 QA — 기상 알람 특화 1차 개편.

확인 항목 (360×780 모바일 뷰)
1. 온보딩 1/3: 색 라벨·색상 선택 칩 6개 없음(세이지 그린 고정) · 기상 목표 칩 5개만 · 제목/안내
2. 온보딩 2/3: 기상 단계별 placeholder(언제·어디서·행동) · 일찍 일어난다 6단계 예시 · 빈칸 다음 → placeholder 자동 채움
3. 온보딩 3/3: 일어나서 하고 싶은 일 · 오늘 밤 목표 취침 23:50(6:50 - 7시간) · 주말에도 비슷하게 일어나기
4. 오늘: 1단계 · 6:50 알람 · 기상 메모 3줄 · 단계 막대 6:50~6:00 · 기상 성장 코스 6+30+30=66 진행 바
5. 기상 미션: 3초 꾹(중간에 떼면 취소 · 3초 유지 → 2/2) → 물 한 잔 마셨어요 → 오늘 성공 · 성공 1일째 · 선물상자에 목적 한 줄
6. 시간대별 기상 모임: 6:50 팀 ~ 6:00 팀 · 내 팀 기본 선택 · 오늘 N명 기상 · 내 연속 일수 · 응원하기
7. 5일 연속 성공 제안: ⏰ 5일 연속 성공! → 다음 시간대로 당기기 / 조금 더 유지 · 당기면 2단계 6:40 · 목표 취침 23:40
8. 미션 미리보기: 기록 없이 체험 · 가로 넘침 없음 · pageerror 0

실행: LD_LIBRARY_PATH=<chromedeps> python3 qa/wake_v51.py [--base URL]
"""
import argparse
import json
import pathlib
import re
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261226-51"
SHOTS = ROOT / "qa" / "shots" / "wake51"
OUT = ROOT / "qa" / "wake_v51.json"

SUPABASE = "https://ppiidimdbncxfkdbivzc.supabase.co/rest/v1/habit_group_cheers"
SB_KEY = "sb_publishable_nsPJV5jKD7VDn88GHfkSwA_gKpJ3aBg"
WAKE_CHIPS = ["매일 아침 6시 기상하기", "매일 아침 6시 30분 기상하기", "매일 아침 7시 기상하기",
              "매일 아침 7시 30분 기상하기", "매일 아침 8시 기상하기"]
TIMES = ["6:50", "6:40", "6:30", "6:20", "6:10", "6:00"]
TEAMS = ["6:50 팀", "6:40 팀", "6:30 팀", "6:20 팀", "6:10 팀", "6:00 팀"]


def sb(method, query="", body=None):
    req = urllib.request.Request(SUPABASE + query, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY,
                                          "Content-Type": "application/json", "Prefer": "return=representation"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read().decode()
    try:
        return json.loads(raw) if raw else []
    except Exception:
        return []


def cleanup_wake_rows():
    try:
        rows = sb("GET", "?select=id&group_key=like.wake-*")
        if rows:
            sb("DELETE", "?group_key=like.wake-*")
        return [r.get("id") for r in rows]
    except Exception as e:  # noqa: BLE001
        return ["cleanup-error:" + str(e)[:60]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://jisun0914-dotcom.github.io/tiny-me/")
    ap.add_argument("--server-write", action="store_true", help="모임 인증을 실제 Supabase에 씁니다(기본은 읽기만 · QA 행이 남지 않게 POST/PATCH 차단)")
    args = ap.parse_args()
    base = args.base.rstrip("/") + f"/?v={VERSION}"
    SHOTS.mkdir(parents=True, exist_ok=True)

    results = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:160]) if detail else ""))

    def shot(page, name):
        page.screenshot(path=str(SHOTS / name))

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=1,
                                  has_touch=True, is_mobile=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        if not args.server_write:
            page.route("**/rest/v1/habit_group_cheers*", lambda r: r.continue_() if r.request.method in ("GET", "OPTIONS") else r.abort())

        try:
            page.goto(base, wait_until="networkidle")
            page.evaluate("() => { localStorage.clear(); }")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob")

            # ---------- 1. 온보딩 1/3 ----------
            info = page.evaluate("""() => {
              const root = document.getElementById('overlayRoot');
              return {
                vw: window.innerWidth, vh: window.innerHeight,
                sw: document.documentElement.scrollWidth,
                themeChips: root.querySelectorAll('.theme-chip').length,
                themeRow: !!root.querySelector('.theme-row'),
                labels: Array.from(root.querySelectorAll('.flabel')).map(x => x.textContent.trim()),
                chips: Array.from(root.querySelectorAll('.chip')).map(x => x.textContent.trim()),
                h1: root.querySelector('h1') && root.querySelector('h1').textContent.trim(),
                lead: root.querySelector('.lead') && root.querySelector('.lead').textContent.trim(),
                ph: document.getElementById('obGoal').placeholder,
                sage: document.documentElement.style.getPropertyValue('--sage').trim()
              };
            }""")
            check("360×780 뷰포트", info["vw"] == 360 and info["vh"] == 780, f'{info["vw"]}×{info["vh"]}')
            check("1/3 색 라벨·색상 선택 칩 6개 없음", info["themeChips"] == 0 and not info["themeRow"] and "색" not in info["labels"], info["labels"])
            check("1/3 기상 목표 칩 5개만", info["chips"] == WAKE_CHIPS, info["chips"])
            check("1/3 제목/안내", info["h1"] == "몇 시에 일어나고 싶나요?" and info["lead"] == "목표 기상 시각을 정하면 50분 전부터 10분씩 당겨 드려요.", info["h1"])
            check("1/3 placeholder 기상 목표", info["ph"] == "예: 매일 아침 6시 기상하기", info["ph"])
            check("색 세이지 그린 고정", info["sage"] == "#3E6B45", info["sage"])
            check("1/3 가로 넘침 없음", info["sw"] <= 360, info["sw"])
            shot(page, "01-onboarding-1.png")

            # ---------- 2. 온보딩 2/3 ----------
            page.get_by_role("button", name="매일 아침 6시 기상하기").click()
            check("칩 누르면 목표 입력칸에 들어감", page.input_value("#obGoal") == "매일 아침 6시 기상하기", page.input_value("#obGoal"))
            page.get_by_role("button", name="✨ Gemini AI 설계").click()
            page.wait_for_selector("#fWhen1", timeout=8000)
            ph = page.evaluate("""() => ({
              when: document.getElementById('fWhen1').placeholder,
              where: document.getElementById('fWhere1').placeholder,
              act: document.getElementById('fAct1').placeholder,
              steps: Array.from(document.querySelectorAll('.rule5-step')).map(li => [li.querySelector('.rule5-lv').textContent, li.querySelector('.rule5-text').textContent, li.querySelector('.rule5-deg').textContent]),
              hint: document.querySelector('.rule2-hint') && document.querySelector('.rule2-hint').textContent,
              sw: document.documentElement.scrollWidth
            })""")
            check("2/3 언제 placeholder 기상 시각", ph["when"] == "아침 6시 50분 알람이 울리면", ph["when"])
            check("2/3 어디서 placeholder 거실 정수기 앞", ph["where"] == "거실 정수기 앞에서", ph["where"])
            check("2/3 행동 placeholder 기상 1단계", ph["act"] == "6시 50분 알람에 거실 나와 물 한 잔 마시고 기상", ph["act"])
            check("2/3 일찍 일어난다 6단계 예시", len(ph["steps"]) == 6 and ph["steps"][0][1].startswith("6시 50분") and ph["steps"][5][1].startswith("6시 알람") and "6단계까지" in (ph["hint"] or ""), ph["steps"][0])
            check("2/3 가로 넘침 없음", ph["sw"] <= 360, ph["sw"])
            shot(page, "02-onboarding-2.png")
            page.get_by_role("button", name="다음").click()
            page.wait_for_selector("#fWakePurpose", timeout=4000)

            # ---------- 3. 온보딩 3/3 ----------
            s3 = page.evaluate("""() => ({
              h1: document.querySelector('.ob-h1-one') && document.querySelector('.ob-h1-one').textContent,
              bed: document.getElementById('fWakeBed').value,
              bedLabel: document.querySelector('.wake-set-row .rk') && document.querySelector('.wake-set-row .rk').textContent,
              wk7: document.querySelector('.wk-7h') && document.querySelector('.wk-7h').textContent,
              weekend: document.getElementById('fWakeWeekend').checked,
              purposeLabel: Array.from(document.querySelectorAll('.wake-extra .flabel')).map(x => x.textContent.trim()),
              sw: document.documentElement.scrollWidth
            })""")
            check("3/3 환경과 최종 목표", s3["h1"] == "환경과 최종 목표를 정해요", s3["h1"])
            check("3/3 목표 취침 자동 23:50 (6:50 - 7시간)", s3["bed"] == "23:50" and "7시간 수면" in (s3["wk7"] or ""), s3["bed"])
            check("3/3 일어나서 하고 싶은 일 한 줄", s3["purposeLabel"] == ["일어나서 하고 싶은 일"], s3["purposeLabel"])
            check("3/3 주말에도 비슷하게 일어나기 기본 켜짐", s3["weekend"] is True)
            check("3/3 가로 넘침 없음", s3["sw"] <= 360, s3["sw"])
            page.fill("#fWakePurpose", "조용히 커피 한 잔")
            shot(page, "03-onboarding-3.png")
            page.get_by_role("button", name="🌱 습관 시작!").click()
            page.wait_for_selector("#questCard")

            # ---------- 4. 오늘 화면 ----------
            t = page.evaluate("""() => {
              const h = TM.active();
              return {
                kicker: document.querySelector('.tm-kicker').textContent.trim(),
                plan: document.querySelector('.tm-plan') && document.querySelector('.tm-plan').textContent.trim(),
                action: document.querySelector('.today-action').textContent.trim(),
                notes: Array.from(document.querySelectorAll('.wake-notes p')).map(p => p.textContent.trim()),
                ladder: Array.from(document.querySelectorAll('.ladder-labels span')).map(s => s.textContent.trim()),
                ladderOn: document.querySelector('.ladder-labels span.on') && document.querySelector('.ladder-labels span.on').textContent.trim(),
                motto: document.querySelector('.growth-motto').textContent.trim(),
                wcLabels: Array.from(document.querySelectorAll('.wc-labels span')).map(s => s.textContent.trim()),
                wcNow: document.querySelector('.wc-labels span.is-now') && document.querySelector('.wc-labels span.is-now').textContent.trim(),
                wcSegs: document.querySelectorAll('.wc-bar .wc-seg').length,
                wcAria: document.querySelector('.wake-course').getAttribute('aria-label'),
                mainBtn: document.querySelector('.actions .btn-primary').textContent.trim(),
                mainAct: document.querySelector('.actions .btn-primary').getAttribute('data-action'),
                purpose: h.wakePurpose, bed: TM.wakeBedOf(h), weekend: h.wakeWeekend, theme: h.theme,
                whens: h.levels.map(l => l.when),
                clock: TM.wakeLevelTime(h),
                sw: document.documentElement.scrollWidth
              };
            }""")
            check("오늘 미션 박스 1단계 · 6:50 알람", t["kicker"] == "1단계 · 6:50 알람", t["kicker"])
            check("오늘 미션 언제 줄", t["plan"] == "아침 6시 50분 알람이 울리면 · 거실 정수기 앞에서", t["plan"])
            check("오늘 메모 · 하고 싶은 일", t["notes"][0] == "🌅 조용히 커피 한 잔", t["notes"])
            check("오늘 메모 · 목표 취침 한 줄", "오늘 밤 목표 취침 23:50 · 7시간 수면" in t["notes"], t["notes"])
            check("오늘 메모 · 주말 유지(토요일)", "주말에도 6:50 기상" in t["notes"], t["notes"])
            check("단계 막대 6:50~6:00", t["ladder"] == TIMES and t["ladderOn"] == "6:50", t["ladder"])
            check("기상 성장 코스 6+30+30=66 진행 바", t["wcLabels"] == ["6일 적응", "30일 5일마다 10분 당기기", "30일 정착"] and t["wcSegs"] == 3 and "6 + 30 + 30 = 66" in (t["wcAria"] or "") and t["wcNow"] == "6일 적응", [t["wcLabels"], t["wcAria"]])
            check("모토 66일간 아침나무 키우기", t["motto"] == "66일간 아침나무 키우기", t["motto"])
            check("오늘 메인 버튼 기상 완료", t["mainBtn"] == "기상 완료" and t["mainAct"] == "openWakeMission", t["mainBtn"])
            check("저장값 · 목적/취침/주말/세이지", t["purpose"] == "조용히 커피 한 잔" and t["bed"] == "23:50" and t["weekend"] is True and t["theme"] == "sage", [t["purpose"], t["bed"], t["theme"]])
            check("단계별 언제 6개 서로 다름", len(set(t["whens"])) == 6 and t["whens"][1] == "아침 6시 40분 알람이 울리면", t["whens"])
            check("오늘 화면 가로 넘침 없음", t["sw"] <= 360, t["sw"])
            shot(page, "04-today.png")

            # ---------- 5. 기상 미션 (3초 꾹 → 물 한 잔) ----------
            page.get_by_role("button", name="기상 완료").click()
            page.wait_for_selector("#wakeHold")
            m1 = page.evaluate("""() => ({
              kicker: document.querySelector('.sheet .sheet-kicker').textContent,
              h3: document.querySelector('.sheet h3').textContent,
              desc: document.querySelector('.sheet-desc').textContent,
              txt: document.getElementById('wakeHoldText').textContent,
              bar: !!document.querySelector('.wake-hold-bar')
            })""")
            check("미션 1/2 제목", m1["kicker"] == "기상 미션 1 / 2" and m1["h3"] == "3초 꾹 눌러 기상 시작", m1)
            shot(page, "05-mission-1.png")
            page.wait_for_timeout(500)  # 시트 슬라이드인 애니메이션 끝난 뒤 좌표
            box = page.locator("#wakeHold").bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            # 짧게 눌렀다 떼면 처음부터 (취소)
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.wait_for_timeout(900)
            mid = page.evaluate("() => ({w: document.getElementById('wakeHoldFill').style.width, t: document.getElementById('wakeHoldText').textContent})")
            page.mouse.up()
            page.wait_for_timeout(200)
            after_up = page.evaluate("() => ({w: document.getElementById('wakeHoldFill').style.width, t: document.getElementById('wakeHoldText').textContent, step1: !!document.getElementById('wakeHold')})")
            check("꾹 누르는 동안 진행 바 차오름", float(mid["w"].rstrip("%") or 0) > 15 and "초" in mid["t"], mid)
            check("중간에 떼면 1/2에 머물고 처음부터", after_up["step1"] is True and after_up["w"] == "0%" and after_up["t"] == "3초 꾹 누르기", after_up)
            # 3초 꾹
            box = page.locator("#wakeHold").bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.wait_for_timeout(3350)
            page.mouse.up()
            page.wait_for_selector("#wakePhoto", state="attached", timeout=2000)
            m2 = page.evaluate("""() => ({
              kicker: document.querySelector('.sheet .sheet-kicker').textContent,
              h3: document.querySelector('.sheet h3').textContent,
              photoAdd: document.querySelector('.wake-photo-add span') && document.querySelector('.wake-photo-add span').textContent.trim()
            })""")
            check("3초 꾹 → 2/2 물 한 잔", m2["kicker"] == "기상 미션 2 / 2" and m2["h3"] == "물 한 잔 마셨어요", m2)
            check("2/2 선택 사진 첨부 한 줄", m2["photoAdd"] == "📷 사진으로 인증 (선택)", m2["photoAdd"])
            shot(page, "06-mission-2.png")
            page.get_by_role("button", name="물 한 잔 마셨어요").click()
            page.wait_for_selector(".record-panel.is-cleared", timeout=3000)
            d1 = page.evaluate("""() => {
              const h = TM.active();
              const k = TM.dkey(TM.today());
              const l = h.logs[k];
              const team = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}');
              return {status: l && l.status, mission: l && l.mission, met: l && l.met,
                      date: document.querySelector('.date-label').textContent.trim(),
                      line: document.querySelector('.rp-line').textContent.trim(),
                      toast: document.getElementById('toast').textContent,
                      checkins: (team.checkins || []).map(x => [x.group_key, x.date, x.mine])};
            }""")
            check("물 한 잔 → 오늘 성공 기록", d1["status"] == "done" and d1["mission"] == "water" and d1["met"] is True, d1)
            check("오늘 성공 · 성공 1일째", d1["line"] == "오늘도 해냈어요!" and d1["date"] == "성공 1일째", [d1["line"], d1["date"]])
            check("시간대별 모임 오늘 인증 로컬 반영", len(d1["checkins"]) == 1 and d1["checkins"][0][0] == "wake-650" and d1["checkins"][0][2] is True, d1["checkins"])
            page.wait_for_selector(".gift-card", timeout=3000)
            page.wait_for_timeout(1200)
            gift_sub = page.evaluate("() => document.querySelector('.gift-sub') && document.querySelector('.gift-sub').textContent.trim()")
            check("완료 직후 선물상자에 하고 싶은 일 한 줄", gift_sub == "🌅 조용히 커피 한 잔", gift_sub)
            shot(page, "07-gift.png")
            page.locator(".gift-ok").click()
            page.wait_for_timeout(400)
            page.wait_for_timeout(1200)
            shot(page, "08-today-done.png")

            # 서버 반영 확인 (--server-write 일 때만)
            if args.server_write:
                rows = sb("GET", "?select=id,group_key,nickname,created_at&group_key=eq.wake-650")
                check("모임 서버(Supabase) 오늘 인증 반영", len(rows) >= 1 and rows[0]["group_key"] == "wake-650", rows[:1])

            # ---------- 6. 미션 미리보기 ----------
            page.locator(".top-actions [data-action='openSettings']").click()
            page.wait_for_selector(".page-overlay")
            page.get_by_role("button", name="⏰ 기상 미션 미리보기 ›").click()
            page.wait_for_selector("#wakeHold")
            pk = page.evaluate("() => document.querySelector('.sheet .sheet-kicker').textContent")
            check("미리보기 1/2 표시", pk == "미리보기 · 기상 미션 1 / 2", pk)
            page.wait_for_timeout(500)
            box = page.locator("#wakeHold").bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.wait_for_timeout(3300)
            page.mouse.up()
            page.wait_for_selector("#wakePhoto", state="attached", timeout=2000)
            page.get_by_role("button", name="물 한 잔 마셨어요").click()
            page.wait_for_timeout(600)
            pv = page.evaluate("""() => {
              const h = TM.active();
              const team = JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}');
              return {toast: document.getElementById('toast').textContent, logs: Object.keys(h.logs).length,
                      checkins: (team.checkins || []).length, sheet: !!document.querySelector('.sheet')};
            }""")
            check("미리보기는 기록·인증을 남기지 않음", "미리보기" in pv["toast"] and pv["logs"] == 1 and pv["checkins"] == 1, pv)

            # ---------- 7. 시간대별 기상 모임 탭 ----------
            page.locator(".tab[data-view='group']").click()
            page.wait_for_selector(".team-row", timeout=6000)
            page.wait_for_timeout(900)
            g = page.evaluate("""() => ({
              chips: Array.from(document.querySelectorAll('.group-chips .group-chip')).map(c => c.textContent.trim()),
              on: document.querySelector('.group-chip.is-on') && document.querySelector('.group-chip.is-on').textContent.trim(),
              head: document.querySelector('.team-card .card-head h2').textContent.trim(),
              count: document.querySelector('.team-card .pill-note').textContent.trim(),
              me: document.querySelector('.team-me') && document.querySelector('.team-me').textContent.replace(/\\s+/g, ' ').trim(),
              ok: document.querySelector('.team-ok') && document.querySelector('.team-ok').textContent.trim(),
              rows: Array.from(document.querySelectorAll('.team-row')).map(r => [r.querySelector('.team-nick').textContent.trim(), r.querySelector('.team-sub').textContent.trim()]),
              sw: document.documentElement.scrollWidth,
              chipsSW: document.querySelector('.group-chips').scrollWidth,
              chipsCW: document.querySelector('.group-chips').clientWidth,
              offline: !!document.querySelector('.group-offline')
            })""")
            check("모임 탭 6:50 팀 ~ 6:00 팀", g["chips"] == TEAMS and g["on"] == "6:50 팀", g["chips"])
            check("팀 칩 6개가 360px 한 줄에 모두 보임", g["chipsSW"] <= g["chipsCW"], [g["chipsSW"], g["chipsCW"]])
            check("내 팀(6:50 팀) 기본 선택", g["head"] == "6:50 팀", g["head"])
            check("팀별 오늘 기상 인원 표시", g["count"] == f"오늘 {len(g['rows'])}명 기상" and len(g["rows"]) >= 1, [g["count"], g["rows"]])
            check("내 연속 일수 · 오늘 인증 ✓", "나의 기상 · 6:50 팀 · 연속 1일째" in (g["me"] or "") and g["ok"] == "오늘 인증 ✓", g["me"])
            check("내 인증 줄에 '나' 표시", len(g["rows"]) >= 1 and "나" in g["rows"][0][0] and "연속 1일째" in g["rows"][0][1], g["rows"][:1])
            check("모임 탭 가로 넘침 없음", g["sw"] <= 360, g["sw"])
            shot(page, "09-team.png")
            page.get_by_role("button", name="6:00 팀").click()
            page.wait_for_timeout(300)
            page.wait_for_function("() => { const e = document.querySelector('.team-list .empty'); return e && e.textContent.includes('아직 인증한'); }", timeout=6000)
            g2 = page.evaluate("""() => ({
              head: document.querySelector('.team-card .card-head h2').textContent.trim(),
              count: document.querySelector('.team-card .pill-note').textContent.trim(),
              empty: document.querySelector('.team-list .empty') && document.querySelector('.team-list .empty').textContent.trim(),
              cta: !!document.querySelector('.wake-cta')
            })""")
            check("다른 팀 둘러보기 (6:00 팀)", g2["head"] == "6:00 팀" and g2["count"] == "오늘 0명 기상" and "아직 인증한 사람이 없어요" in (g2["empty"] or "") and not g2["cta"], g2)
            page.get_by_role("button", name="6:50 팀").click()
            page.wait_for_selector(".team-row .cheer-like", timeout=6000)
            page.wait_for_timeout(400)
            before_cheer = page.evaluate("() => parseInt(document.querySelector('.team-row .cheer-like b').textContent, 10)")
            page.locator(".team-row .cheer-like").first.click()
            page.wait_for_timeout(300)
            after_cheer = page.evaluate("() => ({n: parseInt(document.querySelector('.team-row .cheer-like b').textContent, 10), on: document.querySelector('.team-row .cheer-like').classList.contains('is-on'), likes: Object.keys(JSON.parse(localStorage.getItem('tinyme.wakeTeams.v1') || '{}').likes || {}).length})")
            check("응원하기 누르면 +1", after_cheer["n"] == before_cheer + 1 and after_cheer["on"] is True and after_cheer["likes"] >= 1, [before_cheer, after_cheer])

            # ---------- 8. 5일 연속 성공 → 다음 시간대 제안 ----------
            page.locator(".tab[data-view='today']").click()
            page.wait_for_selector("#questCard")
            page.evaluate("""() => {
              const h = TM.active();
              const logs = h.logs;
              for (let i = 1; i <= 4; i++) {
                const k = TM.dkey(TM.addDays(TM.today(), -i));
                logs[k] = {status: 'done', met: true, minutes: 2, level: 1, at: Date.now()};
              }
              TM.updateHabit(h.id, {logs: logs, createdAt: TM.dkey(TM.addDays(TM.today(), -6))});
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard")
            sg = page.evaluate("""() => {
              const b = document.querySelector('.banner-up');
              return b ? {title: b.querySelector('.banner-title').textContent.trim(),
                          lines: Array.from(b.querySelectorAll('.banner-line')).map(x => x.textContent.trim()),
                          btns: Array.from(b.querySelectorAll('.banner-btns .btn')).map(x => x.textContent.trim()),
                          date: document.querySelector('.date-label').textContent.trim()} : null;
            }""")
            check("5일 연속 성공 제안 카드", bool(sg) and sg["title"] == "⏰ 5일 연속 성공!" and sg["lines"] == ["6:50 알람에 5일 연속 성공했어요.", "6:40 알람으로 10분 당겨 볼까요?"] and sg["btns"] == ["다음 시간대로 당기기", "조금 더 유지"], sg)
            shot(page, "10-suggestion.png")

            # 조금 더 유지
            page.get_by_role("button", name="조금 더 유지").click()
            page.wait_for_timeout(400)
            kept = page.evaluate("""() => { const h = TM.active(); return {banner: !!document.querySelector('.banner-up'), kept: h.wakeKept, level: h.currentLevel, toast: document.getElementById('toast').textContent}; }""")
            check("조금 더 유지 → 같은 단계 유지 + 다시 안 띄움", kept["banner"] is False and kept["level"] == 1 and kept["kept"] and kept["kept"]["level"] == 1, kept)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard")
            kept2 = page.evaluate("() => !!document.querySelector('.banner-up')")
            check("조금 더 유지 후 새로고침해도 안 띄움", kept2 is False)

            # 다시 5일 연속 → 다음 시간대로 당기기
            page.evaluate("""() => { const h = TM.active(); h.wakeKept = null; TM.save(); }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".banner-up")
            page.get_by_role("button", name="다음 시간대로 당기기").click()
            page.wait_for_timeout(800)
            lv2 = page.evaluate("""() => {
              const h = TM.active();
              return {level: h.currentLevel, kicker: document.querySelector('.tm-kicker').textContent.trim(),
                      ladderOn: document.querySelector('.ladder-labels span.on').textContent.trim(),
                      notes: Array.from(document.querySelectorAll('.wake-notes p')).map(p => p.textContent.trim()),
                      toast: document.getElementById('toast').textContent, banner: !!document.querySelector('.banner-up'),
                      hist: h.levelHistory, teamKey: TM.wakeTeamKey(h), bed: TM.wakeBedOf(h)};
            }""")
            check("다음 시간대로 당기기 → 2단계 6:40", lv2["level"] == 2 and lv2["kicker"] == "2단계 · 6:40 알람" and lv2["ladderOn"] == "6:40" and "6:40" in lv2["toast"], lv2)
            check("2단계 → 목표 취침 자동 23:40", lv2["bed"] == "23:40" and any("23:40" in n for n in lv2["notes"]), lv2["notes"])
            check("승급 이력 기록", len(lv2["hist"]) == 1 and lv2["hist"][0]["to"] == 2, lv2["hist"])
            shot(page, "11-level2.png")
            page.locator(".tab[data-view='group']").click()
            page.wait_for_selector(".team-card")
            page.wait_for_timeout(800)
            on_team = page.evaluate("() => ({on: document.querySelector('.group-chip.is-on').textContent.trim(), me: document.querySelector('.team-me') && document.querySelector('.team-me').textContent.replace(/\\s+/g, ' ').trim()})")
            check("승급 후 기본 팀이 6:40 팀으로", on_team["on"] == "6:40 팀" and "6:40 팀" in (on_team["me"] or ""), on_team)

            check("pageerror 0", len(errors) == 0, errors[:3])
        finally:
            try:
                browser.close()
            finally:
                removed = cleanup_wake_rows()

    ok_n = sum(1 for r in results if r["ok"])
    total = len(results)
    OUT.write_text(json.dumps({"version": VERSION, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "base": base,
                               "passed": ok_n, "total": total, "results": results,
                               "supabase_cleanup": removed}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{ok_n}/{total} 통과 · 결과 {OUT.relative_to(ROOT)} · QA 행 정리 {removed}")
    return 0 if ok_n == total else 1


if __name__ == "__main__":
    sys.exit(main())
