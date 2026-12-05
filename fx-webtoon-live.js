/* ============================================================
   예습 웹툰 — 연재·시안 하부탭 + 최신 회차 읽기 (fx-webtoon-live.js)
   ------------------------------------------------------------
   v2 (2026-12-05) — 사용자 요청: "웹툰 누르면 자꾸 시안으로 가는데,
   같은 선상에 두지 말고, '비공개'라는 말도 빼고, 시안은 하부탭으로."

   · 예습 웹툰(preview.html) 한 페이지 안에 하부탭 두 개를 둔다.
       [🎨 연재 웹툰]  ← 기본. 정적 회차(제5화)가 먼저 보인다.
                         저장소 webtoons/ 에 정식 연재분이 올라와 있으면
                         그 회차를 정적 회차 위에 그린다.
       [🖼️ 시안]      ← 요일별 A/B 시안(12-07~13)을 그린다.
   · 상단 전역 탭바와 회차 단추 줄에는 시안 항목을 두지 않는다.
   · 회차 구분 (index.json 항목):
       kind/type/series/category/status 가 serial·main·daily·official·
       published·연재·정식  → 연재
       위 값이 pilot·sample·draft·planned·시안 → 시안
       표시가 없으면 id 로 가른다 —
         YYYY-MM-DD-<요일 약어>-<a|b>  → 시안
         그 밖의 회차                    → 연재
       `_` 로 시작하는 항목(규격 샘플)은 어느 탭에도 올리지 않는다.
   · 이 기기의 localStorage["fx_private_gh_token"] 에 사용자가 한 번
     붙여 둔 GitHub 읽기 전용 토큰을 그대로 쓴다. 매번 넣지 않는다.
     토큰이 없거나 읽기에 실패하면 —
       연재 탭: 정적 회차 그대로 + 위쪽 안내 한 줄
       시안 탭: 연결 카드
   · 그림은 API 로 받아 blob → URL.createObjectURL 로 그리고,
     바이트는 Cache Storage("fx-private-webtoon-v2")에 남긴다.
     캐시 키에는 그 그림 파일의 blob sha(Contents API 폴더 목록)를 넣어,
     같은 파일명으로 그림이 교체되면 자동으로 새 바이트를 받는다.
   · 공개 저장소(fire-quiz)에는 그림·대사·작품명·작가명·토큰을 두지 않는다.
   ============================================================ */
(function () {
  "use strict";

  var OWNER = "insuyun0731";
  var REPO = "fire-study-private";
  var BRANCH = "main";
  var TOKEN_KEY = "fx_private_gh_token";
  var CACHE = "fx-private-webtoon-v2";
  var OLD_CACHES = ["fx-private-webtoon-v1"];
  var API_REPO = "https://api.github.com/repos/" + OWNER + "/" + REPO;
  var CONTENT = API_REPO + "/contents/";

  /* 탭별 DOM id — 두 탭이 같은 규격의 상자를 하나씩 가진다 */
  var TAB = {
    serial: {
      list: "serial", panel: "mvSerial", box: "pvSerialLive", stat: "pvSerialStatic",
      story: "pvSerialStory", end: "pvSerialEnd", navT: "pvSerialNavTop",
      navB: "pvSerialNavBottom", chips: "pvSerialChips", status: "pvSerialStatus",
      refresh: "pvSerialRefresh", note: "fxPvNote"
    },
    pilot: {
      list: "pilot", panel: "mvPilot", box: "pvPilotLive", stat: "",
      story: "pvPilotStory", end: "pvPilotEnd", navT: "pvPilotNavTop",
      navB: "pvPilotNavBottom", chips: "pvPilotChips", status: "pvPilotStatus",
      refresh: "pvPilotRefresh", gate: "fxPlGate"
    }
  };

  var S = {
    token: "",
    indexVer: "0",
    idxLoaded: false,
    indexPromise: null,
    eps: [],
    serial: [],
    pilot: [],
    tab: "serial",
    cur: { serial: "", pilot: "" },
    ready: { serial: false, pilot: false },
    tried: { serial: false, pilot: false },
    busy: { serial: false, pilot: false },
    ver: { serial: "0", pilot: "0" },
    sha: { serial: {}, pilot: {} },
    blobs: { serial: {}, pilot: {} },
    urls: { serial: [], pilot: [] },
    head: { serial: null, pilot: null },
    saved: null
  };

  var $ = function (id) { return document.getElementById(id); };
  function el(tag, cls) { var n = document.createElement(tag); if (cls) n.className = cls; return n; }
  function setText(sel, text) { var n = typeof sel === "string" ? $(sel) : sel; if (n) n.textContent = text == null ? "" : text; }
  function esc(t) {
    return String(t == null ? "" : t)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
  /* 저장소의 대사에 <br>·<b> 만 허용하고 나머지는 글자로 보여 준다 */
  function rich(t) {
    return esc(t)
      .replace(/&lt;br\s*\/?&gt;/gi, "<br>")
      .replace(/&lt;(\/?b)&gt;/gi, "<$1>")
      .replace(/\n/g, "<br>");
  }
  function toCss(v) {
    if (!v) return "";
    if (typeof v === "string") return v;
    var out = [];
    for (var k in v) {
      if (!Object.prototype.hasOwnProperty.call(v, k)) continue;
      var key = String(k).replace(/[A-Z]/g, function (c) { return "-" + c.toLowerCase(); });
      var val = v[k];
      if (val === null || val === undefined || val === "") continue;
      if (typeof val === "number") val = val + (key === "z-index" ? "" : "%");
      out.push(key + ":" + val);
    }
    return out.join(";");
  }
  function encPath(p) {
    return String(p).replace(/^\/+/, "").split("/").map(encodeURIComponent).join("/");
  }
  function pad2(n) { return (n < 10 ? "0" : "") + n; }
  function norm(v) { return String(v == null ? "" : v).trim().toLowerCase(); }

  /* ── 토큰 ─────────────────────────────────────────── */
  function getToken() { try { return localStorage.getItem(TOKEN_KEY) || ""; } catch (e) { return ""; } }
  function setToken(t) {
    try { if (t) localStorage.setItem(TOKEN_KEY, t); else localStorage.removeItem(TOKEN_KEY); } catch (e) {}
  }

  /* ── GitHub API ───────────────────────────────────── */
  function apiFetch(url, raw, token) {
    return fetch(url, {
      headers: {
        "Authorization": "Bearer " + token,
        "Accept": raw ? "application/vnd.github.raw" : "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
      },
      cache: "no-store"
    }).then(function (res) {
      if (res.ok) return res;
      var e = new Error("HTTP " + res.status);
      e.status = res.status;
      return res.text().then(function (t) {
        e.body = t;
        try { e.json = JSON.parse(t); } catch (x) {}
        throw e;
      }, function () { throw e; });
    });
  }

  function readJSON(path) {
    return apiFetch(CONTENT + encPath(path) + "?ref=" + BRANCH, true, S.token)
      .then(function (res) { return res.text(); })
      .then(function (txt) {
        try { return JSON.parse(txt); }
        catch (e) { throw new Error("JSON 형식이 아닙니다: " + path); }
      });
  }

  /* 폴더 목록에서 파일별 blob sha 를 받아 둔다 — 같은 이름으로 그림이
     교체되면 sha 가 달라져 캐시 키가 바뀐다(옛 바이트 재사용 방지). */
  function loadDirSha(tab, dir) {
    if (!dir) { S.sha[tab] = {}; return Promise.resolve({}); }
    return apiFetch(CONTENT + encPath(dir) + "?ref=" + BRANCH, false, S.token)
      .then(function (res) { return res.json(); })
      .then(function (list) {
        var map = {};
        (Array.isArray(list) ? list : []).forEach(function (f) {
          if (f && f.path && f.sha) map[String(f.path)] = String(f.sha);
        });
        S.sha[tab] = map;
        return map;
      })
      .catch(function () { S.sha[tab] = {}; return {}; });
  }

  function dropOldCaches() {
    if (!window.caches || !caches.keys) return;
    caches.keys().then(function (keys) {
      keys.forEach(function (k) {
        if (OLD_CACHES.indexOf(k) >= 0) caches.delete(k).catch(function () {});
      });
    }).catch(function () {});
  }

  function readBlob(tab, path) {
    var url = CONTENT + encPath(path) + "?ref=" + BRANCH;
    /* 그림 판본 = 파일 sha(있으면) · 없으면 회차 판본 문자열
       ⚠ 캐시 키는 반드시 **쿼리**로 넣는다. "#해시" 로 붙이면
       Cache API 가 URL 매칭에서 프래그먼트를 버려 같은 키가 되고, 그림을
       제자리에서 바꿔도 옛 바이트가 계속 나온다(2026-12-05 사용자 증상의 원인). */
    var ver = S.sha[tab][String(path)] || S.ver[tab];
    var key = url + "&fxv=" + encodeURIComponent(ver);
    if (S.blobs[tab][key]) return Promise.resolve(S.blobs[tab][key]);
    var cached = null;
    return Promise.resolve()
      .then(function () {
        if (!window.caches) return null;
        return caches.open(CACHE).then(function (c) { return c.match(key); });
      })
      .then(function (hit) { return hit ? hit.blob() : null; })
      .catch(function () { return null; })
      .then(function (blob) {
        if (blob) { cached = blob; return cached; }
        return apiFetch(url, true, S.token).then(function (res) { return res.blob(); });
      })
      .then(function (blob) {
        S.blobs[tab][key] = blob;
        if (!cached && window.caches) {
          caches.open(CACHE).then(function (c) {
            c.put(key, new Response(blob, {
              headers: { "Content-Type": blob.type || "application/octet-stream" }
            })).catch(function () {});
          }).catch(function () {});
        }
        return blob;
      });
  }

  function blobURL(tab, path) {
    return readBlob(tab, path).then(function (blob) {
      var u = URL.createObjectURL(blob);
      S.urls[tab].push(u);
      return u;
    });
  }

  function releaseURLs(tab) {
    (S.urls[tab] || []).forEach(function (u) { try { URL.revokeObjectURL(u); } catch (e) {} });
    S.urls[tab] = [];
  }

  function resolveSrc(base, src) {
    var s = String(src || "").replace(/^\.\//, "");
    if (!s) return "";
    if (/^webtoons\//.test(s) || /^https?:/.test(s)) return s;
    return base ? base + "/" + s : s;
  }

  /* ── 회차 구분 (연재 / 시안) ──────────────────────── */
  function kindOf(ep) {
    var tags = [ep.kind, ep.type, ep.series, ep.category, ep.status].map(norm);
    function has(set) {
      for (var i = 0; i < tags.length; i++) if (set.indexOf(tags[i]) >= 0) return true;
      return false;
    }
    if (has(["serial", "main", "daily", "official", "published", "연재", "정식"])) return "serial";
    if (has(["pilot", "sample", "draft", "planned", "시안"])) return "pilot";
    var id = String(ep.id || "");
    if (/^_/.test(id)) return "pilot";
    if (/(^|[-_])(serial|main|daily|official)([-_]|$)/i.test(id) || /연재|정식/.test(id)) return "serial";
    if (/^\d{4}-\d{2}-\d{2}-(mon|tue|wed|thu|fri|sat|sun)-[a-z0-9]+$/i.test(id)) return "pilot";
    return "serial";
  }

  function sortEps(list) {
    return list.slice().sort(function (a, b) {
      var ka = String(a.date || "") + "|" + String(a.order == null ? "" : pad2(a.order)) + "|" + String(a.id);
      var kb = String(b.date || "") + "|" + String(b.order == null ? "" : pad2(b.order)) + "|" + String(b.id);
      return ka < kb ? -1 : ka > kb ? 1 : 0;
    });
  }

  function indexOf(list, id) {
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return i;
    return -1;
  }

  /* 처음 열 때 펼 회차 = 가장 최근에 올라온(updated_at) 회차.
     발행 날짜가 앞선 회차를 나중에 올리면 날짜순만으로는 뒤로 밀리므로
     올린 시각을 먼저 보고, 같으면 날짜·순서가 뒤인 것을 고른다. */
  function newestId(list) {
    var best = null;
    list.forEach(function (e) {
      if (!best) { best = e; return; }
      var ua = String(e.updated_at || ""), ub = String(best.updated_at || "");
      if (ua > ub) { best = e; return; }
      if (ua === ub) {
        var ka = String(e.date || "") + "|" + pad2(e.order == null ? 0 : e.order);
        var kb = String(best.date || "") + "|" + pad2(best.order == null ? 0 : best.order);
        if (ka > kb) best = e;
      }
    });
    return best ? best.id : (list.length ? list[list.length - 1].id : "");
  }

  /* ── 안내·상태 ─────────────────────────────────────── */
  function setStatus(tab, msg) {
    var n = $(TAB[tab].status);
    if (!n) return;
    if (!msg) { n.hidden = true; n.textContent = ""; return; }
    n.hidden = false; n.textContent = msg;
  }

  function setNote(msg, open) {
    var note = $(TAB.serial.note);
    if (!note) return;
    note.hidden = false;
    setText("fxPvNoteMsg", msg ? "· " + msg : "");
    if (open) {
      var d = note.querySelector("details");
      if (d) d.open = true;
    }
  }
  function hideNote() { var n = $(TAB.serial.note); if (n) n.hidden = true; }

  function showGate(msg) {
    var g = $(TAB.pilot.gate);
    if (g) g.hidden = false;
    var live = $(TAB.pilot.box);
    if (live) live.hidden = true;
    if (msg != null) {
      var m = $("fxPlMsg");
      if (m) {
        m.className = "fx-pv-msg" + (msg && msg.charAt(0) === "!" ? " ok" : "");
        m.textContent = msg && msg.charAt(0) === "!" ? msg.slice(1) : msg;
      }
    }
  }

  function errText(err) {
    var s = err && err.status;
    if (s === 401) return "토큰이 올바르지 않거나 만료되었습니다(401). 아래에서 새 토큰을 연결해 주세요.";
    if (s === 403) return "권한이 없거나 호출 한도를 넘었습니다(403). 토큰의 Contents 권한(Read-only)을 확인해 주세요.";
    if (s === 404) return "저장소의 파일을 찾을 수 없습니다(404). 토큰의 저장소 선택을 확인해 주세요.";
    if (err && err.message) return err.message;
    return "회차를 불러오지 못했습니다.";
  }

  function applyHeader(tab) {
    var h = S.head[tab] || S.head.serial;
    if (!h) return;
    setText("roundBadge", h.badge);
    setText("syncStatus", h.sync);
    document.title = h.title;
  }

  function rememberHeader(tab, badge, sync, title) {
    S.head[tab] = { badge: badge, sync: sync, title: title };
    setText("roundBadge", badge);
    setText("syncStatus", sync);
    document.title = title;
  }

  /* ── 저장소 목록 ───────────────────────────────────── */
  function ensureIndex() {
    if (S.idxLoaded) return Promise.resolve(S.eps);
    if (S.indexPromise) return S.indexPromise;
    S.indexPromise = loadIndex().then(function (x) {
      S.indexPromise = null;
      return x;
    }, function (e) {
      S.indexPromise = null;
      throw e;
    });
    return S.indexPromise;
  }

  function loadIndex() {
    return readJSON("webtoons/index.json").then(function (idx) {
      S.indexVer = String(idx.updated_at || idx.version || "0");
      var all = (idx.episodes || []).map(function (e) {
        return typeof e === "string" ? { id: e } : (e || {});
      }).filter(function (e) {
        var st = norm(e.status);
        return st !== "sample" && !/^_/.test(String(e.id || ""));
      });
      S.eps = sortEps(all);
      S.serial = S.eps.filter(function (e) { return kindOf(e) === "serial"; });
      S.pilot = S.eps.filter(function (e) { return kindOf(e) === "pilot"; });
      S.idxLoaded = true;
      updateCount();
      return S.eps;
    });
  }

  function updateCount() {
    var em = document.querySelector('[data-wt-tab="pilot"] em');
    if (!em) return;
    var n = S.pilot.length;
    em.textContent = n ? String(n) : "";
    em.hidden = !n;
  }

  /* ── 그림 불러오기 (동시 4장) ─────────────────────── */
  function loadImages(tab, items, onProgress) {
    return new Promise(function (resolve) {
      var i = 0, active = 0, done = 0, MAX = 4, failed = 0;
      if (!items.length) return resolve({ failed: 0 });
      function tick() { if (onProgress) onProgress(done, items.length, failed); }
      function next() {
        while (active < MAX && i < items.length) {
          (function (it) {
            active++;
            blobURL(tab, it.path)
              .then(function (u) { it.img.src = u; })
              .catch(function () { failed++; it.img.classList.add("fx-pv-imgfail"); it.img.alt = "그림을 불러오지 못했습니다"; })
              .then(function () {
                active--; done++; tick();
                if (done >= items.length) resolve({ failed: failed });
                else next();
              });
          })(items[i++]);
        }
      }
      next();
    });
  }

  function actRow(a) {
    var d = el("div", "wt-act");
    var s = el("span"); s.textContent = a.label || "";
    var b = el("b"); b.textContent = a.title || "";
    var i = el("i");
    d.appendChild(s); d.appendChild(b); d.appendChild(i);
    return d;
  }

  function navInner(prev, next, tab) {
    var h = "";
    if (prev) {
      h += '<a class="ep-nav-link" data-ep="' + esc(prev.id) + '" data-tab="' + tab + '" href="?ep=' + encodeURIComponent(prev.id) + '">← 이전 화 · ' +
           esc(prev.title || prev.chip || prev.id) + '</a>';
    } else {
      h += '<span class="ep-nav-ghost"></span>';
    }
    if (next) {
      h += '<a class="ep-nav-link" data-ep="' + esc(next.id) + '" data-tab="' + tab + '" href="?ep=' + encodeURIComponent(next.id) + '">다음 화 · ' +
           esc(next.title || next.chip || next.id) + ' →</a>';
    }
    return h;
  }

  /* ── 한 화 그리기 ─────────────────────────────────── */
  function render(tab, ep, epPath, prev, next, scrollTop) {
    var conf = TAB[tab];
    releaseURLs(tab);
    var base = epPath.replace(/\/[^\/]*$/, "");
    var cover = ep.cover || {};
    var coverSrc = typeof cover === "string" ? cover : cover.src;

    var story = $(conf.story);
    var frag = document.createDocumentFragment();
    var items = [];

    /* 표지 */
    if (coverSrc) {
      var fig = el("figure", "wt-cut wt-cover");
      fig.id = "cover-" + tab;
      var cimg = el("img");
      cimg.width = cover.width || 780;
      cimg.height = cover.height || 1040;
      cimg.alt = cover.alt || "";
      cimg.setAttribute("fetchpriority", "high");
      var scrim = el("div", "cover-scrim");
      var cin = el("div", "cover-in");
      var kick = el("span", "cover-kicker");
      kick.textContent = cover.kicker || ep.kicker || "예습 웹툰";
      var h1 = el("h1");
      h1.innerHTML = rich(cover.title || ep.title || "");
      cin.appendChild(kick);
      cin.appendChild(h1);
      if (ep.subtitle) { var sub = el("p", "cover-sub"); sub.textContent = ep.subtitle; cin.appendChild(sub); }
      if (ep.byline) { var by = el("p", "cover-by"); by.textContent = ep.byline; cin.appendChild(by); }
      fig.appendChild(cimg);
      fig.appendChild(scrim);
      fig.appendChild(cin);
      frag.appendChild(fig);
      items.push({ img: cimg, path: resolveSrc(base, coverSrc) });
    }

    /* 컷 */
    (ep.cuts || []).forEach(function (cut, idx) {
      if (cut.act) frag.appendChild(actRow(cut.act));
      var sec = el("section", "wt-page");
      sec.id = tab + "-" + (cut.id || ("cut-" + pad2(idx + 1)));
      var box = el("div", "wt-cut");
      var img = el("img");
      img.width = cut.width || 780;
      img.height = cut.height || 1040;
      img.alt = cut.alt || "";
      img.loading = idx < 3 ? "eager" : "lazy";
      img.decoding = "async";
      box.appendChild(img);
      (cut.narrations || []).forEach(function (n) {
        var p = el("p", "wt-narr");
        p.innerHTML = rich(n.text);
        var st = toCss(n.style);
        if (st) p.setAttribute("style", st);
        box.appendChild(p);
      });
      (cut.bubbles || []).forEach(function (b) {
        var d = el("div", "wt-b " + (b.cls || "t-dc"));
        d.innerHTML = rich(b.text);
        if (b.speaker) d.setAttribute("data-speaker", b.speaker);
        if (b.head) d.setAttribute("data-head", b.head);
        var st = toCss(b.style);
        if (st) d.setAttribute("style", st);
        box.appendChild(d);
      });
      sec.appendChild(box);
      frag.appendChild(sec);
      items.push({ img: img, path: resolveSrc(base, cut.src) });
    });

    story.innerHTML = "";
    story.appendChild(frag);

    /* 마무리 카드 */
    var end = $(conf.end);
    var endHTML = "";
    if (ep.standard || ep.next_ep || ep.credits) {
      endHTML += '<article class="card">';
      if (ep.standard) endHTML += '<h2>이 화에 쓴 기준</h2><p>' + rich(ep.standard) + '</p>';
      if (ep.standard_src) endHTML += '<p class="src">' + rich(ep.standard_src) + '</p>';
      if (ep.next_ep) endHTML += '<div class="next-ep">' + rich(ep.next_ep) + '</div>';
      if (ep.credits) endHTML += '<p class="src">' + rich(ep.credits) + '</p>';
      endHTML += '</article>';
    }
    end.innerHTML = endHTML;
    end.hidden = !endHTML;

    /* 앞뒤 회차 */
    var canNav = !!(prev || next);
    $(conf.navT).hidden = !canNav;
    $(conf.navB).hidden = !canNav;
    if (canNav) {
      var inner = navInner(prev, next, tab);
      $(conf.navT).innerHTML = inner;
      $(conf.navB).innerHTML = inner;
    }

    /* 머리말 */
    var total = (ep.cuts || []).length;
    var badge = ep.roundBadge || (ep.date ? ep.date + " · " + (ep.title || "") : ep.id);
    var sync = (tab === "pilot" ? "🖼️ " : "🎬 ") + total + "컷";
    var title = "🎨 예습 웹툰 · " + (tab === "pilot" ? "시안 · " : "") + (ep.title || ep.id);
    rememberHeader(tab, badge, sync, title);
    renderChips(tab);
    updateCount();

    setStatus(tab, "그림 불러오는 중… 0/" + items.length);
    loadImages(tab, items, function (done, all, failed) {
      if (done < all) setStatus(tab, "그림 불러오는 중… " + done + "/" + all);
      else if (failed) setStatus(tab, failed + "장을 불러오지 못했습니다. '그림 새로고침'을 눌러 보세요.");
      else setStatus(tab, "");
    }).then(function (r) {
      if (!r.failed) setStatus(tab, "");
    });

    if (scrollTop) { try { window.scrollTo(0, 0); } catch (e) {} }
  }

  function renderChips(tab) {
    var row = $(TAB[tab].chips);
    if (!row) return;
    var list = S[TAB[tab].list];
    while (row.children.length > 1) row.removeChild(row.lastChild);
    list.forEach(function (ep) {
      var label = ep.chip || (ep.date ? String(ep.date).slice(5) : ep.id);
      var node;
      if (ep.id === S.cur[tab]) {
        node = el("span", "nav-badge active");
        node.setAttribute("aria-current", "page");
        node.title = ep.title || ep.id;
        node.innerHTML = esc(label) + ' <span class="now">지금</span>';
      } else {
        node = el("a", "nav-badge");
        node.href = "?ep=" + encodeURIComponent(ep.id);
        node.dataset.ep = ep.id;
        node.dataset.tab = tab;
        node.title = ep.title || ep.id;
        node.textContent = label;
      }
      row.appendChild(node);
    });
    row.hidden = list.length < 2;
    try {
      var act = row.querySelector(".nav-badge.active");
      row.scrollLeft = act ? Math.max(0, act.offsetLeft - 10) : row.scrollWidth;
    } catch (e) {}
  }

  /* ── 회차 열기 ────────────────────────────────────── */
  function epPathOf(entry) {
    var p = entry.episode ? String(entry.episode).replace(/^\/+/, "") : "";
    if (!p) p = entry.id + "/episode.json";
    if (p.indexOf("webtoons/") !== 0) p = "webtoons/" + p;
    return p;
  }

  function showLive(tab) {
    var conf = TAB[tab];
    if (conf.stat) { var st = $(conf.stat); if (st) st.hidden = true; }
    if (conf.note) hideNote();
    if (conf.gate) { var g = $(conf.gate); if (g) g.hidden = true; }
    var box = $(conf.box);
    if (box) box.hidden = false;
  }

  function openEp(tab, id, scrollTop) {
    var conf = TAB[tab];
    var list = S[conf.list];
    if (!list.length) { failTab(tab, ""); return; }
    var i = indexOf(list, id);
    if (i < 0) i = indexOf(list, newestId(list));
    if (i < 0) i = list.length - 1;
    var entry = list[i];
    var path = epPathOf(entry);
    var dir = path.replace(/\/[^\/]*$/, "");
    S.busy[tab] = true;
    /* 그림 sha 를 못 받는 경우를 대비한 회차 판본 키 */
    S.ver[tab] = [S.indexVer || "0", entry.revision || "", entry.updated_at || ""].join("|");
    var ready;
    if (entry.cuts && entry.cuts.length) ready = Promise.resolve(entry);
    else ready = readJSON(path);
    Promise.all([ready, loadDirSha(tab, dir)]).then(function (both) {
      var ep = both[0] || {};
      S.busy[tab] = false;
      S.ready[tab] = true;
      S.cur[tab] = ep.id || entry.id;
      showLive(tab);
      render(tab, ep, path, list[i - 1], list[i + 1], scrollTop);
      syncURL();
    }).catch(function (err) {
      S.busy[tab] = false;
      failTab(tab, errText(err));
    });
  }

  function failTab(tab, msg) {
    var conf = TAB[tab];
    S.ready[tab] = false;
    if (tab === "serial") {
      var box = $(conf.box); if (box) box.hidden = true;
      var st = $(conf.stat); if (st) st.hidden = false;
      setStatus("serial", "");
      S.cur.serial = "";
      applyHeader("serial");
      setNote(msg || "연재 회차를 불러오지 못했습니다.", !!msg);
      syncURL();
    } else {
      showGate(msg || "회차를 불러오지 못했습니다.");
    }
  }

  function ensureSerial(ep) {
    if (!S.token) { setNote("연결하면 오늘 연재분이 이 화면에 바로 표시됩니다."); return; }
    if (S.tried.serial) {
      if (ep && indexOf(S.serial, ep) >= 0) openEp("serial", ep, true);
      return;
    }
    S.tried.serial = true;
    if (!S.serial.length) {
      setNote("아직 오늘 연재분이 올라오지 않아 12-05 회차를 보여 줍니다.");
      return;
    }
    var id = (ep && indexOf(S.serial, ep) >= 0) ? ep : newestId(S.serial);
    openEp("serial", id, false);
  }

  function ensurePilot(ep) {
    if (!S.token) { showGate(""); return; }
    if (S.tried.pilot) {
      if (ep && indexOf(S.pilot, ep) >= 0) openEp("pilot", ep, true);
      return;
    }
    S.tried.pilot = true;
    if (!S.pilot.length) {
      showGate("!시안이 아직 올라오지 않았습니다. 저장소에 시안 회차를 올리면 이 탭에 바로 나타납니다.");
      return;
    }
    var id = (ep && indexOf(S.pilot, ep) >= 0) ? ep : newestId(S.pilot);
    openEp("pilot", id, false);
  }

  /* ── 탭 ──────────────────────────────────────────── */
  function query() {
    var out = { tab: "", ep: "" };
    try {
      var q = new URLSearchParams(location.search);
      out.tab = q.get("tab") || "";
      out.ep = q.get("ep") || "";
    } catch (e) {}
    return out;
  }

  function syncURL() {
    var tab = S.tab;
    var id = S.cur[tab] || "";
    var q;
    try { q = new URLSearchParams(location.search); } catch (e) { return; }
    if (tab === "pilot") q.set("tab", "pilot"); else q.delete("tab");
    if (id) q.set("ep", id); else q.delete("ep");
    var qs = q.toString();
    try {
      history.replaceState(history.state, "", location.pathname + (qs ? "?" + qs : "") + location.hash);
    } catch (e) {}
  }

  function setTab(tab, opts) {
    opts = opts || {};
    if (tab !== "pilot") tab = "serial";
    S.tab = tab;
    document.body.classList.toggle("fx-tab-pilot", tab === "pilot");
    document.body.classList.toggle("fx-tab-serial", tab === "serial");

    var btns = document.querySelectorAll("[data-wt-tab]");
    for (var i = 0; i < btns.length; i++) {
      var on = btns[i].getAttribute("data-wt-tab") === tab;
      btns[i].classList.toggle("on", on);
      btns[i].setAttribute("aria-selected", on ? "true" : "false");
      btns[i].setAttribute("tabindex", on ? "0" : "-1");
    }
    var sp = $(TAB.serial.panel), pp = $(TAB.pilot.panel);
    if (sp) sp.hidden = tab !== "serial";
    if (pp) pp.hidden = tab !== "pilot";
    applyHeader(tab);
    syncURL();
    if (!opts.silent) { try { window.scrollTo(0, 0); } catch (e) {} }
    if (!opts.noActivate) activate(tab, opts.ep || "");
  }

  function activate(tab, ep) {
    if (!S.token) {
      if (tab === "serial") {
        var note = $(TAB.serial.note);
        if (note && note.hidden) setNote("연결하면 오늘 연재분이 이 화면에 바로 표시됩니다.");
      } else {
        showGate("");
      }
      return;
    }
    if (!ep) {
      if (tab === "serial" && S.ready.serial) return;
      if (tab === "pilot" && S.ready.pilot) return;
      if (tab === "serial" && S.tried.serial && !S.ready.serial) return;
      if (tab === "pilot" && S.tried.pilot && !S.ready.pilot) return;
    }
    var go = function () { if (tab === "serial") ensureSerial(ep); else ensurePilot(ep); };
    if (S.idxLoaded) { go(); return; }
    ensureIndex().then(go).catch(function (err) {
      if (tab === "serial") { S.tried.serial = true; setNote(errText(err), true); }
      else { S.tried.pilot = true; showGate(errText(err)); }
    });
  }

  /* ── 그림 새로고침 ────────────────────────────────── */
  function refreshTab(tab, btn) {
    if (S.busy[tab]) return;
    btn.disabled = true;
    btn.textContent = "지우는 중…";
    S.blobs[tab] = {};
    releaseURLs(tab);
    setStatus(tab, "그림 캐시를 지우는 중…");
    var jobs = [];
    if (window.caches && caches.delete) {
      jobs.push(caches.delete(CACHE));
      OLD_CACHES.forEach(function (k) { jobs.push(caches.delete(k)); });
    }
    Promise.all(jobs.map(function (p) { return p && p.catch ? p.catch(function () {}) : p; }))
      .then(function () {
        setStatus(tab, "저장소에서 다시 받는 중…");
        S.tried[tab] = false;
        S.ready[tab] = false;
        return ensureIndex();
      })
      .then(function () {
        if (tab === "serial") ensureSerial(S.cur.serial);
        else ensurePilot(S.cur.pilot);
      })
      .catch(function (err) {
        if (tab === "serial") setNote(errText(err), true);
        else showGate(errText(err));
      })
      .then(function () {
        btn.disabled = false;
        btn.textContent = "🔄 그림 새로고침";
      });
  }

  /* ── 이벤트 ───────────────────────────────────────── */
  function bindTabs() {
    var btns = document.querySelectorAll("[data-wt-tab]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function (ev) {
        var t = ev.currentTarget.getAttribute("data-wt-tab");
        setTab(t, {});
      });
    }
  }

  function bindRefresh() {
    ["serial", "pilot"].forEach(function (tab) {
      var btn = $(TAB[tab].refresh);
      if (!btn) return;
      btn.addEventListener("click", function () { refreshTab(tab, btn); });
    });
  }

  document.addEventListener("click", function (ev) {
    var a = ev.target.closest ? ev.target.closest("[data-ep]") : null;
    if (!a) return;
    var id = a.getAttribute("data-ep");
    if (!id) return;
    ev.preventDefault();
    var tab = a.getAttribute("data-tab") || S.tab;
    if (tab !== "pilot") tab = "serial";
    if (S.tab !== tab) setTab(tab, { ep: id, silent: true });
    else openEp(tab, id, true);
  });

  window.addEventListener("popstate", function () {
    var q = query();
    var tab = q.tab === "pilot" ? "pilot" : "serial";
    if (tab !== S.tab) setTab(tab, { ep: q.ep, silent: true });
    else if (q.ep && q.ep !== S.cur[tab]) openEp(tab, q.ep, true);
  });

  /* ── 토큰 연결 (연재 안내 · 시안 카드) ─────────────── */
  function bindConnect(prefix, tab) {
    var saveBtn = $(prefix + "Save");
    if (!saveBtn) return;
    var msg = $(prefix + "Msg");
    function say(text, ok) {
      if (!msg) return;
      msg.className = "fx-pv-msg" + (ok ? " ok" : "");
      msg.textContent = text || "";
    }
    function connect() {
      var raw = String(($(prefix + "Token") || {}).value || "").trim();
      if (!raw) return say("토큰을 붙여넣어 주세요.");
      if (!/^(github_pat_[A-Za-z0-9_]+|ghp_[A-Za-z0-9]{20,})$/.test(raw)) {
        return say("github_pat_… 또는 ghp_… 로 시작하는 값을 그대로 붙여넣어 주세요.");
      }
      saveBtn.disabled = true;
      saveBtn.textContent = "확인 중…";
      say("");
      apiFetch(API_REPO, false, raw).then(function (res) { return res.json(); }).then(function (repo) {
        if (!repo || repo.full_name !== OWNER + "/" + REPO) throw new Error("다른 저장소 토큰입니다.");
        if (repo.private !== true) throw new Error("이 저장소에 접근할 수 없습니다. 토큰의 저장소 선택을 확인해 주세요.");
        setToken(raw);
        say("연결되었습니다. 여는 중…", true);
        setTimeout(function () { location.reload(); }, 400);
      }).catch(function (err) {
        saveBtn.disabled = false;
        saveBtn.textContent = "연결하기";
        var s = err && err.status;
        if (s === 401) say("토큰이 올바르지 않거나 만료되었습니다(401).");
        else if (s === 403) say("권한이 없습니다(403). Contents: Read-only 인지 확인해 주세요.");
        else if (s === 404 || (err && /다른 저장소/.test(err.message))) say("저장소를 읽을 수 없습니다. Repository access 선택을 확인해 주세요.");
        else say((err && err.message) || "확인하지 못했습니다. 다시 시도해 주세요.");
      });
    }
    saveBtn.addEventListener("click", connect);
    var input = $(prefix + "Token");
    if (input) input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") { ev.preventDefault(); connect(); }
    });
  }

  /* ── 시작 ─────────────────────────────────────────── */
  function boot() {
    if (!$("mvSerial") || !$("mvPilot")) return;

    S.saved = {
      badge: ($("roundBadge") || {}).textContent || "",
      sync: ($("syncStatus") || {}).textContent || "",
      title: document.title
    };
    S.head.serial = { badge: S.saved.badge, sync: S.saved.sync, title: S.saved.title };
    S.head.pilot = {
      badge: "시안 · 요일별 A/B",
      sync: "🖼️ 시안",
      title: "🎨 예습 웹툰 · 시안"
    };

    S.token = getToken();
    dropOldCaches();

    bindTabs();
    bindRefresh();
    bindConnect("fxPv", "serial");
    bindConnect("fxPl", "pilot");

    var q = query();
    var tab = q.tab === "pilot" ? "pilot" : "serial";
    setTab(tab, { silent: true, noActivate: true });

    if (!S.token) {
      setNote("연결하면 오늘 연재분이 이 화면에 바로 표시됩니다.");
      showGate("");
      var m = $("fxPlMsg");
      if (m) { m.className = "fx-pv-msg"; m.textContent = ""; }
      return;
    }
    ensureIndex().then(function () {
      activate(tab, q.ep);
    }).catch(function (err) {
      if (tab === "serial") { S.tried.serial = true; setNote(errText(err), true); }
      else { S.tried.pilot = true; showGate(errText(err)); }
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
