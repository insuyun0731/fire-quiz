/* ============================================================
   fx5-study.js — 교안(study.html) 5차 대개편 부품 (2026-12-09)
   ------------------------------------------------------------
   10번 단원 상단 '헷갈리는 숫자 짝 비교' 카드
    3번  단원 끝 '서술형 답안지 3줄 골격' 박스
   12번 [🔥 약점 절만 보기] 필터
   23번 '최근 개정 조문' 뱃지 필터 · 계산 공식→대입→검산 1탭 펼치기
   16번 모바일(400px) 접이식 미니 목차
   13번 교안 키워드 검색
    4·11·22번 시뮬레이터 '단골 오답 1초 점프' · '합격 기준 1초 복구'
   데이터: data/study-units.json (schema fire-quiz/study-units@1)
   ============================================================ */
(function () {
  "use strict";
  var main = document.querySelector("main.container");
  if (!main || !document.querySelector(".round-panel")) return;

  var UNITS_URL = "data/study-units.json?v=1";
  /* 이 기기의 틀린 문제 원장 — index.html(fire_quiz_wrong_v1) · pe.html(fire_pe_wrong_v1) */
  var WEAK_KEYS = ["fire_quiz_wrong_v1", "fire_pe_wrong_v1"];
  var units = {};
  var state = { q: "", weak: false, revised: false, weakNums: {} };

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function panelNow() { return $(".round-panel:not([hidden])") || $(".round-panel"); }
  function sectionsOf(panel) { return $$(".ch-sec", panel); }

  /* ── 단원 꾸미기 ───────────────────────────────────────── */
  function decorate() {
    $$(".round-panel").forEach(function (panel) {
      var round = panel.getAttribute("data-round-id") || "";
      var pairs = [];
      sectionsOf(panel).forEach(function (sec) {
        var id = sec.id;
        var u = units[id];
        if (!u) return;
        /* 개정 뱃지 */
        var h2 = $("h2", sec);
        /* 부하 prompts/01 확정 필드: revised = { date, change } (옛 형식: "YYYY-MM-DD") */
        var rv = u.revised;
        var rvDate = typeof rv === "string" ? rv : (rv && rv.date);
        var rvChange = rv && typeof rv === "object" ? (rv.change || "") : "";
        if (h2 && rvDate && !$(".fx5-rev", h2)) {
          var b = document.createElement("span");
          b.className = "fx5-rev";
          b.setAttribute("data-fx5-revised", "1");
          if (rvChange) b.setAttribute("data-fx5-change", rvChange);
          b.title = "최근 개정 조문 — " + rvDate + (rvChange ? " · " + rvChange : "");
          b.textContent = String(rvDate).replace(/-/g, ".").replace(/^20/, "") + " 개정";
          h2.appendChild(b);
        }
        /* 3줄 골격 */
        if (u.essay && !$(".fx5-skel", sec)) {
          sec.appendChild(skelBox(u));
        }
        /* 계산 3단계 */
        if (u.calc && u.calc.length && !$(".fx5-calc", sec)) {
          u.calc.forEach(function (c) { sec.appendChild(calcBox(c)); });
        }
        /* 숫자 짝 모으기 — 같은 짝(a·b)은 한 번만, 화면에는 8쌍까지 */
        (u.numbers || []).forEach(function (n) {
          var key = String(n.a) + "|" + String(n.b);
          if (pairs.some(function (x) { return x.__k === key; })) return;
          n.__k = key;
          pairs.push(n);
        });
      });
      pairs = pairs.slice(0, 8);
      if (pairs.length && !$(".fx5-pairs", panel)) {
        var first = $(".ch-sec", panel);
        if (first) {
          /* 절이 wrapper 안에 있으면 panel 의 직계 자식까지 거슬러 올라가 그 앞에 둔다 */
          var anchor = first;
          while (anchor.parentNode && anchor.parentNode !== panel) anchor = anchor.parentNode;
          if (anchor.parentNode === panel) panel.insertBefore(pairsCard(pairs, round), anchor);
          else panel.insertBefore(pairsCard(pairs, round), panel.firstChild);
        }
      }
    });
  }

  function skelBox(u) {
    var e = u.essay;
    var keys = [["정의", "k"], ["기준", "k k2"], ["설치·유지", "k k3"]];
    var lines = [e.define, (e.criteria || []).join(" "), (e.maintain || []).join(" ")];
    var box = document.createElement("aside");
    box.className = "fx5-skel";
    box.setAttribute("aria-label", "서술형 답안지 3줄 골격");
    box.innerHTML = '<div class="fx5-skel-h"><span aria-hidden="true">✍️</span>서술형 답안지 3줄 골격<span class="tag">' + esc(u.num || "") + " · 아침 교안 → 저녁 서술형</span></div>" +
      "<ol>" + keys.map(function (k, i) {
        return '<li><span class="' + k[1] + '">' + k[0] + "</span><span>" + (lines[i] ? String(lines[i]) : "—") + "</span></li>";
      }).join("") + "</ol>";
    return box;
  }

  function calcBox(c) {
    var box = document.createElement("div");
    box.className = "fx5-calc";
    var steps = [
      ["공식", c.formula || "—"],
      ["대입", c.subst || "—"],
      ["검산", c.check || "—"]
    ];
    box.innerHTML = '<div class="fx5-calc-h"><span aria-hidden="true">🧮</span>계산 1탭씩 — ' + esc(c.label || "계산") + "</div>" +
      '<div class="fx5-calc-steps">' + steps.map(function (s, i) {
        return '<button type="button" class="fx5-calc-tab' + (i === 0 ? " on" : "") + '" data-fx5-calc-step="' + i + '">' + (i + 1) + " " + s[0] + "</button>";
      }).join("") + "</div>" +
      '<div class="fx5-calc-body">' + steps.map(function (s, i) {
        return '<div class="fx5-calc-step' + (i === 0 ? " on" : "") + '" data-fx5-calc-body="' + i + '"><code>' + esc(s[1]) + "</code></div>";
      }).join("") + "</div>";
    return box;
  }

  function pairsCard(pairs, round) {
    var d = document.createElement("details");
    d.className = "fx5-pairs";
    d.open = true;
    d.innerHTML = '<summary class="fx5-pairs-head"><span aria-hidden="true">🔢</span>헷갈리는 숫자 짝 비교<span class="n">' +
      esc(round) + " · " + pairs.length + "쌍</span></summary>" +
      '<div class="fx5-pairs-grid">' + pairs.map(function (n) {
        return '<div class="fx5-pair"><span class="fx5-pair-v"><code>' + esc(n.a || "") + '</code><span class="vs">vs</span><code class="b">' + esc(n.b || "") + "</code></span>" +
          (n.note ? '<span class="fx5-pair-note">' + esc(n.note) + "</span>" : "") + "</div>";
      }).join("") + "</div>";
    return d;
  }

  /* ── 검색·필터 바 ─────────────────────────────────────── */
  function buildBar() {
    var host = document.createElement("section");
    host.className = "fx5-studybar";
    host.innerHTML =
      '<div class="fx5-search" id="fx5StudySearch">' +
        '<div class="fx5-search-box"><span aria-hidden="true">🔍</span>' +
          '<input id="fx5StudyQ" type="search" inputmode="search" autocomplete="off" placeholder="교안 키워드로 절 찾기 (예: 물분무, 600 ㎡, 축적, 30초)" aria-label="교안 검색" />' +
          '<button type="button" class="fx5-search-clear" aria-label="검색어 지우기">✕</button>' +
        '</div>' +
        '<span class="fx5-search-count" id="fx5StudyCount">—</span>' +
      '</div>' +
      '<div class="fx5-weakbar">' +
        '<button type="button" class="fx5-weakbtn" id="fx5WeakBtn" aria-pressed="false">🔥 약점 절만 보기 <span class="cnt" id="fx5WeakN">0</span></button>' +
        '<button type="button" class="fx5-weakbtn" id="fx5RevBtn" aria-pressed="false">🆕 최근 개정 조문만 <span class="cnt" id="fx5RevN">0</span></button>' +
        '<span class="fx5-search-count" id="fx5StudyHint">오답 이력은 이 기기의 [틀린 문제]에서 읽습니다</span>' +
      '</div>' +
      '<p class="fx5-search-none" id="fx5StudyNone">맞는 절이 없습니다. 검색어를 줄이거나 필터를 끄세요.</p>' +
      '<div id="fx5TocHost"></div>';
    main.insertBefore(host, main.firstChild);
  }

  function buildToc() {
    var host = document.getElementById("fx5TocHost");
    if (!host) return;
    var panel = panelNow();
    var secs = sectionsOf(panel);
    if (!secs.length) return;
    host.innerHTML = '<details class="fx5-toc" id="fx5Toc"><summary>📑 이 장의 목차<span class="hint">' +
      esc(panel.getAttribute("data-round-id") || "") + " · " + secs.length + "절</span></summary><ol>" +
      secs.map(function (s) {
        var sn = $(".sn", s);
        var h2 = $("h2", s);
        var title = h2 ? String(h2.textContent || "").replace(/\s+/g, " ").trim() : s.id;
        return '<li><a href="#' + esc(s.id) + '">' + esc(sn ? sn.textContent + " " + title.replace(sn.textContent, "").trim() : title) + "</a></li>";
      }).join("") + "</ol></details>";
  }

  /* ── 오답 이력에서 약점 절 ─────────────────────────────── */
  function loadWeak() {
    var hits = {};
    function take(key) {
      var data = null;
      try { data = JSON.parse(localStorage.getItem(key) || "null"); } catch (e) { return; }
      if (!data) return;
      /* 저장 모양이 두 가지다 — ① 틀린 문제 목록은 배열 그 자체,
         ② 그 밖의 기록은 { wrong:[…], confused:[…] } */
      var wrong = Array.isArray(data) ? data : (Array.isArray(data.wrong) ? data.wrong : []);
      var confused = !Array.isArray(data) && Array.isArray(data.confused) ? data.confused : [];
      wrong.concat(confused).forEach(function (w) {
        if (!w) return;
        var text = [w.round, w.ref, w.topic, w.prompt, w.q, w.key].filter(Boolean).join(" ");
        /* 1) 문제에 적힌 절 번호 */
        var m = text.match(/\b(\d{1,2}\.\d{1,2})\b/g);
        if (m) m.forEach(function (num) { hits[num] = (hits[num] || 0) + 1; });
        /* 2) 절 제목 낱말 대조 */
        $$(".ch-sec").forEach(function (sec) {
          var h2 = $("h2", sec);
          if (!h2) return;
          var sn = $(".sn", h2);
          var t = String(h2.textContent || "").replace(sn ? sn.textContent : "", "");
          var words = t.split(/[\s·,—\-()]+/).filter(function (x) { return x.length >= 2; });
          var n = 0, best = 0;
          words.forEach(function (wd) {
            if (text.indexOf(wd) > -1) { n++; if (wd.length > best) best = wd.length; }
          });
          /* 서로 다른 낱말 2개 이상, 또는 '경계구역'처럼 긴 낱말 하나가 제목에 걸리면 약점 절로 본다 */
          if (n >= 2 || (n >= 1 && best >= 3)) {
            var num = sn ? sn.textContent.trim() : "";
            if (num) hits[num] = (hits[num] || 0) + 1;
          }
        });
      });
    }
    WEAK_KEYS.forEach(take);
    return hits;
  }

  /* ── 필터 적용 ───────────────────────────────────────── */
  function apply() {
    var panel = panelNow();
    var secs = sectionsOf(panel);
    var q = state.q.toLowerCase().replace(/[\s·,]/g, "");
    var shown = 0;
    secs.forEach(function (sec) {
      var h2 = $("h2", sec);
      var sn = h2 ? $(".sn", h2) : null;
      var num = sn ? sn.textContent.trim() : "";
      var okQ = !q || String(sec.textContent || "").toLowerCase().replace(/[\s·,]/g, "").indexOf(q) > -1;
      var okW = !state.weak || !!state.weakNums[num];
      var okR = !state.revised || !!$(".fx5-rev", sec);
      var on = okQ && okW && okR;
      sec.hidden = !on;
      if (on) shown++;
    });
    var c = document.getElementById("fx5StudyCount");
    if (c) c.innerHTML = q ? "<b>" + shown + "</b>/" + secs.length + "절" : secs.length + "절";
    var none = document.getElementById("fx5StudyNone");
    if (none) none.classList.toggle("on", shown === 0);
    var box = document.querySelector("#fx5StudySearch .fx5-search-box");
    if (box) box.classList.toggle("has-q", !!state.q);
  }

  /* ── 시뮬레이터 빠른 버튼 ─────────────────────────────── */
  function setRange(id, v) {
    var r = document.getElementById(id);
    if (!r) return false;
    r.value = String(v);
    r.dispatchEvent(new Event("input", { bubbles: true }));
    r.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }
  function clickSel(sel, root) {
    var b = (root || document).querySelector(sel);
    if (b) b.click();
    return !!b;
  }
  function toggleIf(btn, wantOn) {
    if (!btn) return;
    var on = btn.classList.contains("on") || btn.getAttribute("aria-pressed") === "true";
    if (on !== !!wantOn) btn.click();
  }
  var SIMS = [
    {
      id: "adt1", name: "시뮬레이터 ①",
      bad: function () { setRange("adt1Hr", 9); clickSel('#adt1 [data-p1d="diff"]'); },
      good: function () { setRange("adt1Hr", 3); clickSel('#adt1 [data-p1d="smoke"]'); }
    },
    {
      id: "adt2", name: "시뮬레이터 ②",
      bad: function () { clickSel('#adt2 [data-p2f="1"]'); setRange("adt2Wr", 120); setRange("adt2Hr", 10); },
      good: function () { clickSel('#adt2 [data-p2f="1"]'); setRange("adt2Wr", 52); setRange("adt2Hr", 24); }
    },
    {
      id: "adt3", name: "시뮬레이터 ③",
      bad: function () {
        clickSel('#adt3 [data-p3c="cross"]');
        var acc = document.getElementById("adt3Acc");
        if (acc && /없음/.test(acc.textContent)) acc.click();
      },
      good: function () {
        clickSel('#adt3 [data-p3c="cross"]');
        var acc = document.getElementById("adt3Acc");
        if (acc && /있음/.test(acc.textContent)) acc.click();
      }
    },
    {
      id: "pw1", name: "시뮬레이터 ①",
      bad: function () { setRange("pw1Cr", 0.75); },
      good: function () { setRange("pw1Cr", 0.9); setRange("pw1Gr", 40); }
    },
    {
      id: "pw2", name: "시뮬레이터 ②",
      bad: function () { setRange("pw2Vr", 12); setRange("pw2Er", 3); },
      good: function () { setRange("pw2Vr", 18); setRange("pw2Er", 0); }
    },
    {
      id: "pw3", name: "시뮬레이터 ③",
      bad: function () { setRange("pw3Ar", 3); },
      good: function () { setRange("pw3Ar", 0); }
    }
  ];
  function addSimButtons() {
    SIMS.forEach(function (s) {
      var root = document.getElementById(s.id);
      if (!root || root.querySelector(".fx5-simbtns")) return;
      var box = document.createElement("div");
      box.className = "fx5-simbtns";
      box.innerHTML = '<button type="button" class="fx5-simbtn fx5-simbtn--bad" data-sim-bad="' + s.id + '">⚠️ 시험 단골 오답 조건</button>' +
        '<button type="button" class="fx5-simbtn fx5-simbtn--ok" data-sim-good="' + s.id + '">✅ 합격 기준 맞추기</button>';
      var hd = root.querySelector(".pw-hd");
      if (hd && hd.parentNode) { if (hd.insertAdjacentElement) hd.insertAdjacentElement("afterend", box); else hd.parentNode.appendChild(box); }
      else root.insertBefore(box, root.firstChild);
    });
    /* gas — 문서에 적힌 실패 조건(감지기 1회로) */
    var gas = document.getElementById("gasSim");
    if (gas && !gas.querySelector(".fx5-simbtns")) {
      var gb = document.createElement("div");
      gb.className = "fx5-simbtns";
      gb.innerHTML = '<button type="button" class="fx5-simbtn fx5-simbtn--bad" data-sim-bad="gasSim">⚠️ 시험 단골 오답 조건</button>' +
        '<button type="button" class="fx5-simbtn fx5-simbtn--ok" data-sim-good="gasSim">✅ 합격 기준 맞추기</button>';
      var gh = gas.querySelector(".gas-head") || gas.firstChild;
      if (gh && gh.parentNode) gh.parentNode.insertBefore(gb, gh.nextSibling); else gas.insertBefore(gb, gas.firstChild);
    }
  }
  document.addEventListener("click", function (ev) {
    var t = ev.target;
    var bad = t.closest ? t.closest("[data-sim-bad]") : null;
    if (bad) {
      ev.preventDefault();
      var id = bad.getAttribute("data-sim-bad");
      if (id === "gasSim") {
        var gate = document.getElementById("gasGate");
        toggleIf(gate, true);
      } else {
        var s = SIMS.filter(function (x) { return x.id === id; })[0];
        if (s) s.bad();
      }
      return;
    }
    var good = t.closest ? t.closest("[data-sim-good]") : null;
    if (good) {
      ev.preventDefault();
      var gid = good.getAttribute("data-sim-good");
      if (gid === "gasSim") {
        toggleIf(document.getElementById("gasGate"), false);
        toggleIf(document.getElementById("gasDoor"), false);
      } else {
        var g = SIMS.filter(function (x) { return x.id === gid; })[0];
        if (g) g.good();
      }
      return;
    }
    var calcTab = t.closest ? t.closest("[data-fx5-calc-step]") : null;
    if (calcTab) {
      ev.preventDefault();
      var wrap = calcTab.closest(".fx5-calc");
      var i = calcTab.getAttribute("data-fx5-calc-step");
      $$("[data-fx5-calc-step]", wrap).forEach(function (b) { b.classList.toggle("on", b === calcTab); });
      $$("[data-fx5-calc-body]", wrap).forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-fx5-calc-body") === i); });
    }
  });

  /* ── 회차 이동(#r-날짜) ───────────────────────────────── */
  function showRound(date) {
    var panels = $$(".round-panel");
    var hit = null;
    panels.forEach(function (p) { if (p.getAttribute("data-round-id") === date) hit = p; });
    if (!hit) return false;
    panels.forEach(function (p) { p.hidden = p !== hit; });
    var chip = $("#roundChips");
    if (chip) chip.innerHTML = '<button type="button" class="round-chip active" data-round="' + esc(date) + '">' + esc(date) + '<span class="cnt">교재</span></button>';
    buildToc();
    apply();
    return true;
  }
  function fromHash() {
    var h = String(location.hash || "");
    var m = h.match(/^#r-(\d{4}-\d{2}-\d{2})$/);
    if (m) showRound(m[1]);
  }

  /* ── 시작 ─────────────────────────────────────────────── */
  function boot() {
    buildBar();
    decorate();
    addSimButtons();
    buildToc();
    state.weakNums = loadWeak();
    var wn = document.getElementById("fx5WeakN");
    if (wn) wn.textContent = String(Object.keys(state.weakNums).length);
    var revN = $$(".fx5-rev").length;
    var rn = document.getElementById("fx5RevN");
    if (rn) rn.textContent = String(revN);

    var q = document.getElementById("fx5StudyQ");
    if (q) {
      q.addEventListener("input", function () { state.q = this.value; apply(); });
      q.addEventListener("search", function () { state.q = this.value; apply(); });
      var clr = q.closest(".fx5-search-box").querySelector(".fx5-search-clear");
      if (clr) clr.addEventListener("click", function () { q.value = ""; state.q = ""; apply(); q.focus(); });
    }
    var wb = document.getElementById("fx5WeakBtn");
    if (wb) wb.addEventListener("click", function () {
      state.weak = !state.weak;
      this.setAttribute("aria-pressed", state.weak ? "true" : "false");
      apply();
    });
    var rb = document.getElementById("fx5RevBtn");
    if (rb) rb.addEventListener("click", function () {
      state.revised = !state.revised;
      this.setAttribute("aria-pressed", state.revised ? "true" : "false");
      apply();
    });
    fromHash();
    window.addEventListener("hashchange", fromHash);
    apply();

    /* ?sim=adt1 — 문제 해설의 [🎛 시뮬] 링크가 바로 그 시뮬레이터를 연다 */
    try {
      var sim = new URLSearchParams(location.search).get("sim");
      if (sim) {
        var el = document.getElementById(sim);
        if (el) setTimeout(function () { el.scrollIntoView({ behavior: "smooth", block: "center" }); }, 120);
      }
    } catch (e) {}
  }

  function loadUnits() {
    function applyData(d) {
      units = (d && d.units) || {};
    }
    try {
      var raw = localStorage.getItem("fx5_study_units_v1");
      if (raw) applyData(JSON.parse(raw));
    } catch (e) {}
    function go() { boot(); }
    if (typeof fetch !== "function") { go(); return; }
    fetch(UNITS_URL, { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (d) { applyData(d); try { localStorage.setItem("fx5_study_units_v1", JSON.stringify(d)); } catch (e) {} }
        go();
      })
      .catch(go);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", loadUnits);
  else loadUnits();
})();
