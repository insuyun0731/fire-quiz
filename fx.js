/* ============================================================
   fx.js — 공통 UI 스크립트 (다크 모드 · 진행 링 · 문항 수 표기
           · ⏱️ 공부시간 플로팅 버튼 · 🎧 라디오 이어듣기/반복 재생)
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
      btns[i].textContent = dark ? "☀️" : "🌙";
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

  /* 진행 텍스트("3 / 30", "작성 완료 1 / 3")를 읽어 링·타일에 반영 */
  function syncProgress() {
    var txt = document.getElementById("progressText");
    if (!txt) return;
    var m = String(txt.textContent || "").match(/(\d+)\s*\/\s*(\d+)/);
    if (!m) return;
    var done = Number(m[1]) || 0;
    var total = Number(m[2]) || 0;
    var pct = total ? (done / total) * 100 : 0;
    setRing(pct, "진행");
    setTile("[data-tile-total]", String(total));
    setTile("[data-tile-done]", String(done));
  }

  function watchProgress() {
    var txt = document.getElementById("progressText");
    if (!txt) return;
    syncProgress();
    if (window.MutationObserver) {
      var mo = new MutationObserver(function () { syncProgress(); });
      mo.observe(txt, { childList: true, characterData: true, subtree: true });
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
      if (mins) next = next.replace(/(\d+)\s*분/g, mins + "분");
      if (next !== html) el.innerHTML = next;
    }
    if (mins) {
      var t = document.title;
      var t2 = t.replace(/\d+\s*문제/g, n + "문제").replace(/\d+\s*분/g, mins + "분");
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

  /* ── ⏱️ 공부시간 플로팅 버튼 (전 페이지 공통) ────────────
     상단 탭바가 화면 밖으로 벗어나면 우측 하단에 나타난다.
     페이지마다 HTML 을 고치지 않아도 되도록 여기서 주입한다.     */
  var STUDY_URL = "https://insuyun0731.github.io/study-tracker/";
  function initStudyFab() {
    if (!document.body || document.querySelector(".fx-study-fab")) return;

    var fab = document.createElement("a");
    fab.className = "fx-study-fab";
    fab.href = STUDY_URL;
    fab.target = "_blank";
    fab.rel = "noopener";
    fab.title = "공부시간 트래커 열기 (새 탭)";
    fab.setAttribute("aria-label", "공부시간 트래커 열기 (새 탭)");

    var ico = document.createElement("span");
    ico.className = "fx-fab-ico";
    ico.setAttribute("aria-hidden", "true");
    ico.textContent = "⏱️";
    var txt = document.createElement("span");
    txt.textContent = "공부시간";
    fab.appendChild(ico);
    fab.appendChild(txt);
    document.body.appendChild(fab);

    // '맨 위로' 단추가 있는 페이지는 그 위에 쌓는다
    if (document.querySelector(".to-top")) document.body.classList.add("fx-has-totop");

    var shown = false;
    var queued = false;

    function pastTopbar() {
      var y = window.pageYOffset || document.documentElement.scrollTop || document.body.scrollTop || 0;
      return y > 120;   // 상단 탭바 근처를 지나 스크롤하면 나타난다
    }

    function paint() {
      queued = false;
      var next = pastTopbar();
      if (next === shown) return;
      shown = next;
      if (next) fab.classList.add("is-on");
      else fab.classList.remove("is-on");
      fab.setAttribute("aria-hidden", next ? "false" : "true");
    }

    function onScroll() {
      if (queued) return;
      queued = true;
      if (window.requestAnimationFrame) window.requestAnimationFrame(paint);
      else window.setTimeout(paint, 60);
    }

    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    paint();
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
    var list = [].slice.call(document.querySelectorAll("audio[src]"));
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

    function saveAll() {
      for (var i = 0; i < items.length; i++) savePos(items[i]);
    }
    window.addEventListener("pagehide", saveAll);
    window.addEventListener("beforeunload", saveAll);
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "hidden") saveAll();
    });
  }

  function boot() {
    initTheme();
    initModelToggle();
    syncCountLabels();
    watchProgress();
    initStudyFab();
    initRadio();
    // 폰트·이미지 로드 후 한 번 더(진행 바 초기값)
    window.setTimeout(function () { syncProgress(); syncCountLabels(); }, 300);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();

  // 페이지 스크립트가 필요하면 직접 호출할 수 있게 노출
  window.fxSetRing = setRing;
  window.fxSyncProgress = syncProgress;
})();
