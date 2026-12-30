/* ============================================================
   fx.js — 공통 UI 스크립트 (다크 모드 · 진행 링 · 문항 수 표기
           · 상단 고정 탭바 · 🎧 라디오 이어듣기/반복 재생
           · 🧮 팝업 계산기 · 💡 AI 해설 요청·답변 모달·해설 모음)
   모든 학습 페이지에서 fx.css 와 함께 로드한다.
   페이지 고유 로직(퀴즈·채점·동기화)은 건드리지 않는다.
   ============================================================ */
(function () {
  "use strict";

  /* ── 다크 모드 ─────────────────────────────────────────── */
  var THEME_KEY = "fx_theme";
  function readTheme() {
    try { return localStorage.getItem(THEME_KEY) || ""; } catch (e) { return ""; }
  }
  function saveTheme(v) {
    try { localStorage.setItem(THEME_KEY, v); } catch (e) {}
  }
  function paintToggle() {
    var dark = document.documentElement.dataset.theme === "dark";
    var btns = document.querySelectorAll("[data-theme-toggle]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].innerHTML='<svg aria-hidden="true" class="sp-settings-glyph" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="'+(dark?'M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42m0-14.14-1.42 1.42M6.35 17.65l-1.42 1.42M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0z':'M19.4 16.6c-8.6 3.2-14.9-5.5-10.1-12.1a8.6 8.6 0 1 0 10.1 12.1zM17 4v4m-2-2h4m1.5 4v2m-1-1h2')+'"/></svg>';
      btns[i].setAttribute("aria-label", dark ? "라이트 모드로 바꾸기" : "다크 모드로 바꾸기");
      btns[i].setAttribute("title", dark ? "라이트 모드로 바꾸기" : "다크 모드로 바꾸기");
      btns[i].setAttribute("aria-pressed", dark ? "true" : "false");
    }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", dark ? "#0F172A" : "#F4F6FA");
  }
  function setTheme(v) {
    if (v === "dark") document.documentElement.dataset.theme = "dark";
    else document.documentElement.removeAttribute("data-theme");
    paintToggle();
  }
  function initTheme() {
    var saved = readTheme();
    window.addEventListener("storage", function (ev) {
      if (ev.key === THEME_KEY || ev.key === null) setTheme(readTheme());
    });
    if (saved === "dark") document.documentElement.dataset.theme = "dark";
    else if (saved === "light") document.documentElement.removeAttribute("data-theme");
    paintToggle();
    document.addEventListener("click", function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest("[data-theme-toggle]") : null;
      if (!btn) return;
      ev.preventDefault();
      var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      saveTheme(next);
      setTheme(next);
    });
  }

  /* ── 진행 링 ───────────────────────────────────────────── */
  var CIRC = 169.6;
  function ringParts() {
    var ring = document.querySelector("[data-ring]");
    if (!ring) return null;
    return {
      ring: ring,
      arc: ring.querySelector("[data-ring-arc]"),
      num: ring.querySelector("[data-ring-num]"),
      label: ring.querySelector(".ring-in u")
    };
  }
  function setRing(pct, label) {
    var p = ringParts();
    if (!p) return;
    var v = Math.max(0, Math.min(100, Math.round(pct || 0)));
    if (p.arc) {
      p.arc.setAttribute("stroke-dashoffset", String(CIRC - (CIRC * v) / 100));
    }
    if (p.num) p.num.innerHTML = v + '<i>%</i>';
    if (label && p.label) p.label.textContent = label;
  }

  function setTile(sel, text) {
    var el = document.querySelector(sel);
    if (el) el.textContent = text;
  }

  /* 진행 텍스트("3 / 30", "작성 완료 1 / 3")를 읽어 링·타일에 반영
     · 채점·복원으로 그 회차가 끝나면 페이지가 progressText 에
       data-progress-state="done" 을 달아 준다 → 링은 100%, 라벨은 '완료'. */
  function syncProgress() {
    var txt = document.getElementById("progressText");
    if (!txt) return;
    var m = String(txt.textContent || "").match(/(\d+)\s*\/\s*(\d+)/);
    if (!m) return;
    var done = Number(m[1]) || 0;
    var total = Number(m[2]) || 0;
    var finished = false;
    try { finished = txt.getAttribute("data-progress-state") === "done"; } catch (e) {}
    var pct = finished ? 100 : (total ? (done / total) * 100 : 0);
    setRing(pct, finished ? "완료" : "진행");
    setTile("[data-tile-total]", String(total));
    setTile("[data-tile-done]", String(finished ? total : done));
  }

  function watchProgress() {
    var txt = document.getElementById("progressText");
    if (!txt) return;
    syncProgress();
    if (window.MutationObserver) {
      var mo = new MutationObserver(function () { syncProgress(); });
      mo.observe(txt, { childList: true, characterData: true, subtree: true, attributes: true, attributeFilter: ["data-progress-state"] });
    }
  }

  /* ── 문항 수 표기 자동 보정 ──────────────────────────────
     페이지에 실제로 실린 문항 수와 TOTAL_SECONDS 를 읽어
     표기(문제·문항·분)가 실제와 다르면 실제 값으로 맞춘다.  */
  function syncCountLabels() {
    var qs = window.QUESTIONS;
    var n = Array.isArray(qs) && qs.length ? qs.length : 0;
    var secs = Number(window.TOTAL_SECONDS) || 0;
    var mins = secs ? Math.round(secs / 60) : 0;
    if (!n) return;

    var nodes = document.querySelectorAll("[data-nq]");
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      var html = el.innerHTML;
      var next = html
        .replace(/(\d+)\s*문제/g, n + "문제")
        .replace(/(\d+)\s*문항/g, n + "문항");
      /* ⚠ 「N분」은 시험시간이 적힌 노드(data-nq-min)에서만 바꾼다.
         예전에는 이 노드 안의 모든 「N분」을 시험시간으로 치환해
         「3분의 1」→「15분의 1」, 「연료 40분」→「연료 15분」처럼
         학습 수치까지 망가뜨렸다(2026-12-10 전수 점검). */
      if (mins && el.hasAttribute("data-nq-min")) next = next.replace(/(\d+)\s*분/g, mins + "분");
      if (next !== html) el.innerHTML = next;
    }
    if (mins) {
      var t = document.title;
      /* 제목도 같은 이유로 「N문제 · N분」 짝에서만 분을 맞춘다 */
      var t2 = t.replace(/(\d+)\s*문제/g, n + "문제")
        .replace(/(\d+)\s*문제(\s*[·\-–]\s*)(\d+)\s*분/, function (m0, q, sep, mi) {
          return q + "문제" + sep + mins + "분";
        });
      if (t2 !== t) document.title = t2;
    }
    // 진행 텍스트의 총 문항 수도 실제 값으로
    var ptxt = document.getElementById("progressText");
    if (ptxt) {
      var m = String(ptxt.textContent || "").match(/(\d+)\s*\/\s*(\d+)/);
      if (m && Number(m[2]) !== n) ptxt.textContent = m[1] + " / " + n;
    }
    setTile("[data-tile-total]", String(n));
  }

  /* ── 모범답안 토글 (기본 접힘) ─────────────────────────── */
  function initModelToggle() {
    document.addEventListener("click", function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest("[data-model-toggle]") : null;
      if (!btn) return;
      ev.preventDefault();
      var body = document.getElementById(btn.getAttribute("aria-controls") || "");
      if (!body) {
        body = btn.parentNode.querySelector(".model-body");
      }
      if (!body) return;
      var open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", open ? "false" : "true");
      if (open) body.setAttribute("hidden", "hidden");
      else body.removeAttribute("hidden");
    });
  }

  /* ── 상단 고정 탭바 (전 페이지 공통) ────────────────────
     헤더(제목·스탯·진행 바)는 스크롤과 함께 올라가고, 7개 탭 줄만
     화면 맨 위에 남는다. 페이지 HTML 을 고치지 않도록 원본 .pagenav 를
     복제해 fixed 바로 쓴다. (2026-12-02 — 우측 하단 플로팅 버튼을 대체) */
  function initStickyNav() {
    if (document.querySelector(".to-top")) document.body.classList.add("fx-has-totop");

    var src = document.querySelector(".pagenav");
    if (!src || document.querySelector(".fx-navbar") || !document.body) return;

    var bar = src.cloneNode(true);
    bar.classList.add("fx-navbar", "fx-nav");
    var label = src.getAttribute("aria-label") || "학습 페이지 이동";
    bar.setAttribute("aria-label", label + " (화면 상단 고정)");
    bar.setAttribute("aria-hidden", "true");
    document.body.appendChild(bar);

    /* 고정 탭바는 세 덩어리로 나눈다.
       lead  = 🏠 홈 + ⏱️ 공부시간 + ⏱ 타이머 (왼쪽에 붙박이 — 늘 한 번에 누른다)
       strip = 나머지 탭 (남은 폭 안에서 가로 스크롤)
       2026-12-05: 탭 순서는 페이지 그대로 [홈 → 공부시간 → 학습 6 → 보조 도구] 이고,
       그중 앞의 두 탭만 띠 밖에 세워 스크롤과 상관없이 남겨 둔다.
       2026-12-07: 타이머를 오른쪽 끝에서 lead 로 옮겼다(스크롤·400px 에서 잘리지 않게). */
    var navShow = bar.dataset.edReady ? null : splitFixedNav(bar);   // ?v=27 — 탭 띠 가로 이동(터치·드래그·휠) 배선

    var on = false;
    var queued = false;

    function paint() {
      queued = false;
      // 원래 탭 줄이 화면 위로 완전히 빠진 뒤에만 고정 탭바를 띄운다
      var next = src.getBoundingClientRect().bottom <= 0;
      if (next === on) return;
      on = next;
      if (next) {
        bar.classList.add("is-on");
        if (navShow) navShow();
      } else {
        bar.classList.remove("is-on");
      }
      bar.setAttribute("aria-hidden", next ? "false" : "true");
    }

    function request() {
      if (queued) return;
      queued = true;
      if (window.requestAnimationFrame) window.requestAnimationFrame(paint);
      else window.setTimeout(paint, 60);
    }

    window.addEventListener("scroll", request, { passive: true });
    window.addEventListener("resize", request, { passive: true });
    paint();
  }

  /** 2026-12-14 — 상단바가 여섯 개로 고정되면서 lead/strip 나눔이 필요 없어졌다.
      (예전: 홈·공부시간은 붙박이, 나머지는 가로 스크롤 띠. 지금은 여섯 개가 한 줄에
       다 들어가므로 그냥 탭 줄 그대로 둔다 — 빈 띠가 자리만 차지해 탭을 밀어내던 문제) */
  function splitFixedNav(bar) {
    return null;
  }

  /* ── 고정 탭바의 가로 이동 (?v=27) ──────────────────────────────────────
     증상: 공부페이지를 스크롤 내려 고정 탭바가 뜬 뒤 탭 띠를 좌우로 넘길 수 없었다.
     원인·대응
       ① 비스듬한 스와이프(가로보다 세로가 큰 제스처)가 페이지 세로 스크롤로 먼저
          넘어가 띠가 꿈쩍도 안 했다  → CSS `touch-action: pan-x pinch-zoom`.
       ② 마우스·펜으로는 끌어도 스크롤되는 컨테이너가 아니었다(링크가 끌려가기만 함)
          → 포인터 드래그 이동 + 드래그 뒤 클릭 억제, 링크 draggable=false.
       ③ 세로 휠밖에 없는 마우스/트랙패드는 가로로 넘길 방법이 없었다 → 휠 세로분을 가로 이동으로.
       ④ 띠가 목록 끝(🎧 라디오·🎨 웹툰)에 붙은 채 떠서 앞쪽 탭이 안 보였다
          → 탭바가 뜰 때 현재 페이지 탭을 가운데로 맞춘다(+ 한 번 살짝 넘겨 보여 주는 힌트).
     안쪽 탭은 그대로 <a> 라서 손가락 탭 이동 동작은 바뀌지 않는다. */
  function wireNavScroll(bar, strip) {
    if (!strip) return null;
    var reduce = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

    function maxLeft() { return Math.max(0, strip.scrollWidth - strip.clientWidth); }
    function edges() {
      var x = strip.scrollLeft, m = maxLeft();
      strip.classList.toggle("can-left", x > 2);
      strip.classList.toggle("can-right", x < m - 2);
    }

    strip.addEventListener("scroll", edges, { passive: true });
    window.addEventListener("resize", edges, { passive: true });

    // 데스크톱에서 탭을 마우스로 끌면 링크(ghost)가 끌려가 스크롤이 먹히지 않는다
    var kids = strip.children;
    for (var i = 0; i < kids.length; i++) kids[i].setAttribute("draggable", "false");

    /* ① 휠·트랙패드 — 세로 휠을 가로 이동으로 */
    strip.addEventListener("wheel", function (ev) {
      if (maxLeft() <= 0) return;
      var d = Math.abs(ev.deltaX) > Math.abs(ev.deltaY) ? ev.deltaX : ev.deltaY;
      if (!d) return;
      var before = strip.scrollLeft;
      strip.scrollLeft = before + d;
      if (strip.scrollLeft !== before) ev.preventDefault();
    }, { passive: false });

    /* ② 마우스·펜 드래그 (손가락 터치는 브라우저 기본 가로 스크롤이 더 매끄럽다) */
    var drag = null, swallow = false;
    strip.addEventListener("pointerdown", function (ev) {
      if (ev.pointerType === "touch" || ev.button !== 0 || maxLeft() <= 0) return;
      drag = { x: ev.clientX, left: strip.scrollLeft, moved: false, id: ev.pointerId };
    });
    strip.addEventListener("pointermove", function (ev) {
      if (!drag || ev.pointerId !== drag.id) return;
      var dx = ev.clientX - drag.x;
      if (!drag.moved && Math.abs(dx) < 5) return;
      drag.moved = true;
      strip.classList.add("is-drag");
      if (strip.setPointerCapture && !strip.hasPointerCapture(ev.pointerId)) {
        try { strip.setPointerCapture(ev.pointerId); } catch (e) {}
      }
      strip.scrollLeft = drag.left - dx;
      ev.preventDefault();
    });
    function endDrag() {
      if (!drag) return;
      var moved = drag.moved;
      drag = null;
      strip.classList.remove("is-drag");
      // 끌고 난 뒤의 click 은 탭 이동으로 치지 않는다(끌다 놓았는데 페이지가 넘어가는 사고 방지)
      if (moved) {
        swallow = true;
        window.setTimeout(function () { swallow = false; }, 350);
      }
    }
    strip.addEventListener("pointerup", endDrag);
    strip.addEventListener("pointercancel", endDrag);
    strip.addEventListener("click", function (ev) {
      if (!swallow) return;
      swallow = false;
      ev.preventDefault();
      ev.stopPropagation();
    }, true);

    /* ③ 탭바가 처음 뜰 때 — 현재 페이지 탭을 가운데로 */
    var shown = false;
    function centerActive() {
      var act = strip.querySelector(".nav-badge.on, .nav-badge[aria-current='page']");
      if (!act) return;
      var sr = strip.getBoundingClientRect(), ar = act.getBoundingClientRect();
      var want = strip.scrollLeft + (ar.left - sr.left) - (strip.clientWidth - ar.width) / 2;
      strip.scrollLeft = Math.max(0, Math.min(want, maxLeft()));
    }

    return function onShow() {
      edges();
      if (shown) return;
      shown = true;
      if (maxLeft() <= 0) return;
      centerActive();
      edges();
      // ④ 넘길 수 있다는 걸 한 번만 보여 준다 — 22px 갔다가 제자리로
      if (reduce) return;
      var home = strip.scrollLeft;
      var ahead = maxLeft() - home;
      var peek = ahead > 8 ? Math.min(22, ahead) : (home > 8 ? -Math.min(22, home) : 0);
      if (!peek) return;
      strip.scrollTo({ left: home + peek, behavior: "smooth" });
      window.setTimeout(function () {
        strip.scrollTo({ left: home, behavior: "smooth" });
      }, 420);
    };
  }

  /* ══ 상단 탭 한 줄 + ⋯ 더보기 (모바일) — 2026-12-13 ═══════════════════════
     윤인수 님: "폰에서 상단 메뉴가 두 줄로 펼쳐져 답답하고 이상하다"
     → 모바일(≤1023px)은 **한 줄 유지**. 폭에 들어가는 핵심 탭만 세우고
       나머지(라디오·예습 웹툰·계산기·해설)는 맨 끝 ⋯ 안으로 접는다.
     · 데스크톱(≥1024px)은 지금처럼 전 탭을 한 줄로 그대로 보여 준다.
     · ⋯ 는 바깥을 누르거나 Esc·스크롤·항목 선택에서 닫힌다.
     · 지금 보고 있는 탭은 언제나 한 줄에 남는다. (폭이 아주 좁아 세우지
       못하면 ⋯ 단추에 파란 점을 찍어 '지금 탭이 안에 있다'를 보인다.)
     · 항목 폭은 실제 측정값을 쓴다 — 타이머(저장·되돌리기)나 글꼴이
       커져도 다시 재서 한 줄을 유지한다.
     2026-12-14(2차) 윤인수 님(갤탭): "화면이 넓으니 ⋯ 으로 숨기지 말고 배경음·
     필기 등 모든 버튼이 상단에 시원하게 꽉 차게 다 나오면 안 되냐"
     → 600px 이상(NM_WIDE)은 ⋯ 를 쓰지 않고 전 탭을 한 줄에 펼친다. */
  var NM_MAX = 1023;
  /* 이 폭 이상이면 ⋯ 로 숨기지 않고 모든 탭을 한 줄에 펼친다 (2026-12-14 2차) */
  var NM_WIDE = 600;
  var nmUi = { bound: false, open: null, queued: false };

  /** 탭 줄에 서는 항목인가 — 구분선·⋯ 단추는 항목이 아니다 */
  function nmSkip(el) {
    if (!el || !el.classList) return true;
    if (el.classList.contains("nav-sep")) return true;
    if (el.hasAttribute("data-fx-more")) return true;
    return false;
  }

  /** 2026-12-14 — 상단바에 **늘 서는 다섯 탭**(페이지·폭과 무관).
      윤인수 님: "전 페이지 상단바 100% 통일 — 홈 · 공부시간 · ▶00:00 ·
      오늘의 공부 · 라디오 · ⋯". 나머지 탭(화안기·기술사·서술형·예습 웹툰·계산기·
      해설)은 전부 ⋯ 안으로 들어간다. 지금 보는 페이지가 ⋯ 안에 있으면 ⋯ 단추에
      작은 파란 점만 찍는다. */
  var NM_ORDER = ["home", "study", "timer", "today", "radio"];

  /** 이 탭이 무엇인가 — href·클래스로 알아본다(페이지 HTML 을 고치지 않기 위해) */
  function navKind(el) {
    if (!el || !el.classList) return "";
    if (el.hasAttribute("data-fx-more")) return "more";
    if (el.hasAttribute("data-fx-st")) return "timer";
    if (el.classList.contains("nav-sep")) return "sep";
    if (el.classList.contains("nav-badge--home")) return "home";
    if (el.classList.contains("nav-badge--study")) return "study";
    var href = String(el.getAttribute("href") || "");
    if (/study\.html(\)|$|\?)/.test(href) || /(^|\/)study\.html/.test(href)) return "today";
    if (/radio\.html/.test(href)) return "radio";
    return "other";
  }

  /* ── 2026-12-14(4차) · 탭 줄을 두 칸으로 — 스크롤 칸 + ⋯ 칸 ──────────────
     윤인수 님(폰 캡처): "⋯ 가 [라디오] 오른쪽을 덮어 눌리지 않는다(씹힘)".
     원인: ⋯ 단추가 탭 줄 **안**에서 sticky right:0 으로 떠 있어, 줄이 넘칠 때
     바로 왼쪽 칩을 덮었다. → 탭 칩은 .fx-nav-row(가로 스크롤 칸)에 넣고
     ⋯ 는 그 칸 **밖**(부모 .pagenav 의 오른쪽 끝)에 세운다. 둘은 나란히 서고
     서로 겹치지 않는다. 구조는 fx.js 가 만들고 페이지 HTML 은 건드리지 않는다. */
  function nmRowBox(nav) {
    if (!nav) return null;
    var c = nav.firstElementChild;
    while (c) {
      if (c.classList && c.classList.contains("fx-nav-row")) return c;
      c = c.nextElementSibling;
    }
    return null;
  }
  /** 스크롤 칸을 만들고 지금 있는 칩을 전부 그 안으로 옮긴다 */
  function nmRowInit(nav) {
    var row = nmRowBox(nav);
    if (row) return row;
    row = document.createElement("div");
    row.className = "fx-nav-row";
    while (nav.firstChild) row.appendChild(nav.firstChild);
    nav.appendChild(row);
    return row;
  }
  /** 이 항목이 이 탭 줄에 있는가(스크롤 칸 안쪽 포함) */
  function nmInNav(nav, el) {
    if (!el || !el.parentNode) return false;
    var p = el.parentNode;
    if (p === nav) return true;
    return !!(p.classList && p.classList.contains("fx-nav-row") && p.parentNode === nav);
  }

  /** nav 한 줄에 서는 항목 — 스크롤 칸 안쪽 + (늦게 들어온) 줄 밖 항목까지 */
  function nmRow(nav) {
    var out = [], i, c, row = nmRowBox(nav);
    function take(box) {
      if (!box) return;
      for (var j = 0; j < box.children.length; j++) {
        c = box.children[j];
        if (c === row) continue;
        if (nmSkip(c)) continue;
        if (c.classList && c.classList.contains("fx-nav-more-btn")) continue;
        out.push(c);
      }
    }
    take(row);
    take(nav);
    return out;
  }

  /** 캐논 순서 — ⋯ 로 나갔다 돌아와도 탭 순서가 흔들리지 않게 기억해 둔 순서를 쓴다 */
  function nmCanon(nav) {
    var st = nav.__fxMore, row = nmRow(nav), out = [], i, el;
    for (i = 0; i < st.order.length; i++) {
      el = st.order[i];
      if (!el || !el.parentNode) continue;
      if (el.parentNode === st.panel || nmInNav(nav, el)) out.push(el);
    }
    for (i = 0; i < row.length; i++) if (out.indexOf(row[i]) < 0) out.push(row[i]);
    st.order = out;
    return out;
  }

  /** ⋯ 안으로 넣기 직전의 자리를 기억한다(데스크톱에서 그대로 돌려놓기 위해) */
  function nmRemember(el) {
    if (el.__nmHome) return;
    el.__nmHome = { parent: el.parentNode, next: el.nextSibling || null };
  }

  function nmClose(nav) {
    var st = nav && nav.__fxMore;
    if (!st) return;
    st.panel.hidden = true;
    st.panel.classList.remove("is-open");
    st.btn.setAttribute("aria-expanded", "false");
    if (nmUi.open === nav) nmUi.open = null;
  }

  function nmOpen(nav) {
    var st = nav.__fxMore;
    if (!st || !st.panel.firstChild) return;
    if (nmUi.open && nmUi.open !== nav) nmClose(nmUi.open);
    var b = st.btn.getBoundingClientRect();
    var p = st.panel, pad = 8;
    p.hidden = false;
    p.classList.add("is-open");
    var w = p.offsetWidth, h = p.offsetHeight;
    var left = Math.max(pad, Math.min(window.innerWidth - pad - w, b.right - w));
    var top = b.bottom + 6;
    if (top + h > window.innerHeight - pad) {
      var up = b.top - h - 6;
      top = up >= pad ? up : Math.max(pad, window.innerHeight - pad - h);
    }
    p.style.left = Math.round(left) + "px";
    p.style.top = Math.round(top) + "px";
    p.style.right = "auto";
    st.btn.setAttribute("aria-expanded", "true");
    nmUi.open = nav;
  }

  /** 구분선을 페이지 탭과 도구 단추 사이로 다시 놓는다 */
  function nmPlaceSep(nav, items) {
    var st = nav.__fxMore, sep = null, i;
    if (!st) return;
    sep = nav.querySelector(".nav-sep") || (st.panel && st.panel.querySelector(".nav-sep"));
    if (!sep) return;
    var first = null;
    for (i = 0; i < items.length; i++) {
      var el = items[i];
      if (el.classList && el.classList.contains("nav-badge--tool") && nmInNav(nav, el)) { first = el; break; }
    }
    if (first) { sep.hidden = false; first.parentNode.insertBefore(sep, first); }
    else { sep.hidden = true; }
  }

  function nmLayout(nav) {
    var st = nav && nav.__fxMore;
    if (!st || st.busy) return;
    /* 2026-12-17 — 꾹 눌러 탭을 끌고 있는 동안에는 다시 그리지 않는다.
       (칩을 옮기는 순간 ResizeObserver 가 깨어나는 바람에 원래 순서로 돌아가던 문제) */
    if (nav.__fxDrag) return;
    st.busy = true;
    try {
      /* 2026-12-14 — 상단바를 여섯 개로 못박는다.
         윤인수 님(갤탭 실사용): "전 페이지 상단바 100% 통일 — 홈 · 공부시간 ·
         ▶00:00 · 오늘의 공부 · 라디오 · ⋯". 예전에는 화면 폭을 재서 '지금 탭'을
         먼저 남기고 폭이 되는 만큼만 세웠기 때문에, 화안기·기술사·서술형 페이지에서는
         [오늘의 공부]가 빠지고 그 자리에 [화안기]가 서는 식으로 페이지마다 달랐다.
         이제 재지 않는다 — 늘 같은 다섯 탭이 서고, 나머지는 전부 ⋯ 로 간다.

         2026-12-14(2차) — 갤탭은 넓으니 ⋯ 로 숨기지 말고 전부 펼치라는 지시.
         · 600px 이상(태블릿·큰 화면): 모든 탭을 한 줄에 그대로 세우고 ⋯ 는 감춘다.
           넘치면 그 줄을 옆으로 밀어서 본다(오른쪽 끝 여백은 CSS 가 준다).
         · 600px 미만(폰): 지금처럼 다섯 탭 + ⋯. ⋯ 는 스크롤 칸 **밖**에 서서
           (2026-12-14 4차) 칩을 덮지 않는다 — 폰에서 [라디오]를 가리던 씹힘 제거. */
      var row = nmRowInit(nav);
      /* 늦게 주입된 칩(예: ☁️ 온라인 칩)이 스크롤 칸 밖에 떨어졌으면 안으로 옮긴다 */
      var strays = [], sc = nav.firstElementChild, si;
      while (sc) {
        if (sc !== row && sc !== st.btn && !(sc.classList && sc.classList.contains("fx-nav-more"))) strays.push(sc);
        sc = sc.nextElementSibling;
      }
      for (si = 0; si < strays.length; si++) row.appendChild(strays[si]);

      var items = nmCanon(nav), i, el, kind, keep = [], k;
      var wide = (window.innerWidth || 0) >= NM_WIDE;
      st.dirty = false;

      /* 2026-12-17 — 꾹 눌러 정해 둔 순서가 있으면 폰에서도 그 앞 다섯을 세운다.
         (저장된 순서는 이 기기의 모든 페이지가 함께 쓰므로 상단바는 여전히 통일된다) */
      if (navOrderRead().length) {
        for (i = 0; i < items.length && keep.length < NM_ORDER.length; i++) {
          if (items[i] === st.btn) continue;
          keep.push(items[i]);
        }
      } else {
        for (k = 0; k < NM_ORDER.length; k++) {
          for (i = 0; i < items.length; i++) {
            if (keep.indexOf(items[i]) >= 0) continue;
            if (navKind(items[i]) === NM_ORDER[k]) { keep.push(items[i]); break; }
          }
        }
      }

      var sig = (wide ? "wide" : "narrow") + "|" + keep.map(navKind).join(",") + "|" + items.length;
      if (sig === st.sig) {
        /* 자리는 그대로 — 점(지금 탭이 ⋯ 안에 있는지)만 다시 칠한다 */
        var hit = st.panel.querySelector('.nav-badge.on, .nav-badge.active, .nav-badge[aria-current="page"]');
        st.btn.classList.toggle("is-act", !!hit);
        st.btn.title = hit ? "더보기 — 지금 보는 탭이 안에 있습니다" : "더보기 — 나머지 탭";
        return;
      }
      st.sig = sig;

      if (wide) {
        /* ① 태블릿·넓은 화면 — 모든 탭을 캐논 순서대로 한 줄에 편다 */
        var anchorW = row.firstChild;
        for (i = items.length - 1; i >= 0; i--) {
          el = items[i];
          if (el === st.btn) continue;
          if (el.classList.contains("nav-sep")) continue;
          row.insertBefore(el, anchorW);
          anchorW = el;
        }
        nmPlaceSep(nav, items);
        /* ② ⋯ 단추는 감춘다 — 안에 남길 탭이 없다 */
        st.btn.hidden = true;
        st.btn.classList.remove("is-act");
        st.btn.setAttribute("aria-expanded", "false");
        st.btn.title = "더보기 — 나머지 탭";
        nav.classList.remove("has-more");
        st.panel.hidden = true;
        st.panel.classList.remove("is-open");
        if (nmUi.open === nav) nmClose(nav);
        /* 한 줄이 모자라면(600~750px 대) 그 줄을 민다 — 끝에만 부드러운 페이드로 알린다.
           다 들어가면 페이드 없음(예전에는 늘 페이드라 마지막 칩이 잘려 보였다) */
        nav.classList.toggle("fx-ovf", row.scrollWidth > row.clientWidth + 2);
        return;
      }

      /* ① 다섯 탭을 캐논 순서대로 줄 맨 앞에 세운다(⋯ 단추는 줄 밖 오른쪽) */
      st.btn.hidden = false;
      nav.classList.remove("fx-ovf");
      var anchor = row.firstChild;
      for (i = keep.length - 1; i >= 0; i--) {
        row.insertBefore(keep[i], anchor);
        anchor = keep[i];
      }

      /* ② 나머지는 전부 ⋯ 안으로 — ⋯ 안에서도 페이지 순서 그대로 */
      for (i = 0; i < items.length; i++) {
        el = items[i];
        if (keep.indexOf(el) >= 0) continue;
        if (el === st.btn) continue;
        if (el.classList.contains("nav-sep")) { el.hidden = false; st.panel.appendChild(el); continue; }
        nmRemember(el);
        st.panel.appendChild(el);
      }
      for (i = 0; i < items.length; i++) {
        if (items[i].parentNode === st.panel) st.panel.appendChild(items[i]);
      }

      /* ③ ⋯ 단추는 늘 선다(안에 탭이 없어도 자리를 지킨다 — 여섯 개 고정) */
      nav.classList.add("has-more");
      var inPanel = st.panel.querySelector('.nav-badge.on, .nav-badge.active, .nav-badge[aria-current="page"]');
      st.btn.classList.toggle("is-act", !!inPanel);
      st.btn.title = inPanel ? "더보기 — 지금 보는 탭이 안에 있습니다" : "더보기 — 나머지 탭";
      if (nmUi.open === nav) nmClose(nav);
    } finally {
      st.busy = false;
    }
  }

  function nmInit(nav) {
    if (!nav || !nav.children || nav.__fxMore) return;
    /* 탭 칩은 스크롤 칸(.fx-nav-row)으로, ⋯ 는 그 밖에 (2026-12-14 4차) */
    nmRowInit(nav);
    var st = { panel: null, btn: null, order: nmRow(nav), busy: false, sig: "" };
    for (var q = 0; q < st.order.length; q++) {
      var o = st.order[q];
      o.__nmHome = { parent: o.parentNode, next: o.nextSibling || null };
    }

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "nav-badge fx-nav-more-btn";
    btn.setAttribute("data-fx-more", "");
    btn.setAttribute("aria-haspopup", "menu");
    btn.setAttribute("aria-expanded", "false");
    btn.setAttribute("aria-label", "더보기 — 나머지 탭");
    btn.title = "더보기 — 나머지 탭";
    btn.innerHTML = '<span aria-hidden="true">⋯</span><span class="nm-dot" aria-hidden="true"></span>';

    var panel = document.createElement("div");
    panel.className = "fx-nav-more";
    panel.setAttribute("data-fx-more-panel", "");
    panel.id = "fxNavMore-" + (nav.classList.contains("fx-navbar") ? "fixed" : "top");
    btn.setAttribute("aria-controls", panel.id);
    panel.setAttribute("role", "menu");
    panel.setAttribute("aria-label", "나머지 탭");
    panel.hidden = true;
    var head = document.createElement("div");
    head.className = "fx-nav-more-h";
    head.textContent = "다른 탭";
    panel.appendChild(head);

    nav.appendChild(btn);
    document.body.appendChild(panel);
    st.btn = btn;
    st.panel = panel;
    nav.__fxMore = st;

    btn.addEventListener("click", function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      if (st.panel.hidden) nmOpen(nav);
      else nmClose(nav);
    });
    panel.addEventListener("click", function (ev) {
      var t = ev.target;
      if (t && t.closest && t.closest(".nav-badge")) nmClose(nav);
    });
  }

  function initNavMore() {
    var navs = document.querySelectorAll(".pagenav:not([data-ed-ready])");
    if (!navs.length) return;
    var saved = navOrderRead();
    for (var i = 0; i < navs.length; i++) {
      /* 2026-12-17 — 꾹 눌러 바꾼 탭 순서를 nmInit 이 굳히기 **전에** 먼저 세운다 */
      if (saved.length) navSortByKeys(navs[i], saved);
      nmInit(navs[i]);
      navWireSort(navs[i]);
      nmLayout(navs[i]);
    }
    if (nmUi.bound) return;
    nmUi.bound = true;

    function again(dirty) {
      if (dirty) { dirtyAll(); }
      if (nmUi.queued) return;
      nmUi.queued = true;
      (window.requestAnimationFrame || function (f) { window.setTimeout(f, 40); })(function () {
        nmUi.queued = false;
        var list = document.querySelectorAll(".pagenav");
        for (var j = 0; j < list.length; j++) if (list[j].__fxMore) nmLayout(list[j]);
      });
    }

    /* 화면 폭·글꼴이 바뀌면 ⋯ 안 탭 폭도 다시 재야 한다 */
    function dirtyAll() {
      var list = document.querySelectorAll(".pagenav");
      for (var j = 0; j < list.length; j++) {
        if (!list[j].__fxMore) continue;
        list[j].__fxMore.dirty = true;
        list[j].__fxMore.sig = "";
      }
    }

    window.addEventListener("resize", function () { again(true); }, { passive: true });
    window.addEventListener("orientationchange", function () { window.setTimeout(function () { again(true); }, 150); });

    /* 바깥 누르면 닫기 */
    document.addEventListener("pointerdown", function (ev) {
      var nav = nmUi.open;
      if (!nav) return;
      var st = nav.__fxMore, t = ev.target;
      if (t && ((st.panel && st.panel.contains(t)) || (st.btn && st.btn.contains(t)))) return;
      nmClose(nav);
    }, true);
    document.addEventListener("keydown", function (ev) {
      if (ev.key !== "Escape" || !nmUi.open) return;
      var nav = nmUi.open;
      nmClose(nav);
      if (nav && nav.__fxMore) { try { nav.__fxMore.btn.focus(); } catch (e) {} }
    });
    /* 스크롤하면 접는다(패널은 fixed 라 자리가 어긋난다) */
    window.addEventListener("scroll", function () {
      if (nmUi.open) nmClose(nmUi.open);
    }, { passive: true, capture: true });

    /* 타이머가 커지거나(저장·되돌리기) 글꼴이 바뀌면 다시 맞춘다 */
    if (window.ResizeObserver) {
      try {
        var ro = new ResizeObserver(function () { again(); });
        var list = document.querySelectorAll(".pagenav");
        for (var k = 0; k < list.length; k++) {
          ro.observe(list[k]);
          var kids = list[k].querySelectorAll(".nav-badge, .fx-st");
          for (var m = 0; m < kids.length; m++) ro.observe(kids[m]);
        }
      } catch (e) {}
    }
  }

  /* ══ 꾹 눌러 끌기 — 터치·S펜·마우스 공용 (2026-12-17) ══════════════════════
     윤인수 님: "탭이나 메뉴를 꾹 눌러서 자리를 옮길 수 있게 해 달라".
     · 400ms 동안 거의 움직이지 않고 누르고 있으면 '집기' — 그때부터 끌면
       순서가 바뀐다. 그 전에 9px 넘게 움직이면 그냥 스크롤·누르기로 보고 취소한다.
     · 집은 뒤에는 touchmove 기본동작을 막는다 — pointermove 의 preventDefault 만으로는
       크롬이 이미 잡은 스크롤을 놓지 않아, 손가락으로 끌면 화면이 함께 내려간다.
     · 집은 뒤 손을 떼면 따라오는 click 을 한 번 삼켜, 링크가 눌려 페이지가 넘어가는 것을 막는다. */
  var lpUi = { block: null };
  function lpTouchBlock(e) { e.preventDefault(); }
  function lpBegin() {
    if (lpUi.block) return;
    lpUi.block = lpTouchBlock;
    document.addEventListener("touchmove", lpUi.block, { passive: false });
  }
  function lpStop() {
    if (!lpUi.block) return;
    document.removeEventListener("touchmove", lpUi.block, { passive: false });
    lpUi.block = null;
  }

  /** 한 요소(또는 root 안의 pick 요소들)를 꾹 눌러 끄는 제스처
      opt = { ms, pick, skip, onStart(node, ev), onMove(node, ev, dx, dy), onEnd(node, ev, moved) } */
  function lpPress(root, opt) {
    if (!root || !root.addEventListener) return;
    var ms = opt.ms == null ? 400 : opt.ms;
    var cur = null, timer = 0;
    function nodeOf(ev) {
      if (!opt.pick) return root;
      var t = ev.target && ev.target.closest ? ev.target.closest(opt.pick) : null;
      return (t && root.contains(t)) ? t : null;
    }
    function stopTimer() { if (timer) { clearTimeout(timer); timer = 0; } }

    root.addEventListener("pointerdown", function (ev) {
      if (ev.pointerType === "mouse" && ev.button !== 0) return;
      var node = nodeOf(ev);
      if (!node) return;
      if (opt.skip && opt.skip(node, ev)) return;
      stopTimer();
      cur = { node: node, id: ev.pointerId, x: ev.clientX, y: ev.clientY, on: false, moved: false, ev: ev };
      if (ms <= 0) { fire(); return; }
      timer = setTimeout(fire, ms);
    }, true);

    function fire() {
      timer = 0;
      if (!cur) return;
      cur.on = true;
      try { cur.node.setPointerCapture(cur.id); } catch (e) {}
      lpBegin();
      try { if (navigator.vibrate) navigator.vibrate(14); } catch (e) {}
      if (opt.onStart) opt.onStart(cur.node, cur.ev);
    }

    document.addEventListener("pointermove", function (ev) {
      if (!cur || ev.pointerId !== cur.id) return;
      if (!cur.on) {
        if (Math.abs(ev.clientX - cur.x) > 9 || Math.abs(ev.clientY - cur.y) > 9) { stopTimer(); cur = null; }
        return;
      }
      cur.moved = true;
      ev.preventDefault();
      if (opt.onMove) opt.onMove(cur.node, ev, ev.clientX - cur.x, ev.clientY - cur.y);
    }, { passive: false });

    function fin(ev) {
      if (!cur) return;
      if (ev && ev.pointerId != null && ev.pointerId !== cur.id) return;
      stopTimer();
      var node = cur.node, was = cur.on, moved = cur.moved;
      cur = null;
      lpStop();
      if (!was) return;
      var stop = function (e) { e.preventDefault(); e.stopPropagation(); };
      document.addEventListener("click", stop, true);
      setTimeout(function () { document.removeEventListener("click", stop, true); }, 420);
      if (opt.onEnd) opt.onEnd(node, ev, moved);
    }
    document.addEventListener("pointerup", fin, true);
    document.addEventListener("pointercancel", fin, true);
  }

  /** root 안의 pick 요소들을 꾹 눌러 끌어 순서를 바꾼다 (같은 줄이면 좌우, 줄이 다르면 위아래) */
  function lpSort(root, opt) {
    if (!root || root.__fxLpSort) return;
    root.__fxLpSort = true;
    var isItem = opt.isItem || function (c) { return !!(c.getAttribute && c.getAttribute("data-drag") != null); };
    lpPress(root, {
      ms: opt.ms == null ? 420 : opt.ms,
      pick: opt.pick,
      skip: opt.skip,
      onStart: function (node) { node.classList.add("fx-lp-drag"); if (opt.onStart) opt.onStart(node); },
      onMove: function (node, ev) {
        var box = opt.box ? opt.box(node) : node.parentNode;
        if (!box) return;
        var kids = [], i, c;
        for (i = 0; i < box.children.length; i++) {
          c = box.children[i];
          if (c === node || !isItem(c)) continue;
          kids.push(c);
        }
        var best = null, bd = 1e9;
        for (i = 0; i < kids.length; i++) {
          var r = kids[i].getBoundingClientRect();
          var d = Math.abs(ev.clientX - (r.left + r.width / 2)) + Math.abs(ev.clientY - (r.top + r.height / 2));
          if (d < bd) { bd = d; best = kids[i]; }
        }
        if (!best) return;
        var rr = best.getBoundingClientRect(), nr = node.getBoundingClientRect();
        var sameRow = Math.abs(rr.top - nr.top) < Math.min(rr.height, nr.height) * 0.7;
        var after = sameRow ? (ev.clientX > rr.left + rr.width / 2) : (ev.clientY > rr.top + rr.height / 2);
        try { box.insertBefore(node, after ? best.nextSibling : best); } catch (e) {}
        if (opt.onMove) opt.onMove(node, box);
      },
      onEnd: function (node, ev, moved) {
        node.classList.remove("fx-lp-drag");
        if (opt.onEnd) opt.onEnd(node, moved);
      }
    });
  }

  /** 짧은 안내 한 줄 (fq-toast 재사용) */
  function fxSay(msg, ms) {
    if (!document.body) return;
    var el = document.getElementById("fxSay");
    if (!el) {
      el = document.createElement("div");
      el.id = "fxSay";
      el.className = "fq-toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add("show");
    if (fxSay._t) clearTimeout(fxSay._t);
    fxSay._t = setTimeout(function () { el.classList.remove("show"); }, ms || 2200);
  }

  /* ══ 상단 탭 — 꾹 눌러 순서 바꾸기 (2026-12-17) ═══════════════════════════
     탭 칩을 400ms 꾹 누른 뒤 끌면 자리가 바뀌고, 그 순서를 localStorage 에 남긴다.
     · 자리는 칩마다 붙는 안정된 열쇠(navKeyOf)로 적는다 — 파일명·역할이 그대로다.
     · 첫 화면에서 nmInit 이 순서를 굳히기 전에 저장된 순서를 먼저 적용한다.
     · 화면 위에 떠 있는 고정 탭바(.fx-navbar 복제본)도 같은 순서로 맞춘다. */
  var NAVORD = "fx_nav_order_v1";
  var navOrderUi = { bound: false };

  function navKeyOf(el) {
    if (!el || !el.classList) return "";
    if (el.__fxNavKey) return el.__fxNavKey;
    var k = "";
    if (el.classList.contains("nav-badge--home")) k = "home";
    else if (el.classList.contains("nav-badge--study")) k = "study";
    else if (el.hasAttribute("data-fx-st")) k = "timer";
    else if (el.hasAttribute("data-fx-calc-open")) k = "calc";
    else if (el.hasAttribute("data-fx-aihub-open")) k = "aihub";
    else {
      var href = String(el.getAttribute("href") || "");
      if (href) {
        href = href.split("#")[0].split("?")[0].replace(/^https?:\/\/[^/]+\//, "").replace(/^\.\//, "").replace(/\/+$/, "");
        k = "h:" + (href || "root");
      } else {
        k = "t:" + String(el.textContent || "").replace(/\s+/g, "").slice(0, 14);
      }
    }
    el.__fxNavKey = k;
    return k;
  }

  function navOrderRead() {
    try {
      var a = JSON.parse(localStorage.getItem(NAVORD) || "[]");
      return Array.isArray(a) ? a.filter(function (k) { return typeof k === "string" && k; }) : [];
    } catch (e) { return []; }
  }
  function navOrderWrite(keys) {
    try { localStorage.setItem(NAVORD, JSON.stringify(keys || [])); } catch (e) {}
  }
  function navIsChip(c) {
    if (!c || !c.classList) return false;
    if (c.classList.contains("nav-sep")) return false;
    if (c.classList.contains("fx-nav-row")) return false;
    if (c.hasAttribute("data-fx-more")) return false;
    return c.classList.contains("nav-badge") || c.classList.contains("fx-st");
  }
  /** 저장된 열쇠 순서대로 칩을 다시 세운다. 모르는 칩은 뒤에 그대로 둔다. */
  function navSortByKeys(box, keys) {
    if (!box || !keys || !keys.length) return false;
    var items = [], i, c;
    for (i = 0; i < box.children.length; i++) {
      c = box.children[i];
      if (navIsChip(c)) items.push(c);
    }
    if (items.length < 2) return false;
    var dec = [];
    for (i = 0; i < items.length; i++) {
      var at = keys.indexOf(navKeyOf(items[i]));
      dec.push({ el: items[i], at: at < 0 ? 1e6 : at, i: i });
    }
    dec.sort(function (a, b) { return a.at - b.at || a.i - b.i; });
    var frag = document.createDocumentFragment();
    for (i = 0; i < dec.length; i++) frag.appendChild(dec[i].el);
    box.appendChild(frag);
    /* 구분선은 페이지 탭과 도구 단추 사이로 다시 */
    var sep = box.querySelector(".nav-sep");
    if (sep) {
      var firstTool = null;
      for (i = 0; i < dec.length; i++) if (dec[i].el.classList.contains("nav-badge--tool")) { firstTool = dec[i].el; break; }
      if (firstTool) { sep.hidden = false; box.insertBefore(sep, firstTool); }
      else sep.hidden = true;
    }
    return true;
  }
  function navBoxOf(nav) { return nmRowBox(nav) || nav; }
  /** 지금 탭 줄에 보이는 순서 + ⋯ 안 순서를 통째로 저장한다 */
  function navSaveOrder(nav) {
    if (!nav) return;
    var box = navBoxOf(nav), st = nav.__fxMore, els = [], keys = [], i, c;
    for (i = 0; i < box.children.length; i++) {
      c = box.children[i];
      if (navIsChip(c)) els.push(c);
    }
    if (st && st.panel) {
      for (i = 0; i < st.panel.children.length; i++) {
        c = st.panel.children[i];
        if (navIsChip(c)) els.push(c);
      }
    }
    for (i = 0; i < els.length; i++) keys.push(navKeyOf(els[i]));
    navOrderWrite(keys);
    if (st) { st.order = els; st.sig = ""; }
    /* 화면 위 고정 탭바(복제본)도 같은 순서로 */
    var clones = document.querySelectorAll(".pagenav.fx-navbar");
    for (i = 0; i < clones.length; i++) navSortByKeys(navBoxOf(clones[i]), keys);
    fxSay("탭 순서를 저장했습니다 · 꾹 눌러 끌면 다시 바꿀 수 있어요");
  }
  /** 탭 칩에 꾹 눌러 끌기 배선 (줄이 다시 그려져도 살아 있도록 한 번만) */
  function navWireSort(nav) {
    if (!nav || nav.__fxNavSort) return;
    nav.__fxNavSort = true;
    var row = navBoxOf(nav);
    /* <a> 는 기본으로 끌어 옮기기(drag & drop)가 걸려 있다 — 그러면 포인터 이벤트가
       끊겨 꾹 눌러 끌기가 먹지 않는다. 모든 칩에서 브라우저 기본 끌기를 꺼 둔다. */
    var chips = row.querySelectorAll(".nav-badge, .fx-st");
    for (var ci = 0; ci < chips.length; ci++) chips[ci].setAttribute("draggable", "false");
    lpSort(row, {
      pick: ".nav-badge, .fx-st",
      isItem: navIsChip,
      skip: function (node) { return node.hasAttribute("data-fx-more"); },
      onStart: function () {
        nav.__fxDrag = true;
        if (nav.__fxDragT) clearTimeout(nav.__fxDragT);
        /* 어떤 이유로든 끝 신호를 놓쳐도 12초 뒤에는 다시 그릴 수 있게 */
        nav.__fxDragT = setTimeout(function () { nav.__fxDrag = false; nav.__fxDragT = 0; }, 12000);
        fxSay("끌어서 자리를 옮기세요", 1200);
      },
      onEnd: function (node, moved) {
        if (nav.__fxDragT) { clearTimeout(nav.__fxDragT); nav.__fxDragT = 0; }
        nav.__fxDrag = false;
        if (moved) navSaveOrder(nav);
        else fxSay("꾹 누른 채로 끌면 탭 순서가 바뀝니다", 1800);
      }
    });
  }

  // Contenteditable also covers the sticky-note and rich text fields, including IME composition.
  function keyboardEditing(ev) {
    if (ev.isComposing || ev.keyCode === 229 || ev.key === "Process") return true;
    var t = ev.target;
    return !!(t && (t.isContentEditable || (t.closest && t.closest(
      "input, textarea, select, [role=textbox], [role=combobox], [role=spinbutton], [role=slider]"
    ))));
  }

  /* ── ⏱ 초소형 공부 타이머 (상단 탭바 · ⏱️ 공부시간 바로 옆) ──────
     2026-12-02 · ?v=14 / ?v=25 에 ↺ 초기화(되돌리기 포함) 추가
     · 상태: localStorage["fx_study_timer_v1"] = { running, startedAt, accumulatedMs }
       startedAt(시작 시각)을 남기므로 페이지를 옮기거나 새로고침해도 이어서 흐른다.
     · 저장: 공부시간 트래커(study-tracker)와 같은 Supabase quiz_sync 행
       (sync_key = yooninsu1_study_tracker_v1)에 오늘(Asia/Seoul) 기록을
       entries[YYYY-MM-DD] = { minutes, at } 형태로 합산한다(fetch → merge → upsert).
       다른 필드(monthlyGoals·briefingsByDate·exam·resetAt…)는 건드리지 않는다.        */
  var ST_STORE = "fx_study_timer_v1";
  var ST_SUPABASE = "https://rodxhpayhngqnovhkvdu.supabase.co";
  var ST_ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK";
  var ST_SYNC = "yooninsu1_study_tracker_v1";
  var ST_REST = ST_SUPABASE + "/rest/v1/quiz_sync";
  // undo = 초기화 직전 상태(되돌리기용, 메모리에만 6초 보관)
  var stUi = { saving: false, note: "", noteUntil: 0, timer: null, bound: false, undo: null };
  var ST_UNDO_MS = 6000;

  function stRead() {
    var out = { running: false, startedAt: 0, accumulatedMs: 0 };
    try {
      var raw = localStorage.getItem(ST_STORE);
      if (!raw) return out;
      var obj = JSON.parse(raw);
      if (!obj || typeof obj !== "object") return out;
      var acc = Number(obj.accumulatedMs);
      var start = Number(obj.startedAt);
      var run = !!obj.running && start > 0;
      // 기기 시계가 뒤로 튄 경우(시작 시각이 미래)에는 흐르지 않는 것으로 본다
      if (run && start > Date.now() + 60000) run = false;
      return {
        running: run,
        startedAt: run ? start : 0,
        accumulatedMs: isFinite(acc) && acc > 0 ? acc : 0
      };
    } catch (e) { return out; }
  }

  function stWrite(obj) {
    try {
      localStorage.setItem(ST_STORE, JSON.stringify({
        running: !!obj.running,
        startedAt: obj.startedAt || 0,
        accumulatedMs: Math.max(0, Math.round(obj.accumulatedMs || 0)),
        /* 2026-12-08 3차 패치 — 기기 간 이어달리기에서 '어느 쪽이 최신인가'를
           가리는 값. 기존 저장분에 없으면 지금 시각으로 채운다. */
        updatedAt: Number(obj.updatedAt) || Date.now(),
        sessionId: Number(obj.sessionId) || 0
      }));
    } catch (e) {}
  }

  function stElapsed(obj) {
    var s = obj || stRead();
    return Math.max(0, s.accumulatedMs + (s.running ? Date.now() - s.startedAt : 0));
  }

  function stClock(ms) {
    var sec = Math.floor(Math.max(0, ms) / 1000);
    var h = Math.floor(sec / 3600);
    var m = Math.floor((sec % 3600) / 60);
    var s = sec % 60;
    var two = function (n) { return n < 10 ? "0" + n : String(n); };
    return h ? h + ":" + two(m) + ":" + two(s) : two(m) + ":" + two(s);
  }

  /** 오늘 날짜(한국 시간) YYYY-MM-DD */
  function stToday() {
    try {
      var fmt = new Intl.DateTimeFormat("en-CA", {
        timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit"
      });
      var v = fmt.format(new Date());
      if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return v;
    } catch (e) {}
    var d = new Date(Date.now() + 9 * 3600 * 1000);
    var two = function (n) { return n < 10 ? "0" + n : String(n); };
    return d.getUTCFullYear() + "-" + two(d.getUTCMonth() + 1) + "-" + two(d.getUTCDate());
  }

  function stMarkup() {
    var wrap = document.createElement("span");
    wrap.className = "fx-st";
    wrap.setAttribute("data-fx-st", "");
    wrap.setAttribute("role", "group");
    wrap.setAttribute("aria-label", "공부 타이머");
    /* 2026-12-14 — 저장·되돌리기·초기화를 한 묶음(.fx-st-extra)으로 감싼다.
       폰(≤480px)에서는 이 묶음이 타이머 **위로 떠서** 여섯 개 상단바가 한 줄을 지킨다. */
    wrap.innerHTML =
      '<span class="fx-st-label"><i aria-hidden="true"></i><span>집중 타이머</span><small data-fx-st-status>대기 중</small></span>' +
      '<button type="button" class="fx-st-toggle" data-fx-st-toggle aria-pressed="false">' +
        '<span class="fx-st-ico" data-fx-st-ico aria-hidden="true">▶</span>' +
        '<span class="fx-st-clock" data-fx-st-clock>00:00</span>' +
      '</button>' +
      '<span class="fx-st-signal" aria-hidden="true"><svg viewBox="0 0 320 38" preserveAspectRatio="none" focusable="false"><path d="M0 27 C36 32 58 9 90 17 S135 34 165 23 S209 7 237 15 S283 33 320 18"/><path d="M0 19 C41 3 56 29 89 22 S138 8 167 19 S211 29 244 19 S291 5 320 22"/><path d="M0 28 C44 19 67 25 101 29 S155 23 179 27 S221 34 254 27 S296 19 320 26"/></svg></span>' +
      '<span class="fx-st-extra">' +
        '<button type="button" class="fx-st-save" data-fx-st-save title="지금까지 한 시간을 공부시간 기록에 더합니다" hidden>저장</button>' +
        '<button type="button" class="fx-st-undo" data-fx-st-undo title="초기화한 시간을 되돌립니다" hidden>되돌리기</button>' +
        '<button type="button" class="fx-st-reset" data-fx-st-reset title="타이머 초기화 — 지금까지 흐른 시간을 0으로 (기록에 저장된 시간은 그대로)" aria-label="타이머 초기화">↺</button>' +
      '</span>';
    return wrap;
  }

  function initStudyTimer() {
    var nav = document.querySelector(".pagenav");
    if (!nav || /\/records\.html$/.test(location.pathname)) return;
    /* 2026-12-14 — 상단바 여섯 개 고정(홈·공부시간·▶00:00·오늘의 공부·라디오·⋯)에
       맞춰, data-fx-no-timer 가 붙은 화면(ai-hub·team-guide)에도 타이머를 세운다.
       (예전에는 그 화면에서만 타이머를 빼서 상단바 모양이 달랐다) */
    if (!nav.querySelector("[data-fx-st]")) {
      var box = stMarkup();
      /* 2026-12-07 (?v=36): 탭 줄 맨 끝(오른쪽 구석)에서 꺼내 ⏱️ 공부시간 바로 뒤에
         세운다. 고정 탭바에서도 왼쪽 붙박이(lead) 안에 들어가 스크롤·400px 에서도
         잘리지 않고 늘 같은 자리에 보인다. study-badge 가 없으면 줄 끝에 붙인다. */
      var studyBadge = nav.querySelector(".nav-badge--study");
      if (studyBadge && studyBadge.parentNode === nav) studyBadge.insertAdjacentElement("afterend", box);
      else nav.appendChild(box);
    }
    stRender();
    if (!stUi.timer) stUi.timer = window.setInterval(stRender, 500);
    if (stUi.bound) return;
    stUi.bound = true;

    document.addEventListener("click", function (ev) {
      var el = ev.target;
      if (!el || !el.closest) return;
      if (el.closest("[data-fx-st-toggle]")) { ev.preventDefault(); stToggle(); return; }
      if (el.closest("[data-fx-st-save]")) { ev.preventDefault(); stSave(); return; }
      if (el.closest("[data-fx-st-reset]")) { ev.preventDefault(); stReset(); return; }
      if (el.closest("[data-fx-st-undo]")) { ev.preventDefault(); stUndo(); }
    });
    window.addEventListener("storage", function (ev) {
      if (!ev || ev.key === ST_STORE) { stRender(); stWakeSync(stRead().running); }
    });
    // The dedicated Space shortcut wins over a focused navigation tab, not other controls.
    document.addEventListener("keydown", function (ev) {
      if (ev.code !== "Space" && ev.key !== " " && ev.key !== "Spacebar") return;
      if (ev.defaultPrevented || ev.ctrlKey || ev.metaKey || ev.altKey || ev.shiftKey || keyboardEditing(ev)) return;
      if (document.documentElement.classList.contains("fx-auth-locked") || swipeOverlay()) return;
      var t = ev.target;
      var control = t && t.closest && t.closest("button, a[href], summary, [role='button'], [role='tab'], [role='link']");
      if (control && !control.matches(".pagenav a.nav-badge, .ed-quiz a, .round-chip, .round-tabs button, .round-tabs a")) return;
      ev.preventDefault();  // suppress both scroll and native tab activation, including key repeat
      if (ev.repeat) return;
      stToggle();
      stNote(stRead().running ? "Space · 시작" : "Space · 일시정지", 1600);
    });
    window.addEventListener("pageshow", function () { stRender(); stPull(true); });
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState !== "visible") return;
      stRender();
      stWakeSync(stRead().running);
      stPull(true);          /* 폰에서 탭으로 돌아왔을 때 다른 기기 시간을 이어받는다 */
    });
    stWakeBind();
    stWakeSync(stRead().running);
    stPull(true);            /* 새로고침·다른 기기 진입 시 서버 상태와 맞춘다 */
  }

  function stRender() {
    var s = stRead();
    var ms = stElapsed(s);
    var note = (stUi.note && Date.now() < stUi.noteUntil) ? stUi.note : "";
    var shown = note || stClock(ms);
    var nodes = document.querySelectorAll("[data-fx-st]");
    for (var i = 0; i < nodes.length; i++) {
      var w = nodes[i];
      var toggle = w.querySelector("[data-fx-st-toggle]");
      var ico = w.querySelector("[data-fx-st-ico]");
      var clockEl = w.querySelector("[data-fx-st-clock]");
      var save = w.querySelector("[data-fx-st-save]");
      var status = w.querySelector("[data-fx-st-status]");
      var phase = s.running ? "집중 중" : (ms >= 1000 ? "일시정지" : "대기 중");
      if (status && status.textContent !== phase) status.textContent = phase;
      var canUndo = !!(stUi.undo && Date.now() < stUi.undo.until);
      var cls = "fx-st" + (s.running ? " is-run" : "") + (note ? " is-note" : "") + (canUndo ? " is-undo" : "");
      if (w.className !== cls) w.className = cls;
      if (ico) {
        /* 2026-12-17 — 타이머 단추도 공통 SVG 아이콘으로(assets/fx-icons.js).
           아이콘 모듈이 없으면 예전 이모지로 그대로 떨어진다. */
        var ic = note ? "checkCircle" : (s.running ? "pause" : "play");
        if (ico.dataset.icon !== ic) {
          ico.dataset.icon = ic;
          ico.innerHTML = (window.FXIcon && FXIcon.has(ic)) ? FXIcon.html(ic) : (note ? "✅" : (s.running ? "⏸" : "▶"));
        }
      }
      if (clockEl && clockEl.textContent !== shown) clockEl.textContent = shown;
      if (toggle) {
        toggle.setAttribute("aria-pressed", s.running ? "true" : "false");
        toggle.setAttribute("aria-label", s.running ? "공부 타이머 일시정지" : "공부 타이머 시작");
        toggle.title = s.running ? "일시정지 · 저장하면 공부시간에 더해집니다" : "공부 타이머 시작";
      }
      var undo = w.querySelector("[data-fx-st-undo]");
      var reset = w.querySelector("[data-fx-st-reset]");
      if (save) {
        var show = ms >= 1000 && !canUndo;
        if (save.hidden !== !show) save.hidden = !show;
        if (stUi.saving !== save.disabled) save.disabled = stUi.saving;
        var label = stUi.saving ? "저장 중" : "저장";
        if (save.textContent !== label) save.textContent = label;
      }
      if (undo) {
        if (undo.hidden !== !canUndo) undo.hidden = !canUndo;
      }
      if (reset) {
        // 초기화할 시간이 있을 때만(1초 이상 흐름·실행 중) 보여 준다 → 평소 상단 바 폭은 그대로
        var showReset = !canUndo && (ms >= 1000 || s.running);
        if (reset.hidden !== !showReset) reset.hidden = !showReset;
      }
      stFitExtra(w);
    }
  }

  /* 2026-12-15 — 폰에서 [저장]·[되돌리기]·[↺] 가 줄 밖으로 잘리지 않게.
     (12-14 에는 이 묶음을 타이머 위로 띄워 상단바 overflow 에 통째로 가려졌다.
      이제는 시계 오른쪽 줄 안에 서는데, 안내문("초기화됨 · 저장분은 그대로")이
      시계를 넓히면 줄 끝을 넘겨 [되돌리기] 오른쪽이 잘릴 수 있다.)
     단추 구성이 바뀐 순간에만, 줄(.fx-nav-row)을 필요한 만큼만 옆으로 밀어
     단추 오른쪽 끝까지 보이게 한다 — 0.5초 렌더마다 하면 사용자가 줄을 밀어
     보는 것을 방해하므로, 바뀐 순간 한 번만 손댄다. */
  function stFitExtra(w) {
    var extra = w.querySelector(".fx-st-extra");
    if (!extra) return;
    var sig = "", i;
    for (i = 0; i < extra.children.length; i++) sig += extra.children[i].hidden ? "0" : "1";
    if (w.__fxStSig === sig) return;
    w.__fxStSig = sig;
    if (sig.indexOf("1") < 0) return;          // 보이는 단추가 없으면 그대로
    var row = w.parentNode;
    while (row && !(row.classList && row.classList.contains("fx-nav-row"))) row = row.parentNode;
    if (!row || row.scrollWidth <= row.clientWidth + 1) return;
    var rb = row.getBoundingClientRect(), eb = extra.getBoundingClientRect();
    var over = eb.right - rb.right;
    if (over > 0.5) {
      row.scrollLeft = Math.min(row.scrollWidth - row.clientWidth, row.scrollLeft + over + 6);
    }
  }

  function stNote(text, ms) {
    stUi.note = text || "";
    stUi.noteUntil = Date.now() + (ms || 0);
    stRender();
  }

  function stToggle() {
    stUi.undo = null;   // 타이머를 다시 만지면 초기화 되돌리기는 끝난다
    var s = stRead();
    if (s.running) {
      s.accumulatedMs = stElapsed(s);
      s.running = false;
      s.startedAt = 0;
    } else {
      s.running = true;
      s.startedAt = Date.now();
      if (!stMeta.sessionId) stMeta.sessionId = Date.now();
    }
    s.updatedAt = Date.now();
    stWrite(s);
    stRender();
    stWakeSync(s.running);   // 재생 중에는 화면이 자동으로 꺼지지 않게
    stPush();                // 다른 기기(탭↔폰)가 이어받도록 1회 기록
  }

  /* ↺ 초기화 — 실행 중인 타이머를 멈추고 지금 세션의 누적 시간을 0으로 되돌린다.
     · 저장(서버 기록)은 건드리지 않는다. 이미 공부시간에 더해 둔 분은 그대로 남고,
       아직 저장하지 않은 '이번에 흐른 시간'만 지운다.
     · 실수로 눌렀을 때를 위해 6초 동안 [되돌리기]로 직전 상태를 복구할 수 있다. */
  function stReset() {
    /* 저장(서버 기록) 중이면 초기화하지 않는다 — 방금 보낸 분이 화면에서
       사라지면 저장이 됐는지 안 됐는지 알 수 없게 된다. */
    if (stUi.saving) { stNote("저장 중 — 끝난 뒤에 초기화", 2200); return; }
    var s = stRead();
    var ms = stElapsed(s);
    stUi.undo = ms >= 1000 ? { state: s, until: Date.now() + ST_UNDO_MS } : null;
    /* ↺ 는 '아직 저장하지 않은 이번 경과'만 지운다.
       이미 저장해 공부시간에 더해 둔 누적 분은 서버·트래커에 그대로 남는다.
       전체를 지우려면 공부시간 페이지에서 한다(길게 누르면 그 안내가 뜬다). */
    stWrite({ running: false, startedAt: 0, accumulatedMs: 0, updatedAt: Date.now() });
    stNote("초기화됨 · 저장분은 그대로", ms >= 1000 ? ST_UNDO_MS : 1800);
    stWakeRelease();
    stPush();
  }

  function stUndo() {
    var u = stUi.undo;
    stUi.undo = null;
    if (!u || Date.now() > u.until) { stRender(); return; }
    stWrite(u.state);
    stNote("되돌렸어요", 2200);
  }

  function stSave() {
    if (stUi.saving) return;
    stUi.undo = null;
    var ms = stElapsed(stRead());
    if (ms < 1000) return;
    var addMin = Math.max(1, Math.round(ms / 60000));
    var day = stToday();

    /* Phase 2 (2026-12-03) — 공부시간은 세션(session_id) 단위로 outbox 에 먼저 적고,
       온라인이면 곧바로 플러시한다. 서버는 같은 session_id 를 두 번 더하지 않는다.
       (오프라인이면 이 기기에 남아 있다가 연결될 때 올라간다) */
    if (window.FQOffline) {
      stUi.saving = true;
      stNote("저장 중", 60000);
      window.FQOffline.saveTimerSession(addMin, day, window.FQOffline.uuid(), Date.now())
        .then(function () {
          stWrite({ running: false, startedAt: 0, accumulatedMs: 0, updatedAt: Date.now() });
          stWakeRelease();
          stPush();
          stNote("+" + addMin + "분 저장 중", 60000);
          return window.FQOffline.flush();
        })
        .then(function (ok) {
          stUi.saving = false;
          stNote(ok ? "+" + addMin + "분 저장됨" : "+" + addMin + "분 · 동기화 대기", 3000);
          window.setTimeout(stRender, 3200);
        })
        .catch(function () {
          stUi.saving = false;
          stNote("+" + addMin + "분 · 동기화 대기", 3200);
          window.setTimeout(stRender, 3400);
        });
      return;
    }

    var headers = {
      "apikey": ST_ANON,
      "Authorization": "Bearer " + ST_ANON,
      "Content-Type": "application/json"
    };

    stUi.saving = true;
    stNote("저장 중", 60000);

    // 응답이 영영 오지 않아도 저장 중에 갇히지 않게 12초에 끊는다(시간은 그대로 남는다)
    var ctrl = null;
    var watchdog = null;
    try {
      if (typeof AbortController === "function") {
        ctrl = new AbortController();
        watchdog = window.setTimeout(function () { try { ctrl.abort(); } catch (e) {} }, 12000);
      }
    } catch (e) { ctrl = null; }

    window.fetch(ST_REST + "?sync_key=eq." + encodeURIComponent(ST_SYNC) + "&select=sync_key,payload", {
      headers: headers,
      cache: "no-store",
      signal: ctrl ? ctrl.signal : undefined
    })
      .then(function (res) {
        if (!res || !res.ok) throw new Error("HTTP " + (res ? res.status : 0));
        return res.json();
      })
      .then(function (rows) {
        var row = (Array.isArray(rows) && rows.length) ? rows[0] : null;
        var base = (row && row.payload && typeof row.payload === "object") ? row.payload : {};
        var out = {};
        for (var k in base) {
          if (Object.prototype.hasOwnProperty.call(base, k)) out[k] = base[k];
        }
        if (!out.entries || typeof out.entries !== "object" || Object.prototype.toString.call(out.entries) !== "[object Object]") out.entries = {};
        /* 2026-12-07 2차 패치 — 타이머 분은 '수동 입력'(entries)이 아니라
           '사이트 자동 누적'(autoEntries)에 적는다. 트래커가 둘을 나눠 보여 주고
           합산/제외를 고를 수 있다. */
        if (!out.autoEntries || typeof out.autoEntries !== "object" || Object.prototype.toString.call(out.autoEntries) !== "[object Object]") out.autoEntries = {};
        if (!out.monthlyGoals || typeof out.monthlyGoals !== "object") out.monthlyGoals = {};
        if (!out.briefingsByDate || typeof out.briefingsByDate !== "object") out.briefingsByDate = {};
        out.baseUpdatedAt = out.baseUpdatedAt || null;
        out.resetAt = Math.max(0, Number(out.resetAt) || 0);
        out.pushedAt = Date.now();

        var prev = out.autoEntries[day];
        var prevMin = (prev && typeof prev === "object") ? Number(prev.minutes) : Number(prev);
        if (!isFinite(prevMin) || prevMin < 0) prevMin = 0;
        out.autoEntries[day] = { minutes: Math.round(prevMin) + addMin, at: Date.now() };

        var putHeaders = {
          "apikey": ST_ANON,
          "Authorization": "Bearer " + ST_ANON,
          "Content-Type": "application/json",
          "Prefer": "resolution=merge-duplicates,return=representation"
        };
        return window.fetch(ST_REST + "?on_conflict=sync_key", {
          method: "POST",
          headers: putHeaders,
          body: JSON.stringify([{ sync_key: ST_SYNC, payload: out }]),
          signal: ctrl ? ctrl.signal : undefined
        });
      })
      .then(function (res) {
        if (watchdog) window.clearTimeout(watchdog);
        if (!res || !res.ok) throw new Error("HTTP " + (res ? res.status : 0));
        stUi.saving = false;
        stWrite({ running: false, startedAt: 0, accumulatedMs: 0, updatedAt: Date.now() });
        stWakeRelease();
        stPush();
        stNote("+" + addMin + "분 저장됨", 2600);
        window.setTimeout(stRender, 2700);
      })
      .catch(function () {
        if (watchdog) window.clearTimeout(watchdog);
        // 실패하면 시간을 지우지 않는다 — 다시 저장할 수 있게 그대로 둔다
        stUi.saving = false;
        stNote("저장 실패", 3000);
        window.setTimeout(stRender, 3100);
      });
  }

  /* ── 🎧 라디오 이어듣기 · 반복 재생 ───────────────────────
     <audio src> 가 있는 페이지만 동작한다(radio.html).
     · 에피소드별 재생 위치를 localStorage["fx_radio_pos"] 에 저장/복원
     · 기본 반복 재생 ON — localStorage["fx_radio_loop"] 로 기억
     · 자동재생은 시도하지 않는다(브라우저 정책). 위치만 복원하고
       재생 버튼을 누르면 그 지점부터 시작된다.                      */
  var RADIO_POS_KEY = "fx_radio_pos";
  var RADIO_LOOP_KEY = "fx_radio_loop";

  function safeGet(key) {
    try { return localStorage.getItem(key); } catch (e) { return null; }
  }
  function safeSet(key, val) {
    try { localStorage.setItem(key, val); } catch (e) {}
  }
  function parsePos() {
    var raw = safeGet(RADIO_POS_KEY);
    if (!raw) return {};
    try {
      var obj = JSON.parse(raw);
      return obj && typeof obj === "object" && !Array.isArray(obj) ? obj : {};
    } catch (e) { return {}; }
  }
  function clock(sec) {
    sec = Math.max(0, Math.floor(sec || 0));
    var h = Math.floor(sec / 3600);
    var m = Math.floor((sec % 3600) / 60);
    var s = sec % 60;
    var two = function (n) { return n < 10 ? "0" + n : String(n); };
    return (h ? h + ":" + two(m) : String(m)) + ":" + two(s);
  }

  function initRadio() {
    /* 집중 배경음의 <audio>(data-fx-ambient="bgm")는 라디오 회차가 아니다 —
       이걸 함께 잡으면 홈·라디오의 재생 카드가 배경음 시간을 자기 회차처럼 보여 준다.
       (2026-12-11 배경음을 모든 탭에 이어 붙이면서 생긴 충돌) */
    var list = [].slice.call(document.querySelectorAll(window.FXMediaRouter?"section.ep audio[src]:not([data-fx-ambient])":"audio[src]:not([data-fx-ambient])"));
    if (!list.length) return;

    var pos = parsePos();
    var loopOn = safeGet(RADIO_LOOP_KEY) !== "off";
    var items = [];

    function persist() {
      safeSet(RADIO_POS_KEY, JSON.stringify(pos));
    }
    function keyOf(audio) {
      return String(audio.getAttribute("src") || "").split("?")[0].split("#")[0];
    }
    function savePos(item) {
      var a = item.audio;
      if (!item.touched && !(a.currentTime > 0)) return;
      var d = a.duration;
      if (!d || !isFinite(d)) return;
      var t = a.currentTime || 0;
      if (d - t < 4) t = 0;            // 끝자락은 처음부터
      if (t < 1) delete pos[item.key];
      else pos[item.key] = Math.round(t * 10) / 10;
      persist();
    }
    function setStatus(item, text) {
      if (item.status.textContent !== text) item.status.textContent = text;
    }
    function remaining(a) {
      var d = a.duration;
      if (!d || !isFinite(d)) return "";
      return clock(d - (a.currentTime || 0));
    }
    function paintLoop() {
      for (var i = 0; i < items.length; i++) {
        var it = items[i];
        it.audio.loop = loopOn;
        it.loopBtn.innerHTML = "🔁 반복 <b>" + (loopOn ? "ON" : "OFF") + "</b>";
        it.loopBtn.setAttribute("aria-pressed", loopOn ? "true" : "false");
        if (loopOn) it.loopBtn.classList.add("is-on");
        else it.loopBtn.classList.remove("is-on");
        it.loopBtn.title = loopOn ? "반복 재생 끄기 (기본 켜짐)" : "반복 재생 켜기";
      }
    }

    list.forEach(function (a) {
      var host = a.closest ? (a.closest(".audio-wrap") || a) : a;

      var tools = document.createElement("div");
      tools.className = "au-tools";

      var loopBtn = document.createElement("button");
      loopBtn.type = "button";
      loopBtn.className = "au-btn au-loop";

      var status = document.createElement("span");
      status.className = "au-status";

      var resetBtn = document.createElement("button");
      resetBtn.type = "button";
      resetBtn.className = "au-btn au-reset";
      resetBtn.textContent = "⏮ 처음부터";

      tools.appendChild(loopBtn);
      tools.appendChild(status);
      tools.appendChild(resetBtn);
      if (host.parentNode) host.parentNode.insertBefore(tools, host.nextSibling);
      else document.body.appendChild(tools);

      var item = {
        audio: a,
        key: keyOf(a),
        status: status,
        loopBtn: loopBtn,
        touched: false,
        restored: false,
        tickAt: 0
      };
      items.push(item);

      /* 저장된 위치 복원 — loadedmetadata 이후 currentTime 만 되돌린다 */
      function restore() {
        if (item.restored) return;
        /* 숨은 회차(다른 편 탭)는 화면에 보이게 될 때 복원한다 —
           열자마자 12편 전부의 위치를 되돌리면 숨은 회차가 마지막 조작
           오디오가 되어 미니 플레이어가 엉뚱한 편을 잡는다(2026-12-10). */
        var host = a.closest ? a.closest("section.ep") : null;
        if (host && host.hasAttribute("hidden")) {
          if (window.MutationObserver && !item.watchHidden) {
            item.watchHidden = true;
            var mo = new MutationObserver(function () {
              if (!host.hasAttribute("hidden")) {
                try { mo.disconnect(); } catch (e) {}
                item.watchHidden = false;
                restore();
              }
            });
            mo.observe(host, { attributes: true, attributeFilter: ["hidden"] });
          }
          return;
        }
        item.restored = true;
        var t = pos[item.key];
        var d = a.duration;
        if (typeof t !== "number" || !(t > 2) || !d || !isFinite(d) || t >= d - 2) return;
        try {
          a.currentTime = t;
          setStatus(item, "🎧 " + clock(t) + "부터 이어듣기 · 재생을 누르세요");
        } catch (e) {
          setStatus(item, "");
        }
      }
      if (a.readyState >= 1) restore();
      else a.addEventListener("loadedmetadata", restore);

      a.addEventListener("timeupdate", function () {
        var now = Date.now();
        if (now - item.tickAt < 1200) return;   // 1.2초 간격 저장
        item.tickAt = now;
        savePos(item);
        if (!a.paused && a.currentTime > 0) {
          var rest = remaining(a);
          if (rest) setStatus(item, "▶ 재생 중 · 남은 " + rest);
        }
      });

      a.addEventListener("play", function () {
        item.touched = true;
        // 한 번에 한 편만 — 다른 편이 재생 중이면 멈춘다(멈출 때 위치가 저장된다)
        for (var i = 0; i < items.length; i++) {
          var o = items[i];
          if (o !== item && !o.audio.paused) o.audio.pause();
        }
        var rest = remaining(a);
        setStatus(item, rest ? "▶ 재생 중 · 남은 " + rest : "▶ 재생 중");
      });

      a.addEventListener("pause", function () {
        savePos(item);
        if (a.ended) return;
        if (a.currentTime > 1) setStatus(item, "⏸ " + clock(a.currentTime) + " 지점 저장됨");
      });

      a.addEventListener("seeked", function () {
        item.touched = true;
        savePos(item);
      });

      a.addEventListener("ended", function () {
        item.touched = true;
        savePos(item);
        setStatus(item, "다 들었습니다 · ⏮ 처음부터 다시");
      });

      resetBtn.addEventListener("click", function () {
        item.touched = true;
        try { a.currentTime = 0; } catch (e) {}
        delete pos[item.key];
        persist();
        setStatus(item, "⏮ 처음부터");
      });

      loopBtn.addEventListener("click", function () {
        loopOn = !loopOn;
        safeSet(RADIO_LOOP_KEY, loopOn ? "on" : "off");
        paintLoop();
      });
    });

    paintLoop();

    /* ── 2026-12-08 3차 패치 (11·16번) ───────────────────────────
       · 각 마당 카드의 [▶ 여기부터] 버튼 → 그 지점으로 이동해 재생
       · navigator.mediaSession — 안드로이드 알림바·잠금화면에서 재생/일시정지,
         화면이 꺼진 뒤에도 재생이 유지되도록 메타데이터·핸들러를 등록한다
       · 지금 보고 있는 회차만 preload="auto" 로 미리 받는다(10편 전체를
         받으면 80 MB 를 넘으므로 나머지는 metadata 로 둔다)               */
    /* 오디오가 아직 메타데이터·시크 구간을 준비하지 못했으면 currentTime 지정이
       무시된다(안드로이드 크롬에서 흔하다). 준비될 때까지 기다렸다 다시 걸고,
       재생이 시작된 뒤 목표 지점과 크게 어긋나면 한 번 더 맞춘다. */
    function seekRadio(a, sec) {
      var target = Math.max(0, sec || 0);
      var tries = 0;
      function set() {
        try { a.currentTime = target; } catch (e) {}
      }
      function ensure() {
        tries++;
        set();
        if (tries < 8 && Math.abs((a.currentTime || 0) - target) > 2.5) {
          window.setTimeout(ensure, 220 * tries);
        }
      }
      if (a.readyState >= 1) {
        set();
        try { var p1 = a.play(); if (p1 && p1.catch) p1.catch(function () {}); } catch (e) {}
        window.setTimeout(ensure, 260);
        return;
      }
      var once = function () {
        a.removeEventListener("loadedmetadata", once);
        a.removeEventListener("canplay", once);
        try { var p2 = a.play(); if (p2 && p2.catch) p2.catch(function () {}); } catch (e) {}
        ensure();
      };
      a.addEventListener("loadedmetadata", once);
      a.addEventListener("canplay", once);
      try { a.load(); } catch (e) {}
    }

    function itemOfEp(ep) {
      if (!ep) return null;
      for (var i = 0; i < items.length; i++) {
        var host = items[i].audio.closest ? items[i].audio.closest(".ep") : null;
        if (host && host.getAttribute("data-ep") === ep) return items[i];
      }
      return null;
    }

    function mediaTitle(item) {
      var ep = item.audio.closest ? item.audio.closest(".ep") : null;
      var t = "";
      if (ep) {
        var h = ep.querySelector(".player-title") || ep.querySelector("h1") || ep.querySelector(".part-title");
        if (h) t = (h.textContent || "").replace(/\s+/g, " ").trim();
      }
      return t || "소방기술사 라디오";
    }

    /* ── 2026-12-10 · 라디오 미디어 컨트롤러 (알림바·잠금화면 재생/정지) ──
       이전에는 이 파일(fx.js)과 fx5-radio.js 가 각각 mediaSession 핸들러를
       등록해, 나중에 실행된 쪽이 앞의 것을 덮어썼다. 그래서 알림바 버튼이
       ‘어느 회차를 멈출지’ 잃어버리고 아무 일도 하지 않는 경우가 있었다.
       지금은 등록 주체를 이 컨트롤러 하나로 모으고(window.FXMedia),
       fx5-radio.js 도 자기 핸들러를 따로 걸지 않고 여기에 맡긴다.
       · 대상 회차: 재생 중 → 마지막으로 조작한 회차 → 화면에 보이는 회차
       · play/pause/stop/seek·이전/다음 마당을 모두 여기서 처리하고
         상태(playbackState·재생 위치)도 한 곳에서만 갱신한다.            */
    var media = { last: null, bound: false, posAt: 0, playRetry: 0 };

    function mediaTarget() {
      var i;
      for (i = 0; i < items.length; i++) {
        if (!items[i].audio.paused && !items[i].audio.ended) return items[i];
      }
      if (media.last && items.indexOf(media.last) > -1) return media.last;
      var vis = document.querySelector(".ep:not([hidden]) audio[src]");
      if (vis) for (i = 0; i < items.length; i++) if (items[i].audio === vis) return items[i];
      return items[0] || null;
    }

    function mediaSync(item) {
      item = item || mediaTarget();
      if(window.FXMediaRouter){if(item&&window.FXMediaRouter.active(item.audio))window.FXMediaRouter.metadata(item.audio);return;}
      if (!("mediaSession" in navigator)) return;
      if (item && window.MediaMetadata) {
        try {
          var ep = item.audio.closest ? item.audio.closest(".ep") : null;
          var date = ep ? String(ep.getAttribute("data-ep") || "") : "";
          navigator.mediaSession.metadata = new window.MediaMetadata({
            title: mediaTitle(item),
            artist: "소방기술사 라디오 · 인준 낭독",
            album: date ? (date + " · 07:00 회차") : "소방기술사 라디오",
            artwork: [
              { src: new URL("icons/icon-192.png", document.baseURI).href, sizes: "192x192", type: "image/png" },
              { src: new URL("icons/icon-512.png", document.baseURI).href, sizes: "512x512", type: "image/png" }
            ]
          });
        } catch (e) {}
      }
      mediaPaint(item);
    }

    /* 알림바 진행바·버튼 모양을 ‘지금 상태 그대로’ 맞춘다.
       재생 중인 회차가 있으면 그 회차가 언제나 기준이다 —
       다른 회차가 메타데이터만 받아 왔다고 상태가 ‘정지’로 뒤집히면 안 된다. */
    function mediaPaint(item) {
      if(window.FXMediaRouter){var owned=window.FXMediaRouter.current();if(owned&&window.FXMediaRouter.active(owned))window.FXMediaRouter.paint(owned,false);return;}
      if (!("mediaSession" in navigator)) return;
      var ms = navigator.mediaSession;
      var cur = null;
      for (var i = 0; i < items.length; i++) {
        if (!items[i].audio.paused && !items[i].audio.ended) { cur = items[i]; break; }
      }
      item = cur || item || mediaTarget();
      try { ms.playbackState = cur ? "playing" : "paused"; } catch (e) {}
      if (!item) return;
      var a = item.audio, d = a.duration;
      if (!d || !isFinite(d) || d <= 0) return;
      var t = isFinite(a.currentTime) ? Math.max(0, Math.min(d, a.currentTime)) : 0;
      try {
        ms.setPositionState({ duration: d, playbackRate: (a.playbackRate > 0 ? a.playbackRate : 1), position: t });
      } catch (e) {}
    }

    function mediaPause() {
      for (var i = 0; i < items.length; i++) { try { items[i].audio.pause(); } catch (e) {} }
      mediaPaint(mediaTarget());
    }

    function mediaPlay(item) {
      item = item || mediaTarget();
      if (!item) return;
      var a = item.audio;
      media.last = item;
      try { a.preload = "auto"; } catch (e) {}
      if(window.FXMediaRouter){window.FXMediaRouter.play(a);return;}
      function fire() {
        var p = null;
        try { p = a.play(); } catch (e) {}
        if (p && p.catch) {
          p.catch(function () {
            /* 알림바에서 온 재생이 한 번 거절되기도 한다 — 짧게 한 번만 다시 */
            if (media.playRetry) return;
            media.playRetry = window.setTimeout(function () {
              media.playRetry = 0;
              try { var q = a.play(); if (q && q.catch) q.catch(function () {}); } catch (e) {}
              mediaPaint(item);
            }, 260);
          });
        }
        mediaPaint(item);
      }
      fire();
      if (a.readyState < 1) window.setTimeout(function () { if (a.paused) fire(); }, 1200);
    }

    function mediaToggle() {
      var it = mediaTarget();
      if (!it) return;
      if (it.audio.paused || it.audio.ended) mediaPlay(it);
      else mediaPause();
    }

    function mediaSeek(sec) {
      var it = mediaTarget();
      if (!it) return;
      var a = it.audio;
      var d = (a.duration && isFinite(a.duration)) ? a.duration - 0.2 : 1e9;
      try { a.currentTime = Math.max(0, Math.min(d, sec)); } catch (e) {}
      mediaPaint(it);
    }
    function mediaSeekBy(delta) {
      var it = mediaTarget();
      if (!it) return;
      mediaSeek((it.audio.currentTime || 0) + delta);
    }

    function bindMediaSession() {
      if(window.FXMediaRouter)return;
      if (!("mediaSession" in navigator) || media.bound) return;
      media.bound = true;
      var ms = navigator.mediaSession;
      function set(name, fn) { try { ms.setActionHandler(name, fn); } catch (e) {} }
      set("play", function () { mediaPlay(); });
      set("pause", function () { mediaPause(); });
      set("stop", function () { mediaPause(); });
      /* 2026-12-12 · 윤인수 님 "알림바에 15초 앞/뒤 버튼이 없다"
         → 양쪽 모두 15초(브라우저가 seekOffset 을 주면 그 값을 존중).
         예전엔 앞으로가 30초여서 알림바·차량 버튼이 15초씩 움직이지 않았다. */
      set("seekbackward", function (d) { mediaSeekBy(-((d && d.seekOffset) || 15)); });
      set("seekforward", function (d) { mediaSeekBy((d && d.seekOffset) || 15); });
      set("seekto", function (d) { if (d && typeof d.seekTime === "number") mediaSeek(d.seekTime); });
      /* 이전·다음 버튼은 fx5-radio.js 가 ‘마당(구간)’ 단위로 맡는다 */
    }

    /* 페이지 어디서든 쓸 수 있게 — fx5-radio.js·미니 플레이어도 이걸 쓴다 */
    window.FXMedia = {
      play: mediaPlay,
      pause: mediaPause,
      toggle: mediaToggle,
      seek: mediaSeek,
      seekBy: mediaSeekBy,
      target: mediaTarget,
      sync: mediaPaint,
      /* 진행바를 1초에 한 번만 갱신한다 */
      tick: function (force) {
        var now = Date.now();
        if (!force && now - media.posAt < 900) return;
        media.posAt = now;
        mediaPaint();
      }
    };

    items.forEach(function (it) {
      if(window.FXMediaRouter)window.FXMediaRouter.register(it.audio,{metadata:function(){var ep=it.audio.closest(".ep"),date=ep?ep.getAttribute("data-ep"):"";return {title:mediaTitle(it),artist:"소방패스 라디오",album:date?date+" · 06:00 회차":"소방패스 라디오",artwork:[{src:new URL("icons/icon-512.png",document.baseURI).href,sizes:"512x512",type:"image/png"}]};},step:function(d){if(window.FXRadioMediaStep)window.FXRadioMediaStep(d);else mediaSeekBy(d*15);},error:function(){if(it.status)it.status.textContent="재생하지 못했습니다. 다시 눌러 주세요.";}});
      it.audio.addEventListener("play", function () {
        media.last = it;
        try { it.audio.preload = "auto"; } catch (e) {}
        mediaSync(it);
      });
      it.audio.addEventListener("pause", function () { mediaPaint(it); });
      it.audio.addEventListener("ended", function () { mediaPaint(it); });
      it.audio.addEventListener("loadedmetadata", function () {
        /* 받아만 온 회차의 메타데이터가 재생 중인 회차의 알림바를 덮지 않게 */
        if (!it.audio.paused || it === media.last) mediaSync(it);
        else mediaPaint();
      });
      /* 사용자가 어느 회차를 조작했는지 — 알림바가 그 회차를 잡도록 */
      it.audio.addEventListener("pointerdown", function () { media.last = it; });
      it.audio.addEventListener("seeking", function () { mediaPaint(it); });
    });

    document.addEventListener("click", function (ev) {
      var b = ev.target && ev.target.closest ? ev.target.closest("[data-seek]") : null;
      if (!b) return;
      var ep = b.getAttribute("data-seek-ep") || "";
      var it = itemOfEp(ep);
      if (!it) return;
      ev.preventDefault();
      var sec = Math.max(0, (Number(b.getAttribute("data-seek")) || 0) - 0.4);
      try { it.audio.preload = "auto"; } catch (e) {}
      seekRadio(it.audio, sec);
      var stat = it.status;
      if (stat) stat.textContent = "▶ " + clock(sec) + " 지점부터 재생";
    });

    /* 지금 열려 있는 회차만 미리 받아 둔다 */
    (function () {
      var pick = document.querySelector(".ep:not([hidden]) audio[src]");
      for (var i = 0; i < items.length; i++) {
        try { items[i].audio.preload = (items[i].audio === pick) ? "auto" : "metadata"; } catch (e) {}
      }
    })();

    bindMediaSession();

    function saveAll() {
      for (var i = 0; i < items.length; i++) savePos(items[i]);
    }
    window.addEventListener("pagehide", saveAll);
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "hidden") saveAll();
    });
  }

  /* ── 🧮 팝업 계산기 ─────────────────────────────────────
     2026-12-02 · ?v=18
     어느 탭에서든 문제를 풀다가 페이지를 떠나지 않고 쓴다.
     · 탭바의 타이머 옆 [🧮] 로 열고 닫는다 (✕ · Esc · 바깥 누르기)
     · 사칙연산 · 괄호 · √ · x² · log · ln · ⌫ · C · =
     · eval 은 쓰지 않는다 — 아래 calcEval() 이 직접 토큰을 읽어 계산한다.  */
  /* Independent scientific calculator, fx-991CW-style keypad and Solver. No eval. */
  var calcUi={open:false,expr:"",lastNum:null,lastVal:null,resultText:"",mode:"",bound:false,shift:false,angle:"deg",fmt:"auto",app:"calc",stage:"input",menu:"",menuIndex:0,target:"x",equation:"",vars:{A:0,B:0,C:0,D:0,E:0,F:0,x:0,y:0,z:0},history:[],histIndex:0,cur:0,functions:{f:null,g:null},menuStack:[],approx:false,numberMode:"norm",normMode:1,fractionMode:"improper",complexMode:"rect",engineer:false,decimalMark:"dot",digitSeparator:false,digits:10,undo:[],eqData:[],eqN:0,eqIndex:0,solverResult:null,insertMode:false};
  var CW_STORAGE="fx_calc_state_v2";
  function cwSave(){try{localStorage.setItem(CW_STORAGE,JSON.stringify({angle:calcUi.angle,fmt:calcUi.fmt,numberMode:calcUi.numberMode,normMode:calcUi.normMode,fractionMode:calcUi.fractionMode,complexMode:calcUi.complexMode,engineer:calcUi.engineer,decimalMark:calcUi.decimalMark,digitSeparator:calcUi.digitSeparator,contrast:calcUi.contrast,digits:calcUi.digits,vars:calcUi.vars,lastVal:calcUi.lastVal,functions:calcUi.functions,history:calcUi.history}));}catch(e){}}
  function cwLoad(){try{var z=JSON.parse(localStorage.getItem(CW_STORAGE)||"null");if(!z)return;for(var k of ["angle","fmt","numberMode","normMode","fractionMode","complexMode","engineer","decimalMark","digitSeparator","contrast","digits","lastVal"])if(z[k]!=null)calcUi[k]=z[k];for(var k of Object.keys(calcUi.vars))if(Number.isFinite(z.vars?.[k]))calcUi.vars[k]=z.vars[k];for(var k of ["f","g"])if(typeof z.functions?.[k]==="string")calcUi.functions[k]=z.functions[k];if(Array.isArray(z.history))calcUi.history=z.history.filter(x=>typeof x==="string").slice(-50);calcUi.histIndex=calcUi.history.length;}catch(e){}}
  var CALC_KEYS=[
    ["ON","ON",""],["home","HOME",""],["up","▲",""],["pageup","⇈",""],["settings","SETTINGS",""],["return","↶",""],["left","◀",""],["ok","OK",""],["right","▶",""],["pagedown","⇊",""],
    ["shift","SHIFT",""],["variable","VARIABLE",""],["function","f(x)","FUNCTION"],["down","▼",""],["catalog","CATALOG",""],["tools","TOOLS",""],
    ["x","x","QR"],["frac","▭⁄▭","□ ▫/▫"],["sqrt","√▭","ⁿ√"],["pow","▭^▭","x⁻¹"],["sq","x²","log"],["logbase","logₐ▭","ln"],
    ["ans","Ans",""],["sin","sin","sin⁻¹"],["cos","cos","cos⁻¹"],["tan","tan","tan⁻¹"],["(","(","="],[")",")",","],
    ["7","7","π"],["8","8","e"],["9","9","i"],["back","DEL","INS"],["C","AC","OFF"],
    ["4","4","A"],["5","5","B"],["6","6","C"],["mul","×",""],["div","÷",""],
    ["1","1","D"],["2","2","E"],["3","3","F"],["add","+","°′″"],["sub","−","(-)"],
    ["0","0","x"],[".",".","y"],["exp10","×10ˣ","z"],["format","FORMAT",""],["eq","EXE","≈"]
  ];
  function calcAst(raw){
    var s=String(raw).replace(/−/g,"-").replace(/×/g,"*").replace(/÷/g,"/").replace(/√/g,"sqrt").replace(/π/g,"pi"),t=[],i=0,m;
    while(i<s.length){if(/\s/.test(s[i])){i++;continue;}var r=s.slice(i);
      if(m=r.match(/^(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?/)){t.push({k:"n",v:m[0]});i+=m[0].length;continue;}
      if(m=r.match(/^(?:asinh|acosh|atanh|sinh|cosh|tanh|asin|acos|atan|deriv|integ|sum|sqrt|cbrt|root|frac|mixed|dms|logbase|log|ln|sin|cos|tan|abs|exp|fact|nCr|nPr|pi|Ans|f|g|[A-Fxyz]|e)/)){t.push({k:"id",v:m[0]});i+=m[0].length;continue;}
      if("+-*/^(),²!%□".includes(s[i])){t.push({k:s[i]});i++;continue;}throw Error("잘못된 문자: "+s[i]);}
    if(t.length>400)throw Error("식이 너무 깁니다");var p=0,peek=()=>t[p],at=k=>peek()?.k===k,take=k=>at(k)?(p++,true):false,expect=k=>{if(!take(k))throw Error("괄호 또는 입력 확인");};
    function expr(){var a=term();while(at("+")||at("-")){var op=t[p++].k;a={k:op,a,b:term()};}return a;}
    function term(){var a=perm();while(at("*")||at("/")){var op=t[p++].k;a={k:op,a,b:perm()};}return a;}
    function perm(){var a=implicit();while(at("id")&&["nCr","nPr"].includes(peek().v)){var op=t[p++].v;a={k:"fn",v:op,args:[a,implicit()]};}return a;}
    function implicit(){var a=unary();while(at("n")||at("(")||(at("id")&&!["nCr","nPr"].includes(peek().v))){a={k:"*",a,b:unary()};}return a;}
    function unary(){if(take("-"))return{k:"neg",a:unary()};if(take("+"))return unary();return power();}
    function power(){var a=primary();while(at("²")||at("!")||at("%")){a={k:t[p++].k,a};}if(take("^"))a={k:"^",a,b:unary()};return a;}
    function primary(){if(take("(")){var a=expr();expect(")");return{k:"group",a};}var u=t[p++];if(!u)throw Error("수식 입력 필요");if(u.k==="n"||u.k==="□")return u;if(u.k!=="id")throw Error("수식 오류");if(["pi","e","Ans","A","B","C","D","E","F","x","y","z"].includes(u.v))return u;expect("(");var args=[expr()];while(take(","))args.push(expr());expect(")");return{k:"fn",v:u.v,args};}
    var a=expr();if(p!==t.length)throw Error("수식 끝 확인");return a;
  }
  function calcEvalAst(a,vs,depth){vs=vs||calcUi.vars;depth=depth||0;if(depth>12)throw Error("순환함수");
    var n,v,w,f,ev=b=>calcEvalAst(b,vs,depth),rad=calcUi.angle==="deg"?Math.PI/180:calcUi.angle==="grad"?Math.PI/200:1;
    switch(a.k){case"n":n=Number(a.v);if(n===0&&/[1-9]/.test(a.v.split(/[eE]/)[0]))throw Error("Math ERROR · 계산 범위");n=calcRange(n);break;case"id":n=a.v==="pi"?Math.PI:a.v==="e"?Math.E:a.v==="Ans"?(calcUi.lastVal??0):vs[a.v];break;case"group":n=ev(a.a);break;case"neg":n=-ev(a.a);break;case"²":n=ev(a.a)**2;break;case"!":n=factorial(ev(a.a));break;case"%":n=ev(a.a)/100;break;case"+":case"-":v=ev(a.a);w=ev(a.b);n=v+(a.k==="+"?1:-1)*(a.b.k==="%"?v*w:w);break;case"*":n=ev(a.a)*ev(a.b);break;case"/":w=ev(a.b);if(w===0)throw Error("0으로 나눌 수 없음");n=ev(a.a)/w;break;case"^":v=ev(a.a);w=ev(a.b);if(v===0&&w===0)throw Error("Math ERROR · 0^0");if(v<0&&!Number.isInteger(w)){var rat=calcRat(a.b);if(!rat||rat[1]%2n===0n)throw Error("Math ERROR · 실수 정의역");n=(rat[0]%2n===0n?1:-1)*Math.pow(-v,w);}else n=v**w;if(v!==0&&n===0)throw Error("Math ERROR · 계산 범위");break;case"fn":
      f=a.v;if(["deriv","integ","sum"].includes(f)){if(a.args.length!==(f==="deriv"?2:3))throw Error("Argument ERROR · 인수 개수");var evx=x=>calcEvalAst(a.args[0],Object.assign({},vs,{x}),depth+1),lo=ev(a.args[1]),hi=a.args.length>2?ev(a.args[2]):0;if(f==="deriv"){var h=1e-4*Math.max(1,Math.abs(lo)),d1=(evx(lo+h)-evx(lo-h))/(2*h),d2=(evx(lo+h/2)-evx(lo-h/2))/h;n=(4*d2-d1)/3;if(Math.abs(d1-d2)>1e-4*Math.max(1,Math.abs(n)))throw Error("Cannot Solve · 미분 수렴");}else if(f==="sum"){if(!Number.isSafeInteger(lo)||!Number.isSafeInteger(hi)||hi<lo||hi-lo>100000)throw Error("Argument ERROR · 합 범위");n=0;var corr=0;for(var i=lo;i<=hi;i++){var y=evx(i)-corr,t=n+y;corr=(t-n)-y;n=t;}}else{var count=0;function val(x){if(++count>50000)throw Error("Time Out · 적분");return evx(x);}function sim(a,b,fa,fm,fb){return(b-a)*(fa+4*fm+fb)/6;}function adapt(a,b,fa,fm,fb,whole,tol,depth){var m=(a+b)/2,fl=val((a+m)/2),fr=val((m+b)/2),l=sim(a,m,fa,fl,fm),r=sim(m,b,fm,fr,fb),delta=l+r-whole;if(Math.abs(delta)<15*tol)return l+r+delta/15;if(depth===0)throw Error("Cannot Solve · 적분 수렴");return adapt(a,m,fa,fl,fm,l,tol/2,depth-1)+adapt(m,b,fm,fr,fb,r,tol/2,depth-1);}if(lo===hi)n=0;else{var l=val(lo),r=val(hi),m=val((lo+hi)/2),whole=sim(lo,hi,l,m,r);n=adapt(lo,hi,l,m,r,whole,1e-10*Math.max(1,Math.abs(whole)),18);}}break;}v=ev(a.args[0]);w=a.args.length>1?ev(a.args[1]):NaN;
      if(["mixed","dms"].includes(f)&&a.args.length!==3)throw Error("인수 3개 필요");if(["frac","root","logbase","nCr","nPr"].includes(f)&&a.args.length!==2)throw Error("인수 2개 필요");if(!["mixed","dms","frac","root","logbase","nCr","nPr","log"].includes(f)&&a.args.length!==1||f==="log"&&![1,2].includes(a.args.length))throw Error("인수 1개 필요");
      if(f==="dms"){var sec=ev(a.args[2]);if(w<0||w>=60||sec<0||sec>=60)throw Error("Argument ERROR · 분·초");n=(v<0?-1:1)*(Math.abs(v)+w/60+sec/3600);}else if(f==="mixed"){var den=ev(a.args[2]);if(den===0)throw Error("0으로 나눌 수 없음");n=v+(v<0?-1:1)*w/den;}else if(f==="frac"){if(w===0)throw Error("0으로 나눌 수 없음");n=v/w;}else if(f==="logbase")n=Math.log(w)/Math.log(v);else if(f==="root")n=w<0&&Number.isInteger(v)&&Math.abs(v%2)===1?-((-w)**(1/v)):w**(1/v);
      else if(f==="sin"||f==="cos"||f==="tan"){var bound=calcUi.angle==="deg"?9e9:calcUi.angle==="grad"?1e10:157079632.7;if(Math.abs(v)>=bound)throw Error("Math ERROR · 각도 범위");var period=calcUi.angle==="deg"?360:calcUi.angle==="grad"?400:Math.PI*2,rv=(v%period)*rad;if(f==="tan"&&Math.abs(Math.cos(rv))<1e-14)throw Error("Math ERROR · 탄젠트 정의역");n=Math[f](rv);if(Math.abs(n)<1e-15)n=0;}
      else if(["asin","acos","atan"].includes(f))n=Math[f](v)/rad;else if(f==="log")n=a.args.length===2?Math.log(w)/Math.log(v):Math.log10(v);else if(f==="ln")n=Math.log(v);else if(f==="fact")n=factorial(v);else if(f==="nCr"||f==="nPr"){if(!Number.isSafeInteger(v)||!Number.isSafeInteger(w)||w<0||v<w||v>=1e10)throw Error("Argument ERROR · 정수 범위");if(f==="nCr")w=Math.min(w,v-w);n=1;for(var j=0;j<w;j++){n*=f==="nCr"?(v-j)/(j+1):v-j;if(n>=1e100||j>10000)throw Error("Math ERROR · 계산 범위");}}
      else if(f==="f"||f==="g"){if(!calcUi.functions[f])throw Error("Not Defined");n=calcEvalAst(calcAst(calcUi.functions[f]),Object.assign({},vs,{x:v}),depth+1);}
      else if(["sqrt","cbrt","abs","exp","sinh","cosh","tanh","asinh","acosh","atanh"].includes(f)){n=Math[f](v);if(f==="exp"&&n===0)throw Error("Math ERROR · 계산 범위");}else throw Error("미지원 함수");break;default:throw Error("수식 오류");}
    if(!Number.isFinite(n))throw Error("Math ERROR · 정의역 또는 계산 범위");return n;
  }
  function factorial(n){if(!Number.isInteger(n)||n<0||n>69)throw Error("Math ERROR · 팩토리얼 범위");var v=1;for(var i=2;i<=n;i++)v*=i;return v;}
  function calcRange(v){if(!Number.isFinite(v)||Math.abs(v)>=1e100||(v!==0&&Math.abs(v)<1e-99))throw Error("Math ERROR · 계산 범위");return v;}
  function calcEval(str,vs){var a=calcAst(str),r=calcRat(a);return calcRange(r?Number(r[0])/Number(r[1]):calcEvalAst(a,vs));}
  function calcNormalize(s){var t=String(s||"").trim();var open=(t.match(/\(/g)||[]).length-(t.match(/\)/g)||[]).length;while(open-->0)t+=")";return t;}
  function calcFmt(v){if(!Number.isFinite(v))return "오류";if(v===0)return"0";return String(Number(v.toPrecision(10)));}
  function calcRat(a){var gcd=(a,b)=>{a=a<0n?-a:a;b=b<0n?-b:b;while(b){var c=a%b;a=b;b=c;}return a||1n;},red=(n,d)=>{if(!d)throw 0;if(d<0n){n=-n;d=-d;}var g=gcd(n,d);return[n/g,d/g];};
    function go(a){if(a.k==="n"){var m=a.v.match(/^(\d*\.?\d*)(?:[eE]([+-]?\d+))?$/);if(!m)throw 0;var [i,f=""]=m[1].split("."),p=Number(m[2]||0)-f.length;if(Math.abs(p)>50)throw 0;var n=BigInt((i||"0")+f);return p>=0?[n*10n**BigInt(p),1n]:red(n,10n**BigInt(-p));}
      if(a.k==="fn"&&a.v==="sqrt"){var q=go(a.args[0]);if(q[0]<0n)throw 0;function irt(x){if(x<2n)return x;var g=1n<<BigInt(Math.ceil(x.toString(2).length/2));for(;;){var z=(g+x/g)/2n;if(z>=g)return g;g=z;}}var rn=irt(q[0]),rd=irt(q[1]);if(rn*rn===q[0]&&rd*rd===q[1])return red(rn,rd);throw 0;}if(a.k==="group")return go(a.a);if(a.k==="%"){var pr=go(a.a);return red(pr[0],pr[1]*100n);}if((a.k==="+"||a.k==="-")&&a.b.k==="%"){var l=go(a.a),r=go(a.b);return red(l[0]*(r[1]+(a.k==="+"?r[0]:-r[0])),l[1]*r[1]);}if(a.k==="neg"){var [n,d]=go(a.a);return[-n,d];}if(a.k==="fn"&&a.v==="mixed"){var whole=go(a.args[0]),part=go({k:"fn",v:"frac",args:a.args.slice(1)});return red(whole[0]*part[1]+(whole[0]<0n?-1n:1n)*part[0]*whole[1],whole[1]*part[1]);}if(a.k==="fn"&&a.v==="frac")a={k:"/",a:a.args[0],b:a.args[1]};var [n,d]=go(a.a);if(a.k==="²")return red(n*n,d*d);var [m,e]=go(a.b);if(a.k==="+")return red(n*e+m*d,d*e);if(a.k==="-")return red(n*e-m*d,d*e);if(a.k==="*")return red(n*m,d*e);if(a.k==="/")return red(n*e,d*m);if(a.k==="^"&&e===1n&&m>=-50n&&m<=50n){if(n===0n&&m===0n)throw 0;return m>=0?red(n**m,d**m):red(d**(-m),n**(-m));}throw 0;}
    try{var r=go(a);if(r[0].toString().length+r[1].toString().length>80)return null;return r;}catch(e){return null;}
  }
  function calcMath(a){if(a.k==="□")return "<mo>□</mo>";var op={"*":"×","/":"÷","+":"+","-":"−"};if(a.k==="n")return "<mn>"+a.v+"</mn>";if(a.k==="id")return "<mi>"+(a.v==="pi"?"π":a.v)+"</mi>";if(a.k==="neg")return "<mrow><mo>−</mo>"+calcMath(a.a)+"</mrow>";if(a.k==="group")return "<mrow><mo>(</mo>"+calcMath(a.a)+"<mo>)</mo></mrow>";if(a.k==="²")return "<msup><mrow>"+calcMath(a.a)+"</mrow><mn>2</mn></msup>";if(a.k==="!"||a.k==="%")return "<mrow>"+calcMath(a.a)+"<mo>"+a.k+"</mo></mrow>";if(a.k==="^")return "<msup><mrow>"+calcMath(a.a)+"</mrow><mrow>"+calcMath(a.b)+"</mrow></msup>";if(a.k==="/"||(a.k==="fn"&&a.v==="frac")){var [n,d]=a.k==="/"?[a.a,a.b]:a.args;return"<mfrac><mrow>"+calcMath(n)+"</mrow><mrow>"+calcMath(d)+"</mrow></mfrac>";}if(a.k==="fn"){if(a.v==="mixed")return "<mrow>"+calcMath(a.args[0])+"<mfrac><mrow>"+calcMath(a.args[1])+"</mrow><mrow>"+calcMath(a.args[2])+"</mrow></mfrac></mrow>";if(a.v==="sqrt")return "<msqrt>"+calcMath(a.args[0])+"</msqrt>";if(a.v==="root")return"<mroot><mrow>"+calcMath(a.args[1])+"</mrow><mrow>"+calcMath(a.args[0])+"</mrow></mroot>";if(a.v==="logbase")return"<mrow><msub><mi>log</mi><mrow>"+calcMath(a.args[0])+"</mrow></msub><mo>(</mo>"+calcMath(a.args[1])+"<mo>)</mo></mrow>";return"<mrow><mi>"+a.v+"</mi><mo>(</mo>"+a.args.map(calcMath).join("<mo>,</mo>")+"<mo>)</mo></mrow>";}return"<mrow>"+calcMath(a.a)+"<mo>"+op[a.k]+"</mo>"+calcMath(a.b)+"</mrow>";}
  function calcVars(a,set,depth){set=set||new Set();depth=depth||0;if(depth>12)throw Error("Circular ERROR");if(a.k==="id"&&Object.hasOwn(calcUi.vars,a.v))set.add(a.v);if(a.a)calcVars(a.a,set,depth);if(a.b)calcVars(a.b,set,depth);if(a.args)for(var j=0;j<a.args.length;j++){var z=a.args[j];if(j===0&&["deriv","integ","sum"].includes(a.v)){var bound=calcVars(z,new Set(),depth);bound.delete("x");bound.forEach(v=>set.add(v));}else calcVars(z,set,depth);}if(a.k==="fn"&&["f","g"].includes(a.v)&&calcUi.functions[a.v]){var inner=calcVars(calcAst(calcUi.functions[a.v]),new Set(),depth+1);inner.delete("x");inner.forEach(x=>set.add(x));}return set;}
  function calcEquation(s){var q=String(s).split("=");if(q.length>2||!q[0]||q.length===2&&!q[1])throw Error("Syntax ERROR · 방정식 확인");return [calcAst(calcNormalize(q[0])),calcAst(calcNormalize(q[1]||"0"))];}
  function calcScale(a,vs){if(a.k==="+"||a.k==="-")return calcScale(a.a,vs)+calcScale(a.b,vs);if(a.k==="group"||a.k==="neg")return calcScale(a.a,vs);return Math.abs(calcEvalAst(a,vs));}
  function calcSolve(s,key,initial){
    var [a,b]=calcEquation(s),found=new Set([...calcVars(a),...calcVars(b)]);if(!found.has(key))throw Error("Variable ERROR");
    var get=x=>{var vs=Object.assign({},calcUi.vars,{[key]:x}),l=calcEvalAst(a,vs),r=calcEvalAst(b,vs);return {x,f:l-r,scale:Math.max(calcScale(a,vs)+calcScale(b,vs),Number.MIN_VALUE)};};
    var safe=x=>{try{if(!Number.isFinite(x)||Math.abs(x)>=1e100)return null;return get(x);}catch(e){return null;}},good=y=>y&&(y.f===0||Math.abs(y.f)/y.scale<=2e-14);
    function finish(y){var x=y.x;for(var k=6;k<=15;k++){var z=safe(Number(x.toPrecision(k)));if(z&&z.f===0&&Math.abs(z.x-x)<=1e-8*Math.max(1e-12,Math.abs(x))) {y=z;break;}}if(Math.abs(y.x)<1e-10){var zero=safe(0);if(zero&&zero.f===0)y=zero;}var h=Math.max(1e-12,Math.abs(y.x)*1e-6);var l=safe(y.x-h),r=safe(y.x+h);if(l&&r&&l.f===0&&r.f===0)throw Error("Cannot Solve · 해가 유일하지 않음");return {x:y.x,residual:y.f};}
    var seeds=[initial],p=safe(initial);if(!p)throw Error("Math ERROR · 초기값 정의역");
    if(p.f===0)return finish(p);
    // Newton with adaptive finite differences and scale-relative residual AND step convergence.
    function attempt(seed){var y=safe(seed);if(!y)return null;var lastStep=Infinity;
      for(var i=0;i<350;i++){if(y.f===0)return finish(y);if(good(y)&&lastStep<=1e-12*Math.max(1e-12,Math.abs(y.x)))return finish(y);
        if(Math.abs(y.x)<1e-10){var zz=safe(0);if(zz&&zz.f===0)return finish(zz);}
        var h=Math.max(1e-16,Math.abs(y.x)*1e-6),l=safe(y.x-h),r=safe(y.x+h),d=l&&r?(r.f-l.f)/(2*h):r?(r.f-y.f)/h:l?(y.f-l.f)/h:NaN;if(!Number.isFinite(d)||d===0)break;
        var step=y.f/d, next=null;for(var j=0;j<28;j++){var q=safe(y.x-step);if(q&&Math.abs(q.f)<Math.abs(y.f)){next=q;break;}step/=2;}if(!next){if(good(y))return finish(y);break;}lastStep=Math.abs(next.x-y.x);y=next;
      }return null;
    }
    var quick=attempt(initial);if(quick)return quick;
    // Expand both directions around initial; use sign brackets then Newton seeds for even roots.
    var oldL=p,oldR=p,step=Math.max(1e-12,Math.abs(initial)*1e-8);
    for(var i=0;i<65;i++,step*=2){var l=safe(initial-step),r=safe(initial+step);
      for(var pair of [[l,oldL],[oldR,r]]){var lo=pair[0],hi=pair[1];if(!lo||!hi)continue;if(lo.f===0)return finish(lo);if(hi.f===0)return finish(hi);if(Math.sign(lo.f)===Math.sign(hi.f))continue;for(var j=0;j<140;j++){var mid=safe(lo.x+(hi.x-lo.x)/2);if(!mid)break;if(mid.f===0||(good(mid)&&Math.abs(hi.x-lo.x)<=1e-12*Math.max(1e-12,Math.abs(mid.x))))return finish(mid);if(mid.x===lo.x||mid.x===hi.x)break;if(Math.sign(mid.f)===Math.sign(lo.f))lo=mid;else hi=mid;}}
      if(i%5===0){if(l){var z=attempt(l.x);if(z)return z;}if(r){var z=attempt(r.x);if(z)return z;}}
      oldL=l;oldR=r;
    }throw Error("Cannot Solve · 초기값 변경 후 다시 시도");
  }
  // Partial-pivot equation solver; 2–4 variables.
  function calcSimultaneous(rows){var n=rows.length;if(n<2||n>4||rows.some(r=>r.length!==n+1))throw Error("Dimension ERROR");
    function gcd(a,b){a=a<0n?-a:a;b=b<0n?-b:b;while(b){var c=a%b;a=b;b=c;}return a||1n;}
    function R(a,b=1n){if(!b)throw Error("Math ERROR");if(b<0n){a=-a;b=-b;}var g=gcd(a,b);return[a/g,b/g];}
    function rat(v){var m=String(v).match(/^(-?)(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?$/i);if(!m)throw Error("Math ERROR");var q=BigInt(m[2]+(m[3]||""))*(m[1]?-1n:1n),e=Number(m[4]||0)-(m[3]||"").length;return e>=0?R(q*10n**BigInt(e)):R(q,10n**BigInt(-e));}
    var sub=(a,b)=>R(a[0]*b[1]-b[0]*a[1],a[1]*b[1]),mul=(a,b)=>R(a[0]*b[0],a[1]*b[1]),div=(a,b)=>R(a[0]*b[1],a[1]*b[0]),a=rows.map(r=>r.map(rat)),row=0,piv=[];
    for(var j=0;j<n&&row<n;j++){var p=a.findIndex((r,i)=>i>=row&&r[j][0]!==0n);if(p<0)continue;[a[row],a[p]]=[a[p],a[row]];var v=a[row][j];for(var k=j;k<=n;k++)a[row][k]=div(a[row][k],v);for(var i=0;i<n;i++)if(i!==row){v=a[i][j];for(var k=j;k<=n;k++)a[i][k]=sub(a[i][k],mul(v,a[row][k]));}piv.push(j);row++;}
    if(row<n)throw Error(a.some(r=>r.slice(0,n).every(v=>v[0]===0n)&&r[n][0]!==0n)?"No Solution":"Infinite Solution");
    function numeric(r){if(!r[0])return 0;var sign=r[0]<0n?-1:1,u=(r[0]<0n?-r[0]:r[0]).toString(),d=r[1].toString();return calcRange(sign*(Number(u.slice(0,16))/Number(d.slice(0,16)))*10**(Math.max(0,u.length-16)-Math.max(0,d.length-16)));}
    var result=Array(n);piv.forEach((j,i)=>result[j]=numeric(a[i][n]));return result;}



  function cwExactFactors(c){
    var gcd=(x,y)=>{x=x<0n?-x:x;y=y<0n?-y:y;while(y){var z=x%y;x=y;y=z;}return x||1n;},
    R=(n,d=1n)=>{if(!d)throw Error("zero denominator");if(d<0n){n=-n;d=-d;}var g=gcd(n,d);return[n/g,d/g];},
    sub=(a,b)=>R(a[0]*b[1]-b[0]*a[1],a[1]*b[1]),mul=(a,b)=>R(a[0]*b[0],a[1]*b[1]),div=(a,b)=>R(a[0]*b[1],a[1]*b[0]),
    trim=a=>{while(a.length&&a[0][0]===0n)a.shift();return a;},zero=()=>[0n,1n];
    function rat(v){var m=String(v).match(/^(-?)(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?$/i);if(!m)throw Error("coefficient");var n=BigInt(m[2]+(m[3]||""))*(m[1]?-1n:1n),p=Number(m[4]||0)-(m[3]||"").length;return p>=0?R(n*10n**BigInt(p)):R(n,10n**BigInt(-p));}
    function divide(a,b){a=a.slice();var q=Array.from({length:Math.max(0,a.length-b.length+1)},zero),offset=0;while(a.length>=b.length){var k=div(a[0],b[0]);q[offset++]=k;for(var j=0;j<b.length;j++)a[j]=sub(a[j],mul(k,b[j]));a.shift();}return[trim(q),trim(a)];}
    function monic(a){return a.map(x=>div(x,a[0]));}
    function factor(a){a=monic(a);var n=a.length-1;if(n<=1)return[a];var b=trim(a.slice(0,-1).map((v,j)=>mul(v,R(BigInt(n-j))))),u=a;while(b.length){var rem=divide(u,b)[1];u=b;b=rem;}if(u.length<=1)return[a];u=monic(u);var [q,remainder]=divide(a,u);if(remainder.length||q.length<2||u.length>=a.length)throw Error("factor");return factor(q).concat(factor(u));}
    try{return factor(c.map(rat)).map(a=>a.map(v=>Number(v[0])/Number(v[1])));}catch(e){return null;}
  }
  function calcPolynomial(c,noFactor){var n=c.length-1;if(n<1||n>4||!c[0])throw Error("Argument ERROR · 최고차항");if(n===1)return[[-c[1]/c[0],0]];if(!noFactor){var factors=cwExactFactors(c);if(factors&&factors.length>1)return factors.flatMap(f=>calcPolynomial(f,true)).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);}c=c.map(x=>x/c[0]);var add=(a,b)=>[a[0]+b[0],a[1]+b[1]],mul=(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],div=(a,b)=>{var d=b[0]**2+b[1]**2;return[(a[0]*b[0]+a[1]*b[1])/d,(a[1]*b[0]-a[0]*b[1])/d];},abs=a=>Math.hypot(...a),poly=z=>c.slice(1).reduce((v,k)=>add(mul(v,z),[k,0]),[1,0]);
    if(n===2){var disc=c[1]**2-4*c[2];if(disc>=0){var q=-.5*(c[1]+(c[1]>=0?1:-1)*Math.sqrt(disc));return q===0?[[0,0],[0,0]]:[[q,0],[c[2]/q,0]].sort((a,b)=>a[0]-b[0]);}return[[-c[1]/2,Math.sqrt(-disc)/2],[-c[1]/2,-Math.sqrt(-disc)/2]];}
    // Detect exact full-multiplicity root or exact repeated rational-like candidate from derivative.
    var center=-c[1]/n, powc=[1];for(var i=0;i<n;i++){var rr=Array(powc.length+1).fill(0);powc.forEach((v,j)=>{rr[j]+=v;rr[j+1]-=v*center;});powc=rr;}
    if(powc.every((v,j)=>Math.abs(v-c[j])<=2*Number.EPSILON*Math.max(1,Math.abs(c[j]))))return Array.from({length:n},()=>[center,0]);
    if(n===4){var p=c[1]/2,q=(c[2]-p*p)/2;if(Math.abs(2*p*q-c[3])<=4*Number.EPSILON*Math.max(1,Math.abs(c[3]))&&Math.abs(q*q-c[4])<=4*Number.EPSILON*Math.max(1,Math.abs(c[4]))){var roots=calcPolynomial([1,p,q]);return [roots[0],roots[0],roots[1],roots[1]].sort((a,b)=>a[0]-b[0]||a[1]-b[1]);}}
    var derivative=c.slice(0,-1).map((v,j)=>v*(n-j)),dr=[];try{dr=calcPolynomial(derivative);}catch(e){}
    for(var root of dr){if(Math.abs(root[1])>1e-12*Math.max(1,Math.abs(root[0])))continue;for(var digits=8;digits<=15;digits++){var r=Number(root[0].toPrecision(digits)),cs=c.slice(),mult=0;while(cs.length>1){var d=[cs[0]];for(var i=1;i<cs.length-1;i++)d.push(cs[i]+r*d[i-1]);var rem=cs[cs.length-1]+r*d[d.length-1],scale=cs.reduce((a,v,j)=>a+Math.abs(v)*Math.max(1,Math.abs(r))**(cs.length-1-j),0);if(Math.abs(rem)>2*Number.EPSILON*scale)break;cs=d;mult++;}if(mult>=2){var rr=Array.from({length:mult},()=>[r,0]);if(cs.length===2)rr.push([-cs[1]/cs[0],0]);else if(cs.length>2)rr=rr.concat(calcPolynomial(cs));return rr.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);}}}
    var radius=1+Math.max(...c.slice(1).map(Math.abs)),converged=false,z=Array.from({length:n},(_,i)=>[radius*Math.cos(2*Math.PI*i/n+.3),radius*Math.sin(2*Math.PI*i/n+.3)]);
    for(var i=0;i<1500;i++){var max=0,next=z.map((v,j)=>{var den=z.reduce((a,w,k)=>k===j?a:mul(a,sub(v,w)),[1,0]),d=div(poly(v),den);max=Math.max(max,abs(d));return sub(v,d);});z=next;if(max<1e-12*Math.max(1,...z.map(abs))){converged=true;break;}}
    if(!converged||z.some(v=>!Number.isFinite(abs(v))||abs(poly(v))>1e-9*c.reduce((a,k,j)=>a+Math.abs(k)*Math.max(1,abs(v))**(n-j),0)))throw Error("Cannot Solve · 수치 검증 실패");
    // Reconstruct coefficients to reject spurious or poorly converged roots.
    var rec=[[1,0]];for(var v of z){var r=Array.from({length:rec.length+1},()=>[0,0]);for(var j=0;j<rec.length;j++){r[j]=add(r[j],rec[j]);r[j+1]=sub(r[j+1],mul(rec[j],v));}rec=r;}
    if(rec.some((v,j)=>abs(sub(v,[c[j],0]))>1e-10*Math.max(1,Math.abs(c[j]))))throw Error("Cannot Solve · 다중근 수치 검증 실패");
    return z.map(v=>[v[0],Math.abs(v[1])<1e-10*Math.max(1,Math.abs(v[0]))?0:v[1]]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
  }
  function calcPanel(){return document.getElementById("fxCalc");}
  function calcParts(){var box=calcPanel();return box?{box,expr:box.querySelector("[data-fx-calc-expr]"),out:box.querySelector("[data-fx-calc-out]"),natural:box.querySelector("[data-cw-natural]"),status:box.querySelector("[data-cw-status]"),menu:box.querySelector("[data-cw-menu]")}:null;}

  function cwSymbolAtom(a){
    if(a.k==="group")return cwSymbolAtom(a.a);
    if(a.k==="id"&&a.v==="pi")return{n:1n,d:1n,k:"pi",v:1};
    if(a.k==="fn"&&a.v==="sqrt"&&a.args.length===1){var r=calcRat(a.args[0]);if(!r||r[0]<=0n||r[0]>100000000n||r[1]>100000000n)return null;var val=Number(r[0])*Number(r[1]);if(!Number.isSafeInteger(val)||val>1000000000)return null;var n=1,v=val;for(var i=2;i*i<=v;i++)while(v%(i*i)===0){n*=i;v/=i*i;}if(v===1)return null;var nn=BigInt(n),dd=r[1],g1=nn,g2=dd;while(g2){var gg=g1%g2;g1=g2;g2=gg;}return{n:nn/g1,d:dd/g1,k:"sqrt",v};}
    if(a.k==="neg"){var z=cwSymbolAtom(a.a);return z?{...z,n:-z.n}:null;}
    if(a.k==="*"||a.k==="/"){var z=cwSymbolAtom(a.a),t=calcRat(a.b);if(!z&&a.k==="*"){z=cwSymbolAtom(a.b);t=calcRat(a.a);}if(!z||!t||a.k==="/"&&t[0]===0n)return null;var n=z.n*(a.k==="*"?t[0]:t[1]),d=z.d*(a.k==="*"?t[1]:t[0]);if(d<0n){n=-n;d=-d;}var aa=n<0n?-n:n,bb=d;while(bb){var tmp=aa%bb;aa=bb;bb=tmp;}return{...z,n:n/(aa||1n),d:d/(aa||1n)};}
    return null;
  }
  function cwSymbol(a){
    function terms(t){var q=calcRat(t);if(q)return [{k:"rational",v:0,n:q[0],d:q[1]}];
      if(t.k==="group")return terms(t.a);
      if(t.k==="neg"){var z=terms(t.a);return z&&z.map(x=>({...x,n:-x.n}));}
      if(t.k==="+"||t.k==="-"){var l=terms(t.a),r=terms(t.b);return l&&r?l.concat(r.map(x=>({...x,n:t.k==="-"?-x.n:x.n}))):null;}
      if(t.k==="fn"&&t.v==="frac")t={k:"/",a:t.args[0],b:t.args[1]};
      if(t.k==="*"||t.k==="/"){var z=terms(t.a),r=calcRat(t.b);if(t.k==="*"&&!r){z=terms(t.b);r=calcRat(t.a);}if(z&&r&&(t.k!="/"||r[0]!==0n)){return z.map(x=>{var n=x.n*(t.k==="*"?r[0]:r[1]),d=x.d*(t.k==="*"?r[1]:r[0]);return {...x,n:d<0n?-n:n,d:d<0n?-d:d};});}}
      var z=cwSymbolAtom(t);return z?[z]:null;}
    var z=terms(a);if(!z||z.length>16||!z.some(t=>t.k!=="rational"))return null;
    var sum=new Map();for(var t of z){var key=t.k+":"+t.v,p=sum.get(key);if(p)t={...t,n:p.n*t.d+t.n*p.d,d:p.d*t.d};var n=t.n<0n?-t.n:t.n,d=t.d;while(d){var c=n%d;n=d;d=c;}sum.set(key,{...t,n:t.n/(n||1n),d:t.d/(n||1n)});}
    var arr=[...sum.values()].filter(t=>t.n!==0n);if(!arr.length)return null;if(arr.length>4||arr.some(t=>t.n.toString().length+t.d.toString().length>10))return null;
    return {terms:arr};
  }
  function cwSymbolHTML(z){if(z?.terms){return "<math>"+z.terms.map((t,i)=>{var n=t.n<0n?-t.n:t.n,sign=t.n<0n?"<mo>−</mo>":i?"<mo>+</mo>":"",rad=t.k==="pi"?"<mi>π</mi>":t.k==="sqrt"?"<msqrt><mn>"+t.v+"</mn></msqrt>":"",num=(n===1n&&rad?"":"<mn>"+n+"</mn>")+rad;return sign+(t.d===1n?num:"<mfrac><mrow>"+num+"</mrow><mn>"+t.d+"</mn></mfrac>");}).join("")+"</math>";}if(!z||z.n===0n)return"";var n=z.n<0n?-z.n:z.n,d=z.d,rad=z.k==="pi"?"<mi>π</mi>":"<msqrt><mn>"+z.v+"</mn></msqrt>",num=(n===1n?"":"<mn>"+n+"</mn>")+rad;return "<math>"+(z.n<0n?"<mo>−</mo>":"")+(d===1n?num:"<mfrac><mrow>"+num+"</mrow><mn>"+d+"</mn></mfrac>")+"</math>";}
  function cwPrime(v){var a=[],n=v;for(var k=2;k*k<=n;k+=k===2?1:2){var q=0;while(n%k===0){q++;n/=k;}if(q)a.push(String(k)+(q>1?"^"+q:""));}if(n>1)a.push(String(n));return a.join(" × ");}
  function calcMenuItems(){var x=calcUi;switch(x.menu){
    case"home":return [["Calculate","appcalc"],["Complex","unavailable"],["Base-N","unavailable"],["Matrix","unavailable"],["Vector","unavailable"],["Statistics","unavailable"],["Distribution","unavailable"],["Spreadsheet","unavailable"],["Table","unavailable"],["Equation","menu:equation"],["Inequality","unavailable"],["Ratio","unavailable"],["Math Box","unavailable"]];
    case"equation":return[["Simul Equation","menu:simul"],["Polynomial","menu:poly"],["Solver","solver"]];
    case"simul":case"poly":return [2,3,4].map(n=>[n+(x.menu==="poly"?"차 방정식":"원 연립방정식"),"start:"+x.menu+":"+n]);
    case"settings":return[["Calc Settings","menu:calcsettings"],["System Settings","menu:system"],["Reset","menu:reset"],["Get Started","menu:started"]];
    case"calcsettings":return[["Input/Output","menu:io"],["Angle Unit","menu:angle"],["Number Format","menu:number"],["Engineer Symbol","menu:engineer"],["Fraction Result","menu:fraction"],["Complex Result","menu:complex"],["Decimal Mark","menu:mark"],["Digit Separator","menu:separator"]];
    case"system":return[["Contrast","menu:contrast"],["Auto Power Off","unavailable"],["MultiLine Font","unavailable"],["QR Code","unavailable"]];
    case"started":return[["독립 웹 학습용 · 물리펌웨어 아님","return"]];
    case"contrast":return[["Light","contrast:light"],["Normal","contrast:normal"],["Dark","contrast:dark"]];
    case"engineer":return[[(x.engineer?"● ":"○ ")+"On","engineer:on"],[(!x.engineer?"● ":"○ ")+"Off","engineer:off"]];
    case"fraction":return[[(x.fractionMode==="mixed"?"● ":"○ ")+"Mixed Fraction","fraction:mixed"],[(x.fractionMode==="improper"?"● ":"○ ")+"Improp Fraction","fraction:improper"]];
    case"complex":return[["a+bi","complex:rect"],["r∠θ","complex:polar"]];
    case"mark":return[["Dot","mark:dot"],["Comma","mark:comma"]];
    case"separator":return[["On","separator:on"],["Off","separator:off"]];
    case"io":return[[(x.fmt==="auto"?"● ":"○ ")+"MathI/MathO","setfmt:auto"],[(x.fmt==="decimal"?"● ":"○ ")+"MathI/DecimalO","setfmt:decimal"]];
    case"angle":return[["Degree","deg"],["Radian","rad"],["Gradian","grad"]].map(([l,k])=>[(x.angle===k?"● ":"○ ")+l,k]);
    case"number":return[["Fix","menu:fix"],["Sci","menu:sci"],["Norm","menu:norm"]];
    case"norm":return [[(x.normMode===1&&x.numberMode==="norm"?"● ":"○ ")+"Norm 1","norm:1"],[(x.normMode===2&&x.numberMode==="norm"?"● ":"○ ")+"Norm 2","norm:2"]];
    case"fix":case"sci":return Array.from({length:10},(_,i)=>[String(x.menu==="fix"?i:i+1),"number:"+x.menu+":"+(x.menu==="fix"?i:i+1)]);
    case"reset":return[["Settings & Data","menu:resetSettings"],["Variable Memory","menu:resetVars"],["Initialize All","menu:resetAll"]];
    case"resetSettings":case"resetVars":case"resetAll":return [["Yes","reset:"+(x.menu==="resetSettings"?"settings":x.menu==="resetVars"?"vars":"yes")],["No","return"]];
    case"format":if(x.mode!=="ok"||x.lastVal===null)return[];var a=[["Standard","display:auto"],["Decimal","display:decimal"]];if(Number.isInteger(x.lastVal)&&x.lastVal>=2&&x.lastVal<=9999999999)a.push(["Prime Factor","display:prime"]);if(x.rational&&x.rational[1]!==1n)a.push(["Improper Fraction","display:improper"],["Mixed Fraction","display:mixed"]);a.push(["ENG Notation","display:eng"],["Sexagesimal","display:dms"]);return a;
    case"target":try{return [...new Set(calcEquation(x.equation).flatMap(a=>[...calcVars(a)]))].map(k=>[k,"target:"+k]);}catch(e){return[];}
    case"variable":return Object.keys(x.vars).map(k=>[k+" = "+cwDisplayText(calcNumberText(x.vars[k],"norm",10,1)),"variable:"+k]);
    case"variableAction":return [["Store","store:"+x.variableTarget],["Recall","recall:"+x.variableTarget],["Edit","edit:"+x.variableTarget]];
    case"store":case"recall":case"edit":return Object.keys(x.vars).map(k=>[k+" = "+calcFmt(x.vars[k]),x.menu+":"+k]);
    case"catalog":return[["Probability","menu:prob"],["Calculus","menu:calculus"],["Hyperbolic","menu:hyper"],["Other functions","menu:other"],["Angle","menu:dmsMenu"]];
    case"prob":return[["Combination nCr","nCr"],["Permutation nPr","nPr"],["Factorial","fact"]];
    case"other":return[["abs(▭)","abs"],["e^▭","exp"],["³√▭","cbrt"],["Percent","percent"],["π","pi"],["e","e"]];
    case"dmsMenu":return[["도·분·초 입력","dms"]];case"calculus":return[["d/dx (식, x값)","deriv"],["∫ (식, 하한, 상한)","integ"],["Σ (식, 시작, 끝)","sum"]];case"hyper":return["sinh","cosh","tanh","asinh","acosh","atanh"].map(k=>[k,k]);
    case"function":return[["f(x) 입력","f"],["g(x) 입력","g"],["f(x) 정의","def:f"],["g(x) 정의","def:g"]];
    case"tools":return[["Undo","undo"],["Equation","menu:equation"],["Calculate","appcalc"]];
    default:return[];}}
  function calcNumberText(v,mode,digits,norm){if(mode==="fix")return v.toFixed(digits);if(mode==="sci"||mode==="eng"||(mode==="norm"&&(Math.abs(v)>=1e10||(v!==0&&Math.abs(v)<((norm??calcUi.normMode)===1?1e-2:1e-9))))){if(v===0)return"0";var p=mode==="eng"?Math.floor(Math.log10(Math.abs(v))/3)*3:Math.floor(Math.log10(Math.abs(v))),mant=Number((v/10**p).toPrecision(mode==="sci"?digits:10));if(Math.abs(mant)>=10&&mode!=="eng"){mant/=10;p++;}if(Math.abs(mant)>=1000&&mode==="eng"){mant/=1000;p+=3;}return mant+"×10^"+p;}var out=calcFmt(v);if(/[eE]/.test(out)&&v!==0&&Math.abs(v)<1){return Number(v.toPrecision(10)).toFixed(Math.min(25,Math.ceil(-Math.log10(Math.abs(v)))+9)).replace(/0+$/,"").replace(/\.$/,"");}return out;}
  // Natural expression tree for incomplete/complete input; serialized text is evaluator storage only.
  var cwEdit=null;
  function cwParseEdit(raw){
    var i=0,slots=[],positions=new Set([0,raw.length]),names=/^(frac|mixed|sqrt|cbrt|root|logbase|log|ln|sin|cos|tan|asin|acos|atan|sinh|cosh|tanh|asinh|acosh|atanh|abs|exp|nCr|nPr|dms|deriv|integ|sum|fact|f|g)\(/;
    function seq(parent,index,stop){
      var slot={start:i,end:i,nodes:[],parent:parent,index:index};slots.push(slot);positions.add(i);
      while(i<raw.length && !(stop&&/[),]/.test(raw[i]))){
        var start=i,m=raw.slice(i).match(names),name=m?.[1];
        if(m||raw.slice(i,i+2)==="^("||raw[i]==="("){
          var n={kind:"template",name:name||(raw[i]==="^"?"power":"group"),start:i,end:i,args:[]};
          i+=m?m[0].length:raw[i]==="^"?2:1;
          do {n.args.push(seq(n,n.args.length,true));if(raw[i]!==",")break;i++;}while(i<=raw.length);
          if(raw[i]===")"){i++;n.closed=true;}
          n.end=i;positions.add(i);slot.nodes.push(n);continue;
        }
        var tok=raw.slice(i).match(/^(?:Ans|pi|(?:\d+(?:\.\d*)?|\.\d+)[eE][+-]?\d+)/)?.[0]||raw[i];
        i+=tok.length;positions.add(i);slot.nodes.push({kind:"token",value:tok,start:start,end:i});
      }
      slot.end=i;positions.add(i);return slot;
    }
    var root=seq(null,0,false);return{root:root,slots:slots,positions:[...positions].sort((a,b)=>a-b)};
  }
  function cwRenderNatural(){
    var p=calcParts();if(!p)return;var x=calcUi,raw=x.expr,cur=p.expr.selectionStart??raw.length,selEnd=p.expr.selectionEnd??cur,graph=cwParseEdit(raw);cwEdit=graph;
    var displayed=false,active=graph.slots.filter(s=>s.start<=cur&&s.end>=cur).sort((a,b)=>(a.end-a.start)-(b.end-b.start))[0];
    function e(cls,txt){var n=document.createElement("span");if(cls)n.className=cls;if(txt!=null)n.textContent=txt;return n;}
    function cursor(pos){if(displayed||cur!==pos||x.menu||x.mode==="ok")return null;displayed=true;var c=e("cw-cursor");c.setAttribute("aria-hidden","true");return c;}
    function putCursor(host,pos){var c=cursor(pos);if(c)host.append(c);}
    function token(n){var v=n.value,shown={pi:"π","*":"×","/":"÷","-":"−","²":"²"}[v]||v;var parts=v.match(/^(.+)[eE]([+-]?\d+)$/);var t=e("cw-token",parts?null:shown);if(parts){t.append(e("",parts[1]+"×10"),e("cw-super",parts[2]));}t.dataset.cwPos=String(n.end);if(n.start>=cur&&n.end<=selEnd&&selEnd>cur)t.classList.add("cw-selected");return t;}
    function slot(s,cls){
      var h=e("cw-slot"+(cls?" "+cls:""));h.dataset.cwPos=String(s.start);if(active===s&&s.parent&&x.mode!=="ok")h.classList.add("cw-slot-active");else if(active?.parent&&s.parent&&!s.nodes.some(n=>n.kind==="template"&&n.args.some(q=>q.start<=cur&&q.end>=cur)))h.classList.add("cw-slot-muted");
      if(!s.nodes.length){var empty=e("cw-empty","□");empty.dataset.cwPos=String(s.start);h.append(empty);putCursor(h,s.start);return h;}
      for(var n of s.nodes){putCursor(h,n.start);h.append(n.kind==="token"?token(n):tmpl(n));}
      putCursor(h,s.end);return h;
    }
    function frac(a,b){var f=e("cw-frac");f.append(slot(a||{start:cur,end:cur,nodes:[]}),slot(b||{start:cur,end:cur,nodes:[]}));return f;}
    function tmpl(n){
      var a=n.args,w=e("cw-template"),v=n.name;
      if(v==="frac")return frac(a[0],a[1]);
      if(v==="mixed"){w.append(slot(a[0]),frac(a[1],a[2]));return w;}
      if(v==="sqrt"||v==="root"||v==="cbrt"){var rad=e("cw-rad");if(v==="root")rad.append(slot(a[0],"cw-index"));if(v==="cbrt")rad.append(e("cw-index","3"));rad.append(e("cw-radsign","√"),slot(a[v==="root"?1:0],"cw-radicand"));return rad;}
      if(v==="power"){w.append(slot(a[0],"cw-super"));return w;}
      if(v==="exp"){w.append(e("","e"),slot(a[0],"cw-super"));return w;}
      if(v==="logbase"||v==="log"&&a.length===2){w.append(e("","log"),slot(a[0],"cw-index"),e("","("),slot(a[1]),e("",")"));return w;}
      if(v==="dms"){a.forEach((s,j)=>w.append(slot(s),e("",["°","′","″"][j]||"")));return w;}
      if(v==="deriv"||v==="integ"||v==="sum"){if(v==="deriv"){w.append(e("cw-fn","d/dx"),e("","("),slot(a[0]),e("",")│x="),slot(a[1]));}else{var limits=e("cw-limits");limits.append(slot(a[2],"cw-upper"),e("cw-fn",v==="integ"?"∫":"Σ"),slot(a[1],"cw-lower"));w.append(limits,slot(a[0]),e("",v==="integ"?" dx":""));}return w;}
      if(v==="nCr"||v==="nPr"){w.append(slot(a[0]),e("",v==="nCr"?"C":"P"),slot(a[1]));return w;}
      if(v==="abs"){w.append(e("","|"),slot(a[0]),e("","|"));return w;}
      if(v==="fact"){w.append(slot(a[0]),e("","!"));return w;}
      var label={asin:"sin⁻¹",acos:"cos⁻¹",atan:"tan⁻¹",asinh:"sinh⁻¹",acosh:"cosh⁻¹",atanh:"tanh⁻¹",group:""}[v]??v;
      w.append(e("cw-fn",label),e("","("));a.forEach((s,j)=>{if(j)w.append(e("",","));w.append(slot(s));});w.append(e("",")"));return w;
    }
    p.natural.replaceChildren();
    if(!raw){var st=e("cw-slot");st.dataset.cwPos="0";if(x.mode==="ok")st.append(e("","0"));else putCursor(st,0);p.natural.append(st);}
    else p.natural.append(slot(graph.root,"cw-edit-root"));
    if(!displayed&&x.mode!=="ok"&&!x.menu)p.natural.append(e("cw-cursor"));
    p.natural.setAttribute("aria-label","자연수식 입력");p.natural.dataset.more=String(p.natural.scrollWidth>p.natural.clientWidth+1);var c=p.natural.querySelector(".cw-cursor");if(c){var cr=c.getBoundingClientRect(),nr=p.natural.getBoundingClientRect();if(cr.right>nr.right-6)p.natural.scrollLeft+=cr.right-nr.right+10;else if(cr.left<nr.left+6)p.natural.scrollLeft-=nr.left-cr.left+10;}
  }
  function cwSetCursor(a,b){var p=calcParts(),e=p.expr;e.focus({preventScroll:true});e.setSelectionRange(a,b??a);cwRenderNatural();}
  function cwActiveSlot(g,a){return g.slots.filter(z=>z.start<=a&&z.end>=a).sort((x,y)=>(x.end-x.start)-(y.end-y.start))[0];}
  function cwMove(k){var p=calcParts(),e=p.expr,a=e.selectionStart??0,b=e.selectionEnd??a,g=cwParseEdit(e.value),pos=g.positions;
    if(k==="jumpLeft"||k==="jumpRight"){var slot=cwActiveSlot(g,a),n=slot?.parent;cwSetCursor(k==="jumpLeft"?(n?.start??0):(n?.end??e.value.length));return;}
    if(k==="left"||k==="right"){var next=k==="left"?(a!==b?a:[...pos].reverse().find(v=>v<a)??0):(a!==b?b:pos.find(v=>v>b)??e.value.length);cwSetCursor(next);return;}
    var slot=cwActiveSlot(g,a);while(slot?.parent){var n=slot.parent,sib=n.args[slot.index+(k==="down"?1:-1)];if(sib){var dest=Math.min(sib.end,sib.start+Math.max(0,a-slot.start));cwSetCursor(pos.filter(v=>v>=sib.start&&v<=sib.end).reduce((x,y)=>Math.abs(y-dest)<Math.abs(x-dest)?y:x,sib.start));return;}slot=g.slots.find(z=>z.nodes.includes(n));}
    cwSetCursor(k==="up"?0:e.value.length);
  }
  function cwDelete(){var p=calcParts(),e=p.expr,a=e.selectionStart??0,b=e.selectionEnd??a,g=cwParseEdit(e.value);
    if(a===b&&a>0){var z=cwActiveSlot(g,a),node=z?.nodes.findLast(n=>n.end===a&&n.kind==="template"&&n.closed);
      if(node){a=node.start;b=node.end;}
      else {var slot=g.slots.filter(z=>z.parent&&z.start===a).sort((x,y)=>(x.end-x.start)-(y.end-y.start))[0];if(slot){var n=slot.parent;if(n.args.every(s=>!s.nodes.length)){a=n.start;b=n.end;}else{cwMove("left");return;}}else{var prev=[...g.positions].reverse().find(v=>v<a);a=prev??a-1;}}}
    if(a===b)return;calcUi.undo.push(calcUi.expr);calcUi.expr=calcUi.expr.slice(0,a)+calcUi.expr.slice(b);calcUi.mode="";calcUi.resultText="";calcRender();cwSetCursor(a);
  }
  function cwMarkArgument(){var e=calcParts().expr,g=cwParseEdit(e.value),a=e.selectionStart??0,b=e.selectionEnd??a;if(a!==b){calcUi.argument=[a,b];return;}
    var slot=cwActiveSlot(g,a),n=slot?.nodes.find(z=>z.start===a&&z.kind==="template")||slot?.parent||slot?.nodes.findLast(z=>z.end===a&&z.kind==="template");
    if(n){var start=n.start;if(n.name==="power"){var left=e.value.slice(0,start),m=left.match(/(?:Ans|pi|[A-Fxyz]|(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)$/),parent=g.slots.find(z=>z.nodes.includes(n)),prev=parent?.nodes.findLast(z=>z.end===start);if(prev?.kind==="template"&&prev.closed)start=prev.start;else if(m)start-=m[0].length;}calcUi.argument=[start,n.end];cwSetCursor(start,n.end);return;}
    var m=e.value.slice(a).match(/^(?:Ans|pi|[A-Fxyz]|(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)/);if(m){calcUi.argument=[a,a+m[0].length];cwSetCursor(...calcUi.argument);}}
  function cwWrapArgument(k){var e=calcParts().expr,a=calcUi.argument;calcUi.argument=null;if(!a)return false;
    var raw=e.value.slice(a[0],a[1]);if(!raw)return false;var simple=["sqrt","cbrt","abs","ln","log","sin","cos","tan","asin","acos","atan","exp","f","g"],v="",pos;
    if(simple.includes(k)){v=k+"("+raw+")";pos=v.length;}
    else if(k==="frac"){v="frac("+raw+",)";pos=v.length-1;}
    else if(k==="pow"){v="("+raw+")^()";pos=v.length-1;}
    else {cwSetCursor(a[0]);return true;}
    e.setSelectionRange(a[0],a[1]);cwInsert(v,pos,0);return true;
  }
  function calcRender(){var p=calcParts();if(!p)return;var x=calcUi;if(p.expr.value!==x.expr)p.expr.value=x.expr;
    p.status.textContent=(x.shift?"S ":"")+("√□ ")+(x.history.length&&x.histIndex>0?"▲ ":"")+(x.histIndex<x.history.length?"▼ ":"")+({deg:"D",rad:"R",grad:"G"}[x.angle]||"D")+(["fix","sci","eng"].includes(x.numberMode)?"  "+x.numberMode.toUpperCase():"")+(x.stage==="initial"?"  "+x.target+"?":x.stage==="store"?"  "+x.target:x.stage==="coeff"?"  "+cwCoeffLabel():"")+(x.engineer?" E":"")+(x.engConvert?" ↔":"")+(x.stage==="eqresult"?"  "+(x.resultIndex+1)+"/"+x.equationResults.length+" ↕":"");
    p.box.dataset.shift=String(x.shift);p.box.dataset.cwContrast=x.contrast||"normal";p.menu.hidden=!x.menu;p.menu.dataset.cwMenu=x.menu;p.menu.replaceChildren();
    if(x.menu){calcMenuItems().forEach((it,i)=>{var b=document.createElement("button");b.type="button";b.dataset.fxCalcKey="select:"+it[1];b.className=i===x.menuIndex?"selected":"";b.textContent=it[0]+(it[1].startsWith("menu:")?"  ›":"");if(it[1]==="unavailable"){b.classList.add("cw-unavailable");b.title="이 웹판에서 아직 지원하지 않습니다";}if(x.menu==="home"){var symbols={"Calculate":"▦","Complex":"i","Base-N":"01","Matrix":"⊞","Vector":"↗","Statistics":"▥","Distribution":"∩","Spreadsheet":"▤","Table":"≡","Equation":"x=","Inequality":"≤","Ratio":"∶","Math Box":"▧"};var ico=document.createElement("span");ico.className="cw-app-icon";ico.textContent=symbols[it[0]]||"□";b.prepend(ico);}p.menu.append(b);});p.menu.querySelector(".selected")?.scrollIntoView({block:"nearest"});}
    p.expr.hidden=!!x.menu;p.natural.hidden=!!x.menu;p.out.hidden=!!x.menu;
    cwRenderNatural();
    p.out.classList.toggle("is-err",x.mode==="err");p.out.textContent=cwDisplayText(x.stage==="eqresult"&&x.equationResults?.length&&!x.eqStoreFeedback&&x.mode!=="err"?x.equationResults[x.resultIndex]:x.resultText||"");
    if(x.mode==="ok"&&x.app==="calc"&&x.lastVal!==null){var r=x.rational,v=x.lastVal,mode=x.displayFmt||(x.approx?"decimal":x.fmt==="auto"?x.fractionMode==="mixed"?"mixed":"auto":x.fmt),fit=r&&r[0].toString().replace("-","").length+r[1].toString().length<=10;
      if(mode==="prime"){p.out.textContent=cwPrime(v).replace(/\^(\d+)/g,(_,d)=>d.split("").map(z=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[Number(z)]).join(""));}
      else if((mode==="auto"||mode==="improper")&&x.symbolic&&x.numberMode==="norm"){p.out.innerHTML=cwSymbolHTML(x.symbolic);}
      else if(mode==="dms"){var d=Math.abs(v),deg=Math.floor(d),mn=Math.floor((d-deg)*60),sec=((d-deg)*60-mn)*60;p.out.textContent=(v<0?"−":"")+deg+"° "+mn+"′ "+calcFmt(sec)+"″";}
      else if(mode==="sci"||mode==="eng"||x.numberMode!=="norm"||mode==="decimal"||!fit||r[1]===1n){var out=calcNumberText(v,mode==="sci"||mode==="eng"?mode:x.engineer?"eng":x.numberMode,x.digits);if(mode==="eng"&&v!==0){var ee=Math.floor(Math.log10(Math.abs(v))/3)*3+(x.engShift||0),mm=Number((v/10**ee).toPrecision(10));out=String(mm)+(ee?"×10^"+ee:"");}if(x.engineer&&out.includes("×10^")){var parts=out.split("×10^");if(mode!=="eng"&&["fix","sci"].includes(x.numberMode)){var mm=Number(parts[0]),ee=Number(parts[1]),dig=x.numberMode==="fix"?x.digits:Math.max(0,x.digits-1-Math.floor(Math.log10(Math.abs(mm))));var rr=Number(mm.toFixed(dig));if(Math.abs(rr)>=1000){mm=rr/1000;ee+=3;dig=x.numberMode==="fix"?x.digits:Math.max(0,x.digits-1-Math.floor(Math.log10(Math.abs(mm))));}parts[0]=mm.toFixed(dig);parts[1]=String(ee);}var si={"-15":"f","-12":"p","-9":"n","-6":"μ","-3":"m","0":"","3":"k","6":"M","9":"G","12":"T","15":"P"};if(Object.hasOwn(si,parts[1]))out=parts[0]+si[parts[1]];}if(out.includes("×10^")){var [m,power]=out.split("×10^");p.out.innerHTML='<math><mn>'+m+'</mn><mo>×</mo><msup><mn>10</mn><mn>'+power+'</mn></msup></math>';}else {if(x.digitSeparator&&/^-?\d+(?:\.\d+)?$/.test(out)){var ss=out.split(".");out=ss[0].replace(/\B(?=(\d{3})+(?!\d))/g," ")+(ss.length>1?"."+ss[1]:"");}p.out.textContent=x.decimalMark==="comma"?out.replace(".",","):out;}}
      else if(mode==="mixed"&&((r[0]<0n?-r[0]:r[0])>=r[1])){var w=r[0]/r[1],n=r[0]%r[1];p.out.innerHTML='<math><mn>'+w+'</mn><mfrac><mn>'+(n<0n?-n:n)+'</mn><mn>'+r[1]+'</mn></mfrac></math>';}
      else p.out.innerHTML='<math xmlns="http://www.w3.org/1998/Math/MathML"><mfrac><mn>'+r[0]+'</mn><mn>'+r[1]+'</mn></mfrac></math>';
    }cwSave();
  }
  function cwDisplayText(t){var supers={"-":"⁻","+":"⁺","0":"⁰","1":"¹","2":"²","3":"³","4":"⁴","5":"⁵","6":"⁶","7":"⁷","8":"⁸","9":"⁹"};return String(t).replace(/(\d(?:\.\d+)?)[eE]([+-]?\d+)/g,(_,m,e)=>m+"×10"+String(Number(e)).split("").map(i=>supers[i]).join("")); }
  function cwCoeffLabel(){var x=calcUi,i=x.eqIndex,n=x.eqN;if(x.app==="poly")return i===n?"상수항":"x^"+(n-i)+" 계수";return "식 "+(Math.floor(i/(n+1))+1)+" · "+(i%(n+1)===n?"우변":"x"+(i%(n+1)+1)+" 계수");}
  function cwInsert(v,selStart,selLength){var p=calcParts(),e=p.expr,a=e.selectionStart??calcUi.expr.length,b=e.selectionEnd??a; if(calcUi.mode==="ok"&&calcUi.app==="calc"&&(calcUi.forceFresh||!/^[+\-*/^²!%]/.test(v))){calcUi.expr="";a=b=0;}else if(calcUi.mode==="ok"&&calcUi.app==="calc"){calcUi.expr="Ans";a=b=3;}calcUi.undo.push(calcUi.expr);if(calcUi.undo.length>50)calcUi.undo.shift();if(calcUi.insertMode&&a===b&&a<calcUi.expr.length)b++;calcUi.expr=calcUi.expr.slice(0,a)+v+calcUi.expr.slice(b);calcUi.mode="";calcUi.resultText="";calcUi.approx=false;calcUi.displayFmt=null;calcUi.engConvert=false;calcUi.engShift=0;calcRender();cwSetCursor(a+(selStart??v.length),a+(selStart??v.length)+(selLength||0));}
  // Casio-style fraction key absorbs the value immediately before the cursor.
  function cwFraction(mixed){
    var p=calcParts(),e=p.expr,raw=calcUi.expr,a=e.selectionStart??raw.length,b=e.selectionEnd??a,g=cwParseEdit(raw),start=a;
    if(calcUi.mode==="ok"){var v=mixed?"mixed(,,)":"frac(,)";cwInsert(v,mixed?6:5,0);return;}
    if(a===b){
      var left=raw.slice(0,a),m=left.match(/(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/);
      if(m)start=a-m[0].length;
      else {var slot=g.slots.filter(z=>z.start<=a&&z.end>=a).sort((x,y)=>(x.end-x.start)-(y.end-y.start))[0],prev=slot?.nodes.findLast(n=>n.end===a);
        if(prev&&(prev.kind==="template"&&prev.closed||prev.kind==="token"&&/^(?:Ans|pi|[A-Fxyz]|e)$/.test(prev.value)))start=prev.start;}
    }
    if(b>start){var last=raw.slice(start,b),v=mixed?"mixed("+last+",,)":"frac("+last+",)";e.setSelectionRange(start,b);cwInsert(v,mixed?v.length-2:v.length-1,0);}
    else {var v=mixed?"mixed(,,)":"frac(,)";cwInsert(v,mixed?6:5,0);}
  }
  function cwMenu(m,child){if(child&&calcUi.menu)calcUi.menuStack.push([calcUi.menu,calcUi.menuIndex]);else calcUi.menuStack=[];calcUi.menu=m;calcUi.menuIndex=0;calcRender();}
  function cwBack(){var prev=calcUi.menuStack.pop();calcUi.menu=prev?prev[0]:"";calcUi.menuIndex=prev?prev[1]:0;calcRender();}
  function calcPress(k){var p=calcParts(),e=p.expr;if(calcUi.engConvert&&!calcUi.menu){if(k==="left"||k==="right"){calcUi.engShift=Math.max(-6,Math.min(6,(calcUi.engShift||0)+(k==="left"?3:-3)));calcRender();return;}if(["return","eq","ok","C","ON"].includes(k)){calcUi.engConvert=false;if(k!=="C"&&k!=="ON"){calcRender();return;}}else return;}if(k==="shift"){calcUi.shift=!calcUi.shift;calcRender();return;}if(calcUi.shift){var map={"left":"jumpLeft","right":"jumpRight","7":"pi","8":"e","4":"A","5":"B","6":"VAR_C","x":"qr","1":"D","2":"E","3":"F","0":"x",".":"y","exp10":"z","(":"equal",")":",","sqrt":"root","pow":"inv","sq":"log","logbase":"ln","sin":"asin","cos":"acos","tan":"atan","sub":"negative","eq":"approx","frac":"mixed","back":"insert","C":"off","9":"complexi","add":"dms"};k=map[k]||k;calcUi.shift=false;}
    if(k.startsWith("select:")){var v=k.slice(7);if(v.startsWith("menu:")){cwMenu(v.slice(5),true);return;}if(v==="return"){cwBack();return;}if(v==="unavailable"){calcUi.menu="";calcUi.menuStack=[];calcUi.mode="notice";calcUi.resultText="웹판 미지원 기능";calcRender();return;}if(v.startsWith("variable:")){calcUi.variableTarget=v.slice(9);cwMenu("variableAction",true);return;}
      calcUi.menu="";calcUi.menuStack=[];
      if(v==="solver"||v==="appcalc"){calcUi.app=v==="solver"?"solver":"calc";calcUi.argument=null;calcUi.engConvert=false;calcUi.engShift=0;calcUi.stage="input";calcUi.expr="";calcUi.resultText="";calcUi.mode="";calcUi.displayFmt=null;}
      else if(v.startsWith("start:")){var [_,app,n]=v.split(":");calcUi.app=app;calcUi.eqN=Number(n);calcUi.eqIndex=0;calcUi.eqData=[];calcUi.stage="coeff";calcUi.expr="";calcUi.mode="notice";calcUi.resultText="계수 입력 후 EXE";}
      else if(["deg","rad","grad"].includes(v))calcUi.angle=v;
      else if(v.startsWith("setfmt:")){calcUi.fmt=v.slice(7);calcUi.displayFmt=null;}
      else if(v.startsWith("display:")){calcUi.displayFmt=v.slice(8);calcUi.approx=false;calcUi.engConvert=v==="display:eng";calcUi.engShift=0;}
      else if(v.startsWith("norm:")){calcUi.numberMode="norm";calcUi.normMode=Number(v.slice(5));}
      else if(v.startsWith("fraction:")){calcUi.fractionMode=v.slice(9);}
      else if(v.startsWith("complex:")){calcUi.complexMode=v.slice(8);}
      else if(v.startsWith("mark:")){calcUi.decimalMark=v.slice(5);}
      else if(v.startsWith("separator:")){calcUi.digitSeparator=v.endsWith("on");}
      else if(v.startsWith("engineer:")){calcUi.engineer=v.endsWith("on");}
      else if(v.startsWith("contrast:")){calcUi.contrast=v.slice(9);p.box.dataset.cwContrast=calcUi.contrast;}
      else if(v.startsWith("number:")){var [_,m,d]=v.split(":");calcUi.numberMode=m;calcUi.digits=d===undefined?10:Number(d);}
      else if(v.startsWith("target:")){calcUi.target=v.slice(7);calcUi.stage="initial";calcUi.expr=String(calcUi.lastSolve?.equation===calcUi.equation&&calcUi.lastSolve?.target===calcUi.target?calcUi.lastSolve.guess:calcUi.vars[calcUi.target]);calcUi.resultText="초기값 입력 후 EXE";calcUi.mode="notice";}
      else if(v.startsWith("store:")){var a=v.slice(6);var ev=calcUi.stage==="eqresult"?calcUi.equationValues?.[calcUi.resultIndex]:calcUi.stage==="coeff"?(()=>{try{return calcUi.expr.trim()?calcEval(calcNormalize(calcUi.expr)):calcUi.eqData[calcUi.eqIndex]??0;}catch{return NaN;}})():calcUi.lastVal;if(!Number.isFinite(ev)){calcUi.resultText="Math ERROR · 저장할 실수 결과 없음";calcUi.mode="err";}else{calcUi.vars[a]=ev;calcUi.resultText=a+" = "+calcFmt(ev);calcUi.mode="notice";if(calcUi.stage==="eqresult")calcUi.eqStoreFeedback=true;}}
      else if(v.startsWith("recall:")){calcRender();cwInsert(v.slice(7));return;}
      else if(v.startsWith("edit:")){calcUi.target=v.slice(5);calcUi.stage="store";calcUi.expr=String(calcUi.vars[calcUi.target]);calcUi.resultText="변수값 입력 후 EXE";calcUi.mode="notice";}
      else if(v.startsWith("def:")){calcUi.stage="def";calcUi.target=v.slice(4);calcUi.expr=calcUi.functions[calcUi.target]||"";calcUi.resultText="함수식 입력 후 EXE";calcUi.mode="notice";}
      else if(v==="reset:vars"){for(var key of Object.keys(calcUi.vars))calcUi.vars[key]=0;calcUi.mode="notice";calcUi.resultText="Reset";}
      else if(v==="reset:settings"){calcUi.angle="deg";calcUi.fmt="auto";calcUi.normMode=1;calcUi.numberMode="norm";calcUi.fractionMode="improper";calcUi.complexMode="rect";calcUi.engineer=false;calcUi.decimalMark="dot";calcUi.digitSeparator=false;calcUi.history=[];calcUi.expr="";calcUi.mode="notice";calcUi.resultText="Reset";}
      else if(v==="reset:yes"){for(var key of Object.keys(calcUi.vars))calcUi.vars[key]=0;calcUi.angle="deg";calcUi.fmt="auto";calcUi.displayFmt=null;calcUi.numberMode="norm";calcUi.normMode=1;calcUi.fractionMode="improper";calcUi.complexMode="rect";calcUi.engineer=false;calcUi.decimalMark="dot";calcUi.digitSeparator=false;calcUi.digits=10;calcUi.lastVal=null;calcUi.functions={f:null,g:null};calcUi.history=[];calcUi.histIndex=0;calcUi.expr="";calcUi.resultText="초기화 완료";calcUi.mode="notice";calcUi.app="calc";calcUi.stage="input";}
      else{return calcPress(v);}calcRender();e.focus({preventScroll:true});e.select();cwRenderNatural();return;}
    if(calcUi.menu){var items=calcMenuItems();if(k==="ok"||k==="eq"||(k==="right"&&items[calcUi.menuIndex]?.[1].startsWith("menu:"))){if(items[calcUi.menuIndex])calcPress("select:"+items[calcUi.menuIndex][1]);return;}if(k==="return"||k==="left"){cwBack();return;}if(k==="C"){calcUi.menu="";calcUi.menuStack=[];calcRender();return;}if(["up","down","right","pageup","pagedown"].includes(k)){var step=k==="pageup"?-4:k==="pagedown"?4:k==="up"?-1:1;calcUi.menuIndex=Math.max(0,Math.min(items.length-1,calcUi.menuIndex+step));calcRender();return;}}
    if(k==="format"&&(calcUi.mode!=="ok"||calcUi.lastVal===null))return;if(["home","settings","variable","function","catalog","tools","format"].includes(k)){cwMenu(k);return;}
    if(k==="qr"){calcUi.mode="notice";calcUi.resultText="QR · 웹판 미지원";calcRender();return;}if(k==="VAR_C"){cwInsert("C");return;}if(k==="off"){calcOpen(false);return;}if(k==="insert"){calcRender();cwMarkArgument();return;}if(k==="undo"){if(calcUi.undo.length){calcUi.expr=calcUi.undo.pop();calcUi.mode="";calcUi.resultText="";calcRender();}return;}if(k==="complexi"){calcUi.mode="err";calcUi.resultText="Complex 앱 입력은 아직 지원하지 않습니다";calcRender();return;}if(k==="negative"){calcUi.forceFresh=true;cwInsert("-");calcUi.forceFresh=false;return;}if(k==="ON"){calcUi.menu="";calcUi.app="calc";calcUi.stage="input";calcUi.expr="";calcUi.resultText="";calcUi.mode="";calcRender();return;}
    if(k==="C"){calcUi.argument=null;calcUi.engConvert=false;calcUi.engShift=0;if(["simul","poly"].includes(calcUi.app)){calcUi.stage="coeff";calcUi.eqIndex=0;calcUi.eqData=[];}else if(calcUi.stage!=="coeff")calcUi.stage="input";calcUi.expr="";calcUi.resultText="";calcUi.mode="";calcRender();return;}
    if(k==="return"){if(calcUi.app==="solver"&&calcUi.stage!=="input"){calcUi.stage="input";calcUi.expr=calcUi.equation;calcUi.mode="";calcUi.resultText="";calcRender();}else cwMenu("home");return;}
    if(calcUi.stage==="eqresult"&&["up","down","left","right","pageup","pagedown"].includes(k)){calcUi.eqStoreFeedback=false;calcUi.mode="notice";calcUi.resultIndex=Math.max(0,Math.min(calcUi.equationResults.length-1,calcUi.resultIndex+(["up","left","pageup"].includes(k)?-1:1)));calcRender();return;}
    if(k==="left"||k==="right"||k==="up"||k==="down"||k==="jumpLeft"||k==="jumpRight"){calcUi.argument=null;calcRender();cwMove(k);return;}
    if(k==="pageup"||k==="pagedown"){if(calcUi.history.length){calcUi.histIndex=Math.max(0,Math.min(calcUi.history.length,calcUi.histIndex+(k==="pageup"?-1:1)));calcUi.expr=calcUi.history[calcUi.histIndex]||"";calcUi.mode="";calcUi.resultText="";calcRender();}return;}
    if(k==="back"){cwDelete();return;}
    if(k==="ok"||k==="eq"||k==="approx"){try{var x=calcUi;
      if(x.stage==="store"){x.vars[x.target]=calcEval(calcNormalize(x.expr));x.resultText=x.target+" = "+calcFmt(x.vars[x.target]);x.stage="input";x.mode="notice";}
      else if(x.stage==="def"){calcAst(calcNormalize(x.expr));x.functions[x.target]=calcNormalize(x.expr);x.resultText="함수 저장";x.stage="input";x.mode="notice";}
      else if(x.stage==="coeff"){var v=x.expr.trim()?calcEval(calcNormalize(x.expr)):0;x.eqData[x.eqIndex++]=v;var count=x.app==="poly"?x.eqN+1:x.eqN*(x.eqN+1);if(x.eqIndex<count){x.expr="";x.resultText="다음 계수 입력";x.mode="notice";}else{if(x.app==="simul"){var rows=Array.from({length:x.eqN},(_,i)=>x.eqData.slice(i*(x.eqN+1),(i+1)*(x.eqN+1)));x.equationValues=calcSimultaneous(rows);x.equationResults=x.equationValues.map((v,i)=>"x"+(i+1)+" = "+calcFmt(v));}else{var roots=calcPolynomial(x.eqData);x.equationValues=roots.map(v=>v[1]===0?v[0]:null);x.equationResults=roots.map((v,i)=>"x"+(i+1)+" = "+(x.complexMode==="polar"&&v[1]!==0?calcFmt(Math.hypot(...v))+"∠"+calcFmt(Math.atan2(v[1],v[0])/(x.angle==="deg"?Math.PI/180:x.angle==="grad"?Math.PI/200:1)):calcFmt(v[0])+(v[1]===0?"":(v[1]>0?"+":"")+calcFmt(v[1])+"i")));}x.stage="eqresult";x.eqStoreFeedback=false;x.resultIndex=0;x.resultText="";x.mode="notice";x.expr="";}}
      else if(x.stage==="eqresult"){x.stage="coeff";x.eqIndex=0;x.eqData=[];x.expr="";x.mode="notice";x.resultText="새 계수 입력";}
      else if(x.app==="solver"){if(x.stage==="input"||x.stage==="solved"){if(x.stage==="solved")x.expr=x.equation;x.equation=x.expr;calcEquation(x.equation);cwMenu("target");if(!calcMenuItems().length)throw Error("Variable ERROR · 미지수 없음");return;}var guess=calcEval(calcNormalize(x.expr)),res=calcSolve(x.equation,x.target,guess);x.lastVal=res.x;x.lastNum=calcFmt(res.x);x.solverResult=res;x.lastSolve={equation:x.equation,target:x.target,guess};x.resultText=x.target+" = "+calcFmt(res.x)+" · L−R = "+calcFmt(res.residual);x.stage="solved";x.expr=x.equation;x.mode="notice";}
      else if(k==="approx"&&x.mode==="ok"){x.approx=true;x.displayFmt=null;}
      else{var expr=calcNormalize(x.expr),a=calcAst(expr),v=calcEval(expr);x.history.push(expr);if(x.history.length>50)x.history.shift();x.histIndex=x.history.length;x.lastVal=v;x.lastNum=calcFmt(v);x.rational=calcRat(a);x.symbolic=cwSymbol(a);x.resultText=calcFmt(v);x.approx=k==="approx";x.displayFmt=null;x.mode="ok";}
    }catch(err){calcUi.menu="";calcUi.menuStack=[];if(calcUi.stage==="coeff"&&calcUi.eqIndex>0){var limit=calcUi.app==="poly"?calcUi.eqN+1:calcUi.eqN*(calcUi.eqN+1);if(calcUi.eqIndex>=limit)calcUi.eqIndex=limit-1;}calcUi.resultText=err.message||"Syntax ERROR";calcUi.mode="err";}calcRender();return;}
    if(calcUi.argument&&cwWrapArgument(k))return;var op={add:"+",sub:"-",mul:"*",div:"/",sq:"²",equal:"=",negative:"-",ans:"Ans",fact:"!",percent:"%",inv:"^(-1)"};
    if(k in op){cwInsert(op[k]);return;}if(k==="pow"){cwInsert("^()",2,0);return;}if(k==="exp10"){cwInsert("*10^()",5,0);return;}
    if(k==="frac"||k==="mixed"){cwFraction(k==="mixed");return;}
    if(["dms","logbase","root","nCr","nPr","deriv","integ","sum"].includes(k)){var fn=k;cwInsert(fn+(["mixed","dms","integ","sum"].includes(k)?"(,,)":"(,)"),fn.length+1,0);return;}
    if(["sqrt","sin","cos","tan","asin","acos","atan","log","ln","abs","exp","cbrt","sinh","cosh","tanh","asinh","acosh","atanh","f","g"].includes(k)){cwInsert(k+"()",k.length+1,0);return;}
    if(/^[0-9.A-Fxyz(),]$/.test(k)||k==="pi"||k==="e")cwInsert(k);
  }
  function cwPlacePopup(box,x,y){var v=window.visualViewport,l=v?.offsetLeft||0,t=v?.offsetTop||0,w=v?.width||innerWidth,h=v?.height||innerHeight,r=box.getBoundingClientRect();x=Math.max(l+4,Math.min(l+w-r.width-4,x));y=Math.max(t+4,Math.min(t+h-r.height-4,y));box.style.setProperty("--cw-drag-left",x+"px");box.style.setProperty("--cw-drag-top",y+"px");box.dataset.calcMoved="true";}
  function fitCalcViewport() {
    var box=calcPanel(), vv=window.visualViewport;
    if(!box) return;
    var w=window.innerWidth||360, h=window.innerHeight||640;
    var x=vv?vv.offsetLeft:0, y=vv?vv.offsetTop:0;
    var vw=vv?vv.width:w, vh=vv?vv.height:h;
    box.dataset.calcCompact=String(vw<600||(w<950&&vh<510&&matchMedia("(pointer:coarse)").matches));
    box.style.setProperty("--calc-vv-left",Math.ceil(Math.max(0,x))+"px");
    box.style.setProperty("--calc-vv-right",Math.ceil(Math.max(0,w-x-vw))+"px");
    box.style.setProperty("--calc-vv-top",Math.ceil(Math.max(0,y))+"px");
    box.style.setProperty("--calc-vv-bottom",Math.ceil(Math.max(0,h-y-vh))+"px");
    box.style.setProperty("--calc-vv-height",Math.floor(vh)+"px");box.style.setProperty("--calc-vv-width",Math.floor(vw)+"px");if(box.dataset.calcMoved==="true"&&!box.hidden){var r=box.getBoundingClientRect();cwPlacePopup(box,r.left,r.top);}
  }

  function calcOpen(open) {
    var p = calcParts();
    if (!p) return;
    var was = calcUi.open, focused = document.activeElement;
    calcUi.open = !!open;
    if (calcUi.open) {
      fitCalcViewport();
      p.box.removeAttribute("hidden");if(p.box.dataset.calcCompact==="true"){document.querySelector("#fx-pen-toolbox[data-layout=compact].on .fx-pen-close")?.click();document.querySelector("#fx-case-aux-panel:not([hidden]) [aria-label='필통 접기']")?.click();}if(p.box.dataset.calcMoved==="true"){var rect=p.box.getBoundingClientRect();cwPlacePopup(p.box,rect.left,rect.top);}
      if (!was) {
        calcUi.returnFocus = focused;
        p.box.focus({preventScroll:true});
      }
    } else {
      p.box.setAttribute("hidden", "hidden");
      if (was && p.box.contains(focused)) {
        var anchor=calcUi.returnFocus;
        if(!anchor||!anchor.isConnected||!anchor.getClientRects().length) anchor=document.querySelector(".fx-pen-tab");
        if(anchor&&anchor.focus) anchor.focus({preventScroll:true});
      }
      calcUi.returnFocus = null;
    }
    try { document.body.classList.toggle("fx-calc-on", calcUi.open); } catch (e) {}
    var btns = document.querySelectorAll("[data-fx-calc-open]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].setAttribute("aria-expanded", calcUi.open ? "true" : "false");
    }
    if (calcUi.open) calcRender();
    /* 2026-12-17 — 필기 패널 메뉴의 [계산기] 단추도 같은 상태를 칠하게 알린다 */
    try { document.dispatchEvent(new CustomEvent("fx:calc", { detail: { open: !!calcUi.open } })); } catch (e) {}
  }

  function initCalc() {
    if (!document.querySelector("[data-fx-calc-open]")) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fx-calc-btn";
      btn.setAttribute("data-fx-calc-open", "");
      btn.setAttribute("aria-label", "계산기 열기");
      btn.setAttribute("aria-haspopup", "dialog");
      btn.setAttribute("aria-expanded", "false");
      btn.setAttribute("aria-controls", "fxCalc");
      btn.title = "공학계산기 · 분수·SOLVE·삼각함수";
      btn.innerHTML = '<span aria-hidden="true">🧮</span> 계산기';
      var nav = document.querySelector(".pagenav");
      var toggle = document.querySelector("[data-theme-toggle]");
      if (nav) {
        /* 보조 도구 자리 — 타이머(있다면) 바로 앞에 */
        var timer = nav.querySelector("[data-fx-st]");
        if (timer && timer.parentNode === nav) nav.insertBefore(btn, timer);
        else nav.appendChild(btn);
      } else if (toggle && toggle.parentNode) {
        /* 탭바가 없는 페이지(공부시간 트래커) — 헤더의 🌙 옆에 둔다 */
        btn.classList.add("fx-calc-btn--head");
        toggle.parentNode.insertBefore(btn, toggle);
      } else {
        return;
      }
    }

    if (!calcPanel()) {
      var box = document.createElement("div");
      box.className = "fx-calc";
      box.id = "fxCalc";
      box.tabIndex = -1;
      box.setAttribute("role", "dialog");
      box.setAttribute("aria-label", "팝업 계산기");
      box.setAttribute("hidden", "hidden");
      var pos={ON:[1,1],home:[1,2],up:[1,4],pageup:[1,6],settings:[2,1],return:[2,2],left:[2,3],ok:[2,4],right:[2,5],pagedown:[2,6],shift:[3,1],variable:[3,2],function:[3,3],down:[3,4],catalog:[3,5],tools:[3,6]};
      var navIcons={ON:"⏽",home:"⌂",settings:"☷",return:"↶",up:"▲",down:"▼",left:"◀",right:"▶",ok:"OK",pageup:"⇈",pagedown:"⇊",shift:"⇧",variable:"⇄x",function:"f(x)",catalog:"▱",tools:"•••"};
      function keyHtml(it,top){var k=it[0],label=it[1],alt=it[2],p=pos[k],cap=top?navIcons[k]:k==="back"?"⌫":k==="frac"?'<span class="cw-frkey"><i></i><i></i></span>':k==="pow"?'<span class="cw-boxkey">□<sup>□</sup></span>':k==="sq"?'<span class="cw-boxkey">□<sup>2</sup></span>':k==="sqrt"?"√□":k==="logbase"?'<span class="cw-boxkey">log<sub>□</sub>□</span>':k==="exp10"?'<span class="cw-boxkey">×10<sup>□</sup></span>':label,caption=top&&["ON","home","settings","shift","variable","function","catalog","tools"].includes(k)?(k==="function"?"FUNCTION":label):"";return '<button type="button" data-fx-calc-key="'+k+'" class="cw-key" aria-label="'+label+'"'+(top?' style="grid-row:'+p[0]+';grid-column:'+p[1]+'"':'')+'>'+(caption?'<span class="cw-caption">'+caption+'</span>':'')+(!top&&alt?'<small class="cw-alt">'+(k==='frac'?'<span class="cw-mixedkey"><i>□</i><b><span>□</span><span>□</span></b></span>':alt)+'</small>':'')+'<span class="cw-cap">'+cap+'</span></button>';}
      var keys='<div class="cw-top-deck">'+CALC_KEYS.slice(0,16).map(it=>keyHtml(it,true)).join("")+'</div>'+[CALC_KEYS.slice(16,22),CALC_KEYS.slice(22,28),CALC_KEYS.slice(28,33),CALC_KEYS.slice(33,38),CALC_KEYS.slice(38,43),CALC_KEYS.slice(43,48)].map((row,i)=>'<div class="cw-row '+(i>=2?'cw-numeric':'cw-functions')+'" style="--cw-columns:'+row.length+'">'+row.map(it=>keyHtml(it,false)).join("")+'</div>').join("");
      box.innerHTML='<div class="fx-calc-head"><span class="fx-calc-title">991CW<small>독립 학습용 계산기</small></span><div class="cw-solar" aria-hidden="true"></div><button type="button" class="fx-calc-close" data-fx-calc-close aria-label="계산기 닫기">✕</button></div>'+
      '<div class="cw-bezel"><div class="fx-calc-display cw-lcd"><div data-cw-status></div><div data-cw-menu hidden></div><input class="cw-expr" data-fx-calc-expr aria-label="수식 입력" type="text" inputmode="none" autocomplete="off" spellcheck="false" placeholder="0"><div data-cw-natural></div><div class="fx-calc-out" data-fx-calc-out aria-live="polite"></div></div><span class="cw-mark">SCIENTIFIC</span></div>'+
      '<div class="fx-calc-pad cw-pad">'+keys+'</div><div class="cw-hint">HOME → Equation → Solver <button type="button" class="cw-vibrate" aria-pressed="true">진동 ON</button></div>';
      var calcCss=document.createElement("style");calcCss.textContent="\n#fxCalc{width:min(344px,calc(100vw - 20px))!important;max-width:calc(100vw - 20px)!important;background:#252628!important;color:#e4e5df!important;border:2px solid #151515!important;border-radius:35px!important;padding:12px 12px 15px!important;box-sizing:border-box;gap:6px!important;box-shadow:inset 0 0 0 3px #4a4b49,inset 0 0 0 7px #202020,0 14px 30px #0006!important;overflow:auto;max-height:calc(var(--calc-vv-height,100dvh) - 16px)!important;touch-action:pan-y}\n#fxCalc[hidden]{display:none!important}\n#fxCalc .fx-calc-head{display:flex;gap:8px;align-items:center;min-height:44px;background:#252628!important;color:#fff!important;border-radius:14px 14px 0 0!important;flex-shrink:0}\n#fxCalc .fx-calc-title{font-size:14px;color:#e6e6e1;font-weight:800;letter-spacing:.2px;line-height:1.3;flex:1}\n#fxCalc .fx-calc-title small{display:block;font-size:9px;color:#c9c9c0;letter-spacing:.4px;font-weight:600}\n#fxCalc .cw-solar{width:108px;height:42px;border-radius:9px;background:repeating-linear-gradient(90deg,#3b2821 0,#3b2821 24px,#442e24 25px,#301f1b 27px);box-shadow:inset 0 2px 6px #0009;border:1px solid #0c0b0b;flex:none}\n#fxCalc .fx-calc-close{width:44px!important;height:44px!important;flex:0 0 44px!important;color:#d9d9d6!important;background:transparent!important;border:0!important;box-shadow:none!important;font-size:19px!important}\n#fxCalc .cw-bezel{background:#212122;border-radius:13px;padding:8px 8px 4px;box-shadow:inset 0 1px 4px #111,0 1px 2px #7775;flex:none}\n#fxCalc .cw-lcd{background:#dce2cf!important;color:#111e15!important;border:2px solid #89927f!important;border-radius:6px!important;min-height:113px;padding:6px!important;justify-content:flex-start;gap:1px;box-shadow:inset 0 1px 3px #586255;position:relative}\n#fxCalc .cw-mark{display:block;text-align:right;color:#bcbeb8;font:600 9px monospace;letter-spacing:2px;margin-top:4px}\n#fxCalc [data-cw-status]{font:600 11px monospace;color:#33423d;white-space:nowrap;overflow:auto;border-bottom:1px solid #7f8c7a66;min-height:16px}\n#fxCalc .cw-expr{box-sizing:border-box;width:100%;border:0!important;background:transparent!important;background-color:transparent!important;color:#111e15!important;color-scheme:light!important;font:15px monospace!important;padding:3px 1px!important;outline:none;box-shadow:none!important;user-select:text;touch-action:manipulation;min-height:23px;margin:0}\n#fxCalc .cw-expr::placeholder{color:#69786a!important}\n#fxCalc [data-cw-natural]{font-size:19px;min-height:23px;overflow-x:auto;color:#111e15!important;white-space:nowrap}\n#fxCalc [data-fx-calc-out]{color:#111e15!important;font:600 20px system-ui;text-align:right;min-height:23px;white-space:normal;overflow-wrap:anywhere;line-height:1.12;letter-spacing:0}\n#fxCalc [data-fx-calc-out].is-err{color:#67151d!important;font-size:13px}\n#fxCalc .cw-pad{display:flex!important;flex-direction:column;gap:1px!important;margin-top:0;flex-shrink:0}\n#fxCalc .cw-top-deck{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));grid-template-rows:repeat(3,46px);gap:0 2px;position:relative}\n#fxCalc .cw-top-deck:before{content:\"\";position:absolute;grid-column:3/6;grid-row:1/4;width:100%;height:100%;background:#171818;clip-path:polygon(34% 9%,66% 9%,66% 34%,93% 34%,93% 66%,66% 66%,66% 91%,34% 91%,34% 66%,7% 66%,7% 34%,34% 34%);opacity:.67;border-radius:22px;pointer-events:none}\n#fxCalc .cw-row{display:grid;grid-template-columns:repeat(var(--cw-columns),minmax(0,1fr));gap:2px}\n#fxCalc .cw-key{background:transparent!important;border:0!important;border-radius:0!important;box-shadow:none!important;color:#e6e6e0!important;min-width:0!important;min-height:46px!important;height:46px!important;width:100%!important;position:relative;display:flex;align-items:flex-end;justify-content:center;padding:0!important;margin:0!important;isolation:isolate;touch-action:manipulation;transform:none!important}\n#fxCalc .cw-key .cw-cap{display:grid;place-items:center;width:37px;height:37px;border-radius:50%;background:radial-gradient(ellipse at 35% 18%,#5c5e5e,#383a3a 70%,#303131);color:#e1e2df;box-shadow:0 2px 3px #0b0b0b, inset 0 1px 2px #b1b1b14c,inset 0 -2px 3px #0006;border:1px solid #121212;font:600 15px system-ui;line-height:1;box-sizing:border-box}\n#fxCalc .cw-frkey{display:flex;flex-direction:column;align-items:center;gap:2px;position:relative;padding:0 3px}#fxCalc .cw-frkey i{display:block;width:10px;height:6px;background:#d7d9d7;border-radius:1px}#fxCalc .cw-frkey i:first-child:after{content:'';position:absolute;left:0;right:0;top:7px;border-top:1px solid #ddd}#fxCalc .cw-boxkey{white-space:nowrap;letter-spacing:-.9px}#fxCalc .cw-boxkey sup,#fxCalc .cw-boxkey sub{font-size:.67em;line-height:0}#fxCalc .cw-key:active .cw-cap{box-shadow:inset 0 2px 4px #000b;transform:translateY(1px)}\n#fxCalc .cw-key:focus-visible{outline:2px solid #f3df96!important;outline-offset:-1px;border-radius:7px!important}\n#fxCalc .cw-key .cw-alt{position:absolute;left:2px;top:0;color:#d6bc78;font:600 9px/1 system-ui;letter-spacing:0;z-index:2}\n#fxCalc .cw-key .cw-caption{position:absolute;top:1px;left:0;right:0;text-align:center;color:#d5d6cf;font:700 8px/1 system-ui;white-space:nowrap;letter-spacing:-.35px}\n#fxCalc .cw-top-deck .cw-cap{width:34px;height:34px;font-size:18px;background:radial-gradient(ellipse at 35% 18%,#333434,#1b1c1c 70%);box-shadow:0 2px 3px #000,inset 0 1px 2px #9a9a9a45}\n#fxCalc .cw-top-deck [data-fx-calc-key=ok] .cw-cap{font-size:12px}\n#fxCalc .cw-top-deck [data-fx-calc-key=shift] .cw-cap{background:radial-gradient(ellipse at 30% 20%,#f3e2b0,#bda564 74%);color:#282315}\n#fxCalc .cw-top-deck [data-fx-calc-key=shift] .cw-caption{color:#dfc17d}\n#fxCalc[data-shift=true] .cw-key .cw-alt{color:#ffeabe;text-shadow:0 0 4px #f3d239}\n#fxCalc[data-shift=true] [data-fx-calc-key=shift] .cw-cap{outline:2px solid #ffe8a0}\n#fxCalc [data-fx-calc-key=pageup] .cw-cap,#fxCalc [data-fx-calc-key=pagedown] .cw-cap{border-radius:17px 17px 4px 4px;height:42px}\n#fxCalc [data-fx-calc-key=pagedown] .cw-cap{border-radius:4px 4px 17px 17px;margin-top:-4px}\n#fxCalc .cw-numeric .cw-key{height:51px!important;min-height:51px!important}\n#fxCalc .cw-numeric .cw-cap{width:43px;height:43px;font-size:24px;background:radial-gradient(ellipse at 35% 14%,#606261,#444645 65%,#363837)}\n#fxCalc .cw-numeric [data-fx-calc-key=back] .cw-cap,#fxCalc .cw-numeric [data-fx-calc-key=C] .cw-cap,#fxCalc .cw-numeric [data-fx-calc-key=eq] .cw-cap{font-size:16px}\n#fxCalc .cw-numeric [data-fx-calc-key=format] .cw-cap{font-size:10px}\n#fxCalc .cw-numeric [data-fx-calc-key=exp10] .cw-cap{font-size:15px}\n#fxCalc [data-cw-menu]:not([hidden]){display:grid;gap:1px;max-height:122px;overflow:auto;overscroll-behavior:contain}\n#fxCalc [data-cw-menu] button{color:#111e15!important;background:#dce2cf!important;border:0!important;box-shadow:none!important;text-align:left;padding:3px 5px!important;font:600 13px monospace;min-height:25px}\n#fxCalc [data-cw-menu] button.selected{background:#33423d!important;color:#f0f5e5!important}\n#fxCalc .cw-hint{font-size:9px;line-height:1.25;color:#b9b9b7;display:block;margin:1px 0 0;text-align:center;flex-shrink:0}\n#fxCalc[data-calc-compact=true]{left:auto!important;right:max(6px,var(--calc-vv-right,0px))!important;margin-inline:auto!important}\n#fxCalc[data-calc-compact=true] .fx-calc-head{background:#252628!important;color:white!important}\n@media(max-width:359px){#fxCalc{padding:10px!important}.cw-top-deck .cw-key .cw-caption{font-size:7px!important}#fxCalc .cw-key .cw-cap{width:34px;height:34px}}\n";
      calcCss.textContent+=`
#fxCalc{width:min(344px,calc(var(--calc-vv-width,100vw) - 12px))!important;max-width:calc(var(--calc-vv-width,100vw) - 12px)!important;max-height:calc(var(--calc-vv-height,100dvh) - 12px)!important}
#fxCalc .cw-expr{position:absolute!important;left:0!important;top:0!important;opacity:0!important;width:1px!important;min-height:1px!important;height:1px!important;padding:0!important;overflow:hidden!important;pointer-events:none!important}
#fxCalc .cw-lcd{height:128px!important;min-height:128px!important;max-height:128px!important;overflow:hidden!important;display:flex!important;flex-direction:column!important;position:relative}#fxCalc [data-cw-status]{flex:0 0 auto}#fxCalc [data-cw-menu]:not([hidden]){flex:1 1 auto;min-height:0!important;max-height:none!important}#fxCalc [data-cw-natural]:not([hidden]){flex:1 1 auto;min-height:0!important}#fxCalc [data-fx-calc-out]:not([hidden]){flex:0 1 auto;min-height:0!important}#fxCalc .cw-lcd:has([data-cw-natural][data-more=true])::after{content:"▶";position:absolute;right:2px;top:24px;font-size:10px;pointer-events:none;color:#33423d}
#fxCalc [data-cw-natural]:not([hidden]){display:flex;align-items:center;min-height:50px;max-height:95px;overflow:auto;scrollbar-width:none;font:22px/1.15 system-ui;white-space:nowrap;padding:3px 1px;box-sizing:border-box}
#fxCalc [data-cw-natural]::-webkit-scrollbar{display:none}
#fxCalc .cw-slot,#fxCalc .cw-template,#fxCalc .cw-token{display:inline-flex;align-items:center;vertical-align:middle;white-space:nowrap;min-width:0;flex:none}
#fxCalc .cw-slot-active{background:#778b7050;border-radius:2px}
#fxCalc .cw-empty{font:0.85em/1 system-ui;color:#677664}
#fxCalc .cw-cursor{height:1em;min-width:1.5px;display:inline-block;background:#111e15;animation:cw-blink 1s steps(1) infinite;vertical-align:middle}
@keyframes cw-blink{0%,55%{opacity:1}56%,100%{opacity:0}}
#fxCalc .cw-frac{display:inline-flex;flex-direction:column;vertical-align:middle;align-items:center;font-size:.83em;margin:0 .17em;line-height:1.05}
#fxCalc .cw-frac>.cw-slot{justify-content:center;min-width:1em;padding:.05em .18em}
#fxCalc .cw-frac>.cw-slot:first-child{border-bottom:1.3px solid currentColor}
#fxCalc .cw-super{font-size:.63em;align-self:flex-start;transform:translateY(-.32em);margin-left:1px}
#fxCalc .cw-index{font-size:.63em;align-self:flex-end}
#fxCalc .cw-rad{display:inline-flex;align-items:center}.cw-radsign{font-size:1.25em;line-height:1}.cw-radicand{border-top:1px solid currentColor;margin-left:-.12em;padding:.07em .13em 0}
#fxCalc .cw-limits{display:inline-flex;flex-direction:column;align-items:center;line-height:1;font-size:.9em}.cw-limits .cw-upper,.cw-limits .cw-lower{font-size:.55em}
#fxCalc .cw-selected{background:#a1aa94}
#fxCalc [data-fx-calc-out]{max-height:64px;overflow:auto;font-size:20px!important;white-space:nowrap}
#fxCalc [data-fx-calc-out].is-err{color:#253129!important;font-size:13px!important;white-space:normal}
#fxCalc [data-cw-menu]:not([hidden]){max-height:100px;overflow-y:auto;scrollbar-width:thin}
#fxCalc .cw-key .cw-cap{overflow:hidden;max-width:100%;padding:2px;box-sizing:border-box;white-space:nowrap;font-size:clamp(10px,3.2vw,15px);letter-spacing:-.4px}
#fxCalc .cw-key .cw-boxkey{font-size:clamp(10px,3vw,12px);max-width:100%}
#fxCalc .cw-key .cw-caption{font-size:7px;letter-spacing:-.3px;overflow:hidden;text-overflow:clip}
#fxCalc .cw-key .cw-alt{font-size:8px;max-width:calc(100% - 3px);overflow:hidden;white-space:nowrap}
#fxCalc .cw-mixedkey{display:inline-flex;align-items:center;gap:2px;line-height:.8}.cw-mixedkey b{display:flex;flex-direction:column;font-size:6px}.cw-mixedkey b span:first-child{border-bottom:1px solid currentColor}
#fxCalc .cw-numeric .cw-cap{font-size:22px}#fxCalc .cw-numeric [data-fx-calc-key=format] .cw-cap{font-size:9px}#fxCalc .cw-numeric [data-fx-calc-key=exp10] .cw-cap{font-size:12px}#fxCalc .cw-numeric [data-fx-calc-key=eq] .cw-cap{font-size:14px}
#fxCalc [data-cw-menu][data-cw-menu=home]:not([hidden]){max-height:132px;grid-template-columns:repeat(4,minmax(0,1fr));gap:2px;text-align:center}
#fxCalc [data-cw-menu][data-cw-menu=home] button{display:flex;flex-direction:column;align-items:center;text-align:center!important;font-size:8px!important;line-height:1.05;padding:2px 1px!important;min-height:31px}
#fxCalc .cw-app-icon{font:bold 13px/1 monospace;display:block}
#fxCalc [data-cw-menu][data-cw-menu=variable]:not([hidden]){grid-template-columns:1fr 1fr}
#fxCalc [data-cw-menu] button.cw-unavailable{opacity:.48}
#fxCalc[data-cw-contrast=light] .cw-lcd{filter:contrast(.85)}#fxCalc[data-cw-contrast=dark] .cw-lcd{filter:contrast(1.25)}
#fxCalc{z-index:250!important}
#fxCalc .cw-slot-muted{color:#526050}
#fxCalc .cw-vibrate{background:transparent!important;color:#e6d7b9!important;border:0!important;font:10px system-ui;min-height:44px;padding:2px 8px!important;box-shadow:none!important}
#fxCalc .fx-calc-head{cursor:grab;touch-action:none;user-select:none}#fxCalc .fx-calc-head:active{cursor:grabbing}
#fxCalc[data-calc-moved=true]{left:var(--cw-drag-left)!important;top:var(--cw-drag-top)!important;right:auto!important;bottom:auto!important;margin:0!important}
`;
      document.head.appendChild(calcCss);
      document.body.appendChild(box);
      var ce=box.querySelector("[data-fx-calc-expr]");
      var natural=box.querySelector("[data-cw-natural]");
      natural.addEventListener("click",ev=>{var q=ev.target.closest("[data-cw-pos]");cwSetCursor(q?Number(q.dataset.cwPos):ce.value.length);});
      var vib=box.querySelector(".cw-vibrate"),vibOn=true;try{vibOn=localStorage.getItem("fx_calc_haptic")!=="0";}catch(e){}
      function paintVib(){vib.textContent=vibOn?"진동 ON":"진동 OFF";vib.setAttribute("aria-pressed",String(vibOn));}paintVib();
      vib.addEventListener("click",()=>{vibOn=!vibOn;try{localStorage.setItem("fx_calc_haptic",vibOn?"1":"0");}catch(e){}paintVib();});
      box.querySelector(".cw-pad").addEventListener("pointerdown",ev=>{if(vibOn&&ev.pointerType==="touch"&&ev.target.closest(".cw-key")&&navigator.vibrate)try{navigator.vibrate(12);}catch(e){}});
      var head=box.querySelector(".fx-calc-head"),drag=null;
      head.addEventListener("pointerdown",ev=>{if(ev.button!==0||ev.target.closest("button")||drag)return;var r=box.getBoundingClientRect();drag={id:ev.pointerId,x:ev.clientX-r.left,y:ev.clientY-r.top};head.setPointerCapture(ev.pointerId);});
      head.addEventListener("pointermove",ev=>{if(!drag||ev.pointerId!==drag.id)return;ev.preventDefault();cwPlacePopup(box,ev.clientX-drag.x,ev.clientY-drag.y);});
      function endDrag(ev){if(drag&&drag.id===ev.pointerId)drag=null;}
      head.addEventListener("pointerup",endDrag);head.addEventListener("pointercancel",endDrag);head.addEventListener("lostpointercapture",endDrag);
      ce.addEventListener("input",function(){calcUi.expr=ce.value;calcUi.mode="";calcUi.resultText="";calcRender();});
      
      // Preserve cursor when touching physical-style keys.
      box.querySelector(".cw-pad").addEventListener("pointerdown",function(ev){if(ev.target.closest("button")&&document.activeElement===ce)ev.preventDefault();});
    }

    if (calcUi.bound) return;
    calcUi.bound = true;
    cwLoad();
    fitCalcViewport();
    window.addEventListener("resize",fitCalcViewport,{passive:true});
    if(window.visualViewport) {
      visualViewport.addEventListener("resize",fitCalcViewport,{passive:true});
      visualViewport.addEventListener("scroll",fitCalcViewport,{passive:true});
    }

    document.addEventListener("click", function (ev) {
      var t = ev.target;
      if (!t || !t.closest) return;
      if (t.closest("[data-fx-calc-open]")) {
        ev.preventDefault();
        calcOpen(!calcUi.open);
        return;
      }
      if (t.closest("[data-fx-calc-close]")) {
        ev.preventDefault();
        calcOpen(false);
        return;
      }
      var key = t.closest("[data-fx-calc-key]");
      if (key) {
        ev.preventDefault();
        calcPress(key.getAttribute("data-fx-calc-key"));
        return;
      }
      // A floating calculator stays open when the pencil case or study page is used.
    });

    document.addEventListener("keydown", function(ev){if(!calcUi.open||ev.isComposing||ev.ctrlKey||ev.metaKey||ev.altKey)return;var t=ev.target;if(ev.key!=="Escape"&&(!t||!t.closest||!t.closest("#fxCalc")))return;if(ev.key==="Escape"){ev.preventDefault();ev.stopImmediatePropagation();calcOpen(false);return;}if(ev.key==="Enter"&&t?.closest?.("button"))return;var map={"*":"mul","x":"x","X":"x","/":"div","+":"add","-":"sub","(":"(",")":")",".":".","=":"equal","Enter":"eq","Backspace":"back","Delete":"C","ArrowLeft":"left","ArrowRight":"right","ArrowUp":"up","ArrowDown":"down","PageUp":"pageup","PageDown":"pagedown","^":"pow","%":"percent",",":","};
      var hit=ev.key==="C"?"VAR_C":/^[0-9A-Fyz]$/.test(ev.key)?ev.key:map[ev.key];if(hit){ev.preventDefault();ev.stopImmediatePropagation();calcPress(hit);}else if(/^[a-zA-Z!]$/.test(ev.key)&&!calcUi.menu){ev.preventDefault();ev.stopImmediatePropagation();cwInsert(ev.key);}else if(t?.matches?.(".cw-expr")&&ev.key.length===1){ev.preventDefault();ev.stopImmediatePropagation();}
    },true);
  }

  /* ── 💡 AI 심화 해설 — 요청·답변 보기 버튼 · 모달 · 해설 모음 ─────
     2026-12-02 · 요청 버튼 ?v=21 / 답변 모달·모음·도표 저장 ?v=23
     · ?v=25 — 요청 전 '헷갈리는 부분'(user_note, 선택) 입력 칸. 비워도 전송되고,
       적은 의견은 요청 객체 user_note 로 서버에 함께 올라가 모달·모음에도 보인다.
     · 문제·모범답안·오답 카드 영역 아래에 [💡 추가 AI 해설 요청] 과
       [📖 AI 답변 보기] 버튼을 나란히 붙인다(.ai-explain-slot[data-ai-q]).
     · 요청을 누르면 Supabase quiz_sync 의 전용 행(sync_key =
       yooninsu1_ai_explain_requests_v1)에 요청을 하나 더해 올린다.
       GET → payload.requests 에 append → POST(upsert, on_conflict=sync_key).
     · 라디오 피클이 답을 채워 status="done" + 결과(result_html 또는
       result_markdown·result_text, 또는 result 문자열/객체 {html, markdown,
       text, image_url})로 되돌려 두면 [📖 AI 답변 보기]가 활성화되고,
       누르면 화면 가운데 모달에 심화 해설이 열린다.
     · 상단 [💡 AI 해설 모음]은 이 행의 모든 요청·완료를 회차별로 모아
       보여 주고, 누르면 같은 상세 모달이 열린다.
     · 모달 안의 이미지·SVG·표에는 [🔍 크게보기](전체화면 라이트박스)와
       [💾 다운로드](원본 저장) 버튼이 붙는다. SVG 는 라이트박스에서 PNG(2배)
       로도 저장할 수 있다.
     · 보내는 값: 문제 지문·보기·내 답·정답·해설 본문(페이지 DOM·QUESTIONS,
       틀린 문제 탭은 window.fxAIWrongItem 에서 읽음). */
  var AI_SUPABASE = "https://rodxhpayhngqnovhkvdu.supabase.co";
  var AI_ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK";
  var AI_SYNC = "yooninsu1_ai_explain_requests_v1";
  var AI_REST = AI_SUPABASE + "/rest/v1/quiz_sync";
  var AI_STORE = "fx_ai_explain_req_v1";
  var AI_ANS_STORE = "fx_ai_explain_ans_v1";
  var AI_LABEL = "💡 추가 AI 해설 요청";
  var AI_DONE = "✅ 요청 저장 완료";
  var AI_DONE_NOW = "✅ 요청 저장 완료 · 답변 대기";
  var AI_DONE_OK = "✅ 추가 해설 요청됨";
  /* 2026-12-17 — 라벨 앞 이모지(💡 ✅ 📖 ⏳)를 공통 SVG 아이콘으로.
     이 단추들은 상태 동기화가 1초마다 textContent 를 다시 쓰기 때문에
     아이콘을 살려 두려면 innerHTML + 서명(data-ai-t)으로 써야 한다. */
  function aiPut(el, text) {
    if (!el) return;
    if (el.getAttribute("data-ai-t") === text) return;
    el.setAttribute("data-ai-t", text);
    if (window.FXIcon && FXIcon.label) el.innerHTML = FXIcon.label(text);
    else el.textContent = text;
  }
  var AI_VIEW = "📖 AI 답변 보기";
  var AI_VIEW_WAIT = "⏳ AI 답변 준비 중";
  var AI_HUB_LABEL = "💡 AI 해설 모음";
  var AI_NOTE_MAX = 500;      // 헷갈리는 부분 메모(user_note) 길이
  var aiUi = { bound: false, timer: 0 };
  /* 서버에서 읽은 요청 목록(대기 + 완료). { rows: [...], busy: false, ready: false } */
  var aiAns = { rows: [], busy: false, ready: false };
  var aiModal = { el: null, opener: null, content: null, round: "", num: "", fromHub: false };
  var aiHub = { el: null, opener: null, onlyDone: false };
  var aiLb = { el: null, kind: "", node: null, inner: null, sizer: null, body: null, pct: null, scale: 1, baseW: 0, baseH: 0, name: "", file: "", min: 1, opener: null };

  function aiStore() {
    try {
      var o = JSON.parse(localStorage.getItem(AI_STORE) || "{}");
      return o && typeof o === "object" && !Array.isArray(o) ? o : {};
    } catch (e) { return {}; }
  }
  function aiStoreSave(o) {
    try { localStorage.setItem(AI_STORE, JSON.stringify(o)); } catch (e) {}
  }
  function aiKeyOf(page, round, qid) { return page + "|" + round + "|" + qid; }
  function aiNormRound(v) { return String(v == null ? "" : v).replace(/\s+/g, " ").trim(); }
  function aiDateOf(v) {
    var m = String(v == null ? "" : v).match(/\d{4}-\d{2}-\d{2}/);
    return m ? m[0] : "";
  }
  function aiNumOf(v) {
    return String(v == null ? "" : v).replace(/^\s*[Qq제]\s*/, "").replace(/[.。)\s]+$/, "").replace(/\s+/g, "").trim();
  }
  /** 완료된 요청만 — 서버가 "answered"·"completed" 를 써도 같은 뜻으로 본다. */
  function aiIsDone(row) {
    var s = String(row && row.status || "").toLowerCase();
    return s === "done" || s === "answered" || s === "completed";
  }

  /** 어느 페이지인지 — index | pe | essay */
  function aiPage() {
    var p = String((window.location && window.location.pathname) || "").toLowerCase();
    if (/review\.html?$/.test(p)) {          /* 지난 회차 복습 페이지 — ?p=index|pe 로 원래 페이지를 알려 준다 */
      var m = String(window.location.search || "").match(/[?&](?:p|page)=(pe|index)\b/);
      return m ? m[1] : "index";
    }
    if (/pe\.html?$/.test(p)) return "pe";
    if (/essay/.test(p)) return "essay";
    return "index";
  }

  /** 회차 이름 — 상단 배지 "2026-12-02 오후 · 30문제 · 15분" 에서 앞부분만 */
  function aiRound() {
    var el = document.querySelector("[data-round], #roundBadge");
    var t = el ? String(el.textContent || "") : "";
    var m = t.match(/\d{4}-\d{2}-\d{2}(?:\s*(?:오전|오후|저녁))?/);
    return m ? m[0].replace(/\s+/g, " ").trim() : "";
  }

  /** 버튼 하나의 회차 — 서술형·오답 카드 qid 는 "2026-12-01 저녁::Q1" 처럼 회차가 앞에 붙는다. */
  function aiRoundOf(qid) {
    var s = String(qid || "");
    return s.indexOf("::") > -1 ? s.split("::")[0] : aiRound();
  }

  function aiStrip(html) {
    var d = document.createElement("div");
    d.innerHTML = String(html == null ? "" : html);
    return String(d.textContent || "").replace(/\s+/g, " ").trim();
  }

  function aiQuestion(qid) {
    var list = window.QUESTIONS;
    if (!Array.isArray(list)) return null;
    for (var i = 0; i < list.length; i++) {
      if (String(list[i].id) === String(qid)) return list[i];
    }
    return null;
  }

  function aiMineOf(q) {
    if (!q) return "";
    if (q.type === "blank") {
      var inp = document.getElementById("ans-" + q.id);
      return inp ? String(inp.value || "").trim() : "";
    }
    var checked = document.querySelector('#questionsWrap input[name="ans-' + q.id + '"]:checked');
    if (!checked) return "";
    var idx = Number(checked.value);
    return (q.choices && q.choices[idx]) || String(idx);
  }

  function aiPayloadOk(p) {
    if (!p || !p.question) return false;
    p.page = p.page || aiPage();
    p.round = p.round || aiRound();
    if (p.q_num == null) p.q_num = p.qid != null ? p.qid : "";
    return true;
  }

  /* 페이지가 window.fxAIPayload(qid)(서술형) 나 window.fxAIWrongItem(qid)(틀린 문제 탭)을
     정의해 두면 그 값을 먼저 쓴다. 없으면 지금 회차 QUESTIONS 에서 만든다. */
  function aiBuild(qid) {
    try {
      if (typeof window.fxAIPayload === "function") {
        var hook = window.fxAIPayload(qid);
        if (aiPayloadOk(hook)) return hook;
      }
    } catch (e) {}
    try {
      if (typeof window.fxAIWrongItem === "function") {
        var wrong = window.fxAIWrongItem(qid);
        if (aiPayloadOk(wrong)) return wrong;
      }
    } catch (e) {}

    var q = aiQuestion(qid);
    if (!q) return null;
    var ans = "";
    var m = String(q.explain || "").match(/<span class="ex-answer">([\s\S]*?)<\/span>/);
    if (m) ans = aiStrip(m[1]);
    else if (q.type === "blank" && Array.isArray(q.answers) && q.answers.length) ans = "정답 · " + q.answers.join(" / ");
    else if (Array.isArray(q.choices) && q.answerIndex != null && q.choices[q.answerIndex]) ans = "정답 · " + q.choices[q.answerIndex];
    var expEl = document.getElementById("exp-" + q.id);
    var expText = expEl ? String(expEl.textContent || "").replace(/\s+/g, " ").trim() : aiStrip(q.explain);
    return {
      page: aiPage(),
      round: aiRound(),
      q_num: q.id,
      question: String(q.prompt || ""),
      choices: Array.isArray(q.choices) ? q.choices : null,
      my_answer: aiMineOf(q),
      correct_answer: ans,
      explain_text: expText
    };
  }

  function aiHeaders() {
    return {
      "apikey": AI_ANON,
      "Authorization": "Bearer " + AI_ANON,
      "Content-Type": "application/json"
    };
  }

  function aiListOf(payload) {
    if (Array.isArray(payload)) return payload;
    if (payload && typeof payload === "object" && Array.isArray(payload.requests)) return payload.requests;
    return [];
  }

  /* ── 요청 목록 읽기(읽기 전용) ──────────────────────────────
     화면은 done + 결과 본문이 있는 요청만 [📖 AI 답변 보기]로 활성화한다.
     쓰기는 하지 않는다(요청 버튼을 눌렀을 때만 aiSend 가 한다). */
  function aiAnsCacheLoad() {
    try {
      var o = JSON.parse(localStorage.getItem(AI_ANS_STORE) || "null");
      if (o && Array.isArray(o.rows)) aiAns.rows = o.rows.filter(function (r) { return r && typeof r === "object"; });
    } catch (e) {}
  }

  function aiAnsCacheSave(rows) {
    try {
      var keep = [];
      var total = 0;
      for (var i = rows.length - 1; i >= 0 && keep.length < 40; i--) {
        var r = rows[i];
        if (!r) continue;
        var sz = 0;
        try { sz = JSON.stringify(r).length; } catch (e) { sz = 0; }
        if (sz > 200000 || total + sz > 1200000) continue;    /* 폰 저장소를 넘기지 않게 */
        total += sz;
        keep.push(r);
      }
      keep.reverse();
      localStorage.setItem(AI_ANS_STORE, JSON.stringify({ at: Date.now(), rows: keep }));
    } catch (e) {}
  }

  /** 서버 목록과 캐시를 합친다 — 같은 id, 또는 같은 page·round·문항이면 서버 쪽이 최신. */
  function aiAnsMerge(serverRows) {
    var out = [];
    var seenId = {};
    var seenKey = {};
    function keyOf(r) { return String(r.page || "") + "|" + aiNormRound(r.round) + "|" + aiNumOf(r.q_num); }
    for (var i = 0; i < serverRows.length; i++) {
      var r = serverRows[i];
      if (!r) continue;
      if (r.id) seenId[String(r.id)] = 1;
      seenKey[keyOf(r)] = 1;
      out.push(r);
    }
    for (var j = 0; j < aiAns.rows.length; j++) {
      var c = aiAns.rows[j];
      if (!c) continue;
      if (c.id && seenId[String(c.id)]) continue;
      if (seenKey[keyOf(c)]) continue;
      out.push(c);
    }
    return out;
  }

  function aiAnswersFetch() {
    if (aiAns.busy || typeof fetch !== "function") return;
    aiAns.busy = true;
    var ctrl = null;
    var watchdog = 0;
    try {
      if (typeof AbortController === "function") {
        ctrl = new AbortController();
        watchdog = window.setTimeout(function () { try { ctrl.abort(); } catch (e) {} }, 10000);
      }
    } catch (e) { ctrl = null; }
    var url = AI_REST + "?sync_key=eq." + encodeURIComponent(AI_SYNC) + "&select=sync_key,payload";
    window.fetch(url, { headers: aiHeaders(), cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (res) {
        if (!res || !res.ok) throw new Error("GET " + (res ? res.status : 0));
        return res.json();
      })
      .then(function (rows) {
        var row = (Array.isArray(rows) && rows.length) ? rows[0] : null;
        var list = aiListOf(row && row.payload).filter(function (it) { return it && typeof it === "object"; });
        aiAns.rows = aiAnsMerge(list);
        aiAns.ready = true;
        aiAnsCacheSave(aiAns.rows);
        aiPaintSlots();
        if (aiHub.el) aiHubRender();
      })
      .catch(function () { aiAns.ready = true; if (aiHub.el) aiHubRender(); })
      .then(function () {
        aiAns.busy = false;
        if (watchdog) window.clearTimeout(watchdog);
      });
  }

  /** 이 문항의 요청들 — 회차가 정확히 같으면 그 행, 아니면 같은 날짜의 행. */
  function aiRowsFor(page, round, qid) {
    var num = aiNumOf(String(qid || "").indexOf("::") > -1 ? String(qid).split("::")[1] : qid);
    var date = aiDateOf(round);
    var done = null, looseDone = null, pending = null, loosePending = null;
    for (var i = aiAns.rows.length - 1; i >= 0; i--) {
      var r = aiAns.rows[i];
      if (!r) continue;
      if (String(r.page || "") !== String(page)) continue;
      if (aiNumOf(r.q_num) !== num) continue;
      var exact = aiNormRound(r.round) === aiNormRound(round);
      var near = date && aiDateOf(r.round) === date;
      if (aiIsDone(r)) {
        if (exact && !done) done = r;
        else if (near && !looseDone) looseDone = r;
      } else {
        if (exact && !pending) pending = r;
        else if (near && !loosePending) loosePending = r;
      }
    }
    return { done: done || looseDone, pending: pending || loosePending };
  }

  /** 결과 본문 — result_html → result(문자열/객체) → result_markdown → result_text.
      라디오 피클은 지금 result 에 HTML 문자열을 넣는다. 객체면 html·markdown·
      text·image_url 을 차례로 본다. */
  function aiResultOf(row) {
    if (!row) return null;
    var h = row.result_html || row.answer_html || "";
    if (h && String(h).trim()) return { kind: "html", text: String(h) };

    var r = row.result;
    if (r && typeof r === "object") {
      if (r.html && String(r.html).trim()) return { kind: "html", text: String(r.html) };
      if (r.markdown && String(r.markdown).trim()) return { kind: "md", text: String(r.markdown) };
      if (r.md && String(r.md).trim()) return { kind: "md", text: String(r.md) };
      if (r.text && String(r.text).trim()) return { kind: "md", text: String(r.text) };
      var iu = r.image_url || r.image || r.diagram_url || "";
      if (iu && String(iu).trim()) return { kind: "img", text: String(iu) };
    }

    var m = row.result_markdown || row.result_md || row.answer_markdown || "";
    if (m && String(m).trim()) return { kind: "md", text: String(m) };
    var t = row.result_text || row.answer_text || "";
    if (t && String(t).trim()) return { kind: "md", text: String(t) };

    if (typeof r === "string" && r.trim()) {
      return /<\s*(div|p|table|svg|img|ul|ol|h[1-6]|figure|br)\b/i.test(r)
        ? { kind: "html", text: r } : { kind: "md", text: r };
    }
    return null;
  }

  function aiSlotInfo(qid) {
    var page = aiPage();
    var round = aiRoundOf(qid);
    var found = aiRowsFor(page, round, qid);
    if (found.done) {
      var res = aiResultOf(found.done);
      return { kind: res ? "answer" : "wait", row: found.done, res: res, page: page, round: round, qid: qid };
    }
    if (found.pending) return { kind: "wait", row: found.pending, res: null, page: page, round: round, qid: qid };
    if (aiStore()[aiKeyOf(page, round, qid)]) {
      return { kind: "wait", row: null, res: null, page: page, round: round, qid: qid };
    }
    return { kind: "ask", row: null, res: null, page: page, round: round, qid: qid };
  }

  /* ── 요청 보내기 ────────────────────────────────────────────── */
  /* 서버 행을 읽어 요청을 하나 더하고 되돌려 쓴다. 응답이 없으면 12초에 끊는다. */
  function aiSend(req) {
    if (typeof fetch !== "function") return Promise.resolve({ ok: false, off: true });
    var ctrl = null;
    var watchdog = 0;
    try {
      if (typeof AbortController === "function") {
        ctrl = new AbortController();
        watchdog = window.setTimeout(function () { try { ctrl.abort(); } catch (e) {} }, 12000);
      }
    } catch (e) { ctrl = null; }
    var sig = ctrl ? ctrl.signal : undefined;
    var url = AI_REST + "?sync_key=eq." + encodeURIComponent(AI_SYNC) + "&select=sync_key,payload";

    return window.fetch(url, { headers: aiHeaders(), cache: "no-store", signal: sig })
      .then(function (res) {
        if (!res || !res.ok) throw new Error("GET " + (res ? res.status : 0));
        return res.json();
      })
      .then(function (rows) {
        var row = (Array.isArray(rows) && rows.length) ? rows[0] : null;
        var list = aiListOf(row && row.payload);
        var dup = false;
        for (var i = 0; i < list.length; i++) {
          var it = list[i];
          if (!it) continue;
          if (it.page === req.page && String(it.round) === String(req.round) &&
              String(it.q_num) === String(req.q_num) && !aiIsDone(it)) { dup = true; break; }
        }
        if (dup) return { ok: true, dup: true };
        list.push(req);
        var payload = { requests: list, updatedAt: new Date().toISOString() };
        // 쓰기는 언제나 upsert(POST + merge-duplicates) 한 갈래로 한다 —
        // 행이 있든 없든 같은 요청이 통하고, PATCH 권한 정책에 기대지 않는다.
        return window.fetch(AI_REST + "?on_conflict=sync_key", {
          method: "POST",
          headers: Object.assign(aiHeaders(), { "Prefer": "resolution=merge-duplicates,return=minimal" }),
          body: JSON.stringify([{ sync_key: AI_SYNC, payload: payload }]),
          signal: sig
        }).then(function (r) {
          if (!r || !r.ok) throw new Error("POST " + (r ? r.status : 0));
          return { ok: true };
        });
      })
      .then(function (out) {
        if (watchdog) window.clearTimeout(watchdog);
        return out || { ok: false };
      })
      .catch(function () {
        if (watchdog) window.clearTimeout(watchdog);
        return { ok: false };
      });
  }

  /* ── 버튼 상태 그리기 ───────────────────────────────────────── */
  /* 같은 자리에 요청 버튼과 답변 보기 버튼을 나란히 둔다.
     답변이 없으면 [📖] 숨김 → 대기 중이면 [⏳ 준비 중] 비활성 → 완료면 보라·청록 강조. */
  function aiPaintState(reqBtn, viewBtn, note, info) {
    if (!reqBtn || reqBtn.getAttribute("data-ai-busy") === "1") return;
    var answered = info.kind === "answer";
    var waiting = info.kind === "wait";

    reqBtn.classList.toggle("is-done", answered || waiting);
    reqBtn.disabled = answered || waiting;
    reqBtn.setAttribute("aria-disabled", (answered || waiting) ? "true" : "false");
    reqBtn.removeAttribute("data-ai-view");
    if (answered || waiting) {
      var label = answered ? AI_DONE_OK : (info.row ? AI_DONE_NOW : AI_DONE);
      aiPut(reqBtn, label);
      reqBtn.setAttribute("aria-label", "추가 해설 요청이 접수됐습니다");
      reqBtn.title = "요청 저장 완료 · 5분 내 자동 답변 (급하면 머꽁에게 말씀해 주세요)";
    } else {
      aiPut(reqBtn, AI_LABEL);
      reqBtn.setAttribute("aria-label", "이 문제를 한 번 더 해설해 달라고 요청");
      reqBtn.title = "이 문제를 라디오 피클(윤인수 님 비서)에게 한 번 더 해설해 달라고 요청합니다. 문제·내 답·정답·해설과 함께, 헷갈리는 부분을 적어 보낼 수 있어요.";
    }

    if (viewBtn) {
      if (answered) {
        viewBtn.hidden = false;
        viewBtn.disabled = false;
        viewBtn.setAttribute("data-ai-view", "1");
        viewBtn.setAttribute("aria-disabled", "false");
        viewBtn.setAttribute("aria-label", "AI 심화 해설을 팝업으로 보기");
        viewBtn.title = "AI가 정리한 심화 해설을 팝업으로 봅니다.";
        aiPut(viewBtn, AI_VIEW);
      } else if (waiting) {
        viewBtn.hidden = false;
        viewBtn.disabled = true;
        viewBtn.removeAttribute("data-ai-view");
        viewBtn.setAttribute("aria-disabled", "true");
        viewBtn.setAttribute("aria-label", "AI 답변을 준비하는 중입니다");
        viewBtn.title = "답변이 올라오면 자동으로 [📖 AI 답변 보기]로 바뀝니다.";
        aiPut(viewBtn, AI_VIEW_WAIT);
      } else {
        viewBtn.hidden = true;
        viewBtn.disabled = true;
        viewBtn.removeAttribute("data-ai-view");
      }
    }

    if (note) {
      var msg = "";
      if (waiting) msg = "요청 저장 완료 · 5분 내 자동 답변 (급하면 머꽁에게 말씀해 주세요)";
      if (note.textContent !== msg) note.textContent = msg;
    }
  }

  /* [💡 추가 AI 해설 요청] 을 누르면 버튼 아래에 열리는 '헷갈리는 부분' 입력 칸.
     비워 두고 [요청 보내기]만 눌러도 그대로 전송된다(모두 선택 사항). */
  function aiNotePanel() {
    var wrap = document.createElement("div");
    wrap.className = "ai-note-wrap";
    wrap.setAttribute("data-ai-note-wrap", "");
    wrap.hidden = true;

    var tip = document.createElement("div");
    tip.className = "ai-note-tip";
    tip.textContent = "🙋 어떤 부분이 헷갈리나요? (선택 — 비워 두고 보내도 돼요)";

    var ta = document.createElement("textarea");
    ta.className = "ai-note-input";
    ta.setAttribute("data-ai-note-input", "");
    ta.rows = 2;
    ta.maxLength = AI_NOTE_MAX;
    ta.placeholder = "예: 보와 보 사이 거리 40%가 어디를 기준으로 하는지 헷갈려요";
    ta.setAttribute("aria-label", "헷갈리는 부분 적기 (선택)");

    var acts = document.createElement("div");
    acts.className = "ai-note-actions";
    var send = document.createElement("button");
    send.type = "button";
    send.className = "ai-note-send";
    send.setAttribute("data-ai-note-send", "");
    send.textContent = "요청 보내기";
    var cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "ai-note-cancel";
    cancel.setAttribute("data-ai-note-cancel", "");
    cancel.textContent = "취소";
    acts.appendChild(send);
    acts.appendChild(cancel);

    wrap.appendChild(tip);
    wrap.appendChild(ta);
    wrap.appendChild(acts);
    return wrap;
  }

  function aiNoteOpen(slot, on) {
    if (!slot) return;
    var panel = slot.querySelector("[data-ai-note-wrap]");
    if (!panel) return;
    panel.hidden = !on;
    if (on) {
      var ta = panel.querySelector("[data-ai-note-input]");
      if (ta) {
        try { ta.focus({ preventScroll: true }); } catch (e) { try { ta.focus(); } catch (e2) {} }
      }
    }
  }

  /* .ai-explain-slot[data-ai-q] 마다 버튼 두 개를 한 번 만들고, 상태가 바뀌면 그 자리에서 다시 그린다. */
  function aiPaintSlots() {
    var slots = document.querySelectorAll(".ai-explain-slot[data-ai-q]");
    for (var i = 0; i < slots.length; i++) {
      var slot = slots[i];
      var qid = slot.getAttribute("data-ai-q") || "";
      if (!qid) continue;
      var row = slot.querySelector(".ai-btn-row");
      if (!row) {
        row = document.createElement("div");
        row.className = "ai-btn-row";
        slot.appendChild(row);
      }
      var reqBtn = row.querySelector(".ai-req-btn");
      var viewBtn = row.querySelector(".ai-view-btn");
      var note = slot.querySelector("[data-ai-note]");
      if (!reqBtn) {
        reqBtn = document.createElement("button");
        reqBtn.type = "button";
        reqBtn.className = "ai-req-btn";
        reqBtn.setAttribute("data-ai-q", qid);
        aiPut(reqBtn, AI_LABEL);
        row.appendChild(reqBtn);
      }
      if (!viewBtn) {
        viewBtn = document.createElement("button");
        viewBtn.type = "button";
        viewBtn.className = "ai-view-btn";
        viewBtn.setAttribute("data-ai-q", qid);
        viewBtn.hidden = true;
        viewBtn.disabled = true;
        aiPut(viewBtn, AI_VIEW);
        row.appendChild(viewBtn);
      }
      if (!note) {
        note = document.createElement("span");
        note.className = "ai-req-note";
        note.setAttribute("data-ai-note", "");
        slot.appendChild(note);
      }
      if (!slot.querySelector("[data-ai-note-wrap]")) slot.appendChild(aiNotePanel());
      reqBtn.setAttribute("data-ai-key", aiKeyOf(aiPage(), aiRoundOf(qid), qid));
      var info = aiSlotInfo(qid);
      aiPaintState(reqBtn, viewBtn, note, info);
      if (info.kind !== "ask") aiNoteOpen(slot, false);
    }
    /* 📚 해당 절 보기 — 교안 절과 이어지는 문항에만 칩을 붙인다 */
    try { secPaintSlots(); } catch (e) {}
  }

  function aiRequest(btn, userNote) {
    if (!btn) return;
    /* 오프라인에서는 서버에 요청을 쌓을 수 없다 — 분명히 알려 준다(Phase 2) */
    var fqOffline = navigator.onLine === false || !!(window.FQOffline && window.FQOffline.state && !window.FQOffline.state().online);
    if (fqOffline) {
      var offSlot = btn.closest ? btn.closest(".ai-explain-slot") : btn.parentNode;
      var offNote = offSlot ? offSlot.querySelector("[data-ai-note]") : null;
      if (offNote) offNote.textContent = "📴 오프라인이라 보낼 수 없어요 · 인터넷이 연결되면 다시 눌러 주세요.";
      if (window.FQOffline && window.FQOffline.toast) {
        window.FQOffline.toast("인터넷 연결이 필요해요 · 온라인이 되면 다시 눌러 주세요", 3400);
      }
      return;
    }
    if (aiUi.timer) {
      var busy = btn.parentNode ? btn.parentNode.parentNode.querySelector("[data-ai-note]") : null;
      if (busy) busy.textContent = "⏳ 앞선 요청을 보내는 중이에요. 잠시 뒤 다시 눌러 주세요.";
      return;
    }
    var qid = btn.getAttribute("data-ai-q") || "";
    var key = btn.getAttribute("data-ai-key") || aiKeyOf(aiPage(), aiRoundOf(qid), qid);
    var slot = btn.closest ? btn.closest(".ai-explain-slot") : btn.parentNode;
    var note = slot ? slot.querySelector("[data-ai-note]") : null;
    if (aiStore()[key]) { aiPaintSlots(); return; }

    var data = aiBuild(qid);
    if (!data) {
      if (note) note.textContent = "문제 정보를 읽지 못했어요. 새로고침한 뒤 다시 눌러 주세요.";
      return;
    }
    var req = {
      id: "req_" + Date.now().toString(36) + Math.random().toString(36).slice(2, 7),
      page: data.page || aiPage(),
      round: data.round || aiRound(),
      q_num: data.q_num != null ? data.q_num : qid,
      question: String(data.question || "").slice(0, 2000),
      choices: Array.isArray(data.choices) ? data.choices : null,
      my_answer: String(data.my_answer || ""),
      correct_answer: String(data.correct_answer || ""),
      explain_text: String(data.explain_text || "").slice(0, 6000),
      // 🙋 내가 적은 '헷갈리는 부분' — 선택 사항, 없으면 빈 문자열
      user_note: String(userNote == null ? "" : userNote).replace(/\s+$/g, "").slice(0, AI_NOTE_MAX),
      requested_at: new Date().toISOString(),
      status: "pending"
    };

    var noteWrap = slot ? slot.querySelector("[data-ai-note-wrap]") : null;
    var noteInput = noteWrap ? noteWrap.querySelector("[data-ai-note-input]") : null;
    var noteSend = noteWrap ? noteWrap.querySelector("[data-ai-note-send]") : null;

    btn.setAttribute("data-ai-busy", "1");
    btn.disabled = true;
    btn.textContent = "⏳ 요청 보내는 중…";
    if (note) note.textContent = "";
    aiNoteOpen(slot, false);
    if (noteSend) { noteSend.disabled = true; noteSend.textContent = "⏳ 보내는 중…"; }
    aiUi.timer = window.setTimeout(function () { aiUi.timer = 0; }, 15000);

    aiSend(req).then(function (res) {
      if (aiUi.timer) { window.clearTimeout(aiUi.timer); aiUi.timer = 0; }
      btn.removeAttribute("data-ai-busy");
      if (noteSend) { noteSend.disabled = false; noteSend.textContent = "요청 보내기"; }
      if (!res || !res.ok) {
        btn.disabled = false;
        aiPut(btn, AI_LABEL);
        if (note) note.textContent = "⚠️ 요청을 보내지 못했어요. 잠시 뒤 다시 눌러 주세요.";
        // 적어 둔 의견은 지우지 않고 입력 칸을 다시 열어 준다 — 그대로 한 번 더 보낼 수 있게
        aiNoteOpen(slot, true);
        return;
      }
      var store = aiStore();
      store[key] = { id: req.id, at: req.requested_at, round: req.round, q_num: req.q_num };
      if (req.user_note) store[key].note = req.user_note;
      aiStoreSave(store);
      if (noteInput) noteInput.value = "";
      aiAns.rows = aiAnsMerge((aiAns.rows || []).concat([req]));
      if (note) note.textContent = "요청 저장 완료 · 5분 내 자동 답변 (급하면 머꽁에게 말씀해 주세요)";
      aiPaintSlots();
      if (aiHub.el) aiHubRender();
    });
  }

  /* ── 결과 본문 → HTML ──────────────────────────────────────── */
  function aiEsc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  /* 우리가 쓴 답변만 넣지만, 서버 행은 anon 키로도 쓰이므로 script·on* 만 걷어 낸다. */
  function aiCleanHtml(html) {
    var tpl = document.createElement("template");
    tpl.innerHTML = String(html == null ? "" : html);
    var drop = tpl.content.querySelectorAll("script,style,iframe,object,embed,link,meta,form,input,textarea,select,button,base,noscript");
    for (var i = drop.length - 1; i >= 0; i--) {
      if (drop[i].parentNode) drop[i].parentNode.removeChild(drop[i]);
    }
    var all = tpl.content.querySelectorAll("*");
    for (var j = 0; j < all.length; j++) {
      var el = all[j];
      var attrs = el.attributes;
      for (var k = attrs.length - 1; k >= 0; k--) {
        var a = attrs[k];
        var n = String(a.name || "").toLowerCase();
        var v = String(a.value || "");
        if (n.indexOf("on") === 0 || n === "srcdoc") { el.removeAttribute(a.name); continue; }
        if (/^\s*(javascript|vbscript):/i.test(v)) { el.removeAttribute(a.name); continue; }
        if (/^\s*data:text\/html/i.test(v) && (n === "href" || n === "src")) el.removeAttribute(a.name);
      }
    }
    return tpl.innerHTML;
  }

  function aiInline(s) {
    var codes = [];
    var t = String(s == null ? "" : s);
    t = t.replace(/`([^`]+)`/g, function (_, c) {
      codes.push(aiEsc(c));
      return "\u0001C" + (codes.length - 1) + "\u0001";
    });
    t = t.replace(/!\[([^\]]*)\]\((https?:\/\/[^\s)]+)\)/g, function (_, alt, u) {
      return '<img src="' + u + '" alt="' + alt + '" loading="lazy">';
    });
    t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    t = t.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    t = t.replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
    t = t.replace(/~~([^~]+)~~/g, "<del>$1</del>");
    t = t.replace(/==([^=]+)==/g, "<mark>$1</mark>");
    t = t.replace(/\u0001C(\d+)\u0001/g, function (_, i) { return "<code>" + codes[+i] + "</code>"; });
    return t;
  }

  function aiMdCells(row) {
    var s = String(row || "").trim().replace(/^\|/, "").replace(/\|$/, "");
    return s.split("|").map(function (c) { return c.trim(); });
  }

  function aiMdTable(rows) {
    var head = aiMdCells(rows[0]);
    var html = "<table><thead><tr>";
    for (var i = 0; i < head.length; i++) html += "<th>" + aiInline(aiEsc(head[i])) + "</th>";
    html += "</tr></thead><tbody>";
    for (var r = 1; r < rows.length; r++) {
      var cells = aiMdCells(rows[r]);
      html += "<tr>";
      for (var c = 0; c < cells.length; c++) html += "<td>" + aiInline(aiEsc(cells[c])) + "</td>";
      html += "</tr>";
    }
    return html + "</tbody></table>";
  }

  /* 작은 마크다운 렌더러 — 제목·목록·표·인용·코드·이미지·링크·강조. */
  function aiMdToHtml(md) {
    var src = String(md == null ? "" : md).replace(/\r\n?/g, "\n");
    var lines = src.split("\n");
    var out = [];
    var para = [];
    function flush() {
      if (!para.length) return;
      out.push("<p>" + para.map(function (l) { return aiInline(aiEsc(l)); }).join("<br>") + "</p>");
      para = [];
    }
    var i = 0;
    while (i < lines.length) {
      var line = String(lines[i] || "").trim();
      if (!line) { flush(); i++; continue; }
      if (/^```/.test(line)) {
        flush();
        var buf = [];
        i++;
        while (i < lines.length && !/^```/.test(String(lines[i]).trim())) { buf.push(lines[i]); i++; }
        i++;
        out.push("<pre><code>" + aiEsc(buf.join("\n")) + "</code></pre>");
        continue;
      }
      if (/^<(figure|svg|table|div|img|section|picture|details)\b/i.test(line)) {
        flush();
        var raw = [];
        while (i < lines.length && String(lines[i]).trim() !== "") { raw.push(lines[i]); i++; }
        out.push(aiCleanHtml(raw.join("\n")));
        continue;
      }
      var h = line.match(/^(#{1,6})\s+(.*)$/);
      if (h) {
        flush();
        var lv = Math.min(6, h[1].length + 1);
        out.push("<h" + lv + ">" + aiInline(aiEsc(h[2].replace(/\s*#+\s*$/, ""))) + "</h" + lv + ">");
        i++;
        continue;
      }
      if (/^([-*_])\s*(\1\s*){2,}$/.test(line)) { flush(); out.push("<hr>"); i++; continue; }
      if (/^\|/.test(line) && i + 1 < lines.length &&
          /^\|?[\s:|-]+\|?$/.test(String(lines[i + 1]).trim()) && /-/.test(lines[i + 1])) {
        flush();
        var rows = [line];
        i += 2;
        while (i < lines.length && /^\|/.test(String(lines[i]).trim())) { rows.push(String(lines[i]).trim()); i++; }
        out.push(aiMdTable(rows));
        continue;
      }
      if (/^>\s?/.test(line)) {
        flush();
        var q = [];
        while (i < lines.length && /^>\s?/.test(String(lines[i]).trim())) {
          q.push(String(lines[i]).trim().replace(/^>\s?/, ""));
          i++;
        }
        out.push("<blockquote>" + aiMdToHtml(q.join("\n")) + "</blockquote>");
        continue;
      }
      var isOl = /^\d+[.)]\s+/.test(line);
      if (/^([-*+])\s+/.test(line) || isOl) {
        flush();
        var items = [];
        while (i < lines.length) {
          var t = String(lines[i]).trim();
          var m = isOl ? t.match(/^\d+[.)]\s+(.*)$/) : t.match(/^[-*+]\s+(.*)$/);
          if (!m) break;
          items.push(m[1]);
          i++;
        }
        var tag = isOl ? "ol" : "ul";
        var lis = items.map(function (x) { return "<li>" + aiInline(aiEsc(x)) + "</li>"; }).join("");
        out.push("<" + tag + ">" + lis + "</" + tag + ">");
        continue;
      }
      para.push(line);
      i++;
    }
    flush();
    return out.join("\n");
  }

  /* ── 도표/이미지: 크게보기 · 다운로드 ──────────────────────── */
  function aiFigIndexOf(node) {
    var figs = aiModal.content ? aiModal.content.querySelectorAll(".fx-ai-fig") : [];
    for (var i = 0; i < figs.length; i++) if (figs[i] === node) return i + 1;
    return 0;
  }

  function aiFigIndex(fig, seed) {
    return aiFigIndexOf(fig) || seed || 1;
  }

  /* 저장 파일 이름 — AI해설_2026-12-02_오후_Q1_도표1 */
  function aiFigName(fig, kind, seed) {
    var idx = aiFigIndex(fig, seed);
    return "AI해설_" + (aiModal.round ? aiModal.round : "해설") + "_Q" + (aiModal.num || "") + "_" +
      (kind === "table" ? "비교표" : "도표") + idx;
  }

  /* 화면에 보이는 이름 — 도표 1 · 2026-12-02 오후 Q1 */
  function aiFigLabel(fig, kind, seed) {
    var idx = aiFigIndex(fig, seed);
    return (kind === "table" ? "비교표 " : "도표 ") + idx +
      (aiModal.round ? " · " + aiModal.round : "") + (aiModal.num ? " Q" + aiModal.num : "");
  }

  function aiFigTools() {
    var bar = document.createElement("div");
    bar.className = "fx-ai-fig-tools";
    var z = document.createElement("button");
    z.type = "button";
    z.className = "fx-ai-fig-btn";
    z.setAttribute("data-ai-zoom", "");
    z.textContent = "🔍 크게보기";
    var d = document.createElement("button");
    d.type = "button";
    d.className = "fx-ai-fig-btn fx-ai-fig-dl";
    d.setAttribute("data-ai-dl", "");
    d.textContent = "💾 다운로드";
    bar.appendChild(z);
    bar.appendChild(d);
    return bar;
  }

  /* node 를 .fx-ai-fig 상자에 담아 원래 자리에 끼운다(스크롤·도구줄 포함). */
  function aiPlaceFig(node, kind, seed) {
    if (!node || !node.parentNode) return null;
    var parent = node.parentNode;
    var after = node.nextSibling;
    var fig = document.createElement("div");
    fig.className = "fx-ai-fig";
    fig.setAttribute("data-ai-kind", kind);
    fig.appendChild(aiFigTools());
    if (kind === "svg") {
      /* 답변의 svg 는 style="width:100%" 로 와서 920px 도표가 356px 로 줄어든다 —
         넓은 도표는 상자 안에서 조금 넓게(520px) 그려 글자를 읽을 수 있게 한다. */
      node.removeAttribute("width");
      node.removeAttribute("height");
      node.style.width = "";
      node.style.height = "";
      node.style.maxWidth = "none";
    }
    if (kind === "svg" || kind === "table") {
      var sc = document.createElement("div");
      sc.className = "fx-ai-scroll";
      fig.appendChild(sc);
      sc.appendChild(node);
    } else {
      fig.appendChild(node);
    }
    fig.__aiNode = node;
    fig.__aiSeed = seed || 0;
    if (kind === "svg") {
      var vb = String(node.getAttribute("viewBox") || "").trim().split(/[\s,]+/);
      if (vb.length === 4 && Number(vb[2]) >= 700) fig.classList.add("is-wide");
    }
    parent.insertBefore(fig, after);
    return fig;
  }

  function aiEnhanceFigures(root) {
    if (!root) return;
    var imgs = [].slice.call(root.querySelectorAll("img"));
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      if (img.closest(".fx-ai-fig")) continue;
      img.setAttribute("loading", "lazy");
      var host = img.closest("figure");
      if (host && host.parentNode === root) {
        host.classList.add("fx-ai-fig");
        host.setAttribute("data-ai-kind", "img");
        host.insertBefore(aiFigTools(), host.firstChild);
        host.__aiNode = img;
        host.__aiSeed = i + 1;
        continue;
      }
      aiPlaceFig(img, "img", i + 1);
    }
    var svgs = [].slice.call(root.querySelectorAll("svg"));
    for (var s = 0; s < svgs.length; s++) {
      var sv = svgs[s];
      if (sv.closest(".fx-ai-fig")) continue;
      var box = sv.getBoundingClientRect();
      if (box.width < 140 || box.height < 70) continue;      /* 아이콘 크기 svg 는 건드리지 않는다 */
      aiPlaceFig(sv, "svg", imgs.length + s + 1);
    }
    var tables = [].slice.call(root.querySelectorAll("table"));
    for (var t = 0; t < tables.length; t++) {
      var tb = tables[t];
      if (tb.closest(".fx-ai-fig")) continue;
      tb.classList.add("fx-ai-tbl");
      aiPlaceFig(tb, "table", imgs.length + svgs.length + t + 1);
    }
  }

  /* ── 모달 공통 ─────────────────────────────────────────────── */
  function aiChip(text, cls) {
    var el = document.createElement("span");
    el.className = "fx-ai-chip" + (cls ? " " + cls : "");
    el.textContent = text;
    return el;
  }

  function aiWhen(iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "";
    try {
      return d.toLocaleString("ko-KR", { timeZone: "Asia/Seoul", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" });
    } catch (e) { return ""; }
  }

  function aiLockBody(on) {
    try {
      if (on) document.documentElement.classList.add("fx-ai-lock");
      else document.documentElement.classList.remove("fx-ai-lock");
    } catch (e) {}
  }

  function aiSheet(titleText, extraClass, titleId) {
    var wrap = document.createElement("div");
    wrap.className = "fx-ai-modal" + (extraClass ? " " + extraClass : "");
    wrap.setAttribute("role", "dialog");
    wrap.setAttribute("aria-modal", "true");
    wrap.setAttribute("aria-labelledby", titleId || "fxAiTitle");

    var bd = document.createElement("div");
    bd.className = "fx-ai-backdrop";
    bd.setAttribute("data-ai-close", "");
    bd.setAttribute("aria-hidden", "true");

    var panel = document.createElement("div");
    panel.className = "fx-ai-panel";

    var head = document.createElement("div");
    head.className = "fx-ai-head";
    var title = document.createElement("div");
    title.className = "fx-ai-title";
    title.id = titleId || "fxAiTitle";
    title.textContent = titleText;
    var x = document.createElement("button");
    x.type = "button";
    x.className = "fx-ai-x";
    x.setAttribute("aria-label", "닫기");
    x.title = "닫기 (Esc)";
    x.textContent = "✕";
    head.appendChild(title);
    head.appendChild(x);
    panel.appendChild(head);
    wrap.appendChild(bd);
    wrap.appendChild(panel);
    return { wrap: wrap, panel: panel, head: head, title: title, close: x };
  }

  /* ── 상세 모달 ─────────────────────────────────────────────── */
  function aiModalBuild(row, opener) {
    var res = aiResultOf(row);
    if (!row || !res) { aiToast("아직 답변 본문이 서버에 없어요."); return; }
    aiModalClose(true);
    aiModal.opener = null;

    var round = String(row.round || "").trim();
    var num = row.q_num != null ? row.q_num : "";
    aiModal.round = round;
    aiModal.num = String(num).replace(/^\s*[Qq제]\s*/, "").replace(/[.。)\s]+$/, "");
    aiModal.fromHub = !!aiHub.el;
    if (aiHub.el) aiHub.el.style.display = "none";

    var sheet = aiSheet("💡 AI 심화 해설 · " + (round ? round + " " : "") + "Q" + (aiModal.num || ""), "", "fxAiDetailTitle");
    var panel = sheet.panel;
    sheet.close.setAttribute("data-ai-close", "");
    sheet.close.textContent = "✕";

    var meta = document.createElement("div");
    meta.className = "fx-ai-meta";
    var ans = aiStrip(row.correct_answer || "");
    var mine = aiStrip(row.my_answer || "");
    var ansCore = ans.replace(/^정답\s*·\s*/, "");
    if (ans) meta.appendChild(aiChip(ans, "is-ok"));
    if (mine) meta.appendChild(aiChip("내 답 · " + mine, mine && mine === ansCore ? "is-ok" : "is-mine"));
    var myNote = aiStrip(row.user_note || "");
    if (myNote) meta.appendChild(aiChip("🙋 내가 적은 의견 · " + myNote, "is-note"));
    if (meta.childNodes.length) panel.appendChild(meta);

    var body = document.createElement("div");
    body.className = "fx-ai-body";
    var content = document.createElement("div");
    content.className = "fx-ai-content";
    if (res.kind === "html") {
      content.innerHTML = aiCleanHtml(res.text);
      /* 답변이 라이트 기준 인라인 색을 쓰면 글자가 묻히지 않게 종이 바탕으로 그린다 */
      if (/(?:^|[";\s])(?:color|background|background-color)\s*:\s*(?:#|rgb)/i.test(res.text)) {
        body.classList.add("is-paper");
      }
    } else if (res.kind === "img") {
      var im = document.createElement("img");
      im.src = res.text;
      im.alt = "AI 해설 도표";
      content.appendChild(im);
    } else {
      content.innerHTML = aiMdToHtml(res.text);
    }
    body.appendChild(content);
    panel.appendChild(body);

    var foot = document.createElement("div");
    foot.className = "fx-ai-foot";
    var f1 = document.createElement("span");
    var when = row.done_at ? aiWhen(row.done_at) : "";
    f1.textContent = "라디오 피클이 정리한 AI 심화 해설" + (when ? " · " + when : "");
    var f2 = document.createElement("span");
    f2.textContent = "Esc · 바깥을 눌러 닫기";
    foot.appendChild(f1);
    foot.appendChild(f2);
    panel.appendChild(foot);

    document.body.appendChild(sheet.wrap);
    aiModal.el = sheet.wrap;
    aiModal.content = content;
    aiModal.opener = opener || null;
    aiLockBody(true);

    aiEnhanceFigures(content);
    if (content.querySelector(".fx-ai-fig")) f2.textContent = "도표는 [🔍 크게보기]·[💾 다운로드]로 원본 저장";

    try { sheet.close.focus({ preventScroll: true }); } catch (e) { try { sheet.close.focus(); } catch (e2) {} }
  }

  function aiModalOpen(btn) {
    var qid = btn.getAttribute("data-ai-q") || "";
    var info = aiSlotInfo(qid);
    if (!info.row || !info.res) { aiToast("아직 답변 본문이 서버에 없어요."); return; }
    aiModalBuild(info.row, btn);
  }

  function aiModalClose(keepFocus) {
    if (!aiModal.el) return;
    var opener = aiModal.opener;
    var backToHub = !!aiHub.el;
    if (aiModal.el.parentNode) aiModal.el.parentNode.removeChild(aiModal.el);
    aiModal.el = null;
    aiModal.content = null;
    if (backToHub) {
      aiHub.el.style.display = "";
      try { aiHubRender(); } catch (e) {}
    }
    if (!aiLb.el && !aiHub.el) aiLockBody(false);
    if (!keepFocus && !backToHub && opener && opener.focus) {
      try { opener.focus({ preventScroll: true }); } catch (e) { try { opener.focus(); } catch (e2) {} }
    }
    aiModal.opener = null;
  }

  /* ── 💡 AI 해설 모음 ───────────────────────────────────────── */
  function aiHubIcon(page) {
    if (page === "essay") return "✍️";
    if (page === "pe") return "📝";
    return "🔥";
  }
  function aiHubPageName(page) {
    if (page === "essay") return "서술형";
    if (page === "pe") return "기술사";
    return "화안기";
  }
  function aiHubStamp(iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "";
    try {
      return d.toLocaleString("ko-KR", { timeZone: "Asia/Seoul", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" });
    } catch (e) { return ""; }
  }

  function aiHubOpen() {
    if (aiHub.el) {
      aiHub.el.style.display = "";
      aiHubRender();
      aiAnswersFetch();
      return;
    }
    var sheet = aiSheet("💡 AI 해설 모음", "fx-ai-hub", "fxAiHubTitle");
    aiHub.opener = document.activeElement;
    var close = sheet.close;
    close.setAttribute("data-ai-hub-close", "");
    var hubBackdrop = sheet.wrap.querySelector(".fx-ai-backdrop");
    if (hubBackdrop) {
      hubBackdrop.removeAttribute("data-ai-close");
      hubBackdrop.setAttribute("data-ai-hub-close", "");
    }
    var sub = document.createElement("div");
    sub.className = "fx-ai-hub-sub";
    sub.textContent = "요청한 추가 해설과 완료된 답변을 회차별로 모았어요. 완료된 항목을 누르면 심화 해설이 열립니다.";
    sheet.panel.appendChild(sub);
    var body = document.createElement("div");
    body.className = "fx-ai-hub-body";
    sheet.panel.appendChild(body);
    document.body.appendChild(sheet.wrap);
    aiHub.el = sheet.wrap;
    aiLockBody(true);
    aiHubRender();
    aiAnswersFetch();
    try { close.focus({ preventScroll: true }); } catch (e) {}
  }

  function aiHubRender() {
    if (!aiHub.el) return;
    var body = aiHub.el.querySelector(".fx-ai-hub-body");
    if (!body) return;
    var rows = (aiAns.rows || []).slice();
    if (aiHub.onlyDone) rows = rows.filter(function (r) { return aiIsDone(r); });
    if (!rows.length) {
      body.innerHTML = "";
      var empty = document.createElement("div");
      empty.className = "fx-ai-hub-empty";
      empty.innerHTML = aiAns.ready
        ? "아직 요청한 추가 해설이 없어요.<br/>문제 카드 아래 <b>[💡 추가 AI 해설 요청]</b> 을 눌러 보세요."
        : "⏳ 서버에서 목록을 불러오는 중…";
      body.appendChild(empty);
      return;
    }

    rows.sort(function (a, b) {
      var ta = Date.parse(a.requested_at || a.done_at || "") || 0;
      var tb = Date.parse(b.requested_at || b.done_at || "") || 0;
      return tb - ta;
    });

    var groups = [];
    var index = {};
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var k = aiNormRound(r.round) + "|" + String(r.page || "");
      if (!index[k]) { index[k] = { round: r.round || "회차 미상", page: r.page || "index", items: [] }; groups.push(index[k]); }
      index[k].items.push(r);
    }
    groups.sort(function (a, b) {
      return (aiDateOf(b.round) || "").localeCompare(aiDateOf(a.round) || "");
    });

    var doneN = 0, waitN = 0;
    for (var c = 0; c < rows.length; c++) { if (aiIsDone(rows[c])) doneN++; else waitN++; }

    body.innerHTML = "";
    var sum = document.createElement("div");
    sum.className = "fx-ai-hub-sum";
    var s1 = aiChip("전체 " + rows.length, "");
    var s2 = aiChip("✅ 완료 " + doneN + (aiHub.onlyDone ? " · 보는 중" : ""), "is-ok");
    var s3 = aiChip("⏳ 대기 " + waitN, "is-wait");
    if (aiHub.onlyDone) s2.classList.add("is-on");
    s2.setAttribute("role", "button");
    s2.setAttribute("tabindex", "0");
    s2.setAttribute("aria-pressed", aiHub.onlyDone ? "true" : "false");
    s2.title = "완료된 AI 해설만 보기";
    s2.setAttribute("data-ai-hub-only-done", "");
    sum.appendChild(s1);
    if (waitN) sum.appendChild(s3);
    sum.appendChild(s2);
    body.appendChild(sum);

    for (var g = 0; g < groups.length; g++) {
      var grp = groups[g];
      var gh = document.createElement("div");
      gh.className = "fx-ai-hub-round";
      var gi = document.createElement("span");
      gi.className = "hub-page";
      gi.textContent = aiHubIcon(grp.page) + " " + aiHubPageName(grp.page);
      var gt = document.createElement("span");
      gt.className = "hub-round-text";
      gt.textContent = grp.round;
      gh.appendChild(gi);
      gh.appendChild(gt);
      body.appendChild(gh);

      for (var j = 0; j < grp.items.length; j++) {
        body.appendChild(aiHubItem(grp.items[j]));
      }
    }
  }

  function aiHubItem(row) {
    var done = aiIsDone(row);
    var res = aiResultOf(row);
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "fx-ai-hub-item" + (res ? "" : " is-wait");
    btn.setAttribute("data-ai-row-id", String(row.id || ""));
    if (!res) btn.disabled = true;

    var ico = document.createElement("span");
    ico.className = "hub-ico";
    ico.textContent = res ? "✅" : (done ? "✅" : "⏳");

    var main = document.createElement("span");
    main.className = "hub-main";
    var top = document.createElement("span");
    top.className = "hub-top";
    var qn = document.createElement("b");
    qn.className = "hub-qnum";
    qn.textContent = "Q" + (row.q_num != null ? row.q_num : "?");
    var state = document.createElement("span");
    state.className = "hub-state " + (res ? "done" : "wait");
    state.textContent = res ? "완료" : (done ? "접수" : "대기");
    top.appendChild(qn);
    top.appendChild(state);

    var q = document.createElement("span");
    q.className = "hub-q";
    q.textContent = aiStrip(row.question || "") || "(문제 지문 없음)";

    var date = document.createElement("span");
    date.className = "hub-date";
    var when = aiHubStamp(row.done_at || row.requested_at || "");
    date.textContent = (done && res ? "정리 " : "요청 ") + (when || "");

    main.appendChild(top);
    main.appendChild(q);
    var un = aiStrip(row.user_note || "");
    if (un) {
      var nl = document.createElement("span");
      nl.className = "hub-note";
      nl.textContent = "🙋 " + un;
      main.appendChild(nl);
    }
    main.appendChild(date);
    btn.appendChild(ico);
    btn.appendChild(main);
    return btn;
  }

  function aiHubFindRow(id) {
    if (!id) return null;
    for (var i = 0; i < aiAns.rows.length; i++) {
      if (String(aiAns.rows[i].id || "") === id) return aiAns.rows[i];
    }
    return null;
  }

  function aiHubClose() {
    if (!aiHub.el) return;
    var opener = aiHub.opener;
    if (aiHub.el.parentNode) aiHub.el.parentNode.removeChild(aiHub.el);
    aiHub.el = null;
    aiHub.opener = null;
    if (!aiModal.el && !aiLb.el) aiLockBody(false);
    if (opener && opener.focus) {
      try { opener.focus({ preventScroll: true }); } catch (e) { try { opener.focus(); } catch (e2) {} }
    }
  }

  /* ── 📚 오늘의 공부 해당 절 보기 (2026-12-08 3차 패치 · ?v=42) ──────
     문제 해설의 [💡 추가 AI 해설 요청] 옆에 칩 하나를 붙인다. 누르면 교안
     (study.html)의 그 절 본문·표·모식도를 페이지 이동 없이 모달로 보여 준다.

     · 데이터: data/study-sections.json — tools/build_study_sections.py 가 study.html
       의 회차 패널에서 절(h2 의 <span class="sn">11.4</span>)을 뽑아 만든다.
       (교안이 새로 게시되면 그 스크립트를 다시 돌린다)
     · 1순위는 문제 객체의 studySection(예: "12.3", 배열·"12.3·12.4" 도 가능)이다.
       그 절이 이 교안 목록에 실제로 있을 때만 쓴다.
     · 없으면 교안 절 제목 핵심어(head)·기준 코드(codes)·굵게 짚은 열쇠말(bold)로 대조한다.
       · 회차 주제어(round.topic)와 하나도 닿지 않으면 그 회차 절로는 매칭하지 않는다
         (위험물 지정수량·감전처럼 교안에 없는 분야가 엉뚱한 절에 붙던 문제).
       · 제목 핵심어·코드가 걸리거나 열쇠말이 둘 이상 걸려야 하고, 서로 다른 낱말이
         3개 이상, 점수 문턱(SEC_MIN_SCORE)을 넘겨야 한다.
     · 매칭이 안 되면 버튼을 아예 만들지 않는다 — 빈 버튼·깨진 모달을 남기지 않는다. */
  var SEC_URL = "data/study-sections.json?v=2";
  var SEC_STORE = "fx_study_sections_v2";
  var SEC_MIN_SCORE = 18;      /* head 8 · code 10 · bold 5 · keyword 2(+긴 낱말 1) 의 합 */
  var SEC_MIN_HITS = 3;        /* 서로 다른 낱말이 이만큼은 걸려야 한다 */
  var SEC_STRICT_SCORE = 26;   /* 교안이 없는 회차에서 온 복습 문항 — 더 확실할 때만 */
  var secState = { list: [], rounds: {}, ready: false, loading: false, failed: false, el: null, opener: null, cur: null };
  var secCache = {};

  function secLoad() {
    if (secState.ready || secState.loading) return;
    secState.loading = true;
    function apply(data) {
      var rounds = (data && Array.isArray(data.rounds)) ? data.rounds : [];
      var list = [];
      for (var i = 0; i < rounds.length; i++) {
        var r = rounds[i] || {};
        var ss = Array.isArray(r.sections) ? r.sections : [];
        var topic = Array.isArray(r.topic) ? r.topic : [];
        for (var j = 0; j < ss.length; j++) {
          var s = ss[j];
          if (!s || !s.num) continue;
          list.push({
            round: String(r.round || s.round || ""),
            label: String(r.label || ""),
            topic: topic,
            num: String(s.num), id: String(s.id || ""), title: String(s.title || ""),
            head: Array.isArray(s.head) ? s.head : [],
            codes: Array.isArray(s.codes) ? s.codes : [],
            bold: Array.isArray(s.bold) ? s.bold : [],
            keywords: Array.isArray(s.keywords) ? s.keywords : [], html: String(s.html || "")
          });
        }
      }
      secState.list = list;
      secState.rounds = {};
      for (var n = 0; n < list.length; n++) secState.rounds[list[n].round] = 1;
      secState.ready = list.length > 0;
      secState.loading = false;
      try { aiPaintSlots(); } catch (e) {}
      try { secRefreshUnitLinks(); } catch (e) {}
    }
    if (typeof fetch !== "function") { secState.loading = false; secState.failed = true; return; }
    fetch(SEC_URL, { cache: "force-cache" })
      .then(function (res) { if (!res || !res.ok) throw new Error("HTTP " + (res ? res.status : 0)); return res.json(); })
      .then(function (data) {
        apply(data);
        try { localStorage.setItem(SEC_STORE, JSON.stringify({ at: Date.now(), data: data })); } catch (e) {}
      })
      .catch(function () {
        secState.loading = false;
        /* 오프라인 — 이 기기에 저장해 둔 사본으로 연다 */
        try {
          var raw = localStorage.getItem(SEC_STORE);
          if (raw) { apply(JSON.parse(raw).data); return; }
        } catch (e) {}
        secState.failed = true;
      });
  }

  function secFind(num) {
    for (var i = 0; i < secState.list.length; i++) {
      if (secState.list[i].num === String(num)) return secState.list[i];
    }
    return null;
  }

  /** 문제 객체(또는 틀린 문제 카드)의 studySection — "12.3" · "12.3, 12.4" · ["12.3"] */
  function secExplicit(qid) {
    var raw = null;
    try {
      var q = aiQuestion(qid);
      if (q && q.studySection) raw = q.studySection;
    } catch (e) {}
    if (!raw) {
      try {
        if (typeof window.fxAIWrongItem === "function") {
          var w = window.fxAIWrongItem(qid);
          if (w && w.studySection) raw = w.studySection;
        }
      } catch (e) {}
    }
    if (!raw) return [];
    var arr = Array.isArray(raw) ? raw : String(raw).split(/[,;·/|]/);
    var nums = [];
    for (var i = 0; i < arr.length; i++) {
      var n = String(arr[i] == null ? "" : arr[i]).replace(/^\s*제?\s*/, "").replace(/\s*절\s*$/, "").trim();
      if (n && nums.indexOf(n) < 0) nums.push(n);
    }
    return nums;
  }

  function secHitIn(text, words) {
    var out = [];
    for (var i = 0; i < words.length; i++) {
      var w = String(words[i] || "");
      if (w.length < 2 || out.indexOf(w) > -1) continue;
      if (text.indexOf(w) > -1) out.push(w);
    }
    return out;
  }

  /** 문제 ref 의 복습 표시 '(11-30 오전 ::6 · …)' → 원 회차 날짜(YYYY-MM-DD) */
  function secSourceRound(ref, qid) {
    var m = String(ref || "").match(/\((?:(\d{4})-)?(\d{2})-(\d{2})[^)]*?::/);
    if (!m) return "";
    var y = m[1] || (String(qid || "").match(/^(\d{4})-/) || [])[1] || "";
    return y ? y + "-" + m[2] + "-" + m[3] : "";
  }

  function secTopicHit(text, topic) {
    for (var i = 0; i < topic.length; i++) {
      var t = String(topic[i] || "");
      if (t.length >= 2 && text.indexOf(t) > -1) return true;
    }
    return false;
  }

  /** 매칭에 쓰는 글 — ref + 지문 + 보기 + 해설 */
  function secTextOf(qid) {
    var data = null;
    try { data = aiBuild(qid); } catch (e) { data = null; }
    if (!data) return "";
    var ref = "";
    try {
      var qq = aiQuestion(qid);
      if (qq && qq.ref) ref = String(qq.ref);
      else if (data.ref) ref = String(data.ref);
    } catch (e) {}
    return [ref, data.question || "", (data.choices || []).join(" "), data.explain_text || ""].join(" ");
  }

  /** 명시 매핑(studySection) 또는 키워드 대조로 절을 고른다. 못 고르면 null. */
  function secMatch(qid, textIn) {
    if (!secState.ready) return null;

    /* ① 명시 매핑 — 문제에 적힌 절 번호가 이 교안 목록에 있으면 그것이 정답이다 */
    var nums = secExplicit(qid);
    for (var i = 0; i < nums.length; i++) {
      var hit = secFind(nums[i]);
      if (hit) { secCache[qid] = hit; return hit; }
    }
    if (Object.prototype.hasOwnProperty.call(secCache, qid) && secCache[qid]) return secCache[qid];

    /* ② 키워드 대조 — 문제 지문·ref·보기·해설(해설은 채점 뒤에 붙으므로 길이로 다시 본다) */
    var text = (typeof textIn === "string") ? textIn : secTextOf(qid);
    var ck = qid + "#" + text.length;
    if (Object.prototype.hasOwnProperty.call(secCache, ck)) return secCache[ck];
    if (!text || text.length < 8) { secCache[ck] = null; return null; }

    var ref = "";
    try {
      var qq2 = aiQuestion(qid);
      if (qq2 && qq2.ref) ref = String(qq2.ref);
      else {
        var d2 = null;
        try { d2 = aiBuild(qid); } catch (e) { d2 = null; }
        if (d2 && d2.ref) ref = String(d2.ref);
      }
    } catch (e) {}

    var best = null, bestScore = 0;
    /* 복습 문항이 교안이 없는 회차에서 왔으면 더 확실한 근거(높은 점수)를 요구한다 —
       11-30 건축 용어 문항이 12-02 방화구획 절에 붙던 식의 오매칭을 막는다. */
    var src = secSourceRound(ref, qid);
    var minScore = (src && !secState.rounds[src]) ? SEC_STRICT_SCORE : SEC_MIN_SCORE;
    for (var k = 0; k < secState.list.length; k++) {
      var s = secState.list[k];
      /* 주제 게이트 — 이 회차의 주제어와 하나도 닿지 않으면 그 회차 절은 후보가 아니다 */
      if (s.topic && s.topic.length && !secTopicHit(text, s.topic)) continue;

      var heads = secHitIn(text, s.head || []);
      var codes = secHitIn(text.replace(/\s+/g, ""), s.codes || []);
      var bolds = secHitIn(text, s.bold || []);
      /* 제목 핵심어·기준 코드가 걸리거나, 굵게 짚은 열쇠말이 둘 이상 걸려야 한다 */
      if (!heads.length && !codes.length && bolds.length < 2) continue;

      var seen = {};
      var j, hits = 0;
      for (j = 0; j < heads.length; j++) if (!seen[heads[j]]) { seen[heads[j]] = 1; hits++; }
      for (j = 0; j < codes.length; j++) if (!seen[codes[j]]) { seen[codes[j]] = 1; hits++; }
      for (j = 0; j < bolds.length; j++) if (!seen[bolds[j]]) { seen[bolds[j]] = 1; hits++; }
      var kws = [];
      for (j = 0; j < (s.keywords || []).length; j++) {
        var kw = String(s.keywords[j] || "");
        if (kw.length < 2 || seen[kw]) continue;
        if (text.indexOf(kw) > -1) { seen[kw] = 1; kws.push(kw); hits++; }
      }
      if (hits < SEC_MIN_HITS) continue;

      var score = heads.length * 8 + codes.length * 10 + bolds.length * 5 + kws.length * 2;
      for (j = 0; j < kws.length; j++) if (kws[j].length >= 4) score += 1;
      if (score >= minScore && score > bestScore) { bestScore = score; best = s; }
    }
    secCache[ck] = best;
    return best;
  }

  function todayKey() {
    try {
      var v = new Intl.DateTimeFormat("en-CA", {
        timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit"
      }).format(new Date());
      if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return v;
    } catch (e) {}
    return "";
  }

  /** 슬롯마다 [📚 …] 칩을 한 번만 만든다(매칭 실패면 만들지 않는다). */
  function secPaintSlots() {
    var slots = document.querySelectorAll(".ai-explain-slot[data-ai-q]");
    if (!slots.length) return;
    if (!secState.ready && !secState.loading && !secState.failed) secLoad();
    if (!secState.ready) return;
    for (var i = 0; i < slots.length; i++) {
      var slot = slots[i];
      var qid = slot.getAttribute("data-ai-q") || "";
      if (!qid) continue;
      /* 해설이 나중에 붙으면 글 길이가 달라진다 — 그때는 다시 판정한다 */
      var text = secTextOf(qid);
      var stamp = qid + "#" + text.length;
      if (slot.getAttribute("data-sec-done") === stamp) continue;   // 이미 판정한 슬롯(80ms 마다 다시 돌지 않게)
      var row = slot.querySelector(".ai-btn-row");
      if (!row) continue;
      slot.setAttribute("data-sec-done", stamp);
      var existing = row.querySelector(".fx-sec-btn");
      var hit = secMatch(qid, text);
      if (!hit) { if (existing) existing.parentNode.removeChild(existing); continue; }
      if (existing) {
        if (existing.getAttribute("data-sec-num") !== hit.num) existing.setAttribute("data-sec-num", hit.num);
        var host = existing.parentNode;
        if (host && host.classList && host.classList.contains("fx-sec-links")) {
          var marks = host.querySelectorAll("[data-fx5-unit-link]");
          for (var m = 0; m < marks.length; m++) host.removeChild(marks[m]);
          secPaintUnitLinks(host, hit);
        }
        continue;
      }
      var box = document.createElement("span");
      box.className = "fx-sec-links";
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fx-sec-btn";
      btn.setAttribute("data-fx-sec-open", hit.num);
      btn.setAttribute("data-sec-num", hit.num);
      btn.setAttribute("aria-haspopup", "dialog");
      btn.title = "교안 " + hit.num + " · " + hit.title + " 을 팝업으로 봅니다";
      btn.innerHTML = '<span aria-hidden="true">📚</span><span class="fx-sec-label">해당 절 보기</span><span class="fx-sec-num">' + escapeHtml(hit.num) + '</span>';
      box.appendChild(btn);
      secPaintUnitLinks(box, hit);
      row.appendChild(box);
    }
  }

  /* ── 5차(2026-12-09) · 단원 메타(data/study-units.json) ──────────────
     schema "fire-quiz/study-units@1":
       units["s134"] = {
         "num":"13.4", "round":"2026-12-09",
         "essay": { "define":"…", "criteria":["…"], "maintain":["…"] },
         "numbers": [ { "a":"600 ㎡", "b":"500 ㎡", "note":"한 구역 vs 두 층 합계" } ],
         "calc": [ { "label":"…", "formula":"…", "subst":"…", "check":"…" } ],
         "revised": "2026-03-01",
         "links": { "sim":"#adt3", "essay":"essay.html?unit=13.4" }
       }
     없으면 아무것도 바꾸지 않는다(교안·문제는 그대로). */
  var FX5_UNITS_URL = "data/study-units.json?v=1";
  var FX5_UNITS_STORE = "fx5_study_units_v1";
  var fx5Units = { map: {}, ready: false, loading: false };

  function fx5UnitsLoad() {
    if (fx5Units.ready || fx5Units.loading) return;
    fx5Units.loading = true;
    function apply(d) {
      var u = (d && d.units) || {};
      fx5Units.map = (u && typeof u === "object") ? u : {};
      fx5Units.ready = true;
      fx5Units.loading = false;
      try { secPaintSlots(); } catch (e) {}
      try { secRefreshUnitLinks(); } catch (e) {}
    }
    try {
      var raw = localStorage.getItem(FX5_UNITS_STORE);
      if (raw) apply(JSON.parse(raw));
    } catch (e) {}
    if (typeof fetch !== "function") { fx5Units.loading = false; return; }
    fetch(FX5_UNITS_URL, { cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (d) {
        apply(d);
        try { localStorage.setItem(FX5_UNITS_STORE, JSON.stringify(d)); } catch (e) {}
      })
      .catch(function () { fx5Units.loading = false; });
  }

  function fx5UnitOf(hit) {
    if (!hit) return null;
    var byId = fx5Units.map[hit.id];
    if (byId) return byId;
    var byNum = fx5Units.map["num:" + hit.num] || fx5Units.map[hit.num];
    return byNum || null;
  }

  /* 이미 그려 둔 [📚 해당 절] 칩 옆에 시뮬·서술형 링크를 다시 붙인다.
     (단원 메타가 칩보다 늦게 도착하는 경우 — 첫 화면에서 흔하다) */
  function secRefreshUnitLinks() {
    if (!fx5Units.ready) return;
    var boxes = document.querySelectorAll(".fx-sec-links");
    for (var i = 0; i < boxes.length; i++) {
      var box = boxes[i];
      var btn = box.querySelector(".fx-sec-btn[data-sec-num]");
      if (!btn) continue;
      var hit = secFind(btn.getAttribute("data-sec-num"));
      if (!hit) continue;
      var old = box.querySelectorAll("[data-fx5-unit-link]");
      for (var j = 0; j < old.length; j++) box.removeChild(old[j]);
      secPaintUnitLinks(box, hit);
    }
  }

  function secPaintUnitLinks(box, hit) {
    if (!box || !hit) return;
    fx5UnitsLoad();
    var u = fx5UnitOf(hit);
    if (!u || !u.links) return;
    var sim = u.links.sim;
    var essay = u.links.essay;
    if (sim) {
      var a = document.createElement("a");
      a.className = "fx-sec-btn fx-sec-btn--sim";
      a.setAttribute("data-fx5-unit-link", "sim");
      var sid = String(sim).replace(/^#/, "");
      a.href = "study.html?sim=" + encodeURIComponent(sid) + "#" + sid;
      a.title = "이 절과 짝인 시뮬레이터를 교안에서 엽니다";
      a.innerHTML = '<span aria-hidden="true">🎛</span><span class="fx-sec-label">시뮬</span>';
      box.appendChild(a);
    }
    if (essay) {
      var b = document.createElement("a");
      b.className = "fx-sec-btn fx-sec-btn--essay";
      b.setAttribute("data-fx5-unit-link", "essay");
      b.href = essay;
      b.title = "이 절의 서술형 답안 골격으로 이동";
      b.innerHTML = '<span aria-hidden="true">✍️</span><span class="fx-sec-label">서술형</span>';
      box.appendChild(b);
    }
  }

  function escapeHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function secModal() {
    if (secState.el) return secState.el;
    var wrap = document.createElement("div");
    wrap.className = "fx-sec-modal";
    wrap.setAttribute("data-fx-sec-modal", "");
    wrap.setAttribute("role", "dialog");
    wrap.setAttribute("aria-modal", "true");
    wrap.setAttribute("aria-labelledby", "fxSecTitle");
    wrap.hidden = true;
    wrap.innerHTML =
      '<div class="fx-sec-mask" data-fx-sec-close></div>' +
      '<div class="fx-sec-box" role="document">' +
        '<div class="fx-sec-head">' +
          '<div class="fx-sec-head-t">' +
            '<span class="fx-sec-kicker" data-fx-sec-kicker>📚 오늘의 공부</span>' +
            '<h3 id="fxSecTitle" data-fx-sec-title>—</h3>' +
          '</div>' +
          '<button type="button" class="fx-sec-x" data-fx-sec-close aria-label="닫기">✕</button>' +
        '</div>' +
        '<div class="fx-sec-body" data-fx-sec-body></div>' +
        '<div class="fx-sec-foot">' +
          '<span class="fx-sec-note">교안 본문에서 발췌했습니다 · 표·그림의 전체 맥락은 교안에서 보세요</span>' +
          '<a class="fx-sec-go" data-fx-sec-go href="study.html" target="_blank" rel="noopener">교안에서 전체 보기 →</a>' +
        '</div>' +
      '</div>';
    document.body.appendChild(wrap);
    secState.el = wrap;
    return wrap;
  }

  function secOpen(num, opener) {
    var s = secFind(num);
    if (!s) return;
    var el = secModal();
    secState.cur = s;
    secState.opener = opener || null;
    var kick = el.querySelector("[data-fx-sec-kicker]");
    var title = el.querySelector("[data-fx-sec-title]");
    var body = el.querySelector("[data-fx-sec-body]");
    var go = el.querySelector("[data-fx-sec-go]");
    if (kick) kick.textContent = "📚 오늘의 공부 · " + s.num + " · " + (s.round || "");
    if (title) title.textContent = s.title;
    if (body) body.innerHTML = s.html || '<p class="fx-sec-empty">이 절의 본문을 찾지 못했습니다.</p>';
    if (go) go.href = "study.html" + (s.id ? "#" + s.id : "");
    el.hidden = false;
    document.documentElement.classList.add("fx-sec-lock");
    var box = el.querySelector(".fx-sec-box");
    if (box) {
      box.scrollTop = 0;
      try { box.focus({ preventScroll: true }); } catch (e) {}
    }
  }

  function secClose() {
    if (!secState.el) return;
    secState.el.hidden = true;
    document.documentElement.classList.remove("fx-sec-lock");
    var op = secState.opener;
    secState.opener = null;
    if (op && op.focus) { try { op.focus({ preventScroll: true }); } catch (e) {} }
  }

  function initStudySections() {
    // Quizzes lazily load this corpus when chips are rendered.
    if (document.querySelector("[data-fx-sec-open]")) secLoad();
    if (document.body && !document.body.__fxSecBound) {
      document.body.__fxSecBound = true;
      document.addEventListener("click", function (ev) {
        var t = ev.target;
        if (!t || !t.closest) return;
        var open = t.closest("[data-fx-sec-open]");
        if (open) {
          ev.preventDefault();
          secOpen(open.getAttribute("data-fx-sec-open"), open);
          return;
        }
        if (t.closest("[data-fx-sec-close]")) { ev.preventDefault(); secClose(); }
      });
      document.addEventListener("keydown", function (ev) {
        if (ev.key === "Escape" && secState.el && !secState.el.hidden) { ev.preventDefault(); secClose(); }
      });
    }
    /* 문제 카드가 새로 그려질 때마다 칩을 다시 채운다 —
       이미 body 를 보고 있는 AI 해설 MutationObserver 가 aiPaintSlots() 를 부르고,
       그 끝에서 secPaintSlots() 가 함께 돈다(관찰자를 하나 더 만들지 않는다). */
  }

  /* ── 🎮 시뮬레이터 탭 (2026-12-15) ─────────────────────────────────────
     sim.html(시뮬레이터 허브)을 어느 화면에서든 열 수 있게, 페이지 HTML 을
     고치지 않고 여기서 한 번만 끼워 넣는다 — 새로 만드는 페이지에도 자동으로 붙는다.
     · 자리는 예습 웹툰 다음·구분선 앞 → 페이지 탭으로 서고 보조 도구로 밀리지 않는다.
     · 폰(600px 미만)에서는 다섯 탭 뒤 ⋯ 안으로 들어간다(initNavMore 가 처리).
     · sim.html 자신은 HTML 에 이미 이 탭이 있으므로 건너뛴다(중복 방지). */
  function initSimNav() {
    var navs = document.querySelectorAll(".pagenav");
    for (var i = 0; i < navs.length; i++) {
      var nav = navs[i];
      if (nav.querySelector('a.nav-badge[href$="sim.html"]')) continue;
      var a = document.createElement("a");
      a.className = "nav-badge";
      a.href = "sim.html";
      a.title = "시뮬레이터 모아보기 — 교안 속·단독 시뮬레이터를 한 화면에";
      a.textContent = "🎮 시뮬레이터";
      var sep = nav.querySelector(".nav-sep");
      if (sep && sep.parentNode === nav) nav.insertBefore(a, sep);
      else nav.appendChild(a);
    }
  }

  function initAIHub() {
    if (!document.querySelector("[data-fx-aihub-open]")) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fx-aihub-btn";
      btn.setAttribute("data-fx-aihub-open", "");
      btn.setAttribute("aria-label", "AI 해설 모음 열기");
      btn.setAttribute("aria-haspopup", "dialog");
      btn.title = "AI 해설 모음 — 요청·완료된 심화 해설을 한눈에";
      btn.innerHTML = '<span aria-hidden="true">💡</span><span class="fx-aihub-label">AI 해설 모음</span>';
      var calc = document.querySelector("[data-fx-calc-open]");
      var nav = document.querySelector(".pagenav");
      var toggle = document.querySelector("[data-theme-toggle]");
      if (calc && calc.parentNode) {
        calc.insertAdjacentElement("afterend", btn);
        if (!nav) btn.classList.add("fx-aihub-btn--head");
      } else if (nav) {
        var timer2 = nav.querySelector("[data-fx-st]");
        if (timer2 && timer2.parentNode === nav) nav.insertBefore(btn, timer2);
        else nav.appendChild(btn);
      } else if (toggle && toggle.parentNode) {
        btn.classList.add("fx-aihub-btn--head");
        toggle.parentNode.insertBefore(btn, toggle);
      } else {
        return;
      }
    }

    if (aiUi.hubBound) return;
    aiUi.hubBound = true;
    document.addEventListener("click", function (ev) {
      var t = ev.target;
      if (!t || !t.closest) return;
      if (t.closest("[data-ai-hub-only-done]")) {
        ev.preventDefault();
        aiHub.onlyDone = !aiHub.onlyDone;
        aiHubRender();
        return;
      }
      if (t.closest("[data-fx-aihub-open]")) { ev.preventDefault(); aiHubOpen(); return; }
      if (t.closest("[data-ai-hub-close]")) { ev.preventDefault(); aiHubClose(); return; }
      var item = t.closest("[data-ai-row-id]");
      if (item) {
        ev.preventDefault();
        var row = aiHubFindRow(item.getAttribute("data-ai-row-id"));
        if (!row) return;
        if (!aiResultOf(row)) { aiToast("아직 답변 본문이 없어요. 완료되면 여기서 열립니다."); return; }
        aiModalBuild(row, item);
      }
    });
  }

  /* ── 라이트박스(전체화면 크게보기) ─────────────────────────── */
  function aiLbBtn(attrs, label) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "fx-ai-lb-btn";
    for (var k in attrs) { if (Object.prototype.hasOwnProperty.call(attrs, k)) b.setAttribute(k, attrs[k]); }
    b.textContent = label;
    return b;
  }

  function aiLightboxOpen(node, kind, name, opener, file) {
    if (!node) return;
    aiLightboxClose(true);
    aiLb.kind = kind;
    aiLb.node = node;
    aiLb.name = name || "도표";
    aiLb.file = file || name || "AI해설_도표";
    aiLb.opener = opener || null;
    aiLb.min = 1;
    aiLb.scale = 1;

    var el = document.createElement("div");
    el.className = "fx-ai-lb";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-modal", "true");
    el.setAttribute("aria-label", "도표 크게보기");

    var bar = document.createElement("div");
    bar.className = "fx-ai-lb-bar";
    var nm = document.createElement("span");
    nm.className = "fx-ai-lb-name";
    nm.textContent = aiLb.name;
    var zo = aiLbBtn({ "data-lb-zoom": "-1", "aria-label": "축소" }, "−");
    var pct = document.createElement("span");
    pct.className = "fx-ai-lb-pct";
    pct.textContent = "100%";
    var zi = aiLbBtn({ "data-lb-zoom": "1", "aria-label": "확대" }, "＋");
    bar.appendChild(nm);
    bar.appendChild(zo);
    bar.appendChild(pct);
    bar.appendChild(zi);
    if (kind === "svg") bar.appendChild(aiLbBtn({ "data-lb-png": "", "aria-label": "PNG로 저장" }, "🖼 PNG"));
    bar.appendChild(aiLbBtn({ "data-lb-dl": "", "aria-label": "원본 저장" }, "💾"));
    var cl = aiLbBtn({ "data-lb-close": "", "aria-label": "닫기" }, "✕");
    bar.appendChild(cl);

    var body = document.createElement("div");
    body.className = "fx-ai-lb-body";
    var sizer = document.createElement("div");
    sizer.className = "fx-ai-lb-sizer";
    var inner = document.createElement("div");
    inner.className = "fx-ai-lb-inner";
    if (kind === "table") inner.classList.add("is-table");

    var content;
    if (kind === "img") {
      content = new Image();
      content.src = node.currentSrc || node.getAttribute("src") || "";
      content.alt = node.getAttribute("alt") || aiLb.name;
    } else {
      content = node.cloneNode(true);
      if (kind === "table") {
        content.removeAttribute("class");
        content.classList.add("fx-ai-tbl");
      }
      if (kind === "svg") {
        content.removeAttribute("style");
        content.removeAttribute("width");
        content.removeAttribute("height");
      }
    }
    inner.appendChild(content);
    sizer.appendChild(inner);
    body.appendChild(sizer);
    el.appendChild(bar);
    el.appendChild(body);
    document.body.appendChild(el);

    aiLb.el = el;
    aiLb.inner = inner;
    aiLb.sizer = sizer;
    aiLb.body = body;
    aiLb.pct = pct;
    aiLockBody(true);

    if (kind === "img") {
      if (content.complete && content.naturalWidth) aiLbFit();
      else content.addEventListener("load", aiLbFit, { once: true });
      content.addEventListener("error", function () { aiToast("이미지를 불러오지 못했어요."); }, { once: true });
    } else {
      aiLbFit();
    }
    try { cl.focus({ preventScroll: true }); } catch (e) {}
  }

  function aiLbFit() {
    if (!aiLb.el || !aiLb.inner) return;
    var body = aiLb.body;
    var inner = aiLb.inner;
    var avail = Math.max(220, body.clientWidth - 14);
    inner.style.transform = "none";
    inner.style.height = "auto";
    if (aiLb.kind === "img") {
      var im = inner.querySelector("img");
      var nw = im.naturalWidth || 900;
      var nh = im.naturalHeight || 600;
      var w = Math.min(avail, nw);
      im.style.width = w + "px";
      im.style.height = "auto";
      inner.style.width = w + "px";
    } else if (aiLb.kind === "svg") {
      var sv = inner.querySelector("svg");
      var vb = String(sv.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
      var natW = (vb.length === 4 && vb[2]) ? vb[2] : 0;
      var baseSvg = Math.max(avail, Math.min(natW || avail, 1400));
      if (natW && natW <= avail * 1.4) baseSvg = avail;   /* 태블릿은 처음에 전체가 보이게 맞춤 */
      sv.style.width = baseSvg + "px";
      sv.style.height = "auto";
      sv.style.maxWidth = "none";
      inner.style.width = baseSvg + "px";
      aiLb.min = Math.max(0.4, Math.min(1, Math.round((avail / baseSvg) * 100) / 100));
    } else {
      var tb = inner.querySelector("table");
      if (tb) tb.style.width = avail + "px";
      inner.style.width = avail + "px";
    }
    var r = inner.getBoundingClientRect();
    aiLb.baseW = Math.max(80, Math.round(r.width));
    aiLb.baseH = Math.max(60, Math.round(r.height));
    inner.style.width = aiLb.baseW + "px";
    inner.style.height = aiLb.baseH + "px";
    aiLbApplyZoom(aiLb.scale || 1);
  }

  function aiLbApplyZoom(s) {
    if (!aiLb.el) return;
    var lo = aiLb.min || 1;
    var z = Math.max(lo, Math.min(4, s));
    aiLb.scale = z;
    aiLb.inner.style.transformOrigin = "0 0";
    aiLb.inner.style.transform = "scale(" + z + ")";
    aiLb.sizer.style.width = Math.round(aiLb.baseW * z) + "px";
    aiLb.sizer.style.height = Math.round(aiLb.baseH * z) + "px";
    if (aiLb.pct) aiLb.pct.textContent = Math.round(z * 100) + "%";
  }

  function aiLightboxClose(keepFocus) {
    if (!aiLb.el) return;
    var opener = aiLb.opener;
    if (aiLb.el.parentNode) aiLb.el.parentNode.removeChild(aiLb.el);
    aiLb.el = null;
    aiLb.inner = null;
    aiLb.sizer = null;
    aiLb.node = null;
    aiLb.opener = null;
    if (!aiModal.el && !aiHub.el) aiLockBody(false);
    if (!keepFocus && opener && opener.focus) {
      try { opener.focus({ preventScroll: true }); } catch (e) { try { opener.focus(); } catch (e2) {} }
    }
  }

  function aiToast(msg) {
    var old = document.querySelector(".fx-ai-toast");
    if (old && old.parentNode) old.parentNode.removeChild(old);
    var el = document.createElement("div");
    el.className = "fx-ai-toast";
    el.setAttribute("role", "status");
    el.textContent = msg;
    document.body.appendChild(el);
    window.setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 3200);
  }

  /* ── 저장 ─────────────────────────────────────────────────── */
  function aiSlug(s) {
    return String(s || "").replace(/[\\/:*?"<>|]+/g, "").replace(/\s+/g, "_").replace(/_+/g, "_").slice(0, 70) || "AI해설_도표";
  }

  function aiExtOf(url) {
    var m = String(url || "").split("?")[0].split("#")[0].match(/\.(png|jpe?g|gif|webp|svg|avif|bmp)$/i);
    return m ? m[1].toLowerCase().replace("jpeg", "jpg") : "";
  }

  function aiSaveBlob(blob, name) {
    try {
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = name;
      a.rel = "noopener";
      a.style.display = "none";
      document.body.appendChild(a);
      a.click();
      window.setTimeout(function () {
        try { URL.revokeObjectURL(url); } catch (e) {}
        if (a.parentNode) a.parentNode.removeChild(a);
      }, 1500);
      return true;
    } catch (e) {
      aiToast("저장하지 못했어요. 이미지를 길게 눌러 저장해 주세요.");
      return false;
    }
  }

  function aiDownloadImg(img, name) {
    var url = img.currentSrc || img.getAttribute("src") || "";
    if (!url) { aiToast("이미지 주소를 찾지 못했어요."); return; }
    var same = false;
    try { same = new URL(url, location.href).origin === location.origin; } catch (e) { same = false; }
    if (same) {
      var a = document.createElement("a");
      a.href = url;
      a.download = aiSlug(name) + "." + (aiExtOf(url) || "png");
      a.rel = "noopener";
      a.style.display = "none";
      document.body.appendChild(a);
      a.click();
      window.setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 800);
      aiToast("이미지를 저장했어요.");
      return;
    }
    window.fetch(url, { mode: "cors", cache: "no-store" })
      .then(function (r) { if (!r || !r.ok) throw new Error(String(r ? r.status : 0)); return r.blob(); })
      .then(function (b) {
        var type = String(b.type || "");
        var ext = /svg/.test(type) ? "svg" : /jpe?g/.test(type) ? "jpg" : /webp/.test(type) ? "webp" : /png/.test(type) ? "png" : (aiExtOf(url) || "png");
        if (aiSaveBlob(b, aiSlug(name) + "." + ext)) aiToast("이미지를 저장했어요.");
      })
      .catch(function () {
        try { window.open(url, "_blank", "noopener"); } catch (e) {}
        aiToast("새 창에서 이미지를 길게 눌러 저장해 주세요.");
      });
  }

  /** SVG 를 원본 크기(width/height = viewBox)로 직렬화한다. */
  function aiSvgString(svg) {
    var c = svg.cloneNode(true);
    if (!c.getAttribute("xmlns")) c.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    var vb = String(c.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
    var r = svg.getBoundingClientRect();
    var w = (vb.length === 4 && vb[2]) ? vb[2] : (Math.round(r.width) || 800);
    var h = (vb.length === 4 && vb[3]) ? vb[3] : (Math.round(r.height) || 600);
    if (!c.getAttribute("width")) c.setAttribute("width", String(w));
    if (!c.getAttribute("height")) c.setAttribute("height", String(h));
    return { text: new XMLSerializer().serializeToString(c), w: w, h: h };
  }

  function aiDownloadSvg(svg, name) {
    try {
      var out = aiSvgString(svg);
      if (aiSaveBlob(new Blob([out.text], { type: "image/svg+xml;charset=utf-8" }), aiSlug(name) + ".svg")) {
        aiToast("도표를 SVG 원본으로 저장했어요.");
      }
    } catch (e) { aiToast("SVG 도표를 저장하지 못했어요."); }
  }

  /** SVG → PNG(2배) — 갤탭·폰 갤러리에서 바로 보이게. */
  function aiDownloadSvgPng(svg, name) {
    try {
      var out = aiSvgString(svg);
      var url = URL.createObjectURL(new Blob([out.text], { type: "image/svg+xml;charset=utf-8" }));
      var im = new Image();
      im.onload = function () {
        try {
          var scale = 2;
          var cv = document.createElement("canvas");
          cv.width = Math.round(out.w * scale);
          cv.height = Math.round(out.h * scale);
          var ctx = cv.getContext("2d");
          ctx.fillStyle = "#FFFFFF";
          ctx.fillRect(0, 0, cv.width, cv.height);
          ctx.drawImage(im, 0, 0, cv.width, cv.height);
          URL.revokeObjectURL(url);
          if (cv.toBlob) {
            cv.toBlob(function (b) {
              if (b && aiSaveBlob(b, aiSlug(name) + "_2x.png")) aiToast("도표를 PNG(2배)로 저장했어요.");
              else if (!b) aiToast("PNG 로 바꾸지 못했어요. [💾]로 SVG 를 받아 주세요.");
            }, "image/png");
          } else {
            aiToast("이 브라우저는 PNG 변환을 지원하지 않아요. [💾]로 SVG 를 받아 주세요.");
          }
        } catch (e) {
          try { URL.revokeObjectURL(url); } catch (e2) {}
          aiToast("PNG 로 바꾸지 못했어요. [💾]로 SVG 를 받아 주세요.");
        }
      };
      im.onerror = function () {
        try { URL.revokeObjectURL(url); } catch (e) {}
        aiToast("PNG 로 바꾸지 못했어요. [💾]로 SVG 를 받아 주세요.");
      };
      im.src = url;
    } catch (e) { aiToast("PNG 로 저장하지 못했어요. [💾]로 SVG 를 받아 주세요."); }
  }

  function aiDownloadCsv(table, name) {
    try {
      var rows = table.querySelectorAll("tr");
      var lines = [];
      for (var i = 0; i < rows.length; i++) {
        var cells = rows[i].querySelectorAll("th,td");
        var line = [];
        for (var j = 0; j < cells.length; j++) {
          var t = String(cells[j].textContent || "").replace(/\s+/g, " ").trim().replace(/"/g, '""');
          line.push('"' + t + '"');
        }
        lines.push(line.join(","));
      }
      var blob = new Blob(["\ufeff" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
      if (aiSaveBlob(blob, aiSlug(name) + ".csv")) aiToast("비교표를 CSV 로 저장했어요.");
    } catch (e) { aiToast("표를 저장하지 못했어요."); }
  }

  function aiDownload(kind, node, name) {
    if (!node) return;
    if (kind === "table") aiDownloadCsv(node, name);
    else if (kind === "svg") aiDownloadSvg(node, name);
    else aiDownloadImg(node, name);
  }

  /* ── 초기화 ────────────────────────────────────────────────── */
  function initAIExplain() {
    aiAnsCacheLoad();
    aiPaintSlots();
    if (!aiUi.bound) {
      aiUi.bound = true;

      document.addEventListener("click", function (ev) {
        var t = ev.target;
        if (!t || !t.closest) return;

        if (t.closest("[data-lb-close]")) { ev.preventDefault(); aiLightboxClose(); return; }
        var lz = t.closest("[data-lb-zoom]");
        if (lz) {
          ev.preventDefault();
          aiLbApplyZoom((aiLb.scale || 1) + Number(lz.getAttribute("data-lb-zoom")) * 0.5);
          return;
        }
        if (t.closest("[data-lb-png]")) {
          ev.preventDefault();
          if (aiLb.node) aiDownloadSvgPng(aiLb.node, aiLb.file);
          return;
        }
        if (t.closest("[data-lb-dl]")) {
          ev.preventDefault();
          if (aiLb.node) aiDownload(aiLb.kind, aiLb.node, aiLb.file);
          return;
        }
        if (t.closest("[data-ai-close]")) { ev.preventDefault(); aiModalClose(); return; }
        var z = t.closest("[data-ai-zoom]");
        if (z) {
          ev.preventDefault();
          var figZ = z.closest(".fx-ai-fig");
          if (figZ && figZ.__aiNode) {
            var kindZ = figZ.getAttribute("data-ai-kind") || "img";
            aiLightboxOpen(figZ.__aiNode, kindZ, aiFigLabel(figZ, kindZ, figZ.__aiSeed), z, aiFigName(figZ, kindZ, figZ.__aiSeed));
          }
          return;
        }
        var d = t.closest("[data-ai-dl]");
        if (d) {
          ev.preventDefault();
          var figD = d.closest(".fx-ai-fig");
          if (figD && figD.__aiNode) {
            var kindD = figD.getAttribute("data-ai-kind") || "img";
            aiDownload(kindD, figD.__aiNode, aiFigName(figD, kindD, figD.__aiSeed));
          }
          return;
        }
        var viewBtn = t.closest(".ai-view-btn[data-ai-view='1']");
        if (viewBtn) {
          ev.preventDefault();
          if (navigator.onLine === false || !!(window.FQOffline && window.FQOffline.state && !window.FQOffline.state().online)) {
            if (window.FQOffline && window.FQOffline.toast) {
              window.FQOffline.toast("AI 답변은 인터넷에 연결한 뒤 볼 수 있어요", 3200);
            }
            return;
          }
          aiModalOpen(viewBtn);
          return;
        }
        var sendBtn = t.closest("[data-ai-note-send]");
        if (sendBtn) {
          ev.preventDefault();
          var sSlot = sendBtn.closest(".ai-explain-slot");
          var sReq = sSlot ? sSlot.querySelector(".ai-req-btn") : null;
          var sInp = sSlot ? sSlot.querySelector("[data-ai-note-input]") : null;
          if (sReq) aiRequest(sReq, sInp ? sInp.value : "");
          return;
        }
        if (t.closest("[data-ai-note-cancel]")) {
          ev.preventDefault();
          aiNoteOpen(t.closest(".ai-explain-slot"), false);
          return;
        }
        var reqBtn = t.closest(".ai-req-btn");
        if (reqBtn) {
          ev.preventDefault();
          if (reqBtn.disabled) return;
          // 바로 보내지 않고 '헷갈리는 부분' 칸을 먼저 연다 — 비워 두고 [요청 보내기]만 눌러도 된다.
          aiNoteOpen(reqBtn.closest(".ai-explain-slot"), true);
          return;
        }
        var img = t.closest(".fx-ai-body img");
        if (img) {
          ev.preventDefault();
          var figI = img.closest(".fx-ai-fig");
          aiLightboxOpen(img, "img", figI ? aiFigLabel(figI, "img", figI.__aiSeed) : "도표", img, figI ? aiFigName(figI, "img", figI.__aiSeed) : "");
        }
      });

      /* 두 번 누르면 2배 — 폰에서 확대/원래대로 */
      document.addEventListener("dblclick", function (ev) {
        var t = ev.target;
        if (!aiLb.el || !t || !t.closest) return;
        if (!t.closest(".fx-ai-lb-body")) return;
        aiLbApplyZoom(aiLb.scale > 1 ? 1 : 2);
      });

      document.addEventListener("keydown", function (ev) {
        var inNote = ev.target && ev.target.closest ? ev.target.closest("[data-ai-note-input]") : null;
        if (inNote && (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey))) {
          ev.preventDefault();
          var kSlot = inNote.closest(".ai-explain-slot");
          var kReq = kSlot ? kSlot.querySelector(".ai-req-btn") : null;
          if (kReq && !kReq.disabled) aiRequest(kReq, inNote.value);
          return;
        }
        if (inNote && ev.key === "Escape") {
          ev.preventDefault();
          aiNoteOpen(inNote.closest(".ai-explain-slot"), false);
          var kBtn = inNote.closest(".ai-explain-slot");
          var kThrow = kBtn ? kBtn.querySelector(".ai-req-btn") : null;
          if (kThrow) { try { kThrow.focus({ preventScroll: true }); } catch (e) {} }
          return;
        }
        if (ev.key === "Escape") {
          if (aiLb.el) { ev.preventDefault(); aiLightboxClose(); return; }
          if (aiModal.el) { ev.preventDefault(); aiModalClose(); return; }
          if (aiHub.el) { ev.preventDefault(); aiHubClose(); return; }
        }
        if (ev.key !== "Tab") return;
        var root = null;
        if (aiLb.el) root = aiLb.el;
        else if (aiModal.el) root = aiModal.el.querySelector(".fx-ai-panel");
        else if (aiHub.el) root = aiHub.el.querySelector(".fx-ai-panel");
        if (!root) return;
        var f = [].slice.call(root.querySelectorAll('a[href],button:not([disabled]),[tabindex]:not([tabindex="-1"]),input,select,textarea'));
        if (!f.length) return;
        var first = f[0];
        var last = f[f.length - 1];
        if (!root.contains(document.activeElement)) { ev.preventDefault(); first.focus(); return; }
        if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
        else if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
      });

      window.addEventListener("resize", function () {
        if (aiLb.el) { aiLb.scale = 1; aiLbFit(); }
      });

      if (window.MutationObserver && document.body) {
        var queued = false;
        var mo = new MutationObserver(function () {
          if (queued) return;
          queued = true;
          window.setTimeout(function () { queued = false; aiPaintSlots(); }, 80);
        });
        mo.observe(document.body, { childList: true, subtree: true });
      }
    }

    aiAnswersFetch();
  }

  /* ============================================================
     ⚠️ 오류 신고 (Phase 4)
     ------------------------------------------------------------
     · 문제 카드마다 작은 [⚠️ 오류 신고] 를 카드 끝에 붙인다(디자인 불변).
     · 교안·라디오·웹툰·홈은 페이지에 둔 버튼(data-fx-report-page)을 쓴다.
     · 사유·메모를 받아 quiz_sync `yooninsu1_error_reports_v1` 에 저장한다.
       fingerprint(page|round|문항|사유) 로 같은 신고가 두 번 쌓이지 않는다.
     · 오프라인이면 이 기기에 큐로 쌓아 두고 연결되면 자동으로 보낸다.
     ============================================================ */
  var ER_REST = AI_REST;
  var ER_SYNC = "yooninsu1_error_reports_v1";
  var ER_STORE = "fx_error_reports_v1";
  var ER_REASONS = ["정답이 틀림", "해설이 틀림", "지문·보기가 이상함", "근거·조문이 다름", "오탈자·표기", "기타"];
  var erUi = { bound: false, el: null, ctx: null, opener: null, busy: false, mo: false };

  function erLocal() {
    try {
      var o = JSON.parse(localStorage.getItem(ER_STORE) || "{}");
      if (!o || typeof o !== "object") o = {};
      if (!o.sent || typeof o.sent !== "object") o.sent = {};
      if (!Array.isArray(o.queue)) o.queue = [];
      return o;
    } catch (e) { return { sent: {}, queue: [] }; }
  }
  function erLocalSave(o) {
    try { localStorage.setItem(ER_STORE, JSON.stringify(o)); } catch (e) {}
  }
  function erNorm(s) { return String(s == null ? "" : s).replace(/\s+/g, " ").trim(); }
  function erBase(ctx) {
    return [ctx.page || "", erNorm(ctx.round), String(ctx.q_num == null ? "" : ctx.q_num), ctx.label || ""].join("|");
  }
  function erFp(ctx, reason) {
    var s = erBase(ctx) + "|" + reason;
    var h = 0x811c9dc5;
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = (h * 0x01000193) >>> 0; }
    return "er_" + ("00000000" + h.toString(16)).slice(-8);
  }
  function erNewId() {
    return "err_" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  }

  /** 카드 하나의 신고 문맥 — .ai-explain-slot[data-ai-q] 를 기준으로 잡는다. */
  function erCtxOfCard(card) {
    var slot = card.querySelector("[data-ai-q]");
    if (!slot) return null;
    var key = String(slot.getAttribute("data-ai-q") || "");
    var round = aiRound(), qid = key;
    if (key.indexOf("::") > -1) { round = key.split("::")[0]; qid = key.split("::")[1]; }
    if (!qid) return null;
    var pEl = card.querySelector(".q-text, .prompt, .essay-topic");
    var rEl = card.querySelector(".q-ref");
    return {
      page: aiPage(), round: erNorm(round), q_num: qid,
      label: /^Q/i.test(qid) ? qid : "Q" + qid,
      prompt: erNorm(pEl ? pEl.textContent : "").slice(0, 300),
      ref: erNorm(rEl ? rEl.textContent : "").slice(0, 120),
      kind: "question"
    };
  }

  function erMark(ctx, on) {
    var base = erBase(ctx);
    var list = document.querySelectorAll(".fxr-btn");
    for (var i = 0; i < list.length; i++) {
      var b = list[i];
      if (!b.__fxrCtx) b.__fxrCtx = erBtnCtx(b);
      var c = b.__fxrCtx;
      if (!c || erBase(c) !== base) continue;
      b.classList.toggle("is-done", !!on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.innerHTML = on ? "✅ 신고 접수" : "⚠️ 오류 신고";
      b.title = on ? "이미 접수된 신고가 있어요" : "이 문항의 오류를 알려 주세요";
    }
  }

  function erPaintFromLocal() {
    var st = erLocal(), base;
    for (base in st.sent) {
      if (!Object.prototype.hasOwnProperty.call(st.sent, base)) continue;
      var list = document.querySelectorAll(".fxr-btn");
      for (var i = 0; i < list.length; i++) {
        var b = list[i];
        if (!b.__fxrCtx) b.__fxrCtx = erBtnCtx(b);
        if (b.__fxrCtx && erBase(b.__fxrCtx) === base) erMark(b.__fxrCtx, true);
      }
    }
  }

  /** 카드마다 신고 버튼 한 줄 — 카드 맨 끝, 작고 수수하게. */
  function erInjectCards() {
    var cards = document.querySelectorAll(".card, article.card");
    for (var i = 0; i < cards.length; i++) {
      var card = cards[i];
      if (card.querySelector(".fxr-row")) continue;
      if (!card.querySelector("[data-ai-q]")) continue;
      var ctx = erCtxOfCard(card);
      if (!ctx) continue;
      var row = document.createElement("div");
      row.className = "fxr-row";
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fxr-btn";
      btn.innerHTML = "⚠️ 오류 신고";
      btn.title = "이 문항의 오류를 알려 주세요";
      btn.setAttribute("aria-pressed", "false");
      btn.__fxrCtx = ctx;
      row.appendChild(btn);
      card.appendChild(row);
      var st = erLocal();
      if (st.sent[erBase(ctx)]) erMark(ctx, true);
    }
  }

  function erBtnCtx(btn) {
    if (btn.__fxrCtx) return btn.__fxrCtx;
    if (btn.hasAttribute("data-fx-report-page")) {
      return {
        page: btn.getAttribute("data-fx-report-page") || aiPage(),
        round: erNorm(btn.getAttribute("data-fx-report-round") || aiRound()),
        q_num: btn.getAttribute("data-fx-report-q") || "",
        label: btn.getAttribute("data-fx-report-label") || "페이지",
        prompt: erNorm(btn.getAttribute("data-fx-report-context") || "").slice(0, 300),
        ref: "", kind: "page"
      };
    }
    return null;
  }

  function erEl(tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text != null) el.textContent = text;
    return el;
  }

  function erClose() {
    if (!erUi.el) return;
    var el = erUi.el;
    erUi.el = null;
    erUi.ctx = null;
    if (el.parentNode) el.parentNode.removeChild(el);
    document.removeEventListener("keydown", erKeys, true);
    try { document.body.style.overflow = ""; } catch (e) {}
    if (erUi.opener && erUi.opener.focus) erUi.opener.focus();
    erUi.opener = null;
  }

  function erKeys(ev) {
    if (!erUi.el) return;
    if (ev.key === "Escape") { ev.preventDefault(); erClose(); }
    if (ev.key === "Tab") {
      var f = erUi.el.querySelectorAll("button, textarea, input");
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
      else if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
    }
  }

  function erHint(msg, bad) {
    var h = erUi.el && erUi.el.querySelector(".fxr-hint");
    if (!h) return;
    h.textContent = msg;
    h.className = "fxr-hint" + (bad ? " is-bad" : "");
  }

  function erOpen(btn) {
    var ctx = erBtnCtx(btn);
    if (!ctx) return;
    btn.__fxrCtx = ctx;
    if (erUi.el) erClose();
    var st = erLocal();
    var fpBase = erBase(ctx);
    var already = !!st.sent[fpBase];

    var over = erEl("div", "fxr-overlay");
    var sheet = erEl("div", "fxr-sheet");
    sheet.setAttribute("role", "dialog");
    sheet.setAttribute("aria-modal", "true");
    sheet.setAttribute("aria-labelledby", "fxrTitle");

    var head = erEl("div", "fxr-head");
    head.appendChild(erEl("b", "fxr-title", "⚠️ 오류 신고"));
    head.querySelector(".fxr-title").id = "fxrTitle";
    var x = erEl("button", "fxr-x", "✕");
    x.type = "button";
    x.setAttribute("aria-label", "닫기");
    head.appendChild(x);
    sheet.appendChild(head);

    var meta = erEl("div", "fxr-ctx");
    var line1 = erEl("span", "fxr-where", [ctx.page, ctx.round, ctx.label].filter(Boolean).join(" · "));
    meta.appendChild(line1);
    if (ctx.prompt) meta.appendChild(erEl("span", "fxr-quote", ctx.prompt));
    sheet.appendChild(meta);

    if (already) {
      sheet.appendChild(erEl("p", "fxr-hint is-bad", "이미 접수된 신고가 있어요. 처리 결과는 홈 화면의 정정 기록에 반영됩니다."));
      var onlyClose = erEl("div", "fxr-actions");
      var c0 = erEl("button", "fxr-cancel", "닫기");
      c0.type = "button";
      c0.addEventListener("click", erClose);
      onlyClose.appendChild(c0);
      sheet.appendChild(onlyClose);
    } else {
      sheet.appendChild(erEl("div", "fxr-label", "어떤 점이 잘못됐나요?"));
      var reasons = erEl("div", "fxr-reasons");
      reasons.setAttribute("role", "radiogroup");
      reasons.setAttribute("aria-label", "오류 사유");
      ER_REASONS.forEach(function (txt, i) {
        var lab = erEl("label", "fxr-reason");
        var inp = document.createElement("input");
        inp.type = "radio";
        inp.name = "fxr-reason";
        inp.value = txt;
        if (i === 0) inp.checked = true;
        lab.appendChild(inp);
        lab.appendChild(erEl("span", "", txt));
        reasons.appendChild(lab);
      });
      sheet.appendChild(reasons);

      var memo = document.createElement("textarea");
      memo.className = "fxr-memo";
      memo.maxLength = 500;
      memo.rows = 3;
      memo.placeholder = "어떤 점이 잘못됐는지 적어 주세요 (선택, 500자)";
      sheet.appendChild(memo);

      sheet.appendChild(erEl("p", "fxr-hint", "보내면 신고 목록에 쌓이고, 원문과 대조해 확인한 뒤 정정됩니다."));
      var acts = erEl("div", "fxr-actions");
      var cancel = erEl("button", "fxr-cancel", "취소");
      cancel.type = "button";
      var send = erEl("button", "fxr-send", "신고 보내기");
      send.type = "button";
      acts.appendChild(cancel);
      acts.appendChild(send);
      sheet.appendChild(acts);

      cancel.addEventListener("click", erClose);
      send.addEventListener("click", function () {
        var picked = sheet.querySelector('input[name="fxr-reason"]:checked');
        if (!picked) { erHint("사유를 골라 주세요.", true); return; }
        erSubmit(ctx, picked.value, memo.value, send);
      });
    }
    x.addEventListener("click", erClose);
    over.addEventListener("click", function (ev) { if (ev.target === over) erClose(); });
    over.appendChild(sheet);
    document.body.appendChild(over);
    erUi.el = over;
    erUi.ctx = ctx;
    erUi.opener = btn;
    document.addEventListener("keydown", erKeys, true);
    try { document.body.style.overflow = "hidden"; } catch (e) {}
    var focusEl = sheet.querySelector("textarea, button");
    if (focusEl) window.setTimeout(function () { try { focusEl.focus(); } catch (e) {} }, 30);
  }

  function erReportOf(ctx, reason, memo) {
    return {
      id: erNewId(), fp: erFp(ctx, reason),
      page: ctx.page, round: ctx.round, q_num: ctx.q_num, label: ctx.label,
      kind: ctx.kind, prompt: ctx.prompt, ref: ctx.ref,
      reason: reason, memo: String(memo || "").trim().slice(0, 500),
      at: new Date().toISOString(), status: "open", source: "web"
    };
  }

  function erPayloadList(payload) {
    if (Array.isArray(payload)) return payload;
    if (payload && typeof payload === "object" && Array.isArray(payload.reports)) return payload.reports;
    return [];
  }

  function erPost(row) {
    if (!ER_REST) return Promise.reject(new Error("no-rest"));
    var url = ER_REST + "?sync_key=eq." + encodeURIComponent(ER_SYNC) + "&select=sync_key,payload";
    var ctrl = window.AbortController ? new AbortController() : null;
    var watchdog = window.setTimeout(function () { try { ctrl && ctrl.abort(); } catch (e) {} }, 12000);
    return window.fetch(url, { headers: aiHeaders(), cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (res) {
        if (!res || !res.ok) throw new Error("GET " + (res ? res.status : 0));
        return res.json();
      })
      .then(function (rows) {
        var payload = (Array.isArray(rows) && rows[0] && rows[0].payload) || {};
        var list = erPayloadList(payload).slice(0);
        var dup = list.some(function (r) {
          var s = String(r && r.status || "").toLowerCase();
          return r && r.fp === row.fp && ["resolved", "rejected", "wontfix", "fixed", "duplicate"].indexOf(s) < 0;
        });
        if (dup) return { dup: true };
        list.push(row);
        var next = (payload && typeof payload === "object" && !Array.isArray(payload)) ? payload : {};
        next.reports = list;
        next.updatedAt = new Date().toISOString();
        var h = aiHeaders();
        h["Prefer"] = "resolution=merge-duplicates,return=minimal";
        return window.fetch(ER_REST + "?on_conflict=sync_key", {
          method: "POST",
          headers: h,
          body: JSON.stringify([{ sync_key: ER_SYNC, payload: next }]),
          signal: ctrl ? ctrl.signal : undefined
        }).then(function (r) {
          if (!r || !r.ok) throw new Error("POST " + (r ? r.status : 0));
          return { dup: false };
        });
      })
      .then(function (out) { window.clearTimeout(watchdog); return out; })
      .catch(function (e) { window.clearTimeout(watchdog); throw e; });
  }

  function erMarkSent(ctx) {
    var st = erLocal();
    st.sent[erBase(ctx)] = { at: new Date().toISOString() };
    erLocalSave(st);
    erMark(ctx, true);
  }

  function erSubmit(ctx, reason, memo, btn) {
    if (erUi.busy) return;
    var row = erReportOf(ctx, reason, memo);
    var st = erLocal();
    if (st.sent[erBase(ctx)]) { erHint("이미 접수된 신고가 있어요.", true); return; }
    if (navigator.onLine === false) {
      st.queue.push(row);
      erLocalSave(st);
      erMarkSent(ctx);
      erHint("오프라인이라 이 기기에 저장했어요. 연결되면 자동으로 보냅니다.");
      erUi.busy = true;
      window.setTimeout(function () { erUi.busy = false; erClose(); aiToast("📥 오프라인 — 신고를 기기에 저장했어요. 연결되면 보냅니다."); }, 700);
      return;
    }
    erUi.busy = true;
    btn.disabled = true;
    btn.textContent = "⏳ 보내는 중…";
    erHint("보내는 중…");
    var sent;
    try { sent = erPost(row); }
    catch (e) { sent = Promise.reject(e); }
    sent.then(function (out) {
      erUi.busy = false;
      if (out && out.dup) {
        erMarkSent(ctx);
        erHint("이미 접수된 신고예요. 같은 사유로는 한 번만 쌓입니다.", true);
        aiToast("ℹ️ 이미 접수된 신고예요");
      } else {
        erMarkSent(ctx);
        erHint("접수됐어요. 확인 후 정정됩니다.");
        aiToast("✅ 오류 신고 접수 — 확인 후 정정할게요");
      }
      window.setTimeout(erClose, 800);
    }).catch(function () {
      erUi.busy = false;
      btn.disabled = false;
      btn.textContent = "신고 보내기";
      var s2 = erLocal();
      s2.queue.push(row);
      erLocalSave(s2);
      erHint("지금 보내지 못했어요. 기기에 저장했으니 연결되면 다시 보냅니다.", true);
      aiToast("⚠️ 신고를 보내지 못해 기기에 저장했어요");
    });
  }

  /** 오프라인 큐 비우기 — 온라인·페이지 열 때. */
  function erFlush() {
    var st = erLocal();
    if (!st.queue.length) return;
    var work = st.queue.slice(0);
    st.queue = [];
    erLocalSave(st);
    var i = 0;
    function next() {
      if (i >= work.length) return;
      var row = work[i++];
      var sent;
      try { sent = erPost(row); } catch (e) { sent = Promise.reject(e); }
      sent.then(function (out) {
        var s2 = erLocal();
        s2.sent[[row.page, erNorm(row.round), String(row.q_num), row.label || ""].join("|")] = { at: new Date().toISOString() };
        erLocalSave(s2);
        next();
      }).catch(function () {
        var s2 = erLocal();
        s2.queue.push(row);
        erLocalSave(s2);
      });
    }
    next();
  }

  /** 서버에 이미 접수된 신고를 버튼에 표시(읽기 전용, 한 번). */
  function erPaintFromServer() {
    if (!ER_REST) return;
    var url = ER_REST + "?sync_key=eq." + encodeURIComponent(ER_SYNC) + "&select=payload";
    var ctrl = window.AbortController ? new AbortController() : null;
    var watchdog = window.setTimeout(function () { try { ctrl && ctrl.abort(); } catch (e) {} }, 10000);
    window.fetch(url, { headers: aiHeaders(), cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { return r && r.ok ? r.json() : []; })
      .then(function (rows) {
        window.clearTimeout(watchdog);
        var payload = (Array.isArray(rows) && rows[0] && rows[0].payload) || {};
        var st = erLocal();
        erPayloadList(payload).forEach(function (r) {
          var s = String(r && r.status || "").toLowerCase();
          if (!r || ["resolved", "rejected", "wontfix", "fixed", "duplicate"].indexOf(s) > -1) return;
          var base = [r.page || "", erNorm(r.round), String(r.q_num == null ? "" : r.q_num), r.label || ""].join("|");
          st.sent[base] = { at: r.at || "" };
        });
        erLocalSave(st);
        erPaintFromLocal();
      })
      .catch(function () { window.clearTimeout(watchdog); });
  }

  function initErrorReport() {
    if (erUi.bound) return;
    erUi.bound = true;
    document.addEventListener("click", function (ev) {
      var b = ev.target && ev.target.closest ? ev.target.closest(".fxr-btn, [data-fx-report-page]") : null;
      if (!b) return;
      ev.preventDefault();
      erOpen(b);
    });
    erInjectCards();
    if (window.MutationObserver && document.body) {
      var queued = false;
      var mo = new MutationObserver(function () {
        if (queued) return;
        queued = true;
        window.setTimeout(function () { queued = false; erInjectCards(); }, 120);
      });
      mo.observe(document.body, { childList: true, subtree: true });
      erUi.mo = mo;
    }
    erPaintFromLocal();
    window.addEventListener("online", function () { erFlush(); });
    window.setTimeout(function () { erFlush(); erPaintFromServer(); }, 1200);
  }

  /* ── 예습 웹툰 → 요일별 3컷 시안 보기 (모든 회차 공통) ──────
     회차 페이지를 새로 갈아 끼울 때 이 링크가 빠져도, 웹툰 뷰어 페이지
     (.wt-viewer)에 링크가 없으면 여기서 붙인다.
     2026-12-05: 학습 탭 줄(.pagenav)에 끼워 넣지 않고, 그 아래 보조 줄
     (.pagenav-sub — 보조 시안)에 넣는다. 페이지에 이미 있으면 그대로 둔다. */
  function initWebtoonPilotLink() {
    var PILOT = "webtoon-weekday-pilots.html";
    if (!document.querySelector(".wt-viewer")) return;
    var nav = document.querySelector(".pagenav");
    if (!nav) return;
    if (document.querySelector('a[href="' + PILOT + '"]')) return;
    var sub = document.querySelector(".pagenav-sub");
    if (!sub) {
      sub = document.createElement("div");
      sub.className = "pagenav-sub";
      sub.setAttribute("aria-label", "보조 시안");
      var lbl = document.createElement("span");
      lbl.className = "sub-lbl";
      lbl.textContent = "보조 시안";
      sub.appendChild(lbl);
      if (nav.parentNode) nav.insertAdjacentElement("afterend", sub);
      else return;
    }
    var a = document.createElement("a");
    a.href = PILOT;
    a.title = "요일별 3컷 작화·연출 비교 시안";
    a.textContent = "🎨 요일별 3컷 시안";
    sub.appendChild(a);
  }

  /* ── 📋 검수표 — 하단 제작·검수 이력 옆 공통 모달 ─────────────
     갱(radio) · 갱Star(study/index/pe/essay) · 부하(preview-private)가
     같은 모양으로 쓴다. 페이지가 넘기는 데이터는 셋 중 아무거나:
       ① window.FX_INSPECTION_REPORT = { title, updatedAt, summary, items[] }
       ② <script type="application/json" id="fx-inspection-data">{…}</script>
       ③ 아무것도 없으면 하단 제작·검수 이력 문장에서 자동으로 요약
     · 버튼은 [data-inspection-btn] 하나로 붙는다(자동 배치: #inspectionReportMount).
     · 표에는 '무엇을 확인했고 무엇을 고쳤는지'만 적는다 — 내부 프롬프트 이름,
       커밋 해시, 파일 경로·저장소 이름은 넣지 않는다(넣어도 그리기 전에 가린다). */
  var inspectUi = { el: null, opener: null, bound: false };

  function inspectScrub(v) {
    var s = String(v == null ? "" : v);
    if (!s) return "";
    s = s.replace(/`/g, "");
    s = s.replace(/https?:\/\/\S+/g, " ");
    s = s.replace(/(?:^|[\s(\[])(?:work|data|prompts?|site-changes|drafts|reviews|archives|audio|img|tools)\/[\w./%-]*/gi, " ");
    s = s.replace(/[\w./-]*prompts?\/\d+[\w./-]*/gi, " ");
    s = s.replace(/[\w./-]+\.(?:md|json|html?|js|css|py|ya?ml|txt|odt|mp3)\b/gi, " ");
    s = s.replace(/\b(?:fire-quiz|fire-study-private|fire-quiz-archive|insuyun0731|github)\b/gi, " ");
    s = s.replace(/\bhub_[0-9A-Za-z_]{4,}\b/g, " ");
    /* 커밋 해시(7~40자, 영문 a~f 포함) */
    s = s.replace(/\b(?=[0-9a-f]{7,40}\b)[0-9a-f]*[a-f][0-9a-f]*\b/gi, " ");
    s = s.replace(/[ \t]{2,}/g, " ").replace(/\s+([,.·:;])/g, "$1").trim();
    return s;
  }

  function inspectTone(status) {
    var s = String(status || "");
    if (/수정|보완|고침|정정|바로잡/.test(s)) return "is-fix";
    if (/보류|미해당|안내|제외|해당 없/.test(s)) return "is-hold";
    return "is-ok";
  }

  function inspectNorm(raw) {
    var d = raw && typeof raw === "object" ? raw : {};
    var title = inspectScrub(d.title) || "검수표";
    var when = inspectScrub(d.updatedAt || d.updated_at || d.date || "");
    var summary = inspectScrub(d.summary || d.note || "");
    var src = d.items || d.rows || d.sheet || [];
    var items = [];
    (Array.isArray(src) ? src : []).forEach(function (row) {
      if (!row) return;
      if (typeof row === "string") { items.push({ category: "확인", status: "확인", target: "", detail: inspectScrub(row) }); return; }
      var cat = inspectScrub(row.category || row.area || row.item || row.label || "확인");
      var status = inspectScrub(row.status || row.result || "확인");
      var target = inspectScrub(row.target || row.subject || "");
      var detail = inspectScrub(row.detail || row.note || row.desc || row.text || "");
      if (!cat && !status && !target && !detail) return;
      items.push({ category: cat, status: status, target: target, detail: detail, tone: inspectTone(status) });
    });
    return { title: title, updatedAt: when, summary: summary, items: items };
  }

  /* 하단 제작·검수 이력 문장 → 자동 요약(데이터가 없을 때) */
  function inspectFromPage() {
    var nodes = document.querySelectorAll("footer.quiz-credit, .quiz-credit, .foot-note");
    var line = "";
    for (var i = 0; i < nodes.length; i++) {
      var tx = String(nodes[i].textContent || "").replace(/\s+/g, " ").trim();
      if (/제작|검수|대본|게시/.test(tx)) { line = tx; break; }
    }
    var items = [];
    var re = /(제작|검수|대본 초안|대본 검수|최종 확인|최종 음원 검수[^:·]*|게시)\s*:\s*([^()·\n]{1,40}?)\s*\(([^)]{4,24})\)/g;
    var m;
    while ((m = re.exec(line))) {
      items.push({ category: m[1].replace(/\s+/g, " "), status: "확인", target: m[2].trim(), detail: m[3].trim() + " 완료" });
    }
    var title = String(document.title || "검수표").replace(/^[^0-9A-Za-z가-힣]+\s*/, "").trim();
    return {
      title: (title ? title + " · " : "") + "검수표",
      updatedAt: items.length ? items[items.length - 1].detail : "",
      summary: items.length
        ? "이 화면의 하단 제작·검수 이력을 그대로 옮긴 표입니다. 세부 검수 항목이 등록되면 항목별로 보여 줍니다."
        : "이 화면에 등록된 검수 기록이 아직 없습니다.",
      items: items
    };
  }

  function inspectResolve(btn) {
    var sel = btn && btn.getAttribute ? btn.getAttribute("data-inspection-src") : "";
    if (sel) {
      try { var node = document.querySelector(sel); if (node) return JSON.parse(node.textContent || "{}"); } catch (e) {}
    }
    if (window.FX_INSPECTION_REPORT) return window.FX_INSPECTION_REPORT;
    var tag = document.getElementById("fx-inspection-data");
    if (tag) {
      try { return JSON.parse(tag.textContent || "{}"); } catch (e) {}
    }
    return inspectFromPage();
  }

  function inspectClose(keepFocus) {
    if (!inspectUi.el) return;
    var opener = inspectUi.opener;
    if (inspectUi.el.parentNode) inspectUi.el.parentNode.removeChild(inspectUi.el);
    inspectUi.el = null;
    inspectUi.opener = null;
    try { document.documentElement.classList.remove("fx-inspect-lock"); } catch (e) {}
    if (!keepFocus) { try { opener && opener.focus && opener.focus({ preventScroll: true }); } catch (e) {} }
  }

  function inspectEl(tag, cls, text) {
    var d = document.createElement(tag);
    if (cls) d.className = cls;
    if (text != null) d.textContent = text;
    return d;
  }

  function openInspectionModal(raw, opener) {
    var data = inspectNorm(raw);
    inspectClose(true);

    var wrap = inspectEl("div", "fx-inspect-modal");
    wrap.setAttribute("role", "dialog");
    wrap.setAttribute("aria-modal", "true");
    wrap.setAttribute("aria-labelledby", "fxInspectTitle");

    var bd = inspectEl("div", "fx-inspect-backdrop");
    bd.setAttribute("data-fx-inspect-close", "");
    bd.setAttribute("aria-hidden", "true");

    var panel = inspectEl("div", "fx-inspect-panel");

    /* 머리 */
    var head = inspectEl("div", "fx-inspect-head");
    var headMain = inspectEl("div", "fx-inspect-head-main");
    headMain.appendChild(inspectEl("span", "fx-inspect-kicker", "제작·검수 기록"));
    var h2 = inspectEl("h2", "fx-inspect-title", data.title);
    h2.id = "fxInspectTitle";
    headMain.appendChild(h2);
    if (data.updatedAt) headMain.appendChild(inspectEl("div", "fx-inspect-when", "최종 확인 " + data.updatedAt));
    var x = inspectEl("button", "fx-inspect-x", "✕");
    x.type = "button";
    x.setAttribute("data-fx-inspect-close", "");
    x.setAttribute("aria-label", "검수표 닫기");
    x.title = "닫기 (Esc)";
    head.appendChild(headMain);
    head.appendChild(x);

    /* 본문 */
    var body = inspectEl("div", "fx-inspect-body");
    if (data.summary) body.appendChild(inspectEl("p", "fx-inspect-sum", data.summary));

    var fixCount = 0;
    data.items.forEach(function (it) { if (it.tone === "is-fix") fixCount++; });
    if (data.items.length) {
      var stats = inspectEl("div", "fx-inspect-stats");
      stats.appendChild(inspectEl("span", "fx-inspect-stat", "확인 항목 " + data.items.length));
      if (fixCount) stats.appendChild(inspectEl("span", "fx-inspect-stat is-fix", "고친 항목 " + fixCount));
      body.appendChild(stats);

      var table = inspectEl("table", "fx-inspect-table");
      var thead = document.createElement("thead");
      var htr = document.createElement("tr");
      ["검수 항목", "결과", "확인·수정한 내용"].forEach(function (t) {
        var th = document.createElement("th");
        th.textContent = t;
        htr.appendChild(th);
      });
      thead.appendChild(htr);
      table.appendChild(thead);
      var tbody = document.createElement("tbody");
      data.items.forEach(function (it) {
        var tr = document.createElement("tr");
        tr.className = it.tone || "is-ok";
        tr.appendChild(inspectEl("td", "fx-inspect-cat", it.category || "확인"));
        var tdS = document.createElement("td");
        tdS.appendChild(inspectEl("span", "fx-inspect-pill " + (it.tone || "is-ok"), it.status || "확인"));
        tr.appendChild(tdS);
        var tdD = document.createElement("td");
        if (it.target) tdD.appendChild(inspectEl("span", "fx-inspect-target", it.target));
        if (it.detail) tdD.appendChild(inspectEl("span", "fx-inspect-detail", it.detail));
        tr.appendChild(tdD);
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      body.appendChild(table);
    } else {
      body.appendChild(inspectEl("p", "fx-inspect-empty", "아직 등록된 검수 항목이 없습니다."));
    }
    body.appendChild(inspectEl("p", "fx-inspect-priv", "확인한 내용과 고친 내용만 적습니다. 내부 프롬프트·파일 경로·커밋 정보는 넣지 않습니다."));

    /* 발밑 */
    var foot = inspectEl("div", "fx-inspect-foot");
    foot.appendChild(inspectEl("span", null, "제작·검수 이력 기준"));
    foot.appendChild(inspectEl("span", null, "Esc · 바깥을 눌러 닫기"));

    panel.appendChild(head);
    panel.appendChild(body);
    panel.appendChild(foot);
    wrap.appendChild(bd);
    wrap.appendChild(panel);
    document.body.appendChild(wrap);

    inspectUi.el = wrap;
    inspectUi.opener = opener || null;
    try { document.documentElement.classList.add("fx-inspect-lock"); } catch (e) {}
    try { x.focus({ preventScroll: true }); } catch (e) { try { x.focus(); } catch (e2) {} }
  }

  function inspectMountButtons() {
    var mounts = document.querySelectorAll("#inspectionReportMount, [data-inspection-mount]");
    for (var i = 0; i < mounts.length; i++) {
      var m = mounts[i];
      if (m.querySelector("[data-inspection-btn]")) continue;
      var b = document.createElement("button");
      b.type = "button";
      b.className = "fx-inspect-btn";
      b.setAttribute("data-inspection-btn", "");
      b.setAttribute("aria-haspopup", "dialog");
      b.textContent = "📋 검수표 보기";
      /* 마운트가 자기 데이터를 지목하면(회차별 검수표) 버튼이 그대로 물려받는다.
         없으면 예전처럼 window.FX_INSPECTION_REPORT · #fx-inspection-data 순서로 찾는다. */
      var src = m.getAttribute("data-inspection-src");
      if (src) b.setAttribute("data-inspection-src", src);
      m.appendChild(b);
    }
  }

  function initInspection() {
    if (inspectUi.bound) return;
    inspectUi.bound = true;
    inspectMountButtons();
    document.addEventListener("click", function (ev) {
      var t = ev.target && ev.target.closest ? ev.target.closest("[data-fx-inspect-close], [data-inspection-btn]") : null;
      if (!t) return;
      if (t.hasAttribute("data-fx-inspect-close")) { ev.preventDefault(); inspectClose(); return; }
      ev.preventDefault();
      openInspectionModal(inspectResolve(t), t);
    });
    document.addEventListener("keydown", function (ev) {
      if (!inspectUi.el) return;
      if (ev.key === "Escape") { ev.preventDefault(); inspectClose(); return; }
      if (ev.key !== "Tab") return;
      var f = [].slice.call(inspectUi.el.querySelectorAll('button:not([disabled]),a[href],[tabindex]:not([tabindex="-1"])'));
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (!inspectUi.el.contains(document.activeElement)) { ev.preventDefault(); first.focus(); return; }
      if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
      else if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
    });
    /* 회차를 갈아 끼우거나 카드가 늦게 그려져도 버튼을 붙인다 */
    if (window.MutationObserver && document.body) {
      var queued = false;
      var mo = new MutationObserver(function () {
        if (queued) return;
        queued = true;
        window.setTimeout(function () { queued = false; inspectMountButtons(); }, 150);
      });
      mo.observe(document.body, { childList: true, subtree: true });
    }
  }

  /* ── 2026-12-08 · 3차 패치 공통 모듈 ────────────────────────────────
     ① 타이머 ↺ 는 미저장 시간만 (전체 초기화는 길게 눌러 안내)
     ② Screen Wake Lock — 타이머 재생 중 화면 자동 꺼짐 방지
     ③ 기기 간 타이머 이어달리기 — Supabase 1행(크레딧 0)
     ④ 핵심 수치 가리기 — 교안에서 수치·단위만 블러, 누르면 공개
     ⑤ 조문 뱃지 — 병기된 NFTC 조문·표 번호를 눌러 원문 팝업
     ================================================================ */

  /* ② 화면 켜 둠 — 타이머가 흐르는 동안만 */
  var stWake = { lock: null, want: false, bound: false };

  function stWakeSupported() {
    return !!(navigator.wakeLock && typeof navigator.wakeLock.request === "function");
  }

  function stWakeRelease() {
    stWake.want = false;
    var l = stWake.lock;
    stWake.lock = null;
    if (l && typeof l.release === "function") {
      try { l.release(); } catch (e) {}
    }
  }

  function stWakeAcquire() {
    if (!stWakeSupported()) return;
    stWake.want = true;
    if (stWake.lock) return;
    if (document.visibilityState !== "visible") return;   // 숨은 화면에서는 요청이 거절된다
    try {
      navigator.wakeLock.request("screen").then(function (lock) {
        if (!stWake.want) { try { lock.release(); } catch (e) {} return; }
        stWake.lock = lock;
        lock.addEventListener("release", function () {
          if (stWake.lock === lock) stWake.lock = null;
          // 브라우저가 임의로 놓았을 때(화면 회전·백그라운드) 돌아오면 다시 잡는다
          if (stWake.want && document.visibilityState === "visible") stWakeAcquire();
        });
      }).catch(function () {});
    } catch (e) {}
  }

  function stWakeSync(running) {
    if (running) stWakeAcquire();
    else stWakeRelease();
  }

  function stWakeBind() {
    if (stWake.bound) return;
    stWake.bound = true;
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState !== "visible") return;
      if (stWake.want) stWakeAcquire();
    });
  }

  /* ③ 기기 간 이어달리기 — 같은 Supabase quiz_sync 테이블의 별도 행
     (공부시간 트래커 행 yooninsu1_study_tracker_v1 은 건드리지 않는다) */
  var ST_META_SYNC = "yooninsu1_study_timer_v1";
  var stMeta = { lastPush: 0, pulling: false, applied: 0 };

  function stMetaHeaders() {
    return {
      "apikey": ST_ANON,
      "Authorization": "Bearer " + ST_ANON,
      "Content-Type": "application/json"
    };
  }

  function stPush() {
    var s = stRead();
    var payload = {
      running: !!s.running,
      startedAt: s.running ? s.startedAt : 0,
      accumulatedMs: Math.max(0, Math.round(s.accumulatedMs + (s.running ? Date.now() - s.startedAt : 0) - (s.running ? Date.now() - s.startedAt : 0))),
      /* 정지 상태에서는 accumulatedMs 가 곧 누적, 실행 중이면 accumulatedMs(직전 정지분)를 그대로 */
      sessionId: stMeta.sessionId || 0,
      updatedAt: Date.now(),
      device: stDeviceTag()
    };
    if (s.running) payload.accumulatedMs = Math.max(0, Math.round(s.accumulatedMs));
    stMeta.lastPush = payload.updatedAt;
    try {
      window.fetch(ST_REST + "?on_conflict=sync_key", {
        method: "POST",
        headers: (function () {
          var h = stMetaHeaders();
          h["Prefer"] = "resolution=merge-duplicates,return=minimal";
          return h;
        })(),
        body: JSON.stringify([{ sync_key: ST_META_SYNC, payload: payload }]),
        cache: "no-store",
        keepalive: true
      }).catch(function () {});
    } catch (e) {}
    // 기기 안에도 사본을 남겨 서버가 막혀도 다른 탭·앱 재실행에서 이어진다
    try { localStorage.setItem(ST_META_SYNC, JSON.stringify(payload)); } catch (e) {}
  }

  function stDeviceTag() {
    try {
      var ua = navigator.userAgent || "";
      if (/Android/i.test(ua)) return /Mobile/i.test(ua) ? "android-phone" : "android-tablet";
      if (/iPhone|iPad|iPod/i.test(ua)) return "ios";
      return "desktop";
    } catch (e) { return "unknown"; }
  }

  function stAdopt(remote) {
    if (!remote || typeof remote !== "object") return false;
    var upd = Number(remote.updatedAt) || 0;
    if (!upd || Date.now() - upd > 12 * 3600 * 1000) return false;   // 12시간 지난 상태는 되살리지 않는다
    var local = stRead();
    var localUpd = 0;
    try { localUpd = Number((JSON.parse(localStorage.getItem(ST_STORE) || "{}") || {}).updatedAt) || 0; } catch (e) {}
    if (upd <= localUpd) return false;
    var run = !!remote.running;
    var started = Number(remote.startedAt) || 0;
    if (run && (started <= 0 || started > Date.now() + 60000)) run = false;
    var acc = Math.max(0, Math.round(Number(remote.accumulatedMs) || 0));
    if (local.running && !run) acc = Math.max(acc, stElapsed(local));   // 이 기기가 더 많이 흘렸으면 그만큼 지킨다
    stMeta.sessionId = Number(remote.sessionId) || stMeta.sessionId || Date.now();
    stWrite({ running: run, startedAt: run ? started : 0, accumulatedMs: acc, updatedAt: upd });
    stMeta.applied = upd;
    stRender();
    stWakeSync(run);
    return true;
  }

  function stPull(silent) {
    if (stMeta.pulling) return;
    stMeta.pulling = true;
    var ctrl = null;
    try { if (typeof AbortController === "function") ctrl = new AbortController(); } catch (e) {}
    var t = window.setTimeout(function () { try { ctrl && ctrl.abort(); } catch (e) {} }, 6000);
    window.fetch(ST_REST + "?sync_key=eq." + encodeURIComponent(ST_META_SYNC) + "&select=payload", {
      headers: stMetaHeaders(),
      cache: "no-store",
      signal: ctrl ? ctrl.signal : undefined
    }).then(function (res) {
      window.clearTimeout(t);
      if (!res || !res.ok) throw new Error("HTTP " + (res ? res.status : 0));
      return res.json();
    }).then(function (rows) {
      var row = (Array.isArray(rows) && rows.length) ? rows[0] : null;
      var ok = stAdopt(row && row.payload);
      stMeta.pulling = false;
      if (ok && !silent) stNote("다른 기기 시간과 이어받음", 2200);
    }).catch(function () {
      window.clearTimeout(t);
      stMeta.pulling = false;
      try {
        var raw = localStorage.getItem(ST_META_SYNC);
        if (raw) stAdopt(JSON.parse(raw));
      } catch (e) {}
    });
  }

  /* ── ④ 핵심 수치 가리기 (암기 토글) ───────────────────────────── */
  var HIDE_KEY = "fx_hide_num";
  var hideUi = { on: false, bound: false, wrapped: [], cap: 3000 };

  var NUM_RE = /(\d+(?:[.,]\d+)?\s*(?:%|㎏\/㎥|㎏\/s|㎏\/분|㎏|㎥|㎡|㎫|℃|㎜|㎛|L\/㎏|mL|L|ℓ|m\/s|초|분|시간|미터|g|배|개|병|종|층|m)(?![가-힣]))/g;

  function hideToggled() {
    try { return localStorage.getItem(HIDE_KEY) === "on"; } catch (e) { return false; }
  }

  function hideEligible(node) {
    var p = node.parentNode;
    if (!p || p.nodeType !== 1) return false;
    if (p.closest("svg, script, style, button, input, select, textarea, .fx-kv, .fx-clause, .meta-row, .ch-toc, .sv, .fx-hide-skip")) return false;
    if (p.closest("[data-fx-st], .pagenav, .fxr-row, .fx-st")) return false;
    var v = node.nodeValue;
    if (!v || v.length < 2) return false;
    if (v.indexOf("\n") >= 0 && v.replace(/\s/g, "").length < 3) return false;
    return true;
  }

  function hideWrap(root) {
    if (!root || root.nodeType !== 1) return 0;
    var made = 0;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
    var nodes = [];
    var n;
    while ((n = walker.nextNode())) {
      if (nodes.length + made > hideUi.cap) break;
      if (hideEligible(n)) nodes.push(n);
    }
    nodes.forEach(function (node) {
      var txt = node.nodeValue;
      NUM_RE.lastIndex = 0;
      if (!NUM_RE.test(txt)) return;
      NUM_RE.lastIndex = 0;
      var frag = document.createDocumentFragment();
      var last = 0, m;
      while ((m = NUM_RE.exec(txt))) {
        if (m.index > last) frag.appendChild(document.createTextNode(txt.slice(last, m.index)));
        var sp = document.createElement("span");
        sp.className = "fx-kv";
        sp.setAttribute("role", "button");
        sp.setAttribute("tabindex", "0");
        sp.setAttribute("data-fx-kv", "");
        sp.setAttribute("aria-label", "가린 수치 — 눌러서 확인");
        sp.textContent = m[1];
        frag.appendChild(sp);
        made++;
        last = m.index + m[1].length;
      }
      if (!made) return;
      if (last < txt.length) frag.appendChild(document.createTextNode(txt.slice(last)));
      try {
        node.parentNode.replaceChild(frag, node);
        hideUi.wrapped.push(sp);
      } catch (e) {}
    });
    return made;
  }

  function hideTargets() {
    var out = [];
    var act = document.querySelectorAll(".round-panel:not([hidden]) article.card");
    if (act.length) { for (var i = 0; i < act.length; i++) out.push(act[i]); return out; }
    var arts = document.querySelectorAll("article.card, main .card");
    for (var j = 0; j < arts.length; j++) out.push(arts[j]);
    return out;
  }

  function hideApply(on) {
    hideUi.on = !!on;
    try { localStorage.setItem(HIDE_KEY, on ? "on" : "off"); } catch (e) {}
    document.documentElement.classList.toggle("fx-hide-num", !!on);
    if (on) {
      var ts = hideTargets();
      for (var i = 0; i < ts.length; i++) hideWrap(ts[i]);
    }
    var btns = document.querySelectorAll("[data-fx-hide-toggle]");
    for (var b = 0; b < btns.length; b++) {
      btns[b].setAttribute("aria-pressed", on ? "true" : "false");
      btns[b].classList.toggle("on", !!on);
      btns[b].innerHTML = on ? "🙈 수치 가리기 <b>ON</b>" : "🙈 수치 가리기 <b>OFF</b>";
    }
    var note = document.querySelector("[data-fx-hide-note]");
    if (note) note.hidden = !on;
    /* 2026-12-17 — 필기 패널의 [수치 가리기] 메뉴도 같은 상태를 칠한다 */
    try {
      document.dispatchEvent(new CustomEvent("fx:hidenum", { detail: { on: !!on } }));
    } catch (e) {}
  }

  function hideMount() {
    /* 교안(회차 패널이 있는 study.html)에서만 단다 — 문제·라우드·웹툰 화면에는 붙이지 않는다 */
    if (!document.querySelector(".round-panel")) return;
    var host = document.querySelector(".round-panel:not([hidden]) .sheet-head .meta-row, .round-panel:not([hidden]) .meta-row");
    if (!host || host.querySelector("[data-fx-hide-toggle]")) return;
    var b = document.createElement("button");
    b.type = "button";
    b.className = "fx-hide-btn";
    b.setAttribute("data-fx-hide-toggle", "");
    b.setAttribute("aria-pressed", "false");
    b.title = "법정 수치·단위를 가려 암기 모드로 봅니다. 가린 값을 누르면 하나씩 확인됩니다.";
    b.innerHTML = "🙈 수치 가리기 <b>OFF</b>";
    host.appendChild(b);
    var note = document.createElement("p");
    note.className = "fx-hide-note";
    note.setAttribute("data-fx-hide-note", "");
    note.hidden = true;
    note.textContent = "암기 모드 — 가린 수치를 눌러 하나씩 확인하세요. 다시 누르면 원래대로 돌아갑니다.";
    if (host.parentNode) host.parentNode.insertBefore(note, host.nextSibling);
  }

  function initHideNumbers() {
    hideMount();
    if (!hideUi.bound) {
      hideUi.bound = true;
      document.addEventListener("click", function (ev) {
        var t = ev.target;
        if (!t || !t.closest) return;
        if (t.closest("[data-fx-hide-toggle]")) {
          ev.preventDefault();
          hideApply(!hideUi.on);
          return;
        }
        var kv = t.closest("[data-fx-kv]");
        if (kv) {
          ev.preventDefault();
          kv.classList.add("is-shown");
          var n = kv.parentNode ? kv.parentNode.querySelectorAll("[data-fx-kv].is-shown") : [];
          return;
        }
      });
      document.addEventListener("keydown", function (ev) {
        if (ev.key !== "Enter" && ev.key !== " ") return;
        var t = ev.target;
        if (t && t.closest && t.closest("[data-fx-kv]")) { ev.preventDefault(); t.closest("[data-fx-kv]").classList.add("is-shown"); }
      });
    }
    if (hideToggled()) hideApply(true);
  }

  /* ── ⑤ 조문 뱃지 → 원문 팝업 ─────────────────────────────────── */
  /* ── ⑤ 조문 뱃지 → 원문 팝업 (2026-12-10 · 기준별 매칭으로 재작성) ──
     버그: 12-09 교안(NFTC 203)의 § 2.4.1 을 누르면 NFTC 108 의 2.4.1
     (수동식 기동장치)이 떴다. 데이터가 NFTC 108 한 기준뿐이었고 조회 키가
     조문 번호 하나뿐이라, 기준이 다른 같은 번호가 뒤섞였기 때문이다.
     지금은 data/nftc-clauses.json 이 기준별(standards[])로 나뉘어 있고,
       · 그 교안(회차)의 기준(NFTC 203 등)에 있는 조문만 뱃지로 만들고
       · 팝업도 그 기준의 조문만 연다.
     교안의 기준은 .round-panel 의 data-std, 없으면 패널 글에서 가장 많이
     나온 NFTC 번호를 쓴다. 어느 기준에도 없는 번호는 뱃지를 만들지 않는다. */
  var clauseUi = { data: null, loading: null, bound: false, ver: "20261210b" };

  function clauseKeyOf(raw) {
    if (!raw) return "";
    var s = String(raw).replace(/\s+/g, " ").replace(/[（）]/g, function (c) { return c === "（" ? "(" : ")"; }).trim();
    s = s.replace(/^표\s*/, "표 ");
    return s;
  }

  function clauseLoad() {
    if (clauseUi.data) return Promise.resolve(clauseUi.data);
    if (clauseUi.loading) return clauseUi.loading;
    var url = new URL("data/nftc-clauses.json?v=" + clauseUi.ver, document.baseURI).href;
    clauseUi.loading = window.fetch(url, { cache: "force-cache" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (j) { clauseUi.data = clauseIndex(j); persist(); return clauseUi.data; })
      .catch(function () {
        try {
          var raw = localStorage.getItem("fx_clause_cache_v2") || localStorage.getItem("fx_clause_cache_v1");
          if (raw) {
            var o = JSON.parse(raw);
            clauseUi.data = o && o.sets ? o : clauseIndex(o || {});
            return clauseUi.data;
          }
        } catch (e) {}
        return null;
      });
    return clauseUi.loading;

    function persist() {
      try { localStorage.setItem("fx_clause_cache_v2", JSON.stringify(clauseUi.data)); } catch (e) {}
    }
  }

  /* 파일(구·신 형식 모두) → { sets: {NFTC 203: {meta, map}}, flat: {key: [std…]} } */
  function clauseIndex(j) {
    var sets = {}, flat = {};
    function add(meta, clauses) {
      if (!meta || !meta.standard) return;
      var map = {};
      (clauses || []).forEach(function (c) {
        if (!c || !c.key) return;
        map[c.key] = c;
        (flat[c.key] = flat[c.key] || []).push(meta.standard);
      });
      sets[meta.standard] = { meta: meta, map: map };
    }
    if (j && Array.isArray(j.standards)) {
      j.standards.forEach(function (s) { add(s, s.clauses); });
    } else if (j && Array.isArray(j.clauses)) {
      add(j, j.clauses);                 /* 옛 형식 — 한 기준짜리 파일 */
    }
    return { sets: sets, flat: flat, version: j && j.version };
  }

  /* 이 교안(회차)의 기준 — data-std(고정) → 패널 글에서 나온 NFTC 번호 순서
     {std: 가장 많이 나온 기준, codes: 언급된 기준 전부(처음 나온 순서)}        */
  function clauseStdOf(el) {
    while (el && el.nodeType === 1) {
      if (el.classList && el.classList.contains("round-panel")) {
        var fixed = el.getAttribute("data-std");
        if (fixed) {
          var f = fixed.trim().toUpperCase();
          return { std: f, codes: [f] };
        }
        var memo = el.getAttribute("data-fx-std");
        if (memo) {
          try { var o = JSON.parse(memo); if (o && o.std !== undefined) return o; } catch (e) {}
        }
        var scope = el.querySelectorAll("article.card, .ch-sec");
        var txt = "";
        for (var i = 0; i < scope.length && txt.length < 9000; i++) txt += " " + (scope[i].textContent || "");
        if (!txt) txt = String(el.textContent || "").slice(0, 6000);
        var re = /NFTC\s*(\d{3}[A-Z]?)/g, m, count = {}, codes = [], best = "", n = 0;
        while ((m = re.exec(txt))) {
          var code = "NFTC " + m[1];
          if (codes.indexOf(code) < 0) codes.push(code);
          count[code] = (count[code] || 0) + 1;
          if (count[code] > n) { n = count[code]; best = code; }
        }
        var res = { std: best, codes: codes };
        try { el.setAttribute("data-fx-std", JSON.stringify(res)); } catch (e) {}
        return res;
      }
      el = el.parentNode;
    }
    return { std: "", codes: [] };
  }

  /* 조문 한 건 찾기 — 엉뚱한 기준의 조문은 절대 열지 않는다.
     ① 그 교안의 기준에 그 번호가 있으면 그것
     ② 교안이 함께 다루는 다른 기준(예: 106 교안의 107A 조문)에만 있으면 그것
     ③ 기준을 못 알아냈을 때만, 여러 기준 가운데 한 곳에만 있는 번호면 그것
     ④ 어디에도 없으면 뱃지를 만들지 않는다 —
        예전에는 무조건 NFTC 108 을 열어 ‘전혀 관련 없는 팝업’이 떴다.        */
  function clauseFind(d, key, std, codes) {
    if (!d || !key) return null;
    var i;
    if (std && d.sets[std] && d.sets[std].map[key]) {
      return { std: std, rec: d.sets[std].map[key], meta: d.sets[std].meta };
    }
    var owners = d.flat[key] || [];
    var inPanel = [];
    for (i = 0; i < (codes || []).length; i++) {
      if (owners.indexOf(codes[i]) > -1 && d.sets[codes[i]]) inPanel.push(codes[i]);
    }
    if (inPanel.length) {
      var pick = inPanel[0];
      return { std: pick, rec: d.sets[pick].map[key], meta: d.sets[pick].meta };
    }
    if (!std && owners.length === 1 && d.sets[owners[0]]) {
      return { std: owners[0], rec: d.sets[owners[0]].map[key], meta: d.sets[owners[0]].meta };
    }
    return null;
  }

  /* 텍스트 노드에서 (2.3.1) · 표 2.3.2.1.1 · 1.7.1.12~1.7.1.15 를 뱃지로 */
  function clauseWrap(root, d) {
    if (!root || root.nodeType !== 1 || !d) return 0;
    var info = clauseStdOf(root);
    var std = info.std, codes = info.codes;
    var made = 0;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
    var nodes = [], n;
    while ((n = walker.nextNode())) {
      var p = n.parentNode;
      if (!p || !p.nodeType) continue;
      if (p.closest("svg, script, style, button, a, textarea, .fx-clause, .fx-kv, .pagenav, .fx-tool")) continue;
      if (/[0-9]/.test(n.nodeValue)) nodes.push(n);
    }
    var RE = /(표\s?(?:\d+\.)+\d+)|[(（]\s*((?:\d+\.){2,}\d+(?:\s*[~∼\-]\s*(?:\d+\.){2,}\d+)?)\s*[)）]/g;
    nodes.forEach(function (node) {
      var txt = node.nodeValue;
      RE.lastIndex = 0;
      if (!RE.test(txt)) return;
      RE.lastIndex = 0;
      var frag = document.createDocumentFragment();
      var last = 0, m, hit = 0;
      while ((m = RE.exec(txt))) {
        var key = clauseKeyOf(m[1] || m[2] || "");
        var found = clauseFind(d, key, std, codes);
        if (!found) continue;
        if (m.index > last) frag.appendChild(document.createTextNode(txt.slice(last, m.index)));
        var b = document.createElement("button");
        b.type = "button";
        b.className = "fx-clause";
        b.setAttribute("data-clause", key);
        b.setAttribute("data-clause-std", found.std);
        b.title = found.rec.topic + " (" + found.std + ") — 원문 보기";
        b.innerHTML = '<span aria-hidden="true">§</span>' + (m[1] ? "표 " + m[1].replace(/^표\s?/, "") : key);
        frag.appendChild(b);
        hit++;
        last = m.index + m[0].length;
      }
      if (!hit) return;
      if (last < txt.length) frag.appendChild(document.createTextNode(txt.slice(last)));
      try { node.parentNode.replaceChild(frag, node); made += hit; } catch (e) {}
    });
    return made;
  }

  function clauseScan(root) {
    var targets = root ? [root] : [];
    if (!root) {
      var act = document.querySelectorAll(".round-panel:not([hidden]) article.card");
      for (var i = 0; i < act.length; i++) targets.push(act[i]);
    }
    if (!targets.length) return;
    clauseLoad().then(function (d) {
      if (!d || !d.sets) return;
      targets.forEach(function (t) {
        clauseWrap(t, d);
        weakMark(t);      /* 오답에 자주 나온 조문에 작은 점 (4차) */
      });
    });
  }

  function clauseClose() {
    var ov = document.querySelector("[data-fx-clause-modal]");
    if (ov) ov.remove();
    document.body.classList.remove("fx-clause-open");
  }

  function clauseEsc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function clauseOpen(key, std) {
    clauseLoad().then(function (d) {
      var found = clauseFind(d, key, std || "", std ? [std] : []);
      if (!found) return;
      var rec = found.rec, meta = found.meta || {};
      clauseClose();
      var ov = document.createElement("div");
      ov.className = "fx-clause-ov";
      ov.setAttribute("data-fx-clause-modal", "");
      ov.setAttribute("role", "dialog");
      ov.setAttribute("aria-modal", "true");
      ov.setAttribute("aria-label", "조문 원문 — " + (meta.standard || "") + " " + (rec.name || rec.topic || key));
      var body = String(rec.text || "").split("\n").map(function (line) {
        if (/^\|/.test(line)) {
          return '<span class="fx-clause-tr">' + clauseEsc(line.replace(/^\s*\|\s*/, "").replace(/\s*\|\s*$/, "")).replace(/\s*\|\s*/g, " │ ") + "</span>";
        }
        return '<span class="fx-clause-p">' + clauseEsc(line) + "</span>";
      }).join("");
      ov.innerHTML =
        '<div class="fx-clause-box" role="document">' +
          '<div class="fx-clause-hd">' +
            '<div><span class="fx-clause-std">' + clauseEsc(meta.standard || found.std || "") + "</span>" +
            "<b>" + clauseEsc(rec.topic || rec.name || "") + "</b></div>" +
            '<button type="button" class="fx-clause-x" data-clause-close aria-label="닫기">✕</button>' +
          "</div>" +
          '<div class="fx-clause-key">' + clauseEsc(rec.key) + (rec.name ? " · " + clauseEsc(rec.name) : "") + "</div>" +
          '<div class="fx-clause-body">' + body + "</div>" +
          (rec.point ? '<div class="fx-clause-point"><b>요점</b>' + clauseEsc(rec.point) + "</div>" : "") +
          '<div class="fx-clause-ft">' +
            "<span>" + clauseEsc(meta.edition || "") + "</span>" +
            (meta.source ? '<a href="' + clauseEsc(meta.source) + '" target="_blank" rel="noopener">' + clauseEsc(meta.sourceLabel || "국가법령정보센터 원문") + " ↗</a>" : "") +
          "</div>" +
        "</div>";
      document.body.appendChild(ov);
      document.body.classList.add("fx-clause-open");
      var x = ov.querySelector("[data-clause-close]");
      if (x) x.focus();
    });
  }

  function initClauseBadges() {
    if (!clauseUi.bound) {
      clauseUi.bound = true;
      document.addEventListener("click", function (ev) {
        var t = ev.target;
        if (!t || !t.closest) return;
        var cl = t.closest("[data-clause]");
        if (cl) {
          ev.preventDefault();
          clauseOpen(cl.getAttribute("data-clause"), cl.getAttribute("data-clause-std") || "");
          return;
        }
        if (t.closest("[data-clause-close]") || (t.classList && t.classList.contains("fx-clause-ov"))) {
          ev.preventDefault(); clauseClose();
        }
      });
      document.addEventListener("keydown", function (ev) {
        if (ev.key === "Escape") clauseClose();
      });
      // 회차를 갈아 끼우면 새 패널을 다시 훑는다
      try {
        var mo = new MutationObserver(function () {
          window.clearTimeout(clauseUi.t);
          clauseUi.t = window.setTimeout(function () { clauseScan(); }, 120);
        });
        document.querySelectorAll(".round-panel").forEach(function (p) {
          mo.observe(p, { attributes: true, attributeFilter: ["hidden"] });
        });
      } catch (e) {}
      window.__fxClauseScan = clauseScan;
    }
    clauseScan();
  }

  /* ── ⑥ 오답 약점 조문 자동 표시 (2026-12-08 4차) ────────────────
     화안기·기술사에서 틀린 문제(localStorage fire_quiz_wrong_v1)의 지문·해설에
     자주 등장하는 조문을 세어, 교안의 § 뱃지에 아주 작은 점으로 표시한다.
     기록이 없거나 깨졌으면 아무 점도 찍지 않고 교안은 그대로 읽힌다. */
  var WEAK_STORE = "fire_quiz_wrong_v1";
  var WEAK_MIN = 2;
  var weakUi = { counts: null, at: 0 };

  function weakKeysIn(text) {
    var out = [];
    if (!text) return out;
    var s = String(text);
    var re = /((?:\d+\.){2,}\d+)/g, m;
    while ((m = re.exec(s))) {
      if (out.indexOf(m[1]) < 0) out.push(m[1]);
    }
    return out;
  }

  function weakCounts() {
    var now = Date.now();
    if (weakUi.counts && now - weakUi.at < 30000) return weakUi.counts;
    var out = {};
    try {
      var list = JSON.parse(localStorage.getItem(WEAK_STORE) || "[]");
      if (!Array.isArray(list)) list = [];
      list.forEach(function (it) {
        if (!it || typeof it !== "object") return;
        /* 문항 하나가 같은 조문을 여러 번 인용해도 1회로 센다 */
        weakKeysIn([it.prompt, it.explain, it.ref].join(" ")).forEach(function (k) {
          out[k] = (out[k] || 0) + 1;
        });
      });
    } catch (e) { out = {}; }
    weakUi.counts = out;
    weakUi.at = now;
    return out;
  }

  function weakMark(root) {
    var host = root || document.querySelector(".round-panel:not([hidden])");
    if (!host || !host.querySelectorAll) return 0;
    var counts = weakCounts();
    var keys = Object.keys(counts);
    var btns = host.querySelectorAll("[data-clause]");
    if (!keys.length || !btns.length) return 0;
    var n = 0;
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      var c = counts[b.getAttribute("data-clause")] || 0;
      if (c < WEAK_MIN) continue;
      if (!b.querySelector(".fx-weak-dot")) {
        var dot = document.createElement("i");
        dot.className = "fx-weak-dot";
        dot.setAttribute("aria-hidden", "true");
        b.insertBefore(dot, b.firstChild);
      }
      if (!b.getAttribute("data-base-title")) b.setAttribute("data-base-title", b.title || "");
      b.setAttribute("data-weak", String(c));
      b.title = (b.getAttribute("data-base-title") || "") + " · 약점: 틀린 문제에서 " + c + "회";
      b.classList.add("is-weak");
      n++;
    }
    return n;
  }

  /* ── ⑦ ⚡ 30초 암기 플래시카드 (2026-12-08 4차) ─────────────────
     data/nftc-clauses.json + 지금 회차 교안의 점검 항목·요약으로 카드를 만든다.
     서버·크레딧을 쓰지 않고, 오답 기록이 없어도 그대로 열린다. */
  var fcUi = { cards: null, idx: 0, flip: false, bound: false, busy: false };

  function fcNorm(s) {
    return String(s == null ? "" : s).replace(/\s+/g, " ").trim();
  }

  function fcClauseCard(map, key, counts) {
    var rec = map[key];
    if (!rec) return null;
    var c = counts[key] || 0;
    var nm = fcNorm(rec.name || rec.topic || ("조문 " + key));
    var tp = fcNorm(rec.topic || "");
    return {
      tag: "조문 " + key,
      weak: c >= WEAK_MIN,
      weakN: c,
      q: nm,
      sub: tp && tp !== nm ? tp : "원문을 떠올려 보세요.",
      a: fcNorm(rec.text || "조문 원문을 불러오지 못했습니다."),
      p: rec.point ? fcNorm(rec.point) : ""
    };
  }

  /* 암기 카드는 그 교안의 기준 조문으로만 만든다(기준이 다르면 카드도 다르다) */
  function fcMapFor(d, host) {
    if (!d || !d.sets) return {};
    var info = clauseStdOf(host);
    var std = info.std;
    var set = (std && d.sets[std]) ? d.sets[std] : (d.sets["NFTC 108"] || null);
    return set ? set.map : {};
  }

  function fcBuild(panel) {
    var host = panel || document.querySelector(".round-panel:not([hidden])") || document.body;
    return clauseLoad().then(function (d) {
      var map = fcMapFor(d, host);
      var counts = weakCounts();
      var cards = [], seenKey = {}, seenQ = {};

      /* ① 지금 교안에 실제로 걸린 조문 — 본문 순서대로 */
      var badges = host.querySelectorAll("[data-clause]");
      for (var i = 0; i < badges.length; i++) {
        var k = badges[i].getAttribute("data-clause");
        if (!k || seenKey[k]) continue;
        seenKey[k] = 1;
        var c0 = fcClauseCard(map, k, counts);
        if (c0) cards.push(c0);
      }

      /* ② 교안 점검 항목·요약 — 앞면 항목명, 뒷면 설명 */
      var items = host.querySelectorAll(".checks > li, .ch-sum p");
      for (var j = 0; j < items.length; j++) {
        var li = items[j];
        var headEl = li.querySelector("b, strong");
        var head = headEl ? fcNorm(headEl.textContent) : "";
        var all = fcNorm(li.textContent);
        if (!head || all.length < 20 || seenQ[head]) continue;
        var body = all.indexOf(head) === 0 ? all.slice(head.length).trim() : all;
        if (body.length < 12) continue;
        seenQ[head] = 1;
        cards.push({
          tag: "교안", weak: false, weakN: 0,
          q: head, sub: "이 항목의 내용을 떠올려 보세요.", a: body, p: ""
        });
      }

      /* ③ 교안에 없는 조문도 몇 장 — 카드가 너무 적을 때만 (전체 30장 상한) */
      if (cards.length < 16) {
        Object.keys(map).forEach(function (key) {
          if (cards.length >= 30 || seenKey[key]) return;
          seenKey[key] = 1;
          var c = fcClauseCard(map, key, counts);
          if (c) cards.push(c);
        });
      }
      /* 약점 조문을 앞에 — 30초에 다 못 넘겨도 틀린 데를 먼저 본다 */
      cards.sort(function (a, b) { return (b.weak ? 1 : 0) - (a.weak ? 1 : 0); });
      return cards.slice(0, 30);
    });
  }

  function fcStage(card) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "fx-fc-card";
    b.setAttribute("data-fc-card", "");
    b.setAttribute("aria-label", fcUi.flip ? "답 — 눌러서 문제로 돌아가기" : "문제 — 눌러서 답 보기");

    var tag = document.createElement("span");
    tag.className = "fx-fc-tag" + (card.weak ? " weak" : "");
    tag.textContent = (fcUi.flip ? "답 · " : "") + card.tag + (card.weak ? " · 약점 " + card.weakN + "회" : "");
    b.appendChild(tag);

    if (!fcUi.flip) {
      var q = document.createElement("span");
      q.className = "fx-fc-q";
      q.textContent = card.q;
      b.appendChild(q);
      if (card.sub) {
        var sub = document.createElement("span");
        sub.className = "fx-fc-sub";
        sub.textContent = card.sub;
        b.appendChild(sub);
      }
      var tip0 = document.createElement("span");
      tip0.className = "fx-fc-tip";
      tip0.textContent = "카드를 눌러 답을 봅니다 · ← → 로 넘기기";
      b.appendChild(tip0);
    } else {
      var a = document.createElement("span");
      a.className = "fx-fc-a";
      a.textContent = card.a;
      b.appendChild(a);
      if (card.p) {
        var p = document.createElement("span");
        p.className = "fx-fc-p";
        var pb = document.createElement("b");
        pb.textContent = "요점 ";
        p.appendChild(pb);
        p.appendChild(document.createTextNode(card.p));
        b.appendChild(p);
      }
      var tip1 = document.createElement("span");
      tip1.className = "fx-fc-tip";
      tip1.textContent = "눌러서 문제로 돌아갑니다";
      b.appendChild(tip1);
    }
    return b;
  }

  function fcRender() {
    var ov = document.querySelector("[data-fx-fc-modal]");
    if (!ov) return;
    var cards = fcUi.cards || [];
    var n = cards.length;
    var cnt = ov.querySelector(".fx-fc-count");
    if (cnt) cnt.textContent = n ? (fcUi.idx + 1) + " / " + n : "0 / 0";
    var bar = ov.querySelector(".fx-fc-prog i");
    if (bar) bar.style.width = n ? Math.round(((fcUi.idx + 1) / n) * 100) + "%" : "0%";
    var stage = ov.querySelector(".fx-fc-stage");
    if (!stage) return;
    stage.innerHTML = "";
    if (!n) {
      var e = document.createElement("div");
      e.className = "fx-fc-empty";
      e.textContent = "지금 회차에서 카드로 만들 내용을 찾지 못했습니다. 교안을 연 뒤 다시 열어 보세요.";
      stage.appendChild(e);
    } else {
      stage.appendChild(fcStage(cards[fcUi.idx]));
    }
    var flipBtn = ov.querySelector("[data-fc-flip]");
    if (flipBtn) flipBtn.textContent = fcUi.flip ? "문제로" : "답 보기";
    var prev = ov.querySelector("[data-fc-prev]");
    var next = ov.querySelector("[data-fc-next]");
    if (prev) prev.disabled = fcUi.idx <= 0;
    if (next) next.disabled = !n || fcUi.idx >= n - 1;
  }

  function fcStep(d) {
    var n = (fcUi.cards || []).length;
    if (!n) return;
    var i = fcUi.idx + d;
    if (i < 0) i = 0;
    if (i > n - 1) i = n - 1;
    fcUi.idx = i;
    fcUi.flip = false;
    fcRender();
  }

  function fcClose() {
    var ov = document.querySelector("[data-fx-fc-modal]");
    if (ov) ov.remove();
    document.body.classList.remove("fx-fc-open");
  }

  function fcOpen() {
    if (fcUi.busy) return;
    if (document.querySelector("[data-fx-fc-modal]")) return;
    fcUi.busy = true;
    fcBuild().then(function (cards) {
      fcUi.busy = false;
      fcUi.cards = cards;
      fcUi.idx = 0;
      fcUi.flip = false;
      fcClose();
      var ov = document.createElement("div");
      ov.className = "fx-fc-ov";
      ov.setAttribute("data-fx-fc-modal", "");
      ov.innerHTML =
        '<div class="fx-fc-box" role="dialog" aria-modal="true" aria-label="30초 암기 플래시카드">' +
          '<div class="fx-fc-hd">' +
            '<span class="t">⚡ 30초 암기</span>' +
            '<span class="fx-fc-count">1 / 1</span>' +
            '<button type="button" class="fx-fc-x" data-fc-close aria-label="닫기">✕</button>' +
          "</div>" +
          '<div class="fx-fc-prog"><i></i></div>' +
          '<div class="fx-fc-stage"></div>' +
          '<div class="fx-fc-ft">' +
            '<button type="button" data-fc-prev aria-label="이전 카드">◀</button>' +
            '<button type="button" class="fx-fc-flip" data-fc-flip>답 보기</button>' +
            '<button type="button" data-fc-next aria-label="다음 카드">▶</button>' +
          "</div>" +
        "</div>";
      document.body.appendChild(ov);
      document.body.classList.add("fx-fc-open");
      fcRender();
      var x = ov.querySelector("[data-fc-close]");
      if (x) x.focus();
    });
  }

  function fcMount() {
    if (!document.querySelector(".round-panel")) return;
    var host = document.querySelector(".round-panel:not([hidden]) .meta-row");
    if (!host || host.querySelector("[data-fx-fc-open]")) return;
    var b = document.createElement("button");
    b.type = "button";
    b.className = "fx-fc-btn";
    b.setAttribute("data-fx-fc-open", "");
    b.title = "지금 교안의 조문·핵심 항목을 넘겨 보는 암기 카드. 서버·크레딧을 쓰지 않습니다.";
    b.innerHTML = "⚡ 30초 암기 <b>카드</b>";
    host.appendChild(b);
  }

  function initFlashcards() {
    fcMount();
    if (!fcUi.bound) {
      fcUi.bound = true;
      document.addEventListener("click", function (ev) {
        var t = ev.target;
        if (!t || !t.closest) return;
        if (t.closest("[data-fx-fc-open]")) { ev.preventDefault(); fcOpen(); return; }
        if (t.closest("[data-fc-close]")) { ev.preventDefault(); fcClose(); return; }
        var ov = t.classList && t.classList.contains("fx-fc-ov") ? t : null;
        if (ov) { fcClose(); return; }
        if (t.closest("[data-fc-card]") || t.closest("[data-fc-flip]")) {
          ev.preventDefault();
          fcUi.flip = !fcUi.flip;
          fcRender();
          return;
        }
        if (t.closest("[data-fc-next]")) { ev.preventDefault(); fcStep(1); return; }
        if (t.closest("[data-fc-prev]")) { ev.preventDefault(); fcStep(-1); return; }
      });
      /* 카드가 열려 있는 동안은 Space 가 공부 타이머를 건드리지 않게 먼저 잡는다 */
      document.addEventListener("keydown", function (ev) {
        if (!document.querySelector("[data-fx-fc-modal]")) return;
        var k = ev.key;
        if (k === "Escape") { ev.preventDefault(); ev.stopPropagation(); fcClose(); return; }
        if (k === "ArrowRight") { ev.preventDefault(); ev.stopPropagation(); fcStep(1); return; }
        if (k === "ArrowLeft") { ev.preventDefault(); ev.stopPropagation(); fcStep(-1); return; }
        if (k === " " || k === "Spacebar" || k === "Enter") {
          var t = ev.target;
          if (t && t.closest && t.closest("button, a, input, textarea, select")) return;
          ev.preventDefault(); ev.stopPropagation();
          fcUi.flip = !fcUi.flip; fcRender();
        }
      }, true);
      try {
        var mo = new MutationObserver(function () {
          window.clearTimeout(fcUi.t);
          fcUi.t = window.setTimeout(function () { fcMount(); weakMark(); }, 140);
        });
        document.querySelectorAll(".round-panel").forEach(function (p) {
          mo.observe(p, { attributes: true, attributeFilter: ["hidden", "class"] });
        });
      } catch (e) {}
    }
  }

  var FX = (window.FX = window.FX || {});
  FX.scanClauses = clauseScan;
  FX.openClause = clauseOpen;
  FX.hideNumbers = hideApply;
  FX.hideNumbersOn = hideToggled;
  FX.openCalc = calcOpen;                                     /* 2026-12-17 — 필기 패널 [계산기] 메뉴 */
  FX.calcIsOpen = function () { return !!calcUi.open; };
  /* 2026-12-17 — 필기(fx-pen) 쪽에서 쓰는 꾹 눌러 끌기·안내 도구 */
  FX.lpPress = lpPress;
  FX.lpSort = lpSort;
  FX.say = fxSay;
  FX.openFlashcards = fcOpen;
  FX.weakClauses = weakCounts;
  FX.timerPull = stPull;
  FX.timerPush = stPush;

  var FX = (window.FX = window.FX || {});
  FX.openInspectionModal = openInspectionModal;
  FX.closeInspectionModal = inspectClose;
  FX.refreshInspection = inspectMountButtons;
  FX.inspectionData = function () { return inspectNorm(inspectResolve(null)); };

  /* ── ⬆⬇ 맨 위·맨 아래로 — 전 페이지 공통 (2026-12-10) ─────────
     페이지마다 따로 있던 '↑'(일부 페이지엔 '↓'까지)를 걷어내고
     오른쪽 아래에 ↑(위)·↓(아래) 한 쌍으로 통일한다.
     · 라디오 미니 플레이어가 뜨면 그 위로 올라간다(body.fx-mini-on)
     · 필통·계산기와 겹치면 반대편이나 도구 위로 옮긴다.                 */
  function initJumpButtons() {
    if (!document.body || document.querySelector(".fx-jump")) return;

    /* 옛 페이지의 ↑·↓ 단추는 치운다(같은 자리에 겹친다) */
    var olds = document.querySelectorAll(".to-top, .to-bottom, [data-fx-jump-old]");
    for (var i = 0; i < olds.length; i++) {
      var o = olds[i];
      if (o && o.parentNode && (o.classList.contains("to-top") || o.classList.contains("to-bottom"))) {
        o.parentNode.removeChild(o);
      }
    }

    var box = document.createElement("div");
    box.className = "fx-jump";
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", "맨 위·맨 아래로 이동");
    box.innerHTML =
      '<button type="button" data-fx-jump="top" aria-label="맨 위로" title="맨 위로">↑</button>' +
      '<button type="button" data-fx-jump="bottom" aria-label="맨 아래로" title="맨 아래로">↓</button>';
    document.body.appendChild(box);
    document.body.classList.add("fx-has-totop");

    var up = box.querySelector('[data-fx-jump="top"]');
    var down = box.querySelector('[data-fx-jump="bottom"]');

    function docH() {
      return Math.max(
        document.documentElement.scrollHeight || 0,
        document.body.scrollHeight || 0
      );
    }
    function y() { return window.pageYOffset || document.documentElement.scrollTop || 0; }
    function goTop() {
      if (y() < 4) return;
      try { window.scrollTo({ top: 0, behavior: "smooth" }); }
      catch (e) { window.scrollTo(0, 0); }
    }
    function goBottom() {
      var t = docH() - (window.innerHeight || 0);
      if (t <= 0) return;
      try { window.scrollTo({ top: t, behavior: "smooth" }); }
      catch (e) { window.scrollTo(0, t); }
    }

    function paint() {
      var h = docH(), vh = window.innerHeight || 0, top = y();
      var long = h > vh + 160;
      box.hidden = !long;
      if (!long) return;
      up.classList.toggle("is-off", top < 6);
      down.classList.toggle("is-off", top + vh > h - 6);
      queueAvoid();
    }

    box.addEventListener("click", function (ev) {
      var b = ev.target && ev.target.closest ? ev.target.closest("[data-fx-jump]") : null;
      if (!b) return;
      ev.preventDefault();
      if (b.getAttribute("data-fx-jump") === "top") goTop();
      else goBottom();
    });

    /* The tools are user-dockable. Keep the arrows available without covering
       the dock, and leave their normal location unchanged when nothing overlaps. */
    var avoidTick = 0, toolsObserver;
    function avoidTools() {
      avoidTick = 0;
      box.classList.remove("fx-jump-left");
      box.style.removeProperty("--fx-jump-lift");
      if (box.hidden) return;
      box.style.removeProperty("translate");
      var panels = Array.from(document.querySelectorAll("#fx-pen-toolbox.on,#fxCalc,.fx-er-float.on,#fxUpdBanner,.fx-pen-tab,.fx-er-quick"))
        .filter(function (panel) { return panel.getClientRects().length && getComputedStyle(panel).visibility !== "hidden"; })
        .map(function (panel) { return panel.getBoundingClientRect(); })
        .filter(function (r) { return r.width > 0 && r.height > 0 && r.top < window.innerHeight && r.bottom > 0; });
      if (!panels.length) return;
      var r = box.getBoundingClientRect(), gutter=8, v=window.visualViewport;
      var top=(v?v.offsetTop:0)+gutter;
      var bottom=(v?v.offsetTop+v.height:window.innerHeight)-gutter-r.height;
      var blocked=panels.filter(function (p) {return r.left<p.right+gutter && r.right>p.left-gutter;});
      function hits(y) {return blocked.some(function (p) {return y<p.bottom+gutter && y+r.height>p.top-gutter;});}
      var origin=Math.max(top,Math.min(bottom,r.top));
      var spots=[origin,top,bottom];
      blocked.forEach(function (p) {spots.push(p.top-r.height-gutter,p.bottom+gutter);});
      var open=spots.filter(function(y){return y>=top && y<=bottom && !hits(y);});
      open.sort(function(a,b){return Math.abs(a-r.top)-Math.abs(b-r.top);});
      var y=open.length?open[0]:origin;
      if(!open.length && hits(y)) {
        // A tall tablet dock can occupy the entire vertical rail. Nudge
        // inward on the same half rather than jumping to the opposite edge.
        var x=r.left, crossing;
        do {
          crossing=panels.filter(function(p){return x<p.right+gutter && x+r.width>p.left-gutter &&
            y<p.bottom+gutter && y+r.height>p.top-gutter;});
          if(crossing.length)x=Math.min.apply(null,crossing.map(function(p){return p.left-r.width-gutter;}));
        } while(crossing.length && x>=window.innerWidth/2);
        if(!crossing.length)box.style.translate=(x-r.left)+"px 0";
      }
      box.style.setProperty("--fx-jump-lift",(r.top-y)+"px");
    }
    function queueAvoid() { if (!avoidTick) avoidTick = requestAnimationFrame(avoidTools); }
    function watchTools() {
      if (toolsObserver) {
        toolsObserver.disconnect();
        toolsObserver.observe(document.body,{attributes:true,attributeFilter:["class"]});
        document.querySelectorAll("#fx-pen-toolbox,#fxCalc,.fx-er-float,#fxUpdBanner,.fx-pen-tab,.fx-er-quick").forEach(function (panel) {
          toolsObserver.observe(panel,{attributes:true,attributeFilter:["class","style","hidden","data-side","open"]});
        });
      }
      queueAvoid();
    }
    if (window.MutationObserver) {
      toolsObserver = new MutationObserver(queueAvoid);
      new MutationObserver(watchTools).observe(document.body,{childList:true});
      watchTools();
    }
    window.addEventListener("resize",queueAvoid,{passive:true});
    if (window.visualViewport) window.visualViewport.addEventListener("resize",queueAvoid,{passive:true});

    var tick = false;
    window.addEventListener("scroll", function () {
      if (tick) return;
      tick = true;
      requestAnimationFrame(function () { tick = false; paint(); });
    }, { passive: true });
    window.addEventListener("resize", paint);
    window.addEventListener("load", paint);
    /* 교안 회차를 바꾸면 문서 높이가 달라진다 */
    try {
      new MutationObserver(function () { paint(); })
        .observe(document.body, { childList: true, subtree: false, attributes: true, attributeFilter: ["hidden"] });
    } catch (e) {}
    paint();
  }

  /* ── 📊 수치 비교표는 모바일에서도 한 표로 (2026-12-10) ─────────
     폰에서 카드로 풀리면 서로 비교가 안 되는 표(행 5개 이상·
     설명 열 없음·칸 글자가 짧은 표)에 .cmp-grid 를 붙인다.
     fx.css 의 @media(max-width:560px) 규칙이 이 표만 표로 남긴다. */
  function initGridTables() {
    var tables = [].slice.call(document.querySelectorAll("table.cmp, table.ans-table, table.cond-table"));
    if (!tables.length) return;

    function cellText(td) { return String(td.textContent || "").replace(/\s+/g, " ").trim(); }

    function isGrid(t) {
      if (t.classList.contains("dl") || t.classList.contains("wrap")) return false;   /* 설명형 표 */
      var head = t.tHead ? t.tHead.rows[0] : null;
      var body = t.tBodies && t.tBodies[0];
      if (!head || !body) return false;
      var cols = head.cells.length;
      if (cols < 2 || cols > 4) return false;
      if (body.rows.length < 3) return false;                 /* 행이 적으면 카드가 낫다 */
      for (var i = 0; i < body.rows.length; i++) {
        var cells = body.rows[i].cells;
        for (var j = 0; j < cells.length; j++) {
          var c = cells[j];
          if (c.classList.contains("why")) return false;       /* 이유를 읽는 열이 있으면 카드형 */
          if (c.hasAttribute("data-l")) return false;
          if (j > 0 && cellText(c).length > 32) return false;  /* 긴 문장은 카드형이 읽기 좋다 */
        }
      }
      return true;
    }

    tables.forEach(function (t) { if (isGrid(t)) t.classList.add("cmp-grid"); });

    /* 가로로 넘치는 표에만 ‘옆으로 밀기’ 표시 */
    function markScroll() {
      var wraps = document.querySelectorAll(".tbl-scroll");
      for (var i = 0; i < wraps.length; i++) {
        var w = wraps[i];
        if (!w.querySelector("table.cmp-grid")) continue;
        var over = w.scrollWidth > w.clientWidth + 4;
        w.classList.toggle("is-scrollable", over);
      }
    }
    markScroll();
    window.addEventListener("resize", markScroll);
    try {
      new MutationObserver(function () { window.clearTimeout(initGridTables.t); initGridTables.t = window.setTimeout(markScroll, 120); })
        .observe(document.body, { attributes: true, subtree: true, attributeFilter: ["hidden"] });
    } catch (e) {}
  }
  /* 교안의 과거 회차는 조각으로 따로 받아 온다(2026-12-10) — 그 패널에도 같은 규칙을 적용하려면
     화면(study.html 의 FQROUNDS 로더)이 이 함수를 한 번 더 부를 수 있어야 한다. */
  window.__fxGridTables = initGridTables;

  /* ── 👆 좌우 스와이프로 탭 넘기기 (2026-12-10) ────────────────────
     폰에서 손가락을 좌우로 확실히 밀면 상단 탭바의 이전·다음 탭으로 넘어간다.
     기준은 페이지 안의 원본 탭바(.pagenav)이고, 탭 순서는 HTML 그대로
     [🏠 홈 → 📚 오늘의 공부 → 🎧 라디오 → 🔥 화안기 → 📝 기술사 → ✍️ 서술형 → 🎨 예습 웹툰].
     ⏱️ 공부시간은 이 사이트 폴더 밖(study-tracker)의 다른 앱이라, 건너가면 되돌아올 길
     (그쪽엔 fx.js 가 없다)이 없으므로 순서에서 뺀다.
     오작동 방지 — 세로 스크롤(|dx| ≤ |dy|×1.6)·짧은 이동(72px 미만)·1.5초 넘는 길게 끌기,
     입력칸·버튼·표·코드 위에서 시작한 터치, 가로 스크롤 되는 상자 안쪽,
     다른 스크립트가 먼저 가져간 제스처(window.__fxSwipeHandled), 열린 모달 안쪽은 건드리지 않는다.
     웹툰 요일 탭(월~일) 줄이 떠 있는 목록 화면에서는 그쪽(요일 탭 스와이프)에 자리를 비켜 준다. */
  var SWIPE_MIN_X = 72;      // 이만큼(px) 밀어야 탭이 넘어간다
  var SWIPE_RATIO = 1.6;     // |dx| 가 |dy| 의 1.6배를 넘어야 '가로 제스처'
  var SWIPE_MAX_MS = 1500;   // 길게 누른 뒤 끌기는 제스처로 보지 않는다
  var SWIPE_FLAG_MS = 3000;  // __fxSwipeHandled 가 이만큼 켜져 있으면 남은 값으로 본다
  var swFlagAt = 0, swFlagOn = false, swAnim = null;

  function swipeReduce() {
    try { return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); }
    catch (e) { return false; }
  }

  /* 다른 스크립트(웹툰 요일 탭 스와이프 등)가 이 제스처를 먼저 가져갔는가.
     켜진 채로 남는 사고(다른 스크립트가 안 끄는 경우)에 전 탭 스와이프가 통째로 죽지 않도록
     3초 넘게 켜져 있으면 남은 값으로 보고 무시한다. */
  function swipeOtherHandled() {
    var v = !!window.__fxSwipeHandled;
    if (v && !swFlagOn) swFlagAt = Date.now();
    if (!v) swFlagAt = 0;
    swFlagOn = v;
    if (!v) return false;
    return (Date.now() - swFlagAt) < SWIPE_FLAG_MS;
  }

  function swipeTabName(u) {
    var p = u.pathname || "/";
    if (/\/$/.test(p)) p += "index.html";
    return p.slice(p.lastIndexOf("/") + 1);
  }

  /* 탭바에 없는 곁페이지는 가장 가까운 탭으로 본다 */
  function swipeAlias(name) {
    if (name === "review.html" || name === "calc.html") return "index.html";   // 화안기 갈래
    if (/^preview.*\.html$/.test(name)) return "preview-private.html";          // 옛 웹툰 시안·미리보기
    return "";
  }

  /* 원본 상단 탭바의 링크 = 스와이프 순서. 고정 탭바(.fx-navbar)는 복제본이라 뺀다. */
  function swipeTabs() {
    var nav = document.querySelector(".pagenav:not(.fx-navbar)");
    if (!nav) return null;
    var as = nav.querySelectorAll("a[href]"), items = [], i;
    /* 이 사이트 안의 디렉터리 — ⏱️ 공부시간(study-tracker)은 주소는 같아도 다른 앱이라 뺀다 */
    var dir = location.pathname.replace(/[^\/]*$/, "");
    for (i = 0; i < as.length; i++) {
      var a = as[i], tgt = String(a.getAttribute("target") || "").toLowerCase();
      if (tgt && tgt !== "_self") continue;
      var u;
      try { u = new URL(a.getAttribute("href"), document.baseURI); } catch (e) { continue; }
      if (u.origin !== location.origin) continue;
      /* 이 사이트 안의 페이지만. 폴더로 끝나는 링크는 '이 사이트 폴더'를 가리킬 때만(→ /) 받고,
         같은 주소라도 다른 폴더의 앱(⏱️ study-tracker)은 뺀다. */
      var p = u.pathname;
      if (p.charAt(p.length - 1) === "/") { if (p !== dir) continue; }
      else if (p.indexOf(dir) !== 0) continue;
      items.push({ href: u.href, name: swipeTabName(u) });
    }
    if (items.length < 2) return null;
    var me = swipeTabName(new URL(location.href)), cur = -1;
    for (i = 0; i < items.length; i++) if (items[i].name === me) { cur = i; break; }
    if (cur < 0) {
      var alias = swipeAlias(me);
      if (alias) for (i = 0; i < items.length; i++) if (items[i].name === alias) { cur = i; break; }
    }
    if (cur < 0) return null;
    return { items: items, cur: cur };
  }

  /* 이 자리에서 시작한 터치는 스와이프로 쓰지 않는다 */
  function swipeBlockedAt(el) {
    if (!el || !el.closest) return true;
    if (el.closest("input, textarea, select, button, audio, video, [contenteditable='true'], .table-wrap, table, pre, code, [data-no-swipe]")) return true;
    for (var n = el; n && n.nodeType === 1 && n !== document.body && n !== document.documentElement; n = n.parentNode) {
      if (n.scrollWidth > n.clientWidth + 4) {        // 가로로 넘길 수 있는 상자는 그 상자가 먼저다
        var ox = "";
        try { ox = String(window.getComputedStyle(n).overflowX || "").toLowerCase(); } catch (e) {}
        if (ox === "auto" || ox === "scroll" || ox === "overlay") return true;
      }
    }
    return false;
  }

  /* 웹툰 요일 탭(월~일)이 떠 있는 화면 — 요일 탭 스와이프가 먼저다 */
  function swipeYield() {
    var bars = document.querySelectorAll("#pvTabs, .wt-tabs");
    for (var i = 0; i < bars.length; i++) {
      var b = bars[i];
      if (b.hidden) continue;
      var r = b.getBoundingClientRect();
      if (r.width > 0 && r.height > 0 && b.querySelectorAll("button").length > 1) return true;
    }
    return false;
  }

  /* 모달·계산기·해설 창이 열려 있으면 페이지를 넘기지 않는다
     (계산기 #fxCalc 는 role=dialog 만 달고 aria-modal 은 없다 — role 로 넓게 본다) */
  function swipeOverlay() {
    var els = document.querySelectorAll("[role='dialog'], dialog[open], .fx-ai-lb, .fx-ai-modal");
    for (var i = 0; i < els.length; i++) {
      var e = els[i];
      if (e.hidden) continue;
      var r = e.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) return true;
    }
    return false;
  }

  // Native back keeps ownership of the history stack. Only show status, never issue another back.
  function initHistoryFeedback() {
    var nav = window.navigation;
    var toast, timer;
    function show(text, delay) {
      if (!toast) {
        toast = document.createElement("div");
        toast.id = "fx-back-feedback";
        toast.setAttribute("role","status");
        toast.style.cssText = "position:fixed;z-index:99;left:50%;bottom:calc(26px + env(safe-area-inset-bottom, 0px));transform:translateX(-50%);max-width:85vw;pointer-events:none;padding:8px 14px;border-radius:999px;background:#1f2d45;color:#fff;font:600 13px/1.4 system-ui;box-shadow:0 2px 12px #11182740;white-space:nowrap";
        document.body.appendChild(toast);
      }
      toast.textContent = text;
      toast.hidden = false;
      clearTimeout(timer);
      timer = setTimeout(clear, delay);
    }
    function clear() {
      clearTimeout(timer);
      if (toast) toast.hidden = true;
    }
    if (!nav || !nav.addEventListener) return;
    nav.addEventListener("navigate", function (e) {
      if (e.navigationType !== "traverse" || !nav.currentEntry || !e.destination ||
          e.destination.index < 0 || e.destination.index >= nav.currentEntry.index) return;
      var from = new URL(location.href);
      var to = new URL(e.destination.url);
      if (from.origin !== to.origin || !to.pathname.startsWith(from.pathname.replace(/[^/]*$/, ""))) return;
      show("← 이전 화면으로 이동 중", 1500);
      if (e.signal) e.signal.addEventListener("abort", clear, {once:true});
    });
    nav.addEventListener("navigateerror", clear);
    nav.addEventListener("navigatesuccess", clear);
    window.addEventListener("pagehide", clear);
    window.addEventListener("pageshow", clear);
  }

  function swipeMain() { return document.querySelector("main") || document.body; }

  function swipeClear() {
    if (!swAnim) return;
    try { swAnim.cancel(); } catch (e) {}
    swAnim = null;
  }

  /* 넘어가는 방향으로 본문을 살짝 밀어 준다 — 스와이프가 먹었다는 신호 */
  function swipePlay(dir) {
    var m = swipeMain();
    if (!m || !m.animate || swipeReduce()) return;
    swipeClear();
    try {
      swAnim = m.animate(
        [{ transform: "translateX(0)", opacity: 1 },
         { transform: "translateX(" + (dir > 0 ? -42 : 42) + "px)", opacity: 0.3 }],
        { duration: 150, easing: "ease-out", fill: "forwards" });
      window.setTimeout(swipeClear, 1400);   // 로딩이 늦어도 밀린 채 남지 않게
    } catch (e) {}
  }

  /* 끝 탭 — 넘길 곳이 없으면 살짝 튕기기만 */
  function swipeBounce(dir) {
    var m = swipeMain();
    if (!m || !m.animate || swipeReduce()) return;
    try {
      m.animate([{ transform: "translateX(0)" },
                 { transform: "translateX(" + (dir > 0 ? 20 : -20) + "px)" },
                 { transform: "translateX(0)" }],
                { duration: 240, easing: "ease-out" });
    } catch (e) {}
  }

  function swipeGo(tabs, dir) {
    var next = tabs.cur + dir;
    if (next < 0 || next >= tabs.items.length) { swipeBounce(dir); return; }
    var href = tabs.items[next].href;
    if (location.href.split("#")[0] === href.split("#")[0]) { swipeBounce(dir); return; }
    swipePlay(dir);
    window.setTimeout(function () { location.href = href; }, swipeReduce() ? 0 : 90);
  }

  /* ── 최상위 화면에서는 탭 스와이프를 잠근다 (2026-12-11 윤인수 님) ──────
     "최상위 버튼(오늘의 공부·라디오·화안기 등 최상위 화면/탭)에서는 스와이프 기능 잠그기"
     긴 교안·라디오 대본을 세로로 읽다가 손가락이 조금 비뚤어지면 다음 탭으로
     튕겨 읽던 자리를 잃었다. 그래서 이 사이트의 **최상위 탭 화면에서는**
     좌우 스와이프로 페이지를 넘기지 않는다.
     · 페이지가 스스로 정하게 하려면 <body data-fx-swipe="off"> 또는
       data-fx-swipe="on" 을 준다(속성이 있으면 아래 목록보다 우선).
     · 웹툰(preview-private)의 요일·회차 스와이프는 그 화면이 직접 처리하므로
       여기서 막아도 그대로 동작한다.
     · 회차·요일·문제처럼 '한 화면 안의 하위 이동'은 각 화면이 자기 터치
       핸들러로 처리한다(이 잠금은 탭 전환에만 걸린다). */
  var SWIPE_LOCK_PAGES = {
    "home.html": 1, "study.html": 1, "radio.html": 1, "index.html": 1,
    "pe.html": 1, "essay.html": 1, "calc.html": 1, "review.html": 1,
    "preview-private.html": 1
  };
  function swipeLockedOnPage() {
    try {
      var b = String((document.body && document.body.getAttribute("data-fx-swipe")) || "").toLowerCase();
      if (b === "off") return true;
      if (b === "on") return false;
      var h = String(document.documentElement.getAttribute("data-fx-swipe") || "").toLowerCase();
      if (h === "off") return true;
      if (h === "on") return false;
    } catch (e) {}
    return !!SWIPE_LOCK_PAGES[swipeTabName(new URL(location.href))];
  }

  function initSwipe() {
    // 마우스만 있는 기기에서는 켜지 않는다 (데스크톱 드래그로 페이지가 튀지 않게)
    if (!("ontouchstart" in window) && !(navigator.maxTouchPoints > 0)) return;
    // 최상위 화면이면 손가락 핸들러 자체를 달지 않는다(스크롤·탭 누르기만 남는다)
    if (swipeLockedOnPage()) return;
    var s = null;

    window.addEventListener("touchstart", function (ev) {
      s = null;
      if (swipeOtherHandled()) return;
      if (!ev.touches || ev.touches.length !== 1) return;   // 두 손가락(확대 등)은 건드리지 않는다
      var t = ev.touches[0];
      if (swipeBlockedAt(ev.target)) return;
      s = { x: t.clientX, y: t.clientY, lx: t.clientX, ly: t.clientY, at: Date.now(), blocked: false };
    }, { passive: true });

    window.addEventListener("touchmove", function (ev) {
      if (!s) return;
      if (ev.defaultPrevented) s.blocked = true;             // 다른 스크립트가 가로로 썼다
      var t = ev.touches && ev.touches[0];
      if (!t) return;
      s.lx = t.clientX; s.ly = t.clientY;
    }, { passive: true });

    window.addEventListener("touchend", function (ev) {
      var g = s; s = null;
      if (!g || g.blocked) return;
      if (swipeOtherHandled()) return;
      var t = (ev.changedTouches && ev.changedTouches[0]) || null;
      var dx = (t ? t.clientX : g.lx) - g.x;
      var dy = (t ? t.clientY : g.ly) - g.y;
      if (Date.now() - g.at > SWIPE_MAX_MS) return;
      if (Math.abs(dx) < SWIPE_MIN_X || Math.abs(dx) <= Math.abs(dy) * SWIPE_RATIO) return;
      if (swipeYield() || swipeOverlay()) return;
      var tabs = swipeTabs();
      if (!tabs) return;
      swipeGo(tabs, dx < 0 ? 1 : -1);                        // ← 다음 탭 / → 이전 탭
    }, { passive: true });

    window.addEventListener("touchcancel", function () { s = null; }, { passive: true });
    window.addEventListener("pageshow", function () { swipeClear(); s = null; });
  }

  /* ── ⏱️ 공부시간 탭 — 오프라인 안내 ────────────────────────────
     study-tracker 는 이 폴더(fire-quiz) 밖의 다른 앱이라 이 서비스 워커의
     캐시를 받지 못한다. 오프라인에서 탭을 누르면 빈 화면·브라우저 오류가
     나므로, 그때는 가지 않고 왜 안 되는지 한 줄로 알린다. */
  // Legacy in-app references now open the native records view on this origin.
  function initStudyTrackerLink() {
    document.querySelectorAll('a[href*="study-tracker/"]').forEach(function(a) {
      var src=new URL(a.href,location.href);
      if(src.origin!==location.origin || !/\/study-tracker\/?(?:index\.html)?$/.test(src.pathname))return;
      var u=new URL('records.html',location.href);
      var theme=new URLSearchParams(location.search).get('design');
      if(theme==='mint')u.searchParams.set('design',theme);
      if(src.hash)u.hash=src.hash;
      a.href=u.href;
      if(a.title && /트래커|따로 된 앱/.test(a.title))a.title='학습 기록으로 이동';
      if(a.getAttribute('target')==='_blank') a.removeAttribute('target');
    });
  }

  /* Study editorial redesign: presentation only, no changes to user data or publisher inputs. */
  function initEditorialUI() {
    const nav = document.querySelector('.topbar .pagenav') || document.querySelector('.pagenav');
    if (!nav || nav.dataset.edReady) return false;
    const root = document.documentElement;
    const here = location.pathname.split('/').pop() || 'index.html';
    const theme = new URLSearchParams(location.search).get('design');
    root.dataset.editorial = theme === 'mint' ? 'mint' : 'journal';
    document.body.dataset.edPage = here.replace(/\.html$/, '');
    const base = document.currentScript && document.currentScript.src || location.href;
    // The global masthead is the site brand; page names belong in the selected tab and body.
    const mast=nav.closest('.topbar')?.querySelector('.hub-top');
    if(mast){
      mast.classList.add('sp-common-mast');
      const brand=mast.querySelector('.hub-brand');
      if(brand){
        const name=brand.querySelector('b') || brand.prepend(document.createElement('b')) || brand.querySelector('b');
        name.textContent='소방패스';
        brand.querySelectorAll('em').forEach(node=>{node.hidden=true;});
      }
      const mark=mast.querySelector('.hub-logo');
      if(mark && !mark.querySelector('img')){
        const img=document.createElement('img');img.src=new URL('icons/sobang-v8-192.png',base).href;img.alt='';mark.replaceChildren(img);
      }
    }
    // Shared skin is already loaded by fx.css before paint.
    document.querySelectorAll('link[rel="apple-touch-icon"],link[rel="icon"]').forEach(link=>{
      link.href=new URL(link.rel==='icon'?'icons/sobang-v8-192.png':'icons/sobang-v8-touch.png',base).href;
      if (link.rel==='icon') link.sizes='192x192';
    });
    document.querySelectorAll('.hub-logo img').forEach(img=>{img.src=new URL('icons/sobang-v8-192.png',base).href;});
    const original = [...nav.children].filter(a => a.matches('a.nav-badge[href]'));
    const tracker = original.find(a=>a.classList.contains('nav-badge--study'));
    const trackerHref='records.html';
    const routes = [
      ['home.html','홈','home'], ['radio.html','듣기','listen'], ['study.html','강의','lecture'],
      ['objective.html','시험','quiz'], ['preview-private.html','웹툰','comic'], [trackerHref,'기록','clock']
    ];
    const glyphs={
      home:['M2.9 20.6v-9.2L12 3.5l9.1 7.9v9.2H2.9z','M9 20.5v-5.2a3 3 0 0 1 6 0v5.2','M7 9.3 12 5l5 4.3'],
      lecture:['M12 5.8c-2.8-2-6.1-2.5-9-1.6v14c2.9-.8 6.2-.4 9 1.7 2.8-2.1 6.1-2.5 9-1.7v-14c-2.9-.9-6.2-.4-9 1.6z','M12 5.8V20M6 8.5c1.3 0 2.4.3 3.5 1M6 12c1.3 0 2.4.3 3.5 1m5-3.5c1.1-.7 2.2-1 3.5-1','M14.5 13c1.1-.7 2.2-1 3.5-1'],
      listen:['M3.2 13v-1a8.8 8.8 0 0 1 17.6 0v1m-17.6-.4h2.3a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-3.4a2 2 0 0 1 1.2-2zM20.8 12.6h-2.3a2 2 0 0 0-2 2V18a2 2 0 0 0 2 2H20a2 2 0 0 0 2-2v-3.4a2 2 0 0 0-1.2-2z','M9.8 13.8v2.4m4.4-2.4v2.4','M12 12.3v5.4'],
      clock:['M5.9 5.9a8.65 8.65 0 1 1-.1.1z','M12 7.4v5.2l3.2 1.75','M10 2.2h4m4.2 2.6 1.7-1.45'],
      quiz:['M8 4H5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-3','M9 3h6v4H9zM8 17h8','M8 12.7l2.1 2.1L16 9.5'],
      record:['M3.5 4v15.4c0 .7.4 1.1 1.1 1.1H21','M8 17v-4m5 4V9m5 8V6','M7.2 9.5 12 6l3.2 1.6 4.5-4.2m-2.2-.3 2.5-.1-.1 2.5']
    };
    function icon(key){
      const ns='http://www.w3.org/2000/svg', svg=document.createElementNS(ns,'svg');
      svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.classList.add('sp-nav-glyph');
      if (key==='comic' || key==='explain') {
        const art = key==='comic' ? [
          ['comic-stack','M6.1 5.4 18.7 3c.8-.15 1.5.4 1.65 1.2l2.1 12.2c.1.8-.4 1.6-1.2 1.7l-1.95.35'],
          ['comic-paper','M4.1 5.5h12.8c1 0 1.9.85 1.9 1.9v11.55c0 1.05-.9 1.9-1.9 1.9H4.1c-1.05 0-1.9-.85-1.9-1.9V7.4c0-1.05.85-1.9 1.9-1.9Z'],
          ['comic-mint','M5 8.25h5.2v5.35H5Z'],
          ['comic-coral','M11.85 8.25h4.2v9.95h-4.2Z'],
          ['comic-spark','M7.6 9.15v3.5M5.85 10.9h3.5'],
          ['comic-ink','M5 15.75h5.2M5 18h3.4M13.1 13.35l1.65-1.2']
        ] : [
          ['explain-bulb','M8 16.6c0-1.8-.65-2.45-1.6-3.35a6.2 6.2 0 1 1 9.2-1.05c-.85 1.05-1.6 2.2-1.6 4.4Z'],
          ['explain-core','M9 16.4v-4.7l2 1.05 2-1.05v4.7M8.9 19h4.2m-3.2 2h2.2'],
          ['explain-star','M19 2.2l.8 2.45L22.2 5.5l-2.4.8-.8 2.45-.85-2.45-2.35-.8 2.35-.85Z']
        ];
        svg.setAttribute('class','sp-nav-glyph '+(key==='comic'?'sp-comic-glyph':'sp-explain-glyph'));
        art.forEach(([cls,d])=>{const p=document.createElementNS(ns,'path');p.setAttribute('class',cls);p.setAttribute('d',d);svg.append(p);});
        return svg;
      }
      glyphs[key].forEach((d,i)=>{
        const path=document.createElementNS(ns,'path');path.setAttribute('d',d);
        path.classList.add(i===0?'sp-glyph-frame':i===2?'sp-glyph-accent':'sp-glyph-detail');svg.append(path);
      });return svg;
    }
    const match = a => {
      const u = new URL(a.href);
      return u.pathname.endsWith('/') ? 'index.html' : u.pathname.split('/').pop();
    };
    const quiz = ['objective.html','index.html','pe.html','essay.html','review.html','calc.html'].includes(here);
    const comic = /^preview.*\.html$/.test(here);
    const links = document.createDocumentFragment();
    function makeLink(route, label, key){
      const link = document.createElement('a');
      link.className = 'nav-badge ed-link ed-link--' + key;
      if (key==='home') link.classList.add('nav-badge--home');
      if (key==='clock') link.classList.add('nav-badge--study');
      link.href = route;
      if (theme === 'mint') {
        const u = new URL(route,location.href); u.searchParams.set('design','mint');
        link.href = u.pathname + u.search + u.hash;
      }
      link.append(icon(key),document.createTextNode(label)); return link;
    }
    routes.forEach(([route,label,key]) => {
      const a = makeLink(route,label,key);
      if (here === route || key === 'quiz' && quiz || key === 'comic' && comic) {
        a.classList.add('on'); a.setAttribute('aria-current','page');
      }
      links.append(a);
    });
    const replaced = new Set(['home.html','study-tracker','records.html','study.html','radio.html','objective.html','index.html','pe.html','essay.html','preview-private.html','sim.html','team-guide.html','ai-hub.html','review.html']);
    const timer = nav.querySelector('[data-fx-st]');
    const calc=nav.querySelector('[data-fx-calc-open]');
    if(calc)calc.remove();  // the already initialized calculator opens from the pencil case
    const explain=nav.querySelector('[data-fx-aihub-open]');
    if(explain){
      explain.className='ed-explain-button';
      explain.setAttribute('aria-label','AI 해설 모음 열기');
      explain.title='AI 해설 모음';
      explain.replaceChildren(icon('explain'));
      links.append(explain);
    }
    const extra=document.createElement('div');extra.className='ed-direct-links';
    original.forEach(a=>{
      const name=match(a);
      if(a!==tracker && name==='sim.html' && here==='home.html'){
        a.className='ed-utility-link';a.textContent='시뮬레이터 보관함 ↗';extra.append(a);
      } else if (a!==tracker && !replaced.has(name) && !a.classList.contains('nav-badge--study')){
        a.className='ed-utility-link';extra.append(a);
      } else a.remove();
    });
    nav.querySelectorAll(':scope > button, :scope > .nav-sep').forEach(n=>{
      if(n.classList.contains('nav-sep'))n.remove();
      else {n.classList.add('ed-utility-link');extra.append(n);}
    });
    nav.prepend(links);
    const workbar=document.createElement('div');workbar.className='ed-workbar';
    if(timer)workbar.append(timer);
    if(workbar.childElementCount)nav.append(workbar);
    // Exam progress belongs below the shared navigation, never above it.
    const stats = nav.parentElement?.querySelector(':scope > .hub-stats');
    if (stats && stats.compareDocumentPosition(nav) & Node.DOCUMENT_POSITION_FOLLOWING) nav.after(stats);
    nav.dataset.edReady = '1';
    if (extra.childElementCount) {
      const target=document.querySelector('.hm-foot');
      if(target)target.append(extra);
      else nav.insertAdjacentElement('afterend',extra);
    }
    if (quiz) {
      const sub=nav.parentElement.querySelector('[data-ed-quiz]')||document.createElement('nav'); sub.className='ed-quiz'; sub.setAttribute('aria-label','문제 유형'); sub.replaceChildren();
      [['objective.html','객관식'],['essay.html','서술형']].forEach(([ref,label])=>{
        const a=document.createElement('a');a.href=ref;a.textContent=label;
        const examDay=new URLSearchParams(location.search).get('date')||document.querySelector('#roundChips')?.dataset.date;if(/^\d{4}-\d{2}-\d{2}$/.test(examDay||''))a.href=ref+'?date='+examDay;
        if(here===ref || (ref==='objective.html' && ['index.html','pe.html','review.html'].includes(here)))a.setAttribute('aria-current','page'); sub.append(a);
      });
      nav.insertAdjacentElement('afterend',sub);
      if(here==='essay.html'){
        const extras=document.createElement('details');extras.className='ed-essay-tools ed-essay-body-tools';
        const heading=document.createElement('summary');heading.textContent='문항 검색·진행률';extras.append(heading);
        const host=nav.parentElement;
        const controls=[host.querySelector('.hub-stats'),host.querySelector('.progress-row'),document.querySelector('#esSearch'),document.querySelector('#esSearchNone')];
        document.getElementById('essayRound')?.after(extras);
        controls.filter(Boolean).forEach(node=>extras.append(node));
        const intro=document.getElementById('introCard');
        if(intro){const more=document.createElement('details');more.className='ed-essay-details';const label=document.createElement('summary');label.textContent='회차 안내';more.append(label);
          [...intro.children].filter(node=>!node.matches('h1')).forEach(node=>more.append(node));intro.append(more);}
      }
    }
    const top=document.querySelector('.topbar .hub-top');
    if(top){
      const badge=top.querySelector('.hub-logo');
      if(badge && !badge.querySelector('img')){
        const mark=document.createElement('img');mark.src=new URL('icons/sobang-v8-192.png',base).href;mark.width=38;mark.height=38;mark.alt='';
        badge.replaceChildren(mark);
      }
    }
    const isCourseId=id=>/^(?:12w-d|renew-|pe-r20261229-d)(?:0[1-9]|[1-6]\d|7[0-2])$/.test(id);
    const isEmbeddedId=id=>/^(?:sp-\d{2}|v5-l001)$/.test(id)||isCourseId(id);
    function embeddedLessonId(path) {
      if(typeof path!=='string')return '';
      const match=path.match(/^(special|regular)\/([a-z0-9-]+)\.html(?:#[a-zA-Z0-9_-]+)?$/);
      if(!match)return '';
      const [,folder,id]=match;
      return (folder==='special'?/^sp-\d{2}$/.test(id):id==='v5-l001'||isCourseId(id))?id:'';
    }
    function embeddedLessonURL(id) {
      const u=new URL('study.html',base);
      u.searchParams.set('lesson',id);
      return u.href;
    }
    function initEmbeddedLessons(main) {
      const params=new URLSearchParams(location.search);
      const requested=params.get('lesson')||'';
      const explicit=params.has('lesson');
      let selected=isEmbeddedId(requested)?requested:'';
      const chosenDay=params.get('date')||'';
      // Pre-opening archive retired; legacy-view and deep-link entry open the current regular catalog.
      const auto=!params.has('lesson');
      const today=new Date(Date.now()+9*60*60*1000).toISOString().slice(0,10);
      const wrap=document.createElement('section');
      wrap.className='ed-special-lessons';
      wrap.setAttribute('aria-label','공개 강의');
      wrap.hidden=!selected&&!auto;
      main.prepend(wrap);
      const bar=document.createElement('header');bar.className='ed-special-bar';
      const groups=document.createElement('details');groups.className='lesson-date-picker';
      const label=document.createElement('summary');
      const icon=document.createElement('span');icon.className='lesson-date-icon';icon.setAttribute('aria-hidden','true');
      const meta=document.createElement('span');meta.className='lesson-date-meta';
      const cue=document.createElement('small');cue.textContent='공개 강의';
      const current=document.createElement('strong');current.textContent='강의 날짜 선택';meta.append(cue,current);
      const action=document.createElement('span');action.className='lesson-date-action';action.textContent='날짜 선택';action.setAttribute('aria-hidden','true');
      label.append(icon,meta,action);
      const menu=document.createElement('nav');menu.className='lesson-date-menu';menu.setAttribute('aria-label','공개 교안 회차');
      groups.append(label,menu);bar.append(groups);wrap.append(bar);
      const status=document.createElement('p');status.className='ed-special-status';status.setAttribute('role','status');wrap.append(status);
      if(auto||explicit){document.body.dataset.edSpecial='pending';status.textContent='교안 확인 중…';wrap.hidden=false;}else status.hidden=true;
      function showRegular(){
        delete document.body.dataset.edSpecial;status.hidden=true;
      }
      function activateSpecial(id){
        document.body.dataset.edSpecial=id;
        status.hidden=false;status.textContent='교안 불러오는 중…';
      }
      const fallback=msg=>{
        if(explicit||selected||auto){wrap.hidden=false;document.body.dataset.edSpecial='unavailable';status.hidden=false;status.textContent=msg;const a=document.createElement('a');a.href=new URL('study.html',base).href;a.textContent='최신 강의 보기';status.append(' ',a);return;}
        showRegular();wrap.hidden=!menu.childElementCount;
      };
      fetch(new URL('data/home-lesson.json',base),{cache:'no-cache'}).then(res=>{
        if(!res.ok)throw Error('manifest');return res.json();
      }).then(data=>{
        if(data?.schema!=='fire-quiz/home-lesson@1')throw Error('schema');
        const published=[...Object.entries(data.featured||{}),...Object.entries(data.lessons||{})].filter(([day,v])=>
          /^\d{4}-\d{2}-\d{2}$/.test(day)&&day>='2026-12-23'&&day<=today&&(!v.publishedAt||Date.parse(v.publishedAt)<=Date.now())&&typeof v?.title==='string'&&v.title.trim()&&
          ((embeddedLessonId(v.href)&&embeddedLessonId(v.href)!=='v5-l001')||(v.kind==='정규 교안'&&/^study\.html(?:#r-\d{4}-\d{2}-\d{2})?$/.test(v.href)))
        ).sort(([a],[b])=>b.localeCompare(a));
        const trials=Object.entries(data.trials||{}).filter(([day,v])=>
          /^\d{4}-\d{2}-\d{2}$/.test(day)&&day>='2026-12-23'&&day<=today&&v?.kind==='12주 교안 시험판'&&
          typeof v.title==='string'&&v.title.trim()&&isCourseId(embeddedLessonId(v.href)));
        const references=Object.entries(data.references||{}).filter(([day,v])=>
          /^\d{4}-\d{2}-\d{2}$/.test(day)&&day>='2026-12-23'&&day<=today&&v?.kind==='이전 시험판'&&
          typeof v.title==='string'&&v.title.trim()&&embeddedLessonId(v.href)==='v5-l001');
        const seenIds=new Set();
        const lessons=[...published.filter(([,v])=>embeddedLessonId(v.href)),...trials,...references].filter(([,entry])=>{
          const id=embeddedLessonId(entry.href);if(seenIds.has(id))return false;seenIds.add(id);return true;
        });
        if(auto){
          const recent=published.find(([d])=>d===chosenDay)||published[0];
          if(recent&&embeddedLessonId(recent[1].href))selected=embeddedLessonId(recent[1].href);
          else if(recent?.[1].kind==='정규 교안'){
            const day=recent[1].href.match(/#r-(\d{4}-\d{2}-\d{2})$/)?.[1]||recent[0];
            if(typeof window.setRound==='function'&&main.querySelector('.round-panel[data-round-id="'+day+'"]'))window.setRound(day);
          }
        }
        if(!selected){fallback(explicit?'이 강의 주소가 올바르지 않습니다.':'공개된 정규 교안이 아직 없습니다.');return;}
        if(selected)activateSpecial(selected);else showRegular();
        const rows=[...published,...lessons.filter(([,v])=>!published.some(([,p])=>p.href===v.href))].sort(([a],[b])=>b.localeCompare(a));
        let month='';
        const dateFmt=new Intl.DateTimeFormat('ko-KR',{timeZone:'Asia/Seoul',month:'long',day:'numeric',weekday:'short'});
        for(const [day,lesson] of rows){
          if(month!==day.slice(0,7)){month=day.slice(0,7);const group=document.createElement('div');group.className='nav-date-month';group.textContent=month.slice(0,4)+'년 '+Number(month.slice(5))+'월';menu.append(group);}
          const id=embeddedLessonId(lesson.href);
          const link=document.createElement('a');
          const u=new URL(id?embeddedLessonURL(id):'study.html',base);u.searchParams.set('date',day);link.href=u.href;
          const dateLine=document.createElement('small');dateLine.textContent=dateFmt.format(new Date(day+'T00:00:00+09:00'))+' · '+(lesson.kind||'정규 교안');
          const title=document.createElement('strong');title.textContent=lesson.title.trim();link.append(dateLine,title);
          if((id? id===selected:!selected&&lesson===published.find(([d])=>d===chosenDay)?.[1])&&(!chosenDay||day===chosenDay)){link.setAttribute('aria-current','page');current.textContent=dateFmt.format(new Date(day+'T00:00:00+09:00'));}
          menu.append(link);
        }
        wrap.hidden=!selected&&!lessons.length;
        if(!selected)return;
        const entry=lessons.find(([,lesson])=>embeddedLessonId(lesson.href)===selected);
        if(!entry){fallback('이 교안은 아직 공개되지 않았거나 목록에 없습니다.');return;}
        const lesson=entry[1];
        const displayDay=entry[0];
        document.title=lesson.title.trim()+' · '+displayDay+' · 소방패스';
        const roundBadge=document.getElementById('roundBadge');if(roundBadge)roundBadge.textContent=displayDay;
        const frame=document.createElement('iframe');frame.className='ed-special-frame';frame.hidden=true;
        frame.title=lesson.title.trim().slice(0,120);
        const regularTrial=selected==='v5-l001'||isCourseId(selected);
        const completed=document.createElement('button');completed.type='button';completed.className='fq-done-btn';completed.textContent='✓ 학습 완료';
        function paintCompleted(){const on=!!window.FQOffline?.isDone?.('todaydoc',displayDay,'todaydoc');completed.setAttribute('aria-pressed',String(on));completed.textContent=on?'✓ 학습 완료됨':'✓ 학습 완료';}
        completed.addEventListener('click',()=>{if(window.FQOffline?.setDone){window.FQOffline.setDone('todaydoc',displayDay,'todaydoc',!window.FQOffline.isDone?.('todaydoc',displayDay,'todaydoc'));paintCompleted();}});
        wrap.append(completed);paintCompleted();
        const src=new URL(lesson.href,base);
        // Source comes only from the validated same-origin published manifest.
        let ro=null, queued=0;
        const syncTheme=()=>{
          const theme=root.dataset.theme==='dark'?'dark':'light';
          frame.style.colorScheme=theme;
          const docRoot=frame.contentDocument?.documentElement;
          if(docRoot){
            docRoot.dataset.edEmbeddedTheme=theme;
            docRoot.dataset.edEmbeddedSize=root.dataset.fxtSize||"1";
          }
        };
        function fit(){
          cancelAnimationFrame(queued);
          queued=requestAnimationFrame(()=>{
            const story=frame.contentDocument?.querySelector('main');
            if(!story||frame.hidden)return;
            const size=Math.max(300,Math.ceil(story.getBoundingClientRect().height)+6);
            if(frame.offsetHeight!==size)frame.style.height=size+'px';
          });
        }
        syncTheme();
        new MutationObserver(()=>{syncTheme();fit();}).observe(root,{attributes:true,attributeFilter:['data-theme','data-fxt-size']});
        frame.addEventListener('load',()=>{
          const doc=frame.contentDocument;
          const story=doc?.querySelector('main');
          if(!story||!(doc.getElementById(selected.toUpperCase()) || (/^renew-/.test(selected) && doc.getElementById(selected)))){
            frame.hidden=true;fallback('교안을 열지 못했습니다. 인터넷 연결을 확인한 뒤 새로고침해 주세요.');return;
          }
          const css=doc.createElement('style');
          css.textContent=regularTrial?'html,body{margin:0!important;min-height:0!important}main{max-width:none!important;margin:0!important}':'html,body{margin:0!important;min-height:0!important;background:transparent!important}main{max-width:none!important;margin:0!important;padding:0!important}main>nav,main a.back[href="#top"]{display:none!important}main>section{margin:0!important}';
          // Warm paper for regular course reading only; keep dark/print and lesson data unchanged.
          if(isCourseId(selected))css.textContent+='@media screen{:root[data-ed-embedded-theme=light]{--paper:#F3ECDF;--page:#F3ECDF;--card:#F8F2E6;--plate:#F8F2E6}:root[data-ed-embedded-theme=light],:root[data-ed-embedded-theme=light] body,:root[data-ed-embedded-theme=light] main{background-color:#F3ECDF!important}}';
          if(!regularTrial)css.textContent+=':root[data-ed-embedded-theme=light]{color-scheme:light;--page:#edf3f7;--card:#fff;--ink:#142e40;--muted:#3e5a6c;--line:#cbdde6;--accent:#0b6277;--plate:#edf7fb;--fig:#f0f8fc}:root[data-ed-embedded-theme=dark]{color-scheme:dark;--page:#0d1b26;--card:#182b3b;--ink:#eff6fa;--muted:#bdcfdf;--line:#4a6274;--accent:#9be1f4;--plate:#213e51;--fig:#223747}';
          css.textContent+=`@media screen{
            /* The parent owns vertical scrolling; this iframe fits its lesson's main. */
            html,body{overflow:hidden!important;overscroll-behavior:auto}
            html[data-ed-embedded-size="0"]{font-size:14.4px!important;--ed-lesson-scale:.9}
            html[data-ed-embedded-size="2"]{font-size:18.56px!important;--ed-lesson-scale:1.16}
            html:is([data-ed-embedded-size="0"],[data-ed-embedded-size="2"]) body{
              font-size:calc(${regularTrial?'16px':'17px'} * var(--ed-lesson-scale))!important;
            }
            @media(max-width:470px){
              html:is([data-ed-embedded-size="0"],[data-ed-embedded-size="2"]) body{
                font-size:calc(${regularTrial?'15px':'16px'} * var(--ed-lesson-scale))!important;
              }
            }
            html:is([data-ed-embedded-size="0"],[data-ed-embedded-size="2"]) :is(math[display=block],.formula){font-size:.98rem}
            html:is([data-ed-embedded-size="0"],[data-ed-embedded-size="2"]) p:has(>math[display=block]){max-width:100%;overflow-x:auto}
          }`;
          doc.head.append(css);
          syncTheme();
          status.hidden=true;frame.hidden=false;fit();
          if(ro)ro.disconnect();
          ro=new ResizeObserver(fit);ro.observe(story);
          window.FXPen?.attachLessonFrame?.(frame,selected);
          doc.fonts?.ready?.then(fit);
        });
        frame.src=src.href;
        wrap.append(frame);
      }).catch(()=>fallback('특별강의 목록을 확인하지 못했습니다. 인터넷 연결을 확인해 주세요.'));
    }

    if (here==='home.html') {
      const stats=document.querySelector('.hm-tiles');
      if(stats){
        const rec=document.createElement('section');rec.id='learning-record';rec.className='ed-record-block';
        rec.setAttribute('aria-label','홈 학습 현황');
        stats.before(rec);rec.append(stats);
        const strip=document.querySelector('.hm-strip');if(strip)rec.append(strip);
      }
      const box=document.querySelector('.hm-today .hm-card-head h2');
      if(box) box.textContent='오늘의 학습 순서';
      const hero=document.querySelector('.hm-hero'), today=document.querySelector('.hm-today');
      if (hero&&today) {
        const overview=document.createElement('div');overview.className='ed-hm-overview';
        hero.before(overview);const lead=document.createElement('section');lead.className='ed-study-lead';
        lead.classList.add('ed-frontpage');
        lead.innerHTML='<header class="ed-frontpage-mast"><span>소방패스 학습신문</span><time></time></header><div class="ed-frontpage-grid"><div class="ed-frontpage-story"><span class="ed-kicker">오늘의 학습</span><h1>오늘의 학습</h1><p class="ed-frontpage-deck">오늘 공개된 교안과 핵심 개념을 확인하세요.</p><div class="ed-primary-actions"><button type="button" class="ed-hero-flash" data-fx-flash-open>플래시암기 <span>20장</span></button></div></div></div>';
        const todayHeading=lead.querySelector('h1'), todayCopy=lead.querySelector('.ed-frontpage-deck');
        const todayLine=lead.querySelector('time'), kicker=lead.querySelector('.ed-kicker'), grid=lead.querySelector('.ed-frontpage-grid');
        const dateKst=()=>new Date(Date.now()+9*60*60*1000).toISOString().slice(0,10);
        const weekdayFmt=new Intl.DateTimeFormat('ko-KR',{timeZone:'Asia/Seoul',weekday:'long'});
        const localAsset=(path,pattern)=>{
          if(typeof path!=='string'||!pattern.test(path))return null;
          const dir=new URL('./',base), u=new URL(path,dir);return u.origin===dir.origin&&u.pathname.startsWith(dir.pathname)?u:null;
        };
        let seenLessonDate='', editionSeq=0, renderedDate='', todaySpecial='', archiveKey='';
        const archive=document.createElement('details');archive.className='ed-newspaper-archive';archive.hidden=true;
        const archiveLabel=document.createElement('summary');archiveLabel.textContent='지난 학습신문';
        const archiveList=document.createElement('div');archiveList.className='ed-newspaper-list';
        archive.append(archiveLabel,archiveList);lead.append(archive);
        function renderNewspaperArchive(meta,date) {
          const editions=[...Object.entries(meta?.featured||{}),...Object.entries(meta?.lessons||{})];
          const older=editions.filter(([dateKey,entry])=>{
            if(!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)||dateKey<'2026-12-23'||dateKey>=date||!entry||
                entry.approved===false||entry.private===true||entry.released===false||entry.published===false||
                (entry.status&&!['approved','published','released'].includes(entry.status))||
                (entry.publishedAt&&!(Date.parse(entry.publishedAt)<=Date.now()))||
                typeof entry.title!=='string'||!entry.title.trim())return false;
            return !!localAsset(entry.href,/^(?:study\.html|special\/[a-z0-9-]+\.html|regular\/(?:v5-l001|(?:12w-d|renew-|pe-r20261229-d)(?:0[1-9]|[1-6]\d|7[0-2]))\.html)(?:#[a-zA-Z0-9_-]+)?$/);
          }).sort(([a],[b])=>b.localeCompare(a)).filter((row,i,rows)=>{
            const [day,entry]=row;
            const key=entry.href.split('#')[0];
            return rows.findIndex(([d,x])=>x.href.split('#')[0]===key &&
              (key!=='study.html'||day===d))===i;
          });
          const key=JSON.stringify(older);
          if(key===archiveKey)return;
          archiveKey=key;archive.hidden=!older.length;
          archiveLabel.textContent='지난 학습신문'+(older.length?' · '+older.length+'편':'');
          archiveList.replaceChildren();
          older.forEach(([day,story])=>{
            const article=document.createElement('article');article.className='ed-newspaper-entry';
            const copy=document.createElement('div');copy.className='ed-newspaper-copy';
            const time=document.createElement('time');time.dateTime=day;time.textContent=day.replace(/-/g,'.')+(story.kind?' · '+story.kind:'');
            const head=document.createElement('h2');const read=document.createElement('a');read.textContent=story.title.trim();
            const embedded=embeddedLessonId(story.href);
            const legacy=new URL(story.href,new URL('./',base));
            if(legacy.pathname.endsWith('/study.html'))legacy.searchParams.set('date',day);
            read.href=embedded?embeddedLessonURL(embedded):legacy.href;
            head.append(read);copy.append(time,head);
            const intro=strOr(story.summary)||strOr(story.alt);
            if(intro){const p=document.createElement('p');p.textContent=intro;copy.append(p);}
            const src=localAsset(story.image,/^assets\/(?:study|home-lesson)\/[a-zA-Z0-9/_-]+\.(?:svg|webp|png|jpe?g)$/i);
            if(src){
              const frame=document.createElement('figure');const img=document.createElement('img');
              img.alt=strOr(story.alt)||story.title;img.loading='lazy';img.decoding='async';
              img.addEventListener('error',()=>{frame.remove();article.classList.remove('has-art');},{once:true});
              frame.append(img);article.append(frame);article.classList.add('has-art');img.src=src.href;
            }
            article.append(copy);archiveList.append(article);
          });
        }
        function strOr(x){return typeof x==='string'?x.trim().slice(0,240):'';}
        const todayList=today.querySelector('#hmItems');
        function syncTodayLessonLink(){
          const link=todayList?.querySelector('[data-tick="todaydoc"] ~ .hm-ck-main');
          if(!link)return;
          if(todaySpecial){
            if(!link.dataset.edDefaultHref)link.dataset.edDefaultHref=link.getAttribute('href');
            link.href=embeddedLessonURL(todaySpecial);
          } else if(link.dataset.edDefaultHref){
            link.setAttribute('href',link.dataset.edDefaultHref);
            delete link.dataset.edDefaultHref;
          }
        }
        if(todayList)new MutationObserver(syncTodayLessonLink).observe(todayList,{childList:true});
        function clearFrontpage(copy){
          todaySpecial='';syncTodayLessonLink();
          lead.querySelector('.ed-frontpage-read')?.remove();
          grid.querySelector('.ed-today-figure')?.remove();grid.querySelector('.ed-frontpage-brief')?.remove();lead.classList.remove('ed-has-cover','ed-feature-hero');
          kicker.textContent='오늘의 학습';todayHeading.textContent='오늘의 학습';todayCopy.textContent=copy;
          renderedDate='';
        }
        function updateHomeLesson(force){
          const d=dateKst();if(!force&&d===seenLessonDate)return;
          const seq=++editionSeq;seenLessonDate=d;
          todayLine.dateTime=d;todayLine.textContent=d.replace(/-/g,'.')+' '+weekdayFmt.format(new Date(d+'T00:00:00+09:00'));
          if (renderedDate && renderedDate!==d) clearFrontpage('오늘 공개된 교안을 확인하는 중입니다.');
          fetch(new URL('data/home-lesson.json',base),{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error('manifest');return r.json()}).then(meta=>{
            if(seq!==editionSeq||d!==dateKst())return;
            const validManifest=meta?.schema==='fire-quiz/home-lesson@1';
            renderNewspaperArchive(validManifest?meta:null,d);
            const row=validManifest ? (meta.featured?.[d]||meta.lessons?.[d]) : null;
            const href=localAsset(row?.href,/^(?:study\.html|special\/[a-z0-9-]+\.html|regular\/(?:v5-l001|(?:12w-d|renew-|pe-r20261229-d)(?:0[1-9]|[1-6]\d|7[0-2]))\.html)(?:#[a-zA-Z0-9_-]+)?$/);
            if(!href||typeof row.title!=='string'||!row.title.trim()){
              clearFrontpage('오늘 공개된 교안이 아직 없습니다.');return;
            }
            renderedDate=d;
            lead.classList.toggle('ed-feature-hero',row.coverStyle==='editorial-hero');
            kicker.textContent=row.kind==='특별강의'?'오늘의 특별강의':row.kind==='정규 1강 시험 게시'?'정규 1강 · 시험 게시':row.kind==='12주 제1강'?'12주 과정 · 제1강':'오늘의 정규 강의';
            todayHeading.textContent=row.title.trim().slice(0,120);
            const alt=typeof row.alt==='string'?row.alt.trim().slice(0,170):'';
            const custom=typeof row.summary==='string'?row.summary.trim().slice(0,240):'';
            const sentence=t=>t+(/[.?!。]$/.test(t)?'':'.');
            todayCopy.textContent=custom||row.title.trim().slice(0,120)+'의 핵심 원리와 적용 조건을 교안에서 확인합니다.';
            todaySpecial=embeddedLessonId(row.href);syncTodayLessonLink();
            let read=lead.querySelector('.ed-frontpage-read');
            if(!read){
              read=document.createElement('a');read.className='ed-frontpage-read';read.textContent='교안 읽기';
              lead.querySelector('.ed-primary-actions').prepend(read);
            }
            read.href=todaySpecial?embeddedLessonURL(todaySpecial):href.href;
            const previous=grid.querySelector('.ed-today-figure');
            grid.querySelector('.ed-frontpage-brief')?.remove();
            const src=localAsset(row.image,/^assets\/(?:study|home-lesson)\/[a-zA-Z0-9/_-]+\.(?:svg|webp|png|jpe?g)$/i);
            if(src&&previous?.querySelector('img')?.src===src.href)return;
            previous?.remove();lead.classList.remove('ed-has-cover');
            const caption=alt?'그림에서 볼 것: '+sentence(alt):'교안의 대표 삽화입니다.';
            const textBrief=()=>{
              if(!alt)return;
              const note=document.createElement('p');note.className='ed-frontpage-brief';note.textContent=sentence(alt);todayCopy.after(note);
            };
            if(!src){textBrief();return;}
            const fig=document.createElement('figure');fig.className='ed-today-figure';
            const img=document.createElement('img');img.alt=alt||row.title;img.decoding='async';img.fetchPriority='high';
            const cap=document.createElement('figcaption');cap.textContent=caption;
            img.addEventListener('error',()=>{if(!fig.isConnected)return;fig.remove();lead.classList.remove('ed-has-cover');textBrief();},{once:true});
            fig.append(img,cap);grid.append(fig);lead.classList.add('ed-has-cover');img.src=src.href;
          }).catch(()=>{if(seq!==editionSeq||d!==dateKst()||renderedDate===d)return;clearFrontpage('오늘 교안 정보를 확인하지 못했습니다.');});
        }
        updateHomeLesson(true);
        window.addEventListener('pageshow',()=>updateHomeLesson(false));
        document.addEventListener('visibilitychange',()=>{if(!document.hidden)updateHomeLesson(true);});
        overview.append(lead,today);
        const rec=document.querySelector('#learning-record');if(rec)rec.insertBefore(hero,stats);
        else overview.append(hero);
        const next=today.querySelector('.hm-next');const list=today.querySelector('#hmItems');
        if(next&&list)list.before(next);
      }
      if(stats&&location.hash==='#learning-record')requestAnimationFrame(()=>document.querySelector('#learning-record')?.scrollIntoView());

      const pct=document.querySelector('#hmRingPct');
      if(pct){
        const bar=document.createElement('progress');bar.className='ed-goal';bar.max=100;bar.setAttribute('aria-label','오늘 공부시간 목표 진행률');
        pct.closest('.hm-hero-main').querySelector('.hm-hero-txt').append(bar);
        const update=()=>{const n=Number((pct.textContent.match(/\d+/)||[0])[0]);bar.value=Math.max(0,Math.min(100,n));};
        update();new MutationObserver(update).observe(pct,{childList:true,subtree:true,characterData:true});
      }
    }
    if (comic) {
      const list=document.getElementById('pvList');
      if(list && !list.querySelector('.ed-comic-library')) {
        const lead=document.createElement('header');lead.className='ed-comic-library';
        const title=document.createElement('b');title.textContent='웹툰 서가';
        const copy=document.createElement('span');copy.textContent='요일을 고르고 표지를 누르면 작품과 회차를 볼 수 있어요.';
        lead.append(title,copy);list.prepend(lead);
      }
    }
    if (here==='study.html') {
      const main=document.querySelector('main');
      if(main) {
        initEmbeddedLessons(main);

        const toolsFold=document.createElement('details');toolsFold.className='ed-legacy-study-tools';
        const toolsLabel=document.createElement('summary');toolsLabel.textContent='교안 검색';toolsFold.append(toolsLabel);
        const putStudyBar=()=>{
          const studybar=main.querySelector(':scope > .fx5-studybar');
          if(studybar){studybar.before(toolsFold);toolsFold.append(studybar);return true;}
          return false;
        };
        if(!putStudyBar()){
          const toolsObserver=new MutationObserver(()=>{if(putStudyBar())toolsObserver.disconnect();});
          toolsObserver.observe(main,{childList:true});
        }
        const shell=document.createElement('details');shell.className='ed-study-toc';
        const label=document.createElement('summary');label.textContent='이 강의 목차';
        const ol=document.createElement('ol');shell.append(label,ol);
        const toolbar=document.createElement('div');toolbar.className='ed-read-tools';
        const focus=document.createElement('button');focus.type='button';focus.className='ed-focus-btn';focus.textContent='집중 읽기';focus.setAttribute('aria-pressed','false');toolbar.append(focus);
        focus.addEventListener('click',()=>{
          let on=root.classList.toggle('ed-focus');
          focus.setAttribute('aria-pressed',String(on));focus.textContent=on?'집중 읽기 끝내기':'집중 읽기';
        });
        const archive=main.querySelector('.sim-hub-bar');
        if(archive){
          const item=document.createElement('a');item.href=archive.getAttribute('href');item.textContent='시뮬 보관함';
          toolbar.append(item); archive.replaceWith(toolbar);
        } else main.prepend(toolbar);
        toolbar.insertAdjacentElement('afterend',shell);
        const media=matchMedia('(min-width: 1100px)');
        shell.open=media.matches;
        const syncOpen=e=>{shell.open=e.matches;const old=main.querySelector('#fx5TocHost details');if(old)old.open=e.matches;}; if(media.addEventListener)media.addEventListener('change',syncOpen);
        let lastPanel=null,lastHeads=null,activeToc=null,queued=false;
        function decorate(panel) {
          panel.querySelectorAll('a.sim-jump[href],a[href^="sims/"][data-sim-round]').forEach(a=>{
            if(a.dataset.edEmbed)return;
            const u=new URL(a.href);if(u.origin!==location.origin||!u.pathname.includes('/sims/')||!u.pathname.endsWith('.html'))return;
            a.dataset.edEmbed='1';
            const group=document.createElement('details');group.className='ed-inline-sim';
            const t=document.createElement('summary');t.textContent='이 절에서 시뮬레이션 열기';
            const body=document.createElement('div');group.append(t,body);
            a.insertAdjacentElement('afterend',group);
            group.addEventListener('toggle',()=>{
              if(group.open&&!body.firstChild){
                const frame=document.createElement('iframe');frame.title='교안 절의 시뮬레이션'; frame.src=u.href;
                frame.allowFullscreen=true; frame.setAttribute('allow','fullscreen');body.append(frame);
              }
            });
          });
        }
        function update(){
          queued=false;
          // Legacy rounds use hidden and .hidden; this never chooses a different date.
          const p=main.querySelector('.round-panel:not([hidden]):not(.hidden)');
          if(!p){shell.hidden=true;return;}
          const heads=[...p.querySelectorAll('h2,h3')].filter(x=>x.textContent.trim()&&!x.closest('details,.fx-ln-post')).slice(0,32);
          const sig=heads.map(x=>x.textContent.trim()).join('|');
          const legacyToc=main.querySelector('#fx5TocHost');
          const legacyDetails=legacyToc&&legacyToc.querySelector('details');
          if(legacyDetails && legacyToc.parentElement!==main) {
            shell.after(legacyToc);
            legacyToc.classList.add('ed-canonical-toc');
          }
          if(legacyDetails&&legacyDetails!==activeToc){legacyDetails.open=activeToc?activeToc.open:media.matches;activeToc=legacyDetails;}
          shell.hidden=!!legacyDetails||!heads.length;
          if(p!==lastPanel||sig!==lastHeads){
            lastPanel=p;lastHeads=sig;ol.replaceChildren();
            heads.forEach((head,i)=>{
              const li=document.createElement('li');const a=document.createElement('a');
              if(!head.id)head.id='ed-lesson-'+(p.dataset.roundId||'day')+'-'+(i+1);
              a.href='#'+head.id; a.textContent=head.textContent.trim().replace(/\s+/g,' ');
              a.addEventListener('click',()=>{if(!media.matches)shell.open=false;});
              li.append(a);ol.append(li);
            });
          }
          decorate(p);
        }
        const observer=new MutationObserver(mutations=>{
          if(!mutations.some(m=>m.target===main||m.target.closest?.('.round-panel,#fx5TocHost')))return;
          if(!queued){queued=true;requestAnimationFrame(update);}
        });
        observer.observe(main,{subtree:true,childList:true,attributes:true,attributeFilter:['hidden']});
        update();
      }
    }
    return true;
  }

  function boot() {
    initTheme();
    initModelToggle();
    syncCountLabels();
    watchProgress();
    initStudyTimer();   // 탭바의 초소형 공부 타이머 — 복제(initStickyNav) 전에 넣어야 고정 탭바에도 함께 복사된다
    initCalc();         // 🧮 계산기 버튼도 같은 이유로 복제 전에 넣는다
    initAIHub();        // 💡 AI 해설 모음 버튼 — 🧮 옆(고정 탭바에도 함께 복제된다)
    if (!initEditorialUI()) initSimNav(); // legacy fallback
    initStudySections(); // 📚 오늘의 공부 해당 절 보기 — 해설 옆 칩 + 모달
    initAIExplain();    // 💡 추가 AI 해설 요청·📖 AI 답변 보기 (문제가 그려진 뒤 MutationObserver 가 채운다)
    initErrorReport();  // ⚠️ 오류 신고 — 문제 카드마다 작은 버튼(Phase 4)
    initInspection();   // 📋 검수표 — 하단 제작·검수 이력 옆 공통 모달(자동 배치)
    initWebtoonPilotLink(); // 🎨 요일별 3컷 시안 보기 — 회차를 갈아도 빠지지 않게(복제 전에 넣는다)
    initHideNumbers();   // 🙈 핵심 수치 가리기 — 교안 상단 암기 토글 (2026-12-08 3차)
    initClauseBadges();  // § 조문 뱃지 → NFTC 원문 팝업 (2026-12-08 3차)
    initGridTables();    // 📊 수치 비교표는 폰에서도 한 표로 (2026-12-10)
    initJumpButtons();   // ⬆⬇ 맨 위·맨 아래 — 전 페이지 공통 (2026-12-10)
    initFlashcards();    // ⚡ 30초 암기 카드 + 오답 약점 표시 (2026-12-08 4차)
    initStickyNav();
    initHistoryFeedback();
    // 2026-12-23: 사용자가 필기 중 좌우 탭 전환을 원하지 않음. 자동 스와이프 내비게이션은 비활성화한다. 세로 스크롤·펜·탭 클릭은 별도 핸들러 유지.
    initStudyTrackerLink(); // ⏱️ 공부시간 탭 — 오프라인일 때 안내 (2026-12-10)
    initRadio();
    initNavMore();      // 폰 상단 탭 1줄 + ⋯ 더보기 — 탭 주입이 끝난 뒤(2026-12-13)
    // 폰트·이미지 로드 후 한 번 더(진행 바 초기값)
    window.setTimeout(function () { syncProgress(); syncCountLabels(); }, 300);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();

  // 페이지 스크립트가 필요하면 직접 호출할 수 있게 노출
  window.fxSetRing = setRing;
  window.fxSyncProgress = syncProgress;
})();

/* ============================================================
   PWA — 홈 화면 앱 설치(manifest) + 오프라인 캐시(서비스 워커)
   ------------------------------------------------------------
   이 파일은 모든 학습 페이지가 불러오므로, 페이지마다 head 태그를
   일일이 넣지 않아도 되게 여기서 한 번만 처리한다.
   · manifest / apple-touch-icon / theme-color 가 없으면 자동으로 붙인다
     (생성기로 새로 만든 페이지에도 그대로 적용된다)
   · sw.js 를 등록해 HTML·JS·CSS 는 온라인일 때 항상 최신,
     라디오·웹툰은 오프라인에서도 열리게 한다
   페이지 고유 로직·레이아웃은 건드리지 않는다.
   ============================================================ */
(function () {
  "use strict";
  try {
    var head = document.head || document.getElementsByTagName("head")[0];
    if (head) {
      var base = document.baseURI || location.href;
      if (!head.querySelector('link[rel="manifest"]')) {
        var lm = document.createElement("link");
        lm.rel = "manifest";
        lm.href = new URL("manifest.json", base).href;
        head.appendChild(lm);
      }
      if (!head.querySelector('link[rel="apple-touch-icon"]')) {
        var la = document.createElement("link");
        la.rel = "apple-touch-icon";
        la.href = new URL("icons/apple-touch-icon.png", base).href;
        head.appendChild(la);
      }
      if (!head.querySelector('meta[name="theme-color"]')) {
        var mt = document.createElement("meta");
        mt.name = "theme-color";
        mt.content = "#F4F6FA";
        head.appendChild(mt);
      }
    }

    if (!("serviceWorker" in navigator)) return;

    function register() {
      var base = document.baseURI || location.href;
      navigator.serviceWorker
        .register(new URL("sw.js", base).href, { scope: "./", updateViaCache: "none" })
        .then(function (reg) {
          window.__fxPWA = reg;
          // Browser navigation checks for SW updates; the worker still fetches lesson data from the network.
          /* 새 버전이 설치되면 알린다 — 워커가 skipWaiting 으로 바로 활성화되므로
             이미 열어 둔 탭은 옛 JS 로 계속 돌 수 있다(2026-12-10). */
          var hadController = !!navigator.serviceWorker.controller;
          reg.addEventListener("updatefound", function () {
            var nw = reg.installing;
            if (!nw) return;
            nw.addEventListener("statechange", function () {
              if (nw.state === "installed" && hadController) showUpdateBanner();
            });
          });
          navigator.serviceWorker.addEventListener("controllerchange", showUpdateBanner);
        })
        .catch(function () { /* 파일(file://)·미지원 브라우저는 조용히 넘어간다 */ });
    }

    /* 새 버전 안내 배너 — 한 번만 띄운다 */
    function showUpdateBanner() {
      if (document.getElementById("fxUpdBanner")) return;
      var b = document.createElement("div");
      b.id = "fxUpdBanner";
      b.setAttribute("role", "status");
      b.style.cssText = [
        "position:fixed", "left:12px", "right:12px", "bottom:calc(12px + env(safe-area-inset-bottom,0px))",
        "z-index:9999", "display:flex", "align-items:center", "gap:10px", "padding:10px 12px",
        "border-radius:12px", "background:#111826", "color:#fff", "font:600 13px/1.4 system-ui,sans-serif",
        "box-shadow:0 8px 24px rgba(8,14,28,.32)"
      ].join(";");
      var t = document.createElement("span");
      t.style.flex = "1";
      t.textContent = "새 버전이 있습니다. 새로고침하면 반영됩니다.";
      var go = document.createElement("button");
      go.type = "button";
      go.textContent = "새로고침";
      go.style.cssText = "flex:0 0 auto;padding:7px 12px;border-radius:9px;border:0;background:#4c7ef3;color:#fff;font:700 13px system-ui,sans-serif";
      go.onclick = function () { location.reload(); };
      var x = document.createElement("button");
      x.type = "button";
      x.setAttribute("aria-label", "닫기");
      x.textContent = "✕";
      x.style.cssText = "flex:0 0 auto;padding:6px 8px;border:0;background:transparent;color:#aab6cc;font:700 13px system-ui,sans-serif";
      x.onclick = function () { b.remove(); };
      b.appendChild(t); b.appendChild(go); b.appendChild(x);
      document.body.appendChild(b);
    }

    if (document.readyState === "complete") register();
    else window.addEventListener("load", register);

    // 오프라인에 다녀왔을 때: 다음 접속에서 최신본을 받도록 워커 갱신
    window.addEventListener("online", function () {
      try { window.__fxPWA && window.__fxPWA.update(); } catch (e) {}
    });
  } catch (e) {}
})();

/* ============================================================
   5차 대개편(2026-12-09) — 전 탭 공통 도구
   · FX5.search(input, items, opts): 키워드로 목록을 거르고 맞은 곳을 표시
   · FX5.clauses(text): 해설에서 'NFTC 203 2.4.3' 같은 근거 조항 번호만 뽑는다
   · FX5.debounce / FX5.hl
   ============================================================ */
(function () {
  "use strict";
  if (window.FX5) return;

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* 키워드 정규화 — 공백·대소문자·가운뎃점 차이를 무시한다 */
  function norm(s) {
    return String(s == null ? "" : s).toLowerCase().replace(/[\s·・,]/g, "");
  }

  /* 맞은 글자를 <mark class="fx5-search-hit"> 로 감싼다(이미 감싼 곳은 건드리지 않는다) */
  function hl(text, q) {
    var s = String(text == null ? "" : text);
    if (!q) return s;
    var n = norm(q);
    if (n.length < 1) return s;
    var out = "", i = 0, low = s.toLowerCase(), ln = low.replace(/[\s·・,]/g, "");
    var map = [], k = 0;
    for (var idx = 0; idx < s.length; idx++) {
      if (!/[\s·・,]/.test(s.charAt(idx))) { map[k++] = idx; }
    }
    var pos = ln.indexOf(n);
    if (pos < 0) return s;
    var start = map[pos], end = map[pos + n.length - 1] + 1;
    out = esc(s.slice(0, start)) + '<mark class="fx5-search-hit">' + esc(s.slice(start, end)) + "</mark>" + esc(s.slice(end));
    return out;
  }

  /* 목록 거르기
     opts.text(item) → 검색 대상 글자
     opts.onHit(item, on) → 표시/숨김 방식(기본: data-fx5-filtered + hidden)
     opts.mark(item, html) → 맞은 글자 표시(넣지 않으면 하지 않는다) */
  function search(input, items, opts) {
    opts = opts || {};
    var list = typeof items === "function" ? items() : items;
    var box = input && input.closest ? input.closest(".fx5-search-box") : null;
    var count = opts.count || null;

    function run() {
      var q = String(input.value || "").trim();
      if (box) box.classList.toggle("has-q", !!q);
      var shown = 0, all = list.length;
      for (var i = 0; i < all; i++) {
        var it = list[i];
        var node = typeof opts.node === "function" ? opts.node(it) : it.node;
        if (!node) continue;
        var text = opts.text ? opts.text(it) : (node.textContent || "");
        var hit = !q || norm(text).indexOf(norm(q)) > -1;
        if (hit) shown++;
        if (typeof opts.onHit === "function") opts.onHit(it, hit, q);
        else {
          if (hit) { node.removeAttribute("data-fx5-filtered"); node.hidden = false; }
          else { node.setAttribute("data-fx5-filtered", "1"); }
        }
        if (opts.mark && node) {
          var slot = opts.markSlot ? node.querySelector(opts.markSlot) : null;
          if (slot) slot.innerHTML = q ? hl(text, q) : slot.getAttribute("data-fx5-raw") || slot.innerHTML;
        }
      }
      if (count) {
        count.innerHTML = q ? "<b>" + shown + "</b>/" + all + "건" : all + "건";
      }
      if (opts.none) opts.none.classList.toggle("on", !!q && shown === 0);
      if (typeof opts.after === "function") opts.after(shown, q);
    }

    input.addEventListener("input", run);
    input.addEventListener("search", run);
    var clear = box ? box.querySelector(".fx5-search-clear") : null;
    if (clear) clear.addEventListener("click", function () { input.value = ""; run(); input.focus(); });
    run();
    return run;
  }

  /* 해설에서 근거 조항 번호만 — "NFTC 203 2.4.3", "NFPC 108 4.2.1", "§ 5.7" */
  var CLAUSE_RE = /(?:NFTC|NFPC|NFSC)\s*\d{3}[A-Z]?(?:\s*\d+(?:\.\d+)*)?|(?:제\s*)?\d+(?:\.\d+){1,4}\s*조?/g;
  function clauses(text) {
    var s = String(text == null ? "" : text)
      .replace(/<[^>]+>/g, " ")
      .replace(/&nbsp;/g, " ");
    var out = [], seen = {};
    var m;
    CLAUSE_RE.lastIndex = 0;
    while ((m = CLAUSE_RE.exec(s))) {
      var v = m[0].replace(/\s+/g, " ").trim();
      if (/^\d+(\.\d+){1,4}$/.test(v) && v.split(".").length < 3) continue;
      if (v.length > 26) continue;
      if (seen[v]) continue;
      seen[v] = 1;
      out.push(v);
      if (out.length >= 10) break;
    }
    return out;
  }

  function debounce(fn, ms) {
    var t = 0;
    return function () {
      var a = arguments, self = this;
      clearTimeout(t);
      t = setTimeout(function () { fn.apply(self, a); }, ms || 120);
    };
  }

  /* ── 복습 카드: '근거 조항만 먼저 → 전체 해설' (2026-12-09 5차 23번) ──
     index.html · pe.html 의 reviewCardHtml 이 만든 두 버튼을 문서 하나로 받는다. */
  document.addEventListener("click", function (ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var cb = t.closest("[data-rev-clauses]");
    if (cb) {
      ev.preventDefault();
      var i = cb.getAttribute("data-rev-clauses");
      var box = document.getElementById("rev-cl-" + i);
      var on = cb.getAttribute("aria-pressed") !== "true";
      cb.setAttribute("aria-pressed", on ? "true" : "false");
      cb.classList.toggle("on", on);
      if (box) {
        if (!box.getAttribute("data-filled")) {
          var exp = document.getElementById("rev-exp-" + i);
          var list = [];
          try {
            var given = JSON.parse(box.getAttribute("data-clause-ref") || "[]");
            if (Array.isArray(given)) list = given.filter(function (x) { return x != null && String(x).trim(); });
          } catch (e) { list = []; }
          if (!list.length) list = clauses(exp ? exp.textContent : "");
          box.innerHTML = list.length
            ? list.map(function (c) { return "<span>" + esc(c) + "</span>"; }).join("")
            : '<span style="opacity:.65">해설에 조항 번호가 없습니다 — 기준 이름으로 찾아보세요</span>';
          box.setAttribute("data-filled", "1");
        }
        box.classList.toggle("on", on);
      }
      return;
    }
    var eb = t.closest("[data-rev-explain]");
    if (eb) {
      ev.preventDefault();
      var j = eb.getAttribute("data-rev-explain");
      var ex = document.getElementById("rev-exp-" + j);
      var opened = eb.getAttribute("aria-expanded") === "true";
      eb.setAttribute("aria-expanded", opened ? "false" : "true");
      eb.classList.toggle("on", !opened);
      if (ex) ex.classList.toggle("is-gated", opened);
      if (!opened) {
        try { ex.scrollIntoView({ behavior: "smooth", block: "nearest" }); } catch (e) {}
      }
    }
  }, true);

  /* ══ 회차 목록 — 가로 칩 줄을 세로 접이식 목록으로 (2026-12-09) ══════════
     대상: #roundChips (오늘의 공부·화안기·기술사·서술형·계산기의 회차 칩),
           .ep-tabs    (라디오 회차 탭)
     칩 버튼은 페이지가 만든 그대로 두고 **앞에 토글 한 줄만** 붙인다.
       · 칩을 옮기거나 새로 만들지 않는다 → 페이지의 onclick·리스너·aria 그대로
       · 접힌 상태 = 토글 줄만 (지금 회차 표시) / 펼치면 세로 목록
       · 페이지가 innerHTML 로 칩을 다시 그리면 MutationObserver 가 토글을 다시 붙인다 */
  var rtOpenState = {};
  var rtBound = [];

  function rtKey(box) {
    return box.id || String(box.className || "ep-tabs").replace(/\s+/g, ".");
  }
  function rtHead(box) {
    var n = box.firstElementChild;
    return n && n.classList && n.classList.contains("rt-toggle") ? n : null;
  }
  function rtChips(box) {
    var out = [];
    for (var i = 0; i < box.children.length; i++) {
      var n = box.children[i];
      if (!n.classList || n.classList.contains("rt-toggle")) continue;
      if (n.matches(".round-chip, .ep-tab")) out.push(n);
    }
    return out;
  }
  function rtIsOn(c) {
    return c.classList.contains("active") || c.classList.contains("on");
  }
  /* 지금 회차 이름 — "2026-12-09 · 자동화재탐지설비 · 교재" · "11편 · 2026-12-09" */
  function rtCurrent(chips) {
    for (var i = 0; i < chips.length; i++) {
      var c = chips[i];
      if (!rtIsOn(c)) continue;
      var labelled = String(c.getAttribute("data-label") || "").trim();
      if (labelled) return labelled;
      var cnt = c.querySelector(".cnt");
      var cntTxt = cnt ? String(cnt.textContent || "").replace(/\s+/g, "").trim() : "";
      /* 첫 글자 노드 = 회차/날짜 부분 ("2026-12-09" · "2026-12-09 저녁") */
      var first = "";
      for (var n = c.firstChild; n; n = n.nextSibling) {
        if (n.nodeType === 3 && String(n.textContent || "").trim()) { first = String(n.textContent).trim(); break; }
        if (n.nodeType === 1) break;
      }
      var rtEl = c.querySelector(".rt-t");
      var rtTxt = rtEl ? String(rtEl.textContent || "").trim() : "";
      var parts = [];
      if (first) parts.push(first);
      else {
        var ds = String(c.getAttribute("data-round") || c.getAttribute("data-ep") || "").trim();
        if (ds) parts.push(ds);
      }
      if (rtTxt) parts.push(rtTxt);
      var out = parts.join(" · ");
      if (cntTxt && cntTxt !== out) {
        out = /^[\d\s,]+$/.test(cntTxt) ? out + " (" + cntTxt + ")" : (out ? out + " · " + cntTxt : cntTxt);
      }
      if (out) return out;
    }
    return "";
  }
  function rtRefresh(box) {
    var head = rtHead(box);
    if (!head) return;
    var chips = rtChips(box);
    var now = head.querySelector(".rt-now");
    var lab = rtCurrent(chips);
    if (now && now.textContent !== lab) now.textContent = lab;
    var n = head.querySelector(".rt-n");
    var nt = chips.length ? chips.length + "개" : "";
    if (n && n.textContent !== nt) n.textContent = nt;
  }
  function rtSetOpen(box, on) {
    var head = rtHead(box);
    box.classList.toggle("is-open", !!on);
    if (head) {
      var v = on ? "true" : "false";
      if (head.getAttribute("aria-expanded") !== v) head.setAttribute("aria-expanded", v);
    }
    rtOpenState[rtKey(box)] = !!on;
    if (on) {
      var act = box.querySelector(".round-chip.active, .ep-tab.on");
      if (act && act.scrollIntoView) {
        try { act.scrollIntoView({ block: "nearest" }); } catch (e) {}
      }
    }
  }
  function rtSync(box) {
    if (!box || !box.children) return;
    var chips = rtChips(box);
    var head = rtHead(box);
    if (!chips.length) {
      box.classList.remove("is-vlist", "is-open");
      if (head && head.parentNode) head.parentNode.removeChild(head);
      return;
    }
    box.classList.add("is-vlist");
    if (!head) {
      head = document.createElement("button");
      head.type = "button";
      head.className = "rt-toggle";
      head.setAttribute("aria-expanded", "false");
      head.setAttribute("aria-label", "회차 목록 열기");
      head.innerHTML =
        '<span class="rt-ic" aria-hidden="true">📑</span>' +
        '<span class="rt-lb">회차 목록</span>' +
        '<span class="rt-now"></span>' +
        '<span class="rt-n"></span>' +
        '<span class="rt-caret" aria-hidden="true">▾</span>';
      head.addEventListener("click", onRtToggle.bind(null, box));
      box.insertBefore(head, box.firstChild);
      rtSetOpen(box, !!rtOpenState[rtKey(box)]);
    }
    /* 라디오 — 칩 title("11편 · 2026-12-09 · 제목" 또는 "4편 · 2026-12-02 — 제목")에서
       제목 한 줄을 붙인다. 교안(study)은 같은 회차 패널의 h1/em 에서 설비 이름을 가져온다. */
    chips.forEach(function (c) {
      if (c.querySelector(".rt-t")) return;
      var sp = document.createElement("span");
      sp.className = "rt-t";
      var title = "";
      if (c.classList.contains("ep-tab")) {
        title = String(c.getAttribute("title") || "").trim()
          .replace(/^\s*\d+\s*편\s*[·—\-]?\s*/, "")
          .replace(/^\d{4}-\d{2}-\d{2}\s*[·—\-]?\s*/, "")
          .trim();
      } else {
        var rid = String(c.getAttribute("data-round") || "");
        if (rid) {
          var panel = document.querySelector('.round-panel[data-round-id="' + rid.replace(/"/g, '\\"') + '"]');
          if (panel && panel.getAttribute("data-chip-title")) {
            title = panel.getAttribute("data-chip-title");
          }
          var h1 = !title && panel ? panel.querySelector(".ch-cover h1, h1") : null;
          if (h1) {
            var em = h1.querySelector("em");
            title = (em ? em.textContent : h1.textContent) || "";
            title = String(title).replace(/\s+/g, " ").trim();
          }
        }
      }
      if (!title) return;
      sp.textContent = title;
      c.insertBefore(sp, c.querySelector(".cnt"));
    });
    rtRefresh(box);
  }
  function onRtToggle(box, ev) {
    ev.preventDefault();
    var on = !box.classList.contains("is-open");
    rtSetOpen(box, on);
    var head = rtHead(box);
    if (head) head.setAttribute("aria-label", on ? "회차 목록 접기" : "회차 목록 열기");
  }
  function rtBind(box) {
    if (!box || rtBound.indexOf(box) >= 0) return;
    rtBound.push(box);
    rtSync(box);
    if (!window.MutationObserver) return;
    var queued = false;
    var mo = new MutationObserver(function () {
      if (queued) return;
      queued = true;
      requestAnimationFrame(function () {
        queued = false;
        rtSync(box);
      });
    });
    /* 칩 다시 그리기(childList) + 선택 회차 바뀜(class)만 본다 */
    mo.observe(box, { childList: true, attributes: true, attributeFilter: ["class", "aria-selected"] });
  }
  function rtInit(root) {
    var scope = root && root.querySelectorAll ? root : document;
    var boxes = scope.querySelectorAll("#roundChips, .ep-tabs, .round-tabs");
    for (var i = 0; i < boxes.length; i++) rtBind(boxes[i]);
    if (root && root.matches && root.matches("#roundChips, .ep-tabs, .round-tabs")) rtBind(root);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", rtInit);
  else rtInit();
  window.addEventListener("load", rtInit);

  window.FX5 = { version: "5.1", search: search, clauses: clauses, hl: hl, norm: norm, esc: esc, debounce: debounce, roundList: rtInit };
})();

/* ══════════════════════════════════════════════════════════════════
   2026-12-14 · 강의교안 S펜 필기 (fx-pen) — 삼성노트식
   ──────────────────────────────────────────────────────────────────
   윤인수 님 요청(갤탭 실사용 · 12-14 여러 차례):
     ① 필기 모드를 꺼도(✕) 그린 획이 **화면에 그대로** 남는다. ✕ 는 도구 바만 닫는다.
        오직 👁 를 눌렀을 때만 필기가 숨는다.
     ② 두 손가락 핀치로 교안을 확대·축소 — 배율이 바뀌어도 획은 글 위에 그대로.
     ③ 손바닥 방지 — 펜이 닿아 있는 동안(과 직후) 손바닥 터치는 긋지도, 화면을
        넘기지도 않는다.
     ④ 펜·형광펜으로 긋고 끝에서 0.5초 머무르면 반듯한 직선으로 보정.
     ⑤ S펜 사이드 버튼(배럴)을 누른 채 그으면 **지우개**. 누르고 한 번 톡 치면
        (필기 모드가 꺼져 있을 때) 필기 모드가 바로 켜지고, 브라우저 우클릭 메뉴는 뜨지 않는다.
        ※ 2026-12-14(3차) 갤탭 — S펜 더블탭으로 필기 모드를 케던 길은 없앴다.
          삼성 노트가 열리는 시스템 단축키와 부딪혔기 때문. 필기 모드는 ✏️ 버튼으로만.
     ⑥ 펜 4종(볼펜 · 캘리그래피 · 형광펜 · 직선) + 굵기 슬라이더(0.5~30px) + 즐겨찾기 4종.
        도구·색·굵기는 ✕ 로 닫아도 기억한다(localStorage).
     ⑦ 손가락은 레이어를 100% 통과한다 — 필기 모드에서도 한 손가락 스크롤과 두 손가락
        핀치 줌이 브라우저 기본 그대로 돈다(커스텀 두 손가락 가로채기 없음).
        레이어는 S펜(pen·eraser)이 호버하거나 닿는 동안에만 펜을 받는다(armPen).

   · 그리는 것 — pointerType 'pen' 과 마우스만. 손가락 한 개는 긋지 않는다(레이어를 통과).
   · 기억하는 자리 — 좌표를 블록 안의 비율(0~1)로 적어, 화면 폭·확대 배율이 바뀌어도
     획이 그 블록에 붙어 함께 움직인다.
   · 저장 — localStorage(fx_pen_v1) + Supabase quiz_sync(yooninsu1_study_pen_v1).
   ══════════════════════════════════════════════════════════════════ */
(function () {
  "use strict";
  if (window.FXPen) return;
  var penPage = location.pathname.split("/").pop() || "index.html";
  var objectivePen = /^objective\.html$/.test(penPage);
  var quizPen = objectivePen || /^(index|pe|essay|review|calc)\.html$/.test(penPage);
  var root = quizPen ? document.querySelector(objectivePen ? "#oq-main" : "main.container") :
    (document.querySelector(".round-panel .ch-sec") ? document.querySelector(".round-panel") : (penPage==="study.html" ? document.querySelector("main") : null));
  if (!root) return;
  var PANEL_SEL = objectivePen ? "fieldset.oq-question[data-key], #oq-main .oq-review-panel[data-key]" : !quizPen || penPage === "calc.html" ? ".round-panel[data-round-id]" :
    'main .card[id^="q-card-"], main .card[id^="rev-card-"][data-key], #essayWrap .essay-card[data-key], #essayWrap .essay-writing-page[data-key]';
  // Quiz notes live on this device in an independent store; never touch study ink or quiz answers.
  var LS = quizPen ? "fx_quiz_pen_v1" : "fx_pen_v1";
  var embedPen=null, bindEmbeddedPointer=null, settleInkPointer=null, syncPalmGuards=null;
  var EMBED_PANELS=".lesson-page[id], main > section[id], .lesson-check[id], .lesson-check .lc-item[id]";
  // Nested overflow containers become independent gesture targets in mobile
  // browsers. Static learning content is writable; real controls stay native.
  var INK_RAILS="table,.sp-table,.depth-table,.tbl-scroll,.mb-scroll,.mb-fig-scroll,[class*=table-scroll],.sp02-figure-scroll,[class*=figure-scroll],.formula,pre,p:has(>math[display=block]),div:has(>math[display=block]),math[display=block],.math.display";
  function mountEmbeddedInk(frame, lesson) {
    if(quizPen || penPage!=="study.html" || !frame.matches("iframe.ed-special-frame"))return;
    var doc=frame.contentDocument;
    if(!doc || !doc.querySelector(EMBED_PANELS))return;
    if(!bindEmbeddedPointer || (embedPen && embedPen.doc===doc))return;
    if(embedPen){
      if(settleInkPointer)settleInkPointer();
      embedPen.events.abort();embedPen.observer.disconnect();
    }
    var events=new AbortController(), observer=new ResizeObserver(drawLater);
    embedPen={frame:frame,doc:doc,lesson:lesson,events:events,observer:observer};
    var inkStyle=doc.createElement("style");
    inkStyle.textContent="html.fx-embedded-ink :is("+EMBED_PANELS+"){touch-action:pan-x pan-y pinch-zoom;-webkit-user-select:none;user-select:none}"+
      "html.fx-embedded-ink.fx-stylus-gesture :is("+EMBED_PANELS+"){touch-action:none}"+
      "html.fx-embedded-ink :is("+EMBED_PANELS+") :is("+INK_RAILS+"):not(.sim-wrap,[data-simulator],.sim-wrap *,[data-simulator] *){touch-action:pan-x pan-y pinch-zoom!important}"+
      "html.fx-embedded-ink.fx-stylus-gesture :is("+EMBED_PANELS+") :is("+INK_RAILS+"):not(.sim-wrap,[data-simulator],.sim-wrap *,[data-simulator] *){touch-action:none!important}"+
      "html.fx-embedded-ink :is(input,textarea,[contenteditable]:not([contenteditable=false])){user-select:text}";
    doc.head.append(inkStyle);
    doc.documentElement.classList.toggle("fx-embedded-ink",penArmAllowed());
    bindEmbeddedPointer(doc,frame,events.signal);
    // The parent page stays open when the lesson iframe is rebuilt.
    doc.defaultView?.addEventListener("pagehide",function(){
      if(embedPen?.doc===doc && settleInkPointer)settleInkPointer();
    },{signal:events.signal});
    var main=doc.querySelector("main");if(main)observer.observe(main);
    doc.addEventListener("scroll",function(){drawLater();},{capture:true,passive:true,signal:events.signal});
    drawLater();
  }
  function frameOffset(frame) {
    var r=frame.getBoundingClientRect();
    return {x:r.left+frame.clientLeft,y:r.top+frame.clientTop};
  }
  function inkRect(node) {
    var r=node.getBoundingClientRect();
    if(!embedPen || node.ownerDocument!==embedPen.doc)return r;
    var off=frameOffset(embedPen.frame);
    return {left:r.left+off.x,top:r.top+off.y,right:r.right+off.x,bottom:r.bottom+off.y,width:r.width,height:r.height};
  }
  var LS_TOOL = "fx_pen_tool_v1";
  var LS_ZOOM = "fx_pen_zoom_v1";
  var LS_ER = "fx_pen_er_v1";          /* 지우개 크기(반지름 px) */
  var LS_STICKY = "fx_sticky_v1";      /* 페이지(경로)별 포스트잇 */
  var LS_TAB = "fx_pen_dock_v2";       /* {side,ratio}; legacy placement is read only */
  var LS_MENU = "fx_pen_menu_v1";      /* 2026-12-17 — 필기 패널 메뉴 줄 순서 */
  var SYNC = "yooninsu1_study_pen_v1";
  var REST = "https://rodxhpayhngqnovhkvdu.supabase.co/rest/v1/quiz_sync";
  var ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK";

  var BLOCK_SEL = quizPen
    ? ".oq-legend, .oq-scratchpad, .q-text, .essay-topic, .prompt, .opt-label, .q-head, .explain, p, li, h2, h3, figure, table, .calc-topic"
    : "p, li, h1, h2, h3, h4, table, figure, .fbox, .sum-box, .ch-toc, .checks, .traps, .fig-box, .note-line, .exam-box, .case-box, .card";
  var COLORS = ["#FFD400", "#FF9DC0", "#8CD3FF", "#7BE3A8", "#E11D48", "#111827"];
  var TOOLS = [
    { id: "pen",  label: "볼펜",       ico: "✒️" },
    { id: "cal",  label: "캘리그래피", ico: "🖌" },
    { id: "hi",   label: "형광펜",     ico: "🖍" },
    { id: "line", label: "직선",       ico: "📏" },
    { id: "laser", label: "레이저", ico: "🔴" },
    { id: "er",   label: "지우개",     ico: "🧽" }
  ];
  /* 즐겨찾기 4종 — 기술사 답안 쓰며 바로 누르는 조합 */
  var PRESETS = [
    { id: "p1", label: "흑색 세필", ico: "✒️", tool: "pen", color: "#111827", size: 2 },
    { id: "p2", label: "적색 채점", ico: "🔴", tool: "pen", color: "#E11D48", size: 2 },
    { id: "p3", label: "형광 노랑", ico: "🟡", tool: "hi",  color: "#FFD400", size: 7 },
    { id: "p4", label: "형광 파랑", ico: "🔵", tool: "hi",  color: "#8CD3FF", size: 7 }
  ];
  var SIZE_MIN = 0.5, SIZE_MAX = 30;
  var DEFAULT_WIDTH = { pen:2, cal:3, hi:7, line:2 };
  var ZOOM_MIN = 1.0, ZOOM_MAX = 3;

  var st = {
    on: false, hide: false,
    fold: false,           /* 2026-12-17 — 도구 패널을 접었나(필기 모드는 그대로) */
    tabPos: null,          /* 필기탭을 끌어 옮긴 자리 {x,y} — 없으면 오른쪽 가장자리 */
    tool: "pen", penTool: "pen", color: COLORS[5], size: 2, widths: Object.assign({}, DEFAULT_WIDTH),
    rounds: {},            /* roundId → { at, strokes: [ {b,sig,t,c,w,pts,pv} ] } */
    at: 0, drawing: null, eraseMode: false, erPrevFold: null,
    undo: [], syncAt: 0, note: "", noteUntil: 0, bound: false,
    zoom: 1, er: 17
  };

  var canvas = null, ctx = null, bar = null, noteEl = null, btn = null, hintEl = null;
  var quickEraser = null;
  var tabBtn = null;     /* 2026-12-17 — 오른쪽 가장자리 필기탭(상단 필기메뉴를 대신한다) */
  var menuRow = null, swapBtn = null;
  var dpr = 1, W = 0, H = 0, frame = 0, saveT = 0, syncT = 0;
  var penSeenAt = 0, lastPointerType = "";
  var lastErase = null, laserTrail=null, laserTimer=0;
  // The hardware shortcut is intentionally disabled. Only an explicit on-screen tool can erase.
  /* 지우개 크기 3단(반지름 px) — 펜 굵기와 따로 기억한다 */
  var ER_SIZES = [
    { r: 9,  label: "작게", dot: 6 },
    { r: 17, label: "보통", dot: 11 },
    { r: 28, label: "크게", dot: 16 }
  ];
  /* 포스트잇 색 3종 — 따뜻한 파스텔 */
  var STICKY_COLORS = [
    { id: "y", bg: "#FEF3C7", bd: "#F59E0B", ink: "#78350F" },
    { id: "m", bg: "#D1FAE5", bd: "#10B981", ink: "#064E3B" },
    { id: "p", bg: "#FCE7F3", bd: "#EC4899", ink: "#831843" }
  ];
  var OVERSCAN = 500, renderScrollY = 0, scrollEndT = 0, hasRendered = false;
  var zoomEl = null, zoomBtn = null, sizeOut = null, sizeDot = null, rangeEl = null;
  var __rid = "";

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function nowMs() { return Date.now(); }

  /* ══ 2026-12-17 · 필기탭·패널 — 자리 기억 · 접기 · 메뉴 ══════════════
     · 필기탭: 오른쪽 가장자리에서 시작. 꾹 눌러 끌면 옮겨지고 그 자리를 기억한다.
     · 패널: 아래 가운데에서 시작. ⠿ 를 꾹 끌면 자유롭게 옮겨 다닌다(짧게 누르면 처음 자리로).
     · 메뉴 줄: 항목을 꾹 끌어 순서를 바꾸고 localStorage 에 남긴다. */
  function lpDrag(root, opt) {
    if (window.FX && window.FX.lpPress) window.FX.lpPress(root, opt);
  }
  function lpSortRow(root, opt) {
    if (window.FX && window.FX.lpSort) window.FX.lpSort(root, opt);
  }
  function say(msg) {
    if (window.FX && window.FX.say) window.FX.say(msg);
  }

  function readTabPos() {
    try {
      var o = JSON.parse(localStorage.getItem(LS_TAB) || "null");
      if (o && (o.side === "left" || o.side === "right") && Number.isFinite(o.ratio)) {
        st.tabPos = {side:o.side,ratio:Math.max(0,Math.min(1,o.ratio))}; return;
      }
      var old = JSON.parse(localStorage.getItem("fx_pen_tab_v1") || "null");
      if(old && Number.isFinite(old.x) && Number.isFinite(old.y))
        st.tabPos={side:old.x+23 < innerWidth/2?"left":"right",ratio:Math.max(0,Math.min(1,old.y/innerHeight))};
    } catch(e) {}
  }
  function saveTabPos() {
    try { localStorage.setItem(LS_TAB, JSON.stringify(st.tabPos)); } catch(e) {}
  }
  function placeTab(p) {
    if (!tabBtn) return;
    st.tabPos = p || {side:"right",ratio:.32};
    var h=window.innerHeight||640;
    var upper=Math.min(72,Math.max(10,h*.16));
    var y=Math.max(upper,Math.min(Math.max(upper,h-tabBtn.offsetHeight-24),Math.round(h*st.tabPos.ratio)));
    tabBtn.dataset.side=st.tabPos.side;
    if(!tabBtn.classList.contains('fx-lp-hold')){
      var handleW=tabBtn.offsetWidth, handleH=tabBtn.offsetHeight+((quickEraser&&!quickEraser.hidden)?49:0);
      var x1=st.tabPos.side==='left'?0:innerWidth-handleW, x2=x1+handleW;
      var guards=Array.from(document.querySelectorAll('.topbar .hub-top,.topbar .pagenav,.topbar .ed-quiz,.topbar .radio-shortcuts,.lesson-date-picker>summary,.lesson-date-picker[open] .lesson-date-menu,.nav-date-control,.ed-essay-body-tools>summary,.fx-jump,.fx-audio-dock')).map(function(el){return el.getBoundingClientRect();}).filter(function(r){return r.height>0&&r.right>x1&&r.left<x2&&r.bottom>0&&r.top<h;});
      var maxY=Math.max(upper,h-handleH-24), candidates=[y,upper,maxY];
      guards.forEach(function(r){candidates.push(Math.ceil(r.bottom+8),Math.floor(r.top-handleH-8));});
      var slots=candidates.filter(function(t){return t>=upper&&t<=maxY&&!guards.some(function(r){return t<r.bottom+5&&t+handleH>r.top-5;});}).sort(function(a,b){return Math.abs(a-y)-Math.abs(b-y);});
      if(slots.length)y=slots[0];
    }
    tabBtn.style.top=y+"px";
    if (quickEraser) {
      var below = y + tabBtn.offsetHeight + 5;
      quickEraser.dataset.side = st.tabPos.side;
      quickEraser.style.top = (below + 44 <= h - 5 ? below : Math.max(6,y-49)) + "px";
    }
    placeDockPanel();
  }
  function penViewport() {
    var v=window.visualViewport, w=window.innerWidth||360, h=window.innerHeight||640;
    var vw=v&&v.width||w, vh=v&&v.height||h, x=v&&v.offsetLeft||0, y=v&&v.offsetTop||0;
    return {width:vw,height:vh,left:Math.max(0,x),top:Math.max(0,y),
      right:Math.max(0,w-vw-x),bottom:Math.max(0,h-vh-y),
      compact:vw<600 || (w<950 && vh<510 && matchMedia("(pointer:coarse)").matches)};
  }
  function sizePenPanel(el,v) {
    el.dataset.layout=v.compact?"compact":"docked";
    el.style.setProperty("--pen-visible-left",Math.ceil(v.left)+"px");
    el.style.setProperty("--pen-visible-right",Math.ceil(v.right)+"px");
    el.style.setProperty("--pen-visible-bottom",Math.ceil(v.bottom)+"px");
    el.style.setProperty("--pen-visible-height",Math.floor(v.height)+"px");
    el.style.setProperty("--pen-visible-width",Math.floor(v.width)+"px");
  }
  function placeDockPanel() {
    if (!bar || !tabBtn || !st.tabPos) return;
    var v=penViewport();
    sizePenPanel(bar,v);
    bar.dataset.side=st.tabPos.side;
    if(v.compact){
      bar.style.removeProperty("top");bar.style.bottom=Math.ceil(v.bottom+8)+"px";
      if(bar.classList.contains("on")) {
        var top=bar.getBoundingClientRect().top;
        document.documentElement.style.setProperty("--fx-case-drawer-top",Math.round(top)+"px");
        var th=tabBtn.offsetHeight, eh=quickEraser&&!quickEraser.hidden?quickEraser.offsetHeight+5:0;
        var desired=Math.round(v.top+v.height*st.tabPos.ratio);
        var y=Math.max(v.top+5,Math.min(desired,top-th-eh-6));
        tabBtn.style.top=Math.round(y)+"px";
        if(quickEraser&&!quickEraser.hidden)quickEraser.style.top=Math.round(y+th+5)+"px";
      }
    } else {
      bar.style.removeProperty("bottom");var tab=tabBtn.getBoundingClientRect();
      var floor=v.top+12;
      document.querySelectorAll(".topbar,.fx-navbar.is-on").forEach(function(el){var r=el.getBoundingClientRect();if(r.height>0&&r.bottom>floor&&r.top<v.top+v.height&&r.bottom<v.top+v.height-160)floor=Math.max(floor,r.bottom+8);});
      bar.style.setProperty("--fx-case-guard-top",Math.max(12,Math.round(floor-v.top))+"px");
      var y=Math.max(floor,Math.min(tab.top,v.top+v.height-bar.offsetHeight-12));
      bar.style.top=Math.round(y)+"px";
    }
    if(swapBtn){
      var other=st.tabPos.side==="left"?"오른쪽":"왼쪽";
      swapBtn.textContent=v.compact?"탭 "+other:(other==="오른쪽"?"오른쪽으로 ⇥":"⇤ 왼쪽으로");
      swapBtn.setAttribute("aria-label","필통 탭을 "+other+"으로 이동");
    }
  }
  function dockOtherSide() {
    var p=st.tabPos;
    placeTab({side:p.side==="left"?"right":"left",ratio:p.ratio});
    saveTabPos();
  }
  function setFold(f) { st.fold=!!f; paint(); if(st.fold)placeTab(st.tabPos); else if(bar&&bar.dataset.layout==="compact")bar.scrollTop=0; }
  function clampFloats() { placeTab(st.tabPos); placeErFloat(); }
  function roundOf(p) {
    if(embedPen && p.ownerDocument===embedPen.doc)return "lesson:"+embedPen.lesson+":"+p.id;
    if (!quizPen) return p.getAttribute("data-round-id") || "unknown";
    var explicit = p.getAttribute("data-key") || p.getAttribute("data-round-id") || "";
    var badge = document.getElementById("roundBadge");
    var stamp = (badge && badge.textContent || "").match(/\d{4}-\d{2}-\d{2}(?:\s*(?:오전|오후|저녁))?/);
    var q = p.querySelector(".oq-legend, .q-text, .essay-topic, .calc-topic");
    var prompt = p.dataset.inkPrompt || (q ? q.textContent.replace(/\s+/g, " ").trim() : "");
    // Content key prevents a new release that reuses Q1/Q2 from showing yesterday's ink.
    var h = 2166136261;
    for (var i = 0; i < prompt.length; i++) h = Math.imul(h ^ prompt.charCodeAt(i), 16777619);
    var track = penPage === "review.html" ? new URLSearchParams(location.search).get("p") || "index" : "";
    return ["quiz", penPage, track, explicit ? "" : (stamp && stamp[0] || ""), explicit || p.id, (h>>>0).toString(36)].join(":");
  }
  function panels() {
    var out = [], list = document.querySelectorAll(PANEL_SEL);
    for (var i = 0; i < list.length; i++) if (list[i].offsetParent !== null) out.push(list[i]);
    if(embedPen && embedPen.frame.isConnected && !embedPen.frame.hidden)
      embedPen.doc.querySelectorAll(EMBED_PANELS).forEach(function(panel){if(panel.offsetParent)out.push(panel);});
    return out;
  }
  // Chromium closed <details> may retain layout metrics for its hidden child.
  // Keep the saved scratch strokes, but never resolve them to a collapsed surface.
  function scratchpadVisible(n) {
    if (!n || !n.matches || !n.matches(".oq-scratchpad")) return false;
    var pad=n.closest("details.oq-scratch");
    if (!pad || !pad.open || !n.isConnected) return false;
    var r=inkRect(n);
    return r.width>=2 && r.height>=2;
  }
  function blocksOf(p) {
    var list = p.querySelectorAll(BLOCK_SEL), out = quizPen ? [p] : [], i;
    for (i = 0; i < list.length; i++) {
      if (list[i].matches(".oq-scratchpad") && !scratchpadVisible(list[i])) continue;
      var r = list[i].getBoundingClientRect();
      if (r.width < 8 || r.height < 6) continue;
      out.push(list[i]);
    }
    return out;
  }
  function sigOf(el2) {
    if(el2.matches(".oq-scratchpad"))return "@scratch";
    if (quizPen && el2.matches(PANEL_SEL)) return "@question";
    var t = (el2.textContent || "").replace(/\s+/g, "");
    return t.slice(0, 28);
  }
  function store(rid) {
    if (!st.rounds[rid]) st.rounds[rid] = { at: 0, strokes: [] };
    return st.rounds[rid];
  }

  /* ── 저장 ─────────────────────────────────────────────── */
  function saveLocal() {
    try {
      localStorage.setItem(LS, JSON.stringify({ schema: "fire-quiz/study-pen@1", updatedAt: st.at, rounds: st.rounds }));
      st.localSaveFailed=false;
    } catch (e) {st.localSaveFailed=true; st.note="⚠️ 기기 저장 실패 · 필기를 유지하세요";st.noteUntil=nowMs()+8000;paintNote();}
  }
  function readLocal() {
    try {
      var raw = localStorage.getItem(LS);
      if (!raw) return null;
      var o = JSON.parse(raw);
      if (!o || typeof o !== "object" || !o.rounds) return null;
      return o;
    } catch (e) { return null; }
  }
  function mergedAt() {
    var m = 0;
    for (var k in st.rounds) if (st.rounds[k] && st.rounds[k].at > m) m = st.rounds[k].at;
    return m;
  }
  function adopt(o) {
    if (!o || !o.rounds) return false;
    var changed = false;
    for (var k in o.rounds) {
      if (!Object.prototype.hasOwnProperty.call(o.rounds, k)) continue;
      var r = o.rounds[k];
      // Timestamped empty rounds are deletion markers, not missing data.
      if (!r || !Array.isArray(r.strokes) || (!r.strokes.length && !(Number(r.at)>0))) continue;
      var mine = st.rounds[k];
      if (!mine || (r.at || 0) > (mine.at || 0)) { st.rounds[k] = r; changed = true; }
    }
    return changed;
  }
  function markChanged() {
    st.at = nowMs();
    if (st.rounds[__rid]) st.rounds[__rid].at = st.at;
    saveLocal();
    queueSync();
    drawLater();
    paintNote();
  }
  function queueSync() {
    if (quizPen) return;
    if (syncT) clearTimeout(syncT);
    syncT = setTimeout(pushRemote, 1500);
  }
  function pushRemote() {
    if (quizPen) return;
    syncT = 0;
    var headers = { "apikey": ANON, "Authorization": "Bearer " + ANON, "Content-Type": "application/json" };
    window.fetch(REST + "?sync_key=eq." + encodeURIComponent(SYNC) + "&select=sync_key,payload", {
      headers: headers, cache: "no-store"
    }).then(function (res) {
      if (!res || !res.ok) throw new Error("HTTP " + (res ? res.status : 0));
      return res.json();
    }).then(function (rows) {
      var row = (Array.isArray(rows) && rows.length) ? rows[0] : null;
      var base = (row && row.payload && typeof row.payload === "object") ? row.payload : {};
      var out = { schema: "fire-quiz/study-pen@1", updatedAt: 0, rounds: {} };
      if (base.rounds && typeof base.rounds === "object") out.rounds = base.rounds;
      for (var k in st.rounds) {
        if (!Object.prototype.hasOwnProperty.call(st.rounds, k)) continue;
        var mine = st.rounds[k], theirs = out.rounds[k];
        if (!theirs || (mine.at || 0) >= (theirs.at || 0)) out.rounds[k] = mine;
        else if (theirs && (theirs.at || 0) > (mine.at || 0)) st.rounds[k] = theirs;
      }
      out.updatedAt = mergedAt();
      saveLocal();
      return window.fetch(REST + "?on_conflict=sync_key", {
        method: "POST",
        headers: { "apikey": ANON, "Authorization": "Bearer " + ANON, "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal" },
        body: JSON.stringify([{ sync_key: SYNC, payload: out }])
      });
    }).then(function (res) {
      if (!res || !res.ok) throw new Error("HTTP " + (res ? res.status : 0));
      st.syncAt = nowMs();
      st.note = st.localSaveFailed ? "⚠️ 클라우드 저장됨 · 기기 저장 실패" : "☁️ 저장됨"; st.noteUntil = nowMs() + 3500;
      paintNote(); drawLater();
    }).catch(function () {
      st.note = "📴 기기에 저장 · 연결되면 동기화"; st.noteUntil = nowMs() + 3200;
      paintNote();
    });
  }

  /* ── 확대(줌) — 두 손가락 핀치 ──────────────────────────── */
  function zoomHost() {
    if (zoomEl && zoomEl.isConnected) return zoomEl;
    zoomEl = document.querySelector(".container") ||
             (root.parentElement && root.parentElement.closest(".container")) || root.parentElement || root;
    return zoomEl;
  }
  function applyZoom(v, quiet, anchor) {
    var z = Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, v));
    z = Math.round(z * 100) / 100;
    if (Math.abs(z - st.zoom) < 0.001 && !quiet) return;
    /* 확대는 손가락 아래 지점을 붙잡고 늘어나야 한다(삼성노트처럼).
       배율을 바꾸면 글이 다시 흐르므로, 그 지점이 화면에서 움직인 만큼 스크롤을 보정한다. */
    var ax = (anchor && anchor.x) || window.innerWidth / 2;
    var ay = (anchor && anchor.y) || window.innerHeight / 2;
    var node = null, before = null;
    try {
      node = document.elementFromPoint(ax, ay);
      if (node && (node === canvas || (bar && bar.contains(node)))) node = null;
      if (node) before = node.getBoundingClientRect();
    } catch (e) { node = null; }
    st.zoom = z;
    var h = zoomHost();
    if (h) {
      try { h.style.zoom = z === 1 ? "" : String(z); } catch (e) { h.style.zoom = ""; }
      h.setAttribute("data-fx-zoom", String(z));
    }
    if (node && before && before.width > 1 && before.height > 1) {
      try {
        var after = node.getBoundingClientRect();
        var rx = (ax - before.left) / before.width;
        var ry = (ay - before.top) / before.height;
        var dx = (after.left + rx * after.width) - ax;
        var dy = (after.top + ry * after.height) - ay;
        if (Math.abs(dx) > 1 || Math.abs(dy) > 1) window.scrollBy({ left: dx, top: dy, behavior: "auto" });
      } catch (e) {}
    }
    try { localStorage.setItem(LS_ZOOM, String(z)); } catch (e) {}
    if (zoomBtn) {
      zoomBtn.hidden = z === 1;
      zoomBtn.textContent = Math.round(z * 100) + "%";
    }
    if (!quiet) { st.note = "확대 " + Math.round(z * 100) + "%"; st.noteUntil = nowMs() + 900; paintNote(); }
    drawLater();
  }

  /* Side gutters are outside .lesson-page but still belong to its printed
     row. Restrict to the regular reader, between the first/last actual pages;
     cover, table of contents, iframe surroundings above/below, and UI stay native. */
  function lessonGutterAt(x,y,target) {
    if (!embedPen || !/^(?:12w-d|renew-|pe-r20261229-d)(?:0[1-9]|[1-6]\d|7[0-2])$/.test(embedPen.lesson) ||
        !embedPen.frame.isConnected || embedPen.frame.hidden ||
        !Number.isFinite(x) || !Number.isFinite(y) ||
        x<0 || x>=window.innerWidth || y<0 || y>=window.innerHeight) return null;
    var frame = embedPen.frame, box=frame.getBoundingClientRect();
    if (box.width<2 || y<box.top || y>box.bottom) return null;
    var t=target, inside;
    if (!t) t=document.elementFromPoint(x,y);
    inside=t?.ownerDocument===embedPen.doc;
    if (inside) {
      if (t.closest("header,nav,footer,[role=navigation],.sim-wrap")) return null;
    } else {
      if (t===frame) {
        var off=frameOffset(frame);
        t=embedPen.doc.elementFromPoint(x-off.x,y-off.y);
        if(!t || t.closest("header,nav,footer,[role=navigation],.sim-wrap") || isInteractive(t))return null;
      } else {
        // Only a blank ancestor of this reader may supply the outer gutter.
        // Controls/overlays elsewhere on the parent document don't contain it.
        if (!t?.contains(frame) || (x>=box.left && x<=box.right)) return null;
      }
    }
    if (t && (isInteractive(t) || t.closest(".fx-pen-hint,.fx-er-ring,.fx-er-quick"))) return null;
    var pages=embedPen.doc.querySelectorAll(".lesson-page[id]");
    var lo=Infinity,hi=-Infinity,gap=Infinity,best=null,rect=null;
    for(var i=0;i<pages.length;i++){
      var p=pages[i], r=inkRect(p);
      if(r.width<2 || r.height<2)continue;
      lo=Math.min(lo,r.top);hi=Math.max(hi,r.bottom);
      var distance=Math.max(r.top-y,y-r.bottom,0);
      if(distance<gap){gap=distance;best=p;rect=r;}
    }
    if (!best || y<lo || y>hi || (gap===0 && x>=rect.left && x<=rect.right)) return null;
    return {panel:best,rid:roundOf(best),el:best,b:-1,sig:sigOf(best),rect:rect};
  }

  /* The objective reader is narrower than the screen. Its blank side margins
     are also scratch space, but only within the vertical question range.
     Use the already-stable question panel anchor (block 0 / @question). */
  function objectiveGutterAt(x,y,target) {
    if(!quizPen || !root || !Number.isFinite(x) || !Number.isFinite(y) ||
       x<0 || x>=window.innerWidth || y<0 || y>=window.innerHeight)return null;
    var t=target || document.elementFromPoint(x,y);
    if(!t || t.ownerDocument!==document || !t.closest ||
       t.closest("header,nav,footer,.topbar,.tracker,.results,.intro,.submit,[role=navigation],.sim-wrap,[data-simulator],.essay-writing-header,.essay-writing-controls,.fx-pen-bar,.fx-pen-tab,.fx-er-float,.fx-er-quick,.fx-pen-hint,.fx-er-ring,#fxCalc,.fx-modal") ||
       isInteractive(t,true))return null;
    var ps=root.querySelectorAll(PANEL_SEL),best=null,rect=null,gap=Infinity,score=Infinity,lo=Infinity,hi=-Infinity;
    for(var i=0;i<ps.length;i++){
      var p=ps[i];
      if(p.offsetParent===null)continue;
      var r=inkRect(p);
      if(r.width<2 || r.height<2)continue;
      lo=Math.min(lo,r.top);hi=Math.max(hi,r.bottom);
      var d=Math.max(r.top-y,y-r.bottom,0), horizontal=Math.max(r.left-x,x-r.right,0);
      // Two-column question grids must not anchor a right margin to the left panel.
      if((t===p||t.contains(p)) && d<=24 && Math.hypot(d*3,horizontal)<score){score=Math.hypot(d*3,horizontal);gap=d;best=p;rect=r;}
    }
    if(!best || y<lo || y>hi || gap>24 ||
       (gap===0 && x>=rect.left && x<=rect.right) ||
       !(t===best || t.contains(best)))return null;
    return {panel:best,rid:roundOf(best),el:best,b:0,sig:sigOf(best),rect:rect};
  }

  /* ── 좌표: 블록 안의 비율 ───────────────────────────────── */
  function anchorAt(x, y) {
    var doc=document,sel=PANEL_SEL,dx=x,dy=y;
    if(embedPen && document.elementFromPoint(x,y)===embedPen.frame){
      var off=frameOffset(embedPen.frame);
      doc=embedPen.doc;sel=EMBED_PANELS;dx-=off.x;dy-=off.y;
    }
    var list=doc.elementsFromPoint?doc.elementsFromPoint(dx,dy):[doc.elementFromPoint(dx,dy)];
    var i, node = null;
    for (i = 0; i < list.length; i++) {
      var t = list[i];
      if (!t || t === canvas || (bar && bar.contains(t)) || (hintEl && t === hintEl) || (btn && t === btn)) continue;
      if (t.closest && t.closest(sel)) { node = t; break; }
    }
    if (!node) return objectiveGutterAt(x,y) || lessonGutterAt(x,y);
    var p = node.closest(sel);
    if (!p) return null;
    var anc = node;
    // Resolve the actual open writing surface before the whole-question anchor.
    if (objectivePen) {
      var scratch=p.querySelector(".oq-scratchpad");
      if (scratchpadVisible(scratch)) {
        var sr=inkRect(scratch);
        if(x>=sr.left && x<=sr.right && y>=sr.top && y<=sr.bottom) anc=scratch;
      }
    }
    while (anc && anc !== p && !(anc.matches && anc.matches(BLOCK_SEL))) anc = anc.parentElement;
    if (!anc || anc === p) anc = p; // new blank strokes use stable panel anchor; old indexed anchors remain readable.
    var blocks = blocksOf(p);
    var b = blocks.indexOf(anc);
    // Margins/padding fall back to the panel. It is not in the lesson's block
    // list, so store an explicit, stable index instead of a transient append.
    if (anc === p && !quizPen) b = -1;
    else if (b < 0) { blocks.push(anc); b = blocks.length - 1; }
    var r = inkRect(anc);
    if (r.width < 2 || r.height < 2) return null;
    return { panel: p, rid: roundOf(p), el: anc, b: b, sig: sigOf(anc), rect: r };
  }
  function blockBy(p, b, sig) {
    if (objectivePen && sig==="@scratch") {
      var scratch=p.querySelector(".oq-scratchpad");
      return scratchpadVisible(scratch) ? scratch : null;
    }
    if (b === -1) return p;
    var blocks = blocksOf(p);
    var cand = blocks[b];
    if (cand && (!sig || sigOf(cand) === sig)) return cand;
    if (sig) {
      for (var i = 0; i < blocks.length; i++) if (sigOf(blocks[i]) === sig) return blocks[i];
    }
    // Recover saves made on a lesson's panel margin by older clients.
    if (!quizPen && !cand && sig && sigOf(p) === sig) return p;
    return quizPen && sig ? null : cand || null;
  }
  function project(pt, rect) {
    return [rect.left + pt[0] * rect.width, rect.top + pt[1] * rect.height];
  }

  /* ── 그리기 ─────────────────────────────────────────────── */
  function sizeCanvas(force) {
    dpr = Math.min(2.5, window.devicePixelRatio || 1);
    var w = window.innerWidth, h = window.innerHeight;
    if (!force && w === W && h === H && canvas.width) return false;
    W = w; H = h;
    var ch = H + OVERSCAN * 2;
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(ch * dpr);
    canvas.style.left = "0px";
    canvas.style.top = (-OVERSCAN) + "px";
    canvas.style.bottom = "auto";
    canvas.style.width = W + "px";
    canvas.style.height = ch + "px";
    return true;
  }
  function drawLater() {
    if (frame) return;
    frame = requestAnimationFrame(function () { frame = 0; drawAll(); });
  }

  /** 굵기 — 필압(0.3~1)과 도구에 따라 */
  function widthAt(s, i) {
    var base = Math.max(0.4, Number(s.w) || 2);
    var pv = s.pv;
    var p = (pv && pv.length) ? (pv[Math.min(i, pv.length - 1)] || 5) / 10 : 0.5;
    if (s.t === "hi") return Math.max(8, base * 3.2);
    if (s.t === "cal") return base * (0.6 + 1.15 * p);
    return base * (0.55 + 0.9 * p);
  }
  function styleOf(c, s) {
    c.strokeStyle = s.c;
    c.fillStyle = s.c;
    c.lineCap = "round";
    c.lineJoin = "round";
    if (s.t === "hi") {
      c.globalAlpha = 0.4;
      try { c.globalCompositeOperation = "multiply"; } catch (e) {}
      c.lineWidth = Math.max(8, (Number(s.w) || 7) * 3.2);
    } else {
      c.globalAlpha = s.t === "cal" ? 0.96 : 0.95;
      try { c.globalCompositeOperation = "source-over"; } catch (e) {}
      c.lineWidth = Math.max(0.6, Number(s.w) || 2);
    }
  }
  function resetCTX(c) {
    try { c.globalCompositeOperation = "source-over"; } catch (e) {}
    c.globalAlpha = 1;
  }

  // Sweep the tilted nib between samples, including sparse fast pen movement.
  function paintNib(c, a, b, w0, w1) {
    var cs = Math.cos(-.62), sn = Math.sin(-.62);
    var dx = b[0]-a[0], dy=b[1]-a[1], len=Math.hypot(dx,dy);
    var major0=Math.max(1.2,w0*1.9), minor0=Math.max(.8,w0*.62);
    var major1=Math.max(1.2,w1*1.9), minor1=Math.max(.8,w1*.62);
    if (len > .01) {
      var u=(-dy*cs+dx*sn)/len, v=(dy*sn+dx*cs)/len;
      function edge(major,minor) {
        var h=Math.hypot(major*u,minor*v);
        var x=major*major*u/h, y=minor*minor*v/h;
        return [x*cs-y*sn,x*sn+y*cs];
      }
      var e0=edge(major0,minor0), e1=edge(major1,minor1);
      c.beginPath();
      c.moveTo(a[0]+e0[0],a[1]+e0[1]); c.lineTo(a[0]-e0[0],a[1]-e0[1]);
      c.lineTo(b[0]-e1[0],b[1]-e1[1]); c.lineTo(b[0]+e1[0],b[1]+e1[1]);
      c.closePath(); c.fill();
    }
    c.beginPath();
    c.ellipse(b[0],b[1],major1,minor1,-.62,0,Math.PI*2);
    c.fill();
  }

  /** 한 획 — pts 는 화면 좌표 배열 */
  function paintStroke(c, s, pts) {
    if (!pts || !pts.length) return null;
    styleOf(c, s);
    if (s.t === "line" || (s.t === "er")) {
      if(pts.length===1){resetCTX(c);return;}
      var a = pts[0], b = pts[pts.length - 1];
      c.lineWidth = Math.max(0.6, Number(s.w) || 2);
      c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke();
      resetCTX(c);
      return;
    }
    if (s.t === "cal") {
      for (var q=0;q<pts.length;q++) {
        var prev=Math.max(0,q-1);
        paintNib(c,pts[prev],pts[q],widthAt(s,prev),widthAt(s,q));
      }
      resetCTX(c);
      return;
    }
    if (pts.length < 2) {
      c.beginPath(); c.arc(pts[0][0], pts[0][1], Math.max(0.9, widthAt(s, 0) / 2), 0, Math.PI * 2); c.fill();
      resetCTX(c);
      return;
    }
    /* 볼펜 — 0.4px 단위로 굵기를 묶어 한 번에 stroke() (스크롤·재렌더 렉 방지) */
    var curW = -1, started = false;
    var lastX = pts[0][0], lastY = pts[0][1];
    for (var i = 1; i < pts.length; i++) {
      var px = pts[i][0], py = pts[i][1];
      if (i < pts.length - 1 && Math.abs(px - lastX) + Math.abs(py - lastY) < 1.2) continue;
      var qw = Math.round(widthAt(s, i) * 2.5) / 2.5;
      if (!started || qw !== curW) {
        if (started) c.stroke();
        c.lineWidth = qw;
        c.beginPath();
        c.moveTo(lastX, lastY);
        curW = qw;
        started = true;
      }
      c.lineTo(px, py);
      lastX = px;
      lastY = py;
    }
    if (started) c.stroke();
    resetCTX(c);
  }

  function paintLaser(d, alpha) {
    if (!d || !d.s.pts.length || !d.anchor.isConnected) return;
    var rect=updateInkRect(d), pts=d.s.pts.map(function(p){return project(p,rect);});
    ctx.save(); ctx.globalAlpha=alpha;ctx.strokeStyle="#ff263c";ctx.fillStyle="#ff263c";ctx.shadowColor="#ff4a4a";ctx.shadowBlur=13;ctx.lineWidth=3.5;ctx.lineCap="round";ctx.lineJoin="round";ctx.beginPath();ctx.moveTo(pts[0][0],pts[0][1]);pts.slice(1).forEach(function(p){ctx.lineTo(p[0],p[1]);});ctx.stroke();var tip=pts[pts.length-1];ctx.beginPath();ctx.arc(tip[0],tip[1],5,0,Math.PI*2);ctx.fill();ctx.restore();
  }
  // Clip ink anchored within nested scroll rails, not external note gutters.
  function inkClip(blk){
    var clip=null, p=blk.parentElement;
    if (objectivePen && blk.matches(".oq-scratchpad")) {
      if(!scratchpadVisible(blk))return {left:0,top:0,right:0,bottom:0};
      var bounds=inkRect(blk);
      clip={left:bounds.left,top:bounds.top,right:bounds.right,bottom:bounds.bottom};
    }
    while(p && p!==blk.ownerDocument.body && p!==blk.ownerDocument.documentElement){
      var cs=p.ownerDocument.defaultView.getComputedStyle(p),r;
      if(/auto|scroll|hidden|clip/.test(cs.overflowX)||/auto|scroll|hidden|clip/.test(cs.overflowY)){
        r=inkRect(p);var sx=r.width/(p.offsetWidth||r.width||1),sy=r.height/(p.offsetHeight||r.height||1);var left=r.left+p.clientLeft*sx,top=r.top+p.clientTop*sy,right=left+p.clientWidth*sx,bottom=top+p.clientHeight*sy;
        if(p.scrollWidth>p.clientWidth+2||p.scrollHeight>p.clientHeight+2){
          if(!clip)clip={left:left,top:top,right:right,bottom:bottom};else{clip.left=Math.max(clip.left,left);clip.top=Math.max(clip.top,top);clip.right=Math.min(clip.right,right);clip.bottom=Math.min(clip.bottom,bottom);}
        }
      }
      p=p.parentElement;
    }
    return clip;
  }
  function clippedStroke(c,s,pts,blk){
    var clip=inkClip(blk);if(!clip){paintStroke(c,s,pts);return;}if(clip.right<=clip.left||clip.bottom<=clip.top)return;
    c.save();c.beginPath();c.rect(clip.left,clip.top,clip.right-clip.left,clip.bottom-clip.top);c.clip();paintStroke(c,s,pts);c.restore();
  }
  function drawAll() {
    if (!canvas || !ctx) return;
    sizeCanvas();
    renderScrollY = window.scrollY || window.pageYOffset || 0;
    canvas.style.transform = "";
    ctx.setTransform(dpr, 0, 0, dpr, 0, OVERSCAN * dpr);
    ctx.clearRect(0, -OVERSCAN, W, H + OVERSCAN * 2);
    resetCTX(ctx);
    /* 2026-12-14 — 필기 모드를 꺼도 획은 그대로 보인다. 숨김(👁)일 때만 안 그린다. */
    if (st.hide) { hasRendered = true; return; }

    /* 확대 배율 — zoom 은 레이아웃 자체를 바꾸므로 getBoundingClientRect 가 이미 배율을
       반영한다. 그래서 블록 비율 좌표는 배율과 무관하게 그대로 맞는다(보정 없음). */

    var ps = panels();
    for (var i = 0; i < ps.length; i++) {
      var rid = roundOf(ps[i]);
      var r = st.rounds[rid];
      if (!r || !r.strokes || !r.strokes.length) continue;
      var cache = Object.create(null);
      for (var j = 0; j < r.strokes.length; j++) {
        var s = r.strokes[j];
        var anchorKey = "b" + s.b + ":" + (s.sig || "");
        var blk = cache[anchorKey];
        if (blk === undefined) { blk = blockBy(ps[i], s.b, s.sig) || null; cache[anchorKey] = blk; }
        if (!blk) continue;
        var rect = inkRect(blk);
        if (rect.bottom < -OVERSCAN || rect.top > H + OVERSCAN) continue;
        var pts = [];
        for (var k = 0; k < s.pts.length; k++) pts.push(project(s.pts[k], rect));
        clippedStroke(ctx, s, pts, blk);
      }
    }
    /* 지금 긋는 획 */
    var d = st.drawing;
    if (d && !st.eraseMode && (!objectivePen || d.sig!=="@scratch" || scratchpadVisible(d.anchor))) {
      var rp = updateInkRect(d);
      var live = [];
      for (var m = 0; m < d.s.pts.length; m++) live.push(project(d.s.pts[m], rp));
      if(d.s.t==="laser")paintLaser(d,1);else clippedStroke(ctx, d.s, live, d.anchor);
    }
    if(laserTrail){var a=1-(nowMs()-laserTrail.ended)/1200;if(a>0&&st.on&&st.tool==="laser"){paintLaser(laserTrail,a);clearTimeout(laserTimer);laserTimer=setTimeout(drawLater,40);}else laserTrail=null;}
    resetCTX(ctx);
    hasRendered = true;
  }

  /* ── 펜 이벤트 ─────────────────────────────────────────── */
  /* 2026-12-14(3차) — 두 손가락 스크롤·핀치를 가로채던 touch 상태는 없앴다.
     손가락은 레이어를 그냥 통과해 브라우저 기본 스크롤·핀치 줌이 그대로 돈다. */

  function isPenPtr(e) {
    return !!e && (e.pointerType === "pen" || e.pointerType === "eraser");
  }
  function isSecondaryPen(e) {
    return isPenPtr(e) && (e.pointerType === "eraser" || (e.buttons & 34) !== 0 || e.button === 2 || e.button === 5);
  }
  function barrelHeld(e) {
    return isPenPtr(e) && (e.pointerType === "eraser" || (e.buttons & 34) !== 0);
  }
  function barrelContact(e) {
    if (!barrelHeld(e) || (e.type !== "pointerdown" && e.type !== "pointermove")) return false;
    var p = Number(e.pressure);
    // 0.5 is the default for a held button without a sensed contact signal.
    return !!(e.buttons & 1) || (p > 0 && p !== 0.5);
  }
  function tipDown(e) {
    return (e.buttons & 1) !== 0 || Number(e.pressure) > 0 ||
      (e.type === "pointerdown" && e.button === 0);
  }
  function penNow(e) {
    if (isPenPtr(e)) penSeenAt = nowMs();
  }

  /* 캔버스는 그림만 표시한다. 실제 버튼은 브라우저가 직접 눌러 주고,
     필기 영역에만 touch-action을 미리 지정해 호버 없는 첫 획도 받는다. */
  var penArmed = false;
  function armPen() {
    if (!canvas) return;
    var live = penArmAllowed();
    if (live === penArmed) return;
    penArmed = live;
    document.documentElement.classList.toggle("fx-pen-input-on", live);
    if(!live){document.documentElement.classList.remove("fx-stylus-gesture","fx-objective-gutter-gesture");if(embedPen)embedPen.doc.documentElement.classList.remove("fx-stylus-gesture");}
    if(embedPen)embedPen.doc.documentElement.classList.toggle("fx-embedded-ink",live);
    if(syncPalmGuards)syncPalmGuards(live);
  }
  function penArmAllowed() { return !!(st.on && !st.hide); }
  /* 지우개 반지름 — 펜 굵기와 무관한 별도 3단 */
  function erRad() {
    var v = Number(st.er);
    if (!isFinite(v) || v <= 0) v = 17;
    return Math.max(6, Math.min(48, v));
  }
  function readEr() {
    try {
      var v = Number(localStorage.getItem(LS_ER));
      if (isFinite(v) && v > 0) st.er = Math.max(6, Math.min(48, v));
    } catch (e) {}
  }
  function saveEr() {
    try { localStorage.setItem(LS_ER, String(erRad())); } catch (e) {}
  }
  function setErSize(r) {
    st.er = Math.max(6, Math.min(48, Number(r) || 17));
    saveEr();
    ringResize();
    syncErFloat();
    st.note = "🧽 지우개 " + (st.er >= 24 ? "크게" : st.er >= 13 ? "보통" : "작게");
    st.noteUntil = nowMs() + 1100;
    paintNote();
  }

  /* ── 지우개 커서 링 (S펜 위치를 따라다니는 반투명 원) ────────── */
  var ringEl = null, ringOn = false, ringPreviewTimer = 0;
  function buildRing() {
    if (ringEl) return;
    ringEl = el("div", "fx-er-ring");
    ringEl.setAttribute("aria-hidden", "true");
    document.body.appendChild(ringEl);
  }
  function ringResize() {
    if (!ringEl) return;
    var d = erRad() * 2;
    ringEl.style.width = d + "px";
    ringEl.style.height = d + "px";
  }
  function ringAt(x, y) {
    if (!ringEl) return;
    if (!ringOn) { ringOn = true; ringEl.classList.add("on"); ringResize(); }
    ringEl.style.left = x + "px";
    ringEl.style.top = y + "px";
  }
  function showBarrelRing(x, y, contact) {
    if (!ringEl) return;
    clearTimeout(ringPreviewTimer);
    ringEl.dataset.barrel = contact ? "contact" : "hover";
    var room = Math.max(8, Math.min(window.innerWidth - 8, x));
    ringEl.style.setProperty("--fx-er-label-shift", Math.max(34-room, Math.min(0, window.innerWidth-34-room)) + "px");
    ringEl.classList.toggle("fx-er-label-up", y > window.innerHeight - 60);
    ringAt(x, y);
    // A far-away pen can stop generating hover events without an up event.
    // This deadline hides a badge only; it is not used to infer button/contact.
    if (!contact) ringPreviewTimer = setTimeout(ringHide, 1400);
  }
  function ringHide() {
    clearTimeout(ringPreviewTimer);
    if (!ringEl || !ringOn) return;
    delete ringEl.dataset.barrel;
    ringOn = false;
    ringEl.classList.remove("on");
  }

  function eraseTravel(x, y) {
    var radius = erRad(), last = lastErase;
    if (last) {
      var dx = x - last[0], dy = y - last[1];
      var steps = Math.min(14, Math.ceil(Math.hypot(dx, dy) / Math.max(4, radius * .7)));
      for (var i = 1; i < steps; i++) eraseAt(last[0] + dx*i/steps, last[1] + dy*i/steps, radius);
    }
    lastErase = [x, y];
    ringAt(x, y);
    eraseAt(x, y, radius);
  }
  function beginErase(x, y, temporary) {
    lastErase = null;
    st.eraseMode = true;
    st.drawing = null;
    if(!temporary)showErFloat();
    paint();
    eraseTravel(x, y);
  }

  /* ── 손가락 스크롤 — 레이어가 touch-action:none 이므로 우리가 직접 스크롤한다 ──
     2026-12-14(4차): 필기 모드에서는 레이어가 늘 손을 받아야 S펜 첫 획이 살아난다.
     그 대신 손가락 한 개 드래그는 window.scrollBy 로 자연스럽게 세로 스크롤,
     두 개 이상은 아무것도 하지 않는다(핑크 확대는 삼성노트식으로 두지 않는다).
     펜이 닿아 있는 동안(그리고 떼고 300ms)의 손바닥은 스크롤하지 않는다. */
  var PALM_MS = 300;
  var touchOn = {}, touchN = 0, touchId = 0, touchY = 0, touchStartY = 0, touchDragged = false, touchPalm = false;
  var touchX=0, touchStartX=0, touchRail=null, touchAxis="";
  function inkRailAt(target) {
    var rail=target?.closest(INK_RAILS);
    while(rail){
      if(rail.scrollWidth > rail.clientWidth+2 && /auto|scroll/.test(rail.ownerDocument.defaultView.getComputedStyle(rail).overflowX))return rail;
      rail=rail.parentElement?.closest(INK_RAILS);
    }
    return null;
  }
  function palmNow() {
    return !!(st.drawing || st.eraseMode) || (penSeenAt && (nowMs() - penSeenAt) < PALM_MS);
  }
  function touchCount() {
    var n = 0, k;
    for (k in touchOn) if (touchOn.hasOwnProperty(k) && touchOn[k]) n++;
    return n;
  }
  function touchDown(e) {
    touchOn[e.pointerId] = true;
    touchN = touchCount();
    if (touchN > 1) { touchId = 0; return; }        /* 두 손가락 이상 — 아무것도 안 함 */
    if (palmNow()) { touchPalm = true; touchId = 0; return; }
    touchPalm = false;
    touchId = e.pointerId;
    touchY = touchStartY = e.clientY;
    touchX = touchStartX = e.clientX;
    touchRail = inkRailAt(e.target);
    touchAxis = "";
    touchDragged=false;
    // Touch uses its implicit capture. Explicit canvas capture here would steal option-button taps.
  }
  function touchMove(e) {
    if (!touchOn[e.pointerId]) return;
    if (touchCount() > 1) return;                    /* 두 손가락 이상 — 아무것도 안 함 */
    if (touchPalm || touchId !== e.pointerId) return;
    if (palmNow()) { touchPalm = true; touchId = 0; return; }
    if(!touchDragged){
      var dx=Math.abs(e.clientX-touchStartX), dy0=Math.abs(e.clientY-touchStartY);
      if(Math.max(dx,dy0)<7)return;
      if(touchRail && dx>dy0)touchAxis="x";
      else { if(dy0<7)return; touchAxis="y"; }
    }
    touchDragged=true;
    if(touchAxis==="x"){
      touchRail.scrollLeft+=touchX-e.clientX;touchX=e.clientX;
      if(e.cancelable!==false)e.preventDefault();
      return;
    }
    var prevY = touchY;
    touchY = e.clientY;
    var dy = prevY - e.clientY;
    if (!dy) return;
    if(e.cancelable!==false)e.preventDefault();
    try { window.scrollBy({top:dy,behavior:"instant"}); } catch (err) { window.scrollBy(0,dy); }
  }
  function touchUp(e) {
    if (e && e.pointerId != null) {
      delete touchOn[e.pointerId];
      if (touchId === e.pointerId) touchId = 0;
    } else { touchOn = {}; touchId = 0; }
    touchN = touchCount();
    if (!touchN) { touchPalm=false;touchRail=null;touchAxis=""; }
  }

  function onDown(e) {
    lastPointerType = e.pointerType || "mouse";
    penNow(e);
    if (e.pointerType === "touch") { touchDown(e); return; }   /* 손가락은 긋지 않는다 — 대신 스크롤 */
    if (!st.hide && st.on) {
      if (isPenPtr(e) && (!tipDown(e) || barrelHeld(e))) return;
      if (hasRendered && Math.abs((window.scrollY || window.pageYOffset || 0) - renderScrollY) > 0.5) drawAll();
      if (e.type === "pointerdown" && e.button != null && e.button > 0) return;
      var a = anchorAt(e.clientX, e.clientY);
      if (!a) return;
      e.preventDefault();
      try { (e.childTarget||canvas).setPointerCapture(e.pointerId); } catch (err) {}
      __rid = a.rid;
      if (st.tool === "er") { beginErase(e.clientX, e.clientY); return; }

      if(st.tool==="laser"){laserTrail=null;clearTimeout(laserTimer);}
      var rx = (e.clientX - a.rect.left) / a.rect.width;
      var ry = (e.clientY - a.rect.top) / a.rect.height;
      var wv = Math.max(SIZE_MIN, Math.min(SIZE_MAX, Number(st.size) || 2));
      st.drawing = {
        panel: a.panel, rid: a.rid, anchor: a.el, b: a.b, sig: a.sig, rect: a.rect,
        s: { b: a.b, sig: a.sig, t: st.tool, c: st.color, w: wv, pts: [[rx, ry]], pv: [Math.round((e.pressure || 0.5) * 10)] },
        lastX: e.clientX, lastY: e.clientY
      };
      drawLater();
      return;
    }
  }

  function updateInkRect(d) {
    if (!d.anchor.isConnected) return d.rect;
    var rect = inkRect(d.anchor);
    if (rect.width >= 2 && rect.height >= 2) d.rect = rect;
    return d.rect;
  }

  function onMove(e) {
    lastPointerType = e.pointerType || "mouse";
    penNow(e);
    if (e.pointerType === "touch") { touchMove(e); return; }
    if (st.eraseMode) {
      if ((isPenPtr(e) && tipDown(e)) || (!isPenPtr(e) && (e.buttons & 1))) eraseTravel(e.clientX, e.clientY);
      return;
    }
    var d = st.drawing;
    if (!d) return;
    if (objectivePen && d.sig==="@scratch" && !scratchpadVisible(d.anchor)) { finishStroke(); return; }
    var dx = e.clientX - d.lastX, dy = e.clientY - d.lastY;
    if (dx * dx + dy * dy < 2.2) return;

    var oldRect = d.rect;
    var rect = updateInkRect(d);
    var moved = rect.left !== oldRect.left || rect.top !== oldRect.top ||
      rect.width !== oldRect.width || rect.height !== oldRect.height;
    var rx = (e.clientX - rect.left) / rect.width;
    var ry = (e.clientY - rect.top) / rect.height;
    d.s.pts.push([Math.round(rx * 1e4) / 1e4, Math.round(ry * 1e4) / 1e4]);
    d.s.pv.push(e.type==="pointerup" ? (d.s.pv[d.s.pv.length-1] || 5) : Math.round((e.pressure || 0.5) * 10));
    if (d.s.pts.length > 700) { d.s.pts.splice(1, 1); d.s.pv.splice(1, 1); }
    d.lastX = e.clientX; d.lastY = e.clientY;

    if (moved || d.s.t === "line" || d.s.t === "laser") { drawLater(); return; }
    /* 지금 긋는 선만 덧그린다 — 손을 뗄 때 전체를 다시 그린다 */
    var prev = d.s.pts[d.s.pts.length - 2] || d.s.pts[0];
    var p1 = project(prev, rect);
    var ctx2 = ctx;
    ctx2.save();
    ctx2.setTransform(dpr, 0, 0, dpr, 0, OVERSCAN * dpr);
    if (objectivePen && d.sig==="@scratch") {
      ctx2.beginPath();ctx2.rect(rect.left,rect.top,rect.width,rect.height);ctx2.clip();
    }
    styleOf(ctx2, d.s);
    if (d.s.t === "cal") {
      var qi=d.s.pts.length-1;
      paintNib(ctx2,p1,project(d.s.pts[qi],rect),widthAt(d.s,qi-1),widthAt(d.s,qi));
    } else {
      ctx2.lineWidth = widthAt(d.s, d.s.pts.length - 1);
      ctx2.beginPath();
      ctx2.moveTo(p1[0], p1[1]);
      ctx2.lineTo(e.clientX, e.clientY);
      ctx2.stroke();
    }
    ctx2.restore();
    resetCTX(ctx2);
  }

  function onUp(e) {
    if (e && e.pointerType === "touch") { touchUp(e); return; }
    lastErase = null;
    ringHide();
    if (st.eraseMode) {
      st.eraseMode = false;
      paint();
      return;
    }
    if (e && e.type==="pointerup" && st.drawing && !isSecondaryPen(e)) onMove(e);
    finishStroke();
  }

  function finishStroke() {
    var d = st.drawing;
    if (!d) return;
    st.drawing = null;
    if(d.s.t==="laser"){laserTrail=d;d.ended=nowMs();drawLater();return;}
    if (!d.s.pts.length || (d.s.t==="line" && d.s.pts.length===1)) { drawLater(); return; }
    var r = store(d.rid);
    r.strokes.push(d.s);
    st.undo.push({ type: "add", rid: d.rid });
    if (st.undo.length > 40) st.undo.shift();
    markChanged();
  }

  function eraseAt(x, y, rad) {
    var ps = panels(), removed = [];
    for (var i = 0; i < ps.length; i++) {
      var rid = roundOf(ps[i]);
      var r = st.rounds[rid];
      if (!r || !r.strokes) continue;
      for (var j = r.strokes.length - 1; j >= 0; j--) {
        var s = r.strokes[j];
        var blk = blockBy(ps[i], s.b, s.sig);
        if (!blk) continue;
        var rect = inkRect(blk);
        var near = false;
        var lim = rad + Math.max(2, (Number(s.w) || 2) * 1.6);
        // Test stroke segments as well as samples. Sparse long straight
        // strokes are erasable anywhere along their visible path.
        var prior = null;
        for (var k = 0; k < s.pts.length && !near; k++) {
          var cur = project(s.pts[k], rect);
          if (!prior) near = Math.hypot(cur[0] - x, cur[1] - y) < lim;
          else {
            var vx = cur[0] - prior[0], vy = cur[1] - prior[1], len2 = vx*vx + vy*vy;
            var t = len2 ? Math.max(0, Math.min(1, ((x-prior[0])*vx + (y-prior[1])*vy)/len2)) : 0;
            near = Math.hypot(prior[0]+t*vx-x,prior[1]+t*vy-y) < lim;
          }
          prior = cur;
        }
        if (near) {
          removed.push({ rid: rid, i: j, s: s });
          r.strokes.splice(j, 1);
        }
      }
    }
    if (!removed.length) return;
    st.undo.push({ type: "del", items: removed });
    if (st.undo.length > 40) st.undo.shift();
    __rid = removed[0].rid;
    var erasedAt=nowMs();
    removed.forEach(function(item){if(st.rounds[item.rid])st.rounds[item.rid].at=erasedAt;});
    markChanged();
    drawLater();
  }

  function undo() {
    var a = st.undo.pop();
    if (!a) return;
    if (a.type === "add") {
      var r = st.rounds[a.rid];
      if (r && r.strokes.length) r.strokes.pop();
    } else {
      var restoredAt = nowMs();
      for (var i = a.items.length - 1; i >= 0; i--) {
        var it = a.items[i];
        if (!st.rounds[it.rid]) st.rounds[it.rid] = { at: 0, strokes: [] };
        st.rounds[it.rid].strokes.splice(Math.min(it.i, st.rounds[it.rid].strokes.length), 0, it.s);
        st.rounds[it.rid].at = restoredAt;
      }
    }
    __rid = a.rid || (a.items && a.items[0] && a.items[0].rid) || "";
    markChanged();
    drawLater();
  }

  /* 지금 보고 있는 회차 id — __rid 가 없거나 사라졌으면 화면의 회차로 */
  function curRid() {
    var ps = panels();
    if (quizPen) ps = ps.filter(function(p){var r=inkRect(p);return r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth;});
    if (__rid && st.rounds[__rid] && ps.some(function(p){return roundOf(p)===__rid;})) return __rid;
    for (var i = 0; i < ps.length; i++) {
      var rid = roundOf(ps[i]);
      var r = st.rounds[rid];
      if (r && r.strokes && r.strokes.length) return rid;
    }
    return ps.length ? roundOf(ps[0]) : "";
  }

  /* 현재 회차의 획 전체 지우기 — 되돌리기(↶)로 되살릴 수 있게 남긴다 */
  function clearRound(rid) {
    rid = rid || curRid();
    var r = st.rounds[rid];
    if (!rid || !r || !r.strokes || !r.strokes.length) {
      st.note = "지울 획이 없습니다";
      st.noteUntil = nowMs() + 1400;
      paintNote();
      return 0;
    }
    var items = [];
    for (var i = 0; i < r.strokes.length; i++) items.push({ rid: rid, i: i, s: r.strokes[i] });
    st.undo.push({ type: "del", items: items });
    if (st.undo.length > 40) st.undo.shift();
    var n = r.strokes.length;
    r.strokes = [];
    r.at = nowMs();
    st.at = r.at;
    __rid = rid;
    markChanged();
    paint();
    st.note = "🧽 획 " + n + "개 지움 · ↶ 되돌리기";
    st.noteUntil = nowMs() + 1800;
    paintNote();
    return n;
  }

  /* Main tray: scope to the displayed lecture or the active problem set. */
  function menuClearInk() {
    if (st.drawing || st.eraseMode) return;
    var ps = panels(), ids = [];
    if (quizPen) {
      ids = Array.from(new Set(ps.map(roundOf)));
    } else if(embedPen && embedPen.frame.isConnected && !embedPen.frame.hidden){
      // Include every saved page of this embedded lesson, even outside the viewport.
      var prefix="lesson:"+embedPen.lesson+":";
      ids=Object.keys(st.rounds).filter(function(id){return id.indexOf(prefix)===0;});
    } else if (ps.length) {
      var score = -Infinity, active = ps[0];
      ps.forEach(function (p) {
        var r = inkRect(p);
        var h = Math.min(innerHeight, r.bottom) - Math.max(0, r.top);
        if (h > score) { score = h; active = p; }
      });
      ids = [roundOf(active)];
    }
    ids = ids.filter(function (id) {
      var r = st.rounds[id]; return !!(r && r.strokes && r.strokes.length);
    });
    if (!ids.length) { fxHint("지울 필기가 없습니다"); return; }
    var label = quizPen ? "이 문제 세트" : "현재 강의";
    if (!window.confirm(label + "의 필기를 모두 지울까요?\n답안과 포스트잇은 그대로 남습니다. '되돌리기'로 복구할 수 있습니다.")) return;
    var items = [], at = nowMs();
    ids.forEach(function (rid) {
      var r = st.rounds[rid];
      r.strokes.forEach(function (stroke, i) { items.push({rid:rid,i:i,s:stroke}); });
      r.strokes = [];
      r.at = at;
    });
    st.undo.push({type:"del",items:items});
    if (st.undo.length > 40) st.undo.shift();
    __rid = ids[0];
    markChanged();
    fxHint("필기 " + items.length + "획 지웠습니다 · ↶ 되돌리기");
  }

  /* ── 두 손가락: 넘기기 + 핀치 확대 ──────────────────────────
     2026-12-14(3차) 갤탭 — 여기서 넣던 커스텀 두 손가락 스크롤/핀치(st.zoom)를
     완전히 들어냈다. 직접 scrollBy·applyZoom 하던 탓에 브라우저 기본 스크롤·
     핀치 줌과 서로 싸워 화면이 이상하게 확대·축소되던 원인.
     이제 레이어는 손가락을 아예 받지 않고(pointer-events:none,
     touch-action:pan-x pan-y pinch-zoom), 손가락 스크롤·핀치 줌은 브라우저가 한다. */

  /* ── 화면 부품 ─────────────────────────────────────────── */
  var CSS = [
    ".fx-pen-btn{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;gap:3px;",
    "height:34px;min-width:34px;padding:0 8px;border-radius:12px;cursor:pointer;font:inherit;font-size:12px;",
    "font-weight:800;letter-spacing:-.3px;line-height:1;color:#334155;",
    "background:linear-gradient(180deg,#FFFFFF,#F1F5FD);border:1.5px solid #DCE4F2;box-shadow:0 2px 0 #DCE4F2;",
    "-webkit-tap-highlight-color:transparent}",
    ".fx-pen-btn:hover{background:#EFF6FF}",
    ".fx-pen-btn[aria-pressed=true]{color:#4A2B00;background:linear-gradient(180deg,#FFE49B,#FBBF24);",
    "border-color:#F59E0B;box-shadow:0 2px 0 #D97706}",
    "html[data-theme=dark] .fx-pen-btn{color:#C9D6E8;background:linear-gradient(180deg,#2A3B56,#1E293B);",
    "border-color:#3B4E6B;box-shadow:0 2px 0 #16233A}",
    "html[data-theme=dark] .fx-pen-btn[aria-pressed=true]{color:#1C1917;background:linear-gradient(180deg,#FDE68A,#FBBF24);",
    "border-color:#FCD34D;box-shadow:0 2px 0 #B45309}",
    "@media (max-width:480px){.fx-pen-btn .fx-pen-tx{display:none}.fx-pen-btn{padding:0 7px}}",

    ".fx-pen-layer{position:fixed;left:0;top:0;z-index:15;display:none;pointer-events:none!important;will-change:transform}",
    ".fx-pen-layer.on{display:block}",
    "html.fx-pen-input-on #oq-main :is(.oq-question,.oq-review-panel){touch-action:pan-x pan-y pinch-zoom;-webkit-user-select:none;user-select:none}",
    "html.fx-pen-input-on.fx-stylus-gesture #oq-main :is(.oq-question,.oq-review-panel){touch-action:none}",
    "html.fx-pen-input-on.fx-objective-gutter-gesture body{touch-action:none;-webkit-user-select:none;user-select:none}",
    "html.fx-pen-input-on :is(.round-panel,.container){touch-action:pan-x pan-y pinch-zoom;-webkit-user-select:none;user-select:none}",
    "html.fx-pen-input-on.fx-stylus-gesture :is(.round-panel,.container){touch-action:none}",
    "html.fx-pen-input-on :is(.round-panel,.container,#oq-main .oq-question,#oq-main .oq-review-panel) :is("+INK_RAILS+"):not(.sim-wrap,[data-simulator],.sim-wrap *,[data-simulator] *){touch-action:pan-x pan-y pinch-zoom!important}",
    "html.fx-pen-input-on.fx-stylus-gesture :is(.round-panel,.container,#oq-main .oq-question,#oq-main .oq-review-panel) :is("+INK_RAILS+"):not(.sim-wrap,[data-simulator],.sim-wrap *,[data-simulator] *){touch-action:none!important}",
    "html.fx-pen-input-on :is(.round-panel,.container) :is(input,textarea,[contenteditable]:not([contenteditable=false])){-webkit-user-select:text;user-select:text}",
    
    /* 도구 바 — body 직속 · 화면 하단 고정 (스크롤·확대와 무관) */
    ".fx-pen-bar{position:fixed;left:0;right:0;margin:0 auto;width:max-content;",
    "bottom:calc(10px + env(safe-area-inset-bottom,0px) + var(--fx-upd-h,0px));z-index:62;display:none;",
    "align-items:center;gap:5px;flex-direction:column;justify-content:center;box-sizing:border-box;",
    "max-width:calc(100vw - 16px);padding:7px 8px;border-radius:16px;",
    "background:#FFFFFF;border:1.5px solid #93C5FD;color:#1E3A8A;font-family:inherit;",
    "box-shadow:0 10px 26px -14px rgba(37,99,235,.6),0 1px 3px rgba(16,24,40,.18)}",
    ".fx-pen-bar.on{display:flex}",
    ".fx-pen-row{display:flex;align-items:center;gap:4px;flex-wrap:wrap;justify-content:center;max-width:100%}",
    ".fx-pen-t{appearance:none;border:0;background:transparent;cursor:pointer;font:inherit;flex:0 0 auto;",
    "min-width:38px;height:38px;padding:0 9px;border-radius:11px;display:inline-flex;align-items:center;",
    "justify-content:center;gap:4px;font-size:12px;font-weight:800;color:#334155;line-height:1;white-space:nowrap}",
    ".fx-pen-t:hover{background:#EFF6FF}",
    ".fx-pen-t[aria-pressed=true]{background:#1D4ED8;color:#fff}",
    ".fx-pen-t .fx-pen-tx{font-size:10.5px;font-weight:800;letter-spacing:-.3px}",
    "@media (max-width:760px){.fx-pen-t .fx-pen-tx{display:none}.fx-pen-t{min-width:36px;padding:0 6px}}",
    /* 폰에서는 도구 바를 낮게 — 아이콘만, 슬라이더는 짧게 (교안을 가리지 않게) */
    "@media (max-width:480px){.fx-pen-bar{padding:6px 6px 5px;gap:2px;border-radius:14px}",
    ".fx-pen-row{gap:3px}",
    ".fx-pen-pre{padding:0;width:36px;height:34px;justify-content:center}",
    ".fx-pen-pre .fx-pen-pre-tx{display:none}",
    ".fx-pen-t{min-width:36px;height:34px;padding:0 4px}",
    ".fx-pen-sw{width:20px;height:20px}",
    ".fx-pen-size{gap:4px;padding:0}",
    ".fx-pen-dot{width:26px;height:26px}",
    ".fx-pen-range{width:64px}",
    ".fx-pen-num{min-width:26px;font-size:9.5px}}",

    ".fx-pen-sw{appearance:none;border:2px solid #fff;width:22px;height:22px;border-radius:50%;cursor:pointer;",
    "box-shadow:0 0 0 1.5px #CBD5E1;padding:0;flex:0 0 auto}",
    ".fx-pen-sw[aria-pressed=true]{box-shadow:0 0 0 2.5px #1D4ED8}",
    ".fx-pen-sep{width:1px;height:24px;background:#E2E8F0;margin:0 2px;flex:0 0 auto}",
    ".fx-pen-note{flex:0 0 auto;font-size:9.5px;font-weight:700;color:#64748B;line-height:1.2}",
    /* 굵기 슬라이더 + 미리보기 점 */
    ".fx-pen-size{display:inline-flex;align-items:center;gap:6px;flex:0 0 auto;padding:0 4px}",
    ".fx-pen-dot{width:30px;height:30px;border-radius:50%;flex:0 0 auto;display:grid;place-items:center;",
    "background:#F1F5F9;box-shadow:inset 0 0 0 1px #E2E8F0}",
    ".fx-pen-dot i{display:block;border-radius:50%;background:#1E293B}",
    ".fx-pen-range{width:92px;accent-color:#2563EB;cursor:pointer;margin:0}",
    ".fx-pen-num{font-size:10px;font-weight:800;color:#475569;font-variant-numeric:tabular-nums;min-width:34px;text-align:right}",
    /* 즐겨찾기 4종 */
    ".fx-pen-pre{appearance:none;cursor:pointer;font:inherit;font-size:10.5px;font-weight:800;letter-spacing:-.3px;flex:0 0 auto;white-space:nowrap;",
    "display:inline-flex;align-items:center;gap:3px;height:28px;padding:0 8px;border-radius:9px;",
    "border:1.5px solid #E2E8F0;background:#F8FAFC;color:#334155;line-height:1}",
    ".fx-pen-pre[aria-pressed=true]{border-color:#2563EB;background:#EFF6FF;color:#1D4ED8}",
    ".fx-pen-zoom{appearance:none;cursor:pointer;font:inherit;font-size:10px;font-weight:800;",
    "height:24px;padding:0 7px;border-radius:8px;border:1.5px solid #BFDBFE;background:#EFF6FF;color:#1D4ED8;line-height:1}",
    "html[data-theme=dark] .fx-pen-bar{background:#16233A;border-color:#3B82F6;color:#DBEAFE;",
    "box-shadow:0 10px 26px -16px rgba(0,0,0,.9)}",
    "html[data-theme=dark] .fx-pen-t{color:#C9D6E8}",
    "html[data-theme=dark] .fx-pen-t:hover{background:#1E3A8A}",
    "html[data-theme=dark] .fx-pen-t[aria-pressed=true]{background:#3B82F6;color:#fff}",
    "html[data-theme=dark] .fx-pen-sep{background:#2C3B52}",
    "html[data-theme=dark] .fx-pen-note{color:#94A3B8}",
    "html[data-theme=dark] .fx-pen-dot{background:#1E293B;box-shadow:inset 0 0 0 1px #334155}",
    "html[data-theme=dark] .fx-pen-dot i{background:#E2E8F0}",
    "html[data-theme=dark] .fx-pen-num{color:#94A3B8}",
    "html[data-theme=dark] .fx-pen-pre{background:#1E293B;border-color:#334155;color:#CBD5E1}",
    "html[data-theme=dark] .fx-pen-pre[aria-pressed=true]{border-color:#3B82F6;background:#1E3A8A;color:#DBEAFE}",

    /* ── 플로팅 지우개 패널 (fx-er-float) ─────────────────────────── */
    ".fx-er-float{position:fixed;right:52px;top:calc(58px + env(safe-area-inset-top,0px));z-index:63;",
    "display:none;flex-direction:column;gap:5px;box-sizing:border-box;max-width:calc(100vw - 20px);",
    "padding:8px 9px 9px;border-radius:16px;font-family:inherit;",
    "background:#FFFFFF;border:1.5px solid #FCD34D;color:#78350F;",
    "box-shadow:0 14px 30px -18px rgba(120,53,15,.55),0 1px 3px rgba(16,24,40,.16)}",
    ".fx-er-float.on{display:flex}",
    ".fx-er-float[data-side=left]{left:52px;right:auto}",
    ".fx-er-float{max-width:calc(100vw - 62px);min-width:min(177px,calc(100vw - 62px));overflow:auto;max-height:calc(100dvh - 18px)}",
    ".fx-er-float .fx-er-hd{padding:2px 0}.fx-er-float .fx-er-hd b{display:flex;align-items:center;gap:5px}",
    ".fx-er-float .fx-er-x{width:32px;height:32px}.fx-er-float :is(.fx-er-sz,.fx-er-btn){min-height:33px}",
    ".fx-er-float .fx-er-row{gap:5px}",
    ".fx-er-hd{display:flex;align-items:center;gap:6px;font-size:12px;font-weight:900;letter-spacing:-.3px;line-height:1}",
    ".fx-er-hd b{flex:1 1 auto;font-weight:900}",
    ".fx-er-x{appearance:none;border:0;background:#FEF3C7;color:#92400E;cursor:pointer;font:inherit;",
    "font-size:11px;font-weight:900;line-height:1;width:24px;height:24px;border-radius:8px;flex:0 0 auto}",
    ".fx-er-row{display:flex;align-items:center;gap:4px;flex-wrap:wrap}",
    ".fx-er-sz{appearance:none;cursor:pointer;font:inherit;font-size:10.5px;font-weight:800;letter-spacing:-.3px;",
    "display:inline-flex;align-items:center;gap:4px;height:28px;padding:0 8px;border-radius:9px;line-height:1;",
    "border:1.5px solid #FDE68A;background:#FFFBEB;color:#92400E;white-space:nowrap}",
    ".fx-er-sz i{display:block;border-radius:50%;background:#F59E0B;opacity:.85}",
    ".fx-er-sz[aria-pressed=true]{background:#F59E0B;border-color:#B45309;color:#fff;box-shadow:0 2px 0 #B45309}",
    ".fx-er-sz[aria-pressed=true] i{background:#fff;opacity:1}",
    ".fx-er-btn{appearance:none;cursor:pointer;font:inherit;font-size:10.5px;font-weight:800;letter-spacing:-.3px;",
    "display:inline-flex;align-items:center;gap:3px;height:28px;padding:0 8px;border-radius:9px;line-height:1;",
    "border:1.5px solid #E2E8F0;background:#F8FAFC;color:#334155;white-space:nowrap}",
    ".fx-er-btn:hover{background:#EFF6FF}",
    ".fx-er-btn.go{border-color:#2563EB;background:#EFF6FF;color:#1D4ED8}",
    ".fx-er-btn[aria-pressed=true]{border-color:#B45309;background:#F59E0B;color:#fff}",
    "html[data-theme=dark] .fx-er-float{background:#16233A;border-color:#B45309;color:#FDE68A;",
    "box-shadow:0 14px 30px -18px rgba(0,0,0,.9)}",
    "html[data-theme=dark] .fx-er-x{background:#3F2D14;color:#FDE68A}",
    "html[data-theme=dark] .fx-er-sz{background:#2A2011;border-color:#7C4A0C;color:#FDE68A}",
    "html[data-theme=dark] .fx-er-btn{background:#1E293B;border-color:#334155;color:#CBD5E1}",

    /* 지우개 커서 링 — 지름 = 지우개 크기 */
    ".fx-er-ring{position:fixed;left:0;top:0;width:34px;height:34px;border-radius:50%;z-index:61;display:none;",
    "pointer-events:none;transform:translate(-50%,-50%);box-sizing:border-box;",
    "border:1.5px dashed rgba(217,119,6,.95);background:rgba(251,191,36,.18);",
    "box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.75)}",
    ".fx-er-ring.on{display:block}",
    ".fx-er-ring[data-barrel=hover]{background:transparent;border-color:#B45309}",
    ".fx-er-ring[data-barrel]::after{content:'지우개';position:absolute;left:50%;top:calc(100% + 3px);transform:translateX(calc(-50% + var(--fx-er-label-shift,0px)));white-space:nowrap;border-radius:6px;padding:3px 6px;background:#78350F;color:#FFF7ED;font:700 10px/1.3 system-ui;box-shadow:0 1px 4px #0006}",
    ".fx-er-ring.fx-er-label-up::after{top:auto;bottom:calc(100% + 3px)}",


    /* ── 플로팅 포스트잇 (fx-sticky) ───────────────────────────── */
    ".fx-sticky{position:fixed;z-index:56;width:252px;max-width:calc(100vw - 18px);box-sizing:border-box;",
    "display:flex;flex-direction:column;border-radius:14px;overflow:hidden;",
    "background:#FEF3C7;border:1.5px solid #F59E0B;color:#78350F;font-family:inherit;",
    "box-shadow:0 14px 28px -16px rgba(120,53,15,.6),0 2px 0 #F59E0B;",
    "-webkit-tap-highlight-color:transparent}",
    ".fx-sticky[data-c=m]{background:#D1FAE5;border-color:#10B981;color:#064E3B;box-shadow:0 14px 28px -16px rgba(6,78,59,.55),0 2px 0 #10B981}",
    ".fx-sticky[data-c=p]{background:#FCE7F3;border-color:#EC4899;color:#831843;box-shadow:0 14px 28px -16px rgba(131,24,67,.45),0 2px 0 #EC4899}",
    ".fx-sticky-hd{display:flex;align-items:center;gap:3px;padding:4px 5px 4px 7px;cursor:grab;",
    "touch-action:none;user-select:none;-webkit-user-select:none;background:rgba(255,255,255,.42);",
    "border-bottom:1px solid rgba(120,53,15,.14);min-height:30px}",
    ".fx-sticky-hd:active{cursor:grabbing}",
    ".fx-sticky-grip{font-size:12px;line-height:1;flex:0 0 auto}",
    ".fx-sticky-sw{display:flex;gap:4px;margin:0 2px 0 4px;flex:0 0 auto}",
    ".fx-sticky-dot{appearance:none;padding:0;cursor:pointer;width:15px;height:15px;border-radius:50%;",
    "border:1.5px solid rgba(0,0,0,.18);box-sizing:border-box}",
    ".fx-sticky-dot[aria-pressed=true]{box-shadow:0 0 0 2px #1D4ED8;border-color:#fff}",
    ".fx-sticky-b{appearance:none;border:0;background:transparent;cursor:pointer;font:inherit;flex:0 0 auto;",
    "font-size:12px;font-weight:900;line-height:1;color:inherit;width:26px;height:26px;border-radius:8px;",
    "display:inline-flex;align-items:center;justify-content:center;opacity:.72;margin-left:auto}",
    ".fx-sticky-b:hover{opacity:1;background:rgba(255,255,255,.55)}",
    ".fx-sticky-b.fx-sticky-del{margin-left:0}",
    ".fx-sticky-b.arm{opacity:1;background:#DC2626;color:#fff;font-size:10px;width:auto;padding:0 7px}",
    ".fx-sticky-ta{display:block;width:100%;box-sizing:border-box;border:0;background:transparent;resize:none;",
    "padding:8px 10px 10px;min-height:104px;font:inherit;font-size:13.5px;line-height:1.55;color:inherit;",
    "outline:none;overflow:auto}",
    ".fx-sticky-ta::placeholder{color:rgba(120,53,15,.45)}",
    ".fx-sticky-pv{display:none;padding:2px 10px 9px;font-size:12.5px;line-height:1.4;white-space:nowrap;",
    "overflow:hidden;text-overflow:ellipsis;opacity:.8}",
    ".fx-sticky.fold .fx-sticky-ta{display:none}",
    ".fx-sticky.fold .fx-sticky-pv{display:block}",
    ".fx-sticky.fold .fx-sticky-hd{border-bottom:0}",
    ".fx-notes{display:contents}",
    "@media (max-width:480px){.fx-sticky{width:216px}.fx-sticky-ta{min-height:88px;font-size:13px}}",

    /* ── 2026-12-17 · 필기탭 (오른쪽 가장자리 탭) ────────────────────────
       윤인수 님: "상단 필기메뉴는 없애도 된다 — 필기탭을 눌러 도구를 펼치고,
       접어도(접힌 상태에서도) 화면 위에 필기가 되어야 한다".
       · 탭은 늘 화면에 떠 있다(오른쪽 가장자리 32% 높이에서 시작).
       · 누르면 도구 패널이 펼쳐지고, 다시 누르면 접힌다 — 필기 모드는 그대로.
       · 꾹 눌러 끌면 탭이 손끝을 따라 움직이고, 그 자리를 기억한다. */
    ".fx-pen-tab{position:fixed;right:0;top:32%;z-index:60;display:flex;flex-direction:column;",
    "align-items:center;justify-content:center;gap:4px;box-sizing:border-box;width:46px;padding:10px 0 11px;",
    "border-radius:15px 0 0 15px;border:1.5px solid #F59E0B;border-right:0;cursor:grab;",
    "font:inherit;font-size:10.5px;font-weight:900;letter-spacing:-.3px;line-height:1;color:#4A2B00;",
    "background:linear-gradient(180deg,#FFE49B,#FBBF24);touch-action:pan-y;user-select:none;-webkit-user-select:none;",
    "box-shadow:-3px 2px 14px -6px rgba(180,83,9,.75);-webkit-tap-highlight-color:transparent;",
    "transition:box-shadow .12s ease, background .12s ease}",
    ".fx-pen-tab .fx-pen-tab-ic{font-size:18px;line-height:1;pointer-events:none}",
    ".fx-pen-tab .fx-pen-tab-tx{pointer-events:none}",
    ".fx-pen-tab .fx-pen-tab-dot{position:absolute;top:6px;right:6px;width:8px;height:8px;border-radius:50%;",
    "background:#DC2626;box-shadow:0 0 0 2px #fff;display:none}",
    ".fx-pen-tab.is-on{background:linear-gradient(180deg,#93C5FD,#3B82F6);border-color:#1D4ED8;color:#fff;",
    "box-shadow:-3px 2px 16px -6px rgba(29,78,216,.85)}",
    ".fx-pen-tab.is-on .fx-pen-tab-dot{display:block}",
    ".fx-pen-tab.is-fold .fx-pen-tab-dot{animation:fxPenPulse 1.6s ease-in-out infinite}",
    ".fx-pen-tab.fx-lp-hold{box-shadow:-3px 2px 18px -4px rgba(29,78,216,.95),0 0 0 3px rgba(37,99,235,.28)}",
    "@keyframes fxPenPulse{0%,100%{opacity:1}50%{opacity:.32}}",
    "html[data-theme=dark] .fx-pen-tab{color:#1C1917;background:linear-gradient(180deg,#FDE68A,#FBBF24);border-color:#FCD34D}",
    "html[data-theme=dark] .fx-pen-tab.is-on{color:#fff;background:linear-gradient(180deg,#2563EB,#1D4ED8);border-color:#3B82F6}",
    ".fx-pen-tab[data-side=left]{left:0;right:auto;border-radius:0 15px 15px 0;border-left:0;border-right:1px solid}",
    ".fx-pen-tab[data-side=right]{right:0;left:auto}",
    ".fx-pen-tab{touch-action:none}",
    "@media (max-width:600px) and (pointer:coarse){html body .fx-pen-tab{touch-action:none!important}}",
    ".fx-er-quick{position:fixed;right:2px;z-index:61;width:44px;height:44px;display:grid;place-items:center;padding:0;border-radius:12px;border:1px solid #9baabd;background:#f6f8fb;color:#234063;box-shadow:0 3px 10px #0f172a25;cursor:pointer;touch-action:manipulation}",
    ".fx-er-quick[data-side=left]{left:2px;right:auto}",
    ".fx-er-quick[hidden]{display:none!important}",
    "html[data-theme=dark] .fx-er-quick{background:#24334a;color:#dbeafe;border-color:#5c7290}",
    ".fx-er-quick[aria-pressed=true],html[data-theme=dark] .fx-er-quick[aria-pressed=true]{background:#1d4ed8;color:white;border-color:#93c5fd}",
    "@media print{.fx-er-quick{display:none!important}}",
    ".fx-pen-bar[data-side]{bottom:auto;margin:0;width:min(298px,calc(100vw - 62px));max-height:calc(100dvh - 24px);overflow:auto;justify-content:flex-start}",
    ".fx-pen-bar[data-side=left]{left:50px;right:auto}",
    ".fx-pen-bar[data-side=right]{right:50px;left:auto}",
    "@media print{.fx-pen-tab{display:none!important}}",

    /* ── 필기 패널 — 접기/펼치기 · 자리 옮기기 · 메뉴 줄 ── */
    ".fx-pen-bar.fx-pen-floatpos{z-index:62}",
    ".fx-pen-grip{appearance:none;border:0;background:transparent;cursor:grab;font:inherit;",
    "font-size:14px;font-weight:900;line-height:1;color:#94A3B8;flex:0 0 auto;width:22px;height:38px;",
    "display:inline-flex;align-items:center;justify-content:center;border-radius:8px;touch-action:none;",
    "-webkit-tap-highlight-color:transparent}",
    ".fx-pen-grip:hover{background:#EFF6FF;color:#1D4ED8}",
    "html[data-theme=dark] .fx-pen-grip{color:#64748B}",
    ".fx-pen-menu{display:flex;align-items:center;gap:4px;flex-wrap:wrap;justify-content:center;max-width:100%;",
    "padding-top:6px;border-top:1px solid #E2E8F0}",
    "html[data-theme=dark] .fx-pen-menu{border-top-color:#2C3B52}",
    ".fx-pen-m{appearance:none;border:1.5px solid #E2E8F0;background:#F8FAFC;cursor:pointer;font:inherit;",
    "display:inline-flex;align-items:center;gap:4px;height:30px;padding:0 9px;border-radius:10px;line-height:1;",
    "font-size:11px;font-weight:800;letter-spacing:-.3px;color:#334155;white-space:nowrap;flex:0 0 auto;",
    "touch-action:none;-webkit-tap-highlight-color:transparent}",
    ".fx-pen-m:hover{background:#EFF6FF;border-color:#BFDBFE}",
    ".fx-pen-m[aria-pressed=true]{border-color:#2563EB;background:#EFF6FF;color:#1D4ED8}",
    ".fx-pen-m .fx-pen-m-ic{font-size:12px;line-height:1;pointer-events:none}",
    ".fx-pen-m .fx-pen-m-tx{pointer-events:none}",
    "html[data-theme=dark] .fx-pen-m{background:#1E293B;border-color:#334155;color:#CBD5E1}",
    "html[data-theme=dark] .fx-pen-m[aria-pressed=true]{background:#1E3A8A;border-color:#3B82F6;color:#DBEAFE}",
    "@media (max-width:480px){.fx-pen-m .fx-pen-m-tx{display:none}.fx-pen-m{width:34px;height:28px;padding:0;justify-content:center}}",
    "@media (max-width:760px){.fx-pen-m .fx-pen-m-tx{font-size:10px}}",
    ".fx-pen-bar .fx-lp-drag{opacity:.55;outline:2px dashed #2563EB;outline-offset:1px;border-radius:11px}",
    ".nav-badge.fx-lp-drag,.fx-st.fx-lp-drag{opacity:.6;outline:2px dashed #2563EB;outline-offset:2px;",
    "transform:scale(.97);box-shadow:0 6px 16px -8px rgba(29,78,216,.9)!important}",
    /* 필기탭이 있는 교안에서는 상단 탭의 계산기 단추를 숨긴다 — 계산기는 필기 패널 메뉴로 옮겼다 */
    "html.fx-pen-ui .pagenav [data-fx-calc-open]:not(.ed-direct-control){display:none!important}",
    ".fx-pen-hint{position:fixed;left:50%;transform:translateX(-50%);top:calc(64px + env(safe-area-inset-top,0px));",
    "z-index:62;padding:8px 12px;border-radius:12px;background:rgba(17,24,39,.92);color:#fff;",
    "font-family:inherit;font-size:12px;font-weight:700;line-height:1.4;text-align:center;",
    "max-width:calc(100vw - 28px);box-shadow:0 10px 22px -12px rgba(0,0,0,.7);display:none;pointer-events:none}",
    ".fx-pen-hint.on{display:block}",
    ".fx-pen-fast-calc{display:none}",
    "#fx-pen-toolbox[data-layout=compact] .fx-pen-fast-calc{display:grid;place-items:center;min-width:52px;min-height:44px;padding:0 6px;border-radius:9px;border:1px solid var(--ed-line,#c8bebb);background:var(--ed-back,#f6f1e7);color:var(--ed-ink,#242f36);font:750 11px/1.15 system-ui;cursor:pointer;touch-action:manipulation}",
    "#fx-pen-toolbox[data-layout=compact] .fx-pen-fast-calc[aria-pressed=true]{border-color:var(--ed-accent,#875739);color:var(--ed-accent,#875739);background:var(--ed-wash,#efdfca)}",
    "#fx-pen-toolbox[data-layout=compact] [data-key=calc]{display:none!important}",
    "html:root body #fx-pen-toolbox[data-layout=compact][data-side]{max-height:min(calc(var(--pen-visible-height,100dvh) - 20px),max(158px,calc(var(--pen-visible-height,100dvh) * .55)))!important;touch-action:pan-y;scroll-padding-top:57px}",
    "html:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-head{padding:4px!important;gap:2px;top:0;min-height:49px}",
    "#fx-pen-toolbox[data-layout=compact] .fx-pen-head-actions{gap:3px}",
    "#fx-pen-toolbox[data-layout=compact] .fx-pen-swap{min-height:44px;padding:0 5px;font-size:10px}",
    "#fx-pen-toolbox[data-layout=compact] .fx-pen-close{width:44px;height:44px;touch-action:manipulation}",
    "#fx-pen-toolbox[data-layout=compact] .fx-pen-pre,#fx-pen-toolbox[data-layout=compact] .fx-pen-m{min-height:44px}",
    "#fxCalc[data-calc-compact=true]{box-sizing:border-box;left:calc(var(--calc-vv-left,0px) + max(6px,env(safe-area-inset-left,0px)));right:calc(var(--calc-vv-right,0px) + max(6px,env(safe-area-inset-right,0px)));bottom:calc(var(--calc-vv-bottom,0px) + max(8px,env(safe-area-inset-bottom,0px)));margin-left:auto;width:min(318px,calc(100vw - var(--calc-vv-left,0px) - var(--calc-vv-right,0px) - 16px));max-height:calc(var(--calc-vv-height,100dvh) - 18px);overflow-y:auto;overscroll-behavior:contain;touch-action:pan-y}",
    "body:has(#fx-pen-toolbox[data-layout=compact].on) #fxCalc[data-calc-compact=true]{top:calc(var(--calc-vv-top,0px) + max(6px,env(safe-area-inset-top,0px)));bottom:auto;max-height:max(72px,calc(var(--fx-case-drawer-top,50dvh) - var(--calc-vv-top,0px) - max(6px,env(safe-area-inset-top,0px)) - 8px))}",
    "#fxCalc[data-calc-compact=true] .fx-calc-head{position:sticky;top:-2px;z-index:2;border-radius:6px;background:var(--card,#fff9f0);flex-shrink:0}",
    "#fxCalc[data-calc-compact=true] :is(.fx-calc-display,.fx-calc-pad){flex-shrink:0}",
    "#fxCalc[data-calc-compact=true] .fx-calc-close{width:44px;height:44px;touch-action:manipulation}",
    "#fxCalc[data-calc-compact=true] .fx-calc-pad button{min-height:44px;touch-action:manipulation}",
    "@media print{.fx-pen-bar,.fx-pen-layer,.fx-pen-hint,.fx-pen-btn,.fx-pen-float,.fx-pen-tab,.fx-er-float,.fx-er-ring,.fx-sticky{display:none!important}}"
  ].join("");

  function injectCss() {
    if (document.getElementById("fxPenCss")) return;
    var s = el("style");
    s.id = "fxPenCss";
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  function penIcon(key) {
    if(key==="case")return '<svg class="sp-pen-glyph sp-case-glyph" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"><path class="sp-case-body" d="M4.8 9.1c1.1-1.5 3.7-2.2 7.2-2.2s6.1.7 7.2 2.2l1.9 2.7v5.9c0 1.8-1.4 3.2-3.2 3.2H6.1c-1.8 0-3.2-1.4-3.2-3.2v-5.9z"/><path d="M3 12h18M6.2 17.7h11.6M9 7.1l.55-2.6a1 1 0 0 1 1-.8h2.9a1 1 0 0 1 1 .8L15 7.1"/><path class="sp-pen-accent" d="M16.2 12v2.6m-1.15 0h2.3M6.4 15.5h3.2"/></svg>';

    var d = {pen:"M4 20l4-1 11-11-3-3L5 16zM14 7l3 3", cal:"M6 16l10-12 4 4L8 19zM7 17c-1-1-4 0-4 4 2 0 5-1 5-3", hi:"M6 15l9-10 4 4-9 10zM6 15l-2 4 4-1m3 3h8",line:"M5 19L19 5M5 17v2h2m10-14h2v2",laser:"M12 3v4m0 10v4M3 12h4m10 0h4m-9-4a4 4 0 1 0 0 8a4 4 0 1 0 0-8",er:"M4 14l9-9 6 6-8 8H8zM8 10l7 7m-4 2h9",undo:"M9 6L4 11l5 5M4 11h10a5 5 0 015 5",clear:"M4 7h16M9 7V4h6v3m3 0-1 13H7L6 7m4 3v7m4-7v7",eye:"M3 12s3-5 9-5 9 5 9 5-3 5-9 5-9-5-9-5zm9 0h.01",hidden:"M3 12s3-5 9-5 9 5 9 5-3 5-9 5-9-5-9-5zm1 7L20 5",calc:"M6 4h12v16H6zm3 4h6m-6 4h.01m3 0h.01m3 0h.01m-6 4h.01m3 0h.01m3 0h.01",hide:"M4 7h16M4 12h7m5 0h4M4 17h16",ai:"M12 3l2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5z",sticky:"M5 4h14v10l-5 5H5zm9 15v-5h5",fold:"M4 12h16",off:"M6 6l12 12M18 6L6 18"}[key];
    return '<svg class="sp-pen-glyph" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="'+d+'"/><path class="sp-pen-accent" d="M18 21h3"/></svg>';
  }
  function buildTab() {
    if (tabBtn) return;
    tabBtn=el("button","fx-pen-tab");
    tabBtn.type="button";
    tabBtn.setAttribute("aria-controls","fx-pen-toolbox");
    tabBtn.title="탭: 도구 열기 · 드래그: 왼쪽/오른쪽 도킹";
    tabBtn.innerHTML='<span class="fx-pen-tab-dot" aria-hidden="true"></span><span class="fx-pen-tab-ic" aria-hidden="true">'+penIcon("case")+'</span><span class="fx-pen-tab-tx">필통</span>';
    document.body.appendChild(tabBtn);
    quickEraser=el("button","fx-er-quick");
    quickEraser.type="button"; quickEraser.hidden=true;
    quickEraser.innerHTML=penIcon("er");
    quickEraser.addEventListener("click",function () {
      if (st.tool==="er") setTool(st.penTool); else setTool("er");
    });
    document.body.appendChild(quickEraser);
    readTabPos(); placeTab(st.tabPos);
    var start=null, blockClick=false;
    tabBtn.addEventListener("pointerdown",function(e){
      if(start || e.button!==0 || !e.isPrimary)return;
      blockClick=false;
      start={id:e.pointerId,x:e.clientX,y:e.clientY,top:tabBtn.getBoundingClientRect().top,old:st.tabPos,moved:false};
      // Let an initial vertical swipe on the phone dock reach the page.
      // Touch gets implicit capture; a deliberate sideways pull still docks it.
      try{tabBtn.setPointerCapture(e.pointerId);}catch(err){}
    });
    tabBtn.addEventListener("pointermove",function(e){
      if(!start||start.id!==e.pointerId)return;
      var dx=e.clientX-start.x,dy=e.clientY-start.y;
      if(!start.moved){
        if(Math.hypot(dx,dy)<10)return;

      }
      if(e.cancelable)e.preventDefault();start.moved=true;tabBtn.classList.add("fx-lp-hold");
      var width=innerWidth, h=innerHeight;
      var side=e.clientX<width*.46?"left":e.clientX>width*.54?"right":st.tabPos.side;
      placeTab({side:side,ratio:Math.max(0,Math.min(1,(start.top+dy)/h))});
    });
    function finish(e,cancelled){
      if(!start||start.id!==e.pointerId)return;
      var prev=start;start=null;tabBtn.classList.remove("fx-lp-hold");
      blockClick=prev.moved||cancelled;
      if(cancelled && prev.moved)placeTab(prev.old);
      else if(prev.moved){saveTabPos();placeTab(st.tabPos);}
    }
    tabBtn.addEventListener("pointerup",function(e){finish(e,false);});
    tabBtn.addEventListener("pointercancel",function(e){finish(e,true);});
    tabBtn.addEventListener("lostpointercapture",function(e){finish(e,true);});
    tabBtn.addEventListener("click",function(e){
      e.preventDefault();e.stopPropagation();
      if(blockClick && e.detail!==0){blockClick=false;return;}
      tapTab();
    });
    tabBtn.addEventListener("keydown",function(e){
      if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight")return;
      e.preventDefault();
      placeTab({side:e.key==="ArrowLeft"?"left":"right",ratio:st.tabPos.ratio});
      saveTabPos();
    });
  }
  /** 탭 한 번 — 꺼져 있으면 켜고, 켜져 있으면 패널을 접었다 편다 */
  function tapTab() {
    if (!st.on) { setOn(true); if (st.tool!=="er") setFold(false); return; }
    if(st.tool==="er"){setTool(st.penTool);setFold(false);return;}
    setFold(!st.fold);
    if (!st.fold) fxHint("도구를 펼쳤습니다");
    else fxHint("도구를 접었습니다 — 필기는 그대로 쓸 수 있어요");
  }

  function fxHint(msg) {
    st.note = msg;
    st.noteUntil = nowMs() + 2000;
    paintNote();
    say(msg);
  }

  function buildLayer() {
    canvas = el("canvas", "fx-pen-layer");
    canvas.setAttribute("aria-label", "필기 레이어");
    document.body.appendChild(canvas);
    ctx = canvas.getContext("2d");
    sizeCanvas();
    /* document captures ink; the fixed canvas never intercepts ordinary taps. */
  }

  function setTool(t, quiet) {
    if (!t) return;
    if (Object.prototype.hasOwnProperty.call(DEFAULT_WIDTH,t)) {
      st.penTool=t;
      st.size=st.widths[t];
    } else if (t!=="er" && t!=="laser") return;
    var previous=st.tool;
    if(previous!==t){
      finishStroke();
      if(t!=="laser"){laserTrail=null;clearTimeout(laserTimer);}
      st.eraseMode=false;lastErase=null;
    }
    st.tool = t;
    if (t === "er") {
      if(previous!=="er")st.erPrevFold=st.fold;
      st.fold=true;
      st.hide=false;
      if(st.on)showErFloat();
    } else {
      if(previous==="er" && st.erPrevFold!==null)st.fold=st.erPrevFold;
      st.erPrevFold=null;
      hideErFloat();
    }
    saveTool();
    // On a small touch viewport the visible tool drawer can cover handwriting.
    // Choosing a pen/laser folds the drawer while keeping ink mode active.
    if (!quiet) { if (st.on && penViewport().compact) st.fold=true; paint(); }
  }

  function saveTool() {
    try {
      localStorage.setItem(LS_TOOL, JSON.stringify({ tool: st.tool, penTool: st.penTool, color: st.color, size: st.size, widths: st.widths }));
    } catch (e) {}
  }
  function readTool() {
    try {
      var raw = localStorage.getItem(LS_TOOL);
      if (!raw) return;
      var o = JSON.parse(raw);
      if (!o || typeof o !== "object") return;
      if (o.tool && TOOLS.some(function (t) { return t.id === o.tool; })) st.tool = o.tool;
      if (o.color && /^#[0-9A-Fa-f]{3,8}$/.test(o.color)) st.color = o.color;
      if (Object.prototype.hasOwnProperty.call(DEFAULT_WIDTH,o.penTool)) st.penTool=o.penTool;
      if (Object.prototype.hasOwnProperty.call(DEFAULT_WIDTH,st.tool)) st.penTool=st.tool;
      if (o.widths && typeof o.widths==="object") {
        Object.keys(DEFAULT_WIDTH).forEach(function (k) {
          var v=Number(o.widths[k]);
          if (Number.isFinite(v) && v>=SIZE_MIN) st.widths[k]=Math.min(SIZE_MAX,v);
        });
      } else if (o.size != null) {
        var old=Number(o.size);
        if (Number.isFinite(old) && old>=SIZE_MIN) st.widths[st.penTool]=Math.min(SIZE_MAX,old);
      }
      st.size=st.widths[st.penTool];
    } catch (e) {}
  }

  function buildBar() {
    bar = el("div", "fx-pen-bar");
    bar.setAttribute("role", "toolbar");
    bar.setAttribute("aria-label", "필통 · 필기 도구");

    bar.id="fx-pen-toolbox";
    var head=el("div","fx-pen-head");
    var cap=el("div","fx-case-brand");
    cap.innerHTML=penIcon("case")+'<div><strong>필통</strong><small data-fx-case-current>볼펜</small></div>';
    head.appendChild(cap);
    swapBtn=el("button","fx-pen-swap","왼쪽으로");swapBtn.type="button";
    swapBtn.addEventListener("click",dockOtherSide);
    var headActions=el("div","fx-pen-head-actions");
    headActions.appendChild(swapBtn);
    var fastCalc=el("button","fx-pen-fast-calc","계산기");
    fastCalc.type="button";
    fastCalc.setAttribute("aria-pressed","false");
    fastCalc.setAttribute("aria-controls","fxCalc");
    fastCalc.addEventListener("click",function(ev){ev.preventDefault();ev.stopPropagation();menuCalc();});
    headActions.appendChild(fastCalc);
    var close=el("button","fx-pen-close","×");
    close.type="button";
    close.setAttribute("aria-label","필통 접기");
    close.addEventListener("click",function(){setFold(true);tabBtn.focus({preventScroll:true});});
    headActions.appendChild(close);head.appendChild(headActions);
    bar.appendChild(head);
    function group(label, cls) {
      var section=el("section","fx-pen-group");
      section.setAttribute("aria-label",label);
      var caption=el("h3","",label);
      var row=el("div","fx-pen-row "+(cls||""));section.append(caption,row);bar.appendChild(section);return row;
    }
    var row1=group("펜 선택","fx-pen-tools");
    TOOLS.forEach(function (t, i) {
      var b = el("button", "fx-pen-t");
      b.type = "button";
      b.setAttribute("data-tool", t.id);
      b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-label", t.label);
      b.title = t.label;
      b.innerHTML = penIcon(t.id) + '<span class="fx-pen-tx">' + t.label + "</span>";
      b.addEventListener("click", function (ev) { ev.preventDefault(); setTool(t.id); });
      row1.appendChild(b);
    });
    var colors=group("색상","fx-pen-colors");
    COLORS.forEach(function (c) {
      var b = el("button", "fx-pen-sw");
      b.type = "button";
      b.setAttribute("data-color", c);
      b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-label", "색 " + c);
      b.style.background = c;
      b.addEventListener("click", function (ev) { ev.preventDefault(); setColor(c); });
      colors.appendChild(b);
    });
    var row2 = group("즐겨찾기","fx-pen-presets");
    PRESETS.forEach(function (p) {
      var b = el("button", "fx-pen-pre");
      b.type = "button";
      b.setAttribute("data-preset", p.id);
      b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-label", "즐겨찾기 · " + p.label);
      b.title = p.label;
      b.innerHTML = '<span class="fx-pen-pre-chip" aria-hidden="true" style="background:'+p.color+'"></span><span class="fx-pen-pre-tx">' + p.label + "</span>";
      b.addEventListener("click", function (ev) { ev.preventDefault(); applyPreset(p); });
      row2.appendChild(b);
    });
    var widthRow=group("펜 굵기","fx-pen-width");

    var sizeWrap = el("div", "fx-pen-size");
    sizeDot = el("div", "fx-pen-dot");
    var dotI = el("i");
    sizeDot.appendChild(dotI);
    rangeEl = document.createElement("input");
    rangeEl.type = "range";
    rangeEl.className = "fx-pen-range";
    rangeEl.min = String(SIZE_MIN); rangeEl.max = String(SIZE_MAX); rangeEl.step = "0.5";
    rangeEl.setAttribute("aria-label", "펜 굵기 (0.5~30px)");
    sizeOut = el("span", "fx-pen-num", "2px");
    function onRange() {
      setSize(Number(rangeEl.value));
    }
    rangeEl.addEventListener("input", onRange);
    rangeEl.addEventListener("change", onRange);
    sizeWrap.appendChild(sizeDot);
    sizeWrap.appendChild(rangeEl);
    sizeWrap.appendChild(sizeOut);
    widthRow.appendChild(sizeWrap);

    zoomBtn = el("button", "fx-pen-zoom", "100%");
    zoomBtn.type = "button";
    zoomBtn.hidden = true;
    zoomBtn.title = "확대 배율 — 누르면 100% 로";
    zoomBtn.setAttribute("aria-label", "확대 배율 초기화");
    zoomBtn.addEventListener("click", function (ev) { ev.preventDefault(); applyZoom(1); });
    widthRow.appendChild(zoomBtn);

    /* ── 3줄: 메뉴 — 2026-12-17 · 윤인수 님 "필기탭 안에 계산기·수치 가리기도 같이 넣고,
       꾹 눌러 위치를 옮길 수 있게". 각 항목을 400ms 꾹 누른 채 끌면 순서가 바뀐다. */
    menuRow = group("편집 · 학습","fx-pen-menu");
    menuRow.setAttribute("data-fx-pen-menu", "");
    buildMenu(menuRow);
    var foot=el("div","fx-pen-footer");
    [["fold","도구 접기",function(){setFold(true);tabBtn.focus();}],
     ["off","필기 종료",function(){setOn(false);tabBtn.focus();}]].forEach(function(it){
      var b=el("button","fx-pen-t");b.type="button";b.setAttribute("data-act",it[0]);b.innerHTML=penIcon(it[0])+"<span>"+it[1]+"</span>";
      b.addEventListener("click",it[2]);foot.appendChild(b);
    });
    bar.appendChild(foot);


    noteEl = el("span", "fx-pen-note", "");
    bar.appendChild(noteEl);
    document.body.appendChild(bar);

    /* 메뉴 줄 — 꾹 눌러 끌어 순서 바꾸기 */
    lpSortRow(menuRow, {
      pick: "[data-key]",
      skip: function(node,ev){return ev.pointerType==="touch"&&bar&&bar.dataset.layout==="compact"&&bar.scrollHeight>bar.clientHeight+2;},
      isItem: function (c) { return !!(c.getAttribute && c.getAttribute("data-key")); },
      onStart: function () { say("끌어서 메뉴 자리를 바꾸세요"); },
      onEnd: function (node, moved) {
        if (!moved) return;
        saveMenuOrder(menuRow);
        say("메뉴 순서를 저장했습니다");
      }
    });

    hintEl = el("div", "fx-pen-hint", "S펜으로 쓰세요 · 필통을 누르면 도구가 접히고 펴집니다 · 끌면 왼쪽·오른쪽 자리 이동");
    document.body.appendChild(hintEl);
  }

  /* ══ 필기 패널 메뉴 (2026-12-17) ══════════════════════════════════
     계산기·수치 가리기를 이 패널로 옮기고, 자주 쓰는 것을 한 줄에 모았다.
     항목은 꾹 눌러 끌어 순서를 바꿀 수 있고(localStorage), 그 순서는 다음에 그대로다. */
  var MENU = [
    { k: "calc", ico: "🧮", tx: "계산기", title: "공학계산기 — 분수·SOLVE·삼각함수", run: menuCalc },
    { k: "hide", ico: "🙈", tx: "수치 가리기", title: "핵심 수치 가리기 — 교안의 법정 수치를 불러로 가린다", run: menuHide },
    { k: "ai", ico: "💡", tx: "AI 해설", title: "AI 심화 해설 모음", run: menuAiHub },
    { k: "sticky", ico: "📌", tx: "포스트잇", title: "포스트잇 추가 — 메모 카드를 띄웁니다", run: function () { addSticky(); } },
    { k: "undo", ico: "↶", tx: "되돌리기", title: "한 획 되돌리기", run: function () { undo(); } },
    { k: "eye", ico: "👁", tx: "숨기기", title: "필기 숨기기(읽기·스크롤 모드)", run: function () { setHide(!st.hide); } },
    { k: "clear", tx: "전체 지우기", title: "현재 강의·문제 세트의 필기만 지우기", run: menuClearInk }
  ];

  function menuOrderRead() {
    try {
      var a = JSON.parse(localStorage.getItem(LS_MENU) || "[]");
      return Array.isArray(a) ? a : [];
    } catch (e) { return []; }
  }
  function buildMenu(box) {
    var keys = menuOrderRead();
    var list = quizPen ? MENU.filter(function (m) { return m.k !== "hide"; }) : MENU.slice();
    if (keys.length) {
      list = list.map(function (m, i) {
        var at = keys.indexOf(m.k);
        return { m: m, at: at < 0 ? 999 : at, i: i };
      }).sort(function (a, b) { return a.at - b.at || a.i - b.i; })
        .map(function (d) { return d.m; });
    }
    list.forEach(function (m) {
      var b = el("button", "fx-pen-m");
      b.type = "button";
      b.setAttribute("data-key", m.k);
      b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-label", m.tx);
      b.title = m.title + " — 꾹 누른 채 끌면 자리 이동";
      b.innerHTML = '<span class="fx-pen-m-ic" aria-hidden="true">' + penIcon(m.k) + '</span>' +
        '<span class="fx-pen-m-tx">' + m.tx + "</span>";
      b.addEventListener("click", function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        if (m.run) m.run(b);
      });
      box.appendChild(b);
    });
  }
  function saveMenuOrder(box) {
    var keys = [], bs = box.querySelectorAll("[data-key]");
    for (var i = 0; i < bs.length; i++) keys.push(bs[i].getAttribute("data-key"));
    if (quizPen) {
      var saved = menuOrderRead(), hide = saved.indexOf("hide");
      if (hide >= 0) keys.splice(Math.min(hide, keys.length), 0, "hide");
    }
    try { localStorage.setItem(LS_MENU, JSON.stringify(keys)); } catch (e) {}
  }
  /** 메뉴 항목의 켜짐·꺼짐 표시를 지금 상태에 맞춘다 */
  function syncMenu() {
    if (!menuRow) return;
    var hideOn = false;
    try { hideOn = document.documentElement.classList.contains("fx-hide-num"); } catch (e) {}
    var b = menuRow.querySelector('[data-key="hide"]');
    if (b) {
      b.setAttribute("aria-pressed", hideOn ? "true" : "false");
      var t = b.querySelector(".fx-pen-m-tx");
      if (t) t.textContent = hideOn ? "수치 ON" : "수치 가리기";
    }
    var e2 = menuRow.querySelector('[data-key="eye"]');
    if (e2) e2.setAttribute("aria-pressed", st.hide ? "true" : "false");
    var calcStatus=(window.FX && window.FX.calcIsOpen && window.FX.calcIsOpen()) ? "true" : "false";
    bar.querySelectorAll('[data-key="calc"],.fx-pen-fast-calc').forEach(function(button){button.setAttribute("aria-pressed",calcStatus);});
  }

  function menuCalc() {
    if (window.FX && window.FX.openCalc) {
      var open = window.FX.calcIsOpen ? window.FX.calcIsOpen() : false;
      if(!open && !st.fold)setFold(true);
      window.FX.openCalc(!open);
    } else {
      var b = document.querySelector("[data-fx-calc-open]");
      if (b) b.click();
    }
    syncMenu();
  }
  function menuHide() {
    var on = false;
    try { on = document.documentElement.classList.contains("fx-hide-num"); } catch (e) {}
    if (window.FX && window.FX.hideNumbers) window.FX.hideNumbers(!on);
    syncMenu();
    say(!on ? "수치 가리기 ON — 가린 수치를 누르면 하나씩 보입니다" : "수치 가리기 OFF");
  }
  function menuAiHub() {
    var b = document.querySelector("[data-fx-aihub-open]");
    if (b) b.click();
  }

  /* ══ 플로팅 지우개 패널 ══════════════════════════════════════════
     지우개 도구를 고르거나 S펜 지우개 모드가 켜지면 선택 버튼 가까이에 뜬다.
     펜 도구를 고르거나 필기 모드를 끄면 스스로 닫힌다.               */
  var erEl = null, erOrigin = null;
  function buildErFloat() {
    if (erEl) return;
    erEl = el("div", "fx-er-float");
    erEl.setAttribute("role", "group");
    erEl.setAttribute("aria-label", "지우개 도구");

    var hd = el("div", "fx-er-hd");
    var heading=el("b",null);
    heading.innerHTML=penIcon("er")+"<span>지우개</span>";
    hd.appendChild(heading);
    var x = el("button", "fx-er-x", "✕");
    x.type = "button";
    x.setAttribute("aria-label", "지우개 닫기 — 펜으로 돌아가기");
    x.title = "닫고 펜으로 돌아가기";
    x.addEventListener("click", function (ev) { ev.preventDefault(); setTool(st.penTool); });
    hd.appendChild(x);
    erEl.appendChild(hd);

    var row1 = el("div", "fx-er-row");
    ER_SIZES.forEach(function (s) {
      var b = el("button", "fx-er-sz");
      b.type = "button";
      b.setAttribute("data-er-size", String(s.r));
      b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-label", "지우개 " + s.label);
      b.title = "지우개 " + s.label + " (지름 " + (s.r * 2) + "px)";
      var dot = el("i");
      dot.style.width = s.dot + "px";
      dot.style.height = s.dot + "px";
      b.appendChild(dot);
      b.appendChild(document.createTextNode(s.label));
      b.addEventListener("click", function (ev) { ev.preventDefault(); setErSize(s.r); });
      row1.appendChild(b);
    });
    erEl.appendChild(row1);

    var row2 = el("div", "fx-er-row");
    var clr = el("button", "fx-er-btn", quizPen?"문항 획 지우기":"교안 전체 지우기");
    clr.type = "button";
    clr.setAttribute("data-er-clear", "");
    clr.title = (quizPen ? "현재 문항의 필기 지우기" : "이번 회차의 필기를 한 번에 지움") + " — ↶로 되돌릴 수 있음";
    clr.addEventListener("click", function (ev) { ev.preventDefault(); if(quizPen)clearRound();else menuClearInk(); });
    row2.appendChild(clr);

    var und = el("button", "fx-er-btn", "↶");
    und.type = "button";
    und.setAttribute("data-er-undo", "");
    und.setAttribute("aria-label", "한 획 되돌리기");
    und.title = "되돌리기";
    und.addEventListener("click", function (ev) { ev.preventDefault(); undo(); });
    row2.appendChild(und);

    var pen = el("button", "fx-er-btn go", "✏️ 펜으로");
    pen.type = "button";
    pen.setAttribute("data-er-pen", "");
    pen.title = "지우개 닫고 펜으로 돌아가기";
    pen.addEventListener("click", function (ev) { ev.preventDefault(); setTool(st.penTool); });
    row2.appendChild(pen);
    erEl.appendChild(row2);

    document.body.appendChild(erEl);
  }
  function showErFloat() {
    buildErFloat();
    erEl.classList.add("on");
    placeErFloat();
    syncErFloat();
  }
  function placeErFloat() {
    if(!erEl || !erEl.classList.contains("on"))return;
    erEl.dataset.side=st.tabPos && st.tabPos.side || "right";
    var v=penViewport(), gap=8, right=v.left+v.width, bottom=v.top+v.height;
    sizePenPanel(erEl,v);
    var dock=bar && bar.classList.contains("on") ? bar : null;
    var tool=dock && dock.querySelector('[data-tool="er"]');
    var anchor=tool && tool.getClientRects().length ? tool :
      (quickEraser && !quickEraser.hidden && quickEraser.getClientRects().length ? quickEraser : null);
    var r=anchor && anchor.getBoundingClientRect();
    if (r && (r.bottom<v.top+gap || r.top>bottom-gap)) r=null;
    // Switching into eraser folds the tool drawer. Retain its actual
    // opening anchor until it is closed or the viewport changes dimensions.
    var d=tool && r && anchor===tool ? dock.getBoundingClientRect() : null;
    if (d) erOrigin={r:r,d:d,width:v.width,height:v.height};
    else if(erOrigin && erOrigin.width===v.width && erOrigin.height===v.height){
      r=erOrigin.r; d=erOrigin.d;
    } else erOrigin=null;
    erEl.style.maxHeight=Math.max(48,Math.floor(v.height-2*gap))+"px";
    erEl.style.maxWidth=Math.max(48,Math.floor(v.width-2*gap))+"px";
    var w=erEl.offsetWidth, h=erEl.offsetHeight;
    var x=r?r.left+(r.width-w)/2:(erEl.dataset.side==="left"?v.left+gap:right-w-gap);
    var y=r?r.top-h-gap:bottom-h-gap;
    // Mobile folds the drawer when changing tools. Place its eraser panel
    // just below the tapped button when possible, not above the whole drawer.
    if(r && v.compact && r.bottom+gap+h<=bottom-gap)y=r.bottom+gap;
    var floor=v.top+gap;
    document.querySelectorAll(".topbar,.fx-navbar.is-on").forEach(function(nav){
      if(!nav.getClientRects().length)return;
      var n=nav.getBoundingClientRect();
      if(n.top<v.top+v.height*.25 && n.bottom>floor)
        floor=Math.min(bottom-h-gap,n.bottom+gap);
    });
    if(r && y<floor && r.bottom+gap+h<=bottom-gap)y=r.bottom+gap;
    erEl.style.left=Math.round(Math.max(v.left+gap,Math.min(right-w-gap,x)))+"px";
    erEl.style.right="auto";
    erEl.style.top=Math.round(Math.max(v.top+gap,floor,Math.min(bottom-h-gap,y)))+"px";
    if(hintEl)hintEl.classList.remove("on");
  }
  function hideErFloat() {
    erOrigin=null;
    if (erEl) erEl.classList.remove("on");
    ringHide();
  }
  function syncErFloat() {
    if (!erEl) return;
    var bs = erEl.querySelectorAll("[data-er-size]");
    for (var i = 0; i < bs.length; i++) {
      bs[i].setAttribute("aria-pressed", Number(bs[i].getAttribute("data-er-size")) === erRad() ? "true" : "false");
    }
  }

  /* ══ 플로팅 포스트잇 ════════════════════════════════════════════
     필기 툴바의 📌 버튼으로 카드를 띄우고, 헤더를 잡아 옮기고,
     textarea 에 S펜 손글씨(키보드 핸드라이팅)나 키보드로 적는다.
     페이지 경로별로 내용·위치·색·접힘을 localStorage 에 저장한다.  */
  var notes = [], notesRoot = null, noteSaveT = 0, clampVW = 0;
  function stickyKey() { return LS_STICKY + ":" + (location.pathname || "/"); }
  function normNote(n) {
    return {
      id: String(n.id),
      x: Math.max(4, Math.round(Number(n.x) || 0)),
      y: Math.max(4, Math.round(Number(n.y) || 0)),
      w: Math.max(180, Math.round(Number(n.w) || 252)),
      c: /^[ymp]$/.test(String(n.c || "")) ? n.c : "y",
      f: !!n.f,
      t: typeof n.t === "string" ? n.t : ""
    };
  }
  function readSticky() {
    try {
      var raw = localStorage.getItem(stickyKey());
      var arr = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(arr)) return [];
      return arr.filter(function (n) { return n && typeof n === "object" && n.id; }).map(normNote);
    } catch (e) { return []; }
  }
  function saveSticky(now) {
    var write = function () {
      noteSaveT = 0;
      try {
        localStorage.setItem(stickyKey(), JSON.stringify(notes.map(function (n) {
          return { id: n.id, x: Math.round(n.x), y: Math.round(n.y), w: Math.round(n.w), c: n.c, f: n.f, t: n.t };
        })));
      } catch (e) {}
    };
    if (noteSaveT) { clearTimeout(noteSaveT); noteSaveT = 0; }
    if (now) { write(); return; }
    noteSaveT = setTimeout(write, 260);
  }
  function placeNote(n, card) {
    var vw = window.innerWidth || document.documentElement.clientWidth || 360;
    var vh = window.innerHeight || document.documentElement.clientHeight || 640;
    var w = card ? card.offsetWidth || n.w : n.w;
    var h = card ? card.offsetHeight || 140 : 140;
    n.x = Math.max(4, Math.min(Math.max(4, vw - Math.min(w, vw - 8)), n.x));
    n.y = Math.max(4, Math.min(Math.max(4, vh - Math.min(h, vh - 8) - 4), n.y));
    card.style.left = Math.round(n.x) + "px";
    card.style.top = Math.round(n.y) + "px";
  }
  function buildNote(n) {
    var card = el("div", "fx-sticky");
    card.setAttribute("data-id", n.id);
    card.setAttribute("data-c", n.c);
    card.style.width = n.w + "px";
    if (n.f) card.classList.add("fold");

    var hd = el("div", "fx-sticky-hd");
    var grip = el("span", "fx-sticky-grip", "📌");
    grip.setAttribute("aria-hidden", "true");
    hd.appendChild(grip);

    var sw = el("div", "fx-sticky-sw");
    STICKY_COLORS.forEach(function (c) {
      var d = el("button", "fx-sticky-dot");
      d.type = "button";
      d.setAttribute("data-c", c.id);
      d.setAttribute("aria-pressed", n.c === c.id ? "true" : "false");
      d.setAttribute("aria-label", "포스트잇 색 " + (c.id === "y" ? "노랑" : c.id === "m" ? "민트" : "핑크"));
      d.title = d.getAttribute("aria-label");
      d.style.background = c.bd;
      d.addEventListener("click", function (ev) {
        ev.preventDefault(); ev.stopPropagation();
        n.c = c.id;
        card.setAttribute("data-c", n.c);
        var ds = sw.querySelectorAll("[data-c]");
        for (var i = 0; i < ds.length; i++) ds[i].setAttribute("aria-pressed", ds[i].getAttribute("data-c") === n.c ? "true" : "false");
        saveSticky();
      });
      sw.appendChild(d);
    });
    hd.appendChild(sw);

    var minB = el("button", "fx-sticky-b fx-sticky-min", n.f ? "＋" : "—");
    minB.type = "button";
    minB.setAttribute("aria-label", "포스트잇 접기·펴기");
    minB.title = "접기 / 펴기";
    hd.appendChild(minB);

    var delB = el("button", "fx-sticky-b fx-sticky-del", "✕");
    delB.type = "button";
    delB.setAttribute("aria-label", "포스트잇 삭제");
    delB.title = "삭제";
    hd.appendChild(delB);
    card.appendChild(hd);

    var ta = document.createElement("textarea");
    ta.className = "fx-sticky-ta";
    ta.rows = 4;
    ta.value = n.t;
    ta.setAttribute("aria-label", "포스트잇 메모");
    ta.placeholder = "메모… (S펜 손글씨·키보드)";
    card.appendChild(ta);

    var pv = el("div", "fx-sticky-pv");
    card.appendChild(pv);
    function updatePv() {
      var s = (n.t || "").replace(/\s+/g, " ").replace(/^ | $/g, "");
      pv.textContent = s ? s.slice(0, 64) : "(빈 메모)";
    }
    updatePv();

    ta.addEventListener("input", function () { n.t = ta.value; updatePv(); saveSticky(); });
    ta.addEventListener("pointerdown", function (ev) { ev.stopPropagation(); });

    minB.addEventListener("click", function (ev) {
      ev.preventDefault(); ev.stopPropagation();
      n.f = !n.f;
      card.classList.toggle("fold", n.f);
      minB.textContent = n.f ? "＋" : "—";
      updatePv();
      saveSticky();
      paint();
    });

    var armT = 0;
    delB.addEventListener("click", function (ev) {
      ev.preventDefault(); ev.stopPropagation();
      if (!delB.classList.contains("arm")) {
        delB.classList.add("arm");
        delB.textContent = "지울까요?";
        if (armT) clearTimeout(armT);
        armT = setTimeout(function () {
          armT = 0;
          delB.classList.remove("arm");
          delB.textContent = "✕";
        }, 2600);
        return;
      }
      if (armT) { clearTimeout(armT); armT = 0; }
      removeNote(n.id);
    });

    /* 헤더를 잡아 옮기기 — 터치·마우스·펜 모두 */
    var drag = null;
    hd.addEventListener("pointerdown", function (ev) {
      if (ev.target && ev.target.closest && ev.target.closest("button")) return;
      if (ev.button != null && ev.button > 0) return;
      drag = { id: ev.pointerId, x: ev.clientX, y: ev.clientY, nx: n.x, ny: n.y };
      try { card.setPointerCapture(ev.pointerId); } catch (err) {}
      ev.preventDefault();
    });
    card.addEventListener("pointermove", function (ev) {
      if (!drag || drag.id !== ev.pointerId) return;
      n.x = drag.nx + (ev.clientX - drag.x);
      n.y = drag.ny + (ev.clientY - drag.y);
      placeNote(n, card);
      ev.preventDefault();
    });
    var endDrag = function (ev) {
      if (!drag) return;
      drag = null;
      try { card.releasePointerCapture(ev.pointerId); } catch (err) {}
      saveSticky();
    };
    card.addEventListener("pointerup", endDrag);
    card.addEventListener("pointercancel", endDrag);

    return card;
  }
  function ensureNotesRoot() {
    if (notesRoot) return notesRoot;
    notesRoot = el("div", "fx-notes");
    notesRoot.id = "fxStickyRoot";
    document.body.appendChild(notesRoot);
    return notesRoot;
  }
  function renderSticky() {
    var root = ensureNotesRoot();
    root.innerHTML = "";
    notes.forEach(function (n) {
      var card = buildNote(n);
      root.appendChild(card);
      placeNote(n, card);
    });
  }
  function addSticky() {
    var vw = window.innerWidth || 360;
    var k = notes.length % 6;
    var n = {
      id: "n" + nowMs().toString(36) + Math.floor(Math.random() * 1296).toString(36),
      x: Math.max(8, Math.round((vw - 252) / 2) - 46 + k * 18),
      y: 128 + k * 30,
      w: 252, c: "y", f: false, t: ""
    };
    notes.push(n);
    var root = ensureNotesRoot();
    var card = buildNote(n);
    root.appendChild(card);
    placeNote(n, card);
    saveSticky(true);
    st.note = "📌 포스트잇 · 잡아서 옮기기";
    st.noteUntil = nowMs() + 1600;
    paintNote();
    return n.id;
  }
  function removeNote(id) {
    var card = notesRoot ? notesRoot.querySelector('[data-id="' + id + '"]') : null;
    if (card && card.parentNode) card.parentNode.removeChild(card);
    notes = notes.filter(function (n) { return n.id !== id; });
    saveSticky(true);
    st.note = "📌 포스트잇 삭제";
    st.noteUntil = nowMs() + 1200;
    paintNote();
  }
  function clampNotes(force) {
    if (!notesRoot || !notes.length) return;
    /* 키보드가 올라오면 높이만 줄어드는데, 그때 카드를 위로 밀어 버리면
       입력 중에 메모가 튄다. 폭이 바뀌었을 때(회전)만 다시 잡는다. */
    var vw = window.innerWidth || 0;
    if (!force && clampVW && Math.abs(vw - clampVW) < 8) return;
    clampVW = vw;
    for (var i = 0; i < notes.length; i++) {
      var card = notesRoot.children[i];
      if (card) placeNote(notes[i], card);
    }
  }

  function paintSize() {
    if (!sizeDot) return;
    var d = Math.max(2, Math.min(26, st.size));
    var i = sizeDot.firstChild;
    if (i) { i.style.width = d + "px"; i.style.height = d + "px"; i.style.background = st.color; }
    if (sizeOut) sizeOut.textContent = (Math.round(st.size * 10) / 10) + "px";
    var current=bar && bar.querySelector("[data-fx-case-current]");
    var chosen=TOOLS.find(function(t){return t.id===st.tool;});
    if(current && chosen) current.textContent=chosen.label+((st.tool==="er"||st.tool==="laser")?"":" · "+st.size+"px");
    if (rangeEl) {
      rangeEl.disabled=st.tool==="er" || st.tool==="laser";
      if (Number(rangeEl.value) !== st.size) rangeEl.value = String(st.size);
    }
  }

  function applyPreset(p) {
    st.widths[p.tool]=p.size;
    setTool(p.tool,true);
    st.color = p.color;
    st.hide = false;
    saveTool();
    paint();
    st.note = p.label; st.noteUntil = nowMs() + 1100;
    paintNote();
  }

  function paintNote() {
    if (!noteEl) return;
    var msg = (st.note && nowMs() < st.noteUntil) ? st.note : "";
    noteEl.textContent = msg;
  }

  /** 도구 바 높이를 html 변수에 적어 둔다 — 배경음 미니 바가 그 위로 비켜선다 */
  function publishBarHeight() {
    document.documentElement.style.removeProperty("--fx-pen-bar-h");
    if(st.on && !st.fold)placeDockPanel();
  }

  function paint() {
    if (btn) {
      btn.setAttribute("aria-pressed", st.on ? "true" : "false");
      btn.setAttribute("aria-label", st.on ? "필기 모드 끄기" : "필기 모드 켜기");
    }
    if (canvas) {
      /* 보임 = 숨기지 않았을 때(모드가 꺼져 있어도 획은 남는다).
         손이 닿는 것 = 필기 모드가 켜져 있고 숨기지 않았을 때. */
      var vis = !st.hide;
      canvas.classList.toggle("on", vis);
      canvas.classList.toggle("live", vis && st.on);
      canvas.style.display = vis ? "block" : "none";
    }
    armPen();
    /* 2026-12-17 — 상단 필기단추는 없앴다. 대신 오른쪽 가장자리 필기탭이 상태를 보여 준다.
       꺼짐 = 노란 탭 / 켜짐 = 파란 탭 / 접힘 = 빨간 점이 깜박인다. */
    if (tabBtn) {
      tabBtn.classList.toggle("is-on", !!st.on);
      tabBtn.setAttribute("aria-expanded",String(st.on && !st.fold));
      tabBtn.classList.toggle("is-fold", !!(st.on && st.fold));
      tabBtn.setAttribute("aria-pressed", st.on ? "true" : "false");
      tabBtn.setAttribute("aria-label", !st.on ? "필통 — 필기 켜기" :
        (st.fold ? "필통 — 도구 펼치기 (필기 중)" : "필통 — 도구 접기 (필기 중)"));
      var tx = tabBtn.querySelector(".fx-pen-tab-tx");
      if (tx) tx.textContent = "필통";
    }
    if (quickEraser) {
      var erActive=st.tool==="er" || st.eraseMode;
      quickEraser.hidden=!st.on;
      quickEraser.setAttribute("aria-pressed",String(erActive));
      quickEraser.setAttribute("aria-label",erActive ? "빠른 지우개 끄기" : "빠른 지우개 켜기");
      quickEraser.title=erActive ? "이전 펜으로 돌아가기" : "빠른 지우개";
    }
    if (bar) {
      /* 접힘(fold)은 필기 모드와 다르다 — 접어도 손은 그대로 화면 위에서 글을 쓴다 */
      bar.classList.toggle("on", !!(st.on && !st.fold));
      var current=bar.querySelector("[data-fx-case-current]");
      var chosen=TOOLS.find(function(t){return t.id===st.tool;});
      if(current && chosen) current.textContent=chosen.label+((st.tool==="er"||st.tool==="laser")?"":" · "+st.size+"px");
      var ts = bar.querySelectorAll("[data-tool]");
      for (var i = 0; i < ts.length; i++) {
        ts[i].setAttribute("aria-pressed", ts[i].getAttribute("data-tool") === st.tool ? "true" : "false");
      }
      var erB = bar.querySelector('[data-tool="er"]');
      if (erB) erB.setAttribute("aria-pressed", String(st.tool==="er"));
      var cs = bar.querySelectorAll("[data-color]");
      for (var j = 0; j < cs.length; j++) cs[j].setAttribute("aria-pressed", cs[j].getAttribute("data-color") === st.color ? "true" : "false");
      var ps = bar.querySelectorAll("[data-preset]");
      for (var q = 0; q < ps.length; q++) {
        var p = PRESETS[q];
        var hit = p && p.tool === st.tool && p.color === st.color && Math.abs(p.size - st.size) < 0.11;
        ps[q].setAttribute("aria-pressed", hit ? "true" : "false");
      }
      var eye = bar.querySelector("[data-eye]");
      if (eye) {
        eye.setAttribute("aria-pressed", st.hide ? "true" : "false");
        eye.textContent = st.hide ? "🙈" : "👁";
        eye.title = st.hide ? "필기 다시 보기" : "필기 숨기기 (읽기 모드)";
      }
      syncMenu();
      paintSize();
      if(st.on && !st.fold)placeDockPanel();
    }
    syncErFloat();
    paintNote();
    drawLater();
    /* 도구 바의 실제 높이를 재서 html 변수에 — 배경음 미니 바가 그 위로 비켜선다 */
    publishBarHeight();
    window.setTimeout(publishBarHeight, 60);
  }

  /* ── 도구 바를 화면 아래에 '정말로' 붙여 둔다 ──────────────────────────
     position:fixed 가 어떤 이유(조상 transform·filter·contain, 브라우저 구현)로
     페이지와 함께 스크롤되면, 매 스크롤마다 실제 위치를 재서 어긋난 만큼만
     translateY 로 되돌린다. 정상일 때는 보정값이 늘 0 이라 아무 일도 없다. */
  var stickY = 0, updH = -1;
  function checkUpdBanner() {
    try {
      var bn = document.getElementById("fxUpdBanner");
      var extra = bn ? Math.round(bn.getBoundingClientRect().height) + 10 : 0;
      if (extra !== updH) {
        updH = extra;
        document.documentElement.style.setProperty("--fx-upd-h", extra ? extra + "px" : "0px");
      }
    } catch (e) {}
  }
  function stickBar() {
    if (!bar || !st.on || st.zoom === 1 || bar.classList.contains("fx-pen-floatpos")) {
      if (stickY && bar) { bar.style.transform = ""; stickY = 0; }
      return;
    }
    var cs = window.getComputedStyle(bar);
    if (cs.display === "none") return;
    var gap = parseFloat(cs.bottom);
    if (!isFinite(gap)) gap = 10;
    var r = bar.getBoundingClientRect();
    if (!r.height) return;
    var base = r.top - stickY;
    var want = window.innerHeight - gap - r.height;
    var d = Math.round((want - base) * 10) / 10;
    if (Math.abs(d - stickY) > 0.6) {
      stickY = d;
      bar.style.transform = d ? "translateY(" + d + "px)" : "";
    }
  }

  function setOn(on) {
    st.on = !!on;
    if (st.on) {
      document.documentElement.classList.add("fx-pen-on");
      st.fold = st.tool === "er";
      if (hintEl) {
        hintEl.classList.add("on");
        setTimeout(function () { hintEl.classList.remove("on"); }, 4600);
      }
      if (st.tool === "er") showErFloat();
      sizeCanvas();
      paint();
    } else {
      document.documentElement.classList.remove("fx-pen-on");
      st.fold = false;
      if(settleInkPointer)settleInkPointer();
      else finishStroke();
      st.eraseMode = false;
      lastErase = null;
      if (hintEl) hintEl.classList.remove("on");
      hideErFloat();
      armPen(false);          /* 필기 모드 OFF — 레이어는 손을 놓아 페이지 그대로 */
    }
    paint();       /* 필기 모드를 꺼도 획은 그대로 그려진다 */
  }
  function setColor(c) {
    st.color = c;
    if (st.tool === "er") setTool(st.penTool,true);
    saveTool();
    paint();
  }
  function setSize(v) {
    if (!Number.isFinite(v) || st.tool==="er" || st.tool==="laser") return;
    st.size = Math.max(SIZE_MIN, Math.min(SIZE_MAX, Math.round(v * 10) / 10));
    st.widths[st.tool]=st.size;
    saveTool();
    paint();
  }
  function setHide(h) {
    st.hide = !!h;
    if (st.hide) { if(settleInkPointer)settleInkPointer(); armPen(false); }
    paint();
  }

  /* Separate native controls from ink without synthesizing clicks. */
  function inContent(t) {
    if(embedPen && t && t.ownerDocument===embedPen.doc)return !!t.closest(EMBED_PANELS);
    return !!(t && t.closest && t.closest(PANEL_SEL));
  }
  function quizChoiceInkTarget(t) {
    // Only an actual quiz option label may be an ink surface. Sliders,
    // selects, links, buttons, and descriptive-answer controls remain native.
    if (!t?.closest || !inContent(t)) return false;
    var label=t.closest("label");
    return !!(label && label.closest("fieldset") &&
      label.control?.matches("input[type=radio],input[type=checkbox]") &&
      !t.closest("input,button,a[href],select,textarea,summary,[role=button],[contenteditable]"));
  }
  function isInteractive(t, penChoiceInk) {
    if(!t?.closest)return false;
    if(t.closest("a,button,input,select,textarea,summary,video,audio,iframe,.fx-hide-num .fx-kv,.sim-wrap,[data-simulator],.topbar,.fx-pen-bar,.fx-pen-tab,.fx-er-float,.fx-sticky,[role=button],[role=tab],[role=radio],[role=checkbox],[role=slider],[role=spinbutton],[contenteditable]"))return true;
    var label=t.closest("label");
    if (label && (label.control || label.querySelector("input,select,textarea")) && !(penChoiceInk && quizChoiceInkTarget(t))) return true;
    var focusable=t.closest("[tabindex]:not(.oq-legend)");
    // Negative tabindex is a focus target, not an interactive control. Static
    // panels and scroll rails can be keyboard-focusable without blocking ink.
    if(!focusable || focusable.tabIndex<0)return false;
    return !(inContent(t) && (focusable.matches(INK_RAILS) || focusable.matches(PANEL_SEL) || focusable.matches(EMBED_PANELS)));
  }
  function bindPenGlobal() {
    var inkPointer=null, captureTarget=null, inkDoc=null, bridgePointer=null, barrelPanel=null, hoverUnlock=0, lastInkEnd=0;
    var blockedPalm=Object.create(null), blockedSide=Object.create(null);
    var hoverAt=0, hoverDoc=null, palmTouches=new WeakMap(), palmControllers=new WeakMap();
    var hoverTouchPending=new WeakMap(), hoverTouchScroll=new WeakMap();
    function inkContact(){return penArmAllowed()&&(inkPointer!==null||!!st.drawing||!!st.eraseMode);}
    function recentHover(doc){return hoverDoc===doc&&nowMs()-hoverAt<650;}
    function broadContact(w,h){return Math.min(Number(w)||0,Number(h)||0)>=26&&Math.max(Number(w)||0,Number(h)||0)>=50;}
    // Pointer IDs and Touch identifiers are distinct. Isolate touch contacts by document.
    // Native touchmove default must be cancelled while an ink stroke is active; a
    // prevented pointermove alone cannot cancel a committed browser pan/pinch.
    function bindPalmGuard(doc,signal){
      if(palmControllers.has(doc))return;
      var ctl=new AbortController();palmControllers.set(doc,ctl);
      if(signal)signal.addEventListener("abort",function(){ctl.abort();palmControllers.delete(doc);palmTouches.delete(doc);},{once:true});
      function guard(e){
        var denied=palmTouches.get(doc);if(!denied){denied=new Set();palmTouches.set(doc,denied);}
        var changing=Array.from(e.changedTouches||[]),all=Array.from(e.touches||[]);
        var ending=e.type==="touchend"||e.type==="touchcancel", active=inkContact();
        var cancel=changing.some(function(t){return denied.has(t.identifier);});
        if(!ending&&active){
          all.concat(changing).forEach(function(t){denied.add(t.identifier);});cancel=true;
        }else if(e.type==="touchstart"&&penArmAllowed()&&recentHover(doc)&&all.length===1){
          changing.forEach(function(t){
            var target=t.target||e.target;
            if(inContent(target)&&!isInteractive(target,quizChoiceInkTarget(target))&&broadContact(2*t.radiusX,2*t.radiusY)){denied.add(t.identifier);cancel=true;}
          });
        }
        if(!ending&&all.some(function(t){return denied.has(t.identifier);}))cancel=true;
        if(cancel&&e.cancelable)e.preventDefault();
        if(ending)changing.forEach(function(t){denied.delete(t.identifier);});
        // A finger can land before the browser has re-evaluated a pen-hover
        // touch-action:none. That first touch sequence is already latched.
        // Restore just that single-finger scroll; all ordinary contacts and
        // pinch use the native route. Never move the page for a blocked palm.
        var gesture=hoverTouchScroll.get(doc);
        if(cancel||active||all.length>1){hoverTouchScroll.delete(doc);hoverTouchPending.delete(doc);return;}
        if(e.type==="touchstart"){
          var pending=hoverTouchPending.get(doc), one=all[0];
          var locked=doc.documentElement.classList.contains("fx-stylus-gesture")||
            (pending && nowMs()-pending<250);
          hoverTouchPending.delete(doc);
          if(locked&&all.length===1&&inContent(one.target||e.target)){
            stylusGesture(false);
            hoverTouchScroll.set(doc,{id:one.identifier,x:one.clientX,y:one.clientY,startX:one.clientX,startY:one.clientY,moved:false,rail:inkRailAt(one.target||e.target),axis:"",last:nowMs(),velocity:0});
          }
        }else if(e.type==="touchmove"&&gesture){
          var one=all[0];if(!one||one.identifier!==gesture.id||!e.cancelable){hoverTouchScroll.delete(doc);return;}
          var dx=one.clientX-gesture.startX,dy=one.clientY-gesture.startY;
          if(!gesture.moved){
            if(Math.max(Math.abs(dx),Math.abs(dy))<7)return;
            gesture.axis=gesture.rail&&Math.abs(dx)>Math.abs(dy)?"x":"y";
            if(gesture.axis==="y"&&Math.abs(dy)<7)return;
            gesture.moved=true;
          }
          e.preventDefault();
          var delta=gesture.axis==="x"?gesture.x-one.clientX:gesture.y-one.clientY;
          if(gesture.axis==="x")gesture.rail.scrollLeft+=delta;
          else {
            var scrolling=doc.scrollingElement;
            var target=doc!==document&&scrolling&&scrolling.scrollHeight>scrolling.clientHeight+2?doc.defaultView:window;
            target.scrollBy({top:delta,behavior:"instant"});
          }
          gesture.x=one.clientX;gesture.y=one.clientY;
        }else if(ending&&gesture){
          if(gesture.moved&&e.cancelable)e.preventDefault();
          hoverTouchScroll.delete(doc);hoverTouchPending.delete(doc);
        }
      }
      ["touchstart","touchmove","touchend","touchcancel"].forEach(function(name){
        doc.addEventListener(name,guard,{capture:true,passive:false,signal:ctl.signal});
      });
    }
    syncPalmGuards=function(live){
      var docs=[document];if(embedPen)docs.push(embedPen.doc);
      docs.forEach(function(doc){
        if(live)bindPalmGuard(doc,doc===document?null:embedPen.events.signal);
        else {var ctl=palmControllers.get(doc);if(ctl)ctl.abort();palmControllers.delete(doc);palmTouches.delete(doc);}
      });
      if(!live){hoverAt=0;hoverDoc=null;hoverTouchPending=new WeakMap();hoverTouchScroll=new WeakMap();}
    };
    function matchInkPointer(e, joinAcrossFrame) {
      if (inkPointer===null) return false;
      var d=e.target?.ownerDocument;
      if (d===inkDoc) return e.pointerId===inkPointer;
      // Chromium can assign a different pointerId when the same S Pen crosses
      // a document boundary even with capture. Only the two reader documents
      // may share the single primary pen sequence. Never bridge touch/mouse.
      if (!embedPen || e.pointerType!=="pen" || e.isPrimary!==true ||
          (inkDoc!==document && inkDoc!==embedPen.doc) ||
          (d!==document && d!==embedPen.doc) ||
          (st.drawing?.panel || barrelPanel)?.ownerDocument!==embedPen.doc) return false;
      if (bridgePointer===null && joinAcrossFrame) bridgePointer=e.pointerId;
      return bridgePointer!==null && bridgePointer===e.pointerId;
    }
    settleInkPointer=function(event){
      var id=inkPointer, target=captureTarget;
      inkPointer=null;captureTarget=null;inkDoc=null;bridgePointer=null;barrelPanel=null;
      lastInkEnd=nowMs();
      try { onUp(event); } finally { stylusGesture(false); }
      try { if (id!==null && target?.hasPointerCapture(id)) target.releasePointerCapture(id); } catch(e) {}
    };
    var sideMouseUntil=0;
    var handlers=[];
    function listen(name,fn) {
      handlers.push([name,fn]);
      document.addEventListener(name,fn,true);
    }
    function eligible(e) {
      if (isInteractive(e.target, isPenPtr(e) && penArmAllowed())) return false;
      if (inContent(e.target)) return true;
      // Expand only pen/mouse ink. Finger scrolling and controls use their
      // existing native routes even when the reader's note gutters are open.
      return e.pointerType!=="touch" && !!(objectiveGutterAt(e.clientX,e.clientY,e.target) || lessonGutterAt(e.clientX,e.clientY,e.target));
    }
    function relevant(e) {
      var t=e.target;
      return eligible(e) || !!(t && t.closest && t.closest(".fx-pen-tab,.fx-pen-bar,.fx-er-float,.fx-er-quick"));
    }
    function block(e) { e.preventDefault(); e.stopImmediatePropagation(); }
    // Let native touch gestures drive scrolling and pinch zoom. Lock only the stylus sequence.
    function stylusGesture(on,gutter) {
      if(hoverUnlock){clearTimeout(hoverUnlock);hoverUnlock=0;}
      document.documentElement.classList.toggle("fx-stylus-gesture",!!on);
      document.documentElement.classList.toggle("fx-objective-gutter-gesture",!!on && !!gutter);
      if(embedPen)embedPen.doc.documentElement.classList.toggle("fx-stylus-gesture",!!on);
    }
    function primeHover(e){
      if(inkPointer!==null)return;
      if(isPenPtr(e)&&penArmAllowed()&&eligible(e)){
        // Hover is only a proximity hint for palm rejection. A finger can land
        // before pointerover clears CSS, so never lock touch-action in hover.
        hoverAt=nowMs();hoverDoc=e.target?.ownerDocument;
        stylusGesture(false);
      } else if(isPenPtr(e)||e.pointerType==="touch"){
        if(e.pointerType==="touch"){
          var doc=e.target?.ownerDocument;
          if(doc?.documentElement.classList.contains("fx-stylus-gesture"))hoverTouchPending.set(doc,nowMs());
        }
        stylusGesture(false);
      }
    }
    listen("pointerover",primeHover);
    function handleBarrel(e) {
      if (!barrelHeld(e)) return false;
      var contact=barrelContact(e), active=matchInkPointer(e,contact);
      if (!active && !eligible(e)) { if (inkPointer===null) ringHide(); return false; }
      if (!penArmAllowed()) return false;
      if (!contact) {
        if (active) settleInkPointer();
        // A secondary button visible during hover arms only the cursor.
        // A browser/OS-consumed hold cannot be reconstructed from hover.
        if (inkPointer===null && eligible(e)) showBarrelRing(e.clientX,e.clientY,false);
        return true;
      }
      blockedSide[e.pointerId]=true;
      sideMouseUntil=nowMs()+550;
      penNow(e);block(e);
      if(!active && (inkPointer!==null || !eligible(e)))return true;
      if(active && barrelPanel){eraseTravel(e.clientX,e.clientY);showBarrelRing(e.clientX,e.clientY,true);return true;}
      var a=anchorAt(e.clientX,e.clientY);
      if(active)onUp(); // Commit an existing ink stroke without joining to the eraser.
      if(!a){if(active)settleInkPointer();return true;}
      if(!active){
        inkPointer=e.pointerId;inkDoc=e.target.ownerDocument;captureTarget=e.childTarget||canvas;
        try { captureTarget.setPointerCapture(e.pointerId); } catch(err) {}
      }
      __rid=a.rid;barrelPanel=a.panel;
      beginErase(e.clientX,e.clientY,true);
      showBarrelRing(e.clientX,e.clientY,true);
      return true;
    }
    listen("contextmenu", function (e) {
      if(relevant(e) && (isPenPtr(e) || nowMs()<sideMouseUntil)) block(e);
    },true);
    listen("selectstart",function(e){
      // selectstart does not carry pointerType. A quiz label is still inkable while pen mode is active.
      if(penArmAllowed() && quizChoiceInkTarget(e.target)){block(e);return;}
      if(eligible(e) && (penArmAllowed() || nowMs()<sideMouseUntil)) block(e);
    },true);
    listen("pointerdown", function(e) {
      lastPointerType=e.pointerType||"mouse";
      if(e.pointerType==="touch"){
        if(inkContact() || (penArmAllowed() && recentHover(e.target?.ownerDocument) && inContent(e.target) && !isInteractive(e.target,quizChoiceInkTarget(e.target)) && broadContact(e.width,e.height))){
          blockedPalm[e.pointerId]=true;block(e);
        } else if(inkPointer===null){
          var doc=e.target?.ownerDocument;
          if(doc?.documentElement.classList.contains("fx-stylus-gesture"))hoverTouchPending.set(doc,nowMs());
          stylusGesture(false);
        }
        // Native scrolling is preferred; the touch guard handles only a latched hover lock.
        return;
      }
      if(isPenPtr(e) && penArmAllowed() && eligible(e))stylusGesture(true,!!objectiveGutterAt(e.clientX,e.clientY,e.target));
      if(handleBarrel(e))return;
      if(isPenPtr(e)){penSeenAt=nowMs();delete blockedSide[e.pointerId];sideMouseUntil=0;}
      if(!penArmAllowed() || !eligible(e) || (inkPointer!==null && inkPointer!==e.pointerId) ||
         (isPenPtr(e)?!tipDown(e):e.button!==0))return;
      inkPointer=e.pointerId;
      inkDoc=e.target.ownerDocument;
      captureTarget=e.childTarget||canvas;
      block(e);
      onDown(e);
      if(!st.drawing && !st.eraseMode)settleInkPointer();
    },true);
    listen("pointermove",function(e){
      lastPointerType=e.pointerType||"mouse";
      if(e.pointerType==="touch"){if(inkContact())blockedPalm[e.pointerId]=true;if(blockedPalm[e.pointerId])block(e);return;}
      if(inkPointer===null && isPenPtr(e) && !tipDown(e))primeHover(e);
      if(handleBarrel(e))return;
      if(barrelPanel && matchInkPointer(e,tipDown(e))){
        block(e);barrelPanel=null;onUp();
        if(penArmAllowed() && tipDown(e) && eligible(e))onDown(e);
        if(!st.drawing && !st.eraseMode)settleInkPointer();
        return;
      }
      if(isPenPtr(e) && ringEl?.dataset.barrel==="hover")ringHide();
      if(isPenPtr(e) && blockedSide[e.pointerId] && !matchInkPointer(e,false)){
        if(!tipDown(e)){delete blockedSide[e.pointerId];ringHide();return;}
        block(e);return;
      }
      if(matchInkPointer(e,!isSecondaryPen(e) && tipDown(e))){
        // Some pen/touch driver interruptions report hover instead of pointerup.
        // Commit only collected contact points; do not join them to the hover.
        if(isPenPtr(e) && !tipDown(e))settleInkPointer();
        else onMove(e);
        return;
      }
      if(isPenPtr(e) && penArmAllowed() && eligible(e) && !isSecondaryPen(e) && !tipDown(e) && st.tool==="er")ringAt(e.clientX,e.clientY);
      else if(inkPointer===null)ringHide();
    },true);
    function end(e){
      if(e.pointerType==="touch"){touchUp(e);return;}
      if(isPenPtr(e))penSeenAt=nowMs();
      if(matchInkPointer(e,e.type==="pointerup"))settleInkPointer(e);
      else if(inkPointer===null){if(isPenPtr(e))stylusGesture(false);ringHide();}
    }
    listen("pointerup",function(e){
      if(e.pointerType==="touch" && touchId===e.pointerId && touchDragged)blockedPalm[e.pointerId]=true;
      if(blockedPalm[e.pointerId] || (isPenPtr(e) && blockedSide[e.pointerId])){
        block(e);
        setTimeout(function(){delete blockedPalm[e.pointerId];delete blockedSide[e.pointerId];},0);
      }
      end(e);
    },true);
    listen("click",function(e){
      // Chromium can emit a compatibility mouse click after a pen stroke on a label.\n      // Do not let it select an answer. Real radio inputs, finger presses, and keyboard clicks stay native.
      var penClick=isPenPtr(e) || (e.detail>0 && (!e.pointerType || e.pointerType==="mouse") &&
          lastPointerType==="pen" && nowMs()-penSeenAt<550);
      if((e.pointerType==="touch" && blockedPalm[e.pointerId]) ||
         (penClick && (blockedSide[e.pointerId] ||
          (penArmAllowed() && quizChoiceInkTarget(e.target)))))block(e);
    },true);
    listen("pointercancel",function(e){
      delete blockedPalm[e.pointerId];delete blockedSide[e.pointerId];end(e);
    },true);
    listen("pointerout",function(e){
      if(isPenPtr(e) && !e.relatedTarget && inkPointer===null){stylusGesture(false);if(ringEl?.dataset.barrel==="hover")ringHide();}
    },true);
    listen("lostpointercapture",function(e){
      if(matchInkPointer(e,false))end(e);
    },true);
    bindEmbeddedPointer=function(doc,frame,signal){
      if(penArmAllowed())bindPalmGuard(doc,signal);
      handlers.forEach(function(pair){
        doc.addEventListener(pair[0],function(ev){
          if(!frame.isConnected || frame.hidden)return;
          var off=frameOffset(frame);
          pair[1]({
            type:ev.type,target:ev.target,childTarget:ev.target,relatedTarget:ev.relatedTarget,
            pointerId:ev.pointerId,pointerType:ev.pointerType,isPrimary:ev.isPrimary,button:ev.button,
            buttons:ev.buttons,pressure:ev.pressure,width:ev.width,height:ev.height,cancelable:ev.cancelable,clientX:ev.clientX+off.x,clientY:ev.clientY+off.y,
            preventDefault:function(){ev.preventDefault();},
            stopImmediatePropagation:function(){ev.stopImmediatePropagation();}
          });
        },{capture:true,passive:false,signal:signal});
      });
      doc.addEventListener("keydown",function(ev){
        if(st.on && ev.key==="Escape")setOn(false);
      },{signal:signal});
    };
    function resetInput(){
      if(inkPointer!==null)settleInkPointer();
      touchUp();stylusGesture(false);ringHide();blockedPalm=Object.create(null);blockedSide=Object.create(null);palmTouches=new WeakMap();hoverTouchPending=new WeakMap();hoverTouchScroll=new WeakMap();hoverAt=0;hoverDoc=null;sideMouseUntil=0;
    }
    window.addEventListener("blur",resetInput);
    document.addEventListener("visibilitychange",function(){if(document.hidden)resetInput();});
  }

  /* ── 시작 ─────────────────────────────────────────────── */
  function boot() {
    var local = readLocal();
    if (local) {
      st.rounds = local.rounds || {};
      st.at = Number(local.updatedAt) || mergedAt();
    }
    readTool();
    readEr();
    /* 2026-12-14(3차) — 확대·축소는 이제 브라우저 기본 핀치 줌이 맡는다.
       예전 커스텀 핀치가 남긴 배율(localStorage)을 그대로 되살리면 페이지가
       저절로 커진 채 열려 '또 이상하게 확대됐다'로 보인다 — 한 번 지운다. */
    st.zoom = 1.0;
    try { localStorage.removeItem(LS_ZOOM); } catch (e) {}

    injectCss();
    /* 2026-12-17 — 상단 필기메뉴 대신 필기탭. 상단 탭의 계산기 단추는 패널 메뉴로 옮겼으니
       이 화면에서는 감춘다(fx-pen-ui). */
    document.documentElement.classList.add("fx-pen-ui");
    buildTab();
    buildLayer();
    buildBar();
    buildRing();
    buildErFloat();
    notes = readSticky();
    if (notes.length) renderSticky();
    bindWindow();
    bindPenGlobal();
    paint();
    /* 2026-12-17 — 교안 상단 [수치 가리기] 가 바뀌면 필기 패널 메뉴도 같은 상태로 */
    document.addEventListener("fx:hidenum", function () { syncMenu(); });
    document.addEventListener("fx:calc", function () { syncMenu(); });
    /* 2026-12-17 — '새 버전' 배너가 뒤늦게 뜨면 도구 창이 그 밑에 깔려 누를 수 없다.
       배너가 붙는 순간 --fx-upd-h 를 다시 재서 창을 그 위로 올린다. */
    try {
      if (window.MutationObserver) {
        new MutationObserver(function () { checkUpdBanner(); }).observe(document.body, { childList: true });
      }
    } catch (e) {}
    window.setTimeout(checkUpdBanner, 1200);
    window.setTimeout(checkUpdBanner, 4000);
    if (st.zoom !== 1) applyZoom(st.zoom, true);

    if (quizPen) {
      if (objectivePen) document.addEventListener("toggle",function(e){
        if (!e.target.matches?.("details.oq-scratch")) return;
        if (!e.target.open && st.drawing?.sig==="@scratch" && e.target.contains(st.drawing.anchor) && settleInkPointer) settleInkPointer();
        // Clear the global canvas and repaint against the post-toggle geometry.
        drawAll(); drawLater();
      },true);
      if (typeof MutationObserver !== "undefined") {
        new MutationObserver(drawLater).observe(root, {
          childList:true, subtree:true, attributes:true, attributeFilter:["hidden","class","open"]
        });
      }
      window.FXPen = api();
      return;
    }
    /* 서버(다른 기기)와 합친다 — 폰에서 본 필기가 갤탭에 그대로 */
    var headers = { "apikey": ANON, "Authorization": "Bearer " + ANON };
    window.fetch(REST + "?sync_key=eq." + encodeURIComponent(SYNC) + "&select=sync_key,payload", { headers: headers, cache: "no-store" })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (rows) {
        var row = (Array.isArray(rows) && rows.length) ? rows[0] : null;
        if (!row || !row.payload) return;
        if (adopt(row.payload)) { saveLocal(); drawLater(); }
        else if (mergedAt() > Number(row.payload.updatedAt || 0)) queueSync();
      })
      .catch(function () {});

    window.FXPen = api();
  }

  function bindWindow() {
    if (st.bound) return;
    st.bound = true;
    /* 스크롤 중에는 오버스캔 버퍼를 GPU translate3d로만 이동하고, 정지 후 100ms 뒤 1회 재렌더 */
    window.addEventListener("scroll", function () {
      if (hasRendered && canvas && !st.hide && !st.drawing && !st.eraseMode) {
        var curY = window.scrollY || window.pageYOffset || 0;
        var dy = renderScrollY - curY;
        if (Math.abs(dy) < OVERSCAN - 40) {
          canvas.style.transform = "translate3d(0," + dy + "px,0)";
        } else {
          drawLater();
        }
      } else if(st.drawing) {
        drawLater();
      }
      if (st.zoom !== 1) stickBar();
      if (scrollEndT) clearTimeout(scrollEndT);
      scrollEndT = setTimeout(function () {
        scrollEndT = 0;
        if(innerWidth<=1100 && !st.drawing)placeTab(st.tabPos);
        placeErFloat();
        drawLater();
        checkUpdBanner();
        if (st.zoom !== 1) stickBar();
      }, 100);
    }, { passive: true });
    document.addEventListener("scroll",function(e){if(e.target!==document&&e.target!==document.documentElement&&e.target!==document.body)drawLater();},{capture:true,passive:true});
    window.addEventListener("resize", function () { sizeCanvas(); drawLater(); publishBarHeight(); checkUpdBanner(); clampNotes(); clampFloats(); }, { passive: true });
    var penFitFrame=0;
    function fitVisualPen() {
      if(penFitFrame) return;
      penFitFrame=requestAnimationFrame(function(){penFitFrame=0;clampFloats();});
    }
    document.addEventListener('toggle',function(e){if(innerWidth<=1100&&e.target.matches?.('.lesson-date-picker,.ed-essay-body-tools'))fitVisualPen();},true);
    window.addEventListener('load',fitVisualPen,{once:true});
    fitVisualPen();
    if(window.visualViewport) {
      window.visualViewport.addEventListener("resize",fitVisualPen,{passive:true});
      window.visualViewport.addEventListener("scroll",fitVisualPen,{passive:true});
    }
    window.addEventListener("orientationchange", function () { setTimeout(function () { sizeCanvas(); drawLater(); clampFloats(); }, 200); });
    window.addEventListener("pagehide", function () {
      if(settleInkPointer)settleInkPointer();
      else finishStroke();
      if (noteSaveT) saveSticky(true);
      if (st.on || mergedAt() > (st.syncAt || 0)) { saveLocal(); }
    });
    document.addEventListener("keydown", function (e) {
      if (!st.on) return;
      if (e.key === "Escape" && !e.defaultPrevented) setOn(false);
      if ((e.ctrlKey || e.metaKey) && (e.key === "z" || e.key === "Z")) { e.preventDefault(); undo(); }
    });
    document.addEventListener("click", function (ev) {
      var b = ev.target && ev.target.closest ? ev.target.closest(".fxTxt-btn, [data-fx-txt], .round-chip, .fx-round-item, .round-tabs button, .round-tabs a") : null;
      if (b) setTimeout(function () { drawLater(); }, 260);
    }, true);
    window.addEventListener("online", function () { if (mergedAt() > (st.syncAt || 0)) queueSync(); });
    /* 확대 배율이 바뀌면 블록 좌표가 달라진다 — 잠깐 뒤 다시 그린다 */
    window.addEventListener("resize", function () { setTimeout(drawLater, 260); });
  }

  function api() {
    return {
      version: "2.4",
      attachLessonFrame: mountEmbeddedInk,
      on: function (v) { setOn(v !== false); },
      off: function () { setOn(false); },
      isOn: function () { return st.on; },
      tool: function (t) { if (t) setTool(t); return st.tool; },
      color: function (c) { if (c) setColor(c); return st.color; },
      size: function (v) { if (v != null) setSize(Number(v)); return st.size; },
      preset: function (id) { var p = PRESETS.filter(function (x) { return x.id === id; })[0]; if (p) applyPreset(p); return p ? p.id : null; },
      zoom: function (v) { if (v != null) applyZoom(Number(v)); return st.zoom; },
      hide: function (v) { setHide(v !== false); },
      isHidden: function () { return st.hide; },
      count: function (rid) {
        if (!rid) { var ps = panels(); rid = ps.length ? roundOf(ps[0]) : ""; }
        var r = st.rounds[rid];
        return r && r.strokes ? r.strokes.length : 0;
      },
      rounds: function () { var o = {}; for (var k in st.rounds) o[k] = (st.rounds[k].strokes || []).length; return o; },
      clear: function (rid) { if (st.rounds[rid]) { st.rounds[rid].strokes = []; st.at = nowMs(); st.rounds[rid].at = st.at; __rid = rid; markChanged(); } },
      clearRound: function (rid) { return clearRound(rid); },
      eraser: function (v) { if (v != null) setErSize(Number(v)); return erRad(); },
      sticky: function () { return addSticky(); },
      stickies: function () {
        return notes.map(function (n) { return { id: n.id, x: Math.round(n.x), y: Math.round(n.y), c: n.c, f: n.f, t: n.t }; });
      },
      sync: function () { pushRemote(); },
      stroke: function (rid, b, pts, opt) {
        var r = store(rid);
        r.strokes.push({ b: b, sig: "", t: (opt && opt.t) || "pen", c: (opt && opt.c) || "#111827", w: (opt && opt.w) || 2, pts: pts });
        st.at = nowMs(); r.at = st.at; __rid = rid;
        markChanged();
        return r.strokes.length;
      },
      state: function () {
        return {
          on: st.on, hide: st.hide, tool: st.tool, color: st.color, size: st.size,
          zoom: st.zoom, at: mergedAt(), rounds: api().rounds(),
          canvas: canvas ? {
            display: getComputedStyle(canvas).display,
            pointer: getComputedStyle(canvas).pointerEvents,
            bottom: Math.round(canvas.getBoundingClientRect().bottom),
            height: Math.round(canvas.getBoundingClientRect().height)
          } : null,
          bar: bar ? {
            display: getComputedStyle(bar).display,
            bottom: Math.round(bar.getBoundingClientRect().bottom),
            top: Math.round(bar.getBoundingClientRect().top)
          } : null
        };
      }
    };
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();
})();

/* A touch browser draws the root scrollbar above the sticky header; keep a
   visual indicator within the reading area without creating another scroller. */
(function () {
  function init() {
    const root = document.documentElement;
    const nav = document.querySelector('.topbar .pagenav') || document.querySelector('.pagenav[data-ed-ready]');
    if (!nav || document.querySelector('.fx-page-scroll-meter')) return;
    const mast = nav.closest('.topbar') || nav;
    const sticky = document.querySelector('.fx-navbar');
    const touch = window.matchMedia('(pointer: coarse)');
    const meter = document.createElement('div');
    const thumb = document.createElement('span');
    meter.className = 'fx-page-scroll-meter';
    meter.setAttribute('aria-hidden', 'true');
    meter.append(thumb);
    document.body.append(meter);
    let frame = 0, fade = 0, active = false;
    function paint() {
      frame = 0;
      const scroller = document.scrollingElement;
      if (!touch.matches || !scroller) return;
      const m = mast.getBoundingClientRect();
      const stickyBottom = sticky?.classList.contains('is-on') ? sticky.getBoundingClientRect().bottom : 0;
      const top = Math.max(0, m.bottom, nav.getBoundingClientRect().bottom, stickyBottom) + 4;
      const h = Math.max(0, root.clientHeight - top - 4);
      const max = scroller.scrollHeight - scroller.clientHeight;
      if (max <= 1 || h < 40) { meter.classList.remove('is-visible'); return; }
      const size = Math.max(24, Math.min(h, h * scroller.clientHeight / scroller.scrollHeight));
      const pos = (h - size) * Math.min(1, Math.max(0, scroller.scrollTop / max));
      // Only transform the pointer-transparent thumb; never intercept touch.
      meter.style.top = top + 'px';
      thumb.style.height = size + 'px';
      thumb.style.transform = 'translateY(' + pos + 'px)';
      meter.classList.toggle('is-visible', active);
    }
    function queue() {
      if (!frame && touch.matches) frame = requestAnimationFrame(paint);
    }
    function sync() {
      root.classList.toggle('fx-page-scroll-inset', touch.matches);
      if (!touch.matches) meter.classList.remove('is-visible');
      queue();
    }
    window.addEventListener('scroll', function () {
      if (!touch.matches) return;
      active = true;
      queue();
      clearTimeout(fade);
      fade = setTimeout(function () { active = false; meter.classList.remove('is-visible'); }, 650);
    }, { passive: true });
    window.addEventListener('resize', queue, { passive: true });
    window.addEventListener('pageshow', sync);
    if (touch.addEventListener) touch.addEventListener('change', sync);
    else if (touch.addListener) touch.addListener(sync);
    if (typeof ResizeObserver === 'function') { const observer = new ResizeObserver(queue); observer.observe(mast); if (nav !== mast) observer.observe(nav); if (sticky) observer.observe(sticky); }
    sync();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
  else init();
})();

/* FX case visibility & utility controls — independent from pen/fold/ink state. */
(function(){
  "use strict";
  if(window.FXCaseUI)return;
  var root=document.documentElement, key="fx_pen_case_visible_v1", visible=true, fallbackOpen=false, scriptBase=document.currentScript&&document.currentScript.src||window.location&&window.location.href||"https://insuyun0731.github.io/fire-quiz/";
  try{visible=localStorage.getItem(key)!=="0";}catch(e){}
  var icon='<svg class="fx-case-beauty" width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true"><path d="M7.5 12.7 9.1 4.5 12 3.9 13.1 11.5M16.8 11.4l1.8-8 3.5 1.5-.5 7" fill="#d2a76c" stroke="#795235" stroke-width="1.1" stroke-linejoin="round"/><rect x="3.1" y="11" width="25.8" height="17.2" rx="6.2" fill="#243d4c" stroke="#142d3c" stroke-width="1.3"/><path d="M3.9 16.4h24.1" stroke="#dbb57e" stroke-width="1.4" stroke-linecap="round"/><path d="M23.2 16.2v4.2m-1.8 0H25M8.3 24h5.5" stroke="#f1d5a5" stroke-width="1.6" stroke-linecap="round"/><path d="M6.4 13.8C9 12.2 14 12 16 12" stroke="#82949b" stroke-width="1.2" stroke-linecap="round"/></svg>';
  var css='.fx-case-switch{position:relative}.fx-case-switch .fx-case-beauty{width:26px;height:26px;display:block}.fx-case-switch[aria-pressed=false]{opacity:.57}.fx-case-switch[aria-pressed=true]{color:#735437}.fx-case-switch[aria-pressed=true]::after{content:"";position:absolute;width:6px;height:6px;border-radius:50%;background:#be9362;right:4px;top:5px}.fx-case-ui-hidden :is(.fx-pen-tab,#fx-pen-toolbox,.fx-er-quick,.fx-er-float,.fx-case-aux-tab,.fx-case-aux-panel){display:none!important}.fx-pen-tab,.fx-case-aux-tab{border:1px solid #d8c7ad!important;color:#4f3928!important;background:linear-gradient(155deg,#fff6e5,#e8d6b9)!important;box-shadow:0 3px 15px #462e1526!important}.fx-pen-tab.is-on{background:linear-gradient(145deg,#e2ece9,#bfd6cf)!important;border-color:#7daba5!important;color:#244c4a!important}.fx-pen-tab .fx-pen-tab-ic{display:grid;place-items:center}.fx-pen-tab .fx-case-beauty{width:32px;height:32px}.fx-pen-tab.is-on .fx-pen-tab-dot{background:#327b70;box-shadow:0 0 0 2px #f1f6f3}.fx-pen-tab .fx-pen-tab-tx{font-size:10.5px;font-weight:800}html[data-theme=dark] :is(.fx-pen-tab,.fx-case-aux-tab){color:#f3e2c5!important;background:linear-gradient(155deg,#4d4439,#312e2b)!important;border-color:#876d50!important}html[data-theme=dark] .fx-pen-tab.is-on{background:linear-gradient(155deg,#365653,#233b3a)!important;border-color:#70a49a!important;color:#e9f6ef!important}#fx-pen-toolbox .fx-case-brand .fx-case-beauty{width:30px;height:30px;flex:none}#fx-pen-toolbox[data-layout=docked]{max-height:calc(var(--pen-visible-height,100dvh) - var(--fx-case-guard-top,12px) - 12px)!important;overscroll-behavior:contain}.fx-case-utilities{box-sizing:border-box;display:grid;grid-template-columns:1fr 1fr;gap:7px;padding:7px 9px;background:var(--ed-wash,#f1e7d7);border:1px solid var(--ed-line,#d6c7b2);border-radius:11px;flex-shrink:0}.fx-case-utilities h3{grid-column:1/-1;margin:0;padding:0;font:700 11px/1.4 system-ui;color:var(--ed-muted,#78654c)}.fx-case-util{appearance:none;display:flex;align-items:center;justify-content:center;gap:6px;width:100%;min-width:0;min-height:44px;border:1px solid var(--ed-line,#d2c1a8);background:var(--ed-paper,#fffaf1);color:var(--ed-ink,#243841);border-radius:9px;padding:5px 6px;font:750 12px/1.2 system-ui;cursor:pointer;touch-action:manipulation}.fx-case-util svg{flex:none;width:19px;height:19px}.fx-case-util::after{content:attr(data-case-label);white-space:normal}.fx-case-util[aria-pressed=true]{border-color:#83aaa0;background:#dfede5;color:#245d50}.fx-case-util:focus-visible,.fx-case-switch:focus-visible,.fx-case-aux-tab:focus-visible{outline:2px solid #95744e;outline-offset:2px}.fx-case-util:disabled{opacity:.55;cursor:default}html[data-theme=dark] .fx-case-utilities{background:#282f34;border-color:#5d5550}html[data-theme=dark] .fx-case-util{background:#343b40;color:#f2e7d4;border-color:#625d53}html[data-theme=dark] .fx-case-util[aria-pressed=true]{background:#31564f;border-color:#81aa9c;color:#e1f6ef}.fx-case-aux-tab{position:fixed;right:0;top:32%;width:46px;min-height:62px;z-index:60;border-radius:15px 0 0 15px;display:flex;align-items:center;justify-content:center;flex-direction:column;font:800 10.5px/1.2 system-ui;cursor:pointer;touch-action:manipulation;gap:2px}.fx-case-aux-panel{position:fixed;right:53px;top:32%;width:min(265px,calc(100vw - 63px));z-index:62;border:1px solid var(--ed-line,#d3c4b1);border-radius:14px;padding:10px;background:var(--ed-back,#fff9ef);color:var(--ed-ink,#283a43);box-shadow:0 6px 25px #1b2c382b}.fx-case-aux-tab{touch-action:none;cursor:grab;user-select:none;-webkit-user-select:none}.fx-case-aux-tab[data-side=left]{left:0;right:auto;border-radius:0 15px 15px 0}.fx-case-aux-tab[data-side=right]{right:0;left:auto}.fx-case-aux-tab.fx-case-dragging{cursor:grabbing;box-shadow:0 0 0 3px #bb9e7438!important}.fx-case-aux-panel{box-sizing:border-box;max-height:calc(100dvh - 24px);overflow-y:auto;overscroll-behavior:contain;touch-action:pan-y}.fx-case-aux-panel[data-side=left]{left:53px;right:auto}.fx-case-aux-panel[data-side=right]{right:53px;left:auto}.fx-case-aux-panel[hidden]{display:none!important}.fx-case-aux-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:7px;font:800 13px system-ui}.fx-case-aux-head button{min-width:36px;min-height:36px;border:0;border-radius:8px;background:transparent;color:inherit;font-size:20px}.fx-case-aux-panel h3{font-size:11px}html[data-theme=dark] .fx-case-aux-panel{background:#242a31;color:#f2e7d4;border-color:#5d5550}@media(max-width:600px),(max-height:510px) and (pointer:coarse){.fx-case-util{font-size:11.5px;min-height:44px}.fx-case-utilities{padding:5px;gap:5px}.fx-case-utilities h3{display:none}.fx-case-aux-panel{padding:9px}.fx-case-aux-head button{min-width:44px;min-height:44px}}@media print{.fx-case-aux-tab,.fx-case-aux-panel{display:none!important}}';
  css+="/* fx-case-compact-v4 — phone: one small tray, native finger scrolling only when needed */\nhtml:root body #fx-pen-toolbox[data-layout=compact][data-side]{\n  max-height:min(calc(var(--pen-visible-height,100dvh) - 16px),max(168px,calc(var(--pen-visible-height,100dvh) * .58)))!important;\n  padding:6px!important;gap:3px!important;border-radius:13px!important;\n  overflow-x:hidden!important;overflow-y:auto!important;overscroll-behavior:contain;\n  touch-action:pan-y!important;scroll-padding-top:3px!important;scrollbar-width:thin;\n  align-items:stretch!important;justify-content:flex-start!important;\n}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-head{\n  position:static!important;min-height:0!important;margin:0!important;padding:3px 4px!important;gap:3px!important;border-radius:8px;\n}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-case-brand{gap:4px;min-width:0}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-case-brand .fx-case-beauty{width:22px;height:22px;padding:3px;border-radius:7px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-case-brand strong{font-size:13px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-case-brand small{font-size:10px;margin-top:0;white-space:nowrap}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-head-actions{gap:3px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] :is(.fx-pen-swap,.fx-pen-fast-calc,.fx-pen-close){min-height:38px;height:38px;padding:0 5px;font-size:11px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-close{width:38px;font-size:23px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] :is(.fx-pen-group,.fx-case-utilities){padding:0!important;border:0!important;background:transparent!important;border-radius:0;gap:3px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] :is(.fx-pen-group,.fx-case-utilities)>h3{position:absolute!important;width:1px;height:1px;padding:0!important;margin:-1px!important;overflow:hidden;clip-path:inset(50%);white-space:nowrap}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-case-utilities{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-case-util{min-height:40px;height:40px;font-size:11px;padding:3px 4px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-tools{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:3px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-tools .fx-pen-t{height:44px;min-height:44px;padding:2px 0;gap:2px;border-radius:7px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-tx{font-size:10px;line-height:1.08}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-colors{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:3px;padding:2px 1px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-sw{width:34px;height:34px;max-width:100%}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-presets{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:3px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-pre{min-height:42px;height:42px;padding:2px 1px;justify-content:center;gap:3px;border-radius:7px;white-space:normal}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-pre-tx{font-size:10px;line-height:1.1;word-break:keep-all}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-width{display:flex;flex-wrap:nowrap;gap:3px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-size{height:38px;width:100%;min-width:0;flex:1;gap:7px;padding:0 3px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-dot{width:32px;height:32px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-range{flex:1;min-width:30px;height:36px;touch-action:pan-x}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-menu{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:3px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-m{min-height:44px;height:44px;flex-direction:column;justify-content:center;gap:2px;padding:2px 1px;border-radius:7px;touch-action:pan-y!important}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-m-tx{font-size:10px;line-height:1.1;word-break:keep-all;text-align:center;white-space:normal}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-footer{gap:3px;margin:0!important}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-footer .fx-pen-t{min-height:42px;height:42px;font-size:11px;padding:0 3px}\nhtml:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-note:empty{display:none}\nhtml:root body #fx-pen-toolbox[data-layout=compact] :is(button):not(.fx-pen-m){touch-action:pan-y}\nhtml:root body #fx-pen-toolbox[data-layout=compact] :is(.fx-pen-t,.fx-pen-pre,.fx-pen-m,.fx-case-util):focus-visible{outline:2px solid var(--ed-accent,#875739);outline-offset:-2px}\n\n@media(max-height:510px) and (min-width:600px){\n html:root:not(.fx-case-ui-hidden) body #fx-pen-toolbox[data-layout=compact][data-side].on{\n   display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr));align-items:center!important;\n   max-height:calc(var(--pen-visible-height,100dvh) - 16px)!important;\n }\n html:root body #fx-pen-toolbox[data-layout=compact] .fx-pen-note{grid-column:1/-1}\n}\n";
  var style=document.createElement("style");style.id="fxCaseUIStyle";style.textContent=css;(document.head||root).append(style);
  var topBtn=null, topBtns=[], themeBtn=null, bgmBtn=null, auxTab=null, auxPanel=null, tick=0, dockKey="fx_pen_dock_v2", auxPos={side:"right",ratio:.32};
  function persist(){try{localStorage.setItem(key,visible?"1":"0");}catch(e){}}
  function paintVisibility(){
    root.classList.toggle("fx-case-ui-hidden",!visible);
    topBtns.forEach(function(b){b.setAttribute("aria-pressed",String(visible));b.setAttribute("aria-label",visible?"필통 아이콘 숨기기":"필통 아이콘 표시");b.title=visible?"필통 숨기기 (필기·접힘 상태 유지)":"필통 표시";});
    if(visible)window.dispatchEvent(new Event("resize"));
  }
  function setVisible(v){visible=!!v;persist();paintVisibility();refresh();}
  function readAux(){try{var p=JSON.parse(localStorage.getItem(dockKey)||"null");if(p&&(p.side==="left"||p.side==="right")&&Number.isFinite(p.ratio))auxPos={side:p.side,ratio:Math.max(0,Math.min(1,p.ratio))};}catch(e){}}
  function saveAux(){try{localStorage.setItem(dockKey,JSON.stringify(auxPos));}catch(e){}}
  function placeAux(p){
    if(!auxTab)return;
    if(p)auxPos={side:p.side==="left"?"left":"right",ratio:Math.max(0,Math.min(1,p.ratio))};
    var vv=window.visualViewport,h=window.innerHeight||640,w=window.innerWidth||360,vh=vv&&vv.height||h,vy=vv&&vv.offsetTop||0;
    var th=auxTab.offsetHeight||62,wh=auxTab.offsetWidth||46,upper=Math.max(vy+5,Math.min(72,Math.max(10,h*.16))),maxY=Math.max(upper,vy+vh-th-8);
    var y=Math.max(upper,Math.min(maxY,Math.round(h*auxPos.ratio)));
    if(!auxTab.classList.contains("fx-case-dragging")){
      var left=auxPos.side==="left"?0:w-wh,right=left+wh;
      var guards=Array.from(document.querySelectorAll(".topbar .hub-top,.topbar .pagenav,.fx-navbar.is-on,.topbar .radio-shortcuts,.lesson-date-picker>summary,.fx-jump,.fx-audio-dock")).map(function(el){return el.getBoundingClientRect();}).filter(function(r){return r.height>0&&r.right>left&&r.left<right&&r.bottom>0&&r.top<h;});
      var options=[y,upper,maxY];guards.forEach(function(r){options.push(Math.ceil(r.bottom+6),Math.floor(r.top-th-6));});
      var slots=options.filter(function(t){return t>=upper&&t<=maxY&&!guards.some(function(r){return t<r.bottom+3&&t+th>r.top-3;});}).sort(function(a,b){return Math.abs(a-y)-Math.abs(b-y);});if(slots.length)y=slots[0];
    }
    auxTab.dataset.side=auxPos.side;auxTab.style.top=y+"px";
    if(auxPanel){auxPanel.dataset.side=auxPos.side;var ph=auxPanel.offsetHeight||150;auxPanel.style.top=Math.max(vy+5,Math.min(y,vy+vh-ph-8))+"px";}
  }
  function paintAux(){if(auxTab)auxTab.setAttribute("aria-expanded",String(fallbackOpen));if(auxPanel)auxPanel.hidden=!fallbackOpen;placeAux();}
  function wireAux(){
    var start=null,suppress=false;
    auxTab.addEventListener("pointerdown",function(e){if(start||e.button!==0||e.isPrimary===false)return;suppress=false;start={id:e.pointerId,x:e.clientX,y:e.clientY,top:auxTab.getBoundingClientRect().top,old:{side:auxPos.side,ratio:auxPos.ratio},moved:false};if(auxTab.setPointerCapture)try{auxTab.setPointerCapture(e.pointerId);}catch(err){}});
    auxTab.addEventListener("pointermove",function(e){if(!start||start.id!==e.pointerId)return;var dx=e.clientX-start.x,dy=e.clientY-start.y;if(!start.moved&&Math.hypot(dx,dy)<10)return;start.moved=true;auxTab.classList.add("fx-case-dragging");var w=window.innerWidth||360,h=window.innerHeight||640;var side=e.clientX<w*.46?"left":e.clientX>w*.54?"right":auxPos.side;placeAux({side:side,ratio:(start.top+dy)/h});});
    function finish(e,cancel){if(!start||start.id!==e.pointerId)return;var prev=start;start=null;auxTab.classList.remove("fx-case-dragging");suppress=prev.moved||cancel;if(cancel&&prev.moved)placeAux(prev.old);else if(prev.moved){saveAux();placeAux();}}
    auxTab.addEventListener("pointerup",function(e){finish(e,false);});
    auxTab.addEventListener("pointercancel",function(e){finish(e,true);});
    auxTab.addEventListener("lostpointercapture",function(e){finish(e,true);});
    auxTab.addEventListener("click",function(e){if(suppress&&e.detail!==0){suppress=false;return;}suppress=false;fallbackOpen=!fallbackOpen;paintAux();refresh();});
    auxTab.addEventListener("keydown",function(e){if(!["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].includes(e.key))return;e.preventDefault();var p={side:auxPos.side,ratio:auxPos.ratio};if(e.key==="ArrowLeft")p.side="left";else if(e.key==="ArrowRight")p.side="right";else p.ratio+=e.key==="ArrowUp"?-.06:.06;placeAux(p);saveAux();});
    window.addEventListener("resize",function(){placeAux();});var fitFrame=0;window.addEventListener("scroll",function(){if(fitFrame)return;fitFrame=window.requestAnimationFrame(function(){fitFrame=0;if(!start)placeAux();});},{passive:true});if(window.visualViewport){window.visualViewport.addEventListener("resize",function(){placeAux();});window.visualViewport.addEventListener("scroll",function(){placeAux();});}
    readAux();placeAux();
  }
  function make(tag,cls,txt){var n=document.createElement(tag);n.className=cls;if(txt)n.textContent=txt;return n;}
  function button(cls){var b=make("button",cls);b.type="button";return b;}
  function getAmbient(){try{return window.FXAmbient&&window.FXAmbient.state?window.FXAmbient.state():null;}catch(e){return null;}}
  function otherMediaPlaying(){return Array.from(document.querySelectorAll("audio:not([data-fx-ambient]),video")).some(function(m){return m.paused===false&&!m.ended;});}
  var moon='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M19 16.5A8.5 8.5 0 0 1 7.5 5 8.5 8.5 0 1 0 19 16.5Z"/></svg>';
  var sun='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M4.9 4.9 7 7m10 10 2.1 2.1M19.1 4.9 17 7M7 17l-2.1 2.1"/></svg>';
  var play='<svg aria-hidden="true" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>',pause='<svg aria-hidden="true" viewBox="0 0 24 24" fill="currentColor"><path d="M7 5h4v14H7zm6 0h4v14h-4z"/></svg>';
  function refresh(){
    if(themeBtn){var dark=root.dataset.theme==="dark";themeBtn.setAttribute("data-case-label",dark?"라이트 모드":"다크 모드");themeBtn.setAttribute("aria-pressed",String(dark));themeBtn.setAttribute("aria-label",dark?"라이트 모드 전환":"다크 모드 전환");if(!themeBtn.querySelector("svg"))themeBtn.innerHTML=dark?sun:moon;}
    if(bgmBtn){var a=getAmbient(),on=!!(a&&a.bgm&&a.bgm.on),wanted=!!(a&&a.want&&a.want.bgm),actual=on&&!!(a&&a.el&&!a.el.paused&&a.el.ready>=2),other=otherMediaPlaying();var label=!a?"BGM 준비 중":actual?"BGM 정지":on||wanted?"BGM 재생 대기":other?"다른 음원 재생 중":"BGM 재생";bgmBtn.disabled=!a||(!on&&!wanted&&other);bgmBtn.setAttribute("data-case-label",label);bgmBtn.setAttribute("aria-label",label+(on||wanted?" · 누르면 정지":""));bgmBtn.setAttribute("aria-pressed",String(actual));if(bgmBtn.dataset.glyph!==String(actual||on||wanted)){bgmBtn.innerHTML=(actual||on||wanted)?pause:play;bgmBtn.dataset.glyph=String(actual||on||wanted);}}
  }
  function controls(){
    var box=make("section","fx-case-utilities"),h=make("h3","","화면 · 집중");box.append(h);
    themeBtn=button("fx-case-util");themeBtn.setAttribute("data-theme-toggle","");themeBtn.innerHTML=root.dataset.theme==="dark"?sun:moon;
    bgmBtn=button("fx-case-util");bgmBtn.innerHTML=play;bgmBtn.addEventListener("click",function(){var a=getAmbient();if(!a||!window.FXAmbient.bgm)return;var active=!!(a.bgm.on||a.want&&a.want.bgm);if(!active&&otherMediaPlaying()){refresh();return;}window.FXAmbient.bgm(!active);refresh();});
    box.append(themeBtn,bgmBtn);if(!document.getElementById("fx-pen-toolbox")&&window.FX?.openCalc){var cb=button("fx-case-util");cb.textContent="▦";cb.setAttribute("data-case-label","계산기");cb.setAttribute("aria-label","공학 계산기");cb.addEventListener("click",function(){window.FX.openCalc(!window.FX.calcIsOpen());});box.append(cb);}refresh();return box;
  }
  function init(){
    if(topBtn)return;
    var originals=Array.from(document.querySelectorAll("[data-fx-aihub-open]")),nav=document.querySelector(".pagenav");
    if(!originals.length&&!nav)return;
    if(!originals.length){var fallback=button("ed-explain-button");nav.append(fallback);originals.push(fallback);}
    topBtns=originals.map(function(b){b.removeAttribute("data-fx-aihub-open");b.removeAttribute("aria-haspopup");b.classList.add("fx-case-switch");b.innerHTML=icon;b.setAttribute("data-fx-case-switch","");return b;});topBtn=topBtns[0];
    var bar=document.getElementById("fx-pen-toolbox"),dock=document.querySelector(".fx-pen-tab");
    if(bar&&dock){topBtn.setAttribute("aria-controls","fx-pen-toolbox");var ico=dock.querySelector(".fx-pen-tab-ic");if(ico)ico.innerHTML=icon;var brand=bar.querySelector(".fx-case-brand svg");if(brand){var tmp=make("span","");tmp.innerHTML=icon;brand.replaceWith(tmp.firstElementChild);}var legacy=bar.querySelector('[data-key="ai"]');if(legacy)legacy.remove();var head=bar.querySelector(".fx-pen-head");if(head)head.after(controls());else bar.prepend(controls());}
    else{
      auxTab=button("fx-case-aux-tab");auxTab.innerHTML=icon+"<span>필통</span>";auxTab.setAttribute("aria-controls","fx-case-aux-panel");auxTab.setAttribute("aria-label","필통 도구 펼침 또는 접힘");
      auxPanel=make("section","fx-case-aux-panel");auxPanel.id="fx-case-aux-panel";auxPanel.setAttribute("aria-label","필통 환경 설정");
      var h=make("div","fx-case-aux-head"),name=make("span","","필통 · 화면 도구"),close=button("");close.textContent="×";close.setAttribute("aria-label","필통 접기");close.addEventListener("click",function(){fallbackOpen=false;paintAux();auxTab.focus();});h.append(name,close);auxPanel.append(h,controls());document.body.append(auxTab,auxPanel);
      auxTab.title="탭하여 도구 열기 · 끌어서 좌우·위아래 이동";wireAux();topBtn.setAttribute("aria-controls",auxPanel.id);paintAux();
    }
    topBtns.forEach(function(b){b.setAttribute("aria-controls",topBtn.getAttribute("aria-controls")||"fx-pen-toolbox");b.addEventListener("click",function(){setVisible(!visible);});});
    window.addEventListener("storage",function(e){if(e.key===key||e.key===null){try{visible=localStorage.getItem(key)!=="0";}catch(err){}paintVisibility();}if(auxTab&&(e.key===dockKey||e.key===null)){readAux();placeAux();}refresh();});
    // Theme UI is painted by the existing delegated handler; sync the button's text after it.
    document.addEventListener("click",function(e){if(e.target.closest&&e.target.closest("[data-theme-toggle]"))setTimeout(refresh,0);});
    // Only refresh while the case control is actually visible. No new playback, timers on hidden pages, or AI calls.
    tick=setInterval(function(){if(!document.hidden&&visible&&bgmBtn&&bgmBtn.getClientRects().length)refresh();},500);
    document.addEventListener("visibilitychange",refresh);window.addEventListener("pagehide",function(){clearInterval(tick);tick=0;});window.addEventListener("pageshow",function(e){if(e.persisted&&!tick)tick=setInterval(function(){if(!document.hidden&&visible&&bgmBtn&&bgmBtn.getClientRects().length)refresh();},500);refresh();});
    // Reuse the established BGM engine on pages that did not previously include it.
    if(!window.FXAmbient&&!Array.from(document.scripts||[]).some(function(s){return String(s.src||"").includes("/fx-ambient.js");})){var ambientScript=document.createElement("script");ambientScript.src=new URL("assets/fx-ambient.js?v=5",scriptBase).href;ambientScript.defer=true;ambientScript.addEventListener("load",refresh);document.head.append(ambientScript);}
    paintVisibility();refresh();
  }
  root.classList.toggle("fx-case-ui-hidden",!visible);
  window.FXCaseUI={setVisible:setVisible,isVisible:function(){return visible;},refresh:refresh};
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
})();


// Dedicated exam-style answer sheet; only essay route loads it.
if (location.pathname.split("/").pop() === "essay.html") {
  const script = document.createElement("script");
  script.src = "assets/essay-writing-v1.js?v=2";
  script.defer = true;
  (document.head || document.documentElement).append(script);
}
