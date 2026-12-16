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
  var weakIndex = {};   /* 절 번호 → { round, id, title } — 회차를 가로지르는 약점 안내에 쓴다 */

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function panelNow() { return $(".round-panel:not([hidden])") || $(".round-panel"); }
  function sectionsOf(panel) { return $$(".ch-sec", panel); }

  /* ── 회차 지연 로드 (2026-12-10 경량화) ─────────────────
     과거 회차 패널은 study.html 이 아니라 data/study-rounds/<회차>.html 에 있다.
     study.html 의 FQROUNDS 가 그 조각을 받아 패널을 채우고, 다 채우면
     document 에 fq:round-loaded 를 쏜다. 로더가 없는 페이지·문서에서는
     예전처럼 DOM 만 보고 돈다(지금 화면에 있는 회차만). */
  function roundLoader() { return window.FQROUNDS || null; }
  function ensureRound(date) {
    var L = roundLoader();
    if (!L || typeof L.ensure !== "function") return null;
    try { return L.ensure(date); } catch (e) { return null; }
  }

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
        /* 숫자 짝 모으기 — 같은 짝은 한 번만. a·b 를 정렬해 키를 만들므로
           '600 ㎡ | 500 ㎡' 와 '500 ㎡ | 600 ㎡' 처럼 뒤집혀 적힌 짝도 하나로 센다.
           화면에는 8쌍까지 보이고 나머지는 [외 n쌍 더 보기]로 펼친다. */
        (u.numbers || []).forEach(function (n) {
          if (n.a == null && n.b == null) return;
          var key = pairKey(n);
          if (pairs.some(function (x) { return x.__k === key; })) return;
          pairs.push({ a: n.a, b: n.b, note: n.note, __k: key });
        });
      });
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
    addNextBar();
  }

  /* ── 이 단원, 바로 이어서 확인하기 (2026-12-16) ─────────────────
     교안 본문(article.card)이 끝난 자리에 라디오·화안기·기술사·서술형 네 칸을 둔다.
     회차마다 한 번만 넣고(지연 로드된 회차도 refresh 에서 같은 길로 들어온다),
     날짜는 그 패널의 data-round-id 를 쓴다 — 라디오는 그날 회차(#ep-MMDD)로 바로 연다. */
  function addNextBar() {
    $$(".round-panel").forEach(function (panel) {
      var art = panel.querySelector("article.card");
      if (!art || !art.parentNode) return;
      var next = art.nextElementSibling;
      if (next && next.classList && next.classList.contains("fx5-next")) return;
      var date = panel.getAttribute("data-round-id") || "";
      var ep = date ? "#ep-" + date.slice(5).replace("-", "") : "";
      var bar = document.createElement("div");
      bar.className = "fx5-next";
      bar.setAttribute("data-fx5-next", date);
      bar.setAttribute("aria-label", "이 단원 바로 이어서 확인하기");
      bar.innerHTML =
        '<div class="fx5-next-head"><b>이 단원, 바로 이어서 확인하기</b><span>듣고 · 풀고 · 쓰기</span></div>' +
        '<div class="fx5-next-acts">' +
          '<a class="fx5-next-a" href="radio.html' + ep + '" title="이 단원의 아침 라디오 회차"><span aria-hidden="true">🎧</span>오늘 라디오</a>' +
          '<a class="fx5-next-a fx5-next-a--fire" href="./" title="같은 주제의 화안기 30문제"><span aria-hidden="true">📝</span>화안기 30문제</a>' +
          '<a class="fx5-next-a fx5-next-a--pe" href="pe.html" title="같은 주제의 기술사 30문제"><span aria-hidden="true">🎯</span>기술사 30문제</a>' +
          '<a class="fx5-next-a" href="essay.html" title="그날 저녁 서술형 · 백지 재현"><span aria-hidden="true">✍️</span>저녁 서술형</a>' +
        '</div>';
      art.parentNode.insertBefore(bar, art.nextSibling);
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

  function pairKey(n) {
    var a = String(n.a == null ? "" : n.a).trim();
    var b = String(n.b == null ? "" : n.b).trim();
    return (a < b ? a + "|" + b : b + "|" + a);
  }

  /* 계산 1탭씩 — mid(중간 전개)가 있으면 4탭, 없으면 옛 3탭 그대로 */
  function calcSteps(c) {
    var steps = [["공식", c.formula || "—"], ["대입", c.subst || "—"]];
    if (c.mid != null && String(c.mid).trim()) steps.push(["중간 전개", c.mid]);
    steps.push(["검산", c.check || "—"]);
    return steps;
  }

  function calcBox(c) {
    var box = document.createElement("div");
    box.className = "fx5-calc";
    var steps = calcSteps(c);
    if (steps.length > 3) box.setAttribute("data-fx5-calc-4", "");
    box.innerHTML = '<div class="fx5-calc-h"><span aria-hidden="true">🧮</span>계산 1탭씩 — ' + esc(c.label || "계산") +
      '<span class="fx5-calc-what">' + (steps.length > 3 ? "공식 → 대입 → 중간 전개 → 검산" : "공식 → 대입 → 검산") + "</span></div>" +
      '<div class="fx5-calc-steps">' + steps.map(function (s, i) {
        return '<button type="button" class="fx5-calc-tab' + (i === 0 ? " on" : "") + '" data-fx5-calc-step="' + i + '">' + (i + 1) + " " + s[0] + "</button>";
      }).join("") + "</div>" +
      '<div class="fx5-calc-body">' + steps.map(function (s, i) {
        return '<div class="fx5-calc-step' + (i === 0 ? " on" : "") + '" data-fx5-calc-body="' + i + '"><code>' + esc(s[1]) + "</code></div>";
      }).join("") + "</div>";
    return box;
  }

  var PAIRS_SHOWN = 4;   /* 2026-12-10: 첫 화면에서 본문 진입이 늦지 않게 4쌍만 펼친다(나머지는 '더 보기') */
  function pairsCard(pairs, round) {
    var d = document.createElement("details");
    d.className = "fx5-pairs";
    d.open = true;
    d.setAttribute("data-fx5-pairs", String(pairs.length));
    var first = pairs.slice(0, PAIRS_SHOWN);
    var rest = pairs.slice(PAIRS_SHOWN);
    function cell(n) {
      return '<div class="fx5-pair"><span class="fx5-pair-v"><code>' + esc(n.a || "") + '</code><span class="vs">vs</span><code class="b">' + esc(n.b || "") + "</code></span>" +
        (n.note ? '<span class="fx5-pair-note">' + esc(n.note) + "</span>" : "") + "</div>";
    }
    d.innerHTML = '<summary class="fx5-pairs-head"><span aria-hidden="true">🔢</span>헷갈리는 숫자 짝 비교<span class="n">' +
      esc(round) + " · " + pairs.length + "쌍" + (rest.length ? " (앞 " + first.length + "쌍)" : "") + "</span></summary>" +
      '<div class="fx5-pairs-grid" data-fx5-pairs-page="1">' + first.map(cell).join("") + "</div>" +
      (rest.length
        ? '<div class="fx5-pairs-grid" data-fx5-pairs-page="2" hidden>' + rest.map(cell).join("") + "</div>" +
          '<button type="button" class="fx5-pairs-more" data-fx5-pairs-more aria-expanded="false">외 ' + rest.length + "쌍 더 보기</button>" +
          '<button type="button" class="fx5-pairs-more" data-fx5-pairs-less aria-expanded="true" hidden>접기</button>'
        : "");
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
      '<div class="fx5-weakjump" id="fx5WeakJump" hidden></div>' +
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
    indexSections();
    return hits;
  }

  /* 모든 회차의 절 목록 — 약점 절이 지금 회차에 없을 때 어느 회차로 가야 하는지 알려 준다 */
  function indexSections() {
    weakIndex = {};
    $$(".round-panel").forEach(function (panel) {
      var round = panel.getAttribute("data-round-id") || "";
      sectionsOf(panel).forEach(function (sec) {
        var h2 = $("h2", sec);
        var sn = h2 ? $(".sn", h2) : null;
        if (!sn) return;
        var num = sn.textContent.trim();
        if (!num) return;
        var title = String(h2.textContent || "").replace(sn.textContent, "").replace(/\s+/g, " ").trim();
        weakIndex[num] = { round: round, id: sec.id, title: title };
      });
    });
    /* 아직 열지 않은 과거 회차 — 색인(`fq-rounds-index`)이 알려 준다.
       문서에 이미 있는 회차가 이기고(위에서 먼저 채웠다), 빈 번호만 채운다. */
    var L = roundLoader();
    if (L && L.sections) {
      Object.keys(L.sections).forEach(function (round) {
        (L.sections[round] || []).forEach(function (s) {
          if (!s || !s.num || weakIndex[s.num]) return;
          weakIndex[s.num] = { round: round, id: s.id, title: s.title || "" };
        });
      });
    }
  }

  function weakCountOf(panel) {
    var n = 0;
    sectionsOf(panel).forEach(function (sec) {
      var h2 = $("h2", sec);
      var sn = h2 ? $(".sn", h2) : null;
      if (sn && state.weakNums[sn.textContent.trim()]) n++;
    });
    return n;
  }

  /* 지금 회차 약점이 0절이면 → 다른 회차 약점을 카드로 내밀고 1탭 점프.
     (12-10 을 보다가 12-09 13.4 가 약점인 경우처럼, 회차를 옮겨야 고칠 수 있는 약점) */
  function renderWeakJump() {
    var host = document.getElementById("fx5WeakJump");
    if (!host) return;
    var now = panelNow();
    var nowRound = now ? now.getAttribute("data-round-id") : "";
    if (!now || weakCountOf(now) > 0 || !Object.keys(state.weakNums).length) {
      host.hidden = true;
      host.innerHTML = "";
      return;
    }
    var byRound = {}, order = [];
    Object.keys(state.weakNums).forEach(function (num) {
      var info = weakIndex[num];
      if (!info || !info.round || info.round === nowRound) return;
      if (!byRound[info.round]) { byRound[info.round] = []; order.push(info.round); }
      byRound[info.round].push(num);
    });
    if (!order.length) {
      host.hidden = true;
      host.innerHTML = "";
      return;
    }
    order.sort(function (a, b) { return a < b ? 1 : a > b ? -1 : 0; });   /* 최근 회차 먼저 */
    var total = order.reduce(function (n, r) { return n + byRound[r].length; }, 0);
    host.innerHTML = '<div class="fx5-wj-h"><span aria-hidden="true">🧭</span>이 회차에 약점 절은 없습니다' +
      '<span class="n">이전 회차 약점 ' + total + "절</span></div>" +
      '<div class="fx5-wj-rows">' + order.slice(0, 3).map(function (r) {
        var nums = byRound[r].slice().sort();
        return '<div class="fx5-wj-row"><b class="rd">' + esc(r) + '</b><span class="nums">' +
          nums.slice(0, 4).map(function (num) {
            var info = weakIndex[num];
            return '<button type="button" class="fx5-wj-chip" data-weak-round="' + esc(r) + '" data-weak-sec="' + esc(info.id) + '" title="' +
              esc((info.title || "").slice(0, 60)) + '">' + esc(num) + " " + esc((info.title || "").slice(0, 14)) + "</button>";
          }).join("") + (nums.length > 4 ? '<span class="more">외 ' + (nums.length - 4) + "절</span>" : "") +
          "</span></div>";
      }).join("") + "</div>";
    host.hidden = false;
  }

  function jumpToWeak(round, secId) {
    function go() {
      if (!showRoundNow(round)) return;
      var sec = document.getElementById(secId);
      if (!sec) return;
      try { sec.scrollIntoView({ behavior: "smooth", block: "start" }); } catch (e) { try { sec.scrollIntoView(); } catch (e2) {} }
      sec.classList.add("fx5-flash");
      window.setTimeout(function () { sec.classList.remove("fx5-flash"); }, 1600);
    }
    /* 과거 회차(조각)면 먼저 받아 온 뒤에 그 절로 간다 */
    var p = ensureRound(round);
    if (p && typeof p.then === "function") {
      p.then(go, function () { go(); });
    } else go();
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
    renderWeakJump();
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
  /* ── 시뮬레이터 프리셋 — data/sim-presets.json 이 정본 ─────────
     화면이 읽는 모양(2026-12-10 분리):
       { schema, sims: { <시뮬id>: { round, name, title, bad:{…}, good:{…} } } }
     각 단계는 ranges(슬라이더) · clicks(선택자) · switch(켜고 끄기) ·
     clickIf(그 글자일 때만) 로 적는다. 파일을 못 읽으면 아래 내장본으로 돈다. */
  var PRESETS_URL = "data/sim-presets.json?v=1";
  var PRESETS_KEY = "fx5_sim_presets_v1";
  var BUILTIN_PRESETS = {
    adt1: {
      name: "시뮬레이터 ①",
      bad: { ranges: { adt1Hr: 9 }, clicks: ["#adt1 [data-p1d=\"diff\"]"] },
      good: { ranges: { adt1Hr: 3 }, clicks: ["#adt1 [data-p1d=\"smoke\"]"] }
    },
    adt2: {
      name: "시뮬레이터 ②",
      bad: { ranges: { adt2Wr: 120, adt2Hr: 10 }, clicks: ["#adt2 [data-p2f=\"1\"]"] },
      good: { ranges: { adt2Wr: 52, adt2Hr: 24 }, clicks: ["#adt2 [data-p2f=\"1\"]"] }
    },
    adt3: {
      name: "시뮬레이터 ③",
      bad: { clicks: ["#adt3 [data-p3c=\"cross\"]"], clickIf: [{ id: "adt3Acc", text: "없음" }] },
      good: { clicks: ["#adt3 [data-p3c=\"cross\"]"], clickIf: [{ id: "adt3Acc", text: "있음" }] }
    },
    pw1: {
      name: "시뮬레이터 ①",
      bad: { ranges: { pw1Cr: 0.75 } },
      good: { ranges: { pw1Cr: 0.9, pw1Gr: 40 } }
    },
    pw2: {
      name: "시뮬레이터 ②",
      bad: { ranges: { pw2Vr: 12, pw2Er: 3 } },
      good: { ranges: { pw2Vr: 18, pw2Er: 0 } }
    },
    pw3: {
      name: "시뮬레이터 ③",
      bad: { ranges: { pw3Ar: 3 } },
      good: { ranges: { pw3Ar: 0 } }
    },
    gasSim: {
      name: "가스계 시뮬레이터",
      bad: { switch: [{ id: "gasGate", on: true }] },
      good: { switch: [{ id: "gasGate", on: false }, { id: "gasDoor", on: false }] }
    },
    hy1: {
      name: "시뮬레이터 ①",
      bad: { ranges: { hy1Nr: 3 } },
      good: { ranges: { hy1Nr: 2, hy1Fr: 8 } }
    },
    hy2: {
      name: "시뮬레이터 ②",
      bad: { ranges: { hy2Sr: 1.5 } },
      good: { ranges: { hy2Sr: 1.4, hy2Fr: 0.68 } }
    },
    hy3: {
      name: "시뮬레이터 ③",
      bad: { clicks: ["#hy3 [data-p3n=\"2\"]"], ranges: { hy3Pr: 0.6, hy3Hr: 50 } },
      good: { clicks: ["#hy3 [data-p3n=\"2\"]"], ranges: { hy3Pr: 0.8, hy3Hr: 40 } }
    }
  };
  var presets = BUILTIN_PRESETS;

  function mergePresets(d) {
    var src = d && (d.sims || d.presets);
    if (!src || typeof src !== "object") return;
    var out = {};
    Object.keys(BUILTIN_PRESETS).forEach(function (k) { out[k] = BUILTIN_PRESETS[k]; });
    Object.keys(src).forEach(function (k) {
      if (src[k] && typeof src[k] === "object") out[k] = src[k];
    });
    presets = out;
    window.FX5STUDY = window.FX5STUDY || {};
    window.FX5STUDY.presets = presets;
  }

  function loadPresets() {
    try {
      var raw = localStorage.getItem(PRESETS_KEY);
      if (raw) mergePresets(JSON.parse(raw));
    } catch (e) {}
    if (typeof fetch !== "function") return Promise.resolve();
    return fetch(PRESETS_URL, { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (d) { mergePresets(d); try { localStorage.setItem(PRESETS_KEY, JSON.stringify(d)); } catch (e) {} }
      })
      .catch(function () {});
  }

  /* 프리셋 한 단계를 화면에 적용 — 누르기 → 슬라이더 → 켜기/끄기 → 조건부 누르기 순서.
     (모드 버튼을 먼저 눌러야 그 모드의 슬라이더가 뜻대로 움직이는 시뮬레이터가 있다) */
  function applyPresetStep(step) {
    if (!step || typeof step !== "object") return;
    (step.clicks || []).forEach(function (sel) { clickSel(sel); });
    if (step.ranges && typeof step.ranges === "object") {
      Object.keys(step.ranges).forEach(function (id) { setRange(id, step.ranges[id]); });
    }
    (step.switch || []).forEach(function (s) {
      if (!s) return;
      toggleIf(document.getElementById(s.id), !!s.on);
    });
    (step.clickIf || []).forEach(function (c) {
      if (!c) return;
      var el = document.getElementById(c.id);
      if (el && String(el.textContent || "").indexOf(String(c.text || "")) > -1) el.click();
    });
  }

  function addSimButtons() {
    Object.keys(presets).forEach(function (id) {
      var root = document.getElementById(id);
      if (!root) return;
      if (root.querySelector(".fx5-simbtns")) return;
      var p = presets[id] || {};
      var box = document.createElement("div");
      box.className = "fx5-simbtns";
      box.setAttribute("data-fx5-sim-presets", id);
      var badTitle = p.bad && p.bad.note ? " — " + p.bad.note : "";
      var goodTitle = p.good && p.good.note ? " — " + p.good.note : "";
      box.innerHTML = '<button type="button" class="fx5-simbtn fx5-simbtn--bad" data-sim-bad="' + esc(id) + '"' +
        (badTitle ? ' title="' + esc(badTitle.replace(/^ — /, "")) + '"' : "") + '>⚠️ 시험 단골 오답 조건</button>' +
        '<button type="button" class="fx5-simbtn fx5-simbtn--ok" data-sim-good="' + esc(id) + '"' +
        (goodTitle ? ' title="' + esc(goodTitle.replace(/^ — /, "")) + '"' : "") + '>✅ 합격 기준 맞추기</button>';
      var hd = root.querySelector(".pw-hd") || root.querySelector(".gas-head");
      if (hd && hd.parentNode) {
        if (hd.insertAdjacentElement) hd.insertAdjacentElement("afterend", box);
        else hd.parentNode.insertBefore(box, hd.nextSibling);
      } else root.insertBefore(box, root.firstChild);
    });
  }
  document.addEventListener("click", function (ev) {
    var t = ev.target;
    var bad = t.closest ? t.closest("[data-sim-bad]") : null;
    if (bad) {
      ev.preventDefault();
      var id = bad.getAttribute("data-sim-bad");
      var p = presets[id];
      if (p) applyPresetStep(p.bad);
      return;
    }
    var good = t.closest ? t.closest("[data-sim-good]") : null;
    if (good) {
      ev.preventDefault();
      var gid = good.getAttribute("data-sim-good");
      var g = presets[gid];
      if (g) applyPresetStep(g.good);
      return;
    }
    var wj = t.closest ? t.closest("[data-weak-round]") : null;
    if (wj) {
      ev.preventDefault();
      jumpToWeak(wj.getAttribute("data-weak-round"), wj.getAttribute("data-weak-sec"));
      return;
    }
    var moreBtn = t.closest ? t.closest("[data-fx5-pairs-more], [data-fx5-pairs-less]") : null;
    if (moreBtn) {
      ev.preventDefault();
      var box = moreBtn.closest(".fx5-pairs");
      var more = !moreBtn.hasAttribute("data-fx5-pairs-less");
      var page2 = box.querySelector('[data-fx5-pairs-page="2"]');
      var open = box.querySelector("[data-fx5-pairs-more]");
      var close = box.querySelector("[data-fx5-pairs-less]");
      if (page2) page2.hidden = !more;
      if (open) { open.hidden = more; open.setAttribute("aria-expanded", more ? "true" : "false"); }
      if (close) { close.hidden = !more; close.setAttribute("aria-expanded", more ? "true" : "false"); }
      if (!more && box.scrollIntoView) { try { box.scrollIntoView({ block: "nearest" }); } catch (e) {} }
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

  /* ── 회차 이동(#r-날짜) ─────────────────────────────────
     교안 페이지 자체의 회차 전환(setRound)이 제목·배지·진행률까지 함께 바꾼다.
     그 함수가 있으면 먼저 부르고, 패널의 hidden 속성·class 를 같이 맞춘다
     (페이지 CSS 에 .hidden { display:none !important } 가 걸려 있어 둘 다 필요). */
  function showRoundNow(date) {
    var panels = $$(".round-panel");
    var hit = null;
    panels.forEach(function (p) { if (p.getAttribute("data-round-id") === date) hit = p; });
    if (!hit) return false;
    if (typeof window.setRound === "function") {
      try { window.setRound(date); } catch (e) {}
    }
    panels.forEach(function (p) {
      var off = p !== hit;
      p.hidden = off;
      if (p.classList) p.classList.toggle("hidden", off);
    });
    var chip = $("#roundChips");
    if (chip && !chip.querySelector('[data-round="' + date + '"]')) {
      chip.innerHTML = '<button type="button" class="round-chip active" data-round="' + esc(date) + '">' + esc(date) + '<span class="cnt">교재</span></button>';
    }
    buildToc();
    apply();
    return true;
  }
  /* 조각 회차면 받아 온 뒤에 그린다(약속을 돌려준다 — 기다릴 곳은 jumpToWeak) */
  function showRound(date) {
    var p = ensureRound(date);
    if (p && typeof p.then === "function") {
      return p.then(function () { return showRoundNow(date); }, function () { return showRoundNow(date); });
    }
    return showRoundNow(date);
  }
  function fromHash() {
    var h = String(location.hash || "");
    var m = h.match(/^#r-(\d{4}-\d{2}-\d{2})$/);
    if (m) showRound(m[1]);
  }

  /* 새로 들어온 회차 패널에 5차 부품을 다시 적용한다(지연 로드 뒤 한 번) */
  function refresh() {
    decorate();        /* 숫자 짝 · 3줄 골격 · 계산 카드 · 개정 뱃지 */
    addSimButtons();   /* 시뮬 단골 오답 · 합격 기준 버튼 */
    indexSections();   /* 모든 회차 약점 색인 */
    buildToc();
    apply();
  }

  /* ── 시작 ────────────────────────────────────────── */
  function boot() {
    buildBar();
    decorate();
    addSimButtons();
    buildToc();
    state.weakNums = loadWeak();
    window.FX5STUDY = window.FX5STUDY || {};
    window.FX5STUDY.weakNums = state.weakNums;
    window.FX5STUDY.jumpToWeak = jumpToWeak;
    window.FX5STUDY.showRound = showRound;
    window.FX5STUDY.refresh = refresh;
    document.addEventListener("fq:round-loaded", function () {
      try { refresh(); } catch (e) {}
    });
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

    /* ?sim=adt1 — 문제 해설의 [🎛 시뮬] 링크·시뮬레이터 허브(sim.html)가 그 시뮬레이터를 연다.
       2026-12-15: 지난 회차(pw1·adt2·hy1 …)는 교안 조각을 **받아 온 뒤에** 그 시뮬레이터가
       생기므로, 찾을 때까지 잠깐 기다렸다가 그 자리로 간다(12 × 300ms ≈ 3.6초). */
    try {
      var sim = new URLSearchParams(location.search).get("sim");
      if (sim) {
        var tries = 0;
        (function reachSim() {
          var el = document.getElementById(sim);
          if (el) {
            /* 화면보다 큰 시뮬레이터는 가운데로 오면 제목이 위로 사라진다.
               → 큰 것은 제목부터(고정 탭바 58px 아래), 작은 것은 가운데로. */
            try {
              var tall = el.getBoundingClientRect().height > window.innerHeight * 0.85;
              el.style.scrollMarginTop = "58px";
              el.scrollIntoView({ behavior: "smooth", block: tall ? "start" : "center" });
            } catch (e2) {
              el.scrollIntoView();
            }
            return;
          }
          if (++tries > 12) return;
          setTimeout(reachSim, 300);
        })();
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
    /* 단원 메타 → 시뮬 프리셋 → boot 순서. 프리셋 파일을 못 읽어도 내장본으로 돈다. */
    function go() { loadPresets().then(boot, boot); }
    if (typeof fetch !== "function") { go(); return; }
    fetch(UNITS_URL, { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (d) { applyData(d); try { localStorage.setItem("fx5_study_units_v1", JSON.stringify(d)); } catch (e) {} }
      })
      .catch(function () {})
      .then(go);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", loadUnits);
  else loadUnits();
})();
