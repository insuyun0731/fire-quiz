/* ============================================================
   예습 웹툰 — 이 탭에서 비공개 최신 회차까지 (fx-webtoon-live.js)
   ------------------------------------------------------------
   · 확정 내용: 2026-12-05, 사용자가 예습 웹툰 탭(preview.html)
     하나에서 최신 회차를 보기를 원했다. 별도 뷰어를 열지 않는다.
   · 공개 저장소(fire-quiz)에는 그림·대사·작품명·작가명·토큰을 두지
     않는다. 이 파일에는 "비공개 작업실에서 읽어 오는 코드"만 있다.
   · 이 기기의 localStorage["fx_private_gh_token"] 에 사용자가 한 번
     붙여 둔 GitHub 읽기 전용 토큰을 그대로 쓴다. 매번 넣지 않는다.
   · 토큰이 없거나 읽기에 실패하면, 페이지에 이미 박혀 있는 정적 회차를
     그대로 보여 주고 위쪽에 조용한 안내 한 줄만 남긴다.
     (기존 방문자 경험을 깨지 않는다)
   · 그림은 API 로 받아 blob → URL.createObjectURL 로 그리고,
     바이트는 Cache Storage("fx-private-webtoon-v2")에 남긴다.
     캐시 키에는 그 그림 파일의 blob sha(Contents API 폴더 목록)를 넣어,
     같은 파일명으로 그림이 교체되면 자동으로 새 바이트를 받는다.
     (예전 v1 캐시는 열 때 지운다)
   · 렌더링 DOM 규격은 preview-private.html 과 같다 —
     .wt-page · .wt-cut · .wt-b(말풍선) · .wt-narr(나레이션) ·
     .wt-act · .wt-end(기준·이력) · .ep-nav(앞뒤 회차) · .arch-row(회차 칩)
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

  var S = {
    token: "",
    ver: "0",
    eps: [],
    curId: "",
    urls: [],
    blobs: {},
    sha: {},
    globalVer: "0",
    busy: false,
    live: false,
    box: null,
    note: null,
    archRow: null,
    saved: { badge: "", sync: "", title: "" }
  };

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  function el(tag, cls) { var n = document.createElement(tag); if (cls) n.className = cls; return n; }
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
  function loadDirSha(dir) {
    if (!dir) { S.sha = {}; return Promise.resolve({}); }
    return apiFetch(CONTENT + encPath(dir) + "?ref=" + BRANCH, false, S.token)
      .then(function (res) { return res.json(); })
      .then(function (list) {
        var map = {};
        (Array.isArray(list) ? list : []).forEach(function (f) {
          if (f && f.path && f.sha) map[String(f.path)] = String(f.sha);
        });
        S.sha = map;
        return map;
      })
      .catch(function () { S.sha = {}; return {}; });
  }

  function dropOldCaches() {
    if (!window.caches || !caches.keys) return;
    caches.keys().then(function (keys) {
      keys.forEach(function (k) {
        if (OLD_CACHES.indexOf(k) >= 0) caches.delete(k).catch(function () {});
      });
    }).catch(function () {});
  }

  function readBlob(path) {
    var url = CONTENT + encPath(path) + "?ref=" + BRANCH;
    /* 그림 판본 = 파일 sha(있으면) · 없으면 회차 판본 문자열
       ⚠ 캐시 키는 반드시 **쿼리**로 넣는다. "#해시" 로 붙이면
       Cache API 가 URL 매칭에서 프래그먼트를 버려 같은 키가 되고, 그림을
       제자리에서 바꿔도 옛 바이트가 계속 나온다(2026-12-05 사용자 증상의 원인). */
    var ver = S.sha[String(path)] || S.ver;
    var key = url + "&fxv=" + encodeURIComponent(ver);
    if (S.blobs[key]) return Promise.resolve(S.blobs[key]);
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
        S.blobs[key] = blob;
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

  function blobURL(path) {
    return readBlob(path).then(function (blob) {
      var u = URL.createObjectURL(blob);
      S.urls.push(u);
      return u;
    });
  }

  function releaseURLs() {
    S.urls.forEach(function (u) { try { URL.revokeObjectURL(u); } catch (e) {} });
    S.urls = [];
  }

  function resolveSrc(base, src) {
    var s = String(src || "").replace(/^\.\//, "");
    if (!s) return "";
    if (/^webtoons\//.test(s) || /^https?:/.test(s)) return s;
    return base ? base + "/" + s : s;
  }

  /* ── 안내 줄(정적 모드에서만 보인다) ───────────────── */
  function setNote(msg, open) {
    if (!S.note) return;
    if (S.live) { hideNote(); return; }
    S.note.hidden = false;
    var m = $("#fxPvNoteMsg");
    if (m) m.textContent = msg ? "· " + msg : "";
    if (open) {
      var d = S.note.querySelector("details");
      if (d) d.open = true;
    }
  }
  function hideNote() { if (S.note) S.note.hidden = true; }

  function statusEl() { return $("#fxPvStatus"); }
  function setStatus(msg) {
    var n = statusEl();
    if (!n) return;
    if (!msg) { n.hidden = true; n.textContent = ""; return; }
    n.hidden = false; n.textContent = msg;
  }

  /* ── 화면 틀 만들기 ───────────────────────────────── */
  function buildShell(main) {
    var badge = "#roundBadge", sync = "#syncStatus";
    S.saved.badge = ($(badge) && $(badge).textContent) || "";
    S.saved.sync = ($(sync) && $(sync).textContent) || "";
    S.saved.title = document.title;

    /* 안내 — 접힌 한 줄. 펼치면 토큰 붙여넣기와 전용 뷰어 링크 */
    var note = el("section", "fx-pv-note");
    note.id = "fxPvNote";
    note.hidden = true;
    note.innerHTML =
      '<details>' +
        '<summary><span aria-hidden="true">🔒</span> <b>비공개 최신 회차 보기</b> <span class="fx-pv-note-msg" id="fxPvNoteMsg"></span></summary>' +
        '<div class="fx-pv-note-body">' +
          '<p>비공개 작업실에 올라온 회차를 <b>이 탭에서 그대로</b> 읽습니다. ' +
            '이 기기에 <b>읽기 전용 토큰</b>을 한 번 연결해 두면 다음부터는 바로 열립니다. ' +
            '토큰은 이 브라우저에만 저장되고 <b>api.github.com</b> 에만 보냅니다.</p>' +
          '<div class="fx-pv-tokrow">' +
            '<input id="fxPvToken" type="password" inputmode="text" autocomplete="off" spellcheck="false" placeholder="github_pat_… (읽기 전용)" aria-label="GitHub 읽기 전용 토큰" />' +
            '<button type="button" id="fxPvSave">연결하기</button>' +
          '</div>' +
          '<p class="fx-pv-msg" id="fxPvMsg" role="status" aria-live="polite"></p>' +
          '<p class="fx-pv-more"><a href="preview-private.html">🔒 비공개 전용 뷰어로 열기</a> — 토큰 발급 단계가 적힌 화면입니다.</p>' +
        '</div>' +
      '</details>';
    main.insertBefore(note, main.firstChild);
    S.note = note;

    /* 비공개 회차가 그려질 자리 (정적 회차와 공존, 필요할 때만 보인다) */
    var box = el("div");
    box.id = "pvLive";
    box.hidden = true;
    box.innerHTML =
      '<div class="fx-pv-livebar">' +
        '<span class="fx-pv-status" id="fxPvStatus" hidden></span>' +
        '<button type="button" class="fx-pv-clear" id="fxPvClear" title="캐시에 남은 그림을 지우고 비공개 저장소에서 다시 받습니다">🔄 그림 새로고침</button>' +
      '</div>' +
      '<nav class="ep-nav ep-nav--top" id="pvNavTop" aria-label="회차 이동" hidden></nav>' +
      '<div id="pvStory"></div>' +
      '<section class="wt-end" id="pvEnd" hidden></section>' +
      '<nav class="ep-nav" id="pvNavBottom" aria-label="회차 이동" hidden></nav>';
    main.appendChild(box);
    S.box = box;

    /* 회차 칩 줄 — 정적 '발행호' 줄 아래에 따로 붙인다 */
    var row = el("div", "arch-row arch-row--live");
    row.id = "pvArchRow";
    row.setAttribute("role", "navigation");
    row.setAttribute("aria-label", "비공개 회차 이동");
    row.hidden = true;
    row.innerHTML = '<span class="lbl">비공개</span>';
    var staticRow = document.querySelector("body > .arch-row") || $(".arch-row", main);
    if (staticRow && staticRow.parentNode) staticRow.parentNode.insertBefore(row, staticRow.nextSibling);
    else main.parentNode.insertBefore(row, main);
    S.archRow = row;
  }

  /* ── 발행호 칩 ────────────────────────────────────── */
  function renderChips() {
    var row = S.archRow;
    if (!row) return;
    while (row.children.length > 1) row.removeChild(row.lastChild);
    S.eps.forEach(function (ep) {
      var label = ep.chip || (ep.date ? String(ep.date).slice(5) : ep.id);
      var node;
      if (ep.id === S.curId) {
        node = el("span", "nav-badge active");
        node.setAttribute("aria-current", "page");
        node.title = ep.title || ep.id;
        node.innerHTML = esc(label) + ' <span class="now">지금</span>';
      } else {
        node = el("a", "nav-badge");
        node.href = "?ep=" + encodeURIComponent(ep.id);
        node.dataset.ep = ep.id;
        node.title = ep.title || ep.id;
        node.textContent = label;
      }
      row.appendChild(node);
    });
    row.hidden = !S.eps.length;
    try {
      var act = row.querySelector(".nav-badge.active");
      row.scrollLeft = act ? Math.max(0, act.offsetLeft - 10) : row.scrollWidth;
    } catch (e) {}
  }

  function navInner(prev, next) {
    var h = "";
    if (prev) {
      h += '<a class="ep-nav-link" data-ep="' + esc(prev.id) + '" href="?ep=' + encodeURIComponent(prev.id) + '">← 이전 화 · ' +
           esc(prev.title || prev.chip || prev.id) + '</a>';
    } else {
      h += '<span class="ep-nav-ghost"></span>';
    }
    if (next) {
      h += '<a class="ep-nav-link" data-ep="' + esc(next.id) + '" href="?ep=' + encodeURIComponent(next.id) + '">다음 화 · ' +
           esc(next.title || next.chip || next.id) + ' →</a>';
    }
    return h;
  }

  function navSet(prev, next) {
    var t = $("#pvNavTop"), b = $("#pvNavBottom");
    if (t) t.innerHTML = navInner(prev, next);
    if (b) b.innerHTML = navInner(prev, next);
  }

  function indexOf(id) {
    for (var i = 0; i < S.eps.length; i++) if (S.eps[i].id === id) return i;
    return -1;
  }

  /* ── 그림 불러오기 (동시 4장) ─────────────────────── */
  function loadImages(items, onProgress) {
    return new Promise(function (resolve) {
      var i = 0, active = 0, done = 0, MAX = 4, failed = 0;
      if (!items.length) return resolve({ failed: 0 });
      function tick() { if (onProgress) onProgress(done, items.length, failed); }
      function next() {
        while (active < MAX && i < items.length) {
          (function (it) {
            active++;
            blobURL(it.path)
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

  /* ── 한 화 그리기 ─────────────────────────────────── */
  function render(ep, epPath, prev, next, scrollTop) {
    releaseURLs();
    var base = epPath.replace(/\/[^\/]*$/, "");
    var cover = ep.cover || {};
    var coverSrc = typeof cover === "string" ? cover : cover.src;

    var story = $("#pvStory");
    var frag = document.createDocumentFragment();
    var items = [];

    /* 표지 */
    if (coverSrc) {
      var fig = el("figure", "wt-cut wt-cover");
      fig.id = "cover";
      var cimg = el("img");
      cimg.width = cover.width || 780;
      cimg.height = cover.height || 1040;
      cimg.alt = cover.alt || "";
      cimg.setAttribute("fetchpriority", "high");
      var scrim = el("div", "cover-scrim");
      var cin = el("div", "cover-in");
      var kick = el("span", "cover-kicker");
      kick.textContent = cover.kicker || ep.kicker || "비공개 웹툰";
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
      sec.id = cut.id || ("cut-" + pad2(idx + 1));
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
    var end = $("#pvEnd");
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
    $("#pvNavTop").hidden = !canNav;
    $("#pvNavBottom").hidden = !canNav;
    if (canNav) navSet(prev, next);

    /* 머리말 */
    var rb = $("#roundBadge");
    if (rb) rb.textContent = ep.roundBadge || (ep.date ? ep.date + " · " + (ep.title || "") : ep.id);
    var total = (ep.cuts || []).length;
    var badge = $("#syncStatus");
    if (badge) badge.textContent = "🔒 " + total + "컷";
    document.title = "🎨 예습 웹툰 · " + (ep.title || ep.id);
    renderChips();

    setStatus("그림 불러오는 중… 0/" + items.length);
    loadImages(items, function (done, all, failed) {
      if (done < all) setStatus("그림 불러오는 중… " + done + "/" + all);
      else if (failed) setStatus(failed + "장을 불러오지 못했습니다. '그림 새로고침'을 눌러 보세요.");
      else setStatus("");
    }).then(function (r) {
      if (!r.failed) setStatus("");
    });

    if (scrollTop) { try { window.scrollTo(0, 0); } catch (e) {} }
  }

  function sortEps(list) {
    return list.slice().sort(function (a, b) {
      var ka = String(a.date || "") + "|" + String(a.order == null ? "" : pad2(a.order)) + "|" + String(a.id);
      var kb = String(b.date || "") + "|" + String(b.order == null ? "" : pad2(b.order)) + "|" + String(b.id);
      return ka < kb ? -1 : ka > kb ? 1 : 0;
    });
  }

  /* 처음 열었을 때 펼 회차 = 가장 최근에 올라온(updated_at) 회차.
     발행 날짜가 앞선 회차를 나중에 올리면 날짜순만으로는 그 회차가
     뒤로 밀리기 때문에, 올린 시각을 먼저 본다. 같으면 날짜·순서가 뒤인 것. */
  function newestId() {
    var best = null;
    S.eps.forEach(function (e) {
      if (!best) { best = e; return; }
      var ua = String(e.updated_at || ""), ub = String(best.updated_at || "");
      if (ua > ub) { best = e; return; }
      if (ua === ub) {
        var ka = String(e.date || "") + "|" + pad2(e.order == null ? 0 : e.order);
        var kb = String(best.date || "") + "|" + pad2(best.order == null ? 0 : best.order);
        if (ka > kb) best = e;
      }
    });
    return best ? best.id : (S.eps.length ? S.eps[S.eps.length - 1].id : "");
  }

  /* ── 상태 ─────────────────────────────────────────── */
  function goLive() {
    S.live = true;
    document.body.classList.add("fx-live");
    if (S.box) S.box.hidden = false;
    hideNote();
  }

  function restoreStatic() {
    S.live = false;
    document.body.classList.remove("fx-live");
    if (S.box) S.box.hidden = true;
    if (S.archRow) S.archRow.hidden = true;
    var story = $("#pvStory"); if (story) story.innerHTML = "";
    var end = $("#pvEnd"); if (end) { end.innerHTML = ""; end.hidden = true; }
    setStatus("");
    releaseURLs();
    var rb = $("#roundBadge"); if (rb) rb.textContent = S.saved.badge;
    var badge = $("#syncStatus"); if (badge) badge.textContent = S.saved.sync;
    document.title = S.saved.title;
  }

  function errText(err) {
    var s = err && err.status;
    if (s === 401) return "토큰이 올바르지 않거나 만료되었습니다(401). 아래에 새 토큰을 붙여넣어 다시 연결해 주세요.";
    if (s === 403) return "권한이 없거나 호출 한도를 넘었습니다(403). 토큰의 Contents 권한(Read-only)을 확인해 주세요.";
    if (s === 404) return "비공개 저장소의 파일을 찾을 수 없습니다(404). 토큰의 저장소 선택을 확인해 주세요.";
    if (err && err.message) return err.message;
    return "최신 회차를 불러오지 못했습니다.";
  }

  /* 회차를 읽는 중 한 화에서 실패 — 이미 비공개 모드면 화면 안에서 알린다 */
  function failEpisode(msg) {
    if (!S.live) { restoreStatic(); setNote(msg, true); return; }
    var story = $("#pvStory");
    if (!story) return;
    setStatus("");
    var end = $("#pvEnd"); if (end) { end.innerHTML = ""; end.hidden = true; }
    story.innerHTML =
      '<section class="fx-pv-card"><article class="card">' +
        '<h2>회차를 열지 못했습니다</h2>' +
        '<p>' + esc(msg) + '</p>' +
        '<p class="src">아래 회차 칩이나 위쪽 <b>이전 화</b> 로 다른 회차를 열 수 있습니다. ' +
          '토큰을 다시 연결하려면 <a href="preview-private.html">비공개 전용 뷰어</a>에서 해 주세요.</p>' +
      '</article></section>';
  }

  /* ── 회차 열기 ────────────────────────────────────── */
  function openEpisode(id, scrollTop) {
    if (S.busy) return;
    var i = indexOf(id);
    if (i < 0) i = S.eps.length - 1;
    var entry = S.eps[i];
    if (!entry) { restoreStatic(); setNote("등록된 회차가 없습니다.", true); return; }
    S.busy = true;
    var epPath = entry.episode ? String(entry.episode).replace(/^\/+/, "") : "";
    if (!epPath) epPath = entry.id + "/episode.json";
    if (epPath.indexOf("webtoons/") !== 0) epPath = "webtoons/" + epPath;
    var epDir = epPath.replace(/\/[^\/]*$/, "");
    /* 그림 sha 를 못 받는 경우를 대비한 회차 판본 키 */
    S.ver = [S.globalVer || "0", entry.revision || "", entry.updated_at || ""].join("|");
    var ready;
    if (entry.cuts && entry.cuts.length) ready = Promise.resolve(entry);
    else ready = readJSON(epPath);
    Promise.all([ready, loadDirSha(epDir || ("webtoons/" + entry.id))]).then(function (both) {
      var ep = both[0];
      S.curId = ep.id || entry.id;
      goLive();
      render(ep, epPath, S.eps[i - 1], S.eps[i + 1], scrollTop);
      S.busy = false;
    }).catch(function (err) {
      S.busy = false;
      failEpisode(errText(err));
    });
  }

  function go(id) {
    try { history.pushState({ ep: id }, "", "?ep=" + encodeURIComponent(id)); } catch (e) {}
    openEpisode(id, true);
  }

  /* 그림 새로고침 — 캐시를 비우고 저장소에서 다시 받는다(토큰은 그대로) */
  function refreshImages(btn) {
    S.blobs = {};
    releaseURLs();
    setStatus("그림 캐시를 지우는 중…");
    var jobs = [];
    if (window.caches && caches.delete) {
      jobs.push(caches.delete(CACHE));
      OLD_CACHES.forEach(function (k) { jobs.push(caches.delete(k)); });
    }
    Promise.all(jobs.map(function (p) { return p && p.catch ? p.catch(function () {}) : p; }))
      .then(function () {
        setStatus("저장소에서 다시 받는 중…");
        return load();
      })
      .catch(function () {
        restoreStatic();
        setNote("그림을 다시 불러오지 못했습니다. 잠시 뒤 새로고침 해 주세요.", true);
      })
      .then(function () {
        if (btn) { btn.disabled = false; btn.textContent = "🔄 그림 새로고침"; }
      });
  }

  function bindRefresh() {
    var btn = $("#fxPvClear");
    if (!btn) return;
    btn.addEventListener("click", function () {
      if (S.busy) return;
      btn.disabled = true;
      btn.textContent = "지우는 중…";
      refreshImages(btn);
    });
  }

  /* ── 시작 ─────────────────────────────────────────── */
  function load() {
    setNote("최신 회차 불러오는 중…");
    readJSON("webtoons/index.json").then(function (idx) {
      S.globalVer = String(idx.updated_at || idx.version || "0");
      S.ver = S.globalVer;
      S.eps = sortEps((idx.episodes || []).map(function (e) {
        return typeof e === "string" ? { id: e } : (e || {});
      }));
      /* 규격 확인용 샘플(_sample)은 회차 칩에서 빼 둔다 */
      var real = S.eps.filter(function (e) {
        return String(e.status || "") !== "sample" && !/^_/.test(String(e.id || ""));
      });
      if (real.length) S.eps = real;
      if (!S.eps.length) {
        restoreStatic();
        setNote("비공개 저장소에 아직 등록된 회차가 없습니다.", true);
        return;
      }
      var want = "";
      try { want = new URLSearchParams(location.search).get("ep") || ""; } catch (e) {}
      if (!want || indexOf(want) < 0) want = newestId();
      openEpisode(want, false);
    }).catch(function (err) {
      restoreStatic();
      setNote(errText(err), true);
    });
  }

  function boot() {
    var main = document.querySelector("main.wt-viewer") || document.querySelector("main");
    if (!main) return;
    buildShell(main);

    S.token = getToken();
    dropOldCaches();
    bindRefresh();
    if (!S.token) {
      setNote("연결하면 이 탭에서 바로 열립니다.");
      bindConnect();
      return;
    }
    bindConnect();
    load();
  }

  /* ── 이벤트 ───────────────────────────────────────── */
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest ? ev.target.closest("[data-ep]") : null;
    if (a && a.getAttribute("data-ep")) {
      ev.preventDefault();
      go(a.getAttribute("data-ep"));
    }
  });

  window.addEventListener("popstate", function (ev) {
    if (!S.live) return;
    var id = (ev.state && ev.state.ep) || "";
    if (!id) { try { id = new URLSearchParams(location.search).get("ep") || ""; } catch (e) {} }
    if (id && indexOf(id) >= 0 && id !== S.curId) openEpisode(id, true);
  });

  function bindConnect() {
    var saveBtn = $("#fxPvSave");
    if (!saveBtn) return;
    var msg = $("#fxPvMsg");
    function say(text, ok) {
      if (!msg) return;
      msg.className = "fx-pv-msg" + (ok ? " ok" : "");
      msg.textContent = text || "";
    }
    function connect() {
      var raw = String(($("#fxPvToken") || {}).value || "").trim();
      if (!raw) return say("토큰을 붙여넣어 주세요.");
      if (!/^(github_pat_[A-Za-z0-9_]+|ghp_[A-Za-z0-9]{20,})$/.test(raw)) {
        return say("github_pat_… 또는 ghp_… 로 시작하는 값을 그대로 붙여넣어 주세요.");
      }
      saveBtn.disabled = true;
      saveBtn.textContent = "확인 중…";
      say("");
      apiFetch(API_REPO, false, raw).then(function (res) { return res.json(); }).then(function (repo) {
        if (!repo || repo.full_name !== OWNER + "/" + REPO) throw new Error("다른 저장소 토큰입니다.");
        if (repo.private !== true) throw new Error("이 저장소가 비공개로 보이지 않습니다. 토큰의 저장소 선택을 확인해 주세요.");
        setToken(raw);
        say("연결되었습니다. 여는 중…", true);
        setTimeout(function () { location.reload(); }, 400);
      }).catch(function (err) {
        saveBtn.disabled = false;
        saveBtn.textContent = "연결하기";
        var s = err && err.status;
        if (s === 401) say("토큰이 올바르지 않거나 만료되었습니다(401).");
        else if (s === 403) say("권한이 없습니다(403). Contents: Read-only 인지 확인해 주세요.");
        else if (s === 404 || (err && /다른 저장소/.test(err.message))) say("비공개 저장소를 읽을 수 없습니다. Repository access 선택을 확인해 주세요.");
        else say((err && err.message) || "확인하지 못했습니다. 다시 시도해 주세요.");
      });
    }
    saveBtn.addEventListener("click", connect);
    var input = $("#fxPvToken");
    if (input) input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") { ev.preventDefault(); connect(); }
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
