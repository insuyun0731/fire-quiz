/* ============================================================
   글자 크기 3단계 (fx-readability.js) — 2026-12-11
   ------------------------------------------------------------
   윤인수 님 지시: "사이트 강의교안이나 이런거 글자크기가 너무 작아 /
   탭에서도 계속 확대해서 보고"

   · 머리말에 [가 가 가] 손잡이를 붙인다 — 소(0) · 중(1) · 대(2)
   · 고른 단계는 localStorage(fx_text_size_v1) 에 남아 모든 탭·페이지에 같이 적용된다.
   · 실제 크기 규칙은 assets/fx-readability.css 가 맡는다(html[data-fxt-size]).
   · 이 파일은 문서 맨 앞에서 바로 실행되어, 화면이 그려지기 전에 단계를 정한다.
   ============================================================ */
(function () {
  "use strict";
  if (window.FXReadability) return;

  var KEY = "fx_text_size_v1";
  var LEVELS = [
    { v: 0, name: "작게", label: "가", title: "글자 크기 작게" },
    { v: 1, name: "보통", label: "가", title: "글자 크기 보통" },
    { v: 2, name: "크게", label: "가", title: "글자 크기 크게" }
  ];
  var cur = 1;

  function read() {
    try {
      var raw = localStorage.getItem(KEY);
      if (raw === null || raw === "") return 1;   /* 저장된 적 없음 → 보통 */
      var v = Number(raw);
      if (v === 0 || v === 1 || v === 2) return v;
    } catch (e) {}
    return 1;
  }

  function apply(level) {
    cur = level;
    var root = document.documentElement;
    root.setAttribute("data-fxt-size", String(level));
    var btns = document.querySelectorAll(".fxTxt-btn");
    for (var i = 0; i < btns.length; i++) {
      var on = Number(btns[i].getAttribute("data-fxt")) === level;
      btns[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
  }

  function set(level) {
    apply(level);
    try { localStorage.setItem(KEY, String(level)); } catch (e) {}
  }

  /* 화면이 그려지기 전에 먼저 적용한다 */
  apply(read());

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function mount() {
    if (document.querySelector(".fxTxt")) return true;
    /* 2026-12-11: 머리말 오른쪽 도구 상자(.hub-tools)가 있으면 그 안에 넣는다.
       폰에서 글자 크기·배경음이 함께 둘째 줄로 내려가 제목·날짜 자리를 비켜 준다. */
    var tools = document.querySelector(".topbar .hub-tools") || document.querySelector(".hub-tools");
    var host = tools ||
               document.querySelector(".topbar .hub-top") ||
               document.querySelector(".hub-top") ||
               document.querySelector(".topbar-inner");
    if (!host) return false;

    var wrap = el("span", "fxTxt");
    wrap.setAttribute("role", "group");
    wrap.setAttribute("aria-label", "글자 크기");
    LEVELS.forEach(function (lv) {
      var b = el("button", "fxTxt-btn", lv.label);
      b.type = "button";
      b.setAttribute("data-fxt", String(lv.v));
      b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-label", lv.title);
      b.title = lv.title + " · " + lv.name;
      b.addEventListener("click", function (ev) {
        ev.preventDefault();
        set(lv.v);
      });
      wrap.appendChild(b);
    });

    var anchor = host.querySelector("[data-fx-ambient]") || host.querySelector("[data-theme-toggle]");
    if (anchor && anchor.parentNode && anchor.parentNode === host) anchor.parentNode.insertBefore(wrap, anchor);
    else host.appendChild(wrap);
    apply(cur);
    return true;
  }

  /* 다른 탭에서 바꾸면 이 탭도 따라간다 */
  window.addEventListener("storage", function (ev) {
    if (ev.key === KEY) apply(read());
  });

  function boot() {
    if (!mount()) document.addEventListener("DOMContentLoaded", mount, { once: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();

  window.FXReadability = {
    level: function () { return cur; },
    set: set
  };
})();
