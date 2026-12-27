"""모임 탭 '상황 공유 & 댓글 피드백' QA — v20261218-31.

확인 항목 (390×844 · 360×780 + 오프라인 대체)
  1. 모임 탭 헤더·부제목·칩·상황 공유 textarea(최대 500자)·습관 표시 토글(기본 ON)
  2. 여러 줄 상황 글쓰기(줄바꿈 유지) · 내 습관명·성공 N일째 배지 · 토글 OFF 시 배지 없음
  3. 글자 수 표시 · 1자 입력 거부 · 글 카드 시간 표시
  4. 💬 피드백 펼치기/접기 · 댓글 목록 · 댓글 입력·남기기(실서버 저장) · Enter 전송 · 여러 줄 댓글
  5. 빈 댓글 거부 · 댓글 개수 갱신 · 접었다 펴도 댓글·입력 중 초안 유지
  6. 칩 필터 전환(운동: 기존 글 유지) 후 영어로 돌아와도 서버 저장 유지 · 새로고침 영속
  7. 390·360 가로 넘침 없음 · 댓글 펼친 상태 레이아웃
  8. 서버 차단 시 로컬 저장 대체(상황 글·댓글)와 안내 문구

사용: python3 qa/group_feedback.py --base http://127.0.0.1:8765 [--out qa/shots]
"""
import argparse
import json
import pathlib
import sys
import time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261219-41"

SEED = """() => {
  const d = window.TM.design('매일 아침 6시 영어 공부 1시간');
  const h = window.TM.addHabit(d);
  const now = new Date();
  const pad = n => String(n).padStart(2, '0');
  const key = dt => dt.getFullYear() + '-' + pad(dt.getMonth() + 1) + '-' + pad(dt.getDate());
  const ago = n => new Date(now.getFullYear(), now.getMonth(), now.getDate() - n);
  window.TM.updateHabit(h.id, { createdAt: key(ago(4)) });
  for (const n of [1, 2]) {
    window.TM.setLog(h.id, key(ago(n)), { status: 'done', met: true, minutes: h.levels[0].minutes || 2, level: 1 });
  }
  const live = window.TM.habit(h.id);
  return { id: live.id, title: live.title, successDays: window.TM.metrics(live).successDays };
}"""

LOADED = "() => { const g = document.querySelector('#view-group'); if (!g) return false; if (g.querySelector('.group-offline')) return true; if (g.querySelectorAll('.cheer-card').length > 0) return true; const e = g.querySelector('.group-card .empty'); return !!e && !/불러오는/.test(e.textContent); }"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8765")
    ap.add_argument("--out", default="qa/shots")
    args = ap.parse_args()

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip("/") + f"/?v={VERSION}"
    rows, fails = [], []

    def check(name, cond, extra=""):
        rows.append({"name": name, "ok": bool(cond), "extra": str(extra)})
        print(("PASS  " if cond else "FAIL  ") + name + (("  — " + str(extra)) if extra and not cond else ""))
        if not cond:
            fails.append(name)

    stamp = str(int(time.time()))[-6:]

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])

        for (w, h) in [(390, 844), (360, 780)]:
            tag = f"{w}x{h}"
            mark = f"{stamp}{w}"
            ctx = browser.new_context(
                viewport={"width": w, "height": h}, device_scale_factor=2,
                locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True,
            )
            page = ctx.new_page()
            page.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
            errs, perrs = [], []
            page.on("console", lambda m: errs.append({"type": m.type, "text": m.text}) if m.type == "error" else None)
            page.on("pageerror", lambda e: perrs.append(str(e)))
            page.route("**/functions/v1/habit-ai", lambda r: r.fulfill(
                status=503, content_type="application/json", body=json.dumps({"ok": False})))

            def shot(name):
                page.screenshot(path=str(out / f"group-feedback-{name}-{tag}.png"))

            def card_by(text):
                return page.locator(".cheer-card", has_text=text).first

            page.goto(base, wait_until="networkidle")
            info = page.evaluate(SEED)
            check(f"{tag}: 시드 습관 성공일수 2일", info["successDays"] == 2, info)
            title = info["title"]
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".today-card")
            page.click('.tab[data-view="group"]')
            page.wait_for_selector(".group-card", timeout=8000)
            page.wait_for_function(LOADED, timeout=12000)
            page.wait_for_timeout(300)
            shot("01-initial")

            # ---------- 기본 화면 ----------
            head = page.inner_text(".page-head")
            check(f"{tag}: 헤더·부제목 = 상황 공유·피드백 모임",
                  "이미 해내고 있는 사람들의 모임" in head and "내 상황을 나누고, 서로에게 피드백을 남겨요." in head, head)
            check(f"{tag}: 기본 칩 = 내 습관 '영어' · 칩 11종",
                  page.locator(".group-chip.is-on").inner_text().strip() == "영어" and page.locator(".group-chip").count() == 11)
            check(f"{tag}: 상황 공유는 여러 줄 textarea · maxlength 500 · 상황 남기기",
                  page.evaluate("() => document.querySelector('#groupInput').tagName") == "TEXTAREA" and
                  page.get_attribute("#groupInput", "maxlength") == "500" and
                  page.locator('[data-action="submitStory"]').inner_text().strip() == "상황 남기기")
            ph = page.get_attribute("#groupInput", "placeholder") or ""
            check(f"{tag}: textarea placeholder 안내", "요즘 잘 안 되는 점이나 오늘 시도한 작은 변화" in ph, ph)
            toggle_txt = page.inner_text(".habit-toggle")
            check(f"{tag}: 내 습관·성공일수 토글 기본 ON · 현재 습관 미리보기",
                  page.is_checked("#groupHabitToggle") and "내 습관·성공일수 함께 표시" in toggle_txt and
                  title in toggle_txt and "성공 2일째" in toggle_txt, toggle_txt)
            check(f"{tag}: 내 습관 안내에 습관명·성공 2일째",
                  title in page.inner_text(".group-me") and "성공 2일째" in page.inner_text(".group-me"),
                  page.inner_text(".group-me"))

            lay = page.evaluate("""() => {
              const doc = document.documentElement, card = document.querySelector('.group-card').getBoundingClientRect();
              const ta = document.querySelector('#groupInput').getBoundingClientRect();
              const btn = document.querySelector('[data-action="submitStory"]').getBoundingClientRect();
              const row = document.querySelector('.group-compose-foot').getBoundingClientRect();
              return { sw: doc.scrollWidth, cw: doc.clientWidth, cardL: card.left, cardR: card.right,
                       taL: ta.left, taR: ta.right, btnL: btn.left, btnR: btn.right, rowR: row.right };
            }""")
            check(f"{tag}: 상황 공유 영역 가로 넘침 없음",
                  lay["sw"] <= lay["cw"] + 1 and lay["taL"] >= lay["cardL"] - 1 and lay["taR"] <= lay["cardR"] + 1 and
                  lay["btnL"] >= lay["cardL"] - 1 and lay["btnR"] <= lay["cardR"] + 1, lay)

            # ---------- 여러 줄 상황 글 (습관 표시 ON) ----------
            msg_on = f"요즘 잘 안 돼요 [GF:{mark}:on]\n아침에 5분만 해보려고요.\n\n작은 변화부터 시작해요."
            page.fill("#groupInput", msg_on)
            check(f"{tag}: 글자 수 표시", page.inner_text("#groupCount").strip() == f"{len(msg_on)} / 500",
                  page.inner_text("#groupCount"))
            shot("02-compose")
            page.click('[data-action="submitStory"]')
            page.wait_for_timeout(1500)
            card_on = card_by(f"[GF:{mark}:on]")
            check(f"{tag}: 여러 줄 상황 남기기 → 목록에 실제 저장·표시", card_on.count() == 1, card_on.count())
            on_msg = card_on.locator(".cheer-msg").inner_text().strip()
            on_ws = card_on.locator(".cheer-msg").evaluate("el => getComputedStyle(el).whiteSpace")
            check(f"{tag}: 여러 줄 본문 줄바꿈 유지(pre-wrap)", on_msg == msg_on and on_ws == "pre-wrap", repr(on_msg[:120]) + " / " + on_ws)
            badge = card_on.locator(".cheer-badge").inner_text().strip() if card_on.locator(".cheer-badge").count() else ""
            check(f"{tag}: 글 상단 배지 = 습관명 · 성공 N일째",
                  badge == f"🌳 {title} · 성공 2일째" or (title in badge and "성공 2일째" in badge), badge)
            check(f"{tag}: 글 카드에 닉네임·작성 시간 표시",
                  len(card_on.locator(".cheer-nick").inner_text().strip()) >= 2 and
                  len(card_on.locator(".cheer-time").inner_text().strip()) >= 1,
                  card_on.locator(".cheer-head").inner_text())
            nick = page.evaluate("() => localStorage.getItem('tinyme.nick.v1') || ''")
            check(f"{tag}: 새 글에 내 닉네임 반영", card_on.locator(".cheer-nick").inner_text().strip() == nick, nick)
            check(f"{tag}: 등록 뒤 입력칸 비움 · 글자 수 초기화",
                  page.input_value("#groupInput") == "" and page.inner_text("#groupCount").strip() == "0 / 500")
            shot("03-story-posted")

            # ---------- 습관 표시 OFF 글 ----------
            page.uncheck("#groupHabitToggle")
            check(f"{tag}: 토글 OFF 가능", not page.is_checked("#groupHabitToggle"))
            msg_off = f"습관 표시 없이 남겨요 [GF:{mark}:off]\n편하게 한 줄 더."
            page.fill("#groupInput", msg_off)
            page.click('[data-action="submitStory"]')
            page.wait_for_timeout(1500)
            card_off = card_by(f"[GF:{mark}:off]")
            check(f"{tag}: 토글 OFF 글 저장·표시", card_off.count() == 1 and msg_off in card_off.locator(".cheer-msg").inner_text())
            check(f"{tag}: 토글 OFF 글에는 습관 배지 없음",
                  card_off.locator(".cheer-badge").count() == 0 and title not in card_off.inner_text(),
                  card_off.inner_text())
            check(f"{tag}: 등록 뒤에도 토글 OFF 상태 유지", not page.is_checked("#groupHabitToggle"))
            page.check("#groupHabitToggle")

            # ---------- 1자 입력 거부 ----------
            before_cards = page.locator(".cheer-card").count()
            page.fill("#groupInput", "가")
            page.click('[data-action="submitStory"]')
            page.wait_for_timeout(400)
            toast = page.inner_text("#toast")
            check(f"{tag}: 1자 상황 거부 · 안내 토스트 · 글 수 변화 없음",
                  "한두 문장" in toast and page.locator(".cheer-card").count() == before_cards, toast)
            page.fill("#groupInput", "")

            # ---------- 댓글 피드백 ----------
            card_on = card_by(f"[GF:{mark}:on]")
            check(f"{tag}: 💬 피드백 버튼(접힘) · 댓글 영역 없음",
                  card_on.locator(".cheer-feedback").count() == 1 and
                  card_on.locator(".cheer-feedback").get_attribute("aria-expanded") == "false" and
                  card_on.locator(".cheer-comments").count() == 0)
            card_on.locator(".cheer-feedback").click()
            page.wait_for_timeout(250)
            check(f"{tag}: 피드백 펼치면 댓글 입력창·남기기 버튼·빈 안내",
                  card_on.locator(".cheer-comments").count() == 1 and
                  card_on.locator(".comment-input").count() == 1 and
                  card_on.locator(".comment-submit").inner_text().strip() == "남기기" and
                  "아직 피드백이 없어요" in card_on.inner_text())
            check(f"{tag}: 댓글 입력창 maxlength 300 · placeholder",
                  card_on.locator(".comment-input").get_attribute("maxlength") == "300" and
                  len(card_on.locator(".comment-input").get_attribute("placeholder") or "") >= 4)

            # 빈 댓글 거부
            card_on.locator(".comment-submit").click()
            page.wait_for_timeout(250)
            check(f"{tag}: 빈 댓글 거부 · 안내 토스트",
                  "피드백을 적어 주세요" in page.inner_text("#toast") and card_on.locator(".comment-item").count() == 0,
                  page.inner_text("#toast"))

            # 댓글 1 (여러 줄)
            c1 = f"저도 그래요! [GF:{mark}:c1]\n같이 5분만 해도 좋아요."
            card_on.locator(".comment-input").fill(c1)
            card_on.locator(".comment-submit").click()
            page.wait_for_timeout(1500)
            card_on = card_by(f"[GF:{mark}:on]")
            c1_el = card_on.locator(".comment-item").first
            c1_txt = c1_el.locator(".comment-msg").inner_text().strip() if card_on.locator(".comment-item").count() else ""
            check(f"{tag}: 댓글 피드백 남기기 → 글 아래 목록에 저장·표시",
                  card_on.locator(".comment-item").count() == 1 and c1_txt == c1, repr(c1_txt[:120]))
            check(f"{tag}: 댓글 여러 줄 줄바꿈 유지",
                  card_on.locator(".comment-msg").first.evaluate("el => getComputedStyle(el).whiteSpace") == "pre-wrap")
            check(f"{tag}: 댓글에 닉네임·시간 표시",
                  c1_el.locator(".comment-nick").inner_text().strip() == nick and
                  len(c1_el.locator(".comment-time").inner_text().strip()) >= 1)
            check(f"{tag}: 💬 피드백 개수 1 · aria-expanded true",
                  card_on.locator(".cheer-feedback b").inner_text().strip() == "1" and
                  card_on.locator(".cheer-feedback").get_attribute("aria-expanded") == "true")
            shot("04-comments-open")

            # 댓글 2 (Enter 전송)
            c2 = f"두 번째 피드백 [GF:{mark}:c2]"
            card_on.locator(".comment-input").fill(c2)
            card_on.locator(".comment-input").press("Enter")
            page.wait_for_timeout(1500)
            card_on = card_by(f"[GF:{mark}:on]")
            items = card_on.locator(".comment-item")
            order_ok = items.count() == 2 and f"[GF:{mark}:c1]" in items.nth(0).inner_text() and f"[GF:{mark}:c2]" in items.nth(1).inner_text()
            check(f"{tag}: Enter로 두 번째 댓글 전송 · 시간순 2개 · 개수 2",
                  order_ok and card_on.locator(".cheer-feedback b").inner_text().strip() == "2",
                  items.all_inner_texts() if items.count() else "")

            # 접기/펴기 · 초안 유지
            card_on.locator(".cheer-feedback").click()
            page.wait_for_timeout(200)
            check(f"{tag}: 피드백 접기 → 댓글 영역 숨김 · aria-expanded false",
                  card_on.locator(".cheer-comments").count() == 0 and card_on.locator(".cheer-feedback").get_attribute("aria-expanded") == "false")
            card_on.locator(".cheer-feedback").click()
            page.wait_for_timeout(200)
            card_on.locator(".comment-input").fill("접었다 펴도 남는 초안")
            card_on.locator(".cheer-feedback").click()
            page.wait_for_timeout(200)
            card_on.locator(".cheer-feedback").click()
            page.wait_for_timeout(200)
            check(f"{tag}: 다시 펴면 댓글 2개 유지 · 입력 중 초안 유지",
                  card_on.locator(".comment-item").count() == 2 and
                  card_on.locator(".comment-input").input_value() == "접었다 펴도 남는 초안",
                  card_on.locator(".comment-input").input_value())
            card_on.locator(".comment-input").fill("")

            # 댓글 펼친 상태 레이아웃
            lay2 = page.evaluate("""() => {
              const doc = document.documentElement, card = document.querySelector('.group-card').getBoundingClientRect();
              const cw = document.querySelector('.comment-write').getBoundingClientRect();
              const ci = document.querySelector('.comment-input').getBoundingClientRect();
              const cb = document.querySelector('.comment-submit').getBoundingClientRect();
              const fb = document.querySelector('.cheer-feedback').getBoundingClientRect();
              return { sw: doc.scrollWidth, cwDoc: doc.clientWidth, cardL: card.left, cardR: card.right,
                       writeL: cw.left, writeR: cw.right, ciL: ci.left, cbR: cb.right, fbR: fb.right };
            }""")
            check(f"{tag}: 댓글 펼친 상태 가로 넘침·잘림 없음",
                  lay2["sw"] <= lay2["cwDoc"] + 1 and lay2["writeL"] >= lay2["cardL"] - 1 and
                  lay2["writeR"] <= lay2["cardR"] + 1 and lay2["cbR"] <= lay2["cardR"] + 1 and
                  lay2["fbR"] <= lay2["cardR"] + 1, lay2)
            shot("05-comments-layout")

            # ---------- 칩 필터: 운동 기존 글 유지 ----------
            page.locator(".group-chip", has_text="운동").click()
            page.wait_for_timeout(900)
            page.wait_for_function(LOADED, timeout=12000)
            ex = page.inner_text(".group-card")
            check(f"{tag}: 운동 칩 전환 · 기존 글 2건·실천 배지 유지",
                  page.locator(".group-chip.is-on").inner_text().strip() == "운동" and
                  "오늘도 운동열심히" in ex and "화이팅" in ex and "🌳 1일째 실천 중" in ex, ex[:220])
            page.locator(".group-chip", has_text="영어").click()
            page.wait_for_timeout(900)
            page.wait_for_function(LOADED, timeout=12000)
            card_on = card_by(f"[GF:{mark}:on]")
            check(f"{tag}: 영어로 돌아와도 서버 저장 글·피드백 개수 2 유지",
                  card_on.count() == 1 and card_on.locator(".cheer-feedback b").inner_text().strip() == "2",
                  card_on.locator(".cheer-feedback").inner_text() if card_on.count() else "")

            # ---------- 새로고침 영속 ----------
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".today-card")
            page.click('.tab[data-view="group"]')
            page.wait_for_selector(".group-card", timeout=8000)
            page.wait_for_function(LOADED, timeout=12000)
            page.wait_for_timeout(300)
            card_on = card_by(f"[GF:{mark}:on]")
            check(f"{tag}: 새로고침 뒤에도 상황 글·줄바꿈 유지",
                  card_on.count() == 1 and card_on.locator(".cheer-msg").inner_text().strip() == msg_on)
            card_on.locator(".cheer-feedback").click()
            page.wait_for_timeout(300)
            reloaded_comments = card_on.locator(".comment-msg").all_inner_texts()
            check(f"{tag}: 새로고침 뒤에도 댓글 피드백 2개 유지",
                  card_on.locator(".comment-item").count() == 2 and
                  any(f"[GF:{mark}:c1]" in t for t in reloaded_comments) and
                  any(f"[GF:{mark}:c2]" in t for t in reloaded_comments),
                  reloaded_comments)

            check(f"{tag}: 콘솔·페이지 에러 0건", not errs and not perrs, str((errs[:2], perrs[:2])))
            ctx.close()

        # ---------- 오프라인 대체 저장 ----------
        ctx2 = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            locale="ko-KR", timezone_id="Asia/Seoul", is_mobile=True, has_touch=True,
        )
        page2 = ctx2.new_page()
        page2.route("**/abacus.jasoncameron.dev/**", lambda r: r.abort())  # v20261227-63: 비공개 방문 통계 실제 카운터 보호
        page2.route("**/functions/v1/habit-ai", lambda r: r.fulfill(
            status=503, content_type="application/json", body=json.dumps({"ok": False})))
        page2.route("**/rest/v1/**", lambda r: r.abort())
        page2.goto(base, wait_until="domcontentloaded")
        info2 = page2.evaluate(SEED)
        page2.reload(wait_until="domcontentloaded")
        page2.wait_for_selector(".today-card")
        page2.click('.tab[data-view="group"]')
        page2.wait_for_selector(".group-card", timeout=8000)
        page2.wait_for_function("() => document.querySelector('#view-group .group-offline')", timeout=12000)
        check("offline: 서버 미연결 안내 표시",
              "이 기기에만 저장·표시" in page2.inner_text("#view-group .group-offline"))
        offl_msg = f"서버 없이 남긴 이야기 [GF:{stamp}:offline]\n기기에 저장돼요."
        page2.fill("#groupInput", offl_msg)
        page2.click('[data-action="submitStory"]')
        page2.wait_for_timeout(900)
        c_offl = page2.locator(".cheer-card", has_text=f"[GF:{stamp}:offline]").first
        check("offline: 상황 글 로컬 저장·표시 · 안내 유지",
              c_offl.count() == 1 and c_offl.locator(".cheer-msg").inner_text().strip() == offl_msg and
              page2.locator(".group-offline").count() == 1)
        c_offl.locator(".cheer-feedback").click()
        page2.wait_for_timeout(200)
        c_offl.locator(".comment-input").fill("오프라인 피드백이에요.")
        c_offl.locator(".comment-submit").click()
        page2.wait_for_timeout(500)
        c_offl = page2.locator(".cheer-card", has_text=f"[GF:{stamp}:offline]").first
        check("offline: 댓글 피드백 로컬 저장·표시",
              c_offl.locator(".comment-item").count() == 1 and "오프라인 피드백이에요." in c_offl.locator(".comment-item").inner_text(),
              c_offl.locator(".comment-list").inner_text() if c_offl.locator(".comment-list").count() else "")
        page2.reload(wait_until="domcontentloaded")
        page2.wait_for_selector(".today-card")
        page2.click('.tab[data-view="group"]')
        page2.wait_for_selector(".group-card", timeout=8000)
        page2.wait_for_function("() => document.querySelector('#view-group .group-offline')", timeout=12000)
        c_offl = page2.locator(".cheer-card", has_text=f"[GF:{stamp}:offline]").first
        check("offline: 새로고침 뒤에도 로컬 글 유지",
              c_offl.count() == 1 and c_offl.locator(".cheer-msg").inner_text().strip() == offl_msg)
        c_offl.locator(".cheer-feedback").click()
        page2.wait_for_timeout(200)
        check("offline: 새로고침 뒤에도 로컬 댓글 유지",
              c_offl.locator(".comment-item").count() == 1 and "오프라인 피드백이에요." in c_offl.locator(".comment-item").inner_text(),
              c_offl.locator(".comment-list").inner_text() if c_offl.locator(".comment-list").count() else "")
        ctx2.close()
        browser.close()

    (ROOT / "qa" / "group-feedback.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for r in rows if r["ok"])
    print(f"\n{ok}/{len(rows)} checks passed")
    print("FAILS:", fails if fails else "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
