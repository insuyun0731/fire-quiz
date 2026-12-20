/* ============================================================
   assets/fx-flashcard.js — ⚡ 3분 컷 '핵심 수치 플래시카드' (2026-12-16)
   ------------------------------------------------------------
   라디오 회차 메타(data/radio/index.json · radio-YYYY-MM-DD.meta.json)의
   numbers(item·value·unit·scope·why)와 trap 을 읽어, 질문 → 정답(수치+단위+WHY)
   플래시카드 모달을 띄웁니다.

   · 범위: '최근 + 누적 20장' / '누적 랜덤 20장'
   · 카드를 누르면(또는 Enter·Space) 뒤집혀 정답·WHY·조건·함정이 나옵니다.
   · [다시 볼래요]는 카드를 맨 뒤로 보내고, [외웠어요]는 덱에서 뺍니다.
   · 3분 타이머는 참고용입니다(시간이 다 돼도 학습을 막지 않음).
   · 새 저장소를 만들지 않습니다. 받아 둔 회차 메타만 브라우저에 사본으로
     남겨(fxf_cache_v1) 오프라인에서도 카드가 열립니다.

   쓰는 쪽: <script src="assets/fx-flashcard.js?v=1" defer></script>
            <button type="button" data-fx-flash-open>⚡ 3분 수치 카드</button>
   ============================================================ */
(function () {
  "use strict";

  var INDEX_URL = "data/radio/index.json";
  var CACHE_KEY = "fxf_cache_v1";
  var TZ = 9 * 3600 * 1000;

  var st = {
    open: false,
    loading: false,
    loaded: false,
    failed: false,
    episodes: [],
    cards: [],
    todayDate: "",
    todayCards: [],
    mode: "today",
    deck: [],
    total: 0,
    mastered: 0,
    again: 0,
    flipped: false,
    done: false,
    timerEnd: 0,
    timerLeft: 180000,
    timerId: null,
    el: null,
    lastFocus: null
  };

  function $(id) { return document.getElementById(id); }
  function h(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function todayKey() { return new Date(Date.now() + TZ).toISOString().slice(0, 10); }
  function shortDate(d) { return String(d || "").slice(5).replace("-", "."); }
  function topicShort(t) { return String(t || "").split(" — ")[0].trim(); }
  function norm(s) { return String(s || "").replace(/\s+/g, "").replace(/,/g, ""); }

  /* ── 데이터 ─────────────────────────────────────────────── */
  function cacheRead() {
    try {
      var o = JSON.parse(localStorage.getItem(CACHE_KEY) || "null");
      return o && Array.isArray(o.episodes) && o.episodes.length ? o : null;
    } catch (e) { return null; }
  }
  function cacheWrite(eps) {
    try { localStorage.setItem(CACHE_KEY, JSON.stringify({ at: Date.now(), episodes: eps })); } catch (e) {}
  }
  function buildEpisodes(raw) {
    var out = [];
    (raw || []).forEach(function (it) {
      if (!it || !it.date) return;
      var nums = Array.isArray(it.numbers) ? it.numbers : [];
      if (!nums.length) return;
      out.push({
        date: String(it.date),
        topic: String(it.topic || ""),
        trap: String(it.trap || ""),
        numbers: nums
      });
    });
    out.sort(function (a, b) { return a.date < b.date ? -1 : (a.date > b.date ? 1 : 0); });
    return out;
  }
  function cardsFromEpisodes(eps) {
    var out = [];
    (eps || []).forEach(function (ep) {
      (ep.numbers || []).forEach(function (n, i) {
        if (!n || n.value == null || String(n.value) === "") return;
        out.push({
          id: ep.date + "#" + i,
          date: ep.date,
          topic: ep.topic || "",
          trap: ep.trap || "",
          item: String(n.item || ""),
          value: String(n.value),
          unit: String(n.unit || ""),
          scope: String(n.scope || ""),
          why: String(n.why || "")
        });
      });
    });
    return out;
  }
  function applyEpisodes(eps) {
    st.episodes = eps;
    st.cards = cardsFromEpisodes(eps);
    st.todayDate = pickTodayDate(eps);
    st.todayCards = st.cards.filter(function (c) { return c.date === st.todayDate; });
    st.loaded = true;
  }
  function pickTodayDate(eps) {
    var t = todayKey();
    var dates = (eps || []).map(function (e) { return e.date; }).sort();
    if (!dates.length) return "";
    if (dates.indexOf(t) >= 0) return t;
    var past = dates.filter(function (d) { return d <= t; });
    return past.length ? past[past.length - 1] : dates[dates.length - 1];
  }
  function fetchJson(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }
  function metaUrl(date) { return "data/radio/radio-" + date + ".meta.json"; }
  function loadData() {
    if (st.loading) return Promise.resolve();
    st.loading = true;
    st.failed = false;
    var cached = cacheRead();
    if (cached && !st.loaded) applyEpisodes(buildEpisodes(cached.episodes));
    return fetchJson(INDEX_URL).then(function (idx) {
      var dates = (idx && Array.isArray(idx.episodes)) ? idx.episodes : [];
      return Promise.all(dates.map(function (d) {
        return fetchJson(metaUrl(d)).then(function (m) {
          if (m && typeof m === "object") {
            if (!m.date) m.date = d;
            return m;
          }
          return null;
        }).catch(function () { return null; });
      }));
    }).then(function (metas) {
      var eps = buildEpisodes(metas);
      if (!eps.length) throw new Error("empty");
      cacheWrite(eps);
      applyEpisodes(eps);
    }).catch(function () {
      if (!st.loaded) st.failed = true;
    }).then(function () {
      st.loading = false;
      if (st.open && !st.deck.length && !st.done) {
        if (st.loaded) startDeck(st.mode || "today");
        else render();
      }
    });
  }

  /* 질문 쪽에 보여 줄 '조건' — scope 조각 중 정답 숫자가 들어간 조각은 뺀다.
     (scope 에는 같은 표의 다른 값·해설이 섞여 있어 그대로 쓰면 정답이 새므로) */
  function safeCond(scope, value) {
    var sc = String(scope || "").trim();
    if (!sc) return "";
    var parts = sc.split(/\s+·\s+|\.\s+/).map(function (x) { return x.trim(); }).filter(Boolean);
    var vn = norm(value);
    var valNum = Number(String(value).replace(/[^0-9.]/g, ""));
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i];
      if (p.length < 3) continue;
      var pn = norm(p);
      if (vn && pn.indexOf(vn) >= 0) continue;
      if (isFinite(valNum) && valNum > 0) {
        var nums = pn.match(/\d+(?:\.\d+)?/g) || [];
        if (nums.indexOf(String(valNum)) >= 0) continue;
        if (nums.indexOf(String(valNum).replace(/\.0+$/, "")) >= 0) continue;
      }
      /* 질문 쪽은 짧아야 한다 — 두 조각까지, 합쳐 64자가 넘으면 앞까지만 */
      if (out.length && (out.join(" · ").length + 3 + p.length) > 64) break;
      if (!out.length && p.length > 64) p = p.slice(0, 62).replace(/[\s·]+$/, "") + "…";
      out.push(p);
      if (out.length >= 2) break;
    }
    return out.join(" · ");
  }

  /* ── 스타일 (fx.css 토큰만 쓴다 — 홈의 네이비/골드·다크 팔레트를 그대로 따라간다) ── */
  var CSS = [
    '.fxf{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:16px}',
    '.fxf[hidden]{display:none}',
    '.fxf-bg{position:absolute;inset:0;background:rgba(9,15,28,.55)}',
    '.fxf-panel{position:relative;width:100%;max-width:560px;max-height:calc(100dvh - 32px);display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:22px;box-shadow:0 28px 70px -28px rgba(15,23,42,.6);overflow:hidden}',
    '.fxf-head{display:flex;align-items:center;gap:8px;padding:14px 16px 10px}',
    '.fxf-head h2{margin:0;font-size:15px;font-weight:900;letter-spacing:-.45px;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.fxf-timer{margin-left:auto;flex:0 0 auto;font-size:11px;font-weight:900;letter-spacing:-.1px;font-variant-numeric:tabular-nums;color:#86590A;background:var(--yellow-l);border:1px solid var(--warn-line);border-radius:999px;padding:4px 9px}',
    '.fxf-timer.is-low{color:#B45309;border-color:#F5B86B}',
    '.fxf-timer.is-over{color:var(--ink-3);background:var(--card-soft);border-color:var(--line)}',
    'html[data-theme="dark"] .fxf-timer{color:#FACC15}',
    'html[data-theme="dark"] .fxf-timer.is-low{color:#FDBA74}',
    'html[data-theme="dark"] .fxf-timer.is-over{color:var(--ink-3)}',
    '.fxf-x{flex:0 0 30px;width:30px;height:30px;display:grid;place-items:center;font:inherit;font-size:12px;font-weight:900;color:var(--ink-2);background:var(--card-soft);border:1px solid var(--line);border-radius:10px;cursor:pointer}',
    '.fxf-x:hover,.fxf-x:active{color:var(--ink);border-color:var(--line-2)}',
    '.fxf-modes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;padding:0 16px 10px}',
    '.fxf-mode{font:inherit;font-size:11.5px;font-weight:900;letter-spacing:-.25px;padding:8px 8px;border-radius:11px;border:1.5px solid var(--line);background:var(--card-soft);color:var(--ink-2);cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.fxf-mode:hover{border-color:var(--line-2);color:var(--ink)}',
    '.fxf-mode.is-on{background:var(--blue);border-color:var(--blue);color:#fff;box-shadow:0 2px 0 var(--blue-d)}',
    'html[data-theme="dark"] .fxf-mode.is-on{color:#0F1E36}',
    '.fxf-body{padding:0 16px 14px;display:flex;flex-direction:column;gap:8px;overflow:auto;overscroll-behavior:contain}',
    '.fxf-meta{display:flex;align-items:baseline;justify-content:space-between;gap:8px;font-size:10.5px;font-weight:800;letter-spacing:-.1px;color:var(--ink-3);font-variant-numeric:tabular-nums}',
    '.fxf-meta span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.fxf-meta span:last-child{flex:0 0 auto}',
    '.fxf-bar{height:4px;border-radius:999px;background:var(--line);overflow:hidden;flex:0 0 auto}',
    '.fxf-bar>i{display:block;height:100%;width:0;border-radius:999px;background:linear-gradient(90deg,#FBBF24,#F59E0B);transition:width .3s ease}',
    '.fxf-card{position:relative;flex:0 0 auto;width:100%;height:clamp(300px,43vh,372px);perspective:1200px;cursor:pointer;outline:none;-webkit-tap-highlight-color:transparent}',
    '.fxf-card:focus-visible{outline:2px solid var(--blue);outline-offset:3px;border-radius:20px}',
    '.fxf-inner{position:absolute;inset:0;display:block;transform-style:preserve-3d;transition:transform .48s cubic-bezier(.2,.7,.2,1)}',
    '.fxf-card.is-flipped .fxf-inner{transform:rotateY(180deg)}',
    '.fxf-face{position:absolute;inset:0;display:flex;flex-direction:column;gap:8px;padding:15px 16px 13px;border-radius:20px;border:1px solid var(--line);background:var(--card);backface-visibility:hidden;-webkit-backface-visibility:hidden;text-align:left;overflow:auto;overscroll-behavior:contain;box-shadow:inset 0 1px 0 rgba(255,255,255,.35),0 12px 26px -24px rgba(15,23,42,.45)}',
    '.fxf-front{background:radial-gradient(260px 170px at 100% -20%,rgba(245,158,11,.16),transparent 70%),var(--card)}',
    '.fxf-back{transform:rotateY(180deg);background:radial-gradient(260px 170px at 0% -20%,rgba(15,30,54,.08),transparent 70%),var(--card)}',
    'html[data-theme="dark"] .fxf-front{background:radial-gradient(260px 170px at 100% -20%,rgba(251,191,36,.12),transparent 70%),var(--card)}',
    'html[data-theme="dark"] .fxf-back{background:radial-gradient(260px 170px at 0% -20%,rgba(251,191,36,.08),transparent 70%),var(--card)}',
    '.fxf-tags{display:flex;align-items:center;gap:5px;min-width:0;flex:0 0 auto}',
    '.fxf-tag{font-size:9.5px;font-weight:900;letter-spacing:-.1px;border-radius:999px;padding:3px 7px;white-space:nowrap;border:1px solid var(--line);background:var(--card-soft);color:var(--ink-3)}',
    '.fxf-tag--date{color:var(--ink-2)}',
    '.fxf-tag--topic{min-width:0;overflow:hidden;text-overflow:ellipsis}',
    '.fxf-tag--ans{color:#065F46;background:var(--green-l);border-color:#A7E3C1}',
    'html[data-theme="dark"] .fxf-tag--ans{color:#86EFAC;border-color:#1D6B42}',
    '.fxf-qlab{flex:0 0 auto;margin-top:4px;font-size:10px;font-weight:900;letter-spacing:.5px;color:var(--warn)}',
    '.fxf-item{flex:0 0 auto;font-size:clamp(19px,5.4vw,23px);font-weight:900;line-height:1.48;letter-spacing:-.6px;color:var(--ink);word-break:keep-all}',
    '.fxf-cond{flex:0 0 auto;font-size:11.5px;font-weight:700;line-height:1.6;color:var(--ink-2);word-break:keep-all;background:var(--card-soft);border:1px solid var(--line);border-radius:11px;padding:7px 9px}',
    '.fxf-cond b,.fxf-scope b,.fxf-trap b{font-weight:900;letter-spacing:-.1px;margin-right:3px}',
    '.fxf-cond b{color:var(--warn)}',
    '.fxf-ans{flex:0 0 auto;display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 6px;margin-top:4px}',
    '.fxf-ans b{font-size:clamp(32px,9vw,42px);font-weight:900;letter-spacing:-1.4px;line-height:1.08;color:var(--ink);font-variant-numeric:tabular-nums;word-break:keep-all}',
    '.fxf-ans i{font-style:normal;font-size:15px;font-weight:900;letter-spacing:-.3px;color:var(--blue-d)}',
    '.fxf-why{flex:0 0 auto;display:flex;align-items:flex-start;gap:7px;font-size:12.5px;font-weight:700;line-height:1.6;color:var(--ink-2);word-break:keep-all}',
    '.fxf-why em{flex:0 0 auto;font-style:normal;font-size:9px;font-weight:900;letter-spacing:.3px;color:#fff;background:linear-gradient(180deg,#33496B,#0F1E36);border-radius:6px;padding:3px 6px;margin-top:1px}',
    'html[data-theme="dark"] .fxf-why em{color:#0F1E36;background:linear-gradient(180deg,#FCD34D,#F59E0B)}',
    '.fxf-scope{flex:0 0 auto;font-size:10.5px;font-weight:700;line-height:1.62;color:var(--ink-3);word-break:keep-all;border-top:1px dashed var(--line-2);padding-top:8px}',
    '.fxf-scope b{color:var(--ink-2)}',
    '.fxf-trap{flex:0 0 auto;font-size:10.5px;font-weight:700;line-height:1.6;color:#86590A;word-break:keep-all;background:var(--yellow-l);border:1px solid var(--warn-line);border-radius:10px;padding:7px 9px}',
    'html[data-theme="dark"] .fxf-trap{color:#FACC15}',
    '.fxf-hint{margin-top:auto;padding-top:6px;display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:10px;font-weight:800;letter-spacing:-.1px;color:var(--ink-3);flex:0 0 auto}',
    '.fxf-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;flex:0 0 auto}',
    '.fxf-actions[hidden]{display:none}',
    '.fxf-btn{min-height:46px;font:inherit;font-size:13px;font-weight:900;letter-spacing:-.3px;border-radius:13px;cursor:pointer;border:1.5px solid var(--line-2);background:var(--card-soft);color:var(--ink-2);box-shadow:0 2px 0 var(--line);transition:transform .08s ease,box-shadow .08s ease}',
    '.fxf-btn:active{transform:translateY(1px);box-shadow:none}',
    '.fxf-btn--know{border-color:#0A7C45;background:linear-gradient(180deg,#34D399,#0FA958);color:#fff;box-shadow:0 3px 0 #0A7C45}',
    'html[data-theme="dark"] .fxf-btn--know{border-color:#2C7A4B;background:#12301F;color:#86EFAC;box-shadow:0 3px 0 #1E5B3A}',
    '.fxf-note{margin:0;font-size:10px;font-weight:700;line-height:1.6;color:var(--ink-3);word-break:keep-all;flex:0 0 auto}',
    '.fxf-loading{padding:40px 8px;text-align:center;font-size:12px;font-weight:700;color:var(--ink-3)}',
    '.fxf-error{padding:28px 6px 12px;display:flex;flex-direction:column;align-items:center;gap:10px;text-align:center}',
    '.fxf-error b{font-size:13.5px;font-weight:900;color:var(--ink)}',
    '.fxf-error p{margin:0;font-size:11.5px;font-weight:700;line-height:1.7;color:var(--ink-2);word-break:keep-all}',
    '.fxf-error button{font:inherit;font-size:12px;font-weight:900;padding:9px 14px;border-radius:11px;border:1.5px solid var(--line-2);background:var(--card-soft);color:var(--ink-2);cursor:pointer}',
    '.fxf-done{padding:22px 4px 10px;display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center}',
    '.fxf-done-ic{width:56px;height:56px;border-radius:50%;display:grid;place-items:center;font-size:26px;background:radial-gradient(circle at 30% 25%,#FEF3C7,#FDE68A);border:1px solid var(--warn-line)}',
    '.fxf-done b{font-size:18px;font-weight:900;letter-spacing:-.5px;color:var(--ink)}',
    '.fxf-done p{margin:0;font-size:12px;font-weight:700;line-height:1.7;color:var(--ink-2);word-break:keep-all}',
    '.fxf-done-acts{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin-top:8px;width:100%}',
    '.fxf-done-acts button{flex:1 1 140px;min-height:42px;font:inherit;font-size:12px;font-weight:900;border-radius:12px;cursor:pointer;padding:0 12px;border:1.5px solid var(--line-2);background:var(--card-soft);color:var(--ink-2)}',
    '.fxf-done-acts button:first-child{border-color:var(--blue);background:var(--blue);color:#fff}',
    'html[data-theme="dark"] .fxf-done-acts button:first-child{color:#0F1E36}',
    '.fxf-x:focus-visible,.fxf-mode:focus-visible,.fxf-btn:focus-visible,.fxf-done-acts button:focus-visible,.fxf-error button:focus-visible{outline:2px solid var(--blue);outline-offset:2px}',
    '@media (max-width:560px){.fxf{padding:10px;align-items:flex-end}.fxf-panel{max-height:calc(100dvh - 20px);border-radius:18px}.fxf-head{padding:12px 13px 8px}.fxf-modes{padding:0 13px 8px}.fxf-body{padding:0 13px 12px}.fxf-card{height:clamp(300px,45vh,372px)}}',
    '@media (prefers-reduced-motion:reduce){.fxf-inner{transition:none}}'
  ].join("\n");

  function ensureStyle() {
    if (document.getElementById("fxfStyle")) return;
    var s = document.createElement("style");
    s.id = "fxfStyle";
    s.textContent = CSS;
    document.head.appendChild(s);
  }

  /* ── 껍데기 ─────────────────────────────────────────────── */
  function paintShell() {
    if (st.el) return st.el;
    ensureStyle();
    var wrap = document.createElement("div");
    wrap.className = "fxf";
    wrap.id = "fxfRoot";
    wrap.hidden = true;
    wrap.innerHTML =
      '<div class="fxf-bg" data-fxf-close></div>' +
      '<div class="fxf-panel" role="dialog" aria-modal="true" aria-labelledby="fxfTitle">' +
        '<div class="fxf-head">' +
          '<h2 id="fxfTitle">⚡ 3분 컷 핵심 수치</h2>' +
          '<span class="fxf-timer" id="fxfTimer" aria-label="남은 시간">3:00</span>' +
          '<button type="button" class="fxf-x" data-fxf-close aria-label="닫기">✕</button>' +
        '</div>' +
        '<div class="fxf-modes" role="group" aria-label="출제 범위">' +
          '<button type="button" class="fxf-mode is-on" data-fxf-mode="today" aria-pressed="true">최근 + 누적 20장</button>' +
          '<button type="button" class="fxf-mode" data-fxf-mode="all" aria-pressed="false">누적 랜덤 20장</button>' +
        '</div>' +
        '<div class="fxf-body">' +
          '<div class="fxf-meta"><span id="fxfScope"></span><span id="fxfCount" aria-live="polite"></span></div>' +
          '<div class="fxf-bar" aria-hidden="true"><i id="fxfBar"></i></div>' +
          '<div id="fxfStage"></div>' +
          '<div class="fxf-actions" id="fxfActions">' +
            '<button type="button" class="fxf-btn fxf-btn--again" data-fxf-act="again">다시 볼래요</button>' +
            '<button type="button" class="fxf-btn fxf-btn--know" data-fxf-act="know">외웠어요</button>' +
          '</div>' +
          '<p class="fxf-note" id="fxfNote">라디오 회차의 핵심 수치를 3분 안에 훑습니다. 카드를 누르면 정답과 WHY가 나옵니다.</p>' +
        '</div>' +
      '</div>';
    document.body.appendChild(wrap);
    st.el = wrap;

    wrap.addEventListener("click", function (ev) {
      var t = ev.target;
      if (!t || !t.closest) return;
      if (t.closest("[data-fxf-close]")) { close(); return; }
      var mb = t.closest("[data-fxf-mode]");
      if (mb) {
        var m = mb.getAttribute("data-fxf-mode");
        if (m && (m !== st.mode || st.done)) startDeck(m);
        return;
      }
      if (t.closest("#fxfCard")) { flip(); return; }
      var act = t.closest("[data-fxf-act]");
      if (act) {
        var a = act.getAttribute("data-fxf-act");
        if (a === "know") know();
        else if (a === "again") again();
        return;
      }
      if (t.closest("[data-fxf-restart]")) { startDeck(st.mode || "today"); return; }
      if (t.closest("[data-fxf-retry]")) { render(); loadData(); return; }
    });
    wrap.addEventListener("keydown", function (ev) {
      if ((ev.key === "Enter" || ev.key === " ") && ev.target && ev.target.id === "fxfCard") {
        ev.preventDefault();
        flip();
      }
    });
    return wrap;
  }

  /* ── 카드 ──────────────────────────────────────────────── */
  function cardHtml(c) {
    var cond = safeCond(c.scope, c.value);
    var topic = topicShort(c.topic);
    return '<div class="fxf-card" id="fxfCard" role="button" tabindex="0" aria-label="질문 카드 — 눌러서 정답 보기">' +
      '<span class="fxf-inner">' +
        '<span class="fxf-face fxf-front" id="fxfFront">' +
          '<span class="fxf-tags">' +
            '<span class="fxf-tag fxf-tag--date">' + h(shortDate(c.date)) + '</span>' +
            (topic ? '<span class="fxf-tag fxf-tag--topic">' + h(topic) + '</span>' : '') +
          '</span>' +
          '<span class="fxf-qlab">Q · 핵심 수치</span>' +
          '<span class="fxf-item">' + h(c.item) + '</span>' +
          (cond ? '<span class="fxf-cond"><b>조건</b>' + h(cond) + '</span>' : '') +
          '<span class="fxf-hint"><span>탭하면 정답</span><span aria-hidden="true">🔄</span></span>' +
        '</span>' +
        '<span class="fxf-face fxf-back" id="fxfBack" aria-hidden="true">' +
          '<span class="fxf-tags">' +
            '<span class="fxf-tag fxf-tag--date">' + h(shortDate(c.date)) + '</span>' +
            '<span class="fxf-tag fxf-tag--ans">A · 정답</span>' +
          '</span>' +
          '<span class="fxf-ans"><b>' + h(c.value) + '</b><i>' + h(c.unit) + '</i></span>' +
          (c.why ? '<span class="fxf-why"><em>WHY</em><span>' + h(c.why) + '</span></span>' : '') +
          (c.scope ? '<span class="fxf-scope"><b>조건</b>' + h(c.scope) + '</span>' : '') +
          (c.trap ? '<span class="fxf-trap"><b>⚠ 함정</b>' + h(c.trap) + '</span>' : '') +
          '<span class="fxf-hint"><span>다시 탭하면 질문</span><span aria-hidden="true">↩</span></span>' +
        '</span>' +
      '</span>' +
    '</div>';
  }

  function render() {
    if (!st.el) return;
    var root = st.el;
    var isToday = st.todayDate === todayKey();
    var todayBtn = root.querySelector('[data-fxf-mode="today"]');
    if (todayBtn) todayBtn.textContent = (isToday ? "오늘" : "최근") + " + 누적 20장";
    var modes = root.querySelectorAll("[data-fxf-mode]");
    for (var i = 0; i < modes.length; i++) {
      var on = modes[i].getAttribute("data-fxf-mode") === st.mode;
      modes[i].className = "fxf-mode" + (on ? " is-on" : "");
      modes[i].setAttribute("aria-pressed", on ? "true" : "false");
    }

    var stage = $("fxfStage");
    var actions = $("fxfActions");
    var note = $("fxfNote");
    var scope = $("fxfScope");
    var count = $("fxfCount");
    var bar = $("fxfBar");
    if (!stage) return;

    if (st.done) {
      if (scope) scope.textContent = st.mode === "all" ? "누적 랜덤" : "최근 회차 + 누적";
      if (count) count.textContent = "완료";
      if (bar) bar.style.width = "100%";
      actions.hidden = true;
      var leftMs = Math.max(0, st.timerLeft || 0);
      var ls = Math.ceil(leftMs / 1000);
      var leftTxt = st.timerLeft > 0 ? ("남은 시간 " + Math.floor(ls / 60) + ":" + (ls % 60 < 10 ? "0" : "") + (ls % 60)) : "3분이 지났어요";
      stage.innerHTML =
        '<div class="fxf-done">' +
          '<span class="fxf-done-ic" aria-hidden="true">🎯</span>' +
          '<b>3분 컷 완료!</b>' +
          '<p>' + st.total + '장 가운데 ' + st.mastered + '장을 외웠어요.' +
            (st.again ? ' <b>다시 볼래요</b>로 ' + st.again + '번 더 봤습니다.' : '') + '<br />' + h(leftTxt) + '</p>' +
          '<div class="fxf-done-acts">' +
            '<button type="button" data-fxf-restart>같은 범위로 한 번 더</button>' +
            '<button type="button" data-fxf-mode="all">누적 랜덤 20장</button>' +
          '</div>' +
        '</div>';
      if (note) note.textContent = "외운 카드는 이번 3분 컷에서만 셉니다. 새로운 회차가 올라오면 오늘 회차 카드가 바뀝니다.";
      return;
    }

    if (!st.loaded) {
      actions.hidden = true;
      if (scope) scope.textContent = "";
      if (count) count.textContent = "";
      if (bar) bar.style.width = "0";
      stage.innerHTML = st.failed
        ? '<div class="fxf-error"><b>핵심 수치를 불러오지 못했어요</b>' +
          '<p>인터넷 연결을 확인한 뒤 다시 시도해 주세요. 한 번 열어 둔 회차는 오프라인에서도 열립니다.</p>' +
          '<button type="button" data-fxf-retry>다시 불러오기</button></div>'
        : '<p class="fxf-loading">라디오의 핵심 수치를 모으는 중…</p>';
      if (note) note.textContent = "라디오 회차의 핵심 수치를 3분 안에 훑습니다. 카드를 누르면 정답과 WHY가 나옵니다.";
      return;
    }

    var cur = st.deck[0];
    if (!cur) {
      st.done = true;
      render();
      return;
    }
    actions.hidden = false;
    if (scope) {
      scope.textContent = st.mode === "all"
        ? "전체 누적 " + st.cards.length + "장 중 랜덤 " + st.total + "장"
        : (isToday ? "오늘 회차" : "최근 회차") + " " + shortDate(st.todayDate) + " + 누적 · " + st.total + "장";
    }
    if (count) count.textContent = "남은 " + st.deck.length + "장 · 외운 " + st.mastered + "장";
    if (bar) bar.style.width = (st.total ? Math.round(st.mastered / st.total * 100) : 0) + "%";
    stage.innerHTML = cardHtml(cur);
    if (note) {
      note.textContent = st.total < 20 ? "현재 불러온 원자료로 " + st.total + "장만 제공할 수 있습니다." : st.mode === "all" ? "기존 라디오 수치 카드에서 무작위 20장을 골랐습니다." : "최근 회차 카드부터 보고 이전 회차를 보태 20장을 공부합니다.";
    }
  }

  function flip() {
    if (!st.el || !st.deck.length || st.done) return;
    var card = $("fxfCard");
    if (!card) return;
    st.flipped = !st.flipped;
    card.classList.toggle("is-flipped", st.flipped);
    var front = $("fxfFront"), back = $("fxfBack");
    if (front) front.setAttribute("aria-hidden", st.flipped ? "true" : "false");
    if (back) back.setAttribute("aria-hidden", st.flipped ? "false" : "true");
    card.setAttribute("aria-label", st.flipped ? "정답 카드 — 다시 누르면 질문" : "질문 카드 — 눌러서 정답 보기");
  }

  function know() {
    if (!st.deck.length || st.done) return;
    st.deck.shift();
    st.mastered++;
    st.flipped = false;
    if (!st.deck.length) {
      st.done = true;
      stopTimer();
      paintTimer();
    }
    render();
  }

  function again() {
    if (!st.deck.length || st.done) return;
    var c = st.deck.shift();
    st.deck.push(c);
    st.again++;
    st.flipped = false;
    render();
  }

  /* ── 타이머 ─────────────────────────────────────────────── */
  function paintTimer() {
    var el = $("fxfTimer");
    if (!el) return;
    var left = st.timerLeft == null ? 0 : st.timerLeft;
    var s = Math.max(0, Math.ceil(left / 1000));
    var mm = Math.floor(s / 60), ss = s % 60;
    el.textContent = (s < 10 ? "0" : "") + mm + ":" + (ss < 10 ? "0" : "") + ss;
    el.className = "fxf-timer" + (left <= 0 ? " is-over" : (left <= 30000 ? " is-low" : ""));
    el.title = left <= 0 ? "3분이 지났습니다 — 남은 카드는 마저 봐도 좋아요" : "3분 컷 참고 타이머";
  }
  function stopTimer() {
    if (st.timerId) { clearInterval(st.timerId); st.timerId = null; }
  }
  function startTimer(ms) {
    stopTimer();
    st.timerEnd = Date.now() + ms;
    st.timerLeft = ms;
    paintTimer();
    st.timerId = setInterval(function () {
      st.timerLeft = Math.max(0, st.timerEnd - Date.now());
      paintTimer();
      if (st.timerLeft <= 0) { stopTimer(); }
    }, 250);
  }

  /* ── 덱 ────────────────────────────────────────────────── */
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function chooseDeck(mode, cards, date) {
    var source = mode === "all" ? shuffle(cards) : cards.slice().sort(function (a, b) {
      return Number(b.date === date) - Number(a.date === date) || b.date.localeCompare(a.date);
    });
    var used = new Set();
    return source.filter(function (c) {
      var k = String(c.item || "").normalize("NFKC").trim().replace(/\s+/g, "").toLowerCase();
      if (!k || !String(c.value == null ? "" : c.value).trim() || used.has(k)) return false;
      used.add(k);
      return true;
    }).slice(0, 20);
  }
  function startDeck(mode) {
    if (!st.loaded) { render(); return; }
    st.mode = (mode === "all") ? "all" : "today";
    var deck = chooseDeck(st.mode, st.cards, st.todayDate);
    st.deck = deck;
    st.total = deck.length;
    st.mastered = 0;
    st.again = 0;
    st.flipped = false;
    st.done = false;
    startTimer(180000);
    render();
  }

  /* ── 열기·닫기 ──────────────────────────────────────────── */
  function lockScroll(on) {
    try {
      document.documentElement.style.overflow = on ? "hidden" : "";
      document.body.style.overflow = on ? "hidden" : "";
    } catch (e) {}
  }
  function open() {
    var el = paintShell();
    st.lastFocus = document.activeElement;
    el.hidden = false;
    st.open = true;
    lockScroll(true);
    if (st.loaded) startDeck("today");
    else render();
    if (!st.loading) {
      loadData().then(function () {
        if (st.open && !st.loaded) render();
      });
    }
    var x = el.querySelector(".fxf-x");
    if (x) { try { x.focus(); } catch (e) {} }
  }
  function close() {
    if (!st.el) return;
    st.el.hidden = true;
    st.open = false;
    stopTimer();
    lockScroll(false);
    if (st.lastFocus && st.lastFocus.focus) { try { st.lastFocus.focus(); } catch (e) {} }
  }

  document.addEventListener("click", function (ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var btn = t.closest("[data-fx-flash-open]");
    if (!btn) return;
    ev.preventDefault();
    open();
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && st.open) { close(); }
  });

  window.FXFlashcard = {
    open: open,
    close: close,
    reload: function () { st.loaded = false; st.deck = []; st.done = false; loadData(); }
  };
})();
