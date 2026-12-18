/* ============================================================
   assets/fx-weak-note.js — 내 오답 · 약점 노트 (2026-12-16)
   ------------------------------------------------------------
   화안기(index.html) · 기술사(pe.html)에서 쌓인 **틀린 문제**를 한 화면에
   모아 보는 공용 패널입니다. 다른 기기에서 푼 기록까지 보이도록
   Supabase(quiz_sync)의 두 payload 도 함께 읽고, 이 기기 저장소
   (fire_quiz_wrong_v1 · fire_pe_wrong_v1)와 키(round::id)로 합칩니다.

   · 새 저장소를 만들지 않습니다 — 읽기 전용입니다.
   · 단원(studySection)별 오답 횟수를 세어 '자주 틀리는 단원'을 보여 주고,
     단원을 누르면 아래 목록이 그 단원만 남습니다.
   · [틀린 문제만 다시 풀기]는 각 페이지의 기존 [📌 틀린 문제] 탭을 엽니다
     (?review=1 · ?round=회차).

   쓰는 쪽: <script src="assets/fx-weak-note.js?v=1" defer></script>
            <button type="button" data-fx-weak-open>내 오답 · 약점 노트</button>
   ============================================================ */
(function () {
  "use strict";

  var SYNC_URL = "https://rodxhpayhngqnovhkvdu.supabase.co";
  var SYNC_KEY = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK";
  var REST = SYNC_URL + "/rest/v1/quiz_sync";
  function fxsync(key) { return window.fxSyncKey ? window.fxSyncKey(key) : key; }

  var STORES = [
    { page: "index", name: "화안기", href: "./?review=1", localKey: "fire_quiz_wrong_v1", syncKey: fxsync("yooninsu1_fire_quiz_v1") },
    { page: "pe", name: "기술사", href: "pe.html?review=1", localKey: "fire_pe_wrong_v1", syncKey: fxsync("yooninsu1_fire_pe_v1") }
  ];
  var SECTIONS_URL = "data/study-days.json?v=1";
  var SECTIONS_STORE = "fxwn_days_v1";
  var LIST_LIMIT = 6;

  var st = {
    open: false,
    loading: false,
    loaded: false,
    items: [],
    sections: {},     // { "20.1": { title, round } }
    unit: "all",
    expanded: false,
    el: null,
    lastFocus: null
  };

  function $(id) { return document.getElementById(id); }
  function h(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function num(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function readJson(key, fallback) {
    try {
      var raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (e) { return fallback; }
  }
  function tsOf(it) {
    if (!it) return 0;
    if (it.ts) return num(it.ts);
    var m = String(it.round || it.key || "").match(/\d{4}-\d{2}-\d{2}/);
    if (!m) return 0;
    var t = Date.parse(m[0] + "T00:00:00+09:00");
    return isNaN(t) ? 0 : t;
  }
  function roundOf(it) {
    if (it.round) return String(it.round);
    return String(it.key || "").split("::")[0];
  }
  function dateOf(round) {
    var m = String(round).match(/\d{4}-\d{2}-\d{2}/);
    return m ? m[0] : "";
  }
  function fmtDate(d) {
    if (!d) return "";
    return d.slice(5, 7) + "." + d.slice(8, 10);
  }
  function srcOf(page) {
    for (var i = 0; i < STORES.length; i++) if (STORES[i].page === page) return STORES[i];
    return STORES[0];
  }

  /* ── 데이터 ─────────────────────────────────────────────── */
  function loadLocal(store) {
    var list = readJson(store.localKey, []);
    if (!Array.isArray(list)) return [];
    var out = [];
    list.forEach(function (it) {
      if (!it || !it.key) return;
      out.push(normalize(it, store.page));
    });
    return out;
  }
  function normalize(it, page) {
    var round = roundOf(it);
    return {
      key: String(it.key || (round + "::" + it.id)),
      page: page,
      round: round,
      id: it.id,
      ts: tsOf(it),
      ref: String(it.ref || ""),
      section: String(it.studySection || "").trim(),
      prompt: String(it.prompt || ""),
      userAnswer: String(it.userAnswerText || it.userAns || "").trim()
    };
  }
  function loadRemote(store) {
    if (typeof fetch !== "function") return Promise.resolve(null);
    var url = REST + "?sync_key=eq." + encodeURIComponent(store.syncKey) + "&select=payload";
    return fetch(url, {
      headers: { apikey: SYNC_KEY, Authorization: "Bearer " + SYNC_KEY },
      cache: "no-store"
    }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (rows) {
      var row = Array.isArray(rows) && rows.length ? rows[0] : null;
      var p = row && row.payload;
      return p && typeof p === "object" ? p : null;
    }).catch(function () { return null; });
  }

  /* 두 곳(이 기기·서버)의 오답을 키로 합친다. 지운 항목(tombstone)은 뺀다. */
  function mergeAll(payloads) {
    var map = {};
    var deleted = {};
    payloads.forEach(function (p) {
      if (!p) return;
      Object.keys(p.deleted || {}).forEach(function (k) {
        var t = num(p.deleted[k]);
        if (t > (deleted[k] || 0)) deleted[k] = t;
      });
    });
    function put(nit) {
      if (!nit || !nit.key) return;
      var dead = deleted["wrong:" + nit.key];
      if (dead && nit.ts && nit.ts <= dead) return;
      var cur = map[nit.key];
      if (!cur || cur.ts < nit.ts) map[nit.key] = nit;
    }
    payloads.forEach(function (p) {
      if (!p) return;
      if (Array.isArray(p.__local)) p.__local.forEach(put);
      if (Array.isArray(p.wrong)) {
        p.wrong.forEach(function (it) {
          if (it && it.key) put(normalize(it, p.__page || "index"));
        });
      }
    });
    var list = Object.keys(map).map(function (k) { return map[k]; });
    list.sort(function (a, b) { return b.ts - a.ts; });
    return list;
  }

  function loadSections() {
    var cached = readJson(SECTIONS_STORE, null);
    if (cached && cached.rounds) { applySections(cached); return Promise.resolve(); }
    if (typeof fetch !== "function") return Promise.resolve();
    return fetch(SECTIONS_URL, { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d) return;
        try { localStorage.setItem(SECTIONS_STORE, JSON.stringify({ rounds: d.rounds || [] })); } catch (e) {}
        applySections(d);
      })
      .catch(function () {});
  }
  /* data/study-days.json — 회차마다 단원 번호·제목만 담은 가벼운 목록(15 KB) */
  function applySections(d) {
    var map = {};
    (d.rounds || []).forEach(function (r) {
      (r.units || []).forEach(function (u) {
        var n = String(u.num || "").trim();
        if (!n) return;
        if (!map[n]) map[n] = { title: String(u.title || ""), round: String(r.round || "") };
      });
    });
    st.sections = map;
  }

  function unitsOf(items) {
    var agg = {};
    items.forEach(function (it) {
      var k = it.section || "?";
      var row = agg[k] || (agg[k] = { num: k, count: 0, last: 0, pages: {}, tops: {} });
      row.count++;
      row.last = Math.max(row.last, it.ts);
      row.pages[it.page] = (row.pages[it.page] || 0) + 1;
      if (it.ref) row.tops[it.ref] = (row.tops[it.ref] || 0) + 1;
    });
    var list = Object.keys(agg).map(function (k) { return agg[k]; });
    list.forEach(function (r) {
      r.top = Object.keys(r.tops).sort(function (a, b) { return r.tops[b] - r.tops[a]; })[0] || "";
      var meta = st.sections[r.num];
      r.title = meta ? meta.title : "";
      r.round = meta ? meta.round : "";
    });
    /* 단원 번호가 붙은 문제를 먼저 — 옛 기록(단원 미지정)이 1위를 차지해
       '자주 틀리는 단원'의 뜻이 흐려지지 않게 맨 뒤로 보낸다. */
    list.sort(function (a, b) {
      var ka = a.num !== "?" ? 1 : 0, kb = b.num !== "?" ? 1 : 0;
      if (ka !== kb) return kb - ka;
      return b.count - a.count || b.last - a.last;
    });
    return list;
  }

  /* ── 스타일 (fx.css 토큰만 쓴다 — 페이지 CSS 버전을 건드리지 않도록) ── */
  var CSS = [
    '.fxwn{position:fixed;inset:0;z-index:9998;display:flex;align-items:center;justify-content:center;padding:18px}',
    '.fxwn[hidden]{display:none}',
    '.fxwn-bg{position:absolute;inset:0;background:rgba(9,15,28,.52)}',
    '.fxwn-panel{position:relative;width:100%;max-width:660px;max-height:calc(100dvh - 36px);display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:20px;box-shadow:0 24px 60px -26px rgba(15,23,42,.5);overflow:hidden}',
    '.fxwn-head{display:flex;align-items:center;gap:10px;padding:14px 16px 12px;border-bottom:1px solid var(--line)}',
    '.fxwn-head h2{margin:0;font-size:15px;font-weight:900;letter-spacing:-.45px;color:var(--ink)}',
    '.fxwn-count{margin-left:auto;font-size:10.5px;font-weight:800;color:var(--ink-3);letter-spacing:-.1px;font-variant-numeric:tabular-nums;white-space:nowrap}',
    '.fxwn-x{flex:0 0 30px;width:30px;height:30px;display:grid;place-items:center;font:inherit;font-size:12px;font-weight:900;color:var(--ink-2);background:var(--card-soft);border:1px solid var(--line);border-radius:10px;cursor:pointer}',
    '.fxwn-x:hover,.fxwn-x:active{color:var(--ink);border-color:var(--line-2)}',
    '.fxwn-x:focus-visible,.fxwn-unit:focus-visible,.fxwn-go:focus-visible,.fxwn-all:focus-visible,.fxwn-more:focus-visible,.fxwn-igo:focus-visible{outline:2px solid var(--blue);outline-offset:2px}',
    '.fxwn-body{overflow:auto;overscroll-behavior:contain;padding:14px 16px 16px;display:flex;flex-direction:column;gap:14px}',
    '.fxwn-acts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}',
    '.fxwn-go{display:inline-flex;align-items:center;justify-content:center;gap:5px;padding:10px 12px;border-radius:12px;border:1.5px solid transparent;font-size:12px;font-weight:900;letter-spacing:-.3px;text-decoration:none;text-align:center;line-height:1.35}',
    '.fxwn-go b{font-variant-numeric:tabular-nums}',
    '.fxwn-go--fire{color:#8A1F16;background:#FFF1EF;border-color:#F2C0B9}',
    '.fxwn-go--fire:hover,.fxwn-go--fire:active{color:#7A1A12;background:#FFE7E3}',
    '.fxwn-go--pe{color:var(--blue-d);background:var(--blue-l);border-color:var(--blue-l2)}',
    '.fxwn-go--pe:hover,.fxwn-go--pe:active{color:var(--blue-d);background:var(--blue-l2)}',
    'html[data-theme="dark"] .fxwn-go--fire{color:#FDBA74;background:#2A1512;border-color:#7C2D12}',
    'html[data-theme="dark"] .fxwn-go--fire:hover,html[data-theme="dark"] .fxwn-go--fire:active{background:#341A15}',
    '.fxwn-sec{display:flex;flex-direction:column;gap:8px}',
    '.fxwn-sec-head{display:flex;align-items:baseline;justify-content:space-between;gap:8px}',
    '.fxwn-sec-head h3{margin:0;font-size:11.5px;font-weight:900;letter-spacing:-.2px;color:var(--ink-2)}',
    '.fxwn-sec-head h3 em{font-style:normal;margin-left:3px;color:var(--ink-3);font-weight:800;font-variant-numeric:tabular-nums}',
    '.fxwn-all{font:inherit;font-size:10.5px;font-weight:900;color:var(--ink-3);background:transparent;border:1px solid var(--line);border-radius:999px;padding:3px 9px;cursor:pointer}',
    '.fxwn-all.on{color:var(--blue-d);border-color:var(--blue-l2);background:var(--blue-l)}',
    '.fxwn-units{display:flex;flex-direction:column;gap:6px}',
    '.fxwn-unit{display:flex;align-items:center;gap:10px;width:100%;text-align:left;font:inherit;cursor:pointer;padding:8px 10px;border-radius:12px;border:1px solid var(--line);background:var(--card-soft);color:inherit;transition:border-color .12s ease,background .12s ease}',
    '.fxwn-unit:hover{border-color:var(--line-2)}',
    '.fxwn-unit.on{border-color:var(--blue-l2);background:var(--blue-l)}',
    '.fxwn-unum{flex:0 0 auto;min-width:42px;font-size:11px;font-weight:900;color:var(--blue-d);letter-spacing:-.2px;font-variant-numeric:tabular-nums}',
    '.fxwn-unit.is-muted .fxwn-unum{color:var(--ink-3);font-weight:800}',
    '.fxwn-unit.is-muted .fxwn-ubar i{background:linear-gradient(90deg,#CBD5E1,#94A3B8)}',
    '.fxwn-ubody{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:4px}',
    '.fxwn-utop{display:flex;align-items:baseline;gap:6px;min-width:0}',
    '.fxwn-utop b{font-size:12px;font-weight:800;letter-spacing:-.25px;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.fxwn-utop em{flex:0 0 auto;margin-left:auto;font-style:normal;font-size:9.5px;font-weight:700;color:var(--ink-3);white-space:nowrap}',
    '.fxwn-ubar{height:4px;border-radius:999px;background:var(--line);overflow:hidden}',
    '.fxwn-ubar i{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,#FCA5A5,#EF4444)}',
    '.fxwn-ucnt{flex:0 0 auto;min-width:14px;text-align:right;font-size:11px;font-weight:900;color:var(--ink-2);font-variant-numeric:tabular-nums}',
    '.fxwn-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}',
    '.fxwn-item{display:flex;align-items:center;gap:9px;padding:8px 10px;border-radius:12px;border:1px solid var(--line);background:var(--card)}',
    '.fxwn-inum{flex:0 0 auto;font-size:10px;font-weight:900;color:var(--ink-3);border:1px solid var(--line);border-radius:7px;padding:2px 6px;font-variant-numeric:tabular-nums}',
    '.fxwn-ibody{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:1px}',
    '.fxwn-ibody b{font-size:11.5px;font-weight:800;letter-spacing:-.2px;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.fxwn-isub{font-size:10px;font-weight:700;color:var(--ink-3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.fxwn-igo{flex:0 0 auto;font-size:10.5px;font-weight:900;color:var(--blue-d);text-decoration:none;border:1px solid var(--blue-l2);background:var(--blue-l);border-radius:8px;padding:5px 8px;white-space:nowrap}',
    '.fxwn-igo:hover,.fxwn-igo:active{background:var(--blue-l2);color:var(--blue-d)}',
    '.fxwn-more{width:100%;font:inherit;font-size:11.5px;font-weight:800;color:var(--ink-2);padding:8px;border-radius:10px;border:1px dashed var(--line-2);background:transparent;cursor:pointer}',
    '.fxwn-more:hover{border-color:var(--blue-l2);color:var(--blue-d)}',
    '.fxwn-note{margin:0;font-size:10px;font-weight:700;line-height:1.65;color:var(--ink-3);word-break:keep-all}',
    '.fxwn-empty{padding:20px 6px 8px;display:flex;flex-direction:column;gap:8px;text-align:center}',
    '.fxwn-empty b{font-size:13.5px;font-weight:900;letter-spacing:-.3px;color:var(--ink)}',
    '.fxwn-empty p{margin:0;font-size:11.5px;font-weight:700;line-height:1.75;color:var(--ink-2);word-break:keep-all}',
    '.fxwn-empty-acts{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:6px}',
    '.fxwn-empty-acts .fxwn-go{flex:1 1 200px;max-width:280px}',
    '.fxwn-loading{padding:28px 0;text-align:center;font-size:12px;font-weight:700;color:var(--ink-3)}',
    '@media (max-width:560px){.fxwn{padding:10px;align-items:flex-end}.fxwn-panel{max-height:calc(100dvh - 20px);border-radius:18px}.fxwn-acts{grid-template-columns:1fr}.fxwn-utop em{display:none}.fxwn-body{padding:12px 13px 14px}}'
  ].join("\n");

  function ensureStyle() {
    if (document.getElementById("fxwnStyle")) return;
    var s = document.createElement("style");
    s.id = "fxwnStyle";
    s.textContent = CSS;
    document.head.appendChild(s);
  }

  /* ── 그리기 ─────────────────────────────────────────────── */
  function paintShell() {
    if (st.el) return st.el;
    ensureStyle();
    var wrap = document.createElement("div");
    wrap.className = "fxwn";
    wrap.id = "fxwnRoot";
    wrap.hidden = true;
    wrap.innerHTML =
      '<div class="fxwn-bg" data-fx-weak-close></div>' +
      '<div class="fxwn-panel" role="dialog" aria-modal="true" aria-labelledby="fxwnTitle">' +
        '<div class="fxwn-head">' +
          '<h2 id="fxwnTitle">내 오답 · 약점 노트</h2>' +
          '<span class="fxwn-count" id="fxwnCount"></span>' +
          '<button type="button" class="fxwn-x" data-fx-weak-close aria-label="닫기">✕</button>' +
        '</div>' +
        '<div class="fxwn-body" id="fxwnBody"></div>' +
      '</div>';
    document.body.appendChild(wrap);
    st.el = wrap;
    wrap.addEventListener("click", function (ev) {
      var t = ev.target;
      if (!t || !t.closest) return;
      if (t.closest("[data-fx-weak-close]")) { close(); return; }
      var unit = t.closest("[data-fxwn-unit]");
      if (unit) {
        var u = unit.getAttribute("data-fxwn-unit");
        st.unit = (st.unit === u) ? "all" : u;
        st.expanded = false;
        paintBody();
        return;
      }
      if (t.closest("[data-fxwn-more]")) {
        st.expanded = true;
        paintBody();
        return;
      }
    });
    return wrap;
  }

  function paintBody() {
    var body = $("fxwnBody");
    if (!body) return;
    var items = st.items;
    var per = {};
    items.forEach(function (it) { per[it.page] = (per[it.page] || 0) + 1; });
    var cnt = $("fxwnCount");
    if (cnt) {
      cnt.textContent = items.length
        ? STORES.map(function (s) { return s.name + " " + (per[s.page] || 0); }).join(" · ")
        : "";
    }
    if (st.loading) {
      body.innerHTML = '<p class="fxwn-loading">오답 기록을 모으는 중…</p>';
      return;
    }
    if (!items.length) {
      body.innerHTML =
        '<div class="fxwn-empty">' +
          '<b>아직 모인 오답이 없습니다</b>' +
          '<p>오늘 문제를 풀고 채점하면 틀린 문제가 이 노트에 쌓입니다. 쌓이면 자주 틀리는 단원부터 다시 풀 수 있게 정리해 드립니다.</p>' +
          '<div class="fxwn-empty-acts">' +
            '<a class="fxwn-go fxwn-go--fire" href="./">오늘 화안기 30문제 풀러 가기</a>' +
            '<a class="fxwn-go fxwn-go--pe" href="pe.html">기술사 30문제 풀러 가기</a>' +
          '</div>' +
        '</div>';
      return;
    }

    var units = unitsOf(items);
    /* 위에는 언제나 상위 단원을 모두 보여 준다 — 하나를 골라도 다른 단원으로 바로 옮겨 갈 수 있게. */
    var shown = units.slice(0, 6);
    if (st.unit !== "all" && !shown.some(function (u) { return u.num === st.unit; })) {
      var sel = units.filter(function (u) { return u.num === st.unit; })[0];
      if (sel) shown.push(sel);
    }
    var known = units.filter(function (u) { return u.num !== "?"; });
    var max = known.length ? known[0].count : (units.length ? units[0].count : 1);
    var list = st.unit === "all" ? items : items.filter(function (it) { return (it.section || "?") === st.unit; });
    var visible = st.expanded ? list : list.slice(0, LIST_LIMIT);

    var unitHtml = shown.map(function (u) {
      var hasNum = u.num !== "?";
      var label = hasNum ? u.num : "단원 미지정";
      var title = u.title ? h(u.title) : (hasNum ? "이 단원" : "단원 번호가 없는 이전 기록");
      var pages = [];
      if (u.pages.index) pages.push("화안기 " + u.pages.index);
      if (u.pages.pe) pages.push("기술사 " + u.pages.pe);
      return '<button type="button" class="fxwn-unit' + (st.unit === u.num ? " on" : "") + (hasNum ? "" : " is-muted") + '" data-fxwn-unit="' + h(u.num) + '" aria-pressed="' + (st.unit === u.num ? "true" : "false") + '">' +
          '<span class="fxwn-unum">' + h(label) + '</span>' +
          '<span class="fxwn-ubody">' +
            '<span class="fxwn-utop"><b>' + title + '</b><em>' + h(pages.join(" · ")) + '</em></span>' +
            '<span class="fxwn-ubar"><i style="width:' + Math.max(10, Math.round(u.count / max * 100)) + '%"></i></span>' +
          '</span>' +
          '<span class="fxwn-ucnt">' + u.count + '</span>' +
        '</button>';
    }).join("");

    var listHtml = visible.map(function (it) {
      var s = srcOf(it.page);
      var href = s.href + (it.round ? "&round=" + encodeURIComponent(it.round) : "");
      var sub = [s.name, fmtDate(dateOf(it.round))];
      if (it.userAnswer) sub.push("내 답 " + it.userAnswer);
      return '<li class="fxwn-item">' +
          '<span class="fxwn-inum">' + h(it.section || "—") + '</span>' +
          '<span class="fxwn-ibody">' +
            '<b>' + h(it.ref || it.prompt || "문항 " + (it.id == null ? "" : it.id)) + '</b>' +
            '<span class="fxwn-isub">' + h(sub.join(" · ")) + '</span>' +
          '</span>' +
          '<a class="fxwn-igo" href="' + href + '">다시 풀기</a>' +
        '</li>';
    }).join("");

    body.innerHTML =
      '<div class="fxwn-acts">' +
        '<a class="fxwn-go fxwn-go--fire" href="./?review=1">틀린 문제만 다시 풀기 · 화안기 <b>' + (per.index || 0) + '</b></a>' +
        '<a class="fxwn-go fxwn-go--pe" href="pe.html?review=1">기술사 <b>' + (per.pe || 0) + '</b></a>' +
      '</div>' +
      '<section class="fxwn-sec">' +
        '<div class="fxwn-sec-head">' +
          '<h3>자주 틀리는 단원</h3>' +
          '<button type="button" class="fxwn-all' + (st.unit === "all" ? " on" : "") + '" data-fxwn-unit="all" aria-pressed="' + (st.unit === "all" ? "true" : "false") + '">전체</button>' +
        '</div>' +
        '<div class="fxwn-units">' + unitHtml + '</div>' +
      '</section>' +
      '<section class="fxwn-sec">' +
        '<div class="fxwn-sec-head">' +
          '<h3>' + (st.unit === "all" ? "틀린 문제" : "이 단원에서 틀린 문제") + ' <em>' + list.length + '</em></h3>' +
        '</div>' +
        '<ul class="fxwn-list">' + listHtml + '</ul>' +
        (list.length > LIST_LIMIT && !st.expanded
          ? '<button type="button" class="fxwn-more" data-fxwn-more>틀린 문제 ' + list.length + '개 모두 보기</button>'
          : '') +
      '</section>' +
      '<p class="fxwn-note">교안 단원 번호(studySection)로 묶었습니다. [다시 풀기]는 그 회차의 📌 틀린 문제 탭을 그대로 엽니다.</p>';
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
    paintBody();
    var x = el.querySelector(".fxwn-x");
    if (x) { try { x.focus(); } catch (e) {} }
    if (!st.loaded && !st.loading) refresh();
  }

  function close() {
    if (!st.el) return;
    st.el.hidden = true;
    st.open = false;
    lockScroll(false);
    if (st.lastFocus && st.lastFocus.focus) { try { st.lastFocus.focus(); } catch (e) {} }
  }

  function refresh() {
    st.loading = true;
    paintBody();
    var local = [];
    var remoteJobs = [];
    STORES.forEach(function (s) {
      local = local.concat(loadLocal(s));
      remoteJobs.push(loadRemote(s).then(function (p) {
        if (p && typeof p === "object") p.__page = s.page;
        return p;
      }));
    });
    var localPayload = { __local: local };
    Promise.all(remoteJobs.concat([loadSections()]))
      .then(function (res) {
        var payloads = [localPayload];
        for (var i = 0; i < STORES.length; i++) if (res[i]) payloads.push(res[i]);
        var list = mergeAll(payloads);
        /* 서버에 없고 이 기기에만 있는 항목도 들어가도록 한 번 더 합친다 */
        st.items = list;
        st.loading = false;
        st.loaded = true;
        paintBody();
      })
      .catch(function () {
        st.items = mergeAll([localPayload]);
        st.loading = false;
        st.loaded = true;
        paintBody();
      });
  }

  /* ── 연결 ──────────────────────────────────────────────── */
  document.addEventListener("click", function (ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var btn = t.closest("[data-fx-weak-open]");
    if (!btn) return;
    ev.preventDefault();
    open();
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && st.open) { close(); }
  });

  window.FXWeakNote = {
    open: open,
    close: close,
    refresh: function () { st.loaded = false; if (st.open) refresh(); }
  };
})();
