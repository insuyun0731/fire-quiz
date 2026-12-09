#!/usr/bin/env python3
"""5차 대개편(2026-12-09) — essay.html (서술형)

13번 키워드 검색
16번 모범답안 전 '감점 포인트 3선' 자가 체크
23번 Q1 소문항 배점별 25분 페이스메이커 타이머
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = ROOT / "essay.html"
src = P.read_text(encoding="utf-8")


def rep(old, new, n=1):
    global src
    assert old in src, old[:90]
    src = src.replace(old, new, n)


# ── 1) 검색 상자 ───────────────────────────────────────────────
rep('''    <div id="essayWrap"></div>''',
    '''    <!-- 🔍 서술형 검색 (2026-12-09 5차 13번) -->
    <div class="fx5-search" id="esSearch" style="margin-top:12px;">
      <div class="fx5-search-box">
        <span aria-hidden="true">🔍</span>
        <input id="esSearchQ" type="search" inputmode="search" autocomplete="off"
               placeholder="주제·태그로 찾기 (예: 경계구역, 축적, 0.17 MPa)" aria-label="서술형 검색" />
        <button type="button" class="fx5-search-clear" aria-label="검색어 지우기">✕</button>
      </div>
      <span class="fx5-search-count" id="esSearchCount">—</span>
    </div>
    <p class="fx5-search-none" id="esSearchNone">맞는 문항이 없습니다. 검색어를 줄여 보세요.</p>

    <div id="essayWrap"></div>''')

# ── 2) 감점 포인트 · 페이스메이커 ────────────────────────────────
rep('''    function modelToggle(round, item) {
      const slot = '<div class="ai-explain-slot" data-ai-q="' + esc(round.id) + '::' + esc(item.id) + '"></div>';
      if (!item.modelHtml) {
        return '<div class="model-wrap"><div class="model-none">이 회차 모범답안은 채팅으로 받은 자료에만 있습니다.</div>' + slot + "</div>";
      }
      const id = 'mb-' + esc(round.id).replace(/[^a-zA-Z0-9]/g, '') + '-' + esc(item.id);
      return '<div class="model-wrap">' +''',
    '''    /* 감점 포인트 3선 — item.penalty(배열) 또는 출제 배경의 『함정 경고』에서 뽑는다 */
    function penaltyList(item) {
      if (Array.isArray(item.penalty) && item.penalty.length) return item.penalty.slice(0, 3);
      const bg = (item.background || []).join(" ");
      const m = bg.match(/『함정 경고』([\\s\\S]*)$/);
      if (!m) return [];
      const parts = m[1].split(/\\(\\d\\)\\s*/).map(s => s.replace(/^[\\s.·—-]+/, "").trim()).filter(s => s.length > 4);
      return parts.slice(0, 3).map(s => s.replace(/[\\.\\s]+$/, ""));
    }
    function penaltyBlock(round, item) {
      const list = penaltyList(item);
      if (!list.length) return "";
      const key = 'pn-' + String(round.id).replace(/[^a-zA-Z0-9]/g, '') + '-' + item.id;
      let saved = {};
      try { saved = JSON.parse(localStorage.getItem('fx5_penalty_v1') || '{}'); } catch (e) { saved = {}; }
      const cur = saved[key] || {};
      return '<div class="penalty" data-penalty="' + esc(key) + '">' +
        '<div class="penalty-h"><span aria-hidden="true">⚠️</span>감점 포인트 3선 — 쓰기 전 자가 체크' +
          '<span class="cnt" data-penalty-cnt>' + list.filter((_, i) => cur[i]).length + '/' + list.length + '</span></div>' +
        '<ul>' + list.map((t, i) =>
          '<li class="' + (cur[i] ? 'done' : '') + '"><input type="checkbox" data-penalty-box="' + i + '"' + (cur[i] ? ' checked' : '') + '>' +
          '<span>' + esc(String(t).replace(/<[^>]+>/g, '')).slice(0, 180) + '</span></li>').join('') +
        '</ul></div>';
    }

    /* 25분 페이스메이커 — 소문항 배점으로 시간을 나눈다 */
    function paceBlock(item) {
      const raw = String(item.time || "");
      const total = parseInt(raw, 10) || 0;
      if (!total || (item.kind || "essay") !== "essay") return "";
      const subs = [];
      const re = /<li[^>]*>([\\s\\S]*?)<span class="pts">\\((\\d+)점\\)<\\/span>([\\s\\S]*?)<\\/li>/g;
      let m;
      while ((m = re.exec(item.prompt || ""))) {
        const label = String(m[1]).replace(/<[^>]+>/g, " ").replace(/\\s+/g, " ").trim().slice(0, 26);
        subs.push({ label, pts: Number(m[2]) });
      }
      if (subs.length < 2) return "";
      const sumPts = subs.reduce((a, s) => a + s.pts, 0) || 1;
      const setup = Math.max(1, Math.round(total * 0.12));
      const check = Math.max(1, Math.round(total * 0.12));
      const body = Math.max(1, total - setup - check);
      let acc = setup;
      const rows = [{ label: "목차 잡기", min: setup }];
      subs.forEach(s => {
        const min = Math.max(1, Math.round(body * s.pts / sumPts));
        rows.push({ label: s.label + " (" + s.pts + "점)", min });
        acc += min;
      });
      const diff = total - acc;
      rows[rows.length - 1].min += diff;
      rows.push({ label: "점검·검산", min: check });
      let t0 = 0;
      const items = rows.map((r, i) => {
        const from = t0;
        t0 += r.min;
        return '<li data-pace-row="' + i + '" data-from="' + from + '" data-to="' + t0 + '">' +
          '<b>' + esc(r.label) + '</b><em>' + from + "~" + t0 + "분 · " + r.min + "분</em></li>";
      }).join("");
      const colors = ["#94A3B8", "#3B82F6", "#2563EB", "#0E7490", "#0FA958", "#F59E0B", "#B45309"];
      const bar = rows.map((r, i) => '<i style="width:' + (r.min / total * 100).toFixed(1) + '%;background:' + colors[i % colors.length] + '"></i>').join("");
      return '<div class="pace" data-pace data-total="' + total + '">' +
        '<div class="pace-h"><span aria-hidden="true">⏱</span>' + total + '분 페이스메이커' +
          '<span class="pace-clock" data-pace-clock>0:00 / ' + total + ':00</span></div>' +
        '<div class="pace-body"><div class="pace-bar">' + bar + '</div>' +
        '<ol class="pace-list">' + items + '</ol>' +
        '<div class="pace-acts"><button type="button" class="go" data-pace-start>▶ 시작</button>' +
          '<button type="button" data-pace-reset>↺ 초기화</button>' +
          '<span class="rev-hint-note" data-pace-now>지금 구간 —</span></div></div></div>';
    }

    function modelToggle(round, item) {
      const slot = '<div class="ai-explain-slot" data-ai-q="' + esc(round.id) + '::' + esc(item.id) + '"></div>';
      if (!item.modelHtml) {
        return '<div class="model-wrap"><div class="model-none">이 회차 모범답안은 채팅으로 받은 자료에만 있습니다.</div>' + slot + "</div>";
      }
      const id = 'mb-' + esc(round.id).replace(/[^a-zA-Z0-9]/g, '') + '-' + esc(item.id);
      return '<div class="model-wrap">' +
        penaltyBlock(round, item) +''')

# ── 3) 카드에 페이스메이커 삽입 (guide 뒤) ─────────────────────
rep('''          guide +
          modelToggle(round, item) +''',
    '''          guide +
          paceBlock(item) +
          modelToggle(round, item) +''')

# ── 4) 감점 체크·페이스 타이머 동작 ────────────────────────────
rep('''    function render() {
      const round = currentRound();''',
    '''    /* 감점 포인트 체크 저장 */
    document.addEventListener("change", function (ev) {
      const box = ev.target;
      if (!box || !box.hasAttribute || !box.hasAttribute("data-penalty-box")) return;
      const host = box.closest("[data-penalty]");
      if (!host) return;
      const key = host.getAttribute("data-penalty");
      let saved = {};
      try { saved = JSON.parse(localStorage.getItem('fx5_penalty_v1') || '{}'); } catch (e) { saved = {}; }
      saved[key] = saved[key] || {};
      saved[key][box.getAttribute("data-penalty-box")] = !!box.checked;
      try { localStorage.setItem('fx5_penalty_v1', JSON.stringify(saved)); } catch (e) {}
      const li = box.closest("li");
      if (li) li.classList.toggle("done", !!box.checked);
      const cnt = host.querySelector("[data-penalty-cnt]");
      const boxes = host.querySelectorAll("[data-penalty-box]");
      let n = 0;
      boxes.forEach(b => { if (b.checked) n++; });
      if (cnt) cnt.textContent = n + "/" + boxes.length;
    });

    /* 페이스메이커 타이머 — 한 번에 하나만 돈다 */
    let paceTimer = 0, paceHost = null, paceT0 = 0, paceSec = 0;
    function paceRender() {
      if (!paceHost) return;
      const total = Number(paceHost.getAttribute("data-total")) || 25;
      const clock = paceHost.querySelector("[data-pace-clock]");
      const mm = Math.floor(paceSec / 60), ss = paceSec % 60;
      const label = mm + ":" + String(ss).padStart(2, "0") + " / " + total + ":00";
      if (clock) {
        clock.textContent = label;
        clock.classList.toggle("over", paceSec > total * 60);
      }
      let now = null;
      paceHost.querySelectorAll("[data-pace-row]").forEach(li => {
        const from = Number(li.getAttribute("data-from")) * 60;
        const to = Number(li.getAttribute("data-to")) * 60;
        li.classList.toggle("is-past", paceSec >= to);
        li.classList.toggle("is-now", paceSec >= from && paceSec < to);
        if (paceSec >= from && paceSec < to) now = li;
      });
      const n = paceHost.querySelector("[data-pace-now]");
      if (n) n.textContent = now ? "지금 구간 — " + now.querySelector("b").textContent : "시간 초과 — 남은 항목을 정리하세요";
    }
    document.addEventListener("click", function (ev) {
      const t = ev.target;
      if (!t || !t.closest) return;
      const host = t.closest("[data-pace]");
      if (!host) return;
      if (t.hasAttribute("data-pace-start")) {
        if (paceHost && paceHost !== host) { clearInterval(paceTimer); const b = paceHost.querySelector("[data-pace-start]"); if (b) b.textContent = "▶ 시작"; }
        paceHost = host;
        if (paceTimer) { clearInterval(paceTimer); paceTimer = 0; t.textContent = "▶ 이어서"; return; }
        paceT0 = Date.now() - paceSec * 1000;
        paceTimer = setInterval(() => {
          paceSec = Math.floor((Date.now() - paceT0) / 1000);
          paceRender();
        }, 500);
        t.textContent = "⏸ 멈춤";
      } else if (t.hasAttribute("data-pace-reset")) {
        clearInterval(paceTimer); paceTimer = 0; paceSec = 0;
        const b = host.querySelector("[data-pace-start]");
        if (b) b.textContent = "▶ 시작";
        paceHost = host;
        paceRender();
      }
    });

    function render() {
      const round = currentRound();''')

# ── 5) 검색 (render 뒤 카드에 적용) ───────────────────────────
rep('''      const items = round.items || [];''',
    '''      const items = round.items || [];
      /* 🔍 검색어는 회차를 바꿔도 유지한다 */
      setTimeout(applyEsSearch, 0);''')

rep('''    function itemHtml(round, item) {''',
    '''    function applyEsSearch() {
      const input = document.getElementById("esSearchQ");
      if (!input) return;
      const q = String(input.value || "").trim().toLowerCase().replace(/[\\s·,]/g, "");
      const cards = Array.from(document.querySelectorAll("#essayWrap .essay-card"));
      let shown = 0;
      cards.forEach(c => {
        const hit = !q || String(c.textContent || "").toLowerCase().replace(/[\\s·,]/g, "").indexOf(q) > -1;
        c.hidden = !hit;
        if (hit) shown++;
      });
      const cnt = document.getElementById("esSearchCount");
      if (cnt) cnt.innerHTML = q ? "<b>" + shown + "</b>/" + cards.length + "문항" : cards.length + "문항";
      const none = document.getElementById("esSearchNone");
      if (none) none.classList.toggle("on", !!q && shown === 0);
      const box = document.querySelector("#esSearch .fx5-search-box");
      if (box) box.classList.toggle("has-q", !!q);
    }
    document.addEventListener("input", function (ev) {
      if (ev.target && ev.target.id === "esSearchQ") applyEsSearch();
    });
    document.addEventListener("click", function (ev) {
      if (ev.target && ev.target.closest && ev.target.closest("#esSearch .fx5-search-clear")) {
        const q = document.getElementById("esSearchQ");
        if (q) { q.value = ""; applyEsSearch(); q.focus(); }
      }
    });

    function itemHtml(round, item) {''')

P.write_text(src, encoding="utf-8")
print("essay.html patched")
