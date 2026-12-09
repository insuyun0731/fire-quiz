#!/usr/bin/env python3
"""5차 대개편(2026-12-09) — 홈: 5단계 루틴 바 + 이어하기 + 동기화 상태 + 같은 날짜 1탭 교차 이동."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = ROOT / "home.html"
src = P.read_text(encoding="utf-8")

# ── 1) 마크업: 6칸 → 5단계 관제실 띠 ────────────────────────────
old = '''    <!-- ── 오늘의 루틴 6칸 체크바 (2026-12-07 패치 3번) ───────────
         오늘의 공부 · 라디오 · 화안기 · 기술사 · 서술형 · 예습 웹툰의
         완료 상태를 맨 위에서 한눈에 본다. 값은 아래 대시보드가 읽는
         서버 회차·기기 체크를 그대로 쓰고(새 저장소 없음), 상태가 바뀌면
         같은 render() 안에서 다시 그린다. -->
    <section class="hm-routine" id="hmRoutine" aria-label="오늘의 루틴 6칸">
      <div class="hm-routine-head">
        <h2><span>오늘의 루틴</span></h2>
        <span class="hm-routine-meta"><b id="hmRoutineDone">0</b> / 6 완료</span>
      </div>
      <ol class="hm-routine-bar" id="hmRoutineBar"></ol>
    </section>'''
new = '''    <!-- ── 오늘의 5단계 학습 루틴 (2026-12-09 5차 · 3·6·7·16번) ──────
         웹툰 → 교안 → 라디오 → 60문제 → 서술형. 순서를 지켜 한 칸씩
         채우는 하루 흐름이고, 끝에는 '오늘 남은 공부 이어하기' 1버튼과
         서버 동기화 상태를 둔다. 값은 아래 대시보드가 읽는 서버 회차·
         기기 체크를 그대로 쓴다(새 저장소 없음). -->
    <section class="fx5-routine fx5-band" id="hmRoutine" aria-label="오늘의 5단계 학습 루틴">
      <div class="fx5-routine-head">
        <h2><span class="fx5-lamp" aria-hidden="true"></span>오늘의 5단계 루틴</h2>
        <span class="fx5-routine-meta"><b id="hmRoutineDone">0</b> / 5 완료</span>
      </div>
      <ol class="fx5-steps" id="hmRoutineBar"></ol>
      <div class="fx5-continue">
        <span class="fx5-continue-lead" id="hmContinueLead">오늘의 순서를 확인하는 중…</span>
        <span class="fx5-sync" id="hm5Sync" title="서버 기록과 이 기기 체크의 동기화 상태"><i aria-hidden="true"></i><span>서버 확인 중</span></span>
        <a class="fx5-continue-btn" id="hmContinue" href="study.html">오늘 남은 공부 이어하기 →</a>
      </div>
    </section>

    <!-- 같은 날짜 콘텐츠 1탭 교차 이동 (17번) — 웹툰·교안·라디오·문제·서술형 -->
    <nav class="fx5-cross" id="hmCross" aria-label="같은 날짜 콘텐츠 바로가기">
      <div class="fx5-cross-head">
        <h3>같은 날짜 콘텐츠</h3>
        <em id="hmCrossDate">오늘</em>
      </div>
      <div class="fx5-cross-row" id="hmCrossRow"></div>
    </nav>'''
assert old in src
src = src.replace(old, new, 1)

# ── 2) 루틴 항목 정의 (6칸 → 5단계) ─────────────────────────────
old2 = '''    /* 오늘의 루틴 6칸 — 순서는 상단 탭의 하루 흐름과 같다.
       값은 아래 대시보드의 items(서버 회차·기기 체크)와 웹툰 기기 체크를 그대로 쓴다. */
    var ROUTINE_ITEMS = [
      { id: "todaydoc", icon: "📚", name: "오늘의 공부", href: "study.html" },
      { id: "radio", icon: "🎧", name: "라디오", href: "radio.html" },
      { id: "quiz", icon: "🔥", name: "화안기", href: "./" },
      { id: "pe", icon: "📝", name: "기술사", href: "pe.html" },
      { id: "essay", icon: "✍️", name: "서술형", href: "essay.html" },
      { id: "webtoon", icon: "🎨", name: "예습 웹툰", href: "preview-private.html" }
    ];'''
new2 = '''    /* 오늘의 5단계 학습 루틴 — 하루의 순서 그대로.
       ① 웹툰(예습) → ② 교안 → ③ 라디오 → ④ 60문제(화안기·기술사) → ⑤ 서술형
       값은 아래 대시보드의 items(서버 회차·기기 체크)와 웹툰 기기 체크를 그대로 쓴다.
       href 는 같은 날짜 콘텐츠로 바로 들어가도록 날짜를 붙인다(각 페이지가 받는다). */
    var ROUTINE_ITEMS = [
      { id: "webtoon", icon: "🎨", name: "예습 웹툰", href: "preview-private.html" },
      { id: "todaydoc", icon: "📚", name: "교안", href: "study.html" },
      { id: "radio", icon: "🎧", name: "라디오", href: "radio.html" },
      { id: "quiz", icon: "🔥", name: "60문제", href: "./" },
      { id: "essay", icon: "✍️", name: "서술형", href: "essay.html" }
    ];'''
assert old2 in src
src = src.replace(old2, new2, 1)

# ── 3) paintRoutine 교체 ────────────────────────────────────────
old3 = '''    /* 오늘의 루틴 6칸 — 홈 맨 위 */
    function paintRoutine(m) {
      var bar = $("hmRoutineBar");
      if (!bar) return;
      var byId = {};
      (m.items || []).forEach(function (it) { byId[it.id] = it; });
      var doneCount = 0;
      var html = ROUTINE_ITEMS.map(function (r) {
        var done = r.id === "webtoon" ? webtoonDoneToday(m.today) : !!(byId[r.id] && byId[r.id].done);
        var miss = !done && (r.id === "quiz" || r.id === "pe");
        var state = done ? "✓ 완료" : (miss ? "미응시" : "대기");
        if (done) doneCount++;
        return '<li class="hm-rt' + (done ? " is-done" : (miss ? " is-miss" : "")) + '">' +
          '<a class="hm-rt-a" href="' + r.href + '"' + (r.id === "webtoon" ? ' title="오늘 웹툰을 열면 자동으로 체크돼요"' : '') +
            ' aria-label="' + h(r.name + " · " + state) + '">' +
            '<span class="hm-rt-ic" aria-hidden="true">' + r.icon + "</span>" +
            '<span class="hm-rt-name">' + h(r.name) + "</span>" +
            '<span class="hm-rt-state">' + h(state) + "</span>" +
          "</a></li>";
      }).join("");
      bar.innerHTML = html;
      var cnt = $("hmRoutineDone");
      if (cnt) cnt.textContent = String(doneCount);
    }'''
new3 = '''    /* 오늘의 5단계 학습 루틴 — 홈 맨 위 (2026-12-09 5차)
       순서를 지켜 5칸을 채우고, 아직 안 한 첫 칸을 '이어하기'로 연다. */
    function routineState(m) {
      var byId = {};
      (m.items || []).forEach(function (it) { byId[it.id] = it; });
      return ROUTINE_ITEMS.map(function (r) {
        var done;
        if (r.id === "webtoon") done = webtoonDoneToday(m.today);
        else if (r.id === "quiz") done = !!(byId.quiz && byId.quiz.done) || !!(byId.pe && byId.pe.done);
        else done = !!(byId[r.id] && byId[r.id].done);
        var href = r.href;
        if (r.id === "webtoon") href += "?date=" + m.today;
        else if (r.id === "todaydoc") href += "#r-" + m.today;
        else if (r.id === "radio") href += "#ep-" + String(m.today).slice(5).replace("-", "");
        else if (r.id === "quiz") href += "?round=" + m.today;
        return { id: r.id, icon: r.icon, name: r.name, href: href, done: !!done };
      });
    }

    function paintRoutine(m) {
      var bar = $("hmRoutineBar");
      if (!bar) return;
      var st = routineState(m);
      var doneCount = st.filter(function (s) { return s.done; }).length;
      var nextIdx = -1;
      for (var i = 0; i < st.length; i++) { if (!st[i].done) { nextIdx = i; break; } }
      bar.innerHTML = st.map(function (r, i) {
        var cls = "fx5-step" + (r.done ? " is-done" : "") + (i === nextIdx ? " is-now" : "");
        var state = r.done ? "✓ 완료" : (i === nextIdx ? "지금 여기" : "대기");
        return '<li class="' + cls + '">' +
          '<a class="fx5-step-a" href="' + r.href + '" aria-label="' + h((i + 1) + "단계 " + r.name + " · " + state) + '">' +
            '<span class="fx5-step-b"><span class="fx5-step-n">' + (i + 1) + "</span>" +
              '<span class="fx5-step-ic" aria-hidden="true">' + r.icon + "</span>" +
              '<span class="fx5-step-name">' + h(r.name) + "</span></span>" +
            '<span class="fx5-step-state">' + h(state) + "</span>" +
          "</a></li>";
      }).join("");
      var cnt = $("hmRoutineDone");
      if (cnt) cnt.textContent = String(doneCount);

      var lead = $("hmContinueLead");
      var btn = $("hmContinue");
      if (nextIdx < 0) {
        if (lead) lead.innerHTML = "<b>5단계 완료</b> — 오늘 루틴을 모두 채웠습니다. 복습은 [📌 틀린 문제]에서.";
        if (btn) { btn.href = "./?review=1"; btn.textContent = "틀린 문제 복습하기 →"; }
      } else {
        var n = st[nextIdx];
        if (lead) lead.innerHTML = "다음은 <b>" + (nextIdx + 1) + "단계 · " + h(n.name) + "</b> — 남은 " + (st.length - doneCount) + "칸";
        if (btn) { btn.href = n.href; btn.textContent = n.name + " 이어하기 →"; }
      }
    }

    /* 같은 날짜 콘텐츠 1탭 교차 이동 (17번) */
    function paintCross(m) {
      var row = $("hmCrossRow");
      if (!row) return;
      var d = $("hmCrossDate");
      if (d) d.textContent = m.today + " (" + dowOf(m.today) + ")";
      var ymd = String(m.today).slice(5).replace("-", "");
      var st = routineState(m);
      var done = {};
      st.forEach(function (s) { done[s.id] = s.done; });
      var extra = [
        { id: "pe", icon: "📝", name: "기술사 30", href: "pe.html", done: !!(m.items || []).filter(function (i) { return i.id === "pe"; })[0] && !!(m.items || []).filter(function (i) { return i.id === "pe"; })[0].done }
      ];
      var items = st.concat(extra);
      row.innerHTML = items.map(function (s) {
        var href = s.href;
        if (s.id === "pe") href = "pe.html?round=" + m.today;
        return '<a class="fx5-cross-a' + (s.done ? " is-done" : "") + '" href="' + href + '">' +
          '<span aria-hidden="true">' + s.icon + "</span><b>" + h(s.name) + "</b>" +
          (s.done ? "<span aria-hidden=\\"true\\">✓</span>" : "") + "</a>";
      }).join("");
    }'''
assert old3 in src
src = src.replace(old3, new3, 1)

# ── 4) render() 에서 교차 이동도 그린다 ─────────────────────────
old4 = '''      paintRoutine(m);
      paintHero(m);'''
new4 = '''      paintRoutine(m);
      paintCross(m);
      paintHero(m);'''
assert old4 in src
src = src.replace(old4, new4, 1)

# ── 5) 동기화 상태 칩 (서버 / 이 기기 사본) ─────────────────────
old5 = '''    function paintTop(st, ok) {
      var chip = $("hmChipSync");'''
new5 = '''    function paintTop(st, ok) {
      var chip = $("hmChipSync");
      var sync = $("hm5Sync");
      if (sync) {
        var lab = sync.querySelector("span");
        var d0 = new Date((st.at || Date.now()) + TZ);
        var hm = String(d0.getUTCHours()).padStart(2, "0") + ":" + String(d0.getUTCMinutes()).padStart(2, "0");
        if (ok) {
          sync.className = "fx5-sync is-ok";
          if (lab) lab.textContent = "서버 동기화 " + hm;
        } else if (st.live) {
          sync.className = "fx5-sync is-warn";
          if (lab) lab.textContent = "사본 사용 " + hm;
        } else {
          sync.className = "fx5-sync is-off";
          if (lab) lab.textContent = navigator.onLine ? "서버 응답 없음" : "오프라인";
        }
        sync.title = "서버 기록·이 기기 체크를 " + hm + " 기준으로 그렸습니다. 누르면 새로고침";
      }'''
assert old5 in src
src = src.replace(old5, new5, 1)

# 동기화 칩 클릭 → 새로고침
old6 = '''    window.addEventListener("online", refresh);
    $("hmRefresh").addEventListener("click", refresh);'''
new6 = '''    window.addEventListener("online", refresh);
    $("hmRefresh").addEventListener("click", refresh);
    var sync5 = $("hm5Sync");
    if (sync5) {
      sync5.setAttribute("role", "button");
      sync5.setAttribute("tabindex", "0");
      sync5.addEventListener("click", refresh);
      sync5.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); refresh(); } });
    }'''
assert old6 in src
src = src.replace(old6, new6, 1)

P.write_text(src, encoding="utf-8")
print("home.html patched")
