/* ============================================================
   assets/fx-flashcard.js — 오늘 공개 교안의 플래시암기 20장
   홈 최신 판본과 일치하고 승인된 당일 덱만 표시합니다.
   순서/섞기 모두 같은 20장; 라디오·이전 교안·로컬 캐시 미사용.
   ============================================================ */
(function () {
  "use strict";

  var TZ = 9 * 3600 * 1000;
  var base = new URL("./", location.href);
  var lessonPath = /^(?:special\/(sp-\d{2})|regular\/(v5-l001|(?:12w-d|renew-|pe-r20261229-d)(?:0[1-9]|[1-6]\d|7[0-2])))\.html(?:#[a-zA-Z0-9_-]+)?$/;
  var shaPattern = /^[0-9a-f]{64}$/;
  var missing = new Error("not-published");

  var st = {
    open: false,
    loading: false,
    loaded: false,
    failed: "",
    request: 0,
    dayTimer: null,
    cards: [],
    todayDate: "",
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
  function fetchLive(path) {
    return fetch(new URL(path, base), {
      cache: "no-store",
      headers: { "X-FQ-Flash-Live": "1" },
      redirect: "error"
    }).then(function (r) {
      if (r.status === 404 || r.status === 410) throw missing;
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r;
    });
  }
  function json(path) {
    return fetchLive(path).then(function (r) {
      return r.json().catch(function () { throw missing; });
    });
  }
  function hexDigest(bytes) {
    if (!globalThis.crypto?.subtle) throw new Error("secure-connection-required");
    return globalThis.crypto.subtle.digest("SHA-256", bytes).then(function (digest) {
      return Array.from(new Uint8Array(digest), function (b) {
        return b.toString(16).padStart(2, "0");
      }).join("");
    });
  }
  function sameHomeEdition(date, lesson) {
    var mast = document.querySelector(".ed-frontpage-mast time");
    var heading = document.querySelector(".ed-frontpage-story h1");
    return !mast || !heading ||
      (mast.dateTime === date && heading.textContent === lesson.title.trim().slice(0, 120));
  }
  function validateBank(bank, date, row, id) {
    var time = bank && bank.publishedAt;
    if (!bank || bank.schema !== "fire-quiz/lesson-flashcards@1" || bank.status !== "approved" ||
        bank.date !== date || bank.lessonId !== id || bank.lessonHref !== row.href ||
        bank.lessonSha256 !== row.lessonSha256 ||
        typeof time !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00$/.test(time) ||
        time.slice(0, 10) !== date || !Number.isFinite(Date.parse(time)) || Date.parse(time) > Date.now() ||
        !Array.isArray(bank.cards) || bank.cards.length !== 20) throw missing;
    var ids = new Set(), stems = new Set();
    return bank.cards.map(function (card) {
      if (!card || !/^[a-zA-Z0-9_-]{1,48}$/.test(card.id || "") || ids.has(card.id)) throw missing;
      var out = { id: card.id, date: date, topic: row.title };
      ["item", "value", "why", "source", "unit", "scope", "trap"].forEach(function (key, i) {
        var text = card[key];
        if ((key === "why" || i >= 4) && text == null) text = "";
        if (typeof text !== "string" || text.length > 1200 || ((key === "item" || key === "value" || key === "source") && !text.trim())) throw missing;
        out[key] = text.trim();
      });
      var stem = out.item.normalize("NFKC").toLowerCase().replace(/\s+/g, "");
      if (stems.has(stem)) throw missing;
      ids.add(card.id);stems.add(stem);
      return out;
    });
  }
  function loadData() {
    var date = todayKey(), request = ++st.request;
    st.todayDate = date;
    st.loading = true;
    st.loaded = false;
    st.failed = "";
    st.cards = [];
    st.deck = [];
    st.done = false;
    stopTimer();
    st.timerLeft = 180000;
    paintTimer();
    render();
    return json("data/home-lesson.json").then(function (meta) {
      var row = meta && meta.schema === "fire-quiz/home-lesson@1" && (meta.featured?.[date] || meta.lessons?.[date]);
      var match = row && typeof row.href === "string" && row.href.match(lessonPath);
      var routeId = match && (match[1] || match[2]);
      if (!routeId || typeof row.title !== "string" || !row.title.trim() || !shaPattern.test(row.lessonSha256 || "")) throw missing;
      // Regular routes are numbered 12w-dNN, while the approved package uses week/day IDs (six lessons per week).
      // Allow only these exact, deterministic identifiers; the bank, date, approval and lesson SHA remain mandatory.
      var ids = [routeId], number = /^12w-d(\d{2})$/.exec(routeId);
      if (number) {
        var n = Number(number[1]);
        ids.unshift("w" + String(Math.ceil(n / 6)).padStart(2, "0") + "-d" + String((n - 1) % 6 + 1).padStart(2, "0"));
      }
      var id = ids.find(function (candidate) {
        return row.flashcards === "data/flashcards/" + date + "-" + candidate.replace(/^sp-/, "sp") + ".json";
      });
      if (!id) throw missing;
      // These two files may land at different times on static hosting. Verify
      // the live lesson bytes before showing a single card.
      return json(row.flashcards).then(function (bank) {
        var cards = validateBank(bank, date, row, id);
        return fetchLive(row.href.split("#")[0]).then(function (r) { return r.arrayBuffer(); })
          .then(hexDigest).then(function (hash) {
            if (hash !== row.lessonSha256) throw missing;
            if (!sameHomeEdition(date, row)) throw missing;
            return cards;
          });
      });
    }).then(function (cards) {
      if (request !== st.request || date !== todayKey()) return;
      st.cards = cards;
      st.loaded = true;
    }).catch(function (e) {
      if (request === st.request) st.failed = e === missing ? "missing" : "network";
    }).then(function () {
      if (request !== st.request) return;
      st.loading = false;
      if (!st.open) return;
      if (date !== todayKey()) { loadData(); return; }
      if (st.loaded) startDeck(st.mode);
      else render();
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
    '.fxf-ans.is-long b{font-size:clamp(19px,5.5vw,24px);line-height:1.35;overflow-wrap:anywhere}',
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
          '<h2 id="fxfTitle">⚡ 오늘 교안 플래시암기</h2>' +
          '<span class="fxf-timer" id="fxfTimer" aria-label="남은 시간">3:00</span>' +
          '<button type="button" class="fxf-x" data-fxf-close aria-label="닫기">✕</button>' +
        '</div>' +
        '<div class="fxf-modes" role="group" aria-label="카드 순서">' +
          '<button type="button" class="fxf-mode is-on" data-fxf-mode="today" aria-pressed="true">교안 순서 · 20장</button>' +
          '<button type="button" class="fxf-mode" data-fxf-mode="all" aria-pressed="false">순서 섞기 · 20장</button>' +
        '</div>' +
        '<div class="fxf-body">' +
          '<div class="fxf-meta"><span id="fxfScope"></span><span id="fxfCount" aria-live="polite"></span></div>' +
          '<div class="fxf-bar" aria-hidden="true"><i id="fxfBar"></i></div>' +
          '<div id="fxfStage"></div>' +
          '<div class="fxf-actions" id="fxfActions">' +
            '<button type="button" class="fxf-btn fxf-btn--again" data-fxf-act="again">다시 볼래요</button>' +
            '<button type="button" class="fxf-btn fxf-btn--know" data-fxf-act="know">외웠어요</button>' +
          '</div>' +
          '<p class="fxf-note" id="fxfNote">오늘 공개 교안의 승인 카드만 열립니다.</p>' +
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
          '<span class="fxf-qlab">Q · 핵심 개념</span>' +
          '<span class="fxf-item">' + h(c.item) + '</span>' +
          (cond ? '<span class="fxf-cond"><b>조건</b>' + h(cond) + '</span>' : '') +
          '<span class="fxf-hint"><span>탭하면 정답</span><span aria-hidden="true">🔄</span></span>' +
        '</span>' +
        '<span class="fxf-face fxf-back" id="fxfBack" aria-hidden="true">' +
          '<span class="fxf-tags">' +
            '<span class="fxf-tag fxf-tag--date">' + h(shortDate(c.date)) + '</span>' +
            '<span class="fxf-tag fxf-tag--ans">A · 정답</span>' +
          '</span>' +
          '<span class="fxf-ans' + (Array.from(c.value).length > 18 ? ' is-long' : '') + '"><b>' + h(c.value) + '</b><i>' + h(c.unit) + '</i></span>' +
          (c.why ? '<span class="fxf-why"><em>WHY</em><span>' + h(c.why) + '</span></span>' : '') +
          (c.scope ? '<span class="fxf-scope"><b>조건</b>' + h(c.scope) + '</span>' : '') +
          (c.trap ? '<span class="fxf-trap"><b>⚠ 함정</b>' + h(c.trap) + '</span>' : '') +
          '<span class="fxf-scope"><b>교안 근거</b>' + h(c.source) + '</span>' +
          '<span class="fxf-hint"><span>다시 탭하면 질문</span><span aria-hidden="true">↩</span></span>' +
        '</span>' +
      '</span>' +
    '</div>';
  }

  function render() {
    if (!st.el) return;
    var root = st.el;
    var modes = root.querySelectorAll("[data-fxf-mode]");
    for (var i = 0; i < modes.length; i++) {
      var on = modes[i].getAttribute("data-fxf-mode") === st.mode;
      modes[i].className = "fxf-mode" + (on ? " is-on" : "");
      modes[i].setAttribute("aria-pressed", on ? "true" : "false");
      modes[i].disabled = !st.loaded;
    }

    var stage = $("fxfStage");
    var actions = $("fxfActions");
    var note = $("fxfNote");
    var scope = $("fxfScope");
    var count = $("fxfCount");
    var bar = $("fxfBar");
    if (!stage) return;

    if (st.done) {
      if (scope) scope.textContent = st.mode === "all" ? "오늘 교안 · 섞은 순서" : "오늘 교안 · 원래 순서";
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
            '<button type="button" data-fxf-mode="all">순서 섞기 · 20장</button>' +
          '</div>' +
        '</div>';
      if (note) note.textContent = "외운 장수는 이번 학습에서만 셉니다. 순서를 바꿔도 같은 20장입니다.";
      return;
    }

    if (!st.loaded) {
      actions.hidden = true;
      if (scope) scope.textContent = "";
      if (count) count.textContent = "";
      if (bar) bar.style.width = "0";
      stage.innerHTML = st.failed
        ? '<div class="fxf-error"><b>' +
          (st.failed === "missing" ? "오늘 교안 카드가 아직 공개되지 않았어요" : "오늘 교안 카드를 확인하지 못했어요") +
          '</b><p>' + (st.failed === "missing" ? "오늘 공개된 교안과 일치하는 승인 카드 20장이 준비되면 열립니다." :
          "인터넷 연결을 확인한 뒤 다시 시도해 주세요.") +
          '</p><button type="button" data-fxf-retry>다시 확인</button></div>'
        : '<p class="fxf-loading">오늘 공개된 교안과 카드를 확인 중…</p>';
      if (note) note.textContent = "이전 교안이나 라디오 카드는 섞지 않습니다.";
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
      scope.textContent = shortDate(st.todayDate) + " 오늘 교안 · " + (st.mode === "all" ? "섞은 순서" : "20장");
    }
    if (count) count.textContent = "남은 " + st.deck.length + "장 · 외운 " + st.mastered + "장";
    if (bar) bar.style.width = (st.total ? Math.round(st.mastered / st.total * 100) : 0) + "%";
    stage.innerHTML = cardHtml(cur);
    if (note) {
      note.textContent = "오늘 교안의 20장입니다. 뒤집으면 정답, 이유와 교안 근거가 나옵니다.";
    }
  }

  function flip() {
    if (st.todayDate !== todayKey()) { checkDay(); return; }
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
    if (st.todayDate !== todayKey()) { checkDay(); return; }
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
    if (st.todayDate !== todayKey()) { checkDay(); return; }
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
  function startDeck(mode) {
    if (!st.loaded) { render(); return; }
    if (st.todayDate !== todayKey()) { loadData(); return; }
    st.mode = (mode === "all") ? "all" : "today";
    var deck = st.mode === "all" ? shuffle(st.cards) : st.cards.slice();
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
    st.mode = "today";
    loadData();
    if (st.dayTimer) clearInterval(st.dayTimer);
    st.dayTimer = setInterval(checkDay, 1000);
    var x = el.querySelector(".fxf-x");
    if (x) { try { x.focus(); } catch (e) {} }
  }
  function close() {
    if (!st.el) return;
    st.el.hidden = true;
    st.open = false;
    if (st.dayTimer) { clearInterval(st.dayTimer); st.dayTimer = null; }
    stopTimer();
    lockScroll(false);
    if (st.lastFocus && st.lastFocus.focus) { try { st.lastFocus.focus(); } catch (e) {} }
  }

  function checkDay() {
    if (st.open && st.todayDate !== todayKey()) loadData();
  }
  window.addEventListener("pageshow", checkDay);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) checkDay(); });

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
    reload: loadData
  };
})();
