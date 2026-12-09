#!/usr/bin/env python3
"""5차 대개편(2026-12-09) — preview-private.html (웹툰 뷰어)

1번  normDiagram/normCompare: 문자열로 저장된 JSON 을 먼저 JSON.parse
13번 세로 회차 목록(네이버 웹툰식) + 키워드 검색 + 목록/보기 전환 + ?date= · ?list=
18번 시험 포인트·비교표 모아보기, 핵심 수치 가리기, 컷 북마크, 홈 오답 연동 카드
25번 연관 설비 비교 점프, 에피소드 끝 O/X·빈칸 미니 체크
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = ROOT / "preview-private.html"
src = P.read_text(encoding="utf-8")


def rep(old, new, n=1):
    global src
    assert old in src, old[:80]
    src = src.replace(old, new, n)


# ── 1) 머리말·목록 버튼 ─────────────────────────────────────────
rep('''      <button type="button" class="pv-btn pv-btn--ghost" id="pvReload">새로고침</button>''',
    '''      <button type="button" class="pv-btn pv-btn--ghost" id="pvListBtn" aria-pressed="false" title="회차 목록 · 키워드 검색">☰ 회차 목록</button>
      <button type="button" class="pv-btn pv-btn--ghost" id="pvReload">새로고침</button>''')

# ── 2) 목록 패널 + 도구 패널 마크업 ─────────────────────────────
rep('''    <p class="pv-status" id="pvStatus" hidden></p>

    <nav class="ep-nav ep-nav--top" id="pvNavTop" aria-label="회차 이동" hidden></nav>
    <div id="pvStory"></div>''',
    '''    <p class="pv-status" id="pvStatus" hidden></p>

    <!-- ☰ 회차 목록 (2026-12-09 5차 13번) — 네이버 웹툰식 세로 목록 + 키워드 검색 -->
    <section class="wt-list-wrap" id="pvList" hidden aria-label="회차 목록">
      <div class="fx5-search">
        <div class="fx5-search-box">
          <span aria-hidden="true">🔍</span>
          <input id="pvListQ" type="search" inputmode="search" autocomplete="off" placeholder="제목·주제어·날짜로 회차 찾기 (예: 물분무, 12-10, 경계구역)" aria-label="회차 검색" />
          <button type="button" class="fx5-search-clear" aria-label="검색어 지우기">✕</button>
        </div>
        <span class="fx5-search-count" id="pvListCount">—</span>
      </div>
      <div class="wt-list-head">
        <h2>회차 목록</h2>
        <em id="pvListSub">최신 회차부터</em>
      </div>
      <ul class="wt-list" id="pvListUl"></ul>
      <p class="fx5-search-none" id="pvListNone">검색어에 맞는 회차가 없습니다. 주제어를 줄여 보세요.</p>
    </section>

    <nav class="ep-nav ep-nav--top" id="pvNavTop" aria-label="회차 이동" hidden></nav>
    <div class="wt-tools" id="pvTools" hidden></div>
    <div class="wt-panel" id="pvPanel" hidden></div>
    <div id="pvStory"></div>''')

# ── 3) 상태 확장 ───────────────────────────────────────────────
rep('''      busy: false,
      tab: "serial"          // 본편(serial) · 시안(pilot) — 2026-12-07 2차 패치
    };''',
    '''      busy: false,
      tab: "serial",         // 본편(serial) · 시안(pilot) — 2026-12-07 2차 패치
      listOpen: false,       // ☰ 회차 목록 보기 (2026-12-09 5차)
      ep: null,              // 지금 열린 회차 JSON — 도구 패널이 다시 읽는다
      panel: ""              // 열려 있는 도구 패널 이름
    };

    /* 컷 북마크 — 회차 id 별로 이 기기에만 남긴다 */
    var BM_KEY = "fx5_wt_bm_v1";
    function bmAll() {
      try { var o = JSON.parse(localStorage.getItem(BM_KEY) || "{}"); return o && typeof o === "object" ? o : {}; } catch (e) { return {}; }
    }
    function bmOf(epId) { var a = bmAll(); return Array.isArray(a[epId]) ? a[epId] : []; }
    function bmSave(epId, list) {
      var a = bmAll();
      a[epId] = list;
      try { localStorage.setItem(BM_KEY, JSON.stringify(a)); } catch (e) {}
    }
    function bmHas(epId, cutId) {
      return bmOf(epId).some(function (x) { return x && String(x.id) === String(cutId); });
    }
    function bmToggle(epId, cutId, label) {
      var list = bmOf(epId);
      var i = -1;
      for (var k = 0; k < list.length; k++) if (String(list[k].id) === String(cutId)) { i = k; break; }
      if (i >= 0) list.splice(i, 1);
      else list.push({ id: String(cutId), label: String(label || ""), ts: Date.now() });
      bmSave(epId, list);
      return i < 0;
    }''')

# ── 4) 문자열 JSON 파싱 (1번) ──────────────────────────────────
rep('''    function normCompare(v) {
      if (v == null || v === false) return null;
      if (typeof v === "string") return v.replace(/\\s+$/, "") ? { note: v } : null;''',
    '''    /* 2026-12-09 5차 (1번) — 갱Star 가 cut.diagram · cut.compare 를 JSON 문자열로
       저장한 회차(2026-12-10-serial-a·b 등)에서 원문이 그대로 노출되던 문제.
       문자열이 { 또는 [ 로 시작하면 먼저 JSON.parse 를 시도한다. */
    function parseJSONish(v) {
      if (typeof v !== "string") return v;
      var s = v.replace(/^\\uFEFF/, "").trim();
      if (!s || (s.charAt(0) !== "{" && s.charAt(0) !== "[")) return v;
      try {
        var o = JSON.parse(s);
        return (o && typeof o === "object") ? o : v;
      } catch (e) { return v; }
    }
    function normCompare(v) {
      v = parseJSONish(v);
      if (v == null || v === false) return null;
      if (typeof v === "string") return v.replace(/\\s+$/, "") ? { note: v } : null;''')

rep('''    function normDiagram(v) {
      if (v == null || v === false) return null;
      var o;''',
    '''    function normDiagram(v) {
      v = parseJSONish(v);
      if (v == null || v === false) return null;
      var o;''')

# ── 5) 컷 북마크 바 · 연관 링크 · 비교표 모아보기 ────────────────
rep('''        sec.appendChild(box);
        frag.appendChild(sec);
        /* 컷 아래 비교표·설명 카드 (선택 항목이 있을 때만) */
        var extra = cutExtra(cut);
        if (extra) frag.appendChild(extra);''',
    '''        sec.appendChild(box);
        frag.appendChild(sec);
        /* ⭐ 컷 북마크 + 연관 설비 비교 (25번) */
        var cutBar = el("div", "wt-cut-bar");
        var cutId = sec.id;
        var cutLabel = cut.act && cut.act.title ? cut.act.title : (cut.alt ? String(cut.alt).slice(0, 34) : cutId);
        var bmBtn = el("button", "wt-bmbtn" + (bmHas(ep.id || S.curId, cutId) ? " on" : ""));
        bmBtn.type = "button";
        bmBtn.setAttribute("data-wt-bm", cutId);
        bmBtn.setAttribute("data-wt-bm-label", cutLabel);
        bmBtn.setAttribute("aria-pressed", bmHas(ep.id || S.curId, cutId) ? "true" : "false");
        bmBtn.textContent = bmHas(ep.id || S.curId, cutId) ? "⭐ 북마크됨" : "⭐ 북마크";
        cutBar.appendChild(bmBtn);
        var rel = relLinks(cut, ep);
        if (rel) cutBar.appendChild(rel);
        frag.appendChild(cutBar);
        /* 컷 아래 비교표·설명 카드 (선택 항목이 있을 때만) */
        var extra = cutExtra(cut);
        if (extra) frag.appendChild(extra);''')

# ── 6) 마무리 카드 앞에 도구·미니체크 · 끝 카드 ─────────────────
rep('''      story.innerHTML = "";
      story.appendChild(frag);

      /* 마무리 카드 */''',
    '''      story.innerHTML = "";
      story.appendChild(frag);

      /* 🔍 시험 포인트 · 비교표 모아보기 · 북마크 (18·25번) */
      S.ep = ep;
      paintTools(ep);

      /* 에피소드 끝 O/X · 빈칸 미니 체크 (25번) */
      var checkCard = endingCheck(ep);
      if (checkCard) story.appendChild(checkCard);

      /* 마무리 카드 */''')

# ── 7) 도구 함수·연관 링크·미니 체크 구현 (render 앞) ─────────────
rep('''    /* ── 한 화 그리기 ─────────────────────────────────── */
    function render(ep, epPath, prev, next) {''',
    '''    /* ── 🧰 뷰어 도구 — 시험 포인트·비교표·북마크 모아보기, 수치 가리기 ──
       2026-12-09 5차(18·25번). 회차 JSON 만 읽어서 그린다. */
    function cutTitleOf(cut, id) {
      if (cut && cut.act && cut.act.title) return cut.act.title;
      var a = String((cut && cut.alt) || "").replace(/\\s+/g, " ").trim();
      return a ? a.slice(0, 42) : id;
    }
    function collectCuts(ep, kind) {
      var out = [];
      (ep.cuts || []).forEach(function (cut, idx) {
        var id = cut.id || ("cut-" + pad2(idx + 1));
        if (kind === "exam" && cut.exam) out.push({ id: id, cut: cut, v: cut.exam });
        if (kind === "compare") {
          var has = cut.compare || cut.table || (Array.isArray(cut.compares) && cut.compares.length);
          if (has) out.push({ id: id, cut: cut, v: cut.compare || cut.table || cut.compares });
        }
        var dg = cut.diagram != null ? cut.diagram : cut.principle;
        if (kind === "diagram" && dg) out.push({ id: id, cut: cut, v: dg });
      });
      return out;
    }
    function paintTools(ep) {
      var box = $("#pvTools");
      if (!box) return;
      var epId = ep.id || S.curId;
      box.hidden = false;
      var examN = collectCuts(ep, "exam").length;
      var cmpN = collectCuts(ep, "compare").length;
      var bmN = bmOf(epId).length;
      var hide = document.body.classList.contains("wt-hide-num");
      box.innerHTML =
        '<button type="button" class="wt-tool" data-wt-panel="exam"' + (S.panel === "exam" ? " on" : "") + '>🔍 시험 포인트 <b>' + examN + "</b></button>" +
        '<button type="button" class="wt-tool" data-wt-panel="compare"' + (S.panel === "compare" ? " on" : "") + '>📊 비교표 <b>' + cmpN + "</b></button>" +
        '<button type="button" class="wt-tool" data-wt-panel="bookmark"' + (S.panel === "bookmark" ? " on" : "") + '>⭐ 북마크 <b>' + bmN + "</b></button>" +
        '<button type="button" class="wt-tool' + (hide ? " on" : "") + '" data-wt-hidenum aria-pressed="' + (hide ? "true" : "false") + '" title="비교표의 숫자를 가려 스스로 외워 보게 합니다">🔢 핵심 수치 가리기</button>';
      if (S.panel) renderPanel();
      else { var p = $("#pvPanel"); if (p) { p.hidden = true; p.innerHTML = ""; } }
    }
    function panelRows(list, emptyText, epId) {
      if (!list.length) return '<p class="fx5-search-none on">' + esc(emptyText) + "</p>";
      return list.map(function (r) {
        var label = cutTitleOf(r.cut, r.id);
        var sub = "";
        if (r.cut && r.cut.exam && typeof r.cut.exam === "object") sub = r.cut.exam.title || "";
        else if (r.cut && r.cut.compare && r.cut.compare.title) sub = r.cut.compare.title;
        return '<div class="row"><a href="#' + esc(r.id) + '" data-wt-jump="' + esc(r.id) + '">' + esc(label) + "</a>" +
          (sub ? ' <span class="fx5-cross-head em">· ' + esc(String(sub).slice(0, 40)) + "</span>" : "") + "</div>";
      }).join("");
    }
    function renderPanel() {
      var p = $("#pvPanel");
      var ep = S.ep;
      if (!p || !ep) return;
      var epId = ep.id || S.curId;
      var body = "";
      var head = "";
      if (S.panel === "exam") {
        head = "🔍 시험 포인트 모아보기";
        var list = collectCuts(ep, "exam");
        body = list.map(function (r) {
          var v = r.v, text = typeof v === "string" ? v : (v.text || v.point || v.note || "");
          return '<div class="row"><a href="#' + esc(r.id) + '" data-wt-jump="' + esc(r.id) + '"><b>' + esc(cutTitleOf(r.cut, r.id)) + "</b></a><br>" + rich(String(text).slice(0, 180)) + "</div>";
        }).join("") || '<p class="fx5-search-none on">이 화에는 시험 포인트가 아직 없습니다.</p>';
      } else if (S.panel === "compare") {
        head = "📊 비교표 모아보기";
        body = collectCuts(ep, "compare").map(function (r) {
          var v = parseJSONish(r.v);
          var title = (v && typeof v === "object" && !Array.isArray(v) && v.title) ? v.title : cutTitleOf(r.cut, r.id);
          return '<div class="row"><a href="#' + esc(r.id) + '" data-wt-jump="' + esc(r.id) + '"><b>' + esc(String(title).slice(0, 60)) + "</b></a></div>";
        }).join("") || '<p class="fx5-search-none on">이 화에는 비교표가 아직 없습니다.</p>';
      } else if (S.panel === "bookmark") {
        head = "⭐ 내가 찍은 컷";
        var bm = bmOf(epId);
        body = bm.map(function (b) {
          return '<div class="row"><a href="#' + esc(b.id) + '" data-wt-jump="' + esc(b.id) + '"><b>' + esc(b.label || b.id) + "</b></a> <button type=\"button\" class=\"wt-bmbtn on\" data-wt-bm-del=\"" + esc(b.id) + "\">빼기</button></div>";
        }).join("") || '<p class="fx5-search-none on">아직 북마크한 컷이 없습니다. 컷 아래 ⭐ 를 눌러 남겨 두세요.</p>';
      }
      p.hidden = !head;
      p.innerHTML = head ? '<div class="wt-panel-h">' + esc(head) + '</div><div class="wt-panel-b">' + body + "</div>" : "";
    }

    /* 연관 설비 비교 점프 링크 (25번)
       cut.related = [ { label, ep, cut } ]  또는  cut.related = "?ep=…&cut=…" */
    function relLinks(cut, ep) {
      var rel = cut && cut.related;
      if (!rel) return null;
      var arr = Array.isArray(rel) ? rel : [rel];
      var wrap = el("div", "wt-rel");
      var n = 0;
      arr.forEach(function (r) {
        if (!r) return;
        var href = "", label = "";
        if (typeof r === "string") { href = r; label = "연관 설비 비교"; }
        else {
          label = r.label || r.title || "연관 설비 비교";
          if (r.href) href = r.href;
          else if (r.ep) href = "?ep=" + encodeURIComponent(r.ep) + (r.cut ? "#" + r.cut : "");
          else if (r.cut) href = "#" + r.cut;
        }
        if (!href) return;
        var a = el("a");
        a.href = href;
        a.textContent = "↗ " + label;
        wrap.appendChild(a);
        n++;
      });
      return n ? wrap : null;
    }

    /* 에피소드 끝 O/X · 빈칸 미니 체크 (25번)
       episode.endingCheck = [
         { "type":"ox", "q":"…", "a":true,  "why":"…" },
         { "type":"blank", "q":"…", "a":["0.17 MPa","0.17MPa"], "why":"…" }
       ]
       없으면 비교표(cut.compare)의 둘째 열 값으로 빈칸을 만든다(표에 적힌 값 그대로). */
    function endingCheck(ep) {
      var list = Array.isArray(ep.endingCheck) ? ep.endingCheck.slice(0, 4) : [];
      if (!list.length) {
        collectCuts(ep, "compare").forEach(function (r) {
          if (list.length >= 3) return;
          var v = parseJSONish(r.v);
          if (!v || typeof v !== "object" || Array.isArray(v)) return;
          var head = Array.isArray(v.headers) ? v.headers : [];
          var rows = Array.isArray(v.rows) ? v.rows : [];
          if (head.length < 2 || !rows.length) return;
          var row = rows[0];
          if (!Array.isArray(row) || row.length < 2) return;
          var ans = String(row[1] == null ? "" : row[1]).replace(/<[^>]+>/g, "").trim();
          if (!ans) return;
          list.push({
            type: "blank",
            q: "「" + String(row[0] == null ? "" : row[0]).replace(/<[^>]+>/g, "").trim() + "」의 " + String(head[1]).replace(/<[^>]+>/g, "").trim() + " 값은?",
            a: [ans],
            why: (v.title ? v.title + " · " : "") + "이 화 " + cutTitleOf(r.cut, r.id)
          });
        });
      }
      if (!list.length) return null;
      var card = el("section", "wt-check");
      var hd = el("div", "wt-check-h");
      hd.innerHTML = "✅ 이 화 미니 체크 <span class=\\"fx5-cross-head em\\">O/X · 빈칸 " + list.length + "문항</span>";
      card.appendChild(hd);
      var body = el("div", "wt-check-b");
      list.forEach(function (q, i) {
        var box = el("div", "wt-q");
        var no = el("span", "no");
        no.textContent = "Q" + (i + 1);
        box.appendChild(no);
        box.appendChild(document.createTextNode(q.q || ""));
        var type = String(q.type || "ox").toLowerCase();
        if (type === "blank") {
          var wrap = el("div", "wt-blank");
          var input = el("input");
          input.type = "text";
          input.placeholder = "정답 입력";
          input.setAttribute("inputmode", "text");
          input.setAttribute("aria-label", "Q" + (i + 1) + " 빈칸 정답");
          var btn = el("button");
          btn.type = "button";
          btn.textContent = "확인";
          var ans = el("p", "wt-ans");
          var answerArr = Array.isArray(q.a) ? q.a : [q.a];
          btn.setAttribute("dont-remove", "1");
          btn.onclick = function () {
            var mine = String(input.value || "").replace(/\\s+/g, "").toLowerCase();
            var ok = answerArr.some(function (a) { return String(a).replace(/\\s+/g, "").toLowerCase() === mine; });
            ans.className = "wt-ans on";
            ans.innerHTML = (ok ? "⭕ 맞았습니다 — " : "❌ 다시 — 정답은 ") + "<b>" + esc(String(answerArr[0])) + "</b>" + (q.why ? "<br>" + rich(q.why) : "");
          };
          wrap.appendChild(input);
          wrap.appendChild(btn);
          box.appendChild(wrap);
          box.appendChild(ans);
        } else {
          var ch = el("div", "wt-choices");
          [["O", true], ["X", false]].forEach(function (pair) {
            var b = el("button");
            b.type = "button";
            b.textContent = pair[0];
            b.onclick = function () {
              var ok = !!q.a === pair[1];
              b.className = ok ? "ok" : "no";
              var ex = el("p", "wt-ans on");
              ex.innerHTML = (ok ? "⭕ 맞았습니다" : "❌ 정답은 " + (q.a ? "O" : "X")) + (q.why ? "<br>" + rich(q.why) : "");
              box.appendChild(ex);
            };
            ch.appendChild(b);
          });
          box.appendChild(ch);
        }
        body.appendChild(box);
      });
      card.appendChild(body);
      return card;
    }

    /* ── 한 화 그리기 ─────────────────────────────────── */
    function render(ep, epPath, prev, next) {''')

# ── 8) 목록 그리기 + 검색 (13번) ────────────────────────────────
rep('''    function navInner(prev, next) {''',
    '''    /* ── ☰ 회차 목록 — 네이버 웹툰식 세로 리스트 (13번) ───────────── */
    function epAb(ep) {
      var t = String(ep.title || "") + " " + String(ep.roundBadge || "") + " " + String(ep.subtitle || "");
      if (/\\bB편\\b|B편|·\\s*B\\s*·/.test(t)) return "B";
      if (/\\bA편\\b|A편|·\\s*A\\s*·/.test(t)) return "A";
      var o = Number(ep.order);
      if (o === 2) return "B";
      if (o === 1) return "A";
      return "";
    }
    function renderList() {
      var ul = $("#pvListUl");
      if (!ul || !S.listOpen) return;
      var vis = visibleEps().slice().reverse();  /* 최신 회차가 위 */
      var q = "";
      var input = $("#pvListQ");
      if (input) q = String(input.value || "").trim();
      var nq = q.toLowerCase().replace(/[\\s·]/g, "");
      var matched = vis.filter(function (ep) {
        if (!nq) return true;
        var hay = [ep.title, ep.subtitle, ep.roundBadge, ep.date, ep.chip, ep.label].join(" ").toLowerCase().replace(/[\\s·]/g, "");
        return hay.indexOf(nq) > -1;
      });
      var cnt = $("#pvListCount");
      if (cnt) cnt.innerHTML = q ? "<b>" + matched.length + "</b>/" + vis.length + "건" : vis.length + "건";
      var none = $("#pvListNone");
      if (none) none.classList.toggle("on", !!q && !matched.length);
      var newest = vis.length ? vis[0].date : "";
      ul.innerHTML = matched.map(function (ep) {
        var ab = epAb(ep);
        var isNew = newest && ep.date === newest;
        var on = ep.id === S.curId;
        var badge = ab ? '<span class="wt-li-badge ' + ab.toLowerCase() + '">' + ab + "편</span>" : "";
        var thumb = ep.thumb ? '<img src="' + esc(ep.thumb) + '" alt="" loading="lazy">' : (ab || "🎨");
        return '<li class="wt-li' + (on ? " is-on" : "") + '">' +
          '<a href="?ep=' + encodeURIComponent(ep.id) + '" data-ep="' + esc(ep.id) + '">' +
            '<span class="wt-thumb">' + thumb + (ab ? '<span class="ab">' + ab + "</span>" : "") + "</span>" +
            '<span class="wt-li-body">' +
              '<span class="wt-li-top"><span class="wt-li-ep">' + esc(ep.chip || String(ep.date || "").slice(5) || ep.id) + "</span>" +
                '<span class="wt-li-date">' + esc(ep.date || "") + (isNew ? ' <span class="wt-li-new">NEW</span>' : "") + "</span></span>" +
              '<span class="wt-li-title">' + esc(ep.title || ep.id) + "</span>" +
              '<span class="wt-li-sub">' + esc(ep.subtitle || ep.roundBadge || "") + "</span>" +
            "</span>" +
            '<span class="wt-li-meta">' + badge + (on ? '<span class="wt-li-badge">보는 중</span>' : "") + "</span>" +
          "</a></li>";
      }).join("");
      var sub = $("#pvListSub");
      if (sub) sub.textContent = (S.tab === "pilot" ? "시안" : "본편") + " · 최신 회차부터";
    }
    function setList(open, push) {
      S.listOpen = !!open;
      var list = $("#pvList"), story = $("#pvStory"), end = $("#pvEnd"), btn = $("#pvListBtn");
      if (list) list.hidden = !S.listOpen;
      if (story) story.hidden = S.listOpen;
      if (end) end.hidden = S.listOpen ? true : end.hidden;
      if (btn) { btn.setAttribute("aria-pressed", S.listOpen ? "true" : "false"); btn.textContent = S.listOpen ? "◀ 작품 보기" : "☰ 회차 목록"; }
      if (S.listOpen) {
        $("#pvNavTop").hidden = true;
        $("#pvNavBottom").hidden = true;
        renderList();
      } else if (S.curId) {
        var i = indexOf(S.curId);
        var vis = visibleEps();
        var canNav = !!(vis[i - 1] || vis[i + 1]);
        $("#pvNavTop").hidden = !canNav;
        $("#pvNavBottom").hidden = !canNav;
        $("#pvEnd").hidden = !$("#pvEnd").innerHTML;
      }
      if (push !== false) {
        try {
          var u = new URL(location.href);
          if (S.listOpen) u.searchParams.set("list", "1"); else u.searchParams.delete("list");
          history.replaceState(null, "", u.pathname + (u.search || "") + u.hash);
        } catch (e) {}
      }
    }

    function navInner(prev, next) {''')

# ── 9) boot: ?date= · ?list= ───────────────────────────────────
rep('''        renderTabs();
        if (!want || indexOf(want) < 0) want = newestId();
        openEpisode(want);''',
    '''        renderTabs();
        /* ?date=2026-12-09 — 홈의 '같은 날짜 콘텐츠' 1탭 이동 (5차) */
        var wantDate = "";
        try { wantDate = new URLSearchParams(location.search).get("date") || ""; } catch (e) {}
        if (!want && wantDate) {
          var hit = null;
          visibleEps().forEach(function (e) { if (String(e.date || "") === wantDate) hit = e; });
          if (hit) want = hit.id;
        }
        if (!want || indexOf(want) < 0) want = newestId();
        openEpisode(want);
        try { if (new URLSearchParams(location.search).get("list") === "1") setList(true, false); } catch (e) {}''')

# 목록이 열린 채 회차를 고르면 보기로 돌아간다
rep('''      if (a) {
        ev.preventDefault();
        go(a.getAttribute("data-ep"));
        return;
      }''',
    '''      if (a) {
        ev.preventDefault();
        if (S.listOpen) setList(false, false);
        go(a.getAttribute("data-ep"));
        return;
      }''')

# ── 10) 이벤트: 목록 버튼·검색·도구·북마크·점프 ──────────────────
rep('''      if (ev.target && ev.target.id === "pvReload") {
        location.reload();
      }''',
    '''      if (ev.target && ev.target.id === "pvListBtn") {
        ev.preventDefault();
        setList(!S.listOpen);
        return;
      }
      var tool = ev.target.closest ? ev.target.closest("[data-wt-panel]") : null;
      if (tool) {
        ev.preventDefault();
        var k = tool.getAttribute("data-wt-panel");
        S.panel = S.panel === k ? "" : k;
        paintTools(S.ep || { cuts: [] });
        return;
      }
      if (ev.target.closest && ev.target.closest("[data-wt-hidenum]")) {
        ev.preventDefault();
        var onNow = document.body.classList.toggle("wt-hide-num");
        ev.target.closest("[data-wt-hidenum]").setAttribute("aria-pressed", onNow ? "true" : "false");
        ev.target.closest("[data-wt-hidenum]").classList.toggle("on", onNow);
        return;
      }
      var bm = ev.target.closest ? ev.target.closest("[data-wt-bm]") : null;
      if (bm) {
        ev.preventDefault();
        var epId = (S.ep && (S.ep.id || S.curId)) || S.curId;
        var cutId = bm.getAttribute("data-wt-bm");
        var added = bmToggle(epId, cutId, bm.getAttribute("data-wt-bm-label"));
        bm.classList.toggle("on", added);
        bm.setAttribute("aria-pressed", added ? "true" : "false");
        bm.textContent = added ? "⭐ 북마크됨" : "⭐ 북마크";
        paintTools(S.ep || { cuts: [] });
        return;
      }
      var bmd = ev.target.closest ? ev.target.closest("[data-wt-bm-del]") : null;
      if (bmd) {
        ev.preventDefault();
        bmToggle((S.ep && (S.ep.id || S.curId)) || S.curId, bmd.getAttribute("data-wt-bm-del"), "");
        render();
        return;
      }
      var jump = ev.target.closest ? ev.target.closest("[data-wt-jump]") : null;
      if (jump) {
        ev.preventDefault();
        var target = document.getElementById(jump.getAttribute("data-wt-jump"));
        if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
        return;
      }
      if (ev.target && ev.target.id === "pvReload") {
        location.reload();
      }''')

# 검색 입력
rep('''    window.addEventListener("popstate", function (ev) {''',
    '''    document.addEventListener("input", function (ev) {
      if (ev.target && ev.target.id === "pvListQ") renderList();
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && S.listOpen) setList(false);
    });

    window.addEventListener("popstate", function (ev) {''')

# 탭을 바꾸면 목록도 다시 그린다
rep('''        if (tk && tk !== S.tab) {
          S.tab = tk;
          renderTabs();
          var nid = newestId();
          if (nid) go(nid);
        }''',
    '''        if (tk && tk !== S.tab) {
          S.tab = tk;
          renderTabs();
          if (S.listOpen) { renderList(); return; }
          var nid = newestId();
          if (nid) go(nid);
        }''')

P.write_text(src, encoding="utf-8")
print("preview-private.html patched")
