/* ============================================================
   fx-syncns.js — 테스트 네임스페이스 훅 (?syncns=test_)
   ------------------------------------------------------------
   · URL 쿼리 ?syncns=test_ 처럼 안전한 접두사(영문·숫자·_ 1~16자,
     /^[a-z0-9_]{1,16}$/i)가 있으면 이 탭의 sessionStorage(fx_syncns)
     에 기억하고, 모든 quiz_sync 행 키(sync_key) 앞에 그 접두사를 붙인다.
       yooninsu1_fire_quiz_v1 → test_yooninsu1_fire_quiz_v1
   · ?syncns= 가 없으면 이 탭에서 기억한 값(같은 탭의 다음 페이지 이동)을
     쓰고, 그것도 없으면 아무것도 하지 않는다 —
     기존 운영 키 yooninsu1_* 와 100% 동일하게 동작한다.
   · 형식이 맞지 않는 값은 무시한다. ?syncns= (빈 값)으로 열면
     이 탭에 기억한 테스트 접두사를 지운다.
   ============================================================ */
(function () {
  "use strict";
  if (typeof window.fxSyncKey === "function") return;
  var KEY = "fx_syncns";
  var RE = /^[a-z0-9_]{1,16}$/i;
  var ns = "";
  try {
    var m = /[?&]syncns=([^&#]*)/.exec(location.search || "");
    if (m) {
      var v = "";
      try { v = decodeURIComponent(m[1].replace(/\+/g, " ")); } catch (e) { v = ""; }
      if (v === "") {
        try { sessionStorage.removeItem(KEY); } catch (e2) {}
      } else if (RE.test(v)) {
        ns = v;
        try { sessionStorage.setItem(KEY, ns); } catch (e3) {}
      } else {
        try { ns = sessionStorage.getItem(KEY) || ""; } catch (e4) { ns = ""; }
        if (!RE.test(ns)) ns = "";
      }
    } else {
      try { ns = sessionStorage.getItem(KEY) || ""; } catch (e5) { ns = ""; }
      if (!RE.test(ns)) ns = "";
    }
  } catch (e) { ns = ""; }
  window.FX_SYNC_NS = ns;
  window.fxSyncKey = function (key) {
    if (!ns || typeof key !== "string") return key;
    if (key.indexOf(ns) === 0) return key;
    return ns + key;
  };
})();
