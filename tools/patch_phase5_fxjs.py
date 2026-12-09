#!/usr/bin/env python3
"""5차 대개편(2026-12-09) — fx.js 패치.

1) 교안 절 모달의 [📚 해당 절] 옆에 [🎛 시뮬]·[✍️ 서술형] 1탭 링크를 붙인다.
   데이터: data/study-units.json (schema fire-quiz/study-units@1)
2) 💡 AI 해설 모음의 [✅ 완료 N] 칩을 '완료 건만 보기' 토글로 만든다.
3) FX5 공용 도구(검색·근거 조항 추출)를 파일 끝에 더한다.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = ROOT / "fx.js"
src = P.read_text(encoding="utf-8")
orig = src

# ── 1) 절 칩 옆에 시뮬·서술형 링크 ────────────────────────────────
old = '''      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fx-sec-btn";
      btn.setAttribute("data-fx-sec-open", hit.num);
      btn.setAttribute("data-sec-num", hit.num);
      btn.setAttribute("aria-haspopup", "dialog");
      btn.title = "교안 " + hit.num + " · " + hit.title + " 을 팝업으로 봅니다";
      btn.innerHTML = '<span aria-hidden="true">📚</span><span class="fx-sec-label">해당 절 보기</span><span class="fx-sec-num">' + escapeHtml(hit.num) + '</span>';
      row.appendChild(btn);'''
new = '''      var box = document.createElement("span");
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
      row.appendChild(box);'''
assert old in src
src = src.replace(old, new, 1)

# 기존 칩이 이미 있으면 링크도 최신 단원 정보로 다시 맞춘다
old2 = '''      if (existing) {
        if (existing.getAttribute("data-sec-num") !== hit.num) existing.setAttribute("data-sec-num", hit.num);
        continue;
      }'''
new2 = '''      if (existing) {
        if (existing.getAttribute("data-sec-num") !== hit.num) existing.setAttribute("data-sec-num", hit.num);
        var host = existing.parentNode;
        if (host && host.classList && host.classList.contains("fx-sec-links")) {
          var marks = host.querySelectorAll("[data-fx5-unit-link]");
          for (var m = 0; m < marks.length; m++) host.removeChild(marks[m]);
          secPaintUnitLinks(host, hit);
        }
        continue;
      }'''
assert old2 in src
src = src.replace(old2, new2, 1)

# ── 2) 단원 메타 로더 + 링크 그리기 ──────────────────────────────
anchor = '''  function escapeHtml(s) {
    return String(s == null ? "" : s)'''
loader = '''  /* ── 5차(2026-12-09) · 단원 메타(data/study-units.json) ──────────────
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
      a.href = "study.html" + (String(sim).charAt(0) === "#" ? sim : "#" + sim);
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
    return String(s == null ? "" : s)'''
assert anchor in src
src = src.replace(anchor, loader, 1)

# ── 3) AI 해설 모음 — 완료 건만 보기 ────────────────────────────
old3 = '''  var aiHub = { el: null, opener: null };'''
new3 = '''  var aiHub = { el: null, opener: null, onlyDone: false };'''
assert old3 in src
src = src.replace(old3, new3, 1)

old4 = '''    var rows = (aiAns.rows || []).slice();'''
new4 = '''    var rows = (aiAns.rows || []).slice();
    if (aiHub.onlyDone) rows = rows.filter(function (r) { return aiIsDone(r); });'''
assert old4 in src
src = src.replace(old4, new4, 1)

old5 = '''    var s1 = aiChip("전체 " + rows.length, "");
    var s2 = aiChip("✅ 완료 " + doneN, "is-ok");
    var s3 = aiChip("⏳ 대기 " + waitN, "is-wait");
    sum.appendChild(s1);
    if (waitN) sum.appendChild(s3);
    sum.appendChild(s2);'''
new5 = '''    var s1 = aiChip("전체 " + rows.length, "");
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
    sum.appendChild(s2);'''
assert old5 in src
src = src.replace(old5, new5, 1)

old6 = '''      if (t.closest("[data-fx-aihub-open]")) { ev.preventDefault(); aiHubOpen(); return; }'''
new6 = '''      if (t.closest("[data-ai-hub-only-done]")) {
        ev.preventDefault();
        aiHub.onlyDone = !aiHub.onlyDone;
        aiHubRender();
        return;
      }
      if (t.closest("[data-fx-aihub-open]")) { ev.preventDefault(); aiHubOpen(); return; }'''
assert old6 in src
src = src.replace(old6, new6, 1)

# ── 4) FX5 공용 도구 (파일 끝) ──────────────────────────────────
tail = '''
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
    return String(s == null ? "" : s).toLowerCase().replace(/[\\s·・,]/g, "");
  }

  /* 맞은 글자를 <mark class="fx5-search-hit"> 로 감싼다(이미 감싼 곳은 건드리지 않는다) */
  function hl(text, q) {
    var s = String(text == null ? "" : text);
    if (!q) return s;
    var n = norm(q);
    if (n.length < 1) return s;
    var out = "", i = 0, low = s.toLowerCase(), ln = low.replace(/[\\s·・,]/g, "");
    var map = [], k = 0;
    for (var idx = 0; idx < s.length; idx++) {
      if (!/[\\s·・,]/.test(s.charAt(idx))) { map[k++] = idx; }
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
  var CLAUSE_RE = /(?:NFTC|NFPC|NFSC)\\s*\\d{3}[A-Z]?(?:\\s*\\d+(?:\\.\\d+)*)?|(?:제\\s*)?\\d+(?:\\.\\d+){1,4}\\s*조?/g;
  function clauses(text) {
    var s = String(text == null ? "" : text)
      .replace(/<[^>]+>/g, " ")
      .replace(/&nbsp;/g, " ");
    var out = [], seen = {};
    var m;
    CLAUSE_RE.lastIndex = 0;
    while ((m = CLAUSE_RE.exec(s))) {
      var v = m[0].replace(/\\s+/g, " ").trim();
      if (/^\\d+(\\.\\d+){1,4}$/.test(v) && v.split(".").length < 3) continue;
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

  window.FX5 = { version: "5.0", search: search, clauses: clauses, hl: hl, norm: norm, esc: esc, debounce: debounce };
})();
'''
src = src.rstrip() + "\n" + tail
P.write_text(src, encoding="utf-8")
print("fx.js patched:", len(orig), "->", len(src))
