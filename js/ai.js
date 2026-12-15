/* 습관나무 — Gemini AI 연결 (목표 설계 · 코칭)
   Edge Function: supabase/functions/habit-ai (Supabase 프로젝트 ppiidimdbncxfkdbivzc)
   서버가 없거나 실패하면 던지기만 합니다. 앱은 그때 기존 기기 안 설계로 넘어갑니다. */
window.TM_AI = (function () {
  var ENDPOINT = 'https://ppiidimdbncxfkdbivzc.supabase.co/functions/v1/habit-ai';
  var PUBLISHABLE_KEY = 'sb_publishable_nsPJV5jKD7VDn88GHfkSwA_gKpJ3aBg';
  var STATUS_KEY = 'tinyme.ai.v1';

  function readStatus() {
    try { return JSON.parse(localStorage.getItem(STATUS_KEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function writeStatus(patch) {
    try {
      var next = readStatus();
      Object.keys(patch).forEach(function (k) { next[k] = patch[k]; });
      localStorage.setItem(STATUS_KEY, JSON.stringify(next));
    } catch (e) { /* private mode */ }
  }

  function call(payload, timeoutMs) {
    var ctrl = (typeof AbortController === 'function') ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, timeoutMs || 15000);
    function done() { clearTimeout(timer); }
    return fetch(ENDPOINT, {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        apikey: PUBLISHABLE_KEY,
        authorization: 'Bearer ' + PUBLISHABLE_KEY
      },
      body: JSON.stringify(payload),
      signal: ctrl ? ctrl.signal : undefined
    }).then(function (res) {
      return res.json().catch(function () { return null; }).then(function (body) {
        if (!res.ok || !body || body.ok === false) {
          var msg = (body && body.error) || ('AI 연결 오류 ' + res.status);
          throw new Error(msg);
        }
        return body;
      });
    }).then(function (body) {
      done();
      writeStatus({ ok: true, at: Date.now(), model: body.model || '' });
      return body;
    }).catch(function (err) {
      done();
      writeStatus({ ok: false, at: Date.now() });
      throw err;
    });
  }

  return {
    endpoint: ENDPOINT,
    /* null = 아직 시도 안 함, true/false = 마지막 시도의 결과 */
    status: function () {
      var s = readStatus();
      return { ok: (typeof s.ok === 'boolean') ? s.ok : null, at: s.at || 0, model: s.model || '' };
    },
    design: function (goal) {
      return call({ mode: 'design', goal: String(goal || '') }, 20000).then(function (body) {
        if (!body.design) throw new Error('AI 설계가 비어 있어요.');
        return body.design;
      });
    },
    coach: function (ctx) {
      var payload = { mode: 'coach', habit: ctx.habit, metrics: ctx.metrics, recent: ctx.recent };
      return call(payload, 14000).then(function (body) {
        if (!body.coach || !body.coach.line) throw new Error('AI 코칭이 비어 있어요.');
        return body.coach;
      });
    }
  };
})();
