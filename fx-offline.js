/* ============================================================
   fx-offline.js — Phase 2 · 오프라인 학습 + 충돌방지 동기화
   ------------------------------------------------------------
   · IndexedDB("fq-offline") 스토어
       outbox     : 아직 서버에 못 보낸 쓰기(이벤트) 큐
       snapshots  : 서버에서 받은 사본(이벤트 행·미디어 목록)
       drafts     : 풀이 중인 답안(기기 저장)
       downloads  : 내려받은 항목(라디오·회차·웹툰) 기록
       meta       : 기기 ID·마지막 동기화 등
   · 모든 쓰기는 먼저 outbox 에 적고 화면은 즉시 바뀐다.
     온라인이면 곧바로 flush — client_event_id(UUID) 기준으로
     서버에서 중복을 무시하므로 여러 기기가 동시에 보내도 한 번만 남는다.
   · 서버: Supabase `study_events` 테이블은 만들지 않기로 했으므로(현재도 없음)
     쓰기는 기존 quiz_sync 의 yooninsu1_study_events_v1 행 하나에 병합한다.
     공부시간은 session_id 단위로 한 번만 더한다(양쪽 행 모두 적용표시).
   · 상태 칩: 온라인 · 동기화됨 / 오프라인 · 대기 N건 / 동기화 중
   · 라디오·오늘의 공부·서술형 완료 체크는 기기 간에 맞춰진다.
   · 다운로드 관리(용량·삭제·저장공간)는 window.FQOffline.openDownloads().
   기존 페이지 로직·디자인은 건드리지 않고 덧붙이기만 한다.
   ============================================================ */
(function () {
  "use strict";

  var BUILD = "p2-2026-12-20.sync-status";
  var API = "https://rodxhpayhngqnovhkvdu.supabase.co/rest/v1";
  var ANON = "sb_publishable_p1p98fSWfUK8g2zTP2GXGw_9Q4s6_MK";
  var EV_ROW = "yooninsu1_study_events_v1";     // 이벤트 로그(대체 경로)
  var STUDY_ROW = "yooninsu1_study_tracker_v1"; // 공부시간 원본(트래커와 공유)
  var DB_NAME = "fq-offline";
  var DB_VER = 1;
  var DL_CACHE = "fq-dl";          // 사용자가 고른 다운로드(버전과 무관하게 유지)
  var MAX_EVENTS = 4000;           // 서버에 남기는 최근 이벤트 수
  var MAX_SESSIONS = 1500;         // 적용표시(session_id) 보관 수
  var K_DONE = "hm_done_v1";       // 홈의 라디오·교안 체크(기존 키 그대로)
  var K_STUDY_MARKS = "fire_study_marks_v1";
  var K_ESSAY_MARKS = "fire_essay_marks_v1";
  var K_CHECKS = "fq_checks_v1";   // 기기 체크 원장(ts 포함)
  var K_DEVICE = "fq_device_v1";
  var TZ = 9 * 3600 * 1000;
  var NET_TIMEOUT = 12000;

  /* QA 확인용: ?fqtest=offline 으로 열면 이 페이지에서만 오프라인으로 동작한다
     (통신을 끊지 않고 대기 N건 → 재연결 flush 를 확인할 때 쓴다) */
  var SIM_OFFLINE = /[?&]fqtest=offline\b/.test(location.search);
  function netOn() { return SIM_OFFLINE ? false : navigator.onLine !== false; }

  // Display-only memory for navigation in this browser tab. Never stores study data.
  var STATUS_KEY = "fq_header_confirmed_at_v1";
  var STATUS_TTL = 90000;
  var confirmedAt = 0, countKnown = false, pullError = "", nativeChip = null;
  var st = {
    online: netOn(),
    pending: 0,
    syncing: false,
    ready: false,
    lastFlush: 0,
    error: "",
    table: "quiz_sync", // 저장 위치 — study_events 테이블은 두지 않는다(2026-12-16)
    persist: null
  };
  var dbPromise = null;
  var idbBroken = false;
  var flushing = null;
  var listeners = [];
  var scheduled = 0;
  var retryTimer = 0;
  var draftTimer = 0;

  /* ── 작은 도우미 ─────────────────────────────────────────── */
  function now() { return Date.now(); }

  function uuid() {
    try {
      if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    } catch (e) {}
    var b = [];
    try {
      if (window.crypto && crypto.getRandomValues) {
        var a = new Uint8Array(16);
        crypto.getRandomValues(a);
        for (var i = 0; i < 16; i++) b.push(("0" + a[i].toString(16)).slice(-2));
      }
    } catch (e) {}
    if (b.length !== 16) {
      for (var j = 0; j < 16; j++) b.push(("0" + Math.floor(Math.random() * 256).toString(16)).slice(-2));
    }
    b[6] = ((parseInt(b[6], 16) & 0x0f) | 0x40).toString(16);
    b[8] = ((parseInt(b[8], 16) & 0x3f) | 0x80).toString(16);
    var s = b.join("");
    return s.slice(0, 8) + "-" + s.slice(8, 12) + "-" + s.slice(12, 16) + "-" + s.slice(16, 20) + "-" + s.slice(20);
  }

  function todayKey() {
    try {
      var fmt = new Intl.DateTimeFormat("en-CA", {
        timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit"
      });
      var v = fmt.format(new Date());
      if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return v;
    } catch (e) {}
    var d = new Date(now() + TZ);
    var t = function (n) { return n < 10 ? "0" + n : String(n); };
    return d.getUTCFullYear() + "-" + t(d.getUTCMonth() + 1) + "-" + t(d.getUTCDate());
  }

  function readJson(key, fallback) {
    try {
      var raw = localStorage.getItem(key);
      if (!raw) return fallback;
      var v = JSON.parse(raw);
      return v === null || v === undefined ? fallback : v;
    } catch (e) { return fallback; }
  }
  function writeJson(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) {}
  }
  function isObj(v) { return !!v && typeof v === "object" && !Array.isArray(v); }

  function withTimeout(promise, ms) {
    var ctrl = null, timer = 0;
    try {
      if (typeof AbortController === "function") {
        ctrl = new AbortController();
        timer = window.setTimeout(function () { try { ctrl.abort(); } catch (e) {} }, ms || NET_TIMEOUT);
      }
    } catch (e) { ctrl = null; }
    var p = (typeof promise === "function") ? promise(ctrl ? ctrl.signal : undefined) : promise;
    return Promise.resolve(p).then(function (v) {
      if (timer) window.clearTimeout(timer);
      return v;
    }, function (e) {
      if (timer) window.clearTimeout(timer);
      throw e;
    });
  }

  /* ── IndexedDB ──────────────────────────────────────────── */
  function openDB() {
    if (idbBroken) return Promise.reject(new Error("idb-unavailable"));
    if (dbPromise) return dbPromise;
    dbPromise = new Promise(function (resolve, reject) {
      if (!("indexedDB" in window)) { reject(new Error("no-idb")); return; }
      var req;
      try { req = indexedDB.open(DB_NAME, DB_VER); } catch (e) { reject(e); return; }
      req.onupgradeneeded = function () {
        var db = req.result;
        if (!db.objectStoreNames.contains("outbox")) {
          var s = db.createObjectStore("outbox", { keyPath: "client_event_id" });
          s.createIndex("ts", "ts");
        }
        if (!db.objectStoreNames.contains("snapshots")) db.createObjectStore("snapshots", { keyPath: "key" });
        if (!db.objectStoreNames.contains("drafts")) db.createObjectStore("drafts", { keyPath: "key" });
        if (!db.objectStoreNames.contains("downloads")) db.createObjectStore("downloads", { keyPath: "key" });
        if (!db.objectStoreNames.contains("meta")) db.createObjectStore("meta", { keyPath: "key" });
      };
      req.onsuccess = function () { resolve(req.result); };
      req.onerror = function () { reject(req.error || new Error("idb-open")); };
    }).catch(function (e) {
      dbPromise = null;
      idbBroken = true;
      throw e;
    });
    return dbPromise;
  }

  function idbTx(store, mode, fn) {
    return openDB().then(function (db) {
      return new Promise(function (res, rej) {
        var t, s, out = null;
        try {
          t = db.transaction(store, mode);
          s = t.objectStore(store);
          out = fn(s);
        } catch (e) { rej(e); return; }
        t.oncomplete = function () { res(out && "result" in out ? out.result : out); };
        t.onerror = function () { rej(t.error || new Error("idb-tx")); };
        t.onabort = function () { rej(t.error || new Error("idb-abort")); };
      });
    });
  }

  function idbAll(store) { return idbTx(store, "readonly", function (s) { return s.getAll(); }); }
  function idbGet(store, key) { return idbTx(store, "readonly", function (s) { return s.get(key); }); }
  function idbPut(store, val) { return idbTx(store, "readwrite", function (s) { return s.put(val); }); }
  function idbDel(store, key) { return idbTx(store, "readwrite", function (s) { return s.delete(key); }); }
  function idbClear(store) { return idbTx(store, "readwrite", function (s) { return s.clear(); }); }

  /* IDB 를 못 쓰는 브라우저(사생활 보호 모드 등)는 localStorage 로 대신한다 */
  var LS_OUTBOX = "fq_outbox_fallback_v1";
  function lsOutbox() {
    var a = readJson(LS_OUTBOX, []);
    return Array.isArray(a) ? a : [];
  }
  function lsOutboxSave(a) { writeJson(LS_OUTBOX, (Array.isArray(a) ? a : []).slice(-500)); }

  function outboxAll() {
    return idbAll("outbox").catch(function () { return lsOutbox(); });
  }
  function outboxPut(ev) {
    return idbPut("outbox", ev).catch(function () {
      var a = lsOutbox();
      a.push(ev);
      lsOutboxSave(a);
    });
  }
  function outboxDel(id) {
    return idbDel("outbox", id).catch(function () {
      lsOutboxSave(lsOutbox().filter(function (e) { return e && e.client_event_id !== id; }));
    });
  }
  function outboxDelMany(ids) {
    var all = {};
    ids.forEach(function (id) { all[id] = 1; });
    return idbAll("outbox").then(function (rows) {
      return Promise.all((rows || []).filter(function (e) { return e && all[e.client_event_id]; })
        .map(function (e) { return idbDel("outbox", e.client_event_id); }));
    }).catch(function () {
      lsOutboxSave(lsOutbox().filter(function (e) { return !(e && all[e.client_event_id]); }));
    });
  }

  function snapPut(key, val) {
    return idbPut("snapshots", { key: key, val: val, at: now() }).catch(function () {
      writeJson("fq_snap_" + key, val);
    });
  }
  function snapGet(key) {
    return idbGet("snapshots", key).then(function (row) {
      return row ? row.val : readJson("fq_snap_" + key, null);
    }).catch(function () { return readJson("fq_snap_" + key, null); });
  }

  /* ── 상태 칩 ────────────────────────────────────────────── */
  function cachedConfirmation() {
    try {
      var stamp = Number(sessionStorage.getItem(STATUS_KEY));
      return stamp > 0 && now() >= stamp && now() - stamp < STATUS_TTL ? stamp : 0;
    } catch (e) { return 0; }
  }
  function clearConfirmation() {
    if (SIM_OFFLINE) return;
    try { sessionStorage.removeItem(STATUS_KEY); } catch (e) {}
  }
  function sharedStatus() {
    var cached = cachedConfirmation();
    if (!st.online) return { tone: "offline", label: "오프라인" + (st.pending ? " · 대기 " + st.pending + "건" : "") };
    if (st.syncing) return { tone: "busy", label: "동기화 중" };
    if (st.error || pullError) return { tone: "warn", label: "동기화 확인 필요" };
    if (st.pending) return { tone: "warn", label: "동기화 대기 " + st.pending + "건" };
    if (countKnown && confirmedAt) return { tone: "ready", label: "동기화됨", at: confirmedAt };
    if (cached) return { tone: "ready", label: "최근 동기화 확인 · 다시 확인 중", at: cached };
    return { tone: "wait", label: "동기화 확인 중" };
  }
  function headerStatus() {
    var shared = sharedStatus();
    if (!nativeChip || shared.tone === "offline") return shared;
    var label = nativeChip.textContent;
    if (/오프라인|로컬 저장/.test(label)) return { tone: "warn", label: "이 탭의 서버 동기화 확인 필요" };
    if (/동기화 중/.test(label) && shared.tone !== "warn") return { tone: "busy", label: "이 탭 동기화 중" };
    return shared;
  }
  function chipTargets() {
    return document.querySelectorAll("[data-fq-chip],#fxNetChip,#hmChipSync");
  }
  function paintChip() {
    var shared = sharedStatus(), header = headerStatus();
    chipTargets().forEach(function (el) {
      var inHeader = !!el.closest(".hub-top") || el.id === "fxNetChip";
      var status = inHeader ? header : shared;
      var base = el.getAttribute("data-fq-base") || el.className;
      var cls = status.tone === "ready" ? "is-ok" : status.tone === "warn" || status.tone === "offline" ? "is-warn" : status.tone === "busy" ? "is-busy" : "";
      var extra = base.indexOf("hm-chip") >= 0 ?
        (cls === "is-ok" ? "hm-chip--ok" : cls === "is-warn" ? "hm-chip--warn" : "hm-chip--off") :
        base.indexOf("badge-sync") >= 0 ? (cls === "is-ok" ? "ok" : cls === "is-warn" ? "error" : "") : cls;
      if (!el.hasAttribute("data-fq-base")) el.setAttribute("data-fq-base", base);
      var nextClass = [base, extra, "fq-sync-short"].filter(Boolean).join(" ");
      if (el.className !== nextClass) el.className = nextClass;
      if (el.dataset.syncTone !== status.tone) el.dataset.syncTone = status.tone;
      if (inHeader) el.setAttribute("data-fq-header-status", "");
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      el.setAttribute("title", status.label + (status.at ? " · " + new Date(status.at).toLocaleTimeString("ko-KR") : ""));
      if (el.textContent !== status.label) el.textContent = status.label;
    });
  }
  function injectChip() {
    if (document.getElementById("fxNetChip")) return;
    if (document.getElementById("hmChipSync")) return;   // 홈은 기존 칩을 쓴다
    if (document.querySelector(".hub-top [data-fq-chip]")) return; // 페이지가 머리말 칩을 내놓았다
    var el = document.createElement("span");
    el.id = "fxNetChip";
    el.setAttribute("role", "status");
    el.setAttribute("aria-live", "polite");
    /* 2026-12-09: 상태 칩은 **머리말 오른쪽(다크 모드 버튼 바로 앞)** 에 둔다.
       종전에는 탭 줄(.pagenav) 안 타이머 앞에 끼워 넣어, 탭 줄이
       홈 · 공부시간 · ☁️ 온라인·동기화됨 · 00:00 · 오늘의 공부… 처럼
       중간에 상태 칩이 섮인 모양이 됐다(예습 웹툰 등 자기 칩이 없는 페이지).
       이제 study·radio·home 과 같은 자리(브랜드 오른쪽, 🌙 옆)에 선다. */
    var top = document.querySelector(".hub-top");
    nativeChip = top && top.querySelector("#syncStatus:not([data-fq-chip])");
    if (nativeChip) {
      nativeChip.setAttribute("data-fq-native-status", "");
      new MutationObserver(paintChip).observe(nativeChip, { childList: true, subtree: true, characterData: true });
    }
    var theme = top ? top.querySelector("[data-theme-toggle]")
                     : document.querySelector(".topbar [data-theme-toggle]");
    if (top && theme && theme.parentNode === top) {
      el.className = "badge badge-sync";
      el.setAttribute("data-fq-base", "badge badge-sync");
      top.insertBefore(el, theme);
      return;
    }
    var nav = document.querySelector(".pagenav");
    if (!nav) return;
    el.className = "nav-badge fx-net-chip";
    el.setAttribute("data-fq-base", "nav-badge fx-net-chip");
    var timer = nav.querySelector("[data-fx-st]");
    if (timer && timer.parentNode === nav) nav.insertBefore(el, timer);
    else nav.appendChild(el);
  }

  function emit() {
    var current = sharedStatus();
    if (current.tone === "warn" || current.tone === "offline" || current.tone === "busy") {
      clearConfirmation();
    } else if (current.tone === "ready" && confirmedAt && countKnown && !SIM_OFFLINE) {
      try { sessionStorage.setItem(STATUS_KEY, String(confirmedAt)); } catch (e) {}
    }
    try { paintChip(); } catch (e) {}
    var list = listeners.slice();
    for (var i = 0; i < list.length; i++) {
      try { list[i](state()); } catch (e) {}
    }
  }
  function state() {
    return {
      online: st.online, pending: st.pending, syncing: st.syncing,
      ready: st.ready, lastFlush: st.lastFlush, error: st.error || pullError,
      text: sharedStatus().label
    };
  }

  /* ── 토스트 ─────────────────────────────────────────────── */
  var toastEl = null, toastTimer = 0;
  function toast(msg, ms) {
    try {
      if (!toastEl) {
        toastEl = document.createElement("div");
        toastEl.className = "fq-toast";
        toastEl.setAttribute("role", "status");
        toastEl.setAttribute("aria-live", "polite");
        (document.body || document.documentElement).appendChild(toastEl);
      }
      toastEl.textContent = msg;
      toastEl.classList.add("show");
      if (toastTimer) window.clearTimeout(toastTimer);
      toastTimer = window.setTimeout(function () {
        try { toastEl.classList.remove("show"); } catch (e) {}
      }, ms || 3200);
    } catch (e) {}
  }

  /* ── 이벤트 큐 ──────────────────────────────────────────── */
  function deviceId() {
    var id = "";
    try { id = localStorage.getItem(K_DEVICE) || ""; } catch (e) {}
    if (!id) {
      id = uuid().slice(0, 12);
      try { localStorage.setItem(K_DEVICE, id); } catch (e) {}
    }
    return id;
  }

  function countPending() {
    return outboxAll().then(function (rows) { return (rows || []).length; })
      .catch(function () { return 0; });
  }

  /**
   * 쓰기 하나를 outbox 에 적는다.
   * opts: { day, ts, dedupeKey } — dedupeKey 가 있으면 같은 키의 옛 항목을 지우고 넣는다.
   */
  function enqueue(type, payload, opts) {
    opts = opts || {};
    var ev = {
      client_event_id: uuid(),
      type: type,
      ts: Number(opts.ts) || now(),
      day: opts.day || todayKey(),
      device: deviceId(),
      payload: payload || {}
    };
    if (opts.dedupeKey) ev.dedupe_key = String(opts.dedupeKey);
    var prep = Promise.resolve();
    if (opts.dedupeKey) {
      prep = outboxAll().then(function (rows) {
        var same = (rows || []).filter(function (e) { return e && e.dedupe_key === ev.dedupe_key; });
        return Promise.all(same.map(function (e) { return outboxDel(e.client_event_id); }));
      }).catch(function () {});
    }
    return prep.then(function () { return outboxPut(ev); })
      .then(function () { return countPending(); })
      .then(function (n) {
        st.pending = n;
        emit();
        scheduleFlush(500);
        return ev;
      })
      .catch(function () {
        st.pending = Math.max(1, st.pending);
        emit();
        return ev;
      });
  }

  function scheduleFlush(delay) {
    if (scheduled) return;
    scheduled = window.setTimeout(function () {
      scheduled = 0;
      flush();
    }, delay || 700);
  }

  /* ── 서버 ───────────────────────────────────────────────── */
  function headers(extra) {
    var h = { apikey: ANON, Authorization: "Bearer " + ANON };
    if (extra) for (var k in extra) if (Object.prototype.hasOwnProperty.call(extra, k)) h[k] = extra[k];
    return h;
  }

  function getRow(key) {
    var url = API + "/quiz_sync?sync_key=eq." + encodeURIComponent(key) + "&select=sync_key,payload,updated_at";
    return withTimeout(function (signal) {
      return fetch(url, { headers: headers(), cache: "no-store", signal: signal });
    }).then(function (res) {
      if (!res || !res.ok) throw new Error("GET " + (res ? res.status : 0));
      return res.json();
    }).then(function (rows) {
      return (Array.isArray(rows) && rows.length) ? rows[0] : null;
    });
  }

  function putRow(key, payload) {
    return withTimeout(function (signal) {
      return fetch(API + "/quiz_sync?on_conflict=sync_key", {
        method: "POST",
        headers: headers({ "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal" }),
        body: JSON.stringify([{ sync_key: key, payload: payload }]),
        signal: signal
      });
    }).then(function (res) {
      if (!res || !res.ok) {
        return res.text().then(function (t) { throw new Error("POST " + res.status + " " + String(t).slice(0, 120)); });
      }
      return true;
    });
  }

  /* 2026-12-16 — 예전에는 여기서 'study_events' 테이블이 있는지 GET 으로 한 번
     찾아봤다. 그 테이블은 끝까지 만들지 않기로 했고(지금도 없음), 그 탐색 요청이
     모든 페이지에서 404 를 하나씩 만들었다(브라우저 콘솔 오류). 쓰기 경로는
     처음부터 quiz_sync 한 곳뿐이므로 탐색을 없앤다. */
  function probeTable() {
    return Promise.resolve(st.table);
  }

  function mergeEvents(payload, incoming) {
    payload.events = Array.isArray(payload.events) ? payload.events : [];
    var ids = {};
    payload.events.forEach(function (e) { if (e && e.client_event_id) ids[e.client_event_id] = 1; });
    var added = [];
    incoming.forEach(function (ev) {
      if (!ev || !ev.client_event_id || ids[ev.client_event_id]) return;
      ids[ev.client_event_id] = 1;
      payload.events.push(ev);
      added.push(ev);
    });
    if (payload.events.length > MAX_EVENTS) {
      payload.events.sort(function (a, b) { return (Number(a && a.ts) || 0) - (Number(b && b.ts) || 0); });
      payload.events = payload.events.slice(payload.events.length - MAX_EVENTS);
    }
    payload.v = 1;
    payload.updatedAt = new Date().toISOString();
    return added;
  }

  /** 체크(check.set) 이벤트를 서버 사본의 checks 맵에 최신 ts 로 반영한다. */
  function applyCheckEffects(payload, events) {
    payload.checks = isObj(payload.checks) ? payload.checks : {};
    events.forEach(function (ev) {
      if (!ev || ev.type !== "check.set") return;
      var p = ev.payload || {};
      var kind = String(p.kind || "");
      var day = String(p.day || ev.day || "");
      var id = String(p.id == null ? kind : p.id);
      if (!kind || !day) return;
      var key = kind + ":" + day + ":" + id;
      var cur = payload.checks[key];
      if (cur && (Number(cur.ts) || 0) > (Number(ev.ts) || 0)) return;
      var row = { on: !!p.on, ts: Number(ev.ts) || now(), day: day, id: id, kind: kind };
      if (p.memo != null) row.memo = String(p.memo);
      payload.checks[key] = row;
    });
    var keys = Object.keys(payload.checks);
    if (keys.length > 4000) {
      keys.sort(function (a, b) { return (Number(payload.checks[a].ts) || 0) - (Number(payload.checks[b].ts) || 0); });
      keys.slice(0, keys.length - 4000).forEach(function (k) { delete payload.checks[k]; });
    }
  }

  /** 공부시간 세션을 트래커 행(entries)에 session_id 당 한 번만 더한다. */
  function applyTimerSessions(events) {
    var sessions = events.filter(function (e) {
      return e && e.type === "timer.session" && e.payload && e.payload.session_id;
    });
    if (!sessions.length) return Promise.resolve(false);
    return getRow(STUDY_ROW).then(function (row) {
      var payload = {};
      if (row && isObj(row.payload)) {
        for (var k in row.payload) if (Object.prototype.hasOwnProperty.call(row.payload, k)) payload[k] = row.payload[k];
      }
      payload.entries = isObj(payload.entries) ? payload.entries : {};
      /* 2026-12-07 2차 패치 — 타이머 세션은 '사이트 자동 누적'(autoEntries)에 더한다.
         entries 는 트래커에서 내가 직접 적는 수동 기록으로 남긴다. */
      payload.autoEntries = isObj(payload.autoEntries) ? payload.autoEntries : {};
      payload.appliedSessions = isObj(payload.appliedSessions) ? payload.appliedSessions : {};
      var changed = false;

      sessions.forEach(function (ev) {
        var p = ev.payload;
        var sid = String(p.session_id);
        if (payload.appliedSessions[sid]) return;
        var day = String(p.day || ev.day || todayKey());
        var min = Math.max(0, Math.round(Number(p.minutes) || 0));
        if (min > 0) {
          var prev = payload.autoEntries[day];
          var pm = (prev && typeof prev === "object") ? Number(prev.minutes) : Number(prev);
          if (!isFinite(pm) || pm < 0) pm = 0;
          payload.autoEntries[day] = { minutes: Math.round(pm) + min, at: Math.max(Number(p.at) || 0, Number(ev.ts) || 0) };
        }
        payload.appliedSessions[sid] = { day: day, minutes: min, at: Number(ev.ts) || now() };
        changed = true;
      });

      var sids = Object.keys(payload.appliedSessions);
      if (sids.length > MAX_SESSIONS) {
        sids.sort(function (a, b) { return (Number(payload.appliedSessions[a].at) || 0) - (Number(payload.appliedSessions[b].at) || 0); });
        sids.slice(0, sids.length - MAX_SESSIONS).forEach(function (k) { delete payload.appliedSessions[k]; });
        changed = true;
      }
      if (!changed) return false;
      payload.pushedAt = now();
      return putRow(STUDY_ROW, payload).then(function () { return true; });
    });
  }

  /** 이벤트를 서버 행에 병합한다. 다른 기기와 겹치면 한 번 더 읽어 합친다. */
  function pushEvents(events) {
    return getRow(EV_ROW).then(function (row) {
      var payload = (row && isObj(row.payload)) ? row.payload : {};
      var added = mergeEvents(payload, events);
      applyCheckEffects(payload, added);
      return putRow(EV_ROW, payload).then(function () {
        return getRow(EV_ROW).then(function (back) {
          var got = {};
          var evs = (back && back.payload && Array.isArray(back.payload.events)) ? back.payload.events : [];
          evs.forEach(function (e) { if (e && e.client_event_id) got[e.client_event_id] = 1; });
          var missing = events.filter(function (e) { return !got[e.client_event_id]; });
          if (!missing.length) return true;
          var p2 = (back && isObj(back.payload)) ? back.payload : {};
          var add2 = mergeEvents(p2, missing);
          applyCheckEffects(p2, add2);
          return putRow(EV_ROW, p2);
        });
      });
    });
  }

  function flush() {
    if (flushing) return flushing;
    if (!st.online) {
      return countPending().then(function (n) { st.pending = n; emit(); return false; });
    }
    flushing = outboxAll().then(function (rows) {
      var list = (rows || []).filter(function (e) { return e && e.client_event_id; })
        .sort(function (a, b) { return (Number(a.ts) || 0) - (Number(b.ts) || 0); })
        .slice(0, 150);
      if (!list.length) return true;
      st.syncing = true;
      emit();
      return probeTable().then(function () {
        return applyTimerSessions(list);
      }).then(function () {
        return pushEvents(list);
      }).then(function () {
        return outboxDelMany(list.map(function (e) { return e.client_event_id; }));
      }).then(function () {
        st.lastFlush = now();
        confirmedAt = st.lastFlush;
        st.error = "";
        return countPending();
      }).then(function (n) {
        st.pending = n;
        return true;
      });
    }).catch(function (err) {
      st.error = String((err && err.message) || err || "sync");
      return false;
    }).then(function (ok) {
      st.syncing = false;
      st.ready = true;
      emit();
      flushing = null;
      if (!ok && st.online) {
        if (retryTimer) window.clearTimeout(retryTimer);
        retryTimer = window.setTimeout(function () { retryTimer = 0; flush(); }, 20000);
      }
      return ok;
    });
    return flushing;
  }

  /** 서버의 이벤트·체크 사본을 받아 이 기기에 반영한다(읽기 전용 + 병합). */
  function pull() {
    if (!st.online) return Promise.resolve(false);
    return probeTable().then(function () {
      return getRow(EV_ROW);
    }).then(function (row) {
      var payload = (row && isObj(row.payload)) ? row.payload : { events: [], checks: {} };
      snapPut("events", payload);
      applyRemoteChecks(payload);
      confirmedAt = now();
      pullError = "";
      st.ready = true;
      emit();
      return true;
    }).catch(function (err) {
      pullError = String((err && err.message) || err || "pull");
      st.ready = true;
      emit();
      return false;
    });
  }

  /* ── 완료 체크(라디오·교안·서술형) ─────────────────────── */
  function localChecks() {
    var v = readJson(K_CHECKS, {});
    return isObj(v) ? v : {};
  }
  function saveLocalChecks(v) { writeJson(K_CHECKS, v); }

  function checkKey(kind, day, id) { return kind + ":" + day + ":" + String(id == null ? kind : id); }

  function ensureDay(map, day) {
    if (!isObj(map[day])) map[day] = {};
    return map[day];
  }

  /** 로컬 저장소들(홈 체크·교안·서술형)에 체크 상태를 반영한다. */
  function applyCheckToStores(c) {
    if (!c || !c.day) return false;
    var day = String(c.day), kind = String(c.kind || ""), id = String(c.id == null ? kind : c.id);
    var ts = Number(c.ts) || now();
    var changed = false;

    if (kind === "radio" || kind === "todaydoc") {
      var done = readJson(K_DONE, {});
      if (!isObj(done)) done = {};
      var d = ensureDay(done, day);
      if (!!d[id] !== !!c.on) { if (c.on) d[id] = true; else delete d[id]; changed = true; }
      if (changed) writeJson(K_DONE, done);
      return changed;
    }

    if (kind === "doc") {
      var marks = readJson(K_STUDY_MARKS, {});
      if (!isObj(marks)) marks = {};
      var mk = day + "::" + id;
      var cur = marks[mk];
      if (cur && (Number(cur.ts) || 0) > ts) return false;
      if (!cur || !!cur.done !== !!c.on || (Number(cur.ts) || 0) !== ts) {
        marks[mk] = { key: mk, round: day, id: /^\d+$/.test(id) ? Number(id) : id, done: !!c.on, ts: ts };
        writeJson(K_STUDY_MARKS, marks);
        changed = true;
      }
      return changed;
    }

    if (kind === "essay") {
      var em = readJson(K_ESSAY_MARKS, {});
      if (!isObj(em)) em = {};
      var ek = day + "::" + id;
      var ec = em[ek];
      if (ec && (Number(ec.ts) || 0) > ts) return false;
      var next = {
        key: ek, round: day, id: /^\d+$/.test(id) ? Number(id) : id,
        done: !!c.on, ts: ts
      };
      if (c.memo != null) next.memo = String(c.memo);
      else if (ec && ec.memo != null) next.memo = ec.memo;
      if (!ec || !!ec.done !== !!next.done || (ec.memo || "") !== (next.memo || "") || (Number(ec.ts) || 0) !== ts) {
        em[ek] = next;
        writeJson(K_ESSAY_MARKS, em);
        changed = true;
      }
      return changed;
    }
    return false;
  }

  function applyRemoteChecks(payload) {
    var remote = (payload && isObj(payload.checks)) ? payload.checks : {};
    var local = localChecks();
    var merged = {};
    var k;
    for (k in local) if (Object.prototype.hasOwnProperty.call(local, k)) merged[k] = local[k];
    for (k in remote) {
      if (!Object.prototype.hasOwnProperty.call(remote, k)) continue;
      var r = remote[k], l = merged[k];
      if (!r) continue;
      if (!l || (Number(r.ts) || 0) >= (Number(l.ts) || 0)) merged[k] = r;
    }
    saveLocalChecks(merged);

    var changed = false;
    for (k in merged) {
      if (!Object.prototype.hasOwnProperty.call(merged, k)) continue;
      if (applyCheckToStores(merged[k])) changed = true;
    }
    if (changed) fireChecks();
    return changed;
  }

  function fireChecks() {
    try { window.dispatchEvent(new CustomEvent("fq:checks")); } catch (e) {
      try { window.dispatchEvent(new Event("fq:checks")); } catch (e2) {}
    }
  }

  function isDone(kind, day, id) {
    var key = checkKey(kind, day, id);
    var c = localChecks()[key];
    if (c) return !!c.on;
    if (kind === "radio" || kind === "todaydoc") {
      var d = readJson(K_DONE, {});
      return !!(isObj(d) && d[day] && d[day][id == null ? kind : id]);
    }
    return false;
  }

  /** 이 기기에서 체크를 바꾸고 outbox 에 적는다(홈 체크처럼 화면도 바로 바뀌어야 할 때). */
  function setDone(kind, day, id, on, memo) {
    var c = { kind: kind, day: day, id: String(id == null ? kind : id), on: !!on, ts: now() };
    if (memo != null) c.memo = String(memo);
    var local = localChecks();
    local[checkKey(kind, day, c.id)] = c;
    saveLocalChecks(local);
    applyCheckToStores(c);
    fireChecks();
    emit();
    enqueue("check.set", { kind: c.kind, day: c.day, id: c.id, on: c.on, memo: c.memo }, { day: day, ts: c.ts });
    return c;
  }

  /** 화면 쪽이 이미 저장한 체크를 outbox·원장에만 기록한다(중복 저장 없이). */
  function recordCheck(kind, day, id, on, memo) {
    var c = { kind: kind, day: day, id: String(id == null ? kind : id), on: !!on, ts: now() };
    if (memo != null) c.memo = String(memo);
    var local = localChecks();
    local[checkKey(kind, day, c.id)] = c;
    saveLocalChecks(local);
    emit();
    enqueue("check.set", { kind: c.kind, day: c.day, id: c.id, on: c.on, memo: c.memo }, { day: day, ts: c.ts });
    return c;
  }

  /* ── 풀이 중 답안(drafts) ─────────────────────────────── */
  function saveDraft(key, data, meta) {
    var row = { key: key, data: data, at: now() };
    idbPut("drafts", row).catch(function () { writeJson("fq_draft_" + key, row); });
    if (meta && meta.page) queueDraft(meta.page, meta.round || "", (data && data.answers) ? data.answers : data);
    return Promise.resolve(row);
  }
  var draftQueue = {};
  function queueDraft(page, round, answers) {
    draftQueue[page + "|" + round] = { page: page, round: round, answers: answers, at: now() };
    if (draftTimer) window.clearTimeout(draftTimer);
    draftTimer = window.setTimeout(function () {
      draftTimer = 0;
      flushDrafts();
    }, 2500);
  }
  function flushDrafts() {
    var keys = Object.keys(draftQueue);
    if (!keys.length) return;
    var batch = draftQueue;
    draftQueue = {};
    keys.forEach(function (k) {
      var d = batch[k];
      enqueue("quiz.draft", { page: d.page, round: d.round, answers: d.answers, answered: Object.keys(d.answers || {}).length }, {
        day: String(d.round || "").slice(0, 10) || todayKey(),
        ts: d.at,
        dedupeKey: "draft:" + k
      });
    });
  }
  function getDraft(key) {
    return idbGet("drafts", key).then(function (row) {
      return row ? row.data : (readJson("fq_draft_" + key, null) || {}).data || null;
    }).catch(function () {
      var r = readJson("fq_draft_" + key, null);
      return r ? r.data : null;
    });
  }
  function clearDraft(key) {
    idbDel("drafts", key).catch(function () {
      try { localStorage.removeItem("fq_draft_" + key); } catch (e) {}
    });
  }

  /* ── 다운로드 관리 ─────────────────────────────────────── */
  function dlCacheName() { return DL_CACHE; }
  function dlKey(url) {
    try {
      var u = new URL(url, location.href);
      u.search = ""; u.hash = "";
      return u.href;
    } catch (e) { return String(url); }
  }
  function dlStoreAll() {
    return idbAll("downloads").catch(function () { return []; });
  }
  function dlRecords() {
    return dlStoreAll();
  }
  function isDownloaded(key) {
    return dlStoreAll().then(function (rows) {
      return (rows || []).some(function (r) { return r && r.key === key; });
    });
  }

  function fetchManifest(force) {
    var p = fetch("media-manifest.json", { cache: force ? "no-store" : "default" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; });
    return p.then(function (m) {
      if (m && Array.isArray(m.items)) { snapPut("media-manifest", m); return m; }
      return snapGet("media-manifest");
    });
  }

  function bytesText(n) {
    n = Number(n) || 0;
    if (n < 1024) return n + " B";
    if (n < 1048576) return (n / 1024).toFixed(0) + " KB";
    if (n < 1073741824) return (n / 1048576).toFixed(1) + " MB";
    return (n / 1073741824).toFixed(1) + " GB";
  }

  function putConcurrent(cache, urls, onStep) {
    var i = 0, doneCount = 0, bytes = 0, errors = 0;
    var total = urls.length;
    function work() {
      if (i >= total) return Promise.resolve();
      var url = urls[i++];
      return fetch(url, { cache: "no-cache" }).then(function (res) {
        if (!res || !res.ok) throw new Error("HTTP " + (res ? res.status : 0));
        var len = Number(res.headers.get("Content-Length") || 0);
        return cache.put(new Request(dlKey(url)), res.clone()).then(function () {
          bytes += len;
          doneCount++;
          if (onStep) onStep(doneCount, total);
        });
      }).catch(function () {
        errors++;
        doneCount++;
        if (onStep) onStep(doneCount, total);
      }).then(work);
    }
    var runners = [];
    for (var k = 0; k < 4; k++) runners.push(work());
    return Promise.all(runners).then(function () {
      if (errors && !doneCount) throw new Error("download-failed");
      return { files: total - errors, errors: errors, bytes: bytes };
    });
  }

  function downloadItem(item, onStep) {
    if (!("caches" in window)) return Promise.reject(new Error("no-cache-api"));
    return caches.open(dlCacheName()).then(function (cache) {
      return putConcurrent(cache, item.files || [], onStep).then(function (res) {
        if (res.errors) {
          /* 일부 파일이 빠지면 오프라인에서 깨진 화면이 되므로 통째로 되돌린다 */
          return Promise.all((item.files || []).map(function (u) { return cache.delete(dlKey(u)).catch(function () {}); }))
            .then(function () { throw new Error("partial-download"); });
        }
        return res;
      });
    }).then(function (res) {
      var rec = {
        key: item.key, kind: item.kind || "", title: item.title || item.key,
        bytes: Number(item.bytes) || res.bytes || 0, files: (item.files || []).map(dlKey),
        gotBytes: res.bytes || 0, at: now(), date: item.date || ""
      };
      return idbPut("downloads", rec).catch(function () {}).then(function () { return rec; });
    });
  }

  function deleteItem(key) {
    return dlStoreAll().then(function (rows) {
      var rec = (rows || []).filter(function (r) { return r && r.key === key; })[0];
      var files = (rec && rec.files) || [];
      return caches.open(dlCacheName()).then(function (cache) {
        return Promise.all(files.map(function (u) { return cache.delete(u).catch(function () {}); }));
      }).then(function () { return idbDel("downloads", key).catch(function () {}); });
    });
  }

  function storageInfo() {
    var out = { usage: 0, quota: 0, persisted: null };
    if (!(navigator.storage && navigator.storage.estimate)) return Promise.resolve(out);
    return navigator.storage.estimate().then(function (e) {
      out.usage = Number(e && e.usage) || 0;
      out.quota = Number(e && e.quota) || 0;
      if (navigator.storage.persisted) {
        return navigator.storage.persisted().then(function (p) { out.persisted = !!p; return out; })
          .catch(function () { return out; });
      }
      return out;
    }).catch(function () { return out; });
  }

  /* 다운로드 모달 */
  var dlUi = { el: null, opener: null, tab: "all", busy: {} };

  function closeDownloads() {
    if (!dlUi.el) return;
    var el = dlUi.el;
    dlUi.el = null;
    el.classList.remove("show");
    try { document.removeEventListener("keydown", escClose); } catch (e) {}
    window.setTimeout(function () {
      if (el && el.parentNode) el.parentNode.removeChild(el);
    }, 180);
    try { if (dlUi.opener && dlUi.opener.focus) dlUi.opener.focus(); } catch (e) {}
  }

  function openDownloads() {
    if (dlUi.el) return;
    var mask = document.createElement("div");
    mask.className = "fq-dl-mask";
    mask.innerHTML =
      '<div class="fq-dl" role="dialog" aria-modal="true" aria-labelledby="fqDlTitle">' +
        '<div class="fq-dl-head">' +
          '<h2 id="fqDlTitle">📥 오프라인 다운로드</h2>' +
          '<button type="button" class="fq-dl-x" data-dl-close aria-label="닫기">✕</button>' +
        '</div>' +
        '<div class="fq-dl-store">' +
          '<div class="fq-dl-store-top"><span>저장 공간</span><b data-dl-usage>계산 중…</b></div>' +
          '<div class="fq-dl-bar"><i data-dl-bar></i></div>' +
          '<div class="fq-dl-store-note" data-dl-quota>브라우저 저장소를 확인하는 중…</div>' +
        '</div>' +
        '<div class="fq-dl-tabs" role="tablist">' +
          '<button type="button" class="fq-dl-tab on" data-dl-tab="all" role="tab" aria-selected="true">전체</button>' +
          '<button type="button" class="fq-dl-tab" data-dl-tab="radio" role="tab" aria-selected="false">🎧 라디오</button>' +
          '<button type="button" class="fq-dl-tab" data-dl-tab="round" role="tab" aria-selected="false">🗂 지난 회차</button>' +
          '<button type="button" class="fq-dl-tab" data-dl-tab="webtoon" role="tab" aria-selected="false">🎨 웹툰</button>' +
        '</div>' +
        '<div class="fq-dl-body" data-dl-body><p class="fq-dl-empty">목록을 불러오는 중…</p></div>' +
        '<p class="fq-dl-foot">고른 항목만 이 기기에 저장됩니다. 지운 항목은 다음에 열 때 인터넷으로 다시 받습니다.</p>' +
      '</div>';
    dlUi.el = mask;
    dlUi.opener = document.activeElement;
    (document.body || document.documentElement).appendChild(mask);
    window.requestAnimationFrame(function () { mask.classList.add("show"); });

    mask.addEventListener("click", function (ev) {
      var t = ev.target;
      if (t === mask) { closeDownloads(); return; }
      if (t.closest && t.closest("[data-dl-close]")) { closeDownloads(); return; }
      var tabBtn = t.closest ? t.closest("[data-dl-tab]") : null;
      if (tabBtn) {
        dlUi.tab = tabBtn.getAttribute("data-dl-tab");
        mask.querySelectorAll("[data-dl-tab]").forEach(function (b) {
          var on = b === tabBtn;
          b.classList.toggle("on", on);
          b.setAttribute("aria-selected", on ? "true" : "false");
        });
        renderDlList();
        return;
      }
      var btn = t.closest ? t.closest("[data-dl-act]") : null;
      if (!btn) return;
      var key = btn.getAttribute("data-dl-key");
      var act = btn.getAttribute("data-dl-act");
      if (act === "save") startDownload(key, btn);
      if (act === "del") removeDownload(key);
    });

    document.addEventListener("keydown", escClose);
    refreshStoreInfo();
    renderDlList();
  }

  function escClose(ev) {
    if (ev.key === "Escape") closeDownloads();
  }

  function refreshStoreInfo() {
    if (!dlUi.el) return;
    var usageEl = dlUi.el.querySelector("[data-dl-usage]");
    var barEl = dlUi.el.querySelector("[data-dl-bar]");
    var quotaEl = dlUi.el.querySelector("[data-dl-quota]");
    Promise.all([storageInfo(), dlStoreAll()]).then(function (a) {
      var info = a[0], rows = a[1] || [];
      var downloaded = rows.reduce(function (s, r) { return s + (Number(r.bytes) || 0); }, 0);
      if (usageEl) usageEl.textContent = bytesText(info.usage || downloaded);
      var pct = info.quota ? Math.min(100, (info.usage || 0) / info.quota * 100) : 0;
      if (barEl) barEl.style.width = Math.max(2, pct) + "%";
      if (quotaEl) {
        var bits = [];
        bits.push(info.quota ? "브라우저 허용 " + bytesText(info.quota) : "허용량 확인 불가");
        bits.push("저장 항목 " + rows.length + "개 · " + bytesText(downloaded));
        bits.push(info.persisted == null ? "지속 저장 확인 중" : (info.persisted ? "지속 저장 설정됨" : "지속 저장 아직 아님"));
        quotaEl.textContent = bits.join(" · ");
      }
    });
  }

  function renderDlList() {
    if (!dlUi.el) return;
    var body = dlUi.el.querySelector("[data-dl-body]");
    if (!body) return;
    var tab = dlUi.tab;
    Promise.all([fetchManifest(false), dlStoreAll()]).then(function (a) {
      var manifest = a[0] || { items: [] };
      var rows = a[1] || [];
      var saved = {};
      rows.forEach(function (r) { if (r) saved[r.key] = r; });
      var items = (manifest.items || []).filter(function (it) {
        return tab === "all" ? true : it.kind === tab;
      });
      if (!items.length) {
        body.innerHTML = '<p class="fq-dl-empty">받을 수 있는 항목이 없습니다.<br>인터넷에 연결한 뒤 다시 열어 주세요.</p>';
        return;
      }
      var html = "";
      var lastKind = "";
      items.forEach(function (it) {
        if (tab === "all" && it.kind !== lastKind) {
          lastKind = it.kind;
          var nm = it.kind === "radio" ? "🎧 라디오" : it.kind === "round" ? "🗂 지난 회차" : "🎨 예습 웹툰";
          html += '<div class="fq-dl-sec">' + nm + "</div>";
        }
        var rec = saved[it.key];
        var count = (it.files || []).length;
        var sub = it.date ? it.date : "";
        if (count > 1) sub += (sub ? " · " : "") + count + "개 파일";
        html += '<div class="fq-dl-item' + (rec ? " is-saved" : "") + '">' +
          '<span class="fq-dl-info"><b>' + escHtml(it.title || it.key) + "</b><em>" + escHtml(sub) + "</em></span>" +
          '<span class="fq-dl-size">' + bytesText(it.bytes) + "</span>" +
          (rec
            ? '<button type="button" class="fq-dl-btn is-saved" data-dl-act="del" data-dl-key="' + escAttr(it.key) + '">저장됨 · 삭제</button>'
            : '<button type="button" class="fq-dl-btn" data-dl-act="save" data-dl-key="' + escAttr(it.key) + '">받기</button>') +
          "</div>";
      });
      body.innerHTML = html;
    }).catch(function () {
      body.innerHTML = '<p class="fq-dl-empty">목록을 불러오지 못했습니다.</p>';
    });
  }

  function escHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function escAttr(s) { return escHtml(s).replace(/"/g, "&quot;"); }

  function startDownload(key, btn) {
    if (dlUi.busy[key]) return;
    dlUi.busy[key] = true;
    btn.disabled = true;
    btn.textContent = "받는 중…";
    var found = null;
    fetchManifest(false).then(function (manifest) {
      found = ((manifest && manifest.items) || []).filter(function (it) { return it.key === key; })[0];
      if (!found) throw new Error("no-item");
      return downloadItem(found, function (done, total) {
        if (btn && dlUi.busy[key]) btn.textContent = "받는 중 " + Math.round(done / total * 100) + "%";
      });
    }).then(function () {
      dlUi.busy[key] = false;
      toast("저장했어요 · 오프라인에서도 열립니다", 2600);
      renderDlList();
      refreshStoreInfo();
    }).catch(function () {
      dlUi.busy[key] = false;
      if (btn) { btn.disabled = false; btn.textContent = "받기"; }
      toast("다운로드하지 못했어요 · 인터넷 연결을 확인해 주세요", 3200);
    });
  }

  function removeDownload(key) {
    deleteItem(key).then(function () {
      toast("이 기기에서 지웠어요", 2200);
      renderDlList();
      refreshStoreInfo();
    }).catch(function () {
      toast("지우지 못했어요", 2200);
    });
  }

  /* ── 시작 ───────────────────────────────────────────────── */
  function bindNet() {
    window.addEventListener("online", function () {
      st.online = netOn();
      st.error = "";
      emit();
      pull();
      flush();
    });
    window.addEventListener("offline", function () {
      st.online = false;
      confirmedAt = 0;
      emit();
    });
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState !== "visible") return;
      st.online = netOn();
      emit();
      if (st.online) {
        pull();
        if (st.pending > 0) flush();
      }
    });
    window.addEventListener("pageshow", function () {
      st.online = netOn();
      emit();
      if (st.online) flush();
    });
  }

  function requestPersist() {
    try {
      if (navigator.storage && navigator.storage.persist) {
        navigator.storage.persisted().then(function (p) {
          st.persist = !!p;
          if (!p) return navigator.storage.persist().then(function (ok) { st.persist = !!ok; });
        }).catch(function () {});
      }
    } catch (e) {}
  }

  function bindRadioChecks() {
    var btns = document.querySelectorAll("[data-fq-radio-check]");
    if (!btns.length) return;
    function paint() {
      for (var i = 0; i < btns.length; i++) {
        var day = btns[i].getAttribute("data-fq-radio-check");
        var on = isDone("radio", day, "radio");
        btns[i].setAttribute("aria-pressed", on ? "true" : "false");
        btns[i].textContent = on ? "✓ 들었어요 · 완료" : "✓ 오늘 회차 들었어요";
      }
    }
    for (var i = 0; i < btns.length; i++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          var day = btn.getAttribute("data-fq-radio-check");
          var on = btn.getAttribute("aria-pressed") !== "true";
          setDone("radio", day, "radio", on);
          paint();
          toast(on ? "라디오 완료로 체크했어요 · 홈에도 표시됩니다" : "체크를 해제했어요", 2400);
        });
      })(btns[i]);
    }
    paint();
    window.addEventListener("fq:checks", paint);
  }

  function boot() {
    injectChip();
    paintChip();
    bindNet();
    bindRadioChecks();
    requestPersist();
    window.__fqDebug = { stage: "boot", err: "" };
    openDB().then(function () {
      window.__fqDebug.stage = "db-open";
      return countPending();
    }).then(function (n) {
      window.__fqDebug.stage = "count";
      countKnown = true;
      st.pending = n;
      emit();
      if (st.online) {
        window.__fqDebug.stage = "pull";
        pull().then(function () {
          window.__fqDebug.stage = "flush";
          flush();
        });
      }
    }).catch(function (e) {
      window.__fqDebug.err = String((e && e.message) || e || "boot");
      st.ready = true;
      st.error = "저장소 " + window.__fqDebug.err;
      emit();
      return countPending().then(function (n) { st.pending = n; emit(); });
    });
    // 30초마다: 온라인인데 못 보낸 것이 남아 있으면 다시 시도
    window.setInterval(function () {
      st.online = netOn();
      if (st.online && st.pending > 0 && !st.syncing) flush();
    }, 30000);
  }

  /* ── 공개 API ───────────────────────────────────────────── */
  var api = {
    build: BUILD,
    ready: function () { return openDB().then(function () { return true; }).catch(function () { return false; }); },
    state: state,
    enqueue: enqueue,
    flush: flush,
    pull: pull,
    toast: toast,
    todayKey: todayKey,
    uuid: uuid,
    /* 체크 */
    isDone: isDone,
    setDone: setDone,
    recordCheck: recordCheck,
    pullChecks: pull,
    docDoneToday: function (day) {
      var c = localChecks();
      return Object.keys(c).some(function (k) {
        var x = c[k];
        return x && x.kind === "doc" && x.day === day && x.on;
      });
    },
    /* 풀이 중 답안 */
    saveDraft: saveDraft,
    queueDraft: queueDraft,
    flushDrafts: flushDrafts,
    getDraft: getDraft,
    clearDraft: clearDraft,
    /* 공부시간 */
    saveTimerSession: function (minutes, day, sessionId, at) {
      var sid = sessionId || uuid();
      return enqueue("timer.session", {
        session_id: sid, day: day || todayKey(),
        minutes: Math.max(0, Math.round(Number(minutes) || 0)), at: at || now()
      }, { day: day || todayKey(), ts: at || now() });
    },
    /* 다운로드 */
    openDownloads: openDownloads,
    closeDownloads: closeDownloads,
    downloads: dlRecords,
    downloadItem: downloadItem,
    deleteItem: deleteItem,
    storageInfo: storageInfo,
    mediaManifest: fetchManifest,
    /* 기타 */
    snapPut: snapPut,
    snapGet: snapGet,
    onChange: function (fn) { if (typeof fn === "function") listeners.push(fn); }
  };

  window.FQOffline = api;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
