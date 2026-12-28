/* ============================================================
   fx5-radio.js — 소방기술사 라디오 플레이어 (2026-12-09 5차 대개편)
   ------------------------------------------------------------
   5번  배속 1.0x → 1.25x → 1.5x · [🔁 이 마당 반복]
   17번 스크롤 미니 플레이어 · ↺15초/↻15초 · 현재 마당 강조·청취 완료 체크
   24번 ⭐ 구간 북마크(초 단위) · 수면 타이머(10/20분·이번 편 끝)
        · MediaSession(잠금화면·이어폰 이전/다음 = 마당 이동, ±15초)
        · 접이식 수치 비교 미니표(data/radio-mini.json)
   13번 회차·마당 키워드 검색

   · 회차(편)는 radio.html 의 <section class="ep" data-ep="YYYY-MM-DD"> 하나.
   · 마당(구간)은 그 안의 <div class="part"> 이고, 시작 초는 .ep-jump[data-seek].
   · 저장은 이 기기 localStorage 만 쓴다(서버 없음).
   ============================================================ */
(function () {
  "use strict";
  if (!document.querySelector("section.ep")) return;

  var SPEED_KEY = "fx5_radio_speed";
  var HEARD_KEY = "fx5_radio_heard_v1";
  var BM_KEY = "fx5_radio_bm_v1";
  /* 갱이 대본과 함께 올리는 회차 메타(5차 확정 규격)
     · data/radio/radio-YYYY-MM-DD.meta.json  (권장 · 같은 이름으로 공개 사본)
     · 없으면 data/radio-mini.json 의 같은 날짜 키로 대신한다(옛 회차 호환) */
  var META_DIR = "data/radio/";
  var MINI_URL = "data/radio-mini.json?v=1";

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function mmss(t) {
    t = Math.max(0, Math.floor(Number(t) || 0));
    var h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), s = t % 60;
    return (h ? h + ":" + pad(m) : m + ":" + pad(s));
  }
  function store(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function load(k, d) {
    try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; }
  }
  function dateOf(sec) { return sec.getAttribute("data-ep") || ""; }
  function titleOf(sec) {
    var t = $(".player-title", sec) || $("h1", sec);
    return t ? String(t.textContent || "").replace(/\s+/g, " ").trim() : dateOf(sec);
  }

  /* ── 마당 목록 ───────────────────────────────────────── */
  function partsOf(sec) {
    var out = [];
    $$(".part", sec).forEach(function (p, i) {
      var jump = $(".ep-jump[data-seek]", p);
      var start = jump ? parseFloat(jump.getAttribute("data-seek")) : null;
      var titleEl = $(".part-title", p) || $(".part-head", p);
      out.push({
        i: i,
        el: p,
        start: isFinite(start) ? start : null,
        title: titleEl ? String(titleEl.textContent || "").replace(/\s+/g, " ").trim() : "마당 " + (i + 1)
      });
    });
    out.forEach(function (p, i) {
      p.end = (i + 1 < out.length && out[i + 1].start != null) ? out[i + 1].start : null;
    });
    return out;
  }

  /* ── 청취 완료 ───────────────────────────────────────── */
  function heardAll() { var o = load(HEARD_KEY, {}); return o && typeof o === "object" ? o : {}; }
  function heardOf(d) { var a = heardAll(); return Array.isArray(a[d]) ? a[d].slice() : []; }
  function markHeard(d, i) {
    var a = heardAll();
    var list = Array.isArray(a[d]) ? a[d] : [];
    if (list.indexOf(i) < 0) { list.push(i); a[d] = list; store(HEARD_KEY, a); }
    return a[d];
  }

  /* ── 북마크 ─────────────────────────────────────────── */
  function bmAll() { var o = load(BM_KEY, {}); return o && typeof o === "object" ? o : {}; }
  function bmOf(d) { var a = bmAll(); return Array.isArray(a[d]) ? a[d].slice() : []; }
  function bmSave(d, list) { var a = bmAll(); a[d] = list; store(BM_KEY, a); }

  /* ── 미니표 데이터 ───────────────────────────────────── */
  var miniData = null, miniLoading = false;
  function loadMini() {
    if (miniData || miniLoading || typeof fetch !== "function") return Promise.resolve(miniData);
    miniLoading = true;
    return fetch(MINI_URL, { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { miniData = d || {}; return miniData; })
      .catch(function () { miniData = {}; return miniData; });
  }
  /* 회차 메타 — numbers(수치 미니표) · recall(60초 구술 인출) · trap */
  var metaCache = {};
  var metaIndex = null;   // data/radio/index.json — 메타가 있는 날짜 목록
  function loadMetaIndex() {
    if (metaIndex || typeof fetch !== "function") return Promise.resolve(metaIndex || []);
    return fetch(META_DIR + "index.json?v=1", { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { metaIndex = (d && Array.isArray(d.episodes)) ? d.episodes : []; return metaIndex; })
      .catch(function () { metaIndex = []; return metaIndex; });
  }
  function loadMeta(date) {
    if (metaCache[date]) return Promise.resolve(metaCache[date]);
    if (typeof fetch !== "function") return Promise.resolve(null);
    return loadMetaIndex().then(function (list) {
      if (list.indexOf(date) < 0) return null;
      return fetch(META_DIR + "radio-" + date + ".meta.json?v=1", { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d) metaCache[date] = d; return d; })
        .catch(function () { return null; });
    });
  }

  var SPEEDS = [1, 1.25, 1.5];
  var players = [];

  function build(sec) {
    var audio = $("audio", sec);
    if (!audio) return null;
    var wrap = $(".audio-wrap", sec);
    if (!wrap) return null;
    var date = dateOf(sec);
    var parts = partsOf(sec);

    /* 도구 줄 */
    var bar = document.createElement("div");
    bar.className = "fx5-rp";
    bar.setAttribute("data-rp", date);
    bar.innerHTML =
      '<button type="button" class="fx5-rp-btn" data-rp-play aria-label="재생·일시정지">▶ 재생</button>' +
      '<button type="button" class="fx5-rp-btn" data-rp-skip="-15" title="15초 뒤로">↺15초</button>' +
      '<button type="button" class="fx5-rp-btn" data-rp-skip="15" title="15초 앞으로">↻15초</button>' +
      '<button type="button" class="fx5-rp-btn" data-rp-repeat aria-pressed="false" title="지금 듣는 마당을 끝까지 반복">🔁 이 마당 반복</button>' +
      '<select class="fx5-rp-sel" data-rp-speed aria-label="재생 배속">' +
        SPEEDS.map(function (s) { return '<option value="' + s + '">' + (s === 1 ? "1.0x" : s + "x") + "</option>"; }).join("") +
      "</select>" +
      '<select class="fx5-rp-sel" data-rp-sleep aria-label="수면 타이머">' +
        '<option value="0">😴 타이머 끔</option>' +
        '<option value="10">😴 10분 뒤 정지</option>' +
        '<option value="20">😴 20분 뒤 정지</option>' +
        '<option value="end">😴 이번 편 끝에 정지</option>' +
      "</select>" +
      '<button type="button" class="fx5-rp-btn" data-rp-bm title="지금 듣는 지점을 북마크">⭐ 구간 저장</button>' +
      '<button type="button" class="fx5-rp-btn" data-rp-ms title="알림바·이어폰의 이전/다음 버튼이 할 일">📱 알림바: ↺15초</button>' +
      '<span class="fx5-rp-time" data-rp-time>0:00</span>';
    wrap.parentNode.insertBefore(bar, wrap.nextSibling);

    var bmList = document.createElement("div");
    bmList.className = "fx5-bm-list";
    bmList.setAttribute("data-rp-bmlist", date);
    bar.parentNode.insertBefore(bmList, bar.nextSibling);

    var miniBox = document.createElement("details");
    miniBox.className = "fx-radio-mini";
    miniBox.setAttribute("data-radio-mini", date);
    miniBox.hidden = true;
    bar.parentNode.insertBefore(miniBox, bmList.nextSibling);

    var el = {
      sec: sec, audio: audio, date: date, parts: parts,
      play: $("[data-rp-play]", bar), repeat: $("[data-rp-repeat]", bar),
      speed: $("[data-rp-speed]", bar), sleep: $("[data-rp-sleep]", bar),
      bm: $("[data-rp-bm]", bar), time: $("[data-rp-time]", bar),
      bmList: bmList, miniBox: miniBox,
      repeatOn: false, timer: 0, timerMode: "0", card: wrap.closest(".player-card") || wrap
    };
    players.push(el);
    el.repeat.disabled=!parts.length;

    /* 배속 */
    var sp = Number(load(SPEED_KEY, 1));
    if (SPEEDS.indexOf(sp) < 0) sp = 1;
    el.speed.value = String(sp);
    audio.playbackRate = sp;
    el.speed.addEventListener("change", function () {
      var v = Number(this.value) || 1;
      audio.playbackRate = v;
      store(SPEED_KEY, v);
    });

    /* 재생 */
    el.play.addEventListener("click", function () {
      if (audio.paused) {
        if(window.FXRadioStartAudio) window.FXRadioStartAudio(audio,function(){var msg=sec.querySelector(".ep-play-status");if(msg)msg.textContent="재생 실패. 다시 누르거나 MP3 바로 듣기를 이용해 주세요.";});
        else { if(audio.error)audio.load(); var p = Promise.resolve(audio.play()); if (p && p.catch) p.catch(function () {}); }
      } else audio.pause();
    });

    /* 알림바 버튼 모드 (15초 ↔ 마당) */
    var msBtn = $("[data-rp-ms]", bar);
    if (msBtn) msBtn.addEventListener("click", function () {
      setMsMode(msMode() === "part" ? "seek" : "part");
    });
    paintMsBtn();

    /* ±15초 */
    $$("[data-rp-skip]", bar).forEach(function (b) {
      b.addEventListener("click", function () {
        var d = parseInt(b.getAttribute("data-rp-skip"), 10) || 0;
        var end = audio.duration || 1e9;
        audio.currentTime = Math.max(0, Math.min(end - 0.2, (audio.currentTime || 0) + d));
      });
    });

    /* 마당 반복 */
    el.repeat.addEventListener("click", function () {
      el.repeatOn = !el.repeatOn;
      el.repeatPart=el.repeatOn?currentPart(el):null;
      el.repeat.classList.toggle("on", el.repeatOn);
      el.repeat.setAttribute("aria-pressed", el.repeatOn ? "true" : "false");
    });

    /* 수면 타이머 */
    el.sleep.addEventListener("change", function () {
      el.timerMode = this.value;
      clearTimeout(el.timer);
      if (el.timerMode === "0") { releaseEndLock(el); return; }
      if (el.timerMode === "end") {
        /* 「이번 편 끝에 정지」는 ended 이벤트를 기다린다.
           그런데 fx.js 의 기본 반복(audio.loop=true)이 켜져 있으면 ended 가
           영영 오지 않아 잠든 뒤에도 21분짜리가 계속 돈다.
           타이머가 끝을 기다리는 동안만 반복을 풀어 둔다(2026-12-10). */
        lockEnd(el);
        return;
      }
      el.timer = setTimeout(function () {
        try { audio.pause(); } catch (e) {}
        el.sleep.value = "0";
        el.timerMode = "0";
        releaseEndLock(el);
      }, Number(el.timerMode) * 60000);
    });

    /* 북마크 */
    el.bm.addEventListener("click", function () {
      var t = Math.floor(audio.currentTime || 0);
      var label = currentPart(el) ? currentPart(el).title : "지점";
      var list = bmOf(date);
      list.push({ t: t, label: String(label).slice(0, 60) });
      list.sort(function (a, b) { return a.t - b.t; });
      bmSave(date, list);
      paintBm(el);
    });

    paintBm(el);

    /* 진행 */
    audio.addEventListener("play", function () {
      el.play.textContent = "⏸ 정지";
      el.play.classList.add("on");
      setSession(el);
      paintMini();
    });
    audio.addEventListener("pause", function () {
      el.play.textContent = "▶ 재생";
      el.play.classList.remove("on");
      paintMini();
    });
    audio.addEventListener("ended", function () {
      if (el.timerMode === "end") { el.sleep.value = "0"; el.timerMode = "0"; releaseEndLock(el); }
      el.play.textContent = "▶ 재생";
      el.play.classList.remove("on");
      paintMini();
    });
    audio.addEventListener("timeupdate", function () {
      el.time.textContent = mmss(audio.currentTime) + " / " + (isFinite(audio.duration) ? mmss(audio.duration) : "--:--");
      /* 마지막 조작 오디오는 지금 보이는 회차나 실제로 재생 중인 것만 —
         숨은 회차의 위치 복원이 미니 플레이어를 훔쳐 가지 않게 한다 */
      if (!audio.paused || !el.sec.hasAttribute("hidden")) lastAudio = audio;
      /* 타이머가 「이번 편 끝」인데 반복이 아직 켜져 있어도(다른 기기 설정·
         fx.js 재적용 등) 끝자락에서 반드시 멈춘다 — ended 에만 기대지 않는다. */
      if (el.timerMode === "end" && isFinite(audio.duration) && audio.duration > 2 &&
          audio.duration - audio.currentTime < 1.2) {
        try { audio.pause(); } catch (e) {}
        el.sleep.value = "0";
        el.timerMode = "0";
        releaseEndLock(el);
        paintMini();
        return;
      }
      if (window.FXMedia) window.FXMedia.tick();   // 알림바 진행바도 함께 움직인다
      var bounded=el.repeatOn&&el.repeatPart;
      if(bounded){var edge=bounded.end==null?audio.duration:bounded.end;
        if(Number.isFinite(edge)&&audio.currentTime>=edge-0.10){audio.currentTime=bounded.start||0;}
      }
      var cur = currentPart(el);
      if (cur) {
        el.parts.forEach(function (p) { p.el.classList.toggle("is-now", p === cur); });
        /* 지난 마당은 들은 것으로 남긴다 */
        var upto = cur.i;
        if (cur.end != null && audio.currentTime >= cur.end) upto = cur.i + 1;
        for (var i = 0; i < upto; i++) {
          if (!cur.el.parentNode) break;
          if (!el.parts[i].el.classList.contains("is-heard")) {
            markHeard(date, el.parts[i].i);
            el.parts[i].el.classList.add("is-heard");
            stampPart(el.parts[i].el);
          }
        }
        
      }
      paintMini();
      setSession(el);
    });
    audio.addEventListener("loadedmetadata", function () {
      el.time.textContent = mmss(audio.currentTime) + " / " + mmss(audio.duration);
    });

    /* 이미 들은 마당 표시 */
    var hd = heardOf(date);
    el.parts.forEach(function (p) {
      if (hd.indexOf(p.i) > -1) { p.el.classList.add("is-heard"); stampPart(p.el); }
    });

    /* 미니표 · 구술 인출 (회차 메타 우선) */
    loadMeta(date).then(function (meta) {
      if(!el.parts.length&&meta){
        var rows=Array.isArray(meta.jumps)?meta.jumps:(Array.isArray(meta.chapters)?meta.chapters:[]);
        rows=rows.map(function(x){return {start:Number(x.start??x.time),label:String(x.label||"")};}).filter(function(x){return Number.isFinite(x.start)&&x.start>=0&&x.label;}).sort(function(a,b){return a.start-b.start;});
        if(rows.length){
          var list=document.createElement("div");list.className="fx5-rp chapter-list";list.setAttribute("aria-label","라디오 마당");
          rows.forEach(function(x,i){var p=document.createElement("div");p.className="part";
            var h=document.createElement("div");h.className="part-head";
            var b=document.createElement("button");b.type="button";b.className="fx5-rp-btn ep-jump";b.dataset.seek=String(x.start);b.textContent=mmss(x.start)+" · "+x.label;
            b.addEventListener("click",function(e){e.stopPropagation();audio.currentTime=x.start;if(el.repeatOn)el.repeatPart=el.parts[i];Promise.resolve(audio.play()).catch(function(){});});
            h.appendChild(b);p.appendChild(h);list.appendChild(p);
          });
          bar.parentNode.insertBefore(list,bar.nextSibling);el.parts=partsOf(sec);el.repeat.disabled=false;
          heardOf(date).forEach(function(i){if(el.parts[i]){el.parts[i].el.classList.add("is-heard");stampPart(el.parts[i].el);}});
        }
      }
      if (meta && Array.isArray(meta.numbers) && meta.numbers.length) {
        paintMiniTable(el, meta.numbers.map(function (r) {
          return {
            item: r.item,
            value: (r.value == null ? "" : r.value) + (r.unit ? " " + r.unit : ""),
            pair: r.scope || "",
            note: r.why || ""
          };
        }), meta);
        return;
      }
      return loadMini().then(function (d) {
        var rows = d && d.rounds ? d.rounds[date] : null;
        if (rows && rows.length) paintMiniTable(el, rows, null);
      });
    });

    return el;
  }

  function paintMiniTable(el, rows, meta) {
    var hasRecall = meta && Array.isArray(meta.recall) && meta.recall.length;
    el.miniBox.innerHTML =
      "<summary>📊 접이식 수치 비교 미니표 <span class=\"fx-radio-mini-n\">" + rows.length + "행</span></summary>" +
      '<table class="fx-radio-mini-tbl"><thead><tr><th>항목</th><th>값</th><th>적용·예외 / 왜</th></tr></thead><tbody>' +
      rows.map(function (r) {
        return "<tr><td>" + esc(r.item || "") + "</td><td><b>" + esc(r.value || "") + "</b></td><td>" +
          (r.pair ? "<em>" + esc(r.pair) + "</em>" : "") +
          (r.note ? (r.pair ? " · " : "") + esc(r.note) : "") + "</td></tr>";
      }).join("") +
      "</tbody></table>" +
      (hasRecall
        ? '<div class="fx-radio-recall"><b>🎙 60초 구술 인출</b><ol>' + meta.recall.map(function (q) {
            return '<li><details><summary>' + esc(q.q || "") + "</summary><p>" + esc(q.a || "") + "</p></details></li>";
          }).join("") + "</ol>" + (meta.trap ? '<p class="fx-radio-trap">⚠️ 오늘의 함정 — ' + esc(meta.trap) + "</p>" : "") + "</div>"
        : "");
    el.miniBox.hidden = false;
  }

  function stampPart(p) {
    var head = $(".part-head", p);
    if (!head || $(".fx5-part-chk", head)) return;
    var s = document.createElement("span");
    s.className = "fx5-part-chk";
    s.textContent = "✓ 들음";
    head.appendChild(s);
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function currentPart(el) {
    var t = el.audio.currentTime || 0;
    var cur = null;
    for (var i = 0; i < el.parts.length; i++) {
      var p = el.parts[i];
      if (p.start == null) continue;
      if (t >= p.start - 0.2) cur = p;
    }
    return cur || el.parts[0] || null;
  }

  function paintBm(el) {
    var list = bmOf(el.date);
    if (!list.length) {
      el.bmList.innerHTML = "";
      el.bmList.hidden = true;
      return;
    }
    el.bmList.hidden = false;
    el.bmList.innerHTML = list.map(function (b, i) {
      return '<div class="fx5-bm"><button type="button" data-rp-goto="' + b.t + '" title="이 지점부터 다시 듣기">▶</button>' +
        "<time>" + mmss(b.t) + "</time><span>" + esc(b.label || "") + "</span>" +
        '<button type="button" data-rp-bmdel="' + i + '" aria-label="북마크 빼기">✕</button></div>';
    }).join("");
  }

  /* 북마크·이동 클릭은 문서 하나로 받는다 */
  document.addEventListener("click", function (ev) {
    var t = ev.target;
    var box = t.closest ? t.closest(".fx5-bm") : null;
    if (!box) return;
    var host = t.closest("[data-rp], [data-rp-bmlist]");
    var date = host ? (host.getAttribute("data-rp") || host.getAttribute("data-rp-bmlist")) : "";
    var el = players.filter(function (p) { return p.date === date; })[0];
    if (!el) return;
    if (t.hasAttribute("data-rp-goto")) {
      ev.preventDefault();
      el.audio.currentTime = Number(t.getAttribute("data-rp-goto")) || 0;
      var pp = el.audio.play();
      if (pp && pp.catch) pp.catch(function () {});
    } else if (t.hasAttribute("data-rp-bmdel")) {
      ev.preventDefault();
      var i = Number(t.getAttribute("data-rp-bmdel")) || 0;
      var list = bmOf(el.date);
      list.splice(i, 1);
      bmSave(el.date, list);
      paintBm(el);
    }
  });

  /* ── MediaSession — 잠금화면·이어폰 (2026-12-10 재작성) ─────────
     재생/정지·이동은 fx.js 의 공용 컨트롤러(window.FXMedia) 하나만 맡는다.
     여기서는 ‘이전/다음 마당’만 얹고, 진행 상태는 그 컨트롤러에 알려 준다.
     (예전에는 이 파일과 fx.js 가 각각 핸들러를 등록해 서로 덮어썼고,
      알림바 버튼이 아무 일도 하지 않는 원인이었다.)                     */
  function api() {
    var m = window.FXMedia;
    return (m && typeof m.play === "function") ? m : null;
  }
  var lastAudio = null;      // 마지막으로 재생·조작한 회차 (알림바·미니 플레이어가 함께 본다)
  /* 수면 타이머「이번 편 끝」동안 반복을 잠시 풀어 둔다.
     fx.js 가 기억하는 반복 설정(localStorage fx_radio_loop)은 건드리지 않고
     audio.loop 만 잠깐 내렸다가 되살린다. */
  function lockEnd(el) {
    el.loopSaved = !!el.audio.loop;
    el.audio.loop = false;
  }
  function releaseEndLock(el) {
    if (el.loopSaved == null) return;
    var want;
    try { want = localStorage.getItem("fx_radio_loop") !== "off"; } catch (e) { want = el.loopSaved; }
    el.audio.loop = want;
    el.loopSaved = null;
  }

  function setSession(el) {
    if (!el) return;
    if (!el.audio.paused || !el.sec.hasAttribute("hidden")) lastAudio = el.audio;
    var m = api();
    if (m && m.sync) m.sync(el);
  }
  /* ── 알림바(미디어 세션) 버튼 — 2026-12-12
     윤인수 님: "안드로이드 알림창·차량 블루투스에 15초 앞/뒤 버튼이 없고 |< |> >| 만 있다".
     원인: 여기서 previoustrack·nexttrack(마당 이동)을 등록해 두었더니, 크롬 안드로이드는
     알림바를 접었을 때 '트랙 버튼(⏮ ⏭)'을 골라 보여 주고 seek(15초) 버튼은 접어 버린다.
     고침(12-12): 기본값은 '15초' — 트랙 버튼을 비워 seekbackward/seekforward(±15초)가
     알림바·블루투스에 그대로 뜨게 한다.  마당 이동이 필요한 기기에서는 알림바 버튼을
     '마당' 모드로 바꿀 수 있다(라디오 화면의 [📱 알림바] 버튼, 설정은 localStorage).
     보충(12-14): 비워 두면 삼성 One UI 알림바에는 버튼이 하나(재생/정지)만 남았다.
     그래서 15초 모드에서도 ⏮ ⏭ 에 -15초/+15초를 연결한다 — 알림바에 화살표가 서고,
     누르면 15초씩 옮긴다. */
  var MS_KEY = "fx5_radio_ms_mode";          /* "seek"(기본) | "part" */
  function msMode() { var v = load(MS_KEY, "seek"); return v === "part" ? "part" : "seek"; }
  function applySession(mode) {
    if(window.FXMediaRouter){window.FXRadioMediaStep=function(d){if(msMode()==="part")movePart(d);else{var apiM=api();if(apiM&&apiM.seekBy)apiM.seekBy(d*15);else moveBy(d*15);}};return;}
    if (!("mediaSession" in navigator)) return;
    var ms = navigator.mediaSession;
    function act(name, fn) { try { ms.setActionHandler(name, fn); } catch (e) {} }
    var m = api();
    if (mode === "part" && players.length) {
      act("previoustrack", function () { movePart(-1); });
      act("nexttrack", function () { movePart(1); });
      return;
    }
    /* seek 모드: 알림바의 ⏮ ⏭ 버튼에도 15초 이동을 잡아 둔다.
       2026-12-14 — 윤인수 님 "팝업인지 저 화면에는 15초 전 이런 버튼 만들수 없는지"
       (삼성 One UI 알림바에 재생/일시정지 하나만 떠 있었다).
       이전에는 트랙 버튼을 **비워** 두었는데, 비우면 브라우저가 ⏮ ⏭ 자체를
       그리지 않아 15초 버튼이 사라졌다. 이제 두 버튼에 -15초/+15초를 그대로 연결한다
       — 알림바·이어폰·차량의 ⏮ ⏭ 이 곡을 바꾸지 않고 15초씩 옮긴다.
       (아이콘 모양은 안드로이드 시스템 것이라 15 숫자 대신 화살표로 보인다) */
    var seekBy15 = function (dir) {
      var o = 15;
      if (m && m.seekBy) m.seekBy(dir * o); else moveBy(dir * o);
    };
    act("previoustrack", function () { seekBy15(-1); });
    act("nexttrack", function () { seekBy15(1); });
    act("seekbackward", function (d) {
      var o = (d && d.seekOffset) || 15;
      if (m && m.seekBy) m.seekBy(-o); else moveBy(-o);
    });
    act("seekforward", function (d) {
      var o = (d && d.seekOffset) || 15;
      if (m && m.seekBy) m.seekBy(o); else moveBy(o);
    });
  }
  function bindSession() { applySession(msMode()); }
  function moveBy(d) {
    var a = activeAudio();
    if (!a) return;
    var end = a.duration || 1e9;
    a.currentTime = Math.max(0, Math.min(end - 0.2, (a.currentTime || 0) + d));
  }
  function setMsMode(mode) {
    store(MS_KEY, mode === "part" ? "part" : "seek");
    applySession(msMode());
    paintMsBtn();
  }
  function paintMsBtn() {
    var b = document.querySelector("[data-rp-ms]");
    if (!b) return;
    var part = msMode() === "part";
    b.textContent = part ? "📱 알림바: 마당 ›" : "📱 알림바: ↺15초";
    b.title = part
      ? "알림바·이어폰의 이전/다음 버튼이 마당을 옮깁니다. 눌러서 15초 이동으로 바꿉니다."
      : "알림바·이어폰·차량의 이전/다음 버튼이 15초씩 옮깁니다. 눌러서 마당 이동으로 바꿉니다.";
  }
  function activeAudio() {
    var m = api();
    var it = m && m.target ? m.target() : null;
    if (it && it.audio) return it.audio;
    return lastAudio;
  }
  function movePart(d) {
    var a = activeAudio();
    if (!a) return;
    var el = players.filter(function (p) { return p.audio === a; })[0];
    if (!el) return;
    var cur = currentPart(el);
    var i = cur ? cur.i : 0;
    var next = el.parts[Math.max(0, Math.min(el.parts.length - 1, i + d))];
    if (next && next.start != null) {
      el.audio.currentTime = next.start;
      if(el.repeatOn)el.repeatPart=next;
      var m = api();
      if (m) m.play();
      else { var p = el.audio.play(); if (p && p.catch) p.catch(function () {}); }
    }
  }

  /* ── 스크롤 미니 플레이어 ───────────────────────────────── */
  var mini = null;
  function miniEl() {
    if (mini) return mini;
    mini = document.createElement("div");
    mini.className = "fx5-rp-mini";
    mini.setAttribute("role", "region");
    mini.setAttribute("aria-label", "라디오 미니 플레이어");
    mini.innerHTML =
      '<button type="button" data-mini-skip="-15" aria-label="15초 뒤로">↺</button>' +
      '<button type="button" class="play" data-mini-play aria-label="재생·일시정지">▶</button>' +
      '<button type="button" data-mini-skip="15" aria-label="15초 앞으로">↻</button>' +
      '<span class="fx5-rp-mini-t"><b data-mini-title>—</b><span data-mini-sub>—</span></span>' +
      '<button type="button" class="wide" data-mini-time>0:00</button>';
    document.body.appendChild(mini);
    mini.addEventListener("click", function (ev) {
      var t = ev.target.closest ? ev.target.closest("button") : null;
      if (!t) return;
      var el = activePlayer();
      if (!el) return;
      var m = api();
      if (t.hasAttribute("data-mini-play")) {
        /* 재생·정지도 공용 컨트롤러 하나로 — 알림바 버튼과 같은 길을 쓴다 */
        if (m) m.toggle();
        else if (el.audio.paused) { var p = el.audio.play(); if (p && p.catch) p.catch(function () {}); }
        else el.audio.pause();
        paintMini();
      } else if (t.hasAttribute("data-mini-skip")) {
        var d = parseInt(t.getAttribute("data-mini-skip"), 10) || 0;
        if (m) m.seekBy(d);
        else el.audio.currentTime = Math.max(0, Math.min((el.audio.duration || 1e9) - 0.2, el.audio.currentTime + d));
        paintMini();
      } else if (t.hasAttribute("data-mini-time")) {
        el.card.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
    return mini;
  }
  function activePlayer() {
    var vis = players.filter(function (p) { return !p.sec.hasAttribute("hidden"); });
    /* 지금 보이는 회차의 재생을 먼저 본다 — 숨은 회차가 재생 중이어도
       미니 플레이어는 화면의 편을 잡는다 */
    var playing = vis.filter(function (p) { return !p.audio.paused; })[0] ||
                  players.filter(function (p) { return !p.audio.paused; })[0];
    if (playing) return playing;
    if (lastAudio) {
      var s = vis.filter(function (p) { return p.audio === lastAudio; })[0];
      if (s) return s;
    }
    return vis[0] || players[0] || null;
  }
  function paintMini() {
    var el = activePlayer();
    var m = miniEl();
    var show = false;
    if (el) {
      var rect = el.card.getBoundingClientRect();
      var out = rect.bottom < 10;
      var anyPlaying = players.some(function (p) { return !p.audio.paused; });
      show = out && (anyPlaying || el.audio.currentTime > 0);
    }
    if (!show) {
      m.classList.remove("on");
      document.body.classList.remove("fx-mini-on");   // ↑/↓ 버튼이 내려온다
      document.body.style.removeProperty("--fx-mini-h");
      return;
    }
    m.classList.add("on");
    document.body.classList.add("fx-mini-on");         // ↑/↓ 버튼을 미니 플레이어 위로 올린다
    if (!el) return;
    var b = $("[data-mini-title]", m), s = $("[data-mini-sub]", m), tm = $("[data-mini-time]", m), pb = $("[data-mini-play]", m);
    if (b) b.textContent = titleOf(el.sec);
    var cur = currentPart(el);
    if (s) s.textContent = el.audio.paused ? "일시정지 · " + (cur ? cur.title : "") : (cur ? "▶ " + cur.title : "재생 중");
    if (tm) tm.textContent = mmss(el.audio.currentTime);
    if (pb) pb.textContent = el.audio.paused ? "▶" : "⏸";
    /* 글자를 다 채운 뒤에 높이를 재서 알려 준다 — ↑/↓ 가 이 높이만큼 위로 올라간다 */
    document.body.style.setProperty("--fx-mini-h", Math.ceil(m.getBoundingClientRect().height || 64) + "px");
  }
  var ticking = false;
  window.addEventListener("scroll", function () {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () { ticking = false; paintMini(); });
  }, { passive: true });

  /* ── 검색 (13번) ─────────────────────────────────────── */
  function initSearch() {
    var input = document.getElementById("rdSearchQ");
    if (!input) return;
    var count = document.getElementById("rdSearchCount");
    var none = document.getElementById("rdSearchNone");
    var box = input.closest(".fx5-search-box");

    function norm(s) { return String(s == null ? "" : s).toLowerCase().replace(/[\s·,]/g, ""); }

    function run() {
      var q = String(input.value || "").trim();
      if (box) box.classList.toggle("has-q", !!q);
      var total = 0, hitEp = null, hitN = 0;
      $$("section.ep").forEach(function (sec) {
        var parts = $$(".part", sec);
        var n = 0;
        parts.forEach(function (p) {
          if (!q) { p.removeAttribute("data-fx5-filtered"); p.hidden = false; return; }
          var hit = norm(p.textContent).indexOf(norm(q)) > -1;
          p.hidden = !hit;
          if (hit) { p.removeAttribute("data-fx5-filtered"); n++; }
        });
        total += parts.length;
        if (q && n > hitN) { hitN = n; hitEp = sec; }
      });
      if (count) count.innerHTML = q ? "<b>" + (hitEp ? hitN : 0) + "</b>개 마당" : total + "개 마당";
      if (none) none.classList.toggle("on", !!q && !hitN);
      if (q && hitEp && hitEp.hasAttribute("hidden")) {
        var tab = document.querySelector('.ep-tab[data-ep="' + hitEp.getAttribute("data-ep") + '"]');
        if (tab) tab.click();
      }
      if (!q) {
        $$("section.ep[hidden] .part").forEach(function (p) { p.hidden = false; });
      }
    }
    input.addEventListener("input", run);
    input.addEventListener("search", run);
    var clr = box ? box.querySelector(".fx5-search-clear") : null;
    if (clr) clr.addEventListener("click", function () { input.value = ""; run(); input.focus(); });
  }

  /* ── 시작 ───────────────────────────────────────────── */
  function boot() {
    $$("section.ep").forEach(build);
    bindSession();
    initSearch();
    paintMini();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
