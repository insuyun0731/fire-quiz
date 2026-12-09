/* fx5-quiz-search.js — 60문제(화안기·기술사) 키워드 검색 (2026-12-09 5차 13번)
   · 시험 화면(#questionsWrap)과 복습 화면(#reviewWrap)의 문항 카드를 같은 검색어로 거른다.
   · 문제를 숨기는 것이 아니라 '찾는 문항만 남기는' 보기 필터다 — 검색어를 지우면 모두 돌아온다. */
(function () {
  "use strict";
  var qw = document.getElementById("questionsWrap");
  if (!qw || !qw.parentNode) return;

  var box = document.createElement("div");
  box.className = "fx5-search";
  box.id = "fqSearch";
  box.innerHTML =
    '<div class="fx5-search-box"><span aria-hidden="true">🔍</span>' +
    '<input id="fqSearchQ" type="search" inputmode="search" autocomplete="off" placeholder="문제·해설 키워드로 찾기 (예: 물분무, 압력, 축적)" aria-label="문제 검색" />' +
    '<button type="button" class="fx5-search-clear" aria-label="검색어 지우기">✕</button></div>' +
    '<span class="fx5-search-count" id="fqSearchCount">—</span>';
  qw.parentNode.insertBefore(box, qw);
  var none = document.createElement("p");
  none.className = "fx5-search-none";
  none.id = "fqSearchNone";
  none.textContent = "맞는 문항이 없습니다. 검색어를 줄여 보세요.";
  box.parentNode.insertBefore(none, qw);

  var input = document.getElementById("fqSearchQ");
  var count = document.getElementById("fqSearchCount");

  function cards() {
    var out = [];
    var live = document.querySelectorAll("#questionsWrap > .card");
    Array.prototype.forEach.call(live, function (c) { out.push(c); });
    Array.prototype.forEach.call(document.querySelectorAll("#reviewWrap .card[id^='rev-card-']"), function (c) { out.push(c); });
    return out;
  }
  function apply() {
    var q = String(input.value || "").trim().toLowerCase().replace(/[\s·,]/g, "");
    var list = cards();
    var shown = 0;
    list.forEach(function (c) {
      var hit = !q || String(c.textContent || "").toLowerCase().replace(/[\s·,]/g, "").indexOf(q) > -1;
      c.hidden = !hit;
      if (hit) shown++;
    });
    if (count) count.innerHTML = q ? "<b>" + shown + "</b>/" + list.length + "문항" : list.length + "문항";
    if (none) none.classList.toggle("on", !!q && shown === 0);
    box.querySelector(".fx5-search-box").classList.toggle("has-q", !!q);
  }
  input.addEventListener("input", apply);
  input.addEventListener("search", apply);
  var clr = box.querySelector(".fx5-search-clear");
  if (clr) clr.addEventListener("click", function () { input.value = ""; apply(); input.focus(); });

  /* 화면(문제/복습)이 다시 그려지면 같은 검색어를 다시 적용한다 */
  var mo = new MutationObserver(function () { clearTimeout(mo._t); mo._t = setTimeout(apply, 120); });
  mo.observe(qw, { childList: true });
  var rw = document.getElementById("reviewWrap");
  if (rw) mo.observe(rw, { childList: true });

  apply();
})();
