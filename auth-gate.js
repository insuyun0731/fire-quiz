/* ============================================================
   fire-quiz 화면 로그인 잠금 (auth-gate.js) — 2026-12-05
   ------------------------------------------------------------
   · 로그인 전에는 페이지 본문을 화면에서 감추고 잠금 카드만 보여 준다.
   · 로그인에 성공하면 localStorage 에 해시 토큰을 남겨, 같은 기기에서는
     다시 묻지 않는다(기본 30일).
   · 아이디·비밀번호는 평문으로 두지 않고 솔트가 섞인 SHA-256 해시만 둔다.
       idHash   = sha256(아이디 + ":" + SALT + ":id")
       passHash = sha256(idHash + ":" + SALT + ":" + 비밀번호)
   · 이 파일은 <head> 에서 다른 스크립트보다 먼저, 동기로 불러온다.
     (잠금 상태면 본문이 그려지기 전에 감추기 시작해야 깜빡임이 없다)
   · 서비스 워커(sw.js)는 HTML·JS 를 Network-First 로 받아 오므로, 온라인이면
     항상 이 파일의 최신본을 쓴다. 오프라인을 위해 CORE_URLS 에도 들어 있다.
   · 주의: 화면 잠금이다. HTML·JS 원본은 공개 저장소에 있으므로 소스를 보는
     사람에게는 잠금이 아니다. '폰을 잠깐 남에게 보여 줄 때' 가리는 용도다.

   ── 설정 바꾸는 법 ─────────────────────────────────────────
     1) 아래 CONFIG 의 SALT·ID_HASH·PASS_HASH 세 값만 바꾸면 된다.
        새 값은 다음 한 줄로 만든다(파이썬).
        python3 - <<'PY'
        import hashlib
        salt, i, p = "새솔트", "아이디", "비밀번호"
        idh = hashlib.sha256(f"{i}:{salt}:id".encode()).hexdigest()
        print("ID_HASH  ", idh)
        print("PASS_HASH", hashlib.sha256(f"{idh}:{salt}:{p}".encode()).hexdigest())
        PY
     2) 잠금을 잠시 끄려면 enabled: false.
     3) 로그아웃: 주소 뒤에 ?auth=logout 을 붙여 열면 토큰이 지워진다.
   ============================================================ */
(function () {
  "use strict";

  var CONFIG = {
    enabled: true,
    SALT: "235da4b417257e37dd8650d93757937c",
    ID_HASH: "c7e16f626cd67774e3f79434cb9ae1e9165cf11fddfe50a74cbd27c0ea6b0483",
    PASS_HASH: "b12e6dbd761132ad6dc816312ee18b3dcf75141d7d45826b5f97d793fe960199",
    storeKey: "fxAuth.v1",
    days: 30,
    title: "소방기술사 공부사이트",
    desc: "둘만 보는 화면입니다. 아이디와 비밀번호를 넣어 주세요."
  };

  /* 설정 값은 해시뿐이지만, 다른 스크립트가 참고할 수 있게 최소한만 노출한다. */
  var api = { SALT: CONFIG.SALT, enabled: !!CONFIG.enabled };
  try { window.FX_AUTH_GATE = api; } catch (e) {}

  if (!CONFIG.enabled) return;

  var doc = document;
  var root = doc.documentElement;
  var KEY = CONFIG.storeKey;
  var DAY = 24 * 60 * 60 * 1000;

  /* ── 토큰 ─────────────────────────────────────────────── */
  function tokenRead() {
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) return null;
      var o = JSON.parse(raw);
      if (!o || typeof o !== "object") return null;
      if (!o.h || typeof o.h !== "string") return null;
      if (!(Number(o.exp) > Date.now())) return null;
      return o;
    } catch (e) { return null; }
  }

  function tokenWrite() {
    try {
      localStorage.setItem(KEY, JSON.stringify({
        v: 1,
        h: CONFIG.PASS_HASH,
        exp: Date.now() + CONFIG.days * DAY
      }));
    } catch (e) {}
  }

  function tokenClear() {
    try { localStorage.removeItem(KEY); } catch (e) {}
  }

  /* ?auth=logout → 토큰 지우고 주소에서 표시만 제거 */
  try {
    var q = location.search;
    if (/[?&]auth=logout(&|$)/.test(q)) {
      tokenClear();
      if (window.history && history.replaceState) {
        history.replaceState(null, "", location.pathname + location.hash);
      }
    }
  } catch (e) {}

  /* ── 해시 ─────────────────────────────────────────────── */
  function hex(buf) {
    var b = new Uint8Array(buf), s = "";
    for (var i = 0; i < b.length; i++) s += (b[i] < 16 ? "0" : "") + b[i].toString(16);
    return s;
  }

  function sha256(text) {
    var enc = new TextEncoder().encode(text);
    return window.crypto.subtle.digest("SHA-256", enc).then(hex);
  }

  /* 길이·내용이 달라도 비교 시간이 비슷하도록 한 글자씩 비교한다 */
  function same(a, b) {
    if (typeof a !== "string" || typeof b !== "string") return false;
    if (a.length !== b.length) return false;
    var d = 0;
    for (var i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
    return d === 0;
  }

  /* ── 잠금 상태 표시 ────────────────────────────────────── */
  var STYLE_ID = "fxAuthStyle";

  function lockStyles() {
    return "" +
      "html.fx-auth-locked body > *:not(#fxAuthGate){display:none !important}" +
      "html.fx-auth-locked{overflow:hidden !important}" +
      "#fxAuthGate{position:fixed;inset:0;z-index:2147483600;display:flex;align-items:center;" +
      "justify-content:center;padding:20px;box-sizing:border-box;" +
      "background:radial-gradient(120% 90% at 50% 0%,#1E3A8A 0%,#0F172A 55%,#0B1220 100%);" +
      "font-family:system-ui,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Noto Sans KR',sans-serif;" +
      "color:#E5EAF3;-webkit-text-size-adjust:100%}" +
      "#fxAuthGate *{box-sizing:border-box}" +
      "#fxAuthGate .fxg-card{width:100%;max-width:360px;background:#111C31;border:1px solid #2B3E5C;" +
      "border-radius:20px;padding:22px 20px 18px;box-shadow:0 24px 60px -24px rgba(0,0,0,.9)}" +
      "#fxAuthGate .fxg-logo{font-size:26px;line-height:1}" +
      "#fxAuthGate h1{margin:10px 0 4px;font-size:18px;letter-spacing:-.4px;color:#F3F6FC}" +
      "#fxAuthGate p{margin:0 0 16px;font-size:12.5px;line-height:1.55;color:#9FB0CB;word-break:keep-all}" +
      "#fxAuthGate label{display:block;font-size:11.5px;font-weight:700;color:#B7C5DD;margin:0 0 5px}" +
      "#fxAuthGate input{width:100%;height:44px;padding:0 12px;margin:0 0 12px;font:inherit;font-size:15px;" +
      "color:#F3F6FC;background:#0C1626;border:1.5px solid #2B3E5C;border-radius:12px;outline:none}" +
      "#fxAuthGate input:focus{border-color:#3B82F6;box-shadow:0 0 0 3px rgba(59,130,246,.25)}" +
      "#fxAuthGate button{width:100%;height:46px;font:inherit;font-size:15px;font-weight:800;cursor:pointer;" +
      "color:#fff;background:linear-gradient(180deg,#3B82F6,#2563EB);border:1.5px solid #1D4ED8;" +
      "border-radius:12px;box-shadow:0 3px 0 #1E40AF}" +
      "#fxAuthGate button:active{transform:translateY(1px);box-shadow:none}" +
      "#fxAuthGate button[disabled]{opacity:.6;cursor:progress}" +
      "#fxAuthGate .fxg-msg{min-height:18px;margin:10px 0 0;font-size:12px;font-weight:700;color:#FCA5A5}" +
      "#fxAuthGate .fxg-msg.ok{color:#86EFAC}" +
      "#fxAuthGate .fxg-foot{margin:14px 0 0;font-size:10.5px;line-height:1.5;color:#64748B}";
  }

  function ensureStyle() {
    if (doc.getElementById(STYLE_ID)) return;
    var st = doc.createElement("style");
    st.id = STYLE_ID;
    st.textContent = lockStyles();
    (doc.head || root).appendChild(st);
  }

  function buildGate() {
    if (doc.getElementById("fxAuthGate")) return;
    if (!doc.body) return;
    ensureStyle();

    var wrap = doc.createElement("div");
    wrap.id = "fxAuthGate";
    wrap.setAttribute("role", "dialog");
    wrap.setAttribute("aria-modal", "true");
    wrap.setAttribute("aria-labelledby", "fxAuthTitle");
    wrap.innerHTML =
      '<form class="fxg-card" autocomplete="on" novalidate>' +
        '<div class="fxg-logo" aria-hidden="true">🧯</div>' +
        '<h1 id="fxAuthTitle"></h1>' +
        '<p></p>' +
        '<label for="fxAuthId">아이디</label>' +
        '<input id="fxAuthId" name="username" type="text" inputmode="text" autocomplete="username" spellcheck="false" enterkeyhint="next">' +
        '<label for="fxAuthPw">비밀번호</label>' +
        '<input id="fxAuthPw" name="password" type="password" autocomplete="current-password" enterkeyhint="go">' +
        '<button type="submit" id="fxAuthGo">들어가기</button>' +
        '<p class="fxg-msg" id="fxAuthMsg" role="status" aria-live="polite"></p>' +
        '<p class="fxg-foot">이 기기에서는 ' + CONFIG.days + '일 동안 다시 묻지 않습니다.</p>' +
      '</form>';
    wrap.querySelector("h1").textContent = CONFIG.title;
    wrap.querySelector("p").textContent = CONFIG.desc;
    doc.body.appendChild(wrap);

    /* 배경 페이지로 키보드 포커스가 새지 않게 */
    doc.addEventListener("keydown", function (ev) {
      if (ev.key === "Tab" && doc.getElementById("fxAuthGate")) {
        var f = wrap.querySelectorAll("input,button");
        if (!f.length) return;
        var first = f[0], last = f[f.length - 1];
        if (ev.shiftKey && doc.activeElement === first) { ev.preventDefault(); last.focus(); }
        else if (!ev.shiftKey && doc.activeElement === last) { ev.preventDefault(); first.focus(); }
      }
    }, true);

    var form = wrap.querySelector("form");
    var inpId = wrap.querySelector("#fxAuthId");
    var inpPw = wrap.querySelector("#fxAuthPw");
    var btn = wrap.querySelector("#fxAuthGo");
    var msg = wrap.querySelector("#fxAuthMsg");

    function fail(text) {
      msg.className = "fxg-msg";
      msg.textContent = text;
      btn.disabled = false;
      btn.textContent = "들어가기";
      inpPw.value = "";
      inpPw.focus();
    }

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var id = String(inpId.value || "").trim();
      var pw = String(inpPw.value || "");
      if (!id || !pw) { fail("아이디와 비밀번호를 모두 넣어 주세요."); return; }
      msg.className = "fxg-msg";
      msg.textContent = "";
      btn.disabled = true;
      btn.textContent = "확인 중…";

      sha256(id + ":" + CONFIG.SALT + ":id")
        .then(function (idh) {
          if (!same(idh, CONFIG.ID_HASH)) return false;
          return sha256(idh + ":" + CONFIG.SALT + ":" + pw).then(function (ph) {
            return same(ph, CONFIG.PASS_HASH);
          });
        })
        .then(function (ok) {
          if (!ok) { fail("아이디 또는 비밀번호가 맞지 않습니다."); return; }
          tokenWrite();
          if (!tokenRead()) {
            /* 사생활 보호 모드처럼 저장이 막힌 브라우저 — 무한 새로고침 대신 안내 */
            fail("이 브라우저에서는 로그인 상태를 저장할 수 없습니다. 일반 창에서 다시 시도해 주세요.");
            return;
          }
          msg.className = "fxg-msg ok";
          msg.textContent = "들어갑니다…";
          location.reload();
        })
        .catch(function () {
          fail("확인하지 못했습니다. 새로고침한 뒤 다시 시도해 주세요.");
        });
    });

    try { inpId.focus(); } catch (e) {}
  }

  /* ── 시작 ─────────────────────────────────────────────── */
  var tok = tokenRead();
  var unlocked = !!(tok && same(tok.h, CONFIG.PASS_HASH));

  if (unlocked) return;

  /* 본문을 그리기 전에 감춘다 */
  ensureStyle();
  root.className += " fx-auth-locked";

  function start() { buildGate(); }
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", start);
  else start();

  /* 다른 스크립트·서비스 워커가 본문을 다시 보이게 하지 않도록 한 번 더 잠근다 */
  window.addEventListener("pageshow", function () {
    if (!doc.getElementById("fxAuthGate")) buildGate();
    root.className += " fx-auth-locked";
  });
})();
