r"""아침나무 v20261228-64 QA (360×780 · 390×844) —
① 보상 사진 찍기 라이브 카메라 뷰 — '찰칵' 아래 '카메라 닫기' 링크/버튼 완전 삭제(.wake-cam-close 0 · data-action=wakeCamClose 0 · '카메라 닫기' 문구 0)
   · 찰칵 버튼·캡션 한 줄·오른쪽 위 ✕ 1개는 유지
② 카메라 종료 유지 — 라이브 카메라에서 ✕ 닫기 → track.stop() 호출·track readyState=ended·시트 닫힘
   · 배경(scrim) 탭 → track.stop() 호출·ended·시트 닫힘
   · 찰칵 촬영 완료 → track.stop() 호출·ended·미리보기 전환
   · 390×844에서도 라이브 카메라 뷰 '카메라 닫기' 0 · ✕ 닫기 시 stop 호출
③ v63 회귀 — 2/3 하단 다음 · 3/3 예시 × 삭제(부활 방지) · 3열 롱테이블(끝 커피잔 1개) · 비공개 방문자 통계(설정→3712→시트) · 시트 정리 · 앨범 링크 0 · capture=environment 폴백
   · 모든 QA 공통: abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 처리(실제 카운터 절대 안 올림)

실행: LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 qa/wake_v63.py [--base URL] [--local]
"""
import argparse
import copy
import datetime
import functools
import json
import pathlib
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION = "20261228-64"
SHOTS = ROOT / "qa" / "shots" / "wake64"
OUT = ROOT / "qa" / "wake_v64.json"
KST = datetime.timezone(datetime.timedelta(hours=9))
ENV_DEFAULT = ["11시 50분 전에 자기", "주말에도 비슷하게 일어나기", "핸드폰 멀리 두기"]


def dt(h, m, s=0):
    return datetime.datetime(2026, 12, 27, h, m, s, tzinfo=KST)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_local():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


def feed_rows(today="2026-12-27"):
    """QA 모의 피드 — 실제 Supabase에는 쓰지 않고 route 로만 응답합니다."""
    return [
        {"id": 501, "group_key": "wake-650", "nickname": "룩말", "message": "기상 인증 · 06:47 · 커피 한 잔", "cheers": 2, "days": 3, "streak": 3,
         "created_at": today + "T06:47:12+09:00",
         "habit_group_comments": [{"id": 9101, "nickname": "성실한 산들바람 21", "message": "좋은 아침이에요!", "created_at": today + "T06:49:00+09:00"}]},
        {"id": 502, "group_key": "wake-650", "nickname": "성실한 산들바람 21", "message": "기상 인증 · 06:44 · 따뜻한 유자차", "cheers": 3, "days": 1, "streak": 1,
         "created_at": today + "T06:44:30+09:00", "habit_group_comments": []},
    ]


def many_rows(n, today="2026-12-27"):
    rows = []
    for i in range(n):
        rows.append({"id": 600 + i, "group_key": "wake-650", "nickname": "손님%d" % (i + 1),
                     "message": "기상 인증 · 06:%02d · 따뜻한 차" % (56 - i), "cheers": 0, "days": i + 1, "streak": i,
                     "created_at": today + "T06:%02d:10+09:00" % (56 - i), "habit_group_comments": []})
    return rows


class MockAPI:
    """habit_group_cheers · habit_group_comments 모의 서버 (GET/PATCH/POST 만 응답, 실제 DB 쓰기 없음)."""

    def __init__(self, rows=None, fail=False):
        self.rows = copy.deepcopy(rows or [])
        self.fail = fail
        self.patches = []
        self.comments_posts = []
        self.cheer_posts = []
        self.next_id = 700
        self.next_cid = 9000

    def handle_cheers(self, route):
        req = route.request
        if self.fail:
            route.abort()
            return
        if req.method == "GET":
            route.fulfill(status=200, content_type="application/json", body=json.dumps(self.rows, ensure_ascii=False))
        elif req.method == "PATCH":
            body = json.loads(req.post_data or "{}")
            self.patches.append({"url": req.url, "body": body})
            route.fulfill(status=200, content_type="application/json", body="")
        elif req.method == "POST":
            body = json.loads(req.post_data or "{}")
            self.cheer_posts.append(body)
            self.next_id += 1
            rec = dict(body)
            rec["id"] = self.next_id
            rec["created_at"] = "2026-12-27T06:48:40+09:00"
            rec["habit_group_comments"] = []
            self.rows.insert(0, rec)
            route.fulfill(status=201, content_type="application/json", body=json.dumps([rec], ensure_ascii=False))
        else:
            route.abort()

    def handle_comments(self, route):
        req = route.request
        if self.fail:
            route.abort()
            return
        if req.method == "POST":
            body = json.loads(req.post_data or "{}")
            self.comments_posts.append(body)
            self.next_cid += 1
            rec = {"id": self.next_cid, "post_id": body.get("post_id"), "nickname": body.get("nickname"),
                   "message": body.get("message"), "created_at": "2026-12-27T06:50:00+09:00"}
            for r in self.rows:
                if str(r.get("id")) == str(body.get("post_id")):
                    r.setdefault("habit_group_comments", []).append(
                        {"id": rec["id"], "nickname": rec["nickname"], "message": rec["message"], "created_at": rec["created_at"]})
            route.fulfill(status=201, content_type="application/json", body=json.dumps([rec], ensure_ascii=False))
        else:
            route.fulfill(status=200, content_type="application/json", body="[]")


class MockAbacus:
    """abacus.jasoncameron.dev 모의 응답 — 실제 카운터로 절대 나가지 않게 route 로 가로채 로컬에서만 응답한다.
       hit 는 기록만 하고 값을 올리지 않아 숫자를 결정적으로 검증한다."""

    def __init__(self, values=None):
        self.values = {"visitors-total": 1234, "visitors-20261227": 56, "app-installs-total": 7}
        if values:
            self.values.update(values)
        self.hits = []
        self.gets = []
        self.creates = []
        self.other = []

    def handle(self, route):
        p = urlparse(route.request.url)
        parts = [unquote(x) for x in p.path.strip("/").split("/")]
        ns = parts[1] if len(parts) > 1 else ""
        key = parts[2] if len(parts) > 2 else ""
        if parts and parts[0] == "hit":
            self.hits.append({"ns": ns, "key": key})
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values.get(key, 1)}))
        elif parts and parts[0] == "get":
            self.gets.append({"ns": ns, "key": key})
            if key in self.values:
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": self.values[key]}))
            else:
                route.fulfill(status=404, content_type="application/json", body='{"error":"not found"}')
        elif parts and parts[0] == "create":
            self.creates.append({"ns": ns, "key": key})
            route.fulfill(status=200, content_type="application/json", body='{"value":0}')
        else:
            self.other.append(route.request.url)
            route.abort()

    def hit_keys(self):
        return [h["key"] for h in self.hits]


TODAY_JS = r"""() => {
  const q = document.getElementById('questCard'), tabs = document.getElementById('tabbar');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width) }; };
  const cap = q.querySelector('.today-env-cap');
  const items = Array.from(q.querySelectorAll('.today-env-cap .tec-item'));
  const cells = Array.from(q.querySelectorAll('.wc-cell'));
  const doneCells = cells.filter(c => c.classList.contains('is-done'));
  return {
    cardTxt: q.textContent.replace(/\s+/g, ' ').trim(),
    cap: cap ? { dir: getComputedStyle(cap).flexDirection, align: getComputedStyle(cap).alignItems, rect: rec(cap), text: cap.textContent.replace(/\s+/g, ' ').trim() } : null,
    capItems: items.map(b => ({ t: b.textContent.trim(), on: b.classList.contains('is-on'), pressed: b.getAttribute('aria-pressed'), h: rec(b).h })),
    sep: Array.from(q.querySelectorAll('.today-env-cap .tec-sep')).map(s => getComputedStyle(s).display),
    links: q.querySelectorAll('.quest-link').length,
    cells: cells.length, done: doneCells.length,
    groups: Array.from(q.querySelectorAll('.wc-grp')).map(g => ({ cells: g.children.length, cols: parseInt(g.dataset.cols, 10), done: g.querySelectorAll('.is-done').length })),
    labels: Array.from(q.querySelectorAll('.wc-labels span')).map(s => ({ t: s.textContent.trim(), now: s.classList.contains('is-now') })),
    rp: q.querySelector('.record-panel') && q.querySelector('.record-panel').textContent.replace(/\s+/g, ' ').trim(),
    rpLinks: q.querySelectorAll('.rp-link, [data-action="openHabitRecordSheet"]').length,
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    cardBottom: Math.round(q.getBoundingClientRect().bottom), tabsTop: Math.round(tabs.getBoundingClientRect().top),
    btnTexts: Array.from(q.querySelectorAll('.actions .btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim())
  };
}"""

STEP2_JS = r"""() => {
  const ob = document.getElementById('overlayRoot');
  const o = ob.querySelector('.ob');
  if (!o) return null;
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width) }; };
  const steps = ob.querySelector('.ob-steps');
  const topNext = steps ? steps.querySelector('[data-action="obNext"], .ob-step-btn.is-next') : null;
  const topButtons = steps ? Array.from(steps.querySelectorAll('button')).map(b => ({ txt: b.textContent.trim(), hidden: b.hidden, action: b.getAttribute('data-action'), rect: rec(b) })) : [];
  const bottom = o.querySelector('.ob-actions [data-action="obNext"]');
  const lead = o.querySelector('.lead');
  const cards = Array.from(o.querySelectorAll('.t3-card, .rule2, .road66')).map(c => rec(c));
  const lastCardBottom = cards.length ? Math.max.apply(null, cards.map(c => c.bottom)) : null;
  const bs = bottom ? getComputedStyle(bottom) : null;
  // 1/3 primary button reference — hidden here, so just compare class list.
  return {
    stepMeta: ob.querySelector('.ob-step-meta') && ob.querySelector('.ob-step-meta').textContent.replace(/\s+/g, ' ').trim(),
    topNext: !!topNext, topNextHidden: topNext ? topNext.hidden : null,
    topButtons: topButtons,
    bottom: bottom ? { txt: bottom.textContent.trim(), cls: bottom.className, bg: bs.backgroundColor, color: bs.color, rect: rec(bottom), radius: bs.borderRadius, fontSize: bs.fontSize, fontWeight: bs.fontWeight } : null,
    lead: lead && lead.textContent.trim(),
    ladderSteps: o.querySelectorAll('.rule5-step').length,
    road66: !!o.querySelector('.road66'),
    cards: cards, lastCardBottom: lastCardBottom,
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth,
    stepsText: steps ? steps.textContent.replace(/\s+/g, ' ').trim() : '',
    hasGoalInput: !!o.querySelector('#obGoal'), saveBtn: !!o.querySelector('[data-action="obSave"]'),
    h1: o.querySelector('h1') && o.querySelector('h1').textContent.trim()
  };
}"""

ENV3_JS = r"""() => {
  const o = document.querySelector('.ob-step3');
  if (!o) return null;
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  const ex = Array.from(o.querySelectorAll('.env-ex-item'));
  const cu = Array.from(o.querySelectorAll('.env-custom-list .env-item'));
  const delInfo = b => b ? { txt: b.textContent.trim(), tag: b.tagName, cls: b.className, aria: b.getAttribute('aria-label'), action: b.getAttribute('data-action'), idx: b.getAttribute('data-idx'), rect: rec(b), font: getComputedStyle(b).fontSize, color: getComputedStyle(b).color, bg: getComputedStyle(b).backgroundColor, border: getComputedStyle(b).borderStyle } : null;
  return {
    h1: o.querySelector('.ob-h1-one') && o.querySelector('.ob-h1-one').textContent.trim(),
    ex: ex.map(r => { const i = r.querySelector('input[type=text]'); const cb = r.querySelector('input[type=checkbox]'); return { id: i && i.id, val: i && i.value, ph: i && i.placeholder, cbId: cb && cb.id, checked: cb && cb.checked, on: r.classList.contains('is-on'), rect: rec(r), hasIcon: !!r.querySelector('.env-edit-ic'), aria: i && i.getAttribute('aria-label'), del: delInfo(r.querySelector('.env-del')), input: rec(i) }; }),
    cu: cu.map(r => { const i = r.querySelector('input[type=text]'); const cb = r.querySelector('input[type=checkbox]'); return { id: i && i.id, val: i && i.value, ph: i && i.placeholder, checked: cb && cb.checked, on: r.classList.contains('is-on'), hasDel: !!r.querySelector('.env-del'), del: delInfo(r.querySelector('.env-del')), rect: rec(r) }; }),
    add: o.querySelector('.env-add') && o.querySelector('.env-add').textContent.trim(),
    exLabel: !!o.querySelector('.env-ex-label'),
    exList: !!o.querySelector('.env-ex-list'),
    icons: o.querySelectorAll('.env-edit-ic').length,
    pencil: o.textContent.indexOf('✎') >= 0,
    saveTxt: o.querySelector('[data-action="obSave"]') && o.querySelector('[data-action="obSave"]').textContent.trim(),
    docH: document.documentElement.scrollHeight, innerH: innerHeight, sw: document.documentElement.scrollWidth
  };
}"""

TEAM_JS = r"""() => {
  const g = document.getElementById('view-group');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  const cs = (el, p) => el ? getComputedStyle(el)[p] : null;
  const table = g.querySelector('.tbl-table');
  const grid = g.querySelector('.tbl-grid');
  const seats = Array.from(g.querySelectorAll('.tbl-seat'));
  const txt = g.textContent.replace(/\s+/g, ' ').trim();
  return {
    title: g.querySelector('.tbl-title') && g.querySelector('.tbl-title').textContent.replace(/\s+/g, ' ').trim(),
    sub: g.querySelector('.tbl-sub') && g.querySelector('.tbl-sub').textContent.replace(/\s+/g, ' ').trim(),
    count: g.querySelector('.tbl-count') && g.querySelector('.tbl-count').textContent.replace(/\s+/g, ' ').trim(),
    nickBtns: g.querySelectorAll('[data-action="openNickEdit"]').length,
    moreBtn: g.querySelectorAll('.tbl-more, [data-action="toggleTeamMore"]').length,
    hasOldMoreTxt: txt.includes('이전 테이블') || txt.includes('더 보기'),
    tableRect: rec(table), gridRect: rec(grid),
    gridCols: grid ? getComputedStyle(grid).gridTemplateColumns : null,
    tableMinH: cs(table, 'minHeight'),
    tableBg: (cs(table, 'backgroundImage') || ''),
    tableBgSize: cs(table, 'backgroundSize'),
    tableBgRepeat: cs(table, 'backgroundRepeat'),
    beforeH: table ? getComputedStyle(table, '::before').height : null,
    afterShadow: table ? getComputedStyle(table, '::after').boxShadow : null,
    seats: seats.map(s => {
      const p = s.querySelector('.tbl-pola');
      return {
        cls: s.className, id: s.getAttribute('data-id'), aria: s.getAttribute('aria-label'), rect: rec(s),
        isSeated: s.classList.contains('is-seated'), isMine: s.classList.contains('is-mine'), isEmpty: s.classList.contains('is-empty'),
        pola: rec(p), spot: rec(s.querySelector('.tbl-spot')), cup: !!s.querySelector('.tbl-cup-svg'),
        hasPhoto: !!s.querySelector('.tbl-shot .cafe-photo'), hasIllus: !!s.querySelector('.tbl-shot .tbl-illus svg'),
        cap: s.querySelector('.tbl-cap') && s.querySelector('.tbl-cap').textContent.replace(/\s+/g, ' ').trim(),
        nick: s.querySelector('.tbl-nick') && s.querySelector('.tbl-nick').textContent.trim(),
        time: s.querySelector('.tbl-time') && s.querySelector('.tbl-time').textContent.replace(/\s+/g, ' ').trim(),
        me: s.querySelector('.tbl-me') && s.querySelector('.tbl-me').textContent.trim(),
        cheer: s.querySelector('.tbl-cheer') && s.querySelector('.tbl-cheer').textContent.replace(/\s+/g, ' ').trim(),
        cheerAria: s.querySelector('.tbl-cheer') && s.querySelector('.tbl-cheer').getAttribute('aria-label'),
        cheerCount: s.querySelectorAll('.tbl-cheer').length,
        nickFs: s.querySelector('.tbl-nick') ? cs(s.querySelector('.tbl-nick'), 'fontSize') : null,
        timeFs: s.querySelector('.tbl-time') ? cs(s.querySelector('.tbl-time'), 'fontSize') : null,
        cheerFs: s.querySelector('.tbl-cheer') ? cs(s.querySelector('.tbl-cheer'), 'fontSize') : null
      };
    }),
    seated: seats.filter(s => s.classList.contains('is-seated')).length,
    empties: seats.filter(s => s.classList.contains('is-empty')).length,
    toast: document.getElementById('toast') && document.getElementById('toast').textContent.trim(),
    toastOn: !!(document.getElementById('toast') && document.getElementById('toast').classList.contains('is-on')),
    docH: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth,
    tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top),
    viewH: innerHeight
  };
}"""

MODAL_JS = r"""() => {
  const s = document.querySelector('.sheet');
  if (!s) return null;
  const m = s.querySelector('.cafe-modal');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
  return {
    hasModal: !!m, txt: m ? m.textContent.replace(/\s+/g, ' ').trim() : '',
    reactsRow: !!s.querySelector('.cm-reacts, .cafe-reacts'),
    reactButtons: s.querySelectorAll('.cafe-react, [data-action="reactTeam"]').length,
    says: Array.from(s.querySelectorAll('.cm-says .cafe-say-item')).map(p => p.textContent.replace(/\s+/g, ' ').trim()),
    input: (() => { const i = s.querySelector('.cm-say .cafe-say-input'); return i ? { id: i.id, ph: i.placeholder, val: i.value } : null; })(),
    send: s.querySelector('.cm-say .cafe-say-btn') && s.querySelector('.cm-say .cafe-say-btn').textContent.trim(),
    sheetH: Math.round(s.getBoundingClientRect().height),
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight
  };
}"""

STATS_JS = r"""() => {
  const sh = document.querySelector('.sheet');
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height), w: Math.round(b.width) }; };
  const passInput = document.getElementById('statsPassInput');
  const rows = Array.from(document.querySelectorAll('.stat-list li')).map(li => ({ k: li.querySelector('span') && li.querySelector('span').textContent.trim(), v: li.querySelector('b') && li.querySelector('b').textContent.trim() }));
  const ex = document.getElementById('stExclude');
  const exState = document.getElementById('stExcludeState');
  return {
    sheet: !!sh,
    txt: sh ? sh.textContent.replace(/\s+/g, ' ').trim() : '',
    h3: sh && sh.querySelector('h3') ? sh.querySelector('h3').textContent.trim() : null,
    kicker: sh && sh.querySelector('.sheet-kicker') ? sh.querySelector('.sheet-kicker').textContent.trim() : null,
    passInput: passInput ? { type: passInput.type, inputmode: passInput.getAttribute('inputmode'), maxlength: passInput.maxLength, focused: document.activeElement === passInput, rect: rec(passInput) } : null,
    passErrHidden: (() => { const e = document.getElementById('statsPassError'); return e ? e.hidden : null; })(),
    passErrTxt: (() => { const e = document.getElementById('statsPassError'); return e ? e.textContent.trim() : null; })(),
    confirmBtn: sh && sh.querySelector('[data-action="submitStatsPass"]') ? sh.querySelector('[data-action="submitStatsPass"]').textContent.trim() : null,
    rows: rows,
    today: document.getElementById('stToday') && document.getElementById('stToday').textContent,
    total: document.getElementById('stTotal') && document.getElementById('stTotal').textContent,
    install: document.getElementById('stInstall') && document.getElementById('stInstall').textContent,
    excludeToggle: ex ? { checked: ex.checked, aria: ex.getAttribute('aria-label'), rect: rec(ex.closest('.switch')) } : null,
    excludeState: exState ? { hidden: exState.hidden, txt: exState.textContent.trim() } : null,
    refreshBtn: sh && sh.querySelector('[data-action="refreshVisitorStats"]') ? sh.querySelector('[data-action="refreshVisitorStats"]').textContent.trim() : null,
    closeBtns: sh ? sh.querySelectorAll('[data-action="closeSheet"]').length : 0,
    sheetH: sh ? Math.round(sh.getBoundingClientRect().height) : null,
    sw: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight
  };
}"""

SETTINGS_JS = r"""() => {
  const o = document.getElementById('overlayRoot');
  const ov = o.querySelector('.page-overlay');
  if (!ov) return null;
  const b = ov.querySelector('[data-action="openVisitorStats"]');
  const sections = Array.from(ov.querySelectorAll('.set-section'));
  const lastSec = sections[sections.length - 1];
  const all = Array.from(ov.querySelectorAll('button')).map(x => ({ action: x.getAttribute('data-action'), txt: x.textContent.replace(/\s+/g, ' ').trim() }));
  const r = b ? b.getBoundingClientRect() : null;
  return {
    txt: ov.textContent.replace(/\s+/g, ' ').trim(),
    statsBtn: b ? { txt: b.textContent.replace(/\s+/g, ' ').trim(), aria: b.getAttribute('aria-label'), rect: r ? { top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) } : null, inLast: lastSec ? lastSec.contains(b) : false, isLastButton: (() => { const btns = Array.from(ov.querySelectorAll('button')); return btns[btns.length - 1] === b; })() } : null,
    nickBtn: ov.querySelectorAll('[data-action="openNickEdit"]').length,
    buttons: all,
    sw: document.documentElement.scrollWidth,
    docH: document.documentElement.scrollHeight
  };
}"""


WAKESHEET_JS = r"""() => {
  const s = document.querySelector('.sheet'); if (!s) return null;
  const rec = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height) }; };
  const txt = s.textContent.replace(/\s+/g, ' ').trim();
  const labels = Array.from(s.querySelectorAll('label.sheet-link, label.btn'));
  return {
    txt: txt, h3: s.querySelector('h3') && s.querySelector('h3').textContent.trim(),
    kicker: s.querySelector('.sheet-kicker') && s.querySelector('.sheet-kicker').textContent.trim(),
    reward: s.querySelector('.wake-reward') && s.querySelector('.wake-reward').textContent.trim(),
    hasAlbum: !!s.querySelector('.wake-album, #wakeCaptureAlbum'),
    albumTxt: txt.includes('앨범') || txt.includes('파일에서 선택'),
    shotBtn: s.querySelector('.wake-shot') ? { tag: s.querySelector('.wake-shot').tagName, txt: s.querySelector('.wake-shot').textContent.replace(/\s+/g, ' ').trim(), action: s.querySelector('.wake-shot').getAttribute('data-action') } : null,
    fileInputs: Array.from(s.querySelectorAll('input[type=file]')).map(i => ({ id: i.id, capture: i.getAttribute('capture'), accept: i.getAttribute('accept'), inLabel: !!i.closest('label') })),
    retake: s.querySelector('.wake-retake') ? { tag: s.querySelector('.wake-retake').tagName, txt: s.querySelector('.wake-retake').textContent.trim(), inputId: (s.querySelector('.wake-retake input[type=file]') || {}).id, capture: (s.querySelector('.wake-retake input[type=file]') || {}).getAttribute ? s.querySelector('.wake-retake input[type=file]').getAttribute('capture') : null } : null,
    fallbackHint: s.querySelector('.wake-cam-hint') && s.querySelector('.wake-cam-hint').textContent.trim(),
    offMsg: s.querySelector('.wake-win.is-off') && s.querySelector('.wake-win.is-off').textContent.trim(),
    cam: !!s.querySelector('#wakeCamVideo'), camSnap: s.querySelector('.wake-cam-snap') && s.querySelector('.wake-cam-snap').textContent.replace(/\s+/g, ' ').trim(),
    prevImg: !!s.querySelector('.wake-prev img'),
    lockedBtn: s.querySelector('.wake-shot-locked') && s.querySelector('.wake-shot-locked').textContent.replace(/\s+/g, ' ').trim(),
    practiceLink: s.querySelector('.wake-practice-link') && s.querySelector('.wake-practice-link').textContent.trim(),
    practiceLine: s.querySelector('.wake-practice-line') && s.querySelector('.wake-practice-line').textContent.trim(),
    sheetLinks: Array.from(s.querySelectorAll('.sheet-link')).map(b => b.textContent.replace(/\s+/g, ' ').trim()),
    closeBtns: s.querySelectorAll('.sheet-close').length,
    sheetH: Math.round(s.getBoundingClientRect().height), sw: document.documentElement.scrollWidth
  };
}"""


CAM_INIT = r"""
(() => {
  window.__qaCam = { calls: 0, stops: 0, streams: [] };
  const md = navigator.mediaDevices;
  if (!md || typeof md.getUserMedia !== 'function') return;
  const orig = md.getUserMedia.bind(md);
  md.getUserMedia = function (c) {
    window.__qaCam.calls++;
    return orig(c).then(function (s) {
      s.getTracks().forEach(function (t) {
        const os = t.stop.bind(t);
        t.stop = function () { window.__qaCam.stops++; try { s.__qaStopped = true; } catch (e) {} return os(); };
      });
      window.__qaCam.streams.push(s);
      window.__qaCam.last = s;
      return s;
    });
  };
})();
"""

CAM_JS = r"""() => {
  const s = document.querySelector('.sheet');
  const q = window.__qaCam || {};
  const last = q.last || null;
  const tracks = last ? last.getTracks().map(t => t.readyState) : [];
  const v = document.getElementById('wakeCamVideo');
  const sr = s ? s.getBoundingClientRect() : null;
  const snap = s ? s.querySelector('.wake-cam-snap') : null;
  const nr = snap ? snap.getBoundingClientRect() : null;
  return {
    sheet: !!s,
    h3: s && s.querySelector('h3') ? s.querySelector('h3').textContent.trim() : null,
    txt: s ? s.textContent.replace(/\s+/g, ' ').trim() : null,
    closeBtns: s ? s.querySelectorAll('.sheet-close').length : 0,
    camCloseEls: s ? s.querySelectorAll('.wake-cam-close, [data-action="wakeCamClose"]').length : 0,
    hasCamCloseTxt: s ? s.textContent.indexOf('카메라 닫기') >= 0 : false,
    sheetLinks: s ? Array.from(s.querySelectorAll('.sheet-link')).map(b => b.textContent.replace(/\s+/g, ' ').trim()) : [],
    snapTxt: snap ? snap.textContent.replace(/\s+/g, ' ').trim() : null,
    snapRect: nr ? { left: Math.round(nr.left), right: Math.round(nr.right), top: Math.round(nr.top), bottom: Math.round(nr.bottom), w: Math.round(nr.width), h: Math.round(nr.height) } : null,
    cam: !!v, videoW: v ? v.videoWidth : 0, videoH: v ? v.videoHeight : 0,
    note: s && s.querySelector('.wake-shot-note') ? s.querySelector('.wake-shot-note').textContent.trim() : null,
    calls: q.calls || 0, stops: q.stops || 0, tracks: tracks,
    sw: document.documentElement.scrollWidth, vw: window.innerWidth, vh: window.innerHeight,
    sheetH: sr ? Math.round(sr.height) : 0,
    prevImg: !!(s && s.querySelector('.wake-prev img'))
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://jisun0914-dotcom.github.io/tiny-me/")
    ap.add_argument("--local", action="store_true", help="로컬 tinyme 폴더를 HTTP로 띄워 검증")
    ap.add_argument("--run-id", default="", help="선택: 스크린샷 폴더 접미사")
    args = ap.parse_args()
    srv = None
    base_root = args.base
    if args.local:
        srv, base_root = start_local()
    base = base_root.rstrip("/") + "/?v=" + VERSION
    SHOTS.mkdir(parents=True, exist_ok=True)
    results = []
    js_errors = []
    net_notes = []

    def check(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
        print(("PASS " if ok else "FAIL ") + name + ((" · " + str(detail)[:220]) if detail != "" and not ok else ""))

    def shot(page, name, full=False):
        try:
            page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-on'); }")
        except Exception:
            pass
        page.wait_for_timeout(320)
        page.screenshot(path=str(SHOTS / name), full_page=full)

    def new_ctx(browser, clock, vw=360, vh=780, api=None, tag="", abacus=None, ua=None, init_script=None, goto=True):
        kw = dict(viewport={"width": vw, "height": vh}, device_scale_factor=1, has_touch=True, is_mobile=True,
                  locale="ko-KR", timezone_id="Asia/Seoul")
        if ua:
            kw["user_agent"] = ua
        ctx = browser.new_context(**kw)
        if init_script:
            ctx.add_init_script(init_script)
        page = ctx.new_page()
        page.on("pageerror", lambda e: js_errors.append(tag + str(e)))
        page.on("console", lambda m: (net_notes.append(tag + m.text) if "Failed to load resource" in m.text else js_errors.append(tag + "console:" + m.text)) if m.type == "error" else None)
        page.route("**/functions/v1/habit-ai*", lambda r: r.abort())
        if api is None:
            api = MockAPI([], fail=False)
        page.route("**/rest/v1/habit_group_cheers*", api.handle_cheers)
        page.route("**/rest/v1/habit_group_comments*", api.handle_comments)
        if abacus is None:
            abacus = MockAbacus()
        # 모든 abacus.jasoncameron.dev 요청은 로컬 모의 응답으로만 — 실제 카운터로 절대 나가지 않음
        page.route("**/abacus.jasoncameron.dev/**", abacus.handle)
        if clock is not None:
            page.clock.install(time=clock)
        if goto:
            page.goto(base, wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob", timeout=9000)
            page.wait_for_timeout(220)
        return ctx, page, api, abacus

    def onboard_start(page):
        page.locator(".ob .btn-game").click()
        page.wait_for_selector(".ob .rule5-step", timeout=5000)
        page.wait_for_timeout(200)

    def goto_step3(page):
        page.locator('.ob-actions [data-action="obNext"]').click()
        page.wait_for_selector("#fWakePurpose", timeout=5000)
        page.wait_for_timeout(260)

    def onboard_finish(page, purpose="커피한잔"):
        goto_step3(page)
        if purpose is not None:
            page.fill("#fWakePurpose", purpose)
        page.locator('[data-action="obSave"]').click()
        page.wait_for_selector("#questCard", timeout=6000)
        page.wait_for_timeout(420)

    def onboard(page, purpose="커피한잔"):
        onboard_start(page)
        onboard_finish(page, purpose)

    def goto_group(page, wait=850):
        page.locator(".tab[data-view='group']").click()
        page.wait_for_timeout(wait)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        try:
            # ================= A. 온보딩 2/3 — 상단 '다음' 삭제 · 맨 아래 큰 초록 '다음' =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="A:")
            s1 = page.evaluate("""() => { const b = document.querySelector('.ob .ob-actions .btn-primary'); const r = b.getBoundingClientRect(); return { txt: b.textContent.trim(), cls: b.className, bg: getComputedStyle(b).backgroundColor, rect: { top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height), left: Math.round(r.left), right: Math.round(r.right) }, sw: document.documentElement.scrollWidth, topNext: !!document.querySelector('.ob-steps [data-action="obNext"]') }; }""")
            onboard_start(page)
            s2 = page.evaluate(STEP2_JS)
            ref_bg, ref_h = s1["bg"], s1["rect"]["h"]
            check("A1 2/3 상단 오른쪽 작은 '다음' 완전히 삭제 — .ob-steps 안 버튼은 '이전'뿐(obNext·is-next 0개) · '2 / 3' 표시",
                  s2 is not None and (not s2["topNext"]) and all(b["action"] != "obNext" for b in s2["topButtons"])
                  and sum(1 for b in s2["topButtons"] if not b["hidden"]) == 1 and s2["topButtons"][0]["txt"] == "이전"
                  and (not any("다음" in b["txt"] for b in s2["topButtons"])) and s2["stepMeta"] == "2 / 3",
                  [s2 and s2["topButtons"], s2 and s2["stepMeta"]])
            check("A2 2/3 맨 아래 큰 초록 '다음' — 1/3 주 버튼과 같은 .btn.btn-primary.btn-game · 같은 배경색·높이 · 전체 폭",
                  s2 and s2["bottom"] is not None and s2["bottom"]["txt"] == "다음"
                  and s2["bottom"]["cls"] == "btn btn-primary btn-game"
                  and s2["bottom"]["bg"] == ref_bg == "rgb(62, 107, 69)" and abs(s2["bottom"]["rect"]["h"] - ref_h) <= 1
                  and s2["bottom"]["rect"]["left"] <= 30 and s2["bottom"]["rect"]["right"] >= 330,
                  [s2 and s2["bottom"], ref_bg, ref_h, s1])
            check("A3 2/3 360×780 한 화면 — 6단계 사다리 · 66일 완성 흐름 카드 밑에 버튼 · 세로 스크롤 0 · 가로 넘침 0",
                  s2 and s2["docH"] <= 780 and s2["bottom"]["rect"]["bottom"] <= 780
                  and s2["lastCardBottom"] is not None and s2["bottom"]["rect"]["top"] >= s2["lastCardBottom"] + 8
                  and s2["ladderSteps"] == 6 and s2["road66"] and s2["sw"] <= 360 and s2["innerH"] == 780,
                  [s2 and s2["bottom"], s2 and s2["lastCardBottom"], s2 and s2["docH"], s2 and s2["ladderSteps"], s2 and s2["road66"]])
            shot(page, "01-step2-bottom-next-360.png")
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_selector("#fWakePurpose", timeout=5000)
            page.wait_for_timeout(300)
            s3top = page.evaluate("""() => ({ topNext: document.querySelectorAll('.ob-steps [data-action="obNext"]').length, meta: document.querySelector('.ob-step-meta')?.textContent.replace(/\\s+/g, ' ').trim(), hasPurpose: !!document.getElementById('fWakePurpose') })""")
            check("A4 맨 아래 초록 '다음' 탭 → 3/3 진입 · 3/3 상단에도 작은 '다음' 없음 · '3 / 3' 표시",
                  page.locator("#fWakePurpose").count() == 1 and s3top["topNext"] == 0 and s3top["meta"] == "3 / 3",
                  s3top)
            ctx.close()

            # ================= B. 3/3 환경 세팅 예시 줄 — ✎ 제거 · × 삭제 · 재부활 방지 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="B:")
            onboard_start(page)
            goto_step3(page)
            e1 = page.evaluate(ENV3_JS)
            del_ok = all(x["del"] and x["del"]["txt"] == "×" and x["del"]["action"] == "removeEnvExRow" and x["del"]["idx"] == str(i) for i, x in enumerate(e1["ex"]))
            check("B1 3/3 예시 3줄 — ✎ 아이콘 완전 삭제(.env-edit-ic 0 · '✎' 문자 0) · 오른쪽에 × 삭제 버튼 · 기본 문구 3개 · 인라인 입력칸 유지",
                  e1 is not None and len(e1["ex"]) == 3 and e1["icons"] == 0 and (not e1["pencil"])
                  and all((not x["hasIcon"]) and x["id"] == "fEnvEx%d" % i and x["val"] == ENV_DEFAULT[i] and x["cbId"] == "envExCb%d" % i and x["checked"] for i, x in enumerate(e1["ex"]))
                  and del_ok and e1["add"] == "+ 추가" and e1["sw"] <= 360,
                  [e1 and e1["icons"], e1 and e1["pencil"], e1 and [(x["id"], x["val"], x["del"] and x["del"]["txt"]) for x in e1["ex"]]])
            shot(page, "02-step3-no-pencil-x-360.png")
            # inline editing + checkbox toggle + custom row, compare × look with custom ×
            page.fill("#fEnvEx0", "11시 20분 전에 잠들기")
            page.locator('label[for="envExCb1"]').click()
            page.wait_for_timeout(220)
            page.locator(".env-add").click()
            page.wait_for_timeout(320)
            page.fill("#fEnv1", "커피 머신 옆에 물컵 두기")
            page.wait_for_timeout(150)
            e2 = page.evaluate(ENV3_JS)
            exdel, cudel = e2["ex"][2]["del"], e2["cu"][0]["del"] if e2["cu"] else None
            same_look = bool(exdel and cudel and exdel["cls"] == cudel["cls"] == "env-del" and exdel["tag"] == cudel["tag"] == "BUTTON"
                             and abs(exdel["rect"]["w"] - cudel["rect"]["w"]) <= 1 and abs(exdel["rect"]["h"] - cudel["rect"]["h"]) <= 1
                             and exdel["font"] == cudel["font"] and exdel["color"] == cudel["color"])
            check("B2 인라인 수정·체크 토글 그대로 + '+ 추가' 직접 줄에도 × — 예시 줄 ×와 직접 줄 ×가 같은 클래스·크기·글자색·폰트",
                  e2["ex"][0]["val"] == "11시 20분 전에 잠들기" and (not e2["ex"][1]["checked"]) and (not e2["ex"][1]["on"])
                  and e2["ex"][2]["checked"] and len(e2["cu"]) == 1 and e2["cu"][0]["val"] == "커피 머신 옆에 물컵 두기" and same_look,
                  [e2["ex"][0]["val"], e2["ex"][1]["checked"], e2["cu"], exdel, cudel])
            shot(page, "03-step3-inline-edited-360.png")
            # delete second example row (index 1)
            page.locator('.env-ex-item .env-del[data-idx="1"]').click()
            page.wait_for_timeout(280)
            e3 = page.evaluate(ENV3_JS)
            check("B3 예시 줄 × 탭 → 그 줄만 삭제(남은 예시 줄 2개: idx 0·2) · 다른 줄에 고친 문구·체크 상태 그대로 · 가로 넘침 0",
                  e3 is not None and [x["id"] for x in e3["ex"]] == ["fEnvEx0", "fEnvEx2"]
                  and e3["ex"][0]["val"] == "11시 20분 전에 잠들기" and e3["ex"][1]["checked"] and len(e3["cu"]) == 1
                  and e3["exLabel"] and e3["sw"] <= 360,
                  [e3 and [(x["id"], x["val"]) for x in e3["ex"]], e3 and len(e3["cu"])])
            shot(page, "04-step3-one-deleted-360.png")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            t1 = page.evaluate(TODAY_JS)
            st1 = page.evaluate("""() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0]; return { envs: h.envs, ck: h.envChecked, tx: h.wakeEnvExText, del: h.wakeEnvExDel }; }""")
            check("B4 저장 → 오늘 세로 환경 캡션에 삭제한 줄 없이 3개(고친 예시0 · 예시2 · 직접 줄)만 · 저장값 envs에도 삭제 줄 없음 · wakeEnvExDel=[false,true,false]",
                  [x["t"] for x in t1["capItems"]] == ["11시 20분 전에 잠들기", "핸드폰 멀리 두기", "커피 머신 옆에 물컵 두기"]
                  and st1["envs"] == ["11시 20분 전에 잠들기", "핸드폰 멀리 두기", "커피 머신 옆에 물컵 두기"]
                  and st1["del"] == [False, True, False] and t1["sw"] <= 360,
                  [[x["t"] for x in t1["capItems"]], st1])
            shot(page, "05-today-cap-after-delete-360.png")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(350)
            t2 = page.evaluate(TODAY_JS)
            check("B5 새로고침 후에도 오늘 캡션 그대로 — 삭제한 예시 줄 부활 0",
                  [x["t"] for x in t2["capItems"]] == ["11시 20분 전에 잠들기", "핸드폰 멀리 두기", "커피 머신 옆에 물컵 두기"]
                  and t2["cap"]["dir"] == "column",
                  [x["t"] for x in t2["capItems"]])
            # edit re-entry: 1/3 → obDesign → 2/3 bottom next → 3/3
            page.locator(".quest-edit").click()
            page.wait_for_timeout(520)
            page.locator('[data-action="obDesign"]').click()
            page.wait_for_timeout(520)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_timeout(480)
            e4 = page.evaluate(ENV3_JS)
            check("B6 습관 수정 3/3 재진입 — 삭제한 예시1(fEnvEx1) 없이 예시 2줄(0·2)만 · 고친 문구·직접 줄 그대로 (자동 부활 0)",
                  e4 is not None and [x["id"] for x in e4["ex"]] == ["fEnvEx0", "fEnvEx2"]
                  and e4["ex"][0]["val"] == "11시 20분 전에 잠들기" and e4["ex"][1]["val"] == "핸드폰 멀리 두기"
                  and len(e4["cu"]) == 1 and e4["cu"][0]["val"] == "커피 머신 옆에 물컵 두기"
                  and all(not x["hasIcon"] for x in e4["ex"]) and e4["icons"] == 0,
                  [e4 and [(x["id"], x["val"]) for x in e4["ex"]], e4 and e4["cu"]])
            shot(page, "06-step3-edit-reentry-deleted-stays-360.png")
            # delete all remaining example rows → label/list gone → still OK to save
            page.locator('.env-ex-item .env-del').first.click()
            page.wait_for_timeout(220)
            page.locator('.env-ex-item .env-del').first.click()
            page.wait_for_timeout(280)
            e5 = page.evaluate(ENV3_JS)
            check("B7 남은 예시 줄까지 모두 × 삭제 → '세팅 예시' 라벨·목록 사라짐 · 직접 추가 줄·'+ 추가'만 남음",
                  e5 is not None and len(e5["ex"]) == 0 and (not e5["exLabel"]) and (not e5["exList"])
                  and len(e5["cu"]) == 1 and e5["add"] == "+ 추가" and e5["sw"] <= 360,
                  [e5 and len(e5["ex"]), e5 and e5["exLabel"], e5 and len(e5["cu"])])
            shot(page, "07-step3-all-examples-deleted-360.png")
            page.locator('[data-action="obSave"]').click()
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            t3 = page.evaluate(TODAY_JS)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(320)
            t4 = page.evaluate(TODAY_JS)
            check("B8 예시 줄 모두 삭제 후 저장 → 오늘 캡션은 직접 줄 1개만 · 새로고침 후에도 그대로",
                  [x["t"] for x in t3["capItems"]] == ["커피 머신 옆에 물컵 두기"]
                  and [x["t"] for x in t4["capItems"]] == ["커피 머신 옆에 물컵 두기"],
                  [[x["t"] for x in t3["capItems"]], [x["t"] for x in t4["capItems"]]])
            # time change (−10분 on 1/3) then step 3: deleted examples stay deleted
            page.locator(".quest-edit").click()
            page.wait_for_timeout(520)
            page.locator('[data-action="obTimeStep"][data-delta="-10"]').click()
            page.wait_for_timeout(260)
            page.locator('[data-action="obDesign"]').click()
            page.wait_for_timeout(520)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_timeout(460)
            e6 = page.evaluate(ENV3_JS)
            check("B9 1/3에서 기상 시각을 바꿔 다시 설계해도 ×로 삭제한 예시 줄은 부활하지 않음 — 예시 0줄 · 직접 줄 유지",
                  e6 is not None and len(e6["ex"]) == 0 and (not e6["exLabel"]) and len(e6["cu"]) == 1
                  and e6["cu"][0]["val"] == "커피 머신 옆에 물컵 두기",
                  [e6 and len(e6["ex"]), e6 and e6["cu"]])
            ctx.close()

            # ================= C. 비공개 방문자 통계 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="C:")
            # 온보딩은 reload 없이 진행 — 첫 로드에서 이미 1회씩 hit 된 상태
            onboard(page, "커피한잔")
            page.wait_for_timeout(300)
            c0 = page.evaluate("""() => ({ total: localStorage.getItem('tinyme.counted.total'), day: localStorage.getItem('tinyme.counted.day'), tmNative: typeof window.TM_NATIVE, ua: navigator.userAgent, todayTxt: document.getElementById('view-today').textContent.replace(/\\s+/g, ' ').trim() })""")
            check("C1 첫 방문 — visitors-total · visitors-20261227(KST) 각 1회만 hit (네임스페이스 habittree-github-io) · 일반 브라우저(app-installs 없음) · 기기 플래그 저장",
                  ab.hit_keys() == ["visitors-total", "visitors-20261227"]
                  and all(h["ns"] == "habittree-github-io" for h in ab.hits)
                  and c0["total"] == "1" and c0["day"] == "20261227"
                  and c0["tmNative"] == "object",
                  [ab.hit_keys(), ab.hits, c0["total"], c0["day"]])
            check("C2 일반 화면(오늘)에는 통계 버튼·숫자 전혀 없음 — '방문자'·'통계' 문구 0 · 통계 시트 요소 0",
                  ("방문자" not in c0["todayTxt"]) and ("통계" not in c0["todayTxt"]) and page.locator("#stToday, #stTotal, #stInstall, [data-action='openVisitorStats']").count() == 0,
                  c0["todayTxt"][:120])
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(350)
            check("C3 새로고침해도 기기당 1회 — 추가 hit 0 (여전히 visitors-total · visitors-20261227 각 1회)",
                  ab.hit_keys() == ["visitors-total", "visitors-20261227"],
                  ab.hit_keys())
            # settings row + password sheet
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(320)
            st = page.evaluate(SETTINGS_JS)
            check("C4 설정 맨 아래에 '방문자 통계' 행 — 정보 섹션 마지막(full-width 버튼) · 일반 설정 행들(닉네임 변경 등) 그대로 · 숫자 없음",
                  st is not None and st["statsBtn"] is not None and st["statsBtn"]["txt"].startswith("방문자 통계")
                  and st["statsBtn"]["inLast"] and st["statsBtn"]["isLastButton"] and st["statsBtn"]["rect"]["h"] >= 44
                  and st["nickBtn"] == 1 and ("1,234" not in st["txt"]) and ("56명" not in st["txt"]),
                  [st and st["statsBtn"], st and st["nickBtn"]])
            shot(page, "08-settings-visitor-stats-row-360.png", full=True)
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(460)
            ps = page.evaluate(STATS_JS)
            check("C5 '방문자 통계' 행 탭 → 4자리 비밀번호 시트(비밀번호 · type=password · inputmode=numeric · maxlength=4 · '확인') — 통계 숫자는 아직 안 보임",
                  ps and ps["sheet"] and ps["h3"] == "비밀번호" and ps["passInput"] is not None
                  and ps["passInput"]["type"] == "password" and ps["passInput"]["inputmode"] == "numeric" and str(ps["passInput"]["maxlength"]) == "4"
                  and ps["confirmBtn"] == "확인" and ps["today"] is None and ("오늘 방문" not in ps["txt"]),
                  [ps and ps["h3"], ps and ps["passInput"], ps and ps["confirmBtn"]])
            shot(page, "09-stats-pass-sheet-360.png")
            page.fill("#statsPassInput", "0000")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(380)
            pw = page.evaluate(STATS_JS)
            check("C6 틀린 비밀번호(0000) → '비밀번호가 맞지 않아요' 표시 · 입력칸 비움 · 비밀번호 시트 유지(통계 안 열림)",
                  pw and pw["h3"] == "비밀번호" and pw["passErrHidden"] is False and pw["passErrTxt"] == "비밀번호가 맞지 않아요"
                  and pw["today"] is None,
                  [pw and pw["passErrHidden"], pw and pw["h3"]])
            page.fill("#statsPassInput", "3712")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(650)
            ss = page.evaluate(STATS_JS)
            check("C7 비밀번호 3712 통과 → 방문자 통계 시트 — 오늘 방문 56명 · 누적 방문 1,234명 · 앱 실행(위젯) 7명 · '이 기기 방문 제외' 토글 · 새로고침·닫기",
                  ss and ss["sheet"] and ss["h3"] == "방문자 통계" and ss["today"] == "56명" and ss["total"] == "1,234명" and ss["install"] == "7명"
                  and [r["k"] for r in ss["rows"]] == ["오늘 방문", "누적 방문", "앱 실행(위젯)"]
                  and ss["excludeToggle"] is not None and ss["excludeToggle"]["aria"] == "이 기기 방문 제외" and ss["excludeToggle"]["checked"] is False
                  and ss["refreshBtn"] == "새로고침" and ss["closeBtns"] >= 1 and ss["sheetH"] <= 780 and ss["sw"] <= 360,
                  [ss and ss["rows"], ss and ss["excludeToggle"], ss and ss["refreshBtn"]])
            check("C8 통계 조회는 GET /get/habittree-github-io/{visitors-YYYYMMDD, visitors-total, app-installs-total} — 시트를 열어도 hit는 새로 나가지 않음",
                  [g["key"] for g in ab.gets] == ["visitors-20261227", "visitors-total", "app-installs-total"]
                  and all(g["ns"] == "habittree-github-io" for g in ab.gets)
                  and ab.hit_keys() == ["visitors-total", "visitors-20261227"],
                  [ab.gets, ab.hit_keys()])
            shot(page, "10-stats-sheet-360.png")
            # exclude toggle
            page.locator("#stExclude").check()
            page.wait_for_timeout(260)
            ex1 = page.evaluate(STATS_JS)
            exl = page.evaluate("""() => ({ excl: localStorage.getItem('tinyme.exclude_visit'), total: localStorage.getItem('tinyme.counted.total'), day: localStorage.getItem('tinyme.counted.day') })""")
            check("C9 '이 기기 방문 제외' 토글 켜기 → localStorage tinyme.exclude_visit='1' · '제외 중' 표시 · 토글 checked",
                  exl["excl"] == "1" and ex1["excludeToggle"]["checked"] and ex1["excludeState"] and (not ex1["excludeState"]["hidden"]) and ex1["excludeState"]["txt"] == "제외 중",
                  [exl, ex1 and ex1["excludeState"]])
            shot(page, "11-stats-excluded-on-360.png")
            # remove counted flags and reload → no hits while excluded
            page.evaluate("() => { localStorage.removeItem('tinyme.counted.total'); localStorage.removeItem('tinyme.counted.day'); }")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(420)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            check("C10 제외 중 새로고침 → hit 0건 (플래그를 지워도 다시 세지 않음) · counted 플래그도 안 생김",
                  ab.hit_keys() == ["visitors-total", "visitors-20261227"]
                  and page.evaluate("() => localStorage.getItem('tinyme.counted.total')") is None,
                  [ab.hit_keys(), page.evaluate("() => localStorage.getItem('tinyme.counted.total')")])
            # toggle exclude off via settings → stats (session authed → direct) → toggle off → reload counts again
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(280)
            page.locator('[data-action="openVisitorStats"]').click()
            page.wait_for_timeout(520)
            ss2 = page.evaluate(STATS_JS)
            page.locator("#stExclude").uncheck()
            page.wait_for_timeout(220)
            ex2 = page.evaluate(STATS_JS)
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(380)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(420)
            check("C11 같은 세션에서 설정 → '방문자 통계'는 비밀번호 없이 바로 시트 · 제외 끄기 → tinyme.exclude_visit 삭제 · 새로고침 시 다시 1회씩 hit",
                  ss2 and ss2["h3"] == "방문자 통계" and ex2["excludeToggle"]["checked"] is False and ex2["excludeState"]["hidden"]
                  and page.evaluate("() => localStorage.getItem('tinyme.exclude_visit')") is None
                  and ab.hit_keys() == ["visitors-total", "visitors-20261227", "visitors-total", "visitors-20261227"],
                  [ss2 and ss2["h3"], ex2 and ex2["excludeState"], ab.hit_keys()])
            ctx.close()

            # C12: App WebView(HabitTreeNative 주입) → app-installs-total 기기당 1회
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="C12:",
                                         init_script="window.HabitTreeNative = window.HabitTreeNative || { syncState: function(){}, consumePendingCheckin: function(){ return ''; } };")
            page.wait_for_timeout(350)
            h1 = ab.hit_keys()
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob", timeout=9000)
            page.wait_for_timeout(380)
            h2 = ab.hit_keys()
            fl = page.evaluate("() => localStorage.getItem('tinyme.counted.install')")
            check("C12 앱 WebView(HabitTreeNative)에서 App 실행(위젯) 카운트 app-installs-total 기기당 1회 — 새로고침해도 추가 0 · counted.install='1'",
                  h1 == ["visitors-total", "visitors-20261227", "app-installs-total"] and h2 == h1 and fl == "1",
                  [h1, h2, fl])
            ctx.close()

            # C13: wv UA 도 앱으로 판별
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="C13:",
                                         ua="Mozilla/5.0 (Linux; Android 14; SM-G991N; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0.0.0 Mobile Safari/537.36")
            page.wait_for_timeout(380)
            check("C13 Android WebView UA(...; wv)도 앱으로 판별 → visitors-total · visitors-20261227 · app-installs-total 각 1회",
                  ab.hit_keys() == ["visitors-total", "visitors-20261227", "app-installs-total"],
                  ab.hit_keys())
            ctx.close()

            # C14/C15: 딥링크 ?stats=1 / #stats → 비밀번호 시트 → 3712 → 통계 시트 · 주소 정리
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="C14:", goto=False)
            page.goto(base + "&stats=1", wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob", timeout=9000)
            page.wait_for_timeout(700)
            d1 = page.evaluate(STATS_JS)
            url1 = page.evaluate("() => ({ search: location.search, hash: location.hash })")
            check("C14 딥링크 ?stats=1 → 비밀번호 시트가 자동으로 열림 · 주소에서 stats 파라미터 정리(?v=만 유지) · 아직 통계 숫자 없음",
                  d1 and d1["sheet"] and d1["h3"] == "비밀번호" and d1["today"] is None
                  and "stats" not in url1["search"] and ("v=" + VERSION) in url1["search"] and url1["hash"] == "",
                  [d1 and d1["h3"], url1])
            page.fill("#statsPassInput", "3712")
            page.locator('[data-action="submitStatsPass"]').click()
            page.wait_for_timeout(620)
            d1b = page.evaluate(STATS_JS)
            check("C15 ?stats=1 → 3712 통과 후 통계 시트 · #stats 딥링크도 비밀번호 시트 + 해시 정리",
                  d1b and d1b["h3"] == "방문자 통계" and d1b["today"] == "56명" and d1b["total"] == "1,234명" and d1b["install"] == "7명",
                  d1b and [d1b["h3"], d1b["today"], d1b["total"], d1b["install"]])
            ctx.close()

            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), tag="C16:", goto=False)
            page.goto(base + "#stats", wait_until="networkidle")
            page.wait_for_selector("#overlayRoot .ob", timeout=9000)
            page.wait_for_timeout(700)
            d2 = page.evaluate(STATS_JS)
            url2 = page.evaluate("() => ({ search: location.search, hash: location.hash })")
            check("C16 딥링크 #stats → 비밀번호 시트 자동 열림 · 해시 정리 · '방문자 통계' 비밀번호 화면",
                  d2 and d2["sheet"] and d2["h3"] == "비밀번호" and url2["hash"] == "" and ("v=" + VERSION) in url2["search"],
                  [d2 and d2["h3"], url2])
            shot(page, "12-stats-deeplink-pass-360.png")
            ctx.close()

            # ================= D. 모임 롱테이블 — 가로 3열 · 끝 커피잔 1개 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="D:")
            onboard(page, "커피한잔")
            goto_group(page)
            th = page.evaluate(TEAM_JS)
            check("D1 모임 롱테이블 — 3열 그리드(repeat(3, 1fr)) · 2명이면 폴라로이드 2 + 맨 끝 빈 커피잔 딱 1개(총 3자리=1줄)",
                  th["gridCols"] and len(th["gridCols"].split()) == 3 and th["seated"] == 2 and th["empties"] == 1
                  and len(th["seats"]) == 3 and th["seats"][2]["isEmpty"] and th["seats"][2]["cup"]
                  and th["seats"][0]["isSeated"] and th["seats"][1]["isSeated"] and th["count"] == "2명 함께",
                  [th["gridCols"], th["seated"], th["empties"], [s["cls"] for s in th["seats"]]])
            first, cup = th["seats"][0], th["seats"][2]
            check("D2 3열 비율 — 폴라로이드가 자기 칸 안에 들어오고(칸 109px · 폴라로이드 ~96px) · 커피잔 ~86px · 360 가로 넘침 0 · 한 화면",
                  first["pola"] and first["pola"]["w"] <= first["rect"]["w"] and first["pola"]["w"] >= 88 and first["pola"]["w"] <= 102
                  and first["pola"]["left"] >= first["rect"]["left"] - 8 and first["pola"]["right"] <= first["rect"]["right"] + 8
                  and cup["spot"] and 78 <= cup["spot"]["w"] <= 92
                  and th["sw"] <= 360 and th["tableRect"]["right"] <= 352,
                  [first["pola"], first["rect"], cup["spot"], th["sw"]])
            check("D3 3열 글씨·배지 — 캡션 '룩말 · 06:47' 한 줄 · 내 자리 '나' 라벨 · 💬 1 배지(댓글 1개 자리만) · 셀 테이블 폭 340 안 유지",
                  first["cap"] and "룩말" in first["cap"] and "06:47" in first["cap"] and first["cheer"] == "💬 1" and first["cheerAria"] == "한마디 1"
                  and th["seats"][1]["cheer"] is None and th["seats"][1]["cheerCount"] == 0
                  and th["tableRect"]["w"] == 340 and th["title"] == "6:50 테이블" and th["sub"] == "서로 다른 공간, 같은 아침."
                  and th["nickBtns"] == 0 and (not th["hasOldMoreTxt"]) and th["moreBtn"] == 0,
                  [first["cap"], first["cheer"], th["seats"][1]["cheer"], th["tableRect"]])
            shot(page, "13-group-table-3col-2persons-360.png")
            # empty cup at end of a full 3-row table: 8 people
            ctx.close()
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(many_rows(8)), tag="D8:")
            onboard(page, "커피한잔")
            goto_group(page)
            t8 = page.evaluate(TEAM_JS)
            check("D4 8명 — 폴라로이드 8 + 맨 끝 빈 커피잔 1 = 9자리(3열 × 3행) · 마지막 칸이 빈 커피잔 · '8명 함께'",
                  t8["seated"] == 8 and t8["empties"] == 1 and len(t8["seats"]) == 9 and t8["seats"][8]["isEmpty"]
                  and all(t8["seats"][i]["isSeated"] for i in range(8))
                  and t8["gridCols"] and len(t8["gridCols"].split()) == 3 and t8["count"] == "8명 함께"
                  and t8["sw"] <= 360,
                  [t8["seated"], t8["empties"], len(t8["seats"]), t8["gridCols"], t8["count"]])
            shot(page, "14-group-table-3col-8persons-360.png")
            # 8 people: 3 rows → table bottom within 780? probably; check no hidden behind tabbar
            check("D5 8명(3행)도 한 화면 또는 자연 스크롤이지만 가로 넘침 0 · 테이블 배경(나뭇결 3겹·620px 반복·햇살 360px·비네팅) 유지 · 버튼 없음",
                  t8["sw"] <= 360 and "repeating-linear-gradient" in (t8["tableBg"] or "") and t8["tableBgRepeat"] == "repeat, repeat, repeat, repeat-y"
                  and t8["tableBgSize"] and "620px" in t8["tableBgSize"] and t8["beforeH"] == "360px"
                  and "inset" in (t8["afterShadow"] or "") and t8["moreBtn"] == 0,
                  [t8["sw"], t8["tableBgSize"], t8["beforeH"], t8["afterShadow"]])
            ctx.close()
            # 0 people
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI([]), tag="D0:")
            onboard(page, "커피한잔")
            goto_group(page)
            t0 = page.evaluate(TEAM_JS)
            check("D6 0명(빈 테이블) — 빈 커피잔 딱 1개 · '빈 테이블' · 테이블 min-height 아늑함(≥200px) · 360 한 화면 · 가로 넘침 0",
                  t0["seated"] == 0 and t0["empties"] == 1 and len(t0["seats"]) == 1 and t0["seats"][0]["isEmpty"]
                  and t0["count"] == "빈 테이블" and t0["tableRect"]["h"] >= 200 and t0["tableRect"]["h"] <= 320
                  and t0["docH"] <= 780 and t0["sw"] <= 360 and t0["tableMinH"] == "226px",
                  [t0["seated"], t0["empties"], t0["tableRect"], t0["tableMinH"]])
            shot(page, "15-group-table-empty-1cup-360.png")
            page.locator('.tbl-seat.is-empty').click()
            page.wait_for_timeout(350)
            t0b = page.evaluate(TEAM_JS)
            check("D7 빈 커피잔 자리 탭 → '아직 비어 있는 자리예요' 토스트 · 확대 시트 안 열림",
                  t0b["toast"] == "아직 비어 있는 자리예요" and t0b["toastOn"] and page.locator(".sheet .cafe-modal").count() == 0,
                  [t0b["toast"], t0b["toastOn"]])
            ctx.close()
            # 1 person + modal & badge + tap
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()[:1]), tag="D1p:")
            onboard(page, "커피한잔")
            goto_group(page)
            t1p = page.evaluate(TEAM_JS)
            check("D8 1명 — 폴라로이드 1 + 바로 옆 빈 커피잔 1(2자리) · '1명 함께' · 한 화면(세로 스크롤 0) · 빈 커피잔은 폴라로이드 다음 칸",
                  t1p["seated"] == 1 and t1p["empties"] == 1 and len(t1p["seats"]) == 2 and t1p["seats"][1]["isEmpty"]
                  and t1p["count"] == "1명 함께" and t1p["docH"] <= 780
                  and t1p["seats"][0]["rect"]["right"] <= t1p["seats"][1]["rect"]["left"] + 2,
                  [t1p["seated"], t1p["empties"], t1p["count"], t1p["docH"]])
            page.locator(".tbl-seat.is-seated").first.click()
            page.wait_for_timeout(480)
            m1 = page.evaluate(MODAL_JS)
            check("D9 폴라로이드 탭 → 확대 시트(한마디 전용) — 리액션 3종 0 · 한마디 목록·입력칸·전송 버튼 · 가로 넘침 0",
                  m1 and m1["hasModal"] and m1["reactButtons"] == 0 and (not m1["reactsRow"])
                  and len(m1["says"]) == 1 and "좋은 아침이에요!" in m1["says"][0]
                  and m1["input"] and m1["input"]["ph"] == "한마디 건네기" and m1["send"] == "전송" and m1["sw"] <= 360,
                  [m1 and m1["reactButtons"], m1 and m1["says"], m1 and m1["input"]])
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(380)
            ctx.close()
            # 6 people → 7 seats; 9 people → 10 seats (4 rows, scrollable)
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(many_rows(6)), tag="D6p:")
            onboard(page, "커피한잔")
            goto_group(page)
            t6 = page.evaluate(TEAM_JS)
            check("D10 6명 — 6 + 1 = 7자리(3열: 3+3+1) · 맨 끝 빈 커피잔 1개 · '6명 함께' · 가로 넘침 0",
                  t6["seated"] == 6 and t6["empties"] == 1 and len(t6["seats"]) == 7 and t6["seats"][6]["isEmpty"] and t6["count"] == "6명 함께" and t6["sw"] <= 360,
                  [t6["seated"], t6["empties"], t6["count"]])
            ctx.close()
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(many_rows(9)), tag="D9p:")
            onboard(page, "커피한잔")
            goto_group(page)
            t9 = page.evaluate(TEAM_JS)
            sc9 = page.evaluate("() => ({ y: window.scrollY, docH: document.documentElement.scrollHeight, tabsTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top), sw: document.documentElement.scrollWidth })")
            page.evaluate("() => { window.scrollTo(0, document.documentElement.scrollHeight); }")
            page.wait_for_timeout(420)
            last9 = page.evaluate("() => { const s = document.querySelector('.tbl-seat:last-child'); const r = s.getBoundingClientRect(); const t = document.getElementById('tabbar').getBoundingClientRect(); return { bottom: Math.round(r.bottom), tabsTop: Math.round(t.top), y: Math.round(window.scrollY) }; }")
            check("D11 9명 — 9 + 1 = 10자리(3열 4행) · 맨 끝 빈 커피잔이 탭바에 안 가림 · 가로 넘침 0",
                  t9["seated"] == 9 and t9["empties"] == 1 and len(t9["seats"]) == 10 and t9["seats"][9]["isEmpty"]
                  and t9["count"] == "9명 함께" and last9["bottom"] <= last9["tabsTop"] and t9["sw"] <= 360,
                  [t9["seated"], t9["empties"], t9["count"], last9])
            shot(page, "16-group-table-3col-9persons-bottom-360.png")
            ctx.close()
            # 390×844
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows()), tag="D390:")
            onboard(page, "커피한잔")
            goto_group(page)
            t390 = page.evaluate(TEAM_JS)
            check("D12 390×844 — 3열 유지 · 2명 + 커피잔 1 · 한 화면 · 가로 넘침 0 · 테이블 오른쪽 ≤ 380",
                  t390["gridCols"] and len(t390["gridCols"].split()) == 3 and t390["seated"] == 2 and t390["empties"] == 1
                  and t390["docH"] <= 844 and t390["sw"] <= 390 and t390["tableRect"]["right"] <= 382,
                  [t390["gridCols"], t390["seated"], t390["docH"], t390["tableRect"]])
            ctx.close()

            # ================= E. v62 회귀 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="E:")
            onboard(page, "커피한잔")
            e_today = page.evaluate(TODAY_JS)
            check("E1 오늘 66칸(6·30·30) 그대로 · 세로 2줄 환경 캡션(3개 기본) · '오늘 기록 보기' 링크 0 · 한 화면",
                  e_today["cells"] == 66 and [g["cells"] for g in e_today["groups"]] == [6, 30, 30]
                  and [l["t"] for l in e_today["labels"]] == ["6일", "30일", "30일"]
                  and e_today["cap"] and e_today["cap"]["dir"] == "column" and len(e_today["capItems"]) == 3
                  and all(s == "none" for s in e_today["sep"]) and e_today["rpLinks"] == 0
                  and e_today["docH"] <= 780 and e_today["sw"] <= 360,
                  [e_today["cells"], [g["cells"] for g in e_today["groups"]], e_today["cap"] and e_today["cap"]["dir"], e_today["rpLinks"]])
            # settings nickname row + open nick sheet & close
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(300)
            st_e = page.evaluate(SETTINGS_JS)
            page.locator('[data-action="openNickEdit"]').click()
            page.wait_for_timeout(420)
            nick = page.evaluate("() => ({ hasInput: !!document.getElementById('nickInput'), btn: document.querySelector('[data-action=\"saveNick\"]')?.textContent.trim() })")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(360)
            page.locator('[data-action="closeSettings"]').click()
            page.wait_for_timeout(300)
            check("E2 설정 — '닉네임 변경' 행(모임 섹션) 그대로 → 탭하면 닉네임 시트(입력칸·'닉네임 저장') · 맨 아래 '방문자 통계' 행 추가",
                  st_e and st_e["nickBtn"] == 1 and nick["hasInput"] and nick["btn"] == "닉네임 저장"
                  and st_e["statsBtn"] is not None and st_e["statsBtn"]["inLast"],
                  [st_e and st_e["nickBtn"], nick])
            # 3/3 edit shows 저장하기 when editing
            page.locator(".quest-edit").click()
            page.wait_for_timeout(500)
            step1w = page.evaluate("""() => ({ minus: !!document.querySelector('[data-action="obTimeStep"][data-delta="-10"]'), plus: !!document.querySelector('[data-action="obTimeStep"][data-delta="10"]'), t: document.getElementById('obClockTime')?.textContent })""")
            page.locator('.ob-actions [data-action="obDesign"]').click()
            page.wait_for_timeout(500)
            page.locator('.ob-actions [data-action="obNext"]').click()
            page.wait_for_timeout(450)
            e3e = page.evaluate(ENV3_JS)
            check("E3 1/3 ±10분 조정 버튼 그대로 · 수정 3/3 주 버튼은 '저장하기' · 예시 줄 인라인 입력칸 유지",
                  step1w["minus"] and step1w["plus"] and step1w["t"] == "6:00" and e3e and e3e["saveTxt"] == "저장하기"
                  and len(e3e["ex"]) == 3 and all(x["id"] == "fEnvEx%d" % i for i, x in enumerate(e3e["ex"])),
                  [step1w, e3e and e3e["saveTxt"]])
            page.locator('[data-action="obPrev"]').click()
            page.wait_for_timeout(320)
            page.locator('[data-action="obPrev"]').click()
            page.wait_for_timeout(320)
            page.locator('[data-action="closeOb"]').click()
            page.wait_for_timeout(320)
            # #verify deep link opens wake sheet
            page.goto("about:blank")
            page.goto(base + "#verify", wait_until="networkidle")
            page.wait_for_timeout(800)
            vv = page.evaluate("""() => { const s = document.querySelector('.sheet'); const r = s && s.querySelector('.wake-reward'); return { hasSheet: !!s, kicker: s && s.querySelector('.sheet-kicker')?.textContent.trim(), h3: s && s.querySelector('h3')?.textContent.trim(), reward: r && r.textContent.trim(), url: location.hash, search: location.search }; }""")
            check("E4 위젯 딥링크 #verify → 오늘 탭 + 기상 인증(보상 사진) 시트 자동 열림 · 해시 정리 · 기록/설정 등 다른 것 안 열림",
                  vv["hasSheet"] and vv["h3"] == "보상 사진 찍기" and vv["reward"] == "커피한잔" and vv["url"] == "",
                  vv)
            shot(page, "17-verify-deeplink-360.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(350)
            # today bottom link removed / complete card
            page.evaluate("""() => { const st = JSON.parse(localStorage.getItem('tinyme.v1')); const h = st.habits[0]; const d = new Date(); const k = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); h.logs = h.logs || {}; h.logs[k] = { status: 'done', met: true, minutes: 1, level: 1, at: new Date().toISOString() }; localStorage.setItem('tinyme.v1', JSON.stringify(st)); }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector("#questCard", timeout=6000)
            page.wait_for_timeout(380)
            td = page.evaluate(TODAY_JS)
            check("E5 완료 카드 — '✓ 오늘도 해냈어요!'만 · '오늘 기록 보기 ›' 링크 0 · 360×780 한 화면 · 가로 넘침 0",
                  "오늘도 해냈어요!" in (td["rp"] or "") and td["rpLinks"] == 0 and "오늘 기록 보기" not in (td["rp"] or "")
                  and td["docH"] <= 780 and td["cardBottom"] <= td["tabsTop"] and td["sw"] <= 360,
                  [td["rp"], td["rpLinks"], td["docH"]])
            shot(page, "18-today-done-360.png")
            page.locator(".tab[data-view='group']").click()
            page.wait_for_timeout(900)
            tg = page.evaluate(TEAM_JS)
            check("E6 모임 — 헤더 '6:50 테이블'/'서로 다른 공간, 같은 아침.'/'N명 함께'만(닉네임 버튼 0) · 💬 배지만(☕ 없음) · 리액션 3종 0",
                  tg["title"] == "6:50 테이블" and tg["sub"] == "서로 다른 공간, 같은 아침." and tg["nickBtns"] == 0
                  and "6:50 테이블" in (tg["title"] or "") and page.locator(".cafe-react, .cm-reacts").count() == 0,
                  [tg["title"], tg["sub"], tg["nickBtns"]])
            ctx.close()

            # ================= F. 시트 정리 — 중복 '닫기' 링크 제거 · '앨범·파일에서 선택' 제거 =================
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="F:")
            onboard(page, "커피한잔")
            # F1: 닉네임 시트 — 상단 ✕ 만, 하단 '닫기' 링크 0
            page.locator('[data-action="openSettings"]').click()
            page.wait_for_timeout(280)
            page.locator('[data-action="openNickEdit"]').click()
            page.wait_for_timeout(460)
            nk = page.evaluate(r"""() => { const s = document.querySelector('.sheet'); if (!s) return null; const links = Array.from(s.querySelectorAll('.sheet-link, .sheet-link *')).map(e => e.textContent.replace(/\s+/g, ' ').trim()); return { closeBtns: s.querySelectorAll('.sheet-close').length, sheetLinks: Array.from(s.querySelectorAll('.sheet-link')).map(b => b.textContent.replace(/\s+/g, ' ').trim()), txt: s.textContent.replace(/\s+/g, ' ').trim(), btns: Array.from(s.querySelectorAll('.btn')).map(b => b.textContent.replace(/\s+/g, ' ').trim()) }; }""")
            check("F1 닉네임 시트 — 왼쪽 아래 중복 '닫기' 링크 삭제(.sheet-link 0 · '닫기' 텍스트 0) · 오른쪽 위 ✕ 버튼 1개 · '닉네임 저장' 버튼",
                  nk and nk["closeBtns"] == 1 and len(nk["sheetLinks"]) == 0 and "닫기" not in nk["txt"]
                  and nk["btns"] == ["닉네임 저장"], nk)
            shot(page, "19-nick-sheet-no-close-link-360.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(360)
            # F2: 오늘의 기록 시트 — 하단 '닫기' 링크 0
            page.locator('[data-action="closeSettings"]').click()
            page.wait_for_timeout(300)
            page.evaluate("() => { const b = document.createElement('button'); b.id = '__qaOpenRecord'; b.setAttribute('data-action', 'openRecord'); b.style.display = 'none'; document.body.appendChild(b); }")
            page.evaluate("() => { document.getElementById('__qaOpenRecord').click(); }")
            page.wait_for_timeout(460)
            rc = page.evaluate(r"""() => { const s = document.querySelector('.sheet'); if (!s) return null; return { closeBtns: s.querySelectorAll('.sheet-close').length, sheetLinks: Array.from(s.querySelectorAll('.sheet-link')).map(b => b.textContent.replace(/\s+/g, ' ').trim()), txt: s.textContent.replace(/\s+/g, ' ').trim(), h3: s.querySelector('h3') && s.querySelector('h3').textContent.trim() }; }""")
            check("F2 오늘의 기록 시트('오늘은 어땠어요?')도 하단 중복 '닫기' 링크 삭제 — .sheet-link 0 · '닫기' 텍스트 0 · ✕ 버튼 1개",
                  rc and rc["h3"] == "오늘은 어땠어요?" and rc["closeBtns"] == 1 and len(rc["sheetLinks"]) == 0 and "닫기" not in rc["txt"], rc)
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(360)
            # F3: 보상 사진 찍기(시간 안) — 앨범 링크 0 · 카메라 촬영 버튼만
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(360)
            ws1 = page.evaluate(WAKESHEET_JS)
            check("F3 보상 사진 찍기 시트(시간 안) — '앨범·파일에서 선택' 링크 완전 삭제(.wake-album 0 · #wakeCaptureAlbum 0 · '앨범' 문구 0) · 📷 보상 사진 찍기 버튼만 · ✕ 1개",
                  ws1 and (not ws1["hasAlbum"]) and (not ws1["albumTxt"]) and ws1["shotBtn"] is not None
                  and "보상 사진 찍기" in ws1["shotBtn"]["txt"] and ws1["closeBtns"] == 1
                  and all(f["id"] != "wakeCaptureAlbum" for f in ws1["fileInputs"]),
                  [ws1 and ws1["hasAlbum"], ws1 and ws1["albumTxt"], ws1 and ws1["shotBtn"], ws1 and ws1["fileInputs"]])
            shot(page, "20-wake-sheet-no-album-360.png")
            # F4: 카메라 거부 → capture="environment" 파일 입력 폴백 (갤러리 선택 아님) · 앨범 링크는 여전히 없음
            page.evaluate("() => { try { navigator.mediaDevices.getUserMedia = function () { return Promise.reject(new Error('denied')); }; } catch (e) {} }")
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_timeout(700)
            ws2 = page.evaluate(WAKESHEET_JS)
            check("F4 카메라 열기 실패 fallback — '카메라를 바로 열 수 없어요' + '보상 사진 찍기' 파일 입력(label) capture='environment' · 앨범 링크 0 · 앨범 안내 문구 0",
                  ws2 and ws2["offMsg"] == "카메라를 바로 열 수 없어요" and ws2["shotBtn"] and ws2["shotBtn"]["tag"] == "LABEL"
                  and any(f["id"] == "wakeCapture" and f["capture"] == "environment" and f["inLabel"] for f in ws2["fileInputs"])
                  and (not ws2["hasAlbum"]) and (not ws2["albumTxt"])
                  and ws2["fallbackHint"] == "아래 버튼을 눌러 카메라로 보상 사진을 찍어 주세요.",
                  [ws2 and ws2["offMsg"], ws2 and ws2["shotBtn"], ws2 and ws2["fileInputs"], ws2 and ws2["fallbackHint"]])
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(360)
            ctx.close()
            # F5: 라이브 카메라 찰칵 → 미리보기 → '사진 다시 찍기'도 capture="environment" (새 컨텍스트 — fake 카메라)
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="F5:")
            onboard(page, "커피한잔")
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(340)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(700)
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(420)
            ws3 = page.evaluate(WAKESHEET_JS)
            check("F5 찰칵 → 미리보기 — '사진 다시 찍기'도 camera capture='environment' 파일 입력(#wakeCaptureRetake) · 앨범 링크 0 · '기상 인증 완료' 버튼",
                  ws3 and ws3["prevImg"] and ws3["retake"] and ws3["retake"]["txt"] == "사진 다시 찍기"
                  and ws3["retake"]["inputId"] == "wakeCaptureRetake" and ws3["retake"]["capture"] == "environment"
                  and (not ws3["hasAlbum"]) and (not ws3["albumTxt"]),
                  [ws3 and ws3["retake"], ws3 and ws3["hasAlbum"], ws3 and ws3["albumTxt"]])
            shot(page, "21-wake-preview-retake-camera-360.png")
            ctx.close()
            # F6: 연습 모드(시간 밖 08:05) — 연습 시트에도 앨범 링크 0
            ctx, page, api, ab = new_ctx(browser, dt(8, 5, 0), api=MockAPI(feed_rows()), tag="F6:")
            onboard(page, "커피한잔")
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(340)
            ws4 = page.evaluate(WAKESHEET_JS)
            page.locator(".wake-practice-link").click()
            page.wait_for_timeout(400)
            ws5 = page.evaluate(WAKESHEET_JS)
            check("F6 시간 밖(08:05) — 잠금 시트 → '연습으로 찍어 보기' → 연습 시트에도 '앨범·파일에서 선택' 없음 · 📷 보상 사진 찍기만(연습 안내 한 줄)",
                  ws4 and ws4["lockedBtn"] == "6:40~7:00에 열려요" and ws4["practiceLink"] == "연습으로 찍어 보기"
                  and ws4["albumTxt"] is False and (not ws4["hasAlbum"])
                  and ws5 and ws5["practiceLine"] == "연습 · 모임에는 올라가지 않아요" and ws5["shotBtn"] and "보상 사진 찍기" in ws5["shotBtn"]["txt"]
                  and (not ws5["hasAlbum"]) and (not ws5["albumTxt"]),
                  [ws4 and ws4["lockedBtn"], ws4 and ws4["albumTxt"], ws5 and ws5["practiceLine"], ws5 and ws5["shotBtn"], ws5 and ws5["albumTxt"]])
            shot(page, "22-wake-practice-no-album-360.png")
            ctx.close()

            # ================= G. v20261228-64 — '카메라 닫기' 삭제 · 카메라 종료(✕·배경 탭·찰칵) 유지 =================
            # G1/G2/G3/G4: 360×780 라이브 카메라 (fake 카메라 · getUserMedia 트랙 stop 횟수 계측)
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), api=MockAPI(feed_rows()), tag="G:", init_script=CAM_INIT)
            onboard(page, "커피한잔")
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(340)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            g1 = page.evaluate(CAM_JS)
            check("G1 라이브 카메라 뷰 — '카메라 닫기' 링크/버튼 완전 삭제(.wake-cam-close 0 · data-action=wakeCamClose 0 · '카메라 닫기' 문구 0 · .sheet-link 0) · 찰칵 버튼과 캡션 한 줄·✕ 1개 유지 · 카메라 영상 표시",
                  g1 and g1["cam"] and g1["videoW"] > 0 and g1["snapTxt"] and "찰칵" in g1["snapTxt"]
                  and (not g1["hasCamCloseTxt"]) and g1["camCloseEls"] == 0 and len(g1["sheetLinks"]) == 0
                  and g1["closeBtns"] == 1 and g1["note"] and g1["calls"] == 1 and g1["stops"] == 0
                  and g1["tracks"] == ["live"],
                  [g1 and g1["snapTxt"], g1 and g1["camCloseEls"], g1 and g1["sheetLinks"], g1 and g1["closeBtns"], g1 and g1["note"], g1 and g1["tracks"]])
            shot(page, "23-live-cam-no-close-link-360.png")
            # G2: 오른쪽 위 ✕ 닫기 → track.stop() 호출 · ended · 시트 닫힘
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(520)
            g2 = page.evaluate(CAM_JS)
            check("G2 라이브 카메라에서 ✕ 닫기 → track.stop() 1회 호출 · track readyState=ended · 시트 닫힘(#wakeCamVideo 0 · .sheet 0)",
                  g2 and g2["stops"] == 1 and g2["tracks"] == ["ended"] and (not g2["cam"]) and (not g2["sheet"]),
                  [g2 and g2["stops"], g2 and g2["tracks"], g2 and g2["cam"], g2 and g2["sheet"]])
            # G3: 배경(scrim) 탭 → track.stop() · ended · 시트 닫힘
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(340)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            g3a = page.evaluate(CAM_JS)
            page.locator(".sheet-wrap").click(position={"x": 12, "y": 12})
            page.wait_for_timeout(520)
            g3b = page.evaluate(CAM_JS)
            check("G3 라이브 카메라에서 배경 탭 → track.stop() 호출(누적 2회) · track ended · 시트 닫힘",
                  g3a and g3a["cam"] and g3a["stops"] == 1 and g3a["tracks"] == ["live"]
                  and g3b["stops"] == 2 and g3b["tracks"] == ["ended"] and (not g3b["cam"]) and (not g3b["sheet"]),
                  [g3a and g3a["stops"], g3b and g3b["stops"], g3b and g3b["tracks"], g3b and g3b["sheet"]])
            # G4: 찰칵 촬영 완료 → track.stop() · ended · 미리보기 전환('사진 다시 찍기'만 · 카메라 닫기 0)
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(340)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            page.locator(".wake-cam-snap").click()
            page.wait_for_selector(".wake-prev img", timeout=9000)
            page.wait_for_timeout(450)
            g4 = page.evaluate(CAM_JS)
            check("G4 찰칵 촬영 완료 → track.stop() 호출(누적 3회) · track ended · 미리보기 전환 · '카메라 닫기' 0 · .sheet-link는 '사진 다시 찍기'만",
                  g4 and g4["stops"] == 3 and g4["tracks"] == ["ended"] and g4["prevImg"]
                  and (not g4["hasCamCloseTxt"]) and g4["camCloseEls"] == 0 and g4["sheetLinks"] == ["사진 다시 찍기"],
                  [g4 and g4["stops"], g4 and g4["tracks"], g4 and g4["prevImg"], g4 and g4["sheetLinks"]])
            shot(page, "24-live-cam-snap-preview-360.png")
            ctx.close()
            # G5: 390×844 — 라이브 카메라 뷰 '카메라 닫기' 0 · 찰칵 버튼 폭 · 가로 넘침 0 · ✕ 닫기 stop
            ctx, page, api, ab = new_ctx(browser, dt(6, 48, 20), vw=390, vh=844, api=MockAPI(feed_rows()), tag="G390:", init_script=CAM_INIT)
            onboard(page, "커피한잔")
            page.locator('[data-action="openWakeMission"]').click()
            page.wait_for_selector(".sheet .wake-reward", timeout=4000)
            page.wait_for_timeout(340)
            page.locator('.sheet [data-action="wakeCameraOpen"]').click()
            page.wait_for_selector("#wakeCamVideo", timeout=6000)
            page.wait_for_timeout(800)
            g5a = page.evaluate(CAM_JS)
            shot(page, "25-live-cam-no-close-link-390.png")
            page.locator(".sheet .sheet-close").click()
            page.wait_for_timeout(520)
            g5b = page.evaluate(CAM_JS)
            check("G5 390×844 라이브 카메라 — '카메라 닫기' 0 · .sheet-link 0 · 찰칵 버튼 전체 폭(좌≥12·우≤378) · 가로 넘침 0 · ✕ 닫기 track.stop()·ended",
                  g5a and g5a["cam"] and g5a["videoW"] > 0 and (not g5a["hasCamCloseTxt"]) and g5a["camCloseEls"] == 0
                  and len(g5a["sheetLinks"]) == 0 and g5a["closeBtns"] == 1 and g5a["snapRect"]
                  and g5a["snapRect"]["left"] >= 12 and g5a["snapRect"]["right"] <= 378 and g5a["sw"] <= 390
                  and g5a["snapTxt"] and "찰칵" in g5a["snapTxt"]
                  and g5b["stops"] == 1 and g5b["tracks"] == ["ended"] and (not g5b["sheet"]),
                  [g5a and g5a["camCloseEls"], g5a and g5a["sheetLinks"], g5a and g5a["snapRect"], g5a and g5a["sw"], g5b and g5b["stops"], g5b and g5b["tracks"]])
            ctx.close()

            check("Z1 JS 오류·콘솔 에러 0건 (abacus·API 모두 로컬 모의 응답 · 'Failed to load resource' 네트워크 로그 제외)", len(js_errors) == 0, js_errors[:6])
        finally:
            browser.close()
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
